"""Map Rasa tracker events to the versioned broker event contract."""

import json
import os
import time
from typing import Any, Dict, List, Literal, Optional, Tuple, TypeAlias, cast

from google.protobuf import json_format, struct_pb2

from rasa.events.v1 import broker_event_pb2
from rasa.shared.constants import ASSISTANT_ID_KEY
from rasa.shared.core.event_identity import new_event_id
from rasa.shared.core.events import (
    ActionExecuted,
    BotUttered,
    ConversationInactive,
    DialogueStackUpdated,
    Event,
    InternalErrorHandled,
    MemoryCleared,
    MemorySet,
    OrderedBlockCancelled,
    OrderedBlockCompleted,
    OrderedBlockEntered,
    OrderedBlockInterrupted,
    OrderedBlockResumed,
    SessionEnded,
    SessionStarted,
    SkillActivated,
    SkillCancelled,
    SkillCompleted,
    SkillInterrupted,
    SkillResumed,
    ToolExecuted,
    UnsupportedRequestClassified,
    UserBargeIn,
    UserInputSuppressed,
    UserSilenceTimeout,
    UserUttered,
)
from rasa.shared.engine_version import ENGINE_VERSION_KEY
from rasa.shared.exceptions import RasaException
from rasa.shared.nlu.constants import METADATA_SESSION_ID

# grpc_tools builds message classes dynamically, so mypy cannot inspect them.
_BrokerEvent: TypeAlias = broker_event_pb2.BrokerEvent  # type: ignore[name-defined,attr-defined]
_UserUttered: TypeAlias = broker_event_pb2.UserUttered  # type: ignore[name-defined,attr-defined]
_BotUttered: TypeAlias = broker_event_pb2.BotUttered  # type: ignore[name-defined,attr-defined]
_MemorySet: TypeAlias = broker_event_pb2.MemorySet  # type: ignore[name-defined,attr-defined]
_ToolExecuted: TypeAlias = broker_event_pb2.ToolExecuted  # type: ignore[name-defined,attr-defined]
_ActionExecuted: TypeAlias = broker_event_pb2.ActionExecuted  # type: ignore[name-defined,attr-defined]
_CallRecordingStarted: TypeAlias = broker_event_pb2.CallRecordingStarted  # type: ignore[name-defined,attr-defined]
_CallRecordingAvailable: TypeAlias = broker_event_pb2.CallRecordingAvailable  # type: ignore[name-defined,attr-defined]
_CallRecordingFailed: TypeAlias = broker_event_pb2.CallRecordingFailed  # type: ignore[name-defined,attr-defined]
_CallRecordingSkipped: TypeAlias = broker_event_pb2.CallRecordingSkipped  # type: ignore[name-defined,attr-defined]


class UnmappedBrokerEventError(RasaException):
    """Raised when a Mantle event or proto payload has no mapper."""


class MissingEventIdentityError(RasaException):
    """Raised when an event has no ``event_id``, ``sequence`` or ``session_id``."""


class InvalidBrokerEventError(RasaException):
    """Raised when a ProtoJSON object is not a loadable broker event."""


SERIALIZED_EVENT_TYPE_NAMES = frozenset(
    {
        ActionExecuted.type_name,
        BotUttered.type_name,
        ConversationInactive.type_name,
        DialogueStackUpdated.type_name,
        InternalErrorHandled.type_name,
        MemoryCleared.type_name,
        MemorySet.type_name,
        OrderedBlockCancelled.type_name,
        OrderedBlockCompleted.type_name,
        OrderedBlockEntered.type_name,
        OrderedBlockInterrupted.type_name,
        OrderedBlockResumed.type_name,
        SessionEnded.type_name,
        SessionStarted.type_name,
        SkillActivated.type_name,
        SkillCancelled.type_name,
        SkillCompleted.type_name,
        SkillInterrupted.type_name,
        SkillResumed.type_name,
        ToolExecuted.type_name,
        UnsupportedRequestClassified.type_name,
        UserBargeIn.type_name,
        UserInputSuppressed.type_name,
        UserSilenceTimeout.type_name,
        UserUttered.type_name,
    }
)

# Legacy CALM tracker types that this mapper skips. Mantle no longer emits
# flow_* / slot / mcp_tool_executed, but historical trackers still carry them,
# so they stay listed. A new Mantle-only Event type must get a mapper — it must
# not be added here.
UNSERIALIZED_EVENT_TYPE_NAMES = frozenset(
    {
        "action_execution_rejected",
        "active_loop",
        "agent",
        "agent_cancelled",
        "agent_completed",
        "agent_interrupted",
        "agent_processing",
        "agent_resumed",
        "agent_started",
        "cancel_reminder",
        "entities",
        "error",
        "export",
        "flow_cancelled",
        "flow_completed",
        "flow_interrupted",
        "flow_resumed",
        "flow_started",
        "followup",
        "form",
        "form_validation",
        "loop_interrupted",
        "mcp_tool_executed",
        "pause",
        "reminder",
        "reset_slots",
        "restart",
        "resume",
        "rewind",
        "routing_session_ended",
        "slot",
        "undo",
        "user_featurization",
    }
)

