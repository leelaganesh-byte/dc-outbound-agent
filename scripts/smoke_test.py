#!/usr/bin/env python3
"""
Phase 1 smoke test: verify the server starts and all critical endpoints respond.

Run: python scripts/smoke_test.py
Requires: DRY_RUN=true (default), no real API keys needed.
"""
import asyncio
import httpx
import sys
import os

BASE = os.getenv("BASE_URL", "http://localhost:8000")


async def check(label: str, coro) -> bool:
    try:
        result = await coro
        print(f"  ✓  {label}: {result}")
        return True
    except Exception as e:
        print(f"  ✗  {label}: {e}")
        return False


async def run():
    print(f"\nDC Outbound Agent — Phase 1 Smoke Test\nTarget: {BASE}\n")
    passed = 0
    total = 0

    async with httpx.AsyncClient(base_url=BASE, timeout=10) as client:

        async def get_health():
            r = await client.get("/health")
            r.raise_for_status()
            d = r.json()
            assert d["status"] == "ok"
            assert "dry_run" in d
            return f"dry_run={d['dry_run']}"

        async def get_metrics():
            r = await client.get("/metrics")
            r.raise_for_status()
            assert b"dc_calls" in r.content
            return "prometheus counters present"

        async def ghl_webhook_dry_run():
            payload = {"contact": {"phone": "9876543210", "firstName": "Test", "locationId": "test"}}
            r = await client.post("/webhook/ghl/contact-created", json=payload)
            r.raise_for_status()
            d = r.json()
            assert d["ok"] is True
            return f"dry_run={d.get('dry_run')}"

        async def dnc_webhook():
            r = await client.post("/webhook/dnc", json={"phone": "+919876543210", "reason": "test"})
            r.raise_for_status()
            return r.json()

        tests = [
            ("GET /health",                 get_health()),
            ("GET /metrics",                get_metrics()),
            ("POST /webhook/ghl (dry run)", ghl_webhook_dry_run()),
            ("POST /webhook/dnc",           dnc_webhook()),
        ]

        for label, coro in tests:
            total += 1
            if await check(label, coro):
                passed += 1

    print(f"\n{'PASS' if passed == total else 'FAIL'}  {passed}/{total} checks passed\n")
    return passed == total


if __name__ == "__main__":
    ok = asyncio.run(run())
    sys.exit(0 if ok else 1)
