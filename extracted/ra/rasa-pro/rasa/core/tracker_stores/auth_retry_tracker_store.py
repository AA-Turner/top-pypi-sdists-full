import asyncio
from contextlib import contextmanager
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    Iterable,
    Iterator,
    List,
    Optional,
    Set,
    Text,
    TypeVar,
)

import structlog

from rasa.api.tracker._exceptions import (
    UNDECODABLE_CONVERSATION_ERRORS,
    MissingMandatoryEventPropertiesError,
    TrackerStoreClosedError,
)
from rasa.api.tracker._storage_context import shared_save_attempt
from rasa.core.brokers.broker import EventBroker
from rasa.core.secrets_manager.secret_manager import EndpointResolver
from rasa.core.tracker_stores._store_retry import (
    StoreRebuild,
    is_invalid_value_error,
    is_timeout_error,
    rebuild_timeout_seconds,
)
from rasa.core.tracker_stores.tracker_store import (
    TrackerStore,
    close_tracker_store,
    create_tracker_store,
)
from rasa.shared.core.domain import Domain
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.get_logger(__name__)

DEFAULT_RETRIES = 3

ResultT = TypeVar("ResultT")


class AuthRetryTrackerStore(TrackerStore):
    """Tracker store wrapper which implements retry mechanism in every abstract method.

    After a failed call the wrapper reloads credentials from the secret
    manager, builds a new store and retries. An error that says the server is
    slow is re-raised at once (``_store_retry`` says which), and so is one
    that says the stored conversation cannot be decoded.

    The rebuild runs in a worker thread, at most one at a time; calls that fail
    meanwhile wait for it, for at most ``RASA_TRACKER_STORE_REBUILD_TIMEOUT_SECONDS``.
    One call spends at most half the conversation lock's lifetime
    (``TICKET_LOCK_LIFETIME``) on failed attempts and rebuild waits, then
    gives up.
    The new store is swapped in first. The old one is closed once no call is
    using it any more.

    A call that fails with ``TrackerStoreClosedError`` never starts a rebuild.
    It is retried only on a store that replaced the closed one.
    """

    def __init__(
        self,
        domain: "Domain",
        endpoint_config: "EndpointConfig",
        retries: int = DEFAULT_RETRIES,
        event_broker: Optional["EventBroker"] = None,
    ) -> None:
        """Initialise the tracker store wrapper."""
        self.retries = self.validate_retries(retries)
        self.endpoint_config = endpoint_config
        self._calls_in_flight: Dict[int, int] = {}
        self._retired_stores: Dict[int, TrackerStore] = {}
        self._closed = False

        self._tracker_store = self.recreate_tracker_store(domain, event_broker)
        self._rebuild: StoreRebuild[TrackerStore] = StoreRebuild(
            build=self._build_replacement_store,
            adopt=self._adopt_store,
            timeout_seconds=rebuild_timeout_seconds(),
        )

        super().__init__(domain, event_broker)
        # TrackerLifecycleMixin assigns ``self.domain = None``, and our setter
        # forwards that onto the wrapped store as ``Domain.empty()``. Restore
        # the domain the wrap was created with.
        self._tracker_store.domain = domain or Domain.empty()

    @property
    def domain(self) -> Domain:
        """Returns the domain of the wrapped tracker store."""
        return self._tracker_store.domain

    @domain.setter
    def domain(self, domain: Optional[Domain]) -> None:
        """Sets the domain of wrapped tracker store."""
        self._tracker_store.domain = domain or Domain.empty()

    @property
    def engine_version(self) -> Optional[str]:
        """Return the engine version of the wrapped tracker store."""
        return self._tracker_store.engine_version

    @engine_version.setter
    def engine_version(self, engine_version: Optional[str]) -> None:
        """Set the engine version on the wrapped tracker store."""
        self._tracker_store.engine_version = engine_version

    @property
    def use_permissive_slots(self) -> bool:
        """Returns the permissive-slots setting of the wrapped tracker store."""
        return self._tracker_store.use_permissive_slots

    @use_permissive_slots.setter
    def use_permissive_slots(self, use_permissive_slots: bool) -> None:
        """Set the permissive-slots flag on the wrapped tracker store."""
        self._tracker_store.use_permissive_slots = use_permissive_slots

    @staticmethod
    def validate_retries(retries: int) -> int:
        """Validate the number of retries."""
        if retries <= 0:
            structlogger.warning(
                "auth_retry_tracker_store.validate_retries.invalid",
                event_info=(
                    "Invalid number of retries. Using default number of retries."
                ),
                retries=retries,
                default_retries=DEFAULT_RETRIES,
            )
            return DEFAULT_RETRIES
        else:
            return retries

    def _persisted_events_store_token(self) -> int:
        """Name the wrapped store, which ``retrieve`` and ``save`` forward to."""
        return self._wrapped_store_token(self._tracker_store)

    @property
    def wrapped_tracker_store(self) -> TrackerStore:
        """Return the store this wrapper retries."""
        return self._tracker_store

    async def close(self) -> None:
        """Close the wrapped tracker store.

        A rebuild that finishes after this has its store closed, not adopted.
        """
        self._closed = True
        retired = list(self._retired_stores.values())
        self._retired_stores.clear()
        for store in retired:
            await close_tracker_store(store)
        await close_tracker_store(self._tracker_store)

    async def keys(self) -> Iterable[Text]:
        """Retries retrieving the keys; raises the last error on exhaustion."""
        return await self._call_with_retries(
            "keys",
            "Failed to retrieve keys.",
            lambda store: store.keys(),
        )

    async def retrieve(self, sender_id: Text) -> Optional["DialogueStateTracker"]:
        """Retries retrieving the tracker; raises the last error on exhaustion."""
        return await self._call_with_retries(
            "retrieve",
            "Failed to retrieve tracker.",
            lambda store: store.retrieve(sender_id),
            sender_id=sender_id,
        )

    async def retrieve_full_tracker(
        self, sender_id: Text
    ) -> Optional["DialogueStateTracker"]:
        """Retries retrieving the full tracker; raises the last error on exhaustion."""
        return await self._call_with_retries(
            "retrieve_full_tracker",
            "Failed to retrieve full tracker.",
            lambda store: store.retrieve_full_tracker(sender_id),
            sender_id=sender_id,
        )

    async def save(
        self,
        tracker: "DialogueStateTracker",
        *,
        timeout: Optional[float] = None,
    ) -> None:
        """Retries saving the tracker if it fails.

        Every attempt shares one save record, so events an earlier attempt
        published are not published again. Raises the last error if every
        attempt fails; a ``FailSafeTrackerStore`` above reports it as
        ``TrackerStoreUnavailable``.
        """

        def _save(store: TrackerStore) -> Awaitable[None]:
            # Only forward timeout when set so existing backends and tests
            # keep the historical ``save(tracker)`` call shape.
            if timeout is None:
                return store.save(tracker)
            return store.save(tracker, timeout=timeout)

        with shared_save_attempt():
            await self._call_with_retries(
                "save",
                "Failed to save tracker.",
                _save,
                sender_id=tracker.sender_id,
            )

    async def delete(self, sender_id: str) -> None:
        """Retries deleting the tracker for the given sender_id.

        Raises the last driver error if every attempt fails so callers (e.g. the
        conversation-delete route) do not report success while the tracker
        remains stored.
        """
        await self._call_with_retries(
            "delete",
            "Failed to delete tracker.",
            lambda store: store.delete(sender_id),
            sender_id=sender_id,
        )

    async def restart_unreadable_conversation(
        self, sender_id: Text, *, archive_retention_seconds: Optional[int] = None
    ) -> None:
        """Retries restarting an unreadable conversation if it fails.

        Raises the last driver error if every attempt fails so the caller does
        not carry on with a conversation that is still unreadable.
        """
        await self._call_with_retries(
            "restart_unreadable_conversation",
            "Failed to restart unreadable conversation.",
            lambda store: store.restart_unreadable_conversation(
                sender_id, archive_retention_seconds=archive_retention_seconds
            ),
            sender_id=sender_id,
        )

    async def archived_conversation_exists(self, conversation_id: Text) -> bool:
        """Retries the archive check if it fails; raises if every attempt fails."""
        return await self._call_with_retries(
            "archived_conversation_exists",
            "Failed to check for an archived conversation.",
            lambda store: store.archived_conversation_exists(conversation_id),
            sender_id=conversation_id,
        )

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Retries replacing the tracker if it fails.

        Raises the last driver error if every attempt fails so privacy updates
        are not reported as successful when the store still holds old events.
        """
        await self._call_with_retries(
            "update",
            "Failed to replace tracker.",
            lambda store: store.update(
                tracker, apply_deletion_only=apply_deletion_only
            ),
            sender_id=tracker.sender_id,
        )

    async def get_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retries retrieving trackers by user_id; raises the last error if all fail."""
        return await self._call_with_retries(
            "get_trackers_by_user_id",
            "Failed to retrieve trackers by user_id.",
            lambda store: store.get_trackers_by_user_id(
                user_id, limit=limit, skip=skip
            ),
            user_id=user_id,
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retries retrieving serialized trackers by user_id if it fails.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Optional maximum number of trackers to return.
            skip: Optional number of trackers to skip.

        Returns:
            List of serialized tracker dicts.

        Raises:
            Exception: The last store error if every attempt fails.
        """
        return await self._call_with_retries(
            "get_serialized_trackers_by_user_id",
            "Failed to retrieve serialized trackers by user_id.",
            lambda store: store.get_serialized_trackers_by_user_id(
                user_id, limit=limit, skip=skip
            ),
            user_id=user_id,
        )

    def recreate_tracker_store(
        self, domain: "Domain", event_broker: Optional["EventBroker"] = None
    ) -> TrackerStore:
        """Build a new tracker store with updated credentials.

        Blocks while it resolves secrets and connects; after start-up the
        wrapper calls it in a worker thread. It does not swap the new store in
        or close the current one.
        """
        existing = getattr(self, "_tracker_store", None)
        engine_version = existing.engine_version if existing is not None else None
        use_permissive_slots = (
            existing.use_permissive_slots if existing is not None else False
        )
        # Resolve into a local copy so ``self.endpoint_config`` keeps
        # secrets-manager references for later rotations.
        endpoint_config = EndpointResolver.update_config(self.endpoint_config)
        tracker_store = create_tracker_store(endpoint_config, domain, event_broker)
        if engine_version is not None:
            tracker_store.engine_version = engine_version
        tracker_store.use_permissive_slots = use_permissive_slots
        return tracker_store

    async def _call_with_retries(
        self,
        operation: str,
        failure_message: str,
        call: Callable[[TrackerStore], Awaitable[ResultT]],
        **log_context: Any,
    ) -> ResultT:
        """Run ``call`` on the wrapped store, rebuilding it between attempts.

        A slow-server error (see ``is_timeout_error``) is re-raised at once.
        So is a ``MissingMandatoryEventPropertiesError`` and an error that
        says the stored conversation cannot be decoded
        (``UNDECODABLE_CONVERSATION_ERRORS``), and an error that says the
        store cannot take a value of the call, such as a conversation ID with
        a NUL byte (see ``is_invalid_value_error``). Any other error
        rebuilds the store and retries, up to ``retries`` more times. After
        the last attempt, or when the wait for a rebuild times out or the
        call used up its time (``StoreRebuild.call_deadline``), the last
        error is raised: no operation turns a store it cannot reach into an
        empty result. An error from the rebuild itself propagates.

        A ``TrackerStoreClosedError`` starts no rebuild: the call is retried
        only on a store that replaced the closed one.

        A store outage is an expected error. At warning level a failed call
        logs one line, with the type of the error. The attempts, and the
        text of the error, are logged at debug level: a driver message can
        hold a URL, SQL and parameters.
        """
        last_error: Optional[Exception] = None
        deadline = self._rebuild.call_deadline()
        # add + 1 to retries because the retries are additional to the first attempt
        for attempt in range(self.retries + 1):
            store = self._tracker_store
            generation = self._rebuild.generation
            try:
                with self._calls_using(store):
                    return await call(store)
            except MissingMandatoryEventPropertiesError:
                # The store answered and its events are the problem, so a
                # rebuild does not help.
                raise
            except UNDECODABLE_CONVERSATION_ERRORS as error:
                _log_store_error(
                    f"auth_retry_tracker_store.{operation}.undecodable_conversation",
                    f"{failure_message} The stored conversation cannot be "
                    "decoded; not retrying.",
                    error,
                    **log_context,
                )
                raise
            except Exception as error:
                last_error = error
                if is_invalid_value_error(error):
                    _log_store_error(
                        f"auth_retry_tracker_store.{operation}.invalid_value",
                        f"{failure_message} The store cannot take a value of "
                        "this call; not retrying.",
                        error,
                        **log_context,
                    )
                    raise
                if is_timeout_error(error):
                    _log_store_error(
                        f"auth_retry_tracker_store.{operation}.timed_out",
                        f"{failure_message} The call timed out; not retrying.",
                        error,
                        **log_context,
                    )
                    raise
                if isinstance(
                    error, TrackerStoreClosedError
                ) and not self._rebuild.replaces_store_seen_at(generation):
                    _log_store_error(
                        f"auth_retry_tracker_store.{operation}.store_closed",
                        f"{failure_message} The tracker store is closed and "
                        "no other store replaced it; not retrying.",
                        error,
                        **log_context,
                    )
                    break
                # One debug line per attempt: during an outage every call
                # fails ``retries + 1`` times.
                structlogger.debug(
                    f"auth_retry_tracker_store.{operation}.failed_retrying",
                    event_info=f"{failure_message} Retrying.",
                    error_type=type(error).__name__,
                    error=str(error),
                    **log_context,
                )
            if attempt == self.retries:
                break
            if not await self._rebuild.ensure_rebuilt(generation, deadline):
                structlogger.warning(
                    "auth_retry_tracker_store.rebuild_wait_timed_out",
                    event_info=(
                        "The tracker store was not rebuilt in time. Giving up on "
                        "this call; the rebuild continues."
                    ),
                    operation=operation,
                    timeout_seconds=self._rebuild.timeout_seconds,
                    call_budget_seconds=self._rebuild.call_budget_seconds,
                    **log_context,
                )
                break
        if last_error is None:
            raise RuntimeError(f"{operation} retry loop exhausted without an error.")
        structlogger.warning(
            f"auth_retry_tracker_store.{operation}.failed_exhausted",
            event_info=f"{failure_message.rstrip('.')} after all retries.",
            retries=self.retries,
            error_type=type(last_error).__name__,
            **log_context,
        )
        raise last_error

    def _build_replacement_store(self) -> TrackerStore:
        """Build the next store; runs in a worker thread."""
        return self.recreate_tracker_store(self.domain, self.event_broker)

    def _adopt_store(self, new_store: TrackerStore) -> None:
        """Swap ``new_store`` in, then close the store it replaces.

        Settings that changed while the rebuild ran are copied over. After
        :meth:`close` the new store is closed instead.
        """
        if self._closed:
            _close_in_background(new_store)
            return
        old_store = self._tracker_store
        new_store.domain = old_store.domain
        if old_store.engine_version is not None:
            new_store.engine_version = old_store.engine_version
        new_store.use_permissive_slots = old_store.use_permissive_slots
        self._tracker_store = new_store
        self._retire_store(old_store)

    def _retire_store(self, store: TrackerStore) -> None:
        """Close ``store`` now, or when the last call using it finishes."""
        if id(store) in self._calls_in_flight:
            self._retired_stores[id(store)] = store
        else:
            _close_in_background(store)

    @contextmanager
    def _calls_using(self, store: TrackerStore) -> Iterator[None]:
        """Count a call on ``store`` so a swap does not close it underneath."""
        key = id(store)
        self._calls_in_flight[key] = self._calls_in_flight.get(key, 0) + 1
        try:
            yield
        finally:
            remaining = self._calls_in_flight[key] - 1
            if remaining:
                self._calls_in_flight[key] = remaining
            else:
                del self._calls_in_flight[key]
                retired = self._retired_stores.pop(key, None)
                if retired is not None:
                    _close_in_background(retired)


def _log_store_error(
    event: str,
    event_info: str,
    error: Exception,
    **context: Any,
) -> None:
    """Log a store error without exposing driver messages at warning."""
    structlogger.warning(
        event,
        event_info=event_info,
        error_type=type(error).__name__,
        **context,
    )
    structlogger.debug(
        f"{event}.detail",
        error=str(error),
        **context,
    )


# Strong references, so a close task is not garbage-collected before it ends.
_background_closes: Set["asyncio.Task[Any]"] = set()


def _close_in_background(store: TrackerStore) -> None:
    """Close a replaced store without making the caller wait for it."""
    task = asyncio.get_running_loop().create_task(close_tracker_store(store))
    _background_closes.add(task)
    task.add_done_callback(_log_background_close_result)


def _log_background_close_result(task: "asyncio.Task[Any]") -> None:
    _background_closes.discard(task)
    if task.cancelled():
        return
    error = task.exception()
    if error is not None:
        structlogger.debug(
            "auth_retry_tracker_store.close_failed",
            error_type=type(error).__name__,
        )
