from __future__ import annotations

import contextlib
import functools
import itertools
import json
import math
import os
import re
import threading
import time
import weakref
import zlib
from contextvars import ContextVar
from dataclasses import dataclass, replace
from datetime import datetime
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    Generator,
    Iterable,
    Iterator,
    List,
    Optional,
    Set,
    Tuple,
    TypeVar,
    Union,
    cast,
)

import sqlalchemy as sa
import structlog
from jsonpatch import JsonPatchException
from jsonpointer import JsonPointerException
from sqlalchemy.dialects import postgresql

import rasa.shared
from rasa.api._event_id_width import warn_if_event_ids_are_32_bit
from rasa.api._sql_types import EVENT_ID_TYPE
from rasa.api.locks import _ticket_lock
from rasa.api.tracker._exceptions import (
    TrackerStoreClosedError,
    TrackerStoreTimeout,
)
from rasa.api.tracker._offload import ThreadOffloader
from rasa.api.tracker._pool_wait import (
    CallDeadlineQueuePool,
    open_within,
    pool_wait_limited_to,
)
from rasa.api.tracker._serialisation import SerializedTrackerAsText, serialise_event
from rasa.api.tracker._storage_context import (
    call_timeout_is_lifted,
    pending_new_events,
    persisted_event_count,
    require_stored_event_identity,
    slices_at_session_started,
    start_session_after_expiry,
    startup_retry_deadline,
    tracker_slots,
    without_call_timeout,
)
from rasa.api.tracker.v1.base import BaseTrackerStore
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.constants import DEFAULT_SANIC_WORKERS, ENV_SANIC_WORKERS, USER_ID
from rasa.shared.core.constants import ACTION_SESSION_START_NAME
from rasa.shared.core.events import (
    ActionExecuted,
    ConversationInactive,
    DialogueStackUpdated,
    Event,
    SessionStarted,
)
from rasa.shared.core.trackers import (
    DialogueStateTracker,
    get_latest_replay_safe_session_tracker,
)
from rasa.shared.exceptions import RasaException
from rasa.shared.infrastructure.constants import (
    DEFAULT_SQL_TRACKER_STORE_THREADS,
    DEFAULT_SQL_TRACKER_STORE_TIMEOUT_SECONDS,
    POSTGRESQL_MAX_OVERFLOW,
    POSTGRESQL_POOL_PRE_PING,
    POSTGRESQL_POOL_RECYCLE,
    POSTGRESQL_POOL_SIZE,
    POSTGRESQL_POOL_TIMEOUT,
    POSTGRESQL_SCHEMA,
    SQL_SERVICE_NAME,
    SQL_TRACKER_STORE_SSL_MODE_ENV_VAR_NAME,
    SQL_TRACKER_STORE_SSL_ROOT_CERTIFICATE_ENV_VAR_NAME,
    SQL_TRACKER_STORE_THREADS,
    SQL_TRACKER_STORE_TIMEOUT_SECONDS,
)
from rasa.shared.infrastructure.iam.credentials_provider_protocol import (
    IAMCredentialsProviderInput,
    SupportedServiceType,
    create_iam_credentials_provider,
)
from rasa.shared.nlu.constants import INTENT_NAME_KEY

if TYPE_CHECKING:
    from sqlalchemy import Sequence
    from sqlalchemy.engine.base import Connection, Engine
    from sqlalchemy.engine.url import URL
    from sqlalchemy.orm import Query, Session


structlogger = structlog.get_logger(__name__)

NumberT = TypeVar("NumberT", int, float)

# Engines whose `POSTGRESQL_SCHEMA` check passed. A replaced or closed engine is
# a new object (or gone), so the check runs again on the next one. Worker threads
# of `SQL_TRACKER_STORE_THREADS` read and add entries, so access holds the lock.
_ENGINES_WITH_CHECKED_SCHEMA: "weakref.WeakSet[Engine]" = weakref.WeakSet()
_ENGINES_WITH_CHECKED_SCHEMA_LOCK = threading.Lock()

# libpq connection parameters that bound how long a connection may hang.
_LIBPQ_TIMEOUT_QUERY_KEYS = frozenset(
    {
        "connect_timeout",
        "keepalives",
        "keepalives_idle",
        "keepalives_interval",
        "keepalives_count",
        "tcp_user_timeout",
    }
)

# `pool_recycle` value with which SQLAlchemy never replaces a connection by age.
_POOL_RECYCLE_DISABLED = -1

# Values of `SQL_POOL_PRE_PING`, compared in lower case.
_PRE_PING_ON_VALUES = ("true", "1")
_PRE_PING_OFF_VALUES = ("false", "0")

# Name of every SQLAlchemy PostgreSQL dialect, whichever driver it uses.
_POSTGRESQL_DIALECT_NAME = "postgresql"

# default values of PostgreSQL pool size and max overflow
POSTGRESQL_DEFAULT_MAX_OVERFLOW = 100
POSTGRESQL_DEFAULT_POOL_SIZE = 50

# Maximum number of session-boundary fetches attempted (newest first) before
# falling back to a single full-history fetch.
_MAX_SESSION_BOUNDARY_ATTEMPTS = 3

# Serves the latest-session read: the session-boundary lookup and the event
# fetch from that boundary both filter on ``sender_id`` and walk ``id`` in order.
# PostgreSQL only. MySQL (InnoDB) and SQLite append the primary key to every
# secondary index, so the ``sender_id`` index already is this index there. It was
# never measured on Oracle or SQL Server, so they do not get it for now.
SENDER_ID_ID_INDEX_NAME = "events_sender_id_id_idx"
_SENDER_ID_ID_INDEX_DIALECT = _POSTGRESQL_DIALECT_NAME
_SENDER_ID_ID_INDEX_COLUMNS = ["sender_id", "id"]
_SENDER_ID_ID_INDEX_TRANSACTION_NOTE = (
    "CREATE INDEX CONCURRENTLY cannot run inside a transaction block. Run the "
    "statement on its own, not through a migration tool that wraps it in a "
    "transaction and not with 'psql -1'."
)
_SENDER_ID_ID_INDEX_RETRY_NOTE = (
    "A build that fails or is cancelled leaves an invalid index named "
    f"{SENDER_ID_ID_INDEX_NAME}. IF NOT EXISTS then makes a retry do nothing. "
    "Drop that index first, then run the statement in 'ddl' again. The next "
    "start-up logs the drop statement in 'drop_ddl'."
)
# Finds the indexes that can serve the latest-session read, with their validity.
# ``indkey`` holds 0 for an expression, so the joins on ``pg_attribute`` drop
# expression indexes. ``indoption`` sets bit 1 for DESC and bit 2 for NULLS
# FIRST: 0 is ASC NULLS LAST and 3 is DESC NULLS FIRST.
_SENDER_ID_ID_INDEXES_QUERY = (
    "SELECT index_class.relname, index_entry.indisvalid "
    "FROM pg_catalog.pg_index AS index_entry "
    "JOIN pg_catalog.pg_class AS index_class "
    "ON index_class.oid = index_entry.indexrelid "
    "JOIN pg_catalog.pg_am AS access_method "
    "ON access_method.oid = index_class.relam "
    "JOIN pg_catalog.pg_class AS table_class "
    "ON table_class.oid = index_entry.indrelid "
    "JOIN pg_catalog.pg_namespace AS table_namespace "
    "ON table_namespace.oid = table_class.relnamespace "
    "JOIN pg_catalog.pg_attribute AS first_column "
    "ON first_column.attrelid = table_class.oid "
    "AND first_column.attnum = index_entry.indkey[0] "
    "JOIN pg_catalog.pg_attribute AS second_column "
    "ON second_column.attrelid = table_class.oid "
    "AND second_column.attnum = index_entry.indkey[1] "
    "WHERE table_class.relname = :table_name "
    "AND table_namespace.nspname = COALESCE(:schema_name, current_schema()) "
    "AND access_method.amname = 'btree' "
    "AND index_entry.indpred IS NULL "
    "AND index_entry.indnkeyatts >= 2 "
    "AND first_column.attname = :first_column "
    "AND second_column.attname = :second_column "
    "AND index_entry.indoption[1] IN (0, 3)"
)
# Finds the indexes on the table that a CREATE INDEX is building right now.
# Their ``indisvalid`` is false until the build finishes, like a failed build's.
# The view lists every database, and OIDs are only unique within one. A role
# without ``pg_read_all_stats`` sees NULL ids for other roles' builds, so the
# joins drop them and the query finds nothing.
_SENDER_ID_ID_INDEXES_BEING_BUILT_QUERY = (
    "SELECT index_class.relname "
    "FROM pg_catalog.pg_stat_progress_create_index AS progress "
    "JOIN pg_catalog.pg_class AS index_class "
    "ON index_class.oid = progress.index_relid "
    "JOIN pg_catalog.pg_class AS table_class "
    "ON table_class.oid = progress.relid "
    "JOIN pg_catalog.pg_namespace AS table_namespace "
    "ON table_namespace.oid = table_class.relnamespace "
    "WHERE progress.datid = (SELECT oid FROM pg_catalog.pg_database "
    "WHERE datname = current_database()) "
    "AND table_class.relname = :table_name "
    "AND table_namespace.nspname = COALESCE(:schema_name, current_schema())"
)

# Drivers that switch to autocommit with a client-side flag. psycopg2 sends
# BEGIN and ROLLBACK as their own round trips, which a read does not need.
# Other drivers (MySQLdb, cx_Oracle) send SQL to switch, which costs more.
_AUTOCOMMIT_READ_DRIVERS = ("psycopg2", "psycopg", "pysqlite")

# Key of the PostgreSQL advisory lock held while the tables are created. A
# CRC, not ``hash()``: Python salts ``hash()`` of a string per process, so
# each Sanic worker would take a different lock. The modulo keeps the key in
# PostgreSQL's integer range and non-negative.
_CREATE_TABLES_ADVISORY_LOCK_ID = zlib.crc32(b"events") % (2**31)

# ``event_info`` of ``sql_tracker_store.create_tables_failed``. The store is
# rebuilt on every reconnect, so during an outage the line repeats; the second
# text says that the database was not reached, not that a table is at fault.
_CREATE_TABLES_FAILED_INFO = "Could not create tables"
_CREATE_TABLES_UNREACHED_INFO = (
    "Could not reach the database to check or create the tables"
)

_OFFLOAD_THREAD_NAME_PREFIX = "rasa-sql-tracker-store"

# SQLite lets one connection write at a time. A second writer waits for the
# file lock and fails with "database is locked" after the driver's busy
# timeout (5 seconds by default); on one thread it waits in the queue instead.
_SQLITE_DIALECT_NAME = "sqlite"
_SQLITE_THREAD_COUNT = 1

_MIN_OFFLOAD_THREAD_COUNT = 1
# Where the thread count of a store comes from; logged as ``threads_source``
# at start-up.
_THREADS_SOURCE_DEFAULT = "default"
_THREADS_SOURCE_CONFIGURED = "configured"
_THREADS_SOURCE_INVALID_VALUE = "invalid_value"
_THREADS_SOURCE_DEFAULT_CAPPED_AT_POOL = "default_capped_at_pool"
_THREADS_SOURCE_REDUCED_FOR_SQLITE = "reduced_for_sqlite"
# Where the call timeout of a store comes from; logged as
# ``timeout_source`` at start-up.
_TIMEOUT_SOURCE_DEFAULT = "default"
_TIMEOUT_SOURCE_CONFIGURED = "configured"
_TIMEOUT_SOURCE_DISABLED = "disabled"
_TIMEOUT_SOURCE_NO_STATEMENT_TIMEOUT = "no_statement_timeout"
_TIMEOUT_SOURCE_REDUCED_FOR_LOCK_LIFETIME = "reduced_for_lock_lifetime"
# The value of ``SQL_TRACKER_STORE_TIMEOUT_SECONDS`` that turns the timeout off.
_TIMEOUT_DISABLED = 0.0
# The largest timeout in relation to the conversation lock's lifetime. A call
# with several statements can run for just under twice its timeout, which is
# then the lifetime. A larger timeout is replaced by this share.
_TIMEOUT_SHARE_OF_LOCK_LIFETIME = 0.5
# How long past its timeout a call still waits for a pooled connection. The
# pool's error then arrives after the timeout and is reported as one. A
# connection that arrives in this margin runs no statement, because
# ``before_cursor_execute`` stops it, so the margin does not lengthen the
# "just under twice the timeout" a call can run, for timeouts above it.
_POOL_WAIT_MARGIN_SECONDS = 0.5

# The drivers that connect through libpq, which takes the ``options`` the
# statement timeout is sent in, and a ``connect_timeout``.
_LIBPQ_DRIVERS = ("psycopg2", "psycopg")
# libpq does not let ``connect_timeout`` be shorter than this.
_MIN_LIBPQ_CONNECT_TIMEOUT_SECONDS = 2
# How a connection finds out that its server is gone. A keepalive probe goes
# out after half the call timeout without traffic, and this many unanswered
# probes spread over the other half end the connection.
_KEEPALIVE_SHARE_OF_TIMEOUT = 0.5
_KEEPALIVE_COUNT = 3
_MIN_KEEPALIVE_SECONDS = 1
_TCP_USER_TIMEOUT_PARAMETER = "tcp_user_timeout"
# The first libpq that knows ``tcp_user_timeout``. An older one refuses a
# connection that sets it.
_MIN_LIBPQ_VERSION_FOR_TCP_USER_TIMEOUT = 120000
# A setting of ``statement_timeout`` in the libpq ``options``: ``-c name=value``
# (the space after ``-c`` is optional) or ``--name=value``. PostgreSQL reads a
# dash in the name as an underscore and ignores the case of the name.
_STATEMENT_TIMEOUT_SETTING = re.compile(
    r"(?:-c\s*|--)statement[-_]timeout\s*=", re.IGNORECASE
)
_MIN_STATEMENT_TIMEOUT_MILLISECONDS = 1
# SQLSTATE of ``query_canceled``: PostgreSQL ended the statement, at a
# statement timeout or on a cancel request (``pg_cancel_backend``).
_QUERY_CANCELED_SQLSTATE = "57014"
# ``SET LOCAL`` lasts until the transaction ends, so the connection returns
# to the pool with the timeout it was opened with.
_LIFT_STATEMENT_TIMEOUT_FOR_TRANSACTION = "SET LOCAL statement_timeout = 0"
_LIFT_STATEMENT_TIMEOUT_FOR_SESSION = "SET statement_timeout = 0"
_RESTORE_STATEMENT_TIMEOUT_OF_SESSION = "RESET statement_timeout"
# The session's ``statement_timeout`` in milliseconds, without a unit, which
# ``SHOW statement_timeout`` would add.
_APPLIED_STATEMENT_TIMEOUT_QUERY = (
    "SELECT setting FROM pg_catalog.pg_settings WHERE name = 'statement_timeout'"
)

_NOT_CONNECTED_MESSAGE = (
    "The SQL tracker store is not connected: it was closed, or 'connect' has "
    "not run yet. The call was not run: nothing was read or written."
)

T = TypeVar("T")


@dataclass(frozen=True)
class _DatabaseCall:
    """What one offloaded store call needs from the store when it starts.

    The session factory is taken on the event loop when the call is
    submitted, so a call that is still running when ``close()`` or a
    reconnect replaces the store's engine keeps the engine it started with.
    A call with a timeout also carries its deadline, which starts when the
    call is submitted.
    """

    session_factory: Callable[[], "Session"]
    timeout: Optional[float] = None
    # On the clock of ``_monotonic``. Set when the call has a timeout.
    deadline: Optional[float] = None
    # Whether the call is made while a message is handled, outside
    # ``without_call_timeout``. Such a call reports a statement the database
    # ended as a timeout, also when the store has no timeout of its own.
    is_request_path: bool = False

    @classmethod
    def starting_now(
        cls,
        session_factory: Callable[[], "Session"],
        timeout: Optional[float],
        is_request_path: bool = False,
    ) -> "_DatabaseCall":
        """Return a call whose timeout, if it has one, starts now."""
        deadline = None if timeout is None else _monotonic() + timeout
        return cls(session_factory, timeout, deadline, is_request_path)

    def seconds_left(self) -> Optional[float]:
        """Return how long the call may still run, or ``None`` without a timeout."""
        if self.deadline is None:
            return None
        return max(0.0, self.deadline - _monotonic())

    def stop_if_timed_out(self) -> None:
        """Stop the call before its next step if its timeout has passed.

        Raises:
            TrackerStoreTimeout: If the timeout has passed.
        """
        seconds_left = self.seconds_left()
        if seconds_left is not None and seconds_left <= 0:
            raise TrackerStoreTimeout(
                f"Tracker store call exceeded its timeout of {self.timeout} "
                "seconds and stopped before its next statement."
            )


_monotonic = time.monotonic

_current_database_call: ContextVar[Optional[_DatabaseCall]] = ContextVar(
    "sql_tracker_store_database_call", default=None
)


def _run_as_database_call(database_call: _DatabaseCall, call: Callable[[], T]) -> T:
    """Run ``call`` with ``database_call`` bound for :meth:`session_scope`.

    A call with a timeout does not start once its timeout has passed. The
    offloader abandons a call that waits for a worker thread that long, so
    this check only catches a call that got its thread right at the timeout.
    The call waits for a pooled connection until
    :data:`_POOL_WAIT_MARGIN_SECONDS` after its timeout at most, or until
    the pool's own timeout if that comes first.

    A request-path call reports a statement that PostgreSQL ended (SQLSTATE
    ``57014``) as a timeout, whoever set the statement timeout: the store,
    the ``options`` of the URL, or the database role. PostgreSQL uses the
    same SQLSTATE for a statement an administrator cancels with
    ``pg_cancel_backend``, so that is reported as a timeout too.

    Raises:
        TrackerStoreTimeout: If the call has a timeout and it passed before
            the call started; or the pool had no connection for the call
            until it had passed (the pool's error is the ``__cause__``); or
            the call is a request-path call and PostgreSQL ended a statement
            of it (the driver's error is the ``__cause__``); or the driver
            reported the connection as lost after the timeout had passed,
            for example when the kernel gave up on a server that no longer
            answers (the driver's error is the ``__cause__``). Every other
            error of ``call`` is raised as it is, also after the timeout. A
            lost connection before the timeout keeps the driver's error, so
            the wrappers around the store reconnect and retry.
    """
    token = _current_database_call.set(database_call)
    try:
        database_call.stop_if_timed_out()
        seconds_left = database_call.seconds_left()
        wait_limit = None
        if seconds_left is not None:
            wait_limit = seconds_left + _POOL_WAIT_MARGIN_SECONDS
        with pool_wait_limited_to(wait_limit):
            return call()
    except sa.exc.TimeoutError as error:
        if database_call.seconds_left() != 0:
            raise
        raise TrackerStoreTimeout(
            "Tracker store call exceeded its timeout while it waited for a "
            "database connection from the pool."
        ) from error
    except sa.exc.DBAPIError as error:
        if database_call.is_request_path and _is_query_canceled(error):
            raise TrackerStoreTimeout(
                "The database ended a statement of the tracker store call, at "
                "its statement timeout or on a cancel request."
            ) from error
        if error.connection_invalidated and database_call.seconds_left() == 0:
            raise TrackerStoreTimeout(
                "Tracker store call exceeded its timeout, and its database "
                "connection was lost."
            ) from error
        raise
    finally:
        _current_database_call.reset(token)


