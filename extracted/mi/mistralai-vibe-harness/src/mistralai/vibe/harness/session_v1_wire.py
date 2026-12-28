"""Worker-side Session v1 types for Workflow event publication."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from .agent_messages import AgentResultInput
from .app_server.session.models import (
    AgentContextMessage,
    AnsweredCallbackOutcome,
    AudioContentBlock,
    AuthCallback,
    AuthRequest,
    AuthResult,
    CallbackId,
    CallbackOutcome,
    CancelledCallbackOutcome,
    CancelledTermination,
    CheckpointKind,
    ClientToolCallback,
    CompletedTermination,
    ContentBlock,
    EmbeddedResourceContentBlock,
    EncryptedValue,
    FailedCallbackOutcome,
    FailedTermination,
    GenerationStatus,
    HistoryEntryId,
    ImageContentBlock,
    JsonPatchAddOperation,
    JsonPatchAppendOperation,
    JsonPatchCopyOperation,
    JsonPatchMoveOperation,
    JsonPatchOperation,
    JsonPatchRemoveOperation,
    JsonPatchReplaceOperation,
    JsonPatchTestOperation,
    MessageRole,
    NoticeKind,
    NoticeLevel,
    Outcome,
    PromptSuggestion,
    ProtocolError,
    ResourceLinkContentBlock,
    Session,
    SessionCallback,
    SessionId,
    SessionModel,
    SessionStatus,
    SessionUsageUpdatedEvent,
    Termination,
    TextContentBlock,
    ToolCallId,
    ToolKind,
    TurnId,
    TurnState,
    TurnStatus,
    UnixMs,
    UnknownValue,
    Uri,
)
from .app_server.session.models.history import HistoryEntryType
from .session_values import EXPERIMENTAL

SESSION_V1_EVENT_TASK_TYPE = "vibe_agents.session_event.v1"
SESSION_V1_TURN_EVENT_TASK_TYPE = "vibe_agents.session_event.v1.turn"
SESSION_V1_STATUS_EVENT_TASK_TYPE = "vibe_agents.session_event.v1.session.status"
SESSION_V1_CALLBACK_EVENT_TASK_TYPE = "vibe_agents.session_event.v1.callback"
SESSION_V1_PROMPT_SUGGESTION_TASK_TYPE = "vibe_agents.session_event.v1.prompt_suggestion"
SESSION_V1_ARTIFACT_TASK_TYPE = "vibe_agents.session_event.v1.artifact"
SESSION_V1_TOOL_CALL_ARGUMENTS_TASK_TYPE = "vibe_agents.session_event.v1.tool_call_arguments"
SESSION_V1_UNINDEXED_EVENT_TASK_TYPE = "vibe_agents.session_event.v1.unindexed"


class WorkflowHistoryEntryMetadata(BaseModel):
    """Fields that every entry the worker publishes has, encrypted or not.

    The projector assigns the index later.
    """

    id: HistoryEntryId
    turn_id: TurnId | None = None
    generation_status: GenerationStatus | UnknownValue
    created_at: UnixMs
    updated_at: UnixMs


class WorkflowHistoryEntryBase(WorkflowHistoryEntryMetadata):
    """Fields shared by worker entries that are not encrypted."""

    annotations: dict[str, JsonValue] = Field(default_factory=dict)


class WorkflowMessageHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["message"] = "message"
    role: MessageRole
    content: list[ContentBlock] = Field(default_factory=list)
    # Set on a user message no model call read, as `MessageHistoryEntry.outcome`.
    outcome: Outcome | None = Field(default=None, exclude_if=lambda value: value is None)


class WorkflowAgentContextMessageHistoryEntry(WorkflowHistoryEntryBase, AgentContextMessage):
    type: Literal["message"] = "message"
    role: Literal["context"] = "context"


class WorkflowAgentResultContextMessageHistoryEntry(WorkflowHistoryEntryBase, AgentResultInput):
    type: Literal["message"] = "message"
    role: Literal["context"] = "context"


class WorkflowCapabilityContextMessageHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["message"] = "message"
    role: Literal["context"] = "context"
    kind: Literal["capability_source"] = "capability_source"
    source_id: str = Field(min_length=1)
    content: list[ContentBlock] = Field(min_length=1)


class WorkflowInputContextMessageHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["message"] = "message"
    role: Literal["context"] = "context"
    kind: Literal["input"] = "input"
    content: list[ContentBlock] = Field(min_length=1)


type WorkflowAgentContextHistoryEntry = Annotated[
    WorkflowAgentContextMessageHistoryEntry
    | WorkflowAgentResultContextMessageHistoryEntry
    | WorkflowCapabilityContextMessageHistoryEntry
    | WorkflowInputContextMessageHistoryEntry,
    Field(discriminator="kind"),
]


type WorkflowMessageHistoryEntryVariant = Annotated[
    WorkflowMessageHistoryEntry | WorkflowAgentContextHistoryEntry,
    Field(discriminator="role"),
]


class WorkflowReasoningHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["reasoning"] = "reasoning"
    summary: list[str] = Field(default_factory=list)
    text: str = ""


class WorkflowToolCallHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["tool_call"] = "tool_call"
    tool_call_id: ToolCallId
    tool_kind: ToolKind | UnknownValue
    name: str
    arguments: JsonValue = None


class WorkflowToolResultHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["tool_result"] = "tool_result"
    tool_call_id: ToolCallId
    name: str | None = None
    result: JsonValue = None
    error: ProtocolError | None = None
    duration_ms: int | None = Field(default=None, ge=0)
    content: list[ContentBlock] | None = Field(default=None, exclude_if=lambda value: value is None)
    meta: dict[str, JsonValue] | None = Field(default=None, exclude_if=lambda value: value is None)


class WorkflowCheckpointHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["checkpoint"] = "checkpoint"
    checkpoint_kind: CheckpointKind | UnknownValue
    message: str | None = None
    details: JsonValue = None


class WorkflowNoticeHistoryEntry(WorkflowHistoryEntryBase):
    type: Literal["notice"] = "notice"
    level: NoticeLevel | UnknownValue
    notice_kind: NoticeKind | UnknownValue | None = None
    message: str
    details: JsonValue = None


class WorkflowEncryptedHistoryEntry(WorkflowHistoryEntryMetadata):
    """An ``EncryptedHistoryEntry`` as the worker publishes it, before the control plane assigns its
    index.

    This shape is experimental: a minor release can change it without a compatibility path.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    type: Literal["encrypted"] = "encrypted"
    entry_type: HistoryEntryType | UnknownValue
    role: MessageRole | Literal["context"] | UnknownValue | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    tool_call_id: ToolCallId | None = Field(default=None, exclude_if=lambda value: value is None)
    name: str | None = Field(default=None, exclude_if=lambda value: value is None)
    outcome: Outcome | None = Field(default=None, exclude_if=lambda value: value is None)
    encrypted: EncryptedValue


