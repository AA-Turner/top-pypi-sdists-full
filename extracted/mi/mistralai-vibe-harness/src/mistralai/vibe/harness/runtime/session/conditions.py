"""Host waiting port for predicates over committed Session state."""

from collections.abc import Callable
from typing import Protocol


class SessionConditionWaiter(Protocol):
    async def wait_for_condition(
        self, condition: Callable[[], bool], *, timeout_seconds: float | None = None
    ) -> bool: ...

    def notify_changed(self) -> None:
        """Wake predicate evaluation after a Runtime state or lifecycle change."""
        ...
