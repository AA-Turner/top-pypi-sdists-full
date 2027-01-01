"""Mantle lock-store bases (``rasa.api.locks.v1``)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Text

from rasa.api.locks._ticket_lock import (
    DEFAULT_WAIT_TIME_IN_SECONDS as DEFAULT_WAIT_TIME_IN_SECONDS,
)
from rasa.api.locks._ticket_lock import LOCK_LIFETIME as LOCK_LIFETIME
from rasa.api.locks._ticket_lock import LOCK_WAIT_TIME as LOCK_WAIT_TIME
from rasa.api.locks._ticket_lock import TicketLockMixin
from rasa.api.locks._ticket_lock import get_lock_lifetime as get_lock_lifetime
from rasa.api.locks._ticket_lock import get_lock_wait_time as get_lock_wait_time
from rasa.api.locks.v1.exceptions import LockError
from rasa.api.locks.v1.types import LockStoreSettings, TicketLock


class LockStore(ABC):
    """Storage port for a conversation lock backend.

    Customers subclass :class:`BaseLockStore`. This class is the storage
    contract under that base: ``connect``, ``get_lock``, ``save_lock``, and
    ``delete_lock``.
    """

    def __init__(self) -> None:
        """Create a lock store."""

    @abstractmethod
    def connect(self, settings: LockStoreSettings) -> None:
        """Connect or configure the store using Mantle settings."""

    @abstractmethod
    def get_lock(self, conversation_id: Text) -> TicketLock | None:
        """Fetch lock for ``conversation_id`` from storage."""

    @abstractmethod
    def save_lock(self, lock: TicketLock) -> None:
        """Commit ``lock`` to storage."""

    @abstractmethod
    def delete_lock(self, conversation_id: Text) -> None:
        """Delete lock for ``conversation_id`` from storage."""


class BaseLockStore(TicketLockMixin, LockStore):
    """Lock store customers and builtins subclass.

    Import it from ``rasa.api.locks.v1``. Implement ``connect``, ``get_lock``,
    ``save_lock``, and ``delete_lock``. Ticket ordering is included.

    A later version publishes its own ``BaseLockStore`` with that version's
    ticket type and error type. Ordering behavior stays in one place.
    """

    ticket_lock_type = TicketLock
    lock_error = LockError
