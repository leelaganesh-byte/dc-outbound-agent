from __future__ import annotations
import asyncio
import logging
import time
from typing import Optional

import structlog

from app.config.settings import get_settings
from app.llm.limiter import get_limiter

log = structlog.get_logger(__name__)


class LLMRouter:
    """
    Tries providers in order (Gemini → Groq by default).
    On 429, timeout, or 5xx, fails over to the next provider.
    Logs which provider handled each call.
    """

    def __init__(self, force_fail: Optional[str] = None):
        """
        force_fail: provider name to force-fail (used in tests).
        """
        self._providers: dict = {}
        self._order: list[str] = []
        self._force_fail = force_fail
        self._setup()

    def _setup(self):
        s = get_settings()
        self._order = s.llm_providers

        for name in self._order:
            if name == "gemini" and s.gemini_api_key:
                from app.llm.gemini import GeminiProvider
                self._providers[name] = GeminiProvider()
            elif name == "groq" and s.groq_api_key:
                from app.llm.groq import GroqProvider
                self._providers[name] = GroqProvider()

    async def complete(
        self,
        messages: list[dict],
        system: str = "",
        call_id: str = "",
    ) -> tuple[str, str]:
        """
        Returns (response_text, provider_name_used).
        Raises RuntimeError if all providers fail.
        """
        last_error: Exception | None = None

        for name in self._order:
            provider = self._providers.get(name)
            if provider is None:
                log.warning("llm_provider_not_configured", provider=name)
                continue

            if self._force_fail and name == self._force_fail:
                log.info("llm_force_fail", provider=name, call_id=call_id)
                last_error = RuntimeError(f"force_fail={name}")
                continue

            limiter = get_limiter(name)
            await limiter.acquire()

            t0 = time.monotonic()
            try:
                text = await provider.complete(messages, system=system)
                elapsed_ms = round((time.monotonic() - t0) * 1000)
                log.info(
                    "llm_success",
                    provider=name,
                    latency_ms=elapsed_ms,
                    call_id=call_id,
                )
                return text, name
            except asyncio.TimeoutError as e:
                elapsed_ms = round((time.monotonic() - t0) * 1000)
                log.warning(
                    "llm_timeout",
                    provider=name,
                    latency_ms=elapsed_ms,
                    call_id=call_id,
                )
                last_error = e
            except Exception as e:
                # Treat 429 and 5xx errors as failover triggers
                err_str = str(e).lower()
                if any(x in err_str for x in ("429", "rate limit", "503", "502", "500", "overloaded")):
                    log.warning("llm_rate_or_server_error", provider=name, error=str(e), call_id=call_id)
                    last_error = e
                else:
                    # Unexpected error — still try next provider but log at error level
                    log.error("llm_unexpected_error", provider=name, error=str(e), call_id=call_id)
                    last_error = e

        raise RuntimeError(
            f"All LLM providers exhausted. Last error: {last_error}"
        )
