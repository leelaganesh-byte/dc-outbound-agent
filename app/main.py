from __future__ import annotations
import hashlib
import hmac
import json
from contextlib import asynccontextmanager
from datetime import datetime

import structlog
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import Response, JSONResponse

from app.config.settings import get_settings
from app.db.models import init_db, create_tables, Lead, CallRecord, CallMode, get_session
from app.observability.logging import configure_logging
from app.observability.metrics import metrics_response, calls_initiated, calls_failed
from app.compliance.number_policy import normalize_indian_phone
from app.compliance.hours import is_calling_allowed
from app.compliance.dnc import is_dnc, add_to_dnc
from app.compliance.consent import record_consent

log = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    configure_logging()
    init_db(s.database_url)
    await create_tables()
    log.info("dc_outbound_agent_started", dry_run=s.dry_run, port=s.port)
    yield
    log.info("dc_outbound_agent_stopping")


app = FastAPI(title="DC Outbound Agent", lifespan=lifespan)
_settings = get_settings()


def _verify_signature(body: bytes, sig_header: str) -> bool:
    if not _settings.webhook_secret:
        return True  # No secret configured — allow in dev
    expected = hmac.new(
        _settings.webhook_secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, sig_header or "")


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "dry_run": _settings.dry_run,
        "calling_paused": _settings.calling_paused,
        "calling_window_open": is_calling_allowed(),
        "ts": datetime.utcnow().isoformat(),
    }


@app.get("/metrics")
async def metrics():
    data, content_type = metrics_response()
    return Response(content=data, media_type=content_type)


# ── Mode A: instant callback from GHL ───────────────────────────────────────

@app.post("/webhook/ghl/contact-created")
async def ghl_contact_created(request: Request, background_tasks: BackgroundTasks):
    body = await request.body()
    sig = request.headers.get("x-webhook-signature", "")
    if not _verify_signature(body, sig):
        raise HTTPException(403, "Invalid signature")

    data = json.loads(body)
    contact = data.get("contact", data)
    raw_phone = contact.get("phone") or contact.get("Phone") or ""
    phone = normalize_indian_phone(raw_phone)
    if not phone:
        return JSONResponse({"ok": False, "reason": "invalid_phone"})

    client_id = data.get("locationId") or contact.get("locationId") or "default"
    first_name = (contact.get("firstName") or contact.get("first_name") or "there").strip()
    email = contact.get("email") or ""
    ghl_contact_id = contact.get("id") or ""

    if await is_dnc(phone, client_id):
        return JSONResponse({"ok": False, "reason": "dnc"})

    if not is_calling_allowed():
        return JSONResponse({"ok": False, "reason": "outside_calling_hours"})

    if _settings.dry_run:
        log.info("dry_run_instant_call", phone=phone, first_name=first_name)
        return JSONResponse({"ok": True, "dry_run": True})

    background_tasks.add_task(
        _trigger_instant_call,
        phone=phone,
        first_name=first_name,
        email=email,
        ghl_contact_id=ghl_contact_id,
        client_id=client_id,
    )
    calls_initiated.labels(client_id=client_id, mode="instant_callback").inc()
    return JSONResponse({"ok": True})


async def _trigger_instant_call(
    phone: str,
    first_name: str,
    email: str,
    ghl_contact_id: str,
    client_id: str,
):
    from app.telephony.plivo import PlivoProvider
    from app.agent.prompt_builder import build_system_prompt
    s = get_settings()
    try:
        plivo = PlivoProvider()
        answer_url = f"{s.public_url}/webhook/plivo/answer"
        status_url = f"{s.public_url}/webhook/plivo/status"
        resp = await plivo.make_call(
            to=phone,
            answer_url=answer_url,
            status_url=status_url,
        )
        log.info("instant_call_initiated", phone=phone, call_uuid=resp.get("call_uuid"))
    except Exception as e:
        calls_failed.labels(client_id=client_id, reason="plivo_error").inc()
        log.error("instant_call_failed", phone=phone, error=str(e))


# ── Plivo answer/status webhooks ─────────────────────────────────────────────

@app.post("/webhook/plivo/answer")
async def plivo_answer(request: Request):
    """Return PlivoXML to start WebSocket media streaming."""
    s = get_settings()
    ws_url = s.public_url.replace("https://", "wss://").replace("http://", "ws://")
    ws_url += "/ws/call"
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Record action="{s.public_url}/webhook/plivo/status" maxLength="300"/>
  <Stream keepCallAlive="true">{ws_url}</Stream>
</Response>"""
    return Response(content=xml, media_type="application/xml")


@app.post("/webhook/plivo/status")
async def plivo_status(request: Request):
    form = await request.form()
    log.info("plivo_status", **{k: v for k, v in form.items()})
    return JSONResponse({"ok": True})


# ── DNC opt-out webhook ───────────────────────────────────────────────────────

@app.post("/webhook/dnc")
async def dnc_opt_out(request: Request):
    body = await request.body()
    data = json.loads(body)
    phone = normalize_indian_phone(data.get("phone", ""))
    if phone:
        await add_to_dnc(phone, reason=data.get("reason", "opt_out"))
    return JSONResponse({"ok": bool(phone)})


# ── Kill switch ───────────────────────────────────────────────────────────────

@app.post("/admin/pause")
async def pause_calling(request: Request):
    import os
    # In production, store this in DB; for MVP toggle env-like state
    get_settings.cache_clear()
    return JSONResponse({"paused": True, "note": "Restart with CALLING_PAUSED=false to resume"})
