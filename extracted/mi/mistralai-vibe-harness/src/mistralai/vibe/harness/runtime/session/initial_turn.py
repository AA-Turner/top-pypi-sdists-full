"""Shared rules for the first Turn of a Session.

Every host that starts a Session with a first message must use these functions, so
all hosts build the command and check the Runtime result the same way. The host
chooses the Turn ID, submits the command, and reports a refusal to its caller.

- build_initial_turn_command(): convert the message into a `StartTurnCommand`.
- raise_if_initial_turn_refused(): raise if the Runtime did not start the Turn.
- InitialTurnRefusedError: the refusal, with a typed `reason`.
"""

from collections.abc import Sequence
from typing import Literal

from ...app_server.session.models import content as session_content
from ...app_server.session.procedures.session import ContextMessage as SessionContextMessage
from ...core import protocol as core_protocol
from ..content import content_refusal_text, to_core_content
from ..genai import GenAITraceParent
from .commands import (
    ContextMessage,
    SessionCommandAccepted,
    SessionCommandRejected,
    SessionCommandResult,
    StartTurnCommand,
)

type InitialTurnRefusalReason = Literal["too_large", "rejected"]


class InitialTurnRefusedError(ValueError):
    """The first message cannot start a Turn.

    `reason` is one of:
    - `too_large`: the message is over the pending-command size limit. Only
      `SessionRuntime.receive_command()` applies this limit.
    - `rejected`: the Runtime does not support the message or refused the command.
    """

    def __init__(self, reason: InitialTurnRefusalReason, message: str) -> None:
        super().__init__(message)
        self.reason: InitialTurnRefusalReason = reason


def build_initial_turn_command(
    message: Sequence[session_content.ContentBlock],
    *,
    turn_id: str,
    context_messages: Sequence[SessionContextMessage] = (),
    message_entry_id: str | None = None,
    idempotency_key: str | None = None,
    genai_trace_parent: GenAITraceParent | None = None,
) -> StartTurnCommand:
    """Return the command that starts the first Turn, `turn_id`, with `message`.

    Raise `InitialTurnRefusedError` with reason `rejected` if `to_core_content()`
    refuses a block of the message or of its context messages.
    """
    try:
        content = to_core_content(message)
        contexts = [
            ContextMessage(content=to_core_content(context.content)) for context in context_messages
        ]
    except ValueError as error:
        raise InitialTurnRefusedError("rejected", content_refusal_text(error)) from error
    return StartTurnCommand(
        turn_id=turn_id,
        content=content,
        message_entry_id=message_entry_id,
        context_messages=contexts,
        idempotency_key=idempotency_key,
        genai_trace_parent=genai_trace_parent,
    )


def raise_if_initial_turn_refused(result: SessionCommandResult) -> None:
    """Raise `InitialTurnRefusedError` unless the Runtime accepted the first-Turn command.

    The reason is `too_large` for a queue-full rejection. Only
    `SessionRuntime.receive_command()` checks the pending-command limit. A new
    Session's queue is empty, so this rejection means the message is too large,
    and a retry fails too.
    """
    if isinstance(result, SessionCommandAccepted):
        return
    if not isinstance(result, SessionCommandRejected):
        raise InitialTurnRefusedError(
            "rejected", f"The Runtime did not start the first Turn: {result.model_dump_json()}"
        )
    rejection = result.rejection
    if isinstance(rejection, core_protocol.QueueFullRejection):
        raise InitialTurnRefusedError("too_large", "The first message is too large")
    if isinstance(rejection, core_protocol.InvalidCommandRejection):
        raise InitialTurnRefusedError("rejected", rejection.error.message)
    raise InitialTurnRefusedError("rejected", rejection.model_dump_json())


__all__ = [
    "InitialTurnRefusalReason",
    "InitialTurnRefusedError",
    "build_initial_turn_command",
    "raise_if_initial_turn_refused",
]
