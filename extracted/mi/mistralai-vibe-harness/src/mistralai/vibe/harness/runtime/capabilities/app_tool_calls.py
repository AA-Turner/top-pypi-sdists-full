"""Which tools an MCP App's View may call outside the model's turns.

A View is a plugin's user interface: a user action in it calls one of its plugin's tools through
the Session, as ``session.call_tool`` does. Only a tool of a plugin's MCP server whose
``_meta.ui.visibility`` includes ``app`` may be called that way; the default visibility,
``["model", "app"]``, includes it. Experimental.

An app's call runs the agent's ``pre_tool_call`` and ``post_tool_call`` guardrails and Hooks that
match the tool, in their order, as a model's call of it does: a Hook may change its arguments,
skip it or change its result.
"""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Any, Literal, NamedTuple

# Imported at module level so the module is also safe in a sandboxed workflow.
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from pydantic import JsonValue

from ...app_server.session.models.configuration import ToolAnnotations
from ...app_server.session.procedures.session import ToolCallResponse
from ...app_server.session.transport import (
    TOOL_CALL_NEEDS_APPROVAL,
    TOOL_CALL_REFUSED,
    SessionToolCallRejectedCode,
)
from ...core import (
    hook_failure_tool_result,
    post_tool_call_result_inconsistency,
    skipped_tool_result,
)
from ...core import protocol as core_protocol
from ..logging import get_logger, replaying
from ..session.hook_runs import HookRun
from ..task_ownership import wait_or_cancel
from .callables import pass_hook_notice_sink
from .hooks import HookBindingResolver, HookRunLog, execute_hook_action
from .mcp_annotations import MCP_TOOL_APP_VISIBILITY, parse_mcp_tool_ui_metadata
from .models import (
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    HookNotice,
    JsonSchema,
    McpStdioSourceConfiguration,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
    SessionMaterialization,
)
from .tool_start_up import APP_TOOL_CALL_PROGRESS, AppToolCallProgress, AppToolCallStage

if TYPE_CHECKING:
    from opentelemetry.metrics import Counter as OtelCounter

logger = get_logger(__name__)

_METER_NAME = "mistralai.vibe.harness"

APP_TOOL_CALLS_TIMED_OUT_METRIC = "agents_platform.agent_runtime.app_tool_call.timed_out.total"


@cache
def _timed_out_counter() -> "OtelCounter | None":
    if _otel_metrics is None:
        return None
    return _otel_metrics.get_meter(_METER_NAME).create_counter(
        APP_TOOL_CALLS_TIMED_OUT_METRIC,
        unit="{call}",
        description=(
            "App's tool calls (session.call_tool) cancelled at their limit and answered with "
            "tool_timeout, by how far they got: stage before_tool or starting with outcome "
            "not_run, the tool's request had not gone out; stage running with outcome unknown, "
            "the tool may have run; stage returned with outcome ran, a post_tool_call Hook held "
            "the call."
        ),
    )


@dataclass(frozen=True, slots=True)
class AppToolCallPolicy:
    """Operator-owned limit of an app's tool call (ADR 0044), fixed per Runtime instance.

    An operator's setting, as `TurnExecutionPolicy` is: a host composition and the Agents SDK's
    `build_workflow` take it, the Agents SDK does not export it, and the Session API does not carry
    it. `SessionRuntime.call_tool` applies it on every host: a call, its Hooks
    included, that has not ended within `timeout_seconds` is cancelled and answers a
    ``tool_timeout`` failure, which its history entry carries too.
    """

    timeout_seconds: float = 15.0
    """How long an app's call, its Hooks included, may run before it is cancelled. 15 seconds by
    default.

    A Workflow host's caller waits 20 seconds for the call's answer, and that wait also covers
    delivering the call and recording its history entry: past it, the caller hears that the
    outcome is unknown, though the call ran. With 15 seconds, the answer normally comes within
    about 15 seconds plus the entry's recording. The limit starts when the Session's handler runs
    and does not bound the recording, which waits for the Session's input and publishes the
    entry's event: a busy Session can still answer after 20 seconds. In a Workflow, each app's
    call starts a durable timer, two events in its history. The local host takes the same limit,
    so an app's call ends the same way wherever its Session runs.
    """

    cancel_grace_seconds: float = 2.0
    """How long a call past its limit waits, once cancelled, for the call to end before it
    answers. 2 seconds by default.

    In a Workflow, a cancelled activity ends the call at once. Code that runs in the Runtime's own
    process, such as a local Hook or tool, may first run its own clean-up: the call answers once
    this wait is over even if that clean-up still runs, so the answer comes at most
    `timeout_seconds` plus this wait after the call started, plus the entry's recording. Until
    that clean-up ends, the Session counts it as work, so it is not idle and cannot be rewound.
    It no longer holds the Session's tools, though: once the call's entry is written, a plugins
    change may stop the MCP server the clean-up still runs on. Closing the Runtime waits for it
    for at most `timeout_seconds` more, and disposing of the Session cancels it again first.
    """

    def __post_init__(self) -> None:
        if not self.timeout_seconds > 0:
            raise ValueError("An app's tool call limit must be positive")
        if not self.cancel_grace_seconds > 0:
            # A Workflow would wait on a zero-length durable timer, which nothing tests.
            raise ValueError("An app's tool call cancel grace must be positive")


