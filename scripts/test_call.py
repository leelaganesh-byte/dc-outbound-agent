#!/usr/bin/env python3
"""
Trigger a single test call (DRY_RUN=true by default).

Usage:
  python scripts/test_call.py --phone 9876543210 --name Priya
"""
import argparse
import asyncio
import httpx
import os

BASE = os.getenv("BASE_URL", "http://localhost:8000")


async def trigger(phone: str, name: str):
    payload = {
        "contact": {
            "phone": phone,
            "firstName": name,
            "locationId": "test",
        }
    }
    async with httpx.AsyncClient(base_url=BASE, timeout=10) as client:
        r = await client.post("/webhook/ghl/contact-created", json=payload)
        print(f"Status: {r.status_code}")
        print(r.json())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--phone", default="9876543210")
    p.add_argument("--name", default="Test")
    args = p.parse_args()
    asyncio.run(trigger(args.phone, args.name))
