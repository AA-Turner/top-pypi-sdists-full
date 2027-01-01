"""Single-key Redis commands and transactions for the atomic Redis lock store."""

from __future__ import annotations

import random
import sys
from contextlib import contextmanager
from time import sleep as _sleep
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Text

from redis.cluster import RedisCluster
from redis.exceptions import (  # type: ignore[attr-defined]
    AskError,
    AuthenticationError,
    AuthorizationError,
    ClusterDownError,
    ExternalAuthProviderError,
    MaxConnectionsError,
    MovedError,
    ReadOnlyError,
    SlotNotCoveredError,
    TryAgainError,
    WatchError,
)
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

from rasa.api.locks.v1.exceptions import LockError

# Attempts that lost against another worker's write to the key.
MAX_TRANSACTION_ATTEMPTS = 100
# Attempts that failed because the key's node could not be reached, timed
# out, or redirected elsewhere. Each can cost a full socket timeout.
MAX_UNAVAILABLE_ATTEMPTS = 3
# Full jitter, doubling from 1 ms and capped at 8 ms: at most 0.8 s spent
# waiting over all conflicting attempts, about half that on average.
_BACKOFF_BASE_SECONDS = 0.001
_BACKOFF_CAP_SECONDS = 0.008
# TRYAGAIN means a key of the slot is being moved right now.
_TRYAGAIN_WAIT_SECONDS = 0.05
_CONNECTION_ERRORS = (RedisConnectionError, RedisTimeoutError)
# Connection errors that a new attempt would only repeat.
_PERMANENT_ERRORS = (
    AuthenticationError,
    AuthorizationError,
    ExternalAuthProviderError,
    MaxConnectionsError,
)
# Errors after which a cluster's slot table may be stale or the key's node
# may answer again.
_CLUSTER_UNAVAILABLE_ERRORS = (
    MovedError,
    AskError,
    TryAgainError,
    ClusterDownError,
    ReadOnlyError,
    SlotNotCoveredError,
    *_CONNECTION_ERRORS,
)


class WatchedKey:
    """Reads of the watched key, over the connection that holds the WATCH.

    After ``WATCH`` a redis-py pipeline runs commands at once on its own
    connection, so the reads and the ``EXEC`` reach the same server even
    behind an endpoint that may reconnect to another one.
    """

    def __init__(self, pipe: Any, key: Text, asking: bool) -> None:
        """Wrap a pipeline that watches ``key``."""
        self._pipe = pipe
        self._key = key
        self._asking = asking

    def hgetall(self) -> Dict[Any, Any]:
        """Return all fields of the key's hash."""
        _send_asking(self._pipe, self._asking)
        return self._pipe.hgetall(self._key)

    def pttl(self) -> int:
        """Return the key's time to live in milliseconds, negative if none."""
        _send_asking(self._pipe, self._asking)
        return self._pipe.pttl(self._key)


QueueWrites = Callable[[Any], None]
Plan = Callable[[WatchedKey], Optional[QueueWrites]]
# Runs on a single-node client; the flag says whether to send ASKING first.
_Operation = Callable[[Any, bool], Any]


def run_command(red: Any, key: Text, command: Text, fields: Sequence[Text] = ()) -> Any:
    """Run ``command`` on ``key`` with ``fields`` on the node that serves it.

    In a cluster the command goes to the key's node directly, not through
    redis-py's cluster client, and follows redirects, timeouts, and
    connection errors like :func:`run_watched`, within
    ``MAX_UNAVAILABLE_ATTEMPTS``. This reaches an importing node that owns no
    slot yet, which redis-py's cluster client cannot follow an ASK to.
    Outside a cluster it is the client's own command. One call blocks for
    at most three socket timeouts in a cluster, plus the slot table
    refreshes.

    Raises:
        LockError: If the failures exhausted their budget.
    """
    return _run_on_key_node(
        red,
        key,
        lambda client, asking: _send_command(client, key, command, fields, asking),
    )