DEFAULT_APP_TOOL_CALL_POLICY = AppToolCallPolicy()


class AppToolCallStop(NamedTuple):
    """What a call stopped by its limit or its caller's cancel did, as told from where it was."""

    outcome: Literal["not_run", "unknown", "ran"]
    """``not_run`` when the tool's request never went out, ``unknown`` while the tool ran, and
    ``ran`` once it had returned."""

    message_tail: str
    """The end of the message, after "...was cancelled"."""

    def failure(self, code: str, message: str) -> core_protocol.ToolFailureResult:
        """The call's failure, with ``code`` and ``message``, for its answer and its entry.

        The message alone tells the outcomes apart: no reader of the answer or the history entry
        gets the error's details.
        """

        return core_protocol.ToolFailureResult(
            content=[core_protocol.TextContentBlock(text=message)],
            error=core_protocol.ProtocolError(
                code=code,
                message=message,
                # A tool whose request never went out can be called again as it is.
                retryable=self.outcome == "not_run",
            ),
        )


def app_tool_call_stop(stage: AppToolCallStage | None) -> AppToolCallStop:
    """What a call cancelled at ``stage`` did: one wording for a timeout and a caller's cancel."""

    match stage:
        case "before_tool" | None:
            return AppToolCallStop(outcome="not_run", message_tail=" before the tool ran.")
        case "starting":
            return AppToolCallStop(
                outcome="not_run",
                message_tail=(
                    " before the tool ran, while its sandbox or server was still starting."
                ),
            )
        case "running":
            return AppToolCallStop(
                outcome="unknown",
                message_tail=(
                    ": the tool may have run, and may still finish on its server. Its result is "
                    "not known."
                ),
            )
        case "returned":
            return AppToolCallStop(
                outcome="ran",
                message_tail=(
                    ": the tool ran, but its post_tool_call hook did not end, so its result is "
                    "not returned."
                ),
            )


