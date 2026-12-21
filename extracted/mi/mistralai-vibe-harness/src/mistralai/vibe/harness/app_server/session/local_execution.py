"""One loaded local worker and its independently retained Session record."""

import asyncio
import contextlib
import dataclasses
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, assert_never, cast
from uuid import UUID, uuid4

from pydantic import TypeAdapter

from ...core import protocol as core_protocol
from ...core._native import ContextDoesNotFitError
from ...runtime.agents.commands import SESSION_FAILED_ERROR_CODE
from ...runtime.agents.control_plane import SessionControlPlaneError, SessionLoss
from ...runtime.agents.execution import AgentRuntimeBinding
from ...runtime.agents.policy import SubagentPolicy
from ...runtime.capabilities import (
    DEFAULT_CALLBACK_TIMEOUT,
    ApprovalCallbackInvocation,
    CapabilityRegistrationRegistry,
    McpCapabilityHost,
    MistralConnectorHost,
    SkillHost,
)
from ...runtime.capabilities.app_tool_calls import (
    DEFAULT_APP_TOOL_CALL_POLICY,
    AppToolCallNotRecordedError,
    AppToolCallPolicy,
    AppToolCallRefusedError,
    tool_call_response,
)
from ...runtime.capabilities.models import PLUGIN_SERVER_IDLE_SECONDS
from ...runtime.capabilities.plugin_mount import PluginCatalog, PluginMount
from ...runtime.completion.budget import CompletionBudget
from ...runtime.completion.config import CompletionConfig, build_completion_provider
from ...runtime.completion.credentials import PerProviderCredentials, ProviderCredentialProvider
from ...runtime.completion.metadata import CompletionMetadata
from ...runtime.completion.policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
from ...runtime.completion.provider import CompletionProvider
from ...runtime.completion.route_catalogue import CatalogueFetcherFactory
from ...runtime.content import (
    content_refusal_text,
    to_core_content,
    to_model_json_text,
    web_images_as_links,
)
from ...runtime.genai import GenAIRootTraceParent
from ...runtime.hosts.local.callbacks import InMemoryCapabilityCallbackPort
from ...runtime.hosts.local.determinism import LocalDeterminismSource
from ...runtime.hosts.local.journal import InMemorySessionJournal
from ...runtime.hosts.local.session import LocalSessionHost, MovedTools
from ...runtime.http_pool import HttpTransportPool
from ...runtime.logging import get_logger, session_log_ids
from ...runtime.model import keep_unknown_fields
from ...runtime.observability import ObservabilitySink, ObservationContext
from ...runtime.session.background_processes import (
    ProcessControlError,
    ProcessOutputInterruptedError,
)
from ...runtime.session.callbacks import (
    ApprovalFileTarget,
    approval_requests_outside_default_scope,
    build_capability_callback_result,
    public_callback_id,
)
from ...runtime.session.commands import (
    TURN_NOT_ACTIVE_CODE,
    ContextMessage,
    InstructionsCommand,
    InterruptTurnCommand,
    SendMessageCommand,
    SessionCommand,
    SessionCommandAccepted,
    SessionCommandBusy,
    SessionCommandRejected,
    SessionCommandResult,
    StartTurnCommand,
    SteerTurnCommand,
    is_busy_rejection,
    is_turn_running_rejection,
)
from ...runtime.session.configuration import (
    MOVE_WRITABLE_CONFIG_FIELDS,
    WRITABLE_CONFIG_FIELDS,
    immutable_config_message,
    refused_config_fields,
)
from ...runtime.session.definition import SessionDefinition
from ...runtime.session.determinism import DeterminismSource
from ...runtime.session.events.production import SessionRelocation
from ...runtime.session.events.publisher import SessionEventPublisher
from ...runtime.session.events.state import SessionEventBatch
from ...runtime.session.fork import (
    ForkCut,
    ForkRefusedError,
    ForkTurnActiveError,
    fork_continuation,
    plan_fork,
)
from ...runtime.session.initial_turn import (
    InitialTurnRefusedError,
    build_initial_turn_command,
    raise_if_initial_turn_refused,
)
from ...runtime.session.instructions import (
    build_instructions_command,
    read_instructions_result,
)
from ...runtime.session.intake import DEFAULT_SESSION_INTAKE_LIMITS, SessionIntakeLimits
from ...runtime.session.journal import SessionJournal
from ...runtime.session.manual_compaction import ContextCompactionFailed
from ...runtime.session.model_wait import DEFAULT_MODEL_WAIT_POLICY, ModelWaitPolicy
from ...runtime.session.preview import first_prompt_preview
from ...runtime.session.processes import (
    DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
    DEFAULT_PROCESS_WATCHER_POLICY,
    BackgroundNotificationPolicy,
    ProcessWatcherPolicy,
)
from ...runtime.session.programs import DEFAULT_PROGRAM_EXECUTION_POLICY, ProgramExecutionPolicy
from ...runtime.session.rewind import RewindRefusedError, plan_rewind
from ...runtime.session.runtime import RefreshTurnActiveError, SessionRuntime
from ...runtime.session.state import RuntimeSessionState
from ...runtime.session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from ...runtime.tools.handler import BuiltinToolHandler, FilesystemHandler
from ...runtime.tools.models import ToolExecutionResult
from ...runtime.tools.processes import BackgroundProcessToolHandler
from ...runtime.tools.sandbox import (
    OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS,
    allow_outside_default_scope_for_call,
)
from ...sandbox_helpers.results import SandboxToolError
from ...session_values import CancelledCause, ProtocolError
from .local_admission import LocalMessageAdmission, LocalMessageFiles, message_content
from .local_lifetime import finish_local_cleanup
from .local_record import (
    RETAINED_RECORD_PROCEDURES,
    LocalSessionBackgroundProcessError,
    LocalSessionBusyError,
    LocalSessionCallbackRejectedError,
    LocalSessionCallbackSettledError,
    LocalSessionClosedError,
    LocalSessionCompactionFailedError,
    LocalSessionConfigRejectedError,
    LocalSessionForkRejectedError,
    LocalSessionInstructionsRejectedError,
    LocalSessionMessageRejectedError,
    LocalSessionProcedureError,
    LocalSessionRecord,
    LocalSessionRewindPendingError,
    LocalSessionRewindRejectedError,
    LocalSessionTurnConflictError,
    build_callbacks_tree,
    check_page_request,
)
from .local_store import LocalMessageReceipt
from .models.base import SessionModel
from .models.callbacks import ApprovalCallback, EncryptedCallbackResult
from .models.common import EncryptedValue, OutputType
from .models.configuration import AgentConfig
from .models.content import (
    ContentBlock,
    EmbeddedResourceContentBlock,
    TextContentBlock,
)
from .models.events import (
    CallbackResolvedEvent,
    ClientTransportStreamItem,
    HistoryRewoundEvent,
)
from .models.history import (
    CheckpointHistoryEntry,
    HistoryEntry,
    HistoryImportEntry,
    HistoryImportMessage,
    HistoryImportReasoning,
    HistoryImportSnapshot,
    HistoryImportToolCall,
    HistoryImportToolResult,
    MessageHistoryEntry,
    ReasoningHistoryEntry,
    ToolCallHistoryEntry,
    ToolResultHistoryEntry,
)
from .models.state import Page, Session, SessionState, TurnState
from .procedures.session import (
    BackgroundProcessOutputChunk,
    BackgroundProcessOutputParams,
    BackgroundProcessStopParams,
    BackgroundProcessStopResponse,
    BranchingRewindParams,
    BranchingRewindResponse,
    CallbackResultParams,
    CallbackResultResponse,
    CallbacksTreeParams,
    ConfigWriteParams,
    ConfigWriteResponse,
    EventsReadParams,
    InfoParams,
    InfoResponse,
    InstructionsDeleteParams,
    InstructionsDeleteResponse,
    InstructionsUpsertParams,
    InstructionsUpsertResponse,
    MessageSendParams,
    MessageSendResponse,
    Procedure,
    ServerInfo,
    SessionCompactParams,
    SessionCompactResponse,
    SessionReadParams,
    SessionReadResponse,
    SessionStartParams,
    SessionStartResponse,
    ToolCallParams,
    ToolCallResponse,
    TurnInterruptParams,
    TurnInterruptResponse,
    TurnStartParams,
    TurnStartResponse,
    TurnSteerParams,
    TurnSteerResponse,
    app_server_capability,
)
from .procedures.session import ContextMessage as SessionContextMessage
from .transport import (
    SessionBusyError,
    SessionTransport,
    UnsupportedSessionProcedureError,
)

if TYPE_CHECKING:
    from ...runtime.sandbox import SandboxResource

logger = get_logger(__name__)

LOCAL_SESSION_PROCEDURES: tuple[Procedure, ...] = (
    "app_server/session/start",
    "app_server/session/compact",
    "app_server/session/read",
    "app_server/session/history/list",
    "app_server/session/turns/list",
    "app_server/session/message/send",
    "app_server/session/instructions/upsert",
    "app_server/session/instructions/delete",
    "app_server/session/turn/start",
    "app_server/session/turn/steer",
    "app_server/session/turn/interrupt",
    "app_server/session/config/read",
    "app_server/session/config/write",
    "app_server/session/tool/call",
    "app_server/session/callback/result",
    "app_server/session/callbacks/tree",
    "app_server/session/events/read",
    "app_server/session/backgroundProcess/output",
    "app_server/session/backgroundProcess/stop",
)
# How long a rewind waits for a Session with no running Turn to settle its last one.
_REWIND_SETTLE_SECONDS = 5.0
# The branching procedures the local transport serves.
LOCAL_BRANCHING_PROCEDURES: tuple[Procedure, ...] = ("app_server/branching/rewind",)
# A busy Session is retried at a fixed interval: the busy window is one
# `pre_agent_turn` Hook, and retries commit nothing.
_SEND_MESSAGE_BUSY_BUDGET_SECONDS = 30.0
_SEND_MESSAGE_BUSY_RETRY_SECONDS = 0.5
_UNSUPPORTED_LOCAL_PROCEDURE_REASONS = {
    # A fork is a new root Session, which only a Session manager can create.
    "app_server/session/fork": "a single-Session transport cannot create the fork's Session",
    "app_server/session/history/clear": "history clear is not implemented by the local Host",
    "app_server/session/plugin/info": "plugin inventory is not implemented by the local Host",
    "app_server/session/plugin/reload": "plugin reload is not implemented by the local Host",
}


