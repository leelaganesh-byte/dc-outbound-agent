from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import structlog

from app.crm.ghl_client import GHLClient
from app.db.models import CallRecord, CallDisposition

log = structlog.get_logger(__name__)

STAGE_MAP: dict[str, str] = {
    CallDisposition.appointment_booked:        "appointment_booked",
    CallDisposition.connected_interested:       "interested",
    CallDisposition.callback_requested:         "callback_requested",
    CallDisposition.connected_not_interested:   "not_interested",
    CallDisposition.dnc:                        "dnc",
}


async def write_back_call(record: CallRecord, ghl: GHLClient) -> None:
    """
    After a call ends: add a GHL note, update opportunity stage,
    and update custom field with call summary.
    """
    disposition = record.disposition
    stage = STAGE_MAP.get(disposition, "")

    note_parts = [
        f"AI Call — {disposition.value if hasattr(disposition, 'value') else disposition}",
        f"Duration: {int(record.duration_seconds or 0)}s",
        f"Language: {record.language}",
        f"LLM: {record.llm_provider}",
    ]
    if record.summary:
        note_parts.append(f"\nSummary:\n{record.summary}")
    if record.transcript:
        note_parts.append(f"\nTranscript (truncated):\n{record.transcript[:1500]}")

    note_body = "\n".join(note_parts)

    try:
        note = await ghl.add_note(record.lead.ghl_contact_id, note_body)
        record.ghl_note_id = note.get("id")
    except Exception as e:
        log.error("ghl_note_failed", error=str(e), lead_id=record.lead_id)

    if stage:
        try:
            await ghl.update_opportunity_stage(record.lead.ghl_contact_id, stage)
            record.ghl_opp_stage = stage
        except Exception as e:
            log.error("ghl_stage_update_failed", error=str(e), lead_id=record.lead_id)

    if record.appointment_dt:
        try:
            appt = await ghl.create_appointment(
                calendar_id="default",          # client config overrides this
                contact_id=record.lead.ghl_contact_id,
                start_time=record.appointment_dt.isoformat(),
                notes=record.summary or "",
            )
            record.ghl_appt_id = appt.get("id")
        except Exception as e:
            log.error("ghl_appt_failed", error=str(e), lead_id=record.lead_id)