def _is_query_canceled(error: sa.exc.DBAPIError) -> bool:
    """Return whether PostgreSQL ended the statement (SQLSTATE ``57014``).

    psycopg2 has the SQLSTATE in ``pgcode``, psycopg in ``sqlstate``.
    """
    driver_error = error.orig
    sqlstate = getattr(driver_error, "pgcode", None) or getattr(
        driver_error, "sqlstate", None
    )
    return sqlstate == _QUERY_CANCELED_SQLSTATE


def _restore_isolation_level(connection: "Connection") -> None:
    """Undo the autocommit of a read before its connection returns to the pool.

    SQLAlchemy restores the isolation level at check-in, but an error there
    loses the pool slot for good (seen with SQLAlchemy 2.0.58). With psycopg2
    the restore is a round trip, so it fails when the server ended the session
    after the last statement of the read, and a few such disconnects use up
    the pool. Restoring here first leaves SQLAlchemy's own restore a no-op. If
    it fails here, the connection is invalidated, which returns its slot. The
    read has its rows by then, so the error is not raised.

    Args:
        connection: The connection of a read-only session that was switched
            to autocommit.
    """
    if connection.closed or connection.invalidated:
        return
    try:
        connection.dialect.reset_isolation_level(connection.connection.dbapi_connection)
    except Exception as error:
        # Any error left to SQLAlchemy's check-in loses the pool slot, so
        # none may pass. Driver errors do not share a base class.
        structlogger.warning(
            "sql_tracker_store.read_connection_invalidated",
            event_info=(
                "Could not restore the isolation level of a database "
                "connection after a read. The connection is discarded and "
                "replaced."
            ),
            error_type=type(error).__name__,
        )
        connection.invalidate(error)


def _offload_thread_count_and_source() -> Tuple[int, str]:
    """Return the thread count from the environment and its ``_THREADS_SOURCE_*``.

    Unset or empty gives :data:`DEFAULT_SQL_TRACKER_STORE_THREADS`. An invalid
    value is replaced by the minimum of 1, not by the default.
    """
    raw_value = os.environ.get(SQL_TRACKER_STORE_THREADS, "").strip()
    if not raw_value:
        return DEFAULT_SQL_TRACKER_STORE_THREADS, _THREADS_SOURCE_DEFAULT
    try:
        thread_count = int(raw_value)
    except ValueError:
        thread_count = 0
    if thread_count < _MIN_OFFLOAD_THREAD_COUNT:
        structlogger.warning(
            "sql_tracker_store.offload.invalid_thread_count",
            event_info=(
                f"'{SQL_TRACKER_STORE_THREADS}' is set to '{raw_value}', but must "
                f"be an integer of at least {_MIN_OFFLOAD_THREAD_COUNT}. The "
                f"minimum of {_MIN_OFFLOAD_THREAD_COUNT} is used."
            ),
            value=raw_value,
            threads=_MIN_OFFLOAD_THREAD_COUNT,
        )
        return _MIN_OFFLOAD_THREAD_COUNT, _THREADS_SOURCE_INVALID_VALUE
    return thread_count, _THREADS_SOURCE_CONFIGURED


def _pool_capacity(
    pool_size: Optional[int], max_overflow: Optional[int]
) -> Optional[int]:
    """Return pool size plus max overflow, or ``None`` for a pool without a limit.

    A pool has no limit with a pool size of 0, a negative max overflow, or a
    missing setting.
    """
    if pool_size is None or max_overflow is None:
        return None
    if pool_size == 0 or max_overflow < 0:
        return None
    return pool_size + max_overflow


def _effective_thread_count(
    thread_count: int,
    threads_source: str,
    pool_capacity: Optional[int],
    is_sqlite: bool,
) -> Tuple[int, str]:
    """Return the thread count the store uses and its ``_THREADS_SOURCE_*``.

    SQLite gets :data:`_SQLITE_THREAD_COUNT`. Otherwise the default is lowered
    to the pool capacity, so a deployment with a small pool gets no threads
    that only wait for a connection. A configured count is kept; the store
    warns about it.
    """
    if is_sqlite and thread_count > _SQLITE_THREAD_COUNT:
        return _SQLITE_THREAD_COUNT, _THREADS_SOURCE_REDUCED_FOR_SQLITE
    if (
        threads_source == _THREADS_SOURCE_DEFAULT
        and pool_capacity is not None
        and thread_count > pool_capacity
    ):
        return pool_capacity, _THREADS_SOURCE_DEFAULT_CAPPED_AT_POOL
    return thread_count, threads_source


def _stop_timed_out_call(*_: Any) -> None:
    """Stop a timed-out call before its next statement.

    Listens to ``before_cursor_execute``. The database ends only a statement
    that runs longer than the timeout, not a call whose statements are each
    shorter.
    """
    database_call = _current_database_call.get()
    if database_call is not None:
        database_call.stop_if_timed_out()


def _open_connection_within_call_timeout(
    dialect: Any, connection_record: Any, cargs: Any, cparams: Dict[str, Any]
) -> Any:
    """Open a new connection for the call on this thread within its timeout.

    Listens to ``do_connect``. A driver waits for a server that accepts the
    connection but does not answer without a limit, and no statement timeout
    applies yet. The call therefore waits only as long as it may still run
    (see :func:`~rasa.api.tracker._pool_wait.open_within`).

    The attempt also gets libpq's ``connect_timeout``, so it does not stay
    behind for good. libpq counts it for each address of the host, which is
    why it is not the only limit. A shorter ``connect_timeout`` of the
    engine is kept: the one of the URL query, or else the one of
    :func:`_tcp_liveness_settings`.

    Returns:
        The new DBAPI connection, or ``None`` to let SQLAlchemy connect: for
        a call without a timeout, and for a driver other than psycopg2 and
        psycopg, whose connection attempt cannot be given a limit here.

    Raises:
        TrackerStoreTimeout: If the connection was not open when the call's
            timeout had passed. No statement was run.
    """
    database_call = _current_database_call.get()
    if database_call is None:
        return None
    seconds_left = database_call.seconds_left()
    if seconds_left is None:
        return None
    if dialect.name != _POSTGRESQL_DIALECT_NAME or dialect.driver not in _LIBPQ_DRIVERS:
        return None
    parameters = {
        **cparams,
        "connect_timeout": _connect_timeout_within(
            seconds_left, cparams.get("connect_timeout")
        ),
    }
    return open_within(
        functools.partial(dialect.connect, *cargs, **parameters), seconds_left
    )


def _connect_timeout_within(seconds_left: float, configured: Any) -> int:
    """Return the libpq ``connect_timeout`` for a call with ``seconds_left``.

    Args:
        seconds_left: How long the call may still run.
        configured: The ``connect_timeout`` of the engine, if any. libpq
            reads ``0`` and an invalid value as no timeout.
    """
    connect_timeout = max(_MIN_LIBPQ_CONNECT_TIMEOUT_SECONDS, math.ceil(seconds_left))
    try:
        configured_timeout = int(configured)
    except (TypeError, ValueError):
        return connect_timeout
    if configured_timeout <= 0:
        return connect_timeout
    return min(connect_timeout, configured_timeout)


def offload_timeout_seconds() -> Optional[float]:
    """Return the timeout set by ``SQL_TRACKER_STORE_TIMEOUT_SECONDS``.

    Unset or empty returns ``None``; the store then uses its default. ``0``
    turns the timeout off. A value that is not a finite number of at least 0
    is logged as a warning and treated as unset.

    Returns:
        The timeout in seconds, ``0`` for no timeout, or ``None`` when
        nothing valid is set.
    """
    raw_value = os.environ.get(SQL_TRACKER_STORE_TIMEOUT_SECONDS, "").strip()
    if not raw_value:
        return None
    try:
        timeout = float(raw_value)
    except ValueError:
        timeout = math.nan
    if not (math.isfinite(timeout) and timeout >= _TIMEOUT_DISABLED):
        structlogger.warning(
            "sql_tracker_store.offload.invalid_timeout",
            event_info=(
                f"'{SQL_TRACKER_STORE_TIMEOUT_SECONDS}' is set to '{raw_value}', "
                "but must be a number of seconds above 0, or 0 for no timeout. "
                "The value is ignored, as if it were unset."
            ),
            value=raw_value,
        )
        return None
    return timeout


def _warn_if_timeout_is_set_for_in_memory_sqlite() -> None:
    """Warn that a configured timeout has no effect on the event loop.

    The calls of an in-memory SQLite database run inline and have no
    timeout. The value is not validated, because it is not used.
    """
    raw_value = os.environ.get(SQL_TRACKER_STORE_TIMEOUT_SECONDS, "").strip()
    if not raw_value:
        return
    structlogger.warning(
        "sql_tracker_store.offload.timeout_ignored_for_in_memory_sqlite",
        event_info=(
            f"'{SQL_TRACKER_STORE_TIMEOUT_SECONDS}' is set to '{raw_value}', but "
            "is ignored for an in-memory SQLite database. Its database calls "
            "run on the event loop and have no timeout."
        ),
        value=raw_value,
    )


def _effective_timeout(
    configured: Optional[float], has_statement_timeout: bool, lock_lifetime: float
) -> Tuple[Optional[float], str]:
    """Return the timeout of a store on worker threads, and where it is from.

    The timeout limits one statement, and a call starts no statement after
    it. A statement can start just before the timeout and run for the
    timeout itself, so a call with several statements can run for just under
    twice the timeout.

    Once a save has run for longer than the conversation lock lives, the
    next message of that conversation can take the lock, read the
    conversation without the events that are still being written, and save
    on top of it. A call must therefore end within the lifetime, so its
    timeout may be :data:`_TIMEOUT_SHARE_OF_LOCK_LIFETIME` of the lifetime
    at most. A larger default or configured timeout is logged as a warning
    and replaced by that share.

    Args:
        configured: What :func:`offload_timeout_seconds` returned.
        has_statement_timeout: Whether the database ends a statement at the
            timeout. A database that does not gets no default timeout.
        lock_lifetime: Lifetime of the conversation lock in seconds.

    Returns:
        The timeout in seconds, or ``None`` for no timeout, and one of the
        ``_TIMEOUT_SOURCE_*`` values for the start-up log.
    """
    if configured == _TIMEOUT_DISABLED:
        return None, _TIMEOUT_SOURCE_DISABLED
    if configured is not None:
        timeout, timeout_source = configured, _TIMEOUT_SOURCE_CONFIGURED
    elif has_statement_timeout:
        timeout = DEFAULT_SQL_TRACKER_STORE_TIMEOUT_SECONDS
        timeout_source = _TIMEOUT_SOURCE_DEFAULT
    else:
        return None, _TIMEOUT_SOURCE_NO_STATEMENT_TIMEOUT
    reduced_timeout = lock_lifetime * _TIMEOUT_SHARE_OF_LOCK_LIFETIME
    if timeout <= reduced_timeout:
        return timeout, timeout_source

    structlogger.warning(
        "sql_tracker_store.offload.timeout_above_half_lock_lifetime",
        event_info=(
            f"The SQL tracker store timeout of {timeout} seconds "
            f"('{SQL_TRACKER_STORE_TIMEOUT_SECONDS}', {timeout_source}) is "
            f"above half the conversation lock's lifetime of {lock_lifetime} "
            "seconds ('TICKET_LOCK_LIFETIME'). The timeout limits one "
            "statement, and a database call with several statements can run "
            "for just under twice the timeout, which is longer than the lock "
            f"lives. A timeout of {reduced_timeout} seconds is used. Lower "
            "the timeout or raise the lock lifetime."
        ),
        requested_timeout_seconds=timeout,
        requested_timeout_source=timeout_source,
        lock_lifetime=lock_lifetime,
        timeout_seconds=reduced_timeout,
    )
    return reduced_timeout, _TIMEOUT_SOURCE_REDUCED_FOR_LOCK_LIFETIME


@dataclass(frozen=True)
class _CallTimeout:
    """The timeout of a store's request-path calls, resolved once at connect."""

    seconds: Optional[float] = None
    # One of the ``_TIMEOUT_SOURCE_*`` values.
    source: str = _TIMEOUT_SOURCE_NO_STATEMENT_TIMEOUT
    # Whether the database ends a statement at a statement timeout.
    has_statement_timeout: bool = False
    # The ``statement_timeout`` the store sets on each connection it opens.
    # ``None`` if it sets none; the store then never lifts one either.
    statement_timeout_milliseconds: Optional[int] = None


def _call_timeout_for(url: "URL", lock_lifetime: float) -> _CallTimeout:
    """Return the call timeout of a store that connects to ``url``.

    Reads ``SQL_TRACKER_STORE_TIMEOUT_SECONDS`` and logs a warning for an
    invalid value and for a timeout above half of ``lock_lifetime``.
    PostgreSQL through a libpq driver gets the timeout as its
    ``statement_timeout``, unless the ``options`` of ``url`` set one
    already: that one stays as it is, for every statement.
    """
    from sqlalchemy.pool import SingletonThreadPool

    # Not on the ``Dialect`` interface, but every dialect has it.
    dialect_type: Any = url.get_dialect()
    if dialect_type.get_pool_class(url) is SingletonThreadPool:
        # An in-memory SQLite database: its calls run on the event loop.
        return _CallTimeout()
    has_statement_timeout = (
        dialect_type.name == _POSTGRESQL_DIALECT_NAME
        and dialect_type.driver in _LIBPQ_DRIVERS
    )
    seconds, source = _effective_timeout(
        offload_timeout_seconds(), has_statement_timeout, lock_lifetime
    )
    milliseconds = None
    if (
        seconds is not None
        and has_statement_timeout
        and not _STATEMENT_TIMEOUT_SETTING.search(_url_options(url))
    ):
        milliseconds = max(
            _MIN_STATEMENT_TIMEOUT_MILLISECONDS, math.ceil(seconds * 1000)
        )
    return _CallTimeout(seconds, source, has_statement_timeout, milliseconds)


def _applied_statement_timeout(connection: "Connection") -> Optional[int]:
    """Return the ``statement_timeout`` of the session in milliseconds.

    Returns ``None`` if the query fails or its answer is not a number. The
    error is logged at debug level only: the caller goes on without the
    answer.
    """
    # Behind a pooler in transaction mode, later statements can run on other
    # server sessions. One answer stands for all of them because the setting
    # comes from the connection's startup options or the role, which every
    # session of the store shares.
    try:
        setting = connection.execute(sa.text(_APPLIED_STATEMENT_TIMEOUT_QUERY)).scalar()
        return int(setting)
    except (sa.exc.SQLAlchemyError, TypeError, ValueError) as error:
        structlogger.debug(
            "sql_tracker_store.offload.statement_timeout_check_failed",
            error_type=type(error).__name__,
            exc_info=error,
        )
        return None


def _connects(engine: "Engine") -> bool:
    """Return whether ``engine`` can open a connection."""
    try:
        engine.connect().close()
    except sa.exc.OperationalError:
        return False
    return True


def validate_port(port: Any) -> Optional[int]:
    """Ensure that port can be converted to integer."""
    if port is not None and not isinstance(port, int):
        try:
            port = int(port)
        except ValueError as error:
            raise RasaException(
                f"The port '{port}' cannot be cast to integer."
            ) from error

    return port


def _create_sequence(table_name: str) -> "Sequence":
    """Creates a sequence object for a specific table name.

    If using Oracle you will need to create a sequence in your database,
    as described here: https://rasa.com/docs/rasa-pro/production/tracker-stores#sqltrackerstore
    Args:
        table_name: The name of the table, which gets a Sequence assigned

    Returns: A `Sequence` object
    """
    from sqlalchemy.orm import declarative_base

    sequence_name = f"{table_name}_seq"
    Base = declarative_base()
    return sa.Sequence(sequence_name, metadata=Base.metadata, optional=True)


def is_postgresql_url(url: Union[str, "URL"]) -> bool:
    """Determine whether `url` configures a PostgreSQL connection.

    Every PostgreSQL-only feature of the SQL tracker store uses this check. A
    URL counts when its SQLAlchemy dialect is named `postgresql`, whichever
    driver it names (`postgresql://`, `postgresql+psycopg2://`).

    Args:
        url: SQL connection URL.

    Returns:
        `True` if `url` is a PostgreSQL connection URL. `False` for any other
        database, and for a string that is no URL or names an unknown dialect.
    """
    try:
        dialect_name = sa.engine.make_url(url).get_dialect().name
    except sa.exc.ArgumentError:
        return False
    return dialect_name == _POSTGRESQL_DIALECT_NAME


def get_ssl_args() -> Dict[str, Any]:
    """Get SSL arguments for PostgreSQL connection from environment variables."""
    ssl_mode = os.getenv(SQL_TRACKER_STORE_SSL_MODE_ENV_VAR_NAME)
    ssl_root_cert = os.getenv(SQL_TRACKER_STORE_SSL_ROOT_CERTIFICATE_ENV_VAR_NAME)
    ssl_args = {}

    if ssl_mode:
        ssl_args["sslmode"] = ssl_mode

    if ssl_root_cert:
        ssl_args["sslrootcert"] = ssl_root_cert

    return ssl_args


# Wait between two attempts to reach the database while a store starts.
_STARTUP_RETRY_SECONDS = 5
# A name of this module, so that a test can replace the wait without
# replacing ``time.sleep`` for the threads of other code.
_sleep = time.sleep

_pre_ping_warnings_logged: Set[Tuple[str, float]] = set()


