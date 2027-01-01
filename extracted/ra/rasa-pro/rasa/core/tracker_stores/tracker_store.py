from __future__ import annotations

import asyncio
import os
import threading
from contextlib import contextmanager
from inspect import isawaitable, iscoroutinefunction
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    Iterator,
    List,
    Optional,
    Text,
    Union,
)

import structlog

import rasa.shared.utils.cli
import rasa.shared.utils.common
import rasa.shared.utils.io
from rasa.api.tracker._exceptions import (
    MissingMandatoryEventPropertiesError,
    TrackerStoreTimeout,
)
from rasa.api.tracker._exceptions import (
    TrackerDeserialisationException as TrackerDeserialisationException,
)
from rasa.api.tracker._serialisation import (
    SerializedTrackerAsDict as SerializedTrackerAsDict,
)
from rasa.api.tracker._serialisation import (
    SerializedTrackerAsText as SerializedTrackerAsText,
)
from rasa.api.tracker._serialisation import (
    SerializedTrackerRepresentation as SerializedTrackerRepresentation,
)
from rasa.api.tracker._serialisation import serialise_event as serialise_event
from rasa.api.tracker._serialisation import serialise_events as serialise_events
from rasa.api.tracker._serialisation import (
    serialise_events_for_broker as serialise_events_for_broker,
)
from rasa.api.tracker._storage_context import (
    recording_save_attempt,
    require_stored_event_identity,
)
from rasa.api.tracker.v1.base import BaseTrackerStore as V1BaseTrackerStore
from rasa.api.tracker.v1.in_memory import InMemoryTrackerStore as V1InMemoryTrackerStore
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.core.brokers.broker import EventBroker
from rasa.core.brokers.broker_only_metadata import with_broker_only_metadata
from rasa.exceptions import TrackerStoreUnavailable
from rasa.plugin import plugin_manager
from rasa.shared.core.domain import Domain
from rasa.shared.core.events import Event
from rasa.shared.core.trackers import (
    DialogueStateTracker,
    get_latest_replay_safe_session_tracker,
)
from rasa.shared.exceptions import ConnectionException, RasaException
from rasa.tracing.constants import FAIL_SAFE_TRACKER_STORE_ERROR_METRIC_NAME
from rasa.tracing.metric_instrument_provider import MetricInstrumentProvider
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.get_logger(__name__)


def check_if_tracker_store_async(tracker_store: TrackerStore) -> bool:
    """Evaluates if a tracker store object is async based on implementation of methods.

    :param tracker_store: tracker store object we're evaluating
    :return: if the tracker store correctly implements all async methods
    """
    return all(
        iscoroutinefunction(getattr(tracker_store, method))
        for method in _get_async_tracker_store_methods()
    )


async def close_tracker_store(tracker_store: Any) -> None:
    """Close ``tracker_store`` if it defines ``close``, sync or async.

    A sync ``close`` (e.g. SQLAlchemy ``engine.dispose()``) blocks, so it runs
    in a daemon thread to keep the event loop free. A daemon thread is not
    joined when the interpreter exits, so a sync close that hangs past the
    shutdown budget does not delay process exit. A coroutine returned by a sync
    ``close`` is awaited on the loop.
    """
    closer = getattr(tracker_store, "close", None)
    if not callable(closer):
        return
    if iscoroutinefunction(closer):
        await closer()
        return
    result = await _run_in_daemon_thread(closer)
    if isawaitable(result):
        await result


async def _run_in_daemon_thread(function: Callable[[], Any]) -> Any:
    """Run ``function`` in a new daemon thread and await its result.

    Unlike ``asyncio.to_thread``, whose worker threads are joined at
    interpreter exit, the thread is abandoned if the process exits first.
    Cancelling the await does not stop ``function``.
    """
    loop = asyncio.get_running_loop()
    outcome: asyncio.Future = loop.create_future()

    def resolve(result: Any, error: Optional[Exception]) -> None:
        if outcome.done():
            return
        if error is not None:
            outcome.set_exception(error)
        else:
            outcome.set_result(result)

    def run() -> None:
        result, error = None, None
        try:
            result = function()
        except Exception as exception:
            error = exception
        try:
            loop.call_soon_threadsafe(resolve, result, error)
        except RuntimeError:
            # The loop closed while the close was running; nobody waits.
            pass

    threading.Thread(target=run, name="tracker-store-close", daemon=True).start()
    return await outcome


