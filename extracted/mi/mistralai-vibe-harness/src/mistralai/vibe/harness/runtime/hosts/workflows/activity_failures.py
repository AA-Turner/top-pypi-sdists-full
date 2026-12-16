"""Classify tool activities that ended without returning a tool result."""

import asyncio
from typing import Literal

from temporalio.exceptions import (
    ActivityError,
    ApplicationError,
    CancelledError,
    RetryState,
    TimeoutError,
)

from ....core import protocol as core_protocol
from ...capabilities.callables import CapabilitySubject, capability_execution_error
from ...capabilities.models import (
    McpToolCallFailed,
    ProvidedToolInvocation,
    ProvidedToolInvocationFailed,
)
from ...completion.execution import stream_timeout_failure
from ...completion.models import CompletionFailure
from ...completion.profile.stream_guard import StreamStalledError
from ...model import RuntimeModel
from ...sandbox import (
    WorkflowSandboxLostError,
    WorkflowSandboxUnavailableError,
    build_sandbox_lost_failure,
)
from ...sandbox_loss import (
    SANDBOX_CANNOT_START_COMMANDS_DETAIL,
    SANDBOX_LOST_ERROR_TYPE,
    SANDBOX_LOST_MESSAGE,
)
from ...session.actions.interrupted import interrupted_tool_call_error
from ...tools.models import ToolExecutionFailed, build_tool_execution_failure
from ...tools.sandbox import FilesystemToolName, SandboxToolRetryMode
from .completion_history import CompletionHistoryUnavailableError

TOOL_EXECUTION_UNAVAILABLE_MESSAGE = (
    "The tool call failed because its execution stayed unavailable after "
    "retries. It is safe to retry."
)

type ActivityFailureCause = Literal[
    "worker_shutdown",
    "cancelled",
    "timeout",
    "application_error",
    "unknown",
]


def sandbox_loss_activity_failure(
    error: WorkflowSandboxLostError, *, non_retryable: bool
) -> ApplicationError:
    """The failure an activity raises for a Sandbox loss.

    Its type stays ``WorkflowSandboxLostError``, which every build reads as a loss, also one that
    runs the Workflow during a rolling deploy. A Sandbox that cannot start commands says so in the
    failure's details, which only a build that reads them answers by deleting the Sandbox.
    """

    details = (SANDBOX_CANNOT_START_COMMANDS_DETAIL,) if error.cannot_start_commands else ()
    return ApplicationError(
        str(error), *details, type=SANDBOX_LOST_ERROR_TYPE, non_retryable=non_retryable
    )


def with_sandbox_loss_details(error: BaseException) -> BaseException:
    """``error``, as an activity should raise it, so a Sandbox that cannot start commands says so.

    Temporal names a failure after its exception's class and drops the exception's attributes, so a
    loss raised as it is loses ``cannot_start_commands``. A loss that cannot start commands, raised
    itself or a cause of the error raised, becomes ``sandbox_loss_activity_failure``'s failure, and
    the error that wraps it keeps its own type. Any other error comes back unchanged.
    """

    if isinstance(error, WorkflowSandboxLostError):
        if not error.cannot_start_commands:
            return error
        failure = sandbox_loss_activity_failure(error, non_retryable=False)
        failure.__cause__ = error.__cause__
        return failure
    current = error
    seen = {id(current)}
    while (cause := current.__cause__) is not None and id(cause) not in seen:
        seen.add(id(cause))
        if isinstance(cause, WorkflowSandboxLostError) and cause.cannot_start_commands:
            failure = sandbox_loss_activity_failure(cause, non_retryable=False)
            failure.__cause__ = cause.__cause__
            current.__cause__ = failure
            break
        current = cause
    return error


