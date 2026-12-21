"""Execute Core-selected Harness Hook bindings as ordered Runtime pipelines."""

import copy
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Literal, Protocol, assert_never

from pydantic import JsonValue

from ...app_server.session.models.configuration import ToolAnnotations
from ...core import protocol as core_protocol
from ..content import web_images_as_links
from ..image_sources import image_source_uri, strip_image_sources, web_image_uri
from ..logging import failure_error_type, get_logger
from ..session.actions.models import ActionExecutionResult
from ..session.hook_runs import HookRun, HookRunOutcome
from .handlers import BoundCapabilityHandler
from .models import (
    CapabilityInvocation,
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    HookExecutionRoute,
    HookNotRun,
    PostAgentTurnHookAccept,
    PostAgentTurnHookInvocation,
    PostAgentTurnHookReject,
    PostAgentTurnHookRetry,
    PostCompactionHookContinue,
    PostCompactionHookInvocation,
    PostLlmCallHookAccept,
    PostLlmCallHookInvocation,
    PostLlmCallHookReject,
    PostLlmCallHookRetry,
    PostToolCallHookContinue,
    PostToolCallHookInvocation,
    PreAgentTurnHookContinue,
    PreAgentTurnHookInvocation,
    PreAgentTurnHookSkip,
    PreLlmCallHookContinue,
    PreLlmCallHookInvocation,
    PreLlmCallHookSkip,
    PreToolCallHookContinue,
    PreToolCallHookInvocation,
    PreToolCallHookSkip,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
)

logger = get_logger(__name__)

_REASON_MAX_CHARS = 2000

# A tool-call Hook failure becomes the tool result that the model reads. The Hook's own error text
# can contain credentials, so the model gets one of these fixed messages and the full text goes to
# the Runtime log.
_TOOL_HOOK_FAILURE_MESSAGES: Mapping[str, str] = {
    "pre_tool_call": "Hook {hook!r} failed before the tool ran. The tool did not run.",
    "post_tool_call": "Hook {hook!r} failed after the tool ran. The tool result is not available.",
}


class HookBindingResolver(Protocol):
    def resolve_hook(
        self,
        revision: int,
        hook_id: str,
    ) -> tuple[HookExecutionRoute, BoundCapabilityHandler] | None: ...


@dataclass
class HookRunLog:
    """The runs of the Hooks that have ended so far, across the Hook Actions it is passed to.

    Each run is in it as soon as its Hook ends, and an Action that ends puts its runs as it
    returns them, so a reader that cannot wait for the Action, such as an app's call past its
    limit whose Hook holds its cancel, still reads every Hook that ended.
    """

    _settled: list[HookRun] = field(default_factory=list)
    # The runs of the Action still running, which `_HookRuns` appends to as each Hook ends.
    _running: list[HookRun] = field(default_factory=list)

    @property
    def runs(self) -> list[HookRun]:
        return [*self._settled, *self._running]

    def _start(self, running: list[HookRun]) -> None:
        self._running = running

    def _end(self, runs: list[HookRun]) -> None:
        # The Action's runs as it returns them: a failed Action's error is on its last run.
        self._settled.extend(runs)
        self._running = []


async def execute_hook_action(
    action: core_protocol.HookCallAction,
    *,
    capability_revision: int,
    bindings: HookBindingResolver,
    session_inputs: Mapping[str, JsonValue] | None = None,
    tool_annotations: ToolAnnotations | None = None,
    clock: Callable[[], int],
    run_log: HookRunLog | None = None,
) -> ActionExecutionResult:
    """Run exactly the ordered binding IDs selected by Core, and report each Hook that ran.

    ``tool_annotations``: the hints of the tool a tool-call Hook runs for, which its
    invocation carries; None when the tool declares none.

    ``clock`` gives the time in Unix milliseconds, to time each Hook.

    ``run_log`` gets each Hook's run as it ends, and the Action's runs as it returns them. A
    cancel that stops the Action leaves it the runs of the Hooks that ended; the Hook the cancel
    stopped has no run.
    """

    runs = _HookRuns(action, clock)
    if run_log is not None:
        # Live: a cancel that stops the Action leaves the runs of the Hooks that ended in it.
        run_log._start(runs._runs)
    result = await _run_pipeline(
        action, capability_revision, bindings, session_inputs, tool_annotations, runs
    )
    hook_runs = runs.settle(result.command)
    if run_log is not None:
        run_log._end(hook_runs)
    return result.model_copy(update={"hook_runs": hook_runs})


