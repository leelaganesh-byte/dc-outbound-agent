from __future__ import annotations
import time
import asyncio
import google.generativeai as genai
from app.config.settings import get_settings


class GeminiProvider:
    name = "gemini"

    def __init__(self):
        s = get_settings()
        genai.configure(api_key=s.gemini_api_key)
        self._model_name = s.gemini_model
        self._timeout = s.llm_timeout_seconds

    async def complete(self, messages: list[dict], system: str = "") -> str:
        model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction=system or None,
        )
        # Convert OpenAI-style messages to Gemini history
        history = []
        last_user = None
        for m in messages:
            role = "user" if m["role"] == "user" else "model"
            if m["role"] == "user":
                last_user = m["content"]
                history.append({"role": role, "parts": [m["content"]]})
            elif m["role"] == "assistant":
                history.append({"role": role, "parts": [m["content"]]})

        # Use the last user message as the prompt
        chat_history = history[:-1] if history else []
        prompt = last_user or (messages[-1]["content"] if messages else "")

        loop = asyncio.get_event_loop()
        t0 = time.monotonic()

        def _call():
            chat = model.start_chat(history=chat_history)
            resp = chat.send_message(prompt)
            return resp.text

        result = await asyncio.wait_for(
            loop.run_in_executor(None, _call),
            timeout=self._timeout,
        )
        elapsed_ms = (time.monotonic() - t0) * 1000
        return result