class LimitedAppToolCall:
    """One app's call, run as its own task under an `AppToolCallPolicy`.

    `run` returns what the call left, or past the limit a ``tool_timeout`` failure that says how
    far the call got. The call is waited for as its own task rather than under `asyncio.timeout`: in
    a Workflow, a cancelled activity raises `ActivityError`, which `asyncio.timeout` does not turn
    into `TimeoutError`, and which a Hook or an MCP tool returns as its failure.

    A Hook the limit stops is recorded as each Host ends it: in a Workflow its cancelled activity
    ends as a failure, so the entry carries a failed run of it; on the local Host the cancel stops
    it in place, and it leaves no run.
    """

    def __init__(
        self, policy: AppToolCallPolicy, *, tool: str, call_id: str, session_id: str
    ) -> None:
        self._policy = policy
        self._tool = tool
        self._call_id = call_id
        self._session_id = session_id
        self._progress = AppToolCallProgress()
        # Read as the call is cancelled: the cancel unwinds the Host's start-up mark.
        self._stage_at_cancel: AppToolCallStage | None = None
        self._task: asyncio.Future[AppToolCallRan] | None = None
        self._cancelled = False

    def tracked(
        self, invoke: Callable[[dict[str, JsonValue]], Awaitable[CapabilityInvocationResult]]
    ) -> Callable[[dict[str, JsonValue]], Awaitable[CapabilityInvocationResult]]:
        """``invoke``, the call's tool, marking when it runs and when it returned."""

        async def invoke_tracked(arguments: dict[str, JsonValue]) -> CapabilityInvocationResult:
            task = asyncio.current_task()
            if task is not None and task.cancelling():
                # A local Hook that caught the call's cancel and let the call go on: the call has
                # answered that the tool did not run, so it must not run.
                raise asyncio.CancelledError
            self._progress.stage = "running"
            invoked = await invoke(arguments)
            if task is not None and task.cancelling():
                # The limit or the caller cancelled the call while the tool ran. In a Workflow, the
                # cancelled tool's activity answers with a failure rather than the cancel: that
                # failure is not the tool's answer, and no `post_tool_call` Hook runs on it.
                raise asyncio.CancelledError
            self._progress.stage = "returned"
            return invoked

        return invoke_tracked

    @property
    def stop(self) -> AppToolCallStop:
        """What the call did, from where it was when it was cancelled, or is now."""

        return app_tool_call_stop(self._stage_at_cancel or self._progress.stage)

    @property
    def unfinished(self) -> "asyncio.Future[AppToolCallRan] | None":
        """The call, when it still runs after its cancel and the policy's grace: its clean-up."""

        task = self._task
        return task if task is not None and not task.done() else None

    def ended_result(self) -> "AppToolCallRan | None":
        """The call's own result when it ended on its own, before any cancel of it, else None.

        A caller's cancel can reach `run` just after the call ended: its result is known then.
        """

        task = self._task
        if task is None or self._cancelled or task.cancelled() or task.exception() is not None:
            return None
        return task.result()

    async def run(
        self, call: Coroutine[Any, Any, "AppToolCallRan"]
    ) -> "AppToolCallRan | core_protocol.ToolFailureResult":
        """Run ``call``; past the policy's limit, cancel it and return a ``tool_timeout`` failure.

        A cancel of the caller cancels the call too, and is raised. Either cancel waits for the
        call to end for at most the policy's grace: `unfinished` is then what still runs.
        """

        task = asyncio.ensure_future(self._in_progress(call))
        self._task = task

        def before_cancel(timed_out: bool) -> None:
            self._cancelled = True
            self._stage_at_cancel = self._progress.stage
            if timed_out:
                # Before the grace, so a caller's cancel during it does not hide the timeout.
                self._timed_out()

        # The limit and the grace are each a durable timer in a Workflow, where a cancelled
        # activity ends the call at once. The call then ends with the cancel, or with a Hook's
        # failure that the cancel made.
        ended = await wait_or_cancel(
            task,
            timeout=self._policy.timeout_seconds,
            grace=self._policy.cancel_grace_seconds,
            before_cancel=before_cancel,
        )
        if ended:
            return task.result()
        if not task.done():
            # The call's clean-up outlasted the grace: the Session counts it as work until it ends.
            logger.warning(
                "app_tool_call_cleanup_running",
                session_id=self._session_id,
                tool=self._tool,
                call_id=self._call_id,
                grace_seconds=self._policy.cancel_grace_seconds,
            )
        stop = self.stop
        return stop.failure(
            "tool_timeout",
            f"The app's call of {self._tool} did not end within "
            f"{self._policy.timeout_seconds:g} seconds, so it was cancelled{stop.message_tail}",
        )

    def _timed_out(self) -> None:
        stop = self.stop
        # The caller reads the failure, and the history the entry: this line and the counter are
        # what an operator sees of a Session whose app's calls run past the limit.
        logger.warning(
            "app_tool_call_timed_out",
            session_id=self._session_id,
            tool=self._tool,
            call_id=self._call_id,
            stage=self._stage_at_cancel,
            outcome=stop.outcome,
            limit_seconds=self._policy.timeout_seconds,
        )
        # Not on replay, as the log line; at least once, as a retried workflow task runs it again.
        if not replaying() and (counter := _timed_out_counter()) is not None:
            counter.add(1, {"stage": str(self._stage_at_cancel), "outcome": stop.outcome})

    async def _in_progress(self, call: Coroutine[Any, Any, "AppToolCallRan"]) -> "AppToolCallRan":
        # Set in the call's own task, whose context its Hooks and tool run in, and no other.
        APP_TOOL_CALL_PROGRESS.set(self._progress)
        return await call


