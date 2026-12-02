from __future__ import annotations
import plivo
import structlog
from app.config.settings import get_settings
from app.telephony.base import TelephonyProvider

log = structlog.get_logger(__name__)


class PlivoProvider(TelephonyProvider):
    def __init__(self):
        s = get_settings()
        self._client = plivo.RestClient(s.plivo_auth_id, s.plivo_auth_token)
        self._caller_id = s.plivo_caller_id

    async def make_call(
        self,
        to: str,
        from_: str | None = None,
        answer_url: str = "",
        status_url: str = "",
    ) -> dict:
        from_ = from_ or self._caller_id
        import asyncio, functools
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            functools.partial(
                self._client.calls.create,
                from_=from_,
                to_=to,
                answer_url=answer_url,
                answer_method="POST",
                hangup_url=status_url,
                hangup_method="POST",
            ),
        )
        log.info("plivo_call_created", to=to, response=str(response))
        return {"call_uuid": response.get("request_uuid", "")}

    async def hangup(self, call_id: str) -> None:
        import asyncio, functools
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            functools.partial(self._client.calls.delete, call_id),
        )
