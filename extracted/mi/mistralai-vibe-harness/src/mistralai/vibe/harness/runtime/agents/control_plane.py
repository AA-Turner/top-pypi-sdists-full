"""Typed Session procedures, independent of HTTP, Workflows, and product services."""

from typing import Annotated, Literal, Protocol
from uuid import UUID

from pydantic import ConfigDict, Field, field_validator

from ...session_values import EXPERIMENTAL, EncryptedValue, Termination, UnknownTermination
from ..genai import GenAISpanParent
from ..model import RuntimeModel
from ..session.commands import SessionCommand, SessionCommandResult, TurnLineage
from .models import StartSessionRequest, StartSessionResult


class SendCommandRequest(RuntimeModel):
    type: Literal["session_command"] = "session_command"
    sender_session_id: UUID
    recipient_session_id: UUID
    command_id: UUID
    command: SessionCommand


class AgentMessageRouting(RuntimeModel):
    """The fields that the control plane routes an agent message request on.

    A request starts with these fields, plain or encrypted.
    """

    type: str
    sender_session_id: UUID
    recipient_agent_path: str = Field(min_length=1)
    command_id: UUID


class SendAgentMessageRequest(AgentMessageRouting):
    type: Literal["agent_message"] = "agent_message"  # pyright: ignore[reportIncompatibleVariableOverride]
    message: str = Field(min_length=1)
    genai_trace_parent: GenAISpanParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    # The lineage of the Turn this starts in the recipient, for telemetry.
    turn_lineage: TurnLineage | None = Field(
        default=None,
        exclude_if=lambda lineage: lineage is None,
        json_schema_extra=EXPERIMENTAL,
    )


class AgentTaskRouting(RuntimeModel):
    """The fields that the control plane routes an agent task request on.

    A request starts with these fields, plain or encrypted.
    """

    type: str
    sender_session_id: UUID
    recipient_session_id: UUID
    command_id: UUID
    turn_id: UUID


class SendAgentTaskRequest(AgentTaskRouting):
    """Initial task from a prepared spawn, with bounded conversation provenance."""

    type: Literal["agent_task"] = "agent_task"  # pyright: ignore[reportIncompatibleVariableOverride]
    message: str = Field(min_length=1)
    conversation: Literal["fresh", "inherited"] = "fresh"
    genai_trace_parent: GenAISpanParent | None = Field(
        default=None, exclude_if=lambda parent: parent is None
    )
    # The lineage of the Turn this starts in the recipient, for telemetry.
    turn_lineage: TurnLineage | None = Field(
        default=None,
        exclude_if=lambda lineage: lineage is None,
        json_schema_extra=EXPERIMENTAL,
    )


class AgentResultRouting(RuntimeModel):
    """The fields that the control plane routes an agent result request on.

    A request starts with these fields, plain or encrypted.
    """

    type: str
    sender_session_id: UUID
    recipient_session_id: UUID
    command_id: UUID
    source_turn_id: str = Field(min_length=1)


class SendAgentResultRequest(AgentResultRouting):
    type: Literal["agent_result"] = "agent_result"  # pyright: ignore[reportIncompatibleVariableOverride]
    termination: Termination
    parent_interruption_id: UUID | None = None

    @field_validator("termination")
    @classmethod
    def refuse_unknown_outcome(cls, termination: Termination) -> Termination:
        # A Runtime reads an outcome it does not know, but cannot report it to the parent model.
        if isinstance(termination, UnknownTermination):
            raise ValueError(
                f"A child result needs an outcome this Runtime knows, not "
                f"{termination.original_outcome!r}"
            )
        return termination


