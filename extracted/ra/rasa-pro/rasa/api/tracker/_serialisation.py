"""Tracker serialisation helpers shared by Mantle tracker store versions.

This module does not import a published tracker version package.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Generic, Iterable, List, Optional, TypeVar

import structlog

from rasa.api.tracker._storage_context import rewriting_unidentified_events
from rasa.constants import USER_ID
from rasa.events.v1.broker_event_mapper import (
    MissingEventIdentityError,
    event_to_broker_event_dict,
    event_to_dict_allowing_missing_identity,
)
from rasa.shared.core.events import Event
from rasa.shared.core.trackers import DialogueStateTracker

structlogger = structlog.get_logger()

SerializationType = TypeVar("SerializationType")


def _event_to_proto_json(
    event: Event,
    conversation_id: str,
    user_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Map an event to its ProtoJSON body, or ``None`` when it has no mapping."""
    return event_to_broker_event_dict(
        event,
        conversation_id,
        user_id,
        os.environ.get("RASA_ENVIRONMENT"),
    )


def serialise_event(
    event: Event,
    conversation_id: str,
    user_id: Optional[str] = None,
    use_proto_json: Optional[bool] = None,
) -> Dict[str, Any]:
    """Serialize an event for the tracker store.

    Pass ``use_proto_json`` from the store's ``uses_proto_json`` when
    serializing a batch. When omitted or false, the classic flat contract is
    used.

    Events without a ProtoJSON payload fall back to the classic flat format so
    the store keeps a complete, replayable history.
    """
    if not use_proto_json:
        return event.as_dict()
    try:
        body = _event_to_proto_json(event, conversation_id, user_id)
    except MissingEventIdentityError:
        if not rewriting_unidentified_events():
            raise
        body = event_to_dict_allowing_missing_identity(
            event, conversation_id, user_id, os.environ.get("RASA_ENVIRONMENT")
        )
    return body or event.as_dict()


def serialise_events(
    events: Iterable[Event],
    conversation_id: str,
    user_id: Optional[str] = None,
    use_proto_json: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """Serialize events for the tracker store, one entry per event."""
    return [
        serialise_event(event, conversation_id, user_id, use_proto_json)
        for event in events
    ]


def serialise_events_for_broker(
    events: Iterable[Event],
    conversation_id: str,
    user_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Serialize events for the ProtoJSON broker contract.

    Unlike :func:`serialise_events`, events without a ProtoJSON payload are
    omitted: the broker publishes the versioned contract only. Those skips
    are legacy CALM types. A Mantle event with no mapper raises
    ``UnmappedBrokerEventError`` instead of being dropped.
    """
    bodies = []
    skipped = 0
    for event in events:
        body = _event_to_proto_json(event, conversation_id, user_id)
        if body is None:
            skipped += 1
            continue
        bodies.append(body)
    if skipped:
        structlogger.debug(
            "tracker.serialise.skipped_events",
            skipped=skipped,
            conversation_id=conversation_id,
        )
    return bodies


class SerializedTrackerRepresentation(Generic[SerializationType]):
    """Mixin class for specifying different serialization methods per store."""

    @staticmethod
    def serialise_tracker(
        tracker: DialogueStateTracker,
        use_proto_json: Optional[bool] = None,
    ) -> SerializationType:
        """Requires implementation to return representation of tracker."""
        raise NotImplementedError()


class SerializedTrackerAsText(SerializedTrackerRepresentation[str]):
    """Mixin class that returns the serialized tracker as string."""

    @staticmethod
    def serialise_tracker(
        tracker: DialogueStateTracker,
        use_proto_json: Optional[bool] = None,
    ) -> str:
        """Serializes the tracker, returns representation of the tracker."""
        dialogue = tracker.as_dialogue()
        dialogue_dict = dialogue.as_dict()
        dialogue_dict["events"] = serialise_events(
            tracker.events,
            tracker.sender_id,
            tracker.user_id,
            use_proto_json=use_proto_json,
        )
        dialogue_dict["sender_id"] = tracker.sender_id

        return json.dumps(dialogue_dict)


class SerializedTrackerAsDict(SerializedTrackerRepresentation[Dict]):
    """Mixin class that returns the serialized tracker as dictionary."""

    @staticmethod
    def serialise_tracker(
        tracker: DialogueStateTracker,
        use_proto_json: Optional[bool] = None,
    ) -> Dict:
        """Serializes the tracker, returns representation of the tracker."""
        serialized_tracker = tracker.as_dialogue().as_dict()
        serialized_tracker["events"] = serialise_events(
            tracker.events,
            tracker.sender_id,
            tracker.user_id,
            use_proto_json=use_proto_json,
        )
        serialized_tracker.update({"sender_id": tracker.sender_id})

        serialized_user_id = serialized_tracker.get(USER_ID)
        if serialized_user_id is None:
            serialized_tracker.pop(USER_ID)

        serialized_conversation_started_timestamp = serialized_tracker.get(
            "conversation_started_timestamp"
        )
        if serialized_conversation_started_timestamp is None:
            serialized_tracker.pop("conversation_started_timestamp")

        return serialized_tracker
