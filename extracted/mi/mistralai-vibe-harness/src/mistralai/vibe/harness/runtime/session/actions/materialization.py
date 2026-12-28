"""Materialize Core Action directives into recoverable Runtime work."""

import http
from typing import Literal

from pydantic import JsonValue

from ....core import protocol as core_protocol
from ...capabilities.plugins.mistral_connectors import mounted_connectors
from ...completion.budget import BUDGET_LIMIT_CAUSE, CompletionBudgetStop
from ...completion.models import (
    CompletionError,
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionExecutionSucceeded,
    CompletionFailure,
)
from ...completion.policy import is_standalone_compaction
from ...completion.request import materialize_completion_request, plan_completion_history
from ...completion.retry import REPEATED_PROVIDER_ERROR_REASON
from ...completion.route_catalogue import refused_image_limit
from ...completion.state import CompletionHistoryHead, CompletionHistoryMode
from ...genai import (
    GenAIAgentOperation,
    GenAISpanParent,
    GenAIToolOperation,
    derive_span_id,
)
from ..commands import TurnLineage
from ..events.state import CompletionEventState
from ..programs import parse_programmatic_tool_call_id
from ..state import (
    PendingAction,
    PendingFailedLLMAction,
    PendingHostAction,
    PendingLLMAction,
    RuntimeSessionState,
)
from .models import ActionExecutionResult

# How `build_pending_action` plans remote completion history for LLM calls:
# - "off": do not plan remote history; send the full message list inline.
# - "active": match the stored head by Core revision on incremental appends.
# - "reconcile": verify a restored pre-CAN head by prefix digest on the first
#   post-restore replace before returning to normal revision matching.
type HistoryPlanningMode = Literal["off", "active", "reconcile"]


def build_pending_actions(
    state: RuntimeSessionState,
    transition: core_protocol.SessionTransition,
    *,
    time_unix_ms: int,
    history_planning: HistoryPlanningMode = "off",
) -> list[PendingAction]:
    """Apply Core keep, dispatch, and refresh directives to pending work."""

    if not isinstance(transition.next, core_protocol.ActionsNextAction):
        return []

    existing = {pending.action.action_id: pending for pending in state.pending_actions}
    pending_actions: list[PendingAction] = []
    for directive in transition.next.directives:
        if isinstance(directive, core_protocol.KeepActionDirective):
            pending = existing.get(directive.action_id)
            if pending is None:
                raise RuntimeError(f"Core kept unknown action {directive.action_id!r}")
            pending_actions.append(pending)
            continue
        if isinstance(
            directive,
            core_protocol.DispatchActionDirective | core_protocol.RefreshActionDirective,
        ):
            pending_actions.append(
                build_pending_action(
                    state,
                    directive.action,
                    time_unix_ms=time_unix_ms,
                    history_planning=history_planning,
                )
            )
            continue
        raise AssertionError(f"unsupported Harness action directive: {directive!r}")
    return pending_actions


def build_pending_action(
    state: RuntimeSessionState,
    action: core_protocol.Action,
    *,
    time_unix_ms: int,
    history_planning: HistoryPlanningMode = "off",
) -> PendingAction:
    """Copy all data needed to execute one Core Action into Runtime state."""

    genai_operation = (
        state.genai_agent_operations.get(action.turn_id) if action.turn_id is not None else None
    )
    if not isinstance(
        action,
        core_protocol.AgentLLMCallAction
        | core_protocol.AutomaticCompactionLLMCallAction
        | core_protocol.ManualCompactionLLMCallAction,
    ):
        genai_tool_span_id = _genai_tool_span_id(state.session_id, action, genai_operation)
        return PendingHostAction(
            action=action,
            capability_revision=state.active_capability_revision,
            genai_parent=_genai_action_parent(state, action, genai_operation),
            genai_tool_span_id=genai_tool_span_id,
            genai_tool_started_at_unix_ms=(
                time_unix_ms
                if isinstance(
                    action,
                    core_protocol.RuntimeBuiltinToolCallAction
                    | core_protocol.ProvidedToolCallAction
                    | core_protocol.HookCallActionBase,
                )
                else None
            ),
            tool_call_revision=_post_hook_tool_call_revision(state, action),
            child_turn_lineage=_child_turn_lineage(state, action),
        )
    revision = state.capability_materializations.get(state.active_capability_revision)
    connectors = mounted_connectors(revision) if revision is not None else {}
    try:
        request = materialize_completion_request(
            state.model_input_cache,
            action.model_input,
            action,
            connectors=connectors,
        )
    except CompletionError as error:
        return PendingFailedLLMAction(action=action, failure=error.failure)
    completion_history = (
        plan_completion_history(
            state.completion_history,
            action.model_input.messages,
            state.model_input_cache,
            connectors=connectors,
            sequence_key=f"harness/{state.session_id}/{action.action_id}",
            append=request.purpose == "agent",
            reconcile_head=history_planning == "reconcile",
            tools=None if is_standalone_compaction(request) else request.tools,
        )
        if history_planning != "off"
        else None
    )
    return PendingLLMAction(
        action=action,
        completion_request=request,
        genai_parent=genai_operation.span_parent() if genai_operation is not None else None,
        completion_history=completion_history,
    )