async def _run_pipeline(
    action: core_protocol.HookCallAction,
    capability_revision: int,
    bindings: HookBindingResolver,
    session_inputs: Mapping[str, JsonValue] | None,
    tool_annotations: ToolAnnotations | None,
    runs: "_HookRuns",
) -> ActionExecutionResult:
    selected = _resolve_selected_bindings(action, capability_revision, bindings)
    if isinstance(selected, ActionExecutionResult):
        return selected

    if isinstance(action, core_protocol.PreAgentTurnHookAction):
        user_content = action.input.user_content
        skip_reason: list[core_protocol.ContentBlock] | None = None
        for route, handler in selected:
            result = await runs.invoke(
                route,
                handler,
                PreAgentTurnHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                    user_content=user_content,
                    input_kind=action.input.input_kind,
                    context_messages=action.input.context_messages,
                ),
                session_inputs,
            )
            failure = _expected_failure(action, result)
            if failure is not None:
                return failure
            if isinstance(result, PreAgentTurnHookSkip):
                skip_reason = result.reason
                break
            if not isinstance(result, PreAgentTurnHookContinue):
                return _contract_failure(action, route, result)
            if action.input.input_kind == "user" and not result.user_content:
                return _hook_failure(
                    action,
                    code="capability_contract_error",
                    message=(
                        f"Harness Hook {route.hook_id!r} returned no content for the user's "
                        "message; a user turn needs at least one block"
                    ),
                )
            user_content = result.user_content
        output: core_protocol.PreAgentTurnContinue | core_protocol.HookSkip
        output = (
            core_protocol.PreAgentTurnContinue(user_content=user_content)
            if skip_reason is None
            else core_protocol.HookSkip(reason=skip_reason)
        )
        result = core_protocol.PreAgentTurnHookResult(output=output)
    elif isinstance(action, core_protocol.PreLlmCallHookAction):
        skip_reason: list[core_protocol.ContentBlock] | None = None
        for route, handler in selected:
            handler_result = await runs.invoke(
                route,
                handler,
                PreLlmCallHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                ),
                session_inputs,
            )
            failure = _expected_failure(action, handler_result)
            if failure is not None:
                return failure
            if isinstance(handler_result, PreLlmCallHookSkip):
                skip_reason = handler_result.reason
                break
            if not isinstance(handler_result, PreLlmCallHookContinue):
                return _contract_failure(action, route, handler_result)
        pre_llm_output: core_protocol.HookContinue | core_protocol.HookSkip
        pre_llm_output = (
            core_protocol.HookContinue()
            if skip_reason is None
            else core_protocol.HookSkip(reason=skip_reason)
        )
        result = core_protocol.PreLlmCallHookResult(output=pre_llm_output)
    elif isinstance(action, core_protocol.PostCompactionHookAction):
        additions: list[str | None] = []
        for route, handler in selected:
            handler_result = await runs.invoke(
                route,
                handler,
                PostCompactionHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                    input=action.input,
                ),
                session_inputs,
            )
            failure = _expected_failure(action, handler_result)
            if failure is not None:
                return failure
            if not isinstance(handler_result, PostCompactionHookContinue):
                return _contract_failure(action, route, handler_result)
            additions.append(handler_result.additional_context)
        result = core_protocol.PostCompactionHookResult(
            output=core_protocol.PostCompactionContinue(additions=additions)
        )
    elif isinstance(action, core_protocol.PostLlmCallHookAction):
        completion_output: core_protocol.CompletionHookOutput = core_protocol.CompletionHookAccept(
            acceptance=core_protocol.AcceptCandidate()
        )
        for route, handler in selected:
            handler_result = await runs.invoke(
                route,
                handler,
                PostLlmCallHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                    candidate=action.input.candidate,
                    context=action.input.context,
                ),
                session_inputs,
            )
            failure = _expected_failure(action, handler_result)
            if failure is not None:
                return failure
            if isinstance(handler_result, PostLlmCallHookAccept):
                completion_output = core_protocol.CompletionHookAccept(
                    acceptance=handler_result.acceptance
                )
                continue
            if isinstance(handler_result, PostLlmCallHookRetry):
                completion_output = core_protocol.CompletionHookRetry(
                    feedback=handler_result.feedback
                )
                break
            if isinstance(handler_result, PostLlmCallHookReject):
                completion_output = core_protocol.CompletionHookReject(reason=handler_result.reason)
                break
            return _contract_failure(action, route, handler_result)
        result = core_protocol.PostLlmCallHookResult(output=completion_output)
    elif isinstance(action, core_protocol.PostAgentTurnHookAction):
        completion_output = core_protocol.CompletionHookAccept(
            acceptance=core_protocol.AcceptCandidate()
        )
        for route, handler in selected:
            handler_result = await runs.invoke(
                route,
                handler,
                PostAgentTurnHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                    candidate=action.input.candidate,
                    context=action.input.context,
                ),
                session_inputs,
            )
            failure = _expected_failure(action, handler_result)
            if failure is not None:
                return failure
            if isinstance(handler_result, PostAgentTurnHookAccept):
                completion_output = core_protocol.CompletionHookAccept(
                    acceptance=handler_result.acceptance
                )
                continue
            if isinstance(handler_result, PostAgentTurnHookRetry):
                completion_output = core_protocol.CompletionHookRetry(
                    feedback=handler_result.feedback
                )
                break
            if isinstance(handler_result, PostAgentTurnHookReject):
                completion_output = core_protocol.CompletionHookReject(reason=handler_result.reason)
                break
            return _contract_failure(action, route, handler_result)
        result = core_protocol.PostAgentTurnHookResult(output=completion_output)
    elif isinstance(action, core_protocol.PreToolCallHookAction):
        effective_arguments = action.input.tool_call.call.arguments
        skip_reason = None
        for route, handler in selected:
            handler_result = await runs.invoke(
                route,
                handler,
                PreToolCallHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                    tool_call=_with_tool_arguments(
                        action.input.tool_call,
                        effective_arguments,
                    ),
                    tool_annotations=tool_annotations,
                ),
                session_inputs,
            )
            failure = _tool_hook_failure(action, route, handler_result)
            if failure is not None:
                return failure
            if isinstance(handler_result, PreToolCallHookSkip):
                skip_reason = handler_result.reason
                break
            if not isinstance(handler_result, PreToolCallHookContinue):
                return _contract_failure(action, route, handler_result)
            effective_arguments = handler_result.effective_arguments
        pre_tool_output: core_protocol.PreToolCallContinue | core_protocol.HookSkip
        pre_tool_output = (
            core_protocol.PreToolCallContinue(effective_arguments=effective_arguments)
            if skip_reason is None
            else core_protocol.HookSkip(reason=skip_reason)
        )
        result = core_protocol.PreToolCallHookResult(output=pre_tool_output)
    elif isinstance(action, core_protocol.PostToolCallHookAction):
        tool_result = action.input.tool_result
        for route, handler in selected:
            handler_result = await runs.invoke(
                route,
                handler,
                PostToolCallHookInvocation(
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.hook_id,
                    tool_call=action.input.tool_call,
                    tool_result=tool_result,
                    duration_ms=action.input.duration_ms,
                    tool_annotations=tool_annotations,
                ),
                session_inputs,
            )
            failure = _tool_hook_failure(action, route, handler_result)
            if failure is not None:
                return failure
            if not isinstance(handler_result, PostToolCallHookContinue):
                return _contract_failure(action, route, handler_result)
            tool_result = handler_result.tool_result
        result = core_protocol.PostToolCallHookResult(
            output=core_protocol.PostToolCallOutput(tool_result=tool_result)
        )
    else:
        raise AssertionError(f"unsupported Harness Hook Action: {action!r}")

    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.HookCompletedEvent(
            action_id=action.action_id,
            result=result,
        ),
    )


