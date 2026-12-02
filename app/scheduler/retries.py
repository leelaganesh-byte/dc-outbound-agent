from __future__ import annotations
from datetime import datetime, timedelta
from app.db.models import Lead
from app.config.settings import get_settings


def schedule_retry(lead: Lead) -> bool:
    """
    Set next_attempt_at based on attempt count and retry_delays config.
    Returns False if max attempts reached.
    """
    s = get_settings()
    if lead.attempts >= s.max_attempts_per_lead:
        return False
    delays = s.retry_delays
    delay_idx = min(lead.attempts, len(delays) - 1)
    delay_minutes = delays[delay_idx]
    lead.next_attempt_at = datetime.utcnow() + timedelta(minutes=delay_minutes)
    return True
