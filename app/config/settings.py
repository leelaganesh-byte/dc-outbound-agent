from __future__ import annotations
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Server
    port: int = 8000
    public_url: str = "http://localhost:8000"

    # Safety
    dry_run: bool = True
    calling_paused: bool = False

    # DB
    database_url: str = "sqlite+aiosqlite:///./dc_calls.db"

    # LLM
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    llm_provider_order: str = "gemini,groq"
    llm_timeout_seconds: float = 8.0
    llm_max_retries: int = 1

    # Sarvam
    sarvam_api_key: str = ""
    sarvam_stt_model: str = "saarika:v2"
    sarvam_tts_model: str = "bulbul:v2"

    # Plivo
    plivo_auth_id: str = ""
    plivo_auth_token: str = ""
    plivo_caller_id: str = ""

    # Webhooks
    webhook_secret: str = ""

    # Calling rules
    calling_hours_start: str = "09:00"
    calling_hours_end: str = "21:00"
    calling_timezone: str = "Asia/Kolkata"
    max_concurrent_calls: int = 3
    max_attempts_per_lead: int = 3
    retry_delays_minutes: str = "15,240,1440"

    # Alerts
    alert_webhook_url: str = ""
    alert_threshold_failures: int = 3

    # Misc
    transcript_retention_days: int = 90
    log_level: str = "INFO"
    log_format: str = "json"

    @property
    def llm_providers(self) -> List[str]:
        return [p.strip() for p in self.llm_provider_order.split(",") if p.strip()]

    @property
    def retry_delays(self) -> List[int]:
        return [int(x.strip()) for x in self.retry_delays_minutes.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
