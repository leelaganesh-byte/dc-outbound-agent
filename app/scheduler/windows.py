from __future__ import annotations
from app.compliance.hours import is_calling_allowed


def calling_window_open() -> bool:
    return is_calling_allowed()
