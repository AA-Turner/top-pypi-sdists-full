"""Which tools an MCP App's View may call outside the model's turns.

A View is a plugin's user interface: a user action in it calls one of its plugin's tools through
the Session, as ``session.call_tool`` does. Only a tool of a plugin's MCP server whose
``_meta.ui.visibility`` includes ``app`` may be called that way; the default visibility,
``["model", "app"]``, includes it. Experimental.

An app's call runs the agent's ``pre_tool_call`` and ``post_tool_call`` guardrails and Hooks that
match the tool, in their order, as a model's call of it does: a Hook may change its arguments,
skip it or change its result.
"""

from collections.abc import Awaitable, Callable, Mapping

from pydantic import JsonValue

from ...app_server.session.procedures.session import ToolCallResponse
from ...core import (
    hook_failure_tool_result,
    post_tool_call_result_inconsistency,
    skipped_tool_result,
)
from ...core import protocol as core_protocol
from ..logging import get_logger
from .callables import pass_hook_notice_sink
from .hooks import HookBindingResolver, execute_hook_action
from .identifiers import normalize_core_tool_identifier
from .mcp_annotations import MCP_TOOL_APP_VISIBILITY, parse_mcp_tool_ui_metadata
from .models import (
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    HookNotice,
    JsonSchema,
    McpSourceSnapshot,
    McpStdioSourceConfiguration,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
    SessionMaterialization,
)

logger = get_logger(__name__)


class AppToolCallRefusedError(ValueError):
    """The Session has no tool by that name that a View may call."""


class AppToolCallNotRecordedError(RuntimeError):
    """The Session closed before an app's tool call could reach the history.

    A ``RuntimeError``, as the Runtime's own closed check raises, so a caller that catches that
    keeps working. Each host answers this one, and only this one, with its own refusal: another
    ``RuntimeError`` out of the call says nothing about whether the entry was written.
    """


def check_app_tool(
    materialization: SessionMaterialization, group_name: str, tool_name: str
) -> JsonSchema:
    """The declared input schema of ``group_name.tool_name``.

    Raises ``AppToolCallRefusedError`` unless it is a plugin's tool that a View may call. The
    schema is what Core checks a ``pre_tool_call`` Hook's arguments against.
    """

    for snapshot in materialization.source_snapshots:
        if not isinstance(snapshot, McpSourceSnapshot):
            continue
        source = snapshot.source
        if normalize_core_tool_identifier(source.namespace) != group_name:
            continue
        for tool in snapshot.tools:
            if normalize_core_tool_identifier(tool.name) != tool_name:
                continue
            if not isinstance(source, McpStdioSourceConfiguration) or source.plugin is None:
                raise AppToolCallRefusedError(f"{group_name}.{tool_name} is not a plugin's tool")
            if MCP_TOOL_APP_VISIBILITY not in parse_mcp_tool_ui_metadata(tool.meta).visibility:
                raise AppToolCallRefusedError(f"{group_name}.{tool_name} is not visible to an app")
            return tool.input_schema
    raise AppToolCallRefusedError(f"The Session has no tool {group_name}.{tool_name}")


