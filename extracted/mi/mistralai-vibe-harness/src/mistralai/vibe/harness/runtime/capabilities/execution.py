"""Resolve committed capability Actions through their pinned live revision."""

import asyncio
import contextlib
import copy
from collections.abc import Callable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from pathlib import PurePath

from pydantic import JsonValue

from ...app_server.session.models.configuration import ToolAnnotations
from ...core import protocol as core_protocol
from ..genai import (
    BuiltinFileMetricsObservation,
    GenAIToolOperation,
    HookOperationFinished,
    HookOutcome,
    ToolApprovalOutcome,
    ToolCategory,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationFinished,
    ToolOperationOutcome,
    ToolOperationStarted,
    ToolRunCancelled,
)
from ..logging import error_stack, get_logger
from ..observability import ObservabilitySink, guarded_sink
from ..session.actions.executor import (
    ActionExecutor,
    ActionLiveOutputPublisher,
    ActionResultLiveOutputPublisher,
    HookNoticeLiveOutputPublisher,
)
from ..session.actions.interrupted import (
    OUTCOME_UNKNOWN_ADVICE,
    interrupted_hook_call_result,
    interrupted_tool_call_result,
)
from ..session.actions.models import ActionAbandonmentResult, ActionExecutionResult, SignInRefusals
from ..session.state import PendingAction, PendingHostAction
from ..tools.execution import execute_builtin_tool, tool_execution_result_to_core_event
from ..tools.models import build_tool_execution_failure
from .annotations import is_mocked_tool_result, tool_result_annotations
from .callables import pass_hook_notice_sink, pass_result_reporter
from .handlers import (
    BoundCapabilityHandler,
    CapabilityAbandonmentHandler,
    ResumableCapabilityHandler,
)
from .hooks import execute_hook_action
from .manager import PreparedCapabilities
from .mcp_annotations import mcp_integration_connector_id
from .models import (
    CapabilityAbandonment,
    CapabilityInvocationFailed,
    HookExecutionRoute,
    ProvidedToolExecutionRoute,
    ProvidedToolInvocation,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
    SessionMaterialization,
)
from .partial_results import ActionResultReporter
from .plugins.mistral_connectors import (
    LIST_UNAUTHENTICATED_SOURCES_TOOL,
    REQUEST_SIGN_IN_TOOL,
    ConnectorSignInHandler,
)
from .skills import SkillReadHandler, SkillWriteRequest, find_skill

_SIGN_IN_TOOLS = frozenset({REQUEST_SIGN_IN_TOOL, LIST_UNAUTHENTICATED_SOURCES_TOOL})
logger = get_logger(__name__)


class CapabilityInstallation:
    """Live capability revisions installed by one Session Runtime."""

    def __init__(self, prepared: list[PreparedCapabilities]) -> None:
        self._prepared = {candidate.materialization.revision: candidate for candidate in prepared}
        if len(self._prepared) != len(prepared):
            raise ValueError("duplicate prepared capability revision")
        self._retiring: set[int] = set()
        # A failed retirement is retried after every commit: log it once per revision.
        self._logged_retire_failures: set[int] = set()

    def resolve_provided_tool(
        self,
        revision: int,
        group_name: str,
        tool_name: str,
    ) -> tuple[ProvidedToolExecutionRoute, BoundCapabilityHandler] | None:
        candidate = self._prepared.get(revision)
        if candidate is None:
            return None
        route = candidate.materialization.provided_tool_route(group_name, tool_name)
        if route is None:
            return None
        handler = candidate.bindings.resolve(route.binding)
        if handler is None:
            return None
        return route, handler

    def resolve_hook(
        self,
        revision: int,
        hook_id: str,
    ) -> tuple[HookExecutionRoute, BoundCapabilityHandler] | None:
        candidate = self._prepared.get(revision)
        if candidate is None:
            return None
        route = candidate.materialization.routes.get(f"hook:{hook_id}")
        if not isinstance(route, HookExecutionRoute):
            return None
        handler = candidate.bindings.resolve(route.binding)
        if handler is None:
            return None
        return route, handler

    def materialization(self, revision: int) -> SessionMaterialization | None:
        candidate = self._prepared.get(revision)
        return None if candidate is None else candidate.materialization

    def resolve_skill_read(self, revision: int) -> SkillReadHandler | None:
        candidate = self._prepared.get(revision)
        if candidate is None:
            return None
        return candidate.skill_read_handler

    def resolve_sign_in(self, revision: int) -> ConnectorSignInHandler | None:
        candidate = self._prepared.get(revision)
        if candidate is None:
            return None
        return candidate.sign_in_handler

    def install(self, candidate: PreparedCapabilities) -> None:
        revision = candidate.materialization.revision
        if revision in self._prepared:
            raise ValueError(f"capability revision {revision} is already installed")
        self._prepared[revision] = candidate

    async def retire(self, revisions: list[int]) -> None:
        self._retiring.update(revisions)
        for revision in sorted(self._retiring):
            candidate = self._prepared.get(revision)
            if candidate is None:
                self._retiring.discard(revision)
                continue
            try:
                await self._remove_retired_skill_mountpoints(revision, candidate)
                await candidate.close()
            except Exception as error:  # noqa: BLE001 - the next commit retries it.
                self._log_retire_failure(revision, error)
                continue
            self._prepared.pop(revision)
            self._retiring.discard(revision)
            self._logged_retire_failures.discard(revision)

    async def close(self) -> None:
        for revision in sorted(self._prepared, reverse=True):
            await self._prepared[revision].close()

    def _log_retire_failure(self, revision: int, error: Exception) -> None:
        if revision in self._logged_retire_failures:
            return
        self._logged_retire_failures.add(revision)
        # A diagnostic line never stops the later revisions from retiring.
        with contextlib.suppress(Exception):
            logger.warning(
                "capability_revision_retire_failed",
                capability_revision=revision,
                error_type=type(error).__name__,
                error_stack=error_stack(error),
            )

    async def _remove_retired_skill_mountpoints(
        self,
        revision: int,
        candidate: PreparedCapabilities,
    ) -> None:
        host = candidate.skill_host
        if host is None:
            return
        retained_paths = {
            materialization.receipt.mountpoint
            for other_revision, other_candidate in self._prepared.items()
            if other_revision != revision and other_revision not in self._retiring
            for materialization in other_candidate.materialization.skill_snapshot.materializations
        }
        paths = list(
            dict.fromkeys(
                materialization.receipt.mountpoint
                for materialization in candidate.materialization.skill_snapshot.materializations
                if materialization.receipt.mountpoint not in retained_paths
            )
        )
        if paths:
            await host.write_materialized_skills(
                SkillWriteRequest(replace_existing_runtime_owned_paths=paths)
            )


