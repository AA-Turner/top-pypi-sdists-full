"""Redis-backed session timer manager."""

from __future__ import annotations

from rasa.core.timer_managers.persistent_timer_manager import (
    PersistentSessionTimerManager,
)
from rasa.core.timer_managers.timer_manager import DEFAULT_POLL_INTERVAL_SECONDS
from rasa.core.timer_stores.redis_timer_store import RedisSessionTimerStore


class RedisSessionTimerManager(PersistentSessionTimerManager):
    """Persistent timer manager bound to a Redis timer store.

    Custom persistent stores use :class:`PersistentSessionTimerManager`
    directly. This subclass keeps the Redis store type and the Redis-named
    import path used by CALM.
    """

    def __init__(
        self,
        store: RedisSessionTimerStore,
        poll_interval: float = DEFAULT_POLL_INTERVAL_SECONDS,
        *,
        allow_in_memory_fallback: bool = True,
    ) -> None:
        """Initialize the Redis timer manager.

        Args:
            store: The Redis timer store.
            poll_interval: Interval in seconds between polling for expired timers.
            allow_in_memory_fallback: Whether failed schedules may be stored only
                in process memory during a Redis outage.
        """
        super().__init__(
            store,
            poll_interval,
            allow_in_memory_fallback=allow_in_memory_fallback,
        )