class _HookRuns:
    """The Hooks one Hook Action ran, in order, each with its outcome."""

    def __init__(self, action: core_protocol.HookCallAction, clock: Callable[[], int]) -> None:
        self._action = action
        self._clock = clock
        self._runs: list[HookRun] = []

    async def invoke(
        self,
        route: HookExecutionRoute,
        handler: BoundCapabilityHandler,
        invocation: CapabilityInvocation,
        session_inputs: Mapping[str, JsonValue] | None,
    ) -> CapabilityInvocationResult:
        started_at = self._clock()
        result = await _invoke_hook(route, handler, invocation, session_inputs)
        if isinstance(result, HookNotRun):
            return result
        outcome, reason, error = _run_outcome(result)
        self._runs.append(
            HookRun(
                hook_id=route.hook_id,
                point=self._action.hook,
                turn_id=self._action.turn_id,
                outcome=outcome,
                reason=reason,
                error=error,
                tool_call_id=hook_tool_call_id(self._action),
                duration_ms=max(0, self._clock() - started_at),
            )
        )
        return result

    def settle(self, command: core_protocol.Event) -> list[HookRun]:
        """The runs, with a failed Action's error on the Hook that failed it, or as its own run."""

        if not isinstance(command, core_protocol.HookFailedEvent):
            return list(self._runs)
        if not self._runs:
            return [
                HookRun(
                    hook_id=None,
                    point=self._action.hook,
                    turn_id=self._action.turn_id,
                    outcome="failed",
                    error=_capped(command.error),
                    tool_call_id=hook_tool_call_id(self._action),
                )
            ]
        last = self._runs[-1].model_copy(
            update={"outcome": "failed", "error": _capped(command.error)}
        )
        return [*self._runs[:-1], last]


