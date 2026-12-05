"""What the command Updates of the Session Workflow and the listen mailbox share when they admit a command."""

from enum import Enum

from temporalio.exceptions import ApplicationError

from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.session.commands import (
    SESSION_STOPPING_CODE,
    SessionCommandRejected,
    SessionCommandResult,
)
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.session_workflow import COMMAND_UPDATE_REFUSED_ERROR_TYPE


class WorkflowPhase(Enum):
    STARTING = "starting"
    ACCEPTING_COMMANDS = "accepting_commands"
    CONTINUING = "continuing"
    TERMINAL = "terminal"


def is_session_stopping_refusal(result: SessionCommandResult | None) -> bool:
    """Whether the Runtime refused a command because the Session stops (`close_message_intake`)."""

    return (
        isinstance(result, SessionCommandRejected)
        and isinstance(result.rejection, core_protocol.InvalidCommandRejection)
        and result.rejection.error.code == SESSION_STOPPING_CODE
    )


def closed_intake_reason(phase: WorkflowPhase) -> wire.SessionCommandVerdictReason | None:
    """Why a command whose admission wait the closing binding ended gets no answer; None when unexpected.

    While the run continues as new, the Runtime buffered the command before it closed, so the next run
    admits it and a retry there gets its answer.
    """

    if phase is WorkflowPhase.CONTINUING:
        return wire.SessionCommandVerdictReason.MESSAGE_CARRIED_OVER
    if phase is WorkflowPhase.TERMINAL:
        return wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
    return None


def command_update_refused(reason: wire.SessionCommandVerdictReason) -> ApplicationError:
    """The refusal of an Update for ``reason``: the Workflows API answers a WF_1002 422 whose detail ``msg`` is
    ``COMMAND_UPDATE_REFUSED: <reason>``, the error's type before its message.

    The control plane reads the reason there: a continuing Session takes the same command on its next run, an ending
    one never.
    """
    return ApplicationError(reason.value, type=COMMAND_UPDATE_REFUSED_ERROR_TYPE, non_retryable=True)