async def run_app_tool_call(
    materialization: SessionMaterialization,
    call: core_protocol.HookToolCall,
    *,
    admit: Callable[[dict[str, JsonValue]], core_protocol.ToolFailureResult | None],
    invoke: Callable[[dict[str, JsonValue]], Awaitable[CapabilityInvocationResult]],
    hooks: HookBindingResolver,
    session_inputs: Mapping[str, JsonValue] | None,
    time_unix_ms: Callable[[], int],
) -> core_protocol.ToolResult:
    """Run an app's ``call`` between the tool guardrails and Hooks that match it, and return the
    result they leave, as a model's call gets it.

    ``admit`` reads the arguments the ``pre_tool_call`` Hooks leave, as Core admits a model's call
    again on them: it returns the failure that ends the call, or ``None`` to let the tool run.
    ``invoke`` then runs the tool with those arguments. A Hook that skips the call answers with its
    reason, as Core does, and the tool does not run. A Hook that fails fails the call. The Hooks run
    with no Turn: their ``turn_id`` is ``""``.
    """

    tool = call.call
    assert isinstance(tool, core_protocol.ProvidedToolCall)
    # The tool's hints go to its Hooks, as on a model's call of the same tool.
    route = materialization.provided_tool_route(tool.group_name, tool.tool_name)
    annotations = route.annotations if route is not None else None
    pre_hooks = _app_tool_hook_ids(materialization, "pre_tool_call", tool)
    if pre_hooks:
        with pass_hook_notice_sink(_log_hook_notice):
            ran = await execute_hook_action(
                core_protocol.PreToolCallHookAction(
                    action_id=f"{call.action_id}:pre_tool_call",
                    turn_id="",
                    hook_binding_ids=pre_hooks,
                    input=core_protocol.PreToolCallHookInput(tool_call=call),
                ),
                capability_revision=materialization.revision,
                bindings=hooks,
                session_inputs=session_inputs,
                tool_annotations=annotations,
            )
        match ran.command:
            case core_protocol.HookCompletedEvent(
                result=core_protocol.PreToolCallHookResult(
                    output=core_protocol.PreToolCallContinue(effective_arguments=arguments)
                )
            ):
                refused = admit(arguments)
                if refused is not None:
                    # The Hooks that ran are what the call answers for, and only this line names
                    # them: the history entry carries the failure, not the Hooks behind it, and an
                    # app's call has no Turn to raise Core's Warning on.
                    logger.warning(
                        "app_tool_call_not_admitted_after_pre_hooks",
                        tool=f"{tool.group_name}.{tool.tool_name}",
                        call_id=call.call_id,
                        hook_binding_ids=pre_hooks,
                        reason=refused.error.message,
                    )
                    # Ends the call here, with no `post_tool_call` Hook on it, as Core does: Core
                    # dispatches those from `finish_tool_batch_action` alone, which reads a tool
                    # action that came back from the Runtime, and this tool never ran.
                    return refused
                tool = tool.model_copy(update={"arguments": arguments})
                call = call.model_copy(update={"call": tool})
            case core_protocol.HookCompletedEvent(
                result=core_protocol.PreToolCallHookResult(
                    output=core_protocol.HookSkip(reason=reason)
                )
            ):
                if not reason:
                    return _empty_skip_reason_result(f"{tool.group_name}.{tool.tool_name}")
                return _skipped_tool_result(reason)
            case core_protocol.HookFailedEvent(error=error):
                return _hook_failed_result(error)
            case command:
                raise AssertionError(f"unexpected pre_tool_call Hook outcome: {command!r}")
    started_at = time_unix_ms()
    invoked = await invoke(tool.arguments)
    result = _tool_result(invoked)
    post_hooks = _app_tool_hook_ids(materialization, "post_tool_call", tool)
    if not post_hooks:
        return result
    # The time the Host that ran the tool measured, as a model's call reports it to its Hooks;
    # else the time around the call, as Core falls back to. The clock can go back between the
    # two readings, and Core's field is unsigned.
    duration_ms = (
        invoked.duration_ms
        if isinstance(
            invoked,
            ProvidedToolInvocationSucceeded
            | ProvidedToolInvocationFailed
            | CapabilityInvocationFailed,
        )
        else None
    )
    if duration_ms is None:
        duration_ms = max(0, time_unix_ms() - started_at)
    # Read before the Hooks run: an in-process Hook receives this very object and can edit it.
    result_json = core_protocol.ToolResultAdapter.dump_json(result).decode()
    with pass_hook_notice_sink(_log_hook_notice):
        ran = await execute_hook_action(
            core_protocol.PostToolCallHookAction(
                action_id=f"{call.action_id}:post_tool_call",
                turn_id="",
                hook_binding_ids=post_hooks,
                input=core_protocol.PostToolCallHookInput(
                    tool_call=call,
                    tool_result=result,
                    duration_ms=duration_ms,
                ),
            ),
            capability_revision=materialization.revision,
            bindings=hooks,
            session_inputs=session_inputs,
            tool_annotations=annotations,
        )
    match ran.command:
        case core_protocol.HookCompletedEvent(
            result=core_protocol.PostToolCallHookResult(output=output)
        ):
            inconsistency = post_tool_call_result_inconsistency(
                f"{tool.group_name}.{tool.tool_name}",
                result_json,
                core_protocol.ToolResultAdapter.dump_json(output.tool_result).decode(),
            )
            if inconsistency is not None:
                # Core's Warning for a model's call, which an app's call has no Turn to carry:
                # only this line names the Hooks that left the result's two views apart.
                code, message = inconsistency
                logger.warning(
                    "app_tool_call_post_tool_call_result_inconsistent",
                    code=code,
                    tool=f"{tool.group_name}.{tool.tool_name}",
                    call_id=call.call_id,
                    hook_binding_ids=post_hooks,
                    reason=message,
                )
            return output.tool_result
        case core_protocol.HookFailedEvent(error=error):
            return _hook_failed_result(error)
        case command:
            raise AssertionError(f"unexpected post_tool_call Hook outcome: {command!r}")


