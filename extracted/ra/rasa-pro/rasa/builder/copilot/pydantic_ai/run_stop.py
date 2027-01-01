"""A running turn's stop request."""

from __future__ import annotations

import asyncio


class RunStop:
    """Whether the user asked a running turn to stop.

    ``requested`` is set through :meth:`request`, which the stop route calls.
    Once the turn is past the point where it acts on a stop, it calls
    :meth:`close` and later requests are refused.
    """

    def __init__(self) -> None:
        """Start with no stop requested."""
        self.requested = asyncio.Event()
        self._closed = False

    def request(self) -> bool:
        """Ask the turn to stop; return whether it will.

        A turn already stopping accepts the request again.
        """
        if self.requested.is_set():
            return True
        if self._closed:
            return False
        self.requested.set()
        return True

    def close(self) -> None:
        """Refuse later requests: the turn no longer acts on a stop."""
        self._closed = True