def _child_turn_lineage(
    state: RuntimeSessionState, action: core_protocol.Action
) -> TurnLineage | None:
    """The lineage of the child Turn a task or message starts: below the calling Turn, at its
    root. None when the calling Turn's lineage is unknown."""
    if not isinstance(action, core_protocol.RuntimeBuiltinToolCallAction):
        return None
    if action.call.name not in {"agents.spawn", "agents.send_message"}:
        return None
    sender = state.turn_lineages.get(action.turn_id)
    if sender is None:
        return None
    return TurnLineage(root_turn_id=sender.root_turn_id, parent_turn_id=action.turn_id)


def genai_not_run_tool_operation(
    state: RuntimeSessionState,
    *,
    turn_id: str,
    call_id: str,
    arguments: core_protocol.JsonObject,
    started_at_unix_ms: int,
    connector_id: str | None,
) -> GenAIToolOperation | None:
    """The operation of a traced Turn's tool call that Core settled without running it.

    It has the span id and parent the call's tool call Action would have had, so read it
    before the Turn's next model call moves the agent operation's iteration.
    """
    operation = state.genai_agent_operations.get(turn_id)
    if operation is None:
        return None
    program_call_id = _program_call_id_in(call_id)
    program_parent = (
        None if program_call_id is None else _genai_program_parent(state, turn_id, program_call_id)
    )
    return GenAIToolOperation(
        parent=program_parent or operation.span_parent(),
        span_id=_genai_tool_call_span_id(state.session_id, turn_id, operation, call_id),
        arguments=arguments,
        started_at_unix_ms=started_at_unix_ms,
        connector_id=connector_id,
    )


def _genai_action_parent(
    state: RuntimeSessionState,
    action: core_protocol.Action,
    operation: GenAIAgentOperation | None,
) -> GenAISpanParent | None:
    """The span parent of a host Action: the agent's, or for a programmatic tool call its
    program's. A tool Hook's is the span of the call it runs for, whose id it derives as
    the call's Action does."""
    if operation is None:
        return None
    if isinstance(
        action,
        core_protocol.PreToolCallHookAction | core_protocol.PostToolCallHookAction,
    ):
        tool_span_id = _genai_tool_call_span_id(
            state.session_id, action.turn_id, operation, action.input.tool_call.call_id
        )
        return operation.span_parent().span_parent(tool_span_id)
    return _genai_tool_parent(state, action, operation.span_parent())


def _genai_tool_span_id(
    session_id: str,
    action: core_protocol.Action,
    operation: GenAIAgentOperation | None,
) -> str | None:
    if operation is None:
        return None
    if isinstance(action, core_protocol.HookCallActionBase):
        return derive_span_id(
            "hook", session_id, action.turn_id, str(operation.iteration), action.action_id
        )
    if not isinstance(
        action,
        core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
    ):
        return None
    return _genai_tool_call_span_id(session_id, action.turn_id, operation, action.call_id)


def _genai_tool_call_span_id(
    session_id: str, turn_id: str, operation: GenAIAgentOperation, call_id: str
) -> str:
    # A later iteration of the Turn may reuse a call id, and Core derives the
    # action id from the call id, so the iteration is what keeps spans apart.
    # The session id keeps them apart when Sessions with colliding turn ids
    # share a trace.
    return derive_span_id("tool", session_id, turn_id, str(operation.iteration), call_id)


def tool_call_revisions(pending_actions: list[PendingAction]) -> dict[str, int]:
    """Return the capability revision each Action holding one tool call was created under.

    Core can settle such a call without dispatching it, when it consumes the Action (an
    approval is denied, a pre-tool Hook skips the call) or cancels it. The call keeps the
    owner of the revision it was reviewed under, not the one active when it settles. A
    post-tool-call Hook reads the tool's hints there too.
    """
    revisions: dict[str, int] = {}
    for pending in pending_actions:
        if not isinstance(pending, PendingHostAction):
            continue
        action = pending.action
        if isinstance(action, core_protocol.ApprovalAction | core_protocol.ProvidedToolCallAction):
            revisions[action.call_id] = pending.capability_revision
        elif isinstance(action, core_protocol.PreToolCallHookAction):
            revisions[action.input.tool_call.call_id] = pending.capability_revision
    return revisions


