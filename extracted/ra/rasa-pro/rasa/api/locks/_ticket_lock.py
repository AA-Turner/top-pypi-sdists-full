"""Shared ticket lock for every published lock-store version.

Each version publishes ``BaseLockStore`` as this mixin plus that version's
storage port. The version sets ``ticket_lock_type`` and ``lock_error``, so a
breaking payload change does not copy issue, wait, and release.

This module does not import a published version. A host implements
``get_lock``, ``save_lock``, and ``delete_lock``.
"""

from __future__ import annotations

import asyncio
import math
import os
from collections.abc import AsyncGenerator, Iterator
from contextlib import asynccontextmanager, contextmanager
from typing import Any, Text

import structlog

from rasa.core.constants import DEFAULT_LOCK_LIFETIME
from rasa.exceptions import ValidationError as RasaValidationError

structlogger = structlog.get_logger()

_INVALID_TICKET_LOCK_LIFETIME_CODE = (
    "lock_store.get_lock_lifetime.invalid_ticket_lock_lifetime"
)
_INVALID_TICKET_LOCK_WAIT_TIME_CODE = (
    "lock_store.get_lock_wait_time.invalid_ticket_lock_wait_time"
)
_TICKET_LOCK_WAIT_TIME_BELOW_MINIMUM_CODE = (
    "lock_store.get_lock_wait_time.ticket_lock_wait_time_below_minimum"
)
DEFAULT_WAIT_TIME_IN_SECONDS = 1.0
MIN_WAIT_TIME_IN_SECONDS = 0.05


def get_lock_lifetime() -> int:
    """Return conversation ticket lock lifetime in seconds from the environment."""
    raw_value = os.environ.get("TICKET_LOCK_LIFETIME")
    if raw_value is None or raw_value == "":
        return DEFAULT_LOCK_LIFETIME

    try:
        lock_lifetime = int(raw_value)
        if lock_lifetime < 0:
            raise ValueError
    except ValueError as error:
        raise RasaValidationError(
            code=_INVALID_TICKET_LOCK_LIFETIME_CODE,
            event_info=(
                "TICKET_LOCK_LIFETIME must be a non-negative integer (seconds), "
                f"but got '{raw_value}'."
            ),
        ) from error

    return lock_lifetime or DEFAULT_LOCK_LIFETIME


LOCK_LIFETIME = get_lock_lifetime()


def get_lock_wait_time() -> float:
    """Return how long a queued ticket waits before checking the lock again.

    Read from ``TICKET_LOCK_WAIT_TIME`` in seconds. Redis stores poll at this
    interval. The in-memory store is woken on release and uses it only as a
    fallback, for example when the holder's ticket expires.

    A value that is not a positive finite number falls back to
    ``DEFAULT_WAIT_TIME_IN_SECONDS`` and a value below
    ``MIN_WAIT_TIME_IN_SECONDS`` is raised to it. Both log a warning instead
    of stopping the server: a short interval costs Redis round trips on every
    queued message without making the hand-over noticeably faster.
    """
    raw_value = os.environ.get("TICKET_LOCK_WAIT_TIME")
    if raw_value is None or raw_value == "":
        return DEFAULT_WAIT_TIME_IN_SECONDS

    try:
        wait_time = float(raw_value)
    except ValueError:
        wait_time = math.nan

    if not math.isfinite(wait_time) or wait_time <= 0:
        structlogger.warning(
            _INVALID_TICKET_LOCK_WAIT_TIME_CODE,
            event_info=(
                "TICKET_LOCK_WAIT_TIME must be a positive number (seconds), "
                f"but got '{raw_value}'. Using the default of "
                f"{DEFAULT_WAIT_TIME_IN_SECONDS} seconds."
            ),
        )
        return DEFAULT_WAIT_TIME_IN_SECONDS

    if wait_time < MIN_WAIT_TIME_IN_SECONDS:
        structlogger.warning(
            _TICKET_LOCK_WAIT_TIME_BELOW_MINIMUM_CODE,
            event_info=(
                f"TICKET_LOCK_WAIT_TIME is {wait_time} seconds, which is below "
                f"the minimum of {MIN_WAIT_TIME_IN_SECONDS} seconds. Using "
                f"{MIN_WAIT_TIME_IN_SECONDS} seconds."
            ),
        )
        return MIN_WAIT_TIME_IN_SECONDS

    return wait_time


LOCK_WAIT_TIME = get_lock_wait_time()


@contextmanager
def raising_as_lock_error(lock_error: type[Exception]) -> Iterator[None]:
    """Turn any error while acquiring a lock into ``lock_error``.

    A ``lock_error`` passes through unchanged, so its message is not wrapped
    twice; any other error becomes its cause.
    """
    try:
        yield
    except lock_error:
        raise
    except Exception as error:
        raise lock_error(f"Error while acquiring lock. Error:\n{error}") from error


def log_deletion(conversation_id: Text, deletion_successful: bool) -> None:
    """Log whether a stored lock was removed."""
    if deletion_successful:
        structlogger.debug(
            "lock_store._deleted_lock_for_conversation",
            event_info=f"Deleted lock for conversation '{conversation_id}'.",
        )
    else:
        structlogger.debug(
            "lock_store._failed_to_delete_lock_for_conversation",
            event_info=f"Could not delete lock for conversation '{conversation_id}'.",
        )