type WorkflowHistoryEntry = Annotated[
    WorkflowMessageHistoryEntryVariant
    | WorkflowReasoningHistoryEntry
    | WorkflowToolCallHistoryEntry
    | WorkflowToolResultHistoryEntry
    | WorkflowCheckpointHistoryEntry
    | WorkflowNoticeHistoryEntry
    | WorkflowEncryptedHistoryEntry,
    Field(discriminator="type"),
]


class WorkflowHistoryEntryAddedEvent(BaseModel):
    type: Literal["history_entry_added"] = "history_entry_added"
    entry: WorkflowHistoryEntry


class WorkflowHistoryEntryPatchedEvent(BaseModel):
    type: Literal["history_entry_patched"] = "history_entry_patched"
    entry_id: HistoryEntryId
    patches: list[JsonPatchOperation] = Field(default_factory=list)


class WorkflowHistoryEntryCompletedEvent(BaseModel):
    type: Literal["history_entry_completed"] = "history_entry_completed"
    entry: WorkflowHistoryEntry


type WorkflowSessionV1EventPayload = Annotated[
    WorkflowHistoryEntryAddedEvent
    | WorkflowHistoryEntryPatchedEvent
    | WorkflowHistoryEntryCompletedEvent,
    Field(discriminator="type"),
]


class WorkflowTurnStartedEvent(BaseModel):
    type: Literal["turn_started"] = "turn_started"
    turn: TurnState


class WorkflowTurnUpdatedEvent(BaseModel):
    type: Literal["turn_updated"] = "turn_updated"
    turn: TurnState


class WorkflowTurnTerminatedEvent(BaseModel):
    type: Literal["turn_terminated"] = "turn_terminated"
    turn: TurnState


type WorkflowSessionV1TurnEvent = Annotated[
    WorkflowTurnStartedEvent | WorkflowTurnUpdatedEvent | WorkflowTurnTerminatedEvent,
    Field(discriminator="type"),
]


class WorkflowCallbackOpenedEvent(BaseModel):
    type: Literal["callback_opened"] = "callback_opened"
    callback: SessionCallback


class WorkflowCallbackResolvedEvent(BaseModel):
    type: Literal["callback_resolved"] = "callback_resolved"
    callback_id: CallbackId
    outcome: CallbackOutcome | None = None
    turn_id: TurnId | None = None


