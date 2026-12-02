from __future__ import annotations
from abc import ABC, abstractmethod


class TelephonyProvider(ABC):
    @abstractmethod
    async def make_call(
        self,
        to: str,
        from_: str,
        answer_url: str,
        status_url: str,
    ) -> dict:
        """Initiate an outbound call. Returns provider-specific response dict."""
        ...

    @abstractmethod
    async def hangup(self, call_id: str) -> None:
        ...
