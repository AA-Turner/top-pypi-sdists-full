"""Complete local Session host for AgentHarnessState-driven Runtime execution."""

import asyncio
import functools
import weakref
from collections.abc import Awaitable, Callable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from datetime import timedelta
from typing import TYPE_CHECKING

from pydantic import JsonValue

from ....app_server.session.models.configuration import AgentHarnessState, KeyedInstructions
from ....core import protocol as core_protocol
from ...agents.execution import AgentRuntimeBinding
from ...capabilities import (
    CapabilityCallbackPort,
    CapabilityRelistResult,
    DirectCapabilityCallableAdapter,
    McpCapabilityHost,
    McpSourceConfiguration,
    McpToolCallRequest,
    McpToolCallResult,
    McpToolCatalog,
    MistralConnectorHost,
)
from ...capabilities.app_tool_calls import (
    DEFAULT_APP_TOOL_CALL_POLICY,
    AppToolCallPolicy,
)
from ...capabilities.binding import DEFAULT_CALLBACK_TIMEOUT, RuntimeCapabilityBinder
from ...capabilities.listing_reuse import ListingReuse
from ...capabilities.manager import CapabilityManager
from ...capabilities.plugin_mount import PluginCatalog, PluginMount
from ...capabilities.registrations import (
    CallableRegistration,
    CapabilityRegistrationRegistry,
)
from ...capabilities.skills import SkillHost
from ...completion.budget import CompletionBudget
from ...completion.config import (
    CompletionConfig,
    build_completion_provider,
    completion_config_type,
    completion_response_format,
    parse_completion_config,
    response_format_mapper,
)
from ...completion.credentials import PerProviderCredentials, ProviderCredentialProvider
from ...completion.metadata import CompletionMetadata
from ...completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...completion.profile import CompletionWarning, RuntimeWarningSink
from ...completion.provider import CompletionProvider
from ...completion.route_catalogue import (
    CatalogueFetcherFactory,
    lookup_completion_catalogue,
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
from ...http_pool import HttpTransportPool
from ...logging import session_log_ids
from ...observability import (
    CompletionObservationContext,
    ObservabilitySink,
    emit_session_start,
    fan_out,
    observe_session_start,
)
from ...process_transport import validate_background_process_configuration
from ...processes import BackgroundProcessGateway
from ...session.callbacks import (
    ApprovalTargetResolver,
    SessionEventCapabilityCallbackPort,
    public_callback_id,
)
from ...session.commands import ContextMessage
from ...session.continuation import SessionContinuation
from ...session.definition import SessionDefinition
from ...session.determinism import DeterminismSource
from ...session.events.production import SessionRelocation
from ...session.events.publisher import SessionEventPublisher
from ...session.instructions import start_instructions_changes
from ...session.intake import DEFAULT_SESSION_INTAKE_LIMITS, SessionIntakeLimits
from ...session.journal import SessionJournal
from ...session.model_wait import DEFAULT_MODEL_WAIT_POLICY, ModelWaitPolicy
from ...session.processes import (
    DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
    DEFAULT_PROCESS_WATCHER_POLICY,
    BackgroundNotificationPolicy,
    ProcessWatcherPolicy,
)
from ...session.program_sleep import SleepToolHandler
from ...session.programs import DEFAULT_PROGRAM_EXECUTION_POLICY, ProgramExecutionPolicy
from ...session.runtime import SessionRuntime
from ...session.state import RuntimeSessionState
from ...session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from ...session.turn_times import TurnTimes
from ...telemetry_metrics_sink import HarnessMetricsSink
from ...tools.handler import BuiltinToolHandler, FilesystemHandler
from ...tools.policy import (
    BuiltinToolPolicy,
    apply_builtin_tool_policy,
    resolve_builtin_tool_policy,
    validate_large_output_configuration,
)
from ...tools.processes import BackgroundProcessToolHandler
from ..completion_notices import CompletionNoticePolicy, public_completion_warnings
from .action_executor import CompactionProvider, DirectActionExecutor
from .conditions import AsyncioSessionConditionWaiter

if TYPE_CHECKING:
    from ...sandbox import SandboxResource

type MovedTools = tuple[
    Mapping[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler],
    FilesystemHandler | None,
    BackgroundProcessGateway | None,
]
"""The built-in tools, file system and background-process gateway of the folder a Session
moves to during a Turn."""


class LocalSessionHost:
    """Open local Harness Sessions from serializable AgentHarnessState and live bindings.

    `completion_observation_context` gives the `model_attempt.*` events that `sink` receives
    safe attributes: one context for every Turn, or a factory keyed by Turn id.
    """

    def __init__(
        self,
        *,
        completion_provider_factory: Callable[
            [CompletionConfig], CompletionProvider
        ] = build_completion_provider,
        journal: SessionJournal,
        event_publisher: SessionEventPublisher,
        determinism: DeterminismSource,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ]
        | None = None,
        callback_port: CapabilityCallbackPort | None = None,
        callback_timeout: timedelta = DEFAULT_CALLBACK_TIMEOUT,
        resolve_approval_target: ApprovalTargetResolver | None = None,
        is_outside_default_scope_approval: Callable[[str], bool] | None = None,
        mcp_host: McpCapabilityHost | None = None,
        connector_host: MistralConnectorHost | None = None,
        skill_host: SkillHost | None = None,
        plugin_mount: PluginMount | None = None,
        plugin_catalog: PluginCatalog | None = None,
        command_environment: core_protocol.CommandEnvironment | None = None,
        large_output: core_protocol.LargeOutputPolicy | None = None,
        bash: core_protocol.BashSettings | None = None,
        catalogs: core_protocol.CatalogPlacement | None = None,
        filesystem: FilesystemHandler | None = None,
        sink: ObservabilitySink | None = None,
        completion_observation_context: CompletionObservationContext | None = None,
        background_process_handler: BackgroundProcessToolHandler | None = None,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY,
        completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
        agents: AgentRuntimeBinding | None = None,
        announce_own_turn: Callable[[str], Awaitable[None]] | None = None,
        catalogue_fetcher_factory: CatalogueFetcherFactory | None = None,
        completion_metadata: CompletionMetadata | None = None,
        provider_credentials: ProviderCredentialProvider | PerProviderCredentials | None = None,
        completion_budget: CompletionBudget | None = None,
        sandbox: "SandboxResource | None" = None,
        http_transport_pool: HttpTransportPool | None = None,
    ) -> None:
        self._completion_budget = completion_budget
        self._sandbox = sandbox
        self._http_transport_pool = http_transport_pool
        self._completion_provider_factory = completion_provider_factory
        self._completion_metadata = completion_metadata
        # None asks the provider's catalogue when the route has one.
        self._catalogue_fetcher_factory = catalogue_fetcher_factory
        # The Session's provider credential, or one per provider; without one the provider reads
        # the environment key.
        self._provider_credentials = provider_credentials
        self._journal = journal
        # One journal is one Session, so this sink shows each profile warning once.
        self._warnings = RuntimeWarningSink(log_completion_warning)
        # Each warning waits here until the Session shows it to clients as a notice.
        self._pending_warnings: list[CompletionWarning] = []
        self._warnings.subscribe(self._pending_warnings.append)
        self._completion_notice_policy = completion_notice_policy
        self._event_publisher = event_publisher
        self._determinism = determinism
        self._runtime_builtin_tools = dict(runtime_builtin_tools or {})
        self._executor: weakref.ref[DirectActionExecutor] | None = None
        self._callback_port = callback_port
        self._callback_timeout = callback_timeout
        self._resolve_approval_target = resolve_approval_target
        self._is_outside_default_scope_approval = is_outside_default_scope_approval
        self._mcp_host = (
            mcp_host
            if mcp_host is not None
            else _McpHttpCapabilityHostOnFirstUse(http_transport_pool=http_transport_pool)
        )
        self._connector_host = connector_host
        self._skill_host = skill_host
        self._plugin_mount = plugin_mount
        self._plugin_catalog = plugin_catalog
        self._command_environment = (
            command_environment or core_protocol.DisabledCommandEnvironment()
        )
        self._large_output = large_output or core_protocol.DisabledLargeOutputPolicy()
        self._bash = bash
        self._catalogs = catalogs
        self._filesystem = filesystem
        self._turn_times = TurnTimes(self._determinism.time_unix_ms)
        # The Harness always records its API metrics next to the Host's own sink.
        self._sink = fan_out(self._turn_times, sink, HarnessMetricsSink(harness_host="local"))
        self._completion_observation_context = completion_observation_context
        self._background_process_handler = background_process_handler
        self._intake_limits = intake_limits
        self._program_policy = program_policy
        self._wait_policy = wait_policy
        self._turn_policy = turn_policy
        self._notification_policy = notification_policy
        self._process_watcher_policy = process_watcher_policy
        self._app_tool_call_policy = app_tool_call_policy
        self._completion_policy = completion_policy
        self._agents = agents
        # Told the id of each Turn the Runtime starts with no command from its controller,
        # such as on a background process end under `builtins.wake_idle_on_commands`.
        self._announce_own_turn = announce_own_turn
        _validate_command_handler_configuration(
            self._command_environment,
            self._runtime_builtin_tools,
        )
        validate_background_process_configuration(
            self._runtime_builtin_tools,
            self._background_process_handler,
            self._command_environment,
        )
        validate_large_output_configuration(self._runtime_builtin_tools, self._large_output)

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
        initial_preview: str = "",
        conversation: core_protocol.ConversationSeed | None = None,
        session_id: str | None = None,
        session_inputs: dict[str, JsonValue] | None = None,
        keyed_instructions: Sequence[KeyedInstructions] = (),
        start_new_actions: bool = True,
        continuation: SessionContinuation | None = None,
        on_created_at: Callable[[int], None] | None = None,
    ) -> SessionRuntime:
        """Prepare capabilities privately and open the local Session Runtime.

        ``keyed_instructions`` are the Session start's. A Session restored from the journal ignores
        them: its live instructions are in its checkpoint.

        With ``start_new_actions=False``, a restored Runtime starts none of its saved Actions
        until a later command or ``serve()`` does.

        ``continuation`` gives a new Session the id epoch of one that continues history an
        earlier Session published, such as a fork; a restore ignores it.
        """

        with session_log_ids(resolve_session_id(agent_config, session_id)):
            started_at_unix_ms = self._determinism.time_unix_ms()
            try:
                restored_state = await self._journal.load()
            except asyncio.CancelledError:
                emit_session_start(
                    self._sink,
                    ("cancelled", "none"),
                    started_at_unix_ms,
                    time_unix_ms=self._determinism.time_unix_ms,
                )
                raise
            except Exception:
                # The Session may be new, and an outage of the journal's store must show as
                # failed Session starts.
                emit_session_start(
                    self._sink,
                    ("failure", "runtime_error"),
                    started_at_unix_ms,
                    time_unix_ms=self._determinism.time_unix_ms,
                )
                raise

            async def open_session() -> SessionRuntime:
                return await self._open_runtime(
                    restored_state,
                    agent_config=agent_config,
                    registrations=registrations,
                    initial_history=initial_history,
                    initial_history_entry_count=initial_history_entry_count,
                    initial_preview=initial_preview,
                    conversation=conversation,
                    session_id=session_id,
                    session_inputs=session_inputs,
                    keyed_instructions=keyed_instructions,
                    start_new_actions=start_new_actions,
                    continuation=continuation,
                    on_created_at=on_created_at,
                )

            if restored_state is not None:
                return await open_session()
            return await observe_session_start(
                self._sink,
                open_session,
                time_unix_ms=self._determinism.time_unix_ms,
                started_at_unix_ms=started_at_unix_ms,
            )

    async def _open_runtime(
        self,
        restored_state: RuntimeSessionState | None,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None,
        initial_history: list[core_protocol.Message] | None,
        initial_history_entry_count: int,
        initial_preview: str,
        conversation: core_protocol.ConversationSeed | None,
        session_id: str | None,
        session_inputs: dict[str, JsonValue] | None,
        keyed_instructions: Sequence[KeyedInstructions],
        start_new_actions: bool,
        continuation: SessionContinuation | None,
        on_created_at: Callable[[int], None] | None = None,
    ) -> SessionRuntime:
        registry = registrations or CapabilityRegistrationRegistry()
        selected_session_inputs = dict(session_inputs) if session_inputs is not None else {}
        # On restore the journaled Session inputs are authoritative and the
        # caller-supplied values are discarded, so the declarations are checked
        # against the journal: restored code may declare an input the Session
        # never received, and that must fail the open, not the first call.
        validate_session_input_declarations(
            agent_config,
            restored_state.session_inputs
            if restored_state is not None
            else selected_session_inputs,
        )
        validate_session_input_schema_isolation(agent_config)
        validate_permission_policy_tools(agent_config, is_subagent=self._opens_subagent_sessions)
        if restored_state is None:
            validate_agent_large_output(
                agent_config, self._large_output, is_subagent=self._opens_subagent_sessions
            )
        builtin_tool_policy = self._resolve_builtin_tool_policy(agent_config)
        stream_idle_seconds = (
            resolve_stream_idle_seconds(agent_config, self._completion_policy)
            if restored_state is None
            else restored_stream_idle_seconds(
                restored_state.stream_idle_timeout_seconds, self._completion_policy
            )
        )
        completion_config = parse_completion_config(agent_config.completion)
        catalogue, compaction_route = await resolve_completion_catalogues(
            completion_config,
            restored_state.completion_catalogue if restored_state is not None else None,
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
        completion = self._build_completion(completion_config, catalogue)
        condition_waiter = AsyncioSessionConditionWaiter()
        runtime_builtin_tools = apply_builtin_tool_policy(
            {
                "self.sleep": SleepToolHandler(
                    condition_waiter, max_sleep_ms=self._program_policy.max_sleep_ms
                ),
                **self._runtime_builtin_tools,
            },
            builtin_tool_policy,
        )
        executor = DirectActionExecutor(
            completion=completion,
            runtime_builtin_tools=runtime_builtin_tools,
            filesystem=self._filesystem,
            completion_provider_name=completion_config_type(completion_config),
            completion_model=completion_config.model,
            sink=self._sink,
            first_output_timeout_seconds=agent_config.first_output_timeout_seconds,
            stream_idle_timeout_seconds=stream_idle_seconds,
            response_format=completion_response_format(completion_config),
            output_type_mapper=response_format_mapper(completion_config),
            structured_outputs=(catalogue.structured_output if catalogue is not None else None),
            completion_policy=self._completion_policy,
            completion_factory=self._build_completion,
            compaction=(
                None
                if compaction_route is None
                else CompactionProvider(
                    provider=self._build_completion(
                        compaction_route.config, compaction_route.catalogue
                    ),
                    provider_name=completion_config_type(compaction_route.config),
                    model=compaction_route.config.model,
                    config=compaction_route.config,
                )
            ),
            completion_observation_context=self._completion_observation_context,
            completion_metadata=self._completion_metadata,
            completion_config=completion_config,
            completion_budget=self._completion_budget,
            session_id=harness_config.task_id,
        )
        executor._bind_elapsed_session(
            session_id
            or (str(self._agents.topology.session_id) if self._agents is not None else None)
        )
        # A move during a Turn stages the new folder's tools on it (`_stage_tools`).
        self._executor = weakref.ref(executor)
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
            initial_preview=initial_preview,
            conversation=conversation,
            journal=self._journal,
            executor=executor,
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
            completion_config=completion_config,
            compaction_route=compaction_route,
            # Nothing records whether a saved call started, so a call the journal holds
            # from an earlier process may have run.
            interrupt_restored_tool_calls=True,
            stream_idle_timeout_seconds=stream_idle_seconds,
            start_new_actions=start_new_actions,
            continuation=continuation,
            on_created_at=on_created_at,
        )
        if self._sandbox is not None and self._sandbox.durability is not None:
            # TODO(in-process-checkpoint-cleanup): this host never calls the coordinator's
            # `session_ended()`, since closing a Runtime here does not end the Session: it can
            # reload over the same sandbox. So the Session's last checkpoint stays until the
            # provider expires it. Done when the host calls `session_ended()` where the Session
            # ends for good, after its sandbox is deleted.
            try:
                from ...sandbox import SandboxCoordinator

                runtime.bind_sandbox_coordinator(
                    SandboxCoordinator(
                        runtime,
                        condition_waiter,
                        sandbox=self._sandbox,
                        session_id=runtime.state.session_id,
                    )
                )
            except BaseException as error:
                # The caller never gets the Runtime, so nothing else would close it.
                try:
                    await runtime.close()
                except Exception as close_error:
                    error.add_note(f"Closing the opened Runtime also failed: {close_error!r}")
                raise
        return runtime

    def active_builtin_tool(
        self, name: core_protocol.RuntimeBuiltinToolName
    ) -> BuiltinToolHandler | None:
        """Return the built-in tool handler currently active for tool calls in this step."""
        executor = None if self._executor is None else self._executor()
        if executor is not None:
            return executor.active_builtin_tool(name)
        return self._runtime_builtin_tools.get(name)

    def _stage_tools(
        self,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ],
        filesystem: FilesystemHandler | None,
        process_gateway: BackgroundProcessGateway | None,
    ) -> None:
        """Run the opened Session's built-in tools and file system from another folder's
        handlers, from its next model call; see `DirectActionExecutor.stage_tools`.

        Only the tools this Host was given are replaced; the others stay. Its background
        processes keep their handler, which holds their records, and start from then on through
        `process_gateway`, as the bash tool runs in that folder.
        """
        executor = None if self._executor is None else self._executor()
        if executor is None:
            raise RuntimeError("Open the Session before moving its tools")
        tools: dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler] = {
            name: runtime_builtin_tools.get(name, handler)
            for name, handler in self._runtime_builtin_tools.items()
        }
        handler = self._background_process_handler
        executor.stage_tools(
            tools,
            filesystem,
            on_taken=(
                None
                if handler is None or process_gateway is None
                else functools.partial(handler.use_gateway, process_gateway)
            ),
        )
        self._runtime_builtin_tools = tools
        self._filesystem = filesystem

    async def refresh(
        self,
        runtime: SessionRuntime,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None = None,
        agent_definition: SessionDefinition | None = None,
        relocation: SessionRelocation | None = None,
        moved_tools: MovedTools | None = None,
        context_messages: Sequence[ContextMessage] = (),
        agents: AgentRuntimeBinding | None = None,
    ) -> None:
        """Refresh a local Session from AgentHarnessState through the Host boundary.

        With `relocation`, the refresh also records the move in history. With `moved_tools`,
        the opened Session runs those built-in tools, that file system and that process gateway
        from its next model call (`_stage_tools`), staged with the commit, so no model call
        starts in between.
        `context_messages` are steered with the commit too, for the same next model call.
        Healthy `http` and `stdio` MCP sources whose listing inputs match the active revision
        reuse their saved listings instead of listing again.
        """

        with session_log_ids(runtime.state.session_id):
            await self._refresh_session(
                runtime,
                agent_config=agent_config,
                registrations=registrations,
                agent_definition=agent_definition,
                relocation=relocation,
                moved_tools=moved_tools,
                context_messages=context_messages,
                agents=agents,
                reuse_listings="healthy_mcp",
            )

    async def relist_capability_sources(
        self,
        runtime: SessionRuntime,
        source_ids: AbstractSet[str],
        *,
        connectors: bool = False,
    ) -> CapabilityRelistResult:
        """List the named MCP sources (and optionally connectors) again and install any change."""

        with session_log_ids(runtime.state.session_id):
            return await runtime.refresh_tools(source_ids, connector_catalog=connectors)

    async def _refresh_session(
        self,
        runtime: SessionRuntime,
        *,
        agent_config: AgentHarnessState,
        registrations: CapabilityRegistrationRegistry | None,
        agent_definition: SessionDefinition | None,
        relocation: SessionRelocation | None,
        moved_tools: MovedTools | None,
        context_messages: Sequence[ContextMessage],
        agents: AgentRuntimeBinding | None = None,
        reuse_listings: ListingReuse | None = None,
    ) -> None:
        # Session inputs are immutable for the Session lifetime, so a refresh
        # that introduces a declaration this Session never received can never
        # satisfy it: reject it before it can go live, naming the consumer —
        # the same start-time gate as open().
        validate_session_input_declarations(
            agent_config,
            runtime.state.session_inputs,
        )
        validate_session_input_schema_isolation(agent_config)
        state = runtime.state
        check_stream_idle_refresh(
            agent_config,
            self._completion_policy,
            session_seconds=restored_stream_idle_seconds(
                state.stream_idle_timeout_seconds, self._completion_policy
            ),
        )
        completion_config = parse_completion_config(agent_config.completion)
        registry = registrations or CapabilityRegistrationRegistry()
        callback_port = self._build_callback_port(state.session_id)
        capability_binder = self._build_capability_binder(
            registry,
            callback_port=callback_port,
        )
        catalogue, compaction_route = await resolve_completion_catalogues(
            completion_config,
            state.completion_catalogue,
            agent_config.compaction_completion,
            self._catalogue_snapshot,
        )

        def install() -> None:
            # Runtime binds agents at commit, before it can dispatch the next Action.
            executor = None if self._executor is None else self._executor()
            if executor is not None and runtime._agents is not None:
                executor._bind_elapsed_session(
                    str(runtime._agents.topology.session_id), overwrite=False
                )
            if moved_tools is not None:
                self._stage_tools(*moved_tools)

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
            completion_config=completion_config,
            compaction_route=compaction_route,
            relocation=relocation,
            on_install=install if agents is not None or moved_tools is not None else None,
            context_messages=context_messages,
            agents=agents,
            reuse_listings=reuse_listings,
        )
        if self._agents is None and runtime._agents is not None:
            self._agents = runtime._agents
        await runtime._stop_stdio_mcp_sources(refresh.replaced_stdio_sources)

    def _build_completion(
        self, config: CompletionConfig, catalogue: CompletionCatalogueSnapshot | None
    ) -> CompletionProvider:
        # The built-in factory also takes the catalogue entry, so the request fits
        # the model the same way the Session's facts do.
        if self._completion_provider_factory is build_completion_provider:
            return build_completion_provider(
                config,
                catalogue=catalogue.entry() if catalogue is not None else None,
                credentials=self._provider_credentials,
                http_transport_pool=self._http_transport_pool,
            )
        return self._completion_provider_factory(config)

    def _take_completion_warnings(self) -> tuple[CompletionWarning, ...]:
        """Take the warnings emitted since the last call; the Session shows them as notices."""
        warnings = tuple(self._pending_warnings)
        self._pending_warnings.clear()
        return public_completion_warnings(warnings, self._completion_notice_policy)

    async def _catalogue_snapshot(
        self, config: CompletionConfig
    ) -> CompletionCatalogueSnapshot | None:
        """Ask the route's catalogue; the process cache answers a repeat."""
        result = await lookup_completion_catalogue(
            config,
            fetcher_factory=self._catalogue_fetcher_factory,
            http_transport_pool=self._http_transport_pool,
            credentials=self._provider_credentials,
            credential_timeout_seconds=self._completion_policy.catalogue_credential_timeout_seconds,
        )
        self._warnings.emit_all(result.warnings)
        return result.snapshot

    def _resolve_builtin_tool_policy(self, agent_config: AgentHarnessState) -> BuiltinToolPolicy:
        return resolve_builtin_tool_policy(
            agent_config,
            runtime_builtin_tools=self._runtime_builtin_tools,
            command_environment=self._command_environment,
            background_process_handler=self._background_process_handler,
        )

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
            public_callback_id=public_callback_id,
            resolve_approval_target=self._resolve_approval_target,
            is_outside_default_scope_approval=self._is_outside_default_scope_approval,
            sink=self._sink,
        )

    def _build_callable_adapter(
        self,
        registration: CallableRegistration,
    ) -> DirectCapabilityCallableAdapter:
        return DirectCapabilityCallableAdapter(registration.callable)