class _OutsideDefaultScopeToolHandler(BuiltinToolHandler):
    """Apply a consumed one-call outside-default-scope opt-in only to its matching file call."""

    def __init__(
        self,
        delegate: BuiltinToolHandler,
        consume_grant: Callable[[core_protocol.RuntimeBuiltinToolCallAction], Path | None],
    ) -> None:
        self._delegate = delegate
        self._consume_grant = consume_grant

    def resolve_outside_default_scope_path(self, requested: str) -> Path | None:
        resolver = getattr(self._delegate, "resolve_outside_default_scope_path", None)
        if not callable(resolver):
            return None
        resolved = resolver(requested)
        return resolved if isinstance(resolved, Path) else None

    def is_outside_default_scope_path(self, requested: str, resolved: Path) -> bool | None:
        checker = getattr(self._delegate, "is_outside_default_scope_path", None)
        if not callable(checker):
            return None
        result = checker(requested, resolved)
        return result if isinstance(result, bool) else None

    async def execute(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> ToolExecutionResult:
        authorized_path = self._consume_grant(action)
        if authorized_path is not None:
            with allow_outside_default_scope_for_call(authorized_path):
                return await self._delegate.execute(action)
        return await self._delegate.execute(action)


class LocalSessionResource(Protocol):
    """Process-local resource closed by its owning execution, never an attachment."""

    async def close(self) -> None: ...


class GenAITurnTraceParents(Protocol):
    """Build the GenAI trace parent of a root Session's new Turn, or None to leave it untraced.

    A subagent's Turn takes its parent from the tool call that started it, so this
    is asked only for a root Session's Turns. `agent_config` is the Session's
    configuration, which names the agent.
    """

    def __call__(
        self, *, session_id: str, turn_id: str, agent_config: AgentConfig
    ) -> GenAIRootTraceParent | None: ...


class CompletionObservationContexts(Protocol):
    """Build the safe attributes of a Session's model attempts in one Turn, or None for none.

    It is asked once per model call Action, with the id of the Session that makes it, a
    subagent's included, and the Turn's id. A factory that raises is logged and leaves
    the call's attempts without context: observability never changes Runtime work. The
    context's `session_id`, `message_id` and `first_message_id` also go on the call's
    request metadata, as on the Workflow host.
    """

    def __call__(self, *, session_id: str, turn_id: str | None) -> ObservationContext | None: ...


class LocalSessionExecution(SessionEventPublisher, SessionTransport):
    """Loaded resources and shared Runtime driver for one local Session."""

    def __init__(
        self,
        *,
        completion_provider_factory: Callable[
            [CompletionConfig], CompletionProvider
        ] = build_completion_provider,
        provider_credentials: ProviderCredentialProvider | PerProviderCredentials | None = None,
        registrations: CapabilityRegistrationRegistry | None = None,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ]
        | None = None,
        callback_timeout: timedelta = DEFAULT_CALLBACK_TIMEOUT,
        mcp_host: McpCapabilityHost | None = None,
        connector_host: MistralConnectorHost | None = None,
        skill_host: SkillHost | None = None,
        plugin_mount: PluginMount | None = None,
        plugin_catalog: PluginCatalog | None = None,
        command_environment: core_protocol.CommandEnvironment | None = None,
        large_output: core_protocol.LargeOutputPolicy | None = None,
        filesystem: FilesystemHandler | None = None,
        background_process_handler: BackgroundProcessToolHandler | None = None,
        sink: ObservabilitySink | None = None,
        completion_observation_contexts: CompletionObservationContexts | None = None,
        genai_trace_parents: GenAITurnTraceParents | None = None,
        resources: Sequence[LocalSessionResource] = (),
        session_resources: Sequence[LocalSessionResource] = (),
        determinism: DeterminismSource | None = None,
        session_id_factory: Callable[[], str] | None = None,
        record: LocalSessionRecord | None = None,
        journal: SessionJournal | None = None,
        agents: AgentRuntimeBinding | None = None,
        resolve_agents: Callable[
            [AgentConfig, SessionDefinition | None],
            tuple[SubagentPolicy | None, AgentRuntimeBinding | None, SessionDefinition | None],
        ]
        | None = None,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        completion_policy: CompletionRequestPolicy = DEFAULT_COMPLETION_REQUEST_POLICY,
        completion_metadata: CompletionMetadata | None = None,
        conversation: core_protocol.ConversationSeed | None = None,
        seed: ForkCut | None = None,
        on_failure: Callable[[BaseException], None] | None = None,
        message_files: LocalMessageFiles | None = None,
        drive_when_addressable: bool = False,
        catalogue_fetcher_factory: CatalogueFetcherFactory | None = None,
        completion_budget: CompletionBudget | None = None,
        sandbox: "SandboxResource | None" = None,
        http_transport_pool: HttpTransportPool | None = None,
    ) -> None:
        self._admission = LocalMessageAdmission(message_files)
        # A Session manager makes the Session addressable only after it starts or restores it;
        # its Runtime waits until then, so a Hook of a Turn that is already started can call it.
        self._addressable = asyncio.Event()
        if not drive_when_addressable:
            self._addressable.set()
        self._registrations = registrations or CapabilityRegistrationRegistry()
        # Called once, when the Runtime driver fails on its own and so ends the Session.
        self._on_failure = on_failure
        self._journal = journal or InMemorySessionJournal()
        self._initial_conversation = conversation
        # The copied Turns a new root Session starts from, such as a fork's.
        self._initial_seed = seed
        self._genai_trace_parents = genai_trace_parents
        self._completion_observation_contexts = completion_observation_contexts
        self.record = record or LocalSessionRecord(session_id="", root_session_id="")
        self._callback_port = InMemoryCapabilityCallbackPort()
        self._condition = self.record.condition
        self._lifecycle_lock = asyncio.Lock()
        self._runtime: SessionRuntime | None = None
        self._agent_definition = agents.definition if agents is not None else None
        self._resolve_agents = resolve_agents
        self._turn_drivers: set[asyncio.Task[None]] = set()
        # Stops a plugin's idle stdio servers. Cancelled at close: it waits on the Runtime, whose
        # close may fail before the Runtime stops it.
        self._plugin_server_stoppers: set[asyncio.Task[None]] = set()
        # The idempotency keys of the rewinds this process is running.
        self._rewinding: set[str] = set()
        # Rewinds run one at a time, so only the running one's publication marks a receipt.
        self._rewind_running = False
        self._session_id_factory = session_id_factory or _build_session_id
        self._resources = tuple(resources)
        self._session_resources = tuple(session_resources)
        self._sandbox = sandbox
        self._holds_own_resources = bool(self._resources) or sandbox is not None
        self._disposing = False
        self._closing = False
        self._closed = False
        self._close_task: asyncio.Task[None] | None = None
        # Ephemeral one-call outside-default-scope authorizations keyed by (turn_id, call_id).
        # Never persisted: a restart or follow-up call always fails closed.
        self._outside_default_scope_grants: dict[tuple[str, str], tuple[str, str, Path]] = {}
        # Public callback IDs whose winning answer opted in to outside-default-scope, retained
        # only until their CallbackResolvedEvent is published or the Session closes.
        self._outside_default_scope_callback_ids: set[str] = set()
        wrapped_tools, self._outside_default_scope_tools = self._wrap_outside_default_scope_tools(
            runtime_builtin_tools
        )
        self._host: LocalSessionHost | None = LocalSessionHost(
            completion_provider_factory=completion_provider_factory,
            provider_credentials=provider_credentials,
            http_transport_pool=http_transport_pool,
            journal=self._journal,
            event_publisher=self,
            determinism=determinism or LocalDeterminismSource(),
            runtime_builtin_tools=wrapped_tools,
            callback_port=self._callback_port,
            callback_timeout=callback_timeout,
            resolve_approval_target=self._resolve_approval_target,
            is_outside_default_scope_approval=self._is_outside_default_scope_approval,
            mcp_host=mcp_host,
            connector_host=connector_host,
            skill_host=skill_host,
            plugin_mount=plugin_mount,
            plugin_catalog=plugin_catalog,
            command_environment=command_environment,
            large_output=large_output,
            filesystem=filesystem,
            background_process_handler=background_process_handler,
            sink=sink,
            completion_observation_context=(
                self._completion_observation_context
                if completion_observation_contexts is not None
                else None
            ),
            agents=agents,
            intake_limits=intake_limits,
            program_policy=program_policy,
            wait_policy=wait_policy,
            turn_policy=turn_policy,
            notification_policy=notification_policy,
            process_watcher_policy=process_watcher_policy,
            app_tool_call_policy=app_tool_call_policy,
            completion_policy=completion_policy,
            catalogue_fetcher_factory=catalogue_fetcher_factory,
            completion_metadata=completion_metadata,
            completion_budget=completion_budget,
            sandbox=sandbox,
        )

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def holds_own_resources(self) -> bool:
        """Whether this execution owns resources of its binding, or its sandbox."""
        return self._holds_own_resources

    @property
    def owes_turn_results(self) -> bool:
        return self._runtime is not None and self._runtime.owes_turn_results and not self._stopped()

    async def wait_until_turn_results_settled(self) -> None:
        """Wait until no Turn runs and every Turn's result is delivered, or this worker stops."""
        runtime = self._runtime
        if runtime is None:
            return
        settled = asyncio.ensure_future(runtime.wait_until_turn_results_settled())
        stopped = asyncio.ensure_future(self._wait_until_stopped())
        try:
            await asyncio.wait((settled, stopped), return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in (settled, stopped):
                task.cancel()
            await asyncio.gather(settled, stopped, return_exceptions=True)

    async def _wait_until_stopped(self) -> None:
        # Close and failure notify the record's condition, not the Runtime's.
        async with self._condition:
            await self._condition.wait_for(self._stopped)

    def _stopped(self) -> bool:
        return (
            self._closing or self._closed or self.record.closed or self.record.failure is not None
        )

    @property
    def closing(self) -> bool:
        """Whether a close has started; it stays true once the close ends."""
        return self._closing

    @property
    def safely_idle(self) -> bool:
        return self._runtime is not None and self._runtime.safely_idle and not self._closing

    @property
    def sandbox_checkpointing(self) -> bool:
        return self._runtime is not None and self._runtime.sandbox_checkpointing

    def wake_sandbox_watcher(self) -> None:
        if self._runtime is not None:
            self._runtime.wake_sandbox_watcher()

    def agent_definition(self, revision: int) -> SessionDefinition | None:
        """This Session's definition at a capability revision, while it still keeps it."""
        if self._runtime is None:
            return None
        return self._runtime.state.agent_definitions.get(revision)

    def runtime_state(self) -> RuntimeSessionState | None:
        """A copy of this Session's committed Runtime state, while it has a Runtime."""
        if self._runtime is None:
            return None
        return self._runtime.state

    async def wait_until_safely_idle(self) -> None:
        await self._require_runtime(self.record.session_id).wait_until_safely_idle()

    @property
    def awaiting_command(self) -> bool:
        return self._runtime is not None and self._runtime.awaiting_command and not self._closing

    async def wait_until_awaiting_command(self) -> None:
        """Wait until nothing runs before the next command, or until this Session fails.

        A failed Runtime driver stops mid-Turn and never becomes idle, so its failure ends
        the wait too.
        """
        runtime = self._require_runtime(self.record.session_id)
        waits = (
            asyncio.ensure_future(runtime.wait_until_awaiting_command()),
            asyncio.ensure_future(self._wait_until_failed()),
        )
        try:
            done, _ = await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for wait in waits:
                wait.cancel()
            await asyncio.gather(*waits, return_exceptions=True)
        for wait in done:
            wait.result()

    async def _wait_until_failed(self) -> None:
        async with self._condition:
            await self._condition.wait_for(lambda: self.record.failure is not None)

    async def restore(self, *, start_actions: bool = True) -> None:
        """Rebind the saved Runtime without replacing the retained public Session.

        A Turn that was running goes on. A tool call with side effects that an earlier process
        may have started does not run again: the model reads that it may or may not have taken
        effect. A client tool, answered through a callback, is asked again. With
        ``start_actions=False``, as for a Session reopened only to be disposed, or whose left
        Turns ``following`` interrupts, the saved tool and model calls do not start until the
        Runtime runs.
        """
        config = self.record.agent_config
        if config is None:
            raise LocalSessionProcedureError("Cannot reload a Session without its configuration")
        self._runtime = await self._require_host().open(
            agent_config=config,
            registrations=self._registrations,
            session_id=self.record.session_id,
            start_new_actions=start_actions,
        )
        self._start_driver(self._runtime)

    async def end_left_turn(self, reason: str) -> None:
        """End as cancelled, by interrupting it with ``reason``, the Turn an earlier process left
        running, before any of its saved model or tool calls starts.

        Its unfinished tool calls do not run again: they may have had effects before.
        """
        runtime = self._require_runtime(self.record.session_id)
        turn_id = runtime.inspection.active_turn_id
        if turn_id is None:
            return
        # A saved result can finish the Turn first: then there is nothing to interrupt.
        with contextlib.suppress(LocalSessionTurnConflictError):
            await self._commit_interrupt(
                runtime,
                TurnInterruptParams(
                    session_id=self.record.session_id,
                    expected_turn_id=turn_id,
                    reason=reason,
                ),
            )

    async def publish(self, batch: SessionEventBatch) -> None:
        if self._closed:
            raise LocalSessionProcedureError("The local Session execution is closed")
        # Saved with the batch: a later rewind removes this one's checkpoint, so the receipt's
        # mark is what tells a repeat that the rewind committed. Only a running rewind's receipt:
        # another key's receipt for the same message names a rewind that never committed.
        for event in batch.events:
            if isinstance(event, HistoryRewoundEvent):
                self.record.receipts.commit_rewinds_from(event.from_entry_id, among=self._rewinding)
        await self.record.publish(batch)
        for event in batch.events:
            if isinstance(event, CallbackResolvedEvent):
                self._outside_default_scope_callback_ids.discard(event.callback_id)

    async def read_events(
        self,
        params: EventsReadParams,
        *,
        attachment_closed: Callable[[], bool] = lambda: False,
    ) -> AsyncIterator[ClientTransportStreamItem]:
        async for item in self.record.read_events(
            params, attachment_closed=attachment_closed, execution_closed=lambda: self._closed
        ):
            yield item

    async def notify_subscribers(self) -> None:
        await self.record.notify_subscribers()

    async def read_background_process_output(
        self,
        params: BackgroundProcessOutputParams,
        *,
        attachment_closed: Callable[[], bool] = lambda: False,
    ) -> AsyncIterator[BackgroundProcessOutputChunk]:
        """Follow one process's output; raises ``LocalSessionClosedError`` if this or the
        attachment closes first."""
        self.record.validate_public_procedure("app_server/session/backgroundProcess/output")
        self._ensure_open()
        runtime = self._require_runtime(params.session_id)
        try:
            async for chunk in runtime.background_processes.follow_output(
                params.process_id, after_cursor=params.after_cursor, stopped=attachment_closed
            ):
                yield chunk
        except ProcessControlError as error:
            raise _background_process_error(error) from error
        except ProcessOutputInterruptedError as error:
            raise LocalSessionClosedError(str(error)) from error
        except RuntimeError:
            # As for a stop: a close during a read reads as this transport's closed error.
            self._ensure_open()
            raise

    async def request[ResultT: SessionModel](
        self,
        method: str,
        params: SessionModel,
        result_type: type[ResultT],
        *,
        own_session: bool = False,
    ) -> ResultT:
        """Route one typed Session procedure to the local control plane.

        ``own_session`` is a call from one of the Session's own Hooks.
        """

        self.record.validate_public_procedure(method, own_session=own_session)
        if method not in RETAINED_RECORD_PROCEDURES:
            self._ensure_open()
        result: SessionModel
        match method:
            case method if method in RETAINED_RECORD_PROCEDURES:
                result = await self.record.request(method, params)
            case "app_server/info":
                if not isinstance(params, InfoParams):
                    raise TypeError("app_server/info requires InfoParams")
                result = InfoResponse(
                    server_info=ServerInfo(name="mistralai-vibe-harness-local", version="1"),
                    capabilities={
                        "app_server/session": app_server_capability(LOCAL_SESSION_PROCEDURES),
                        "app_server/branching": app_server_capability(LOCAL_BRANCHING_PROCEDURES),
                    },
                )
            case "app_server/session/start":
                async with self._lifecycle_lock:
                    self._ensure_open()
                    result = await finish_local_cleanup(
                        asyncio.create_task(
                            self._start_session(_require_params(params, SessionStartParams))
                        )
                    )
            case "app_server/session/message/send":
                result = await finish_local_cleanup(
                    asyncio.create_task(
                        self._send_message(_require_params(params, MessageSendParams))
                    )
                )
            case "app_server/session/instructions/upsert":
                await self._write_instructions(_require_params(params, InstructionsUpsertParams))
                result = InstructionsUpsertResponse()
            case "app_server/session/instructions/delete":
                await self._write_instructions(_require_params(params, InstructionsDeleteParams))
                result = InstructionsDeleteResponse()
            case "app_server/session/turn/start":
                result = await finish_local_cleanup(
                    asyncio.create_task(self._start_turn(_require_params(params, TurnStartParams)))
                )
            case "app_server/session/turn/steer":
                result = await finish_local_cleanup(
                    asyncio.create_task(self._steer_turn(_require_params(params, TurnSteerParams)))
                )
            case "app_server/session/turn/interrupt":
                result = await self._interrupt_turn(_require_params(params, TurnInterruptParams))
            case "app_server/session/compact":
                result = await self._compact(_require_params(params, SessionCompactParams))
            case "app_server/branching/rewind":
                result = await self._rewind(_require_params(params, BranchingRewindParams))
            case "app_server/session/config/write":
                result = await self._write_config(_require_params(params, ConfigWriteParams))
            case "app_server/session/tool/call":
                result = await self._call_tool(_require_params(params, ToolCallParams))
            case "app_server/session/callback/result":
                result = await self._answer_callback(_require_params(params, CallbackResultParams))
            case "app_server/session/callbacks/tree":
                tree = _require_params(params, CallbacksTreeParams)
                self.record._require_session(tree.session_id)
                result = build_callbacks_tree(tree.session_id, (self.record,))
            case "app_server/session/backgroundProcess/stop":
                result = await self._stop_background_process(
                    _require_params(params, BackgroundProcessStopParams)
                )
            case _:
                raise UnsupportedSessionProcedureError(
                    method=method,
                    backend="local",
                    reason=_UNSUPPORTED_LOCAL_PROCEDURE_REASONS.get(
                        method,
                        "the local transport does not implement this App Server procedure",
                    ),
                )
        if not isinstance(result, result_type):
            raise TypeError(
                f"Procedure {method!r} produced {type(result).__name__}, "
                f"expected {result_type.__name__}"
            )
        return cast(ResultT, result)

    def mark_addressable(self) -> None:
        """Let the Runtime run, now that the Session API can reach this Session."""
        self._addressable.set()

    async def close(self) -> None:
        """Release execution and its clients, preserving logical Session resources."""

        if self._closed:
            return
        task = self._close_task
        if task is None:
            self._closing = True
            # A Runtime still waiting to run ends without running.
            self._addressable.set()
            task = asyncio.create_task(
                self._close_owned_resources(),
                name="local-session-transport-close",
            )
            self._close_task = task
        await finish_local_cleanup(task)

    async def dispose(self) -> None:
        """Logically close this Session and its owned processes/resources, never descendants."""
        if (self._closing or self._closed) and not self._disposing:
            raise LocalSessionProcedureError("Reload the Session execution before logical disposal")
        self._disposing = True
        await self.close()

    async def _close_owned_resources(self) -> None:
        self._outside_default_scope_grants.clear()
        self._outside_default_scope_callback_ids.clear()
        close_error: BaseException | None = None
        try:
            async with self._lifecycle_lock:
                # Cancelled now, awaited with the drivers: an await here would let a call the
                # close interrupts finish first.
                stoppers = tuple(self._plugin_server_stoppers)
                for stopper in stoppers:
                    stopper.cancel()
                runtime = self._runtime
                if runtime is not None:
                    try:
                        if self._disposing:
                            await runtime.dispose()
                        else:
                            await runtime.close()
                    except BaseException as error:
                        close_error = error
                try:
                    if self._turn_drivers or stoppers:
                        await asyncio.gather(
                            *tuple(self._turn_drivers),
                            *stoppers,
                            return_exceptions=True,
                        )
                except BaseException as error:
                    if close_error is None:
                        close_error = error
                self._runtime = None
                resources = [*reversed(self._resources)]
                if self._disposing:
                    resources.extend(reversed(self._session_resources))
                for resource in resources:
                    try:
                        await resource.close()
                    except BaseException as error:
                        if close_error is None:
                            close_error = error
                if self._disposing:
                    await self.record.terminate()
        finally:
            self._runtime = None
            self._host = None
            async with self._condition:
                self._closed = True
                self._close_task = None
                if self._disposing:
                    self.record.closed = True
                self._condition.notify_all()
        if close_error is not None:
            raise close_error

    async def _whole_read(self) -> SessionReadResponse:
        """The Session's state and cursor as a read returns them, with the whole history: a state
        answer holds the entries a reopen left on disk too."""
        return await self.record.read_session(SessionReadParams(session_id=self.record.session_id))

    async def _start_session(self, params: SessionStartParams) -> SessionStartResponse:
        if self._runtime is not None:
            accepted_params = self.record.start_params
            if (
                params.idempotency_key is not None
                and accepted_params is not None
                and params.idempotency_key == accepted_params.idempotency_key
            ):
                read = await self._whole_read()
                return SessionStartResponse(
                    state=read.state,
                    last_event_id=read.last_event_id,
                    initial_turn=self._initial_turn_state(),
                )
            raise LocalSessionProcedureError("This local transport already owns a Session")
        initial_command: StartTurnCommand | None = None
        if params.initial_turn is not None:
            # Build the command before creating any part of the Session, so unsupported
            # content creates nothing.
            try:
                initial_command = build_initial_turn_command(
                    params.initial_turn.message,
                    turn_id=str(uuid4()),
                    context_messages=params.initial_turn.context_messages,
                    message_entry_id=params.initial_turn.message_entry_id,
                )
            except InitialTurnRefusedError as error:
                raise LocalSessionMessageRejectedError(str(error)) from error
        content = [
            block
            for entry in params.history
            if isinstance(entry, HistoryImportMessage)
            for block in _to_core_content(entry.content)
        ]
        if initial_command is not None:
            content.extend(message_content(initial_command))
        return await self._admission.import_history(
            content, lambda: self._create_session(params, initial_command)
        )

    async def _create_session(
        self, params: SessionStartParams, initial_command: StartTurnCommand | None
    ) -> SessionStartResponse:
        session_id = self._session_id_factory()
        self.record.session_id = session_id
        if not self.record.root_session_id:
            self.record.root_session_id = session_id
        created_at = time.time_ns() // 1_000_000
        seed = self._initial_seed
        core_history, public_history = (
            ([], list(seed.history))
            if seed is not None
            else _build_imported_history(params.history, created_at)
        )
        preview = first_prompt_preview(public_history)
        self.record.state = SessionState(
            session=Session(
                id=session_id,
                root_session_id=self.record.root_session_id,
                parent_session_id=self.record.parent_session_id,
                preview=preview,
                status="waiting",
                created_at=created_at,
                updated_at=created_at,
            ),
            history=Page(items=public_history),
            turns=Page(items=list(seed.turns) if seed is not None else []),
        )
        runtime: SessionRuntime | None = None
        try:
            runtime = await self._require_host().open(
                agent_config=params.agent_config,
                registrations=self._registrations,
                initial_history=core_history,
                initial_history_entry_count=len(public_history),
                initial_preview=preview,
                conversation=(
                    seed.conversation if seed is not None else self._initial_conversation
                ),
                session_id=session_id,
                session_inputs=params.session_inputs,
                keyed_instructions=params.keyed_instructions,
                continuation=(
                    fork_continuation(seed, session_id=session_id) if seed is not None else None
                ),
                on_created_at=self.record.set_initial_created_at,
            )
            runtime_created_at = runtime.state.event_producer.session_created_at
            self.record.set_initial_created_at(runtime_created_at)
            # Store the message without calling the model. Only the driver task calls the
            # model, and it starts after the start succeeds, so a refused or failed
            # start disposes a Runtime that never called the model.
            if initial_command is not None:
                initial_command = initial_command.model_copy(
                    update={
                        "genai_trace_parent": self._genai_trace_parent(
                            initial_command.turn_id, params.agent_config
                        )
                    }
                )
                result = await runtime.submit(initial_command, start_new_actions=False)
                try:
                    raise_if_initial_turn_refused(result)
                except InitialTurnRefusedError as error:
                    raise LocalSessionMessageRejectedError(str(error)) from error
            self._initial_conversation = None
            self._initial_seed = None
        except BaseException as error:
            if runtime is not None:
                try:
                    await runtime.dispose()
                except BaseException as cleanup_error:
                    error.add_note(f"Runtime cleanup also failed: {cleanup_error!r}")
            self._runtime = None
            self.record.state = None
            self.record.agent_config = None
            self.record.start_params = None
            self.record.events.clear()
            self.record.unsaved_events.clear()
            self.record.trimmed_through_event_number = 0
            self.record.resolved_callbacks.clear()
            self.record.transient_event_ids.clear()
            self.record.numbered_events = 0
            self.record.accepted_batch_ids.clear()
            if isinstance(self._journal, InMemorySessionJournal):
                self._journal.reset()
            self.record.root_session_id = (
                self.record.session_id if self.record.parent_session_id else ""
            )
            raise
        self.record.agent_config = params.agent_config.model_copy(deep=True)
        self.record.start_params = params.model_copy(deep=True)
        if initial_command is not None:
            self.record.initial_turn_id = initial_command.turn_id
            # As for `turn/start`: list the Turn while a `pre_agent_turn` Hook delays its event.
            await self.record.list_accepted_turn(initial_command.turn_id)
        self._runtime = runtime
        self._start_driver(runtime)
        return SessionStartResponse(
            state=self.record.state.model_copy(deep=True),
            last_event_id=self.record._last_event_id,
            initial_turn=self._initial_turn_state(),
        )

    def _completion_observation_context(self, turn_id: str | None) -> ObservationContext | None:
        contexts = self._completion_observation_contexts
        if contexts is None:
            return None
        # Read at each model call: the Session id is set once the Session starts.
        return contexts(session_id=self.record.session_id, turn_id=turn_id)

    def _genai_trace_parent(
        self, turn_id: str, agent_config: AgentConfig | None = None
    ) -> GenAIRootTraceParent | None:
        if self._genai_trace_parents is None or self.record.parent_session_id is not None:
            return None
        agent_config = agent_config or self.record.agent_config
        if agent_config is None:
            return None
        # Tracing never changes Runtime work: a failing factory leaves the Turn untraced.
        try:
            return self._genai_trace_parents(
                session_id=self.record.session_id, turn_id=turn_id, agent_config=agent_config
            )
        except Exception:
            logger.warning(
                "local_session_genai_trace_parent_failed",
                session_id=self.record.session_id,
                turn_id=turn_id,
                exc_info=True,
            )
            return None

    def _start_driver(self, runtime: SessionRuntime) -> None:
        # The task copies the caller's log ids: a child started by a parent's Action
        # must not log under that Action.
        with session_log_ids(runtime.state.session_id):
            driver = asyncio.create_task(
                self._drive_session(runtime),
                name=f"local-session:{runtime.state.session_id}",
            )
        self._turn_drivers.add(driver)
        driver.add_done_callback(self._turn_drivers.discard)
        # A plugin's stdio server stops once the Session stays idle; its next tool call starts it
        # again.
        with session_log_ids(runtime.state.session_id):
            idle_stopper = asyncio.create_task(
                runtime.stop_plugin_servers_when_idle(idle_seconds=PLUGIN_SERVER_IDLE_SECONDS),
                name=f"local-session-plugin-servers:{runtime.state.session_id}",
            )
        self._plugin_server_stoppers.add(idle_stopper)
        idle_stopper.add_done_callback(self._plugin_server_stoppers.discard)

    async def _start_turn(self, params: TurnStartParams) -> TurnStartResponse:
        runtime = self._require_runtime(params.session_id)
        # The Runtime dedupes by `idempotency_key`: a retry returns the key's first Turn, whatever
        # its message (ADR 0049).
        requested_turn_id = str(uuid4())
        command = StartTurnCommand(
            turn_id=requested_turn_id,
            content=_to_core_content(params.message),
            message_entry_id=params.message_entry_id,
            context_messages=_to_context_messages(params.context_messages),
            idempotency_key=params.idempotency_key,
            genai_trace_parent=self._genai_trace_parent(requested_turn_id),
            output_type=_plain_output_type(params.output_type),
        )
        result = await self._admission.submit(
            command,
            lambda: self._submit_after_compaction(runtime, command, reject_running_start=True),
        )
        if isinstance(result, SessionCommandRejected) and is_turn_running_rejection(
            result.rejection
        ):
            if result.active_turn_id is None:
                # A refusal answered again from its receipt no longer names the Turn.
                raise SessionBusyError("The local Session refused this Turn start while a Turn ran")
            raise LocalSessionBusyError(
                "The local Session already has an active Turn",
                active_turn_id=result.active_turn_id,
            )
        accepted = _raise_if_rejected(
            result, invalid_command_error=LocalSessionMessageRejectedError
        )
        turn_id = accepted.turn_id
        if turn_id is None:
            raise LocalSessionProcedureError("Runtime accepted a Turn start without a Turn ID")
        turn = await self.record.list_accepted_turn(turn_id)
        return TurnStartResponse(turn=turn, last_event_id=self.record._last_event_id)

    async def _send_message(self, params: MessageSendParams) -> MessageSendResponse:
        runtime = self._require_runtime(params.session_id)
        if params.message is None:
            # Never busy, so it takes its own lock: a pre-agent Hook's context would otherwise wait
            # behind a message that waits for that Hook.
            async with self.record.send_context_lock:
                return await self._decide_message(runtime, params)
        # Holding the lock while busy keeps concurrent messages in arrival order.
        async with self.record.send_message_lock:
            return await self._decide_message(runtime, params)

    async def _decide_message(
        self, runtime: SessionRuntime, params: MessageSendParams
    ) -> MessageSendResponse:
        key = params.idempotency_key
        self._ensure_open()
        if key is not None and (stored := self.record.receipts.messages.get(key)) is not None:
            # A retry returns the key's first answer, whatever its content (ADR 0049).
            return _answer_from_receipt(params, stored.response)
        message_entry_id = None if params.message is None else _build_message_entry_id(params)
        new_turn_id = str(uuid4())
        command = SendMessageCommand(
            new_turn_id=new_turn_id,
            content=None
            if params.message is None
            else _to_core_content(
                params.message, invalid_content_error=LocalSessionMessageRejectedError
            ),
            message_entry_id=message_entry_id,
            context_messages=_to_context_messages(
                params.context_messages, invalid_content_error=LocalSessionMessageRejectedError
            ),
            idempotency_key=key,
            # Used only if the message, or context alone, starts a Turn: a steer joins the
            # active Turn's trace.
            genai_trace_parent=self._genai_trace_parent(new_turn_id),
            output_type=_plain_output_type(params.output_type),
        )
        result = await self._admission.submit(
            command, lambda: self._submit_message_when_not_busy(runtime, command)
        )
        accepted = _raise_if_rejected(
            result, invalid_command_error=LocalSessionMessageRejectedError
        )
        if message_entry_id is None and accepted.turn_id is None:
            # Context sent while the Session stops only joins the model context, of the
            # running Turn or of the next one, and names no Turn.
            response = MessageSendResponse()
        else:
            # A replay, for example of a call cancelled after the Runtime commit, names the
            # entry and Turn of the key's first send, as the Runtime kept them. Context sent under
            # a key that a message named first keeps that Turn for the message's retry. A first
            # send that named no entry leaves this one's, as on the SDK worker.
            response = await self._message_receipt(
                accepted,
                accepted.message_entry_id
                if accepted.message_entry_id is not None
                else message_entry_id,
            )
        if key is not None:
            self.record.receipts.keep_message(key, LocalMessageReceipt(response=response))
            # Saved at once, since the Turn it started may be cut off before the next save.
            await self.record.save()
        return _answer_from_receipt(params, response)

    async def _write_instructions(
        self, params: InstructionsUpsertParams | InstructionsDeleteParams
    ) -> None:
        """Commit one instructions change.

        A repeat of an accepted change's idempotency key replays its answer, whatever the change
        (ADR 0049). A refused change keeps nothing, so a retry is decided again.
        """
        runtime = self._require_runtime(params.session_id)
        key = params.idempotency_key
        command = build_instructions_command(
            params.key, _instructions_content(params), idempotency_key=key
        )
        # Never busy, so it shares the context lock rather than waiting behind a busy message.
        async with self.record.send_context_lock:
            self._ensure_open()
            result = await finish_local_cleanup(
                asyncio.create_task(self._submit_after_compaction(runtime, command))
            )
        refusal = read_instructions_result(result)
        if refusal is None:
            return
        if refusal.kind == "busy":
            raise SessionBusyError(refusal.message)
        raise LocalSessionInstructionsRejectedError(refusal.message, code=refusal.code)

    async def _message_receipt(
        self, accepted: SessionCommandAccepted, message_entry_id: str | None
    ) -> MessageSendResponse:
        turn_id = accepted.turn_id
        if turn_id is None:
            # The Runtime replayed a context-only send under this key, which names no Turn, and a
            # message must name one. This checks the request's kind, not its content.
            raise LocalSessionMessageRejectedError("The idempotency key named a context-only send")
        if not accepted.steered:
            await self.record.list_accepted_turn(turn_id)
        # The Session driver started by `_start_driver` drives a started Turn; a
        # steer joins the active Turn.
        return MessageSendResponse(
            message_entry_id=message_entry_id, turn_id=turn_id, steered=accepted.steered
        )

    async def _submit_message_when_not_busy(
        self, runtime: SessionRuntime, command: SendMessageCommand
    ) -> SessionCommandResult:
        deadline = asyncio.get_running_loop().time() + _SEND_MESSAGE_BUSY_BUDGET_SECONDS

        async def retry_busy() -> bool:
            if asyncio.get_running_loop().time() >= deadline:
                return False
            await asyncio.sleep(_SEND_MESSAGE_BUSY_RETRY_SECONDS)
            self._ensure_open()
            return True

        # A compaction can outlast the busy budget; the message starts its Turn after it.
        return await self._submit_after_compaction(runtime, command, retry_busy=retry_busy)

    async def _submit_after_compaction(
        self,
        runtime: SessionRuntime,
        command: StartTurnCommand | SendMessageCommand | InstructionsCommand,
        *,
        reject_running_start: bool = False,
        retry_busy: Callable[[], Awaitable[bool]] | None = None,
    ) -> SessionCommandResult:
        try:
            return await runtime.submit_after_compaction(
                command, reject_running_start=reject_running_start, retry_busy=retry_busy
            )
        except RuntimeError:
            # A close during the wait reads as this transport's closed error.
            self._ensure_open()
            raise

    async def _steer_turn(self, params: TurnSteerParams) -> TurnSteerResponse:
        runtime = self._require_runtime(params.session_id)
        command = SteerTurnCommand(
            turn_id=params.expected_turn_id,
            content=None if params.message is None else _to_core_content(params.message),
            message_entry_id=params.message_entry_id,
            context_messages=_to_context_messages(params.context_messages),
            idempotency_key=params.idempotency_key,
        )
        result = await self._admission.submit(
            command, lambda: runtime.submit_active_turn_command(command)
        )
        _raise_if_rejected(result)
        return TurnSteerResponse(last_event_id=self.record._last_event_id)

    async def _interrupt_turn(
        self, params: TurnInterruptParams, *, cause: CancelledCause | None = None
    ) -> TurnInterruptResponse:
        runtime = self._require_runtime(params.session_id)
        # A cancelled caller still waits for the commit and its receipt, so an interrupt the
        # Runtime accepted is always remembered for a retry.
        await finish_local_cleanup(
            asyncio.create_task(
                self._commit_interrupt(runtime, params, cause=cause), name="local-interrupt"
            )
        )
        return TurnInterruptResponse(last_event_id=self.record._last_event_id)

    async def interrupt_for_cancel(self, params: TurnInterruptParams) -> None:
        """Interrupt a Turn because its Session Tree is cancelled: the Turn reads "cancelled"."""
        self._ensure_open()
        await self._interrupt_turn(params, cause="cancelled")

    async def _commit_interrupt(
        self,
        runtime: SessionRuntime,
        params: TurnInterruptParams,
        *,
        cause: CancelledCause | None = None,
    ) -> None:
        turn_id = params.expected_turn_id
        async with self.record.interrupt_lock:
            if turn_id in self.record.receipts.interrupted_turn_ids:
                # A retry of an interrupt this host accepted, as a served session replays it.
                return
            # Core accepts a late interrupt of the last finished Turn as a no-op, which Runtime
            # replay needs. A client must learn that it stopped nothing.
            result = await runtime.submit_active_turn_command(
                InterruptTurnCommand(
                    turn_id=params.expected_turn_id,
                    reason=params.reason,
                    cause=cause,
                )
            )
            _raise_if_rejected(result)
            self.record.receipts.keep_interrupted_turn(turn_id)
            await self.record.save()

    async def _compact(self, params: SessionCompactParams) -> SessionCompactResponse:
        """Compact the idle Session's model context and answer once the compaction ends.

        A caller that stops waiting leaves the compaction running to its end. Public
        history keeps every entry, and gains one compaction checkpoint once a summary request
        is sent, also on failure.
        """
        runtime = self._require_runtime(params.session_id)
        check_page_request(params.history)
        check_page_request(params.turns)
        try:
            result = await runtime.compact_context(params.instructions or "")
        except RuntimeError:
            # A close ends the wait; the saved state finishes the compaction on reload.
            self._ensure_open()
            raise
        if isinstance(result, SessionCommandRejected):
            if is_busy_rejection(result.rejection):
                raise SessionBusyError(
                    "The local Session cannot compact while a Turn or a compaction runs"
                )
            raise LocalSessionProcedureError(result.rejection.model_dump_json())
        if isinstance(result, ContextCompactionFailed):
            raise LocalSessionCompactionFailedError(
                ProtocolError(
                    message=result.error.message,
                    code=result.error.code,
                    retryable=result.error.retryable,
                    details=result.error.details,
                )
            )
        read = await self.record.read_session(
            SessionReadParams(
                session_id=self.record.session_id, history=params.history, turns=params.turns
            )
        )
        return SessionCompactResponse(
            state=read.state, last_event_id=read.last_event_id, summary=result.summary
        )

    async def _rewind(self, params: BranchingRewindParams) -> BranchingRewindResponse:
        """Rewind the idle Session in place to just before one of its user messages.

        The model context and the public history change in one commit, published as a
        `history_rewound` event and a `rollback` checkpoint entry. A Session with work in
        progress refuses with `SessionBusyError`, and a refused rewind changes nothing. A
        committed rewind whose events the record has not taken fails with
        `SessionRewindPendingError`: it happened.
        """
        runtime = self._require_runtime(params.session_id)
        key = params.idempotency_key
        busy = SessionBusyError("The local Session cannot rewind while it has work in progress")
        # A kept receipt first: once a rewind committed, a call with its key is answered or
        # pending, never busy, even while the first call still publishes.
        if (kept := await self._kept_rewind(runtime, params, busy)) is not None:
            return kept
        self._raise_if_rewinding(busy)
        # Queued commands would start work during the wait below, work the rewind would then cut;
        # model input waiting for the next Turn, a running background process and a working
        # sub-agent never settle in it, so the wait would only delay busy. A sub-agent's result
        # would reach a conversation that no longer holds its spawn.
        stop_processes = params.running_processes == "stop"
        state = self.record._require_state()
        if (
            state.active_turn_id is not None
            or state.active_callbacks
            or (
                not stop_processes
                and any(process.status == "running" for process in state.background_processes)
            )
            or runtime.has_queued_commands
            or runtime.has_pending_model_input
            or runtime.children_working
        ):
            raise busy
        # Events a committed rewind could not publish keep the record behind Core, and the
        # Session off idle: publish them, now that no Turn holds the publication, so the record
        # this rewind plans from is current.
        await runtime.retry_publications()
        # A Turn that just ended is still settled for a moment after its last event.
        with contextlib.suppress(TimeoutError):
            wait_rewindable = (
                runtime.wait_until_rewindable(ignore_running_processes=True)
                if stop_processes
                else runtime.wait_until_rewindable()
            )
            await asyncio.wait_for(wait_rewindable, timeout=_REWIND_SETTLE_SECONDS)
        if runtime.has_queued_commands:
            raise busy
        # A kept receipt first: once a rewind committed, a call with its key is answered or
        # pending, never busy, even while the first call still publishes.
        if (kept := await self._kept_rewind(runtime, params, busy)) is not None:
            return kept
        self._raise_if_rewinding(busy)
        # The plan reads the whole history, also what a reopen left in the saved read model.
        await self.record.materialize_history()
        state = self.record._require_state()
        try:
            config = self.record.agent_config
            plan = plan_rewind(
                state.history.items if state.history is not None else [],
                state.turns.items if state.turns is not None else [],
                params.before_message_entry_id,
                rewrites_possible=config is None
                or any(
                    hook.type == "pre_agent_turn" for hook in [*config.hooks, *config.guardrails]
                ),
            )
        except RewindRefusedError as error:
            raise self._rewind_rejected(error, params) from error

        # The receipt is saved before the commit: the Runtime's journal and the record's file are
        # saved apart, so a process that stops after the commit still has it after a reopen.
        committed = False
        # The receipt goes unless the rewind may have committed: after a refusal, a Session that
        # was not idle or a failed receipt save, nothing changed. After an error from the
        # Runtime it stays, also for a `RuntimeCommitError`, which a save after the swap can
        # raise, and the next rewind settles it from the history before it runs.
        forget = True
        self._rewind_running = True
        receipts = self.record.receipts
        # Keeping a receipt can push out the oldest: a rewind that does not commit, from a
        # failed save to a refused cut, brings it back. Rewinds run one at a time, so nothing
        # else changes the receipts meanwhile.
        kept = dict(receipts.rewinds), list(receipts.committed_rewinds)
        if key is not None:
            self._rewinding.add(key)
        try:
            if key is not None:
                receipts.keep_rewind(key, plan.anchor)
                try:
                    await self.record.save()
                except BaseException:
                    receipts.rewinds, receipts.committed_rewinds = kept
                    raise
            try:
                committed = await runtime.rewind(
                    plan,
                    running_processes=params.running_processes,
                    stop_request_key=key,
                )
            except RewindRefusedError as error:
                raise self._rewind_rejected(error, params) from error
            except ProcessControlError as error:
                raise _background_process_error(error) from error
            except BaseException:
                forget = False
                raise
            forget = not committed
        except RuntimeError:
            self._ensure_open()
            raise
        finally:
            self._rewind_running = False
            if key is not None:
                self._rewinding.discard(key)
                if forget and key in receipts.rewinds:
                    receipts.rewinds, receipts.committed_rewinds = kept
                    try:
                        await self.record.save()
                    except Exception:
                        # The saved receipt stays until a later save; the next rewind settles
                        # it from the history.
                        logger.warning(
                            "local_session_rewind_receipt_restore_failed",
                            session_id=self.record.session_id,
                            entry_id=params.before_message_entry_id,
                            exc_info=True,
                        )
        if not committed:
            raise busy
        return await self._rewind_response(runtime, plan.anchor)

    def _rewind_rejected(
        self, error: RewindRefusedError, params: BranchingRewindParams
    ) -> LocalSessionRewindRejectedError:
        # A line-up that fails on a Session that should rewind shows here first.
        logger.warning(
            "local_session_rewind_rejected",
            session_id=self.record.session_id,
            entry_id=params.before_message_entry_id,
            code=error.code,
        )
        return LocalSessionRewindRejectedError(str(error), code=error.code)

    def _raise_if_rewinding(self, busy: SessionBusyError) -> None:
        """Refuse, as busy, a rewind while another runs, whatever its key.

        A repeat of the running rewind has no answer yet. A rewind with another key would join
        the running one: the running rewind's publication would mark both receipts, though only
        one of them committed.
        """
        if self._rewind_running:
            raise busy

    async def _kept_rewind(
        self, runtime: SessionRuntime, params: BranchingRewindParams, busy: SessionBusyError
    ) -> BranchingRewindResponse | None:
        """The first answer to a rewind repeated with its idempotency key, or None.

        The key names the first request (ADR 0049): a repeat gets its answer whatever entry it
        names, and is never compared with it. Receipts are settled first, so a kept receipt is
        marked committed, or its rewind is still running. A running rewind that committed has its
        events waiting: publishing them marks its receipt, and the repeat answers. Before its
        commit, it has no answer yet (busy).
        """
        await self._settle_rewinds(runtime)
        key = params.idempotency_key
        kept = self.record.receipts.rewinds.get(key) if key is not None else None
        if key is None or kept is None:
            return None
        receipts = self.record.receipts
        if key not in receipts.committed_rewinds and runtime.has_unpublished_rewind(kept.id):
            await runtime.retry_publications()
        if key not in receipts.committed_rewinds:
            raise busy
        return await self._rewind_response(runtime, kept)

    async def _settle_rewinds(self, runtime: SessionRuntime) -> None:
        """Mark committed, or drop, each unmarked receipt whose rewind no longer runs.

        The publication of a rewind marks its receipt in the same save. A receipt stays unmarked
        when its call ended with an error after the Runtime took the rewind, when its events were
        published after the call ended, or when the process stopped during the call. Rewinds run
        one at a time and each settles receipts first, so until the next one runs, the history
        tells: the rewind committed exactly when its message is gone, or its events wait to be
        published. Once another rewind cuts the same message, nothing would tell them apart.
        Settling counts as a running rewind until its save ends, so no rewind adds a receipt
        that undoing a failed save would erase. While a rewind runs, it has settled them already.
        """
        if self._rewind_running:
            return
        receipts = self.record.receipts
        unsettled = [
            key
            for key in receipts.rewinds
            if key not in receipts.committed_rewinds and key not in self._rewinding
        ]
        if not unsettled:
            return
        rewinds, committed_rewinds = dict(receipts.rewinds), list(receipts.committed_rewinds)
        for key in unsettled:
            entry = receipts.rewinds[key]
            if self._shows_entry(entry) and not runtime.has_unpublished_rewind(entry.id):
                receipts.forget_rewind(key)
            else:
                receipts.commit_rewind(key)
        # Settled on disk before any rewind runs, or not at all: a rewind that then cut the same
        # message and stopped before the record's next save would leave this receipt unsettled
        # with its message gone, and the reopen would mark it committed.
        self._rewind_running = True
        try:
            await self.record.save()
        except BaseException:
            receipts.rewinds, receipts.committed_rewinds = rewinds, committed_rewinds
            raise
        finally:
            self._rewind_running = False

    def _shows_entry(self, removed: MessageHistoryEntry) -> bool:
        """Whether the history still shows the message a rewind removes: an entry with its ID
        at its index. A later message the client sent under the same ID has another index."""
        history = self.record._require_state().history
        cold = self.record.cold
        if cold is not None and cold.holds(removed.id, removed.index):
            return True
        return history is not None and any(
            entry.id == removed.id and entry.index == removed.index for entry in history.items
        )

    async def _rewind_response(
        self, runtime: SessionRuntime, rewound: MessageHistoryEntry
    ) -> BranchingRewindResponse:
        """The answer to a committed rewind, from a record that has taken its events.

        When the record still shows the rewound message, its events have not reached it: the
        caller of the first attempt was cancelled in between, or the record's save failed and
        the Runtime kept the batch. Publish the retained events first. While they cannot be
        published, the rewind is saved but unanswerable: `SessionBusyError` would say it did
        not happen, so raise `SessionRewindPendingError`. When the saved history cannot be read,
        the answer is refused as unreadable, though the rewind is committed.
        """
        if self._shows_entry(rewound):
            await runtime.retry_publications()
            if self._shows_entry(rewound):
                logger.warning(
                    "local_session_rewind_pending",
                    session_id=self.record.session_id,
                    entry_id=rewound.id,
                )
                raise LocalSessionRewindPendingError(
                    "The local Session saved the rewind but has not published it yet: retry "
                    "the rewind, with the same idempotency key for its answer"
                )
        # Before the read below, which can refuse: a refused repeat must not leave the events a
        # retry published in the saved outbox. A retry, here or for a repeat of the key, may
        # have published the rewind after its commit.
        await runtime.save_published_outbox()
        # The read serves the whole history, as the first answer did, without reading it back
        # into the Session: a repeat of a rewind keeps a reopened Session small.
        read = await self._whole_read()
        return BranchingRewindResponse(
            state=read.state,
            last_event_id=read.last_event_id,
            rewound_message_entry=rewound.model_copy(deep=True),
        )

    async def cut_for_fork(self, after_turn_id: str | None) -> ForkCut:
        """What a fork of this Session copies, through `after_turn_id` or its last ended Turn.

        Reads the Session without interrupting or changing it. Raises
        `LocalSessionForkRejectedError` when it cannot be forked there, and
        `LocalSessionBusyError` when it can be once its running Turn ends.
        """
        runtime = self._require_runtime(self.record.session_id)
        # Events a commit could not publish keep the record behind Core: publish them first, so
        # the public record the cut reads knows every Turn the export holds.
        await runtime.retry_publications()
        conversation, instruction_keys = await runtime.export_for_fork()
        await self.record.materialize_history()
        state = self.record._require_state()
        history = list(state.history.items) if state.history is not None else []
        turns = list(state.turns.items) if state.turns is not None else []
        try:
            # Pure, and long for a long conversation: off the event loop, which other Sessions
            # share.
            return await asyncio.to_thread(
                plan_fork,
                conversation,
                history,
                turns,
                after_turn_id=after_turn_id,
                instruction_keys=instruction_keys,
            )
        except ForkRefusedError as error:
            raise LocalSessionForkRejectedError(str(error), code=error.code) from error
        except ForkTurnActiveError as error:
            raise LocalSessionBusyError(str(error), active_turn_id=error.turn_id) from error

    async def _call_tool(self, params: ToolCallParams) -> ToolCallResponse:
        runtime = self._require_runtime(params.session_id)
        try:
            result = await runtime.call_tool(
                group_name=params.tool_group,
                tool_name=params.tool_name,
                arguments=params.arguments,
                call_id=params.call_id,
            )
        except AppToolCallRefusedError as error:
            raise LocalSessionProcedureError(str(error)) from error
        except AppToolCallNotRecordedError as error:
            # The Session closed while the tool ran, so the history cannot keep the result the
            # caller earned. Mapped here it reads as a procedure error; unmapped it leaves as is.
            # This type alone: another `RuntimeError` out of the call says nothing about whether
            # the entry was written, and a commit failure after it is written leaves it there.
            raise LocalSessionProcedureError(
                f"The Session could not record the app's tool call: {error}"
            ) from error
        return tool_call_response(result)

    async def _write_config(self, params: ConfigWriteParams) -> ConfigWriteResponse:
        runtime = self._require_runtime(params.session_id)
        current = self.record.agent_config
        if current is None:
            raise LocalSessionProcedureError("The local Session configuration is unavailable")
        _refuse_immutable_config_changes(current, params.config, writable=WRITABLE_CONFIG_FIELDS)
        applied = await self._apply_config(runtime, params.config)
        return ConfigWriteResponse(
            config=applied.model_copy(deep=True),
            last_event_id=self.record._last_event_id,
        )

    def check_relocation(self, config: AgentConfig) -> SessionRelocation:
        """The move to `config`, or a refusal when `config` changes what a `config/write`
        that moves the Session may not change; the caller checks before it binds the new
        folder."""
        current = self.record.agent_config
        if current is None or config.workdir is None:
            raise LocalSessionProcedureError("The local Session configuration is unavailable")
        _refuse_immutable_config_changes(
            current, config, writable=WRITABLE_CONFIG_FIELDS | MOVE_WRITABLE_CONFIG_FIELDS
        )
        return SessionRelocation(workdir=config.workdir, previous_workdir=current.workdir)

    async def relocate(
        self,
        config: AgentConfig,
        bound: AgentConfig,
        *,
        before_save: Callable[[], Awaitable[None]],
        note: str | None = None,
        moved_tools: MovedTools | None = None,
    ) -> None:
        """Run this Session from `config.workdir`, and record the move in history.

        The caller checked that nothing but the Session's own Turn runs, that its folder
        changes and that `check_relocation` accepts `config`, and bound it in the new folder:
        `bound` is `config` as that binding built it. `bound` and one `relocation` checkpoint
        commit together in the Runtime journal, or nothing does; a reopen takes the folder
        from there. `before_save` runs once they committed, before this Session's read model
        names the new folder. The tools still run in the old folder until the caller runs the
        Session on the new binding. During a Turn, `moved_tools`, the new folder's built-in
        tools and file system, take over at the Session's next model call, staged with the
        commit, and `note`, which tells the model it moved, too, so that call reads it.
        """
        runtime = self._require_runtime(self.record.session_id)
        relocation = self.check_relocation(config)
        # History names the folder the Session runs in, as its binding wrote it.
        relocation = dataclasses.replace(relocation, workdir=bound.workdir or relocation.workdir)
        await self._apply_config(
            runtime,
            bound,
            relocation=relocation,
            before_save=before_save,
            moved_tools=moved_tools,
            context_messages=(
                ()
                if note is None
                else [ContextMessage(content=[core_protocol.TextContentBlock(text=note)])]
            ),
        )

    async def _apply_config(
        self,
        runtime: SessionRuntime,
        config: AgentConfig,
        *,
        relocation: SessionRelocation | None = None,
        before_save: Callable[[], Awaitable[None]] | None = None,
        moved_tools: MovedTools | None = None,
        context_messages: Sequence[ContextMessage] = (),
    ) -> AgentConfig:
        """Refresh the Session to `config` and save it; return the configuration it now has.

        `before_save` runs after the refresh committed, before the read model is saved.
        """
        # A client cannot send a newer build's fields it does not know: keep them (ADR 0050), on
        # a copy, as an in-process caller may reuse its configuration for another Session.
        config = keep_unknown_fields(
            config.model_copy(deep=True), self.record.agent_config, nested=True
        )
        # A provider move refreshes through the Host this Session was bound with, so a bound
        # `provider_credentials` stays the old provider's: a host that binds one switches it to
        # the new provider's itself, as the Vibe app server does. A move does not bind again.
        # The Runtime commits the definition with the refresh and its history, so a reopen reads
        # the written configuration from the journal even when the read model save below fails.
        definition = self._agent_definition or self.record.definition
        if definition is not None:
            definition = definition.with_agent_config(config)
        next_policy = self.record.subagent_policy
        next_agents: AgentRuntimeBinding | None = None
        if next_policy is None and self._resolve_agents is not None:
            next_policy, next_agents, definition = self._resolve_agents(config, definition)
        revision = runtime.state.active_capability_revision
        wrapped_moved_tools: MovedTools | None = None
        moved_outside_default_scope_tools: frozenset[str] | None = None
        if moved_tools is not None:
            moved_builtins, moved_filesystem = moved_tools
            wrapped_builtins, moved_outside_default_scope_tools = (
                self._wrap_outside_default_scope_tools(moved_builtins)
            )
            assert wrapped_builtins is not None
            wrapped_moved_tools = (wrapped_builtins, moved_filesystem)
        try:
            await self._require_host().refresh(
                runtime,
                agent_config=config,
                registrations=self._registrations,
                agent_definition=definition,
                relocation=relocation,
                moved_tools=wrapped_moved_tools,
                context_messages=context_messages,
                agents=next_agents,
            )
        except RefreshTurnActiveError as error:
            # A provider move, refused before it installed anything.
            raise LocalSessionBusyError(
                "The local Session cannot change its model provider while a Turn runs",
                active_turn_id=error.turn_id,
            ) from error
        except ContextDoesNotFitError as error:
            if runtime.state.active_capability_revision != revision:
                if moved_outside_default_scope_tools is not None:
                    self._outside_default_scope_tools = moved_outside_default_scope_tools
                await self._record_applied_config(
                    definition, config, next_policy, error, before_save
                )
                raise
            # The Session's context cannot continue under the new agent or compaction model.
            # The refresh restores Core before it commits anything, so nothing applied.
            raise LocalSessionConfigRejectedError(
                str(error), code="context_does_not_fit"
            ) from error
        except BaseException as error:
            if runtime.state.active_capability_revision != revision:
                if moved_outside_default_scope_tools is not None:
                    self._outside_default_scope_tools = moved_outside_default_scope_tools
                await self._record_applied_config(
                    definition, config, next_policy, error, before_save
                )
            raise
        if moved_outside_default_scope_tools is not None:
            self._outside_default_scope_tools = moved_outside_default_scope_tools
        self._agent_definition = definition
        self.record.subagent_policy = next_policy
        applied = self.record.agent_config = config.model_copy(deep=True)
        if before_save is not None:
            await before_save()
        # A saved Session must reopen with the configuration written here.
        await self.record.save()
        return applied

    async def _record_applied_config(
        self,
        definition: SessionDefinition | None,
        config: AgentConfig,
        subagent_policy: SubagentPolicy | None,
        error: BaseException,
        before_save: Callable[[], Awaitable[None]] | None,
    ) -> None:
        """Keep `config`, which the refresh committed before work after its commit failed.

        The Session runs and reopens with it, so its record and its saved read model name it
        too, and a move that committed still runs in its new folder. `before_save` runs first,
        as after a refresh that succeeds.
        """
        self._agent_definition = definition
        self.record.subagent_policy = subagent_policy
        self.record.agent_config = config.model_copy(deep=True)
        try:
            if before_save is not None:
                await before_save()
            await self.record.save()
        except BaseException as save_error:
            error.add_note(f"Saving the read model also failed: {save_error!r}")

    async def _answer_callback(
        self,
        params: CallbackResultParams,
    ) -> CallbackResultResponse:
        """Apply the first answer to an open callback.

        A later answer to a callback that an answer already settled succeeds without
        effect, as on the Workflow host, also after its Turn ended; the resolved event
        carries the answer that counted. An answer to a callback that timed out or was
        closed is refused. An answer that does not fit the callback is refused, and the
        callback stays open.
        """
        self.record._require_session(params.session_id)
        callback_id = self._runtime_callback_id(params.result.callback_id)
        if callback_id is None:
            # The Turn ended and the port dropped the callback; its resolved event remains.
            return self._answer_dropped_callback(params.result.callback_id)
        opened = self._callback_port.get_request(callback_id)
        if opened is None:
            raise LocalSessionProcedureError(
                f"Unknown local Session callback {params.result.callback_id!r}"
            )
        if self._callback_port.is_resolved(callback_id):
            # A settled answer is never validated again: a later one has no effect.
            await self._resolution_published(public_callback_id(callback_id))
            return CallbackResultResponse(last_event_id=self.record._last_event_id)
        if self._callback_port.is_closed(callback_id):
            raise LocalSessionCallbackSettledError(
                f"Local Session callback {params.result.callback_id!r} is no longer pending"
            )
        if isinstance(params.result, EncryptedCallbackResult):
            # A local Session runs in its client's process, so it never has encrypted content.
            raise LocalSessionCallbackRejectedError("A local Session takes no encrypted answer")
        try:
            result = build_capability_callback_result(
                opened,
                params.result,
                allow_outside_default_scope_supported=self._supports_outside_default_scope(
                    opened.invocation
                ),
            )
        except ValueError as error:
            raise LocalSessionCallbackRejectedError(str(error)) from error

        public_id = public_callback_id(callback_id)
        grant_key: tuple[str, str] | None = None
        if isinstance(
            opened.invocation, ApprovalCallbackInvocation
        ) and approval_requests_outside_default_scope(params.result):
            grant_key = self._record_outside_default_scope_grant(callback_id, opened.invocation)
            self._outside_default_scope_callback_ids.add(public_id)

        try:
            await self._callback_port.resolve(result)
        except BaseException:
            if grant_key is not None:
                self._outside_default_scope_grants.pop(grant_key, None)
                self._outside_default_scope_callback_ids.discard(public_id)
            raise
        if not self._callback_port.is_resolved(callback_id):
            if grant_key is not None:
                self._outside_default_scope_grants.pop(grant_key, None)
                self._outside_default_scope_callback_ids.discard(public_id)
            # The deadline passed before this answer arrived; the callback timed out instead.
            raise LocalSessionCallbackSettledError(
                f"Local Session callback {params.result.callback_id!r} is no longer pending"
            )
        await self._resolution_published(public_id)
        return CallbackResultResponse(last_event_id=self.record._last_event_id)

    def _is_outside_default_scope_approval(self, public_id: str) -> bool:
        return public_id in self._outside_default_scope_callback_ids

    def _supports_outside_default_scope(self, invocation: object) -> bool:
        if self._sandbox is not None or (
            self.record.agent_config is not None and self.record.agent_config.sandbox is not None
        ):
            return False
        if (
            isinstance(invocation, ApprovalCallbackInvocation)
            and invocation.tool_id in OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS
        ):
            return invocation.tool_id in self._outside_default_scope_tools
        return True

    def _wrap_outside_default_scope_tools(
        self,
        runtime_builtin_tools: Mapping[
            core_protocol.RuntimeBuiltinToolName,
            BuiltinToolHandler,
        ]
        | None,
    ) -> tuple[
        dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler] | None,
        frozenset[str],
    ]:
        if runtime_builtin_tools is None:
            return None, frozenset()
        supported: set[str] = set()
        wrapped: dict[core_protocol.RuntimeBuiltinToolName, BuiltinToolHandler] = {}
        for name, handler in runtime_builtin_tools.items():
            if name in OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS and getattr(
                handler, "supports_outside_default_scope", False
            ):
                supported.add(name)
                wrapped[name] = _OutsideDefaultScopeToolHandler(
                    handler, self._consume_outside_default_scope_grant
                )
            else:
                wrapped[name] = handler
        return wrapped, frozenset(supported)

    def _opened_approval_callback(self, public_id: str) -> ApprovalCallback | None:
        state = self.record.state
        if state is None:
            return None
        for callback in state.active_callbacks:
            if callback.id == public_id and isinstance(callback, ApprovalCallback):
                return callback
        return None

    def _resolve_approval_target(
        self,
        public_id: str,
        invocation: ApprovalCallbackInvocation,
    ) -> ApprovalFileTarget | None:
        existing = self._opened_approval_callback(public_id)
        if existing is not None:
            if existing.resolved_path is not None and existing.outside_default_scope is not None:
                return ApprovalFileTarget(
                    resolved_path=existing.resolved_path,
                    outside_default_scope=existing.outside_default_scope,
                )
            return None
        if not self._supports_outside_default_scope(invocation):
            return None
        path_argument = OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS.get(invocation.tool_id)
        if path_argument is None:
            return None
        requested_path = invocation.input.get(path_argument)
        if not isinstance(requested_path, str) or not requested_path.strip():
            return None
        if invocation.tool_id == "file_system.edit" and requested_path != requested_path.strip():
            return None
        host = self._host
        if host is None:
            return None
        handler = host.active_builtin_tool(
            cast(core_protocol.RuntimeBuiltinToolName, invocation.tool_id)
        )
        resolver = getattr(handler, "resolve_outside_default_scope_path", None)
        checker = getattr(handler, "is_outside_default_scope_path", None)
        if not callable(resolver) or not callable(checker):
            return None
        try:
            resolved = resolver(requested_path)
        except (SandboxToolError, OSError, ValueError):
            return None
        if not isinstance(resolved, Path) or not resolved.is_absolute() or "\x00" in str(resolved):
            return None
        try:
            outside = checker(requested_path, resolved)
        except (SandboxToolError, OSError, ValueError):
            return None
        if not isinstance(outside, bool):
            return None
        return ApprovalFileTarget(
            resolved_path=str(resolved),
            outside_default_scope=outside,
        )

    def _record_outside_default_scope_grant(
        self,
        callback_id: str,
        invocation: ApprovalCallbackInvocation,
    ) -> tuple[str, str] | None:
        path_argument = OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS.get(invocation.tool_id)
        if path_argument is None:
            return None
        requested_path = invocation.input.get(path_argument)
        if not isinstance(requested_path, str) or not requested_path.strip():
            raise LocalSessionCallbackRejectedError(
                f"Cannot bind outside-default-scope path for {invocation.tool_id}"
            )
        handler = self._require_host().active_builtin_tool(
            cast(core_protocol.RuntimeBuiltinToolName, invocation.tool_id)
        )
        resolver = getattr(handler, "resolve_outside_default_scope_path", None)
        if not callable(resolver):
            raise LocalSessionCallbackRejectedError(
                f"Cannot bind outside-default-scope path for {invocation.tool_id}"
            )
        try:
            resolved = resolver(requested_path)
        except SandboxToolError as error:
            raise LocalSessionCallbackRejectedError(error.message) from error
        if not isinstance(resolved, Path) or not resolved.is_absolute():
            raise LocalSessionCallbackRejectedError(
                f"Cannot bind outside-default-scope path for {invocation.tool_id}"
            )
        opened_callback = self._opened_approval_callback(public_callback_id(callback_id))
        if (
            opened_callback is None
            or opened_callback.resolved_path is None
            or not opened_callback.resolved_path.strip()
            or "\x00" in opened_callback.resolved_path
        ):
            raise LocalSessionCallbackRejectedError(
                f"Approval request has no bound resolved path for {invocation.tool_id}"
            )
        if not Path(opened_callback.resolved_path).is_absolute():
            raise LocalSessionCallbackRejectedError(
                f"Approval request has no bound resolved path for {invocation.tool_id}"
            )
        if str(resolved) != opened_callback.resolved_path:
            raise LocalSessionCallbackRejectedError(
                "Resolved path changed since approval was requested"
            )
        key = (invocation.turn_id, invocation.tool_call_id)
        self._outside_default_scope_grants[key] = (
            invocation.tool_id,
            requested_path,
            resolved,
        )
        return key

    def _consume_outside_default_scope_grant(
        self,
        action: core_protocol.RuntimeBuiltinToolCallAction,
    ) -> Path | None:
        grant = self._outside_default_scope_grants.pop((action.turn_id, action.call_id), None)
        if grant is None:
            return None
        path_argument = OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS.get(action.call.name)
        if path_argument is None:
            return None
        requested_path = action.call.arguments.get(path_argument)
        grant_tool, grant_path, authorized_path = grant
        if isinstance(requested_path, str) and (grant_tool, grant_path) == (
            action.call.name,
            requested_path,
        ):
            return authorized_path
        return None

    async def _resolution_published(self, public_id: str) -> None:
        """Wait until the Session's state no longer lists the answered callback.

        The Runtime publishes the resolution once it takes the answer, a few steps later. A
        read that starts after the answer returns, from any client, must not list the callback
        as open, as on a deployment.
        """

        def settled() -> bool:
            state = self.record.state
            return (
                self._stopped()
                or state is None
                or all(callback.id != public_id for callback in state.active_callbacks)
            )

        async with self._condition:
            await self._condition.wait_for(settled)

    def _answer_dropped_callback(self, callback_id: str) -> CallbackResultResponse:
        """Answer a callback the port no longer holds, from its recorded resolution."""
        public_id = str(UUID(callback_id))
        unanswered = self.record.resolved_callbacks.get(public_id)
        if unanswered is None:
            raise LocalSessionProcedureError(f"Unknown local Session callback {callback_id!r}")
        if unanswered:
            raise LocalSessionCallbackSettledError(
                f"Local Session callback {callback_id!r} is no longer pending"
            )
        return CallbackResultResponse(last_event_id=self.record._last_event_id)

    def _runtime_callback_id(self, callback_id: str) -> str | None:
        """Find the Runtime callback behind the public id a client answers on.

        Returns None when no open callback has that id.
        """
        try:
            public_id = str(UUID(callback_id))
        except ValueError:
            raise LocalSessionProcedureError(
                f"Local Session callback ids are UUIDs, got {callback_id!r}"
            ) from None
        for request in self._callback_port.opened_requests:
            if public_callback_id(request.callback_id) == public_id:
                return request.callback_id
        return None

    async def _drive_session(self, runtime: SessionRuntime) -> None:
        await self._addressable.wait()
        if self._closing:
            return
        try:
            await runtime.serve(stop_requested=lambda: self._closing)
        except asyncio.CancelledError:
            raise
        except BaseException as error:
            # A close or disposal stops a running Turn with an error too; its owner reports it.
            # Read once, so a close that starts during the await below changes nothing here.
            closing = self._closing
            if self.record.failure is None and not closing:
                # Nothing can answer its open callbacks any more; a close keeps them for a reload.
                # They are resolved before the failure is set, so event readers see them first.
                try:
                    await self.record.cancel_open_callbacks()
                except Exception as callback_error:
                    # Saving that can fail the same way, on a full disk: it still ends failed.
                    error.add_note(f"Resolving the open callbacks also failed: {callback_error!r}")
            async with self._condition:
                first_failure = self.record.failure is None
                failed_on_its_own = first_failure and not closing
                if first_failure:
                    self.record.failure = error
                if failed_on_its_own:
                    # It ends failed with this error, not cancelled, as a deployed Session does.
                    self.record.end_error = ProtocolError(
                        message=str(error) or "Session failed", code=SESSION_FAILED_ERROR_CODE
                    )
                # No Turn runs any more.
                self.record.drop_transient_events()
                self._condition.notify_all()
            if first_failure:
                # Tree callback lists drop a failed Session and its watches end.
                self.record.tree_changes.notify()
            if failed_on_its_own:
                # Every failed Session logs it, a child too: a root has no parent to tell, so
                # without this nothing records why it ended. The same line as a deployed
                # Session's worker writes, with the error's own text, which can be empty.
                logger.error(
                    "session_workflow_failed_unexpectedly",
                    session_id=self.record.session_id,
                    error_type=type(error).__name__,
                    error_message=str(error),
                )
                if self._on_failure is not None:
                    self._on_failure(error)

    async def send_command(self, command_id: str, command: SessionCommand) -> SessionCommandResult:
        """Use ordinary Runtime admission, including its bounded UUID receipts."""
        if self.record.failure is not None or self._closing or self._closed:
            raise SessionControlPlaneError(
                "subagent_unavailable",
                "The recipient Session's local execution is unavailable",
                session_loss=SessionLoss(
                    session_id=UUID(self.record.session_id), reason="execution_not_running"
                ),
            )
        runtime = self._require_runtime(self.record.session_id)
        if runtime.get_command_result(command_id) is not None:
            return await runtime.receive_command(command_id, command)
        return await finish_local_cleanup(
            asyncio.create_task(
                self._admission.submit(
                    command, lambda: runtime.receive_command(command_id, command)
                )
            )
        )

    def _initial_turn_state(self) -> TurnState | None:
        """
        Return the first Turn, or a running one before the Runtime publishes it.

        A `pre_agent_turn` hook delays the first Turn event until the driver runs, as
        for `turn/start`.
        """
        turn_id = self.record.initial_turn_id
        if turn_id is None:
            return None
        return self._find_turn_if_published(turn_id) or TurnState(id=turn_id, status="running")

    def _find_turn_if_published(self, turn_id: str) -> TurnState | None:
        turns = self.record._require_state().turns
        if turns is not None:
            for turn in turns.items:
                if turn.id == turn_id:
                    return turn.model_copy(deep=True)
        return None

    async def _stop_background_process(
        self, params: BackgroundProcessStopParams
    ) -> BackgroundProcessStopResponse:
        runtime = self._require_runtime(params.session_id)
        try:
            process = await runtime.background_processes.stop(
                params.process_id,
                # Without a key every request is its own stop; an empty key is a key, as for
                # every other procedure.
                request_key=(
                    params.idempotency_key if params.idempotency_key is not None else str(uuid4())
                ),
            )
        except ProcessControlError as error:
            raise _background_process_error(error) from error
        except RuntimeError:
            # A close during the stop reads as this transport's closed error.
            self._ensure_open()
            raise
        return BackgroundProcessStopResponse(
            process=process, last_event_id=self.record._last_event_id
        )

    def _require_runtime(self, session_id: str) -> SessionRuntime:
        self.record._require_session(session_id)
        if self._runtime is None:
            raise LocalSessionProcedureError("The local Session Runtime is unavailable")
        return self._runtime

    def _ensure_open(self) -> None:
        if self._closing or self._closed:
            raise LocalSessionClosedError("The local Session transport is closed")

    def _require_host(self) -> LocalSessionHost:
        if self._host is None:
            raise LocalSessionClosedError("The local Session host has been released")
        return self._host


