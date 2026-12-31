"""Complete Workflow Session host for AgentHarnessState-driven Runtime execution."""

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal, cast

import temporalio.exceptions
import temporalio.workflow
from pydantic import JsonValue
from temporalio.exceptions import ActivityError

from ....app_server.session.models.configuration import AgentHarnessState, KeyedInstructions
from ....app_server.session.models.history import HistoryImportEntry
from ....core import protocol as core_protocol
from ...agents.execution import AgentRuntimeBinding
from ...capabilities import (
    CapabilityCallbackPort,
    McpCapabilityHost,
    MistralConnectorHost,
    MistralConnectorListing,
)
from ...capabilities.app_tool_calls import (
    DEFAULT_APP_TOOL_CALL_POLICY,
    AppToolCallPolicy,
)
from ...capabilities.binding import DEFAULT_CALLBACK_TIMEOUT, RuntimeCapabilityBinder
from ...capabilities.listing_reuse import ListingReuse
from ...capabilities.manager import CapabilityManager
from ...capabilities.models import CapabilityConfiguration
from ...capabilities.plugin_mount import PluginCatalog, PluginMount
from ...capabilities.registrations import (
    CallableRegistration,
    CapabilityRegistrationRegistry,
)
from ...capabilities.skills import SkillHost
from ...completion.config import CompletionConfig, parse_completion_config
from ...completion.models import CompletionPurpose
from ...completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...completion.profile import CompletionWarning, RuntimeWarningSink, WarningCode
from ...completion.route_catalogue import (
    RouteCatalogues,
    catalogue_lookups_enabled,
    completion_catalogue_endpoint,
    resolve_completion_catalogues,
)
from ...completion.route_profile import log_completion_warning
from ...completion.state import CompletionCatalogueSnapshot
from ...configuration import (
    agent_program_policy,
    build_capability_configuration_from_agent_config,
    build_harness_config_from_agent_config,
    check_stream_idle_refresh,
    resolve_session_id,
    resolve_stream_idle_seconds,
    restored_stream_idle_seconds,
    validate_agent_large_output,
    validate_permission_policy_tools,
    validate_session_input_declarations,
    validate_session_input_schema_isolation,
)
from ...genai import GenAITraceParent
from ...logging import session_log_ids
from ...observability import (
    CompletionObservationContext,
    ObservabilityEvent,
    ObservabilitySink,
    fan_out,
    observe_session_start,
)
from ...process_transport import validate_background_process_configuration
from ...session.callbacks import PublicCallbackIdMapper, SessionEventCapabilityCallbackPort
from ...session.commands import (
    ContextMessage,
    SessionCommandResult,
    StartTurnCommand,
)
from ...session.configuration import DeclaredBashMaxTimeout, declared_bash_max_timeout
from ...session.continuation import SessionContinuation
from ...session.definition import SessionDefinition
from ...session.determinism import DeterminismSource
from ...session.events.production import tool_result_entry_id
from ...session.events.publisher import SessionEventPublisher
from ...session.imported_history import validate_imported_history_length
from ...session.instructions import start_instructions_changes
from ...session.intake import DEFAULT_SESSION_INTAKE_LIMITS, SessionIntakeLimits
from ...session.model_wait import DEFAULT_MODEL_WAIT_POLICY, ModelWaitPolicy
from ...session.processes import (
    DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
    DEFAULT_PROCESS_WATCHER_POLICY,
    BackgroundNotificationPolicy,
    ProcessWatcherPolicy,
)
from ...session.program_sleep import SleepToolHandler
from ...session.programs import (
    DEFAULT_PROGRAM_EXECUTION_POLICY,
    WORKFLOW_ROUND_DEADLINE_MS,
    ProgramExecutionPolicy,
)
from ...session.runtime import (
    SessionRuntime,
    _require_completed_turn,
)
from ...session.state import RuntimeSessionState
from ...session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from ...session.turn_times import TurnTimes
from ...session.turns import NeverRequestTurnContinuation, TurnContinuationPolicy, TurnRunResult
from ...telemetry_metrics_sink import HarnessMetricsSink
from ...tools.handler import BuiltinToolHandler, FilesystemHandler
from ...tools.policy import (
    SANDBOX_ACCESS_RANK,
    BuiltinToolPolicy,
    apply_builtin_tool_policy,
    resolve_builtin_tool_policy,
    supported_sandbox_access,
    validate_large_output_configuration,
)
from ...tools.processes import BackgroundProcessToolHandler
from ..completion_notices import CompletionNoticePolicy, public_completion_warnings
from .action_executor import WorkflowActionExecutor
from .active_turn import (
    WorkflowActiveTurnCommandBindings,
    WorkflowActiveTurnCommandSource,
)
from .capabilities import (
    WorkflowActivityCallableAdapter,
    WorkflowActivityInvoker,
    WorkflowCapabilityActivityInvoker,
)
from .catalogue import (
    WorkflowCatalogueActivityRequest,
    WorkflowCatalogueActivityResult,
    completion_catalogue,
)
from .completion import COMPLETION_DEADLINE_SECONDS
from .conditions import TemporalWorkflowConditionWaiter, WorkflowConditionWaiter
from .runtime import WorkflowSessionJournal
from .sandbox_activities import require_workflow_bash_max_timeout
from .session_events import WorkflowSessionEventPublisher, WorkflowToolResultTarget

# Asks the catalogue for one route; the default schedules the catalogue activity.
type WorkflowCatalogueLookup = Callable[
    [WorkflowCatalogueActivityRequest], Awaitable[WorkflowCatalogueActivityResult]
]


@dataclass(frozen=True, slots=True)
class WorkflowTurnResult:
    state: RuntimeSessionState
    outcome: TurnRunResult


