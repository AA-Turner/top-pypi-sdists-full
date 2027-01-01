"""Mantle ``SessionTimerStore`` abstract base (``rasa.api.timers.v1``)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

from rasa.api.timers.v1.types import SessionTimer, TimerStoreSettings


class SessionTimerStore(ABC):
    """Published Mantle contract for session timer backends.

    Customers subclass this base, or ``RedisSessionTimerStore`` from the same
    module, and import it from ``rasa.api.timers.v1``. YAML names the class
    only; the import names the version.

    A backend implements persistence through ``store_timer``, ``delete_timer``,
    ``get_timer``, and ``get_expired_timers``.
    """

    def __init__(self) -> None:
        """Create a timer store."""

    @abstractmethod
    def connect(self, settings: TimerStoreSettings) -> None:
        """Connect or configure the store using Mantle settings."""

    @abstractmethod
    def close(self) -> None:
        """Close the timer store connection."""

    @abstractmethod
    async def store_timer(
        self,
        sender_id: str,
        session_id: Optional[str],
        scheduled_time: float,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        """Store timer data for a conversation."""

    @abstractmethod
    async def delete_timer(
        self,
        sender_id: str,
        only_if_scheduled_time: Optional[float] = None,
    ) -> bool:
        """Delete timer data for a conversation.

        Returns:
            True if a timer was found and deleted, False otherwise.
        """

    @abstractmethod
    async def get_timer(self, sender_id: str) -> Optional[SessionTimer]:
        """Get timer information for a conversation."""

    @abstractmethod
    async def get_expired_timers(
        self, cutoff_time: Optional[float] = None
    ) -> list[SessionTimer]:
        """Return timers that have expired (scheduled_time <= cutoff_time)."""