def _validate_command_handler_configuration(
    command_environment: core_protocol.CommandEnvironment,
    runtime_builtin_tools: Mapping[
        core_protocol.RuntimeBuiltinToolName,
        BuiltinToolHandler,
    ],
) -> None:
    has_bash_handler = "file_system.bash" in runtime_builtin_tools
    commands_disabled = isinstance(
        command_environment,
        core_protocol.DisabledCommandEnvironment,
    )
    if commands_disabled and has_bash_handler:
        raise ValueError("disabled command environment cannot install a file_system.bash handler")
    if not commands_disabled and not has_bash_handler:
        raise ValueError("enabled command environment requires a file_system.bash handler")


class _McpHttpCapabilityHostOnFirstUse(McpCapabilityHost):
    """The default HTTP MCP Host, built at its first request.

    Building the Host imports `hosts.mcp_http`, which reads MCP's wire types. On MCP 1, which
    `pyproject.toml` allows and the Harness lock installs, they come from `mcp.types`, which
    loads MCP's client and server stack, so a Session without MCP sources never imports them.
    The first request of the process imports them on the event loop. On MCP 2 the types
    import without that stack, and this saves only `hosts.mcp_http`, the Harness modules it
    imports and the `mcp_types` package. On MCP 1 the import tests of
    `tests/test_session_imports.py` fail without this class.
    """

    def __init__(self, *, http_transport_pool: HttpTransportPool | None) -> None:
        self._http_transport_pool = http_transport_pool
        self._host: McpCapabilityHost | None = None

    async def list_tools(self, source: McpSourceConfiguration) -> McpToolCatalog:
        return await self._host_on_first_use().list_tools(source)

    async def call_tool(self, request: McpToolCallRequest) -> McpToolCallResult:
        return await self._host_on_first_use().call_tool(request)

    def _host_on_first_use(self) -> McpCapabilityHost:
        if self._host is None:
            from ..mcp_http import McpHttpCapabilityHost

            self._host = McpHttpCapabilityHost(http_transport_pool=self._http_transport_pool)
        return self._host


__all__ = ["LocalSessionHost"]