def _post_hook_tool_call_revision(
    state: RuntimeSessionState, action: core_protocol.Action
) -> int | None:
    """The revision a post-tool-call Hook's provided tool call ran under: the Hook reads the
    tool's hints there. A built-in declares none.

    Core dispatches the Hook with the call's result, while the call is still pending."""

    if not isinstance(action, core_protocol.PostToolCallHookAction) or not isinstance(
        action.input.tool_call.call, core_protocol.ProvidedToolCall
    ):
        return None
    return tool_call_revisions(state.pending_actions).get(action.input.tool_call.call_id)


def _genai_tool_parent(
    state: RuntimeSessionState,
    action: core_protocol.Action,
    agent_parent: GenAISpanParent | None,
) -> GenAISpanParent | None:
    """Parent a programmatic tool call on the `run_typescript` call that issued it."""
    if agent_parent is None:
        return None
    program_call_id = _program_call_id(action)
    if program_call_id is None:
        return agent_parent
    return _genai_program_parent(state, action.turn_id, program_call_id) or agent_parent


def _genai_program_parent(
    state: RuntimeSessionState, turn_id: str | None, program_call_id: str
) -> GenAISpanParent | None:
    """The span parent of the calls a `run_typescript` call's program makes, while it runs."""
    program = next(
        (
            operation.operation
            for operation in state.genai_core_tool_operations.values()
            if operation.turn_id == turn_id and operation.call_id == program_call_id
        ),
        None,
    )
    return None if program is None else program.parent.span_parent(program.span_id)


def _program_call_id(action: core_protocol.Action) -> str | None:
    """The `run_typescript` call whose program made this tool call."""
    if isinstance(
        action,
        core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
    ):
        return action.parent_call_id
    return None


def _program_call_id_in(call_id: str) -> str | None:
    """The `run_typescript` call a program's tool call id names; None for a direct call."""
    nested = parse_programmatic_tool_call_id(call_id)
    return nested.parent_call_id if nested is not None else None


def _failure_details(failure: CompletionFailure) -> JsonValue:
    """Add the provider's HTTP status, which reaches every host and a parent Agent."""
    if failure.kind not in ("provider", "output_type_unsupported") or failure.status_code is None:
        return failure.details
    if failure.details is None:
        return {"status_code": failure.status_code}
    if isinstance(failure.details, dict):
        return {**failure.details, "status_code": failure.status_code}
    return failure.details


def completion_outcome_to_action_result(
    action: core_protocol.LLMCallAction,
    outcome: CompletionExecutionResult,
    *,
    completion_events: CompletionEventState | None = None,
    completion_history: CompletionHistoryHead | None = None,
    completion_history_mode: CompletionHistoryMode | None = None,
) -> ActionExecutionResult:
    """Convert a shared completion outcome into the correlated Core command."""

    if isinstance(outcome, CompletionExecutionSucceeded):
        command: core_protocol.Event = core_protocol.CompletionSucceededEvent(
            action_id=action.action_id,
            result=outcome.result,
        )
    else:
        assert isinstance(outcome, CompletionExecutionFailed)
        error_code = {
            "incomplete": "model_stream_incomplete",
            "provider": "completion_provider",
            "billing_denied": "completion_billing_denied",
            "timeout": "model_stream_timeout",
            "context_overflow": "context_overflow",
            "output_type_unsupported": "completion_output_type_unsupported",
            "credential_unavailable": "model_credential_unavailable",
        }[outcome.failure.kind]
        error = core_protocol.ProtocolError(
            code=error_code,
            message=outcome.failure.message,
            retryable=outcome.failure.retryable,
            details=_failure_details(outcome.failure),
        )
        # Core replaces the input of a rejected request in the model context, so later
        # Turns do not send it again. Only a final 400 blames the request's content: a 404
        # or a 422 points at the configuration, and a retryable failure may succeed with
        # the same input. They keep `completion_provider` and are published as before.
        # The status comes from the failure, because details that are not an object do not
        # carry it. Core also omits each image from the model's last answer on, but only when
        # the provider named an image as the reason in the failure's details.
        if (
            outcome.failure.kind == "provider"
            and not outcome.failure.retryable
            and outcome.failure.status_code == http.HTTPStatus.BAD_REQUEST
        ):
            code = _IMAGE_REJECTED if _names_an_image(outcome.failure.details) else _REJECTED
            error = error.model_copy(update={"code": code})
        command = core_protocol.CompletionFailedEvent(action_id=action.action_id, error=error)
    return ActionExecutionResult(
        action_id=action.action_id,
        command=command,
        completion_events=completion_events,
        completion_history=completion_history,
        completion_history_mode=completion_history_mode,
        refused_image_limit=refused_image_limit(action.purpose, outcome),
    )


