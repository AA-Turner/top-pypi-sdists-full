"""Asyncio predicate waiting without a second command or result queue."""

import asyncio
from collections.abc import Callable

from ...session.conditions import SessionConditionWaiter


class AsyncioSessionConditionWaiter(SessionConditionWaiter):
    def __init__(self) -> None:
        self._changed = asyncio.Event()

    def notify_changed(self) -> None:
        self._changed.set()

    async def wait_for_condition(
        self, condition: Callable[[], bool], *, timeout_seconds: float | None = None
    ) -> bool:
        try:
            async with asyncio.timeout(timeout_seconds):
                while True:
                    # Clearing before the predicate closes the arrival/registration race.
                    self._changed.clear()
                    if condition():
                        return True
                    await self._changed.wait()
        except TimeoutError:
            return False