# Tracker sequences are 0-based, so 0 is a real position. A negative value marks a
# broker-only event as outside the tracker sequence while the field stays set.
UNSEQUENCED_SEQUENCE = -1

# Envelope fields every stored Mantle event must carry. The names are the
# ProtoJSON keys, so loaders and the strict mapper share one spelling.
EVENT_ID_FIELD = "event_id"
SEQUENCE_FIELD = "sequence"
SESSION_ID_FIELD = "session_id"

# Published on the broker for consumers such as Studio. These payloads have no
# tracker event, so loading a conversation must skip them instead of failing.
BROKER_ONLY_PAYLOAD_NAMES = frozenset(
    {
        "call_recording_started",
        "call_recording_available",
        "call_recording_failed",
        "call_recording_skipped",
    }
)


def is_broker_contract_event(event: Event) -> bool:
    """Whether *event* is part of the versioned broker event contract.

    Legacy CALM types (``UNSERIALIZED_EVENT_TYPE_NAMES``) are not: the broker
    skips them and the tracker store persists them in the classic format,
    which keeps no ``event_id`` or ``sequence``. Mantle no longer writes
    them, but trackers recorded before that still contain them.

    Args:
        event: Tracker event to check.

    Returns:
        ``True`` unless the event type is a skipped legacy CALM type.
    """
    return event.type_name not in UNSERIALIZED_EVENT_TYPE_NAMES


def event_to_broker_event(
    event: Event,
    conversation_id: str,
    user_id: Optional[str] = None,
    deployment_environment: Optional[str] = None,
) -> Optional[_BrokerEvent]:
    """Map a supported tracker event to a broker event.

    Args:
        event: Tracker event to map.
        conversation_id: ID of the conversation containing the event.
        user_id: ID of the user participating in the conversation.
        deployment_environment: Name of the Rasa deployment environment.

    Returns:
        The mapped broker event, or ``None`` when the event type is a skipped
        legacy CALM type listed in ``UNSERIALIZED_EVENT_TYPE_NAMES``.

    Raises:
        UnmappedBrokerEventError: If the event type is Mantle-only and has
            no mapper.
        MissingEventIdentityError: If the event has no ``event_id``,
            ``sequence`` or ``session_id``. A tracker assigns all three when
            the event is appended.
    """
    broker_event, missing = _map_event(
        event, conversation_id, user_id, deployment_environment
    )
    if missing:
        raise MissingEventIdentityError(
            f"Event type '{event.type_name}' is missing {', '.join(missing)}. "
            "Events get their identity when they are appended to a tracker."
        )
    return broker_event


