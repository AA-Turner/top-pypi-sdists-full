"""Results for tool calls that ran without recording their outcome.

A tool call with side effects runs at most once. When its execution is lost, nobody knows
whether it took effect, so it is not run again: the model reads that the call was
interrupted and may or may not have taken effect. Every Host builds that result here.
"""

from collections.abc import Iterable, Mapping

from ....core import protocol as core_protocol
from ...tools.sandbox import builtin_tool_retry_mode
from ..state import PendingAction, PendingHostAction
from .models import ActionExecutionResult

TOOL_EXECUTION_INTERRUPTED_CODE = "tool_execution_interrupted"
OUTCOME_UNKNOWN_ADVICE = (
    "It may or may not have taken effect, inspect the current state before retrying."
)
TOOL_EXECUTION_INTERRUPTED_MESSAGE = (
    f"The tool call was interrupted before its result was recorded. {OUTCOME_UNKNOWN_ADVICE}"
)


def interrupted_tool_call_error(tool: str, *, cause: str) -> core_protocol.ProtocolError:
    """Return the error of a tool call whose outcome is unknown."""

    return core_protocol.ProtocolError(
        code=TOOL_EXECUTION_INTERRUPTED_CODE,
        message=TOOL_EXECUTION_INTERRUPTED_MESSAGE,
        retryable=False,
        details={"tool": tool, "outcome": "unknown", "cause": cause},
    )


def interrupted_on_restore(pending_actions: Iterable[PendingAction]) -> Mapping[str, str]:
    """Return the Turn ID of each restored call that may be interrupted, by Action ID.

    The Turn keeps a later call that reuses an Action ID from being taken for a restored one.

    A restored Session from an earlier process holds the calls that process committed and
    may have started. This picks the candidates from the saved Actions alone: Provided Tool
    calls and built-ins with side effects. Model calls, approvals, hooks and built-ins that
    are safe to repeat run again. The handlers are bound only after the Session opens, so
    `CapabilityActionExecutor` makes the final decision: a handler that resumes the same
    call, such as a callback tool, runs again, and every other candidate is interrupted.
    """

    return {
        pending.action.action_id: pending.action.turn_id
        for pending in pending_actions
        if isinstance(pending, PendingHostAction)
        and isinstance(
            pending.action,
            core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
        )
        and _runs_at_most_once(pending.action)
    }


def interrupted_tool_call_result(
    action: core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
    *,
    cause: str,
) -> ActionExecutionResult:
    """Answer a tool call that must not run again with an outcome-unknown failure."""

    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.ToolFailedEvent(
            action_id=action.action_id,
            call_id=action.call_id,
            result=core_protocol.ToolFailureResult(
                error=interrupted_tool_call_error(_tool_name(action), cause=cause)
            ),
        ),
    )


def _runs_at_most_once(action: core_protocol.Action) -> bool:
    if isinstance(action, core_protocol.ProvidedToolCallAction):
        return True
    if isinstance(action, core_protocol.RuntimeBuiltinToolCallAction):
        return builtin_tool_retry_mode(action.call.name) == "at_most_once"
    return False


def _tool_name(
    action: core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
) -> str:
    if isinstance(action, core_protocol.ProvidedToolCallAction):
        return f"{action.call.group_name}.{action.call.tool_name}"
    return action.call.name


__all__ = [
    "OUTCOME_UNKNOWN_ADVICE",
    "TOOL_EXECUTION_INTERRUPTED_CODE",
    "TOOL_EXECUTION_INTERRUPTED_MESSAGE",
    "interrupted_on_restore",
    "interrupted_tool_call_error",
    "interrupted_tool_call_result",
]
