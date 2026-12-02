from __future__ import annotations
import re

DNC_PATTERNS = [
    r"\bDNC\b",
    r"\bdo not call\b",
    r"\bremove\s+me\b",
    r"\bnot\s+interested\b",
    r"\bblock\s+this\s+number\b",
    r"\bमुझे\s+नहीं\s+चाहिए\b",    # Hindi: I don't want it
    r"\bमत\s+करो\b",                # Hindi: don't do it
    r"\bవద్దు\b",                    # Telugu: don't
    r"\bவேண்டாம்\b",                # Tamil: don't want
]

HUMAN_CLAIM_PATTERNS = [
    r"\bare\s+you\s+(a\s+)?(real\s+)?human\b",
    r"\bare\s+you\s+an?\s+ai\b",
    r"\bis\s+this\s+(a\s+)?bot\b",
    r"\bक्या\s+आप\s+इंसान\b",       # Hindi: are you human
    r"\bమీరు\s+AI\b",               # Telugu: are you AI
]

APPOINTMENT_PATTERN = re.compile(r"\[APPOINTMENT:\s*([^\]]+)\]")
DISPOSITION_PATTERN = re.compile(r"\[DISPOSITION:\s*([^\]]+)\]")
CALLBACK_PATTERN    = re.compile(r"\[CALLBACK_REQUESTED\]")
DNC_TAG_PATTERN     = re.compile(r"\[DNC\]")


def check_dnc_request(text: str) -> bool:
    lowered = text.lower()
    for pattern in DNC_PATTERNS:
        if re.search(pattern, lowered, re.IGNORECASE):
            return True
    if DNC_TAG_PATTERN.search(text):
        return True
    return False


def extract_appointment(text: str) -> str | None:
    m = APPOINTMENT_PATTERN.search(text)
    return m.group(1).strip() if m else None


def extract_disposition(text: str) -> str | None:
    m = DISPOSITION_PATTERN.search(text)
    return m.group(1).strip() if m else None


def is_callback_requested(text: str) -> bool:
    return bool(CALLBACK_PATTERN.search(text))
