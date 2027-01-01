"""Tracker lifecycle helpers shared across Mantle tracker store versions.

Customers subclass the published ``BaseTrackerStore``. Storage backends
implement the port methods; create/retrieve helpers, streaming, and
deserialisation live here so a later version can reuse them without copying.

This module does not import a published tracker version package.
"""

from __future__ import annotations

import itertools
import json
import os
from json import JSONDecodeError
from typing import Any, Dict, Iterable, List, Optional, Protocol, Tuple, Union, cast

import structlog

from rasa.api.tracker._exceptions import TrackerDeserialisationException
from rasa.api.tracker._serialisation import serialise_events_for_broker
from rasa.api.tracker._storage_context import (
    SaveAttempt,
    claim_absent_conversation,
    creating_absent_conversation,
    current_save_attempt,
    pending_save,
    persisted_event_count,
    require_stored_event_identity,
    slices_at_session_started,
    start_session_after_expiry,
    without_identity_guard,
)
from rasa.shared.core.constants import ACTION_LISTEN_NAME, EVENT_KEY, METADATA_KEY
from rasa.shared.core.conversation import Dialogue
from rasa.shared.core.events import ConversationInactive, Event, SessionStarted
from rasa.shared.core.trackers import (
    ActionExecuted,
    DialogueStateTracker,
    get_latest_replay_safe_session_tracker,
)
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION
from rasa.shared.nlu.constants import METADATA_SESSION_ID

structlogger = structlog.get_logger(__name__)

# Each store instance takes one token, which names its storage on the mark a
# tracker carries (see ``DialogueStateTracker.mark_events_persisted``). A store
# trusts a mark only if it carries its own token, so a tracker loaded from one
# store is never diffed against another, such as the in-memory fallback.
_STORE_TOKENS = itertools.count(1)
# Instance attribute that holds a store's token once it has taken one.
_STORE_TOKEN_ATTRIBUTE = "_persisted_events_store_token_value"


class EventAnonymizer(Protocol):
    """Anonymizes a save's new events and publishes them in their place.

    Kept as a protocol so this package never imports ``rasa.privacy``.
    """

    def submit(self, tracker: DialogueStateTracker, new_events: List[Event]) -> None:
        """Schedule *new_events* of *tracker* to be anonymized and published.

        Returns without waiting, and never raises for a save it drops.
        """
        ...