type WorkflowSessionV1CallbackEvent = Annotated[
    WorkflowCallbackOpenedEvent | WorkflowCallbackResolvedEvent,
    Field(discriminator="type"),
]


class WorkflowPromptSuggestedEvent(BaseModel):
    type: Literal["prompt_suggested"] = "prompt_suggested"
    suggestion: PromptSuggestion


class WorkflowArtifactCreatedEvent(BaseModel):
    type: Literal["artifact_created"] = "artifact_created"
    artifact: dict[str, JsonValue]


class WorkflowSessionUpdatedEvent(BaseModel):
    type: Literal["session_updated"] = "session_updated"
    session: Session


class WorkflowSessionV1Envelope(BaseModel):
    """One Session v1 event before the projector assigns public fields."""

    event_id: str
    emitted_at: UnixMs
    session_id: str
    root_session_id: str | None = None
    payload: WorkflowSessionV1EventPayload


class WorkflowSessionV1TaskState(BaseModel):
    """Complete unindexed history state carried by one Workflow task.

    While an encrypted entry streams, ``encrypted_patches`` holds the sealed patch list of one
    ``history_entry_patched_encrypted`` event, and ``entry`` stays as the task started it. The
    worker sends each update as a whole state, not as a JSON patch: the codec seals a patch value in
    a different form from ``EncryptedValue``, and a patch into sealed text cannot be applied.
    Started and completed states leave this field out. This field is experimental: a minor release
    can change it without a compatibility path.
    """

    session_id: str
    root_session_id: str | None = None
    entry: WorkflowHistoryEntry
    encrypted_patches: EncryptedValue | None = Field(
        default=None, exclude_if=lambda value: value is None, json_schema_extra=EXPERIMENTAL
    )

    @model_validator(mode="after")
    def refuse_patches_of_a_plain_entry(self) -> Self:
        # Sealed patches apply only to an encrypted entry, which a client decrypts first.
        if self.encrypted_patches is not None and not isinstance(
            self.entry, WorkflowEncryptedHistoryEntry
        ):
            raise ValueError("encrypted_patches needs an encrypted entry")
        return self


class WorkflowSessionV1TurnTaskState(BaseModel):
    """One turn transition carried on the Session v1 turn task type."""

    session_id: str
    root_session_id: str | None = None
    turn_event: WorkflowSessionV1TurnEvent


class WorkflowSessionV1CallbackTaskState(BaseModel):
    """One callback transition carried on the Session v1 callback task type.

    Travels on its own task type rather than the history one, like turns and status.

    Unlike the status state, this carries no cross-check: a callback payload holds no session
    identity of its own, so there is nothing to compare `session_id` against.
    """

    session_id: str
    callback_event: WorkflowSessionV1CallbackEvent


class WorkflowSessionV1PromptSuggestionTaskState(BaseModel):
    """One prompt suggestion carried on the Session v1 prompt suggestion task type.

    Travels on its own task type rather than the history one: a suggestion is not a
    history entry and takes no history index.
    """

    session_id: str
    suggestion_event: WorkflowPromptSuggestedEvent


class WorkflowSessionV1ArtifactTaskState(BaseModel):
    """One created artifact carried on the Session v1 artifact task type.

    Travels on its own task type rather than the history one: an artifact is not a
    history entry and takes no history index.
    """

    session_id: str
    artifact_event: WorkflowArtifactCreatedEvent


class WorkflowSessionV1ToolCallArgumentsTaskState(BaseModel):
    """Arguments the model wrote for a tool call whose entry is generating, since the last update.

    Travels on its own task type, only as in-progress updates: the task never starts or
    completes, so a reader that does not know the type stores nothing. ``entry_id`` is the
    tool call entry's ID, which is also its history task's ID. ``json`` is the raw JSON text
    to append to the arguments shown so far. Live only: never stored.
    """

    model_config = ConfigDict(
        validate_by_alias=True, validate_by_name=True, serialize_by_alias=True
    )

    session_id: str
    root_session_id: str | None = None
    entry_id: HistoryEntryId
    json_fragment: str = Field(alias="json")


# The Session API events that take no history index and travel on the unindexed task type. Its
# next member makes it a discriminated union on `type`, as the turn and callback events are.
type WorkflowSessionV1UnindexedEvent = SessionUsageUpdatedEvent


class WorkflowSessionV1UnindexedEventTaskState(BaseModel):
    """One Session API event that takes no history index, carried on the unindexed task type.

    The event goes out as the Session API serves it. A reader reads its ``type`` first and
    ignores one it does not know. Every event on this task type holds no conversation content,
    so an encrypted Session publishes it unsealed: an event that holds content does not belong
    here. It carries no Session id: a reader knows the Session from the Workflow that published the
    task. Experimental, as its events.
    """

    event: WorkflowSessionV1UnindexedEvent