def publish_completion_failure(error: core_protocol.ProtocolError) -> core_protocol.ProtocolError:
    """Return `error` with the product code a failed model completion is published with.

    Core keeps the codes `completion_outcome_to_action_result` gives it, because it branches
    on `context_overflow`, `completion_rejected` and `completion_image_rejected`, which is
    published as `completion_rejected`. Any other error keeps its code, as
    `completion_billing_denied` and `completion_output_type_unsupported` do.
    """

    match error.code:
        case "completion_image_rejected":
            code = _REJECTED
        case "completion_provider":
            code = _provider_failure_code(error)
        case "model_stream_incomplete":
            code = _failed_code(error)
        case "model_stream_timeout":
            code = "completion_timed_out"
        case "context_overflow":
            code = "completion_context_too_large"
        case _:
            return error
    return error.model_copy(update={"code": code})


_REJECTED = "completion_rejected"
_IMAGE_REJECTED = "completion_image_rejected"

# The quota service names the caller's own rate limit this way; other 429s mean no model capacity.
CALLER_RATE_LIMITED_REASON = "rate_limited"

# The Mistral API gateway names a file of the request it cannot load this way, such as an image
# whose data is not valid. Images are the only files the Mistral adapter sends
# (`completion/providers/mistral.py`).
_FILE_REJECTED_REASON = "invalid_request_file"


def _names_an_image(details: JsonValue) -> bool:
    return isinstance(details, dict) and details.get("reason") == _FILE_REJECTED_REASON


def _provider_failure_code(error: core_protocol.ProtocolError) -> str:
    details = error.details if isinstance(error.details, dict) else {}
    status_code = details.get("status_code")
    if not isinstance(status_code, int):
        return _failed_code(error)
    if details.get("reason") == REPEATED_PROVIDER_ERROR_REASON:
        return "completion_repeated_provider_error"
    if status_code == http.HTTPStatus.REQUEST_TIMEOUT:
        return "completion_timed_out"
    if status_code == http.HTTPStatus.TOO_MANY_REQUESTS:
        if details.get("reason") == CALLER_RATE_LIMITED_REASON:
            return "completion_rate_limited"
        return "completion_unavailable"
    if status_code in (http.HTTPStatus.UNAUTHORIZED, http.HTTPStatus.FORBIDDEN):
        return "completion_unauthorized"
    if _is_rejected_status(status_code):
        return _REJECTED
    return "completion_unavailable"


def _is_rejected_status(status_code: int | None) -> bool:
    """Whether the provider refused the request itself, so sending it again fails again."""
    return (
        status_code is not None
        and 400 <= status_code < 500
        and status_code
        not in (
            http.HTTPStatus.UNAUTHORIZED,
            http.HTTPStatus.FORBIDDEN,
            http.HTTPStatus.REQUEST_TIMEOUT,
            http.HTTPStatus.CONFLICT,
            http.HTTPStatus.TOO_MANY_REQUESTS,
        )
    )


def _failed_code(error: core_protocol.ProtocolError) -> str:
    return "completion_failed" if error.retryable else "completion_failed_permanently"


def budget_stop_to_action_result(
    action: core_protocol.LLMCallAction, stop: CompletionBudgetStop
) -> ActionExecutionResult:
    """End a model call the Session Tree's budget no longer admits, before it starts.

    An ``interrupt`` stop interrupts the call's Turn with the cause ``budget_limit`` and the
    stop's reason, and a ``fail`` stop
    fails it with the stop's reason as its code. A call outside any Turn, such as a manual
    compaction, fails with that code either way.
    """
    error = core_protocol.ProtocolError(
        code=stop.reason,
        message=stop.reason.replace("_", " ").capitalize(),
        retryable=False,
        details=None,
    )
    turn_id = action.turn_id
    if turn_id is None:
        return ActionExecutionResult(
            action_id=action.action_id,
            command=core_protocol.CompletionFailedEvent(action_id=action.action_id, error=error),
        )
    if stop.ends_turn == "fail":
        return ActionExecutionResult(
            action_id=action.action_id,
            command=core_protocol.FailTurnEvent(
                expected_turn_id=turn_id, action_id=action.action_id, error=error
            ),
        )
    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.InterruptEvent(expected_turn_id=turn_id, reason=stop.reason),
        interruption_cause=BUDGET_LIMIT_CAUSE,
    )


__all__ = [
    "HistoryPlanningMode",
    "budget_stop_to_action_result",
    "build_pending_action",
    "build_pending_actions",
    "completion_outcome_to_action_result",
    "publish_completion_failure",
    "tool_call_revisions",
]
