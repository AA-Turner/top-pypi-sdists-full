"""Dispatch committed Core Actions through host-supplied effect handlers."""

from collections.abc import Mapping
from typing import Protocol

from ....core import protocol as core_protocol
from ...completion.models import CompletionExecutionFailed
from ...errors import HarnessTurnFailedError
from ...sandbox_loss import SandboxLostError, is_sandbox_lost_error, sandbox_lost_message
from ...tools.execution import (
    build_missing_builtin_core_event,
    execute_builtin_tool,
    tool_execution_result_to_core_event,
)
from ...tools.handler import (
    AbandonableBuiltinToolHandler,
    BuiltinToolHandler,
    FilesystemHandler,
)
from ..state import PendingAction, PendingFailedLLMAction, PendingLLMAction
from .executor import ActionLiveOutputPublisher, UnsupportedHarnessActionError
from .materialization import completion_outcome_to_action_result
from .models import ActionExecutionResult

# Deprecated: migration hints for retired `subagent.*` tools, used only to fail
# restored Actions. New calls use `tools.agents.*`.
_DEPRECATED_TOOL_GUIDANCE: Mapping[core_protocol.RuntimeBuiltinToolName, str] = {
    "subagent.list": "Use tools.agents.list.",
    "subagent.spawn": "Use tools.agents.spawn.",
    "subagent.send_message": "Use tools.agents.send_message.",
    "subagent.interrupt": "Use tools.agents.interrupt.",
    "subagent.wait": "Use standalone wait outside run_typescript.",
    "subagent.stop": "No replacement exists for destructive stop or close.",
    "file_system.search_replace": "Use edit, or tools.file_system.edit in run_typescript.",
}


class PendingLLMActionExecutor(Protocol):
    """Execute one committed model Action using the current host's scheduling."""

    async def execute_llm_action(
        self,
        pending: PendingLLMAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult: ...


async def abandon_builtin_tool(
    pending: PendingAction,
    runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
) -> None:
    """End what a built-in call left running, when nothing will read its result."""

    action = pending.action
    if not isinstance(action, core_protocol.RuntimeBuiltinToolCallAction):
        return
    handler = runtime_builtin_tools.get(action.call.name)
    if isinstance(handler, AbandonableBuiltinToolHandler):
        await handler.abandon(action)


async def execute_pending_action(
    pending: PendingAction,
    live_output: ActionLiveOutputPublisher,
    *,
    llm_executor: PendingLLMActionExecutor,
    runtime_builtin_tools: Mapping[
        core_protocol.RuntimeBuiltinToolName,
        BuiltinToolHandler,
    ],
    filesystem: FilesystemHandler | None,
) -> ActionExecutionResult:
    """Route one committed Action while keeping host scheduling behind ports."""

    if isinstance(pending, PendingFailedLLMAction):
        return completion_outcome_to_action_result(
            pending.action,
            CompletionExecutionFailed(failure=pending.failure),
            completion_events=live_output.completion_event_state(pending.action.action_id),
        )
    if isinstance(pending, PendingLLMAction):
        return await llm_executor.execute_llm_action(pending, live_output)

    action = pending.action
    if isinstance(action, core_protocol.RuntimeBuiltinToolCallAction):
        if action.call.name in core_protocol.DEPRECATED_RUNTIME_BUILTIN_TOOL_NAMES:
            return ActionExecutionResult(
                action_id=action.action_id,
                command=core_protocol.ToolFailedEvent(
                    action_id=action.action_id,
                    call_id=action.call_id,
                    result=core_protocol.ToolFailureResult(
                        error=core_protocol.ProtocolError(
                            code="deprecated_tool",
                            message=(
                                f"{action.call.name} is deprecated and cannot execute. "
                                f"{_DEPRECATED_TOOL_GUIDANCE[action.call.name]}"
                            ),
                            retryable=False,
                        )
                    ),
                ),
            )
        handler = runtime_builtin_tools.get(action.call.name)
        annotations = {}
        process_state_update = None
        if handler is None:
            command = build_missing_builtin_core_event(action)
        else:
            try:
                result = await execute_builtin_tool(action, handler)
            except HarnessTurnFailedError as error:
                return ActionExecutionResult(
                    action_id=action.action_id,
                    command=core_protocol.FailTurnEvent(
                        expected_turn_id=action.turn_id,
                        action_id=action.action_id,
                        error=error.error,
                    ),
                )
            command = tool_execution_result_to_core_event(action, result)
            annotations = result.annotations
            process_state_update = result.process_state_update
        return ActionExecutionResult(
            action_id=action.action_id,
            command=command,
            annotations=annotations,
            process_state_update=process_state_update,
        )

    if isinstance(action, core_protocol.FilesystemAction):
        if filesystem is None:
            error = core_protocol.ProtocolError(
                code="filesystem_write_unavailable",
                message="No Runtime filesystem adapter is configured",
                retryable=False,
                details=None,
            )
            command: core_protocol.Event = core_protocol.FilesystemFailedEvent(
                action_id=action.action_id,
                error=error,
            )
        else:
            try:
                model_path = await filesystem.execute(action)
                command = core_protocol.FilesystemSucceededEvent(
                    action_id=action.action_id,
                    result=core_protocol.FilesystemWriteResult(model_path=model_path),
                )
            except HarnessTurnFailedError as error:
                command = core_protocol.FailTurnEvent(
                    expected_turn_id=action.turn_id,
                    action_id=action.action_id,
                    error=error.error,
                )
            except Exception as error:  # noqa: BLE001
                lost = is_sandbox_lost_error(error)
                retryable = isinstance(error, SandboxLostError) and error.retryable
                if isinstance(error, SandboxLostError):
                    message = str(error)
                elif lost:
                    # A driver error re-raised as-is: keep the shared loss text, not the
                    # internal error string.
                    message = sandbox_lost_message(replaces_on_loss=False)
                else:
                    message = str(error)
                command = core_protocol.FilesystemFailedEvent(
                    action_id=action.action_id,
                    error=core_protocol.ProtocolError(
                        code="sandbox_lost" if lost else "filesystem_write_failed",
                        message=message,
                        retryable=retryable,
                        details=None,
                    ),
                )
        return ActionExecutionResult(action_id=action.action_id, command=command)

    if isinstance(action, core_protocol.ProvidedToolCallAction):
        raise UnsupportedHarnessActionError(
            f"unsupported provided Harness action: {action.call.group_name}.{action.call.tool_name}"
        )
    raise UnsupportedHarnessActionError(f"unsupported Harness action: {action!r}")


__all__ = ["PendingLLMActionExecutor", "execute_pending_action"]