class WorkflowSessionV1StatusTaskState(BaseModel):
    """One session status transition carried on the Session v1 status task type."""

    session_id: str
    root_session_id: str | None = None
    session_event: WorkflowSessionUpdatedEvent

    @model_validator(mode="after")
    def validate_session_identity(self) -> Self:
        # The projector persists the envelope and snapshot together as one public event.
        if self.session_id != self.session_event.session.id:
            raise ValueError(
                "session task state envelope and snapshot must name the same session: "
                f"session_id={self.session_id!r} snapshot id={self.session_event.session.id!r}"
            )
        return self


__all__ = [
    "SESSION_V1_ARTIFACT_TASK_TYPE",
    "SESSION_V1_CALLBACK_EVENT_TASK_TYPE",
    "SESSION_V1_EVENT_TASK_TYPE",
    "SESSION_V1_PROMPT_SUGGESTION_TASK_TYPE",
    "SESSION_V1_STATUS_EVENT_TASK_TYPE",
    "SESSION_V1_TOOL_CALL_ARGUMENTS_TASK_TYPE",
    "SESSION_V1_TURN_EVENT_TASK_TYPE",
    "SESSION_V1_UNINDEXED_EVENT_TASK_TYPE",
    "AnsweredCallbackOutcome",
    "AudioContentBlock",
    "AuthCallback",
    "AuthRequest",
    "AuthResult",
    "CallbackOutcome",
    "CancelledCallbackOutcome",
    "CancelledTermination",
    "CheckpointKind",
    "ClientToolCallback",
    "CompletedTermination",
    "ContentBlock",
    "EmbeddedResourceContentBlock",
    "EncryptedValue",
    "FailedCallbackOutcome",
    "FailedTermination",
    "GenerationStatus",
    "HistoryEntryId",
    "ImageContentBlock",
    "JsonPatchAddOperation",
    "JsonPatchAppendOperation",
    "JsonPatchCopyOperation",
    "JsonPatchMoveOperation",
    "JsonPatchOperation",
    "JsonPatchRemoveOperation",
    "JsonPatchReplaceOperation",
    "JsonPatchTestOperation",
    "MessageRole",
    "NoticeKind",
    "NoticeLevel",
    "PromptSuggestion",
    "ProtocolError",
    "ResourceLinkContentBlock",
    "Session",
    "SessionId",
    "SessionModel",
    "SessionStatus",
    "SessionUsageUpdatedEvent",
    "Termination",
    "TextContentBlock",
    "ToolCallId",
    "ToolKind",
    "TurnId",
    "TurnState",
    "TurnStatus",
    "UnixMs",
    "UnknownValue",
    "Uri",
    "WorkflowArtifactCreatedEvent",
    "WorkflowHistoryEntry",
    "WorkflowHistoryEntryAddedEvent",
    "WorkflowEncryptedHistoryEntry",
    "WorkflowHistoryEntryBase",
    "WorkflowHistoryEntryCompletedEvent",
    "WorkflowHistoryEntryPatchedEvent",
    "WorkflowMessageHistoryEntry",
    "WorkflowNoticeHistoryEntry",
    "WorkflowAgentContextMessageHistoryEntry",
    "WorkflowAgentResultContextMessageHistoryEntry",
    "WorkflowCapabilityContextMessageHistoryEntry",
    "WorkflowInputContextMessageHistoryEntry",
    "WorkflowPromptSuggestedEvent",
    "WorkflowReasoningHistoryEntry",
    "WorkflowSessionUpdatedEvent",
    "WorkflowSessionV1Envelope",
    "WorkflowSessionV1EventPayload",
    "WorkflowSessionV1PromptSuggestionTaskState",
    "WorkflowSessionV1ArtifactTaskState",
    "WorkflowCallbackOpenedEvent",
    "WorkflowCallbackResolvedEvent",
    "WorkflowCheckpointHistoryEntry",
    "WorkflowSessionV1CallbackEvent",
    "WorkflowSessionV1CallbackTaskState",
    "WorkflowSessionV1StatusTaskState",
    "WorkflowSessionV1TaskState",
    "WorkflowSessionV1ToolCallArgumentsTaskState",
    "WorkflowSessionV1TurnEvent",
    "WorkflowSessionV1TurnTaskState",
    "WorkflowSessionV1UnindexedEvent",
    "WorkflowSessionV1UnindexedEventTaskState",
    "WorkflowToolCallHistoryEntry",
    "WorkflowToolResultHistoryEntry",
    "WorkflowTurnStartedEvent",
    "WorkflowTurnTerminatedEvent",
    "WorkflowTurnUpdatedEvent",
]
