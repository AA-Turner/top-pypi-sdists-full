"""Serializable state used to produce canonical cursorless Session events."""

from typing import Annotated, Literal

from pydantic import Field, JsonValue, model_validator

from ....agent_messages import AgentInput
from ....app_server.session import SessionEvent, SessionTokenUsage, ToolKind

# From the eager re-export: the package's own is lazy and types as Any, which a field cannot
# validate with.
from ....app_server.session.models.content import ContentBlock as SessionContentBlock
from ....core import protocol as core_protocol
from ...model import RuntimeModel
from ..commands import ContextMessage


class SessionEventBatch(RuntimeModel):
    """Stable cursorless events accepted atomically by an event publisher."""

    batch_id: str
    emitted_at: int
    events: Annotated[list[SessionEvent], Field(min_length=1)]
    # The id of the command each user message in `events` came with, by entry id, for a
    # transport that ties the message to its command. Omitted when empty.
    message_commands: dict[str, str] = Field(
        default_factory=dict, exclude_if=lambda commands: not commands
    )


class OpenAssistantEntry(RuntimeModel):
    type: Literal["assistant"] = "assistant"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    turn_id: str
    created_at: int


class CompletionReasoningEntry(RuntimeModel):
    type: Literal["reasoning"] = "reasoning"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    # When this attempt opened the entry; at commit, the date a failed attempt showed it with wins.
    created_at: int
    summary: list[str] = Field(default_factory=list)
    text: str = ""


class CompletionMessageEntry(RuntimeModel):
    type: Literal["message"] = "message"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    # When this attempt opened the entry; at commit, the date a failed attempt showed it with wins.
    created_at: int
    text: str = ""


class CompletionToolCallEntry(RuntimeModel):
    """A tool call shown without its arguments, before the model has written them."""

    type: Literal["tool_call"] = "tool_call"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    # When this attempt opened the entry; at commit, the date a failed attempt showed it with wins.
    created_at: int
    call_id: str
    # The name and kind history gives the call, as on its completed entry.
    name: str
    tool_kind: ToolKind


class PublicToolName(RuntimeModel):
    """The name and kind history gives a call of a tool, which the model names otherwise."""

    name: str
    kind: ToolKind


type CompletionHistoryEntry = Annotated[
    CompletionReasoningEntry | CompletionMessageEntry | CompletionToolCallEntry,
    Field(discriminator="type"),
]


class CompletionEventState(RuntimeModel):
    """Private state for lazily allocated completion history entries."""

    action_id: str
    turn_id: str
    base_index: Annotated[int, Field(ge=0)]
    created_at: int
    entries: list[CompletionHistoryEntry] = Field(default_factory=list)
    # The model-facing names of the tools Core runs itself: their calls get no live entry,
    # as their work stays private. Omitted when empty.
    core_tool_names: list[str] = Field(
        default_factory=list,
        exclude_if=lambda names: not names,
    )
    # By model-facing name, the public name and kind of each tool the call offers whose
    # history name differs, so a call's live entry is named as its completed one. The live
    # entries are built where the Session state is not. Omitted when empty.
    public_tool_names: dict[str, PublicToolName] = Field(
        default_factory=dict,
        exclude_if=lambda names: not names,
    )
    # Entries a failed attempt showed live before the call was retried from the start
    # (see `restart_completion_events`). The terminal events close any the final entries
    # do not reuse. Omitted when empty.
    abandoned_entries: list[CompletionHistoryEntry] = Field(
        default_factory=list,
        exclude_if=lambda entries: not entries,
    )

    @model_validator(mode="before")
    @classmethod
    def fill_entry_created_at(cls, data: object) -> object:
        """Date the entries of a state saved before each entry kept its own `created_at`.

        Those entries were all dated at the model call's start.
        """

        if not isinstance(data, dict) or "created_at" not in data:
            return data
        filled = dict(data)
        for name in ("entries", "abandoned_entries"):
            entries = filled.get(name)
            if isinstance(entries, list):
                filled[name] = [
                    {"created_at": data["created_at"], **entry}
                    if isinstance(entry, dict)
                    else entry
                    for entry in entries
                ]
        return filled


