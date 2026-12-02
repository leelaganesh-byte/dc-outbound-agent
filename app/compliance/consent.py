from __future__ import annotations
from app.db.models import Lead


def has_consent(lead: Lead) -> bool:
    """Return True if the lead has given valid consent to be called."""
    return bool(lead.consent_given and lead.consent_at and lead.consent_source)


def record_consent(lead: Lead, source: str) -> None:
    from datetime import datetime
    lead.consent_given = True
    lead.consent_source = source
    lead.consent_at = datetime.utcnow()