def _run_outcome(
    result: CapabilityInvocationResult,
) -> tuple[HookRunOutcome, str | None, core_protocol.ProtocolError | None]:
    match result:
        case (
            PreAgentTurnHookContinue()
            | PreLlmCallHookContinue()
            | PostCompactionHookContinue()
            | PreToolCallHookContinue()
            | PostToolCallHookContinue()
        ):
            return "continue", None, None
        case PostLlmCallHookAccept() | PostAgentTurnHookAccept():
            return "accept", None, None
        case PreAgentTurnHookSkip() | PreLlmCallHookSkip() | PreToolCallHookSkip():
            return "skip", _reason_text(result.reason), None
        case PostLlmCallHookRetry() | PostAgentTurnHookRetry():
            return "retry", None, None
        case PostLlmCallHookReject() | PostAgentTurnHookReject():
            return "reject", _reason_text(result.reason), None
        case (
            CapabilityInvocationFailed()
            | ProvidedToolInvocationSucceeded()
            | ProvidedToolInvocationFailed()
        ):
            return "failed", None, None
        case _:
            assert_never(result)


def _reason_text(content: list[core_protocol.ContentBlock]) -> str | None:
    text = "\n".join(
        block.text for block in content if isinstance(block, core_protocol.TextContentBlock)
    )
    return _clipped(text) or None


def _capped(error: core_protocol.ProtocolError) -> core_protocol.ProtocolError:
    return error.model_copy(update={"message": _clipped(error.message)})