class CapabilityActionExecutor(ActionExecutor):
    """Execute revision-bound capabilities and delegate all other Actions unchanged."""

    def __init__(
        self,
        *,
        delegate: ActionExecutor,
        installation: CapabilityInstallation,
        time_unix_ms: Callable[[], int],
        program_time_budget_ms: Callable[[], int],
        sign_in_refusals: Callable[[str], frozenset[str]],
        sink: ObservabilitySink | None = None,
        session_inputs: Mapping[str, JsonValue] | None = None,
        interrupted_calls: Mapping[str, str] | None = None,
    ) -> None:
        self._delegate = delegate
        # Turn of each tool call, by Action ID, that an earlier process may have run: each
        # gets an outcome-unknown result.
        self._interrupted_calls = dict(interrupted_calls or {})
        self._installation = installation
        self._time_unix_ms = time_unix_ms
        # A provided call a program makes is cancelled once it has run for the whole
        # budget: Core counts the call's time against the budget, so after that long the
        # program cannot go on, and a hung call must not hold it until the tool timeout.
        # Read at each call, so the cap follows a reconfigure.
        self._program_time_budget_ms = program_time_budget_ms
        self._sign_in_refusals = sign_in_refusals
        self._sink = guarded_sink(sink)
        # Session inputs are immutable for the life of a Session.
        self._session_inputs = session_inputs

    def _hooked_tool_annotations(
        self, action: core_protocol.HookCallAction, revision: int
    ) -> ToolAnnotations | None:
        """The hints of the tool a tool-call Hook runs for, as its approvals carry them
        (``describe_callback_tool``), from ``revision``: the call's, or the Hook's own for a
        ``post_tool_call`` Hook restored from saved state or carried by a continue-as-new. None
        for the other Hooks, a built-in, and a tool that declares no hint, ``"annotations": {}``
        included."""

        if not isinstance(
            action, core_protocol.PreToolCallHookAction | core_protocol.PostToolCallHookAction
        ):
            return None
        call = action.input.tool_call.call
        if not isinstance(call, core_protocol.ProvidedToolCall):
            return None
        materialization = self._installation.materialization(revision)
        if materialization is None:
            return None
        route = materialization.provided_tool_route(call.group_name, call.tool_name)
        return route.declared_annotations if route is not None else None

    def _injected_session_inputs(self, input_ids: Sequence[str]) -> dict[str, JsonValue]:
        if not input_ids:
            return {}
        session_inputs = self._session_inputs if self._session_inputs is not None else {}
        missing = [input_id for input_id in input_ids if input_id not in session_inputs]
        if missing:
            raise ValueError(
                "Session inputs are missing declared dependencies: " + ", ".join(sorted(missing))
            )
        # Each invocation receives an owned copy so a handler mutating nested
        # values can never corrupt committed Session inputs.
        return copy.deepcopy({input_id: session_inputs[input_id] for input_id in input_ids})

    async def execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        interrupted = self._interrupted_result(pending)
        if interrupted is not None:
            await self._stop_interrupted_command(pending)
            return self._with_interrupted_finish(pending, interrupted)
        sink = self._sink
        if sink is None:
            return await self._execute(pending, live_output)
        if isinstance(pending, PendingHostAction) and isinstance(
            pending.action, core_protocol.HookCallActionBase
        ):
            return await self._execute_hook(pending, pending.action, live_output)
        started = _build_tool_operation_started(pending)
        if started is None or not isinstance(pending, PendingHostAction):
            return await self._execute(pending, live_output)
        started_at_unix_ms = self._time_unix_ms()
        materialization = self._installation.materialization(pending.capability_revision)
        operation = _build_genai_tool_operation(
            started,
            pending,
            started_at_unix_ms=started_at_unix_ms,
            materialization=materialization,
        )
        sink.emit(started)
        # No final outcome on cancellation or error: the Action stays pending and
        # reruns with the same span id. Its abandonment reports the cancellation.
        # An unexpected error aborts the turn before anything is persisted, so it
        # emits nothing.
        try:
            result = await self._execute(pending, live_output)
        except asyncio.CancelledError:
            sink.emit(
                _build_tool_run_cancelled(
                    started,
                    duration_seconds=_compute_duration_seconds(
                        started_at_unix_ms, self._time_unix_ms()
                    ),
                )
            )
            raise
        return result.model_copy(
            update={
                "tool_finished": _build_tool_operation_finished(
                    started,
                    pending,
                    materialization,
                    result.command,
                    operation,
                    duration_seconds=_compute_duration_seconds(
                        started_at_unix_ms, self._time_unix_ms()
                    ),
                    mocked=is_mocked_tool_result(result.annotations),
                )
            }
        )

    async def _execute_hook(
        self,
        pending: PendingHostAction,
        action: core_protocol.HookCallAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        started_at_unix_ms = self._time_unix_ms()
        result = await self._execute(pending, live_output)
        return self._with_hook_finished(
            pending, action, result, started_at_unix_ms=started_at_unix_ms
        )

    def _with_hook_finished(
        self,
        pending: PendingHostAction,
        action: core_protocol.HookCallAction,
        result: ActionExecutionResult,
        *,
        started_at_unix_ms: int,
    ) -> ActionExecutionResult:
        operation = _build_genai_hook_operation(pending, started_at_unix_ms=started_at_unix_ms)
        if operation is None:
            return result
        command = result.command
        finished = _build_hook_operation_finished(
            action,
            operation,
            duration_seconds=_compute_duration_seconds(started_at_unix_ms, self._time_unix_ms()),
            outcome=_hook_outcome(command),
            error=command.error if isinstance(command, core_protocol.HookFailedEvent) else None,
        )
        return result.model_copy(update={"hook_finished": finished})

    async def _execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        if not isinstance(pending, PendingHostAction):
            return await self._delegate.execute(pending, live_output)
        action = pending.action
        if (
            isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
            and action.call.name == core_protocol.SKILL_READ_TOOL_NAME
        ):
            handler = self._installation.resolve_skill_read(pending.capability_revision)
            if handler is not None:
                result = await execute_builtin_tool(action, handler)
                return ActionExecutionResult(
                    action_id=action.action_id,
                    command=tool_execution_result_to_core_event(action, result),
                )
        if isinstance(action, core_protocol.RuntimeBuiltinToolCallAction) and (
            action.call.name in _SIGN_IN_TOOLS
        ):
            return await self._execute_sign_in(action, pending.capability_revision)
        if isinstance(
            action,
            core_protocol.PreAgentTurnHookAction
            | core_protocol.PreLlmCallHookAction
            | core_protocol.PostLlmCallHookAction
            | core_protocol.PostAgentTurnHookAction
            | core_protocol.PreToolCallHookAction
            | core_protocol.PostToolCallHookAction,
        ):
            notice_sink = (
                (
                    lambda notice, pub=live_output, aid=action.action_id: pub.publish_hook_notice(
                        aid, notice
                    )
                )
                if isinstance(live_output, HookNoticeLiveOutputPublisher)
                else None
            )
            with pass_hook_notice_sink(notice_sink):
                return await execute_hook_action(
                    action,
                    capability_revision=pending.capability_revision,
                    bindings=self._installation,
                    session_inputs=self._session_inputs,
                    tool_annotations=self._hooked_tool_annotations(
                        action,
                        pending.capability_revision
                        if pending.tool_call_revision is None
                        else pending.tool_call_revision,
                    ),
                )
        if not isinstance(action, core_protocol.ProvidedToolCallAction):
            return await self._delegate.execute(pending, live_output)
        resolved = self._installation.resolve_provided_tool(
            pending.capability_revision,
            action.call.group_name,
            action.call.tool_name,
        )
        if resolved is None:
            return _provided_tool_failure(
                action,
                code="capability_unavailable",
                message=(
                    "No live Provided Tool binding is installed for "
                    f"{action.call.group_name}.{action.call.tool_name} "
                    f"at capability revision {pending.capability_revision}"
                ),
            )
        route, handler = resolved

        try:
            injected_session_inputs = self._injected_session_inputs(
                route.required_session_input_ids
            )
        except ValueError as error:
            return _provided_tool_failure(
                action,
                code="session_input_unresolved",
                message=(
                    f"Provided Tool {action.call.group_name}.{action.call.tool_name} "
                    f"cannot resolve its declared Session inputs: {error}"
                ),
            )
        reporter = (
            ActionResultReporter.open(lambda: live_output.action_result_publisher(action.action_id))
            if isinstance(live_output, ActionResultLiveOutputPublisher)
            else None
        )
        budget_ms = self._program_time_budget_ms() if action.parent_call_id is not None else None
        returned = False
        try:
            with pass_result_reporter(reporter):
                invocation = handler.invoke(
                    ProvidedToolInvocation(
                        action_id=action.action_id,
                        turn_id=action.turn_id,
                        call_id=action.call_id,
                        tool=route.tool,
                        arguments=action.call.arguments,
                        injected_session_inputs=injected_session_inputs,
                    )
                )
                if budget_ms is None:
                    result = await invocation
                else:
                    # Waited as its own task rather than cancelled in place: in a Workflow, a
                    # cancelled activity raises ActivityError, which asyncio.timeout does not
                    # turn into TimeoutError.
                    call = asyncio.ensure_future(invocation)
                    try:
                        done, _ = await asyncio.wait({call}, timeout=budget_ms / 1_000)
                    finally:
                        if not call.done():
                            # Known limit: this stops only an async tool running on this loop. A
                            # synchronous tool's thread, an activity that does not heartbeat, and
                            # a remote MCP server keep running after the call fails, despite the
                            # "was cancelled" message.
                            call.cancel()
                            # Ends before the result is reported, as a call cancelled in
                            # place would.
                            await asyncio.wait({call})
                    if not done:
                        # Core gets a result for this Action and never abandons it, so release
                        # what the call holds open, such as a client callback, as `abandon` does.
                        # A handler does not do this on cancellation itself: a Session that stops
                        # cancels calls a restored Session resumes.
                        await _abandon_handler(
                            handler,
                            CapabilityAbandonment(
                                type="provided_tool",
                                action_id=action.action_id,
                                turn_id=action.turn_id,
                                binding_id=route.binding.id,
                            ),
                        )
                        # Not `ProgramBudgetExceeded`: Core lists a call with that code as never
                        # started, and this one ran and may have had effects the model must check.
                        # A call whose worker stopped also ends here, so the message does not
                        # claim the call ran for the whole budget.
                        return _provided_tool_failure(
                            action,
                            code="tool_timeout",
                            message=(
                                f"{route.tool.qualified_name} returned no result within the "
                                f"program's time budget of {budget_ms} ms and was cancelled. "
                                f"{OUTCOME_UNKNOWN_ADVICE}"
                            ),
                            details={"tool": route.tool.qualified_name, "outcome": "unknown"},
                        )
                    result = call.result()
            returned = True
        finally:
            # Before the result commits: no partial result may follow it.
            if reporter is not None:
                await reporter.aclose(send_unsent=returned)
        if isinstance(result, ProvidedToolInvocationSucceeded):
            core_result = result.to_core_result()
            return ActionExecutionResult(
                action_id=action.action_id,
                command=core_protocol.ToolSucceededEvent(
                    action_id=action.action_id,
                    call_id=action.call_id,
                    result=core_result,
                    duration_ms=result.duration_ms,
                ),
                annotations=tool_result_annotations(result.annotations, mocked=result.mocked),
                refresh_capabilities_requested=result.refresh_capabilities_requested,
            )
        if isinstance(result, ProvidedToolInvocationFailed):
            core_result = core_protocol.ToolFailureResult.model_validate(
                {
                    "content": result.content,
                    "error": result.error,
                    **({"_meta": result.metadata} if result.metadata else {}),
                }
            )
            if "structured_content" in result.model_fields_set:
                core_result = core_result.model_copy(
                    update={"structured_content": result.structured_content}
                )
                core_result.model_fields_set.add("structured_content")
            return ActionExecutionResult(
                action_id=action.action_id,
                command=core_protocol.ToolFailedEvent(
                    action_id=action.action_id,
                    call_id=action.call_id,
                    result=core_result,
                    duration_ms=result.duration_ms,
                ),
                annotations=tool_result_annotations(result.annotations, mocked=result.mocked),
            )
        if isinstance(result, CapabilityInvocationFailed) and result.fail_turn:
            # The tool asked to end the turn: Core records it Failed with this error and
            # abandons its pending Actions, this one included.
            return ActionExecutionResult(
                action_id=action.action_id,
                command=core_protocol.FailTurnEvent(
                    expected_turn_id=action.turn_id,
                    action_id=action.action_id,
                    error=result.error,
                ),
                annotations=tool_result_annotations(result.annotations, mocked=result.mocked),
            )
        if isinstance(result, CapabilityInvocationFailed):
            return ActionExecutionResult(
                action_id=action.action_id,
                command=core_protocol.ToolFailedEvent(
                    action_id=action.action_id,
                    call_id=action.call_id,
                    result=core_protocol.ToolFailureResult(error=result.error),
                    duration_ms=result.duration_ms,
                ),
            )
        return _provided_tool_failure(
            action,
            code="capability_contract_error",
            message=(
                f"Provided Tool {route.tool.qualified_name} returned unsupported result "
                f"{type(result).__name__}"
            ),
        )

    async def _execute_sign_in(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
        capability_revision: int,
    ) -> ActionExecutionResult:
        handler = self._installation.resolve_sign_in(capability_revision)
        # A connected source's tools mount on the next capability revision. A denial, a
        # timeout or a closed sign-in connects nothing, so it lists no catalog again. The
        # handler says whether its call connected an access or left one it could not check.
        refresh = False
        refusals = None
        if handler is None:
            result = build_tool_execution_failure(
                f"{action.call.name} has no sign-in handler at capability revision "
                f"{capability_revision}",
                code="capability_unavailable",
            )
        elif action.call.name == REQUEST_SIGN_IN_TOOL:
            outcome = await handler.execute_sign_in(
                action, saved_refusals=self._sign_in_refusals(action.turn_id)
            )
            result, refresh = outcome.result, outcome.refresh
            if outcome.new_refusals:
                refusals = SignInRefusals(turn_id=action.turn_id, source_ids=outcome.new_refusals)
        else:
            result = handler.list_unauthenticated_sources(action.call.arguments)
        return ActionExecutionResult(
            action_id=action.action_id,
            command=tool_execution_result_to_core_event(action, result),
            refresh_capabilities_requested=refresh,
            sign_in_refusals=refusals,
        )

    def forget_settled_interrupted_calls(self, pending_action_ids: AbstractSet[str]) -> None:
        """Drop the restored calls whose result Core accepted.

        A later call that reuses one's Action ID then runs. A call stays until its Action
        leaves the pending Actions, so a rerun before its result commits is answered the same.
        """
        for action_id in self._interrupted_calls.keys() - pending_action_ids:
            del self._interrupted_calls[action_id]

    def _with_interrupted_finish(
        self, pending: PendingAction, result: ActionExecutionResult
    ) -> ActionExecutionResult:
        """Finish the tool or hook span that the earlier process opened, as a failure.

        This process does not execute the call, so it emits no start: the final outcome
        takes the start time and span ID that the earlier process saved.
        """
        if self._sink is None or not isinstance(pending, PendingHostAction):
            return result
        if isinstance(pending.action, core_protocol.HookCallActionBase):
            if pending.genai_tool_started_at_unix_ms is None:
                return result
            return self._with_hook_finished(
                pending,
                pending.action,
                result,
                started_at_unix_ms=pending.genai_tool_started_at_unix_ms,
            )
        started = _build_tool_operation_started(pending)
        if started is None:
            return result
        now_unix_ms = self._time_unix_ms()
        materialization = self._installation.materialization(pending.capability_revision)
        started_at_unix_ms = pending.genai_tool_started_at_unix_ms
        if started_at_unix_ms is None:
            # A state saved by Harness 0.1.19 or earlier has no dispatch time for an
            # untraced call. It is reported as `build_abandoned_tool_finished` reports
            # such a call: cancelled, with no duration and no span.
            finished = build_abandoned_tool_finished(
                pending, cancelled_at_unix_ms=now_unix_ms, materialization=materialization
            )
        else:
            finished = _build_tool_operation_finished(
                started,
                pending,
                materialization,
                result.command,
                _build_genai_tool_operation(
                    started,
                    pending,
                    started_at_unix_ms=started_at_unix_ms,
                    materialization=materialization,
                ),
                duration_seconds=_compute_duration_seconds(started_at_unix_ms, now_unix_ms),
            )
        return result.model_copy(update={"tool_finished": finished})

    async def _stop_interrupted_command(self, pending: PendingAction) -> None:
        """Abandon a built-in call answered as interrupted: the process that started it stopped
        without its result, and what it started may still run, as a bash call's command does.
        Its tool decides what to stop; the bash tool logs a stop that fails and leaves the
        command to its timeout."""

        if isinstance(pending.action, core_protocol.RuntimeBuiltinToolCallAction):
            await self._delegate.abandon(pending)

    def _interrupted_result(self, pending: PendingAction) -> ActionExecutionResult | None:
        if not isinstance(pending, PendingHostAction):
            return None
        action = pending.action
        if self._interrupted_calls.get(action.action_id) != action.turn_id:
            return None
        if isinstance(action, core_protocol.HookCallActionBase):
            if len(action.hook_binding_ids) == 1:
                resolved = self._installation.resolve_hook(
                    pending.capability_revision, action.hook_binding_ids[0]
                )
                if resolved is not None and _resumes_restored_handler(resolved[1]):
                    return None
            return interrupted_hook_call_result(action, cause="process_stopped")
        if not isinstance(
            action,
            core_protocol.RuntimeBuiltinToolCallAction | core_protocol.ProvidedToolCallAction,
        ):
            return None
        if isinstance(action, core_protocol.ProvidedToolCallAction):
            resolved = self._installation.resolve_provided_tool(
                pending.capability_revision,
                action.call.group_name,
                action.call.tool_name,
            )
            if resolved is not None and _resumes_restored_handler(resolved[1]):
                return None
        return interrupted_tool_call_result(action, cause="process_stopped")

    async def abandon(self, pending: PendingAction) -> ActionAbandonmentResult | None:
        if not isinstance(pending, PendingHostAction):
            return await self._delegate.abandon(pending)
        action = pending.action
        if (
            isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
            and action.call.name == REQUEST_SIGN_IN_TOOL
        ):
            handler = self._installation.resolve_sign_in(pending.capability_revision)
            if handler is not None:
                await handler.abandon(action.action_id)
            return
        if isinstance(action, core_protocol.ProvidedToolCallAction):
            resolved = self._installation.resolve_provided_tool(
                pending.capability_revision,
                action.call.group_name,
                action.call.tool_name,
            )
            if resolved is None:
                raise RuntimeError(
                    "cannot abandon missing Provided Tool binding "
                    f"{action.call.group_name}.{action.call.tool_name}"
                )
            route, handler = resolved
            await _abandon_handler(
                handler,
                CapabilityAbandonment(
                    type="provided_tool",
                    action_id=action.action_id,
                    turn_id=action.turn_id,
                    binding_id=route.binding.id,
                ),
            )
            return
        if isinstance(
            action,
            core_protocol.PreAgentTurnHookAction
            | core_protocol.PreLlmCallHookAction
            | core_protocol.PostLlmCallHookAction
            | core_protocol.PostAgentTurnHookAction
            | core_protocol.PreToolCallHookAction
            | core_protocol.PostToolCallHookAction,
        ):
            for hook_id in action.hook_binding_ids:
                resolved = self._installation.resolve_hook(
                    pending.capability_revision,
                    hook_id,
                )
                if resolved is None:
                    raise RuntimeError(f"cannot abandon missing Harness Hook binding {hook_id!r}")
                route, handler = resolved
                await _abandon_handler(
                    handler,
                    CapabilityAbandonment(
                        type="hook",
                        action_id=action.action_id,
                        turn_id=action.turn_id,
                        binding_id=route.hook_id,
                    ),
                )
            return
        return await self._delegate.abandon(pending)


def _build_genai_hook_operation(
    pending: PendingHostAction, *, started_at_unix_ms: int
) -> GenAIToolOperation | None:
    if pending.genai_parent is None or pending.genai_tool_span_id is None:
        return None
    return GenAIToolOperation(
        parent=pending.genai_parent,
        span_id=pending.genai_tool_span_id,
        started_at_unix_ms=started_at_unix_ms,
    )


def _build_hook_operation_finished(
    action: core_protocol.HookCallAction,
    operation: GenAIToolOperation,
    *,
    duration_seconds: float,
    outcome: HookOutcome,
    error: core_protocol.ProtocolError | None = None,
) -> HookOperationFinished:
    return HookOperationFinished(
        action_id=action.action_id,
        turn_id=action.turn_id,
        hook=action.hook,
        hook_ids=list(action.hook_binding_ids),
        tool_call_id=(
            action.input.tool_call.call_id
            if isinstance(
                action, core_protocol.PreToolCallHookAction | core_protocol.PostToolCallHookAction
            )
            else None
        ),
        outcome=outcome,
        error=error,
        duration_seconds=duration_seconds,
        operation=operation,
    )


def _hook_outcome(command: core_protocol.Event) -> HookOutcome:
    if not isinstance(command, core_protocol.HookCompletedEvent):
        return "failed"
    output = command.result.output
    if isinstance(output, core_protocol.PostToolCallOutput):
        return "continue"
    return output.type


def with_hook_reason(
    finished: HookOperationFinished, command: core_protocol.Event
) -> HookOperationFinished:
    """Attach the reason a committed Hook result gave for skipping, retrying or rejecting."""
    if not isinstance(command, core_protocol.HookCompletedEvent):
        return finished
    match command.result.output:
        case core_protocol.HookSkip() | core_protocol.CompletionHookReject() as output:
            reason = output.reason
        case core_protocol.CompletionHookRetry() as output:
            reason = output.feedback
        case _:
            return finished
    return finished.model_copy(update={"reason": list(reason)})


def build_abandoned_hook_finished(
    pending: PendingAction,
    *,
    cancelled_at_unix_ms: int,
) -> HookOperationFinished | None:
    """Build the cancelled final outcome of an abandoned Hook Action, timed from its dispatch."""
    if not isinstance(pending, PendingHostAction) or not isinstance(
        pending.action, core_protocol.HookCallActionBase
    ):
        return None
    started_at_unix_ms = pending.genai_tool_started_at_unix_ms
    if started_at_unix_ms is None:
        return None
    operation = _build_genai_hook_operation(pending, started_at_unix_ms=started_at_unix_ms)
    if operation is None:
        return None
    return _build_hook_operation_finished(
        pending.action,
        operation,
        duration_seconds=_compute_duration_seconds(started_at_unix_ms, cancelled_at_unix_ms),
        outcome="cancelled",
    )


def _build_tool_operation_started(pending: PendingAction) -> ToolOperationStarted | None:
    if not isinstance(pending, PendingHostAction):
        return None
    action = pending.action
    if isinstance(action, core_protocol.RuntimeBuiltinToolCallAction):
        tool_name = action.call.name
        category: ToolCategory = "runtime_builtin"
    elif isinstance(action, core_protocol.ProvidedToolCallAction):
        tool_name = f"{action.call.group_name}.{action.call.tool_name}"
        category = "provided"
    else:
        return None
    return ToolOperationStarted(
        action_id=action.action_id,
        turn_id=action.turn_id,
        call_id=action.call_id,
        tool_name=tool_name,
        category=category,
        arguments=action.call.arguments,
    )


def _build_genai_tool_operation(
    started: ToolOperationStarted,
    pending: PendingHostAction,
    *,
    started_at_unix_ms: int,
    materialization: SessionMaterialization | None,
) -> GenAIToolOperation | None:
    if pending.genai_parent is None or pending.genai_tool_span_id is None:
        return None
    return GenAIToolOperation(
        parent=pending.genai_parent,
        span_id=pending.genai_tool_span_id,
        arguments=started.arguments,
        started_at_unix_ms=started_at_unix_ms,
        connector_id=_connector_id(pending.action, materialization),
    )


def _connector_id(
    action: core_protocol.Action,
    materialization: SessionMaterialization | None,
) -> str | None:
    if materialization is None or not isinstance(action, core_protocol.ProvidedToolCallAction):
        return None
    route = materialization.provided_tool_route(action.call.group_name, action.call.tool_name)
    if route is None:
        return None
    return mcp_integration_connector_id(route.running_annotations)


def _skill_path(
    action: core_protocol.Action,
    materialization: SessionMaterialization | None,
) -> str | None:
    """The catalog path of the skill a `skill.read` call names, from its capability revision.

    The revision's catalog is the one its skill-read handler serves, so a call this process did
    not run (abandoned, refreshed, interrupted) reports the path its read used.
    """
    if (
        materialization is None
        or not isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
        or action.call.name != core_protocol.SKILL_READ_TOOL_NAME
    ):
        return None
    name = action.call.arguments.get("name")
    if not isinstance(name, str):
        return None
    skill = find_skill(materialization.all_skills(), name)
    return skill.path if skill is not None else None


def _build_tool_operation_finished(
    started: ToolOperationStarted,
    pending: PendingHostAction,
    materialization: SessionMaterialization | None,
    command: core_protocol.Event,
    operation: GenAIToolOperation | None,
    *,
    duration_seconds: float,
    mocked: bool = False,
) -> ToolOperationFinished | None:
    outcome = _tool_outcome(command)
    if outcome is None:
        return None
    return _tool_finished(
        started,
        pending,
        materialization,
        outcome,
        duration_seconds=duration_seconds,
        run_duration_seconds=_run_duration_seconds(command),
        operation=operation,
        builtin_file_metrics=_builtin_file_metrics(started, command),
        mocked=mocked,
    )


def _run_duration_seconds(command: core_protocol.Event) -> float | None:
    if not isinstance(command, core_protocol.ToolSucceededEvent | core_protocol.ToolFailedEvent):
        return None
    return None if command.duration_ms is None else command.duration_ms / 1000


def _tool_finished(
    started: ToolOperationStarted,
    pending: PendingHostAction,
    materialization: SessionMaterialization | None,
    outcome: ToolOperationOutcome,
    *,
    duration_seconds: float | None,
    run_duration_seconds: float | None = None,
    operation: GenAIToolOperation | None = None,
    builtin_file_metrics: BuiltinFileMetricsObservation | None = None,
    mocked: bool = False,
) -> ToolOperationFinished:
    """A host tool call's final outcome, with the approval and skill path of its pending Action.

    Every host call's final outcome is built here, so none of them can leave either out.
    """
    return ToolOperationFinished(
        action_id=started.action_id,
        turn_id=started.turn_id,
        call_id=started.call_id,
        tool_name=started.tool_name,
        category=started.category,
        duration_seconds=duration_seconds,
        run_duration_seconds=run_duration_seconds,
        outcome=outcome,
        operation=operation,
        builtin_file_metrics=builtin_file_metrics,
        skill_path=_skill_path(pending.action, materialization),
        approval=_tool_approval(pending),
        mocked=mocked,
    )


def _tool_approval(pending: PendingHostAction) -> ToolApprovalOutcome:
    # Core asks before a call only when the permission policy says so; the Session
    # transaction copies the answer onto the call's Action. None: no approval was asked.
    return pending.tool_approval if pending.tool_approval is not None else "not_required"


def _tool_outcome(
    command: core_protocol.Event,
) -> ToolOperationCompleted | ToolOperationFailed | None:
    if isinstance(command, core_protocol.ToolSucceededEvent):
        return ToolOperationCompleted(result=command.result)
    if isinstance(command, core_protocol.ToolFailedEvent):
        return ToolOperationFailed(result=command.result)
    return None


def _builtin_file_metrics(
    started: ToolOperationStarted,
    command: core_protocol.Event,
) -> BuiltinFileMetricsObservation | None:
    if (
        started.category != "runtime_builtin"
        or not isinstance(command, core_protocol.ToolSucceededEvent)
        or not isinstance(command.result.structured_content, dict)
    ):
        return None
    output = command.result.structured_content
    match started.tool_name:
        case "file_system.write_file":
            file_existed = output.get("file_existed")
            path = output.get("path")
            if not isinstance(file_existed, bool):
                return None
            return BuiltinFileMetricsObservation(
                file_extension=_file_extension(path),
                nb_files_modified=int(file_existed),
                nb_files_created=int(not file_existed),
            )
        case "file_system.edit":
            lines_changed = output.get("lines_changed")
            if not isinstance(lines_changed, int):
                return None
            return BuiltinFileMetricsObservation(
                file_extension=_file_extension(output.get("file")),
                nb_files_modified=int(lines_changed > 0),
            )
        case "file_system.read_file":
            return BuiltinFileMetricsObservation(
                file_extension=_file_extension(output.get("path")),
            )
        case _:
            return None


def _file_extension(path: object) -> str | None:
    if not isinstance(path, str):
        return None
    extension = PurePath(path).suffix.lower()
    return extension or None


def _build_tool_run_cancelled(
    started: ToolOperationStarted,
    *,
    duration_seconds: float,
) -> ToolRunCancelled:
    return ToolRunCancelled(
        action_id=started.action_id,
        turn_id=started.turn_id,
        call_id=started.call_id,
        tool_name=started.tool_name,
        category=started.category,
        duration_seconds=duration_seconds,
    )


def build_abandoned_tool_finished(
    pending: PendingAction,
    *,
    cancelled_at_unix_ms: int,
    materialization: SessionMaterialization | None,
) -> ToolOperationFinished | None:
    """Build the cancelled final outcome of an abandoned tool Action.

    Built from the pending Action and its committed materialization: the
    abandonment may be delivered by another process than the one that ran the
    tool. The duration runs from the Action's dispatch.
    """
    return _build_saved_tool_finished(
        pending,
        ToolOperationCancelled(),
        ended_at_unix_ms=cancelled_at_unix_ms,
        materialization=materialization,
    )


def build_refreshed_tool_finished(
    pending: PendingAction,
    command: core_protocol.Event,
    *,
    refreshed_at_unix_ms: int,
    materialization: SessionMaterialization | None,
) -> ToolOperationFinished | None:
    """Build the final outcome of a tool Action whose result waited for a catalog refresh.

    Built from the pending Action, as an abandonment is: a restored Runtime may settle
    the refresh in another process than the one that ran the tool. The duration runs
    from the Action's dispatch to the settled refresh.
    """
    outcome = _tool_outcome(command)
    if outcome is None:
        return None
    if isinstance(pending, PendingHostAction) and pending.genai_tool_started_at_unix_ms is None:
        # Harness 0.1.22 and earlier saved no dispatch time for an untraced Turn's call, and only a
        # cancelled call may have no duration: a refreshed one cannot be reported.
        return None
    return _build_saved_tool_finished(
        pending,
        outcome,
        ended_at_unix_ms=refreshed_at_unix_ms,
        materialization=materialization,
        run_duration_seconds=_run_duration_seconds(command),
    )


def _build_saved_tool_finished(
    pending: PendingAction,
    outcome: ToolOperationOutcome,
    *,
    ended_at_unix_ms: int,
    materialization: SessionMaterialization | None,
    run_duration_seconds: float | None = None,
) -> ToolOperationFinished | None:
    started = _build_tool_operation_started(pending)
    if started is None or not isinstance(pending, PendingHostAction):
        return None
    started_at_unix_ms = pending.genai_tool_started_at_unix_ms
    if started_at_unix_ms is None:
        # Saved state is kept forever, and Harness 0.1.22 and earlier saved no dispatch
        # time for a tool call of an untraced Turn. A newer Harness can restore such a
        # state: a local Session journal after an SDK upgrade, or a Workflow's
        # Continue-As-New input. The call is still reported, with no duration.
        return _tool_finished(
            started,
            pending,
            materialization,
            outcome,
            duration_seconds=None,
            run_duration_seconds=run_duration_seconds,
        )
    operation = _build_genai_tool_operation(
        started,
        pending,
        started_at_unix_ms=started_at_unix_ms,
        materialization=materialization,
    )
    return _tool_finished(
        started,
        pending,
        materialization,
        outcome,
        duration_seconds=_compute_duration_seconds(started_at_unix_ms, ended_at_unix_ms),
        run_duration_seconds=run_duration_seconds,
        operation=operation,
    )


def _compute_duration_seconds(started_at_unix_ms: int, finished_at_unix_ms: int) -> float:
    return max(0, finished_at_unix_ms - started_at_unix_ms) / 1_000


def _provided_tool_failure(
    action: core_protocol.ProvidedToolCallAction,
    *,
    code: str,
    message: str,
    details: JsonValue = None,
) -> ActionExecutionResult:
    return ActionExecutionResult(
        action_id=action.action_id,
        command=core_protocol.ToolFailedEvent(
            action_id=action.action_id,
            call_id=action.call_id,
            result=core_protocol.ToolFailureResult(
                error=core_protocol.ProtocolError(
                    code=code,
                    message=message,
                    retryable=False,
                    details=details,
                )
            ),
        ),
    )


def _resumes_restored_handler(handler: BoundCapabilityHandler) -> bool:
    return isinstance(handler, ResumableCapabilityHandler) and handler.resumes_restored_calls


async def _abandon_handler(
    handler: BoundCapabilityHandler,
    abandonment: CapabilityAbandonment,
) -> None:
    if isinstance(handler, CapabilityAbandonmentHandler):
        await handler.abandon(abandonment)


__all__ = ["CapabilityActionExecutor", "CapabilityInstallation"]