def _app_tool_hook_ids(
    materialization: SessionMaterialization,
    point: core_protocol.HookPoint,
    tool: core_protocol.ProvidedToolCall,
) -> list[str]:
    """The guardrails and Hooks at ``point`` that check ``tool``, in their pipeline order.

    Reads the bindings Core dispatches, so an app's call selects the Hooks a model's call of the
    same tool selects. That means every capability set Core is given, the plugin contexts included
    and not the agent's alone. The bindings carry the matcher already resolved against the
    Session's tool catalog, and a listing that drops a plugin's tools narrows them; the
    configuration they were built from keeps the unresolved matcher and is not narrowed.

    A Hook with the always selector checks every tool, as an Agents SDK Hook does, whose
    ``match_tools`` only its own callback reads.
    """

    qualified_name = f"{tool.group_name}.{tool.tool_name}"
    dispatched = core_protocol.catalog_hook_bindings(
        materialization.core_capabilities.hook_bindings, materialization.core_plugins
    )
    selected = [
        binding
        for binding in dispatched
        if binding.point == point and _binding_selects(binding, qualified_name)
    ]
    # Core orders every binding by `order`, which it refuses to let two bindings share.
    return [binding.id for binding in sorted(selected, key=lambda binding: binding.order)]


def _binding_selects(binding: core_protocol.HarnessHookBinding, qualified_name: str) -> bool:
    """Whether Core would dispatch ``binding`` for the provided tool ``qualified_name``."""

    selector = binding.selector
    if isinstance(selector, core_protocol.ToolKeysHookSelector):
        return any(
            key.target == "provided" and key.qualified_name == qualified_name
            for key in selector.tool_keys
        )
    return True


async def _log_hook_notice(notice: HookNotice) -> None:
    """Record a notice a Hook raises during an app's call.

    An app's call belongs to no Turn, so there is no live output to publish the notice on. Without
    a sink the notice is dropped where it is raised, with nothing to read afterwards.
    """

    logger.info(
        "Harness hook notice during an app's tool call",
        notice=notice.model_dump(mode="json"),
    )


def _hook_failed_result(error: core_protocol.ProtocolError) -> core_protocol.ToolResult:
    """What a call whose Hook failed returns: Core's own result for the same failure."""

    return core_protocol.ToolResultAdapter.validate_json(
        hook_failure_tool_result(error.model_dump_json())
    )


def _empty_skip_reason_result(tool: str) -> core_protocol.ToolResult:
    """What a call a Hook skipped with no reason at all returns.

    Core refuses an empty reason as an invalid command, in `validate_non_empty_content` on the
    pre-tool hook skip reason, so such a Hook broke its contract and did not give a verdict. The
    fallback message of a reason whose blocks hold no model-visible text does not fit here: there
    the Hook said something and the audience hid it, and here it said nothing.
    """

    message = f"A pre_tool_call hook skipped `{tool}` with no reason. The tool did not run."
    return core_protocol.ToolFailureResult(
        content=[core_protocol.TextContentBlock(text=message)],
        error=core_protocol.ProtocolError(
            code="capability_contract_error", message=message, retryable=False
        ),
    )


def _skipped_tool_result(reason: list[core_protocol.ContentBlock]) -> core_protocol.ToolResult:
    """What a skipped call returns: Core's own result for a model's call the same Hook skipped.

    Core refuses a reason with no block, which the caller answers before it gets here, so the
    builder's refusal cannot be reached.
    """

    return core_protocol.ToolResultAdapter.validate_json(
        skipped_tool_result(core_protocol.ContentBlocksAdapter.dump_json(reason).decode())
    )


def _tool_result(result: CapabilityInvocationResult) -> core_protocol.ToolResult:
    """The tool result Core would record for what the tool's handler returned."""

    match result:
        case ProvidedToolInvocationSucceeded():
            return result.to_core_result()
        case ProvidedToolInvocationFailed():
            return result.to_core_result()
        case CapabilityInvocationFailed():
            return core_protocol.ToolFailureResult(error=result.error)
        case _:
            return core_protocol.ToolFailureResult(
                error=core_protocol.ProtocolError(
                    code="capability_contract_error",
                    message="The tool returned no tool result",
                    retryable=False,
                )
            )


def tool_call_response(result: core_protocol.ToolResult) -> ToolCallResponse:
    """The ``tool/call`` answer for the call's result.

    The ``app_tool_call`` history entry holds this answer's dump too, under its own snake_case
    keys and for the result held to Core's hard inline limit, so a field added to
    ``ToolCallResponse`` reaches the Session's history and every client that reads the call from
    its events.
    """

    content: list[dict[str, JsonValue]] = [
        block.model_dump(mode="json") for block in result.content
    ]
    if isinstance(result, core_protocol.ToolSuccessResult):
        return ToolCallResponse(content=content, structured_content=result.structured_content)
    return ToolCallResponse(
        content=content,
        structured_content=result.structured_content,
        is_error=True,
        error_message=result.error.message,
    )


__all__ = [
    "AppToolCallNotRecordedError",
    "AppToolCallRefusedError",
    "check_app_tool",
    "run_app_tool_call",
    "tool_call_response",
]
