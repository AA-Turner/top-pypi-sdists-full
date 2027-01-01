"""In-memory Mantle timer store builtin."""

from __future__ import annotations

from typing import Any, Optional

import structlog

from rasa.api.timers.v1._helpers import (
    filter_expired,
    normalize_cutoff_time,
    should_skip_delete,
)
from rasa.api.timers.v1.base import SessionTimerStore
from rasa.api.timers.v1.types import SessionTimer, TimerStoreSettings

structlogger = structlog.get_logger()


class InMemorySessionTimerStore(SessionTimerStore):
    """In-memory implementation of SessionTimerStore."""

    def __init__(self) -> None:
        super().__init__()
        self._timers: dict[str, SessionTimer] = {}

    def connect(self, settings: TimerStoreSettings) -> None:
        pass

    def close(self) -> None:
        self._timers.clear()
        structlogger.debug("timer_store.in_memory.closed")

    async def store_timer(
        self,
        sender_id: str,
        session_id: Optional[str],
        scheduled_time: float,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        timer = SessionTimer.create_timer(
            sender_id, session_id, scheduled_time, metadata
        )
        self._timers[sender_id] = timer
        structlogger.debug(
            "timer_store.in_memory.timer_stored",
            sender_id=sender_id,
            session_id=session_id,
            scheduled_time=scheduled_time,
        )

    async def delete_timer(
        self,
        sender_id: str,
        only_if_scheduled_time: Optional[float] = None,
    ) -> bool:
        timer = self._timers.get(sender_id)
        if should_skip_delete(timer, only_if_scheduled_time):
            return False
        del self._timers[sender_id]
        structlogger.debug(
            "timer_store.in_memory.timer_deleted",
            sender_id=sender_id,
        )
        return True

    async def get_timer(self, sender_id: str) -> Optional[SessionTimer]:
        return self._timers.get(sender_id)

    async def get_expired_timers(
        self, cutoff_time: Optional[float] = None
    ) -> list[SessionTimer]:
        check_time = normalize_cutoff_time(cutoff_time)
        return filter_expired(self._timers.values(), check_time)