class AppToolCallRefusedError(ValueError):
    """The Session refuses an app's tool call: it has no tool by that name that a View may call,
    or its permission policy denies the call. ``code`` says which refusal it is; each host answers
    it with ``SessionToolCallRejectedError`` and that code."""

    def __init__(
        self, message: str, *, code: SessionToolCallRejectedCode = TOOL_CALL_REFUSED
    ) -> None:
        super().__init__(message)
        self.code: SessionToolCallRejectedCode = code


class AppToolCallNeedsApprovalError(AppToolCallRefusedError):
    """The Session's permission policy asks before this call, which an app's call cannot wait for.

    A refusal like the others, so a caller that only knows ``AppToolCallRefusedError`` still refuses
    it, with the code ``tool_call_needs_approval``. A host that knows the code tells the user to ask
    for the action in the thread, where an approval can be given.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message, code=TOOL_CALL_NEEDS_APPROVAL)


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

    route = materialization.provided_tool_route(group_name, tool_name)
    listed = materialization.listed_mcp_tool(route.binding) if route is not None else None
    if listed is None:
        raise AppToolCallRefusedError(f"The Session has no tool {group_name}.{tool_name}")
    source, tool = listed
    if not isinstance(source, McpStdioSourceConfiguration) or source.plugin is None:
        raise AppToolCallRefusedError(f"{group_name}.{tool_name} is not a plugin's tool")
    if MCP_TOOL_APP_VISIBILITY not in parse_mcp_tool_ui_metadata(tool.meta).visibility:
        raise AppToolCallRefusedError(f"{group_name}.{tool_name} is not visible to an app")
    return tool.input_schema


@dataclass(frozen=True)
class AppToolCallPreHooksRan:
    """The ``pre_tool_call`` guardrails and Hooks an app's call ran, before its tool runs."""

    call: core_protocol.HookToolCall
    hook_binding_ids: list[str]
    command: core_protocol.Event | None
    hook_runs: list[HookRun]


@dataclass(frozen=True)
class AppToolCallRan:
    """The result an app's call leaves, with every Hook it ran, in their order."""

    result: core_protocol.ToolResult
    hook_runs: list[HookRun]


async def run_app_pre_tool_call_hooks(
    materialization: SessionMaterialization,
    call: core_protocol.HookToolCall,
    *,
    hooks: HookBindingResolver,
    session_inputs: Mapping[str, JsonValue] | None,
    time_unix_ms: Callable[[], int],
    run_log: HookRunLog | None = None,
) -> AppToolCallPreHooksRan:
    """Run the ``pre_tool_call`` guardrails and Hooks that match an app's ``call``.

    The first step of an app's call; ``run_app_tool_call`` is the rest. The runs are the caller's
    from here on, so the call's entry keeps them when the rest is refused or cancelled. The Hooks
    run with no Turn: their ``turn_id`` is ``""``. ``run_log`` gets each Hook's run as it ends.
    """

    tool = call.call
    assert isinstance(tool, core_protocol.ProvidedToolCall)
    pre_hooks = _app_tool_hook_ids(materialization, "pre_tool_call", tool)
    if not pre_hooks:
        return AppToolCallPreHooksRan(call=call, hook_binding_ids=[], command=None, hook_runs=[])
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
            tool_annotations=_tool_annotations(materialization, tool),
            clock=time_unix_ms,
            run_log=run_log,
        )
    return AppToolCallPreHooksRan(
        call=call, hook_binding_ids=pre_hooks, command=ran.command, hook_runs=ran.hook_runs
    )