def _clipped(text: str) -> str:
    if len(text) <= _REASON_MAX_CHARS:
        return text
    return text[: _REASON_MAX_CHARS - 1] + "…"


def hook_tool_call_id(action: core_protocol.HookCallAction) -> str | None:
    if isinstance(
        action, core_protocol.PreToolCallHookAction | core_protocol.PostToolCallHookAction
    ):
        return action.input.tool_call.call_id
    return None


def _resolve_selected_bindings(
    action: core_protocol.HookCallAction,
    capability_revision: int,
    bindings: HookBindingResolver,
) -> list[tuple[HookExecutionRoute, BoundCapabilityHandler]] | ActionExecutionResult:
    selected: list[tuple[HookExecutionRoute, BoundCapabilityHandler]] = []
    seen: set[str] = set()
    previous_order = -1
    for hook_id in action.hook_binding_ids:
        if hook_id in seen:
            return _hook_failure(
                action,
                code="hook_pipeline_invalid",
                message=f"Core selected duplicate Hook binding {hook_id!r}",
            )
        seen.add(hook_id)
        resolved = bindings.resolve_hook(capability_revision, hook_id)
        if resolved is None:
            return _hook_failure(
                action,
                code="capability_unavailable",
                message=(
                    f"No live Hook binding {hook_id!r} is installed at capability "
                    f"revision {capability_revision}"
                ),
            )
        route, handler = resolved
        if route.point != action.hook:
            return _hook_failure(
                action,
                code="hook_pipeline_invalid",
                message=(f"Hook binding {hook_id!r} belongs to {route.point}, not {action.hook}"),
            )
        if route.order <= previous_order:
            return _hook_failure(
                action,
                code="hook_pipeline_invalid",
                message="Core selected Hook bindings out of pipeline order",
            )
        previous_order = route.order
        selected.append((route, handler))
    return selected


def _expected_failure(
    action: core_protocol.HookCallAction,
    result: object,
) -> ActionExecutionResult | None:
    if not isinstance(result, CapabilityInvocationFailed):
        return None
    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.HookFailedEvent(
            action_id=action.action_id,
            error=result.error,
        ),
    )


def _tool_hook_failure(
    action: core_protocol.PreToolCallHookAction | core_protocol.PostToolCallHookAction,
    route: HookExecutionRoute,
    result: object,
) -> ActionExecutionResult | None:
    if not isinstance(result, CapabilityInvocationFailed):
        return None
    logger.warning(
        "tool_hook_failed",
        hook=route.hook_id,
        hook_point=action.hook,
        action_id=action.action_id,
        error_code=result.error.code,
        error_type=failure_error_type(result.error),
        error=result.error.message,
    )
    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.HookFailedEvent(
            action_id=action.action_id,
            error=core_protocol.ProtocolError(
                code=result.error.code,
                message=_TOOL_HOOK_FAILURE_MESSAGES[action.hook].format(hook=route.hook_id),
                retryable=False,
                details={"hook": route.hook_id},
            ),
        ),
    )


def _with_injected_session_inputs(
    invocation: CapabilityInvocation,
    route: HookExecutionRoute,
    session_inputs: Mapping[str, JsonValue] | None,
) -> CapabilityInvocation:
    """Attach exactly this Hook's declared Session inputs to its invocation."""

    if not route.required_session_input_ids:
        return invocation
    if session_inputs is None:
        raise ValueError(
            f"Harness Hook {route.hook_id!r} declares Session inputs "
            f"{route.required_session_input_ids!r} but the runtime has no "
            "session inputs configured"
        )
    missing = [
        input_id for input_id in route.required_session_input_ids if input_id not in session_inputs
    ]
    if missing:
        raise ValueError(f"Hook {route.hook_id!r} missing: " + ", ".join(sorted(missing)))
    return invocation.model_copy(
        update={
            # Each invocation receives an owned copy so a handler mutating
            # nested values can never corrupt committed Session inputs.
            "injected_session_inputs": copy.deepcopy(
                {
                    input_id: session_inputs[input_id]
                    for input_id in route.required_session_input_ids
                }
            ),
        }
    )


