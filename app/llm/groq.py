from __future__ import annotations
import time
import asyncio
from openai import AsyncOpenAI
from app.config.settings import get_settings


class GroqProvider:
    name = "groq"
    _BASE = "https://api.groq.com/openai/v1"

    def __init__(self):
        s = get_settings()
        self._client = AsyncOpenAI(
            api_key=s.groq_api_key,
            base_url=self._BASE,
            timeout=s.llm_timeout_seconds,
        )
        self._model = s.groq_model
        self._timeout = s.llm_timeout_seconds

    async def complete(self, messages: list[dict], system: str = "") -> str:
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        resp = await asyncio.wait_for(
            self._client.chat.completions.create(
                model=self._model,
                messages=full_messages,
                temperature=0.4,
            ),
            timeout=self._timeout,
        )
        return resp.choices[0].message.content
