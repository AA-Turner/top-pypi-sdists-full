"""Execute committed Harness Actions and stage typed commands for Core."""

import asyncio
import itertools
import time
from collections.abc import Awaitable, Callable, Coroutine, Mapping, Sequence
from dataclasses import dataclass, replace
from uuid import uuid4

from pydantic import JsonValue

from ....core import protocol as core_protocol
from ...capabilities.partial_results import ActionResultReporter
from ...completion.budget import CompletionBudget
from ...completion.config import (
    CompletionConfig,
    completion_config_type,
    completion_response_format,
    response_format_mapper,
)
from ...completion.execution import (
    ProgressWatchedProvider,
    RestartableCompletionDeltaPublisher,
    execute_observed_completion,
)
from ...completion.metadata import (
    CompletionMetadata,
    completion_metadata_reader,
    with_host_completion_metadata,
)
from ...completion.models import (
    CompletionError,
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionExecutionSucceeded,
    CompletionRequestVariant,
    CompletionUsage,
    ModelCompletionDelta,
    ModelToolCallArgumentsDelta,
    ModelToolCallStartedDelta,
)
from ...completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...completion.profile.stream_guard import (
    STREAM_IDLE_SECONDS,
    StreamStalledError,
    should_retry_stall,
)
from ...completion.provider import CompletionProvider
from ...completion.retry import (
    COMPLETION_MAX_ATTEMPTS,
    COMPLETION_MAX_HTTP_500_ATTEMPTS,
    Http500Streak,
    failure_after_retries,
    http_500_streak,
    http_500_streak_failure,
    rerun_delay_seconds,
    runs_again,
)
from ...completion.retry_notices import ModelCallRetry, ModelCallRetryReporter
from ...completion.route_catalogue import (
    CompactionRoute,
    record_refused_image_limit,
    refused_image_limit,
)
from ...completion.sleep import SleepEpoch, sleep_epoch_scope
from ...completion.state import CompletionCatalogueSnapshot
from ...completion.structured_output import (
    ResponseFormatMapper,
    agent_request_response_format,
    name_refused_output_type,
)
from ...logging import get_logger
from ...observability import (
    CompletionObservationContext,
    ModelAttemptProgress,
    ModelAttemptStarted,
    ObservabilitySink,
    ObservationContext,
    _CompletionElapsed,
    _CompletionOutcome,
    _local_sinks,
    model_attempt_started,
    observation_context_factory,
)
from ...sandbox.partial_results import show_partial_results_at
from ...session.actions.execution import (
    PendingLLMActionExecutor,
    abandon_builtin_tool,
    execute_pending_action,
)
from ...session.actions.executor import (
    ActionExecutor,
    ActionLiveOutputPublisher,
    ActionResultLiveOutputPublisher,
    CompletionRouteExecutor,
    RestartableActionLiveOutputPublisher,
    RetryReportingActionLiveOutputPublisher,
)
from ...session.actions.materialization import (
    budget_stop_to_action_result,
    completion_outcome_to_action_result,
)
from ...session.actions.models import ActionExecutionResult
from ...session.state import PendingAction, PendingLLMAction
from ...task_ownership import wait_for_owned_task
from ...tools.handler import BuiltinToolHandler, FilesystemHandler
from ._stream_usage import ObservedStreams

logger = get_logger(__name__)


async def _record_billed_usage(record: Coroutine[object, object, None]) -> None:
    """Record usage the provider already billed, even when an interrupt cancels the Action.

    The cancellation is raised once the record ends; a record that fails meanwhile is noted on
    it.
    """
    _, cancellation = await wait_for_owned_task(
        asyncio.create_task(record), failure_note="Recording the billed usage also failed"
    )
    if cancellation is not None:
        raise cancellation