def _require_params[ParamsT: SessionModel](
    params: SessionModel,
    params_type: type[ParamsT],
) -> ParamsT:
    if not isinstance(params, params_type):
        raise TypeError(f"Expected {params_type.__name__}, received {type(params).__name__}")
    return params


def _raise_if_rejected(
    result: SessionCommandResult,
    *,
    invalid_command_error: type[LocalSessionProcedureError] = LocalSessionProcedureError,
) -> SessionCommandAccepted:
    if isinstance(result, SessionCommandBusy):
        raise SessionBusyError("The local Session cannot accept a message yet")
    if isinstance(result, SessionCommandRejected):
        rejection = result.rejection
        if isinstance(rejection, core_protocol.InvalidCommandRejection):
            if rejection.error.code == TURN_NOT_ACTIVE_CODE:
                raise LocalSessionTurnConflictError(rejection.error.message)
            raise invalid_command_error(rejection.error.message)
        raise LocalSessionProcedureError(rejection.model_dump_json())
    if not isinstance(result, SessionCommandAccepted):
        raise RuntimeError("An application command returned agent-message admission")
    return result


def _background_process_error(error: ProcessControlError) -> LocalSessionBackgroundProcessError:
    return LocalSessionBackgroundProcessError(error.code, str(error), process_id=error.process_id)


