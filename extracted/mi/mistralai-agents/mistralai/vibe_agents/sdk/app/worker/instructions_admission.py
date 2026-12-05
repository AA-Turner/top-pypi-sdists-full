"""Admission of the instructions Updates: whether a change reaches the Runtime, and the verdict it gets."""

from collections.abc import Callable
from typing import TYPE_CHECKING, assert_never

import temporalio.exceptions
from pydantic import ValidationError

from mistralai.vibe.harness.app_server.session.models.common import EncryptedValue
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.session.instructions import (
    build_instructions_command,
    read_instructions_result,
)
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker.command_admission import (
    WorkflowPhase,
    closed_intake_reason,
    is_session_stopping_refusal,
)
from mistralai.vibe_agents.sdk.app.worker.content_encryption import open_sealed_text
from mistralai.vibe_agents.sdk.authoring.errors import SessionDecryptionError
from mistralai.vibe_agents.session_workflow.command_ids import instructions_command_id
from mistralai.vibe_agents.session_workflow.update_inputs import (
    DeleteInstructionsInput,
    InstructionsUpdateInput,
    UpsertInstructionsInput,
)

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.app.worker.session_binding import WorkflowSessionBinding

logger = get_logger(__name__)


async def admit_instructions(
    change: InstructionsUpdateInput,
    *,
    session_id: str | None,
    binding: "WorkflowSessionBinding | None",
    child: bool,
    stopping: bool,
    phase: Callable[[], WorkflowPhase],
) -> wire.SessionCommandVerdict:
    """Hand one instructions change to the Runtime, and answer it; every outcome is a verdict.

    A repeat of an accepted change's key replays its answer, whatever the change, as for ``send_message`` (ADR
    0049). A refused change keeps nothing, so a retry is decided again: instructions that did not fit
    can fit once other keys are deleted. ``phase`` is read again after the admission wait, which the binding
    closing can end. Workflow code: it does no I/O of its own.
    """

    if session_id is None or binding is None:
        # The Session failed before it could take commands, or has ended.
        return _refuse(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
    content = _content(change)
    if isinstance(content, EncryptedValue):
        try:
            content = await open_sealed_text(content, encrypted=binding.content_encrypted)
        except (SessionDecryptionError, ValueError):
            return _refuse(
                wire.SessionCommandVerdictReason.INSTRUCTIONS_REJECTED,
                message="the encrypted instructions do not open in this Session",
            )
    command_id = instructions_command_id(session_id, change.idempotency_key)
    try:
        command = build_instructions_command(change.key, content, idempotency_key=command_id)
    except ValidationError as error:
        # A key or text Core would refuse: nothing reaches the Session.
        return _refuse(wire.SessionCommandVerdictReason.INSTRUCTIONS_REJECTED, message=_validation_message(error))
    held = binding.runtime.has_command(command_id)
    # The Runtime keeps the answer of each change it took within its bounded receipts, so a repeat it holds
    # replays that answer, also while the Session stops.
    if not held:
        if stopping:
            return _refuse(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
        if child:
            # The Session API takes no instructions for a subagent's Session, as no message/send.
            return _refuse(wire.SessionCommandVerdictReason.CHILD_SESSION_COMMAND_REFUSED)
        if phase() is WorkflowPhase.CONTINUING:
            return _refuse(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
    try:
        result = await binding.receive_instructions(command_id, command)
    except RuntimeError:
        # Closing the binding ends the wait for admission.
        if (reason := closed_intake_reason(phase())) is not None:
            return _refuse(reason)
        raise
    except temporalio.exceptions.ActivityError as error:
        # Another command's row of the admission pass failed to publish. The Runtime keeps the change
        # pending or answered; a retry with the same key replays it.
        logger.warning(
            "A history row was not published while instructions were admitted; a retry replays the admission",
            command_id=command_id,
            error_type=type(error).__name__,
        )
        return _refuse(wire.SessionCommandVerdictReason.RECEIPT_UNPUBLISHED)
    if isinstance(result, wire.SessionCommandVerdictReason):
        # Full intake took nothing, so the same change can be sent again.
        return _refuse(result)
    if is_session_stopping_refusal(result):
        return _refuse(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
    refusal = read_instructions_result(result)
    if refusal is None:
        return wire.SessionCommandVerdict(accepted=True)
    await binding.runtime.forget_rejection(command_id)
    if refusal.kind == "busy":
        return _refuse(wire.SessionCommandVerdictReason.SESSION_BUSY)
    return _refuse(wire.SessionCommandVerdictReason.INSTRUCTIONS_REJECTED, message=refusal.message)


def _content(change: InstructionsUpdateInput) -> str | EncryptedValue | None:
    match change:
        case UpsertInstructionsInput():
            return change.content
        case DeleteInstructionsInput():
            return None
        case _:
            assert_never(change)


def _refuse(reason: wire.SessionCommandVerdictReason, *, message: str | None = None) -> wire.SessionCommandVerdict:
    return wire.SessionCommandVerdict(accepted=False, reason=reason, message=message)


def _validation_message(error: ValidationError) -> str:
    return "; ".join(f"{'.'.join(str(part) for part in detail['loc'])}: {detail['msg']}" for detail in error.errors())