def _estimated_usage(
    reported: Sequence[CompletionUsage | None], outcome: CompletionExecutionResult
) -> CompletionUsage | None:
    """The estimate a budget records once a call ends, None when there is nothing to add.

    ``reported`` is what each provider attempt reported when it finished, None for none; the
    budget recorded each usage then. A call that succeeded without its last attempt's usage,
    such as a compaction stopped at its reasoning limit, adds the estimate its result carries.
    """
    if not isinstance(outcome, CompletionExecutionSucceeded):
        return None
    if reported and reported[-1] is not None:
        return None
    usage = outcome.result.usage
    return CompletionUsage(
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cache_read_tokens=usage.cached_input_tokens,
        total_tokens=usage.total_tokens,
    )


def _finished_hook(
    attempt: "_ModelAttempt",
    record: Callable[[CompletionUsage | None, bool], Awaitable[None]] | None,
) -> Callable[[CompletionUsage | None, bool], Awaitable[None]]:
    """Report a provider call's usage to the attempt, then to `record` (the budget's)."""

    async def finished(usage: CompletionUsage | None, final: bool) -> None:
        attempt.record_finished(usage)
        if record is not None:
            await record(usage, final)

    return finished


def _builtin_tool_result_reporter(
    pending: PendingAction, live_output: ActionLiveOutputPublisher
) -> ActionResultReporter | None:
    """The partial result reporter of a built-in tool call whose result entry clients see.

    It is the call's partial results target (``show_partial_results_at``): the tool's executor in
    this process, such as a sandbox helper run on the host, reports through it.
    """

    if not isinstance(pending.action, core_protocol.RuntimeBuiltinToolCallAction):
        return None
    if not isinstance(live_output, ActionResultLiveOutputPublisher):
        return None
    action_id = pending.action.action_id
    return ActionResultReporter.open(lambda: live_output.action_result_publisher(action_id))


class _ModelAttempt:
    """Watch one model attempt, and report it to the sink: its start, then exactly one end.

    An attempt is one `execute_observed_completion` call, its retries from the start
    included; a stall retry is a new attempt. The shared `ModelAttemptProgress` decides
    how it ends, and counts its provider calls, as on the Workflow host. Without a sink
    nothing is reported.
    """

    def __init__(self, sink: ObservabilitySink | None, started: ModelAttemptStarted) -> None:
        self._sink = sink
        self._progress = ModelAttemptProgress(started)
        if sink is not None:
            sink.emit(started)

    @property
    def provider_calls(self) -> int:
        """The provider calls the attempt made, its retries in the call included."""
        return self._progress.calls

    def watch(self, provider: CompletionProvider) -> CompletionProvider:
        """Return `provider` with each of its calls recorded."""
        # The local host has no activity retry: a close failure after a completed call must
        # not fail the Turn, so it is logged, never raised.
        return ProgressWatchedProvider(provider, self._progress, close_errors="log")

    def record_finished(self, usage: CompletionUsage | None) -> None:
        self._progress.record_finished(usage)

    def finished(self, outcome: CompletionExecutionResult) -> None:
        if self._sink is not None:
            self._sink.emit(self._progress.finished(outcome))

    def cancelled(self) -> None:
        if self._sink is not None:
            self._sink.emit(self._progress.cancelled())

    def raised(self) -> None:
        if self._sink is not None:
            self._sink.emit(self._progress.raised())


