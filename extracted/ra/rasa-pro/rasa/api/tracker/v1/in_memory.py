"""In-memory Mantle tracker store builtin."""

from __future__ import annotations

import json
import time
from json import JSONDecodeError
from typing import Any, Dict, Iterable, List, Optional

import structlog

from rasa.api.tracker._serialisation import SerializedTrackerAsText
from rasa.api.tracker.v1.base import BaseTrackerStore
from rasa.api.tracker.v1.types import TrackerStoreSettings
from rasa.constants import USER_ID
from rasa.shared.core.trackers import DialogueStateTracker

structlogger = structlog.get_logger(__name__)


class InMemoryTrackerStore(BaseTrackerStore, SerializedTrackerAsText):
    """Stores conversation history in memory."""

    _save_tracker_replaces_stored_conversation = True

    def __init__(self) -> None:
        """Initialise the in-memory map of serialised trackers."""
        self.store: Dict[str, str] = {}
        self.unreadable_conversations: Dict[str, str] = {}
        super().__init__()

    def connect(self, settings: TrackerStoreSettings) -> None:
        """Accept settings without opening an external connection."""

    async def save_tracker(self, tracker: DialogueStateTracker) -> None:
        """Persist the current conversation state."""
        tracker.ensure_conversation_started_timestamp()
        serialised = self.serialise_tracker(
            tracker, use_proto_json=self.uses_proto_json()
        )
        self.store[tracker.sender_id] = serialised

    async def restart_unreadable_conversation(
        self,
        conversation_id: str,
        *,
        archive_retention_seconds: Optional[int] = None,
    ) -> None:
        """Move the stored conversation aside so a new tracker starts at its ID.

        A save rewrites the whole history through the strict mapper, which
        rejects events that lost their identity, so the old document cannot be
        extended. It is kept as it is in ``unreadable_conversations``, which
        listing and counting never see; ``delete`` removes it with the
        conversation. Nothing here outlives the process, so the retention does
        not apply.
        """
        if conversation_id not in self.store:
            return
        self.unreadable_conversations[f"{conversation_id}:{time.time_ns()}"] = (
            self.store.pop(conversation_id)
        )
        structlogger.warning(
            "in_memory_tracker_store.restart.archived_unreadable_conversation",
            sender_id=conversation_id,
        )

    def _archived_conversation_keys(self, conversation_id: str) -> List[str]:
        archive_prefix = f"{conversation_id}:"
        return [
            key
            for key in self.unreadable_conversations
            # The digit check skips IDs that only share this prefix ("a" vs "a:b").
            if key.startswith(archive_prefix) and key[len(archive_prefix) :].isdigit()
        ]

    async def archived_conversation_exists(self, conversation_id: str) -> bool:
        """Return whether a copy of ``conversation_id`` was set aside."""
        return bool(self._archived_conversation_keys(conversation_id))

    async def delete(self, conversation_id: str) -> None:
        """Delete tracker for the given conversation ID.

        Also deletes the copies ``restart_unreadable_conversation`` set aside,
        even when no live conversation remains.
        """
        for archive_key in self._archived_conversation_keys(conversation_id):
            del self.unreadable_conversations[archive_key]
        if conversation_id not in self.store:
            structlogger.info(
                "in_memory_tracker_store.delete.no_tracker_for_sender_id",
                event_info=(
                    f"Could not find tracker for conversation ID '{conversation_id}'."
                ),
            )
            return None

        del self.store[conversation_id]

        structlogger.info(
            "in_memory_tracker_store.delete.deleted_tracker",
            sender_id=conversation_id,
        )

    async def tracker_keys(self) -> Iterable[str]:
        """Return conversation IDs stored in memory."""
        return self.store.keys()

    async def retrieve_tracker(
        self, conversation_id: str
    ) -> Optional[DialogueStateTracker]:
        """Return all events for ``conversation_id``."""
        if conversation_id not in self.store:
            structlogger.debug(
                "in_memory_tracker_store.retrieve.no_tracker_for_sender_id",
                event_info=(
                    f"Could not find tracker for conversation ID '{conversation_id}'."
                ),
            )
            return None

        tracker = self.deserialise_tracker(conversation_id, self.store[conversation_id])

        if not tracker:
            structlogger.debug(
                "in_memory_tracker_store.retrieve.failed_to_deserialize_tracker",
                event_info=(
                    f"Could not deserialize tracker "
                    f"for conversation ID '{conversation_id}'.",
                ),
            )
            return None

        return tracker

    async def update(
        self, tracker: DialogueStateTracker, apply_deletion_only: bool = True
    ) -> None:
        """Replace an existing tracker without streaming to the event broker."""
        tracker.clear_persisted_events_mark()
        tracker.ensure_conversation_started_timestamp()
        self.store[tracker.sender_id] = self.serialise_tracker(
            tracker, use_proto_json=self.uses_proto_json()
        )

    async def get_serialized_trackers_by_user_id(
        self,
        user_id: str,
        limit: Optional[int] = None,
        skip: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Return serialized tracker dicts for ``user_id`` without event replay."""
        result = []
        for sender_id, raw in self.store.items():
            try:
                blob = json.loads(raw)
            except (JSONDecodeError, TypeError):
                continue
            if blob.get(USER_ID) != user_id:
                continue
            events = blob.get("events") or []
            raw_ts = blob.get("conversation_started_timestamp")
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
        result.sort(key=self._sort_key_serialized)
        return self._apply_pagination_serialized(result, skip, limit)