def build_sandbox_tool_failure(
    error: ActivityError,
    *,
    tool: FilesystemToolName,
    retry_mode: SandboxToolRetryMode,
    replaces_on_loss: bool,
) -> ToolExecutionFailed:
    """Return one Tool failure for an ended sandbox activity, or re-raise `error`.

    Sandbox loss keeps propagating to the Host that owns the sandbox.
    """

    failure = _classify_ended_activity(error)
    if failure.application_type == SANDBOX_LOST_ERROR_TYPE:
        return build_sandbox_lost_failure(
            tool=tool,
            retry_mode=retry_mode,
            replaces_on_loss=replaces_on_loss,
        )
    if failure.application_type == WorkflowSandboxUnavailableError.__name__:
        raise error
    if retry_mode == "at_most_once":
        interrupted = interrupted_tool_call_error(tool, cause=failure.cause)
        return build_tool_execution_failure(
            interrupted.message, code=interrupted.code, details=interrupted.details
        )
    return build_tool_execution_failure(
        TOOL_EXECUTION_UNAVAILABLE_MESSAGE,
        code="tool_execution_unavailable",
        retryable=True,
        details={"tool": tool, "cause": failure.cause},
    )


def build_provided_tool_failure(
    error: ActivityError,
    *,
    invocation: ProvidedToolInvocation,
) -> ProvidedToolInvocationFailed:
    """Return one Tool failure for an ended authored Tool activity, or re-raise `error`."""

    failure = _classify_ended_activity(error)
    tool = invocation.tool.qualified_name
    if failure.application_type == SANDBOX_LOST_ERROR_TYPE:
        return ProvidedToolInvocationFailed(
            error=core_protocol.ProtocolError(
                code="sandbox_lost",
                message=SANDBOX_LOST_MESSAGE,
                # A provided tool may have taken effect, so it is never run again.
                retryable=False,
                details={"tool": tool, "outcome": "unknown"},
            )
        )
    if failure.cause == "application_error":
        # Temporal gives no type for an ApplicationError raised without one.
        error_type = failure.application_type or "ApplicationError"
        return ProvidedToolInvocationFailed(
            error=capability_execution_error(
                CapabilitySubject("tool", tool), error_type, failure.application_message or ""
            )
        )
    return ProvidedToolInvocationFailed(
        error=interrupted_tool_call_error(tool, cause=failure.cause)
    )


def build_completion_failure(error: ActivityError) -> CompletionFailure:
    """Return the failure that ends the Turn of a completion activity, or re-raise `error`.

    Once the activity's retries are spent, its failure ends only the Turn, as a classified
    provider failure does, so the Session stays usable. Cancellation requested by this
    Workflow keeps propagating so Turn interrupts and stops stay cancellations.
    """

    failure = _classify_ended_activity(error)
    if failure.application_type == StreamStalledError.__name__:
        return stream_timeout_failure(failure.application_message or "")
    if failure.cause == "timeout":
        return CompletionFailure(
            kind="timeout", message="The model call timed out and was stopped.", retryable=True
        )
    return unclassified_completion_failure(failure.application_message or "")


def is_completion_history_unavailable(error: BaseException) -> bool:
    """Whether a completion call failed because its stored history could not be read.

    Accepts a direct `CompletionHistoryUnavailableError`, an `ApplicationError`, or a Temporal
    `ActivityError`. Re-raises `error` when cancellation was requested by this Workflow.
    """

    if isinstance(error, CompletionHistoryUnavailableError):
        return True
    if isinstance(error, ApplicationError):
        return error.type == CompletionHistoryUnavailableError.__name__
    if isinstance(error, ActivityError):
        failure = _classify_ended_activity(error)
        return (
            failure.cause == "application_error"
            and failure.application_type == CompletionHistoryUnavailableError.__name__
        )
    return False


def build_completion_headers_failure(error: ActivityError) -> CompletionFailure:
    """Return the failure that ends the Turn of a completion whose headers the Host could not read,
    or re-raise `error`.

    Once the read's retries are spent, the call is not sent, without the headers its gateway needs,
    and only the Turn ends. The read's own error names the Host's internal services, so the Turn
    does not repeat it. A cancellation requested by this Workflow keeps propagating.
    """

    _classify_ended_activity(error)
    return CompletionFailure(
        kind="provider",
        message="The model call was not sent: its account settings could not be read.",
        retryable=True,
    )