def event_to_dict_allowing_missing_identity(
    event: Event,
    conversation_id: str,
    user_id: Optional[str] = None,
    deployment_environment: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Map a tracker event to a ProtoJSON body that keeps its missing identity.

    An event that lost its identity is still mapped, so its missing
    ``event_id``, ``sequence`` and ``session_id`` are ``None`` in the body
    rather than an error. The Inspector uses it to show such an event, and an
    anonymization rewrite uses it to store the event back unidentified. Never
    published to the broker. A missing ``sequence`` is ``None``, not the proto
    default ``0``.

    Returns:
        The ProtoJSON dictionary, or ``None`` for a skipped legacy CALM type.
    """
    broker_event, missing = _map_event(
        event, conversation_id, user_id, deployment_environment
    )
    if broker_event is None:
        return None
    serialized = broker_event_to_dict(broker_event)
    for field in missing:
        serialized[field] = None
    return serialized


def _map_event(
    event: Event,
    conversation_id: str,
    user_id: Optional[str],
    deployment_environment: Optional[str],
) -> Tuple[Optional[_BrokerEvent], List[str]]:
    """Build the broker event and name the identity fields the event lacks.

    The broker event is only fit to publish when no field is missing; with
    missing fields its identity values are placeholders.
    """
    if not is_broker_contract_event(event):
        return None, []

    payload = _event_to_payload(event)
    if payload is None:
        raise UnmappedBrokerEventError(
            f"No broker mapping for event type '{event.type_name}'. "
            "Add a mapper for this Mantle event, or list a legacy CALM type "
            "in UNSERIALIZED_EVENT_TYPE_NAMES."
        )

    metadata_json, session_id, agent_id = _envelope_metadata(event)
    event_id = event.event_id if event.event_id and event.event_id.strip() else None
    missing = [
        name
        for name, value in (
            (EVENT_ID_FIELD, event_id),
            (SEQUENCE_FIELD, event.sequence),
            (SESSION_ID_FIELD, session_id),
        )
        if value is None
    ]

    payload_name, payload_message = payload
    broker_event = _BrokerEvent(
        conversation_id=conversation_id,
        timestamp=event.timestamp,
        event_id=event_id or "",
        sequence=event.sequence if event.sequence is not None else 0,
        session_id=session_id or "",
    )
    if user_id is not None:
        broker_event.user_id = user_id
    if agent_id is not None:
        broker_event.agent_id = agent_id
    if metadata_json is not None:
        broker_event.metadata = metadata_json
    if deployment_environment is not None:
        broker_event.deployment_environment = deployment_environment
    getattr(broker_event, payload_name).CopyFrom(payload_message)
    return broker_event, missing


def broker_event_to_event(
    broker_event: _BrokerEvent,
) -> Optional[Event]:
    """Map a broker event to its tracker event.

    Args:
        broker_event: Broker event to map.

    Returns:
        The mapped tracker event, or ``None`` when the broker event has no
        payload or the payload is broker-only (call recording).

    Raises:
        UnmappedBrokerEventError: If the payload has no mapper.
    """
    payload_name = broker_event.WhichOneof("payload")
    if payload_name is None or payload_name in BROKER_ONLY_PAYLOAD_NAMES:
        return None

    mapper = _BROKER_EVENT_MAPPERS.get(payload_name)
    if mapper is None:
        raise UnmappedBrokerEventError(
            f"No tracker mapping for broker payload '{payload_name}'. "
            "Add a mapper for this Mantle payload."
        )

    mapped_event = mapper(broker_event)
    if mapped_event is None:
        return None
    _apply_identity(mapped_event, broker_event)
    return mapped_event


def broker_event_to_dict(
    broker_event: _BrokerEvent,
) -> Dict[str, Any]:
    """Serialize a broker event with default ProtoJSON field names and nulls."""
    serialized = json_format.MessageToDict(
        broker_event,
        always_print_fields_with_no_presence=True,
    )
    _null_fill_optional_fields(broker_event, serialized)
    return serialized


def broker_event_from_dict(
    serialized: Dict[str, Any],
) -> _BrokerEvent:
    """Parse a ProtoJSON dictionary into a broker event.

    Unknown fields are ignored so an older reader can accept an additive
    field from a newer event. This matches ``brokerEventFromJson``.
    """
    return json_format.ParseDict(
        serialized,
        _BrokerEvent(),
        ignore_unknown_fields=True,
    )


def unrecognized_broker_event_keys(serialized: Dict[str, Any]) -> list[str]:
    """Return top-level keys that are not part of the broker event contract.

    Names only, sorted. An older reader drops an unknown payload arm, and
    these names are what a log can record without the values.

    Args:
        serialized: ProtoJSON object. Unknown fields are not parsed.

    Returns:
        Key names absent from ``BrokerEvent``.
    """
    known_names = {field.json_name for field in _BrokerEvent.DESCRIPTOR.fields}
    return sorted(key for key in serialized if key not in known_names)


def event_to_broker_event_dict(
    event: Event,
    conversation_id: str,
    user_id: Optional[str] = None,
    rasa_environment: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Map a supported tracker event directly to its ProtoJSON dictionary."""
    broker_event = event_to_broker_event(
        event,
        conversation_id,
        user_id,
        rasa_environment,
    )
    if broker_event is None:
        return None
    return broker_event_to_dict(broker_event)


def recording_broker_event_dict(
    conversation_id: str,
    payload_name: str,
    call_id: str,
    *,
    session_id: str,
    assistant_id: str,
    error: str = "",
    provider: str = "",
    bucket: str = "",
    key: str = "",
    uri: str = "",
    content_type: str = "",
) -> Dict[str, Any]:
    """Serialize one call-recording outcome as a BrokerEvent.

    These payloads are broker-only. ``sequence`` is set to
    ``UNSEQUENCED_SEQUENCE`` so the notification is not given a tracker sequence
    number. A fresh
    ``event_id`` and ``timestamp`` are minted for each call.

    Args:
        conversation_id: Tracker conversation id.
        payload_name: Which recording outcome to publish.
        call_id: Voice call id.
        session_id: Session the recording belongs to. Required, as for every
            other Mantle event.
        assistant_id: Assistant the call ran against. Empty when unknown.
        error: Encode or upload failure. Set for a failed recording.
        provider: Storage provider. Set for an available recording.
        bucket: Storage bucket or container. Set for an available recording.
        key: Object key. Set for an available recording.
        uri: Location of the stored file. Set for an available recording.
        content_type: Media type of the stored file.

    Returns:
        ProtoJSON dictionary with one recording payload key.

    Raises:
        RuntimeError: If ``payload_name`` is not a recording payload.
        ValueError: If ``session_id`` is blank.
    """
    if not session_id.strip():
        raise ValueError("A recording event needs a non-empty session_id.")

    broker_event = _BrokerEvent(
        conversation_id=conversation_id,
        timestamp=time.time(),
        event_id=new_event_id(),
        sequence=UNSEQUENCED_SEQUENCE,
        session_id=session_id,
    )
    if assistant_id:
        broker_event.agent_id = assistant_id
    deployment_environment = os.environ.get("RASA_ENVIRONMENT")
    if deployment_environment:
        broker_event.deployment_environment = deployment_environment

    if payload_name == "call_recording_started":
        message = _CallRecordingStarted(call_id=call_id)
    elif payload_name == "call_recording_available":
        message = _CallRecordingAvailable(
            call_id=call_id,
            provider=provider,
            bucket=bucket,
            key=key,
            uri=uri,
            content_type=content_type,
        )
    elif payload_name == "call_recording_failed":
        message = _CallRecordingFailed(call_id=call_id, error=error)
    elif payload_name == "call_recording_skipped":
        message = _CallRecordingSkipped(call_id=call_id)
    else:
        raise RuntimeError(f"No recording payload for event '{payload_name}'.")

    getattr(broker_event, payload_name).CopyFrom(message)
    return broker_event_to_dict(broker_event)


def broker_event_dict_to_event(serialized: Dict[str, Any]) -> Optional[Event]:
    """Map a ProtoJSON broker event dictionary to its tracker event.

    The loaded event records which envelope identity fields the stored row
    lacked. That is read from the row, not the parsed message: a field without
    presence parses a missing value as its default, so a missing ``sequence``
    would look like position ``0``.
    """
    broker_event = broker_event_from_dict(serialized)
    event = broker_event_to_event(broker_event)
    if event is not None:
        gaps = _identity_gaps(serialized, broker_event)
        event.stored_identity_gaps = gaps
        if SEQUENCE_FIELD in gaps:
            event.sequence = None
    return event


def require_broker_event_dict(serialized: Dict[str, Any]) -> Optional[Event]:
    """Return the tracker event for ProtoJSON, or ``None`` for a notice.

    A voice call also publishes recording notices (``call_recording_started``,
    ``call_recording_available``, ``call_recording_failed``, and
    ``call_recording_skipped``). Those notices are broker messages only: they
    have no dialogue event, and loading a conversation skips them.

    The returned event is the one parse of ``serialized``. Callers that load
    a tracker should keep it instead of parsing the body again.

    Args:
        serialized: One object from a tracker HTTP body.

    Returns:
        The tracker event, or ``None`` when the payload is broker-only.

    Raises:
        InvalidBrokerEventError: The object is not ProtoJSON, has no payload,
            or the payload cannot be loaded as a tracker event.
    """
    try:
        broker_event = broker_event_from_dict(serialized)
    except json_format.ParseError as error:
        raise InvalidBrokerEventError(str(error)) from error

    payload_name = broker_event.WhichOneof("payload")
    if payload_name is None:
        raise InvalidBrokerEventError("ProtoJSON event is missing a payload.")
    if payload_name in BROKER_ONLY_PAYLOAD_NAMES:
        return None

    try:
        mapped_event = broker_event_to_event(broker_event)
    except (UnmappedBrokerEventError, ValueError) as error:
        raise InvalidBrokerEventError(str(error)) from error
    if mapped_event is None:
        raise InvalidBrokerEventError("ProtoJSON event could not be loaded.")
    return mapped_event


def _event_to_payload(
    event: Event,
) -> Optional[tuple[str, Any]]:
    if isinstance(event, SessionStarted):
        return "session_started", _session_started_to_proto(event)
    if isinstance(event, ConversationInactive):
        return "inactive", broker_event_pb2.ConversationInactive()  # type: ignore[attr-defined]
    if isinstance(event, SessionEnded):
        return "session_ended", broker_event_pb2.SessionEnded()  # type: ignore[attr-defined]
    if isinstance(event, UserUttered):
        return "user", _user_uttered_to_proto(event)
    if isinstance(event, BotUttered):
        return "bot", _bot_uttered_to_proto(event)
    if isinstance(event, UserBargeIn):
        return "user_barge_in", broker_event_pb2.UserBargeIn()  # type: ignore[attr-defined]
    if isinstance(event, UserSilenceTimeout):
        return "user_silence_timeout", broker_event_pb2.UserSilenceTimeout(  # type: ignore[attr-defined]
            timeout=event.timeout,
            timeout_source=event.timeout_source,
        )
    if isinstance(event, UserInputSuppressed):
        return "user_input_suppressed", broker_event_pb2.UserInputSuppressed(  # type: ignore[attr-defined]
            text=event.text,
            modality=event.modality,
            reason=event.reason,
        )
    if isinstance(event, MemorySet):
        return "memory_set", _memory_set_to_proto(event)
    if isinstance(event, MemoryCleared):
        return "memory_cleared", broker_event_pb2.MemoryCleared(  # type: ignore[attr-defined]
            key=event.key
        )
    if isinstance(event, SkillActivated):
        return "skill_activated", broker_event_pb2.SkillActivated(  # type: ignore[attr-defined]
            skill_id=event.skill_id
        )
    if isinstance(event, SkillCompleted):
        return "skill_completed", broker_event_pb2.SkillCompleted(  # type: ignore[attr-defined]
            skill_id=event.skill_id
        )
    if isinstance(event, SkillCancelled):
        return "skill_cancelled", broker_event_pb2.SkillCancelled(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            step_id=event.step_id,
        )
    if isinstance(event, SkillInterrupted):
        return "skill_interrupted", broker_event_pb2.SkillInterrupted(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            step_id=event.step_id,
        )
    if isinstance(event, SkillResumed):
        return "skill_resumed", broker_event_pb2.SkillResumed(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            step_id=event.step_id,
        )
    if isinstance(event, OrderedBlockEntered):
        return "ordered_block_entered", broker_event_pb2.OrderedBlockEntered(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            block_id=event.block_id,
        )
    if isinstance(event, OrderedBlockCompleted):
        return "ordered_block_completed", broker_event_pb2.OrderedBlockCompleted(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            block_id=event.block_id,
            step_id=event.step_id,
        )
    if isinstance(event, OrderedBlockCancelled):
        return "ordered_block_cancelled", broker_event_pb2.OrderedBlockCancelled(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            block_id=event.block_id,
            step_id=event.step_id,
        )
    if isinstance(event, OrderedBlockInterrupted):
        return (
            "ordered_block_interrupted",
            broker_event_pb2.OrderedBlockInterrupted(  # type: ignore[attr-defined]
                skill_id=event.skill_id,
                block_id=event.block_id,
                step_id=event.step_id,
            ),
        )
    if isinstance(event, OrderedBlockResumed):
        return "ordered_block_resumed", broker_event_pb2.OrderedBlockResumed(  # type: ignore[attr-defined]
            skill_id=event.skill_id,
            block_id=event.block_id,
            step_id=event.step_id,
        )
    if isinstance(event, ToolExecuted):
        return "tool_executed", _tool_executed_to_proto(event)
    if isinstance(event, DialogueStackUpdated):
        return "stack", broker_event_pb2.DialogueStackUpdated(  # type: ignore[attr-defined]
            update=event.update
        )
    if isinstance(event, ActionExecuted):
        return "action", _action_executed_to_proto(event)
    if isinstance(event, UnsupportedRequestClassified):
        return (
            "unsupported_request_classified",
            broker_event_pb2.UnsupportedRequestClassified(  # type: ignore[attr-defined]
                label=event.label,
                reason=event.reason,
                user_message=event.user_message,
            ),
        )
    if isinstance(event, InternalErrorHandled):
        return (
            "internal_error_handled",
            broker_event_pb2.InternalErrorHandled(  # type: ignore[attr-defined]
                reason=event.reason, handled_by=event.handled_by
            ),
        )
    return None


def _user_uttered_to_proto(
    event: UserUttered,
) -> _UserUttered:
    payload = _UserUttered()
    if event.text is not None:
        payload.text = event.text
    payload.parse_data.CopyFrom(_dict_to_struct(event.parse_data))
    if event.input_channel is not None:
        payload.input_channel = event.input_channel
    if event.message_id is not None:
        payload.message_id = event.message_id
    if event.anonymized_at is not None:
        payload.anonymized_at = event.anonymized_at.timestamp()
    return payload


def _bot_uttered_to_proto(
    event: BotUttered,
) -> _BotUttered:
    payload = _BotUttered()
    if event.text is not None:
        payload.text = event.text
    payload.data.CopyFrom(_dict_to_struct(event.data))
    if event.anonymized_at is not None:
        payload.anonymized_at = event.anonymized_at.timestamp()
    return payload


def _memory_set_to_proto(event: MemorySet) -> _MemorySet:
    payload = _MemorySet(
        key=event.key,
        value_json=_dump_json(event.value),
    )
    if event.anonymized_at is not None:
        payload.anonymized_at = event.anonymized_at.timestamp()
    return payload


def _tool_executed_to_proto(
    event: ToolExecuted,
) -> _ToolExecuted:
    payload = _ToolExecuted(
        tool_name=event.tool_name,
        arguments_json=_dump_json(event.arguments),
        source=event.source,
        is_error=event.is_error,
    )
    if event.result is not None:
        payload.result_json = _dump_json(event.result)
    if event.error_message is not None:
        payload.error_message = event.error_message
    if event.mcp_server is not None:
        payload.mcp_server = event.mcp_server
    if event.is_hint is not None:
        payload.is_hint = event.is_hint
    return payload


def _action_executed_to_proto(
    event: ActionExecuted,
) -> _ActionExecuted:
    payload = _ActionExecuted(hide_rule_turn=event.hide_rule_turn)
    if event.action_name is not None:
        payload.name = event.action_name
    if event.policy is not None:
        payload.policy = event.policy
    if event.confidence is not None:
        payload.confidence = event.confidence
    if event.action_text is not None:
        payload.action_text = event.action_text
    return payload


def _user_uttered_from_proto(
    broker_event: _BrokerEvent,
) -> UserUttered:
    payload = broker_event.user
    parse_data = json_format.MessageToDict(payload.parse_data)
    return UserUttered(
        text=_optional_scalar(payload, "text"),
        intent=parse_data.get("intent"),
        entities=parse_data.get("entities"),
        parse_data=parse_data,
        timestamp=broker_event.timestamp,
        input_channel=_optional_scalar(payload, "input_channel"),
        message_id=_optional_scalar(payload, "message_id"),
        metadata=_metadata_from_proto(broker_event),
        anonymized_at=_optional_scalar(payload, "anonymized_at"),
    )


def _session_started_to_proto(event: SessionStarted) -> Any:
    payload = broker_event_pb2.SessionStarted()  # type: ignore[attr-defined]
    if event.engine_version is not None:
        payload.engine_version = event.engine_version
    return payload


def _session_started_from_proto(
    broker_event: _BrokerEvent,
) -> SessionStarted:
    payload = broker_event.session_started
    return SessionStarted(
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
        engine_version=_optional_scalar(payload, ENGINE_VERSION_KEY),
    )


def _session_ended_from_proto(
    broker_event: _BrokerEvent,
) -> SessionEnded:
    return SessionEnded(
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _conversation_inactive_from_proto(
    broker_event: _BrokerEvent,
) -> ConversationInactive:
    return ConversationInactive(
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _user_silence_timeout_from_proto(
    broker_event: _BrokerEvent,
) -> UserSilenceTimeout:
    payload = broker_event.user_silence_timeout
    return UserSilenceTimeout(
        timeout=payload.timeout,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
        timeout_source=_optional_scalar(payload, "timeout_source"),
    )


def _user_barge_in_from_proto(
    broker_event: _BrokerEvent,
) -> UserBargeIn:
    return UserBargeIn(
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _user_input_suppressed_from_proto(
    broker_event: _BrokerEvent,
) -> UserInputSuppressed:
    payload = broker_event.user_input_suppressed
    return UserInputSuppressed(
        text=payload.text,
        modality=payload.modality,
        reason=payload.reason,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _bot_uttered_from_proto(
    broker_event: _BrokerEvent,
) -> BotUttered:
    payload = broker_event.bot
    return BotUttered(
        text=_optional_scalar(payload, "text"),
        data=json_format.MessageToDict(payload.data),
        metadata=_metadata_from_proto(broker_event),
        timestamp=broker_event.timestamp,
        anonymized_at=_optional_scalar(payload, "anonymized_at"),
    )


def _memory_set_from_proto(
    broker_event: _BrokerEvent,
) -> MemorySet:
    payload = broker_event.memory_set
    return MemorySet(
        key=payload.key,
        value=_load_json(payload.value_json),
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
        anonymized_at=_optional_scalar(payload, "anonymized_at"),
    )


def _memory_cleared_from_proto(
    broker_event: _BrokerEvent,
) -> MemoryCleared:
    return MemoryCleared(
        key=broker_event.memory_cleared.key,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _skill_activated_from_proto(
    broker_event: _BrokerEvent,
) -> SkillActivated:
    return SkillActivated(
        skill_id=broker_event.skill_activated.skill_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _skill_completed_from_proto(
    broker_event: _BrokerEvent,
) -> SkillCompleted:
    return SkillCompleted(
        skill_id=broker_event.skill_completed.skill_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _skill_cancelled_from_proto(
    broker_event: _BrokerEvent,
) -> SkillCancelled:
    payload = broker_event.skill_cancelled
    return SkillCancelled(
        skill_id=payload.skill_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _skill_interrupted_from_proto(
    broker_event: _BrokerEvent,
) -> SkillInterrupted:
    payload = broker_event.skill_interrupted
    return SkillInterrupted(
        skill_id=payload.skill_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _skill_resumed_from_proto(
    broker_event: _BrokerEvent,
) -> SkillResumed:
    payload = broker_event.skill_resumed
    return SkillResumed(
        skill_id=payload.skill_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _ordered_block_entered_from_proto(
    broker_event: _BrokerEvent,
) -> OrderedBlockEntered:
    payload = broker_event.ordered_block_entered
    return OrderedBlockEntered(
        skill_id=payload.skill_id,
        block_id=payload.block_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _ordered_block_completed_from_proto(
    broker_event: _BrokerEvent,
) -> OrderedBlockCompleted:
    payload = broker_event.ordered_block_completed
    return OrderedBlockCompleted(
        skill_id=payload.skill_id,
        block_id=payload.block_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _ordered_block_cancelled_from_proto(
    broker_event: _BrokerEvent,
) -> OrderedBlockCancelled:
    payload = broker_event.ordered_block_cancelled
    return OrderedBlockCancelled(
        skill_id=payload.skill_id,
        block_id=payload.block_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _ordered_block_interrupted_from_proto(
    broker_event: _BrokerEvent,
) -> OrderedBlockInterrupted:
    payload = broker_event.ordered_block_interrupted
    return OrderedBlockInterrupted(
        skill_id=payload.skill_id,
        block_id=payload.block_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _ordered_block_resumed_from_proto(
    broker_event: _BrokerEvent,
) -> OrderedBlockResumed:
    payload = broker_event.ordered_block_resumed
    return OrderedBlockResumed(
        skill_id=payload.skill_id,
        block_id=payload.block_id,
        step_id=payload.step_id,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _tool_executed_from_proto(
    broker_event: _BrokerEvent,
) -> ToolExecuted:
    payload = broker_event.tool_executed
    source = cast(Literal["local", "mcp"], payload.source)
    return ToolExecuted(
        tool_name=payload.tool_name,
        arguments=_load_json_object(payload.arguments_json),
        source=source,
        result=(
            _load_json(payload.result_json) if payload.HasField("result_json") else None
        ),
        is_error=payload.is_error,
        error_message=_optional_scalar(payload, "error_message"),
        mcp_server=_optional_scalar(payload, "mcp_server"),
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
        is_hint=_optional_scalar(payload, "is_hint"),
    )


def _dialogue_stack_updated_from_proto(
    broker_event: _BrokerEvent,
) -> DialogueStackUpdated:
    return DialogueStackUpdated(
        update=broker_event.stack.update,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _action_executed_from_proto(
    broker_event: _BrokerEvent,
) -> ActionExecuted:
    payload = broker_event.action
    return ActionExecuted(
        action_name=_optional_scalar(payload, "name"),
        policy=_optional_scalar(payload, "policy"),
        confidence=_optional_scalar(payload, "confidence"),
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
        action_text=_optional_scalar(payload, "action_text"),
        hide_rule_turn=payload.hide_rule_turn,
    )


def _unsupported_request_classified_from_proto(
    broker_event: _BrokerEvent,
) -> UnsupportedRequestClassified:
    payload = broker_event.unsupported_request_classified
    return UnsupportedRequestClassified(
        label=payload.label,
        reason=payload.reason,
        user_message=payload.user_message,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _internal_error_handled_from_proto(
    broker_event: _BrokerEvent,
) -> InternalErrorHandled:
    payload = broker_event.internal_error_handled
    return InternalErrorHandled(
        reason=payload.reason,
        handled_by=payload.handled_by,
        timestamp=broker_event.timestamp,
        metadata=_metadata_from_proto(broker_event),
    )


def _envelope_metadata(
    event: Event,
) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Split metadata JSON from promoted session and assistant identifiers."""
    metadata = dict(event.metadata) if event.metadata else {}
    raw_session_id = metadata.get(METADATA_SESSION_ID)
    if isinstance(raw_session_id, str) and raw_session_id.strip():
        session_id = metadata.pop(METADATA_SESSION_ID)
    else:
        session_id = None
    raw_assistant_id = metadata.pop(ASSISTANT_ID_KEY, None)
    agent_id = raw_assistant_id if isinstance(raw_assistant_id, str) else None
    metadata_json = _dump_json(metadata) if metadata else None
    return metadata_json, session_id, agent_id


def _apply_identity(event: Event, broker_event: _BrokerEvent) -> None:
    if not _is_unset(broker_event.event_id):
        event.event_id = broker_event.event_id
    if broker_event.sequence >= 0:
        event.sequence = broker_event.sequence


def _identity_gaps(
    serialized: Dict[str, Any], broker_event: _BrokerEvent
) -> tuple[str, ...]:
    """Name the identity fields that a stored tracker row lacks or leaves blank.

    A negative ``sequence`` counts as missing: only broker-only call recording
    events are unsequenced, and those never load as tracker events.
    """
    return tuple(
        field
        for field in (EVENT_ID_FIELD, SEQUENCE_FIELD, SESSION_ID_FIELD)
        if _is_unset(serialized.get(field))
        or (field == SEQUENCE_FIELD and broker_event.sequence < 0)
    )


def _is_unset(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _metadata_from_proto(
    broker_event: _BrokerEvent,
) -> Dict[str, Any]:
    metadata = (
        {}
        if _is_unset(broker_event.metadata)
        else _load_json_object(broker_event.metadata)
    )
    if not _is_unset(broker_event.session_id):
        metadata[METADATA_SESSION_ID] = broker_event.session_id
    if not _is_unset(broker_event.agent_id):
        metadata[ASSISTANT_ID_KEY] = broker_event.agent_id
    return metadata


def _dict_to_struct(value: Dict[str, Any]) -> struct_pb2.Struct:
    normalized = _load_json_object(_dump_json(value))
    return json_format.ParseDict(normalized, struct_pb2.Struct())


def _dump_json(value: Any) -> str:
    return json.dumps(value)


def _load_json(value: str) -> Any:
    return json.loads(value)


def _load_json_object(value: str) -> Dict[str, Any]:
    decoded = _load_json(value)
    if not isinstance(decoded, dict):
        raise ValueError("Expected a JSON object")
    return decoded


def _optional_scalar(message: Any, field_name: str) -> Any:
    return getattr(message, field_name) if message.HasField(field_name) else None


def _null_fill_optional_fields(
    message: Any,
    serialized: Dict[str, Any],
) -> None:
    for field in message.DESCRIPTOR.fields:
        if _is_unset_optional_field(message, field):
            serialized[field.json_name] = None
            continue
        if (
            field.message_type is not None
            and field.has_presence
            and message.HasField(field.name)
            and isinstance(serialized.get(field.json_name), dict)
        ):
            _null_fill_optional_fields(
                getattr(message, field.name),
                serialized[field.json_name],
            )


def _is_unset_optional_field(message: Any, field: Any) -> bool:
    synthetic_optional = (
        field.containing_oneof is not None
        and field.containing_oneof.name.startswith("_")
    )
    return (
        field.has_presence
        and field.message_type is None
        and (field.containing_oneof is None or synthetic_optional)
        and not message.HasField(field.name)
    )


_BROKER_EVENT_MAPPERS = {
    "session_started": _session_started_from_proto,
    "inactive": _conversation_inactive_from_proto,
    "session_ended": _session_ended_from_proto,
    "user": _user_uttered_from_proto,
    "bot": _bot_uttered_from_proto,
    "user_barge_in": _user_barge_in_from_proto,
    "user_silence_timeout": _user_silence_timeout_from_proto,
    "user_input_suppressed": _user_input_suppressed_from_proto,
    "memory_set": _memory_set_from_proto,
    "memory_cleared": _memory_cleared_from_proto,
    "skill_activated": _skill_activated_from_proto,
    "skill_completed": _skill_completed_from_proto,
    "skill_cancelled": _skill_cancelled_from_proto,
    "skill_interrupted": _skill_interrupted_from_proto,
    "skill_resumed": _skill_resumed_from_proto,
    "ordered_block_entered": _ordered_block_entered_from_proto,
    "ordered_block_completed": _ordered_block_completed_from_proto,
    "ordered_block_cancelled": _ordered_block_cancelled_from_proto,
    "ordered_block_interrupted": _ordered_block_interrupted_from_proto,
    "ordered_block_resumed": _ordered_block_resumed_from_proto,
    "tool_executed": _tool_executed_from_proto,
    "stack": _dialogue_stack_updated_from_proto,
    "action": _action_executed_from_proto,
    "unsupported_request_classified": _unsupported_request_classified_from_proto,
    "internal_error_handled": _internal_error_handled_from_proto,
}
