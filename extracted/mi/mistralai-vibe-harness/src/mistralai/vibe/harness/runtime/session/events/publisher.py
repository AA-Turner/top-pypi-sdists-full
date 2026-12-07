"""Publication contract for canonical cursorless Session events."""

from typing import Protocol

from .state import SessionEventBatch


class SessionEventPublisher(Protocol):
    """Accept one stable retained or transient Session event batch."""

    async def publish(self, batch: SessionEventBatch) -> None: ...


__all__ = ["SessionEventPublisher"]
