"""What an encrypted Session seals and what it keeps readable, for every host. Experimental.

A host seals a value as an ``EncryptedValue`` whose ``data`` holds the value's plain JSON. The
encryption step of its transport, the Workflows payload codec in mode ``partial`` on a worker,
encrypts ``data`` when the value leaves the host. The encrypted Session models list the fields that
stay readable; this module builds them (``WorkflowEncryptedHistoryEntry``, the Session v1 form of
``EncryptedHistoryEntry``, ``EncryptedCallback``, ``EncryptedStartSessionRequest`` and the agent
routing models), and blanks or fixes the texts of the events that have no encrypted form.
"""

import json

from pydantic import JsonValue

from .. import session_v1_wire
from ..app_server import session as harness_session
from ..app_server.session import models as harness_session_models
from ..app_server.session.models.common import DEFAULT_INTERRUPT_REASON
from ..session_values import (
    CancelledTermination,
    CompletedTermination,
    EncryptedValue,
    FailedTermination,
    ProtocolError,
    Termination,
)
from .agents.control_plane import (
    AgentMessageRouting,
    AgentResultRouting,
    AgentTaskRouting,
    SendAgentMessageEncryptedRequest,
    SendAgentMessageRequest,
    SendAgentResultEncryptedRequest,
    SendAgentResultRequest,
    SendAgentTaskEncryptedRequest,
    SendAgentTaskRequest,
    SendCommandRequest,
    SendSessionCommandRequest,
)
from .agents.models import ChildStartIdentity, EncryptedStartSessionRequest, StartSessionRequest
from .session.commands import InterruptTurnCommand

ENCRYPTED_ERROR_TEXT = "The text is not shown, because the Session is encrypted."
"""The plain text of an error of an encrypted Session.

The real text, when the Session keeps it, is sealed."""


