"""Error classification and store rebuilds shared by the tracker store retry wrappers.

``AuthRetryTrackerStore`` (CALM) and ``CredentialRetryTrackerStore`` (Mantle)
refresh credentials and rebuild their store after a failed call. This module
decides which errors skip that rebuild, and runs a rebuild in a worker thread,
one at a time per wrapper.

An error skips the rebuild in two cases. It says that the server is slow while
the connection and the credentials work (``_SLOW_SERVER_ERROR_PATHS``, SQLite
lock contention): a rebuild does not make a slow database faster, and adds
connection load to it. Or it says that the store cannot take a value the call
gave it (``is_invalid_value_error``). The wrappers re-raise both at once.
Every other error rebuilds the store with fresh settings, then retries. That
includes every timeout that can mean "cannot connect", because a rotated URL,
endpoint or client certificate shows up as one, and only a rebuild picks up
the new settings.

Where a driver raises one type for both cases, the error rebuilds. redis-py
raises ``redis.exceptions.TimeoutError`` for a connect timeout and for a read
timeout. A builtin ``TimeoutError`` carries no origin at all. A MySQL
statement timeout is a plain ``OperationalError``. pymongo is the exception:
it raises ``NetworkTimeout`` also when a new connection to an already selected
server times out, and that skips the rebuild, because a server that stays
unreachable ends in ``ServerSelectionTimeoutError``, which rebuilds.

SQLite raises ``sqlite3.OperationalError`` for every failure. One that says
another connection holds the lock skips the rebuild: the call already waited
for SQLite's busy timeout, and a rebuilt store waits for the same lock. The
result code decides, without its extended bits. An error that carries no
result code is classified by its message.

A ``ValueError`` is the second case. psycopg2 raises a plain one for a
conversation ID with a NUL byte, before it sends the statement, and the same
ID fails the same way on a rebuilt store. Conversation IDs come from clients,
so a rebuild per such call would let any client make the server replace its
connection pool as often as it likes. The drivers report an unreachable
server or refused credentials with their own error types, not with a
``ValueError``.

A custom store that wants its own timeout to skip the rebuild raises
``TrackerStoreTimeout`` or a subclass of it.
"""

from __future__ import annotations

import asyncio
import functools
import importlib
import math
import os
import time
from typing import (
    Any,
    Awaitable,
    Callable,
    Generic,
    List,
    Optional,
    Tuple,
    Type,
    TypeVar,
)

import structlog

from rasa.api.locks import _ticket_lock
from rasa.api.tracker._exceptions import TrackerStoreTimeout
from rasa.api.tracker._storage_context import startup_retries_until
from rasa.core.constants import (
    DEFAULT_TRACKER_STORE_REBUILD_TIMEOUT_SECONDS,
    TRACKER_STORE_REBUILD_TIMEOUT_ENV_NAME,
)

structlogger = structlog.get_logger(__name__)

StoreT = TypeVar("StoreT")

# Least time between the starts of two rebuilds of one wrapper. A database
# that refuses connections fails a rebuild within milliseconds; without the
# interval the rebuilds run back to back, and each one resolves the secrets
# and builds a store.
MIN_REBUILD_INTERVAL_SECONDS = 1.0

# Share of the conversation lock's lifetime that one call may spend on failed
# attempts and on waiting for rebuilds. The SQL store limits one statement to
# the same share, so an attempt that starts just before the budget ends still
# finishes within the lifetime.
RETRY_BUDGET_SHARE_OF_LOCK_LIFETIME = 0.5

# Driver exception types that mean "the server is slow, the connection and the
# credentials work", by import path. Drivers that are not installed are skipped.
_SLOW_SERVER_ERROR_PATHS = (
    # Pool checkout timed out (``pool_timeout``).
    ("sqlalchemy.exc", "TimeoutError"),
    # ``statement_timeout`` or ``pg_cancel_backend``; base of ``QueryCanceled``.
    ("psycopg2.extensions", "QueryCanceledError"),
    ("psycopg.errors", "QueryCanceled"),
    ("pymongo.errors", "ExecutionTimeout"),
    ("pymongo.errors", "NetworkTimeout"),
    ("pymongo.errors", "WTimeoutError"),
    ("botocore.exceptions", "ReadTimeoutError"),
)