def _get_async_tracker_store_methods() -> List[str]:
    return [
        attribute
        for attribute in dir(TrackerStore)
        if iscoroutinefunction(getattr(TrackerStore, attribute))
    ]


class TrackerStore(V1BaseTrackerStore):
    """Compatibility base for existing ``rasa.core`` tracker stores.

    Lifecycle helpers come from the v1 ``BaseTrackerStore``. This class keeps
    the Domain-backed constructor and ``create`` factory for CALM callers.
    """

    def __init__(
        self,
        domain: Optional[Domain],
        event_broker: Optional[EventBroker] = None,
        **kwargs: Dict[Text, Any],
    ) -> None:
        """Create a TrackerStore.

        Args:
            domain: The `Domain` to initialize the `DialogueStateTracker`.
            event_broker: An event broker to publish any new events to another
                destination.
            kwargs: Additional kwargs.
        """
        super().__init__()
        self._domain = domain or Domain.empty()
        self.event_broker = event_broker
        self.max_event_history: Optional[int] = None
        self.use_permissive_slots = False

    def connect(self, settings: TrackerStoreSettings) -> None:
        """CALM stores continue to configure themselves in their constructors."""

    def _tracker_slots(self) -> Optional[List[Any]]:
        """Return CALM domain slots, unless permissive Mantle slots are enabled."""
        return None if self.use_permissive_slots else self.domain.slots

    def init_tracker(
        self, sender_id: str, user_id: Optional[str] = None
    ) -> DialogueStateTracker:
        """Return a domain-backed tracker for CALM compatibility."""
        return DialogueStateTracker(
            sender_id,
            self._tracker_slots(),
            max_event_history=self.max_event_history,
            user_id=user_id,
        )

    async def get_or_create_full_tracker(
        self,
        sender_id: str,
        append_action_listen: bool = True,
    ) -> DialogueStateTracker:
        """Preserve CALM's ``sender_id`` keyword while using the v1 lifecycle."""
        return await V1BaseTrackerStore.get_or_create_full_tracker(
            self,
            sender_id,
            append_action_listen=append_action_listen,
        )

    async def _stream_new_events(
        self,
        event_broker: Any,
        new_events: List[Event],
        sender_id: str,
        user_id: Optional[str] = None,
    ) -> None:
        """Publish in the event format selected by the loaded CALM/Mantle model.

        Only this publish adds the metadata attached with
        :func:`~rasa.core.brokers.broker_only_metadata.attach_broker_only_metadata`.
        """
        if self.uses_proto_json():
            bodies = serialise_events_for_broker(
                [with_broker_only_metadata(event) for event in new_events],
                sender_id,
                user_id,
            )
            # Handed over whole, so a transport with per-request overhead pays
            # it once and keeps these events together and in order. The base
            # class publishes them one at a time, which is what this loop used
            # to do, so brokers that cannot use the batch are unaffected.
            event_broker.publish_batch(bodies)
            return

        for event in new_events:
            body = event.as_dict()
            body["metadata"] = {
                **body.get("metadata", {}),
                "rasa_environment": os.environ.get("RASA_ENVIRONMENT"),
            }
            event_broker.publish({"sender_id": sender_id, "user_id": user_id, **body})

    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Bridge the v1 storage port to an existing CALM ``save`` override."""
        await self.save(tracker)

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Bridge the v1 storage port to an existing CALM ``retrieve`` override."""
        return await self.retrieve(conversation_id)

    async def tracker_keys(self) -> Iterable[str]:
        """Bridge the v1 storage port to an existing CALM ``keys`` override."""
        return await self.keys()

    @staticmethod
    def create(
        obj: Union[TrackerStore, EndpointConfig, None],
        domain: Optional[Domain] = None,
        event_broker: Optional[EventBroker] = None,
    ) -> TrackerStore:
        """Factory to create a tracker store."""
        if isinstance(obj, TrackerStore):
            return obj

        import pymongo.errors
        import sqlalchemy.exc
        from botocore.exceptions import BotoCoreError, ClientError

        try:
            _tracker_store = plugin_manager().hook.create_tracker_store(
                endpoint_config=obj,
                domain=domain,
                event_broker=event_broker,
            )

            tracker_store = (
                _tracker_store
                if _tracker_store
                else create_tracker_store(obj, domain, event_broker)
            )

            return tracker_store
        except (
            BotoCoreError,
            ClientError,
            pymongo.errors.ConnectionFailure,
            sqlalchemy.exc.OperationalError,
            ConnectionError,
            pymongo.errors.OperationFailure,
        ) as error:
            raise ConnectionException(
                "Cannot connect to tracker store." + str(error)
            ) from error

    async def save(
        self, tracker: DialogueStateTracker, *, timeout: Optional[float] = None
    ) -> None:
        """Save method that will be overridden by specific tracker."""
        raise NotImplementedError()

    async def retrieve(self, sender_id: Text) -> Optional[DialogueStateTracker]:
        """Retrieves tracker for the latest conversation session."""
        raise NotImplementedError()

    async def delete(self, sender_id: str) -> None:
        """Delete tracker for the given sender_id."""
        raise NotImplementedError()

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Replace an existing tracker with a new one."""
        raise NotImplementedError()

    async def keys(self) -> Iterable[Text]:
        """Returns the set of values for the tracker store's primary key."""
        raise NotImplementedError()

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieves serialized trackers for a given user_id without event replay."""
        raise NotImplementedError()

    @property
    def domain(self) -> Domain:
        """Returns the domain of the tracker store."""
        return self._domain

    @domain.setter
    def domain(self, domain: Optional[Domain]) -> None:
        self._domain = domain or Domain.empty()


class InMemoryTrackerStore(V1InMemoryTrackerStore, TrackerStore):
    """Compatibility import for the v1 in-memory tracker store."""

    def __init__(
        self,
        domain: Domain,
        event_broker: Optional[EventBroker] = None,
        **kwargs: Dict[Text, Any],
    ) -> None:
        """Initializes the tracker store."""
        self.store: Dict[Text, Text] = {}
        self.unreadable_conversations: Dict[Text, Text] = {}
        TrackerStore.__init__(self, domain, event_broker, **kwargs)

    def init_tracker(
        self, sender_id: str, user_id: Optional[str] = None
    ) -> DialogueStateTracker:
        """Use the CALM domain when rebuilding an in-memory tracker."""
        return TrackerStore.init_tracker(self, sender_id, user_id)

    async def save(
        self, tracker: DialogueStateTracker, *, timeout: Optional[float] = None
    ) -> None:
        """Run the Rasa-owned lifecycle before persisting in memory."""
        await V1BaseTrackerStore.save(self, tracker, timeout=timeout)

    async def retrieve(self, sender_id: str) -> Optional[DialogueStateTracker]:
        """Retrieve the latest session using the shared session policy."""
        from rasa.api.tracker._storage_context import (
            require_stored_event_identity,
            slices_at_session_started,
            start_session_after_expiry,
        )

        tracker = await self.retrieve_tracker(sender_id)
        if tracker is None:
            return None
        latest_session = get_latest_replay_safe_session_tracker(
            tracker,
            start_session_after_expiry=start_session_after_expiry(self),
            session_started_is_boundary=slices_at_session_started(self),
        )
        require_stored_event_identity(self, latest_session)
        return latest_session

    async def retrieve_full_tracker(
        self, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieve all sessions from the v1 in-memory backend."""
        tracker = await self.retrieve_tracker(sender_id)
        if tracker is not None:
            require_stored_event_identity(self, tracker)
        return tracker

    async def keys(self) -> Iterable[Text]:
        """Return conversation IDs from the v1 in-memory backend."""
        return await self.tracker_keys()

    async def _stream_new_events(
        self,
        event_broker: Any,
        new_events: List[Event],
        sender_id: str,
        user_id: Optional[str] = None,
    ) -> None:
        """Use CALM-compatible event serialization."""
        await TrackerStore._stream_new_events(
            self, event_broker, new_events, sender_id, user_id
        )


