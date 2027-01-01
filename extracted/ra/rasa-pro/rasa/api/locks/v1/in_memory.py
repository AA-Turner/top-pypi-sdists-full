"""In-memory Mantle lock store builtin."""

from __future__ import annotations

import asyncio
import contextlib
import threading
from typing import Dict, List, Optional, Text, Tuple

from rasa.api.locks._ticket_lock import log_deletion
from rasa.api.locks.v1.base import BaseLockStore
from rasa.api.locks.v1.types import LockStoreSettings, TicketLock

_Waiter = Tuple[asyncio.AbstractEventLoop, "asyncio.Future[None]"]


class InMemoryLockStore(BaseLockStore):
    """In-memory store for ticket locks.

    When a ticket is released, only the ticket served next is woken, so it
    does not wait a full ``wait_time_in_seconds``. The wait time still bounds
    each wait, so an expired ticket is removed as before and a missed wake-up
    costs at most one wait.

    The store may be shared by event loops in different threads, so a waiter
    is resolved on its own loop. Ticket numbers restart once a conversation's
    lock is deleted, so a waiter that outlived its ticket can share a number
    with a newer waiter; each keeps its own registration.
    """

    def __init__(self) -> None:
        """Initialise dictionary of locks."""
        self.conversation_locks: Dict[Text, TicketLock] = {}
        self._waiters: Dict[Text, Dict[int, List[_Waiter]]] = {}
        self._waiters_lock = threading.Lock()
        super().__init__()

    def connect(self, settings: LockStoreSettings) -> None:
        """Accept settings without opening an external connection."""

    def get_lock(self, conversation_id: Text) -> Optional[TicketLock]:
        """Get lock for conversation if it exists."""
        return self.conversation_locks.get(conversation_id)

    def save_lock(self, lock: TicketLock) -> None:
        """Save lock in store."""
        self.conversation_locks[lock.conversation_id] = lock

    def delete_lock(self, conversation_id: Text) -> None:
        """Delete lock for conversation."""
        deleted_lock = self.conversation_locks.pop(conversation_id, None)
        log_deletion(conversation_id, deletion_successful=deleted_lock is not None)

    def finish_serving(self, conversation_id: Text, ticket_number: int) -> None:
        """Finish serving ``ticket_number`` and wake the ticket served next."""
        lock = self.get_lock(conversation_id)
        if lock is None:
            return
        lock.remove_ticket_for(ticket_number)
        self.save_lock(lock)
        if lock.tickets:
            self._wake(conversation_id, lock.now_serving)

    def _wake(self, conversation_id: Text, ticket: int) -> None:
        with self._waiters_lock:
            waiters = list(self._waiters.get(conversation_id, {}).get(ticket, []))
        for loop, future in waiters:
            # A closed loop has no waiter left to wake; its entry is removed
            # when the waiting coroutine unwinds.
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(_resolve, future)

    async def _wait_for_release(
        self, conversation_id: Text, ticket: int, wait_time_in_seconds: float
    ) -> None:
        loop = asyncio.get_running_loop()
        future: asyncio.Future[None] = loop.create_future()
        waiter = (loop, future)
        with self._waiters_lock:
            self._waiters.setdefault(conversation_id, {}).setdefault(ticket, []).append(
                waiter
            )
        # The caller checked the lock without awaiting since, so on one loop
        # no release can slip in before this registration. A release from
        # another thread in that gap is missed and the timeout covers it.
        try:
            # Not wait_for: on Python 3.11 it can swallow a cancel that races
            # a release.
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(wait_time_in_seconds):
                    await future
        finally:
            self._unregister(conversation_id, ticket, waiter)

    def _unregister(self, conversation_id: Text, ticket: int, waiter: _Waiter) -> None:
        with self._waiters_lock:
            tickets = self._waiters.get(conversation_id, {})
            waiters = tickets.get(ticket, [])
            if waiter in waiters:
                waiters.remove(waiter)
            if not waiters:
                tickets.pop(ticket, None)
            if not tickets:
                self._waiters.pop(conversation_id, None)


def _resolve(future: asyncio.Future[None]) -> None:
    if not future.done():
        future.set_result(None)