class TrackerLifecycleMixin:
    """Create, stream, and deserialise trackers on top of a storage port.

    Version packages set ``tracker_deserialisation_error`` to their exception
    type. Session slicing follows the store's domain when it has one, and
    expires sessions when it does not.
    """

    tracker_deserialisation_error: type[Exception] = TrackerDeserialisationException
    # Whether ``save_tracker`` can return without raising and without having
    # stored every new event. A backend that can sets this True, so the next
    # save reads the store instead of trusting the tracker's mark.
    _save_tracker_may_skip_writes: bool = False
    # Class-level defaults so a custom ``__init__`` that skips ``super()`` still
    # accepts ``event_broker`` / engine-version assignment from the factory.
    event_broker: Any = None
    # Set when the broker has `stream_pii: false` and should still receive
    # each save, anonymized.
    event_anonymizer: Optional[EventAnonymizer] = None
    max_event_history: Optional[int] = None
    use_permissive_slots: bool = False
    domain: Any = None
    # Whether ``save_tracker`` replaces the stored conversation with the tracker
    # it is given, instead of appending the tracker's new events to it.
    _save_tracker_replaces_stored_conversation: bool = False

    def __init__(self) -> None:
        """Create Rasa-owned lifecycle state above a stateless storage port."""
        self.event_broker = None
        self.max_event_history = None
        self._engine_version: Optional[str] = None
        # Set by the agent for Mantle models so session slicing / slot replay
        # stay permissive even when a domain is later attached to the store.
        self.use_permissive_slots = False
        self.domain = None
        super().__init__()

    @property
    def engine_version(self) -> Optional[str]:
        """Return the engine version used by this tracker store."""
        return self._engine_version

    @engine_version.setter
    def engine_version(self, engine_version: Optional[str]) -> None:
        """Set the engine version on this store and its event broker.

        The broker goes first: one that refuses the engine raises, and this
        store must not be left claiming a version its broker rejected.
        """
        if self.event_broker is not None and engine_version is not None:
            self.event_broker.engine_version = engine_version
        self._engine_version = engine_version

    def uses_proto_json(self) -> bool:
        """Return whether this store writes and streams Mantle ProtoJSON."""
        return self.engine_version == MANTLE_ENGINE_VERSION

    async def get_or_create_tracker(
        self,
        conversation_id: str,
        max_event_history: Optional[int] = None,
        append_action_listen: bool = True,
        user_id: Optional[str] = None,
    ) -> DialogueStateTracker:
        """Return tracker or create one if retrieval returns ``None``.

        The returned tracker is marked with how many of its events this store
        holds (all of a retrieved tracker, none of a new one), so the next
        :meth:`save` does not read the store again to find the new events.

        A new tracker comes from :meth:`create_tracker`. It is not marked when
        an override of ``create_tracker`` builds the tracker itself. Its saves
        then read the store for the offset. A failed read raises, so a tracker
        is only created for a conversation the store answered as absent.
        """
        self.max_event_history = max_event_history

        tracker = await self.retrieve(conversation_id)
        store_token = self._persisted_events_store_token()

        if tracker is None:
            with creating_absent_conversation(conversation_id, store_token):
                tracker = await self.create_tracker(
                    conversation_id,
                    append_action_listen=append_action_listen,
                    user_id=user_id,
                )
        else:
            tracker.mark_events_persisted(store_token, len(tracker.events))

        return tracker

    def init_tracker(
        self, conversation_id: str, user_id: Optional[str] = None
    ) -> DialogueStateTracker:
        """Return a permissive tracker for ``conversation_id``."""
        return DialogueStateTracker(
            conversation_id,
            slots=None,
            max_event_history=self.max_event_history,
            user_id=user_id,
        )

    async def create_tracker(
        self,
        conversation_id: str,
        append_action_listen: bool = True,
        user_id: Optional[str] = None,
    ) -> DialogueStateTracker:
        """Create a new tracker for ``conversation_id`` and persist it.

        The save reads the store for the events it already holds, unless
        :meth:`get_or_create_tracker` made this call after reading the
        conversation as absent. A direct call may be for a conversation the
        store holds, so it always reads.
        """
        tracker = self._new_tracker(
            conversation_id, append_action_listen=append_action_listen, user_id=user_id
        )
        store_token = self._persisted_events_store_token()
        if claim_absent_conversation(conversation_id, store_token):
            tracker.mark_events_persisted(store_token, 0)
        await self.save(tracker)
        return tracker

    def _new_tracker(
        self,
        conversation_id: str,
        append_action_listen: bool,
        user_id: Optional[str],
    ) -> DialogueStateTracker:
        """Return an unsaved tracker, optionally ending in ``action_listen``."""
        tracker = self.init_tracker(conversation_id, user_id=user_id)
        if append_action_listen:
            tracker.update(ActionExecuted(ACTION_LISTEN_NAME))
        return tracker

    async def get_or_create_full_tracker(
        self,
        conversation_id: str,
        append_action_listen: bool = True,
    ) -> DialogueStateTracker:
        """Return full tracker or create one if retrieval returns ``None``."""
        tracker = await self.retrieve_full_tracker(conversation_id)

        if tracker is None:
            tracker = await self.create_tracker(
                conversation_id, append_action_listen=append_action_listen
            )

        return tracker

    async def events_not_yet_persisted(
        self, tracker: DialogueStateTracker
    ) -> List[Event]:
        """Return events on ``tracker`` that are not yet in the store.

        The offset is :func:`persisted_event_count`, so a Mantle tracker that
        holds events from before the stored latest session is diffed from that
        session's start rather than from its first event.
        """
        # The diff only counts stored events; a session that lost identity must
        # not block saving the events that replace it.
        with without_identity_guard():
            stored = await self.retrieve(tracker.sender_id)
        offset = persisted_event_count(self, stored, tracker)
        self._warn_if_stored_conversation_is_longer(tracker, offset)
        return list(itertools.islice(tracker.events, offset, len(tracker.events)))

    def _warn_if_stored_conversation_is_longer(
        self, tracker: DialogueStateTracker, stored_event_count: int
    ) -> None:
        """Warn when the store counts more persisted events than ``tracker`` holds.

        ``stored_event_count`` is the offset into ``tracker.events``, so both
        numbers count from the same first event. An equal count means nothing
        is new and does not warn.

        Two cases are expected and stay quiet: a tracker capped by
        ``max_event_history``, whose length says nothing about the conversation,
        and a backend whose ``save_tracker`` replaces the stored conversation,
        which stores the shorter tracker.
        """
        tracker_event_count = len(tracker.events)
        if stored_event_count <= tracker_event_count:
            return
        if tracker.events.maxlen is not None:
            return
        if self._save_tracker_replaces_stored_conversation:
            return
        structlogger.warning(
            "tracker_store.save.stored_conversation_longer_than_tracker",
            event_info=(
                "The stored conversation holds more events than the tracker "
                "being saved, so nothing was written; the tracker was probably "
                "not loaded from the current stored conversation."
            ),
            sender_id=tracker.sender_id,
            stored_event_count=stored_event_count,
            tracker_event_count=tracker_event_count,
        )

    async def restart_unreadable_conversation(
        self,
        conversation_id: str,
        *,
        archive_retention_seconds: Optional[int] = None,
    ) -> None:
        """Close a latest session whose stored events lost their identity.

        Appends a ``SessionStarted`` so later reads stop at that marker and the
        old history stays stored. Stores that rewrite their whole history on
        save cannot extend it and override this to move the old conversation
        aside untouched; ``archive_retention_seconds`` bounds how long such a
        store keeps that copy. A store that appends keeps the history in the
        conversation itself, so the argument does not apply.
        """
        with without_identity_guard():
            tracker = await self.retrieve(conversation_id)
        if tracker is None:
            return
        tracker.update(SessionStarted(engine_version=MANTLE_ENGINE_VERSION))
        await self.save(tracker)

    async def archived_conversation_exists(self, conversation_id: str) -> bool:
        """Return whether ``restart_unreadable_conversation`` set a copy aside.

        Only stores that move the old conversation aside have one. A store that
        appends to the old history keeps it in the conversation itself.
        """
        return False

    async def save(
        self,
        tracker: DialogueStateTracker,
        *,
        timeout: Optional[float] = None,
    ) -> None:
        """Persist the tracker's new events, then stream them to the event broker.

        The write comes first and the events are streamed only after it
        succeeded, so a failed write publishes nothing.

        ``timeout`` is the Redis TTL for this write when the backend is Redis;
        other backends ignore it. Per-call data is bound with a ContextVar so
        concurrent saves on the shared store instance cannot cross-talk.

        The new events come from the tracker's persisted-events mark when this
        store set it (see :meth:`get_or_create_tracker`), otherwise from
        :meth:`events_not_yet_persisted`, which reads the store. The mark is
        cleared before writing and set again only after the write succeeds, so
        a retry after a failed save, or a save to another store, reads. It
        covers the events the tracker held when the new events were taken:
        writing and streaming suspend this coroutine, and an event appended
        meanwhile is not in the write, so the next save must still see it. A save
        that read the store and found nothing new leaves the tracker unmarked:
        the store may hold more events than the tracker, as it does for a
        tracker that :meth:`create_tracker` built for a stored conversation.

        A retry wrapper binds one record for every attempt of a ``save``. The
        failed attempt cleared the mark, so a retry reads the store to find what
        to write, because that attempt may have committed part of the turn. The
        record keeps the new events of the first attempt, the turn's events, so
        a retry after a write that committed but raised, which finds nothing
        left to write, still publishes them, and a turn is never published
        twice.

        A broker that raises after the write does not fail the save: the turn
        is stored, and raising would make a retry wrapper publish it again
        from its first event. The failure is logged as one error line, with
        the broker's message in a debug line, and the turn is recorded as
        published; events the broker did not accept before it raised are not
        published.
        """
        store_token = self._persisted_events_store_token()
        was_marked = tracker.persisted_event_count_for(store_token) is not None
        attempt = current_save_attempt()
        new_events = await self._events_to_persist(tracker, store_token)
        event_count = len(tracker.events)
        tracker.clear_persisted_events_mark()
        if attempt is not None and attempt.new_events is None:
            attempt.new_events = new_events
        await self._write(
            tracker, new_events, store_token, timeout, was_marked, event_count
        )
        try:
            if attempt is None:
                await self.stream_events(tracker, new_events)
            else:
                await self._stream_events_once(tracker, attempt)
        except Exception as error:
            if attempt is not None:
                attempt.published = True
                new_events = attempt.new_events or []
            event = "tracker_store.publish_after_write_failed"
            structlogger.error(
                event,
                sender_id=tracker.sender_id,
                event_count=len(new_events),
                error_type=type(error).__name__,
            )
            # The message can hold a URL or credentials, so it stays at debug.
            structlogger.debug(
                f"{event}.detail", sender_id=tracker.sender_id, error=str(error)
            )

    async def _write(
        self,
        tracker: DialogueStateTracker,
        new_events: List[Event],
        store_token: int,
        timeout: Optional[float],
        was_marked: bool,
        event_count: int,
    ) -> None:
        """Write ``new_events``, then mark them as held by this store.

        A write that raises leaves the tracker without a mark, so the next
        save reads. A tracker that came without a mark and had nothing new
        stays unmarked. The mark covers ``event_count`` events, the ones the
        tracker held when ``new_events`` were taken.
        """
        with pending_save(new_events, timeout=timeout):
            await cast(_TrackerStoragePort, self).save_tracker(tracker)
        if not self._save_tracker_may_skip_writes and (was_marked or new_events):
            tracker.mark_events_persisted(store_token, event_count)

    async def _events_to_persist(
        self, tracker: DialogueStateTracker, store_token: int
    ) -> List[Event]:
        """Return the events :meth:`save` must stream and write."""
        persisted_count = tracker.persisted_event_count_for(store_token)
        if persisted_count is None:
            return await self.events_not_yet_persisted(tracker)
        return list(
            itertools.islice(tracker.events, persisted_count, len(tracker.events))
        )

    def _persisted_events_store_token(self) -> int:
        """Return the token that names this store's storage on tracker marks.

        A wrapper that forwards ``retrieve`` and ``save`` to another store
        returns that store's token, so a mark set through the wrapper is
        honoured by the store that writes. Each store instance gets its own
        token, so a mark never applies to a different store, such as one a
        retry wrapper rebuilt.
        """
        token = self.__dict__.get(_STORE_TOKEN_ATTRIBUTE)
        if token is None:
            token = next(_STORE_TOKENS)
            self.__dict__[_STORE_TOKEN_ATTRIBUTE] = token
        return token

    def _wrapped_store_token(self, wrapped_store: Any) -> int:
        """Return the token of the store this wrapper forwards to.

        Falls back to this wrapper's own token when ``wrapped_store`` does not
        inherit this mixin. Such a store never looks at a tracker's mark, so it
        finds the new events itself on every save.
        """
        wrapped_token = getattr(wrapped_store, "_persisted_events_store_token", None)
        if not callable(wrapped_token):
            return TrackerLifecycleMixin._persisted_events_store_token(self)
        return wrapped_token()

    async def _stream_events_once(
        self, tracker: DialogueStateTracker, attempt: SaveAttempt
    ) -> None:
        """Stream the turn's new events after a write, unless already streamed.

        A retry after a failed stream finds nothing left to write, so the
        events come from the first attempt's record, not from this attempt.
        """
        if attempt.published:
            return
        await self.stream_events(tracker, attempt.new_events or [])
        attempt.published = True

    async def retrieve(self, conversation_id: str) -> Optional[DialogueStateTracker]:
        """Retrieve the latest replay-safe conversation session."""
        tracker = await cast(_TrackerStoragePort, self).retrieve_tracker(
            conversation_id
        )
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
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieve all persisted sessions for ``conversation_id``."""
        tracker = await cast(_TrackerStoragePort, self).retrieve_tracker(
            conversation_id
        )
        if tracker is not None:
            require_stored_event_identity(self, tracker)
        return tracker

    async def keys(self) -> Iterable[str]:
        """Return all persisted conversation IDs."""
        return await cast(_TrackerStoragePort, self).tracker_keys()

    async def exists(self, conversation_id: str) -> bool:
        """Return whether a tracker exists for ``conversation_id``.

        Prefers a backend ``tracker_exists`` hook so SQL/Redis/Dynamo/Mongo do
        not load and replay full history just to answer a boolean. Falls back
        to a raw ``retrieve_tracker`` presence check.
        """
        tracker_exists = getattr(self, "tracker_exists", None)
        if callable(tracker_exists):
            return bool(await tracker_exists(conversation_id))
        return (
            await cast(_TrackerStoragePort, self).retrieve_tracker(conversation_id)
            is not None
        )

    async def stream_events(
        self,
        tracker: DialogueStateTracker,
        new_events: Optional[List[Event]] = None,
    ) -> None:
        """Stream new tracker events to a message broker.

        With ``stream_pii: false`` the broker never gets the raw events: an
        attached ``event_anonymizer`` publishes them anonymized instead, and
        without one nothing is streamed here.
        """
        if self.event_broker is None:
            structlogger.debug(
                "tracker_store.stream_events.no_broker_configured",
                event_info="No event broker configured. Skipping streaming events.",
            )
            return None

        if (
            hasattr(self.event_broker, "stream_pii")
            and not self.event_broker.stream_pii
        ):
            if self.event_anonymizer is not None:
                if new_events is None:
                    new_events = await self.events_not_yet_persisted(tracker)
                self.event_anonymizer.submit(tracker, new_events)
                return None
            structlogger.debug(
                "tracker_store.stream_events.no_streaming",
                event_info="Un-anonymized events will not be published "
                "to the event broker.",
            )
            return None

        if new_events is None:
            new_events = await self.events_not_yet_persisted(tracker)

        await self._stream_new_events(
            self.event_broker, new_events, tracker.sender_id, tracker.user_id
        )

    async def get_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve serialized trackers for a given user_id."""
        return await self.get_serialized_trackers_by_user_id(
            user_id, limit=limit, skip=skip
        )

    async def delete(self, conversation_id: str) -> None:
        """Delete a tracker when the backend opts into deletion."""
        raise NotImplementedError(
            f"{type(self).__name__} does not support tracker deletion."
        )

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Replace a tracker when the backend opts into replacement.

        ``apply_deletion_only`` remains on the internal runtime method for CALM
        callers. Published stores replace the supplied tracker as-is.
        """
        raise NotImplementedError(
            f"{type(self).__name__} does not support tracker replacement."
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Look up trackers by user ID when the backend opts into it."""
        raise NotImplementedError(
            f"{type(self).__name__} does not support tracker lookup by user ID."
        )

    async def count_conversations(self, after_timestamp: float = 0.0) -> int:
        """Return the number of conversations after ``after_timestamp``.

        Reads through the unguarded storage port: licensing counts every
        conversation, and a conversation with lost identity still has a last
        event timestamp.
        """
        tracker_keys = await self.keys()

        conversation_count = 0
        for key in tracker_keys:
            tracker = await cast(_TrackerStoragePort, self).retrieve_tracker(key)
            if tracker is None or not tracker.events:
                continue

            last_event = tracker.events[-1]
            if last_event.timestamp >= after_timestamp:
                conversation_count += 1

        return conversation_count

    def deserialise_tracker(
        self, sender_id: str, serialised_tracker: Union[str, bytes]
    ) -> Optional[DialogueStateTracker]:
        """Deserialise the tracker and return it."""
        try:
            dialogue = Dialogue.from_parameters(json.loads(serialised_tracker))
        except (UnicodeDecodeError, JSONDecodeError) as error:
            raise self.tracker_deserialisation_error(
                "Tracker cannot be deserialised. "
                "Trackers must be serialised as json. "
                "Support for deserialising pickled trackers has been removed."
            ) from error

        tracker = self.init_tracker(sender_id, user_id=dialogue.user_id)
        tracker.recreate_from_dialogue(dialogue)
        return tracker

    async def _stream_new_events(
        self,
        event_broker: Any,
        new_events: List[Event],
        sender_id: str,
        user_id: Optional[str] = None,
    ) -> None:
        """Publish new tracker events in the format selected by engine version.

        Only this publish adds the metadata attached with
        :func:`~rasa.core.brokers.broker_only_metadata.attach_broker_only_metadata`.
        """
        from rasa.core.brokers.broker_only_metadata import with_broker_only_metadata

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

    def _get_conversation_started_timestamp(
        self, tracker: DialogueStateTracker
    ) -> Optional[float]:
        """Extract the timestamp of the first event in the conversation."""
        if tracker.conversation_started_timestamp is not None:
            return tracker.conversation_started_timestamp
        if tracker.events:
            return tracker.events[0].timestamp
        return None

    def _sort_key_serialized(self, tracker_dict: Dict[str, Any]) -> Tuple[float, str]:
        """Sorting key for serialized tracker dicts."""
        sender_id = tracker_dict.get("sender_id", "")
        timestamp = tracker_dict.get("conversation_started_timestamp")
        if timestamp is not None:
            return float(timestamp), sender_id
        events = tracker_dict.get("events") or []
        if events:
            return float(events[0].get("timestamp", 0.0)), sender_id
        return 0.0, sender_id

    def _apply_pagination_serialized(
        self,
        trackers: List[Dict[str, Any]],
        skip: Optional[int],
        limit: Optional[int],
    ) -> List[Dict[str, Any]]:
        """Apply skip/limit pagination to serialized tracker dicts."""
        if skip is not None and skip > 0:
            trackers = trackers[skip:]
        if limit is not None and limit > 0:
            trackers = trackers[:limit]
        return trackers

    @staticmethod
    def _current_session_id_from_events(
        events: List[Dict[str, Any]],
    ) -> Optional[str]:
        """Derive ``current_session_id`` from a serialized event list."""
        if not events:
            return None
        last_event = events[-1]
        is_flat_inactive = last_event.get(EVENT_KEY) == ConversationInactive.type_name
        is_proto_inactive = EVENT_KEY not in last_event and "inactive" in last_event
        if is_flat_inactive or is_proto_inactive:
            return None

        proto_session_id = last_event.get(METADATA_SESSION_ID)
        if isinstance(proto_session_id, str) and proto_session_id.strip():
            return proto_session_id

        metadata = last_event.get(METADATA_KEY) or {}
        if isinstance(metadata, str):
            try:
                metadata = json.loads(metadata)
            except (TypeError, JSONDecodeError):
                return None
        if not isinstance(metadata, dict):
            return None
        return metadata.get(METADATA_SESSION_ID)


class _TrackerStoragePort(Protocol):
    async def save_tracker(self, tracker: DialogueStateTracker) -> None: ...

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]: ...

    async def tracker_keys(self) -> Iterable[str]: ...
