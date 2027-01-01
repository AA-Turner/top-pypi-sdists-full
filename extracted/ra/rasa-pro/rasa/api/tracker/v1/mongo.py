from __future__ import annotations

import itertools
from datetime import datetime
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

import structlog
from pymongo.synchronous.collection import Collection

from rasa.api.tracker._serialisation import (
    SerializedTrackerAsText,
    serialise_events,
)
from rasa.api.tracker._storage_context import (
    pending_new_events,
    persisted_event_count,
    require_stored_event_identity,
    slices_at_session_started,
    start_session_after_expiry,
    tracker_slots,
)
from rasa.api.tracker.v1.base import BaseTrackerStore
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.constants import USER_ID
from rasa.shared.core.constants import ACTION_SESSION_START_NAME
from rasa.shared.core.events import ActionExecuted
from rasa.shared.core.trackers import (
    DialogueStateTracker,
    EventVerbosity,
    get_latest_replay_safe_session_tracker,
)

structlogger = structlog.get_logger(__name__)

# PyMongo TLS / SSL constructor options (matched case-insensitively).
# Integrations.yml may set ``tls: true`` as an extra; without forwarding it,
# a plain ``mongodb://`` host connects in cleartext.
_MONGO_TLS_OPTION_KEYS = frozenset(
    {
        "tls",
        "ssl",
        "tlscafile",
        "tlscertificatekeyfile",
        "tlscertificatekeyfilepassword",
        "tlsallowinvalidcertificates",
        "tlsallowinvalidhostnames",
        "tlsinsecure",
        "tlsdisableocspendpointcheck",
        "tlscrlfile",
    }
)


def _mongo_tls_kwargs(kwargs: Dict[str, Any]) -> Dict[str, Any]:
    """Return only TLS/SSL options safe to pass through to ``MongoClient``."""
    return {
        key: value
        for key, value in kwargs.items()
        if key.lower() in _MONGO_TLS_OPTION_KEYS
    }