async def _invoke_hook(
    route: HookExecutionRoute,
    handler: BoundCapabilityHandler,
    invocation: CapabilityInvocation,
    session_inputs: Mapping[str, JsonValue] | None,
) -> CapabilityInvocationResult:
    try:
        enriched = _with_injected_session_inputs(invocation, route, session_inputs)
        result = await handler.invoke(enriched)
    except Exception as error:  # noqa: BLE001
        return CapabilityInvocationFailed(
            error=core_protocol.ProtocolError(
                code="hook_execution_failed",
                message=f"Harness Hook {route.hook_id!r} failed: {error}",
                retryable=False,
                details={"error_type": type(error).__name__},
            )
        )
    return _with_shown_image_sources_only(route, invocation, result)


def _with_shown_image_sources_only(
    route: HookExecutionRoute,
    invocation: CapabilityInvocation,
    result: CapabilityInvocationResult,
) -> CapabilityInvocationResult:
    """``result`` with a source key only on images the Hook's invocation showed, or a failure.

    A Hook, authored or a client's, reads Runtime content, so its answer can hold a source image:
    it keeps one it hands back exactly as it received it, and loses the source key on any other,
    since only the Runtime's own producers name one. A web image is kept too: its URL names no
    bytes the platform holds, and a Hook that builds Session content makes one from any image
    URL. In content that ends the Turn as its reply (a replacement, a skip, a reject) it becomes
    its link, since Core keeps source images out of a Turn's reply. An image left with no data
    then holds no image: the Hook fails rather than send a provider an empty image.
    """

    content = _result_content(result)
    if content is None:
        return result
    shown = {
        _image_key(block)
        for block in _invocation_content(invocation)
        if isinstance(block, core_protocol.ImageContentBlock) and image_source_uri(block)
    }
    kept = [_shown_or_stripped(block, shown) for block in content]
    if _HOOK_RESULT_CONTENT[type(result)].destination == "turn_reply":
        kept = web_images_as_links(kept)
    if any(
        isinstance(block, core_protocol.ImageContentBlock)
        and not block.data
        and image_source_uri(block) is None
        for block in kept
    ):
        return CapabilityInvocationFailed(
            error=core_protocol.ProtocolError(
                code="capability_contract_error",
                message=(
                    f"Harness Hook {route.hook_id!r} returned an image with no data. A Hook "
                    "hands back an image that names its source only exactly as it received it"
                ),
                retryable=False,
                details=None,
            )
        )
    return _with_result_content(result, kept)


def _shown_or_stripped(
    block: core_protocol.ContentBlock, shown: set[str]
) -> core_protocol.ContentBlock:
    """``block``, or without its source key if it is an image neither among the ``shown`` keys
    nor a web image.

    Only a source image, which holds no data, is keyed: an inline image is never serialized.
    """

    if not isinstance(block, core_protocol.ImageContentBlock):
        return block
    if web_image_uri(block) is not None:
        return block
    if image_source_uri(block) is not None and _image_key(block) in shown:
        return block
    return strip_image_sources([block])[0]


def _image_key(image: core_protocol.ImageContentBlock) -> str:
    """``image`` in canonical JSON, so the order of its ``_meta`` keys does not matter."""

    return json.dumps(
        image.model_dump(mode="json", by_alias=True, exclude_none=True), sort_keys=True
    )


def _invocation_content(invocation: CapabilityInvocation) -> list[core_protocol.ContentBlock]:
    """The content a Hook's invocation shows it that can hold a source image."""

    if isinstance(invocation, PreAgentTurnHookInvocation):
        return [
            *invocation.user_content,
            *(block for context in invocation.context_messages for block in context.content),
        ]
    if isinstance(invocation, PostToolCallHookInvocation):
        return invocation.tool_result.content
    # Other Hooks see no user or tool content: a model's candidate never names a source image.
    return []