async def run_app_tool_call(
    materialization: SessionMaterialization,
    pre_hooks_ran: AppToolCallPreHooksRan,
    *,
    admit: Callable[[dict[str, JsonValue]], core_protocol.ToolFailureResult | None],
    invoke: Callable[[dict[str, JsonValue]], Awaitable[CapabilityInvocationResult]],
    hooks: HookBindingResolver,
    session_inputs: Mapping[str, JsonValue] | None,
    time_unix_ms: Callable[[], int],
    run_log: HookRunLog | None = None,
) -> AppToolCallRan:
    """Run the rest of an app's call, after the ``pre_tool_call`` Hooks of
    ``run_app_pre_tool_call_hooks``, and return the result the tool guardrails and Hooks leave, as
    a model's call gets it, with the runs of every Hook of the call.

    ``admit`` reads the arguments the ``pre_tool_call`` Hooks leave, as Core admits a model's call
    again on them: it returns the failure that ends the call, or ``None`` to let the tool run.
    ``invoke`` then runs the tool with those arguments. A Hook that skips the call answers with its
    reason, as Core does, and the tool does not run. A Hook that fails fails the call. The Hooks run
    with no Turn: their ``turn_id`` is ``""``. ``run_log`` gets each ``post_tool_call`` Hook's
    run as it ends.
    """

    call = pre_hooks_ran.call
    pre_hooks = pre_hooks_ran.hook_binding_ids
    hook_runs = pre_hooks_ran.hook_runs
    tool = call.call
    assert isinstance(tool, core_protocol.ProvidedToolCall)
    annotations = _tool_annotations(materialization, tool)
    if pre_hooks_ran.command is not None:
        match pre_hooks_ran.command:
            case core_protocol.HookCompletedEvent(
                result=core_protocol.PreToolCallHookResult(
                    output=core_protocol.PreToolCallContinue(effective_arguments=arguments)
                )
            ):
                try:
                    refused = admit(arguments)
                except AppToolCallRefusedError as refusal:
                    # The Session refused what these Hooks left: say which, as the line below does
                    # for arguments the tool does not take. The Hooks have run and the tool has
                    # not, so without this line nothing says the call stopped here, or why.
                    logger.warning(
                        "app_tool_call_refused_after_pre_hooks",
                        tool=f"{tool.group_name}.{tool.tool_name}",
                        call_id=call.call_id,
                        hook_binding_ids=pre_hooks,
                        reason=str(refusal),
                    )
                    raise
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
                    return AppToolCallRan(result=refused, hook_runs=hook_runs)
                tool = tool.model_copy(update={"arguments": arguments})
                call = call.model_copy(update={"call": tool})
            case core_protocol.HookCompletedEvent(
                result=core_protocol.PreToolCallHookResult(
                    output=core_protocol.HookSkip(reason=reason)
                )
            ):
                if not reason:
                    return AppToolCallRan(
                        result=_empty_skip_reason_result(f"{tool.group_name}.{tool.tool_name}"),
                        hook_runs=hook_runs,
                    )
                return AppToolCallRan(result=_skipped_tool_result(reason), hook_runs=hook_runs)
            case core_protocol.HookFailedEvent(error=error):
                return AppToolCallRan(result=_hook_failed_result(error), hook_runs=hook_runs)
            case command:
                raise AssertionError(f"unexpected pre_tool_call Hook outcome: {command!r}")
    started_at = time_unix_ms()
    invoked = await invoke(tool.arguments)
    result = _tool_result(invoked)
    post_hooks = _app_tool_hook_ids(materialization, "post_tool_call", tool)
    if not post_hooks:
        return AppToolCallRan(result=result, hook_runs=hook_runs)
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
            clock=time_unix_ms,
            run_log=run_log,
        )
    hook_runs = [*hook_runs, *ran.hook_runs]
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
            return AppToolCallRan(result=output.tool_result, hook_runs=hook_runs)
        case core_protocol.HookFailedEvent(error=error):
            return AppToolCallRan(result=_hook_failed_result(error), hook_runs=hook_runs)
        case command:
            raise AssertionError(f"unexpected post_tool_call Hook outcome: {command!r}")


def _tool_annotations(
    materialization: SessionMaterialization, tool: core_protocol.ProvidedToolCall
) -> ToolAnnotations | None:
    """The tool's hints, which go to its Hooks, as on a model's call of the same tool."""

    route = materialization.provided_tool_route(tool.group_name, tool.tool_name)
    return route.annotations if route is not None else None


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
    "DEFAULT_APP_TOOL_CALL_POLICY",
    "AppToolCallNotRecordedError",
    "AppToolCallNeedsApprovalError",
    "AppToolCallPolicy",
    "AppToolCallPreHooksRan",
    "AppToolCallRan",
    "AppToolCallRefusedError",
    "APP_TOOL_CALLS_TIMED_OUT_METRIC",
    "AppToolCallStop",
    "LimitedAppToolCall",
    "app_tool_call_stop",
    "check_app_tool",
    "run_app_pre_tool_call_hooks",
    "run_app_tool_call",
    "tool_call_response",
]
