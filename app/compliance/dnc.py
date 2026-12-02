from __future__ import annotations
from sqlalchemy import select
from app.db.models import DNCEntry, Lead, get_session


async def is_dnc(phone: str, client_id: str | None = None) -> bool:
    """Check if a phone is on the DNC list (global or client-specific)."""
    async with get_session() as session:
        # Check global DNC
        q = select(DNCEntry).where(DNCEntry.phone == phone)
        row = (await session.execute(q)).scalar_one_or_none()
        if row:
            return True
        # Check client-specific DNC
        if client_id:
            q2 = select(DNCEntry).where(
                DNCEntry.phone == phone,
                DNCEntry.client_id == client_id,
            )
            row2 = (await session.execute(q2)).scalar_one_or_none()
            if row2:
                return True
    return False


async def add_to_dnc(phone: str, reason: str = "", client_id: str | None = None) -> None:
    async with get_session() as session:
        entry = DNCEntry(phone=phone, client_id=client_id, reason=reason)
        session.add(entry)
        await session.commit()


async def mark_lead_dnc(lead: Lead) -> None:
    lead.is_dnc = True
    await add_to_dnc(lead.phone, reason="lead_requested", client_id=lead.client_id)
