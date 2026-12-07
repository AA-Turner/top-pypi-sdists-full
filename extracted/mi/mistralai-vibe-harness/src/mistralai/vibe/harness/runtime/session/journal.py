"""Persistence contract for the complete recoverable Session aggregate."""

from typing import Protocol

from .state import RuntimeSessionState


class SessionJournal(Protocol):
    """Load or atomically replace the committed state for one Session.

    A ``save`` that raises ``ValueError`` or ``TypeError``, such as a serialization error, fails
    the same way on every try, so the Runtime does not retry a background process notification
    whose save raised it. It retries the notification on any other error, such as an ``OSError``
    from a full disk.
    """

    async def load(self) -> RuntimeSessionState | None: ...

    async def save(self, state: RuntimeSessionState) -> None: ...


__all__ = ["SessionJournal"]
