from __future__ import annotations
import httpx
import structlog

log = structlog.get_logger(__name__)

GHL_BASE = "https://services.leadconnectorhq.com"


class GHLClient:
    def __init__(self, token: str, location_id: str):
        self._token = token
        self._location_id = location_id
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Version": "2021-07-28",
            "Content-Type": "application/json",
        }

    async def _get(self, path: str, **params) -> dict:
        async with httpx.AsyncClient(base_url=GHL_BASE, timeout=15) as client:
            r = await client.get(path, headers=self._headers, params=params)
            r.raise_for_status()
            return r.json()

    async def _post(self, path: str, body: dict) -> dict:
        async with httpx.AsyncClient(base_url=GHL_BASE, timeout=15) as client:
            r = await client.post(path, headers=self._headers, json=body)
            r.raise_for_status()
            return r.json()

    async def _put(self, path: str, body: dict) -> dict:
        async with httpx.AsyncClient(base_url=GHL_BASE, timeout=15) as client:
            r = await client.put(path, headers=self._headers, json=body)
            r.raise_for_status()
            return r.json()

    # ── Contacts ────────────────────────────────────────────────────
    async def get_contact(self, contact_id: str) -> dict:
        return await self._get(f"/contacts/{contact_id}")

    async def upsert_contact(self, phone: str, first_name: str, **kwargs) -> dict:
        body = {
            "phone": phone,
            "firstName": first_name,
            "locationId": self._location_id,
            **kwargs,
        }
        return await self._post("/contacts/upsert", body)

    # ── Notes ───────────────────────────────────────────────────────
    async def add_note(self, contact_id: str, body: str) -> dict:
        return await self._post(
            f"/contacts/{contact_id}/notes",
            {"body": body, "userId": "ai-agent"},
        )

    # ── Opportunities ───────────────────────────────────────────────
    async def update_opportunity_stage(self, contact_id: str, stage: str) -> dict:
        opps = await self._get("/opportunities/search", contactId=contact_id)
        items = opps.get("opportunities", [])
        if not items:
            return {}
        opp_id = items[0]["id"]
        return await self._put(
            f"/opportunities/{opp_id}",
            {"stageId": stage},
        )

    # ── Appointments ─────────────────────────────────────────────────
    async def create_appointment(
        self, calendar_id: str, contact_id: str, start_time: str, notes: str = ""
    ) -> dict:
        return await self._post(
            "/calendars/events/appointments",
            {
                "calendarId": calendar_id,
                "locationId": self._location_id,
                "contactId": contact_id,
                "startTime": start_time,
                "toNotify": True,
                "notes": notes,
            },
        )

    # ── Custom fields ────────────────────────────────────────────────
    async def update_custom_field(
        self, contact_id: str, field_key: str, value: str
    ) -> dict:
        contact = await self.get_contact(contact_id)
        fields = contact.get("contact", {}).get("customFields", [])
        field_id = next(
            (f["id"] for f in fields if f.get("key") == field_key), None
        )
        if not field_id:
            return {}
        return await self._put(
            f"/contacts/{contact_id}",
            {"customFields": [{"id": field_id, "field_value": value}]},
        )
