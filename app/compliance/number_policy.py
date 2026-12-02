from __future__ import annotations
import re

# TRAI 2026: only Indian mobile numbers (+91 6/7/8/9XXXXXXXXX)
_INDIAN_MOBILE = re.compile(r"^\+91[6-9]\d{9}$")
# Blacklisted prefixes (DND special access codes, test numbers, etc.)
_BLOCKED_PREFIXES = {"+911800", "+91140"}


def normalize_indian_phone(raw: str) -> str | None:
    """
    Accepts 10-digit Indian mobiles or E.164 +91 numbers.
    Returns E.164 string or None if invalid.
    """
    raw = re.sub(r"[\s\-\(\)]", "", raw)
    if raw.startswith("+91") and len(raw) == 13:
        pass
    elif raw.startswith("91") and len(raw) == 12:
        raw = "+" + raw
    elif re.match(r"^[6-9]\d{9}$", raw):
        raw = "+91" + raw
    else:
        return None
    if not _INDIAN_MOBILE.match(raw):
        return None
    for prefix in _BLOCKED_PREFIXES:
        if raw.startswith(prefix):
            return None
    return raw


def is_valid_caller_id(number: str) -> bool:
    """Validate that a Plivo caller ID is an Indian E.164 number."""
    return bool(_INDIAN_MOBILE.match(number))