class WorkflowTurnExecutionError(Exception):
    """Carry committed Runtime state out of an interrupted Host drive."""

    def __init__(self, *, state: RuntimeSessionState, cause: Exception) -> None:
        super().__init__(str(cause))
        self.state = state
        self.cause = cause


def workflow_is_replaying() -> bool:
    """Return whether the caller runs inside Workflow code that is replaying its history.

    The Workflows host uses it to drop sink events and log lines on replay; sinks and loggers
    never call it. Returns ``False`` outside Workflow code, and in a query or an Update validator
    that runs during a replay (new work, so its logs show). Never raises. The Harness loggers
    use it as their replay probe (``mistralai.vibe.harness.runtime.logging``).
    """

    if not temporalio.workflow.in_workflow():
        return False
    try:
        return temporalio.workflow.unsafe.is_replaying_history_events()
    except temporalio.exceptions.TemporalError:
        # No workflow event loop although in_workflow() said so (a test that fakes it).
        return False


class _FirstRunSink:
    """Drop the events Workflow code emits again while it replays its history."""

    def __init__(self, sink: ObservabilitySink) -> None:
        self._sink = sink

    def emit(self, event: ObservabilityEvent) -> None:
        if workflow_is_replaying():
            return
        self._sink.emit(event)


def _host_sink(
    sink: ObservabilitySink | None, replay_sink: ObservabilitySink | None
) -> ObservabilitySink | None:
    first_run = None if sink is None else _FirstRunSink(sink)
    # The replay sink goes first, so a `sink` exporter that reads the replay sink's state
    # sees this event applied.
    return fan_out(replay_sink, first_run)