def _answer_from_receipt(
    params: MessageSendParams, response: MessageSendResponse
) -> MessageSendResponse:
    if params.message is None:
        # Context names no entry, also under a key that a message named first; it keeps any
        # Turn the key started or steered.
        return response.model_copy(update={"message_entry_id": None})
    if response.turn_id is None:
        # The key delivered context, and a message must name a Turn. This checks the request's
        # kind, not its content.
        raise LocalSessionMessageRejectedError("The idempotency key named a context-only send")
    return response.model_copy()


def _build_message_entry_id(params: MessageSendParams) -> str:
    if params.message_entry_id is not None:
        return params.message_entry_id
    return f"history:message:{uuid4()}"


def _to_core_content(
    blocks: list[ContentBlock],
    *,
    invalid_content_error: type[LocalSessionProcedureError] = LocalSessionProcedureError,
) -> list[core_protocol.ContentBlock]:
    if not blocks:
        raise invalid_content_error("Turn messages must contain at least one content block")
    try:
        return to_core_content(blocks)
    except ValueError as error:
        raise invalid_content_error(
            f"Local Session content rejected: {content_refusal_text(error)}"
        ) from error


def _to_context_messages(
    messages: list[SessionContextMessage],
    *,
    invalid_content_error: type[LocalSessionProcedureError] = LocalSessionProcedureError,
) -> list[ContextMessage]:
    return [
        ContextMessage(
            content=_to_core_content(message.content, invalid_content_error=invalid_content_error)
        )
        for message in messages
    ]


