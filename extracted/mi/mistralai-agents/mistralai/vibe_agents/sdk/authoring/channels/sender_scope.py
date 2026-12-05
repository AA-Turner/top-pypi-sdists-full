"""The sender a host sets around one tool or hook call, so the call reaches only the session it runs in."""

from __future__ import annotations

import contextlib
import contextvars
from collections.abc import Iterator


class _Bound[SenderT]:
    # A task the call starts copies the context, and with it this object: emptying it ends the sender for the task too.
    def __init__(self, sender: SenderT, session_id: str) -> None:
        self.sender: SenderT | None = sender
        self.session_id = session_id


class SenderScope[SenderT]:
    """The sender of the current tool or hook call, and the session it runs in: one scope per kind of call (inbounds,
    outbounds), each with its own context variable."""

    def __init__(self, name: str) -> None:
        self._current: contextvars.ContextVar[_Bound[SenderT] | None] = contextvars.ContextVar(name, default=None)

    @contextlib.contextmanager
    def bind(self, sender: SenderT, session_id: str) -> Iterator[None]:
        """Set ``sender`` for ``session_id`` in this block, and empty it when the block ends."""
        bound = _Bound(sender, session_id)
        token = self._current.set(bound)
        try:
            yield
        finally:
            bound.sender = None
            self._current.reset(token)

    def get(self, session_id: str) -> SenderT | None:
        """The sender bound for ``session_id`` in this context; None outside a call, or for another session."""
        bound = self._current.get()
        if bound is None or bound.session_id != session_id:
            return None
        return bound.sender