class InTurnOpenCompactionEntry(RuntimeModel):
    type: Literal["compaction"] = "compaction"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    turn_id: str
    created_at: int


class BetweenTurnsOpenCompactionEntry(RuntimeModel):
    type: Literal["compaction"] = "compaction"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    turn_id: None
    created_at: int


type OpenCompactionEntry = InTurnOpenCompactionEntry | BetweenTurnsOpenCompactionEntry


class OpenToolResultEntry(RuntimeModel):
    type: Literal["tool_result"] = "tool_result"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    turn_id: str
    created_at: int
    tool_name: str
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    # None only for an entry opened before the field existed.
    call_id: str | None = None


class OpenToolCallEntry(RuntimeModel):
    """A tool call entry a completion opened live, completed when its call is dispatched."""

    type: Literal["tool_call"] = "tool_call"
    entry_id: str
    entry_index: Annotated[int, Field(ge=0)]
    turn_id: str
    created_at: int
    call_id: str
    name: str
    tool_kind: ToolKind


type OpenHistoryEntry = (
    OpenAssistantEntry
    | InTurnOpenCompactionEntry
    | BetweenTurnsOpenCompactionEntry
    | OpenToolResultEntry
    | OpenToolCallEntry
)


class HeldInputEntry(RuntimeModel):
    """A user message entry the Turn's pre_agent_turn Hook holds, published open: what its
    completion needs beyond the message's text, which Core's `turn_input_settled` carries."""

    id: str
    index: int
    turn_id: str
    created_at: int
    # A steer the Turn took while the Hook decides, not the Turn's own message. Omitted when
    # false.
    steer: bool = Field(default=False, exclude_if=lambda steer: not steer)
    # What the entry shows when not the text Core settles, and its annotations. Omitted when
    # unset.
    content: list[SessionContentBlock] | None = Field(
        default=None, exclude_if=lambda content: content is None
    )
    annotations: dict[str, JsonValue] = Field(
        default_factory=dict, exclude_if=lambda annotations: not annotations
    )


class ProducerTurnState(RuntimeModel):
    turn_id: str
    started_at: int
    history_entry_ids: list[str] = Field(default_factory=list)
    # The user messages, the Turn's own and its steering, that its pre_agent_turn Hook holds,
    # as published open. They complete when Core says the Hook passed the input on, or as
    # discarded when the Turn ends first. Omitted when empty.
    held_input_entries: list[HeldInputEntry] = Field(
        default_factory=list, exclude_if=lambda entries: not entries
    )
    # The Turn's usage last published. Omitted until Core reports usage for this Turn.
    usage: SessionTokenUsage | None = Field(default=None, exclude_if=lambda usage: usage is None)


class PublicUserMessage(RuntimeModel):
    """Caller-visible identity and content for one accepted user command."""

    turn_id: str
    entry_id: str | None = None
    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)]
    # The id the caller gave the command, its idempotency key. Omitted when unset.
    command_id: str | None = Field(default=None, exclude_if=lambda command_id: command_id is None)
    # What the message's entry shows, when not `content`, and its annotations. Omitted when unset.
    entry_content: list[SessionContentBlock] | None = Field(
        default=None, exclude_if=lambda content: content is None
    )
    entry_annotations: dict[str, JsonValue] = Field(
        default_factory=dict, exclude_if=lambda annotations: not annotations
    )
    capability_context: dict[str, ContextMessage] = Field(
        default_factory=dict, exclude_if=lambda context: not context
    )
    """The capability source messages delivered with this input, keyed by source id."""
    context_messages: list[ContextMessage] = Field(
        default_factory=list, exclude_if=lambda context: not context
    )
    """The context messages sent with this input."""