def _build_imported_history(
    imports: list[HistoryImportEntry],
    created_at: int,
) -> tuple[list[core_protocol.Message], list[HistoryEntry]]:
    core_messages: list[core_protocol.Message] = []
    public_entries: list[HistoryEntry] = []
    for index, imported in enumerate(imports):
        entry_id = f"history:import:{index}"
        if isinstance(imported, HistoryImportMessage):
            if imported.role == "system" and any(
                not isinstance(block, TextContentBlock) for block in imported.content
            ):
                raise LocalSessionProcedureError(
                    "Imported system messages support text content only"
                )
            # Completion providers refuse embedded resources in assistant history, and the
            # imported message is replayed on every model call.
            if imported.role == "assistant" and any(
                isinstance(block, EmbeddedResourceContentBlock) for block in imported.content
            ):
                raise LocalSessionProcedureError(
                    "Imported assistant messages do not support embedded resources"
                )

            core_content = _to_core_content(imported.content)
            if imported.role == "system":
                core_messages.append(
                    core_protocol.SystemMessage(
                        content=cast(list[core_protocol.TextContentBlock], core_content)
                    )
                )
            elif imported.role == "user":
                core_messages.append(core_protocol.UserMessage(content=core_content))
            else:
                assistant_content = TypeAdapter(list[core_protocol.AssistantPart]).validate_python(
                    web_images_as_links(core_content)
                )
                core_messages.append(core_protocol.AssistantMessage(content=assistant_content))
            public_entries.append(
                MessageHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    role=imported.role,
                    content=imported.content,
                )
            )
            continue
        if isinstance(imported, HistoryImportReasoning):
            core_messages.append(
                core_protocol.AssistantMessage(
                    content=[
                        core_protocol.ReasoningPart(
                            content=[core_protocol.ReasoningTextContent(text=imported.text)]
                        )
                    ]
                )
            )
            public_entries.append(
                ReasoningHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    text=imported.text,
                )
            )
            continue
        if isinstance(imported, HistoryImportToolCall):
            raw_arguments = to_model_json_text(imported.arguments)
            core_messages.append(
                core_protocol.AssistantMessage(
                    content=[
                        core_protocol.ModelToolCallPart(
                            id=imported.tool_call_id,
                            name=imported.name,
                            arguments=core_protocol.JsonToolArguments(
                                raw=raw_arguments,
                                value=imported.arguments,
                            ),
                        )
                    ]
                )
            )
            public_entries.append(
                ToolCallHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    tool_call_id=imported.tool_call_id,
                    tool_kind=imported.tool_kind,
                    name=imported.name,
                    arguments=imported.arguments,
                )
            )
            continue
        if isinstance(imported, HistoryImportToolResult):
            tool_content = _json_content(imported.result)
            if imported.error is not None:
                tool_content = [core_protocol.TextContentBlock(text=imported.error.message)]
            core_messages.append(
                core_protocol.ToolMessage.model_validate(
                    {
                        "tool_call_id": imported.tool_call_id,
                        "name": imported.name or "tool",
                        "outcome": "failure" if imported.error is not None else "success",
                        "content": tool_content,
                        **({"_meta": imported.annotations} if imported.annotations else {}),
                    }
                )
            )
            public_entries.append(
                ToolResultHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    annotations=imported.annotations,
                    tool_call_id=imported.tool_call_id,
                    name=imported.name,
                    result=imported.result,
                    error=imported.error,
                )
            )
            continue
        if isinstance(imported, HistoryImportSnapshot):
            public_entries.append(
                CheckpointHistoryEntry(
                    id=entry_id,
                    index=index,
                    generation_status="complete",
                    created_at=created_at,
                    updated_at=created_at,
                    checkpoint_kind="custom",
                    message=f"{imported.task_name}:{imported.snapshot_type}",
                    details=imported.value,
                )
            )
            continue
        raise TypeError(f"Unsupported imported history entry: {type(imported).__name__}")
    return core_messages, public_entries


