from __future__ import annotations
import asyncio
import time
from collections import deque


class RateLimiter:
    """Sliding-window per-minute rate limiter (token bucket variant)."""

    def __init__(self, calls_per_minute: int = 60):
        self._limit = calls_per_minute
        self._window = 60.0
        self._timestamps: deque[float] = deque()
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.monotonic()
            # Drop timestamps outside the window
            while self._timestamps and now - self._timestamps[0] > self._window:
                self._timestamps.popleft()
            if len(self._timestamps) >= self._limit:
                sleep_for = self._window - (now - self._timestamps[0])
                if sleep_for > 0:
                    await asyncio.sleep(sleep_for)
                now = time.monotonic()
                while self._timestamps and now - self._timestamps[0] > self._window:
                    self._timestamps.popleft()
            self._timestamps.append(time.monotonic())


# Shared limiters — conservative defaults, override in config if needed
_gemini_limiter = RateLimiter(calls_per_minute=55)
_groq_limiter   = RateLimiter(calls_per_minute=28)


def get_limiter(provider_name: str) -> RateLimiter:
    return _groq_limiter if provider_name == "groq" else _gemini_limiter