def _warn_that_pre_ping_has_no_timeout(database_url: str, timeout: float) -> None:
    """Warn that the call timeout does not cover the pool's ping.

    SQLAlchemy sends the ping during pool checkout, before the call has a
    connection that its timeout could cancel or drop. Logged once per process
    for each database and timeout, because a reconnect builds the store again
    with the same settings. `database_url` must not contain the password.
    """
    if (database_url, timeout) in _pre_ping_warnings_logged:
        return
    _pre_ping_warnings_logged.add((database_url, timeout))
    structlogger.warning(
        "sql_tracker_store.pool_pre_ping_not_covered_by_timeout",
        event_info=(
            f"'{POSTGRESQL_POOL_PRE_PING}' is on. The ping that checks a pooled "
            "connection is not bounded by "
            f"'{SQL_TRACKER_STORE_TIMEOUT_SECONDS}': if the database does not "
            "answer it, the call waits beyond its timeout."
        ),
        remedy=(
            f"Leave '{POSTGRESQL_POOL_PRE_PING}' off to keep every "
            "request-path call bounded. With it on, TCP keepalives or "
            "tcp_user_timeout bound the ping only when the database host is "
            "unreachable."
        ),
        timeout_seconds=timeout,
    )


_pool_timeout_warnings_logged: Set[Tuple[str, float, float]] = set()


def _warn_if_pool_timeout_is_below_call_timeout(
    database_url: str, pool_timeout: Optional[float], timeout: Optional[float]
) -> None:
    """Warn that the pool's timeout ends a call that waits for a connection first.

    A call that waits for a pooled connection fails when the pool timeout
    ends the wait, before its own timeout. Logged once per process for each
    database and pair of timeouts, as
    :func:`_warn_that_pre_ping_has_no_timeout` is. `database_url` must not
    contain the password.
    """
    if timeout is None or pool_timeout is None or pool_timeout >= timeout:
        return
    if (database_url, pool_timeout, timeout) in _pool_timeout_warnings_logged:
        return
    _pool_timeout_warnings_logged.add((database_url, pool_timeout, timeout))
    structlogger.warning(
        "sql_tracker_store.pool_timeout_below_call_timeout",
        event_info=(
            f"The pool timeout of {pool_timeout} seconds "
            f"('{POSTGRESQL_POOL_TIMEOUT}', 30 by default) is below the call "
            f"timeout of {timeout} seconds "
            f"('{SQL_TRACKER_STORE_TIMEOUT_SECONDS}'). When every pooled "
            "connection is in use, a call fails after the pool timeout, before "
            "its own timeout."
        ),
        remedy=(
            f"Set '{POSTGRESQL_POOL_TIMEOUT}' to at least the call timeout, or "
            "unset it."
        ),
        pool_timeout=pool_timeout,
        timeout_seconds=timeout,
    )


def _optional_pool_kwargs() -> Dict[str, Any]:
    """Read `pool_recycle`, `pool_pre_ping` and `pool_timeout` from the environment.

    A variable that is not set, or is empty or blank, adds no key, so
    SQLAlchemy keeps its default. Values are read without surrounding
    whitespace.

    Raises:
        RasaException: If a value cannot be parsed or is outside the range
            SQLAlchemy's pool can work with.
    """
    kwargs: Dict[str, Any] = {}
    raw_recycle = _pool_setting_from_env(POSTGRESQL_POOL_RECYCLE)
    if raw_recycle is not None:
        pool_recycle = _parse_pool_number(
            POSTGRESQL_POOL_RECYCLE, raw_recycle, int, "an integer number of seconds"
        )
        if pool_recycle != _POOL_RECYCLE_DISABLED and pool_recycle <= 0:
            raise _invalid_pool_setting_error(
                POSTGRESQL_POOL_RECYCLE,
                raw_recycle,
                f"{_POOL_RECYCLE_DISABLED} (no recycling) or a positive number "
                "of seconds",
            )
        kwargs["pool_recycle"] = pool_recycle
    raw_pre_ping = _pool_setting_from_env(POSTGRESQL_POOL_PRE_PING)
    if raw_pre_ping is not None:
        kwargs["pool_pre_ping"] = _parse_pool_pre_ping(raw_pre_ping)
    raw_timeout = _pool_setting_from_env(POSTGRESQL_POOL_TIMEOUT)
    if raw_timeout is not None:
        pool_timeout = _parse_pool_number(
            POSTGRESQL_POOL_TIMEOUT, raw_timeout, float, "a number of seconds"
        )
        if not (math.isfinite(pool_timeout) and pool_timeout >= 0):
            raise _invalid_pool_setting_error(
                POSTGRESQL_POOL_TIMEOUT,
                raw_timeout,
                "a finite number of seconds, 0 or greater (0 does not wait)",
            )
        kwargs["pool_timeout"] = pool_timeout
    return kwargs


def _pool_setting_from_env(variable_name: str) -> Optional[str]:
    """Return the stripped value of `variable_name`, or `None` if unset or empty."""
    return os.environ.get(variable_name, "").strip() or None


def _invalid_pool_setting_error(
    variable_name: str, raw_value: str, expected: str
) -> RasaException:
    """Build the error for a pool setting the store rejects at start-up.

    SQLAlchemy accepts an out-of-range value in `create_engine` and fails only
    when a call waits for a connection.
    """
    return RasaException(
        f"Invalid value `{raw_value}` for environment variable "
        f"`{variable_name}`. Expected {expected}."
    )


def _parse_pool_number(
    variable_name: str,
    raw_value: str,
    number_type: Callable[[str], NumberT],
    expected: str,
) -> NumberT:
    """Parse `raw_value` of the variable `variable_name` with `number_type`.

    Raises:
        RasaException: If the value cannot be parsed; the message says it
            expected `expected`.
    """
    try:
        return number_type(raw_value)
    except ValueError as error:
        raise _invalid_pool_setting_error(variable_name, raw_value, expected) from error


def _parse_pool_pre_ping(raw_value: str) -> bool:
    """Parse `raw_value` of `SQL_POOL_PRE_PING`, ignoring case.

    Raises:
        RasaException: If the value is not `true`, `false`, `1` or `0`.
    """
    normalised_value = raw_value.lower()
    if normalised_value not in _PRE_PING_ON_VALUES + _PRE_PING_OFF_VALUES:
        raise _invalid_pool_setting_error(
            POSTGRESQL_POOL_PRE_PING, raw_value, "true, false, 1 or 0"
        )
    return normalised_value in _PRE_PING_ON_VALUES


def create_engine_kwargs(url: Union[str, "URL"]) -> Dict[str, Any]:
    """Get `sqlalchemy.create_engine()` kwargs.

    With `POSTGRESQL_SCHEMA` set, `-csearch_path=<schema>` is appended to any
    `options` from the URL query instead of replacing them. If `options` also sets
    `search_path`, `POSTGRESQL_SCHEMA` takes precedence and a warning is logged.

    Pool size and max overflow always get a value. Pool recycle, pre-ping and
    pool timeout are passed only when their environment variable is set and
    not empty.

    Args:
        url: SQL connection URL.

    Returns:
        kwargs to be passed into `sqlalchemy.create_engine()`.
    """
    if not is_postgresql_url(url):
        return {}

    kwargs: Dict[str, Any] = {}

    schema_name = os.environ.get(POSTGRESQL_SCHEMA)

    if schema_name:
        structlogger.debug(
            "postgresql_tracker_store.schema_name",
            event_inf=f"Using PostgreSQL schema '{schema_name}'.",
        )
        kwargs["connect_args"] = {
            "options": _options_with_search_path(url, schema_name)
        }

    # pool_size and max_overflow can be set to control the number of
    # connections that are kept in the connection pool. Not available
    # for SQLite, and only  tested for PostgreSQL. See
    # https://docs.sqlalchemy.org/en/13/core/pooling.html#sqlalchemy.pool.QueuePool
    kwargs["pool_size"] = int(
        os.environ.get(POSTGRESQL_POOL_SIZE, POSTGRESQL_DEFAULT_POOL_SIZE)
    )
    kwargs["max_overflow"] = int(
        os.environ.get(POSTGRESQL_MAX_OVERFLOW, POSTGRESQL_DEFAULT_MAX_OVERFLOW)
    )
    kwargs.update(_optional_pool_kwargs())

    ssl_args = get_ssl_args()

    if ssl_args:
        if "connect_args" in kwargs:
            kwargs["connect_args"].update(ssl_args)
        else:
            kwargs["connect_args"] = ssl_args

    return kwargs


def _log_pool_settings(engine: "Engine") -> None:
    """Log the effective pool settings and the libpq timeout keys in the URL.

    Values of the URL query can carry credentials, so only key names are
    logged, and only whether `options` sets `statement_timeout`. A role or
    database default and `SQL_TRACKER_STORE_TIMEOUT_SECONDS` can set a
    statement timeout too, so `False` there does not mean "no timeout".

    Max overflow, recycle and pre-ping have no public accessor. They are read
    from private attributes and logged as `None` if SQLAlchemy renames one, so
    that this log line cannot stop the store from starting.
    """
    pool = getattr(engine, "pool", None)
    if not isinstance(pool, sa.pool.QueuePool):
        return
    query = engine.url.query
    options = query.get("options") or ""
    if isinstance(options, tuple):
        options = " ".join(options)
    structlogger.info(
        "sql_tracker_store.pool_settings",
        event_info="SQL tracker store connection pool settings.",
        pool_size=pool.size(),
        max_overflow=getattr(pool, "_max_overflow", None),
        pool_recycle=getattr(pool, "_recycle", None),
        pool_pre_ping=getattr(pool, "_pre_ping", None),
        pool_timeout=pool.timeout(),
        libpq_timeout_keys=sorted(
            key for key in query if key in _LIBPQ_TIMEOUT_QUERY_KEYS
        ),
        statement_timeout_in_url_options="statement_timeout" in options,
    )


def _options_with_search_path(url: Union[str, "URL"], schema_name: str) -> str:
    """Return the URL's libpq `options` followed by `-csearch_path=<schema>`.

    `connect_args` overrides URL query keys, so the URL's `options` are kept by
    merging them here. PostgreSQL applies `-c` settings in order, so the
    appended search path wins over one set in the URL.
    """
    search_path_option = f"-csearch_path={schema_name}"
    query_options = _url_options(url)
    if not query_options:
        return search_path_option
    if "search_path" in query_options:
        structlogger.warning(
            "postgresql_tracker_store.search_path_overridden",
            event_info=f"The `options` in the SQL tracker store URL set "
            f"`search_path`, and `{POSTGRESQL_SCHEMA}` is also set. The schema "
            f"from `{POSTGRESQL_SCHEMA}` is used.",
        )
    return f"{query_options} {search_path_option}"


def _url_options(url: Union[str, "URL"]) -> str:
    """Return the libpq `options` of the URL query, or an empty string.

    A key given more than once arrives as a tuple, and its values are joined
    with spaces.
    """
    query_options = sa.engine.make_url(url).query.get("options")
    if isinstance(query_options, tuple):
        return " ".join(query_options)
    return query_options or ""


def _add_statement_timeout(
    engine_kwargs: Dict[str, Any], url: "URL", milliseconds: int
) -> None:
    """Append `-c statement_timeout=<milliseconds>` to the libpq `options`.

    The setting follows the `options` that :func:`create_engine_kwargs`
    built for the schema, or else those of the URL query, which
    `connect_args` would otherwise replace.
    """
    connect_args = engine_kwargs.setdefault("connect_args", {})
    options = connect_args.get("options") or _url_options(url)
    statement_timeout_option = f"-c statement_timeout={milliseconds}"
    connect_args["options"] = f"{options} {statement_timeout_option}".strip()


def _tcp_liveness_settings(
    timeout: float, libpq_version: Optional[int]
) -> Dict[str, int]:
    """Return libpq settings that end a connection whose server is gone.

    libpq applies them to the client's socket. They are not sent to the
    server, so a connection pooler accepts them; behind one they watch the
    connection to the pooler.

    A connection that sent data ends when the data stays unacknowledged for
    ``timeout`` (``tcp_user_timeout``, on Linux only; libpq ignores it
    elsewhere). A connection that waits for an answer ends when its
    keepalive probes stay unanswered: the first one goes out after half of
    ``timeout``, and :data:`_KEEPALIVE_COUNT` of them fail within the other
    half. Both take about ``timeout`` from the last sign of life, and
    longer for a timeout of a few seconds, because libpq takes whole
    seconds.

    None of these ends an attempt to connect to a server that accepts the
    connection but does not answer: its host acknowledges the data and the
    probes. The settings therefore include a ``connect_timeout`` of
    ``timeout``, which also covers a connection opened outside a call, where
    :func:`_open_connection_within_call_timeout` sets no limit.

    Args:
        timeout: The call timeout of the store in seconds.
        libpq_version: Version of the driver's libpq, as libpq numbers it,
            or ``None`` if unknown. ``tcp_user_timeout`` is left out for a
            libpq that does not know it, or whose version is unknown.
    """
    keepalive_seconds = timeout * _KEEPALIVE_SHARE_OF_TIMEOUT
    settings = {
        "keepalives": 1,
        "keepalives_idle": max(_MIN_KEEPALIVE_SECONDS, math.ceil(keepalive_seconds)),
        "keepalives_interval": max(
            _MIN_KEEPALIVE_SECONDS, math.ceil(keepalive_seconds / _KEEPALIVE_COUNT)
        ),
        "keepalives_count": _KEEPALIVE_COUNT,
        "connect_timeout": _connect_timeout_within(timeout, None),
    }
    if (
        libpq_version is not None
        and libpq_version >= _MIN_LIBPQ_VERSION_FOR_TCP_USER_TIMEOUT
    ):
        settings[_TCP_USER_TIMEOUT_PARAMETER] = max(1, math.ceil(timeout * 1000))
    return settings


def _libpq_version(dialect_type: Any) -> Optional[int]:
    """Return the version of the libpq a psycopg2 or psycopg dialect uses.

    Returns:
        The version as libpq numbers it (``120000`` for 12.0), or ``None``
        if the driver is not installed or does not report it.
    """
    try:
        dbapi = dialect_type.import_dbapi()
        if dialect_type.driver == "psycopg2":
            return dbapi.extensions.libpq_version()
        return dbapi.pq.version()
    except (ImportError, AttributeError):
        return None


def _add_tcp_liveness_settings(
    engine_kwargs: Dict[str, Any], url: "URL", settings: Dict[str, int]
) -> None:
    """Add each of ``settings`` that the URL query does not set to `connect_args`."""
    connect_args = engine_kwargs.setdefault("connect_args", {})
    for name, value in settings.items():
        if name not in url.query:
            connect_args.setdefault(name, value)


def _qualified_postgresql_name(schema_name: Optional[str], name: str) -> str:
    """Return ``name`` as PostgreSQL has to read it, prefixed with the schema if set.

    A name that PostgreSQL would not read back unchanged (upper case, a dash,
    a reserved word) is double-quoted, and a quote inside it is doubled.
    """
    dialect = postgresql.dialect()  # type: ignore[no-untyped-call]
    quote = dialect.identifier_preparer.quote
    return ".".join(quote(part) for part in (schema_name, name) if part)


def sender_id_id_index_ddl(schema_name: Optional[str]) -> str:
    """Return the PostgreSQL statement that adds the ``(sender_id, id)`` index.

    ``CONCURRENTLY`` keeps the table writable while the index builds. The
    table is schema-qualified when ``POSTGRESQL_SCHEMA`` is set. An operator
    pastes the statement into a session, so names are quoted where needed.

    Args:
        schema_name: Value of ``POSTGRESQL_SCHEMA``, if set.

    Returns:
        The DDL statement, ending in a semicolon.
    """
    columns = ", ".join(_SENDER_ID_ID_INDEX_COLUMNS)
    index = _qualified_postgresql_name(None, SENDER_ID_ID_INDEX_NAME)
    table = _qualified_postgresql_name(schema_name, "events")
    return f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {index} ON {table} ({columns});"


def sender_id_id_index_drop_ddl(
    schema_name: Optional[str], index_name: str = SENDER_ID_ID_INDEX_NAME
) -> str:
    """Return the PostgreSQL statement that drops a ``(sender_id, id)`` index.

    An operator needs it before retrying a failed or cancelled build, which
    leaves an invalid index behind.

    Args:
        schema_name: Value of ``POSTGRESQL_SCHEMA``, if set.
        index_name: Name of the index to drop. Defaults to the name the
            statement from :func:`sender_id_id_index_ddl` builds.

    Returns:
        The DDL statement, ending in a semicolon.
    """
    index = _qualified_postgresql_name(schema_name, index_name)
    return f"DROP INDEX CONCURRENTLY IF EXISTS {index};"


class PostgreSQLSchemaNotFound(ValueError):
    """Raised when the schema named by ``POSTGRESQL_SCHEMA`` does not exist.

    The message is the schema name. It subclasses ``ValueError`` so that code
    which catches ``ValueError`` from :func:`ensure_schema_exists` keeps working.
    """


def ensure_schema_exists(session: "Session") -> None:
    """Ensure that the requested PostgreSQL schema exists in the database.

    The database is queried until the check passes once for an engine. Later
    calls on that engine return without a query, also for a session bound to
    one of its connections. A reconnect within the engine's pool (pre-ping,
    recycle, an invalidated connection, a failover) does not check again;
    only a new engine is checked again, after the store is connected again
    or Rasa restarts.

    Args:
        session: Session used to inspect the database.

    Raises:
        PostgreSQLSchemaNotFound: If the requested schema does not exist.
        RasaException if no engine can be obtained from session.
    """
    schema_name = os.environ.get(POSTGRESQL_SCHEMA)

    if not schema_name:
        return

    engine = session.get_bind()
    if isinstance(engine, sa.engine.Connection):
        engine = engine.engine

    if not isinstance(engine, sa.engine.base.Engine):
        raise RasaException("Cannot ensure schema exists as no engine exists.")

    with _ENGINES_WITH_CHECKED_SCHEMA_LOCK:
        if engine in _ENGINES_WITH_CHECKED_SCHEMA:
            return

    if is_postgresql_url(engine.url):
        query = sa.exists(
            sa.select(sa.text("schema_name"))
            .select_from(sa.text("information_schema.schemata"))
            .where(
                sa.text("schema_name = :schema_name").bindparams(
                    schema_name=schema_name
                )
            )
        )
        if not session.query(query).scalar():
            raise PostgreSQLSchemaNotFound(schema_name)
        with _ENGINES_WITH_CHECKED_SCHEMA_LOCK:
            _ENGINES_WITH_CHECKED_SCHEMA.add(engine)