def validate_port(port: Any) -> Optional[int]:
    """Ensure that port can be converted to integer.

    Raises:
        RasaException if port cannot be cast to integer.
    """
    if port is not None and not isinstance(port, int):
        try:
            port = int(port)
        except ValueError as e:
            raise RasaException(f"The port '{port}' cannot be cast to integer.") from e

    return port


class FailSafeTrackerStore(TrackerStore):
    """Tracker store wrapper that reports every store failure the same way.

    Any ``Exception`` the wrapped store raises from a read, a save, ``keys``,
    ``delete`` or ``update`` is logged and counted once, then raised as
    :class:`~rasa.exceptions.TrackerStoreUnavailable` with the original error
    as its ``__cause__``. That includes a timeout, a closed store, and the last
    error of a retry wrapper below. There is no fallback store: a turn whose
    tracker cannot be read or saved fails.

    A cancellation passes through, and so does a ``TrackerStoreUnavailable``
    raised below, which is already reported. So does ``NotImplementedError``:
    a store without an operation, such as deletion, is not unavailable, and
    callers answer that case themselves.
    """

    def __init__(
        self,
        tracker_store: Union[TrackerStore, V1BaseTrackerStore],
    ) -> None:
        """Create a `FailSafeTrackerStore`.

        Args:
            tracker_store: The store to forward to.
        """
        self._tracker_store = tracker_store

        wrapped_domain = (
            tracker_store.domain if isinstance(tracker_store, TrackerStore) else None
        )
        super().__init__(wrapped_domain, tracker_store.event_broker)
        # TrackerLifecycleMixin assigns ``self.domain = None``, which our setter
        # forwards onto the wrapped store. Put the store's domain back.
        if wrapped_domain is not None and hasattr(self._tracker_store, "domain"):
            self._tracker_store.domain = wrapped_domain

    @property
    def domain(self) -> Domain:
        """Returns the domain of the wrapped tracker store."""
        wrapped_domain = getattr(self._tracker_store, "domain", None)
        if wrapped_domain is not None:
            return wrapped_domain
        return self._domain

    @domain.setter
    def domain(self, domain: Optional[Domain]) -> None:
        if hasattr(self._tracker_store, "domain"):
            self._tracker_store.domain = domain
        self._domain = domain or Domain.empty()

    @property
    def use_permissive_slots(self) -> bool:
        """Returns the permissive-slots setting of the wrapped tracker store."""
        return bool(getattr(self._tracker_store, "use_permissive_slots", True))

    @use_permissive_slots.setter
    def use_permissive_slots(self, use_permissive_slots: bool) -> None:
        if hasattr(self._tracker_store, "use_permissive_slots"):
            self._tracker_store.use_permissive_slots = use_permissive_slots

    @property
    def engine_version(self) -> Optional[str]:
        """Return the engine version of the wrapped tracker store."""
        return self._tracker_store.engine_version

    @engine_version.setter
    def engine_version(self, engine_version: Optional[str]) -> None:
        """Set the engine version on the wrapped tracker store."""
        self._tracker_store.engine_version = engine_version

    def _persisted_events_store_token(self) -> int:
        """Name the wrapped store, which ``retrieve`` and ``save`` forward to."""
        return self._wrapped_store_token(self._tracker_store)

    async def close(self) -> None:
        """Close the wrapped store."""
        await close_tracker_store(self._tracker_store)

    async def retrieve(self, sender_id: Text) -> Optional[DialogueStateTracker]:
        """Calls `retrieve` method of the wrapped tracker store.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("retrieve"):
            return await self._tracker_store.retrieve(sender_id)

    async def retrieve_tracker(self, sender_id: Text) -> Optional[DialogueStateTracker]:
        """Reads the wrapped store without the identity guard.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("retrieve"):
            return await self._tracker_store.retrieve_tracker(sender_id)

    async def keys(self) -> Iterable[Text]:
        """Calls `keys` method of the wrapped tracker store.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("keys"):
            return await self._tracker_store.keys()

    async def save(
        self, tracker: DialogueStateTracker, *, timeout: Optional[float] = None
    ) -> None:
        """Calls `save` method of the wrapped tracker store.

        The store writes before it publishes (see
        ``TrackerLifecycleMixin.save``), so a turn that was not stored is not
        published to the event broker.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with recording_save_attempt(), self._reporting_store_failure("save"):
            await self._tracker_store.save(tracker, timeout=timeout)

    async def delete(self, sender_id: Text) -> None:
        """Delete tracker for the given sender_id.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("delete"):
            await self._tracker_store.delete(sender_id)

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Replace an existing tracker with a new one.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("update"):
            await self._tracker_store.update(
                tracker, apply_deletion_only=apply_deletion_only
            )

    async def restart_unreadable_conversation(
        self, sender_id: Text, *, archive_retention_seconds: Optional[int] = None
    ) -> None:
        """Restart an unreadable conversation on the wrapped tracker store.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("restart_unreadable_conversation"):
            await self._tracker_store.restart_unreadable_conversation(
                sender_id, archive_retention_seconds=archive_retention_seconds
            )

    async def archived_conversation_exists(self, conversation_id: Text) -> bool:
        """Ask the wrapped tracker store whether it archived the conversation.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("archived_conversation_exists"):
            return await self._tracker_store.archived_conversation_exists(
                conversation_id
            )

    async def retrieve_full_tracker(
        self, sender_id: Text
    ) -> Optional[DialogueStateTracker]:
        """Calls `retrieve_full_tracker` method of the wrapped tracker store.

        Args:
            sender_id: The sender id of the tracker to retrieve.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("retrieve_full_tracker"):
            return await self._tracker_store.retrieve_full_tracker(sender_id)

    async def get_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Calls `get_trackers_by_user_id` method of the wrapped tracker store.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("get_trackers_by_user_id"):
            return await self._tracker_store.get_trackers_by_user_id(
                user_id, limit=limit, skip=skip
            )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Return the serialized trackers of ``user_id`` from the wrapped store.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Optional maximum number of trackers to return.
            skip: Optional number of trackers to skip.

        Returns:
            List of serialized tracker dicts.

        Raises:
            TrackerStoreUnavailable: If the store fails.
        """
        with self._reporting_store_failure("get_serialized_trackers_by_user_id"):
            return await self._tracker_store.get_serialized_trackers_by_user_id(
                user_id, limit=limit, skip=skip
            )

    @contextmanager
    def _reporting_store_failure(self, operation: str) -> Iterator[None]:
        """Raise ``TrackerStoreUnavailable`` for an error of the call made inside.

        The error is logged and counted here, once.
        """
        try:
            yield
        except (
            TrackerStoreUnavailable,
            MissingMandatoryEventPropertiesError,
            NotImplementedError,
        ):
            # Not outages: the store answered, or does not support the call.
            raise
        except Exception as error:
            _count_tracker_store_error(operation, error)
            self._log_tracker_store_error(operation, error)
            raise TrackerStoreUnavailable(operation) from error

    def _log_tracker_store_error(self, operation: str, error: Exception) -> None:
        """Log a failed store call.

        The error message and traceback go to the debug log only: a driver
        message can carry the host, the statement and its parameters, and
        rendering a traceback for every failed call of an outage stalls the
        event loop. The caller that fails the turn logs the error line.
        """
        structlogger.warning(
            "fail_safe_tracker_store.store_error",
            event_info="A tracker store call failed. Failing the request.",
            operation=operation,
            store=type(self._tracker_store).__name__,
            error_type=type(error).__name__,
            timed_out=isinstance(error, TrackerStoreTimeout),
        )
        structlogger.debug(
            "fail_safe_tracker_store.store_error.detail",
            operation=operation,
            exc_info=error,
        )


def _count_tracker_store_error(operation: str, error: Exception) -> None:
    """Count a primary tracker store error; a no-op when metrics are off."""
    counter = MetricInstrumentProvider().get_instrument(
        FAIL_SAFE_TRACKER_STORE_ERROR_METRIC_NAME
    )
    if counter is None:
        return
    counter.add(1, {"operation": operation, "error_type": type(error).__name__})


def _create_from_endpoint_config(
    endpoint_config: Optional[EndpointConfig] = None,
    domain: Optional[Domain] = None,
    event_broker: Optional[EventBroker] = None,
) -> TrackerStore:
    """Given an endpoint configuration, create a proper tracker store object."""
    from rasa.core.tracker_stores.dynamo_tracker_store import DynamoTrackerStore
    from rasa.core.tracker_stores.mongo_tracker_store import MongoTrackerStore
    from rasa.core.tracker_stores.redis_tracker_store import (
        RedisTrackerStore,
    )
    from rasa.core.tracker_stores.sql_tracker_store import SQLTrackerStore

    domain = domain or Domain.empty()
    if endpoint_config is None or endpoint_config.type is None:
        # default tracker store if no type is set
        tracker_store: TrackerStore = InMemoryTrackerStore(domain, event_broker)
    elif endpoint_config.type.lower() == "redis":
        tracker_store = RedisTrackerStore(
            domain=domain,
            host=endpoint_config.url,
            event_broker=event_broker,
            **endpoint_config.kwargs,
        )
    elif endpoint_config.type.lower() == "mongod":
        tracker_store = MongoTrackerStore(
            domain=domain,
            host=endpoint_config.url,
            event_broker=event_broker,
            **endpoint_config.kwargs,
        )
    elif endpoint_config.type.lower() == "sql":
        tracker_store = SQLTrackerStore(
            domain=domain,
            host=endpoint_config.url,
            event_broker=event_broker,
            **endpoint_config.kwargs,
        )
    elif endpoint_config.type.lower() == "dynamo":
        tracker_store = DynamoTrackerStore(
            domain=domain, event_broker=event_broker, **endpoint_config.kwargs
        )
    else:
        tracker_store = _load_from_module_name_in_endpoint_config(
            domain, endpoint_config, event_broker
        )

    structlogger.debug(
        "tracker_store.create_tracker_store_from_endpoint_config",
        event_info=f"Connected to {tracker_store.__class__.__name__}.",
    )

    return tracker_store


def _load_from_module_name_in_endpoint_config(
    domain: Domain, store: EndpointConfig, event_broker: Optional[EventBroker] = None
) -> TrackerStore:
    """Initializes a custom tracker.

    Defaults to the InMemoryTrackerStore if the module path can not be found.

    Args:
        domain: defines the universe in which the assistant operates
        store: the specific tracker store
        event_broker: an event broker to publish events

    Returns:
        a tracker store from a specified type in a stores endpoint configuration
    """
    try:
        tracker_store_class = rasa.shared.utils.common.class_from_module_path(
            store.type
        )

        return tracker_store_class(
            host=store.url,
            domain=domain,
            event_broker=event_broker,
            **store.kwargs,
        )
    except (AttributeError, ImportError):
        rasa.shared.utils.io.raise_warning(
            f"Tracker store with type '{store.type}' not found. "
            f"Using `InMemoryTrackerStore` instead."
        )
        return InMemoryTrackerStore(domain)


def create_tracker_store(
    endpoint_config: Optional[EndpointConfig],
    domain: Optional[Domain] = None,
    event_broker: Optional[EventBroker] = None,
) -> TrackerStore:
    """Creates a tracker store based on the current configuration."""
    tracker_store = _create_from_endpoint_config(endpoint_config, domain, event_broker)

    if not check_if_tracker_store_async(tracker_store):
        rasa.shared.utils.io.raise_deprecation_warning(
            f"Tracker store implementation "
            f"{tracker_store.__class__.__name__} "
            f"is not asynchronous. Non-asynchronous tracker stores "
            f"are currently deprecated and will be removed in 4.0. "
            f"Please make the following methods async: "
            f"{_get_async_tracker_store_methods()}"
        )
        tracker_store = AwaitableTrackerStore(tracker_store)

    return tracker_store


class AwaitableTrackerStore(TrackerStore):
    """Wraps a tracker store so it can be implemented with async overrides."""

    def __init__(
        self,
        tracker_store: TrackerStore,
    ) -> None:
        """Create a `AwaitableTrackerStore`.

        Args:
            tracker_store: the wrapped tracker store.
        """
        self._tracker_store = tracker_store

        wrapped_domain = tracker_store.domain
        super().__init__(wrapped_domain, tracker_store.event_broker)
        # TrackerLifecycleMixin assigns ``self.domain = None``, which our setter
        # forwards onto the wrapped store as ``Domain.empty()``. Restore it.
        self._tracker_store.domain = wrapped_domain or Domain.empty()

    @property
    def wrapped_tracker_store(self) -> TrackerStore:
        """Return the synchronous tracker store this wrapper awaits."""
        return self._tracker_store

    @property
    def domain(self) -> Domain:
        """Returns the domain of the primary tracker store."""
        return self._tracker_store.domain

    @domain.setter
    def domain(self, domain: Optional[Domain]) -> None:
        """Setter method to modify the wrapped tracker store's domain field."""
        self._tracker_store.domain = domain or Domain.empty()

    @property
    def use_permissive_slots(self) -> bool:
        """Returns the permissive-slots setting of the wrapped tracker store."""
        return self._tracker_store.use_permissive_slots

    @use_permissive_slots.setter
    def use_permissive_slots(self, use_permissive_slots: bool) -> None:
        """Setter to modify the wrapped tracker store's permissive-slots field."""
        self._tracker_store.use_permissive_slots = use_permissive_slots

    @property
    def engine_version(self) -> Optional[str]:
        """Return the engine version of the wrapped tracker store."""
        return self._tracker_store.engine_version

    @engine_version.setter
    def engine_version(self, engine_version: Optional[str]) -> None:
        """Set the engine version on the wrapped tracker store."""
        self._tracker_store.engine_version = engine_version

    def _persisted_events_store_token(self) -> int:
        """Name the wrapped store, which ``retrieve`` and ``save`` forward to."""
        return self._wrapped_store_token(self._tracker_store)

    async def close(self) -> None:
        """Close the wrapped tracker store."""
        await close_tracker_store(self._tracker_store)

    @staticmethod
    def create(
        obj: Union[TrackerStore, EndpointConfig, None],
        domain: Optional[Domain] = None,
        event_broker: Optional[EventBroker] = None,
    ) -> TrackerStore:
        """Wrapper to call `create` method of primary tracker store."""
        if isinstance(obj, TrackerStore):
            return AwaitableTrackerStore(obj)
        elif isinstance(obj, EndpointConfig):
            return AwaitableTrackerStore(_create_from_endpoint_config(obj))
        else:
            raise ValueError(
                f"{type(obj).__name__} supplied "
                f"but expected object of type {TrackerStore.__name__} or "
                f"of type {EndpointConfig.__name__}."
            )

    async def retrieve(self, sender_id: Text) -> Optional[DialogueStateTracker]:
        """Wrapper to call `retrieve` method of primary tracker store."""
        result = self._tracker_store.retrieve(sender_id)
        return await result if isawaitable(result) else result

    async def keys(self) -> Iterable[Text]:
        """Wrapper to call `keys` method of primary tracker store."""
        result = self._tracker_store.keys()
        return await result if isawaitable(result) else result

    async def save(
        self, tracker: DialogueStateTracker, *, timeout: Optional[float] = None
    ) -> None:
        """Wrapper to call `save` method of primary tracker store."""
        result = self._tracker_store.save(tracker, timeout=timeout)
        return await result if isawaitable(result) else result

    async def delete(self, sender_id: Text) -> None:
        """Delete tracker for the given sender_id."""
        result = self._tracker_store.delete(sender_id)
        return await result if isawaitable(result) else result

    async def restart_unreadable_conversation(
        self, sender_id: Text, *, archive_retention_seconds: Optional[int] = None
    ) -> None:
        """Wrapper to call `restart_unreadable_conversation` of the primary store."""
        result = self._tracker_store.restart_unreadable_conversation(
            sender_id, archive_retention_seconds=archive_retention_seconds
        )
        return await result if isawaitable(result) else result

    async def archived_conversation_exists(self, conversation_id: Text) -> bool:
        """Wrapper to call `archived_conversation_exists` of the primary store."""
        result = self._tracker_store.archived_conversation_exists(conversation_id)
        return bool(await result if isawaitable(result) else result)

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Replace an existing tracker with a new one."""
        result = self._tracker_store.update(
            tracker, apply_deletion_only=apply_deletion_only
        )
        return await result if isawaitable(result) else result

    async def retrieve_full_tracker(
        self, conversation_id: Text
    ) -> Optional[DialogueStateTracker]:
        """Wrapper to call `retrieve_full_tracker` method of primary tracker store."""
        result = self._tracker_store.retrieve_full_tracker(conversation_id)
        return await result if isawaitable(result) else result

    async def get_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Wrapper to call `get_trackers_by_user_id` method of primary tracker store."""
        result = self._tracker_store.get_trackers_by_user_id(
            user_id, limit=limit, skip=skip
        )
        return await result if isawaitable(result) else result

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Delegates to the wrapped tracker store.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Optional maximum number of trackers to return.
            skip: Optional number of trackers to skip.

        Returns:
            List of serialized tracker dicts.
        """
        result = self._tracker_store.get_serialized_trackers_by_user_id(
            user_id, limit=limit, skip=skip
        )
        return await result if isawaitable(result) else result
