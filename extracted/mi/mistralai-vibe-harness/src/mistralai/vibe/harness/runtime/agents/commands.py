"""Share agent relationship rules and build ordinary typed Runtime input.

Adapters own authenticated lookup within a tree and translate relationship
rejections. Saved command identities, lifecycle checks, and dispatch stay there.
Both hosts build a child's end, told to its parent, here, so the parent's Runtime
admits the same input from either.
"""

from typing import Literal
from uuid import UUID, uuid5

from ...agent_messages import (
    AgentMessageInput,
    AgentMessageRecipient,
    AgentMessageSource,
    AgentResultInput,
    AgentSessionEndedInput,
    EncryptedAgentInput,
)
from ...core import protocol as core_protocol
from ...session_values import ProtocolError
from ..genai import GenAISpanParent
from ..session.commands import (
    AgentMessageCommand,
    SessionCommand,
    SessionCommandRejected,
    StartTurnCommand,
)
from .control_plane import (
    AgentMessageRouting,
    AgentResultRouting,
    AgentTaskRouting,
    EncryptedAgentRequest,
    SendAgentMessageEncryptedRequest,
    SendAgentMessageRequest,
    SendAgentResultEncryptedRequest,
    SendAgentTaskEncryptedRequest,
    SendAgentTaskRequest,
    SendCommandRequest,
    SendSessionCommandRequest,
)

# The code of the failed result a parent gets for a child that ended without sending
# its own: the SDK gives it to the results a crashing child sends, and a host to the end
# it tells in the child's place.
SESSION_FAILED_ERROR_CODE = "session_failed"

type SessionEndStatus = Literal["completed", "failed", "cancelled"]
"""How a child Session ended, as a host tells its parent."""

_SESSION_END_SENTENCES: dict[SessionEndStatus, str] = {
    "completed": "The Session completed",
    "failed": "The Session failed unexpectedly",
    "cancelled": "The Session was cancelled",
}


def session_end_message(status: SessionEndStatus, reason: str | None = None) -> str:
    """Word a child Session's end for its parent's model.

    A Session's stored error is only the plain reason. This adds the sentence once, both
    in the end a host tells and in the results a crashing child sends for its Turns.
    """
    sentence = _SESSION_END_SENTENCES[status]
    return f"{sentence}: {reason}" if reason else sentence


def message_path_is_allowed(*, sender_path: str, target_path: str) -> bool:
    """Only immutable paths to another member of this tree are addressable."""
    parts = target_path.split("/")
    return (
        target_path != sender_path
        and len(parts) >= 2
        and parts[:2] == ["", "root"]
        and all(part and part not in {".", ".."} for part in parts[2:])
    )


def session_id_target_is_allowed(
    request: SendCommandRequest | AgentTaskRouting | AgentResultRouting,
    *,
    sender_parent_session_id: UUID | None,
    recipient_parent_session_id: UUID | None,
) -> bool:
    """Tasks and control address direct children; results address the direct parent."""
    if isinstance(request, AgentResultRouting):
        return sender_parent_session_id == request.recipient_session_id
    return recipient_parent_session_id == request.sender_session_id


def build_agent_command(
    request: SendSessionCommandRequest,
    *,
    source: AgentMessageSource,
    recipient: AgentMessageRecipient,
) -> SessionCommand:
    """Build the recipient's command from an authenticated agent request.

    An encrypted request gets the same Turn ids and task context as its plain form, from its plain
    fields. Its sealed value goes on unchanged in an ``EncryptedAgentInput``, which the recipient's
    worker opens. Its trace parent is sealed, so the command carries none; its Turn lineage is in
    clear, and the command carries it.
    """
    if isinstance(request, AgentTaskRouting):
        context: core_protocol.AgentTaskContext = (
            core_protocol.InheritedAgentTaskContext(
                recipient_agent_path=recipient.agent_path,
                source_agent_path=source.agent_path,
            )
            if request.conversation == "inherited"
            else core_protocol.CurrentAgentTaskContext(recipient_agent_path=recipient.agent_path)
        )
        return AgentMessageCommand(
            new_turn_id=str(request.turn_id),
            task_context=context,
            message=_agent_input(request, "task", source=source, recipient=recipient),
            genai_trace_parent=_trace_parent(request),
            turn_lineage=request.turn_lineage,
        )
    if isinstance(request, AgentResultRouting):
        result: AgentResultInput | EncryptedAgentInput
        if isinstance(request, EncryptedAgentRequest):
            result = _encrypted_input(request, "result", source=source, recipient=recipient)
        else:
            result = AgentResultInput(
                message_id=request.command_id,
                source=source,
                recipient=recipient,
                source_turn_id=request.source_turn_id,
                termination=request.termination,
            )
        return AgentMessageCommand(
            new_turn_id=str(uuid5(request.command_id, "turn")),
            parent_interruption_id=request.parent_interruption_id,
            message=result,
        )
    if isinstance(request, AgentMessageRouting):
        return AgentMessageCommand(
            new_turn_id=str(uuid5(request.command_id, "turn")),
            message=_agent_input(request, "message", source=source, recipient=recipient),
            genai_trace_parent=_trace_parent(request),
            turn_lineage=request.turn_lineage,
        )
    command = request.command
    if not isinstance(command, StartTurnCommand):
        return command
    return AgentMessageCommand(
        new_turn_id=command.turn_id,
        task_context=core_protocol.CurrentAgentTaskContext(
            recipient_agent_path=recipient.agent_path
        ),
        message=AgentMessageInput(
            message_id=request.command_id,
            kind="task",
            source=source,
            recipient=recipient,
            text="\n".join(block.text for block in command.content if block.type == "text"),
        ),
    )