class SQLTrackerStore(BaseTrackerStore, SerializedTrackerAsText):
    """Store which can save and retrieve trackers from an SQL database.

    Latest-session retrieval and incremental saves align on the same session
    boundary as other tracker stores: ``ActionExecuted(action_session_start)``.
    That action is always run by :class:`~rasa.core.processor.MessageProcessor`
    when a new session starts (empty conversation or session expiry with
    ``start_session_after_expiry``), so it is a stable marker in persisted
    histories. ``SessionStarted`` is still emitted by the default
    :class:`~rasa.core.actions.action.ActionSessionStart` implementation but can
    be omitted by custom session-start actions; using ``action_session_start``
    avoids depending on that optional event for slicing.

    Mantle stores are the exception: the Mantle engine never runs
    ``action_session_start`` and starts every session with ``SessionStarted``,
    so for them that event is the boundary (see
    :func:`~rasa.api.tracker._storage_context.slices_at_session_started`).

    Database calls run on worker threads, not on the event loop, so a slow
    call does not delay the other conversations the process serves.
    ``SQL_TRACKER_STORE_THREADS`` sets the number of threads, and with it how
    many database connections one process uses at the same time. The default
    is 8 and the minimum is 1. Each async method returns only after its
    database call has finished, also when the awaiting task is cancelled, so
    a caller that holds the conversation lock keeps it until the write is
    done. After ``close()`` no call starts any more; see :meth:`close`.

    Size the connection pool (``SQL_POOL_SIZE`` plus ``SQL_MAX_OVERFLOW``) to
    at least the thread count. The default thread count is lowered to a
    smaller pool; a configured one is kept and start-up logs a warning.

    A SQLite file gets one thread whatever the setting says, because SQLite
    lets one connection write at a time. An in-memory SQLite database gets
    none: its calls run on the event loop.

    The calls made on worker threads while a message is handled (reads,
    saves and existence checks of one conversation) have a timeout of 30
    seconds on PostgreSQL with psycopg2 or psycopg.
    ``SQL_TRACKER_STORE_TIMEOUT_SECONDS`` changes it, and ``0`` turns it
    off. The timeout starts when the call is made.

    PostgreSQL enforces it. The store sets ``statement_timeout`` on each
    connection it opens, by adding ``-c statement_timeout=<milliseconds>``
    to the libpq ``options``. PostgreSQL ends a statement that runs longer,
    and the call raises
    :class:`~rasa.api.tracker._exceptions.TrackerStoreTimeout`. Its
    transaction is rolled back and its connection returns to the pool. If
    the ``options`` in the tracker store's ``query`` key set
    ``statement_timeout`` already, the store adds nothing: that value then
    limits every statement of the store, and is never lifted.

    A call made while a message is handled raises ``TrackerStoreTimeout``
    for every statement PostgreSQL ends (SQLSTATE ``57014``), whoever set
    the statement timeout: the store, the ``options`` or the database role.
    A statement that an administrator cancels with ``pg_cancel_backend``
    has the same SQLSTATE and is reported the same way. Bulk and admin
    calls, and calls inside ``without_call_timeout``, raise the driver's
    error.

    The store also checks the timeout itself. A call raises
    ``TrackerStoreTimeout`` without running a further statement once its
    timeout has passed: when a worker thread takes it, before each
    statement, and when it has waited for a pooled connection, or for a new
    PostgreSQL connection the pool opens for it, until shortly after its
    timeout. A call that is still waiting for a worker thread at its
    timeout, because every thread is busy, fails at that moment and never
    runs. If the pool's own timeout (``pool_timeout``) ends the wait for a
    connection first, the call raises SQLAlchemy's ``TimeoutError``, as a
    call without a timeout does. Any other error keeps its type.

    The timeout limits one statement, not the call. A statement can start
    just before the timeout and run for the timeout itself, so a call with
    several statements can run for just under twice the timeout. The time
    the store needs to decode and replay the events it has read comes on
    top.

    The wrappers the agent puts around the store let a timed-out read fail
    the message, and handle a timed-out save like any other failed save,
    without retrying it.

    All other work runs without the timeout: bulk and admin calls (keys,
    counts, updates, deletes, lookups by user), calls made inside
    :func:`~rasa.api.tracker._storage_context.without_call_timeout`
    (``rasa export``, marker evaluation), and the work at start-up (creating
    the database, the tables and the index). The store lifts the statement
    timeout it set for them, with ``SET LOCAL statement_timeout = 0`` in the
    transaction of that work.

    PgBouncer rejects a connection that sends ``options`` with a setting it
    does not track, unless its ``ignore_startup_parameters`` lists
    ``options``. It then drops the setting, so the timeout does not reach
    PostgreSQL. The store checks this once for each engine it creates, when
    it connects. If connections with the setting fail and connections
    without it succeed, it connects without it from then on and logs a
    warning. If the session reports another ``statement_timeout`` than the
    one sent, it logs a warning too. In both cases the store neither sets
    nor lifts a statement timeout afterwards, and of its timeout only the
    checks it makes itself apply. Behind PgBouncer, do one of these:

    * List ``options`` in ``ignore_startup_parameters`` and set the timeout
      for the database role:
      ``ALTER ROLE <role> SET statement_timeout = '<n>s'``. The store still
      checks the timeout itself. It lifts the role's timeout for the work
      listed above only if the role's value equals its own.
    * Set ``SQL_TRACKER_STORE_TIMEOUT_SECONDS=0``. The store then sends no
      setting and checks no timeout. A ``statement_timeout`` of the role
      limits every statement of the store, also bulk calls and the work at
      start-up.

    PostgreSQL cannot end a statement while the server or the network does
    not answer. The call then ends only when the driver reports the
    connection as lost. So that this happens about one timeout after the
    last sign of life, the store sets libpq's TCP settings on its PostgreSQL
    connections: ``keepalives``, ``keepalives_idle`` (half the timeout),
    ``keepalives_interval`` and ``keepalives_count`` (3 probes in the other
    half) and ``tcp_user_timeout`` (the timeout). A setting in the tracker
    store's ``query`` key is kept. libpq applies them to the client's
    socket and does not send them to the server, so PgBouncer accepts them;
    behind it they watch the connection to PgBouncer. With
    ``SQL_TRACKER_STORE_TIMEOUT_SECONDS=0`` the store sets none of them.
    ``tcp_user_timeout`` has an effect on Linux only, and needs libpq 12 or
    later; the store leaves it out for an older libpq.

    The store also sets libpq's ``connect_timeout`` to the timeout, in whole
    seconds and 2 at least, unless the ``query`` key sets one. It ends an
    attempt to connect to a server that accepts the connection but does not
    answer, also outside a call: at start-up and when the store is built
    again. libpq counts it for each address of the host.

    A call whose connection is lost after its timeout raises
    ``TrackerStoreTimeout``. Before the timeout it raises the driver's
    error, and the wrappers around the store reconnect and retry.

    These settings detect a host that no longer answers: one that is down
    or unreachable. They do not detect a server whose host still
    acknowledges TCP while its process is frozen, for example a paused
    container or a stopped process. A statement sent to such a server waits
    until the server runs again. Only a new connection to it is given up,
    at the ``connect_timeout``.

    Any other database has no statement timeout, and no default timeout;
    start-up logs a warning for it, and for a SQLite file an info message.
    With ``SQL_TRACKER_STORE_TIMEOUT_SECONDS`` set, the store checks the
    timeout as described above, but a statement that is running runs to its
    end. An in-memory SQLite database has no timeout.

    The timeout is at most half the conversation lock's lifetime
    (``TICKET_LOCK_LIFETIME``, 60 seconds by default), because a call can
    run for just under twice the timeout and must not outlast the lock on
    its own. The default is half the default lifetime. For a larger timeout,
    start-up logs a warning and the store uses half the lifetime (see
    :func:`_effective_timeout`). A turn can still outlast the lock: it holds
    the lock for its read, the time the model and the actions take, and its
    save together.
    """

    from sqlalchemy.orm import DeclarativeBase

    class Base(DeclarativeBase):
        """Base class for all tracker store tables."""

        pass

    class SQLEvent(Base):
        """Represents an event in the SQL Tracker Store."""

        __tablename__ = "events"
        __table_args__ = (
            sa.Index(SENDER_ID_ID_INDEX_NAME, "sender_id", "id").ddl_if(
                dialect=_SENDER_ID_ID_INDEX_DIALECT
            ),
        )

        # `create_sequence` is needed to create a sequence for databases that
        # don't autoincrement Integer primary keys (e.g. Oracle). Never enable
        # `cycle` on it: replay orders events by id, so reused small ids corrupt
        # conversations silently.
        id = sa.Column(EVENT_ID_TYPE, _create_sequence(__tablename__), primary_key=True)
        sender_id = sa.Column(sa.String(255), nullable=False, index=True)
        type_name = sa.Column(sa.String(255), nullable=False)
        timestamp = sa.Column(sa.Float)
        intent_name = sa.Column(sa.String(255))
        action_name = sa.Column(sa.String(255))
        data = sa.Column(sa.Text)

    class SQLUser(Base):
        """Mapping table between user_id and sender_id for efficient querying.

        This table enables efficient queries to find all trackers (sender_ids)
        associated with a given user_id using JOIN operations instead of
        scanning all events.

        Note: user_id can be NULL for anonymous users. Rows with NULL user_id
        are not stored in this table (only authenticated users are tracked).
        """

        __tablename__ = "users"

        sender_id = sa.Column(
            sa.String(255),
            primary_key=True,
            nullable=False,
            index=True,
        )
        user_id = sa.Column(
            sa.String(255),
            nullable=False,
            index=True,  # Index for efficient user_id lookups
        )
        conversation_started_timestamp = sa.Column(
            sa.Float,
            nullable=True,
            index=True,  # Index for efficient sorting by timestamp
        )

    # Worker threads for database calls. None only for an in-memory SQLite
    # database, whose calls run on the event loop, and after ``close()``.
    _offloader: Optional[ThreadOffloader] = None
    _call_timeout: _CallTimeout = _CallTimeout()
    # The URL ``self.engine`` was created from, so it can be created again.
    _engine_url: Union[str, "URL"]
    # False if creating the tables at start-up failed with an
    # ``OperationalError``: the store exists, but the database was down or
    # refused the credentials. A retry wrapper that built the store reads it.
    reached_database_at_startup: bool = True

    def connect(self, settings: TrackerStoreSettings) -> None:
        """Configure the SQL connection using Mantle settings."""
        params = dict(settings.params)
        self._configure(
            dialect=params.pop("dialect", "sqlite"),
            host=params.pop("host", None) or params.pop("url", None),
            port=params.pop("port", None),
            db=params.pop("db", "rasa.db"),
            username=params.pop("username", None),
            password=params.pop("password", None),
            login_db=params.pop("login_db", None),
            query=params.pop("query", None),
            **params,
        )

    @staticmethod
    def get_db_url(
        dialect: str = "sqlite",
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: str = "rasa.db",
        username: Optional[str] = None,
        password: Optional[str] = None,
        login_db: Optional[str] = None,
        query: Optional[Dict] = None,
    ) -> Union[str, "URL"]:
        """Build an SQLAlchemy `URL` object.

        The URL object represents the parameters needed to connect to an
        SQL database.

        Args:
            dialect: SQL database type.
            host: Database network host.
            port: Database network port.
            db: Database name.
            username: Username to use when connecting to the database.
            password: Password for database user.
            login_db: Alternative database name to which initially connect, and create
                the database specified by `db` (PostgreSQL only).
            query: Dictionary of options to be passed to the dialect and/or the
                DBAPI upon connect.

        Returns:
            URL ready to be used with an SQLAlchemy `Engine` object.
        """
        from urllib import parse

        # Users might specify a url in the host
        if host and "://" in host:
            # assumes this is a complete database host name including
            # e.g. `postgres://...`
            return host
        elif host:
            # add fake scheme to properly parse components
            parsed = parse.urlsplit(f"scheme://{host}")

            # users might include the port in the url
            port = parsed.port or port
            host = parsed.hostname or host

        if not query:
            # query needs to be set in order to create a URL
            query = {}

        return sa.engine.url.URL(
            dialect,
            username,
            password,
            host,
            port,
            database=login_db if login_db else db,
            query=query,
        )

    @contextlib.contextmanager
    def session_scope(
        self, read_only: bool = False
    ) -> Generator["Session", None, None]:
        """Provide a transactional scope around a series of operations.

        Args:
            read_only: Whether the caller only reads. With a driver in
                :data:`_AUTOCOMMIT_READ_DRIVERS`, the session then runs its
                statements in autocommit mode instead of in a transaction.
                A read of a store call without the call timeout stays in a
                transaction where the store has to lift the statement
                timeout, because the lift lasts for a transaction.

        Raises:
            SystemExit: If the schema named by ``POSTGRESQL_SCHEMA`` does not
                exist. Every other error propagates after the session is closed.
        """
        database_call = _current_database_call.get()
        if database_call is None:
            session = self.sessionmaker()
        else:
            session = database_call.session_factory()
        lifts_statement_timeout = (
            self._call_timeout.statement_timeout_milliseconds is not None
            and database_call is not None
            and database_call.deadline is None
        )
        autocommit_connection: Optional["Connection"] = None
        try:
            if (
                read_only
                and not lifts_statement_timeout
                and session.get_bind().dialect.driver in _AUTOCOMMIT_READ_DRIVERS
            ):
                autocommit_connection = session.connection(
                    execution_options={"isolation_level": "AUTOCOMMIT"}
                )
            if lifts_statement_timeout:
                session.execute(sa.text(_LIFT_STATEMENT_TIMEOUT_FOR_TRANSACTION))
            ensure_schema_exists(session)
            yield session
        except PostgreSQLSchemaNotFound as e:
            # Only the schema check ends the process. A `ValueError` from the
            # driver or from a stored event belongs to the caller.
            rasa.shared.utils.cli.print_error_and_exit(
                f"Requested PostgreSQL schema '{e}' was not found in the database. To "
                f"continue, please create the schema by running 'CREATE DATABASE {e};' "
                f"or unset the '{POSTGRESQL_SCHEMA}' environment variable in order to "
                f"use the default schema. Exiting application."
            )
        finally:
            if autocommit_connection is not None:
                _restore_isolation_level(autocommit_connection)
            session.close()

    async def tracker_keys(self) -> Iterable[str]:
        """Returns sender_ids of the SQLTrackerStore."""
        return await self._run_database_call(self._tracker_keys_sync)

    async def delete(self, sender_id: str) -> None:
        """Delete tracker for the given sender_id.

        Neither the check for the tracker nor the delete has the call
        timeout: deleting is admin work, not part of handling a message.
        """
        with without_call_timeout():
            tracker_exists = await self.exists(sender_id)
        if not tracker_exists:
            structlogger.info(
                "sql_tracker_store.delete.no_tracker_for_sender_id",
                event_info=f"Could not find tracker for conversation ID '{sender_id}'.",
            )
            return None

        deleted_row_count = await self._run_database_call(
            functools.partial(self._delete_sync, sender_id)
        )

        structlogger.info(
            "sql_tracker_store.delete.deleted_tracker",
            sender_id=sender_id,
            num_rows=deleted_row_count,
        )

    async def retrieve(self, conversation_id: str) -> Optional[DialogueStateTracker]:
        """Retrieve the latest session via the progressive SQL query.

        Overrides the lifecycle default, which would load every session through
        ``retrieve_tracker`` and slice in memory. Full history stays on
        ``retrieve_full_tracker`` / ``retrieve_tracker``.
        """
        return await self._retrieve_latest_session(conversation_id)

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Fetch all tracker events across conversation sessions."""
        return await self._retrieve(
            conversation_id, fetch_events_from_all_sessions=True
        )

    async def tracker_exists(self, conversation_id: str) -> bool:
        """Return whether SQL has any event row for ``conversation_id``."""
        return await self._run_database_call(
            functools.partial(self._tracker_exists_sync, conversation_id),
            request_path=True,
        )

    async def count_conversations(self, after_timestamp: float = 0.0) -> int:
        """Returns the number of conversations that have occurred after a timestamp.

        By default, this method returns the number of conversations that
        have occurred after the Unix epoch (i.e. timestamp 0).
        """
        return await self._run_database_call(
            functools.partial(self._count_conversations_sync, after_timestamp)
        )

    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Update database with events from the current conversation.

        Called from the lifecycle ``save``, it inserts the new events that
        ``save`` bound with :func:`pending_save`, without reading the stored
        tracker again. A direct call works out the new events from the stored
        rows inside the write transaction instead.
        """
        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker.ensure_conversation_started_timestamp()
        use_proto_json = self.uses_proto_json()

        await self._run_database_call(
            functools.partial(self._save_tracker_sync, tracker, use_proto_json),
            request_path=True,
        )

        structlogger.debug(
            "sql_tracker_store.save_tracker",
            event_info=(
                f"Tracker with sender_id '{tracker.sender_id}' stored to database",
            ),
        )

    async def update(
        self,
        tracker_to_keep: DialogueStateTracker,
        apply_deletion_only: bool = True,
    ) -> None:
        """Overwrite or trim the tracker in the SQL tracker store.

        Two intended use cases, selected by apply_deletion_only:

        1. **Trim (retention/deletion)** — apply_deletion_only=True (default): Only the
           timestamp-based delete (and user mapping) is applied. Use for deletion cron.
           When the delete removes no rows (e.g. events share the threshold timestamp),
           we do not run the content-only path, avoiding incorrect in-place updates.

        2. **Content-only (e.g. anonymization)** — apply_deletion_only=False: Skips the
           timestamp-based delete and applies content-only updates (in-place or full
           replace) directly. Use for anonymization where the same event set has
           modified content, even when stored events are not in timestamp order.

        Args:
            tracker_to_keep: The tracker to keep (trim older events or overwrite
                content).
            apply_deletion_only: If True (default), only the timestamp-based delete
                step runs. If False, the delete step is skipped and the content-only
                path runs directly.
        """
        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker_to_keep.clear_persisted_events_mark()
        tracker_to_keep.ensure_conversation_started_timestamp()

        deleted_row_count, content_only_log = await self._run_database_call(
            functools.partial(self._update_sync, tracker_to_keep, apply_deletion_only)
        )

        first_event_timestamp = ""
        if tracker_to_keep.events:
            first_event_timestamp = str(
                datetime.fromtimestamp(tracker_to_keep.events[0].timestamp)
            )
        event_info = (
            content_only_log
            if content_only_log is not None
            else f"{deleted_row_count} rows removed from tracker."
        )

        structlogger.info(
            "sql_tracker_store.update.updated_tracker",
            sender_id=tracker_to_keep.sender_id,
            first_event_timestamp=first_event_timestamp,
            event_info=event_info,
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Returns serialized tracker dicts for a given user_id without event replay.

        Eliminates the N+1 query pattern of the previous implementation by fetching
        all events for all matching conversations in a single bulk query, then grouping
        them in Python. Sorting and pagination are applied at the database level on the
        ``users`` query before event rows are fetched.

        If the ``users`` table does not exist a warning is logged and an empty list is
        returned.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Maximum number of trackers to return. ``None`` returns all.
            skip: Number of trackers to skip before returning results. ``None``
                starts from the beginning.

        Returns:
            List of dicts, each containing ``sender_id``, ``events``,
            ``user_id``, ``conversation_started_timestamp``, and
            ``current_session_id`` (``None`` when the last event is
            ``ConversationInactive``, otherwise derived from the last event's
            ``metadata["session_id"]``).
        """
        return await self._run_database_call(
            functools.partial(
                self._get_serialized_trackers_by_user_id_sync, user_id, limit, skip
            )
        )

    async def _run_database_call(
        self, call: Callable[[], T], request_path: bool = False
    ) -> T:
        """Run a blocking database call on the store's worker threads.

        Once a worker thread has started ``call``, this coroutine returns or
        raises only after the worker has finished, also when the awaiting
        task is cancelled (see
        :func:`~rasa.api.tracker._offload.wait_until_done`). A call with a
        timeout that is still waiting for a worker thread when the timeout
        passes raises ``TrackerStoreTimeout`` then, and never runs.

        The one exception is an in-memory SQLite database, which has no
        worker threads (see :meth:`_start_offloader`): ``call`` then runs on
        the event loop, without a timeout.

        A ``request_path`` call (reading, saving or checking one conversation
        while a message is handled) gets the store's timeout, unless the
        caller is inside
        :func:`~rasa.api.tracker._storage_context.without_call_timeout`.
        Bulk calls (keys, counts, updates, deletes, lookups by user) have no
        timeout. The class docstring says how a call ends at its timeout.

        Raises:
            TrackerStoreClosedError: If the store is not connected, or was
                closed before ``call`` got a worker thread. ``call`` did not
                run.
            TrackerStoreTimeout: If ``call`` got no worker thread within
                its timeout and did not run, or the timeout ended ``call``;
                see :func:`_run_as_database_call`.
        """
        session_factory = getattr(self, "sessionmaker", None)
        if session_factory is None:
            raise TrackerStoreClosedError(_NOT_CONNECTED_MESSAGE)
        offloader = self._offloader
        if offloader is None:
            return call()
        is_request_path = request_path and not call_timeout_is_lifted()
        timeout = self._call_timeout.seconds if is_request_path else None
        database_call = _DatabaseCall.starting_now(
            session_factory, timeout, is_request_path
        )
        return await offloader.run(
            functools.partial(_run_as_database_call, database_call, call),
            start_timeout=timeout,
        )

    def _tracker_keys_sync(self) -> List[str]:
        with self.session_scope() as session:
            sender_ids = session.query(self.SQLEvent.sender_id).distinct().all()
            return [sender_id for (sender_id,) in sender_ids]

    def _delete_sync(self, sender_id: str) -> int:
        """Delete the event rows and user mapping of ``sender_id``.

        Returns:
            The number of event rows deleted.
        """
        with self.session_scope() as session:
            statement = sa.delete(self.SQLEvent).where(
                self.SQLEvent.sender_id == sender_id
            )
            result = session.execute(statement)
            if not isinstance(result, sa.engine.cursor.CursorResult):
                result = cast(sa.engine.cursor.CursorResult, result)

            user_statement = sa.delete(self.SQLUser).where(
                self.SQLUser.sender_id == sender_id
            )
            session.execute(user_statement)

            session.commit()
            return result.rowcount

    def _tracker_exists_sync(self, conversation_id: str) -> bool:
        with self.session_scope() as session:
            return (
                session.query(self.SQLEvent.id)
                .filter_by(sender_id=conversation_id)
                .limit(1)
                .first()
                is not None
            )

    def _count_conversations_sync(self, after_timestamp: float) -> int:
        with self.session_scope() as session:
            query = (
                session.query(self.SQLEvent.sender_id)
                .distinct()
                .filter(self.SQLEvent.timestamp >= after_timestamp)
            )
            return query.count()

    def _save_tracker_sync(
        self, tracker: DialogueStateTracker, use_proto_json: bool
    ) -> None:
        """Insert the new events of ``tracker`` and upsert its user mapping.

        Reads ``tracker`` and does not change it. Runs on a worker thread
        while the event loop keeps running, so the event loop can append to
        ``tracker`` during the call. The events to insert are the snapshot
        bound by :func:`~rasa.api.tracker._storage_context.pending_save`,
        taken on the event loop before the call; an event appended during the
        call is not in it and is written by the next save. Without a bound
        snapshot, :meth:`_additional_events` slices ``tracker.events`` up to
        the length it has when the slice is created.
        """
        with self.session_scope() as session:
            events = self._events_to_insert(session, tracker)

            for event in events:
                fields = self._event_to_sql_event_fields(
                    event,
                    tracker.sender_id,
                    tracker.user_id,
                    use_proto_json=use_proto_json,
                )

                # noinspection PyArgumentList
                session.add(
                    self.SQLEvent(
                        sender_id=tracker.sender_id,
                        **fields,
                    )
                )

            # Maintain users table if tracker has user_id
            if tracker.user_id:
                self._upsert_user_mapping(
                    session,
                    tracker.sender_id,
                    tracker.user_id,
                    tracker.conversation_started_timestamp,
                )

            session.commit()

    def _update_sync(
        self, tracker_to_keep: DialogueStateTracker, apply_deletion_only: bool
    ) -> Tuple[int, Optional[str]]:
        """Run the database part of :meth:`update`.

        Returns:
            The number of event rows deleted, and the log text of the
            content-only path when it ran.
        """
        content_only_log: Optional[str] = None
        deleted_row_count = 0

        with self.session_scope() as session:
            # Maintain users table if tracker has user_id
            if tracker_to_keep.user_id:
                self._upsert_user_mapping(
                    session,
                    tracker_to_keep.sender_id,
                    tracker_to_keep.user_id,
                    tracker_to_keep.conversation_started_timestamp,
                )

            if apply_deletion_only:
                # Delete events whose timestamp is older than the earliest
                # retained event (using min rather than events[0] so out-of-order
                # timestamps in a retained session are never deleted).
                min_ts = (
                    min(event.timestamp for event in tracker_to_keep.events)
                    if tracker_to_keep.events
                    else 0.0
                )
                statement = sa.delete(self.SQLEvent).where(
                    self.SQLEvent.sender_id == tracker_to_keep.sender_id,
                    self.SQLEvent.timestamp < min_ts,
                )

                result = session.execute(statement)

                if not isinstance(result, sa.engine.cursor.CursorResult):
                    result = cast(sa.engine.cursor.CursorResult, result)
                deleted_row_count = result.rowcount
            elif tracker_to_keep.events:
                # Content-only path (e.g. anonymization): skip the timestamp-based
                # delete so events with timestamps older than events[0] are never
                # removed; rewrite in place or replace all events directly.
                existing_rows = self._event_query(
                    session,
                    tracker_to_keep.sender_id,
                    fetch_events_from_all_sessions=True,
                ).all()
                if len(existing_rows) == len(tracker_to_keep.events):
                    updates_count = self._update_events_in_place(
                        session, existing_rows, tracker_to_keep
                    )
                    content_only_log = (
                        f"0 rows removed; {updates_count} events updated in place."
                    )
                else:
                    self._replace_all_tracker_events(session, tracker_to_keep)
                    content_only_log = (
                        "0 rows removed; tracker replaced (event count mismatch)."
                    )

            session.commit()

        return deleted_row_count, content_only_log

    def _get_serialized_trackers_by_user_id_sync(
        self, user_id: str, limit: Optional[int], skip: Optional[int]
    ) -> List[Dict[str, Any]]:
        with self.session_scope() as session:
            if not self._users_table_exists_on(session.connection()):
                structlogger.warning(
                    "sql_tracker_store.get_serialized_trackers_by_user_id.no_users_table",
                    event_info=(
                        "Users table does not exist. To enable efficient "
                        "querying by user_id, please ensure the users "
                        "table is created by using a recent version of Rasa and that "
                        "trackers are saved with user_id set."
                    ),
                )
                return []

            user_rows = self._query_user_rows(session, user_id, skip, limit)
            if not user_rows:
                return []
            ordered_sender_ids = [row[0] for row in user_rows]
            timestamps: Dict[str, Optional[float]] = {
                row[0]: row[1] for row in user_rows
            }
            event_rows = self._bulk_fetch_event_rows(session, ordered_sender_ids)

        events_by_sender = self._group_events_by_sender(ordered_sender_ids, event_rows)

        return self._build_serialized_tracker_dicts(
            ordered_sender_ids, timestamps, events_by_sender, user_id
        )

    def _configure(
        self,
        dialect: str = "sqlite",
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: str = "rasa.db",
        username: Optional[str] = None,
        password: Optional[str] = None,
        login_db: Optional[str] = None,
        query: Optional[Dict] = None,
        **kwargs: Dict[str, Any],
    ) -> None:
        import sqlalchemy.exc

        port = validate_port(port)

        iam_credentials_provider = create_iam_credentials_provider(
            IAMCredentialsProviderInput(
                service_type=SupportedServiceType.TRACKER_STORE,
                service_name=SQL_SERVICE_NAME,
                username=username,
                host=host,
                port=port,
            )
        )
        if iam_credentials_provider is not None:
            credentials = iam_credentials_provider.get_temporary_credentials()
            if credentials.auth_token:
                password = credentials.auth_token
                structlogger.debug(
                    "sql_tracker_store.iam_credentials_provider",
                    event_info="Using temporary auth token from "
                    "IAM credentials provider.",
                )
            else:
                structlogger.warning(
                    "sql_tracker_store.iam_credentials_provider.no_auth_token",
                    event_info=(
                        "IAM credentials provider did not return an auth token. "
                        "Falling back to provided password or no password."
                    ),
                )

        engine_url = self.get_db_url(
            dialect, host, port, db, username, password, login_db, query
        )

        self._call_timeout = _call_timeout_for(
            sa.engine.make_url(engine_url), _ticket_lock.LOCK_LIFETIME
        )
        self.engine = self._create_engine(engine_url)

        structlogger.debug(
            "sql_tracker_store.connect_to_sql_database",
            event_info=f"Attempting to connect to database via '{self.engine.url!r}'.",
        )

        # Database might take a while to come up
        while True:
            try:
                # if `login_db` has been provided, use current channel with
                # that database to create working database `db`
                if login_db:
                    self._check_statement_timeout()
                    self._create_database_and_update_engine(db, engine_url)
                self._check_statement_timeout()

                self._warn_if_events_table_is_in_another_schema()
                self.reached_database_at_startup = True
                try:
                    self._create_tables()
                except (
                    sqlalchemy.exc.OperationalError,
                    sqlalchemy.exc.ProgrammingError,
                ) as e:
                    self.reached_database_at_startup = not isinstance(
                        e, sqlalchemy.exc.OperationalError
                    )
                    # Several Rasa services started in parallel may attempt to
                    # create tables at the same time. That is okay so long as
                    # the first services finishes the table creation.
                    structlogger.error(
                        "sql_tracker_store.create_tables_failed",
                        event_info=(
                            _CREATE_TABLES_FAILED_INFO
                            if self.reached_database_at_startup
                            else _CREATE_TABLES_UNREACHED_INFO
                        ),
                        error_type=type(e).__name__,
                    )
                    structlogger.debug(
                        "sql_tracker_store.create_tables_failed.detail",
                        exc_info=e,
                    )

                warn_if_event_ids_are_32_bit(self.engine)

                self.sessionmaker = sa.orm.session.sessionmaker(bind=self.engine)
                break
            except (
                sqlalchemy.exc.OperationalError,
                sqlalchemy.exc.IntegrityError,
            ) as error:
                structlogger.warning(
                    "sql_tracker_store.initialisation_error",
                    event_info="Failed to establish a connection to the SQL database. ",
                    exc_info=error,
                )
                deadline = startup_retry_deadline()
                if (
                    deadline is not None
                    and time.monotonic() + _STARTUP_RETRY_SECONDS >= deadline
                ):
                    self.engine.dispose()
                    raise
                _sleep(_STARTUP_RETRY_SECONDS)

        if is_postgresql_url(engine_url):
            _log_pool_settings(self.engine)

        structlogger.debug(
            "sql_tracker_store.connected_to_sql_database",
            event_info=f"Connection to SQL database '{db}' successful.",
        )
        self._log_missing_sender_id_id_index()

        # Cached result of Inspector.has_table("users"). None means "not yet resolved".
        # The schema is stable after startup, so this is safe to cache for the
        # lifetime of the instance.
        self._has_users_table: Optional[bool] = None
        self._start_offloader()

    def _create_engine(self, engine_url: "URL") -> "Engine":
        """Create the engine, with the store's timeout settings and pool.

        The connections get the statement timeout of the call timeout, if
        it has one. ``engine_url`` is kept, so that the engine can be
        created again without the statement timeout. With a call timeout,
        PostgreSQL connections through libpq also get the settings of
        :func:`_tcp_liveness_settings`, except those the URL query sets.
        Where SQLAlchemy would use a ``QueuePool``, the engine gets a
        :class:`~rasa.api.tracker._pool_wait.CallDeadlineQueuePool`.
        """
        from sqlalchemy.pool import QueuePool

        self._engine_url = engine_url
        engine_kwargs = create_engine_kwargs(engine_url)
        url = sa.engine.make_url(engine_url)
        # Not on the ``Dialect`` interface, but every dialect has it.
        dialect_type: Any = url.get_dialect()
        call_timeout = self._call_timeout
        if call_timeout.statement_timeout_milliseconds is not None:
            _add_statement_timeout(
                engine_kwargs, url, call_timeout.statement_timeout_milliseconds
            )
        if call_timeout.seconds is not None and call_timeout.has_statement_timeout:
            _add_tcp_liveness_settings(
                engine_kwargs,
                url,
                _tcp_liveness_settings(
                    call_timeout.seconds, _libpq_version(dialect_type)
                ),
            )
        if (
            "poolclass" not in engine_kwargs
            and dialect_type.get_pool_class(url) is QueuePool
        ):
            engine_kwargs["poolclass"] = CallDeadlineQueuePool
        return sa.create_engine(engine_url, **engine_kwargs)

    def close(self) -> None:
        """Close the store: stop its calls and dispose its SQLAlchemy engine.

        Does not wait for the database, so it is safe on the event loop.
        From now on every call raises
        :class:`~rasa.api.tracker._exceptions.TrackerStoreClosedError`
        without touching the database, also the calls that were waiting for
        a worker thread. A call that is running a statement finishes first.

        The engine is disposed here if no call is running. Otherwise the
        worker thread of the call that finishes last disposes it, so the
        connections of a store closed during a stalled statement stay open
        until that statement ends. Either way none is left afterwards.

        A later ``connect`` opens a new engine and starts new worker
        threads. Safe to call more than once.
        """
        offloader, self._offloader = self._offloader, None
        engine = getattr(self, "engine", None)
        if engine is not None:
            with _ENGINES_WITH_CHECKED_SCHEMA_LOCK:
                _ENGINES_WITH_CHECKED_SCHEMA.discard(engine)
            del self.engine
            self._has_users_table = None
        if hasattr(self, "sessionmaker"):
            del self.sessionmaker
        dispose = getattr(engine, "dispose", None)
        if not callable(dispose):
            dispose = None
        if offloader is not None:
            offloader.shutdown(on_idle=dispose)
        elif dispose is not None:
            dispose()

    def _users_table_exists_on(self, bind: Any) -> bool:
        """Return whether the ``users`` table exists, inspecting ``bind`` once.

        The result is cached because the schema is stable after start-up. Two
        workers racing on the first lookup derive the same answer, so no lock
        is needed.

        Database calls pass their session's connection. Inspecting an engine
        checks out a second pooled connection while the session holds its own,
        so concurrent first reads on a pool as large as the thread count would
        wait for each other until the pool timeout. ``self.engine`` is also
        removed by ``close`` while a call can still run on a worker thread.
        """
        if self._has_users_table is None:
            self._has_users_table = sa.inspect(bind).has_table("users")
        return self._has_users_table

    def _start_offloader(self) -> None:
        """Start the worker threads for the store's database calls.

        Replaces the threads of an earlier ``connect``; calls still waiting
        for one of those fail as they do after ``close``. Starts none for an
        in-memory SQLite database: its pool gives each thread its own empty
        database, so a worker thread would not see the tables created at
        start-up or the stored conversations. Its calls stay on the event
        loop, and ``SQL_TRACKER_STORE_TIMEOUT_SECONDS`` does not apply to
        them; start-up logs a warning if it is set. Request-path calls on
        worker threads get the timeout that ``connect`` resolved (see
        :func:`_call_timeout_for`).

        The start-up log states the thread count and, as ``threads_source``,
        whether it is the default, configured, the minimum used for an
        invalid value, reduced to one for a SQLite file, or the default
        lowered to the connection pool's capacity. It also states the
        timeout in effect and its ``timeout_source``.
        """
        from sqlalchemy.pool import QueuePool, SingletonThreadPool

        self._stop_offloader()
        thread_count, threads_source = _offload_thread_count_and_source()

        pool = getattr(self.engine, "pool", None)
        if isinstance(pool, SingletonThreadPool):
            structlogger.info(
                "sql_tracker_store.offload.in_memory_sqlite",
                event_info=(
                    "Database calls of an in-memory SQLite database run on the "
                    "event loop, because each thread would see its own empty "
                    f"database. '{SQL_TRACKER_STORE_THREADS}' does not apply."
                ),
            )
            _warn_if_timeout_is_set_for_in_memory_sqlite()
            return

        pool_size = pool.size() if isinstance(pool, QueuePool) else None
        max_overflow = getattr(pool, "_max_overflow", None)
        pool_capacity = _pool_capacity(pool_size, max_overflow)
        thread_count, threads_source = _effective_thread_count(
            thread_count,
            threads_source,
            pool_capacity,
            is_sqlite=self.engine.url.get_dialect().name == _SQLITE_DIALECT_NAME,
        )
        call_timeout = self._call_timeout
        self._log_offload_settings(
            thread_count,
            threads_source,
            pool_size,
            max_overflow,
            call_timeout.seconds,
            call_timeout.source,
        )
        if call_timeout.source == _TIMEOUT_SOURCE_DISABLED:
            self._log_timeout_disabled()
        elif not call_timeout.has_statement_timeout:
            self._log_no_statement_timeout(call_timeout.seconds)
        if call_timeout.seconds is not None and getattr(pool, "_pre_ping", False):
            _warn_that_pre_ping_has_no_timeout(
                self.engine.url.render_as_string(hide_password=True),
                call_timeout.seconds,
            )
        if call_timeout.seconds is not None and isinstance(
            self.engine, sa.engine.Engine
        ):
            sa.event.listen(self.engine, "before_cursor_execute", _stop_timed_out_call)
            sa.event.listen(
                self.engine, "do_connect", _open_connection_within_call_timeout
            )
        self._offloader = ThreadOffloader(thread_count, _OFFLOAD_THREAD_NAME_PREFIX)

    def _log_offload_settings(
        self,
        thread_count: int,
        threads_source: str,
        pool_size: Optional[int],
        max_overflow: Optional[int],
        timeout: Optional[float],
        timeout_source: str,
    ) -> None:
        """Log the offload settings.

        Warns if the threads exceed the pool, or, on PostgreSQL, where
        ``SQL_POOL_TIMEOUT`` applies, if the pool timeout is below the call
        timeout.
        """
        from sqlalchemy.pool import QueuePool

        pool = getattr(self.engine, "pool", None)
        pool_timeout = pool.timeout() if isinstance(pool, QueuePool) else None
        pool_capacity = _pool_capacity(pool_size, max_overflow)
        structlogger.info(
            "sql_tracker_store.offload.enabled",
            event_info="Database calls of the SQL tracker store run on worker threads.",
            threads=thread_count,
            threads_source=threads_source,
            pool_size=pool_size,
            max_overflow=max_overflow,
            timeout_seconds=timeout,
            timeout_source=timeout_source,
            statement_timeout_milliseconds=(
                self._call_timeout.statement_timeout_milliseconds
            ),
        )
        if pool_capacity is not None and thread_count > pool_capacity:
            structlogger.warning(
                "sql_tracker_store.offload.threads_exceed_pool",
                event_info=(
                    f"'{SQL_TRACKER_STORE_THREADS}' is larger than the connection "
                    "pool (pool size plus max overflow). Threads beyond the pool "
                    "wait for a free connection, and their call fails at the "
                    "pool timeout or the call timeout, whichever ends first. "
                    "Lower the thread count or raise the pool settings."
                ),
                threads=thread_count,
                pool_size=pool_size,
                max_overflow=max_overflow,
                pool_timeout=pool_timeout,
            )
        if is_postgresql_url(self.engine.url):
            _warn_if_pool_timeout_is_below_call_timeout(
                self.engine.url.render_as_string(hide_password=True),
                pool_timeout,
                timeout,
            )

    def _log_timeout_disabled(self) -> None:
        """Log once at start-up that the call timeout is turned off."""
        structlogger.info(
            "sql_tracker_store.offload.timeout_disabled",
            event_info=(
                f"'{SQL_TRACKER_STORE_TIMEOUT_SECONDS}' is 0, so the SQL tracker "
                "store sets no statement timeout and its database calls have "
                "no timeout."
            ),
        )

    def _log_no_statement_timeout(self, timeout: Optional[float]) -> None:
        """Log once at start-up that the database gets no statement timeout.

        A warning, except for a SQLite file: that is a database for local
        development, where the message is expected at every start.
        """
        is_sqlite = self.engine.url.get_dialect().name == _SQLITE_DIALECT_NAME
        log = structlogger.info if is_sqlite else structlogger.warning
        if timeout is None:
            consequence = (
                "No default timeout is applied, so a slow statement runs to its "
                "end and holds its worker thread until then."
            )
        else:
            consequence = (
                f"'{SQL_TRACKER_STORE_TIMEOUT_SECONDS}' is set, but a statement "
                "that exceeds it still runs to its end; the call then fails "
                "with a timeout error before its next statement, if it has one."
            )
        log(
            "sql_tracker_store.offload.no_statement_timeout",
            event_info=(
                "The SQL tracker store sets a statement timeout only on "
                f"PostgreSQL with psycopg2 or psycopg. {consequence}"
            ),
            driver=getattr(getattr(self.engine, "dialect", None), "driver", None),
            timeout_seconds=timeout,
        )

    def _stop_offloader(self) -> None:
        offloader, self._offloader = self._offloader, None
        if offloader is not None:
            offloader.shutdown()

    def _warn_if_events_table_is_in_another_schema(self) -> None:
        """Warn when only a schema other than ``POSTGRESQL_SCHEMA`` holds events.

        The store reads and writes only the schema from ``POSTGRESQL_SCHEMA``,
        so conversations stored in another schema look lost, for example when
        the variable was set but not applied before. The warning names the
        schemas and changes nothing. If the database cannot be inspected,
        start-up continues without it.
        """
        import sqlalchemy.exc

        schema_name = os.environ.get(POSTGRESQL_SCHEMA)
        if not schema_name or not is_postgresql_url(self.engine.url):
            return

        events_table = self.SQLEvent.__tablename__
        try:
            inspector = sa.inspect(self.engine)
            if inspector.has_table(events_table, schema=schema_name):
                return
            other_schemas = sorted(
                other_schema
                for other_schema in inspector.get_schema_names()
                if other_schema != schema_name
                and inspector.has_table(events_table, schema=other_schema)
            )
        except (sqlalchemy.exc.SQLAlchemyError, NotImplementedError) as error:
            structlogger.debug(
                "sql_tracker_store.events_table_schema_check_failed",
                error_type=type(error).__name__,
            )
            return

        if not other_schemas:
            return
        structlogger.warning(
            "sql_tracker_store.events_table_in_another_schema",
            event_info=(
                f"The schema '{schema_name}' from '{POSTGRESQL_SCHEMA}' has no "
                f"'{events_table}' table, but other schemas of this database "
                f"have one: {', '.join(other_schemas)}. The tracker store reads "
                f"and writes only '{schema_name}', so conversations stored in "
                f"another schema are not found. Check that '{POSTGRESQL_SCHEMA}' "
                "names the schema that holds your conversations."
            ),
            schema_name=schema_name,
            schemas_with_events_table=other_schemas,
        )

    def _check_statement_timeout(self) -> None:
        """Check that the database applies the store's statement timeout.

        Runs once for each engine that sends the timeout, before the engine
        is used; an engine without it is not checked. It is start-up work,
        like table creation, and adds one connection and one query.

        A connection pooler such as PgBouncer can refuse the libpq startup
        option that carries the timeout, or drop it. If the engine cannot
        connect, an engine without the option can, and the engine then fails
        a second time, the store uses the engine without the option and
        warns. If the engine connects on the second try, the first failure
        was the database starting or failing over, and the store keeps its
        engine. If neither engine can connect, the database is down, and the
        store keeps its engine: start-up goes on as without this check. If the
        session reports another ``statement_timeout`` than the one sent,
        the store warns. In both cases the store then neither sets nor lifts
        a statement timeout, and only its own deadline checks bound a call.
        A failure of the query itself is logged at debug level and changes
        nothing.
        """
        requested = self._call_timeout.statement_timeout_milliseconds
        if requested is None:
            return
        try:
            connection = self.engine.connect()
        except sa.exc.OperationalError as error:
            self._connect_without_statement_timeout(error)
            return
        with connection:
            applied = _applied_statement_timeout(connection)
        if applied is None or applied == requested:
            return
        self._call_timeout = replace(
            self._call_timeout, statement_timeout_milliseconds=None
        )
        structlogger.warning(
            "sql_tracker_store.offload.statement_timeout_not_applied",
            event_info=(
                f"The SQL tracker store sent a statement timeout of {requested} "
                "ms with its connections, but the database session runs with "
                f"{applied} ms (0 is none). A connection pooler in front of "
                "PostgreSQL can drop the libpq startup option 'options' that "
                "carries it, as PgBouncer does with 'ignore_startup_parameters "
                "= options'. PostgreSQL ends a statement only at the session's "
                "own timeout. Of the store's timeout only its deadline checks "
                "apply: before each statement of a call, and while a call waits "
                "for a pooled connection. A slow statement runs to its end. "
                "To have PostgreSQL end slow statements, set the limit on the "
                "database role: ALTER ROLE <role> SET statement_timeout = "
                "'<n>s'."
            ),
            requested_statement_timeout_milliseconds=requested,
            applied_statement_timeout_milliseconds=applied,
            timeout_seconds=self._call_timeout.seconds,
        )

    def _connect_without_statement_timeout(
        self, error: sa.exc.OperationalError
    ) -> None:
        """Replace the engine by one without the statement timeout, if that connects.

        Only the ``-c statement_timeout`` the store added is left out: the
        ``options`` of the URL and the schema's search path stay. The store
        keeps its engine and its statement timeout, and logs that at debug
        level, if the engine without the option does not connect either, or
        if the store's engine connects when tried again after it. A database
        that is starting up or failing over refuses connections for a
        moment, so one failure of the store's engine is no evidence that a
        pooler refuses the option.

        Args:
            error: Why the engine with the statement timeout did not connect.
        """
        call_timeout = self._call_timeout
        self._call_timeout = replace(call_timeout, statement_timeout_milliseconds=None)
        engine = self._create_engine(self._engine_url)
        if not _connects(engine) or _connects(self.engine):
            engine.dispose()
            self._call_timeout = call_timeout
            structlogger.debug(
                "sql_tracker_store.offload.statement_timeout_check_failed",
                error_type=type(error).__name__,
                exc_info=error,
            )
            return
        self.engine.dispose()
        self.engine = engine
        structlogger.warning(
            "sql_tracker_store.offload.statement_timeout_rejected",
            event_info=(
                "The database refused connections that carry the SQL tracker "
                "store's statement timeout and accepted them without it. A "
                "connection pooler in front of PostgreSQL, such as PgBouncer, "
                "refuses the libpq startup option 'options' that carries it. "
                "The store now connects without the statement timeout, so "
                "PostgreSQL does not end a slow statement. Of the store's "
                "timeout only its deadline checks apply: before each statement "
                "of a call, and while a call waits for a pooled connection. To "
                "have PostgreSQL end slow statements, set the limit on the "
                "database role (ALTER ROLE <role> SET statement_timeout = "
                "'<n>s'). To connect without this fallback, set "
                "'ignore_startup_parameters = options' in PgBouncer, which then "
                f"drops the option, or set '{SQL_TRACKER_STORE_TIMEOUT_SECONDS}' "
                "to 0, which also turns the deadline checks off."
            ),
            error_type=type(error).__name__,
            timeout_seconds=call_timeout.seconds,
        )
        structlogger.debug(
            "sql_tracker_store.offload.statement_timeout_rejected.detail",
            exc_info=error,
        )

    def _lift_statement_timeout(self, connection: "Connection") -> None:
        """Lift the store's statement timeout for the transaction of ``connection``.

        For work at start-up, which may take longer than a call made while a
        message is handled. Does nothing if the store set no statement
        timeout.
        """
        if self._call_timeout.statement_timeout_milliseconds is not None:
            connection.execute(sa.text(_LIFT_STATEMENT_TIMEOUT_FOR_TRANSACTION))

    def _log_missing_sender_id_id_index(self) -> None:
        """Log the DDL for the ``(sender_id, id)`` index when ``events`` lacks it.

        Does nothing on a database that does not get the index (see
        :data:`SENDER_ID_ID_INDEX_NAME`).

        ``create_all`` creates indexes only together with a new table, so a
        table created by an earlier version keeps working without the index,
        only slower. Any valid index that can serve the read counts, whatever
        its name (see :meth:`_sender_id_id_index_validity`). An invalid one,
        left by a failed or cancelled ``CREATE INDEX CONCURRENTLY``, does not:
        reads cannot use it, and it blocks a retry until it is dropped. The
        check never raises: if the database cannot be inspected, startup
        continues without the log line.

        An index that a running build creates is invalid too, until the build
        finishes. A pod that starts during an operator's build must not advise
        dropping it, so when ``pg_stat_progress_create_index`` lists the build
        the check logs that the index is being built and offers no
        ``drop_ddl``. The view can hide the build from the role (see
        :meth:`_sender_id_id_indexes_being_built`), so the message for an
        invalid index still tells the operator to check it before dropping.

        ``drop_ddl`` holds one statement per invalid index not seen being
        built, under whatever name it was built, because ``DROP INDEX
        CONCURRENTLY`` takes one index and cannot run in a transaction block.
        With no invalid index it holds the statement for the index that a
        failed run of ``ddl`` would leave.
        """
        import sqlalchemy.exc

        # ``ddl_if`` on the index compares the engine's dialect name, and so
        # does ``is_postgresql_url``, so both gates give one answer.
        if not is_postgresql_url(self.engine.url):
            return

        events_table = self.SQLEvent.__tablename__
        try:
            with self.engine.connect() as connection:
                self._lift_statement_timeout(connection)
                has_events_table = sa.inspect(connection).has_table(events_table)
            if not has_events_table:
                return
            index_validity = self._sender_id_id_index_validity(events_table)
        except (sqlalchemy.exc.SQLAlchemyError, NotImplementedError) as error:
            structlogger.debug(
                "sql_tracker_store.sender_id_id_index_check_failed",
                error_type=type(error).__name__,
            )
            return

        if any(index_validity.values()):
            return

        indexes_being_built = self._invalid_indexes_being_built(
            events_table, index_validity
        )
        invalid_indexes = sorted(set(index_validity) - indexes_being_built)
        if indexes_being_built and not invalid_indexes:
            structlogger.info(
                "sql_tracker_store.sender_id_id_index_building",
                event_info=(
                    f"The '{events_table}' table has an index on (sender_id, id) "
                    "that is still being built. Reads use it once the build "
                    "finishes."
                ),
                indexes_being_built=sorted(indexes_being_built),
            )
            return

        if invalid_indexes:
            event_info = (
                f"The '{events_table}' table has an invalid index on (sender_id, id). "
                "A failed or cancelled CREATE INDEX CONCURRENTLY leaves one, and so "
                "does a build that is still running. Reads cannot use it and it "
                "still slows writes. If pg_stat_progress_create_index shows no "
                "build on the table, run each statement in 'drop_ddl' on its own, "
                "then the statement in 'ddl'."
            )
        else:
            event_info = (
                f"The '{events_table}' table has no index on (sender_id, id). "
                "Reading a conversation is faster with it. To add it, run:"
            )
        schema_name = os.environ.get(POSTGRESQL_SCHEMA)
        structlogger.info(
            "sql_tracker_store.sender_id_id_index_missing",
            event_info=event_info,
            invalid_indexes=invalid_indexes,
            ddl=sender_id_id_index_ddl(schema_name),
            transaction_note=_SENDER_ID_ID_INDEX_TRANSACTION_NOTE,
            retry_note=_SENDER_ID_ID_INDEX_RETRY_NOTE,
            drop_ddl=[
                sender_id_id_index_drop_ddl(schema_name, index_name)
                for index_name in invalid_indexes or [SENDER_ID_ID_INDEX_NAME]
            ],
        )

    def _sender_id_id_index_validity(self, table_name: str) -> Dict[str, bool]:
        """Return the indexes that can serve the latest-session read.

        The read filters on one ``sender_id`` and walks ``id`` in order,
        forwards for the events and backwards for the session boundary. An
        index serves it when all of these hold:

        - It is a b-tree. Hash, GIN and BRIN indexes return no ordered rows.
        - It is not partial, so it holds every row of the table.
        - Its first two key columns are the plain columns ``sender_id`` then
          ``id``. Further key columns and ``INCLUDE`` columns do not matter.
        - ``id`` is stored ``ASC NULLS LAST`` (the default) or ``DESC NULLS
          FIRST``. PostgreSQL scans a b-tree in either direction, so each of
          the two serves both ``ORDER BY id`` and ``ORDER BY id DESC``. With
          ``ASC NULLS FIRST`` or ``DESC NULLS LAST`` the planner sorts instead:
          it does not use that ``id`` is never null. The ordering of
          ``sender_id`` does not matter, because the read fixes its value.

        SQLAlchemy's inspector lists an invalid index like any other, so the
        catalog is the only place to tell them apart. The table is looked up in
        ``POSTGRESQL_SCHEMA`` when set, else in the connection's current schema.

        Args:
            table_name: Name of the table whose indexes are checked.

        Returns:
            ``pg_index.indisvalid`` of each such index, by index name.
        """
        first_column, second_column = _SENDER_ID_ID_INDEX_COLUMNS
        parameters = {
            "table_name": table_name,
            "schema_name": os.environ.get(POSTGRESQL_SCHEMA) or None,
            "first_column": first_column,
            "second_column": second_column,
        }
        with self.engine.connect() as connection:
            self._lift_statement_timeout(connection)
            rows = connection.execute(sa.text(_SENDER_ID_ID_INDEXES_QUERY), parameters)
            return {index_name: is_valid for index_name, is_valid in rows}

    def _invalid_indexes_being_built(
        self, table_name: str, index_validity: Dict[str, bool]
    ) -> Set[str]:
        """Return the invalid indexes in ``index_validity`` that are being built.

        Looks only when there is an invalid index. Never raises: if the
        progress view cannot be read, no index counts as being built, so the
        caller falls back to the message that asks the operator to check.

        Args:
            table_name: Name of the table whose indexes are checked.
            index_validity: Result of :meth:`_sender_id_id_index_validity`.

        Returns:
            Names of the invalid indexes that a running build creates.
        """
        import sqlalchemy.exc

        invalid_indexes = {
            name for name, is_valid in index_validity.items() if not is_valid
        }
        if not invalid_indexes:
            return set()
        try:
            return invalid_indexes & self._sender_id_id_indexes_being_built(table_name)
        except (sqlalchemy.exc.SQLAlchemyError, NotImplementedError) as error:
            structlogger.debug(
                "sql_tracker_store.sender_id_id_index_build_check_failed",
                error_type=type(error).__name__,
            )
            return set()

    def _sender_id_id_indexes_being_built(self, table_name: str) -> Set[str]:
        """Return the indexes on the table that a ``CREATE INDEX`` is building.

        Reads ``pg_stat_progress_create_index``, which PostgreSQL has since
        version 12. A role without ``pg_read_all_stats`` does not see the
        builds of other roles, so the result can miss a running build.

        Args:
            table_name: Name of the table whose index builds are listed.

        Returns:
            Names of the indexes being built, in ``POSTGRESQL_SCHEMA`` when
            set, else in the connection's current schema.
        """
        parameters = {
            "table_name": table_name,
            "schema_name": os.environ.get(POSTGRESQL_SCHEMA) or None,
        }
        with self.engine.connect() as connection:
            rows = connection.execute(
                sa.text(_SENDER_ID_ID_INDEXES_BEING_BUILT_QUERY), parameters
            )
            return {index_name for (index_name,) in rows}

    def _create_tables(self) -> None:
        """Create database tables with appropriate locking mechanism.

        Uses advisory locks for PostgreSQL when multiple Sanic workers are configured
        to prevent race conditions during concurrent initialization.
        """
        sanic_workers = int(os.environ.get(ENV_SANIC_WORKERS, DEFAULT_SANIC_WORKERS))

        if sanic_workers > 1:
            if is_postgresql_url(self.engine.url):
                self._create_tables_with_advisory_lock()
            else:
                structlogger.warning(
                    "sql_tracker_store.multiple_workers_without_locking",
                    event_info=(
                        "Advisory lock mechanism is not supported for non-PostgreSQL "
                        "databases when using multiple Sanic workers. Running with "
                        f"{sanic_workers} Sanic workers using "
                        f"{self.engine.url.get_backend_name()} database may "
                        "result in race conditions during concurrent table creation."
                    ),
                )
                self._create_all_tables()
        else:
            self._create_all_tables()

    def _create_all_tables(self, connection: Optional["Connection"] = None) -> None:
        """Create the tables and indexes that are missing, without a timeout.

        Args:
            connection: Connection to create them on, in a transaction that
                has the store's statement timeout lifted already. Without it,
                the store opens its own.
        """
        if connection is not None:
            self.Base.metadata.create_all(connection)
            return
        if self._call_timeout.statement_timeout_milliseconds is None:
            self.Base.metadata.create_all(self.engine)
            return
        with self.engine.begin() as connection:
            self._lift_statement_timeout(connection)
            self.Base.metadata.create_all(connection)

    def _create_tables_with_advisory_lock(self) -> None:
        """Create tables using PostgreSQL advisory lock to prevent race conditions.

        Multiple Sanic workers may attempt to create tables simultaneously. The advisory
        lock ensures only one worker creates the schema while others wait. The
        wait for the lock has no statement timeout.

        The lock belongs to the transaction that creates the tables, so
        PostgreSQL releases it when that transaction commits or rolls back. A
        worker that gets the lock next sees the committed tables.
        """
        lock_id = _CREATE_TABLES_ADVISORY_LOCK_ID

        with self.engine.begin() as conn:
            self._lift_statement_timeout(conn)
            conn.execute(sa.text(f"SELECT pg_advisory_xact_lock({lock_id})"))
            inspector = sa.inspect(conn)
            if not inspector.has_table("events") or not inspector.has_table("users"):
                self._create_all_tables(conn)
                structlogger.debug(
                    "sql_tracker_store.tables_created",
                    event_info="Successfully created database tables.",
                )
            else:
                structlogger.debug(
                    "sql_tracker_store.tables_already_exist",
                    event_info="Tables already exist, skipping creation.",
                )

    def _create_database_and_update_engine(self, db: str, engine_url: "URL") -> None:
        """Creates database `db` and updates engine accordingly."""
        if self.engine.dialect.name != "postgresql":
            rasa.shared.utils.io.raise_warning(
                "The parameter 'login_db' can only be used with a postgres database."
            )
            return

        self._create_database(
            self.engine,
            db,
            lift_statement_timeout=(
                self._call_timeout.statement_timeout_milliseconds is not None
            ),
        )
        self.engine.dispose()
        engine_url = sa.engine.url.URL(
            drivername=engine_url.drivername,
            username=engine_url.username,
            password=engine_url.password,
            host=engine_url.host,
            port=engine_url.port,
            database=db,
            query=engine_url.query,
        )
        self.engine = self._create_engine(engine_url)

    @staticmethod
    def _create_database(
        engine: "Engine", database_name: str, lift_statement_timeout: bool = False
    ) -> None:
        """Create database `db` on `engine` if it does not exist.

        Args:
            engine: Engine connected to the login database.
            database_name: Name of the database to create.
            lift_statement_timeout: Whether to run without the statement
                timeout of the connection. ``CREATE DATABASE`` cannot run in
                a transaction, so the timeout is lifted for the session and
                restored afterwards.
        """
        import sqlalchemy.exc

        with engine.connect() as connection:
            connection.execution_options(isolation_level="AUTOCOMMIT")
            if lift_statement_timeout:
                connection.execute(sa.text(_LIFT_STATEMENT_TIMEOUT_FOR_SESSION))
            try:
                matching_rows = connection.execute(
                    sa.text(
                        f"SELECT 1 FROM pg_catalog.pg_database "
                        f"WHERE datname = '{database_name}'"
                    )
                ).rowcount

                if not matching_rows:
                    try:
                        connection.execute(sa.text(f"CREATE DATABASE {database_name}"))
                    except (
                        sqlalchemy.exc.ProgrammingError,
                        sqlalchemy.exc.IntegrityError,
                    ) as e:
                        structlogger.error(
                            "sql_tracker_store.create_database_failed",
                            event_info=(f"Could not create database '{database_name}'"),
                            error_type=type(e).__name__,
                        )
                        structlogger.debug(
                            "sql_tracker_store.create_database_failed.detail",
                            exc_info=e,
                        )
            finally:
                # On a dead connection the RESET fails too; suppressing that
                # lets the error that ended the try block reach the caller.
                if lift_statement_timeout:
                    with contextlib.suppress(sa.exc.DBAPIError):
                        connection.execute(
                            sa.text(_RESTORE_STATEMENT_TIMEOUT_OF_SESSION)
                        )

    async def _retrieve_latest_session(
        self, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieves tracker for the latest conversation session.

        A Mantle store loads the events from its last ``SessionStarted``.

        A CALM store fetches the minimum event prefix needed for a replay-safe
        slice using progressive session-boundary widening.  The boundary type
        is chosen from the domain session config (``action_session_start`` when
        ``start_session_after_expiry`` is ``True``, ``ConversationInactive``
        otherwise).  It falls back to a single full-history fetch only when all
        session boundaries are exhausted.
        """
        return await self._run_database_call(
            functools.partial(self._retrieve_latest_session_sync, sender_id),
            request_path=True,
        )

    def _retrieve_latest_session_sync(
        self, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        with self.session_scope(read_only=True) as session:
            tracker = self._replay_safe_tracker_from_db(session, sender_id)
            if tracker is not None:
                self._set_user_id_from_users_table(session, tracker)
        if tracker is not None:
            require_stored_event_identity(self, tracker)
        return tracker

    async def _retrieve(
        self, sender_id: str, fetch_events_from_all_sessions: bool
    ) -> Optional[DialogueStateTracker]:
        return await self._run_database_call(
            functools.partial(
                self._retrieve_sync, sender_id, fetch_events_from_all_sessions
            ),
            request_path=True,
        )

    def _retrieve_sync(
        self, sender_id: str, fetch_events_from_all_sessions: bool
    ) -> Optional[DialogueStateTracker]:
        with self.session_scope(read_only=True) as session:
            serialised_events = self._event_query(
                session,
                sender_id,
                fetch_events_from_all_sessions=fetch_events_from_all_sessions,
            ).all()

            if serialised_events:
                # The last statement of the read, sent before the events are
                # decoded and replayed: a long conversation can cross the
                # call's timeout there, and the read would then fail at this
                # small statement with its work done.
                user_id = self._user_id_from_users_table(session, sender_id)
                events = [json.loads(event.data) for event in serialised_events]
                structlogger.debug(
                    "sql_tracker_store.recreating_tracker",
                    event_info=f"Recreating tracker from sender id '{sender_id}'",
                )
                tracker = DialogueStateTracker.from_dict(
                    sender_id, events, tracker_slots(self)
                )
                if user_id is not None:
                    tracker.user_id = user_id
                return tracker
            else:
                structlogger.debug(
                    "sql_tracker_store._retrieve.no_tracker_for_sender_id",
                    event_info=(
                        f"Can't retrieve tracker matching "
                        f"sender id '{sender_id}' from SQL storage. "
                        f"Returning `None` instead.",
                    ),
                )
                return None

    def _event_query(
        self, session: "Session", sender_id: str, fetch_events_from_all_sessions: bool
    ) -> "Query":
        """Provide the query to retrieve the conversation events for a specific sender.

        The events are ordered by ID to ensure correct sequence of events.
        As `timestamp` is not guaranteed to be unique and low-precision (float), it
        cannot be used to order the events.

        Args:
            session: Current database session.
            sender_id: Sender id whose conversation events should be retrieved.
            fetch_events_from_all_sessions: Whether to fetch events from all
                conversation sessions. If `False`, only fetch events from the
                latest session (at or after the latest ``action_session_start``
                timestamp).

        Returns:
            Query to get the conversation events.
        """
        # Subquery: timestamp of the latest ``action_session_start`` action
        # (aligns with :func:`get_latest_replay_safe_session_tracker` boundary).
        session_start_sub_query = (
            session.query(sa.func.max(self.SQLEvent.timestamp).label("session_start"))
            .filter(
                self.SQLEvent.sender_id == sender_id,
                self.SQLEvent.type_name == ActionExecuted.type_name,
                self.SQLEvent.action_name == ACTION_SESSION_START_NAME,
            )
            .subquery()
        )

        event_query = session.query(self.SQLEvent).filter(
            self.SQLEvent.sender_id == sender_id
        )
        if not fetch_events_from_all_sessions:
            event_query = event_query.filter(
                # Events at or after the latest ``action_session_start``, or all events
                # if none exist.
                sa.or_(
                    self.SQLEvent.timestamp >= session_start_sub_query.c.session_start,
                    session_start_sub_query.c.session_start.is_(None),
                )
            )

        return event_query.order_by(self.SQLEvent.id)

    def _event_query_from_id(
        self, session: "Session", sender_id: str, min_event_id: Optional[int]
    ) -> "Query":
        """Return an ordered event query filtered by a minimum event ``id``.

        Filtering by integer primary key is more reliable than timestamp-based
        filtering because IDs are strictly monotonic and always unique, whereas
        ``timestamp`` is a low-precision float that can collide.

        Args:
            session: Current database session.
            sender_id: Conversation ID to fetch events for.
            min_event_id: Inclusive lower bound on ``id``. ``None`` returns
                all events (full-history fetch).

        Returns:
            Query yielding ``(id, type_name, data)`` rows ordered by ``id``.
            Plain rows cost less to load than :class:`SQLEvent` entities.
        """
        query = session.query(
            self.SQLEvent.id, self.SQLEvent.type_name, self.SQLEvent.data
        ).filter(self.SQLEvent.sender_id == sender_id)
        if min_event_id is not None:
            query = query.filter(self.SQLEvent.id >= min_event_id)
        return query.order_by(self.SQLEvent.id)

    def _session_boundary_event_ids(
        self, session: "Session", sender_id: str
    ) -> List[int]:
        """Return event ``id``s of session boundaries, newest first.

        For a Mantle store, returns the ``id``s of ``SessionStarted`` events.
        Otherwise, when ``start_session_after_expiry`` is ``True``, returns the
        ``id``s of ``ActionExecuted(action_session_start)`` events, and when
        ``False``, the ``id``s of ``ConversationInactive`` events.

        The caller converts each boundary event ``id`` to a fetch lower bound via
        :meth:`_min_fetch_event_id_for_session_boundary` — inclusive for
        ``action_session_start``, exclusive for ``ConversationInactive`` (see
        :func:`~rasa.shared.core.trackers.get_latest_replay_safe_session_tracker`).

        Args:
            session: Current database session.
            sender_id: Conversation ID.

        Returns:
            Up to :data:`_MAX_SESSION_BOUNDARY_ATTEMPTS` event ``id``s, ordered
            descending (newest → oldest).
        """
        if slices_at_session_started(self):
            rows = (
                session.query(self.SQLEvent.id)
                .filter(
                    self.SQLEvent.sender_id == sender_id,
                    self.SQLEvent.type_name == SessionStarted.type_name,
                )
                .order_by(self.SQLEvent.id.desc())
                .limit(_MAX_SESSION_BOUNDARY_ATTEMPTS)
                .all()
            )
        elif start_session_after_expiry(self):
            rows = (
                session.query(self.SQLEvent.id)
                .filter(
                    self.SQLEvent.sender_id == sender_id,
                    self.SQLEvent.type_name == ActionExecuted.type_name,
                    self.SQLEvent.action_name == ACTION_SESSION_START_NAME,
                )
                .order_by(self.SQLEvent.id.desc())
                .limit(_MAX_SESSION_BOUNDARY_ATTEMPTS)
                .all()
            )
        else:
            rows = (
                session.query(self.SQLEvent.id)
                .filter(
                    self.SQLEvent.sender_id == sender_id,
                    self.SQLEvent.type_name == ConversationInactive.type_name,
                )
                .order_by(self.SQLEvent.id.desc())
                .limit(_MAX_SESSION_BOUNDARY_ATTEMPTS)
                .all()
            )
        return [row[0] for row in rows]

    def _min_fetch_event_id_for_session_boundary(self, boundary_event_id: int) -> int:
        """Return the minimum event ``id`` to fetch for a session boundary.

        * Mantle store — include the ``SessionStarted`` event, which resets
          the replayed state (``id >= boundary_event_id``).
        * ``start_session_after_expiry=True`` — include the
          ``action_session_start`` event (``id >= boundary_event_id``).
        * ``start_session_after_expiry=False`` — exclude ``ConversationInactive``
          and start at the next event (``id > boundary_event_id``), matching
          ``inactive_indices[-1] + 1`` in
          :func:`~rasa.shared.core.trackers.get_latest_replay_safe_session_tracker`.

        Args:
            boundary_event_id: ``id`` of the boundary event row.

        Returns:
            Inclusive lower bound for :meth:`_event_query_from_id`.
        """
        if slices_at_session_started(self) or start_session_after_expiry(self):
            return boundary_event_id
        return boundary_event_id + 1

    @staticmethod
    def _dialogue_stack_patch_from_serialized(
        event_dict: Dict[str, Any],
    ) -> Any:
        """Return the stack patch from classic or ProtoJSON serialised event data.

        Classic flat events store the patch under ``update``. Mantle ProtoJSON
        stores it under ``stack.update``.
        """
        if "update" in event_dict:
            return event_dict["update"]
        stack_payload = event_dict.get("stack")
        if isinstance(stack_payload, dict):
            return stack_payload.get("update", "[]")
        return "[]"

    @staticmethod
    def _last_stack_marker_event_id_from_rows(rows: list) -> Optional[int]:
        """Return the last stack event whose patch applies to an empty stack.

        When full tracker reconstruction fails with a patch error, a stack event
        whose patch can be applied to
        :class:`~rasa.dialogue_understanding.stack.dialogue_stack.DialogueStack.empty`
        without error marks the start of a segment that does not depend on earlier
        stack state.

        Args:
            rows: Event rows with ``id``, ``type_name`` and ``data`` (need not be
                stack-only).

        Returns:
            Event ``id`` of the last such marker, or ``None`` if none found.
        """
        from rasa.dialogue_understanding.stack.dialogue_stack import DialogueStack

        last_marker_id: Optional[int] = None
        for row in rows:
            if row.type_name != DialogueStackUpdated.type_name:
                continue
            try:
                event_dict = json.loads(row.data)
                patch = SQLTrackerStore._dialogue_stack_patch_from_serialized(
                    event_dict
                )
                DialogueStack.empty().update_from_patch(patch)
                last_marker_id = row.id
            except (
                JsonPatchException,
                JsonPointerException,
                json.JSONDecodeError,
                TypeError,
            ):
                continue

        return last_marker_id

    def _try_build_tracker_from_rows(
        self,
        sender_id: str,
        rows: list,
    ) -> Optional[DialogueStateTracker]:
        """Build a tracker from ``rows`` if all events can be replayed.

        Returns ``None`` when reconstruction raises
        :class:`jsonpatch.JsonPatchException`,
        :class:`jsonpointer.JsonPointerException`, :class:`json.JSONDecodeError`,
        or :class:`TypeError` (corrupt row JSON or stack ``update`` payload).
        """
        try:
            return self._build_stored_tracker(sender_id, rows)
        except (
            JsonPatchException,
            JsonPointerException,
            json.JSONDecodeError,
            TypeError,
        ):
            return None

    def _build_tracker_from_event_id(
        self,
        session: "Session",
        sender_id: str,
        min_event_id: int,
    ) -> Optional[DialogueStateTracker]:
        """Fetch from ``min_event_id`` and build a tracker if possible.

        1. Fetch ``id >= min_event_id`` and attempt tracker reconstruction.
        2. If build raises :class:`jsonpatch.JsonPatchException`,
           :class:`jsonpointer.JsonPointerException`, :class:`json.JSONDecodeError`,
           or :class:`TypeError`, scan stack events in the fetched rows for the
           last one whose patch applies to
           :class:`~rasa.dialogue_understanding.stack.dialogue_stack.DialogueStack.empty`
           without error, then retry from that marker (inclusive).

        Args:
            session: Active database session.
            sender_id: Conversation ID.
            min_event_id: Inclusive lower bound on event ``id``.

        Returns:
            Reconstructed :class:`~rasa.shared.core.trackers.DialogueStateTracker`,
            or ``None`` when build fails.
        """
        rows = self._event_query_from_id(session, sender_id, min_event_id).all()
        if not rows:
            return None

        reconstructed_tracker = self._try_build_tracker_from_rows(sender_id, rows)

        if reconstructed_tracker is not None:
            return reconstructed_tracker

        marker_id = self._last_stack_marker_event_id_from_rows(rows)
        if marker_id is None:
            structlogger.debug(
                "sql_tracker_store._build_tracker_from_event_id.no_stack_marker_found",
                sender_id=sender_id,
                min_event_id=min_event_id,
                row_count=len(rows),
            )
            return None
        marker_rows = self._event_query_from_id(session, sender_id, marker_id).all()
        if not marker_rows:
            structlogger.debug(
                "sql_tracker_store._build_tracker_from_event_id.no_marker_rows",
                sender_id=sender_id,
                min_event_id=min_event_id,
                marker_id=marker_id,
            )
            return None

        return self._try_build_tracker_from_rows(sender_id, marker_rows)

    def _build_tracker_from_session_started(
        self,
        session: "Session",
        sender_id: str,
        session_started_event_id: int,
    ) -> Optional[DialogueStateTracker]:
        """Build the latest session of a Mantle store from its ``SessionStarted``.

        There is no widening and no stack-marker retry. ``SessionStarted``
        resets slots and the dialogue stack on replay, so a slice that fails
        to replay fails the same way from any earlier start. Starting later, at
        a stack patch that applies to an empty stack, would replay but drop
        the memory written between ``SessionStarted`` and that patch.

        Args:
            session: Active database session.
            sender_id: Conversation ID.
            session_started_event_id: ``id`` of the latest ``SessionStarted`` row.

        Returns:
            The tracker of the latest session, or ``None`` when the rows are
            gone (deleted since the boundary lookup).

        Raises:
            jsonpatch.JsonPatchException: A stored stack patch does not apply.
            jsonpointer.JsonPointerException: A stored stack patch points at a
                missing frame.
        """
        rows = self._event_query_from_id(
            session, sender_id, session_started_event_id
        ).all()
        if not rows:
            return None
        return self._build_stored_tracker(sender_id, rows)

    def _replay_safe_tracker_from_db(
        self, session: "Session", sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Fetch the minimum replay-safe event prefix for ``sender_id``.

        Uses progressive session-boundary widening to minimise DB I/O while
        preserving the v3.16 replay-safe session-slicing correctness.

        A Mantle store loads from its latest ``SessionStarted`` and does not
        widen (see :meth:`_build_tracker_from_session_started`); a slice that
        fails to replay raises. Otherwise the boundary type is determined by
        the domain session configuration:

        * ``start_session_after_expiry=True`` — boundaries are
          ``ActionExecuted(action_session_start)`` event IDs.
        * ``start_session_after_expiry=False`` — boundaries are
          ``ConversationInactive`` event IDs.

        **Algorithm for a CALM store:**

        1. Query session-boundary IDs for ``sender_id``, newest first.
        2. Try at most :data:`_MAX_SESSION_BOUNDARY_ATTEMPTS` boundaries
           (newest → older).  For each boundary, call
           :meth:`_build_tracker_from_event_id`; if build raises a patch error,
           that helper scans stack events in the fetched prefix for the last
           marker whose patch applies to an empty stack, then retries from that
           event.  Return on the first success.
        3. **Full history** — last resort when all attempted boundaries fail,
           or when the conversation has no boundary. Without a boundary the
           full-history tracker is already the latest session and is returned
           as built, without a second replay.

        Returns ``None`` when no events are stored for ``sender_id``.

        Args:
            session: Current database session.
            sender_id: Conversation ID.

        Returns:
            Replay-safe :class:`~rasa.shared.core.trackers.DialogueStateTracker`
            slice, or ``None`` when no events are stored.
        """
        boundary_ids = self._session_boundary_event_ids(session, sender_id)
        if boundary_ids and slices_at_session_started(self):
            return self._build_tracker_from_session_started(
                session, sender_id, boundary_ids[0]
            )

        # --- Progressive session-boundary widening ---
        for i, boundary_id in enumerate(boundary_ids):
            min_event_id = self._min_fetch_event_id_for_session_boundary(boundary_id)
            tracker = self._build_tracker_from_event_id(
                session, sender_id, min_event_id
            )
            if tracker is not None:
                if i > 0:
                    structlogger.debug(
                        "sql_tracker_store._replay_safe_tracker_from_db"
                        ".widened_to_session_boundary",
                        sender_id=sender_id,
                        boundary_id=boundary_id,
                        boundary_index=i,
                    )
                return tracker

        # --- Full history (last resort) ---
        structlogger.debug(
            "sql_tracker_store._replay_safe_tracker_from_db.widening_to_full_history",
            sender_id=sender_id,
        )
        all_rows = self._event_query_from_id(session, sender_id, None).all()
        if not all_rows:
            return None

        stored_tracker = self._build_stored_tracker(sender_id, all_rows)
        if not boundary_ids:
            # Slicing would start at index 0 and replay these same events again.
            return stored_tracker
        return get_latest_replay_safe_session_tracker(
            stored_tracker,
            start_session_after_expiry=start_session_after_expiry(self),
            session_started_is_boundary=slices_at_session_started(self),
        )

    def _event_to_sql_event_fields(
        self,
        event: Event,
        conversation_id: str,
        user_id: Optional[str],
        use_proto_json: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Build dict of SQLEvent fields from an event.

        Keys: type_name, timestamp, intent_name, action_name, data.

        ``use_proto_json`` follows the tracker store's engine version.
        """
        event_data = event.as_dict()
        serialized = serialise_event(
            event, conversation_id, user_id, use_proto_json=use_proto_json
        )
        intent = event_data.get("parse_data", {}).get("intent", {}).get(INTENT_NAME_KEY)
        action = event_data.get("name")
        return {
            "type_name": event.type_name,
            "timestamp": event.timestamp,
            "intent_name": intent,
            "action_name": action,
            "data": json.dumps(serialized),
        }

    def _build_stored_tracker(
        self,
        sender_id: str,
        serialised_rows: list,
    ) -> DialogueStateTracker:
        """Reconstruct a :class:`DialogueStateTracker` from raw SQL event rows.

        JSON-decodes each row and builds the tracker via
        :meth:`~rasa.shared.core.trackers.DialogueStateTracker.from_dict`. The
        tracker has no ``user_id``: only reads need it, and they set it once
        with :meth:`_set_user_id_from_users_table`, so a save skips that query.

        Args:
            sender_id: Conversation sender ID.
            serialised_rows: Event rows whose ``.data`` field contains the
                JSON-serialised event.

        Returns:
            Reconstructed tracker.
        """
        events = [json.loads(row.data) for row in serialised_rows]
        return DialogueStateTracker.from_dict(sender_id, events, tracker_slots(self))

    def _set_user_id_from_users_table(
        self, session: "Session", tracker: DialogueStateTracker
    ) -> None:
        """Set ``tracker.user_id`` from the users table when a mapping exists."""
        user_id = self._user_id_from_users_table(session, tracker.sender_id)
        if user_id is not None:
            tracker.user_id = user_id

    def _user_id_from_users_table(
        self, session: "Session", sender_id: str
    ) -> Optional[str]:
        """Return the user mapped to ``sender_id`` in the users table, if any."""
        if not self._users_table_exists_on(session.connection()):
            return None
        user_mapping = (
            session.query(self.SQLUser.user_id)
            .filter(self.SQLUser.sender_id == sender_id)
            .one_or_none()
        )
        return user_mapping[0] if user_mapping else None

    def _events_to_insert(
        self, session: "Session", tracker: DialogueStateTracker
    ) -> Iterable[Event]:
        """Return the events of ``tracker`` that ``save_tracker`` must insert."""
        bound_events = pending_new_events()
        if bound_events is None:
            return self._additional_events(session, tracker)
        return bound_events

    def _additional_events(
        self, session: "Session", tracker: DialogueStateTracker
    ) -> Iterator:
        """Return events from the tracker which aren't currently stored.

        The offset into ``tracker.events`` comes from
        :func:`~rasa.api.tracker._storage_context.persisted_event_count` over
        the replay-safe slice returned by :meth:`_replay_safe_tracker_from_db`
        — the same slice that :meth:`retrieve` would have returned.  That is
        ``len(stored_sliced.events)`` unless a Mantle tracker holds events from
        before the stored slice. An empty CALM domain takes the same path,
        because :meth:`retrieve` slices its conversations the same way.
        """
        # Delegate to the shared replay-safe tracker lookup used by retrieve().
        stored_sliced = self._replay_safe_tracker_from_db(session, tracker.sender_id)
        if stored_sliced is None:
            # No events stored at all — this is the first save.
            return itertools.islice(tracker.events, 0, len(tracker.events))

        return itertools.islice(
            tracker.events,
            persisted_event_count(self, stored_sliced, tracker),
            len(tracker.events),
        )

    def _upsert_user_mapping(
        self,
        session: "Session",
        sender_id: str,
        user_id: str,
        conversation_started_timestamp: Optional[float] = None,
    ) -> None:
        """Upsert user mapping in the users table.

        Args:
            session: Database session.
            sender_id: Sender ID to map.
            user_id: User ID to map to sender_id.
            conversation_started_timestamp: Optional timestamp of the first event.
        """
        # Use database-specific upsert syntax
        dialect_name = session.get_bind().dialect.name

        if dialect_name == "postgresql":
            from sqlalchemy.dialects.postgresql import insert as pg_insert

            stmt: Any = pg_insert(self.SQLUser).values(
                sender_id=sender_id,
                user_id=user_id,
                conversation_started_timestamp=conversation_started_timestamp,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=["sender_id"],
                set_={
                    USER_ID: stmt.excluded.user_id,
                    "conversation_started_timestamp": (
                        stmt.excluded.conversation_started_timestamp
                    ),
                },
            )
            session.execute(stmt)
        elif dialect_name == "sqlite":
            from sqlalchemy.dialects.sqlite import insert as sqlite_insert

            stmt = sqlite_insert(self.SQLUser).values(
                sender_id=sender_id,
                user_id=user_id,
                conversation_started_timestamp=conversation_started_timestamp,
            )
            stmt = stmt.on_conflict_do_update(
                set_={
                    USER_ID: stmt.excluded.user_id,
                    "conversation_started_timestamp": (
                        stmt.excluded.conversation_started_timestamp
                    ),
                }
            )
            session.execute(stmt)
        else:
            self._generic_upsert(
                session,
                sender_id,
                user_id,
                conversation_started_timestamp,
            )

    def _update_events_in_place(
        self,
        session: "Session",
        existing_rows: List[Any],
        tracker_to_keep: DialogueStateTracker,
    ) -> int:
        """Update stored event rows in place where content differs.

        Returns count of rows updated.
        """
        updates_count = 0
        use_proto_json = self.uses_proto_json()
        for db_row, new_event in zip(existing_rows, tracker_to_keep.events):
            new_fields = self._event_to_sql_event_fields(
                new_event,
                tracker_to_keep.sender_id,
                tracker_to_keep.user_id,
                use_proto_json=use_proto_json,
            )
            if new_fields["data"] != db_row.data:
                session.execute(
                    sa.update(self.SQLEvent)
                    .where(self.SQLEvent.id == db_row.id)
                    .values(
                        type_name=new_fields["type_name"],
                        timestamp=new_fields["timestamp"],
                        intent_name=new_fields["intent_name"],
                        action_name=new_fields["action_name"],
                        data=new_fields["data"],
                    )
                )
                updates_count += 1
        return updates_count

    def _replace_all_tracker_events(
        self,
        session: "Session",
        tracker_to_keep: DialogueStateTracker,
    ) -> None:
        """Delete all events for sender_id and insert events from tracker_to_keep."""
        session.execute(
            sa.delete(self.SQLEvent).where(
                self.SQLEvent.sender_id == tracker_to_keep.sender_id
            )
        )
        use_proto_json = self.uses_proto_json()
        for event in tracker_to_keep.events:
            fields = self._event_to_sql_event_fields(
                event,
                tracker_to_keep.sender_id,
                tracker_to_keep.user_id,
                use_proto_json=use_proto_json,
            )
            # noinspection PyArgumentList
            session.add(
                self.SQLEvent(
                    sender_id=tracker_to_keep.sender_id,
                    **fields,
                )
            )

    def _query_user_rows(
        self,
        session: "Session",
        user_id: str,
        skip: Optional[int],
        limit: Optional[int],
    ) -> List[Any]:
        """Query the ``users`` table for paginated, ordered sender_ids.

        Fetches ``(sender_id, conversation_started_timestamp)`` rows for the given
        ``user_id``, sorted by ``COALESCE(conversation_started_timestamp, 0)`` then
        ``sender_id`` to produce a stable, deterministic conversation ordering.
        Pagination is applied at the database level via ``OFFSET`` and ``LIMIT``.

        Args:
            session: Active SQLAlchemy session.
            user_id: User whose conversations are being fetched.
            skip: Number of rows to skip (``OFFSET``).
                Ignored when ``None`` or ``<= 0``.
            limit: Maximum rows to return (``LIMIT``).
                Ignored when ``None`` or ``<= 0``.

        Returns:
            List of ``(sender_id, conversation_started_timestamp)`` row tuples in
            conversation order.
        """
        query = (
            session.query(
                self.SQLUser.sender_id,
                self.SQLUser.conversation_started_timestamp,
            )
            .filter(self.SQLUser.user_id == user_id)
            .order_by(
                sa.func.coalesce(
                    self.SQLUser.conversation_started_timestamp, 0.0
                ).asc(),
                self.SQLUser.sender_id.asc(),
            )
        )

        if skip is not None and skip > 0:
            query = query.offset(skip)
        if limit is not None and limit > 0:
            query = query.limit(limit)

        return query.all()

    def _bulk_fetch_event_rows(
        self,
        session: "Session",
        sender_ids: List[str],
    ) -> List[Any]:
        """Fetch all event rows for the given sender_ids in a single query.

        Returns ``(sender_id, data)`` rows ordered by ``sender_id`` then ``id``
        to preserve insertion order within each conversation.

        Args:
            session: Active SQLAlchemy session.
            sender_ids: Sender IDs whose events should be fetched.

        Returns:
            List of ``(sender_id, data)`` row tuples.
        """
        return (
            session.query(
                self.SQLEvent.sender_id,
                self.SQLEvent.data,
            )
            .filter(self.SQLEvent.sender_id.in_(sender_ids))
            .order_by(self.SQLEvent.sender_id, self.SQLEvent.id)
            .all()
        )

    def _group_events_by_sender(
        self,
        ordered_sender_ids: List[str],
        event_rows: List[Any],
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Parse and bucket event rows by sender_id.

        Pre-keys the result dict from ``ordered_sender_ids`` so that the
        conversation order established by :meth:`_query_user_rows` is preserved
        regardless of the order rows arrive from the database. Malformed JSON
        blobs are skipped with a warning rather than raising.

        Args:
            ordered_sender_ids: Conversation-ordered list of sender_ids; determines
                the keys and their insertion order in the returned dict.
            event_rows: ``(sender_id, data)`` rows as returned by
                :meth:`_bulk_fetch_event_rows`.

        Returns:
            Dict mapping each sender_id to its list of parsed event dicts.
        """
        events_by_sender: Dict[str, List[Dict[str, Any]]] = {
            sid: [] for sid in ordered_sender_ids
        }
        for sender_id, data in event_rows:
            if sender_id not in events_by_sender:
                continue
            try:
                events_by_sender[sender_id].append(json.loads(data))
            except (json.JSONDecodeError, TypeError):
                structlogger.warning(
                    "sql_tracker_store.get_serialized_trackers_by_user_id.bad_event_data",
                    event_info=(
                        f"Skipping malformed event JSON for sender_id '{sender_id}'."
                    ),
                )
        return events_by_sender

    def _build_serialized_tracker_dicts(
        self,
        ordered_sender_ids: List[str],
        timestamps: Dict[str, Optional[float]],
        events_by_sender: Dict[str, List[Dict[str, Any]]],
        user_id: str,
    ) -> List[Dict[str, Any]]:
        """Assemble the final serialized tracker dicts in conversation order.

        Args:
            ordered_sender_ids: Conversation-ordered list of sender_ids.
            timestamps: Maps each sender_id to its ``conversation_started_timestamp``
                (may be ``None`` for legacy conversations).
            events_by_sender: Maps each sender_id to its parsed event list.
            user_id: User ID to embed in each dict.

        Returns:
            List of serialized tracker dicts, one per conversation, in the order
            defined by ``ordered_sender_ids``.
        """
        result = []
        for sender_id in ordered_sender_ids:
            raw_ts = timestamps[sender_id]
            events = events_by_sender[sender_id]
            result.append(
                {
                    "sender_id": sender_id,
                    "events": events,
                    USER_ID: user_id,
                    "conversation_started_timestamp": float(raw_ts)
                    if raw_ts is not None
                    else None,
                    "current_session_id": self._current_session_id_from_events(events),
                }
            )
        return result

    def _generic_upsert(
        self,
        session: "Session",
        sender_id: str,
        user_id: str,
        conversation_started_timestamp: Optional[float] = None,
    ) -> None:
        """Use UPDATE expression followed by INSERT if needed.

        This is required for SQL databases other than PostgreSQL and SQLite.
        Implement try-except to handle race conditions.
        Use a savepoint to isolate the upsert operation so rollback doesn't
        affect other pending changes (e.g., events) in the transaction.
        """
        savepoint = session.begin_nested()

        try:
            # Attempt to update existing row first
            update_stmt = (
                sa.update(self.SQLUser)
                .where(self.SQLUser.sender_id == sender_id)
                .values(
                    user_id=user_id,
                    conversation_started_timestamp=conversation_started_timestamp,
                )
            )
            result = session.execute(update_stmt)

            if not isinstance(result, sa.engine.cursor.CursorResult):
                result = cast(sa.engine.cursor.CursorResult, result)

            # If no rows were updated, the row doesn't exist - insert it
            if result.rowcount == 0:
                session.add(
                    self.SQLUser(
                        sender_id=sender_id,
                        user_id=user_id,
                        conversation_started_timestamp=conversation_started_timestamp,
                    )
                )

            # Commit the savepoint - this will flush changes within the savepoint
            # and raise IntegrityError if a constraint violation occurs
            savepoint.commit()
        except sa.exc.IntegrityError:
            # In case of race condition, rollback only the savepoint, not the
            # entire transaction, so events and other pending changes are preserved.
            savepoint.rollback()
            # The row already exists with the correct user_id, so we can
            # continue with the main transaction
