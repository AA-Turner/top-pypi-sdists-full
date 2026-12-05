"""Pydantic boundary models for the Session v1 endpoints of the vibe_agents sessions HTTP API.

The Session v1 counterpart of ``api_models``: these endpoints speak the Harness wire models. The
client imports this module on first use, so importing ``sessions_client`` (as Workflow code does)
does not load the Harness.
"""

from typing import Annotated, Final, Self
from uuid import UUID

from pydantic import (
    BeforeValidator,
    ConfigDict,
    Discriminator,
    Field,
    Tag,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from mistralai.vibe.harness.app_server.session import (
    CallbackResult,
    CallbacksTreeResponse,
    EncryptedCallbackResult,
    MessageSendInput,
    MessageSendResponse,
    OutputType,
    SessionModel,
    TreeCallback,
    UserMessageInput,
)
from mistralai.vibe.harness.app_server.session.models.common import (
    DEFAULT_INTERRUPT_REASON,
    EncryptedValue,
    HistoryEntryId,
    TurnId,
)
from mistralai.vibe.harness.app_server.session.models.configuration import InstructionsContent, InstructionsKey
from mistralai.vibe.harness.session_values import sealed_variant
from mistralai.vibe_agents.session_workflow.commands import CommandSource

_TREE_CALLBACK: TypeAdapter[TreeCallback] = TypeAdapter(TreeCallback)


# Used as sent, never stripped: the Session derives the command id from it, as the SDK's
# ``/commands`` fallback does.
type ProcedureIdempotencyKey = Annotated[str, Field(min_length=1, max_length=256, pattern=r"\S")]


# The bodies of the Session protocol routes, ``POST /sessions/{id}/<procedure>``: the Harness
# params without ``session_id``, which the path carries. The controller takes them as its request
# bodies, so client and server cannot drift. Each sets ``extra="forbid"`` as a server-side request.


class _SentMessageFields(SessionModel):
    """The fields every user-message procedure takes besides the Harness message fields: Harness
    ``idempotency_key``, plus ``source``."""

    model_config = ConfigDict(extra="forbid")

    idempotency_key: ProcedureIdempotencyKey = Field(
        description=(
            "A retry with the same key returns the original receipt, whatever its message, entry id "
            "or context messages: the key is not compared with the first send. Use a new UUID or a "
            "similar random value for each send."
        ),
    )
    # Required although Session v1 history does not store it yet: requiring it later would break
    # callers.
    source: CommandSource


class UserMessageRequest(_SentMessageFields, UserMessageInput):
    """The fields of a procedure that takes a user message: Harness ``message``,
    ``context_messages``, ``idempotency_key`` and ``message_entry_id``, plus ``source``."""

    # Restated: the Harness base's config, merged after the mixin's, would drop it.
    model_config = ConfigDict(extra="forbid")

    message_entry_id: HistoryEntryId | None = None


class MessageSendRequest(_SentMessageFields, MessageSendInput):
    """Body of ``message/send``. The command id is ``message_command_id(session_id, idempotency_key)``.

    Without ``message``, it carries ``context_messages`` only and the receipt names no entry: they
    start a Turn when none runs and steer the running one, and the receipt names that Turn.
    """

    model_config = ConfigDict(extra="forbid")

    # Used only when the message starts a Turn: a steer takes no format or the running Turn's.
    # Omitted when None, so a control plane that predates it, which forbids unknown fields, takes
    # a message without one.
    output_type: OutputType | EncryptedValue | None = Field(default=None, exclude_if=lambda value: value is None)


class TurnStartRequest(UserMessageRequest):
    """Body of ``turn/start``. The Turn id is ``sdk_command_id("turn", idempotency_key)``."""

    # Every agent model call of the Turn answers with JSON that follows it. Omitted when None, as
    # on ``MessageSendRequest``.
    output_type: OutputType | EncryptedValue | None = Field(default=None, exclude_if=lambda value: value is None)


class TurnSteerRequest(_SentMessageFields, MessageSendInput):
    """Body of ``turn/steer``. The command id is ``sdk_command_id("steer", idempotency_key)``.

    Without ``message``, it carries ``context_messages`` only and takes no ``message_entry_id``:
    they never start or extend a Turn. While ``expected_turn_id`` runs, its model reads them at
    its next call, or the next Turn's first call when it ends first; otherwise they wait for the
    next Turn instead of being refused as stale.
    """

    model_config = ConfigDict(extra="forbid")

    expected_turn_id: TurnId


# The Session control plane procedures by which a deployed agent's worker sends to the Session it
# runs, as a Hook does: ``POST {session control plane}/<procedure>``. Each body is the Session
# protocol route's plus ``session_id``, and each answer is that route's. The worker sends them with
# its own credential and its Workflow execution token, never to another Session.
OWN_SESSION_SEND_MESSAGE_PROCEDURE: Final = "send_message"
OWN_SESSION_STEER_TURN_PROCEDURE: Final = "steer_turn"
OWN_SESSION_UPSERT_INSTRUCTIONS_PROCEDURE: Final = "upsert_instructions"
OWN_SESSION_DELETE_INSTRUCTIONS_PROCEDURE: Final = "delete_instructions"


class OwnSessionMessageSendRequest(MessageSendRequest):
    """Body of the ``send_message`` Session control plane procedure: ``message/send`` to ``session_id``."""

    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    """The Session the calling Workflow runs, which takes the message."""


class OwnSessionTurnSteerRequest(TurnSteerRequest):
    """Body of the ``steer_turn`` Session control plane procedure: ``turn/steer`` to ``session_id``.

    A Hook sends its context with it, naming its own Turn: context only never starts or extends a
    Turn, so a post-agent Hook cannot start one. It takes context only: a message is refused."""

    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    """The Session the calling Workflow runs, which takes the steer."""

    @model_validator(mode="after")
    def _refuse_message(self) -> Self:
        if self.message is not None:
            raise ValueError("steer_turn takes context messages only, not a message")
        return self


class TurnInterruptRequest(SessionModel):
    """Body of ``turn/interrupt``. The command id is ``sdk_command_id("interrupt", expected_turn_id)``."""

    model_config = ConfigDict(extra="forbid")

    expected_turn_id: TurnId
    reason: str = DEFAULT_INTERRUPT_REASON
    source: CommandSource


class SessionCancelRequest(SessionModel):
    """Body of ``cancel``. The command id is ``sdk_command_id("cancel", idempotency_key)``."""

    model_config = ConfigDict(extra="forbid")

    idempotency_key: ProcedureIdempotencyKey
    reason: str = "cancel requested"
    source: CommandSource


class _InstructionsRequest(SessionModel):
    """The fields of both instructions procedures: Harness ``idempotency_key``, required here, and ``key``, plus
    ``source``."""

    model_config = ConfigDict(extra="forbid")

    idempotency_key: ProcedureIdempotencyKey = Field(
        description=(
            "A repeat of the key returns the first answer without applying a change again, whatever the change."
        ),
    )
    key: InstructionsKey
    source: CommandSource


class InstructionsUpsertRequest(_InstructionsRequest):
    """Body of ``instructions/upsert``: set the instructions held under ``key``.

    A coded 422 ``instructions_rejected`` means the Session refused the change and applied nothing.
    """

    content: InstructionsContent | EncryptedValue


class InstructionsDeleteRequest(_InstructionsRequest):
    """Body of ``instructions/delete``: remove the instructions held under ``key``."""


class OwnSessionInstructionsUpsertRequest(InstructionsUpsertRequest):
    """Body of the ``upsert_instructions`` Session control plane procedure: ``instructions/upsert`` on
    ``session_id``."""

    session_id: UUID
    """The Session the calling Workflow runs, which holds the instructions."""


class OwnSessionInstructionsDeleteRequest(InstructionsDeleteRequest):
    """Body of the ``delete_instructions`` Session control plane procedure: ``instructions/delete`` on
    ``session_id``."""

    session_id: UUID
    """The Session the calling Workflow runs, which holds the instructions."""


class CallbackResultRequest(SessionModel):
    """Body of ``callback/result``. The callback id is the command id."""

    model_config = ConfigDict(extra="forbid")

    # In an encrypted Session, an EncryptedCallbackResult (experimental).
    result: Annotated[
        Annotated[CallbackResult, Tag("plain")] | Annotated[EncryptedCallbackResult, Tag("encrypted")],
        Discriminator(sealed_variant),
    ]


def _drop_unreadable_callbacks(items: object) -> object:
    """Leave out each callback this SDK cannot read, such as one of a newer kind, which no
    handler here can answer, so that it does not fail the others."""

    if not isinstance(items, list):
        return items
    readable: list[TreeCallback] = []
    for item in items:
        try:
            readable.append(_TREE_CALLBACK.validate_python(item))
        except ValidationError:
            continue
    return readable


class _SessionCallbacksResponse(CallbacksTreeResponse):
    """Body of ``GET /sessions/{id}/callbacks`` and data of each ``/callbacks/stream`` frame:
    Harness ``CallbacksTreeResponse``, without the callbacks this SDK cannot read."""

    callbacks: Annotated[list[TreeCallback], BeforeValidator(_drop_unreadable_callbacks)]


__all__ = [
    "OWN_SESSION_DELETE_INSTRUCTIONS_PROCEDURE",
    "OWN_SESSION_SEND_MESSAGE_PROCEDURE",
    "OWN_SESSION_STEER_TURN_PROCEDURE",
    "OWN_SESSION_UPSERT_INSTRUCTIONS_PROCEDURE",
    "CallbackResultRequest",
    "InstructionsDeleteRequest",
    "InstructionsUpsertRequest",
    "MessageSendRequest",
    "MessageSendResponse",
    "OwnSessionInstructionsDeleteRequest",
    "OwnSessionInstructionsUpsertRequest",
    "OwnSessionMessageSendRequest",
    "OwnSessionTurnSteerRequest",
    "SessionCancelRequest",
    "TurnInterruptRequest",
    "TurnStartRequest",
    "TurnSteerRequest",
]
