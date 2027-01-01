"""Retry Mantle tracker-store calls after refreshing credentials.

CALM keeps this behavior on ``TrackerStore.create``. Mantle stores are v1
stores, so the retry wrapper lives on the integration factory and leaves the
CALM factory untouched. The factory wraps the builtin Redis, Mongo, SQL and
Dynamo stores and every custom store.
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, Optional, Set, TypeVar

import structlog

from rasa.api.tracker._exceptions import (
    UNDECODABLE_CONVERSATION_ERRORS,
    MissingMandatoryEventPropertiesError,
    TrackerStoreClosedError,
)
from rasa.api.tracker._storage_context import shared_save_attempt
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.core.secrets_manager.secret_manager import EndpointResolver
from rasa.core.tracker_stores._store_retry import (
    StoreRebuild,
    is_invalid_value_error,
    is_timeout_error,
    rebuild_timeout_seconds,
)
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.get_logger(__name__)

DEFAULT_RETRIES = 3

T = TypeVar("T")


class CredentialRetryTrackerStore:
    """Retry a v1 tracker store after reloading credentials from the secret manager.

    An error that says the server is slow is re-raised at once
    (``_store_retry`` says which). Other errors reconnect the store and retry.
    The reconnect runs in a worker thread, at most one at a time; calls that
    fail meanwhile wait for it, for at most
    ``RASA_TRACKER_STORE_REBUILD_TIMEOUT_SECONDS``. One call spends at most
    half the conversation lock's lifetime (``TICKET_LOCK_LIFETIME``) on failed
    attempts and reconnect waits, then gives up.

    The v1 contract reconnects the same instance (``close`` then ``connect``),
    so a call that is using the store while it reconnects can fail. That call
    then waits for the reconnect and retries; it does not start another one.

    A call that fails with ``TrackerStoreClosedError`` starts a reconnect only
    if the last reconnect failed and left the store closed. After
    :meth:`close` it is not retried.

    The published base class requires ``connect`` and no ``close``. A custom
    store is therefore reconnected with what it has: its ``close`` runs first
    if it has one, then ``connect`` gets the freshly resolved settings. A
    ``close`` that is a coroutine function runs on the event loop. A
    ``connect`` that raises fails the reconnect; the call is then retried on
    the store as it is.
    """

    def __init__(
        self,
        tracker_store: Any,
        endpoint_config: EndpointConfig,
        retries: int = DEFAULT_RETRIES,
    ) -> None:
        """Wrap ``tracker_store`` and remember the endpoint used to reconnect it."""
        self._tracker_store = tracker_store
        self._endpoint_config = endpoint_config
        self.retries = DEFAULT_RETRIES if retries <= 0 else retries
        self._closed = False
        self._event_loop: Optional[asyncio.AbstractEventLoop] = None
        self._reconnects: StoreRebuild[Any] = StoreRebuild(
            build=self._run_reconnect,
            adopt=self._after_reconnect,
            timeout_seconds=rebuild_timeout_seconds(),
        )

    @property
    def wrapped_tracker_store(self) -> Any:
        """Return the v1 store this wrapper retries."""
        return self._tracker_store

    def __getattr__(self, name: str) -> Any:
        return getattr(self._tracker_store, name)

    async def close(self) -> None:
        """Close the wrapped store without blocking the event loop.

        A reconnect that finishes after this has its store closed again.
        """
        from rasa.core.tracker_stores.tracker_store import close_tracker_store

        self._closed = True
        await close_tracker_store(self._tracker_store)

    @property
    def event_broker(self) -> Any:
        """Return the wrapped store's event broker."""
        return self._tracker_store.event_broker

    @event_broker.setter
    def event_broker(self, event_broker: Any) -> None:
        """Set the event broker on the wrapped store."""
        self._tracker_store.event_broker = event_broker

    @property
    def event_anonymizer(self) -> Any:
        """Return the wrapped store's event anonymizer."""
        return self._tracker_store.event_anonymizer

    @event_anonymizer.setter
    def event_anonymizer(self, event_anonymizer: Any) -> None:
        """Set the event anonymizer on the wrapped store, which streams."""
        self._tracker_store.event_anonymizer = event_anonymizer

    @property
    def engine_version(self) -> Any:
        """Return the wrapped store's engine version."""
        return self._tracker_store.engine_version

    @engine_version.setter
    def engine_version(self, engine_version: Any) -> None:
        """Set the engine version on the wrapped store."""
        self._tracker_store.engine_version = engine_version

    @property
    def use_permissive_slots(self) -> bool:
        """Return the wrapped store's permissive-slots flag."""
        return bool(getattr(self._tracker_store, "use_permissive_slots", False))

    @use_permissive_slots.setter
    def use_permissive_slots(self, use_permissive_slots: bool) -> None:
        """Set the permissive-slots flag on the wrapped store."""
        self._tracker_store.use_permissive_slots = use_permissive_slots

    @property
    def domain(self) -> Any:
        """Return the wrapped store's domain when present."""
        return getattr(self._tracker_store, "domain", None)

    @domain.setter
    def domain(self, domain: Any) -> None:
        """Set the domain on the wrapped store when supported."""
        self._tracker_store.domain = domain

    async def save(self, *args: Any, **kwargs: Any) -> None:
        """Retry saving the tracker.

        Every attempt shares one save record, so events an earlier attempt
        published are not published again.
        """
        with shared_save_attempt():
            await self._retry("save", *args, **kwargs)

    async def retrieve(self, *args: Any, **kwargs: Any) -> Any:
        """Retry retrieving the latest session; raise if every attempt fails.

        Returning ``None`` on exhaustion would look like "no tracker" to the
        turn and to the A2A owner lookup.
        """
        return await self._retry("retrieve", *args, **kwargs)

    async def retrieve_full_tracker(self, *args: Any, **kwargs: Any) -> Any:
        """Retry retrieving every persisted session; raise if every attempt fails."""
        return await self._retry("retrieve_full_tracker", *args, **kwargs)

    async def keys(self, *args: Any, **kwargs: Any) -> Any:
        """Retry listing conversation IDs; raise if every attempt fails.

        An empty list on exhaustion would look like a store without
        conversations to an export or a privacy job.
        """
        return await self._retry("keys", *args, **kwargs)

    async def delete(self, *args: Any, **kwargs: Any) -> None:
        """Retry deleting a tracker; raise if every attempt fails."""
        await self._retry("delete", *args, **kwargs)

    async def update(self, *args: Any, **kwargs: Any) -> None:
        """Retry replacing a tracker; raise if every attempt fails."""
        await self._retry("update", *args, **kwargs)

    async def restart_unreadable_conversation(self, *args: Any, **kwargs: Any) -> None:
        """Retry restarting an unreadable conversation; raise if every attempt fails."""
        await self._retry("restart_unreadable_conversation", *args, **kwargs)

    async def archived_conversation_exists(self, *args: Any, **kwargs: Any) -> bool:
        """Retry the archive check; raise if every attempt fails."""
        return bool(await self._retry("archived_conversation_exists", *args, **kwargs))

    async def get_trackers_by_user_id(self, *args: Any, **kwargs: Any) -> Any:
        """Retry listing a user's trackers; raise if every attempt fails."""
        return await self._retry("get_trackers_by_user_id", *args, **kwargs)

    async def get_serialized_trackers_by_user_id(
        self, *args: Any, **kwargs: Any
    ) -> Any:
        """Retry listing a user's serialized trackers; raise if every attempt fails."""
        return await self._retry("get_serialized_trackers_by_user_id", *args, **kwargs)

    async def _retry(
        self,
        method_name: str,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """Call ``method_name`` on the store, reconnecting it between attempts.

        A slow-server error (see ``is_timeout_error``) is re-raised at once,
        and so is an error that says the stored conversation cannot be
        decoded (``UNDECODABLE_CONVERSATION_ERRORS``) or that the store
        cannot take a value of the call, such as a conversation ID with a NUL
        byte (see ``is_invalid_value_error``).
        After the last attempt, or when the wait for a reconnect times out
        or the call used up its time (``StoreRebuild.call_deadline``), the
        last error is raised. So is the error of a call that met a closed
        store which no reconnect will open again.
        """
        last_error: Exception | None = None
        deadline = self._reconnects.call_deadline()
        for attempt in range(self.retries + 1):
            generation = self._reconnects.generation
            method: Callable[..., Awaitable[T]] = getattr(
                self._tracker_store, method_name
            )
            try:
                return await method(*args, **kwargs)
            except MissingMandatoryEventPropertiesError:
                # The store answered and its events are the problem, so a
                # reconnect does not help.
                raise
            except UNDECODABLE_CONVERSATION_ERRORS as error:
                event = "credential_retry_tracker_store.undecodable_conversation"
                structlogger.warning(
                    event, method=method_name, error_type=type(error).__name__
                )
                structlogger.debug(
                    f"{event}.detail", method=method_name, error=str(error)
                )
                raise
            except Exception as error:
                if is_invalid_value_error(error):
                    event = "credential_retry_tracker_store.invalid_value"
                    structlogger.warning(
                        event, method=method_name, error_type=type(error).__name__
                    )
                    structlogger.debug(
                        f"{event}.detail", method=method_name, error=str(error)
                    )
                    raise
                last_error = error
                self._log_failure(method_name, error)
                if is_timeout_error(error):
                    raise
                if isinstance(
                    error, TrackerStoreClosedError
                ) and not self._closed_store_reopens(generation):
                    break
            if attempt == self.retries:
                break
            if not await self._wait_for_reconnect(method_name, generation, deadline):
                break
        structlogger.warning(
            "credential_retry_tracker_store.failed_exhausted",
            method=method_name,
            retries=self.retries,
            error_type=type(last_error).__name__ if last_error else None,
        )
        if last_error is None:
            raise RuntimeError(f"{method_name} retry loop exhausted without an error.")
        raise last_error

    @staticmethod
    def _log_failure(method_name: str, error: Exception) -> None:
        """Log one failed attempt.

        Driver messages can embed URLs, SQL and parameters, so they stay at
        debug level. An attempt that is retried is logged at debug level
        only: during an outage every call fails ``retries + 1`` times, and
        ``failed_exhausted`` reports the call once.
        """
        error_type = type(error).__name__
        if not is_timeout_error(error):
            structlogger.debug(
                "credential_retry_tracker_store.failed_retrying",
                method=method_name,
                error_type=error_type,
                error=str(error),
            )
            return
        event = "credential_retry_tracker_store.timed_out"
        structlogger.warning(event, method=method_name, error_type=error_type)
        structlogger.debug(f"{event}.detail", method=method_name, error=str(error))

    def _closed_store_reopens(self, generation: int) -> bool:
        """Return whether a call that met the store closed should be retried.

        A reconnect closes the store before it connects it again, so the
        call is retried if a reconnect finished since the call started or is
        running; neither starts another reconnect. If the last reconnect
        failed, the store stayed closed and only another reconnect opens it.
        After :meth:`close` nothing does.
        """
        if self._closed:
            return False
        return (
            self._reconnects.replaces_store_seen_at(generation)
            or self._reconnects.last_failed
        )

    async def _wait_for_reconnect(
        self, method_name: str, generation: int, deadline: float
    ) -> bool:
        """Reconnect the store, or wait for a running reconnect.

        Returns ``False`` when the wait timed out or ``deadline`` passed. A
        failed reconnect is logged and the next attempt runs on the store as
        it is.
        """
        # The reconnect thread runs a coroutine ``close`` on this loop.
        self._event_loop = asyncio.get_running_loop()
        try:
            if await self._reconnects.ensure_rebuilt(generation, deadline):
                return True
        except Exception as reconnect_error:
            structlogger.warning(
                "credential_retry_tracker_store.reconnect_failed",
                method=method_name,
                error_type=type(reconnect_error).__name__,
            )
            structlogger.debug(
                "credential_retry_tracker_store.reconnect_failed.detail",
                method=method_name,
                error=str(reconnect_error),
            )
            return True
        structlogger.warning(
            "credential_retry_tracker_store.reconnect_wait_timed_out",
            method=method_name,
            timeout_seconds=self._reconnects.timeout_seconds,
            call_budget_seconds=self._reconnects.call_budget_seconds,
        )
        return False

    def _after_reconnect(self, _: Any) -> None:
        """Close the store again if the wrapper was closed during the reconnect.

        Otherwise there is nothing to do: ``_reconnect`` reconnects the same
        store in place. Runs on the event loop.
        """
        if not self._closed:
            return
        from rasa.core.tracker_stores.tracker_store import close_tracker_store

        task = asyncio.get_running_loop().create_task(
            close_tracker_store(self._tracker_store)
        )
        _background_closes.add(task)
        task.add_done_callback(_log_background_close_result)

    def _run_reconnect(self) -> Any:
        """Reconnect in a worker thread; looked up per call so tests can patch it.

        Returns:
            The reconnected store, so the rebuild can see whether it reached
            its database.
        """
        self._reconnect()
        return self._tracker_store

    def _reconnect(self) -> None:
        """Reload secrets and connect the wrapped store again.

        Close any previous client/engine first when the backend exposes
        ``close`` / ``dispose``, so reconnect does not leak connections.
        Resolve credentials into a local copy so ``self._endpoint_config`` keeps
        secrets-manager references for the next rotation.
        """
        self._close_wrapped_store()
        resolved = EndpointResolver.update_config(self._endpoint_config)
        params = dict(resolved.kwargs)
        if resolved.url is not None:
            params["url"] = resolved.url
        self._tracker_store.connect(TrackerStoreSettings(params=params))

    def _close_wrapped_store(self) -> None:
        """Best-effort close of the current backend connection."""
        store = self._tracker_store
        for closer_name in ("close", "dispose"):
            closer = getattr(store, closer_name, None)
            if not callable(closer):
                continue
            try:
                result = closer()
                if inspect.isawaitable(result):
                    self._run_on_event_loop(result)
            except Exception as error:
                structlogger.debug(
                    "credential_retry_tracker_store.close_failed",
                    closer=closer_name,
                    error_type=type(error).__name__,
                )
            return
        engine = getattr(store, "engine", None)
        dispose = getattr(engine, "dispose", None)
        if callable(dispose):
            try:
                dispose()
            except Exception as error:
                structlogger.debug(
                    "credential_retry_tracker_store.engine_dispose_failed",
                    error_type=type(error).__name__,
                )

    def _run_on_event_loop(self, awaitable: Awaitable[Any]) -> None:
        """Run the result of a coroutine ``close`` from the reconnect thread.

        An async client belongs to the event loop, so its ``close`` runs
        there while this thread waits, for at most the reconnect timeout.
        Without a running loop, or when called on the loop itself, where
        waiting would block it, the awaitable is discarded.

        Raises:
            Exception: What the ``close`` raised, or ``TimeoutError``.
        """
        loop = self._event_loop
        if loop is None or not loop.is_running() or _on_event_loop():
            _discard_unawaited(awaitable)
            return
        future = asyncio.run_coroutine_threadsafe(_await(awaitable), loop)
        try:
            future.result(timeout=self._reconnects.timeout_seconds)
        finally:
            future.cancel()


async def _await(awaitable: Awaitable[Any]) -> Any:
    return await awaitable


def _on_event_loop() -> bool:
    """Return whether the calling thread runs an event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def _discard_unawaited(awaitable: Any) -> None:
    """Close a coroutine that will not run, so Python does not warn about it."""
    close = getattr(awaitable, "close", None)
    if callable(close):
        close()


# Strong references, so a close task is not garbage-collected before it ends.
_background_closes: Set["asyncio.Task[Any]"] = set()


def _log_background_close_result(task: "asyncio.Task[Any]") -> None:
    _background_closes.discard(task)
    if task.cancelled():
        return
    error = task.exception()
    if error is not None:
        structlogger.debug(
            "credential_retry_tracker_store.close_failed",
            closer="close_after_reconnect",
            error_type=type(error).__name__,
        )