@dataclass(frozen=True)
class _HookContent:
    """Where a Hook result holds content, and where Core puts it."""

    holder: str | None
    """The result's field that holds the content's model, or ``None`` for the result itself."""
    field: str
    """The holder's field that is the content."""
    destination: Literal["turn_input", "tool_result", "turn_reply"]
    """A message the model reads next, a tool's result, or the Turn's reply. Core keeps source
    images out of the Turn's reply: the assistant content it stores and its outcome."""


# Each Hook result that holds content. A result type missing here hands the Turn no content, or,
# for a Hook not run (an exact-type lookup misses its subclass), what the Hook was shown or text
# the Runtime wrote, never a Hook's image.
_HOOK_RESULT_CONTENT: Mapping[type, _HookContent] = {
    PreAgentTurnHookContinue: _HookContent(None, "user_content", "turn_input"),
    PreAgentTurnHookSkip: _HookContent(None, "reason", "turn_reply"),
    PreLlmCallHookSkip: _HookContent(None, "reason", "turn_reply"),
    PostLlmCallHookAccept: _HookContent("acceptance", "content", "turn_reply"),
    PostLlmCallHookRetry: _HookContent(None, "feedback", "turn_input"),
    PostLlmCallHookReject: _HookContent(None, "reason", "turn_reply"),
    PostAgentTurnHookAccept: _HookContent("acceptance", "content", "turn_reply"),
    PostAgentTurnHookRetry: _HookContent(None, "feedback", "turn_input"),
    PostAgentTurnHookReject: _HookContent(None, "reason", "turn_reply"),
    PreToolCallHookSkip: _HookContent(None, "reason", "tool_result"),
    PostToolCallHookContinue: _HookContent("tool_result", "content", "tool_result"),
}


def _result_content(result: CapabilityInvocationResult) -> list[core_protocol.ContentBlock] | None:
    """The content a Hook result hands to the Turn, or ``None`` for a result that has none."""

    slot = _HOOK_RESULT_CONTENT.get(type(result))
    if slot is None:
        return None
    holder = result if slot.holder is None else getattr(result, slot.holder)
    if isinstance(holder, core_protocol.AcceptCandidate):
        # The Hook accepts the model's own reply: it hands the Turn no content.
        return None
    return getattr(holder, slot.field)


def _with_result_content(
    result: CapabilityInvocationResult, content: list[core_protocol.ContentBlock]
) -> CapabilityInvocationResult:
    slot = _HOOK_RESULT_CONTENT[type(result)]
    if slot.holder is None:
        return result.model_copy(update={slot.field: content})
    holder = getattr(result, slot.holder).model_copy(update={slot.field: content})
    return result.model_copy(update={slot.holder: holder})


def _contract_failure(
    action: core_protocol.HookCallAction,
    route: HookExecutionRoute,
    result: object,
) -> ActionExecutionResult:
    return _hook_failure(
        action,
        code="capability_contract_error",
        message=(
            f"Harness Hook {route.hook_id!r} returned unsupported result "
            f"{type(result).__name__} for {action.hook}"
        ),
    )


def _hook_failure(
    action: core_protocol.HookCallAction,
    *,
    code: str,
    message: str,
) -> ActionExecutionResult:
    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.HookFailedEvent(
            action_id=action.action_id,
            error=core_protocol.ProtocolError(
                code=code,
                message=message,
                retryable=False,
                details=None,
            ),
        ),
    )


def _with_tool_arguments(
    tool_call: core_protocol.HookToolCall,
    arguments: dict[str, JsonValue],
) -> core_protocol.HookToolCall:
    call = tool_call.call.model_copy(update={"arguments": arguments})
    return tool_call.model_copy(update={"call": call})


__all__ = ["HookBindingResolver", "HookRunLog", "execute_hook_action"]