def unclassified_completion_failure(message: str) -> CompletionFailure:
    """Return the failure of a model call that raised an error its provider left unclassified."""

    return CompletionFailure(
        kind="provider",
        message=message or "The model call failed.",
        retryable=True,
    )


def build_mcp_tool_failure(error: ActivityError) -> McpToolCallFailed:
    """Return the MCP tool failure for the error the activity raised, or re-raise `error`.

    The ActivityError's own message is generic, and the model needs the error the MCP
    call raised to adapt instead of repeating the call. An activity that raised nothing,
    such as one that timed out or lost its Worker, keeps propagating.
    """

    failure = _classify_ended_activity(error)
    if failure.cause != "application_error" or not failure.application_message:
        raise error
    return McpToolCallFailed(message=failure.application_message)


__all__ = [
    "SANDBOX_LOST_ERROR_TYPE",
    "SANDBOX_LOST_MESSAGE",
    "build_completion_failure",
    "build_completion_headers_failure",
    "build_mcp_tool_failure",
    "build_provided_tool_failure",
    "build_sandbox_tool_failure",
    "is_cancelled_by_workflow",
    "is_completion_history_unavailable",
    "sandbox_loss_activity_failure",
    "unclassified_completion_failure",
    "with_sandbox_loss_details",
]


class _ActivityFailure(RuntimeModel):
    cause: ActivityFailureCause
    application_type: str | None = None
    application_message: str | None = None


# The Temporal Worker raises these failure types itself when the activity body never
# decided its own outcome.
_CAUSE_BY_WORKER_FAILURE_TYPE: dict[str, ActivityFailureCause] = {
    "WorkerShutdown": "worker_shutdown",
    "ActivityPause": "cancelled",
    "ActivityReset": "cancelled",
}


def is_cancelled_by_workflow(error: ActivityError) -> bool:
    """Whether this Workflow cancelled the activity, as a Turn interrupt or a Workflow cancellation
    does: that cancel belongs to the scheduler, so callers re-raise it rather than classify it."""

    try:
        task = asyncio.current_task()
    except RuntimeError:
        task = None
    return (
        task is not None and task.cancelling() > 0
    ) or error.retry_state is RetryState.CANCEL_REQUESTED


def _classify_ended_activity(error: ActivityError) -> _ActivityFailure:
    """Return why the activity ended, or re-raise `error` when its owner must handle it.

    Cancellation requested by this Workflow keeps propagating so Turn interrupts and
    Workflow cancellation stay owned by the scheduler.
    """

    if is_cancelled_by_workflow(error):
        raise error
    failure = _ActivityFailure(cause="unknown")
    # Hosts may re-raise an ActivityError from itself, which replaces `__cause__`.
    # The converted failure keeps the original cause, so prefer it.
    if error.failure is not None and error.failure.HasField("cause"):
        cause = error.failure.cause
        if cause.HasField("application_failure_info"):
            failure = _classify_application_error(
                cause.application_failure_info.type, cause.message
            )
        elif cause.HasField("timeout_failure_info"):
            failure = _ActivityFailure(cause="timeout")
        elif cause.HasField("canceled_failure_info"):
            failure = _ActivityFailure(cause="cancelled")
    else:
        seen: set[int] = set()
        chained = error.__cause__
        while chained is not None and id(chained) not in seen:
            seen.add(id(chained))
            if isinstance(chained, ApplicationError):
                failure = _classify_application_error(chained.type, chained.message)
                break
            if isinstance(chained, TimeoutError):
                failure = _ActivityFailure(cause="timeout")
                break
            if isinstance(chained, CancelledError):
                failure = _ActivityFailure(cause="cancelled")
                break
            chained = chained.__cause__
    return failure


def _classify_application_error(error_type: str | None, message: str) -> _ActivityFailure:
    worker_cause = _CAUSE_BY_WORKER_FAILURE_TYPE.get(error_type or "")
    if worker_cause is not None:
        return _ActivityFailure(cause=worker_cause, application_type=error_type)
    return _ActivityFailure(
        cause="application_error",
        application_type=error_type,
        application_message=message,
    )