class MongoTrackerStore(BaseTrackerStore, SerializedTrackerAsText):
    """Stores conversation history in Mongo.

    Property methods:
        conversations: returns the current conversation

    Latest-session retrieval and incremental saves use the same session boundary
    as other tracker stores: ``ActionExecuted(action_session_start)``. That
    action is run by :class:`~rasa.core.processor.MessageProcessor` whenever a
    new session starts, so it is a reliable marker in stored histories. Slicing
    on ``SessionStarted`` was legacy and breaks when a custom
    ``action_session_start`` omits that event.
    """

    def connect(self, settings: TrackerStoreSettings) -> None:
        """Configure the Mongo connection using Mantle settings."""
        params = dict(settings.params)
        host = (
            params.pop("host", None)
            or params.pop("url", None)
            or "mongodb://localhost:27017"
        )
        self._configure(
            host=host,
            db=params.pop("db", "rasa"),
            username=params.pop("username", None),
            password=params.pop("password", None),
            auth_source=params.pop("auth_source", "admin"),
            collection=params.pop("collection", "conversations"),
            **params,
        )

    @property
    def conversations(self) -> Collection:
        """Returns the current conversation."""
        return self.db[self.collection]

    async def delete(self, sender_id: str) -> None:
        """Delete tracker for the given sender_id.

        Args:
            sender_id: Sender id of the tracker to be deleted.
        """
        if not await self.exists(sender_id):
            structlogger.info(
                "mongo_tracker_store.delete.no_tracker_for_sender_id",
                event_info=f"Could not find tracker for conversation ID '{sender_id}'.",
            )
            return None
        self.conversations.delete_one({"sender_id": sender_id})

        structlogger.info(
            "mongo_tracker_store.delete.deleted_tracker",
            sender_id=sender_id,
        )

    async def tracker_exists(self, conversation_id: str) -> bool:
        """Return whether MongoDB has a conversation document."""
        return (
            self.conversations.find_one(
                {"sender_id": conversation_id}, projection={"_id": 1}
            )
            is not None
        )

    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Saves the current conversation state."""
        bound_events = pending_new_events()
        additional_events = (
            self._additional_events(tracker) if bound_events is None else bound_events
        )
        # Store conversation_started_timestamp for efficient sorting
        # This allows us to sort by timestamp at the database level
        # Ensure it's set on the tracker (for backward compatibility with old trackers)
        tracker.ensure_conversation_started_timestamp()

        # Prepare update document
        update_doc = {
            "$set": self._current_tracker_state_without_events(tracker),
            "$push": {
                "events": {
                    "$each": serialise_events(
                        additional_events,
                        tracker.sender_id,
                        tracker.user_id,
                        use_proto_json=self.uses_proto_json(),
                    )
                }
            },
        }

        self.conversations.update_one(
            {"sender_id": tracker.sender_id},
            update_doc,
            upsert=True,
        )

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Fetching all tracker events across conversation sessions."""
        result = await self._retrieve(
            conversation_id, fetch_events_from_all_sessions=True
        )

        if result is None:
            return None

        events, user_id = result

        if not events:
            return None

        return DialogueStateTracker.from_dict(
            conversation_id,
            events,
            tracker_slots(self),
            user_id=user_id,
        )

    async def tracker_keys(self) -> Iterable[str]:
        """Returns sender_ids of the Mongo Tracker Store."""
        return [c["sender_id"] for c in self.conversations.find()]

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Overwrites the tracker for the given sender_id."""
        # Ensure conversation_started_timestamp is set (for backward compatibility)
        tracker.clear_persisted_events_mark()
        tracker.ensure_conversation_started_timestamp()

        document = self._current_tracker_state_without_events(tracker)
        document["events"] = serialise_events(
            tracker.events,
            tracker.sender_id,
            tracker.user_id,
            use_proto_json=self.uses_proto_json(),
        )
        self.conversations.replace_one(
            {"sender_id": tracker.sender_id}, document, upsert=True
        )

        first_event_timestamp = str(datetime.fromtimestamp(tracker.events[0].timestamp))

        structlogger.info(
            "mongo_tracker_store.update.updated_tracker",
            sender_id=tracker.sender_id,
            first_event_timestamp=first_event_timestamp,
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Returns serialized tracker dicts for a given user_id without event replay.

        Queries MongoDB using an aggregation pipeline that sorts by
        ``conversation_started_timestamp`` (falling back to the first event's
        timestamp for legacy documents), applies skip/limit at the database level,
        and returns raw document fields — bypassing ``DialogueStateTracker.from_dict``
        and ``current_state()`` entirely.

        Args:
            user_id: User ID to fetch trackers for.
            limit: Maximum number of trackers to return. ``None`` returns all.
            skip: Number of trackers to skip before returning results. ``None``
                starts from the beginning.

        Returns:
            List of dicts, each containing ``sender_id``, ``events``,
            ``user_id``, ``conversation_started_timestamp``, and
            ``current_session_id``.
        """
        pipeline: List[Dict[str, Any]] = [
            {"$match": {USER_ID: user_id}},
            {
                "$addFields": {
                    "sort_timestamp": {
                        "$ifNull": [
                            "$conversation_started_timestamp",
                            {"$arrayElemAt": ["$events.timestamp", 0]},
                        ]
                    }
                }
            },
            {"$sort": {"sort_timestamp": 1, "sender_id": 1}},
        ]

        if skip is not None and skip > 0:
            pipeline.append({"$skip": skip})
        if limit is not None and limit > 0:
            pipeline.append({"$limit": limit})

        # Drop the temporary sort field; keep only the fields the endpoint needs
        pipeline.append(
            {
                "$project": {
                    "sort_timestamp": 0,
                    "_id": 0,
                }
            }
        )

        result = []
        for doc in self.conversations.aggregate(pipeline):
            sender_id = doc.get("sender_id")
            if not sender_id:
                continue

            raw_ts = doc.get("conversation_started_timestamp")
            events = self._events_from_serialized_tracker(doc)
            result.append(
                {
                    "sender_id": sender_id,
                    "events": events,
                    USER_ID: doc.get(USER_ID),
                    "conversation_started_timestamp": float(raw_ts)
                    if raw_ts is not None
                    else None,
                    "current_session_id": self._current_session_id_from_events(events),
                }
            )

        return result

    def _configure(
        self,
        host: Optional[str] = "mongodb://localhost:27017",
        db: Optional[str] = "rasa",
        username: Optional[str] = None,
        password: Optional[str] = None,
        auth_source: Optional[str] = "admin",
        collection: str = "conversations",
        **kwargs: Dict[str, Any],
    ) -> None:
        from pymongo import MongoClient
        from pymongo.database import Database

        self.client: MongoClient = MongoClient(
            host,
            username=username,
            password=password,
            authSource=auth_source,
            # delay connect until process forking is done
            connect=False,
            **_mongo_tls_kwargs(kwargs),
        )

        self.db = Database(self.client, db)
        self.collection = collection

        self._ensure_indices()

    def close(self) -> None:
        """Close the Mongo client opened by the last ``connect`` / ``_configure``."""
        client = getattr(self, "client", None)
        if client is None:
            return
        closer = getattr(client, "close", None)
        if callable(closer):
            closer()
        del self.client

    def _ensure_indices(self) -> None:
        """Create indices on the sender_id and user_id."""
        self.conversations.create_index("sender_id")
        # Create index on user_id for efficient querying by user_id
        # This index is sparse (only indexes documents with user_id) to save space
        self.conversations.create_index(USER_ID, sparse=True)
        # Create compound index on conversation_started_timestamp and sender_id
        # for efficient sorting and pagination in get_trackers_by_user_id
        # This index is sparse (only indexes documents with
        # conversation_started_timestamp)
        self.conversations.create_index(
            [("conversation_started_timestamp", 1), ("sender_id", 1)], sparse=True
        )

    @staticmethod
    def _current_tracker_state_without_events(tracker: DialogueStateTracker) -> Dict:
        # get current tracker state and remove `events` key from state
        # since events are pushed separately in the `update_one()` operation
        state = tracker.current_state(EventVerbosity.ALL)
        state.pop("events", None)

        return state

    def _additional_events(self, tracker: DialogueStateTracker) -> Iterator:
        """Return events from the tracker which aren't currently stored.

        The offset is
        :func:`~rasa.api.tracker._storage_context.persisted_event_count` over
        the tracker :meth:`retrieve` returns (the replay-safe latest session),
        not only the suffix length from the last matching action in storage.

        Args:
            tracker: Tracker to inspect.

        Returns:
            List of serialised events that aren't currently stored.

        """
        stored = self.conversations.find_one({"sender_id": tracker.sender_id}) or {}
        all_events = self._events_from_serialized_tracker(stored)

        if not all_events:
            # Nothing persisted yet — all in-memory events are new (matches legacy
            # suffix-length 0 => islice from 0).
            return itertools.islice(tracker.events, 0, len(tracker.events))

        stored_tracker = DialogueStateTracker.from_dict(
            tracker.sender_id,
            all_events,
            tracker_slots(self),
            user_id=stored.get(USER_ID),
        )
        sliced = get_latest_replay_safe_session_tracker(
            stored_tracker,
            start_session_after_expiry=(start_session_after_expiry(self)),
            session_started_is_boundary=slices_at_session_started(self),
        )
        offset = persisted_event_count(self, sliced, tracker)

        return itertools.islice(tracker.events, offset, len(tracker.events))

    @staticmethod
    def _events_from_serialized_tracker(serialised: Dict) -> List[Dict]:
        return serialised.get("events", [])

    @staticmethod
    def _events_since_last_action_session_start(events: List[Dict]) -> List[Dict]:
        """Events from the latest ``action_session_start`` action onwards (inclusive).

        Args:
            events: All events for a conversation ID.

        Returns:
            Serialised events from the latest ``ActionExecuted(action_session_start)``
            onward. Returns all events if no such action is found.

        """
        events_after_session_start = []
        for event in reversed(events):
            events_after_session_start.append(event)
            is_flat_session_start = (
                event.get("event") == ActionExecuted.type_name
                and event.get("name") == ACTION_SESSION_START_NAME
            )
            is_proto_session_start = (
                event.get("action", {}).get("name") == ACTION_SESSION_START_NAME
            )
            if is_flat_session_start or is_proto_session_start:
                break

        return list(reversed(events_after_session_start))

    async def _retrieve(
        self, sender_id: str, fetch_events_from_all_sessions: bool
    ) -> Optional[Tuple[List[Dict[str, Any]], Optional[str]]]:
        stored = self.conversations.find_one({"sender_id": sender_id})

        # look for conversations which have used an `int` sender_id in the past
        # and update them.
        if not stored and sender_id.isdigit():
            from pymongo import ReturnDocument

            stored = self.conversations.find_one_and_update(
                {"sender_id": int(sender_id)},
                {"$set": {"sender_id": str(sender_id)}},
                return_document=ReturnDocument.AFTER,
            )

        if not stored:
            return None

        events = self._events_from_serialized_tracker(stored)

        if not fetch_events_from_all_sessions:
            events = self._events_since_last_action_session_start(events)

        # Return both events and user_id
        return events, stored.get(USER_ID)

    async def _retrieve_latest_session(
        self, sender_id: str
    ) -> Optional[DialogueStateTracker]:
        """Retrieves tracker for the latest conversation session.

        The latest session is the replay-safe slice from the last
        ``action_session_start`` action (see
        :func:`get_latest_replay_safe_session_tracker`).
        """
        result = await self._retrieve(sender_id, fetch_events_from_all_sessions=True)

        if result is None:
            return None

        events, user_id = result

        if not events:
            return None

        tracker = DialogueStateTracker.from_dict(
            sender_id, events, tracker_slots(self), user_id=user_id
        )
        latest_session = get_latest_replay_safe_session_tracker(
            tracker,
            start_session_after_expiry=(start_session_after_expiry(self)),
            session_started_is_boundary=slices_at_session_started(self),
        )
        require_stored_event_identity(self, latest_session)
        return latest_session