def seal_for_codec(value: JsonValue) -> EncryptedValue:
    """``value`` as an ``EncryptedValue`` that the host's transport encrypts on the way out."""

    return EncryptedValue(data=json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def open_from_codec(value: EncryptedValue) -> JsonValue:
    """The value that ``value`` holds, once the host's transport decrypted it."""

    return json.loads(value.data)


def seal_v1_entry(
    entry: session_v1_wire.WorkflowHistoryEntry,
) -> session_v1_wire.WorkflowEncryptedHistoryEntry:
    """``entry`` sealed, its outcome and the fields the control plane routes on in plain text."""

    if isinstance(entry, session_v1_wire.WorkflowEncryptedHistoryEntry):
        return entry
    return session_v1_wire.WorkflowEncryptedHistoryEntry(
        id=entry.id,
        turn_id=entry.turn_id,
        generation_status=entry.generation_status,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
        entry_type=entry.type,
        role=getattr(entry, "role", None),
        tool_call_id=getattr(entry, "tool_call_id", None),
        name=getattr(entry, "name", None),
        outcome=getattr(entry, "outcome", None),
        encrypted=seal_for_codec(entry.model_dump(mode="json", exclude_none=True)),
    )


def sealed_session_event(event: harness_session.SessionEvent) -> harness_session.SessionEvent:
    """A Turn, callback, Session update or model attempt event with its content sealed or dropped.

    Other kinds come back unchanged: history entries go through ``seal_v1_entry``, a usage update
    holds only token counts and a Turn id, and the Session v1 host publishes no other kind. A host
    that publishes more kinds adds their sealed form here.
    """

    match event:
        case (
            harness_session_models.TurnStartedEvent()
            | harness_session_models.TurnUpdatedEvent()
            | harness_session_models.TurnTerminatedEvent()
        ):
            turn = event.turn.model_copy(
                update={"termination": sealed_termination(event.turn.termination)}
            )
            return event.model_copy(update={"turn": turn})
        case harness_session_models.CallbackOpenedEvent(callback=callback):
            return event.model_copy(update={"callback": sealed_callback(callback)})
        case harness_session_models.CallbackResolvedEvent(outcome=outcome):
            return event.model_copy(update={"outcome": _readable_callback_outcome(outcome)})
        case harness_session_models.SessionUpdatedEvent(session=session):
            readable = session.model_copy(
                update={
                    "title": None,
                    "preview": "",
                    "termination": sealed_termination(session.termination),
                }
            )
            return event.model_copy(update={"session": readable})
        case harness_session_models.ModelAttemptFinishedEvent(model=str() as model):
            return event.model_copy(
                update={"model": None, "encrypted_model": seal_for_codec(model)}
            )
    return event


def sealed_termination(termination: Termination | None) -> Termination | None:
    """``termination`` with its output sealed in ``encrypted_output`` and its texts fixed."""

    match termination:
        case CompletedTermination(output=output) if output is not None:
            return termination.model_copy(
                update={"output": None, "encrypted_output": seal_for_codec(output)}
            )
        case CancelledTermination(output=output):
            sealed = None if output is None else seal_for_codec(output)
            return termination.model_copy(
                update={"output": None, "reason": None, "encrypted_output": sealed}
            )
        case FailedTermination(error=error):
            return termination.model_copy(update={"error": _readable_error(error)})
    return termination


def sealed_callback(callback: harness_session.SessionCallback) -> harness_session.SessionCallback:
    """``callback`` sealed, with the fields the control plane tracks in clear."""

    if isinstance(callback, harness_session_models.EncryptedCallback):
        return callback
    return harness_session_models.EncryptedCallback(
        id=callback.id,
        turn_id=callback.turn_id,
        callback_kind=callback.kind,
        tool_call_id=getattr(callback, "tool_call_id", None),
        name=getattr(callback, "name", None),
        encrypted=seal_for_codec(callback.model_dump(mode="json")),
    )


def _readable_callback_outcome(
    outcome: harness_session_models.CallbackOutcome | None,
) -> harness_session_models.CallbackOutcome | None:
    match outcome:
        case harness_session_models.AnsweredCallbackOutcome():
            return outcome.model_copy(update={"output": None})
        case harness_session_models.CancelledCallbackOutcome():
            return outcome.model_copy(update={"reason": None})
        case harness_session_models.FailedCallbackOutcome(error=error):
            return outcome.model_copy(update={"error": _readable_error(error)})
    return outcome


def _readable_error(error: ProtocolError) -> ProtocolError:
    # The code stays readable; the message and details can quote content.
    return error.model_copy(update={"message": ENCRYPTED_ERROR_TEXT, "details": None})


def sealed_child_start(request: StartSessionRequest) -> EncryptedStartSessionRequest:
    """The encrypted form of a child start, with the fields the control plane reads in clear."""

    plain_fields = {*ChildStartIdentity.model_fields, "operation_id", "command_id", "turn_id"}
    return EncryptedStartSessionRequest.model_validate(
        {
            **request.model_dump(include=plain_fields | {"concurrent_child_turn_limit"}),
            "encrypted": seal_for_codec(request.model_dump(mode="json")),
        }
    )


def sealed_agent_request(request: SendSessionCommandRequest) -> SendSessionCommandRequest:
    """The encrypted form of an agent request, with its routing fields in clear.

    A command request between Sessions stays plain. An interrupt's reason, which the model writes,
    becomes the default reason: the control plane stores it in clear.
    """

    match request:
        case SendAgentTaskRequest():
            return SendAgentTaskEncryptedRequest.model_validate(
                {
                    **_sealed_fields(request, AgentTaskRouting),
                    "conversation": request.conversation,
                    "turn_lineage": request.turn_lineage,
                }
            )
        case SendAgentMessageRequest():
            return SendAgentMessageEncryptedRequest.model_validate(
                {
                    **_sealed_fields(request, AgentMessageRouting),
                    "turn_lineage": request.turn_lineage,
                }
            )
        case SendAgentResultRequest():
            return SendAgentResultEncryptedRequest.model_validate(
                {
                    **_sealed_fields(request, AgentResultRouting),
                    "parent_interruption_id": request.parent_interruption_id,
                }
            )
        case SendCommandRequest(command=InterruptTurnCommand() as command):
            return request.model_copy(
                update={"command": command.model_copy(update={"reason": DEFAULT_INTERRUPT_REASON})}
            )
    return request


def _sealed_fields(
    request: SendAgentTaskRequest | SendAgentMessageRequest | SendAgentResultRequest,
    routing: type[AgentTaskRouting | AgentMessageRouting | AgentResultRouting],
) -> dict[str, object]:
    # The routing fields in clear, and the whole request, its trace parent included, sealed.
    return {
        **request.model_dump(include=set(routing.model_fields) - {"type"}),
        # Without the Turn lineage, which an older recipient worker would refuse: the encrypted
        # request carries it in clear.
        "encrypted": seal_for_codec(request.model_dump(mode="json", exclude={"turn_lineage"})),
    }


__all__ = [
    "ENCRYPTED_ERROR_TEXT",
    "open_from_codec",
    "seal_for_codec",
    "seal_v1_entry",
    "sealed_agent_request",
    "sealed_callback",
    "sealed_child_start",
    "sealed_session_event",
    "sealed_termination",
]