def _agent_input(
    request: SendAgentTaskRequest
    | SendAgentMessageRequest
    | SendAgentTaskEncryptedRequest
    | SendAgentMessageEncryptedRequest,
    kind: Literal["task", "message"],
    *,
    source: AgentMessageSource,
    recipient: AgentMessageRecipient,
) -> AgentMessageInput | EncryptedAgentInput:
    if isinstance(request, EncryptedAgentRequest):
        return _encrypted_input(request, kind, source=source, recipient=recipient)
    return AgentMessageInput(
        message_id=request.command_id,
        kind=kind,
        source=source,
        recipient=recipient,
        text=request.message,
    )


def _encrypted_input(
    request: SendAgentTaskEncryptedRequest
    | SendAgentMessageEncryptedRequest
    | SendAgentResultEncryptedRequest,
    input_kind: Literal["task", "message", "result"],
    *,
    source: AgentMessageSource,
    recipient: AgentMessageRecipient,
) -> EncryptedAgentInput:
    return EncryptedAgentInput(
        message_id=request.command_id,
        source=source,
        recipient=recipient,
        input_kind=input_kind,
        encrypted=request.encrypted,
    )


def _trace_parent(
    request: SendAgentTaskRequest
    | SendAgentMessageRequest
    | SendAgentTaskEncryptedRequest
    | SendAgentMessageEncryptedRequest,
) -> GenAISpanParent | None:
    if isinstance(request, EncryptedAgentRequest):
        return None
    return request.genai_trace_parent


def build_session_ended_request(
    *,
    child: AgentMessageSource,
    parent: AgentMessageRecipient,
    status: SessionEndStatus,
    reason: str | None = None,
) -> SendCommandRequest:
    """Tell the parent's Runtime, in the child's place, that the child Session ended.

    Only a host sends this, from an end it recorded: a child's Runtime may not, so the
    relationship rules refuse it as a command to a parent. The input names no Turn: only
    the parent's Runtime knows which child Turn it still waits on. That Runtime fails it,
    as if the child had sent a failed result, and marks the child unavailable. The command
    id is fixed per child, so a repeat is the same command.

    A host gives only the end's status and a plain reason; the text the parent's model
    reads is written here, so it is the same on every host.
    """
    command_id = uuid5(child.session_id, "session-ended")
    return SendCommandRequest(
        sender_session_id=child.session_id,
        recipient_session_id=parent.session_id,
        command_id=command_id,
        command=AgentMessageCommand(
            new_turn_id=str(uuid5(command_id, "turn")),
            message=AgentSessionEndedInput(
                message_id=command_id,
                source=child,
                recipient=parent,
                error=ProtocolError(
                    message=session_end_message(status, reason), code=SESSION_FAILED_ERROR_CODE
                ),
            ),
        ),
    )


def parent_may_admit_session_end_later(result: SessionCommandRejected) -> bool:
    """Whether the parent's Runtime refused a child's end in a way a later attempt can get past.

    A full command intake drains as the parent works, and the Runtime marks the other
    refusals it expects to clear. Any other refusal is about the input itself, so sending
    it again would only be refused again.
    """
    match result.rejection:
        case core_protocol.QueueFullRejection():
            return True
        case core_protocol.InvalidCommandRejection(error=error):
            return error.retryable
        case _:
            return False