class EncryptedAgentRequest(RuntimeModel):
    """The sealed part of an agent request of an encrypted Session.

    The sender's worker sends an encrypted request instead of the plain request whose ``type`` is
    the same without ``_encrypted``. ``encrypted`` holds that whole plain request as JSON, its trace
    parent included, but not its Turn lineage. Only the fields that the control plane routes and
    admits the request on stay in plain text, and they repeat the sealed ones. The Turn lineage, ids
    only, stays in plain text too.

    This model is experimental: a minor release can change it without a compatibility path.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    encrypted: EncryptedValue


class SendAgentMessageEncryptedRequest(EncryptedAgentRequest, AgentMessageRouting):
    """A ``SendAgentMessageRequest`` of an encrypted Session, with the message sealed."""

    type: Literal["agent_message_encrypted"] = "agent_message_encrypted"  # pyright: ignore[reportIncompatibleVariableOverride]
    # In clear, not sealed: Turn ids are not content, and a recipient worker before the lineage
    # would refuse it in the sealed request.
    turn_lineage: TurnLineage | None = Field(
        default=None, exclude_if=lambda lineage: lineage is None
    )


class SendAgentTaskEncryptedRequest(EncryptedAgentRequest, AgentTaskRouting):
    """A ``SendAgentTaskRequest`` of an encrypted Session, with the task message sealed."""

    type: Literal["agent_task_encrypted"] = "agent_task_encrypted"  # pyright: ignore[reportIncompatibleVariableOverride]
    conversation: Literal["fresh", "inherited"] = "fresh"
    # In clear, as on `SendAgentMessageEncryptedRequest`.
    turn_lineage: TurnLineage | None = Field(
        default=None, exclude_if=lambda lineage: lineage is None
    )


class SendAgentResultEncryptedRequest(EncryptedAgentRequest, AgentResultRouting):
    """A ``SendAgentResultRequest`` of an encrypted Session, with the termination sealed."""

    type: Literal["agent_result_encrypted"] = "agent_result_encrypted"  # pyright: ignore[reportIncompatibleVariableOverride]
    parent_interruption_id: UUID | None = None


type SendSessionCommandRequest = Annotated[
    SendCommandRequest
    | SendAgentMessageRequest
    | SendAgentTaskRequest
    | SendAgentResultRequest
    | SendAgentMessageEncryptedRequest
    | SendAgentTaskEncryptedRequest
    | SendAgentResultEncryptedRequest,
    Field(discriminator="type"),
]


class CountActiveRequest(RuntimeModel):
    source_session_id: UUID
    root_session_id: UUID
    # The agent the refusal speaks to; the returned paths are chosen for it.
    caller_agent_path: str


class CountActiveResult(RuntimeModel):
    count: int = Field(ge=0)
    # Agent Paths of the counted child Turns, when the control plane knows them.
    agent_paths: list[str] = Field(default_factory=list)


class SessionControlPlane(Protocol):
    async def start_session(self, request: StartSessionRequest) -> StartSessionResult: ...
    async def send_command(self, request: SendSessionCommandRequest) -> SessionCommandResult: ...
    async def count_active(self, request: CountActiveRequest) -> CountActiveResult: ...


class SessionLoss(RuntimeModel):
    """Authoritative Host evidence; transport failures never construct this value."""

    session_id: UUID
    reason: Literal["closed", "execution_not_found", "execution_not_running"]


# Codes of a ``SessionControlPlaneError`` raised by a local manager.
SESSION_NOT_FOUND = "session_not_found"
SESSION_IN_USE = "session_in_use"
SESSION_UNREADABLE = "session_unreadable"
# Refines ``SESSION_UNREADABLE``: a newer build saved the Session in a version this build does not
# read. Nothing is wrong with it, and a build that reads that version opens it.
STORE_REQUIRES_NEWER_READER = "store_requires_newer_reader"
CHILD_SESSION_REQUIRES_PARENT = "child_session_requires_parent"
SESSION_CONFIG_MISMATCH = "session_config_mismatch"
SESSION_RELOAD_FAILED = "session_reload_failed"
SESSION_LOCK_UNSUPPORTED = "session_lock_unsupported"


class SessionControlPlaneError(RuntimeError):
    """Expected procedure rejection, distinct from ambiguous transport failure.

    A retryable error is read as an unknown outcome unless ``settled`` is set:
    the Host answered that it refused the procedure and changed nothing, so the
    caller may try again later but has nothing to reconcile.
    """

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        settled: bool = False,
        session_loss: SessionLoss | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.settled = settled
        self.session_loss = session_loss

    @property
    def outcome_unknown(self) -> bool:
        return self.retryable and not self.settled and self.session_loss is None