def run_watched(red: Any, key: Text, plan: Plan) -> List[Any]:
    """Run ``plan``'s writes on ``key`` only if nobody wrote ``key`` meanwhile.

    ``plan`` reads what it needs through the given :class:`WatchedKey` and
    returns a function that queues the writes on the transaction pipeline,
    or None when there is nothing to write. If another client writes ``key``
    between the WATCH and the commit, ``plan`` runs again on fresh data,
    after a short random pause, up to ``MAX_TRANSACTION_ATTEMPTS`` times.

    The transaction always runs on a plain, single-node connection, even for
    a cluster: redis-py's cluster pipeline retries a failed EXEC on a new
    connection that no longer holds the WATCH, which would commit unguarded.
    Losing the connection while watching raises ``WatchError`` in redis-py.
    That, and in a cluster every other failure to reach the key's node,
    counts against ``MAX_UNAVAILABLE_ATTEMPTS`` instead of the conflicts.

    In a cluster an ASK redirect, sent while the key's slot migrates, runs
    the same attempt on the importing node with ``ASKING``. MOVED,
    CLUSTERDOWN, READONLY, an uncovered slot, a timeout, or a connection
    error refresh the slot table, querying a failed node last, before the
    next attempt; TRYAGAIN waits 50 ms instead. Outside a cluster only a lost
    connection is tried again; other connection errors and timeouts are
    raised, after whatever retries the client's own retry policy made.
    Authentication and authorization errors and an exhausted connection pool
    are raised at once in every mode.

    Worst case for one call at the default ``socket_timeout`` of 10 s:

    - Cluster: three attempts, 30 s when each times out once, plus two slot
      table refreshes. A timeout at EXEC costs a second socket timeout,
      because redis-py's pipeline reconnects to send UNWATCH before the
      error leaves it, so a node that hangs from the EXEC on costs 40 s, and
      at most 60 s if every attempt reached EXEC. A refresh is quick while
      another node answers and costs up to one socket timeout per
      unresponsive node otherwise.
    - Sentinel: the client does not retry, so a timeout ends the call after
      one socket timeout, or two when redis-py's UNWATCH on the dropped
      connection times out as well.
    - Standard: as Sentinel once the WATCH succeeded. A ``WATCH`` that times
      out is retried by the client's default retry policy (10 retries with a
      backoff of up to 1 s), so the call can block for 11 socket timeouts
      plus the backoff, about two minutes.

    Returns:
        The results of the queued commands, or an empty list if nothing was
        written.

    Raises:
        LockError: If the conflicts or the failures exhausted their budget.
    """
    return _run_on_key_node(
        red, key, lambda client, asking: _transact(client, key, plan, asking)
    )


def _run_on_key_node(red: Any, key: Text, operation: _Operation) -> Any:
    # A WatchError raised while the caller was already handling an error
    # carries that error as its context too; only a newer one is redis-py's.
    handled_before = sys.exc_info()[1]
    conflicts = 0
    failures = 0
    while True:
        attempt = _Attempt(red, key)
        try:
            return attempt.run(operation)
        except WatchError as error:
            failure = _lost_connection(error, handled_before)
            if failure is None:
                conflicts += 1
                _pause_after_conflict(conflicts, error)
                continue
        except _PERMANENT_ERRORS:
            raise
        except _CLUSTER_UNAVAILABLE_ERRORS as error:
            if not attempt.in_cluster:
                raise
            failure = error
        failures += 1
        _check_failure_budget(failures, failure)
        attempt.recover_from(failure)


def _pause_after_conflict(conflicts: int, error: WatchError) -> None:
    if conflicts >= MAX_TRANSACTION_ATTEMPTS:
        raise LockError(
            f"Could not update the lock after {conflicts} attempts because "
            f"other workers kept changing it."
        ) from error
    _sleep(_backoff_seconds(conflicts))


def _check_failure_budget(failures: int, failure: Exception) -> None:
    if failures >= MAX_UNAVAILABLE_ATTEMPTS:
        raise LockError(
            f"Could not use the lock: Redis failed or redirected {failures} "
            f"attempts. Last error: {type(failure).__name__}: {failure}"
        ) from failure