class _ActionCompletionOutput(RestartableCompletionDeltaPublisher, ModelCallRetryReporter):
    def __init__(
        self,
        *,
        action: core_protocol.LLMCallActionVariant,
        publisher: ActionLiveOutputPublisher,
        stall_retry_left: Callable[[], bool],
    ) -> None:
        self._action = action
        self._publisher = publisher
        self._stall_retry_left = stall_retry_left
        self._published = False
        self._published_text = False
        self._muted = False

    def restart(self) -> None:
        if isinstance(self._publisher, RestartableActionLiveOutputPublisher):
            self._publisher.restart_completion(self._action.action_id)
            # The publisher now places the retry's output itself, so a stall before the
            # retry's first output can still get its own retry.
            self._published = False
            self._published_text = False
            return
        self._muted = True

    async def publish(self, delta: ModelCompletionDelta) -> None:
        self._published = True
        if not isinstance(delta, ModelToolCallStartedDelta | ModelToolCallArgumentsDelta):
            self._published_text = True
        if self._muted:
            return
        await self._publisher.publish(self._action.action_id, self._action.purpose, delta)

    async def report_retry(self, retry: ModelCallRetry | None) -> None:
        """Show the call's retry through a publisher that can; other publishers drop it."""
        if isinstance(self._publisher, RetryReportingActionLiveOutputPublisher):
            await self._publisher.publish_model_retry(self._action, retry)

    def stall_ends_call(self) -> bool:
        """Whether a stall ends the call: no retry is left, or one could not continue."""
        return not self._stall_retry_left() or self.cannot_continue_shown_output()

    def cannot_continue_shown_output(self) -> bool:
        """Whether a new attempt of the call could not continue the output shown live.

        It cannot continue text, nor any output a publisher that cannot restart shows: a muted
        publisher still shows the failed attempt's output. A tool call entry alone does not stop
        a new attempt where the publisher can restart: the publisher hands it back, and the new
        attempt completes it when it makes the call, and closes it when it does not.
        """
        if self._published_text:
            return True
        return self._published and not isinstance(
            self._publisher, RestartableActionLiveOutputPublisher
        )

    def hand_back_attempt(self) -> None:
        """Before the call runs again: hand the tool call entries this attempt showed back."""
        if self._published:
            self.restart()


type CompletionProviderFactory = Callable[
    [CompletionConfig, CompletionCatalogueSnapshot | None], CompletionProvider
]


@dataclass(frozen=True, slots=True)
class CompactionProvider:
    """The provider of a separate compaction model, the names its calls report, and its route.

    A completion budget needs ``config``: it prices the compaction calls on it.
    """

    provider: CompletionProvider
    provider_name: str
    model: str
    config: CompletionConfig | None = None

    def __post_init__(self) -> None:
        if self.config is not None and self.config.model != self.model:
            raise ValueError("a compaction provider's model must be its route's model")


@dataclass(frozen=True, slots=True)
class _CompletionRoute:
    """The provider one model call runs on, and the names it reports."""

    provider: CompletionProvider
    provider_name: str
    model: str


