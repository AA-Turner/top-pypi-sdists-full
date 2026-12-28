"""Commands accepted by the durable Session Runtime.

- `SessionCommandHandler.submit()` durably accepts Turn and notification
  commands without executing resulting Actions inline.
- `SessionCommandAccepted` confirms command persistence. Turn completion is a
  separate Runtime outcome.
"""

from typing import Annotated, Literal, Protocol, Self, TypeGuard, runtime_checkable
from uuid import UUID

from pydantic import ConfigDict, Field, JsonValue, model_validator

from ...agent_messages import AgentCommandInput, AgentResultInput, EncryptedAgentInput
from ...app_server.session.models.content import ContentBlock as SessionContentBlock
from ...core import protocol as core_protocol
from ...session_values import EXPERIMENTAL, CancelledCause, OutputType
from ..genai import GenAISpanParent, GenAITraceParent
from ..model import RuntimeModel


class TurnLineage(RuntimeModel):
    """Where a Turn sits among its Session Tree's Turns, for telemetry only.

    ``root_turn_id`` is the Turn at the top: the Turn itself, unless its parent's Turn started it
    with a task or a message. ``parent_turn_id`` is that parent's Turn, None at the top. A Turn that
    a child's result or end, a process end, or the app's own input starts is at the top.

    This model is experimental: a minor release can change it without a compatibility path.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    root_turn_id: Annotated[str, Field(min_length=1)]
    parent_turn_id: str | None = Field(default=None, exclude_if=lambda turn_id: turn_id is None)


class ContextMessage(RuntimeModel):
    """Private model context carried only with a Start, Steer, or Send Message command."""

    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)]


class StartTurnCommand(RuntimeModel):
    type: Literal["start_turn"] = "start_turn"
    turn_id: Annotated[str, Field(min_length=1)]
    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)]
    message_entry_id: str | None = None
    # What the message's history entry shows, when a client renders the message otherwise
    # than the model reads it, and the entry's annotations. Omitted when unset.
    message_entry_content: list[SessionContentBlock] | None = Field(
        default=None, exclude_if=lambda content: content is None
    )
    message_entry_annotations: dict[str, JsonValue] = Field(
        default_factory=dict, exclude_if=lambda annotations: not annotations
    )
    context_messages: list[ContextMessage] = Field(default_factory=list)
    # Context the host adds, such as a sandbox notice. The model reads it before
    # `context_messages`, and a `pre_agent_turn` Hook reads it there too, first in its
    # read-only `context_messages`; it is never a Turn's input, so no Hook replaces it.
    # Omitted when empty, so a command without it keeps its shape.
    host_context_messages: list[ContextMessage] = Field(
        default_factory=list, exclude_if=lambda messages: not messages
    )
    idempotency_key: str | None = None
    # Omitted when unset: a buffered command is Session state, which must stay
    # readable by Runtimes that predate GenAI tracing.
    genai_trace_parent: GenAITraceParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    # The schema this Turn's answer must match. Core puts it on every agent model call of this
    # Turn only. Omitted when unset, as above.
    output_type: OutputType | None = Field(
        default=None, exclude_if=lambda output_type: output_type is None
    )

    @property
    def model_context_messages(self) -> list[ContextMessage]:
        """The context the model reads, in its order: the host's, then the command's."""
        return [*self.host_context_messages, *self.context_messages]


class SteerTurnCommand(RuntimeModel):
    """Steer the Turn `turn_id` names.

    Without `content`, the command carries context only, and never starts or extends a Turn.
    While that Turn runs, its model reads the context at its next call, or the next Turn's
    first call reads it when the Turn ends first. Otherwise the Runtime holds it for the next
    Turn's start; it is not a stale steer.
    """

    type: Literal["steer_turn"] = "steer_turn"
    turn_id: Annotated[str, Field(min_length=1)]
    # Omitted when unset, so a steer with a message keeps its buffered shape.
    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)] | None = Field(
        default=None, exclude_if=lambda content: content is None
    )
    message_entry_id: str | None = None
    # As on StartTurnCommand.
    message_entry_content: list[SessionContentBlock] | None = Field(
        default=None, exclude_if=lambda content: content is None
    )
    message_entry_annotations: dict[str, JsonValue] = Field(
        default_factory=dict, exclude_if=lambda annotations: not annotations
    )
    context_messages: list[ContextMessage] = Field(default_factory=list)
    # Host context, as on StartTurnCommand.
    host_context_messages: list[ContextMessage] = Field(
        default_factory=list, exclude_if=lambda messages: not messages
    )
    idempotency_key: str | None = None
    # Core rejects a steer whose output type differs from the active Turn's. Omitted when unset.
    output_type: OutputType | None = Field(
        default=None, exclude_if=lambda output_type: output_type is None
    )

    @model_validator(mode="after")
    def validate_input(self) -> Self:
        if self.content is None and not self.context_messages:
            raise ValueError("A steer without content requires a context message")
        return self

    @property
    def context_only(self) -> bool:
        return self.content is None

    @property
    def model_context_messages(self) -> list[ContextMessage]:
        """The context the model reads, in its order: the host's, then the command's."""
        return [*self.host_context_messages, *self.context_messages]


class SendMessageCommand(RuntimeModel):
    """Start a Turn when none is active, else steer the active Turn.

    Runtime resolves the variant while it holds the input lock, so the choice
    cannot race with the end of a Turn. `new_turn_id` is used only when a Turn
    starts.

    Without `content`, the command carries context only. It starts a Turn with
    `new_turn_id` when none is active, and steers (extends) the active Turn otherwise. A
    stopping Session takes it as model context only: it then starts no Turn and extends none.
    """

    type: Literal["send_message"] = "send_message"
    new_turn_id: Annotated[str, Field(min_length=1)]
    # Omitted when unset, so a command with a message keeps its buffered shape.
    content: Annotated[list[core_protocol.ContentBlock], Field(min_length=1)] | None = Field(
        default=None, exclude_if=lambda content: content is None
    )
    message_entry_id: str | None = None
    context_messages: list[ContextMessage] = Field(default_factory=list)
    # Host context, as on StartTurnCommand.
    host_context_messages: list[ContextMessage] = Field(
        default_factory=list, exclude_if=lambda messages: not messages
    )
    idempotency_key: str | None = None
    # Carried to the Start only; a steer joins the active Turn's trace. Omitted
    # when unset, as on StartTurnCommand.
    genai_trace_parent: GenAITraceParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    # Carried to the Start or the Steer. A steer keeps the active Turn's output type, so Core
    # rejects another one. Omitted when unset, as on StartTurnCommand.
    output_type: OutputType | None = Field(
        default=None, exclude_if=lambda output_type: output_type is None
    )

    @model_validator(mode="after")
    def validate_input(self) -> Self:
        if self.content is None and not self.context_messages:
            raise ValueError("A message without content requires a context message")
        return self

    @property
    def context_only(self) -> bool:
        return self.content is None

    @property
    def model_context_messages(self) -> list[ContextMessage]:
        """The context the model reads, in its order: the host's, then the command's."""
        return [*self.host_context_messages, *self.context_messages]


class InstructionsCommand(RuntimeModel):
    """Set or remove the instructions held under one key.

    It starts no Turn and extends none: Core takes it in every phase in which it takes context,
    and the running Turn's model reads the change at its next call. No public history shows it.

    A buffered command and Core's checkpoint keep it as Session state. State an earlier build
    saved loads in this one, but a build that predates instructions refuses state that holds
    them, so an unversioned worker rolled back to such a build cannot continue a Session that
    used instructions.
    """

    type: Literal["instructions"] = "instructions"
    change: Annotated[
        core_protocol.InstructionsUpsertEvent | core_protocol.InstructionsDeleteEvent,
        Field(discriminator="type"),
    ]
    idempotency_key: str | None = None


class InterruptTurnCommand(RuntimeModel):
    type: Literal["interrupt_turn"] = "interrupt_turn"
    turn_id: Annotated[str, Field(min_length=1)]
    reason: str | None = None
    # Set when the Session's end, not a Turn interrupt, interrupts the Turn: a cancel or a Session
    # limit. Its result carries it.
    cause: CancelledCause | None = Field(default=None, exclude_if=lambda cause: cause is None)
    idempotency_key: str | None = None
    parent_session_id: UUID | None = None

    @model_validator(mode="after")
    def validate_parent_identity(self) -> Self:
        if self.parent_session_id is not None:
            if self.idempotency_key is None:
                raise ValueError("A parent interruption requires a command identity")
            UUID(self.idempotency_key)
        return self


class NotificationCommand(RuntimeModel):
    type: Literal["notification"] = "notification"
    notification: core_protocol.HarnessNotification


class AgentMessageCommand(RuntimeModel):
    """Trusted, resolved input; the recipient Runtime chooses start versus steering."""

    type: Literal["agent_message"] = "agent_message"
    message: AgentCommandInput
    new_turn_id: Annotated[str, Field(min_length=1)]
    # Set exactly for a task: it names the recipient's agent path for the recipient's model.
    task_context: core_protocol.AgentTaskContext | None = Field(
        default=None, exclude_if=lambda context: context is None
    )
    parent_interruption_id: UUID | None = None
    # Carried to the Start only, as on SendMessageCommand.
    genai_trace_parent: GenAISpanParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    # The lineage of the Turn a parent's task or message starts: its sending Turn's. Carried to
    # the Start only; None when a hop predates it, and then the started Turn's lineage is unknown.
    turn_lineage: TurnLineage | None = Field(
        default=None,
        exclude_if=lambda lineage: lineage is None,
        json_schema_extra=EXPERIMENTAL,
    )

    @model_validator(mode="after")
    def validate_result_provenance(self) -> Self:
        # An encrypted input names its kind in plain text; the recipient's worker checks the
        # rest once it opens the input.
        sealed = self.message if isinstance(self.message, EncryptedAgentInput) else None
        is_task = self.message.kind == "task" or (
            sealed is not None and sealed.input_kind == "task"
        )
        if is_task != (self.task_context is not None):
            raise ValueError("A task input requires a task context, and only a task has one")
        if self.parent_interruption_id is not None and not (
            (
                isinstance(self.message, AgentResultInput)
                and self.message.termination.outcome == "cancelled"
            )
            or (sealed is not None and sealed.input_kind == "result")
        ):
            raise ValueError("Parent interruption provenance requires a cancelled result")
        return self


type SessionCommand = Annotated[
    StartTurnCommand
    | SteerTurnCommand
    | SendMessageCommand
    | InstructionsCommand
    | InterruptTurnCommand
    | NotificationCommand
    | AgentMessageCommand,
    Field(discriminator="type"),
]


class SessionCommandAccepted(RuntimeModel):
    type: Literal["accepted"] = "accepted"
    turn_id: str | None
    replayed: bool = False
    # Set only for a `SendMessageCommand` that joined the active Turn. Written only
    # when set, so receipts of other commands keep their checkpoint shape.
    steered: bool = Field(default=False, exclude_if=lambda steered: not steered)
    # The history entry of the message a send, start or steer committed, so a replay names the
    # first call's entry. Written only when set, as `steered`.
    message_entry_id: str | None = Field(
        default=None, exclude_if=lambda message_entry_id: message_entry_id is None
    )
    # Read and dropped, never written: instructions receipts that Harness 0.1.25
    # checkpointed carry it.
    # TODO(remove once the release after the one carrying ADR 0049 for instructions
    # is in production).
    change_digest: str | None = Field(default=None, exclude=True)


class AgentMessageAccepted(RuntimeModel):
    type: Literal["agent_message_accepted"] = "agent_message_accepted"
    disposition: Literal["started", "steered", "pending"]
    turn_id: str | None
    replayed: bool = False

    @model_validator(mode="after")
    def validate_disposition(self) -> Self:
        if (self.disposition == "pending") != (self.turn_id is None):
            raise ValueError("Only pending agent input has no Turn identity")
        return self


TURN_NOT_ACTIVE_CODE = "turn_not_active"
"""Rejection code of a steer or interrupt submitted with ``submit_active_turn_command`` for a
Turn that is not active."""

SESSION_STOPPING_CODE = "session_stopping"
"""Rejection code of a client message that a stopping Session did not commit: see
``SessionRuntime.close_message_intake``."""

OUTPUT_TYPE_MISMATCH_CODE = "output_type_mismatch"
"""Rejection code, from Core, of a message that would steer the active Turn with another output
type."""


class SessionCommandRejected(RuntimeModel):
    type: Literal["rejected"] = "rejected"
    turn_id: str | None
    rejection: core_protocol.CommandRejection
    # The Turn that was running when a start was refused, for the caller that is answered now.
    # Never kept: a receipt drops it and checkpoints exclude it, so a refusal answered again
    # later does not name a Turn that has ended since.
    active_turn_id: str | None = Field(default=None, exclude=True)


def is_turn_running_rejection(
    rejection: core_protocol.CommandRejection,
) -> TypeGuard[core_protocol.InvalidStateRejection]:
    """Whether Core refused a command because a Turn of the Session is running."""
    return (
        isinstance(rejection, core_protocol.InvalidStateRejection) and rejection.state == "running"
    )


def is_busy_rejection(
    rejection: core_protocol.CommandRejection,
) -> TypeGuard[core_protocol.InvalidStateRejection]:
    """Whether Core refused a command because a Turn or a compaction is running."""
    return isinstance(rejection, core_protocol.InvalidStateRejection) and rejection.state in (
        "running",
        "compacting",
    )


type SessionCommandResult = Annotated[
    SessionCommandAccepted | AgentMessageAccepted | SessionCommandRejected,
    Field(discriminator="type"),
]


@runtime_checkable
class SessionCommandHandler(Protocol):
    """Durably accept commands without waiting for the resulting Turn to finish."""

    async def submit(self, command: SessionCommand) -> SessionCommandResult: ...


__all__ = [
    "AgentMessageAccepted",
    "AgentMessageCommand",
    "ContextMessage",
    "InstructionsCommand",
    "InterruptTurnCommand",
    "NotificationCommand",
    "SendMessageCommand",
    "SessionCommand",
    "SessionCommandAccepted",
    "SessionCommandHandler",
    "SessionCommandRejected",
    "SessionCommandResult",
    "StartTurnCommand",
    "SteerTurnCommand",
    "is_busy_rejection",
    "is_turn_running_rejection",
]
