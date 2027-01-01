"""Bound one call's wait for a pooled database connection.

SQLAlchemy's ``QueuePool`` has one wait limit for every checkout
(``pool_timeout``, 30 seconds by default). A tracker store call with a
timeout must not wait for a connection longer than the call may still run,
whatever the pool allows. :class:`CallDeadlineQueuePool` is a ``QueuePool``
whose wait limit a caller can lower for the checkouts it makes inside
:func:`pool_wait_limited_to`.

A checkout that finds the pool empty opens a new connection, and a driver
waits for a server that accepts the connection but does not answer without
a limit. :func:`open_within` bounds that wait as well.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Iterator, List, Optional, cast

import structlog
from sqlalchemy.pool import QueuePool

from rasa.api.tracker._exceptions import TrackerStoreTimeout

structlogger = structlog.get_logger(__name__)

_CONNECT_THREAD_NAME = "rasa-tracker-store-connect"

_wait_limit_seconds: ContextVar[Optional[float]] = ContextVar(
    "tracker_store_pool_wait_limit_seconds", default=None
)


class CallDeadlineQueuePool(QueuePool):
    """``QueuePool`` whose wait for a connection a caller can shorten.

    ``QueuePool`` reads ``_timeout`` each time it waits for a connection.
    Here that is the pool's own timeout, or the caller's limit from
    :func:`pool_wait_limited_to` if that is shorter. The pool's timeout
    stays the upper bound, so the limit never lengthens a wait.

    It logs under the logger of ``QueuePool``. SQLAlchemy would otherwise
    name the logger after this class, under ``rasa.``, where it follows
    Rasa's log level instead of the libraries' (``LOG_LEVEL_LIBRARIES``). A
    pool logs the connection it invalidates, connection settings included.
    """

    _sqla_logger_namespace = "sqlalchemy.pool.impl.QueuePool"

    _pool_timeout: float

    @property
    def _timeout(self) -> float:
        limit = _wait_limit_seconds.get()
        if limit is None:
            return self._pool_timeout
        return min(self._pool_timeout, limit)

    @_timeout.setter
    def _timeout(self, timeout: float) -> None:
        self._pool_timeout = timeout

    def recreate(self) -> CallDeadlineQueuePool:
        """Return a new pool with this pool's settings.

        ``QueuePool.recreate`` passes ``_timeout`` on. Read inside
        :func:`pool_wait_limited_to`, that is the caller's limit, which the
        new pool would then keep for every checkout. The new pool gets the
        pool's own timeout instead.
        """
        with pool_wait_limited_to(None):
            return cast(CallDeadlineQueuePool, super().recreate())


@contextmanager
def pool_wait_limited_to(seconds: Optional[float]) -> Iterator[None]:
    """Limit the wait of the checkouts made inside by this thread or task.

    Only a :class:`CallDeadlineQueuePool` honours the limit. A checkout that
    waits longer raises ``sqlalchemy.exc.TimeoutError``, as it does at the
    pool's own timeout.

    Args:
        seconds: The longest wait for a connection. ``None`` sets no limit.
    """
    token = _wait_limit_seconds.set(seconds)
    try:
        yield
    finally:
        _wait_limit_seconds.reset(token)


def open_within(connect: Callable[[], Any], seconds: float) -> Any:
    """Return the DBAPI connection ``connect`` opens, waiting ``seconds`` at most.

    ``connect`` runs on a thread of its own. If it has not returned in time,
    the caller stops waiting and the attempt is left behind: a connection
    it still opens is closed at once, and an error it ends with is dropped.
    Nothing ran on that connection, so the caller may return while the
    attempt is still going on. ``connect`` must end by itself at some point
    (a driver connect timeout), or its thread stays for good.

    Args:
        connect: Opens a DBAPI connection. Blocks.
        seconds: The longest wait for the connection.

    Raises:
        TrackerStoreTimeout: If the connection was not open in time.
        Exception: What ``connect`` raised in time.
    """
    attempt = _ConnectAttempt(connect)
    threading.Thread(target=attempt.run, name=_CONNECT_THREAD_NAME, daemon=True).start()
    return attempt.result_within(seconds)


class _ConnectAttempt:
    """One attempt to open a connection, which its caller may stop waiting for."""

    def __init__(self, connect: Callable[[], Any]) -> None:
        self._connect = connect
        self._lock = threading.Lock()
        self._ended = threading.Event()
        self._given_up = False
        self._connections: List[Any] = []
        self._error: Optional[Exception] = None

    def run(self) -> None:
        """Open the connection, and close it if nobody waits for it any more."""
        connection = None
        error: Optional[Exception] = None
        try:
            connection = self._connect()
        except Exception as connect_error:
            # Handed to the waiting caller, which raises it on its thread.
            error = connect_error
        with self._lock:
            given_up = self._given_up
            if not given_up:
                self._error = error
                if error is None:
                    self._connections.append(connection)
                self._ended.set()
        if given_up and error is None:
            _close_unused(connection)

    def result_within(self, seconds: float) -> Any:
        """Return the connection, or stop waiting for it after ``seconds``."""
        self._ended.wait(seconds)
        with self._lock:
            if not self._ended.is_set():
                self._given_up = True
                raise TrackerStoreTimeout(
                    "Tracker store call exceeded its timeout while it opened "
                    "a database connection. No statement was run."
                )
        if self._error is not None:
            raise self._error
        return self._connections[0]


def _close_unused(connection: Any) -> None:
    try:
        connection.close()
    except Exception as error:
        structlogger.debug(
            "tracker_store.pool_wait.close_of_late_connection_failed",
            event_info=(
                "Closing a database connection that was opened after its "
                "call had timed out failed."
            ),
            error_type=type(error).__name__,
        )
