"""What tells the outbox to send at once: the network returning and the app coming to the foreground."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol


class OutboxConnectivity(Protocol):
    """Tells the outbox when the device regains its network connection, so it sends at once."""

    def subscribe(self, on_online: Callable[[], None]) -> Callable[[], None]:
        """Call `on_online` each time the connection returns; returns a function that stops the calls."""
        ...


class OutboxLifecycle(Protocol):
    """Tells the outbox when the app comes to the foreground, so it sends at once."""

    def subscribe(self, on_foreground: Callable[[], None]) -> Callable[[], None]:
        """Call `on_foreground` each time the app comes to the foreground; returns a function that stops the calls."""
        ...
