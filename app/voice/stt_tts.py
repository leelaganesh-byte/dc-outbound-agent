from __future__ import annotations
import base64
import httpx
import structlog
from app.config.settings import get_settings

log = structlog.get_logger(__name__)

SARVAM_BASE = "https://api.sarvam.ai"


async def transcribe(audio_bytes: bytes, language_code: str = "hi-IN") -> str:
    """
    Sarvam STT: audio bytes → transcript text.
    audio_bytes should be WAV (8kHz / 16kHz, mono).
    """
    s = get_settings()
    headers = {
        "api-subscription-key": s.sarvam_api_key,
    }
    files = {
        "file": ("audio.wav", audio_bytes, "audio/wav"),
        "model": (None, s.sarvam_stt_model),
        "language_code": (None, language_code),
    }
    async with httpx.AsyncClient(base_url=SARVAM_BASE, timeout=15) as client:
        r = await client.post("/speech-to-text", headers=headers, files=files)
        r.raise_for_status()
        data = r.json()
    return data.get("transcript", "")


async def synthesize(text: str, language_code: str = "hi-IN") -> bytes:
    """
    Sarvam TTS: text → WAV audio bytes.
    """
    s = get_settings()
    headers = {
        "api-subscription-key": s.sarvam_api_key,
        "Content-Type": "application/json",
    }
    body = {
        "inputs": [text],
        "target_language_code": language_code,
        "speaker": s.sarvam_tts_model,
        "model": s.sarvam_tts_model,
        "pitch": 0,
        "pace": 1.0,
        "loudness": 1.5,
        "enable_preprocessing": True,
    }
    async with httpx.AsyncClient(base_url=SARVAM_BASE, timeout=15) as client:
        r = await client.post("/text-to-speech", headers=headers, json=body)
        r.raise_for_status()
        data = r.json()
    # Sarvam returns base64-encoded audio
    audio_b64 = data.get("audios", [""])[0]
    return base64.b64decode(audio_b64) if audio_b64 else b""