def _json_content(value: object) -> list[core_protocol.ContentBlock]:
    if value is None:
        return []
    text = value if isinstance(value, str) else to_model_json_text(value)
    return [core_protocol.TextContentBlock(text=text)]


def _refuse_immutable_config_changes(
    current: AgentConfig, written: AgentConfig, *, writable: frozenset[str]
) -> None:
    """Raise `LocalSessionConfigRejectedError` when `written` changes a field the running
    Session keeps: one outside `writable`."""
    refused_fields = refused_config_fields(current, written, writable=writable)
    if refused_fields:
        raise LocalSessionConfigRejectedError(
            immutable_config_message(refused_fields),
            code="immutable_field",
            fields=refused_fields,
        )


def _build_session_id() -> str:
    return f"local-session:{uuid4()}"


def _plain_output_type(output_type: OutputType | EncryptedValue | None) -> OutputType | None:
    if isinstance(output_type, EncryptedValue):
        # A local Session runs in its client's process, so it never has encrypted content.
        raise LocalSessionMessageRejectedError("A local Session takes no encrypted output type")
    return output_type


def _instructions_content(
    params: InstructionsUpsertParams | InstructionsDeleteParams,
) -> str | None:
    match params:
        case InstructionsUpsertParams():
            if isinstance(params.content, EncryptedValue):
                # A local Session runs in its client's process, so it never has encrypted content.
                raise LocalSessionInstructionsRejectedError(
                    "A local Session takes no encrypted instructions"
                )
            return params.content
        case InstructionsDeleteParams():
            return None
        case _:
            assert_never(params)


__all__ = [
    "CompletionObservationContexts",
    "GenAITurnTraceParents",
    "LocalSessionClosedError",
    "LocalSessionProcedureError",
    "LocalSessionResource",
    "LocalSessionExecution",
    "LocalSessionRecord",
    "LOCAL_BRANCHING_PROCEDURES",
    "LOCAL_SESSION_PROCEDURES",
    "MOVE_WRITABLE_CONFIG_FIELDS",
    "WRITABLE_CONFIG_FIELDS",
]