class DirectActionExecutor(ActionExecutor, PendingLLMActionExecutor, CompletionRouteExecutor):
    """Run one previously committed Action through explicit effect ports.

    With a provider factory, a refresh can move it to another completion route.
    `compaction` runs the compaction calls on a separate model; None runs them on
    `completion`. `structured_outputs` is what the model's catalogue says about structured
    outputs, None when it says nothing. With a sink, each model attempt reports
    `model_attempt.*` events that carry the `completion_observation_context` of its Turn. With
    a `completion_budget`, a model call starts only once the budget admits it on the route the
    call takes, the compaction model's for a compaction call; a refused call ends as
    `budget_stop_to_action_result` says. `completion_metadata` is the Host's metadata for every
    model call, merged as the Workflow host merges it.
    """

    def __init__(
        self,
        *,
        completion: CompletionProvider,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ]
        | None = None,
        filesystem: FilesystemHandler | None = None,
        completion_provider_name: str,
        completion_model: str,
        sink: ObservabilitySink | None = None,
        first_output_timeout_seconds: float | None = None,
        stream_idle_timeout_seconds: float = STREAM_IDLE_SECONDS,
        response_format: dict[str, JsonValue] | None = None,
        output_type_mapper: ResponseFormatMapper | None = None,
        structured_outputs: bool | None = None,
        completion_policy: CompletionRequestPolicy | None = None,
        completion_factory: CompletionProviderFactory | None = None,
        compaction: CompactionProvider | None = None,
        completion_observation_context: CompletionObservationContext | None = None,
        completion_metadata: CompletionMetadata | None = None,
        completion_config: CompletionConfig | None = None,
        completion_budget: CompletionBudget | None = None,
        session_id: str | None = None,
    ) -> None:
        if completion_budget is not None and completion_config is None:
            raise ValueError("a completion budget needs the completion route")
        # The budget prices calls on the route, so the model the calls report must be its own.
        if completion_config is not None and completion_config.model != completion_model:
            raise ValueError("completion_model must be the completion route's model")
        if completion_budget is not None and compaction is not None and compaction.config is None:
            raise ValueError("a completion budget needs the compaction model's route")
        self._completion_config = completion_config
        self._completion_budget = completion_budget
        self._completion = completion
        self._compaction = compaction
        self._observation_context_for_turn = observation_context_factory(
            completion_observation_context
        )
        self._read_completion_metadata = completion_metadata_reader(completion_metadata)
        self._response_format = response_format
        self._output_type_mapper = output_type_mapper
        self._structured_outputs = structured_outputs
        self._completion_factory = completion_factory
        self._runtime_builtin_tools: dict[
            core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler
        ] = dict(runtime_builtin_tools or {})
        self._filesystem = filesystem
        # Tools a move staged, which take over at the next model call (`stage_tools`).
        self._staged_tools: (
            tuple[
                Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
                FilesystemHandler | None,
                Callable[[], None] | None,
            ]
            | None
        ) = None
        self._completion_provider_name = completion_provider_name
        self._completion_model = completion_model
        self._sink, self._elapsed_targets = _local_sinks(sink)
        self._first_output_timeout_seconds = first_output_timeout_seconds
        self._stream_idle_timeout_seconds = stream_idle_timeout_seconds
        self._completion_policy = completion_policy
        self._session_id = session_id
        self._elapsed_session_id: str | None = session_id or None

    def _bind_elapsed_session(self, session_id: str | None, *, overwrite: bool = True) -> None:
        # Core's task_id falls back to the agent name; elapsed observations carry only
        # real host Session IDs.
        if not overwrite and self._elapsed_session_id is not None:
            return
        self._elapsed_session_id = session_id or None

    def active_builtin_tool(
        self, name: core_protocol.RuntimeBuiltinToolName
    ) -> BuiltinToolHandler | None:
        """Return the built-in tool handler currently executing calls in this step."""
        return self._runtime_builtin_tools.get(name)

    def stage_tools(
        self,
        runtime_builtin_tools: Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
        filesystem: FilesystemHandler | None,
        on_taken: Callable[[], None] | None = None,
    ) -> None:
        """Run the built-in tools and file system of another folder from the next model call.

        A Session that moves during a Turn changes folder between two steps: the tool calls
        the model already made run where it made them, and the next model call's run in the
        new folder. Only the tools this executor runs are replaced, so a policy that turned one
        off keeps it off; those `runtime_builtin_tools` does not name stay. `on_taken` runs when
        they take over, for what moves with them that this executor does not hold.
        """
        self._staged_tools = (dict(runtime_builtin_tools), filesystem, on_taken)

    def _take_staged_tools(self) -> None:
        if self._staged_tools is None:
            return
        tools, filesystem, on_taken = self._staged_tools
        self._staged_tools = None
        self._runtime_builtin_tools = {
            name: tools.get(name, handler) for name, handler in self._runtime_builtin_tools.items()
        }
        self._filesystem = filesystem
        if on_taken is not None:
            on_taken()

    async def execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        reporter = _builtin_tool_result_reporter(pending, live_output)
        try:
            with show_partial_results_at(reporter):
                return await execute_pending_action(
                    pending,
                    live_output,
                    llm_executor=self,
                    runtime_builtin_tools=self._runtime_builtin_tools,
                    filesystem=self._filesystem,
                )
        finally:
            # Before the result commits: it replaces the partial results, and none may follow it.
            if reporter is not None:
                await reporter.aclose(send_unsent=False)

    async def execute_llm_action(
        self,
        pending: PendingLLMAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        # Before the call, so the tools it asks for run in the folder the Session moved to.
        self._take_staged_tools()
        action = pending.action
        request = pending.request
        if request.purpose == "agent":
            try:
                response_format = agent_request_response_format(
                    action.output_type,
                    config_response_format=self._response_format,
                    mapper=self._output_type_mapper,
                    model=self._completion_model,
                    structured_outputs=self._structured_outputs,
                )
            except CompletionError as error:
                return completion_outcome_to_action_result(
                    action,
                    CompletionExecutionFailed(failure=error.failure),
                    completion_events=live_output.completion_event_state(action.action_id),
                )
            request = request.model_copy(update={"response_format": response_format})
        provider, provider_name, model, config = (
            self._completion,
            self._completion_provider_name,
            self._completion_model,
            self._completion_config,
        )
        if request.purpose == "compaction" and self._compaction is not None:
            provider = self._compaction.provider
            provider_name = self._compaction.provider_name
            model = self._compaction.model
            config = self._compaction.config
        route = _CompletionRoute(provider=provider, provider_name=provider_name, model=model)
        budget = self._completion_budget
        if budget is not None:
            assert config is not None
            stop = await budget.admission(config)
            if stop is not None:
                return budget_stop_to_action_result(action, stop)
        # Resolved once per model Action, as on the Workflow host, and only for a call that
        # starts: admission reads the route alone.
        observation_context = self._observation_context_for_turn(action.turn_id)
        request = with_host_completion_metadata(
            request,
            self._read_completion_metadata(),
            observation_context,
        )
        outcome = await self._run_completion(
            pending, request, live_output, route, budget, config, observation_context
        )
        if config is not None and (refused := refused_image_limit(request.purpose, outcome)):
            record_refused_image_limit(config, refused)
        return completion_outcome_to_action_result(
            action,
            name_refused_output_type(outcome, request.response_format, action.output_type),
            completion_events=live_output.completion_event_state(action.action_id),
        )

    async def _run_completion(
        self,
        pending: PendingLLMAction,
        request: CompletionRequestVariant,
        live_output: ActionLiveOutputPublisher,
        route: "_CompletionRoute",
        budget: CompletionBudget | None,
        config: CompletionConfig | None,
        observation_context: ObservationContext | None,
    ) -> CompletionExecutionResult:
        """Run the call, recording in `budget` the usage each provider attempt reports.

        Each attempt's usage is recorded when it finishes, before a retry of it waits, so a
        sibling call admitted during that wait sees it. A reply without usage adds nothing. A
        reply whose usage is estimated, such as a compaction stopped at its reasoning limit,
        adds the estimate once the call ends.
        """
        if budget is None:
            return await self._attempt_completion(
                pending, request, live_output, route, None, observation_context
            )
        assert config is not None
        reported: list[CompletionUsage | None] = []

        # The budget records every usage, final or not: a cut-off call's was billed too.
        async def record(usage: CompletionUsage | None, _final: bool) -> None:
            reported.append(usage)
            if usage is not None:
                await _record_billed_usage(budget.record(usage, config))

        outcome = await self._attempt_completion(
            pending, request, live_output, route, record, observation_context
        )
        estimate = _estimated_usage(reported, outcome)
        if estimate is not None:
            await _record_billed_usage(budget.record(estimate, config))
        return outcome

    async def _attempt_completion(
        self,
        pending: PendingLLMAction,
        request: CompletionRequestVariant,
        live_output: ActionLiveOutputPublisher,
        route: "_CompletionRoute",
        on_finished: Callable[[CompletionUsage | None, bool], Awaitable[None]] | None,
        observation_context: ObservationContext | None,
    ) -> CompletionExecutionResult:
        policy = self._completion_policy or DEFAULT_COMPLETION_REQUEST_POLICY
        # The call's retries at every layer, this one's stall retry included, restart together
        # when the machine sleeps.
        async with sleep_epoch_scope(
            policy.max_time_with_sleep_seconds, policy.retry_seconds_after_sleep
        ) as sleeps:
            # A stall or rerun starts a new attempt, not a new admitted call.
            if not self._elapsed_targets:
                return await self._run_completion_with_retries(
                    pending, request, live_output, route, on_finished, observation_context, sleeps
                )
            session_id = self._elapsed_session_id
            streams = ObservedStreams(route.provider, on_finished)
            route = replace(route, provider=streams)
            admission_id = str(uuid4())
            started_at_unix_ns = time.time_ns()
            started_ns = time.monotonic_ns()
            outcome: _CompletionOutcome = "failed"
            try:
                result = await self._run_completion_with_retries(
                    pending,
                    request,
                    live_output,
                    route,
                    streams.finished,
                    observation_context,
                    sleeps,
                )
                outcome = result.outcome
                return result
            except asyncio.CancelledError:
                outcome = "cancelled"
                raise
            finally:
                elapsed_ns = max(0, time.monotonic_ns() - started_ns)
                ended_at_unix_ns = time.time_ns()
                event = _CompletionElapsed(
                    admission_id=admission_id,
                    session_id=session_id,
                    action_id=pending.action.action_id,
                    turn_id=pending.action.turn_id,
                    started_at_unix_ns=started_at_unix_ns,
                    ended_at_unix_ns=ended_at_unix_ns,
                    elapsed_ns=elapsed_ns,
                    outcome=outcome,
                    observed_output_tokens=streams.tokens,
                    output_token_coverage=streams.coverage,
                )
                for target in self._elapsed_targets:
                    target.emit(event)

    async def _run_completion_with_retries(
        self,
        pending: PendingLLMAction,
        request: CompletionRequestVariant,
        live_output: ActionLiveOutputPublisher,
        route: "_CompletionRoute",
        on_finished: Callable[[CompletionUsage | None, bool], Awaitable[None]] | None,
        observation_context: ObservationContext | None,
        sleeps: SleepEpoch,
    ) -> CompletionExecutionResult:
        action = pending.action
        provider, provider_name, model = route.provider, route.provider_name, route.model
        session_id = self._session_id
        stall_retries = 0
        # The runs of the call after a temporary failure (`runs_again`), counted against
        # `COMPLETION_MAX_ATTEMPTS`; a stall's own retry does not count.
        run = 1
        # Each attempt of the call, stall retries included, as the Workflow host counts every
        # attempt of the call: the wait before a run, the HTTP 500s in a row and the last
        # failure's message read it.
        attempt_number = 1
        seen_sleeps = sleeps.observe()

        def give_retries_back_after_sleep() -> None:
            # A sleep of the machine may have silenced the stream, or cut the network: it gives
            # the stall's retry and the runs back, as at every retry layer of the call.
            nonlocal seen_sleeps, stall_retries, run
            if (now_sleeps := sleeps.observe()) != seen_sleeps:
                seen_sleeps, stall_retries, run = now_sleeps, 0, 1

        def stall_retry_left() -> bool:
            give_retries_back_after_sleep()
            return should_retry_stall(stall_retries)

        # Every provider call of this action gets its own attempt number, stream retries included.
        attempts = itertools.count(1)
        http_500s: Http500Streak | None = None
        while True:
            attempt = _ModelAttempt(
                self._sink,
                model_attempt_started(
                    request,
                    model=model,
                    provider=provider_name,
                    context=observation_context,
                ),
            )

            output = _ActionCompletionOutput(
                action=action,
                publisher=live_output,
                stall_retry_left=stall_retry_left,
            )
            try:
                outcome = await execute_observed_completion(
                    request,
                    attempt.watch(provider),
                    output,
                    sink=self._sink,
                    provider_name=provider_name,
                    model=model,
                    next_attempt=attempts.__next__,
                    on_finished=_finished_hook(attempt, on_finished),
                    first_output_timeout_seconds=self._first_output_timeout_seconds,
                    idle_timeout_seconds=self._stream_idle_timeout_seconds,
                    showed_live_output=output.stall_ends_call,
                    genai_parent=pending.genai_parent,
                    policy=self._completion_policy,
                    retry_reporter=output,
                    session_id=session_id,
                )
            except StreamStalledError:
                attempt.raised()
                # The stall gets its own retry here, with a new request.
                output.hand_back_attempt()
                stall_retries += 1
                attempt_number += 1
                continue
            except asyncio.CancelledError:
                attempt.cancelled()
                raise
            except Exception:
                attempt.raised()
                raise
            attempt.finished(outcome)
            if isinstance(outcome, CompletionExecutionFailed) and runs_again(
                outcome.failure,
                cannot_continue_shown_output=output.cannot_continue_shown_output(),
                provider_calls=attempt.provider_calls,
            ):
                http_500s = http_500_streak(outcome.failure, http_500s, attempt_number)
                stopped = http_500_streak_failure(
                    outcome.failure, http_500s, COMPLETION_MAX_HTTP_500_ATTEMPTS
                )
                give_retries_back_after_sleep()
                if stopped is not None:
                    logger.warning(
                        "Model provider failed the call with HTTP 500 on attempts in a row; not"
                        " running it again",
                        action_id=action.action_id,
                        model=model,
                        attempts=http_500s.attempts if http_500s is not None else None,
                    )
                    outcome = CompletionExecutionFailed(failure=stopped)
                elif run < COMPLETION_MAX_ATTEMPTS:
                    logger.warning(
                        "Running the model call again after a temporary failure",
                        action_id=action.action_id,
                        attempt=attempt_number + 1,
                        error=outcome.failure.message,
                    )
                    output.hand_back_attempt()
                    await asyncio.sleep(
                        rerun_delay_seconds(
                            attempt_number,
                            (
                                self._completion_policy or DEFAULT_COMPLETION_REQUEST_POLICY
                            ).temporary_failure_retry_delay_seconds,
                        )
                    )
                    run += 1
                    attempt_number += 1
                    continue
            if isinstance(outcome, CompletionExecutionFailed):
                outcome = CompletionExecutionFailed(
                    failure=failure_after_retries(outcome.failure, attempt_number)
                )
            return outcome

    def prepare_completion_route(
        self,
        config: CompletionConfig,
        catalogue: CompletionCatalogueSnapshot | None,
        *,
        compaction: CompactionRoute | None = None,
    ) -> Callable[[], None]:
        if self._completion_factory is None:
            raise ValueError(
                "refresh cannot change AgentHarnessState completion on this Host; "
                "open a new Session to use another completion route"
            )
        completion = self._completion_factory(config, catalogue)
        compaction_provider = (
            None
            if compaction is None
            else CompactionProvider(
                provider=self._completion_factory(compaction.config, compaction.catalogue),
                provider_name=completion_config_type(compaction.config),
                model=compaction.config.model,
                config=compaction.config,
            )
        )

        def switch() -> None:
            self._completion = completion
            self._response_format = completion_response_format(config)
            self._output_type_mapper = response_format_mapper(config)
            self._structured_outputs = (
                catalogue.structured_output if catalogue is not None else None
            )
            self._completion_provider_name = completion_config_type(config)
            self._completion_model = config.model
            self._completion_config = config
            self._compaction = compaction_provider

        return switch

    async def abandon(self, pending: PendingAction) -> None:
        """Stop what a built-in call left running, such as a bash call's command; local completion
        adapters keep no semantic callback state."""

        await abandon_builtin_tool(pending, self._runtime_builtin_tools)


__all__ = ["CompactionProvider", "DirectActionExecutor"]