class PublicAgentMessage(RuntimeModel):
    """Typed agent input retained until its Turn is published."""

    turn_id: str | None
    message: AgentInput
    capability_context: dict[str, ContextMessage] = Field(
        default_factory=dict, exclude_if=lambda context: not context
    )
    """The capability source messages delivered with this input, keyed by source id."""


class PublicContextInput(RuntimeModel):
    """Context sent alone that starts a Turn, retained until the Turn starts, whose history it
    begins."""

    turn_id: str
    # Not `context_messages`: `PublicUserMessage` has that field, so a required field of its
    # own tells this member apart from it in saved state (ADR 0050).
    context: Annotated[list[ContextMessage], Field(min_length=1)]
    capability_context: dict[str, ContextMessage] = Field(
        default_factory=dict, exclude_if=lambda context: not context
    )
    """The capability source messages delivered with this input, keyed by source id."""
    host_context_messages: list[ContextMessage] = Field(
        default_factory=list, exclude_if=lambda context: not context
    )
    """The context the host added, such as a sandbox notice: never why the Turn runs, so
    history shows it after the Turn starts, as it does a user message's."""


class PublicNotificationInput(RuntimeModel):
    """A notification, such as a background process's end, that starts a Turn, retained
    until the Turn starts, whose history it begins."""

    turn_id: str
    notification: core_protocol.HarnessNotification


type PublicInputMessage = (
    PublicUserMessage | PublicAgentMessage | PublicContextInput | PublicNotificationInput
)


class EventProducerState(RuntimeModel):
    session_created_at: int
    session_preview: str = ""
    # Sets the counted batch and history ids apart from those of an earlier Runtime of the
    # same Session, which counted from zero too. Omitted when unset.
    id_epoch: Annotated[str, Field(min_length=1)] | None = Field(
        default=None, exclude_if=lambda epoch: epoch is None
    )
    next_history_index: Annotated[int, Field(ge=0)] = 0
    next_batch_sequence: Annotated[int, Field(ge=0)] = 0
    pending_public_user_messages: dict[str, PublicInputMessage] = Field(default_factory=dict)
    pending_turn_history_entry_ids: dict[str, list[str]] = Field(
        default_factory=dict, exclude_if=lambda value: not value
    )
    open_entries: dict[str, OpenHistoryEntry] = Field(default_factory=dict)
    completion_events: dict[str, CompletionEventState] = Field(default_factory=dict)
    active_turn: ProducerTurnState | None = None
    # The command each user message came with, by entry id, from its entry's start until the
    # batch that completes it. Omitted when empty.
    message_commands: dict[str, str] = Field(
        default_factory=dict, exclude_if=lambda commands: not commands
    )
    # The usage and context size last published, so a change is published once. Each is
    # omitted until Core reports usage.
    usage: SessionTokenUsage | None = Field(default=None, exclude_if=lambda usage: usage is None)
    context_tokens: int | None = Field(default=None, exclude_if=lambda tokens: tokens is None)

    def counted_id_part(self, count: int) -> str:
        """The part of a counted batch or history id that `count` gives, after the id epoch."""
        return str(count) if self.id_epoch is None else f"{self.id_epoch}:{count}"


__all__ = [
    "BetweenTurnsOpenCompactionEntry",
    "CompletionEventState",
    "CompletionHistoryEntry",
    "CompletionMessageEntry",
    "CompletionReasoningEntry",
    "CompletionToolCallEntry",
    "EventProducerState",
    "InTurnOpenCompactionEntry",
    "OpenAssistantEntry",
    "OpenCompactionEntry",
    "OpenHistoryEntry",
    "OpenToolCallEntry",
    "OpenToolResultEntry",
    "ProducerTurnState",
    "PublicContextInput",
    "PublicNotificationInput",
    "PublicToolName",
    "PublicUserMessage",
    "SessionEventBatch",
]
