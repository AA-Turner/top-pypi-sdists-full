"""Execute Runtime built-ins and map their result to correlated Core commands."""

from ...core import protocol as core_protocol
from .handler import BuiltinToolHandler
from .models import (
    ToolExecutionFailed,
    ToolExecutionResult,
)


async def execute_builtin_tool(
    action: core_protocol.RuntimeBuiltinToolCallAction,
    handler: BuiltinToolHandler,
) -> ToolExecutionResult:
    """Run a handler while allowing unclassified adapter faults to propagate."""

    return await handler.execute(action)


def tool_execution_result_to_core_event(
    action: core_protocol.RuntimeBuiltinToolCallAction,
    result: ToolExecutionResult,
) -> core_protocol.Event:
    if isinstance(result, ToolExecutionFailed):
        failure = core_protocol.ToolFailureResult(
            content=result.content,
            error=core_protocol.ProtocolError(
                code=result.failure.code,
                message=result.failure.message,
                retryable=result.failure.retryable,
                details=result.failure.details,
            ),
        )
        if "output" in result.model_fields_set:
            failure = failure.model_copy(update={"structured_content": result.output})
            failure.model_fields_set.add("structured_content")
        return core_protocol.ToolFailedEvent(
            action_id=action.action_id,
            call_id=action.call_id,
            result=failure,
            duration_ms=result.duration_ms,
        )

    success = core_protocol.ToolSuccessResult(content=result.content)
    if "output" in result.model_fields_set:
        success = success.model_copy(update={"structured_content": result.output})
        success.model_fields_set.add("structured_content")
    return core_protocol.ToolSucceededEvent(
        action_id=action.action_id,
        call_id=action.call_id,
        result=success,
        duration_ms=result.duration_ms,
    )


def build_missing_builtin_core_event(
    action: core_protocol.RuntimeBuiltinToolCallAction,
) -> core_protocol.ToolFailedEvent:
    return core_protocol.ToolFailedEvent(
        action_id=action.action_id,
        call_id=action.call_id,
        result=core_protocol.ToolFailureResult(
            error=core_protocol.ProtocolError(
                code="unsupported_runtime_builtin",
                message=f"Harness Runtime built-in is not installed: {action.call.name}",
                retryable=False,
                details=None,
            )
        ),
    )


__all__ = [
    "build_missing_builtin_core_event",
    "execute_builtin_tool",
    "tool_execution_result_to_core_event",
]