class TicketLockMixin:
    """Issue, wait for, and release conversation tickets.

    ``ticket_lock_type`` is constructed with a conversation id.
    ``lock_error`` is raised when a ticket cannot be acquired.
    Both are supplied by the version that owns the payload.
    """

    ticket_lock_type: type
    lock_error: type[Exception]

    def create_lock(self, conversation_id: Text) -> Any:
        """Create a new ticket lock for ``conversation_id``."""
        return self.ticket_lock_type(conversation_id)

    def issue_ticket(
        self, conversation_id: Text, lock_lifetime: float = LOCK_LIFETIME
    ) -> int:
        """Issue a new ticket with ``lock_lifetime`` for ``conversation_id``."""
        structlogger.debug(
            "lock_store.issue_ticket",
            event_info=f"Issuing ticket for conversation '{conversation_id}'.",
        )
        with raising_as_lock_error(self.lock_error):
            lock = self.get_or_create_lock(conversation_id)
            ticket = lock.issue_ticket(lock_lifetime)
            self.save_lock(lock)  # type: ignore[attr-defined]
            return ticket

    @asynccontextmanager
    async def lock(
        self,
        conversation_id: Text,
        lock_lifetime: float = LOCK_LIFETIME,
        wait_time_in_seconds: float = LOCK_WAIT_TIME,
    ) -> AsyncGenerator[Any, None]:
        """Acquire a lock with lifetime ``lock_lifetime`` for ``conversation_id``."""
        ticket = self.issue_ticket(conversation_id, lock_lifetime)
        body_succeeded = False
        try:
            yield await self._acquire_lock(
                conversation_id, ticket, wait_time_in_seconds
            )
            body_succeeded = True
        finally:
            if body_succeeded:
                self.cleanup(conversation_id, ticket)
            else:
                self._cleanup_without_masking(conversation_id, ticket)

    def _cleanup_without_masking(self, conversation_id: Text, ticket: int) -> None:
        """Release ``ticket`` while an exception is already propagating.

        A cleanup failure is logged rather than raised, so the caller sees the
        original exception. The ticket then expires after its lifetime.
        """
        try:
            self.cleanup(conversation_id, ticket)
        except Exception:
            structlogger.exception(
                "lock_store.cleanup_failed_after_error",
                event_info=(
                    "Could not release a conversation ticket after an error. "
                    "The ticket expires after its lifetime."
                ),
            )

    async def _acquire_lock(
        self, conversation_id: Text, ticket: int, wait_time_in_seconds: float
    ) -> Any:
        structlogger.debug(
            "lock_store._acquiring_lock_for_conversation",
            event_info=f"Acquiring lock for conversation '{conversation_id}'.",
        )
        while True:
            lock = self.get_lock(conversation_id)  # type: ignore[attr-defined]
            if not lock:
                break

            if self._ticket_is_gone(lock, ticket):
                raise self.lock_error(
                    f"Ticket {ticket} for conversation_id '{conversation_id}' "
                    f"expired or was lost before it was served."
                )

            if not lock.is_locked(ticket):
                structlogger.debug(
                    "lock_store._acquired_lock_for_conversation",
                    event_info=f"Acquired lock for conversation '{conversation_id}'.",
                )
                return lock

            items_before_this = ticket - (lock.now_serving or 0)
            structlogger.debug(
                "lock_store._retrying_lock_acquisition",
                event_info=(
                    f"Failed to acquire lock for conversation ID '{conversation_id}' "
                    f"because {items_before_this} other item(s) for this "
                    f"conversation ID have to be finished processing first. "
                    f"Retrying in {wait_time_in_seconds} seconds ..."
                ),
            )

            await self._wait_for_release(conversation_id, ticket, wait_time_in_seconds)
            self.update_lock(conversation_id)

        raise self.lock_error(
            f"Could not acquire lock for conversation_id '{conversation_id}'."
        )

    def _ticket_is_gone(self, lock: Any, ticket: int) -> bool:
        """Return whether ``ticket`` can no longer be served from ``lock``.

        The default never gives up early: the waiter keeps polling until the
        lock is empty. A store whose tickets cannot reappear once gone may
        return True so the waiter fails right away.
        """
        return False

    async def _wait_for_release(
        self, conversation_id: Text, ticket: int, wait_time_in_seconds: float
    ) -> None:
        """Wait before ``ticket`` checks the lock again.

        A store that can tell when ``ticket`` is next in line may return early.
        Returning late is not allowed: the wait time also bounds how long an
        expired ticket blocks the queue.
        """
        await asyncio.sleep(wait_time_in_seconds)

    def update_lock(self, conversation_id: Text) -> None:
        """Fetch a lock, remove expired tickets, and save it."""
        lock = self.get_lock(conversation_id)  # type: ignore[attr-defined]
        if lock:
            lock.remove_expired_tickets()
            self.save_lock(lock)  # type: ignore[attr-defined]

    def get_or_create_lock(self, conversation_id: Text) -> Any:
        """Fetch an existing lock or create one if it does not exist."""
        existing = self.get_lock(conversation_id)  # type: ignore[attr-defined]
        return existing or self.create_lock(conversation_id)

    def is_someone_waiting(self, conversation_id: Text) -> bool:
        """Return whether someone is waiting for this conversation lock."""
        lock = self.get_lock(conversation_id)  # type: ignore[attr-defined]
        return lock.is_someone_waiting() if lock else False

    def finish_serving(self, conversation_id: Text, ticket_number: int) -> None:
        """Finish serving ``ticket_number`` for ``conversation_id``."""
        lock = self.get_lock(conversation_id)  # type: ignore[attr-defined]
        if lock:
            lock.remove_ticket_for(ticket_number)
            self.save_lock(lock)  # type: ignore[attr-defined]

    def cleanup(self, conversation_id: Text, ticket_number: int) -> None:
        """Remove the lock if no ticket is waiting."""
        self.finish_serving(conversation_id, ticket_number)
        if not self.is_someone_waiting(conversation_id):
            self.delete_lock(conversation_id)  # type: ignore[attr-defined]
