from __future__ import annotations
import asyncio
import structlog
from datetime import datetime
from sqlalchemy import select

from app.db.models import Lead, get_session
from app.scheduler.windows import calling_window_open
from app.config.settings import get_settings

log = structlog.get_logger(__name__)

_semaphore: asyncio.Semaphore | None = None


def get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    s = get_settings()
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(s.max_concurrent_calls)
    return _semaphore


async def get_due_leads(client_id: str, limit: int = 20) -> list[Lead]:
    """Return leads due for a call attempt."""
    if not calling_window_open():
        return []
    s = get_settings()
    async with get_session() as session:
        now = datetime.utcnow()
        q = (
            select(Lead)
            .where(
                Lead.client_id == client_id,
                Lead.is_dnc == False,
                Lead.consent_given == True,
                Lead.attempts < s.max_attempts_per_lead,
                (Lead.next_attempt_at == None) | (Lead.next_attempt_at <= now),
            )
            .limit(limit)
        )
        rows = (await session.execute(q)).scalars().all()
        return list(rows)