# ``SQLITE_BUSY`` and ``SQLITE_LOCKED``. Extended result codes such as
# ``SQLITE_BUSY_SNAPSHOT`` keep the primary code in their low byte.
_SQLITE_LOCK_RESULT_CODES = (5, 6)
_SQLITE_PRIMARY_RESULT_CODE_MASK = 0xFF
# "database is locked", "database table is locked", "database schema is locked".
_SQLITE_LOCK_MESSAGE = "is locked"

# Driver timeouts that mean "cannot connect", or that the driver also raises
# for it. They rebuild like any error that is not listed. They are listed so
# that one of them decides before a slow-server error it wraps.
_CANNOT_CONNECT_ERROR_PATHS = (
    ("pymongo.errors", "ServerSelectionTimeoutError"),
    ("botocore.exceptions", "ConnectTimeoutError"),
    # Raised for connect and for read timeouts alike.
    ("redis.exceptions", "TimeoutError"),
)


def is_timeout_error(error: BaseException) -> bool:
    """Return whether ``error`` says the server is slow and skips the rebuild.

    Checks ``error`` and the errors it wraps: SQLAlchemy's ``orig`` (the
    driver error) and explicit ``raise ... from`` causes, outermost first.
    The first error of a listed type decides. An error raised while handling
    a timeout, without ``from``, does not count.
    """
    slow_server_types = _slow_server_error_types()
    cannot_connect_types = _cannot_connect_error_types()
    pending: List[BaseException] = [error]
    seen = set()
    while pending:
        current = pending.pop(0)
        if id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, cannot_connect_types):
            return False
        if isinstance(current, slow_server_types):
            return True
        if _is_sqlite_lock_contention(current):
            return True
        original = getattr(current, "orig", None)
        if isinstance(original, BaseException):
            pending.append(original)
        if current.__cause__ is not None:
            pending.append(current.__cause__)
    return False


def is_invalid_value_error(error: BaseException) -> bool:
    """Return whether ``error`` says the store cannot take a value it was given.

    That is a ``ValueError``, or an error whose ``orig`` is one: SQLAlchemy
    wraps a ``ValueError`` from a bind parameter processor in a
    ``StatementError``, and lets one from the driver's ``execute`` through as
    it is. Other ``raise ... from`` causes do not count, because an error
    about something else can be raised from a ``ValueError``.
    """
    if isinstance(error, ValueError):
        return True
    return isinstance(getattr(error, "orig", None), ValueError)


def _is_sqlite_lock_contention(error: BaseException) -> bool:
    """Return whether ``error`` says another SQLite connection holds the lock."""
    if not isinstance(error, _sqlite_operational_error_types()):
        return False
    result_code = getattr(error, "sqlite_errorcode", None)
    if isinstance(result_code, int):
        primary_code = result_code & _SQLITE_PRIMARY_RESULT_CODE_MASK
        return primary_code in _SQLITE_LOCK_RESULT_CODES
    return _SQLITE_LOCK_MESSAGE in str(error)


@functools.lru_cache(maxsize=1)
def _sqlite_operational_error_types() -> Tuple[Type[BaseException], ...]:
    """Return ``sqlite3.OperationalError``, or nothing on a Python without SQLite."""
    return _installed_types((("sqlite3", "OperationalError"),))


@functools.lru_cache(maxsize=1)
def _slow_server_error_types() -> Tuple[Type[BaseException], ...]:
    """Return the slow-server exception types of the installed drivers."""
    return (TrackerStoreTimeout, *_installed_types(_SLOW_SERVER_ERROR_PATHS))


@functools.lru_cache(maxsize=1)
def _cannot_connect_error_types() -> Tuple[Type[BaseException], ...]:
    """Return the cannot-connect timeout types of the installed drivers."""
    return _installed_types(_CANNOT_CONNECT_ERROR_PATHS)


def _installed_types(
    paths: Tuple[Tuple[str, str], ...],
) -> Tuple[Type[BaseException], ...]:
    types: List[Type[BaseException]] = []
    for module_name, attribute in paths:
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        error_type = getattr(module, attribute, None)
        if isinstance(error_type, type) and issubclass(error_type, BaseException):
            types.append(error_type)
    return tuple(types)


