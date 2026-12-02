"""
Phase 2 acceptance test: LLM router failover.

The router must fail over from Gemini to Groq when Gemini is force-failed.
Run with: pytest tests/test_llm_router.py -v
"""
import pytest
import asyncio
import os

# Inject fake keys so providers can be constructed without real credentials
os.environ.setdefault("GEMINI_API_KEY", "fake-gemini-key")
os.environ.setdefault("GROQ_API_KEY", "fake-groq-key")
os.environ.setdefault("LLM_PROVIDER_ORDER", "gemini,groq")
os.environ.setdefault("DRY_RUN", "true")


@pytest.mark.asyncio
async def test_router_failover_gemini_to_groq(monkeypatch):
    """
    When Gemini is force-failed, the router must use Groq.
    Both providers have fake keys, so we mock their .complete() methods.
    """
    from app.llm.router import LLMRouter
    from app.llm import gemini as gemini_mod
    from app.llm import groq as groq_mod

    # Patch Gemini to raise 429-like error
    async def gemini_fail(messages, system=""):
        raise Exception("429 quota exceeded")

    # Patch Groq to return a canned response
    async def groq_ok(messages, system=""):
        return "Groq handled this call."

    # Build router with fake providers
    router = LLMRouter()

    # Replace provider.complete methods
    router._providers["gemini"].complete = gemini_fail
    router._providers["groq"].complete = groq_ok

    text, provider = await router.complete(
        messages=[{"role": "user", "content": "Hello"}],
        call_id="test-001",
    )

    assert provider == "groq", f"Expected groq, got {provider}"
    assert "Groq" in text


@pytest.mark.asyncio
async def test_router_uses_gemini_when_available(monkeypatch):
    """When Gemini works, it should be used (it's first in order)."""
    from app.llm.router import LLMRouter

    async def gemini_ok(messages, system=""):
        return "Gemini handled this call."

    async def groq_ok(messages, system=""):
        return "Groq handled this call."

    router = LLMRouter()
    router._providers["gemini"].complete = gemini_ok
    router._providers["groq"].complete = groq_ok

    text, provider = await router.complete(
        messages=[{"role": "user", "content": "Hello"}],
        call_id="test-002",
    )
    assert provider == "gemini", f"Expected gemini, got {provider}"


@pytest.mark.asyncio
async def test_router_raises_when_all_fail():
    """When all providers fail, RuntimeError must be raised."""
    from app.llm.router import LLMRouter

    async def fail(messages, system=""):
        raise Exception("503 service unavailable")

    router = LLMRouter()
    router._providers["gemini"].complete = fail
    router._providers["groq"].complete = fail

    with pytest.raises(RuntimeError, match="All LLM providers exhausted"):
        await router.complete(
            messages=[{"role": "user", "content": "Hello"}],
            call_id="test-003",
        )


@pytest.mark.asyncio
async def test_router_force_fail_mechanism():
    """The force_fail parameter (used in tests) should skip that provider."""
    from app.llm.router import LLMRouter

    router = LLMRouter(force_fail="gemini")

    async def groq_ok(messages, system=""):
        return "Groq response"

    router._providers["groq"].complete = groq_ok

    text, provider = await router.complete(
        messages=[{"role": "user", "content": "Hi"}],
        call_id="test-004",
    )
    assert provider == "groq"
