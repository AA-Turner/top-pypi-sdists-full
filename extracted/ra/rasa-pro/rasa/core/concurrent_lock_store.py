"""Compatibility wrapper for the v1 concurrent Redis lock store."""

from __future__ import annotations

from rasa.api.locks.v1.concurrent import (
    DEFAULT_CONCURRENT_REDIS_LOCK_STORE_KEY_PREFIX,
    DEFAULT_HOSTNAME,
    DEFAULT_PORT,
    DEFAULT_REDIS_DB,
    LAST_ISSUED_TICKET_NUMBER_SUFFIX,
    ConcurrentTicketLock,
)
from rasa.api.locks.v1.concurrent import (
    ConcurrentRedisLockStore as V1ConcurrentRedisLockStore,
)
from rasa.api.locks.v1.types import LockStoreSettings
from rasa.core.lock_store import LockStore
from rasa.utils.endpoints import EndpointConfig


class ConcurrentRedisLockStore(V1ConcurrentRedisLockStore, LockStore):
    """CALM constructor for the v1 concurrent Redis lock store."""

    def __init__(self, endpoint_config: EndpointConfig) -> None:
        super().__init__()
        self.connect(LockStoreSettings(params=endpoint_config.kwargs))


__all__ = [
    "DEFAULT_CONCURRENT_REDIS_LOCK_STORE_KEY_PREFIX",
    "DEFAULT_HOSTNAME",
    "DEFAULT_PORT",
    "DEFAULT_REDIS_DB",
    "LAST_ISSUED_TICKET_NUMBER_SUFFIX",
    "ConcurrentRedisLockStore",
    "ConcurrentTicketLock",
]