def rebuild_timeout_seconds() -> float:
    """Read how long a failed call waits for a store rebuild.

    Invalid values log a warning and use the default.
    """
    raw = os.environ.get(TRACKER_STORE_REBUILD_TIMEOUT_ENV_NAME)
    if raw is None:
        return DEFAULT_TRACKER_STORE_REBUILD_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        value = math.nan
    if not math.isfinite(value) or value <= 0:
        structlogger.warning(
            "tracker_store_retry.invalid_rebuild_timeout",
            env_var=TRACKER_STORE_REBUILD_TIMEOUT_ENV_NAME,
            default_seconds=DEFAULT_TRACKER_STORE_REBUILD_TIMEOUT_SECONDS,
        )
        return DEFAULT_TRACKER_STORE_REBUILD_TIMEOUT_SECONDS
    return value


def retry_budget_seconds() -> float:
    """Return how long one call may spend on failed attempts and rebuild waits.

    A turn holds the conversation lock while it loads and saves, and the lock
    is not renewed. A call that retries for longer than the lock lives lets
    the next message of the conversation read and save while this one is
    still reconnecting.
    """
    return _ticket_lock.LOCK_LIFETIME * RETRY_BUDGET_SHARE_OF_LOCK_LIFETIME


class StoreRebuild(Generic[StoreT]):
    """Run at most one store rebuild at a time, in a worker thread.

    ``generation`` counts rebuilds that finished. A caller reads it before it
    uses the store and passes it to :meth:`ensure_rebuilt` after a failure. If
    a rebuild finished in between, the caller retries on the new store and
    starts nothing. If one is running, the caller waits for it. Otherwise the
    caller starts one.

    Two rebuilds start at least ``min_interval_seconds`` apart. A rebuild that
    is wanted sooner first waits for the rest of the interval, on the event
    loop and without a lock, so calls on the current store go on. Callers that
    arrive during that wait share the rebuild, and a caller that is cancelled
    does not cancel it. A call waits for at most one rebuild per retry, so the
    interval adds at most ``retries × min_interval_seconds`` to a call, and
    the wait counts towards ``timeout_seconds``.

    A caller waits at most ``timeout_seconds`` for one rebuild, and no longer
    than until the deadline it got from :meth:`call_deadline` before its
    first attempt. The deadline limits the attempts and the waits of one call
    together to ``call_budget_seconds``. A thread cannot be cancelled,
    so the rebuild runs on: ``adopt`` still receives its result, and no other
    rebuild starts while it runs. A build must therefore end, or the wrapper
    never rebuilds again and keeps the credentials that build resolved. The
    build runs inside
    :func:`~rasa.api.tracker._storage_context.startup_retries_until` with
    ``timeout_seconds`` as the limit, which ends the loop in which the SQL
    store with ``login_db`` retries its first connection. A single connection
    attempt ends with the driver's or the operating system's connect timeout.

    A call that fails with ``TrackerStoreClosedError`` met a store that was
    closed, not a broken connection or stale credentials. The wrappers retry
    it only if :meth:`replaces_store_seen_at` says a newer store exists or is
    on the way, and they never start a rebuild for it. Otherwise every call
    that a rebuild cut off would start the next rebuild and close the store
    the other calls had just moved to.
    """

    def __init__(
        self,
        build: Callable[[], StoreT],
        adopt: Callable[[StoreT], None],
        timeout_seconds: float,
        min_interval_seconds: Optional[float] = None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep,
        call_budget_seconds: Optional[float] = None,
    ) -> None:
        """Create the coordinator.

        Args:
            build: Builds or reconnects the store. Runs in a worker thread.
            adopt: Takes the result of ``build`` into use. Runs on the event
                loop, also when no caller waits any more.
            timeout_seconds: How long one caller waits for a rebuild.
            min_interval_seconds: Least time between the starts of two
                rebuilds. ``None`` uses :data:`MIN_REBUILD_INTERVAL_SECONDS`.
            clock: Monotonic clock in seconds.
            sleep: Waits for the given seconds without blocking the loop.
            call_budget_seconds: How long one call may spend on failed
                attempts and rebuild waits. ``None`` uses
                :func:`retry_budget_seconds`.
        """
        self.generation = 0
        self.timeout_seconds = timeout_seconds
        self.min_interval_seconds = (
            MIN_REBUILD_INTERVAL_SECONDS
            if min_interval_seconds is None
            else min_interval_seconds
        )
        self.call_budget_seconds = (
            retry_budget_seconds()
            if call_budget_seconds is None
            else call_budget_seconds
        )
        self._clock = clock
        self._sleep = sleep
        self._last_started_at: Optional[float] = None
        self._build = build
        self._adopt = adopt
        self._running: Optional["asyncio.Task[None]"] = None
        self.last_failed = False

    @property
    def is_running(self) -> bool:
        """Return whether a rebuild is in progress."""
        return self._running is not None

    def replaces_store_seen_at(self, seen_generation: int) -> bool:
        """Return whether the store a caller used is replaced or about to be.

        ``True`` means :meth:`ensure_rebuilt` with the same generation starts
        no rebuild: it returns at once or waits for the one that is running.

        Args:
            seen_generation: ``generation`` as the caller read it before the
                call that failed.
        """
        return self.generation != seen_generation or self.is_running

    def call_deadline(self) -> float:
        """Return when a call that starts now has to stop retrying."""
        return self._clock() + self.call_budget_seconds

    async def ensure_rebuilt(
        self, seen_generation: int, deadline: Optional[float] = None
    ) -> bool:
        """Make sure a rebuild newer than ``seen_generation`` has finished.

        A rebuild is started also when ``deadline`` has passed, so the next
        call finds a new store.

        Args:
            seen_generation: ``generation`` as the caller read it before the
                call that failed.
            deadline: What :meth:`call_deadline` returned before the caller's
                first attempt. ``None`` waits for ``timeout_seconds``.

        Returns:
            ``True`` once a newer store is in use, ``False`` if the wait timed
            out or the deadline passed. The rebuild keeps running then.

        Raises:
            Exception: The error ``build`` raised.
        """
        if self.generation != seen_generation:
            return True
        task = self._running
        if task is None:
            task = asyncio.get_running_loop().create_task(self._run())
            task.add_done_callback(_retrieve_task_error)
            self._running = task
        wait_seconds = self._wait_seconds(deadline)
        if wait_seconds <= 0:
            return False
        done, _ = await asyncio.wait({task}, timeout=wait_seconds)
        if not done:
            return False
        task.result()
        return True

    def _wait_seconds(self, deadline: Optional[float]) -> float:
        """Return how long a caller with ``deadline`` waits for a rebuild."""
        if deadline is None:
            return self.timeout_seconds
        return min(self.timeout_seconds, deadline - self._clock())

    async def _run(self) -> None:
        # Stays set unless the rebuild is adopted, also when it is cancelled.
        self.last_failed = True
        try:
            await self._wait_for_min_interval()
            self._last_started_at = self._clock()
            # ``to_thread`` copies the context, so the build sees the deadline.
            with startup_retries_until(time.monotonic() + self.timeout_seconds):
                store = await asyncio.to_thread(self._build)
            self._adopt(store)
            self.generation += 1
            self.last_failed = False
            self._log_rebuilt(store)
        finally:
            self._running = None

    def _log_rebuilt(self, store: StoreT) -> None:
        """Announce the rebuild, unless the new store did not reach its database.

        A SQL store is built also while its database is down or refuses the
        credentials, and says so in ``reached_database_at_startup``. During
        an outage every rebuild ends that way, about once per second. Stores
        without the attribute are announced.
        """
        if getattr(store, "reached_database_at_startup", True) is False:
            structlogger.debug(
                "tracker_store_retry.rebuilt_without_database",
                generation=self.generation,
            )
            return
        structlogger.info(
            "tracker_store_retry.rebuilt",
            event_info="The tracker store was rebuilt with reloaded credentials.",
            generation=self.generation,
        )

    async def _wait_for_min_interval(self) -> None:
        """Wait until the minimum interval since the last rebuild start is over."""
        if self._last_started_at is None:
            return
        remaining = self._last_started_at + self.min_interval_seconds - self._clock()
        if remaining > 0:
            await self._sleep(remaining)


def _retrieve_task_error(task: "asyncio.Task[Any]") -> None:
    """Mark a rebuild error as seen when every caller stopped waiting.

    Callers that still wait re-raise the error themselves.
    """
    if task.cancelled():
        return
    error = task.exception()
    if error is not None:
        structlogger.debug(
            "tracker_store_retry.rebuild_failed",
            error_type=type(error).__name__,
        )
