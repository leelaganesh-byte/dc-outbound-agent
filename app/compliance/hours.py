from __future__ import annotations
from datetime import datetime
import pytz
from app.config.settings import get_settings


def is_calling_allowed(tz_name: str | None = None) -> bool:
    s = get_settings()
    if s.calling_paused:
        return False
    tz_name = tz_name or s.calling_timezone
    tz = pytz.timezone(tz_name)
    now = datetime.now(tz)
    start_h, start_m = map(int, s.calling_hours_start.split(":"))
    end_h, end_m = map(int, s.calling_hours_end.split(":"))
    start_minutes = start_h * 60 + start_m
    end_minutes = end_h * 60 + end_m
    now_minutes = now.hour * 60 + now.minute
    return start_minutes <= now_minutes < end_minutes