class WorkflowSessionHost:
    """Open Mistral Workflow Sessions from AgentHarnessState and registered activities.

    `sink` receives the agent and tool events, in deterministic Workflow code:
    its `emit` must return at once, without network, filesystem, or other
    blocking I/O. The host drops every event while Workflow code replays its
    history, so the sink sees each event once. `replay_sink` receives the same
    events, replay included. Its `emit` must also return at once. Use it for
    Workflow state rebuilt from events, such as per-Turn counts. It must not export
    anything, because it sees each event again on replay. Model events come from the
    completion activity: install their sink at worker startup with
    `add_workflow_activity_sink()`. `on_model_call_scheduled` is called with the
    Turn id and the call's purpose in Workflow code just before each model call is
    scheduled, while the Session opens too, and again while Workflow code replays; it
    must return at once.

    `agent_on_restore` says what a Session restored from `restored_state` does when the
    requested `agent_config` differs from the agent it saved, as on a continue-as-new run
    on a newer build of its worker:

    - `"exact"` (the default): the open fails.
    - `"keep"`: the Session runs its saved instructions, permission policy, tools, hooks
      and built-ins. Its model and limits follow the requested ones. What the new code
      lost never fails it: a lost Tool fails its calls, a lost Hook no longer runs (a lost
      pre-tool-call Hook skips the tool calls it would check), a built-in this Host does
      not serve is turned off, and each shows one error notice.
    - `"adopt"`: as `"keep"`, then the Session is refreshed to the requested agent, as
      `refresh` does, keeping its saved `builtins` and `sandbox_access`. If the refresh is
      refused, the Session stays on its saved agent and shows why in an error notice.
    """

    def __init__(
        self,
        *,
        restored_state: RuntimeSessionState | None,
        agent_on_restore: Literal["exact", "keep", "adopt"] = "exact",
        event_publisher: SessionEventPublisher,
        determinism: DeterminismSource,
        completion_http_headers: Mapping[str, str] | None = None,
        completion_http_headers_provider: Callable[[], Awaitable[Mapping[str, str]]] | None = None,
        completion_metadata: Mapping[str, JsonValue] | None = None,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ]
        | None = None,
        callback_port: CapabilityCallbackPort | None = None,
        callback_timeout: timedelta = DEFAULT_CALLBACK_TIMEOUT,
        public_callback_id: PublicCallbackIdMapper | None = None,
        mcp_host: McpCapabilityHost | None = None,
        connector_host: MistralConnectorHost | None = None,
        skill_host: SkillHost | None = None,
        plugin_mount: PluginMount | None = None,
        plugin_catalog: PluginCatalog | None = None,
        activity_invoker: WorkflowCapabilityActivityInvoker | None = None,
        command_environment: core_protocol.CommandEnvironment | None = None,
        large_output: core_protocol.LargeOutputPolicy | None = None,
        bash: core_protocol.BashSettings | None = None,
        catalogs: core_protocol.CatalogPlacement | None = None,
        bash_timeout: core_protocol.BashTimeoutSettings | None = None,
        bash_max_timeout: DeclaredBashMaxTimeout | None = None,
        filesystem: FilesystemHandler | None = None,
        active_turn_command_bindings: WorkflowActiveTurnCommandBindings | None = None,
        condition_waiter: WorkflowConditionWaiter | None = None,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY,
        completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
        sink: ObservabilitySink | None = None,
        replay_sink: ObservabilitySink | None = None,
        completion_observation_context: CompletionObservationContext | None = None,
        background_process_handler: BackgroundProcessToolHandler | None = None,
        runtime_state_commit_sink: Callable[[RuntimeSessionState], None] | None = None,
        agents: AgentRuntimeBinding | None = None,
        announce_own_turn: Callable[[str], Awaitable[None]] | None = None,
        completion_catalogue: WorkflowCatalogueLookup | None = None,
        on_model_call_scheduled: Callable[[str | None, CompletionPurpose], None] | None = None,
    ) -> None:
        if agent_on_restore not in ("exact", "keep", "adopt"):
            raise ValueError(
                f"agent_on_restore must be 'exact', 'keep' or 'adopt', not {agent_on_restore!r}"
            )
        self._restored_state = restored_state
        self._agent_on_restore = agent_on_restore
        self._event_publisher = event_publisher
        # One host per Session, so this sink shows each profile warning once.
        self._warnings = RuntimeWarningSink(log_completion_warning)
        # Each warning waits here until the Session shows it to clients as a notice.
        self._pending_warnings: list[CompletionWarning] = []
        self._warnings.subscribe(self._pending_warnings.append)
        self._completion_notice_policy = completion_notice_policy
        self._determinism = determinism
        self._completion_http_headers = (
            dict(completion_http_headers) if completion_http_headers is not None else None
        )
        self._completion_metadata = dict(completion_metadata or {})
        self._completion_http_headers_provider = completion_http_headers_provider
        self._on_model_call_scheduled = on_model_call_scheduled
        self._runtime_builtin_tools = dict(runtime_builtin_tools or {})
        self._callback_port = callback_port
        self._callback_timeout = callback_timeout
        self._public_callback_id = public_callback_id
        self._mcp_host = mcp_host
        self._connector_host = connector_host
        self._skill_host = skill_host
        self._plugin_mount = plugin_mount
        self._plugin_catalog = plugin_catalog
        self._activity_invoker = activity_invoker
        self._command_environment = command_environment or core_protocol.UnixCommandEnvironment()
        self._large_output = large_output or core_protocol.DisabledLargeOutputPolicy()
        self._bash = bash
        self._catalogs = catalogs
        # The Host's bash timeouts; None is the agents SDK's (see
        # ``build_default_harness_settings``). ``bash_max_timeout`` is the maximum the
        # Session composition resolved once and gave its sandbox too; it must be the one
        # this Host runs. A maximum longer than the sandbox activities allow is refused
        # here, as the Session opens.
        runs = declared_bash_max_timeout(
            bash_timeout,
            setting="the Workflow host's bash maximum timeout (bash_timeout.max_seconds)",
        )
        if bash_max_timeout is not None and bash_max_timeout.seconds != runs.seconds:
            raise ValueError(
                f"{bash_max_timeout.setting} is {bash_max_timeout.seconds}s, but this "
                f"Workflow host runs bash with a {runs.seconds}s maximum: the sandbox and "
                "the host must check the same maximum."
            )
        self._bash_max_timeout = bash_max_timeout or runs
        require_workflow_bash_max_timeout(self._bash_max_timeout)
        self._bash_timeout = bash_timeout
        self._filesystem = filesystem
        self._active_turn_command_bindings = active_turn_command_bindings
        self._condition_waiter = condition_waiter
        self._intake_limits = intake_limits
        self._program_policy = program_policy.with_default_max_round_ms(WORKFLOW_ROUND_DEADLINE_MS)
        self._wait_policy = wait_policy
        self._turn_policy = turn_policy
        self._notification_policy = notification_policy
        self._process_watcher_policy = process_watcher_policy
        self._app_tool_call_policy = app_tool_call_policy
        # The call deadline would end every stream before a default this long could.
        default_idle_seconds = completion_policy.stream_idle_timeout_seconds
        if default_idle_seconds >= COMPLETION_DEADLINE_SECONDS:
            raise ValueError(
                f"The default stream idle limit ({default_idle_seconds:g}s) "
                f"must be below the {COMPLETION_DEADLINE_SECONDS:g} seconds this Workflow host "
                "allows one model call."
            )
        # Resolution must end before the call deadline, so a stuck image degrades to text
        # instead of spending the call deadline and failing the Turn.
        image_source_timeout_seconds = completion_policy.image_source_timeout_seconds
        if image_source_timeout_seconds >= COMPLETION_DEADLINE_SECONDS:
            raise ValueError(
                f"The image source resolution limit ({image_source_timeout_seconds:g}s) "
                f"must be below the {COMPLETION_DEADLINE_SECONDS:g} seconds this Workflow host "
                "allows one model call."
            )
        self._completion_policy = completion_policy
        # The Harness always records its API metrics next to the Host's own sink; like
        # every event on `sink`, they are dropped on replay.
        sink = fan_out(sink, HarnessMetricsSink(harness_host="workflow"))
        # Ahead of the replay filter, so it rebuilds each Turn's intervals on replay.
        self._turn_times = TurnTimes(determinism.time_unix_ms)
        self._sink = fan_out(self._turn_times, _host_sink(sink, replay_sink))
        self._completion_observation_context = completion_observation_context
        self._background_process_handler = background_process_handler
        self._runtime_state_commit_sink = runtime_state_commit_sink
        self._agents = agents
        # Told the id of each Turn the Runtime starts with no command from its controller,
        # such as on a background process end under `builtins.wake_idle_on_commands`. A
        # control plane that reads the Session's events only after its own commands, as
        # the Agents API's projector does, needs the call to read them.
        self._announce_own_turn = announce_own_turn
        self._completion_catalogue = completion_catalogue
        validate_background_process_configuration(
            self._runtime_builtin_tools,
            self._background_process_handler,
            self._command_environment,
        )
        validate_large_output_configuration(self._runtime_builtin_tools, self._large_output)

    @property
    def bash_max_timeout(self) -> DeclaredBashMaxTimeout:
        """The bash maximum this Host runs, which its sandbox must have opened for."""
        return self._bash_max_timeout

    @property
    def _opens_subagent_sessions(self) -> bool:
        return self._agents is not None and self._agents.topology.parent_session_id is not None

    async def open(
        self,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None = None,
        initial_history: list[core_protocol.Message] | None = None,
        initial_history_entry_count: int = 0,
        conversation: core_protocol.ConversationSeed | None = None,
        imported_history: Sequence[HistoryImportEntry] = (),
        session_id: str | None = None,
        start_new_actions: bool = True,
        session_inputs: dict[str, JsonValue] | None = None,
        continuation: SessionContinuation | None = None,
        keyed_instructions: Sequence[KeyedInstructions] = (),
        connector_listing: Awaitable[MistralConnectorListing | None] | None = None,
    ) -> SessionRuntime:
        """Open a long-lived Runtime whose owner exports its state after cleanup.

        ``imported_history`` seeds a new Session from the entries its caller gave at start: the
        model sees them, and the Session publishes them as ``history:import:<i>``, plus an
        interrupted result for each call with no result (``build_imported_history``), before
        its first Turn. A restored Runtime already holds them,
        so it ignores them; a caller passes them only on a Session's first open, never with a
        ``continuation``. ``HistoryImportError`` (content a Session cannot replay, or more than
        ``MAX_IMPORTED_HISTORY_ENTRIES`` entries for a new Session) and the ``ValueError`` for a
        refused combination are plain exceptions: raised in Workflow code, they fail the
        Workflow task, which Temporal retries. A caller checks the entries with
        ``validate_imported_history_length`` and ``build_imported_history`` (which runs
        ``validate_imported_history``) before it starts the Workflow.

        ``keyed_instructions`` are the Session start's. A restored Runtime ignores them: its live
        instructions are in its checkpoint.

        A retained Runtime owns idle process and notification commits directly.
        A separate product snapshot may also subscribe through the commit sink.

        A new Workflow chain that continues a Session an earlier chain published events
        for passes ``SessionContinuation.from_history`` of the Session's stored history,
        with the chain's first execution run id. A restored Runtime keeps the continuation
        it was created with.

        ``connector_listing`` is a ``list_mistral_connectors`` call the caller started while it
        prepared something else. A new Runtime awaits it, within the measured Session start,
        instead of listing its connectors. A restored Runtime still awaits it, then keeps its saved
        connectors, so a caller restoring a Session passes none.
        """

        if self._restored_state is None:
            validate_imported_history_length(imported_history)
        return await self._open(
            agent_config=agent_config,
            registrations=registrations,
            initial_history=initial_history,
            initial_history_entry_count=initial_history_entry_count,
            conversation=conversation,
            imported_history=imported_history,
            session_id=session_id,
            start_new_actions=start_new_actions,
            session_inputs=session_inputs,
            continuation=continuation,
            keyed_instructions=keyed_instructions,
            connector_listing=connector_listing,
        )

    async def run_turn(
        self,
        *,
        agent_config: AgentHarnessState,
        content: str | list[core_protocol.ContentBlock],
        turn_id: str,
        continuation_policy: TurnContinuationPolicy,
        registrations: CapabilityRegistrationRegistry | None = None,
        initial_history: list[core_protocol.Message] | None = None,
        conversation: core_protocol.ConversationSeed | None = None,
        session_id: str | None = None,
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        session_inputs: dict[str, JsonValue] | None = None,
        genai_trace_parent: GenAITraceParent | None = None,
    ) -> WorkflowTurnResult:
        """Open, drive, export, and close one Workflow-hosted Turn.

        ``message_entry_id`` names the public history entry the caller already
        wrote for this user message, so the Turn lists that id rather than the
        Runtime's fallback. ``run_turn_on_runtime`` takes it for the same reason.
        ``context_messages`` is context that a new Turn delivers with its user
        message and records in history; a resumed Turn ignores it.
        """

        if self._background_process_handler is not None and self._runtime_state_commit_sink is None:
            raise ValueError(
                "per-Turn background processes require a WorkflowSessionJournal live commit sink"
            )
        runtime = await self._open(
            agent_config=agent_config,
            registrations=registrations,
            initial_history=initial_history,
            initial_history_entry_count=0,
            conversation=conversation,
            session_id=session_id,
            start_new_actions=False,
            session_inputs=session_inputs,
        )
        try:
            outcome = await runtime.run_or_resume_turn(
                content,
                turn_id=turn_id,
                idempotency_key=idempotency_key,
                message_entry_id=message_entry_id,
                context_messages=context_messages,
                continuation_policy=continuation_policy,
                command_source=self._build_active_turn_command_source(turn_id),
                genai_trace_parent=genai_trace_parent,
            )
            # The next Turn opens a new Runtime: carry what the probe its start began hears back.
            await runtime.settle_failed_source_probe()
        except BaseException as error:
            state = runtime.state
            try:
                await runtime.close()
            except Exception as cleanup_error:
                error.add_note(f"Runtime cleanup also failed: {cleanup_error!r}")
            if not isinstance(error, Exception):
                raise
            raise WorkflowTurnExecutionError(
                state=state,
                cause=error,
            ) from error
        state = runtime.state
        try:
            await runtime.close()
        except Exception as error:
            raise WorkflowTurnExecutionError(
                state=state,
                cause=error,
            ) from error
        return WorkflowTurnResult(state=state, outcome=outcome)

    async def run_turn_on_runtime(
        self,
        runtime: SessionRuntime,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        genai_trace_parent: GenAITraceParent | None = None,
    ) -> list[core_protocol.ContentBlock]:
        """Drive one Turn on a Runtime opened by this Workflow Host.

        Long-lived product Workflows use this operation when they keep one
        Runtime open across several Turns. The Host constructs the active-Turn
        command source so product bindings cannot bypass Harness admission or
        durable acknowledgement rules.
        """

        result = await self.run_or_resume_turn_on_runtime(
            runtime,
            content,
            turn_id=turn_id,
            continuation_policy=NeverRequestTurnContinuation(),
            idempotency_key=idempotency_key,
            message_entry_id=message_entry_id,
            context_messages=context_messages,
            genai_trace_parent=genai_trace_parent,
        )
        return _require_completed_turn(result)

    async def run_or_resume_turn_on_runtime(
        self,
        runtime: SessionRuntime,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        continuation_policy: TurnContinuationPolicy,
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        genai_trace_parent: GenAITraceParent | None = None,
    ) -> TurnRunResult:
        """Drive a Turn until it terminates or reaches a safe continuation boundary."""

        return await runtime.run_or_resume_turn(
            content,
            turn_id=turn_id,
            continuation_policy=continuation_policy,
            idempotency_key=idempotency_key,
            message_entry_id=message_entry_id,
            context_messages=context_messages,
            command_source=self._build_active_turn_command_source(turn_id),
            genai_trace_parent=genai_trace_parent,
        )

    async def admit_turn_start(
        self,
        runtime: SessionRuntime,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        acknowledge_acceptance: Callable[[], Awaitable[None]],
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        genai_trace_parent: GenAITraceParent | None = None,
    ) -> SessionCommandResult:
        """Ask Harness to accept one Start command, then acknowledge its source.

        Long-lived product Workflows call this operation from their signal
        handler. Harness decides whether the Session can start the Turn and
        keeps the accepted receipt until the product acknowledgement succeeds.
        """

        command = StartTurnCommand(
            turn_id=turn_id,
            content=(
                [core_protocol.TextContentBlock(text=content)]
                if isinstance(content, str)
                else list(content)
            ),
            message_entry_id=message_entry_id,
            context_messages=context_messages or [],
            idempotency_key=idempotency_key,
            genai_trace_parent=genai_trace_parent,
        )
        return await runtime.submit_from_source(
            command,
            acknowledge=lambda _result: acknowledge_acceptance(),
        )

    async def resolve_pending_active_turn_commands(
        self,
        runtime: SessionRuntime,
    ) -> None:
        """Resolve queued compare-and-set commands when no Turn driver is active.

        An active Turn owns its command source through ``run_turn_on_runtime``. When
        the Session is idle, the Host still submits queued commands to the same
        Runtime so Core decides their legality and the product receives an
        immediate acknowledgement or rejection.
        """

        source = self._build_active_turn_command_source(None)
        if source is None:
            return
        await runtime.resolve_pending_active_turn_commands(source)

    async def _open(
        self,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None,
        initial_history: list[core_protocol.Message] | None,
        initial_history_entry_count: int,
        conversation: core_protocol.ConversationSeed | None,
        session_id: str | None,
        start_new_actions: bool,
        session_inputs: dict[str, JsonValue] | None = None,
        continuation: SessionContinuation | None = None,
        keyed_instructions: Sequence[KeyedInstructions] = (),
        connector_listing: Awaitable[MistralConnectorListing | None] | None = None,
        imported_history: Sequence[HistoryImportEntry] = (),
    ) -> SessionRuntime:
        with session_log_ids(resolve_session_id(agent_config, session_id)):
            on_saved_agent = self._kept_capabilities() is not None

            async def open_runtime() -> tuple[SessionRuntime, RouteCatalogues]:
                return await self._open_runtime(
                    agent_config=agent_config,
                    registrations=registrations,
                    initial_history=initial_history,
                    initial_history_entry_count=initial_history_entry_count,
                    conversation=conversation,
                    session_id=session_id,
                    # A Session restored on its saved agent starts no new Action before it
                    # adopts the requested agent or keeps the saved one.
                    start_new_actions=start_new_actions and not on_saved_agent,
                    session_inputs=session_inputs,
                    continuation=continuation,
                    keyed_instructions=keyed_instructions,
                    connector_listing=connector_listing,
                    imported_history=imported_history,
                )

            if self._restored_state is not None:
                runtime, catalogues = await open_runtime()
                if on_saved_agent:
                    try:
                        await self._settle_restore_on_saved_agent(
                            runtime,
                            catalogues,
                            agent_config=agent_config,
                            registrations=registrations,
                            start_new_actions=start_new_actions,
                        )
                    except BaseException as error:
                        try:
                            await runtime.close()
                        except BaseException as cleanup_error:
                            error.add_note(f"Runtime cleanup also failed: {cleanup_error!r}")
                        raise
                return runtime
            runtime, _ = await observe_session_start(
                self._sink,
                open_runtime,
                time_unix_ms=self._determinism.time_unix_ms,
            )
            return runtime

    async def _open_runtime(
        self,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None,
        initial_history: list[core_protocol.Message] | None,
        initial_history_entry_count: int,
        conversation: core_protocol.ConversationSeed | None,
        session_id: str | None,
        start_new_actions: bool,
        session_inputs: dict[str, JsonValue] | None,
        continuation: SessionContinuation | None,
        keyed_instructions: Sequence[KeyedInstructions],
        connector_listing: Awaitable[MistralConnectorListing | None] | None,
        imported_history: Sequence[HistoryImportEntry] = (),
    ) -> tuple[SessionRuntime, RouteCatalogues]:
        """Open the Runtime; also return the catalogue answers it opened with."""
        known_connector_listing = None
        if connector_listing is not None:
            # Awaited here, inside the measured Session start: a failed listing fails the start.
            known_connector_listing = await connector_listing
        registry = registrations or CapabilityRegistrationRegistry()
        selected_session_inputs = dict(session_inputs) if session_inputs is not None else {}
        kept = self._kept_capabilities()
        if kept is None:
            # On restore the journaled Session inputs are authoritative; check the
            # declarations against them so restored code declaring an input the
            # Session never received fails the open, not the first call.
            validate_session_input_declarations(
                agent_config,
                (
                    self._restored_state.session_inputs
                    if self._restored_state is not None
                    else selected_session_inputs
                ),
            )
            validate_session_input_schema_isolation(agent_config)
            validate_permission_policy_tools(
                agent_config, is_subagent=self._opens_subagent_sessions
            )
            if self._restored_state is None:
                validate_agent_large_output(
                    agent_config, self._large_output, is_subagent=self._opens_subagent_sessions
                )
            builtin_tool_policy = self._resolve_builtin_tool_policy(agent_config)
        else:
            # A kept Session runs the tools, hooks, policy and built-ins it saved, not the
            # requested ones. This Host serves the saved built-ins it can; the Session
            # turns the others off (`SessionRuntime.open`).
            agent_config, builtin_tool_policy = self._with_served_saved_builtins(agent_config, kept)
        stream_idle_seconds = (
            resolve_stream_idle_seconds(
                agent_config,
                self._completion_policy,
                call_deadline_seconds=COMPLETION_DEADLINE_SECONDS,
            )
            if self._restored_state is None
            else restored_stream_idle_seconds(
                self._restored_state.stream_idle_timeout_seconds, self._completion_policy
            )
        )
        completion = parse_completion_config(agent_config.completion)
        catalogue, compaction_route = await resolve_completion_catalogues(
            completion,
            self._restored_state.completion_catalogue if self._restored_state else None,
            agent_config.compaction_completion,
            self._catalogue_snapshot,
        )
        harness_config = build_harness_config_from_agent_config(
            agent_config,
            session_id=session_id,
            command_environment=self._command_environment,
            large_output=self._large_output,
            bash=self._bash,
            catalogs=self._catalogs,
            builtin_policy=builtin_tool_policy,
            bash_timeout=self._bash_timeout,
            warnings=self._warnings,
            catalogue=catalogue.entry() if catalogue is not None else None,
            compaction_catalogue=(
                compaction_route.catalogue_entry() if compaction_route is not None else None
            ),
            refused_image_limit=catalogue.refused_max_images if catalogue is not None else None,
        )
        callback_port = self._build_callback_port(harness_config.task_id)
        capability_binder = self._build_capability_binder(
            registry,
            callback_port=callback_port,
        )
        workflow_event_publisher = (
            self._event_publisher
            if isinstance(self._event_publisher, WorkflowSessionEventPublisher)
            else None
        )
        condition_waiter = self._condition_waiter or TemporalWorkflowConditionWaiter()
        runtime_builtin_tools = apply_builtin_tool_policy(
            {
                "self.sleep": SleepToolHandler(
                    condition_waiter, max_sleep_ms=self._program_policy.max_sleep_ms
                ),
                **self._runtime_builtin_tools,
            },
            builtin_tool_policy,
        )
        runtime = await SessionRuntime._open_from_host(
            condition_waiter=condition_waiter,
            intake_limits=self._intake_limits,
            program_policy=agent_program_policy(agent_config, self._program_policy),
            wait_policy=self._wait_policy,
            turn_policy=self._turn_policy,
            notification_policy=self._notification_policy,
            process_watcher_policy=self._process_watcher_policy,
            app_tool_call_policy=self._app_tool_call_policy,
            config=harness_config,
            initial_history=initial_history or [],
            initial_history_entry_count=initial_history_entry_count,
            conversation=conversation,
            imported_history=imported_history,
            journal=WorkflowSessionJournal(
                self._restored_state,
                commit_sink=self._runtime_state_commit_sink,
            ),
            executor=WorkflowActionExecutor(
                completion=completion,
                completion_http_headers=self._completion_http_headers,
                completion_http_headers_provider=self._completion_http_headers_provider,
                completion_metadata=self._completion_metadata,
                runtime_builtin_tools=runtime_builtin_tools,
                filesystem=self._filesystem,
                session_event_publisher=workflow_event_publisher,
                session_id=(
                    self._restored_state.session_id
                    if self._restored_state is not None
                    else harness_config.task_id
                ),
                completion_observation_context=self._completion_observation_context,
                first_output_timeout_seconds=agent_config.first_output_timeout_seconds,
                stream_idle_timeout_seconds=stream_idle_seconds,
                completion_catalogue=catalogue,
                completion_policy=self._completion_policy,
                compaction=compaction_route,
                on_model_call_scheduled=self._on_model_call_scheduled,
                on_model_call_returned=self._turn_times.model_call_returned,
            ),
            event_publisher=self._event_publisher,
            determinism=self._determinism,
            callback_port=callback_port,
            callback_timeout=self._callback_timeout,
            capability_configuration=build_capability_configuration_from_agent_config(agent_config),
            capability_manager=CapabilityManager(
                capability_binder=capability_binder,
                mcp_host=self._mcp_host,
                connector_host=self._connector_host,
                skill_host=self._skill_host,
                plugin_mount=self._plugin_mount,
                plugin_catalog=self._plugin_catalog,
            ),
            sink=self._sink,
            turn_times=self._turn_times,
            start_new_actions=start_new_actions,
            background_process_handler=(
                self._background_process_handler
                if builtin_tool_policy.allows_background_processes()
                else None
            ),
            session_inputs=selected_session_inputs,
            start_instructions=start_instructions_changes(keyed_instructions),
            agents=self._agents,
            wake_idle_on_commands=builtin_tool_policy.wake_idle_on_commands,
            announce_own_turn=self._announce_own_turn,
            completion_catalogue=catalogue,
            completion_warnings=self._take_completion_warnings(),
            completion_config=completion,
            compaction_route=compaction_route,
            stream_idle_timeout_seconds=stream_idle_seconds,
            continuation=continuation,
            is_cancellation=temporalio.exceptions.is_cancelled_exception,
            keep_saved_agent=kept is not None,
            known_connector_listing=known_connector_listing,
        )
        return runtime, (catalogue, compaction_route)

    def _kept_capabilities(self) -> CapabilityConfiguration | None:
        """The capability configuration a Session restored on its saved agent saved.

        None when the Host restores none that way. A state saved before its capabilities
        were recorded keeps none: its Session prepares the requested ones, as any restore
        of it does.
        """
        state = self._restored_state
        if (
            self._agent_on_restore == "exact"
            or state is None
            or not state.capability_materializations
        ):
            return None
        return state.capability_materializations[state.active_capability_revision].configuration

    def _with_served_saved_builtins(
        self, agent_config: AgentHarnessState, saved: CapabilityConfiguration
    ) -> tuple[AgentHarnessState, BuiltinToolPolicy]:
        """`agent_config` with the saved built-ins, narrowed to what this Host serves."""
        supported = supported_sandbox_access(self._runtime_builtin_tools, self._command_environment)
        access = saved.sandbox_access
        if access is not None and SANDBOX_ACCESS_RANK[access] > SANDBOX_ACCESS_RANK[supported]:
            access = supported
        agent_config = agent_config.model_copy(
            update={"sandbox_access": access, "builtins": saved.builtins}
        )
        try:
            return agent_config, self._resolve_builtin_tool_policy(agent_config)
        except ValueError:
            # It saved background processes, which this Host cannot run.
            agent_config = agent_config.model_copy(
                update={
                    "builtins": saved.builtins.model_copy(update={"background_processes": None})
                }
            )
            return agent_config, self._resolve_builtin_tool_policy(agent_config)

    async def _settle_restore_on_saved_agent(
        self,
        runtime: SessionRuntime,
        catalogues: RouteCatalogues,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None,
        start_new_actions: bool,
    ) -> None:
        """Adopt the requested agent or keep the saved one, then let the Session start.

        `catalogues` are the answers the open got, for the same completion routes.
        """
        kept = runtime.kept_restore
        not_adopted: str | None = None
        if self._agent_on_restore == "adopt" and kept is not None and kept.differs:
            saved = self._kept_capabilities()
            assert saved is not None
            # The saved built-ins and sandbox access stay, as the open narrowed them to what
            # this Host serves: the Session's sandbox was set up for them, and a refresh
            # cannot change them.
            adopted, _ = self._with_served_saved_builtins(agent_config, saved)
            try:
                # Whether the agent differs depends on the code that runs, so a replay on
                # edited code adopts where the recorded run did not: the adoption must
                # not ask the catalogue again, nor list a source the edit left as it was.
                await self._refresh_session(
                    runtime,
                    runtime.state,
                    agent_config=adopted,
                    registrations=registrations,
                    agent_definition=(
                        self._agents.definition.model_copy(update={"agent_config": adopted})
                        if self._agents is not None
                        else None
                    ),
                    start_new_actions=False,
                    catalogues=catalogues,
                    reuse_listings="unchanged",
                )
            except ValueError as refusal:
                not_adopted = str(refusal)
            else:
                await runtime.settle_kept_restore(adopted=True, start_new_actions=start_new_actions)
                return
        await runtime.settle_kept_restore(
            not_adopted=not_adopted, start_new_actions=start_new_actions
        )

    def _resolve_builtin_tool_policy(self, agent_config: AgentHarnessState) -> BuiltinToolPolicy:
        return resolve_builtin_tool_policy(
            agent_config,
            runtime_builtin_tools=self._runtime_builtin_tools,
            command_environment=self._command_environment,
            background_process_handler=self._background_process_handler,
        )

    def _build_active_turn_command_source(
        self,
        turn_id: str | None,
    ) -> WorkflowActiveTurnCommandSource | None:
        if self._active_turn_command_bindings is None:
            return None
        return WorkflowActiveTurnCommandSource(
            turn_id=turn_id,
            bindings=self._active_turn_command_bindings,
            condition_waiter=self._condition_waiter,
        )

    async def refresh(
        self,
        runtime: SessionRuntime,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None = None,
        agent_definition: SessionDefinition | None = None,
        on_install: Callable[[], None] | None = None,
        reuse_listings: ListingReuse | None = None,
    ) -> None:
        """Refresh a Workflow Session from AgentHarnessState through the Host boundary.

        `on_install` runs with the install, before the Session runs anything on it. With
        `reuse_listings`, the sources the active revision listed keep their saved listings
        (`ListingReuse` says which) instead of listing again.
        """

        state = runtime.state
        with session_log_ids(state.session_id):
            await self._refresh_session(
                runtime,
                state,
                agent_config=agent_config,
                registrations=registrations,
                agent_definition=agent_definition,
                on_install=on_install,
                reuse_listings=reuse_listings,
            )

    async def refresh_agent_config(
        self,
        runtime: SessionRuntime,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None = None,
        on_install: Callable[[], None] | None = None,
        reuse_listings: ListingReuse | None = None,
    ) -> None:
        """Refresh a Workflow Session to `agent_config`, keeping the rest of its agent.

        New capabilities apply from the next Turn; another model applies from the next model call.
        `on_install` runs with the install, before the Session runs anything on it. With
        `reuse_listings="active"`, as for a change of the model alone, the MCP sources and
        connectors configured as before keep their listings: a source that times out then
        removes no tool.
        """

        await self.refresh(
            runtime,
            agent_config=agent_config,
            registrations=registrations,
            on_install=on_install,
            reuse_listings=reuse_listings,
            agent_definition=(
                self._agents.definition.model_copy(update={"agent_config": agent_config})
                if self._agents is not None
                else None
            ),
        )

    def set_root_customization(
        self, runtime: SessionRuntime, root_customization: dict[str, JsonValue] | None
    ) -> None:
        """Start the children that `runtime` spawns from now on from `root_customization`: the
        Host's customization of the root, which a configuration change during the Session made."""

        runtime._set_root_customization(root_customization)

    async def _refresh_session(
        self,
        runtime: SessionRuntime,
        state: RuntimeSessionState,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None,
        agent_definition: SessionDefinition | None,
        start_new_actions: bool = True,
        catalogues: RouteCatalogues | None = None,
        reuse_listings: ListingReuse | None = None,
        on_install: Callable[[], None] | None = None,
    ) -> None:
        # Session inputs are immutable for the Session lifetime, so a refresh
        # that introduces a declaration this Session never received can never
        # satisfy it: reject it before it can go live, naming the consumer —
        # the same start-time gate as open().
        validate_session_input_declarations(
            agent_config,
            state.session_inputs,
        )
        validate_session_input_schema_isolation(agent_config)
        check_stream_idle_refresh(
            agent_config,
            self._completion_policy,
            session_seconds=restored_stream_idle_seconds(
                state.stream_idle_timeout_seconds, self._completion_policy
            ),
            call_deadline_seconds=COMPLETION_DEADLINE_SECONDS,
        )
        if self._agents is not None and (
            agent_definition is None or agent_definition.agent_config != agent_config
        ):
            raise ValueError(
                "Refreshing an agent-enabled Host requires the exact portable definition"
            )
        completion = parse_completion_config(agent_config.completion)
        registry = registrations or CapabilityRegistrationRegistry()
        callback_port = self._build_callback_port(state.session_id)
        capability_binder = self._build_capability_binder(
            registry,
            callback_port=callback_port,
        )
        if catalogues is None:
            catalogues = await resolve_completion_catalogues(
                completion,
                state.completion_catalogue,
                agent_config.compaction_completion,
                self._catalogue_snapshot,
            )
        catalogue, compaction_route = catalogues
        refresh = await runtime._refresh_from_host(
            build_capability_configuration_from_agent_config(agent_config),
            base_config=build_harness_config_from_agent_config(
                agent_config,
                session_id=state.base_config.task_id,
                command_environment=self._command_environment,
                large_output=self._large_output,
                bash=self._bash,
                catalogs=self._catalogs,
                builtin_policy=self._resolve_builtin_tool_policy(agent_config),
                bash_timeout=self._bash_timeout,
                warnings=self._warnings,
                catalogue=catalogue.entry() if catalogue is not None else None,
                compaction_catalogue=(
                    compaction_route.catalogue_entry() if compaction_route is not None else None
                ),
                refused_image_limit=(
                    catalogue.refused_max_images if catalogue is not None else None
                ),
            ),
            capability_manager=CapabilityManager(
                capability_binder=capability_binder,
                mcp_host=self._mcp_host,
                connector_host=self._connector_host,
                skill_host=self._skill_host,
                plugin_mount=self._plugin_mount,
                plugin_catalog=self._plugin_catalog,
            ),
            agent_definition=agent_definition,
            completion_catalogue=catalogue,
            completion_warnings=self._take_completion_warnings(),
            completion_config=completion,
            compaction_route=compaction_route,
            start_new_actions=start_new_actions,
            reuse_listings=reuse_listings,
            on_install=on_install,
        )
        await runtime._stop_stdio_mcp_sources(refresh.replaced_stdio_sources)

    def _take_completion_warnings(self) -> tuple[CompletionWarning, ...]:
        """Take the warnings emitted since the last call; the Session shows them as notices."""
        warnings = tuple(self._pending_warnings)
        self._pending_warnings.clear()
        return public_completion_warnings(warnings, self._completion_notice_policy)

    async def _catalogue_snapshot(
        self, config: CompletionConfig
    ) -> CompletionCatalogueSnapshot | None:
        """Ask the catalogue activity once."""
        if (endpoint := completion_catalogue_endpoint(config)) is None:
            return None
        lookup = self._completion_catalogue
        if lookup is None:
            if not catalogue_lookups_enabled():
                return None
            lookup = completion_catalogue
        try:
            result = await lookup(
                WorkflowCatalogueActivityRequest(
                    provider=config, http_headers=self._completion_http_headers
                )
            )
        except ActivityError as error:
            # A catalogue never fails the Session: save an empty snapshot, as a failed
            # lookup inside the activity does, and open on the next source.
            self._warnings.emit(
                CompletionWarning(
                    WarningCode.CATALOGUE_UNAVAILABLE,
                    endpoint,
                    f"the model catalogue at {endpoint} is unavailable "
                    f"({error.cause or error}); using the next source",
                )
            )
            return CompletionCatalogueSnapshot.of(endpoint, config.model, None)
        for warning in result.warnings:
            self._warnings.emit(warning.warning())
        return result.snapshot

    def _build_capability_binder(
        self,
        registry: CapabilityRegistrationRegistry,
        *,
        callback_port: CapabilityCallbackPort | None,
    ) -> RuntimeCapabilityBinder:
        return RuntimeCapabilityBinder(
            registry=registry,
            callable_adapter_factory=self._build_callable_adapter,
            callback_port=callback_port,
            callback_timeout=self._callback_timeout,
        )

    def _build_callback_port(
        self,
        session_id: str,
    ) -> CapabilityCallbackPort | None:
        if self._callback_port is None:
            return None
        return SessionEventCapabilityCallbackPort(
            self._callback_port,
            session_id=session_id,
            event_publisher=self._event_publisher,
            time_unix_ms=self._determinism.time_unix_ms,
            public_callback_id=self._public_callback_id,
            sink=self._sink,
        )

    def _build_callable_adapter(
        self,
        registration: CallableRegistration,
    ) -> WorkflowActivityCallableAdapter:
        return WorkflowActivityCallableAdapter(
            cast(
                Callable[..., Awaitable[object]],
                registration.callable,
            ),
            invoker=self._activity_invoker,
            result_target=self._tool_result_target,
        )

    def _tool_result_target(self, action_id: str) -> WorkflowToolResultTarget | None:
        if not isinstance(self._event_publisher, WorkflowSessionEventPublisher):
            return None
        return self._event_publisher.tool_result_target(tool_result_entry_id(action_id))


__all__ = [
    "WorkflowActivityInvoker",
    "WorkflowCapabilityActivityInvoker",
    "WorkflowSessionHost",
    "WorkflowTurnExecutionError",
    "WorkflowTurnResult",
    "workflow_is_replaying",
]