class _Attempt:
    """One try of the transaction on the server that holds the key."""

    def __init__(self, red: Any, key: Text) -> None:
        self._red = red
        self._key = key
        self.in_cluster = isinstance(red, RedisCluster)
        self._node_name: Optional[Text] = None

    def run(self, operation: _Operation) -> Any:
        if not self.in_cluster:
            return operation(self._red, False)
        node = self._red.get_node_from_key(self._key)
        self._node_name = node.name
        try:
            return operation(self._red.get_redis_connection(node), False)
        except AskError as error:
            if isinstance(error, MovedError):
                raise
            redirect = error
        # Outside the except block, so errors of this try are not chained to
        # the redirect.
        with self._node_client(redirect.host, redirect.port) as client:
            return operation(client, True)

    def recover_from(self, failure: Exception) -> None:
        """Prepare the next attempt after ``failure``."""
        if not self.in_cluster:
            # The client reconnects to its server, or asks Sentinel for the
            # primary, when it next sends a command.
            return
        if isinstance(failure, TryAgainError):
            _sleep(_TRYAGAIN_WAIT_SECONDS)
        elif isinstance(failure, _CONNECTION_ERRORS):
            self._red.nodes_manager.initialize(last_failed_node_name=self._node_name)
        else:
            self._red.nodes_manager.initialize()

    @contextmanager
    def _node_client(self, host: Text, port: int) -> Iterator[Any]:
        """Yield a client of the node at ``host``:``port``.

        A node that owns no slot yet, such as a new node a slot is moving to,
        is missing from the slot table and gets a client for this attempt.
        """
        nodes_manager = self._red.nodes_manager
        host, port = nodes_manager.remap_host_port(host, port)
        node = self._red.get_node(host=host, port=port)
        self._node_name = f"{host}:{port}"
        if node is not None:
            yield self._red.get_redis_connection(node)
            return
        client = nodes_manager.create_redis_node(
            host, port, **nodes_manager.connection_kwargs
        )
        try:
            yield client
        finally:
            client.close()


def _transact(client: Any, key: Text, plan: Plan, asking: bool) -> List[Any]:
    with client.pipeline(transaction=True) as pipe:
        try:
            return _watch_and_commit(pipe, key, plan, asking)
        except _CONNECTION_ERRORS:
            _forget_watch(pipe)
            raise


def _watch_and_commit(pipe: Any, key: Text, plan: Plan, asking: bool) -> List[Any]:
    _send_asking(pipe, asking)
    pipe.watch(key)
    queue_writes = plan(WatchedKey(pipe, key, asking))
    if queue_writes is None:
        # Leaving the pipeline context resets it, which unwatches.
        return []
    _send_asking(pipe, asking)
    pipe.multi()
    queue_writes(pipe)
    return pipe.execute()


def _send_command(
    client: Any, key: Text, command: Text, fields: Sequence[Text], asking: bool
) -> Any:
    if not asking:
        return client.execute_command(command, key, *fields)
    # One pipeline sends ASKING and the command on one connection.
    with client.pipeline(transaction=False) as pipe:
        pipe.execute_command("ASKING")
        pipe.execute_command(command, key, *fields)
        return pipe.execute()[-1]


def _send_asking(pipe: Any, asking: bool) -> None:
    # ASKING lets an importing node serve the next command only. Sent right
    # before MULTI, it covers the queued commands and the EXEC as well.
    # immediate_execute_command sends it now, on the pipeline's connection,
    # even before WATCH, when other commands would be buffered.
    if asking:
        pipe.immediate_execute_command("ASKING")


def _forget_watch(pipe: Any) -> None:
    # A failed connection no longer holds the WATCH. Without this, leaving the
    # pipeline would reconnect to the failed server to send UNWATCH and could
    # block for another socket timeout.
    if pipe.connection is not None:
        pipe.connection.disconnect()
    pipe.watching = False


def _lost_connection(
    error: WatchError, handled_before: Optional[BaseException]
) -> Optional[Exception]:
    """Return the connection error behind ``error``, or None for a conflict.

    redis-py raises ``WatchError`` while handling the connection error or
    timeout that ended the watching connection. An error the caller was
    already handling when the call started is not one of these.
    """
    cause = error.__context__
    if cause is None or cause is handled_before:
        return None
    if isinstance(cause, _PERMANENT_ERRORS):
        raise cause
    if isinstance(cause, _CONNECTION_ERRORS):
        return cause
    return None


def _backoff_seconds(attempt: int) -> float:
    ceiling = min(_BACKOFF_CAP_SECONDS, _BACKOFF_BASE_SECONDS * 2 ** (attempt - 1))
    return random.uniform(0, ceiling)
