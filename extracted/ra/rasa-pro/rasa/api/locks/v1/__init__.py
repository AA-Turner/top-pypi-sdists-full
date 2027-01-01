"""Mantle lock store contract — version 1.

A custom store subclasses ``BaseLockStore`` and implements ``connect``,
``get_lock``, ``save_lock``, and ``delete_lock``. Ticket ordering is included.
A later version publishes its own ``BaseLockStore`` with that version's ticket
type and error type.

``LockStore`` is the storage port ``BaseLockStore`` builds on. CALM continues
to use ``rasa.core.lock_store.LockStore``.

Publishing this package under ``rasa.api.locks.v1`` is enough for the
versioning framework to discover it — no registration call is required.
"""

from __future__ import annotations

from rasa.api.locks.v1.atomic_redis import AtomicRedisLockStore
from rasa.api.locks.v1.base import BaseLockStore, LockStore
from rasa.api.locks.v1.concurrent import ConcurrentRedisLockStore
from rasa.api.locks.v1.exceptions import LockError
from rasa.api.locks.v1.in_memory import InMemoryLockStore
from rasa.api.locks.v1.redis import RedisLockStore, RedisLockStoreConfig
from rasa.api.locks.v1.types import LockStoreSettings, Ticket, TicketLock

__all__ = [
    "AtomicRedisLockStore",
    "BaseLockStore",
    "ConcurrentRedisLockStore",
    "InMemoryLockStore",
    "LockError",
    "LockStore",
    "LockStoreSettings",
    "RedisLockStore",
    "RedisLockStoreConfig",
    "Ticket",
    "TicketLock",
]
