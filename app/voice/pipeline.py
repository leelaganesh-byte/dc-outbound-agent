from __future__ import annotations
"""
Lightweight voice pipeline that orchestrates STT → LLM → TTS.
Pipecat integration would go here for production; this is a direct async loop
suitable for the Phase 1 smoke test and DRY_RUN verification.
"""
import asyncio
import time
import structlog

from app.voice.stt_tts import transcribe, synthesize
from app.llm.router import LLMRouter
from app.agent.state_machine import CallStateMachine, CallState
from app.agent.guardrails import check_dnc_request, extract_appointment, extract_disposition, is_callback_requested
from app.agent.prompt_builder import build_system_prompt, opening_message

log = structlog.get_logger(__name__)


class VoicePipeline:
    def __init__(
        self,
        router: LLMRouter,
        system_prompt: str,
        language_code: str = "hi-IN",
        call_id: str = "",
    ):
        self.router = router
        self.system_prompt = system_prompt
        self.language_code = language_code
        self.call_id = call_id
        self.state = CallStateMachine()
        self.messages: list[dict] = []
        self.transcript_lines: list[str] = []
        self.appointment_dt: str | None = None
        self.disposition: str | None = None
        self.dnc_requested = False

        self.latency_stt_ms: list[float] = []
        self.latency_llm_ms: list[float] = []
        self.latency_tts_ms: list[float] = []

    async def on_audio_in(self, audio_bytes: bytes) -> bytes:
        """Process incoming audio, return audio response bytes."""
        # STT
        t0 = time.monotonic()
        user_text = await transcribe(audio_bytes, self.language_code)
        self.latency_stt_ms.append((time.monotonic() - t0) * 1000)

        if not user_text.strip():
            return b""

        self.transcript_lines.append(f"Lead: {user_text}")
        log.info("stt_result", text=user_text[:80], call_id=self.call_id)

        # Guardrails check
        if check_dnc_request(user_text):
            self.dnc_requested = True
            self.state.end_call()
            farewell = "समझ गया, आपको परेशान नहीं करेंगे। धन्यवाद।"  # Hindi default
            audio_out = await synthesize(farewell, self.language_code)
            return audio_out

        # LLM
        self.messages.append({"role": "user", "content": user_text})
        t1 = time.monotonic()
        response_text, provider = await self.router.complete(
            self.messages,
            system=self.system_prompt,
            call_id=self.call_id,
        )
        self.latency_llm_ms.append((time.monotonic() - t1) * 1000)

        self.messages.append({"role": "assistant", "content": response_text})
        self.transcript_lines.append(f"Agent: {response_text}")

        # Parse tags
        if appt := extract_appointment(response_text):
            self.appointment_dt = appt
        if disp := extract_disposition(response_text):
            self.disposition = disp
        if is_callback_requested(response_text):
            self.disposition = self.disposition or "callback_requested"

        # Strip tags from spoken text
        clean_text = response_text
        for tag in ("[DNC]", "[CALLBACK_REQUESTED]"):
            clean_text = clean_text.replace(tag, "")
        import re
        clean_text = re.sub(r"\[(APPOINTMENT|DISPOSITION):[^\]]*\]", "", clean_text).strip()

        # TTS
        t2 = time.monotonic()
        audio_out = await synthesize(clean_text, self.language_code)
        self.latency_tts_ms.append((time.monotonic() - t2) * 1000)

        return audio_out

    def get_transcript(self) -> str:
        return "\n".join(self.transcript_lines)

    def avg_latency(self) -> dict:
        def avg(lst):
            return round(sum(lst) / len(lst)) if lst else 0
        return {
            "stt_ms": avg(self.latency_stt_ms),
            "llm_ms": avg(self.latency_llm_ms),
            "tts_ms": avg(self.latency_tts_ms),
        }
