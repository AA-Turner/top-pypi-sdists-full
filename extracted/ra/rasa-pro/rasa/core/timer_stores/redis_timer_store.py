"""CALM compatibility wrapper for the v1 Redis timer store."""

from __future__ import annotations

from typing import Optional

from rasa.api.timers.v1 import redis as v1_redis
from rasa.api.timers.v1.redis import RedisSessionTimerStore as V1RedisSessionTimerStore
from rasa.api.timers.v1.redis import (
    RedisSessionTimerStoreConfig as RedisSessionTimerStoreConfig,
)
from rasa.core.timer_stores.timer_store import SessionTimerStore

DEFAULT_SOCKET_TIMEOUT_IN_SECONDS = v1_redis.DEFAULT_SOCKET_TIMEOUT_IN_SECONDS
DEFAULT_REDIS_TIMER_STORE_KEY_PREFIX = v1_redis.DEFAULT_REDIS_TIMER_STORE_KEY_PREFIX
DEFAULT_REDIS_TIMER_STORE_CLUSTER_KEY_PREFIX = (
    v1_redis.DEFAULT_REDIS_TIMER_STORE_CLUSTER_KEY_PREFIX
)
DEFAULT_TIMER_STORE_DB = v1_redis.DEFAULT_TIMER_STORE_DB
DELETE_TIMER_SCRIPT = v1_redis.DELETE_TIMER_SCRIPT


class RedisSessionTimerStore(V1RedisSessionTimerStore, SessionTimerStore):
    """Compatibility import for the v1 Redis timer store."""

    def __init__(
        self,
        config: Optional[RedisSessionTimerStoreConfig] = None,
    ) -> None:
        """Create a Redis timer store from CALM Redis config."""
        super().__init__()
        self._configure(config)
