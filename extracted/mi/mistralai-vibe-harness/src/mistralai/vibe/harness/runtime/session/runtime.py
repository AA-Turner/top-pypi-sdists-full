"""Public command handler and orchestration for one durable Harness Session.

`SessionRuntime` serializes commands and completed Action results, delegates
atomic Core mutation to `SessionTransaction`, and reconciles committed Actions
through `SessionActionScheduler`. Drivers use `submit()` for command acceptance
and `run_or_resume_turn()` for a typed terminal or safe-continuation outcome.
"""

import asyncio
import contextlib
import json
import sys
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, Sequence
from collections.abc import Set as AbstractSet
from contextlib import (
    AbstractAsyncContextManager,
    AbstractContextManager,
    asynccontextmanager,
    nullcontext,
    suppress,
)
from dataclasses import dataclass, field
from datetime import timedelta
from itertools import groupby
from operator import itemgetter
from typing import TYPE_CHECKING, Literal, NamedTuple
from uuid import UUID, uuid4, uuid5

from pydantic import JsonValue

from ...app_server.session.models.events import HistoryRewoundEvent
from ...app_server.session.models.history import HistoryEntry, HistoryImportEntry
from ...app_server.session.models.state import BackgroundProcess
from ...app_server.session.transport import TOOL_CALL_NEEDS_APPROVAL
from ...core import protocol as core_protocol
from ...core import provided_tool_hook_arguments_rejection, provided_tool_permission_decision
from ...session_values import (
    CancelledCause,
    CancelledTermination,
    FailedTermination,
    ForkedContext,
    OutputType,
    ProtocolError,
    Termination,
)
from ..agents.admission import (
    CHILD_HOLD_TURN_PREFIX,
    AgentInputAdmitter,
    agent_input_can_start_turn,
    agent_input_refused_at_stop,
    stale_stop_holds_idle_starts,
)
from ..agents.child_operations.controller import ChildSessionController
from ..agents.child_operations.state import has_pending_child_operations
from ..agents.configuration import validate_subagent_catalog
from ..agents.control_plane import (
    SendAgentResultRequest,
    SendCommandRequest,
)
from ..agents.execution import AgentActionExecutor, AgentRuntimeBinding
from ..agents.logs import log_child_operation, log_child_operation_abandoned, rejection_code
from ..agents.models import (
    AgentResultDeliveryOutcome,
    FailedChild,
    IdleChild,
    ProvisioningChild,
    RunningChild,
)
from ..agents.policy import agent_depth
from ..agents.results import AgentResultDelivery, ChildHoldDelivery
from ..backoff import capped_backoff_seconds
from ..capabilities.app_tool_calls import (
    DEFAULT_APP_TOOL_CALL_POLICY,
    AppToolCallNeedsApprovalError,
    AppToolCallNotRecordedError,
    AppToolCallPolicy,
    AppToolCallRan,
    AppToolCallRefusedError,
    LimitedAppToolCall,
    check_app_tool,
    run_app_pre_tool_call_hooks,
    run_app_tool_call,
)
from ..capabilities.callbacks import (
    CapabilityCallbackPort,
    describe_tool_from_revisions,
)
from ..capabilities.execution import (
    CapabilityActionExecutor,
    CapabilityInstallation,
    build_abandoned_hook_finished,
    build_abandoned_tool_finished,
    build_refreshed_tool_finished,
    with_hook_reason,
)
from ..capabilities.hooks import HookRunLog
from ..capabilities.listing_reuse import ListingReuse
from ..capabilities.manager import (
    CapabilityManager,
    CapabilityRefreshOutcome,
    CapabilityRelistResult,
    ListedSources,
    PreparedCapabilities,
    requests_same_capabilities,
)
from ..capabilities.models import (
    ActionExecutionRoute,
    CapabilityConfiguration,
    CapabilityInvocationResult,
    FailedMcpSourceSnapshot,
    FailedMistralConnectorSourceSnapshot,
    HookExecutionRoute,
    HookNotice,
    McpSourceSnapshot,
    McpStdioSourceConfiguration,
    MistralConnectorSourceSnapshot,
    ProvidedToolExecutionRoute,
    ProvidedToolInvocation,
    ProvidedToolInvocationSucceeded,
    ProvidedToolKey,
    SessionMaterialization,
)
from ..capabilities.partial_results import ActionResultPublisher
from ..capabilities.plugins.mcp import (
    McpSourceListing,
    known_mcp_listings,
    without_mcp_tools_not_taking_objects,
)
from ..capabilities.plugins.mistral_connectors import (
    MistralConnectorHostListing,
    MistralConnectorListing,
    connector_snapshot,
    has_unavailable_connectors,
    saved_connector_listing,
)
from ..capabilities.tool_input_schemas import with_stored_tools_taking_objects
from ..completion.config import CompletionConfig, completion_config_type
from ..completion.models import ModelCompletionDelta
from ..completion.profile import CompletionWarning
from ..completion.retry_notices import ModelCallRetry
from ..completion.route_catalogue import (
    CompactionRoute,
    compaction_shares_image_route,
    image_route_endpoint,
)
from ..completion.state import CompletionCatalogueSnapshot
from ..configuration import agent_type_definitions
from ..errors import (
    HarnessCommandRejectedError,
    HarnessCompletionFailedError,
    HarnessInterruptedError,
    RuntimeCommitError,
    exception_chain,
)
from ..genai import (
    AgentOperationCompleted,
    AgentOperationFailed,
    AgentOperationFinished,
    AgentOperationInterrupted,
    AgentOperationStarted,
    GenAIAgentOperation,
    GenAICoreToolOperation,
    GenAITraceParent,
    ToolOperationCancelled,
    ToolOperationCompleted,
    ToolOperationFailed,
    ToolOperationFinished,
    ToolOperationNotRun,
)
from ..http import shown_origin
from ..logging import error_stack, get_logger, session_log_ids, workflow_code_runs
from ..observability import (
    COMMAND_REJECTION_CLASSIFICATION,
    ContextCompactionFinished,
    HarnessApiClassification,
    HarnessCommandApi,
    HarnessHost,
    ObservabilitySink,
    SessionCommandFinished,
    TurnFinished,
    TurnTimeSplit,
    classify_command_result,
    classify_turn_result,
    guarded_sink,
    is_refused,
)
from ..processes import (
    DEFAULT_BACKGROUND_PROCESS_LIMIT,
    BackgroundProcessOperationCancelledError,
    BackgroundProcessOperationError,
    ProcessRecord,
    ProcessStateUpdate,
)
from ..task_ownership import wait_for_owned_task
from ..telemetry_metrics_sink import hold_session
from ..tools.processes import BackgroundProcessToolHandler
from ..turn_failures import INTERNAL_ERROR_CODE, HarnessApiOutcome, report_unlisted_turn_failure
from .actions.approvals import ApprovalActionExecutor
from .actions.executor import (
    ActionExecutor,
    ActionResultLiveOutputPublisher,
    CompletionRouteExecutor,
    HookNoticeLiveOutputPublisher,
    RestartableActionLiveOutputPublisher,
    RetryReportingActionLiveOutputPublisher,
)
from .actions.interrupted import interrupted_on_restore
from .active_turn import (
    ActiveTurnCommandCandidate,
    ActiveTurnCommandSource,
    ContextOnlyEntry,
    resolve_context_only_entry,
    resolve_send_message_command,
)
from .background_processes import BackgroundProcessControl, public_background_processes
from .bash_maximum import BashMaximumActionExecutor
from .commands import (
    SESSION_STOPPING_CODE,
    TURN_NOT_ACTIVE_CODE,
    AgentMessageAccepted,
    AgentMessageCommand,
    ContextMessage,
    InstructionsCommand,
    InterruptTurnCommand,
    NotificationCommand,
    SendMessageCommand,
    SessionCommand,
    SessionCommandAccepted,
    SessionCommandHandler,
    SessionCommandRejected,
    SessionCommandResult,
    StartTurnCommand,
    SteerTurnCommand,
    is_turn_running_rejection,
)
from .compaction_log import CompactionStartLogExecutor
from .conditions import SessionConditionWaiter
from .configuration import moves_provider
from .continuation import SessionContinuation
from .definition import SessionDefinition
from .determinism import DeterminismSource
from .events.completion import build_completion_delta_batch, restart_completion_events
from .events.model_retries import build_model_retry_batch
from .events.partial_results import build_tool_partial_result_batch
from .events.production import (
    TOOL_CALL_CANCELLED_CODE,
    SessionRelocation,
    build_turn_termination,
)
from .events.publisher import SessionEventPublisher
from .events.state import (
    CompletionEventState,
    OpenToolResultEntry,
    PublicContextInput,
    PublicNotificationInput,
    PublicUserMessage,
)
from .hook_runs import HookRun
from .imported_history import build_imported_history
from .intake import (
    DEFAULT_SESSION_INTAKE_LIMITS,
    PendingCommandIndex,
    PendingSessionCommand,
    SessionCommandObserver,
    SessionCommandQueueFullError,
    SessionCommandTooLargeError,
    SessionIntakeLimits,
    index_pending_commands,
    pending_command_bytes,
)
from .internal_overrides import INTERNAL_OVERRIDES
from .journal import SessionJournal
from .manual_compaction import (
    ContextCompactionResult,
    ManualCompactionCoordinator,
    is_compacting_rejection,
)
from .model_wait import (
    DEFAULT_MODEL_WAIT_POLICY,
    ModelWaitActionExecutor,
    ModelWaitPolicy,
    is_model_wait,
)
from .notices import capability_context_to_deliver
from .preview import first_prompt_preview
from .processes import (
    DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
    DEFAULT_PROCESS_WATCHER_POLICY,
    BackgroundNotificationPolicy,
    BackgroundProcessSupervisor,
    ProcessWatcherPolicy,
)
from .programs import DEFAULT_PROGRAM_EXECUTION_POLICY, ProgramExecutionPolicy
from .rewind import RewindPlan, locate_cut
from .scheduler import SessionActionScheduler
from .state import (
    CompletedRuntimeTurn,
    FailedRuntimeTurn,
    FailedSourceProbeBackoff,
    InterruptedRuntimeTurn,
    PendingAction,
    PendingContextInput,
    PendingCoreCommand,
    PendingHostAction,
    PendingNotificationInput,
    RuntimeSessionState,
    pending_input_events,
)
from .transaction import (
    CommandReceiptCommit,
    CommandReceiptRetention,
    IdleStartHold,
    IdleStartKind,
    SessionTransaction,
    moved_checkpoint,
    session_uuid_namespace,
    with_bash,
    with_catalogs,
)
from .turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from .turn_times import TurnTimes
from .turns import (
    NeverRequestTurnContinuation,
    TurnCompleted,
    TurnContinuationPolicy,
    TurnContinuationRequested,
    TurnFailed,
    TurnInterrupted,
    TurnRunResult,
)
from .warning_log import (
    LargeSessionLog,
    log_command_refused,
    log_unended_turn_failure,
)

if TYPE_CHECKING:
    # The sandbox package imports Session commands, so a runtime import would be a cycle.
    from ..sandbox import SandboxCoordinator

logger = get_logger(__name__)
# A tools refresh that another refresh overtakes lists once more against the new catalog.
_TOOLS_REFRESH_ATTEMPTS = 2

# The longest a probe lists failed capability sources. On a Workflow Host each listing
# is an activity that retries and can wait for the source's startup timeout; past this
# budget the probe fails. It runs beside the Turn it starts for, which never waits for it.
_FAILED_SOURCE_PROBE_BUDGET_SECONDS = 5.0
# Failed probes in a row that are each followed by a probe at the next Turn start;
# later probes wait twice as many Turn starts each time, up to the cap.
_FAILED_SOURCE_EAGER_PROBES = 2
_FAILED_SOURCE_PROBE_GAP_CAP = 16
_MESSAGE_TOO_LARGE_CODE = "message_too_large"
_NOTICE_STEERED_RESULTS = (
    core_protocol.ToolSucceededEvent,
    core_protocol.ToolFailedEvent,
    core_protocol.ToolResultEvent,
    core_protocol.FilesystemSucceededEvent,
    core_protocol.FilesystemFailedEvent,
    core_protocol.HookCompletedEvent,
    core_protocol.HookFailedEvent,
)


class _RuntimeLiveOutput(
    RestartableActionLiveOutputPublisher,
    ActionResultLiveOutputPublisher,
    HookNoticeLiveOutputPublisher,
    RetryReportingActionLiveOutputPublisher,
):
    def __init__(self, runtime: "SessionRuntime") -> None:
        self._runtime = runtime
        self._completion_events = runtime._live_completions

    def completion_event_state(self, action_id: str) -> CompletionEventState | None:
        existing = self._completion_events.get(action_id)
        if existing is not None:
            return existing.model_copy(deep=True)
        reserved = self._runtime._transaction.committed_state.event_producer.completion_events.get(
            action_id
        )
        if reserved is None:
            return None
        self._completion_events[action_id] = reserved.model_copy(deep=True)
        return self._completion_events[action_id].model_copy(deep=True)

    def action_result_publisher(self, action_id: str) -> ActionResultPublisher | None:
        opened = self._runtime._transaction.committed_state.event_producer.open_entries.get(
            action_id
        )
        if not isinstance(opened, OpenToolResultEntry):
            return None
        return _RuntimeToolPartialResults(self._runtime, action_id)

    async def publish_hook_notice(self, action_id: str, notice: HookNotice) -> None:
        await self._runtime._publish_hook_notice(action_id, notice)

    def restart_completion(self, action_id: str) -> None:
        failed = self._completion_events.pop(action_id, None)
        if failed is None:
            return
        reserved = self.completion_event_state(action_id)
        if reserved is None:
            return
        # This host shows every entry an attempt opens, until a retry follows shown ones.
        self._completion_events[action_id] = restart_completion_events(
            reserved, failed, {entry.entry_id for entry in failed.entries}
        )

    async def publish_model_retry(
        self, action: core_protocol.LLMCallActionVariant, retry: ModelCallRetry | None
    ) -> None:
        await self._runtime._publish_model_retry(action, retry)

    async def publish(
        self,
        action_id: str,
        purpose: Literal["agent", "compaction"],
        delta: ModelCompletionDelta,
    ) -> None:
        if purpose == "compaction":
            return
        completion = self._completion_events.get(action_id)
        if completion is None:
            reserved = self.completion_event_state(action_id)
            if reserved is None:
                return
            self._completion_events[action_id] = reserved
            completion = reserved
        await self._runtime._publish_completion_delta(
            completion,
            delta,
            live=not completion.abandoned_entries,
        )


class _RuntimeToolPartialResults(ActionResultPublisher):
    """Publish partial results on the result entry of a tool the Runtime runs in its own process."""

    def __init__(self, runtime: "SessionRuntime", action_id: str) -> None:
        self._runtime = runtime
        self._action_id = action_id

    async def publish(self, partial: ProvidedToolInvocationSucceeded) -> None:
        await self._runtime._publish_tool_partial_result(self._action_id, partial)

    async def close(self, *, send_unsent: bool) -> None:
        # Each partial result is published when it is reported: none is left unsent.
        del send_unsent


def _turn_content_blocks(
    content: str | list[core_protocol.ContentBlock],
) -> list[core_protocol.ContentBlock]:
    if isinstance(content, str):
        return [core_protocol.TextContentBlock(text=content)]
    return list(content)


def _effective_config(
    base_config: core_protocol.HarnessConfig,
    materialization: SessionMaterialization,
) -> core_protocol.HarnessConfig:
    return base_config.model_copy(
        update={
            "capabilities": materialization.core_capabilities,
            "plugins": materialization.core_plugins,
            "skill_catalog_fingerprint": materialization.skill_catalog_fingerprint,
        }
    )


def _skill_read_revision(pending: PendingAction) -> int | None:
    if not isinstance(pending, PendingHostAction):
        return None
    if not isinstance(pending.action, core_protocol.RuntimeBuiltinToolCallAction):
        return None
    if pending.action.call.name != core_protocol.SKILL_READ_TOOL_NAME:
        return None
    return pending.capability_revision


def _turn_failure_cannot_settle(error: BaseException) -> bool:
    """Whether `error` leaves the Session in a state that failing its Turn cannot settle.

    A failed commit leaves the journal unknown, and a refused command means this Runtime and
    Core disagree on the Session's state.
    """

    return any(
        isinstance(cause, (RuntimeCommitError, HarnessCommandRejectedError))
        for cause in exception_chain(error)
    )


@dataclass(frozen=True, slots=True)
class KeptRestore:
    """What a Session restored on its saved agent (``keep_saved_agent``) found on open."""

    differs: bool
    """Whether the requested agent differs from the saved one, which the Session runs."""
    capability_notices: tuple[tuple[str, str, JsonValue], ...]
    """One error notice per saved Tool this build lacks."""
    dropped_hooks: tuple[HookExecutionRoute, ...]
    """Each saved Hook this build lacks: it is skipped, with one warning notice."""
    builtin_notices: tuple[tuple[str, str, JsonValue], ...]
    """One error notice per saved built-in tool group this Host does not serve."""


@dataclass(frozen=True, slots=True)
class _DrivenTurn:
    """A driven Turn's result, plus a command admission that failed as it ended."""

    result: TurnRunResult
    admission_error: Exception | None = None


class _RewindRunningError(Exception):
    """A command reached Core while a rewind stops background processes. `_commit_after_rewind`
    never lets one reach it: it waits for the rewind to end first."""


class _WorkLock(asyncio.Lock):
    """A lock the Runtime counts as work while it is held: its release can be the last change
    before the Session is idle, so it wakes the waiters that check for idleness."""

    def __init__(self, released: Callable[[], None]) -> None:
        super().__init__()
        self._released = released

    def release(self) -> None:
        super().release()
        self._released()


class RefreshTurnActiveError(ValueError):
    """A refresh that moves the Session to another model provider found Turn `turn_id`
    running; nothing applied, and the same refresh can be repeated once that Turn has ended.
    A `ValueError`, as a refresh's other refusals."""

    def __init__(self, turn_id: str, message: str) -> None:
        super().__init__(message)
        self.turn_id = turn_id


class SessionRuntime(SessionCommandHandler):
    """Run one recoverable Session across local or Workflow hosts.

    Command acceptance and Action-result delivery are serialized. External
    work starts only from committed `pending_actions`; its result is committed
    as `pending_command` before Core consumes it. A failed transition commit
    restores Core from the previous checkpoint.
    """

    def __init__(
        self,
        *,
        transaction: SessionTransaction,
        executor: ActionExecutor,
        event_publisher: SessionEventPublisher,
        determinism: DeterminismSource,
        capability_installation: CapabilityInstallation,
        capability_manager: CapabilityManager,
        condition_waiter: SessionConditionWaiter,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        sink: ObservabilitySink | None = None,
        turn_times: TurnTimes,
        background_process_handler: BackgroundProcessToolHandler | None = None,
        agents: AgentRuntimeBinding | None = None,
        wake_idle_on_commands: bool = False,
        announce_own_turn: Callable[[str], Awaitable[None]] | None = None,
        interrupted_calls: Mapping[str, str] | None = None,
        is_cancellation: Callable[[Exception], bool] | None = None,
    ) -> None:
        self._transaction = transaction
        # Only the Workflows host opens a Runtime in Workflow code.
        self._harness_host: HarnessHost = "workflow" if workflow_code_runs() else "local"
        # Its reads close over the transaction, not the Runtime: a cycle back to the Runtime
        # would keep a closed one alive until Python's next cyclic garbage collection.
        self._large_session_log = LargeSessionLog(
            session_id=transaction.committed_state.session_id,
            harness_host=self._harness_host,
            threshold_bytes=turn_policy.large_session_log_bytes,
            message_count=lambda: transaction.inspection.message_count,
            conversation_json=lambda: transaction.export_conversation_json(
                ForkedContext(mode="forked", turns="all")
            ),
        )
        self._turn_times = turn_times
        # Exceptions the Host raises to cancel a Turn's driver; asyncio's own are not `Exception`.
        self._is_cancellation = is_cancellation or _never_a_cancellation
        self._condition_waiter = condition_waiter
        self._determinism = determinism
        self._intake_limits = intake_limits
        self._program_policy = program_policy
        self._wait_policy = wait_policy
        self._turn_policy = turn_policy
        self._notification_policy = notification_policy
        self._process_watcher_policy = process_watcher_policy
        self._app_tool_call_policy = app_tool_call_policy
        self._command_observer: SessionCommandObserver | None = None
        self._sandbox_coordinator: SandboxCoordinator | None = None
        self._turn_scope: Callable[[str], AbstractAsyncContextManager[None]] | None = None
        self._command_receivers: dict[str, set[asyncio.Future[SessionCommandResult]]] = {}
        # When a buffered command arrived, so its latency includes its wait for admission,
        # such as a compaction's.
        self._command_arrivals: dict[str, int] = {}
        self._pending_index: PendingCommandIndex | None = None
        self._pending_index_revision = 0
        self._capability_installation = capability_installation
        self._capability_manager = capability_manager
        self._background_process_handler = background_process_handler
        self._agents = agents
        self._wake_idle_on_commands = wake_idle_on_commands
        self._announce_own_turn_to_host = announce_own_turn
        # The executor's completion route; a refresh can move it to another model.
        self._completion_config: CompletionConfig | None = None
        # The route of compaction calls when it is not the agent's.
        self._compaction_route: CompactionRoute | None = None
        # The Host's own executor, under the Session's wrappers; it owns the route.
        self._route_executor: ActionExecutor | None = None
        self._kept_restore: KeptRestore | None = None
        self._reported_result_deliveries = set(transaction.committed_state.result_delivery_outcomes)
        self._result_delivery = (
            AgentResultDelivery(
                agents.control_plane,
                next_request=self._next_agent_result,
                settle=self._settle_agent_result,
            )
            if agents is not None and agents.topology.parent_session_id is not None
            else None
        )
        self._child_hold_delivery = (
            ChildHoldDelivery(
                agents.control_plane,
                pending_requests=self._pending_child_holds,
                settle=self._settle_child_hold,
            )
            if agents is not None
            else None
        )
        self._input_lock = _WorkLock(condition_waiter.notify_changed)
        executor = CompactionStartLogExecutor(
            executor,
            session_id=transaction.committed_state.session_id,
            config=lambda: transaction.committed_state.config,
        )
        # A restored Session runs the Host's current bash maximum (see `_open_from_host`), so
        # a bash call it saved under a higher one is refused here, as Core refuses a fresh one.
        executor = BashMaximumActionExecutor(
            executor, config=lambda: transaction.committed_state.config
        )
        self._agent_executor = AgentActionExecutor(
            executor,
            self._build_child_controller(agents) if agents is not None else None,
        )
        executor = self._agent_executor
        self._background_process_supervisor = (
            BackgroundProcessSupervisor(
                background_process_handler.gateway,
                limit=background_process_handler.limit,
            )
            if background_process_handler is not None
            else None
        )
        self._sink = guarded_sink(sink)
        self._capability_executor = CapabilityActionExecutor(
            delegate=ModelWaitActionExecutor(
                executor,
                condition_waiter,
                has_pending_input=lambda: transaction.has_pending_model_input,
                time_unix_ms=determinism.time_unix_ms,
            ),
            installation=capability_installation,
            time_unix_ms=determinism.time_unix_ms,
            program_time_budget_ms=lambda: (
                transaction.committed_state.config.settings.tools.programmatic.max_elapsed_ms
            ),
            sign_in_refusals=transaction.sign_in_refusals,
            sink=self._sink,
            session_inputs=transaction.committed_state.session_inputs,
            interrupted_calls=interrupted_calls,
        )
        self._scheduler = SessionActionScheduler(self._capability_executor)
        self._event_publisher = event_publisher
        # Accepted active-turn commands a Turn driver is settling; only it acknowledges them.
        self._settling_source_ids: set[str] = set()
        # Acknowledgements of steers committed by `submit_from_source`, with their receipt
        # keys. They publish the public user entry, so they wait for the steered completion
        # like active-turn commands. Each is popped before it runs, so a failed one is not
        # retried here; its source recovers through its own receipt.
        self._deferred_source_acknowledgements: list[tuple[str, Callable[[], Awaitable[None]]]] = []
        # A driver and an idle resolver can drain together after a Turn ends; one drain at a
        # time keeps entries in commit order, and a drain returns only once all are published.
        self._deferred_acknowledgement_lock = asyncio.Lock()
        self._advance_lock = _WorkLock(condition_waiter.notify_changed)
        self._refresh_lock = _WorkLock(condition_waiter.notify_changed)
        # One retry decision at a time. The backoff of its probes is saved state
        # (`failed_source_probe_backoff`).
        self._failed_sources_retry_lock = _WorkLock(condition_waiter.notify_changed)
        # The probe that lists failed sources beside a Turn, and what it heard back from them
        # once they changed, which the next Turn start installs. In memory only: a continuation
        # installs it first, and a reopened Session probes again. A running probe is no work
        # that idleness waits for: closing the Runtime cancels it.
        self._failed_sources_probe: asyncio.Task[None] | None = None
        self._recovered_sources: _RecoveredListing | None = None
        # The last decision, under the lock, to probe or to skip by backoff. A caller that waited
        # for the lock while one was made, or that comes for its Turn start by another path,
        # takes that decision.
        self._failed_sources_decision = _FailedSourcesDecision(decisions=0, turn_id=None)
        # The Turn this Runtime opened in, if any: its start was decided by an earlier Runtime,
        # whose probe the close cancelled, so driving it decides again.
        self._turn_active_at_open = transaction.inspection.active_turn_id
        self._post_commit_lock = _WorkLock(condition_waiter.notify_changed)
        # Orders publications: a streamed delta that passed its check is published before
        # the outbox batch of the commit that follows it.
        self._publication_lock = asyncio.Lock()
        self._close_lock = asyncio.Lock()
        self._lifecycle_task: asyncio.Task[None] | None = None
        self._supervisor_task: asyncio.Task[None] | None = None
        # Set by each state commit: ends the process watcher's wait after a failed wait early.
        self._process_watcher_wake = asyncio.Event()
        self._in_flight_notifications: dict[str, asyncio.Task[None]] = {}
        # Announcements of the Turns this Runtime started on its own, until each is sent.
        self._own_turn_announcements: set[asyncio.Task[None]] = set()
        # Pending notifications whose commit failed permanently; kept only while pending.
        self._given_up_notifications: set[str] = set()
        # Pending notifications that used all their attempts; the next state commit clears it.
        self._deferred_notifications: set[str] = set()
        self._disposing = False
        self._transaction_teardown_started = False
        self._next_live_output_sequence = 0
        # The live state of each model call this Runtime streams, until a commit ends the
        # call: an interrupt closes its entries with the text they were shown with.
        self._live_completions: dict[str, CompletionEventState] = {}
        self._admission = AgentInputAdmitter(
            binding=agents,
            transaction=transaction,
            determinism=determinism,
            live_completions=self._live_completions,
            wakes_idle=wake_idle_on_commands,
            max_automatic_turns=turn_policy.max_automatic_turns,
        )
        self._compaction = ManualCompactionCoordinator(
            compacting=lambda: self._compacting,
            commit_start=self._commit_compaction_start,
            advance=self._advance_compaction,
            has_pending_actions=lambda: bool(self._transaction.committed_state.pending_actions),
            closing=lambda: self._closing,
            notify_changed=condition_waiter.notify_changed,
        )
        # Failures already logged. Outbox entries and background process work are retried
        # after every commit and live output fails per delta, so each failure is logged once.
        self._logged_publication_failure: str | None = None
        self._logged_abandonment_failure: str | None = None
        self._logged_live_output_failure: str | None = None
        self._logged_process_supervision_errors: set[str] = set()
        # App tool calls running now, by the capability revision each pinned: a View's call is work
        # for the idle stop of plugin servers, and its revision must outlive it, since the call
        # resolves its tool and its post_tool_call Hooks against it after the tool has run.
        self._app_calls_in_flight: Counter[int] = Counter()
        # The stdio sources a refresh replaced that the revision a running app's call pins still
        # runs, once per process: the stop an app's call starts as it ends takes them.
        self._stdio_sources_to_stop_after_app_calls: list[McpStdioSourceConfiguration] = []
        # App's calls that answered and still run, after a cancel, or whose stop of the servers
        # they held has not ended: still the Session's work.
        self._app_calls_ending = 0
        self._held_stdio_stops: set[asyncio.Task[None]] = set()
        # App's calls past their limit that answered while their clean-up still ran: each counts
        # in `_app_calls_ending` until it ends, and the Runtime's close waits for them.
        self._app_calls_unfinished: set[asyncio.Future[AppToolCallRan]] = set()
        self._rewinding = False
        self._closing = False
        self._closed = False
        # In memory only: a Host that restores a stopping Session closes the intake again.
        self._message_intake_closed = False
        # In memory only, as above: a single-turn Host sets it again on every run.
        self._intake_closes_at_turn_end = False
        # In memory only: Host settings whose adoption changes messages[0] are deferred while a
        # Turn runs and applied once Core is idle (ADR 0041).
        self._desired_catalogs: core_protocol.CatalogPlacement | None = (
            self._transaction.committed_state.base_config.settings.context.catalogs
        )
        self._desired_bash: core_protocol.BashSettings = (
            self._transaction.committed_state.base_config.settings.tools.bash
        )

    @property
    def background_processes(self) -> BackgroundProcessControl:
        handler = self._background_process_handler
        return BackgroundProcessControl(
            gateway=None if handler is None else handler.gateway,
            limit=DEFAULT_BACKGROUND_PROCESS_LIMIT if handler is None else handler.limit,
            state=lambda: self._transaction.committed_state,
            commit=self._commit_process_record,
            closing=lambda: self._closing or self._closed or self._disposing,
        )

    @classmethod
    async def _open_from_host(
        cls,
        *,
        config: core_protocol.HarnessConfig,
        initial_history: list[core_protocol.Message],
        initial_history_entry_count: int = 0,
        initial_preview: str = "",
        conversation: core_protocol.ConversationSeed | None = None,
        imported_history: Sequence[HistoryImportEntry] = (),
        journal: SessionJournal,
        executor: ActionExecutor,
        event_publisher: SessionEventPublisher,
        determinism: DeterminismSource,
        callback_port: CapabilityCallbackPort | None,
        callback_timeout: timedelta,
        capability_configuration: CapabilityConfiguration,
        capability_manager: CapabilityManager,
        condition_waiter: SessionConditionWaiter,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        notification_policy: BackgroundNotificationPolicy = DEFAULT_BACKGROUND_NOTIFICATION_POLICY,
        process_watcher_policy: ProcessWatcherPolicy = DEFAULT_PROCESS_WATCHER_POLICY,
        app_tool_call_policy: AppToolCallPolicy = DEFAULT_APP_TOOL_CALL_POLICY,
        sink: ObservabilitySink | None = None,
        turn_times: TurnTimes,
        start_new_actions: bool = True,
        background_process_handler: BackgroundProcessToolHandler | None = None,
        session_inputs: dict[str, JsonValue] | None = None,
        start_instructions: Sequence[core_protocol.InstructionsUpsertEvent] = (),
        agents: AgentRuntimeBinding | None = None,
        wake_idle_on_commands: bool = False,
        announce_own_turn: Callable[[str], Awaitable[None]] | None = None,
        completion_catalogue: CompletionCatalogueSnapshot | None = None,
        completion_warnings: tuple[CompletionWarning, ...] = (),
        completion_config: CompletionConfig | None = None,
        compaction_route: CompactionRoute | None = None,
        interrupt_restored_tool_calls: bool = False,
        stream_idle_timeout_seconds: float | None = None,
        continuation: SessionContinuation | None = None,
        is_cancellation: Callable[[Exception], bool] | None = None,
        keep_saved_agent: bool = False,
        known_connector_listing: MistralConnectorListing | None = None,
        on_created_at: Callable[[int], None] | None = None,
    ) -> "SessionRuntime":
        """Create or restore a Session from private Host-owned preparation inputs.

        With ``interrupt_restored_tool_calls``, the side-effecting tool calls a restored
        Session holds do not run again; each gets an outcome-unknown result. A Host sets it
        when nothing else keeps a call from running twice, as when a new process reopens a
        Session that an earlier one saved mid-call.

        A new Session records ``stream_idle_timeout_seconds``, the limit its Host resolved;
        a restored one keeps the limit it saved.

        ``continuation`` applies to a new Session only: a restored Session keeps the id epoch
        and notices it was created with. See ``SessionTransaction.open``.

        A restored Session refuses a requested configuration or capability configuration
        that differs from the one it saved. With ``keep_saved_agent``, it runs on the saved
        ones instead: its Host reopens it on other code, such as a newer build of its
        worker. What a restore adopts from the Host in any case, such as model facts and
        bash timeouts, it still adopts. What the new code lost never fails the open: a saved
        Tool with no handler fails its calls with a tool error, a saved Hook with no handler
        lets its input pass, and a saved built-in tool group (file tools, bash, background
        processes) this Host does not serve is turned off. The runtime's ``kept_restore``
        names each one as a notice, and whether the requested agent differs; the Host then
        shows the notices with ``settle_kept_restore``, or applies the requested agent with
        a refresh.

        ``start_instructions`` are upserted, in order, when a new Session is created, in the
        commit that first saves it; a refusal fails the open and saves nothing. A restored
        Session takes its live instructions from Core's checkpoint, so it upserts none.

        A new Session takes ``known_connector_listing`` (see ``list_mistral_connectors``) as its
        connector listing instead of listing them, so a Host can list them while it prepares
        something else. A restored Session ignores it.

        ``imported_history`` seeds a new Session from entries its caller gave: the model sees
        them, and the Session publishes them as its first history entries, ``history:import:<i>``
        plus an interrupted result for each call with no result (``build_imported_history``),
        in the commit that first saves it. A restored Session
        already holds them, so it ignores them. Only a Session's first open passes them: they
        are refused with another starting history or a ``continuation``, whose earlier chain
        already published its entries (``ValueError``). Raises ``HistoryImportError`` for
        content a Session cannot replay.
        """

        if imported_history and (
            initial_history
            or initial_history_entry_count
            or conversation is not None
            or continuation is not None
        ):
            raise ValueError("imported history cannot be combined with another starting history")

        config = _with_background_process_mode(
            config,
            enabled=background_process_handler is not None,
            ends_wake_idle_agent=wake_idle_on_commands,
        )
        turn_settings = turn_policy.resolve_turn_settings(config.settings.turn)
        config = _with_runtime_limits(
            config,
            intake_limits,
            program_policy,
            wait_policy,
            turn_settings,
        )
        if agents is not None:
            validate_subagent_catalog(agents.definition.agent_config)
            config = _with_agent_tools(config, agents, wakes_idle=wake_idle_on_commands)
        process_limit = (
            background_process_handler.limit
            if background_process_handler is not None
            else DEFAULT_BACKGROUND_PROCESS_LIMIT
        )
        created_at = determinism.next().time_unix_ms
        restored_state = await journal.load()
        imported_entries: list[HistoryEntry] = []
        if restored_state is None and imported_history:
            imported = build_imported_history(imported_history, created_at=created_at)
            initial_history = imported.messages
            initial_history_entry_count = len(imported.entries)
            initial_preview = initial_preview or first_prompt_preview(imported.entries)
            imported_entries = imported.entries
        interrupted_calls = (
            interrupted_on_restore(restored_state.pending_actions)
            if interrupt_restored_tool_calls and restored_state is not None
            else None
        )
        # The configuration the saved checkpoint was taken under: Core moves the
        # restored Session from it, as a reconfiguration would.
        checkpoint_config = restored_state.config if restored_state is not None else None
        desired_catalogs = config.settings.context.catalogs
        desired_bash = config.settings.tools.bash
        prepared: list[PreparedCapabilities] = []
        kept_restore: KeptRestore | None = None
        try:
            if restored_state is None:
                config = _with_prompts(config, INTERNAL_OVERRIDES.prompts)
                config = _with_action_id_namespace(
                    config, continuation.id_epoch if continuation is not None else None
                )
                candidate = await capability_manager.prepare(
                    configuration=capability_configuration,
                    base_config=config,
                    revision=0,
                    known_connector_listing=known_connector_listing,
                )
                prepared.append(candidate)
                base_config = config
                effective_config = _effective_config(config, candidate.materialization)
                materializations = {candidate.materialization.revision: candidate.materialization}
            else:
                if restored_state.process_limit != process_limit:
                    raise ValueError(
                        "journal process limit does not match requested Runtime configuration"
                    )
                # A restored Session keeps the prompts and the id epoch it was created with.
                config = _with_prompts(config, restored_state.base_config.settings.prompts)
                config = _with_action_id_namespace(config, restored_state.event_producer.id_epoch)
                # And its session tools, which Core fixes for the Session's lifetime: a Host that
                # turned them on or off since serves only the Sessions it starts so.
                config = _with_session_tools(
                    config, restored_state.base_config.settings.tools.sessions
                )
                if agents is not None:
                    # It also keeps its agent tools: a lowered depth limit refuses new spawns
                    # without removing tools from a saved conversation. Whether a message
                    # starts an idle child still follows the requested tree policy (below).
                    config = _with_tree_policy_of(
                        _with_subagent_tools(
                            config, restored_state.base_config.settings.tools.subagents
                        ),
                        config,
                    )
                # The host compiles model facts and the compaction policy from its
                # completion config, so a restored Session adopts the requested ones,
                # and Core moves its context onto them (below).
                restored_state.base_config = _with_model_facts_of(
                    restored_state.base_config, config
                )
                restored_state.config = _with_model_facts_of(restored_state.config, config)
                # The bash timeouts are the Host's current ones, as its Runtime runs
                # them; a restored Session adopts them.
                bash_timeout = config.settings.tools.bash_timeout
                restored_state.base_config = _with_bash_timeout(
                    restored_state.base_config, bash_timeout
                )
                restored_state.config = _with_bash_timeout(restored_state.config, bash_timeout)
                # So are its bash settings, such as whether bash and process.start offer a
                # description. When background processes are enabled, changing descriptions
                # rewrites messages[0] on restore and changes ToolContracts for process.start,
                # so a mid-turn restore keeps the running Turn's setting until idle.
                saved_bash = restored_state.base_config.settings.tools.bash
                restored_mid_turn = _is_restored_mid_turn(restored_state)
                if (
                    restored_mid_turn
                    and restored_state.base_config.settings.tools.background_processes.mode
                    == "enabled"
                    and desired_bash != saved_bash
                ):
                    config = with_bash(config, saved_bash)
                else:
                    restored_state.base_config = with_bash(restored_state.base_config, desired_bash)
                    restored_state.config = with_bash(restored_state.config, desired_bash)
                # And its catalog placement (system prompt or keyed instructions). Core rebuilds
                # messages[0] on restore while catalogs::sync runs only from Idle | Terminal
                # (ADR 0041), so a mid-turn restore keeps the running Turn's placement and defers
                # the Host's desired placement to the next idle boundary.
                saved_catalogs = restored_state.base_config.settings.context.catalogs
                if restored_mid_turn and desired_catalogs != saved_catalogs:
                    config = with_catalogs(config, saved_catalogs)
                else:
                    restored_state.base_config = with_catalogs(
                        restored_state.base_config, desired_catalogs
                    )
                    restored_state.config = with_catalogs(restored_state.config, desired_catalogs)
                # The command environment is the Host's current shell profile; a restored
                # Session adopts an enabled profile while preserving the enabled-vs-disabled
                # boundary.
                restored_state.base_config = _with_command_environment_of(
                    restored_state.base_config, config
                )
                restored_state.config = _with_command_environment_of(restored_state.config, config)
                # Whether a message starts an idle child, or a child's input or process end wakes
                # this idle agent, is the tree policy's choice; a restored Session adopts it, as
                # Core does.
                restored_state.base_config = _with_tree_policy_of(
                    restored_state.base_config, config
                )
                restored_state.config = _with_tree_policy_of(restored_state.config, config)
                agent_types = _journal_agent_types(restored_state, config)
                config = _with_agent_types(config, agent_types)
                restored_state.base_config = _with_agent_types(
                    restored_state.base_config, agent_types
                )
                restored_state.config = _with_agent_types(restored_state.config, agent_types)
                unserved: list[str] = []
                if keep_saved_agent:
                    # The Host has no handler for a built-in it does not serve: the Session
                    # goes on without it, as Core moves it from its saved config.
                    unserved = [
                        name
                        for name, _ in _builtins_not_served(
                            restored_state.base_config, served=config
                        ).values()
                    ]
                    restored_state.base_config = _without_builtins_not_served(
                        restored_state.base_config, served=config
                    )
                    restored_state.config = _without_builtins_not_served(
                        restored_state.config, served=config
                    )
                # It also adopts the large-output policy: whether, and above what size, it saves a
                # large tool result to a file and shows the model an excerpt. Only a Session with
                # file tools can read such a file back; one without keeps results inline.
                restored_state.base_config = _with_large_output_of(
                    restored_state.base_config, config
                )
                restored_state.config = _with_large_output_of(restored_state.config, config)
                base_config = _with_runtime_limits(
                    _with_migrated_builtins(restored_state.base_config, config),
                    intake_limits,
                    program_policy,
                    wait_policy,
                    turn_settings,
                )
                effective_config = _with_runtime_limits(
                    _with_migrated_builtins(restored_state.config, config),
                    intake_limits,
                    program_policy,
                    wait_policy,
                    turn_settings,
                )
                config_differs = config != base_config and config != effective_config
                if not keep_saved_agent and config_differs:
                    raise ValueError(
                        "journal configuration does not match requested Harness config"
                    )
                if not restored_state.capability_materializations:
                    candidate = await capability_manager.prepare(
                        configuration=capability_configuration,
                        base_config=base_config,
                        revision=restored_state.active_capability_revision,
                    )
                    prepared.append(candidate)
                    restored_state.capability_materializations = {
                        candidate.materialization.revision: candidate.materialization
                    }
                    restored_state.config = _effective_config(
                        base_config, candidate.materialization
                    )
                    # The journal saves the new configuration, so it saves the
                    # checkpoint moved onto it too.
                    restored_state.core_checkpoint = moved_checkpoint(
                        restored_state.config,
                        restored_state.core_checkpoint,
                        moved_from=checkpoint_config,
                    )
                    checkpoint_config = restored_state.config
                    await journal.save(restored_state)
                else:
                    active = restored_state.capability_materializations[
                        restored_state.active_capability_revision
                    ]
                    capabilities_differ = not requests_same_capabilities(
                        capability_configuration, active.configuration
                    )
                    config_differs = config_differs or capabilities_differ
                    if not keep_saved_agent and capabilities_differ:
                        raise ValueError(
                            "journal capability configuration does not match "
                            "requested configuration"
                        )
                    scrubbed = {
                        revision: with_stored_tools_taking_objects(
                            without_mcp_tools_not_taking_objects(materialization)
                        )
                        for revision, materialization in (
                            restored_state.capability_materializations.items()
                        )
                    }
                    if scrubbed != restored_state.capability_materializations:
                        # Saved by an earlier release with tools that Core now refuses: the
                        # Session goes on without such MCP tools, as a new listing would leave
                        # them out, and with each other one restricted to objects.
                        restored_state.capability_materializations = scrubbed
                        restored_state.config = _with_agent_types(
                            restored_state.config.model_copy(
                                update={
                                    "capabilities": scrubbed[
                                        restored_state.active_capability_revision
                                    ].core_capabilities
                                }
                            ),
                            restored_state.config.capabilities.agent_types,
                        )
                        restored_state.core_checkpoint = moved_checkpoint(
                            restored_state.config,
                            restored_state.core_checkpoint,
                            moved_from=checkpoint_config,
                        )
                        checkpoint_config = restored_state.config
                        await journal.save(restored_state)
                    skill_revisions_to_restore = {
                        restored_state.active_capability_revision,
                    }
                    for pending in restored_state.pending_actions:
                        revision = _skill_read_revision(pending)
                        if revision is not None:
                            skill_revisions_to_restore.add(revision)
                    # A Hook call left pending (waiting on an approval, say) whose Hook this
                    # build lost refuses its one tool call; any later call of it passes.
                    pending_action_ids = frozenset(
                        pending.action.action_id for pending in restored_state.pending_actions
                    )
                    for revision in sorted(restored_state.capability_materializations):
                        prepared.append(
                            await capability_manager.restore(
                                restored_state.capability_materializations[revision],
                                restore_skills=revision in skill_revisions_to_restore,
                                tolerate_unbound=keep_saved_agent,
                                pending_action_ids=pending_action_ids,
                            )
                        )
                effective_config = _with_runtime_limits(
                    restored_state.config,
                    intake_limits,
                    program_policy,
                    wait_policy,
                    turn_settings,
                )
                materializations = restored_state.capability_materializations
                if keep_saved_agent:
                    kept_restore = KeptRestore(
                        differs=config_differs,
                        capability_notices=tuple(
                            _unavailable_tool_notices(
                                prepared, restored_state.active_capability_revision
                            )
                        ),
                        dropped_hooks=tuple(
                            _unavailable_hooks(prepared, restored_state.active_capability_revision)
                        ),
                        builtin_notices=tuple(_unserved_builtin_notice(g) for g in unserved),
                    )

            transaction = await SessionTransaction.open(
                base_config=base_config,
                effective_config=effective_config,
                initial_history=initial_history,
                initial_history_entry_count=initial_history_entry_count,
                initial_history_entries=imported_entries,
                initial_preview=initial_preview,
                conversation=conversation,
                journal=journal,
                created_at_unix_ms=created_at,
                restored_state=restored_state,
                capability_materializations=materializations,
                process_limit=process_limit,
                report_processes=background_process_handler is not None
                and background_process_handler.report_to_clients,
                session_inputs=session_inputs,
                intake_limits=intake_limits,
                root_session_id=str(agents.topology.root_session_id)
                if agents
                else effective_config.task_id,
                parent_session_id=str(agents.topology.parent_session_id)
                if agents and agents.topology.parent_session_id is not None
                else None,
                agent_definition=agents.definition if agents is not None else None,
                deliver_agent_results=agents is not None
                and agents.topology.parent_session_id is not None,
                completion_catalogue=completion_catalogue,
                completion_warnings=completion_warnings,
                checkpoint_config=checkpoint_config,
                stream_idle_timeout_seconds=stream_idle_timeout_seconds,
                continuation=continuation,
                start_instructions=[(change, determinism.next()) for change in start_instructions]
                if restored_state is None
                else (),
            )
        except BaseException:
            for candidate in reversed(prepared):
                await candidate.close()
            raise
        capability_installation = CapabilityInstallation(prepared)
        approval_executor = ApprovalActionExecutor(
            delegate=executor,
            callback_port=callback_port,
            callback_timeout=callback_timeout,
            has_session_grant=lambda grant_key: (
                grant_key in transaction.committed_state.session_grants
            ),
            describe_tool=lambda tool_id, approval_revision: describe_tool_from_revisions(
                transaction.committed_state.capability_materializations,
                active_revision=transaction.committed_state.active_capability_revision,
                call_revision=approval_revision,
                tool_id=tool_id,
            ),
        )
        runtime = cls(
            transaction=transaction,
            executor=approval_executor,
            event_publisher=event_publisher,
            determinism=determinism,
            capability_installation=capability_installation,
            capability_manager=capability_manager,
            condition_waiter=condition_waiter,
            intake_limits=intake_limits,
            program_policy=program_policy,
            wait_policy=wait_policy,
            turn_policy=turn_policy,
            notification_policy=notification_policy,
            process_watcher_policy=process_watcher_policy,
            app_tool_call_policy=app_tool_call_policy,
            sink=sink,
            turn_times=turn_times,
            background_process_handler=background_process_handler,
            agents=agents,
            wake_idle_on_commands=wake_idle_on_commands,
            announce_own_turn=announce_own_turn,
            interrupted_calls=interrupted_calls,
            is_cancellation=is_cancellation,
        )
        runtime._completion_config = completion_config
        runtime._compaction_route = compaction_route
        runtime._route_executor = executor
        runtime._kept_restore = kept_restore
        runtime._desired_catalogs = desired_catalogs
        runtime._desired_bash = desired_bash
        try:
            if interrupt_restored_tool_calls and restored_state is not None and start_new_actions:
                async with runtime._input_lock:
                    restored_pending = transaction.committed_state.pending_command
                    if (
                        restored_pending is not None
                        and restored_pending.action_id
                        in transaction.committed_state.event_producer.completion_events
                    ):
                        await runtime._apply_staged_action_result(start_new_actions=False)
                    if (active_turn_id := transaction.inspection.active_turn_id) is not None:
                        await transaction.record_resumed_turn(
                            turn_id=active_turn_id, determinism=runtime._determinism.next()
                        )
            restored_pending = transaction.committed_state.pending_command
            if (
                restored_pending is not None
                and restored_pending.refresh_capabilities_requested
                and transaction.committed_state.capability_materializations
            ):
                await runtime._refresh_staged_capabilities(
                    transaction.committed_state.capability_materializations[
                        transaction.committed_state.active_capability_revision
                    ].configuration,
                    start_new_actions=start_new_actions,
                )
            if on_created_at is not None and restored_state is None:
                on_created_at(transaction.committed_state.event_producer.session_created_at)
            await runtime._after_state_commit(start_new_actions=start_new_actions)
        except BaseException as error:
            try:
                await runtime.close()
            except BaseException as cleanup_error:
                error.add_note(f"Runtime cleanup also failed: {cleanup_error!r}")
            raise
        # Counted by the held-Session gauges until it closes or Python frees it.
        hold_session(runtime, runtime._harness_host)
        return runtime

    @property
    def state(self) -> RuntimeSessionState:
        return self._transaction.build_state_snapshot()

    @property
    def held_state_bytes(self) -> int | None:
        """The size of the committed Core checkpoint this Runtime holds, in characters of its
        JSON: its UTF-8 size for ASCII text, up to 3 times less for CJK text. None once closed.

        Core serializes the checkpoint at every commit, so reading its length adds no
        serialization and does not grow with it. The metrics exporter reads it from its own
        thread: the read takes one reference, so it never sees a commit half done.
        """

        if self._closed:
            return None
        return len(self._transaction.committed_state.core_checkpoint)

    @property
    def session_id(self) -> str:
        """This Session's ID. Reads committed state without copying it."""

        return self._transaction.committed_state.session_id

    @property
    def session_created_at_unix_ms(self) -> int:
        """When this Session was created. Reads committed state without copying it."""

        return self._transaction.committed_state.event_producer.session_created_at

    @property
    def turns_to_drive(self) -> tuple[str, ...]:
        """The Turns that wait to be driven, in order. Reads committed state without copying it."""

        return tuple(self._transaction.committed_state.turns_to_drive)

    @property
    def turn_in_progress(self) -> bool:
        """Whether a Turn runs or waits to be driven. Reads committed state without copying it."""

        state = self._transaction.committed_state
        return bool(state.turns_to_drive) or state.event_producer.active_turn is not None

    @property
    def turn_to_interrupt(self) -> str | None:
        """The Turn an interrupt that names no Turn targets, or None when no Turn is left to end.

        That is the active Turn, else the next Turn to drive that has not ended: a Turn admitted
        but not yet projected. A Turn that has ended stays to drive until its driver finishes it,
        and is never the target.
        """

        state = self._transaction.committed_state
        active = state.event_producer.active_turn
        if active is not None:
            return active.turn_id
        return next(
            (turn_id for turn_id in state.turns_to_drive if turn_id not in state.terminal_turns),
            None,
        )

    @property
    def sandbox_checkpointing(self) -> bool:
        """Whether the bound sandbox coordinator is taking a checkpoint, or is about to take one for
        the idle period that just began."""

        return self._sandbox_coordinator is not None and self._sandbox_coordinator.checkpointing

    def wake_sandbox_watcher(self) -> None:
        """Have the sandbox's idle watcher check the Session again, for a host that polls
        `sandbox_checkpointing`: a watcher that missed the change that made the Session idle,
        which nothing signalled, takes up that idle period then."""

        self._condition_waiter.notify_changed()

    @property
    def children_working(self) -> bool:
        """Whether a direct child Session is starting or running a Turn for this Session."""

        return any(
            isinstance(child, ProvisioningChild | RunningChild)
            for child in self._transaction.committed_state.children.values()
        )

    @property
    def children_open(self) -> bool:
        """Whether a direct child Session may still run, even while it waits for a message.

        A failed Turn leaves its child Session open; only the child's end closes it.
        """

        return any(
            isinstance(child, ProvisioningChild | RunningChild | IdleChild | FailedChild)
            for child in self._transaction.committed_state.children.values()
        )

    @property
    def app_calls_in_flight(self) -> bool:
        """Whether an MCP App's tool call runs now, outside every Turn.

        Such a call uses the sandbox like a Turn's tool call, and stages no pending Action, so a
        Host that asks whether anything needs the sandbox reads this too.
        """

        return bool(self._app_calls_in_flight) or self._app_calls_ending > 0

    @property
    def unfinished_action_ids(self) -> frozenset[str]:
        """Actions Core asked for whose result Core has not accepted yet."""

        state = self._transaction.committed_state
        action_ids = {pending.action.action_id for pending in state.pending_actions}
        if state.pending_command is not None:
            action_ids.add(state.pending_command.action_id)
        return frozenset(action_ids)

    @property
    def safely_idle(self) -> bool:
        """Whether execution owns no unfinished work that residency may abandon.

        Hosts must serialize owner selection and cleanup with their command
        ingress. Retained history, settled receipts, and child identities are
        not live work; pending model input, process supervision, held subagent
        notices and an app's tool call are. Held context and finished
        background-process notices are not: the saved state keeps them until
        the next Turn takes them.
        """
        # An app's call runs outside any Turn and stages no pending Action, so nothing else here
        # counts it.
        return (
            self._is_safely_idle(capability_context_is_work=True) and not self.app_calls_in_flight
        )

    @property
    def rewindable(self) -> bool:
        """Whether a rewind can run: safely idle, but for capability notices that wait for the
        next Turn, and with no sub-agent working.

        A rewind leaves the notices waiting, as it can queue one again itself. A working
        sub-agent's result would reach a conversation that no longer holds its spawn.
        """
        return self._is_rewindable()

    def _is_rewindable(
        self,
        *,
        ignore_running_processes: bool = False,
        inside_rewind: bool = False,
    ) -> bool:
        return (
            self._is_safely_idle(
                capability_context_is_work=False,
                ignore_running_processes=ignore_running_processes,
                inside_rewind=inside_rewind,
            )
            # Also an app's call that answered while its clean-up still runs, or whose stop of
            # the servers it held has not ended: a local Hook's clean-up can still send to the
            # Session, which must not happen under a rewind.
            and not self.app_calls_in_flight
            and not self.children_working
        )

    def _is_safely_idle(
        self,
        *,
        capability_context_is_work: bool,
        ignore_running_processes: bool = False,
        inside_rewind: bool = False,
    ) -> bool:
        return (
            self._awaits_command(
                capability_context_is_work=capability_context_is_work,
                ignore_running_processes=ignore_running_processes,
                inside_rewind=inside_rewind,
            )
            and not self._transaction.has_pending_model_input
            and not any(
                isinstance(pending, PendingNotificationInput)
                and not isinstance(
                    pending.notification.source,
                    core_protocol.BackgroundProcessNotificationSource,
                )
                for pending in self._transaction.committed_state.pending_inputs
            )
        )

    @property
    def has_pending_model_input(self) -> bool:
        """Whether model input, such as context sent without a message, waits for the next Turn.

        It keeps the Session busy until a command starts that Turn.
        """
        return self._transaction.has_pending_model_input

    def has_unpublished_rewind(self, entry_id: str) -> bool:
        """Whether a committed rewind from `entry_id` still waits in the outbox to be published.

        Other unpublished batches are earlier work: they do not mean this rewind committed.
        """
        return any(
            isinstance(event, HistoryRewoundEvent) and event.from_entry_id == entry_id
            for batch in self._transaction.committed_state.event_outbox
            for event in batch.events
        )

    @property
    def has_queued_commands(self) -> bool:
        """Whether Session commands wait to run, such as messages queued behind a compaction.

        They start work by themselves once what holds them ends.
        """
        return bool(self._transaction.committed_state.pending_session_commands)

    @property
    def awaiting_command(self) -> bool:
        """Whether nothing runs until a command arrives.

        Unlike ``safely_idle``, model input that arrived after the last Turn counts: it waits
        for the next Turn, which only a command starts.
        """
        return self._awaits_command(capability_context_is_work=True)

    def _awaits_command(
        self,
        *,
        capability_context_is_work: bool,
        ignore_running_processes: bool = False,
        inside_rewind: bool = False,
    ) -> bool:
        state = self._transaction.committed_state
        return not (
            self._closing
            or (not inside_rewind and self._rewinding)
            or (not inside_rewind and bool(self._command_receivers))
            or (not inside_rewind and self._input_lock.locked())
            or self._advance_lock.locked()
            or self._refresh_lock.locked()
            or self._failed_sources_retry_lock.locked()
            or self._post_commit_lock.locked()
            or self._scheduler.has_live_work
            or state.event_producer.active_turn is not None
            or state.turns_to_drive
            or (not inside_rewind and bool(state.pending_session_commands))
            or state.pending_source_receipt_keys
            or state.pending_actions
            or state.pending_command is not None
            or state.event_outbox
            or state.abandonment_outbox
            or (capability_context_is_work and state.pending_capability_context_messages)
            or state.pending_result_turns
            or state.idle_starts.children_to_hold
            or has_pending_child_operations(state)
            or (
                bool(state.abandoned_process_starts)
                if ignore_running_processes
                else BackgroundProcessSupervisor.needs_polling(
                    state.process_records, state.abandoned_process_starts
                )
            )
            or any(
                notification.id not in self._given_up_notifications
                and notification.id not in self._deferred_notifications
                for notification in BackgroundProcessSupervisor.pending_notifications(
                    state.process_records
                )
            )
            or self._in_flight_notifications
        )

    async def wait_until_safely_idle(self) -> None:
        """Wait on ordinary Runtime changes, without adding a host-owned work queue."""
        await self._condition_waiter.wait_for_condition(lambda: self.safely_idle or self._closing)

    async def call_tool(
        self,
        *,
        group_name: str,
        tool_name: str,
        arguments: dict[str, JsonValue],
        call_id: str,
    ) -> core_protocol.ToolResult:
        """Call one plugin tool outside the model's turns, as an MCP App's View does.

        The tool runs in the Session's active capabilities, as a model's call of it would, with
        no Turn: the model does not see the call. The tool guardrails and Hooks that match the
        tool run around it, as for a model's call, with no Turn. The result is what they leave,
        and the call's history entry carries it. Raises `AppToolCallRefusedError` for a tool that
        is not a plugin's or that its `_meta.ui.visibility` hides from apps, or that the permission
        policy denies; `AppToolCallNeedsApprovalError`, a kind of it, for a call the policy would
        ask about. Experimental.

        A call, Hooks included, that has not ended within the Runtime's `AppToolCallPolicy` limit
        is cancelled and returns a `tool_timeout` failure, which its history entry carries too: it
        does not raise. A call that ended before the limit returns its own result.
        """

        if self._rewinding:
            raise AppToolCallRefusedError("The Session is rewinding")
        revision = self.state.active_capability_revision
        materialization = self._capability_installation.materialization(revision)
        if materialization is None:
            raise AppToolCallRefusedError("The Session has no active capabilities")
        input_schema = check_app_tool(materialization, group_name, tool_name)
        resolved = self._capability_installation.resolve_provided_tool(
            revision, group_name, tool_name
        )
        if resolved is None:
            raise AppToolCallRefusedError(f"The Session has no tool {group_name}.{tool_name}")
        self._check_app_tool_permission(group_name, tool_name, arguments)
        _route, handler = resolved
        action_id = f"app:{call_id}"
        # Stays the app's own arguments while no Hook has left others and the tool has not run, so
        # a call that ends before the tool records what the app sent, not what a Hook proposed.
        ran_with = arguments

        app_arguments_json = json.dumps(arguments, sort_keys=True)
        # Every Hook of the call that has ended, as it ends: what an entry written before the call
        # ended, past its limit or at its caller's cancel, keeps.
        hook_run_log = HookRunLog()

        def schema_rejection(candidate: dict[str, JsonValue]) -> tuple[str, str] | None:
            """Core's code and sentence for how ``candidate`` misses the tool's schema.

            ``None`` when it meets the schema. Core words the failure and names it, so the
            Session states it as a Turn does without writing either itself.
            """

            return provided_tool_hook_arguments_rejection(
                f"{group_name}.{tool_name}",
                json.dumps(input_schema),
                model_arguments_json=app_arguments_json,
                arguments_json=json.dumps(candidate),
            )

        def admit(
            effective_arguments: dict[str, JsonValue],
        ) -> core_protocol.ToolFailureResult | None:
            nonlocal ran_with
            # Core admits a model's call again on the arguments its Hooks leave: it checks them
            # against the tool's schema first, then the permission policy. The app's own arguments
            # went through the policy above, but through no schema check, so a rewrite is checked
            # against both and a set a Hook passed on unchanged against neither. What counts as
            # unchanged is the JSON text, which is what the policy matches: `1` and `True` are one
            # value to Python and two to the policy.
            if json.dumps(effective_arguments, sort_keys=True) != app_arguments_json:
                rejection = schema_rejection(effective_arguments)
                # A Hook answers for what it changed, and for nothing else. Core reaches this check
                # with arguments it has already read against the schema, so only a Hook can make
                # them miss it; the app's own arguments meet no such check, so they can miss it
                # first. The call then runs as the same call with no Hook runs, and the tool
                # answers for the arguments it was given, instead of a Hook answering for them.
                if rejection is not None and schema_rejection(arguments) is None:
                    # Fails the call, as Core fails a model's call whose Hook leaves arguments the
                    # tool does not take, and under the same code; the Session is not refusing the
                    # request. `ran_with` stays the app's arguments: the tool does not run.
                    code, message = rejection
                    return core_protocol.ToolFailureResult(
                        content=[core_protocol.TextContentBlock(text=message)],
                        error=core_protocol.ProtocolError(
                            code=code,
                            message=message,
                            retryable=False,
                        ),
                    )
                self._check_app_tool_permission(group_name, tool_name, effective_arguments)
            ran_with = effective_arguments
            return None

        async def invoke(effective_arguments: dict[str, JsonValue]) -> CapabilityInvocationResult:
            return await handler.invoke(
                ProvidedToolInvocation(
                    action_id=action_id,
                    turn_id="",
                    call_id=call_id,
                    tool=ProvidedToolKey(namespace=group_name, name=tool_name),
                    arguments=effective_arguments,
                )
            )

        limited = LimitedAppToolCall(
            self._app_tool_call_policy,
            tool=f"{group_name}.{tool_name}",
            call_id=call_id,
            session_id=self._session_id_for_logs(),
        )

        # The call is the Session's activity, which its idle sandbox release reads. Counted here,
        # after the refusals above, which take no await: a call the Session will not run must not
        # invalidate its sandbox checkpoint, which a View that polls a tool it no longer has would
        # otherwise make it take again at every poll. The next line must follow with no await: a
        # Host's idle sandbox release reads the count in flight after its own last wait, and a call
        # admitted between the two would lose the sandbox it is about to run in.
        self._sandbox_app_call_received()
        self._app_calls_in_flight[materialization.revision] += 1
        self._condition_waiter.notify_changed()
        result: core_protocol.ToolResult | None = None
        in_flight = True
        stops_held_servers = False

        def end_in_flight() -> None:
            """Stop counting the call as in flight, once: when its entry is in the Session's
            state, or when the call ends without one.

            The commit's follow-up work then runs without the call, so it retires the call's Hook
            callbacks and any capability revision only the call still held. The Session still
            does not read as safely idle until that work is done: it holds the Session's input,
            and the entry waits in the outbox until it is published.
            """
            nonlocal in_flight, stops_held_servers
            if not in_flight:
                return
            in_flight = False
            self._app_calls_in_flight[materialization.revision] -= 1
            self._app_calls_in_flight += Counter()  # Drops the revisions no call holds now.
            if self._stdio_sources_to_stop_after_app_calls:
                # The Session stays busy until the stop the `finally` below starts has ended: an
                # idle limit or sandbox release must not run under it.
                stops_held_servers = True
                self._app_calls_ending += 1
            self._condition_waiter.notify_changed()

        try:
            app_call = core_protocol.HookToolCall(
                action_id=action_id,
                call_id=call_id,
                call=core_protocol.ProvidedToolCall(
                    group_name=group_name, tool_name=tool_name, arguments=arguments
                ),
            )

            async def hooks_and_tool() -> AppToolCallRan:
                pre_hooks_ran = await run_app_pre_tool_call_hooks(
                    materialization,
                    app_call,
                    hooks=self._capability_installation,
                    session_inputs=self._transaction.committed_state.session_inputs,
                    time_unix_ms=self._determinism.time_unix_ms,
                    run_log=hook_run_log,
                )
                return await run_app_tool_call(
                    materialization,
                    pre_hooks_ran,
                    admit=admit,
                    invoke=limited.tracked(invoke),
                    hooks=self._capability_installation,
                    session_inputs=self._transaction.committed_state.session_inputs,
                    time_unix_ms=self._determinism.time_unix_ms,
                    run_log=hook_run_log,
                )

            try:
                ran = await limited.run(hooks_and_tool())
            finally:
                # With no await before it, so the Session never reads as idle while it runs.
                self._track_unfinished_app_call(limited)
            if isinstance(ran, AppToolCallRan):
                result, hook_runs = ran.result, ran.hook_runs
            else:
                # Past the limit: the entry keeps every Hook that has ended, also those of an
                # Action whose Hook still holds the cancel after the grace.
                result, hook_runs = ran, hook_run_log.runs
            # Written while the call still counts as in flight, so the Session is not safely idle
            # until the call's entry is in its history.
            await self._record_app_tool_call(
                group_name,
                tool_name,
                call_id=call_id,
                arguments=ran_with,
                result=result,
                hook_runs=hook_runs,
                on_written=end_in_flight,
            )
            return result
        except AppToolCallRefusedError as refusal:
            # The permission re-check in `admit` refused the arguments a `pre_tool_call` Hook
            # left. Those Hooks have run and the tool has not, so without the entry the call would
            # end with nothing in the history to say that it stopped here, or why.
            # The entry keeps the app's own arguments, which the Session did not refuse, so its
            # message says that a Hook changed them: a reader would otherwise see arguments that
            # replay successfully next to a refusal. Only a Hook's arguments reach this re-check.
            message = (
                f"{refusal}: a pre_tool_call hook changed the arguments the app sent, and the "
                "Session refused the ones it left."
            )
            # A Session that closes under this entry must not answer in the refusal's place. The
            # tool never ran, since the re-check refuses before `handler.invoke`, so "could not
            # record the app's tool call" would leave the caller to believe that it may have.
            with contextlib.suppress(AppToolCallNotRecordedError):
                await self._record_app_tool_call(
                    group_name,
                    tool_name,
                    call_id=call_id,
                    # The app's own arguments: the ones the Hooks left are what the Session
                    # refused. `ran_with` takes them only once the re-check has passed.
                    arguments=arguments,
                    hook_runs=hook_run_log.runs,
                    result=core_protocol.ToolFailureResult(
                        content=[core_protocol.TextContentBlock(text=message)],
                        error=core_protocol.ProtocolError(
                            code=(
                                "app_tool_call_needs_approval"
                                if refusal.code == TOOL_CALL_NEEDS_APPROVAL
                                else "app_tool_call_refused"
                            ),
                            message=message,
                            retryable=False,
                        ),
                    ),
                    on_written=end_in_flight,
                )
            raise
        except asyncio.CancelledError as cancelled:
            # The caller went away before the call's entry was written. The entry is still
            # written, as for a refused call: with the call's result when it had ended, else as a
            # failure that says whether the tool may have run, and its side effects happened.
            if result is None and (ended := limited.ended_result()) is not None:
                # The call ended on its own just before the caller's cancel reached its wait: its
                # result is known.
                result = ended.result
            if in_flight:
                # Told as a call past its limit is: from where the call was when it was cancelled.
                stop = limited.stop
                try:
                    await self._record_app_tool_call(
                        group_name,
                        tool_name,
                        call_id=call_id,
                        arguments=ran_with,
                        result=result
                        if result is not None
                        else stop.failure(
                            TOOL_CALL_CANCELLED_CODE,
                            f"The app's call of {group_name}.{tool_name} was cancelled"
                            f"{stop.message_tail}",
                        ),
                        hook_runs=hook_run_log.runs,
                        on_written=end_in_flight,
                    )
                except Exception as error:
                    # The cancellation still ends the call, as `asyncio.timeout` and
                    # `Task.cancelled()` expect; a Session that closed meanwhile keeps no entry.
                    if not isinstance(error, AppToolCallNotRecordedError):
                        cancelled.add_note(f"Recording the cancelled call also failed: {error!r}")
            raise
        finally:
            end_in_flight()
            if stops_held_servers:
                # Beside the call, which answers without waiting for it, and out of reach of the
                # caller's cancel.
                self._start_held_stdio_stop()

    async def _record_app_tool_call(
        self,
        group_name: str,
        tool_name: str,
        *,
        call_id: str,
        arguments: dict[str, JsonValue],
        result: core_protocol.ToolResult,
        hook_runs: Sequence[HookRun] = (),
        on_written: Callable[[], None] | None = None,
    ) -> None:
        """Write the `app_tool_call` history entry of one app's call, whatever ended it.

        Calls `on_written` once the entry is in the Session's state, before the commit's follow-up
        work. The record runs to its end even when the caller is cancelled, so the entry and its
        publication are not cut in half; the cancellation is raised once it is done, and a
        failure of the record meanwhile is noted on it.

        Raises `AppToolCallNotRecordedError` when the Session closed while the tool ran: the caller
        has earned a result that the history cannot keep. Each host answers that with its own
        refusal. Every other failure keeps its own type, because it says something else: a commit
        failure after the entry is written leaves the entry in the history, and a lost sandbox
        carries its own retry verdict.
        """

        async def record() -> None:
            async with self._input_lock:
                try:
                    self._ensure_open()
                except RuntimeError as closed:
                    raise AppToolCallNotRecordedError(str(closed)) from closed
                await self._transaction.record_app_tool_call(
                    tool=f"{group_name}.{tool_name}",
                    call_id=call_id,
                    arguments=arguments,
                    result=result,
                    hook_runs=hook_runs,
                    emitted_at=self._determinism.time_unix_ms(),
                )
                if on_written is not None:
                    on_written()
                await self._after_state_commit(start_new_actions=False)

        _, cancellation = await wait_for_owned_task(
            asyncio.ensure_future(record()),
            failure_note="Recording the app's tool call also failed",
        )
        if cancellation is not None:
            raise cancellation

    def _check_app_tool_permission(
        self, group_name: str, tool_name: str, arguments: dict[str, JsonValue]
    ) -> None:
        """Apply the Session's permission policy to an app's call, as Core applies it to the
        model's: a call it denies is refused, and so is one it would ask about, since no one
        answers an approval outside a Turn. That one is refused as needing approval, so the host
        can tell the user to ask for the action in the thread, where the model's own call of the
        tool can be approved. The policy is the only check that refuses a call as needing approval;
        a ``pre_tool_call`` Hook that its caller answers can still hold the call, until the
        ``AppToolCallPolicy`` limit ends it."""

        policy = self._transaction.committed_state.base_config.settings.tools.permissions
        if policy is None:
            return
        decision = provided_tool_permission_decision(
            policy.model_dump_json(),
            tool_id=f"{group_name}.{tool_name}",
            arguments_json=json.dumps(arguments),
        )
        if decision == "deny":
            raise AppToolCallRefusedError(
                f"The Session's permission policy denies {group_name}.{tool_name}"
            )
        if decision == "ask":
            raise AppToolCallNeedsApprovalError(
                f"The Session's permission policy asks before {group_name}.{tool_name}, "
                "and an app's call cannot be approved"
            )

    async def wait_until_rewindable(self, *, ignore_running_processes: bool = False) -> None:
        """Wait until a rewind can run, or until the Runtime closes."""
        await self._condition_waiter.wait_for_condition(
            lambda: (
                self._is_rewindable(ignore_running_processes=ignore_running_processes)
                or self._closing
            )
        )

    async def wait_until_awaiting_command(self) -> None:
        """Wait until nothing runs before the next command, or until the Runtime closes."""
        await self._condition_waiter.wait_for_condition(
            lambda: self.awaiting_command or self._closing
        )

    @property
    def owes_turn_results(self) -> bool:
        """Whether a Turn runs, or a finished Turn's result still awaits delivery to the parent."""
        state = self._transaction.committed_state
        return not self._closing and (
            self.inspection.active_turn_id is not None or bool(state.pending_result_turns)
        )

    async def wait_until_turn_results_settled(self) -> None:
        await self._condition_waiter.wait_for_condition(lambda: not self.owes_turn_results)

    @property
    def inspection(self) -> core_protocol.SessionInspection:
        return self._transaction.inspection

    def bind_command_observer(self, observer: SessionCommandObserver) -> None:
        """Rebind Host publication after restore; the callable never enters state."""
        self._command_observer = observer

    def bind_sandbox_coordinator(self, coordinator: "SandboxCoordinator") -> None:
        """Bind the Host's sandbox coordinator each time the Runtime opens, also after restore; it
        never enters state.

        The Runtime then counts each command on arrival, delivers the coordinator's notice with
        the next client Turn input, or inside the running Turn when an Action raised it, and runs
        its idle watcher while `serve()` runs.
        """
        self._sandbox_coordinator = coordinator

    def _sandbox_command_received(self, command: SessionCommand, *, answered: bool = False) -> None:
        # Before any lock or wait: a checkpoint must not save a sandbox the command is about to
        # change. A retry the Runtime already answered starts no Turn.
        if self._sandbox_coordinator is None:
            return
        self._sandbox_coordinator.command_received(
            starts_turn=isinstance(command, StartTurnCommand | SendMessageCommand) and not answered
        )

    def _sandbox_app_call_received(self) -> None:
        # As `_sandbox_command_received`, for a call that never passes command admission.
        if self._sandbox_coordinator is None:
            return
        self._sandbox_coordinator.app_call_received()

    def bind_turn_scope(
        self, turn_scope: Callable[[str], AbstractAsyncContextManager[None]]
    ) -> None:
        """Bind Host context while each Turn is driven and around each command admission.

        Keyed by the Turn a command targets. It only adds context: admission order and
        Turn outcomes are the same without it. Rebind after restore; it never enters state.
        """
        self._turn_scope = turn_scope

    @asynccontextmanager
    async def _scoped(self, turn_id: str | None) -> AsyncIterator[None]:
        with self._log_ids(turn_id):
            async with (
                nullcontext()
                if self._turn_scope is None or turn_id is None
                else self._turn_scope(turn_id)
            ):
                yield

    def _log_ids(self, turn_id: str | None) -> AbstractContextManager[None]:
        """Bind this Session's id and `turn_id`; without a Turn, an outer Turn's id is hidden."""
        return session_log_ids(self._transaction.committed_state.session_id, turn_id)

    def has_genai_trace(self, turn_id: str) -> bool:
        """Whether a Turn, admitted or still pending admission, carries a GenAI trace parent."""
        if turn_id in self._transaction.committed_state.genai_agent_operations:
            return True
        return turn_id in self._pending_command_index().traced_turns

    def get_command_result(self, command_id: str) -> SessionCommandResult | None:
        """Read admission retained by the replay window or an unfinished live caller."""
        result = self._transaction.committed_state.command_receipts.get(f"buffered:{command_id}")
        if result is None:
            result = next(
                (
                    receiver.result()
                    for receiver in self._command_receivers.get(command_id, ())
                    if receiver.done() and not receiver.cancelled()
                ),
                None,
            )
        return result.model_copy(deep=True) if result is not None else None

    async def forget_running_start_refusal(self, command_id: str) -> bool:
        """Forget that a delivered Start was refused because a Turn was running.

        That refusal depends on timing, not on the Start, so once the Turn ends the same id
        starts a Turn, as a strict local submit does. Only a Host that has told its caller
        about the refusal should call this; a one-way delivery keeps the refusal, so a
        redelivery after the Turn ends stays refused. Returns whether a refusal was forgotten.
        """
        key = f"buffered:{command_id}"
        async with self._input_lock:
            result = self._transaction.committed_state.command_receipts.get(key)
            if not (
                isinstance(result, SessionCommandRejected)
                and is_turn_running_rejection(result.rejection)
                and result.rejection.command_type == "user_message"
            ):
                return False
            await self._transaction.forget_command_result(key)
            return True

    async def forget_rejection(self, command_id: str) -> bool:
        """Forget that a delivered command was rejected, so the same id is evaluated again.

        For a command whose rejection can turn into acceptance once the Session changes, such as
        instructions that fit once other keys are deleted. Only a Host that has told its caller
        about the rejection should call this. Returns whether a rejection was forgotten.
        """
        key = f"buffered:{command_id}"
        async with self._input_lock:
            if not isinstance(
                self._transaction.committed_state.command_receipts.get(key), SessionCommandRejected
            ):
                return False
            await self._transaction.forget_command_result(key)
            return True

    async def answer_joined_stop(
        self, command_id: str, *, turn_id: str | None
    ) -> SessionCommandResult | None:
        """Answer a stop that joins one the Host already took, and keep that answer.

        The joined stop is not delivered: the stop already taken ends the Session. It is
        decided now: accepted, unless it names a Turn other than `turn_to_interrupt`. A retry
        of the id reads the kept answer, as for a delivered command. Returns None when the id
        already has an answer, which it keeps, or is pending.
        """
        target = self.turn_to_interrupt
        result: SessionCommandResult = (
            SessionCommandAccepted(turn_id=turn_id or target)
            if turn_id is None or turn_id == target
            else _turn_not_active_rejection(turn_id, target)
        )
        async with self._input_lock:
            if self.has_command(command_id):
                return None
            await self._transaction.record_command_results([(f"buffered:{command_id}", result)])
        return result.model_copy(deep=True)

    @property
    def holds_idle_starts_after_stop(self) -> bool:
        """Whether a controller's stop holds the Turns this agent would start on its own, and
        those of the agents below it (experimental `SubagentPolicy.hold_after_stop`)."""
        return self._agents is not None and self._agents.policy.hold_after_stop

    async def hold_idle_starts_for_stale_stop(self, turn_id: str, *, stop_id: str) -> None:
        """Hold the Turns this agent would start on its own, for a client's stop `stop_id` of
        `turn_id` that the Host answers as stale without delivering it.

        Only under the experimental `SubagentPolicy.hold_after_stop`. The stop holds them when
        the agent is idle, or when `turn_id` is Core's last finished Turn and a Turn the Runtime
        started on its own runs since; that Turn runs on (ADR 0042). The check and the hold run
        under the input lock. A closed Runtime holds nothing.
        """
        async with self._input_lock:
            if self._closing or self._closed:
                return
            await self._hold_idle_starts_for_stale_stop_locked(turn_id, stop_id=stop_id)
        self._condition_waiter.notify_changed()

    async def _hold_idle_starts_for_stale_stop_locked(self, turn_id: str, *, stop_id: str) -> None:
        if self.holds_idle_starts_after_stop and stale_stop_holds_idle_starts(
            self.inspection, self._transaction.committed_state.idle_starts, turn_id
        ):
            await self._transaction.hold_idle_starts(stop_id)
        self._schedule_child_holds()

    def has_command(self, command_id: str) -> bool:
        """Whether this Session holds the command id: pending, or answered and still retained."""
        return (
            command_id in self._pending_command_index().sizes
            or self.get_command_result(command_id) is not None
        )

    def _pending_command_index(self) -> PendingCommandIndex:
        """Index the committed pending commands, again only after a commit changes them."""
        revision = self._transaction.pending_commands_revision
        index = self._pending_index
        if index is not None and self._pending_index_revision != revision:
            changes = self._transaction.pending_command_changes_since(self._pending_index_revision)
            if changes is None:
                index = None
            else:
                for added, removed in changes:
                    index.add(added, _traced_started_turn_id)
                    index.remove(removed, _traced_started_turn_id)
        if index is None:
            index = index_pending_commands(
                self._transaction.committed_state.pending_session_commands,
                # The log no longer proves which command each id names: ids can come back.
                measured={},
                traced_turn_id=_traced_started_turn_id,
            )
        self._pending_index = index
        self._pending_index_revision = revision
        return index

    def build_interrupt_command(
        self,
        command_id: str,
        *,
        expected_turn_id: str | None = None,
        reason: str | None = None,
        cause: CancelledCause | None = None,
    ) -> InterruptTurnCommand:
        """Pin an unscoped interrupt to the live Turn, including during export.

        The committed active-Turn projection remains readable after Core closes.
        Without an expected Turn, the target is `turn_to_interrupt`. An idle
        interrupt must not acquire a target when future work arrives.
        """
        turn_id = (
            expected_turn_id or self.turn_to_interrupt or f"{CHILD_HOLD_TURN_PREFIX}{command_id}"
        )
        return InterruptTurnCommand(
            turn_id=turn_id, reason=reason, cause=cause, idempotency_key=command_id
        )

    async def buffer_command(
        self, command_id: str, command: SessionCommand, *, stops_session: bool = False
    ) -> None:
        """Retain translated input without claiming Core admission.

        Buffering remains available while execution is closed for export. The
        owner snapshots after handler/resource cleanup, without another await.

        With ``stops_session``, ``command`` is the interrupt of a Session the Host
        stops, which the intake takes past its limits: the stop ends the Session and
        every command still pending in it. The Host bounds the size of each such
        interrupt and how many it buffers.
        """
        # A caller's ids, such as a parent Session's Action, are not this Session's.
        with self._log_ids(None):
            await self._buffer_command(command_id, command, stops_session=stops_session)

    async def _buffer_command(
        self, command_id: str, command: SessionCommand, *, stops_session: bool
    ) -> None:
        if not command_id:
            raise ValueError("buffered commands require an identity")
        if stops_session and not isinstance(command, InterruptTurnCommand):
            raise ValueError("only an interrupt stops a Session")
        self._sandbox_command_received(
            command, answered=self.get_command_result(command_id) is not None
        )
        # Join work already owned at arrival: waiting for the intake lock could
        # outlive both admission and its bounded replay receipt.
        if self.has_command(command_id):
            return
        started_at_unix_ms = self._determinism.time_unix_ms()
        try:
            await self._input_lock.acquire()
        except asyncio.CancelledError:
            # This call buffered nothing, so admission never counts it. A redelivery that
            # another call buffered or is saving meanwhile joins that work, which counts once.
            if not self.has_command(command_id) and command_id not in self._command_arrivals:
                self._emit_command_cancelled(command, started_at_unix_ms=started_at_unix_ms)
            raise
        try:
            if self.has_command(command_id):
                return
            entry = PendingSessionCommand(command_id=command_id, command=command)
            if self._refuses_at_stop(entry) and not (
                self._closing or self._closed or self._disposing
            ):
                # Refused whatever the intake holds, so a full or oversized intake does not
                # answer first, and the refusal takes no intake capacity. The arrival marks the
                # refusal in flight, so a redelivery cancelled meanwhile joins it.
                self._command_arrivals[command_id] = started_at_unix_ms
                try:
                    await self._answer_pending_command_locked(entry)
                finally:
                    self._command_arrivals.pop(command_id, None)
                return
            if not stops_session:
                try:
                    self._check_intake_capacity(entry)
                except SessionCommandQueueFullError as error:
                    self._emit_intake_refusal(command, error, started_at_unix_ms)
                    raise
            # Kept until admission, even if every caller waiting for the answer leaves.
            self._command_arrivals[command_id] = started_at_unix_ms
            try:
                await self._transaction.buffer_session_command(entry)
            except asyncio.CancelledError:
                # A save that does not finish buffers nothing, so admission never counts it.
                self._command_arrivals.pop(command_id, None)
                self._emit_command_cancelled(command, started_at_unix_ms=started_at_unix_ms)
                raise
            except Exception:
                self._command_arrivals.pop(command_id, None)
                api = _command_api(command)
                if api is not None:
                    self._emit_command_finished(
                        api,
                        ("failure", "runtime_error"),
                        started_at_unix_ms=started_at_unix_ms,
                        turn_id=_command_turn_id(command),
                    )
                raise
        finally:
            self._input_lock.release()
        self._condition_waiter.notify_changed()

    def _check_intake_capacity(self, entry: PendingSessionCommand) -> None:
        entry_bytes = pending_command_bytes(entry)
        if entry_bytes > self._intake_limits.pending_bytes:
            raise SessionCommandTooLargeError(
                "Session command is larger than the pending command byte limit"
            )
        index = self._pending_command_index()
        if (
            len(index.sizes) >= self._intake_limits.pending_commands
            or index.total_bytes + entry_bytes > self._intake_limits.pending_bytes
        ):
            raise SessionCommandQueueFullError("Session pending command capacity is full")

    def _emit_intake_refusal(
        self,
        command: SessionCommand,
        error: SessionCommandQueueFullError,
        started_at_unix_ms: int,
    ) -> None:
        """Count a call the intake refused; admission never sees it.

        A command too large to ever fit is the caller's error, whatever rejection its
        Host answers with; a full intake is an overload.
        """
        api = _command_api(command)
        if api is None:
            return
        rejection = (
            _too_large_rejection()
            if isinstance(error, SessionCommandTooLargeError)
            else core_protocol.QueueFullRejection()
        )
        self._emit_command_finished(
            api,
            COMMAND_REJECTION_CLASSIFICATION[rejection.code],
            started_at_unix_ms=started_at_unix_ms,
            turn_id=_command_turn_id(command),
            code=rejection_code(rejection),
        )

    async def receive_command(
        self,
        command_id: str,
        command: SessionCommand,
    ) -> SessionCommandResult:
        """Buffer the command, admit it, and return Core's answer to it."""
        retained = self.get_command_result(command_id)
        if retained is not None:
            self._sandbox_command_received(command, answered=True)
            return _build_replayed_command_result(retained)
        receiver: asyncio.Future[SessionCommandResult] = asyncio.get_running_loop().create_future()
        receivers = self._command_receivers.setdefault(command_id, set())
        receivers.add(receiver)
        try:
            try:
                await self.buffer_command(command_id, command)
            except SessionCommandQueueFullError as error:
                return SessionCommandRejected(
                    turn_id=None
                    if isinstance(
                        command,
                        NotificationCommand
                        | AgentMessageCommand
                        | SendMessageCommand
                        | InstructionsCommand,
                    )
                    else command.turn_id,
                    rejection=_build_intake_rejection(command, error),
                )
            await self._admit_pending_commands()
            # Commands wait only while a compaction runs; Core admits them in every Turn phase.
            await self._condition_waiter.wait_for_condition(
                lambda: receiver.done() or self._closing or self._compaction.stuck
            )
            if not receiver.done():
                self._compaction.raise_if_stuck()
                raise RuntimeError("Session execution unloaded before command admission")
            return receiver.result()
        finally:
            receivers.discard(receiver)
            if not receivers:
                del self._command_receivers[command_id]
            self._condition_waiter.notify_changed()

    async def deliver_command(
        self,
        command_id: str,
        command: SessionCommand,
        *,
        stops_session: bool = False,
    ) -> None:
        """Buffer and admit the command without returning Core's answer.

        ``stops_session`` is as for `buffer_command`.
        """
        await self.buffer_command(command_id, command, stops_session=stops_session)
        await self._admit_pending_commands()

    async def close_message_intake(self, *, wait_for_admission: bool = True) -> None:
        """Refuse every message not committed yet, for a Host that has taken a stop.

        Takes effect at the call: no message is committed from then on, pending or later, and
        each one is refused: Turn starts, steers, messages with content, a parent's agent
        messages that could start a Turn, and instructions changes. A child's input that would
        wake this agent, and a process end that would start a Turn, are kept as pending instead.
        Other commands still pass, such as the interrupt that ends a running Turn, and so do
        context-only messages, which then start and extend no Turn: they only join the model's
        context. A message committed before keeps its answer. Refusals are observed as admission
        observes them.

        With ``wait_for_admission``, it then waits for an admission in progress, so a Turn it
        commits is visible on return, and refuses the pending messages at once. Without it, it
        returns without suspending, so a stop the Host delivers next waits for the intake ahead
        of input that arrives after it; admission refuses the pending messages.
        """
        self._message_intake_closed = True
        if not wait_for_admission:
            return
        async with self._input_lock:
            if self._closing or self._closed or self._disposing:
                return
            await self._refuse_pending_commands_locked(
                [
                    entry
                    for entry in self._transaction.committed_state.pending_session_commands
                    if self._refuses_at_stop(entry)
                ]
            )

    def close_message_intake_at_turn_end(self) -> None:
        """Close the intake, as `close_message_intake` does, in the commit that ends a Turn.

        For a Host whose Session runs a single Turn: no input starts a second Turn, neither
        between Core's end of that Turn and the Host's stop nor after it. A Turn that ended
        before the call closes the intake at once. Context sent alone by `message/send` only
        steers that Turn while it runs, and is refused otherwise, before the Turn as after it.
        """
        self._intake_closes_at_turn_end = True

    @property
    def _intake_closed(self) -> bool:
        return self._message_intake_closed or (
            self._intake_closes_at_turn_end
            and self._transaction.committed_state.latest_terminal_turn_id is not None
        )

    def _refuses_at_stop(self, entry: PendingSessionCommand) -> bool:
        """Whether a closed intake refuses this pending command; one already answered is kept."""
        return (
            self._intake_closed
            and f"buffered:{entry.command_id}"
            not in self._transaction.committed_state.command_receipts
            and _is_refused_at_stop(entry.command, self._agents)
        )

    async def _admit_pending_commands(self, *, retry_failed_sources: bool = True) -> None:
        # Core starts no Turn during a manual compaction or rewind: buffered input waits for
        # its end.
        if self._transaction.committed_state.pending_session_commands and (
            self._compacting or self._rewinding
        ):
            return
        # Each command binds its own Turn's ids; a caller's ids, such as a parent Session's
        # Action, are not this Session's.
        with self._log_ids(None):
            await self._admit_each_pending_command(retry_failed_sources=retry_failed_sources)

    def _may_start_turn(self, command: SessionCommand) -> bool:
        return _may_start_turn(command, self._agents, wakes_idle=self._wake_idle_on_commands)

    async def _admit_each_pending_command(self, *, retry_failed_sources: bool) -> None:
        starting = next(
            (
                entry.command
                for entry in self._transaction.committed_state.pending_session_commands
                if self._may_start_turn(entry.command)
            ),
            None,
        )
        if retry_failed_sources and starting is not None:
            await self._retry_failed_capability_sources(starting, start_new_actions=False)
        async with self._input_lock:
            if self._transaction.committed_state.pending_session_commands and (
                self._compacting or self._rewinding
            ):
                return
            # Consecutive refusals are answered together, so a stop that refuses a full
            # intake commits twice rather than twice per command. A command whose answer is
            # already committed is answered again from it.
            refused: list[PendingSessionCommand] = []
            for entry in list(self._transaction.committed_state.pending_session_commands):
                if (
                    self._refuses_at_stop(entry)
                    or f"buffered:{entry.command_id}"
                    in self._transaction.committed_state.command_receipts
                ):
                    refused.append(entry)
                    continue
                await self._refuse_pending_commands_locked(refused)
                refused = []
                await self._answer_pending_command_locked(entry)
            await self._refuse_pending_commands_locked(refused)

    async def _answer_pending_command_locked(self, entry: PendingSessionCommand) -> None:
        async with self._scoped(self._command_target_turn_id(entry.command)):
            key = f"buffered:{entry.command_id}"
            result = self._transaction.committed_state.command_receipts.get(key)
            if result is None:
                result = await self._submit_locked(
                    entry.command,
                    start_new_actions=False,
                    receipt_retention=CommandReceiptRetention.INTAKE_ACKNOWLEDGED,
                    reject_running_start=True,
                    receipt_key=key,
                    started_at_unix_ms=self._command_arrivals.get(entry.command_id),
                )
                if key not in self._transaction.committed_state.command_receipts:
                    await self._transaction.record_command_results([(key, result)])
            if self._command_observer is not None:
                await self._command_observer(entry, result)
        # Live callers own their answers independently of the bounded
        # replay window, which can advance before those callers resume.
        for receiver in self._command_receivers.get(entry.command_id, ()):
            if not receiver.done():
                receiver.set_result(result.model_copy(deep=True))
        await self._transaction.acknowledge_buffered_commands([entry.command_id])
        self._command_arrivals.pop(entry.command_id, None)
        self._condition_waiter.notify_changed()

    async def _refuse_pending_commands_locked(self, entries: list[PendingSessionCommand]) -> None:
        """Answer commands a closed intake refuses, or whose answer is already stored, together.

        Only for such commands: none of their answers depends on another's. New receipts
        commit together before any is answered, and the answered commands leave the intake
        together, so an answer that fails leaves its command and the later ones pending, to be
        answered again from their receipts.
        """
        if not entries:
            return
        targets = [(entry, self._command_target_turn_id(entry.command)) for entry in entries]
        answers: list[tuple[PendingSessionCommand, str | None, SessionCommandResult]] = []
        unrecorded: list[tuple[str, SessionCommandResult]] = []
        # One scope per run of commands for the same Turn: entering one can scan the intake.
        for turn_id, targeted in groupby(targets, key=itemgetter(1)):
            async with self._scoped(turn_id):
                for entry, _ in targeted:
                    key = f"buffered:{entry.command_id}"
                    result = self._transaction.committed_state.command_receipts.get(key)
                    if result is None:
                        result = await self._submit_locked(
                            entry.command,
                            start_new_actions=False,
                            receipt_retention=CommandReceiptRetention.INTAKE_ACKNOWLEDGED,
                            reject_running_start=True,
                            receipt_key=key,
                            started_at_unix_ms=self._command_arrivals.get(entry.command_id),
                        )
                        if key not in self._transaction.committed_state.command_receipts:
                            unrecorded.append((key, result))
                    answers.append((entry, turn_id, result))
        if unrecorded:
            await self._transaction.record_command_results(unrecorded)
        answered: list[str] = []
        try:
            for turn_id, scoped_answers in groupby(answers, key=itemgetter(1)):
                async with self._scoped(turn_id):
                    for entry, _, result in scoped_answers:
                        if self._command_observer is not None:
                            await self._command_observer(entry, result)
                        # Live callers own their answers independently of the bounded
                        # replay window, which can advance before those callers resume.
                        for receiver in self._command_receivers.get(entry.command_id, ()):
                            if not receiver.done():
                                receiver.set_result(result.model_copy(deep=True))
                        answered.append(entry.command_id)
        finally:
            if answered:
                await self._transaction.acknowledge_buffered_commands(answered)
                for command_id in answered:
                    self._command_arrivals.pop(command_id, None)
                self._condition_waiter.notify_changed()

    def _command_target_turn_id(self, command: SessionCommand) -> str | None:
        if isinstance(command, SteerTurnCommand | InterruptTurnCommand):
            return command.turn_id
        return self.inspection.active_turn_id or _started_turn_id(command)

    async def _finish_driving_turn(self, turn_id: str) -> None:
        async with self._input_lock:
            await self._transaction.finish_driving_turn(turn_id)
        self._condition_waiter.notify_changed()

    async def serve(
        self,
        *,
        on_turn_finished: Callable[[str, TurnRunResult], None] | None = None,
        stop_requested: Callable[[], bool] = lambda: False,
        continuation_policy: TurnContinuationPolicy | None = None,
        error_ends_session: Callable[[Exception], bool] = lambda _error: False,
    ) -> Literal["stopped", "continuation"]:
        """Wait for admitted work and drive ordinary Turns until the Host needs control.

        The Host owns this task's lifetime. Stopping this driver or closing the
        Runtime releases execution; neither operation closes the logical Session.
        Completion callbacks translate outcomes, never drive or readmit a Turn.
        A command admission that fails as a Turn ends never replaces that
        Turn's outcome: the callback still receives it, and the failure is
        attached as a note to the error the callback raises, or raised after it.

        An error that escapes a Turn's driver fails only that Turn, with
        `internal_error`: the callback receives that failure, and serving goes on
        with the next Turn. The error is raised instead on a cancellation, and when
        failing a Turn cannot settle it: a commit that failed, a command Core
        refused, a Runtime that closes, a Turn with no pending Action to fail it on
        or behind another Turn's staged result, a failure while failing the Turn,
        or an error the Host's `error_ends_session` names, such as its own control
        flow. A commit that fails while failing the Turn is raised in place of the
        error. `error_ends_session` runs on the serving task.
        """
        policy = continuation_policy or NeverRequestTurnContinuation()
        coordinator = self._sandbox_coordinator
        watcher = asyncio.create_task(coordinator.watch_idle()) if coordinator is not None else None
        try:
            return await self._serve(
                policy,
                on_turn_finished=on_turn_finished,
                stop_requested=stop_requested,
                error_ends_session=error_ends_session,
            )
        finally:
            # A Worker that stops without evicting its runs leaves this coroutine to the garbage
            # collector; the stop's log timer would then become a timer of another Workflow run.
            if coordinator is not None and watcher is not None and not _coroutine_is_closing():
                await coordinator.stop_watching(watcher)

    async def _serve(
        self,
        policy: TurnContinuationPolicy,
        *,
        on_turn_finished: Callable[[str, TurnRunResult], None] | None,
        stop_requested: Callable[[], bool],
        error_ends_session: Callable[[Exception], bool],
    ) -> Literal["stopped", "continuation"]:
        while not self._closing and not stop_requested():
            await self._admit_pending_commands()
            if self._compacting:
                # A compaction restored mid-way has no driver yet; join the one that runs.
                await asyncio.shield(self._compaction.ensure_driver())
                continue
            if self._rewinding:
                await self._condition_waiter.wait_for_condition(
                    lambda: not self._rewinding or self._closing or stop_requested()
                )
                continue
            pending = self._transaction.committed_state.turns_to_drive
            if pending:
                turn_id = pending[0]
                async with self._scoped(turn_id):
                    try:
                        driven = await self._drive_turn_to_outcome(turn_id, policy)
                    except asyncio.CancelledError as cancellation:
                        self._emit_unended_turn(turn_id, cancellation)
                        raise
                    except Exception as error:
                        failed: TurnFailed | None = None
                        if not (_turn_failure_cannot_settle(error) or error_ends_session(error)):
                            failed = await self._fail_turn_on_driver_error(turn_id, error)
                        if failed is None:
                            self._emit_unended_turn(turn_id, error)
                            raise
                        driven = _DrivenTurn(result=failed)
                if isinstance(driven.result, TurnContinuationRequested):
                    return "continuation"
                if on_turn_finished is not None:
                    try:
                        on_turn_finished(turn_id, driven.result)
                    except BaseException as outcome_error:
                        if driven.admission_error is not None:
                            outcome_error.add_note(
                                "Command admission at the end of the Turn also failed: "
                                f"{driven.admission_error!r}"
                            )
                        raise
                if driven.admission_error is not None:
                    raise driven.admission_error
                continue
            if policy.continuation_requested():
                # The next run carries what the probe heard: its backoff, or the recovered catalog.
                await self._settle_failed_source_probe(stop_requested)
                # A stop or a close that ended the wait is served here, not carried.
                if self._closing or stop_requested() or not policy.continuation_requested():
                    continue
                return "continuation"
            await self._condition_waiter.wait_for_condition(
                lambda: (
                    bool(self._transaction.committed_state.turns_to_drive)
                    or bool(self._transaction.committed_state.pending_session_commands)
                    or self._closing
                    or stop_requested()
                    or policy.continuation_requested()
                    or self._compacting
                ),
            )
        return "stopped"

    async def _fail_turn_on_driver_error(self, turn_id: str, error: Exception) -> TurnFailed | None:
        """Fail the Turn whose driver raised `error`, or return None if it cannot be failed.

        A failure that itself leaves the Session unsettled, such as a failed commit, is raised
        with a note naming `error`; any other failure is noted on `error`, which the caller then
        raises.
        """
        try:
            failed = await self._fail_turn_on_pending_action(turn_id)
        except Exception as failure:
            if _turn_failure_cannot_settle(failure):
                # The Session ends on this failure, as on any failed commit or refusal.
                self._emit_unended_turn(turn_id, failure)
                failure.add_note(f"Raised while failing Turn {turn_id!r} on {type(error).__name__}")
                raise
            error.add_note(
                f"Failing Turn {turn_id!r} on this error also failed with {type(failure).__name__}"
            )
            return None
        if failed is None:
            return None
        with suppress(Exception):
            logger.error(
                "turn_failed_on_driver_error",
                session_id=self._transaction.committed_state.session_id,
                turn_id=turn_id,
                error_type=type(error).__name__,
                error_stack=error_stack(error),
            )
        return failed

    async def _fail_turn_on_pending_action(self, turn_id: str) -> TurnFailed | None:
        """Fail `turn_id` with `internal_error`, or return None when this Runtime cannot.

        Core fails a Turn through one of its pending Actions. A staged result of the Turn becomes
        the Turn's failure, as a result that Core refuses does. Otherwise the failure names one
        pending Action of the Turn without consuming it, and Core abandons every pending Action of
        the Turn as on an interrupt: a live child operation or process start gets its cleanup.
        """

        failure = core_protocol.ProtocolError(
            code=INTERNAL_ERROR_CODE,
            message="Internal error",
            retryable=False,
            details=None,
        )
        async with self._advance_lock, self._input_lock:
            if self._closing:
                return None
            if await self._transaction.fail_staged_result_turn(turn_id, failure):
                await self._apply_staged_action_result(start_new_actions=False)
            elif self._transaction.committed_state.pending_command is not None:
                # Another Turn's staged result must apply first, so this Turn cannot be failed now.
                return None
            else:
                pending = next(
                    (
                        p
                        for p in self._transaction.committed_state.pending_actions
                        if p.action.turn_id == turn_id
                    ),
                    None,
                )
                if pending is None:
                    return None
                fail_turn = core_protocol.FailTurnEvent(
                    expected_turn_id=turn_id, action_id=pending.action.action_id, error=failure
                )
                # As on an interrupt: a model reply streamed so far ends as shown.
                [transition] = await self._transaction.apply_many(
                    [(fail_turn, self._determinism.next())],
                    live_completions=self._live_completions,
                )
                self._compaction.settle(transition)
                try:
                    self._emit_commit_events([transition])
                finally:
                    await self._after_state_commit(start_new_actions=False)
        await self._scheduler.wait_for_retired_tasks()
        result = self._terminal_turn_result(turn_id)
        # Both paths above fail this Turn, and a refusal or a failed commit raises first.
        assert isinstance(result, TurnFailed), result
        await self._finish_driving_turn(turn_id)
        return result

    async def run_turn(
        self,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        command_source: ActiveTurnCommandSource | None = None,
        genai_trace_parent: GenAITraceParent | None = None,
    ) -> list[core_protocol.ContentBlock]:
        result = await self.run_or_resume_turn(
            content,
            turn_id=turn_id,
            idempotency_key=idempotency_key,
            message_entry_id=message_entry_id,
            context_messages=context_messages,
            continuation_policy=NeverRequestTurnContinuation(),
            command_source=command_source,
            genai_trace_parent=genai_trace_parent,
        )
        return _require_completed_turn(result)

    async def run_or_resume_turn(
        self,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        continuation_policy: TurnContinuationPolicy,
        idempotency_key: str | None = None,
        message_entry_id: str | None = None,
        context_messages: list[ContextMessage] | None = None,
        command_source: ActiveTurnCommandSource | None = None,
        genai_trace_parent: GenAITraceParent | None = None,
    ) -> TurnRunResult:
        """Drive one Turn until it terminates or policy requests a safe handoff."""

        replayed_candidates: list[ActiveTurnCommandCandidate] = []
        if command_source is not None:
            replayed_candidates = await self._replayed_active_turn_commands(command_source)
        terminal = self._terminal_turn_result(turn_id)
        if terminal is not None:
            if command_source is not None:
                await self._settle_and_acknowledge(command_source, replayed_candidates)
            await self._finish_driving_turn(turn_id)
            return terminal
        if not self._turn_is_committed(turn_id):
            result = await self._submit(
                StartTurnCommand(
                    turn_id=turn_id,
                    content=_turn_content_blocks(content),
                    message_entry_id=message_entry_id,
                    idempotency_key=idempotency_key,
                    context_messages=context_messages or [],
                    genai_trace_parent=genai_trace_parent,
                ),
                start_new_actions=False,
            )
            if isinstance(result, SessionCommandRejected):
                raise HarnessCommandRejectedError(result.rejection)

        return await self._drive_turn(
            turn_id,
            continuation_policy,
            command_source=command_source,
            replayed_candidates=replayed_candidates,
        )

    async def _drive_turn(
        self,
        turn_id: str,
        continuation_policy: TurnContinuationPolicy,
        *,
        command_source: ActiveTurnCommandSource | None = None,
        replayed_candidates: list[ActiveTurnCommandCandidate] | None = None,
    ) -> TurnRunResult:
        async with self._scoped(turn_id):
            try:
                driven = await self._drive_turn_to_outcome(
                    turn_id,
                    continuation_policy,
                    command_source=command_source,
                    replayed_candidates=replayed_candidates,
                )
            except (Exception, asyncio.CancelledError) as error:
                self._emit_unended_turn(turn_id, error)
                raise
        if driven.admission_error is not None:
            # The terminal outcome stays committed; driving this Turn again returns it.
            driven.admission_error.add_note(
                f"Turn {turn_id!r} had already ended: {type(driven.result).__name__}"
            )
            raise driven.admission_error
        return driven.result

    async def _drive_turn_to_outcome(
        self,
        turn_id: str,
        continuation_policy: TurnContinuationPolicy,
        *,
        command_source: ActiveTurnCommandSource | None = None,
        replayed_candidates: list[ActiveTurnCommandCandidate] | None = None,
    ) -> _DrivenTurn:
        advance_task: asyncio.Task[bool] | None = None
        command_task: asyncio.Task[ActiveTurnCommandCandidate] | None = None
        continuation_task: asyncio.Task[bool] | None = None
        # Accepted while advance_task runs; acknowledged once it settles.
        awaiting_acknowledgement: list[ActiveTurnCommandCandidate] = []
        interrupt_accepted = False
        try:
            await self._probe_beside_a_resumed_turn(turn_id)
            if command_source is not None and replayed_candidates:
                await self._settle_and_acknowledge(
                    command_source,
                    replayed_candidates,
                    reconcile_first=True,
                )
            while True:
                admission_error: Exception | None = None
                try:
                    # The Turn this driver ends must not wait for a retry made for the next one.
                    await self._admit_pending_commands(retry_failed_sources=False)
                except Exception as error:
                    # Only a settled Turn can have an outcome this failure would replace.
                    if advance_task is not None:
                        raise
                    admission_error = error
                if advance_task is None:
                    await self._scheduler.wait_for_retired_tasks()
                    if not self._scheduler.has_live_work:
                        # A steer may have committed since the last advance.
                        await self.acknowledge_deferred_steers()
                    terminal = self._terminal_turn_result(turn_id)
                    if terminal is not None:
                        await self._finish_driving_turn(turn_id)
                        return _DrivenTurn(result=terminal, admission_error=admission_error)
                    if admission_error is not None:
                        raise admission_error
                    if (
                        not self._scheduler.has_live_work
                        and continuation_policy.continuation_requested()
                    ):
                        return _DrivenTurn(result=TurnContinuationRequested())
                    self._reconcile_scheduler(start_new_actions=True)
                    advance_task = asyncio.create_task(
                        self._advance(start_new_actions=False),
                        name=f"harness-advance:{turn_id}",
                    )

                # An accepted Interrupt ends the Turn; later commands wait for the next one.
                if command_source is not None and not interrupt_accepted:
                    command_task = asyncio.create_task(
                        command_source.wait_for_command(
                            awaiting_source_ids={
                                candidate.source_id for candidate in awaiting_acknowledgement
                            },
                        ),
                        name=f"harness-active-turn-command:{turn_id}",
                    )
                if self._can_suspend_model_wait():
                    continuation_task = asyncio.create_task(
                        self._condition_waiter.wait_for_condition(
                            lambda: (
                                self._can_suspend_model_wait()
                                and continuation_policy.continuation_requested()
                            )
                        ),
                        name=f"harness-wait-continuation:{turn_id}",
                    )
                done, _ = await asyncio.wait(
                    {
                        task
                        for task in (advance_task, command_task, continuation_task)
                        if task is not None
                    },
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if command_task is not None and command_task in done:
                    # A command that arrived while the in-flight advance was
                    # settling is submitted before the loop drains that advance,
                    # so a racing completion cannot discard the candidate.
                    candidate = await command_task
                    command_task = None
                    await _cancel_task(continuation_task)
                    continuation_task = None
                    assert command_source is not None
                    result = await self._submit_active_turn_candidate(
                        command_source,
                        candidate,
                    )
                    if isinstance(result, SessionCommandAccepted):
                        # Keep reading commands so an Interrupt is not delayed
                        # by the steered completion.
                        awaiting_acknowledgement.append(candidate)
                        self._settling_source_ids.add(candidate.source_id)
                        interrupt_accepted |= isinstance(candidate.command, InterruptTurnCommand)
                    continue
                if advance_task not in done:
                    assert continuation_task is not None
                    await continuation_task
                    self._reconcile_scheduler(start_new_actions=False, suspend_model_wait=True)

                await _cancel_task(continuation_task)
                continuation_task = None
                await _cancel_task(command_task)
                command_task = None
                advanced = await advance_task
                advance_task = None
                await self.acknowledge_deferred_steers()
                if command_source is not None and awaiting_acknowledgement:
                    await self._settle_and_acknowledge(command_source, awaiting_acknowledgement)
                    awaiting_acknowledgement = []
                    interrupt_accepted = False
                    # Settling may have committed the accepted commands; re-evaluate from the top.
                    continue
                if advanced:
                    continue
                await self._scheduler.wait_for_retired_tasks()
                terminal = self._terminal_turn_result(turn_id)
                if terminal is not None:
                    await self._finish_driving_turn(turn_id)
                    return _DrivenTurn(result=terminal)
                if self._transaction.committed_state.pending_actions:
                    continue
                raise RuntimeError(f"Harness turn {turn_id!r} cannot make progress")
        finally:
            # Coroutine finalization cannot await cancellation in a discarded loop.
            if not _coroutine_is_closing():
                await _cancel_task(continuation_task)
                await _cancel_task(command_task)
                await _cancel_task(advance_task)
            # Left unacknowledged, their protected receipts are replayed by the next resolver.
            self._settling_source_ids.difference_update(
                candidate.source_id for candidate in awaiting_acknowledgement
            )

    def _can_suspend_model_wait(self) -> bool:
        wait_ids = {
            pending.action.action_id
            for pending in self._transaction.committed_state.pending_actions
            if is_model_wait(pending)
        }
        return bool(wait_ids) and self._scheduler.non_quiescent_action_ids <= wait_ids

    async def _replayed_active_turn_commands(
        self,
        command_source: ActiveTurnCommandSource,
    ) -> list[ActiveTurnCommandCandidate]:
        return [
            candidate
            for candidate in await command_source.command_snapshot()
            if isinstance(
                self._transaction.committed_state.command_receipts.get(candidate.idempotency_key),
                SessionCommandAccepted,
            )
        ]

    async def _submit_active_turn_candidate(
        self,
        command_source: ActiveTurnCommandSource,
        candidate: ActiveTurnCommandCandidate,
    ) -> SessionCommandResult:
        self._ensure_open()
        # A steer or an interrupt starts no Turn, so whether it was answered does not matter.
        self._sandbox_command_received(candidate.command)
        started_at_unix_ms = self._determinism.time_unix_ms()
        # Once locked, `_submit_locked` records the call, which is answered before the source
        # is told.
        return await self._commit_after_rewind(
            lambda: self._submit_active_turn_candidate_locked(
                command_source,
                candidate,
                started_at_unix_ms=started_at_unix_ms,
            ),
            cancelled_unlocked=lambda: self._emit_command_cancelled(
                candidate.command, started_at_unix_ms=started_at_unix_ms
            ),
        )

    async def _submit_active_turn_candidate_locked(
        self,
        command_source: ActiveTurnCommandSource,
        candidate: ActiveTurnCommandCandidate,
        *,
        started_at_unix_ms: int | None = None,
    ) -> SessionCommandResult:
        with self._log_ids(self._command_target_turn_id(candidate.command)):
            result = await self._submit_locked(
                candidate.command,
                start_new_actions=False,
                receipt_retention=CommandReceiptRetention.SOURCE_ACKNOWLEDGED,
                reject_running_start=True,
                started_at_unix_ms=started_at_unix_ms,
                record_cancellation=True,
            )
        if isinstance(result, SessionCommandRejected):
            await command_source.reject(candidate, result)
        return result

    async def _settle_and_acknowledge(
        self,
        command_source: ActiveTurnCommandSource,
        candidates: Sequence[ActiveTurnCommandCandidate],
        *,
        reconcile_first: bool = False,
    ) -> None:
        """Publish every pending result, then acknowledge each command source.

        The source acknowledgement publishes the public user entry, so it must
        happen only after the steered completion's results are committed and
        published (Session README, "Steering turn ordering").
        """
        claimed = {candidate.source_id for candidate in candidates}
        self._settling_source_ids.update(claimed)
        try:
            if reconcile_first:
                self._reconcile_scheduler(start_new_actions=True)
                await self._advance(start_new_actions=False)
            while self._transaction.committed_state.pending_command is not None:
                await self._advance(start_new_actions=False)
            await self._scheduler.wait_for_retired_tasks()
            for candidate in candidates:
                # The source acknowledgement is a host callback (it publishes the
                # public user entry), so it runs outside the input lock.
                await command_source.acknowledge(candidate)
                async with self._input_lock:
                    await self._transaction.acknowledge_source_command(candidate.idempotency_key)
        finally:
            self._settling_source_ids.difference_update(claimed)

    async def acknowledge_deferred_steers(self) -> None:
        """Publish pending results, then acknowledge each steer `submit_from_source` deferred.

        Turn drivers call this. A Host that continues the Session in a new run must call it
        before `close`: a steer can commit after its Turn driver returned for continuation.
        """

        async with self._deferred_acknowledgement_lock:
            if not self._deferred_source_acknowledgements:
                return
            while self._transaction.committed_state.pending_command is not None:
                await self._advance(start_new_actions=False)
            await self._scheduler.wait_for_retired_tasks()
            while self._deferred_source_acknowledgements:
                receipt_key, acknowledge = self._deferred_source_acknowledgements.pop(0)
                await acknowledge()
                async with self._input_lock:
                    await self._transaction.acknowledge_source_command(receipt_key)

    async def resolve_pending_active_turn_commands(
        self,
        command_source: ActiveTurnCommandSource,
    ) -> None:
        """Resolve queued compare-and-set commands when no Turn driver owns them."""

        self._ensure_open()
        accepted: list[ActiveTurnCommandCandidate] = []

        async def resolve() -> bool:
            if self.inspection.active_turn_id is not None:
                return False
            await command_source.resolve_unmapped_events()
            for candidate in await command_source.command_snapshot():
                # Whoever claimed this candidate first acknowledges it.
                if candidate.source_id in self._settling_source_ids:
                    continue
                # A steer or an interrupt starts no Turn, so whether it was answered does not
                # matter.
                self._sandbox_command_received(candidate.command)
                result = await self._submit_active_turn_candidate_locked(
                    command_source,
                    candidate,
                )
                if isinstance(result, SessionCommandAccepted):
                    # Claimed under the lock so a concurrent resolver skips it.
                    self._settling_source_ids.add(candidate.source_id)
                    accepted.append(candidate)
            return True

        if not await self._commit_after_rewind(resolve):
            return
        if accepted:
            await self._settle_and_acknowledge(command_source, accepted)
        await self.acknowledge_deferred_steers()

    async def submit(
        self,
        command: SessionCommand,
        *,
        reject_running_start: bool = False,
        start_new_actions: bool = True,
    ) -> SessionCommandResult:
        """Commit one command and return without waiting for its Turn to finish.

        With `start_new_actions=False`, the command is committed but no model or tool
        call starts. A later `serve()`, `advance()`, or default `submit()` starts them.
        """

        return await self._submit(
            command,
            start_new_actions=start_new_actions,
            reject_running_start=reject_running_start,
        )

    async def submit_active_turn_command(
        self, command: SteerTurnCommand | InterruptTurnCommand
    ) -> SessionCommandResult:
        """Commit a client steer or interrupt only while its Turn is the active one.

        Otherwise the command is rejected with ``turn_not_active``, except a steer of context
        only, which is never stale: the Runtime holds its context for the next Turn. The check
        runs under the input lock after staged results, so a Turn that ends just before the
        command is never steered or interrupted. `submit` keeps Core's rule, which accepts a
        late interrupt of the last finished Turn as a no-op, as Runtime replay needs.
        """

        return await self._submit(command, start_new_actions=True, require_active_turn=True)

    async def submit_from_source(
        self,
        command: SessionCommand,
        *,
        acknowledge: Callable[[SessionCommandAccepted], Awaitable[None]],
    ) -> SessionCommandResult:
        """Commit a non-consuming source command before acknowledging its delivery.

        A first admission remains protected until ``acknowledge`` succeeds.
        A source can therefore redeliver the same idempotency key after a Host
        failure without applying the command twice. Replaying an already-completed
        receipt uses the recent window and does not reopen source delivery. A
        message that steers the active Turn returns before ``acknowledge``: the
        Turn driver runs it once the steered completion settles, as for
        active-turn commands. A replayed steer is not acknowledged again, so its
        source keeps its own receipt.
        """

        return await self._submit_from_source(command, acknowledge=acknowledge)

    async def _submit_from_source(
        self,
        command: SessionCommand,
        *,
        acknowledge: Callable[[SessionCommandAccepted], Awaitable[None]],
    ) -> SessionCommandResult:
        self._ensure_open()
        self._sandbox_command_received(
            command,
            answered=self._has_receipt(command, CommandReceiptRetention.SOURCE_ACKNOWLEDGED),
        )
        started_at_unix_ms = self._determinism.time_unix_ms()

        def cancelled() -> None:
            self._emit_command_cancelled(command, started_at_unix_ms=started_at_unix_ms)

        async def commit() -> SessionCommandResult:
            # As in `_submit`: a caller's ids are not this Session's.
            with self._log_ids(self._command_target_turn_id(command)):
                return await self._submit_from_source_locked(
                    command, acknowledge=acknowledge, started_at_unix_ms=started_at_unix_ms
                )

        try:
            await self._retry_failed_capability_sources(command, start_new_actions=True)
        except asyncio.CancelledError:
            cancelled()
            raise
        # Once locked, `_submit_locked` records the call, which is answered before the source is
        # acknowledged.
        return await self._commit_after_rewind(commit, cancelled_unlocked=cancelled)

    async def _submit_from_source_locked(
        self,
        command: SessionCommand,
        *,
        acknowledge: Callable[[SessionCommandAccepted], Awaitable[None]],
        started_at_unix_ms: int | None = None,
    ) -> SessionCommandResult:
        receipt_key = _get_command_receipt_key(
            command,
            retention=CommandReceiptRetention.SOURCE_ACKNOWLEDGED,
        )
        if receipt_key is None:
            raise ValueError("source commands require an idempotency key")
        # While a Turn runs, its driver starts the next actions only after it acknowledges
        # a steer, so the user entry is published before the steered output. If a staged
        # result ends that Turn first, the message starts a Turn whose own driver starts it.
        result = await self._submit_locked(
            command,
            start_new_actions=self.inspection.active_turn_id is None,
            receipt_retention=CommandReceiptRetention.SOURCE_ACKNOWLEDGED,
            reject_running_start=True,
            started_at_unix_ms=started_at_unix_ms,
            record_cancellation=True,
        )
        if not isinstance(result, SessionCommandAccepted):
            return result
        if result.steered:
            if not result.replayed:
                self._deferred_source_acknowledgements.append(
                    (receipt_key, lambda: acknowledge(result))
                )
            return result
        await acknowledge(result)
        await self._transaction.acknowledge_source_command(receipt_key)
        return result

    async def _submit(
        self,
        command: SessionCommand,
        *,
        start_new_actions: bool,
        reject_running_start: bool = False,
        require_active_turn: bool = False,
        started_at_unix_ms: int | None = None,
        record_result: bool = True,
    ) -> SessionCommandResult:
        self._ensure_open()
        self._sandbox_command_received(
            command, answered=self._has_receipt(command, CommandReceiptRetention.RECENT)
        )
        if started_at_unix_ms is None:
            started_at_unix_ms = self._determinism.time_unix_ms()

        async def commit() -> SessionCommandResult:
            # As for a buffered command: a caller's ids, such as a parent Session's Action, are
            # not this Session's.
            with self._log_ids(self._command_target_turn_id(command)):
                return await self._submit_locked(
                    command,
                    start_new_actions=start_new_actions,
                    receipt_retention=CommandReceiptRetention.RECENT,
                    reject_running_start=reject_running_start,
                    require_active_turn=require_active_turn,
                    started_at_unix_ms=started_at_unix_ms,
                    record_result=record_result,
                )

        try:
            await self._retry_failed_capability_sources(
                command, start_new_actions=start_new_actions
            )
            return await self._commit_after_rewind(commit)
        except asyncio.CancelledError:
            # `_submit_locked` records its answer with no await after it, so a cancelled
            # call has recorded nothing yet.
            if record_result:
                self._emit_command_cancelled(command, started_at_unix_ms=started_at_unix_ms)
            raise

    async def _commit_after_rewind[ResultT](
        self,
        commit: Callable[[], Awaitable[ResultT]],
        *,
        cancelled_unlocked: Callable[[], None] | None = None,
    ) -> ResultT:
        """Run `commit` under the input lock once no rewind stops background processes.

        Such a rewind takes no command until it ends, as a manual compaction starts no Turn: the
        command waits for the rewind's end, outside the lock the rewind needs to end. A rewind
        can start while the call waits for the lock, so the call checks again once it holds it,
        before `commit` runs: a rewind starts only while the lock is free, so none starts during
        `commit`, and `commit` runs whole, never partly before a rewind and partly after it.
        `cancelled_unlocked` runs when the call is cancelled outside `commit`: while it waits for
        the rewind or the lock.
        """
        while True:
            locked = False
            try:
                if self._rewinding:
                    await self._condition_waiter.wait_for_condition(
                        lambda: not self._rewinding or self._closing
                    )
                    self._ensure_open()
                async with self._input_lock:
                    if self._rewinding:
                        continue
                    locked = True
                    return await commit()
            except asyncio.CancelledError:
                if not locked and cancelled_unlocked is not None:
                    cancelled_unlocked()
                raise

    def _has_receipt(self, command: SessionCommand, retention: CommandReceiptRetention) -> bool:
        key = _get_command_receipt_key(command, retention=retention)
        return key is not None and key in self._transaction.committed_state.command_receipts

    async def _submit_locked(
        self,
        command: SessionCommand,
        *,
        start_new_actions: bool,
        receipt_retention: CommandReceiptRetention,
        reject_running_start: bool,
        receipt_key: str | None = None,
        require_active_turn: bool = False,
        started_at_unix_ms: int | None = None,
        record_result: bool = True,
        record_cancellation: bool = False,
    ) -> SessionCommandResult:
        """Commit one command and count its call.

        A caller that waited for capability sources or the input lock passes when the call
        arrived, so its latency includes the wait. A caller that may submit the command again
        passes `record_result=False` and counts the answer it keeps; a raised error is counted
        here. A caller that still awaits after the answer passes `record_cancellation=True`,
        so a call cancelled during the commit counts as cancelled here. Otherwise a buffered
        command cancelled after its receipt is committed counts that receipt here: its next
        admission only replays it.
        """
        self._ensure_open()
        api = _command_api(command)
        if api is None:
            return await self._commit_command_locked(
                command,
                start_new_actions=start_new_actions,
                receipt_retention=receipt_retention,
                reject_running_start=reject_running_start,
                receipt_key=receipt_key,
                require_active_turn=require_active_turn,
            )
        if started_at_unix_ms is None:
            started_at_unix_ms = self._determinism.time_unix_ms()
        try:
            result = await self._commit_command_locked(
                command,
                start_new_actions=start_new_actions,
                receipt_retention=receipt_retention,
                reject_running_start=reject_running_start,
                receipt_key=receipt_key,
                require_active_turn=require_active_turn,
            )
        except asyncio.CancelledError:
            committed = (
                self._transaction.committed_state.command_receipts.get(receipt_key)
                if receipt_key is not None
                else None
            )
            if record_cancellation:
                self._emit_command_cancelled(command, started_at_unix_ms=started_at_unix_ms)
            elif committed is not None:
                self._emit_command_result(api, committed, started_at_unix_ms=started_at_unix_ms)
            raise
        except _RewindRunningError:
            # Not an answer: the caller commits the command again once the rewind ends.
            raise
        except Exception:
            self._emit_command_finished(
                api,
                ("failure", "runtime_error"),
                started_at_unix_ms=started_at_unix_ms,
                turn_id=_command_turn_id(command),
            )
            raise
        if record_result:
            self._emit_command_result(api, result, started_at_unix_ms=started_at_unix_ms)
        return result

    def _emit_command_result(
        self,
        api: HarnessCommandApi,
        result: SessionCommandResult,
        *,
        started_at_unix_ms: int,
    ) -> None:
        # A replayed receipt answers a redelivery of a call already counted.
        if _is_replayed(result):
            return
        self._emit_command_finished(
            api,
            classify_command_result(result),
            started_at_unix_ms=started_at_unix_ms,
            turn_id=result.turn_id,
            code=(
                rejection_code(result.rejection)
                if isinstance(result, SessionCommandRejected)
                else None
            ),
        )

    def _emit_command_cancelled(self, command: SessionCommand, *, started_at_unix_ms: int) -> None:
        api = _command_api(command)
        if api is None:
            return
        self._emit_command_finished(
            api,
            ("cancelled", "none"),
            started_at_unix_ms=started_at_unix_ms,
            turn_id=_command_turn_id(command),
        )

    def _emit_command_finished(
        self,
        api: HarnessCommandApi,
        classification: HarnessApiClassification,
        *,
        started_at_unix_ms: int,
        turn_id: str | None,
        code: str | None = None,
    ) -> None:
        if is_refused(classification):
            log_command_refused(
                session_id=self._transaction.committed_state.session_id,
                api=api,
                code=code,
                turn_id=turn_id,
            )
        if self._sink is None:
            return
        outcome, cause = classification
        self._sink.emit(
            SessionCommandFinished(
                api=api,
                outcome=outcome,
                cause=cause,
                duration_seconds=_elapsed_seconds(
                    started_at_unix_ms, self._determinism.time_unix_ms()
                ),
                turn_id=turn_id,
                code=code,
            )
        )

    async def _commit_command_locked(
        self,
        command: SessionCommand,
        *,
        start_new_actions: bool,
        receipt_retention: CommandReceiptRetention,
        reject_running_start: bool = False,
        receipt_key: str | None = None,
        require_active_turn: bool = False,
        record_receipt: bool = True,
        apply_staged: bool = True,
    ) -> SessionCommandResult:
        """Commit one command to Core; the caller holds the input lock.

        Raises `_RewindRunningError`, having recorded nothing, while a rewind stops background
        processes. That is not an answer, and callers must handle it: `_commit_after_rewind`
        waits for the rewind's end before it commits.
        """
        if record_receipt:
            receipt_key = receipt_key or _get_command_receipt_key(
                command,
                retention=receipt_retention,
            )
        if receipt_key is not None:
            recorded_result = self._transaction.committed_state.command_receipts.get(receipt_key)
            if recorded_result is not None:
                return _build_replayed_command_result(recorded_result)
        if self._intake_closed and _is_refused_at_stop(command, self._agents):
            return _session_stopping_rejection(command)
        if self._rewinding:
            # Not recorded: the caller commits it again once the rewind ends.
            raise _RewindRunningError

        if apply_staged:
            await self._apply_staged_action_result(start_new_actions=start_new_actions)
        await self._apply_pending_catalogs_if_idle_locked()
        if (
            isinstance(command, SteerTurnCommand)
            and command.context_only
            and command.turn_id != self.inspection.active_turn_id
        ):
            # Context for a Turn that does not run waits for the next Turn; it is not stale.
            return await self._hold_context_locked(
                command,
                receipt_key=receipt_key,
                receipt_retention=receipt_retention,
                start_new_actions=start_new_actions,
            )
        holds_stop = (
            self.holds_idle_starts_after_stop
            and isinstance(command, InterruptTurnCommand)
            and command.cause is None
        )
        if (
            require_active_turn
            and isinstance(command, SteerTurnCommand | InterruptTurnCommand)
            and command.turn_id != self.inspection.active_turn_id
        ):
            if holds_stop and isinstance(command, InterruptTurnCommand):
                # Under `hold_after_stop`, a stop that ends no Turn still holds the Turns the
                # Runtime would start on its own until the controller's next one (ADR 0042).
                await self._hold_idle_starts_for_stale_stop_locked(
                    command.turn_id, stop_id=self._stop_id(command)
                )
            return _turn_not_active_rejection(command.turn_id, self.inspection.active_turn_id)
        if isinstance(command, AgentMessageCommand) or (
            isinstance(command, InterruptTurnCommand) and command.parent_session_id is not None
        ):
            result, transitions = await self._admission.admit_command(
                command,
                receipt_key=receipt_key,
                receipt_retention=receipt_retention,
                intake_closed=self._intake_closed,
            )
            if not isinstance(result, SessionCommandRejected):
                try:
                    self._emit_commit_events(transitions)
                finally:
                    await self._after_state_commit(start_new_actions=start_new_actions)
            # A parent's stop that ends no Turn is refused, but may still hold the children.
            self._schedule_child_holds()
            return result
        steered = False
        context_entry: ContextOnlyEntry | None = None
        message_entry_id = (
            command.message_entry_id
            if isinstance(command, SendMessageCommand | StartTurnCommand | SteerTurnCommand)
            else None
        )
        if isinstance(command, SendMessageCommand):
            # Resolve after staged results so a Turn that Core already ended is
            # not steered; the input lock keeps the choice and commit atomic.
            if command.context_only:
                if self._intake_closes_at_turn_end and self.inspection.active_turn_id is None:
                    # A single-turn Session takes context alone by `message/send` only to steer
                    # its running Turn: decided here, with the Turn's end, so it starts no
                    # second Turn, and refused otherwise, as no Turn would read it.
                    return _session_stopping_rejection(command)
                context_entry = resolve_context_only_entry(
                    self.inspection, intake_closed=self._intake_closed
                )
                steered = context_entry == "steer"
            else:
                resolved = resolve_send_message_command(command, self.inspection)
                steered = isinstance(resolved, SteerTurnCommand)
                command = resolved
        elif isinstance(command, SteerTurnCommand) and command.context_only:
            # Context for the running Turn joins its model context and never extends it, so a
            # Hook that sends it, even after the Turn's answer, cannot loop the Turn.
            context_entry = "context"
        starts_turn = isinstance(command, StartTurnCommand) or context_entry == "start"
        # A client's Turn or steer lifts a stop's hold; a context-only `turn/steer`, such as the
        # context a Hook sends, does not.
        controller_turn_input = (
            starts_turn
            or steered
            or (isinstance(command, SteerTurnCommand) and not command.context_only)
        )
        idle_start: IdleStartKind | None = "controller" if controller_turn_input else None
        if (
            reject_running_start
            and isinstance(command, StartTurnCommand)
            and self.inspection.active_turn_id is not None
        ):
            return SessionCommandRejected(
                turn_id=command.turn_id,
                rejection=core_protocol.InvalidStateRejection(
                    command_type="user_message",
                    state="running",
                ),
                active_turn_id=self.inspection.active_turn_id,
            )
        if starts_turn and self._compacting:
            # Not recorded: the same start succeeds once the compaction ends.
            return SessionCommandRejected(
                turn_id=_started_turn_id(command),
                rejection=core_protocol.InvalidStateRejection(
                    command_type="user_message",
                    state="compacting",
                ),
            )
        public_user_message = _build_public_user_message(command, context_entry)
        if (
            public_user_message is not None
            and self._sandbox_coordinator is not None
            and (sandbox_context := self._sandbox_coordinator.context_messages())
        ):
            # The sandbox notice is Host context: it rides with inputs that record public history,
            # after capability context.
            command = _with_host_context(command, sandbox_context)
            public_user_message = _build_public_user_message(command, context_entry)
        turn_id = _entered_turn_id(command, context_entry, self.inspection.active_turn_id)
        accepted_result = SessionCommandAccepted(
            turn_id=turn_id,
            steered=steered,
            message_entry_id=message_entry_id,
        )
        pending_context = (
            list(capability_context_to_deliver(self._transaction.committed_state).values())
            if public_user_message is not None
            else []
        )
        # Capability context is the Runtime's own, so it goes first, with the host's context.
        effective_command = _with_host_context(command, pending_context)
        core_commands = _session_command_to_core_events(
            effective_command, context_entry=context_entry, turn_id=turn_id
        )
        if starts_turn:
            # Input held between Turns reaches Core with the batch that starts the next one.
            core_commands = [
                *pending_input_events(self._transaction.committed_state.pending_inputs),
                *core_commands,
            ]
        core_inputs = [(core_command, self._determinism.next()) for core_command in core_commands]
        stop_id = (
            self._stop_id(command)
            if holds_stop and isinstance(command, InterruptTurnCommand)
            else None
        )
        try:
            transitions = await self._transaction.apply_many(
                core_inputs,
                command_receipt=(
                    CommandReceiptCommit(
                        key=receipt_key,
                        result=accepted_result,
                        retention=receipt_retention,
                    )
                    if receipt_key is not None
                    else None
                ),
                consume_capability_context_messages=bool(pending_context),
                public_user_message=public_user_message,
                admitted_turn_id=turn_id if starts_turn else None,
                admitted_turn_genai_parent=(
                    command.genai_trace_parent
                    if starts_turn and isinstance(command, StartTurnCommand | SendMessageCommand)
                    else None
                ),
                interruption_cause=(
                    command.cause if isinstance(command, InterruptTurnCommand) else None
                ),
                live_completions=(
                    self._live_completions if isinstance(command, InterruptTurnCommand) else None
                ),
                consume_pending_inputs=starts_turn,
                idle_start=idle_start,
                hold_after_stop=stop_id,
            )
        except HarnessCommandRejectedError as error:
            if stop_id is not None and isinstance(command, InterruptTurnCommand):
                # Core refuses a stop of a Turn that does not run, such as `idle:<id>`; the hold
                # is its own commit, so that refusal does not undo it (ADR 0042).
                await self._hold_idle_starts_for_stale_stop_locked(command.turn_id, stop_id=stop_id)
            return SessionCommandRejected(
                turn_id=turn_id,
                rejection=error.rejection,
            )
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=turn_id,
                rejection=core_protocol.QueueFullRejection(),
            )
        if self._sandbox_coordinator is not None:
            self._sandbox_coordinator.context_accepted(command)
        try:
            self._emit_commit_events(transitions)
        finally:
            await self._after_state_commit(start_new_actions=start_new_actions)
        if isinstance(command, NotificationCommand) and not any(
            isinstance(observation, core_protocol.NotificationReceivedObservation)
            for transition in transitions
            for observation in transition.observations
        ):
            return accepted_result.model_copy(update={"replayed": True})
        return accepted_result

    async def _hold_context_locked(
        self,
        command: SteerTurnCommand,
        *,
        receipt_key: str | None,
        receipt_retention: CommandReceiptRetention,
        start_new_actions: bool,
    ) -> SessionCommandResult:
        """Keep a context-only steer of a Turn that does not run for the next Turn's start."""

        result = SessionCommandAccepted(turn_id=None)
        try:
            await self._transaction.hold_pending_inputs(
                [
                    PendingContextInput(content=context.content)
                    for context in command.model_context_messages
                ],
                emitted_at=self._determinism.time_unix_ms(),
                command_receipt=(
                    CommandReceiptCommit(
                        key=receipt_key, result=result, retention=receipt_retention
                    )
                    if receipt_key is not None
                    else None
                ),
            )
        except HarnessCommandRejectedError as error:
            # Core refuses a notification held before, such as one over limits lowered since.
            return SessionCommandRejected(turn_id=None, rejection=error.rejection)
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=None, rejection=core_protocol.QueueFullRejection()
            )
        await self._after_state_commit(start_new_actions=start_new_actions)
        return result

    async def start_turn(
        self,
        content: str | list[core_protocol.ContentBlock],
        *,
        turn_id: str,
        idempotency_key: str | None = None,
        context_messages: list[ContextMessage] | None = None,
    ) -> None:
        result = await self.submit(
            StartTurnCommand(
                turn_id=turn_id,
                content=_turn_content_blocks(content),
                idempotency_key=idempotency_key,
                context_messages=context_messages or [],
            )
        )
        if isinstance(result, SessionCommandRejected):
            raise HarnessCommandRejectedError(result.rejection)

    def _stop_id(self, command: InterruptTurnCommand) -> str:
        """The identity of a stop, from which the stops it sends a held agent's children derive.

        A stop with no command identity gets one of its own, which every replay derives the
        same: named after its Turn alone, a second stop of that Turn would send the children
        the ids they already took, and hold none of them again.
        """
        if command.idempotency_key is not None:
            return command.idempotency_key
        determinism = self._determinism.next()
        return f"{command.turn_id}:{determinism.time_unix_ms}:{determinism.random_seed}"

    @property
    def _compacting(self) -> bool:
        # Wait predicates read this; a closing Runtime's Core may already be released.
        return not self._closing and self.inspection.status == "compacting"

    async def wait_until_compaction_ended(self) -> None:
        """Wait until no manual compaction runs, or until the Runtime closes.

        Raises the driver's error when the compaction can no longer end: nothing drives it
        again in this Runtime.
        """
        await self._condition_waiter.wait_for_condition(
            lambda: not self._compacting or self._compaction.stuck
        )
        self._compaction.raise_if_stuck()

    async def submit_after_compaction(
        self,
        command: StartTurnCommand | SendMessageCommand | InstructionsCommand,
        *,
        reject_running_start: bool = False,
    ) -> SessionCommandResult:
        """Submit a command that may start a Turn, first waiting out a manual compaction.

        A start refused because a compaction runs is not recorded, so the same command,
        with the same identity, is submitted again once the compaction ends. The call is
        counted once, by the answer it returns or as cancelled, timed from its first
        submission.
        """
        api = _command_api(command)
        assert api is not None
        started_at_unix_ms = self._determinism.time_unix_ms()
        try:
            while True:
                result = await self._submit(
                    command,
                    start_new_actions=True,
                    reject_running_start=reject_running_start,
                    started_at_unix_ms=started_at_unix_ms,
                    record_result=False,
                )
                if is_compacting_rejection(result):
                    try:
                        await self.wait_until_compaction_ended()
                    except Exception:
                        # The compaction can no longer end, so neither can this call.
                        self._emit_command_finished(
                            api,
                            ("failure", "runtime_error"),
                            started_at_unix_ms=started_at_unix_ms,
                            turn_id=result.turn_id,
                        )
                        raise
                    self._ensure_open()
                    continue
                self._emit_command_result(api, result, started_at_unix_ms=started_at_unix_ms)
                return result
        except asyncio.CancelledError:
            self._emit_command_finished(
                api,
                ("cancelled", "none"),
                started_at_unix_ms=started_at_unix_ms,
                turn_id=_command_turn_id(command),
            )
            raise

    async def compact_context(self, extra_instructions: str = "") -> ContextCompactionResult:
        """Compact the model context between Turns and return once the compaction ends.

        Core summarizes the history with its fixed compaction prompt, followed by
        `extra_instructions` when given. A failed compaction leaves the model context as it
        was. Core refuses the command while a Turn or another compaction runs; the refusal
        is returned and nothing is applied. Until the compaction ends, a Turn start is
        refused with an `invalid_state` rejection in state `compacting`, recorded nowhere
        (`submit_after_compaction` waits it out), and buffered input waits.

        The Runtime owns the work: a cancelled caller stops waiting once the start is
        committed, and the compaction runs on to its end.
        """

        self._ensure_open()
        result = await self._compaction.compact(extra_instructions)
        self._ensure_open()
        return result

    async def _stop_running_background_processes(
        self, *, request_key_prefix: str
    ) -> list[BackgroundProcess]:
        """Stop every running background process oldest-start first, outside `_input_lock`."""
        self._ensure_open()
        running_ids = [
            process.process_id
            for process in public_background_processes(self._transaction.committed_state)
            if process.status == "running"
        ]
        stopped: list[BackgroundProcess] = []
        for process_id in running_ids:
            record = self._transaction.committed_state.process_records.get(process_id)
            if record is None or record.is_terminal:
                continue
            stopped.append(
                await self.background_processes.stop(
                    process_id, request_key=f"{request_key_prefix}:{process_id}"
                )
            )
        return stopped

    async def stop_background_processes(
        self,
        *,
        request_key_prefix: str | None = None,
    ) -> list[BackgroundProcess] | None:
        """Stop running background processes outside `_input_lock` and hold their notices.

        Returns None, and changes nothing, while the Session has other work in progress (such
        as a running Turn, compaction, open callback, queued commands, or an active rewind).
        Otherwise holds the rewind guard while stopping every running process oldest-start first,
        then holds finished process notices for the next Turn without starting a Turn or emitting
        public notice entries: processes stopped by this call receive a typed `:stopped`
        notification explaining why they were stopped, and other newly finished processes receive
        their `:terminal` notification. Raises `ProcessControlError` if stopping a process fails;
        any process already stopped remains stopped and its notice is released to normal
        supervision.
        """

        self._ensure_open()
        if not self._is_rewindable(ignore_running_processes=True):
            return None
        stopped: list[BackgroundProcess] = []
        reconciled = False
        self._rewinding = True
        try:
            has_running = any(
                record.status == "running"
                for record in self._transaction.committed_state.process_records.values()
            )
            if has_running:
                prefix = (
                    request_key_prefix
                    if request_key_prefix is not None
                    else f"stop-processes:{uuid4()}"
                )
                stopped = await self._stop_running_background_processes(request_key_prefix=prefix)
            stopped_process_ids = frozenset(
                process.process_id for process in stopped if process.status == "stopped"
            )
            async with self._input_lock:
                self._ensure_open()
                await self._after_state_commit(start_new_actions=False)
                self._ensure_open()
                await self._transaction.reconcile_background_processes(
                    stopped_process_ids=stopped_process_ids,
                )
                reconciled = True
                self._rewinding = False
                self._condition_waiter.notify_changed()
                await self._after_state_commit(start_new_actions=True)
                await self._save_published_outbox()
        finally:
            if self._rewinding:
                self._rewinding = False
                self._condition_waiter.notify_changed()
                if not reconciled:
                    self._schedule_background_process_tasks()
        return stopped

    async def rewind(
        self,
        plan: RewindPlan,
        *,
        running_processes: Literal["refuse", "stop"] = "refuse",
        stop_request_key: str | None = None,
    ) -> bool:
        """Rewind the idle Session in place to just before the plan's anchor message.

        Returns False, and changes nothing, while the Session has work in progress: a running
        Turn or compaction, an open callback, queued commands, model input that waits for the
        next Turn, a working sub-agent, or (under ``running_processes="refuse"``) a running
        background process. Under ``running_processes="stop"``, validates the cut first, stops
        running background processes while deferring their end notices, then commits the rewind
        and kept-start notifications together. Raises `RewindRefusedError` when the model context
        does not hold the anchor where the plan says, and `ProcessControlError` if stopping a
        process fails before commit. Returns True once the rewind and its events are committed.
        """

        self._ensure_open()
        stop_processes = running_processes == "stop"
        # Checked before the lock, which `rewindable` counts as work: taking a free lock does
        # not yield, so nothing starts in between.
        if not (
            self._is_rewindable(ignore_running_processes=True)
            if stop_processes
            else self.rewindable
        ):
            return False
        has_running = stop_processes and any(
            record.status == "running"
            for record in self._transaction.committed_state.process_records.values()
        )
        stopped_process_ids: frozenset[str] = frozenset()
        cut = None
        pre_stop_checkpoint: str | None = None
        committed = False
        cancelled = False
        if has_running:
            self._rewinding = True
        try:
            if has_running:
                async with self._input_lock:
                    pre_stop_checkpoint = self._transaction.committed_state.core_checkpoint
                    seed = self._transaction.export_conversation(
                        ForkedContext(mode="forked", turns="all")
                    )
                # Validate the anchor against Core's conversation before stopping any process.
                cut = await asyncio.to_thread(locate_cut, seed, plan)
                request_key_prefix = (
                    f"rewind:{stop_request_key}"
                    if stop_request_key is not None
                    else f"rewind:{uuid4()}"
                )
                stopped = await self._stop_running_background_processes(
                    request_key_prefix=request_key_prefix
                )
                stopped_process_ids = frozenset(
                    process.process_id for process in stopped if process.status == "stopped"
                )

            async with self._input_lock:
                if has_running:
                    self._ensure_open()
                    await self._after_state_commit(start_new_actions=False)
                    self._ensure_open()
                    if not self._is_rewindable(inside_rewind=True):
                        return False
                emitted_at = self._determinism.time_unix_ms()
                valid_cut = (
                    cut
                    if cut is not None
                    and self._transaction.committed_state.core_checkpoint == pre_stop_checkpoint
                    else None
                )
                if stopped_process_ids or valid_cut is not None:
                    cancelled = await self._transaction.rewind_context(
                        plan,
                        emitted_at=emitted_at,
                        stopped_process_ids=stopped_process_ids,
                        cut=valid_cut,
                    )
                else:
                    cancelled = await self._transaction.rewind_context(plan, emitted_at=emitted_at)
                committed = True
                self._large_session_log.forget()
                if self._rewinding:
                    self._rewinding = False
                    self._condition_waiter.notify_changed()
                await self._after_state_commit(start_new_actions=True)
                await self._save_published_outbox()
        finally:
            if self._rewinding:
                self._rewinding = False
                self._condition_waiter.notify_changed()
                if not committed:
                    self._schedule_background_process_tasks()
        if cancelled:
            # The rewind committed and is published: only then does the cancellation go on.
            raise asyncio.CancelledError
        return True

    async def export_for_fork(self) -> tuple[core_protocol.ConversationSeed, tuple[str, ...]]:
        """Export every Turn of Core's conversation, with the keyed-instruction keys Core holds.

        Taken between two commands, so the export and the keys belong to one commit; nothing is
        interrupted or changed. The messages carry the Turn ID labels `fork.plan_fork()` cuts at.
        """

        self._ensure_open()
        async with self._input_lock:
            seed = self._transaction.export_conversation(ForkedContext(mode="forked", turns="all"))
            keys = tuple(self._transaction.inspection.instruction_keys)
        return seed, keys

    async def save_published_outbox(self) -> None:
        """Save the Session once the batches its outbox held are all published.

        Publishing empties the outbox in memory only: saved, a reopen does not publish a
        rewind's events again, and a build that cannot read them can open the Session. Call it
        after a publication retry that may have published a rewind. While a command holds the
        Session, as a rewind that publishes its own events, its commit saves the outbox instead:
        waiting for it could wait on the caller.
        """
        if self._input_lock.locked():
            return
        async with self._input_lock:
            await self._save_published_outbox()

    async def _save_published_outbox(self) -> None:
        # The events are already saved and published: a failure leaves the next commit to save
        # the empty outbox.
        try:
            await self._transaction.save_published_outbox()
        except RuntimeCommitError:
            logger.warning(
                "session_published_outbox_save_failed",
                session_id=self.state.session_id,
                exc_info=True,
            )

    async def _commit_compaction_start(
        self,
        extra_instructions: str,
        on_committed: Callable[[core_protocol.SessionTransition], None],
    ) -> core_protocol.SessionTransition | SessionCommandRejected:
        """Commit Core's `compact` command, or return Core's refusal.

        `on_committed` runs under the input lock before the compaction's Actions start.
        """
        async with self._input_lock:
            self._ensure_open()
            if self._rewinding:
                return SessionCommandRejected(
                    turn_id=None,
                    rejection=core_protocol.InvalidStateRejection(
                        command_type="compact",
                        state="running",
                    ),
                )
            self._compaction.raise_if_stuck()
            await self._apply_staged_action_result(start_new_actions=True)
            await self._apply_pending_catalogs_if_idle_locked()
            try:
                transition = await self._transaction.apply(
                    core_protocol.CompactEvent(extra_instructions=extra_instructions),
                    self._determinism.next(),
                )
            except HarnessCommandRejectedError as error:
                return SessionCommandRejected(turn_id=None, rejection=error.rejection)
            on_committed(transition)
            await self._after_state_commit(start_new_actions=True)
        return transition

    async def _advance_compaction(self) -> bool:
        """Advance the running compaction by one result; False once nothing is left to wait on."""
        self._reconcile_scheduler(start_new_actions=True)
        if await self._advance(start_new_actions=True):
            return True
        await self._scheduler.wait_for_retired_tasks()
        return False

    async def _refresh_from_host(
        self,
        configuration: CapabilityConfiguration,
        *,
        base_config: core_protocol.HarnessConfig,
        capability_manager: CapabilityManager,
        start_new_actions: bool = True,
        agent_definition: SessionDefinition | None = None,
        completion_catalogue: CompletionCatalogueSnapshot | None = None,
        completion_warnings: tuple[CompletionWarning, ...] = (),
        completion_config: CompletionConfig | None = None,
        compaction_route: CompactionRoute | None = None,
        only_from_revision: int | None = None,
        skip_unchanged: bool = False,
        known_mcp_listings: Mapping[str, McpSourceListing] | None = None,
        known_connector_listing: MistralConnectorListing | None = None,
        reuse_listings: ListingReuse | None = None,
        relocation: SessionRelocation | None = None,
        on_install: Callable[[], None] | None = None,
        context_messages: Sequence[ContextMessage] = (),
        agents: AgentRuntimeBinding | None = None,
        updates_host_catalogs: bool = True,
    ) -> "_CatalogRefresh":
        """Atomically install a prepared catalog; return what it did and the stdio sources it
        replaced.

        A `completion_config` that names another provider than the committed one (its type,
        endpoint, credential variable, or cloud project or region) is refused with
        `RefreshTurnActiveError` when a Turn runs as the install would commit, and nothing is
        installed: the Turn's next steps
        would call the new provider with the credential its Host bound for the old one.

        The caller stops their processes with `_stop_stdio_mcp_sources` once its own
        post-commit work is done, out of the refresh lock: a slow stop never holds the next
        refresh or the result of the refresh tool. The stop of servers held for app's calls
        does hold it (`_stop_held_stdio_sources`), so a refresh waits for it.

        History changes only when the new completion route resolves to another model: a
        `model_change` checkpoint naming it is added with the install. A `relocation` adds
        its `relocation` checkpoint with the install too. `on_install` runs right after the
        install, before any Action can start on it, as the route switch does.
        `context_messages` are steered then too (`_steer_context_locked`), so the first model
        call on the new catalog reads them.

        With `only_from_revision`, nothing is installed once another revision has
        replaced that one: the configuration given was read from it. With `skip_unchanged`,
        nothing is installed when the install would change nothing: the prepared catalog and
        base configuration equal the active ones, and no definition, route, completion
        catalogue or warning, relocation, agents or context message comes with it. A new
        revision would then only break the model's cached prompt. MCP sources in
        `known_mcp_listings`, and the connectors when `known_connector_listing` is given, are
        prepared from those listings instead of listed again. Otherwise, with `reuse_listings`,
        the sources the active revision listed keep their saved listings as `ListingReuse`
        says. With `unchanged`, the new revision also keeps the active one's failed-source
        probe backoff, so its next Turn start probes no sooner.

        A new completion route switches with the catalog: Core first checks that
        the Session's context fits the new model's facts, and the executor moves
        to the new model only once those facts are committed. `compaction_route` is
        the separate route of compaction calls, read only with `completion_config`.
        """

        self._ensure_open()
        base_config = _with_background_process_mode(
            base_config,
            enabled=self._background_process_handler is not None,
            ends_wake_idle_agent=self._wake_idle_on_commands,
        )
        base_config = _with_runtime_limits(
            base_config,
            self._intake_limits,
            self._program_policy,
            self._wait_policy,
            self._turn_policy.resolve_turn_settings(base_config.settings.turn),
        )
        base_config = _with_prompts(
            base_config, self._transaction.committed_state.base_config.settings.prompts
        )
        base_config = _with_action_id_namespace(
            base_config, self._transaction.committed_state.event_producer.id_epoch
        )
        base_config = _with_session_tools(
            base_config, self._transaction.committed_state.base_config.settings.tools.sessions
        )
        keeps_definition = agent_definition is None
        changes_only_catalog = (
            keeps_definition
            and completion_config is None
            and completion_catalogue is None
            and not completion_warnings
            and relocation is None
            and agents is None
            and not context_messages
        )
        refresh = _CatalogRefresh(outcome="superseded")
        try:
            async with self._acquire_refresh_lock():
                # Against the route the last refresh committed: refreshes run one at a time.
                switch_route = self._prepare_completion_route(
                    completion_config, completion_catalogue, compaction_route
                )
                if (
                    only_from_revision is not None
                    and only_from_revision
                    != self._transaction.committed_state.active_capability_revision
                ):
                    return refresh
                state = self._transaction.committed_state
                if keeps_definition:
                    # A refresh given no definition keeps the active one, which a reopen reads
                    # its configuration from. Read under the lock, so a write that committed
                    # while this refresh waited is kept.
                    agent_definition = state.agent_definitions.get(state.active_capability_revision)
                # Monotonic binding: bind once when unbound; never unbind or swap controllers.
                binding_agents = agents if self._agents is None else None
                effective_agents = self._agents or binding_agents
                prepared_base_config = base_config
                if effective_agents is not None:
                    validated = agent_definition
                    if validated is None:
                        validated = state.agent_definitions[state.active_capability_revision]
                    validate_subagent_catalog(validated.agent_config)
                    if binding_agents is not None:
                        prepared_base_config = _with_agent_tools(
                            prepared_base_config,
                            binding_agents,
                            wakes_idle=self._wake_idle_on_commands,
                        )
                    else:
                        prepared_base_config = _with_subagent_tools(
                            prepared_base_config,
                            state.base_config.settings.tools.subagents,
                        )
                revision = state.next_capability_revision
                previous = state.capability_materializations.get(state.active_capability_revision)
                if previous is not None and (
                    configuration.builtins != previous.configuration.builtins
                    or configuration.sandbox_access != previous.configuration.sandbox_access
                ):
                    raise ValueError(
                        "refresh cannot change AgentHarnessState builtins or sandbox_access"
                    )
                if (
                    reuse_listings == "active"
                    and previous is not None
                    and configuration.mcps == previous.configuration.mcps
                    and configuration.connectors == previous.configuration.connectors
                ):
                    # As the retry install: the install lists no source again.
                    known_mcp_listings = _known_mcp_listings(previous, {})
                    known_connector_listing = _known_connector_listing(previous, None)
                candidate = await capability_manager.prepare(
                    configuration=configuration,
                    base_config=prepared_base_config,
                    revision=revision,
                    previous=previous,
                    known_mcp_listings=known_mcp_listings,
                    known_connector_listing=known_connector_listing,
                    reuse_listings=reuse_listings,
                )
                if (
                    skip_unchanged
                    and changes_only_catalog
                    and previous is not None
                    and prepared_base_config == state.base_config
                    and (
                        not updates_host_catalogs
                        or (
                            prepared_base_config.settings.context.catalogs == self._desired_catalogs
                            and prepared_base_config.settings.tools.bash == self._desired_bash
                        )
                    )
                    and _same_catalog(candidate.materialization, previous)
                ):
                    await candidate.close()
                    refresh = _CatalogRefresh(outcome="unchanged")
                    return refresh
                installed = False
                try:
                    async with self._input_lock:
                        self._ensure_open()
                        moved_provider = (
                            completion_config is not None
                            and self._completion_config is not None
                            and moves_provider(
                                # By alias: the keys `config/write` reads, also for an
                                # extension whose provider field has another name.
                                self._completion_config.model_dump(
                                    exclude_unset=True, by_alias=True
                                ),
                                completion_config.model_dump(exclude_unset=True, by_alias=True),
                            )
                        )
                        if moved_provider and (turn_id := self.inspection.active_turn_id):
                            raise RefreshTurnActiveError(
                                turn_id, f"Turn {turn_id} runs: the model provider cannot change"
                            )
                        if revision != self._transaction.committed_state.next_capability_revision:
                            raise RuntimeError("capability revision changed during preparation")
                        committed_base = self._transaction.committed_state.base_config
                        committed_catalogs = committed_base.settings.context.catalogs
                        committed_bash = committed_base.settings.tools.bash
                        next_desired_catalogs = (
                            prepared_base_config.settings.context.catalogs
                            if updates_host_catalogs
                            else self._desired_catalogs
                        )
                        next_desired_bash = (
                            prepared_base_config.settings.tools.bash
                            if updates_host_catalogs
                            else self._desired_bash
                        )
                        if self._at_idle_catalog_boundary():
                            install_base_config = with_bash(
                                with_catalogs(prepared_base_config, next_desired_catalogs),
                                next_desired_bash,
                            )
                        else:
                            install_base_config = with_catalogs(
                                prepared_base_config, committed_catalogs
                            )
                            if committed_base.settings.tools.background_processes.mode == "enabled":
                                install_base_config = with_bash(install_base_config, committed_bash)
                            else:
                                install_base_config = with_bash(
                                    install_base_config, next_desired_bash
                                )
                        await self._transaction.install_capability_materialization(
                            candidate.materialization,
                            base_config=install_base_config,
                            emitted_at=self._determinism.next().time_unix_ms,
                            agent_definition=agent_definition,
                            completion_catalogue=completion_catalogue,
                            completion_warnings=completion_warnings,
                            # The Host looked the catalogue up for this route.
                            replaces_completion_catalogue=completion_config is not None,
                            model_change=self._model_change(completion_config, switch_route),
                            relocation=relocation,
                            non_quiescent_action_ids=self._scheduler.non_quiescent_action_ids,
                            # A replay that adopts where its run did not must not probe failed
                            # sources sooner than the run did.
                            keeps_failed_source_probe_backoff=reuse_listings == "unchanged",
                            compaction_shares_image_route=(
                                self._compaction_shares_image_route()
                                if completion_config is None
                                else compaction_shares_image_route(
                                    completion_config,
                                    compaction_route.config if compaction_route else None,
                                )
                            ),
                            image_limit_route=self._image_limit_route(completion_config),
                        )
                        self._capability_installation.install(candidate)
                        self._capability_manager = capability_manager
                        self._desired_catalogs = next_desired_catalogs
                        self._desired_bash = next_desired_bash
                        if binding_agents is not None:
                            self._bind_agents(binding_agents)
                        if switch_route is not None:
                            switch_route()
                            self._completion_config = completion_config
                            self._compaction_route = compaction_route
                        installed = True
                        if moved_provider and completion_config is not None:
                            logger.info(
                                "session_provider_moved",
                                session_id=self._session_id_for_logs(),
                                provider=completion_config_type(completion_config),
                                endpoint=_endpoint_origin(completion_config),
                            )
                        if on_install is not None:
                            on_install()
                        if context_messages:
                            await self._steer_context_locked(context_messages)
                    await self._after_state_commit(start_new_actions=start_new_actions)
                except BaseException:
                    if not installed:
                        await candidate.close()
                    raise
                refresh = _CatalogRefresh(
                    outcome="installed",
                    replaced_stdio_sources=_replaced_stdio_sources(
                        previous, candidate.materialization
                    ),
                )
        finally:
            # The commit wake can run while refresh still prevents safe unloading.
            self._condition_waiter.notify_changed()
        return refresh

    @contextlib.asynccontextmanager
    async def _acquire_refresh_lock(self) -> AsyncIterator[None]:
        while True:
            while self._rewinding and not self._closing:
                await self._condition_waiter.wait_for_condition(
                    lambda: not self._rewinding or self._closing
                )
            self._ensure_open()
            async with self._refresh_lock:
                self._ensure_open()
                if self._rewinding:
                    continue
                yield
                return

    def _build_child_controller(self, agents: AgentRuntimeBinding) -> ChildSessionController:
        return ChildSessionController(
            agents,
            transaction=self._transaction,
            input_lock=self._input_lock,
            condition_waiter=self._condition_waiter,
            determinism=self._determinism,
            ensure_open=self._ensure_open,
            before_child_input=self._deliver_child_hold_before_input,
            parent_wakes_idle=self._wake_idle_on_commands,
        )

    def _bind_agents(self, agents: AgentRuntimeBinding) -> None:
        self._agents = agents
        self._admission.bind_agents(agents)
        self._agent_executor.bind_children(self._build_child_controller(agents))
        self._child_hold_delivery = ChildHoldDelivery(
            agents.control_plane,
            pending_requests=self._pending_child_holds,
            settle=self._settle_child_hold,
        )

    def _set_root_customization(self, root_customization: dict[str, JsonValue] | None) -> None:
        """The Host changed its customization of the root during the Session: the children
        spawned from now on start from it. A Session with no agent binding has no children."""
        self._agent_executor.set_root_customization(root_customization)

    def _model_call_follows(self, pending: PendingCoreCommand) -> bool:
        """Whether the running Turn calls its model after Core takes this result, so a sandbox
        notice pending then, as one a lazy sandbox's first provisioning picked, is steered in
        before Core takes it.

        A model call's own result, or a hook after it, may end the Turn: a notice steered then
        would skip the next Turn's input, so it stays pending for it. A tool result after which
        Core ends the Turn at `max_iterations` still counts: Core keeps the steered notice in
        that Turn's context, so the next Turn's model reads it, but its `pre_agent_turn` hook
        does not.
        """
        if not isinstance(pending.command, _NOTICE_STEERED_RESULTS):
            return False
        action = next(
            (
                staged.action
                for staged in self._transaction.committed_state.pending_actions
                if staged.action.action_id == pending.action_id
            ),
            None,
        )
        return action is not None and not isinstance(
            action, core_protocol.PostLlmCallHookAction | core_protocol.PostAgentTurnHookAction
        )

    async def _steer_context_locked(self, context_messages: Sequence[ContextMessage]) -> None:
        """Steer context only, under the input lock: the running Turn's next model call reads
        it, or the next Turn's first when none runs. No Action starts here.

        A staged tool result stays staged: applied first, it could have Core build the next
        model call before the context commits, and that call would miss it.

        Best effort: the commit before it stands when this fails, which is logged.

        No rewind stops background processes meanwhile, so `_commit_command_locked` never raises
        `_RewindRunningError` here: a refresh waits a rewind out before it takes the refresh lock
        (`_acquire_refresh_lock`), a staged result needs a running Turn, and a rewind starts only
        while neither the refresh lock, a Turn nor a staged result holds the Session. The
        context is installed with the commit, under the same input lock, so it cannot wait for
        the rewind here as `_commit_after_rewind` does.
        """
        command = SteerTurnCommand(
            # A Turn that does not run holds the context for the next one (`_hold_context_locked`).
            turn_id=self.inspection.active_turn_id or str(uuid4()),
            context_messages=list(context_messages),
        )
        try:
            result = await self._commit_command_locked(
                command,
                start_new_actions=False,
                receipt_retention=CommandReceiptRetention.RECENT,
                apply_staged=False,
            )
        except Exception:
            logger.warning(
                "session_context_steer_failed", session_id=self.state.session_id, exc_info=True
            )
            return
        if isinstance(result, SessionCommandRejected):
            logger.warning(
                "session_context_steer_failed",
                session_id=self.state.session_id,
                rejection=type(result.rejection).__name__,
            )

    @property
    def kept_restore(self) -> KeptRestore | None:
        """What this Session found when it was restored on its saved agent, or None."""
        return self._kept_restore

    async def settle_kept_restore(
        self,
        *,
        adopted: bool = False,
        not_adopted: str | None = None,
        start_new_actions: bool = True,
    ) -> None:
        """Show a kept restore's notices once, then let the Session start its work.

        A Host that restores a Session on its saved agent opens it without starting new
        Actions, may refresh it to the requested agent, then calls this. ``adopted``: the
        refresh applied, so only the built-in groups this Host turned off still show a
        notice. With ``not_adopted``, the reason a refresh to the requested agent was
        refused, the Session also shows that it keeps its saved agent. Each saved Hook this
        build lacks is skipped, adopted or not: the Session logs it (``session_hook_dropped``)
        and shows it as a warning.
        """

        self._ensure_open()
        kept = self._kept_restore
        notices: list[tuple[str, str, JsonValue]] = []
        warnings: list[tuple[str, str, JsonValue]] = []
        if kept is not None:
            notices.extend(kept.builtin_notices)
            if not adopted:
                notices.extend(kept.capability_notices)
            # Adopted or not: an adopted Session still runs the work it left pending on its
            # saved revision, where the lost Hook is skipped too.
            for hook in kept.dropped_hooks:
                logger.warning(
                    "session_hook_dropped",
                    session_id=self._session_id_for_logs(),
                    hook_id=hook.hook_id,
                    hook_point=hook.point,
                    adopted=adopted,
                )
                warnings.append(_dropped_hook_notice(hook))
        if not_adopted is not None:
            notices.append(
                (
                    f"agent_not_adopted:{not_adopted}",
                    "The Session keeps its saved agent: this build's agent could not be "
                    f"applied ({not_adopted})",
                    {"reason": "agent_not_adopted", "error": not_adopted},
                )
            )
        if notices or warnings:
            async with self._input_lock:
                self._ensure_open()
                await self._transaction.append_notices_once(
                    errors=notices,
                    warnings=warnings,
                    emitted_at=self._determinism.next().time_unix_ms,
                )
        await self._after_state_commit(start_new_actions=start_new_actions)

    async def advance(self) -> bool:
        """Commit one staged Core result or wait for one committed Action result."""

        return await self._advance(start_new_actions=True)

    async def _advance(self, *, start_new_actions: bool) -> bool:
        self._ensure_open()
        async with self._advance_lock:
            self._ensure_open()
            async with self._input_lock:
                self._ensure_open()
                if await self._apply_staged_action_result(start_new_actions=start_new_actions):
                    return True

            result = await self._scheduler.wait_for_result()
            while result is None and self._post_commit_lock.locked():
                # Another commit's step stops the tasks of the Actions Core removed before it
                # publishes the commit's events and starts the next Actions: work remains
                # until that step ends.
                async with self._post_commit_lock:
                    pass
                result = await self._scheduler.wait_for_result()
            if result is None:
                return False

            async with self._input_lock:
                pending_ids = {
                    pending.action.action_id
                    for pending in self._transaction.committed_state.pending_actions
                }
                if result.action_id not in pending_ids:
                    await self._after_state_commit(start_new_actions=start_new_actions)
                    return True
                before = self._transaction.committed_state
                determinism = self._determinism.next()
                if result.refused_image_limit is not None:
                    # Saved before the refused result is staged, so a failed save of the
                    # result cannot lose the lower limit; this Turn fails, the next ones fit.
                    try:
                        await self._transaction.lower_image_limit(
                            result.refused_image_limit,
                            emitted_at=determinism.time_unix_ms,
                            non_quiescent_action_ids=self._scheduler.non_quiescent_action_ids,
                            compaction=self._compaction_shares_image_route(),
                            route=self._image_limit_route(),
                        )
                    except ValueError as error:
                        # Core refused the lower limit. The result is already taken from the
                        # scheduler, so it is staged all the same: the Turn fails as refused
                        # and the Session keeps its limit.
                        logger.warning(
                            "session_image_limit_not_lowered",
                            session_id=self._session_id_for_logs(),
                            image_limit=result.refused_image_limit,
                            error_type=type(error).__name__,
                        )
                await self._transaction.stage_action_result(result, determinism)
                if self._agents is not None:
                    log_child_operation(
                        result,
                        before=before,
                        after=self._transaction.committed_state,
                        own_path=self._agents.topology.agent_path,
                        agent_paths_logged=not self._agents.seals_content,
                    )
                refresh_requested = result.refresh_capabilities_requested
                refresh_configuration = (
                    self._transaction.committed_state.capability_materializations[
                        self._transaction.committed_state.active_capability_revision
                    ].configuration
                    if refresh_requested
                    else None
                )
            # A call that requires a refresh has its final outcome once the refresh settles.
            if (
                self._sink is not None
                and result.tool_finished is not None
                and refresh_configuration is None
            ):
                self._sink.emit(result.tool_finished)
            if self._sink is not None and result.hook_finished is not None:
                self._sink.emit(with_hook_reason(result.hook_finished, result.command))
            await self._after_state_commit(start_new_actions=start_new_actions)
            if refresh_configuration is not None:
                await self._refresh_staged_capabilities(
                    refresh_configuration,
                    start_new_actions=start_new_actions,
                )
            return True

    async def run_until_turn_terminal(
        self,
        turn_id: str,
    ) -> list[core_protocol.ContentBlock]:
        result = await self._drive_turn(turn_id, NeverRequestTurnContinuation())
        return _require_completed_turn(result)

    async def retry_publications(self) -> None:
        """Publish retained outbox batches in order until the first failure."""

        await self._publish_outbox(raise_failure=False)

    async def publish_retained_events(self) -> None:
        """Publish the batches the outbox retains, in order, and raise the first failure.

        The failed batch stays retained for the next try. A host whose readers take a command's
        message entry as the proof that the command was accepted calls it before it answers
        the command, so that answer never comes before the entry.
        """

        await self._publish_outbox(raise_failure=True)

    async def _publish_outbox(self, *, raise_failure: bool) -> None:
        async with self._publication_lock:
            while self._transaction.committed_state.event_outbox:
                batch = self._transaction.committed_state.event_outbox[0]
                try:
                    await self._event_publisher.publish(batch)
                except Exception as error:
                    if raise_failure:
                        raise
                    # The batch stays for the next commit.
                    if batch.batch_id != self._logged_publication_failure:
                        self._logged_publication_failure = batch.batch_id
                        # The error type only: a publisher error may echo the batch content.
                        # A diagnostic line never stops the batch from being retained.
                        with suppress(Exception):
                            logger.warning(
                                "session_event_publication_failed",
                                session_id=self._transaction.committed_state.session_id,
                                batch_id=batch.batch_id,
                                retained_batches=len(
                                    self._transaction.committed_state.event_outbox
                                ),
                                error_type=type(error).__name__,
                            )
                    return
                self._transaction.discard_published_batch()

    async def retry_abandonments(self) -> None:
        """Deliver retained semantic cleanup entries in commit order."""

        while self._transaction.committed_state.abandonment_outbox:
            before = self._transaction.committed_state
            entry = before.abandonment_outbox[0]
            phase = before.pending_agent_mutations.get(entry.action_id)
            try:
                result = await self._scheduler.abandon(entry.pending)
            except Exception as error:  # noqa: BLE001 - the entry stays for the next commit.
                if entry.action_id != self._logged_abandonment_failure:
                    self._logged_abandonment_failure = entry.action_id
                    with suppress(Exception):
                        logger.warning(
                            "action_abandonment_failed",
                            session_id=self._transaction.committed_state.session_id,
                            turn_id=entry.pending.action.turn_id,
                            action_id=entry.action_id,
                            error_type=type(error).__name__,
                        )
                return
            await self._transaction.acknowledge_action_abandonment(entry.action_id, result)
            # After the acknowledgement is saved, so a redelivered abandonment cannot
            # report the tool's final outcome twice.
            self._emit_abandoned_tool_finished(entry.pending)
            if phase is not None:
                log_child_operation_abandoned(
                    result,
                    pending=entry.pending,
                    phase=phase,
                    before=before,
                    agent_paths_logged=self._agents is None or not self._agents.seals_content,
                )

    def _emit_abandoned_tool_finished(self, pending: PendingAction) -> None:
        if self._sink is None or not isinstance(pending, PendingHostAction):
            return
        hook_finished = build_abandoned_hook_finished(
            pending, cancelled_at_unix_ms=self._determinism.time_unix_ms()
        )
        if hook_finished is not None:
            self._sink.emit(hook_finished)
            return
        finished = build_abandoned_tool_finished(
            pending,
            cancelled_at_unix_ms=self._determinism.time_unix_ms(),
            materialization=self._transaction.committed_state.capability_materializations.get(
                pending.capability_revision
            ),
        )
        if finished is not None:
            self._sink.emit(finished)

    async def close(self) -> None:
        """Stop owned tasks and let concurrent callers join one complete shutdown.

        Between Turns, it first installs what the probe of failed sources found, so the Session
        reopened later, such as after an idle unload, keeps it.
        """

        try:
            if self._lifecycle_task is None and not self._closing:
                await self._install_found_sources_between_turns()
        finally:
            # A close cancelled during the install still closes the Runtime.
            task = await self._ensure_lifecycle_task(dispose=False)
        if task is None:
            return
        _, cancellation = await wait_for_owned_task(
            task,
            failure_note="Runtime close also failed",
        )
        if cancellation is not None:
            raise cancellation

    async def dispose(self) -> None:
        """Stop Session processes, persist their final status, and close the Runtime."""

        task = await self._ensure_lifecycle_task(dispose=True)
        if task is None:
            return
        _, cancellation = await wait_for_owned_task(
            task,
            failure_note="Runtime disposal also failed",
        )
        if cancellation is not None:
            raise cancellation

    def _plugin_server_sources(self) -> list[McpStdioSourceConfiguration]:
        state = self._transaction.committed_state
        active = state.capability_materializations.get(state.active_capability_revision)
        if active is None:
            return []
        return [
            snapshot.source
            for snapshot in active.source_snapshots
            if isinstance(snapshot, McpSourceSnapshot)
            and isinstance(snapshot.source, McpStdioSourceConfiguration)
            and snapshot.source.plugin is not None
        ]

    @property
    def has_plugin_servers(self) -> bool:
        """Whether the Session's active capabilities hold a plugin's stdio MCP server that the
        Runtime can stop."""
        releaser = self._capability_manager.mcp_process_releaser
        return releaser is not None and bool(self._plugin_server_sources())

    async def stop_plugin_servers(self) -> None:
        """Stop the processes of the Session's plugin stdio MCP servers, as an idle Session does.

        The next call of one of their tools starts its server again. Best effort: a failure is
        logged, and the Session's end stops what is left.
        """
        releaser = self._capability_manager.mcp_process_releaser
        sources = self._plugin_server_sources()
        if releaser is None or not sources:
            return
        try:
            await releaser.stop_sources(sources)
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Failed to stop the idle plugin servers",
                source_ids=[source.id for source in sources],
                error_type=type(error).__name__,
            )
            return
        logger.info("Stopped the idle plugin servers", source_ids=[s.id for s in sources])

    async def stop_plugin_servers_when_idle(self, *, idle_seconds: float) -> None:
        """Until the Runtime closes, stop the plugin servers each time the Session stays safely
        idle for `idle_seconds`: a server starts again at its next tool call."""

        waiter = self._condition_waiter

        while not self._closing:
            # Only a Session with plugin servers waits out the idle time: no timer for the others.
            await waiter.wait_for_condition(
                lambda: (self.safely_idle and self.has_plugin_servers) or self._closing
            )
            busy_again = await waiter.wait_for_condition(
                lambda: not self.safely_idle or self._closing, timeout_seconds=idle_seconds
            )
            if self._closing:
                return
            if busy_again:
                continue
            if self.has_plugin_servers:
                await self.stop_plugin_servers()
            # Stopped until the Session works again: no new stop while it stays idle.
            await waiter.wait_for_condition(lambda: not self.safely_idle or self._closing)

    async def _stop_stdio_mcp_sources(self, sources: list[McpStdioSourceConfiguration]) -> None:
        """Stop the processes of the stdio sources a committed refresh replaced.

        Best effort: a failure is logged, and the Session's end stops what is left. A model's
        call still running on one of them loses its server and fails; the model sees the
        failure and calls the tool again on the new catalog. An app's call has no model to
        try again, so a server that the revision a running app's call pins still runs is held
        instead, and stopped once no such call runs (`_stop_held_stdio_sources`). The refresh
        does not wait for those calls, since a Hook on the call may wait for work queued behind
        the refresh.
        """
        releaser = self._capability_manager.mcp_process_releaser
        if releaser is None:
            return
        # A refresh that committed since may have brought a source back with the same process:
        # keep what the active revision runs.
        state = self._transaction.committed_state
        active = state.capability_materializations.get(state.active_capability_revision)
        sources = _replaced_stdio_sources_of(sources, active)
        unpinned = sources
        for revision in self._app_calls_in_flight:
            unpinned = _replaced_stdio_sources_of(
                unpinned, state.capability_materializations.get(revision)
            )
        unpinned_keys = {(source.id, source.process_key) for source in unpinned}
        held = [
            source for source in sources if (source.id, source.process_key) not in unpinned_keys
        ]
        if held:
            with suppress(Exception):
                logger.info(
                    "stdio_sources_held_for_app_calls",
                    session_id=self._session_id_for_logs(),
                    source_ids=[source.id for source in held],
                    pinned_revisions=sorted(self._app_calls_in_flight),
                )
            # Once per process, however many refreshes replace it while a call holds it.
            self._stdio_sources_to_stop_after_app_calls = list(
                {
                    (source.id, source.process_key): source
                    for source in (*self._stdio_sources_to_stop_after_app_calls, *held)
                }.values()
            )
        if not unpinned:
            return
        try:
            # The Host's activity timeout and retry policy bound it.
            await releaser.stop_sources(unpinned)
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Failed to stop the processes of replaced stdio MCP sources",
                source_ids=[source.id for source in unpinned],
                error_type=type(error).__name__,
            )

    def _track_unfinished_app_call(self, limited: LimitedAppToolCall) -> None:
        """Count an app's call that answered while it still runs, as its clean-up after a cancel
        does, as the Session's work until it ends."""
        task = limited.unfinished
        if task is None:
            return
        self._app_calls_unfinished.add(task)
        self._app_calls_ending += 1
        task.add_done_callback(self._unfinished_app_call_ended)
        if self._closing:
            # The close may have passed its wait for such calls already: nothing would wait for
            # this one, so it is cancelled again, as disposing of the Session does.
            task.cancel()

    async def _wait_for_unfinished_app_calls(self) -> None:
        """Wait for the clean-up of app's calls past their limit, for at most the call limit: one
        that ignores its cancel must not hold the close for ever."""
        if not self._app_calls_unfinished:
            return
        _, pending = await asyncio.wait(
            set(self._app_calls_unfinished), timeout=self._app_tool_call_policy.timeout_seconds
        )
        if pending:
            with suppress(Exception):
                logger.warning(
                    "app_tool_call_cleanup_pending",
                    session_id=self._session_id_for_logs(),
                    count=len(pending),
                )

    def _unfinished_app_call_ended(self, task: "asyncio.Future[AppToolCallRan]") -> None:
        self._app_calls_unfinished.discard(task)
        self._app_calls_ending -= 1
        self._condition_waiter.notify_changed()
        # Its answer is given already: what it ended with has no one to read it.
        if not task.cancelled():
            task.exception()

    def _start_held_stdio_stop(self) -> None:
        """Start the stop of the held servers that an app's call that ended let go of."""
        task = asyncio.create_task(self._stop_held_stdio_sources(), name="held-stdio-sources-stop")
        self._held_stdio_stops.add(task)
        task.add_done_callback(self._held_stdio_stop_finished)

    async def _stop_held_stdio_sources(self) -> None:
        """Stop the held servers that no running app's call holds now; keep the others held.

        Only this stop takes the held servers, and under the refresh lock: no refresh may bring
        one back while it is stopped, as a call could then start on the process being stopped.
        The call that started it has run all its Hooks, so no Hook waits on a refresh queued
        behind the lock.
        """
        async with self._refresh_lock:
            held = self._stdio_sources_to_stop_after_app_calls
            self._stdio_sources_to_stop_after_app_calls = []
            await self._stop_stdio_mcp_sources(held)

    def _held_stdio_stop_finished(self, task: asyncio.Task[None]) -> None:
        self._held_stdio_stops.discard(task)
        self._app_calls_ending -= 1
        # Also when the stop was cancelled: idle waiters must see the call has ended.
        self._condition_waiter.notify_changed()
        if task.cancelled():
            return
        # The stop logs its own failures; anything else escaped it.
        error = task.exception()
        if error is not None:
            with suppress(Exception):
                logger.error(
                    "held_stdio_sources_stop_crashed",
                    session_id=self._session_id_for_logs(),
                    error_type=type(error).__name__,
                    error_stack=error_stack(error),
                )

    async def _dispose_stdio_mcp_processes(self) -> None:
        """Dispose of the Session's process server for its stdio MCP servers.

        Only when no process supervisor does it, and only for a Session that had a stdio
        source, so no other Session pays for it. A failure or a timeout is logged: the sandbox
        ends with the Session, or its process server stops them when it shuts down.
        """
        releaser = self._capability_manager.mcp_process_releaser
        state = self._transaction.committed_state
        had_stdio_source = state.had_stdio_mcp_source or any(
            # A Session saved before the flag existed: its revisions still say.
            materialization.stdio_sources()
            for materialization in state.capability_materializations.values()
        )
        if releaser is None or not had_stdio_source:
            return
        try:
            # The Host's activity timeout and retry policy bound it.
            await releaser.dispose_processes()
        except Exception as error:  # noqa: BLE001
            logger.warning(
                "Failed to dispose of the stdio MCP processes at Session end",
                error_type=type(error).__name__,
            )

    async def _dispose_background_processes(self) -> BaseException | None:
        async with self._advance_lock, self._input_lock:
            # No copy: a commit saves process changes in a new state, never in these maps.
            state = self._transaction.committed_state
        supervisor = self._background_process_supervisor
        if supervisor is None:
            # The process server stops every process of the Session on disposal, the stdio MCP
            # servers too, so they need it only without a supervisor to ask.
            await self._dispose_stdio_mcp_processes()
            return None

        primary_error: BaseException | None = None
        try:
            # Dispose even without Runtime records. The sandbox process server may exist
            # independently, and shutdown() does not start a missing server.
            update = await supervisor.dispose(
                session_id=state.session_id,
                records=state.process_records,
                abandoned_starts=state.abandoned_process_starts,
            )
        except asyncio.CancelledError as error:
            primary_error = error
        except Exception as error:  # noqa: BLE001
            # Only a Sandbox confirmed lost, or that refuses its commands for good, is a
            # successful disposal; a retryable report is not.
            if not (
                isinstance(error, BackgroundProcessOperationError)
                and error.code
                in {"sandbox_lost", "sandbox_unavailable", "tool_execution_unavailable"}
                and not error.retryable
            ):
                primary_error = error
            try:
                await self._commit_process_state_update(
                    supervisor.orphaned_update(
                        state.process_records,
                        state.abandoned_process_starts,
                    )
                )
            except Exception as persistence_error:  # noqa: BLE001
                if primary_error is None:
                    primary_error = persistence_error
                else:
                    primary_error.add_note(
                        f"Failed to persist orphaned background processes: {persistence_error}"
                    )
        else:
            try:
                await self._commit_process_state_update(update)
            except BaseException as error:
                primary_error = error
        try:
            await self._submit_pending_disposal_notifications(supervisor)
        except BaseException as error:
            if primary_error is None:
                primary_error = error
            else:
                primary_error.add_note(
                    f"Terminal background process notification also failed: {error}"
                )
        # A disposal commit skips the post-commit step; publish the final process list now, or
        # a reader keeps the processes as last published after the Session ends.
        await self.retry_publications()
        return primary_error

    async def _apply_staged_action_result(self, *, start_new_actions: bool = True) -> bool:
        pending = self._transaction.committed_state.pending_command
        if pending is None:
            return False
        coordinator = self._sandbox_coordinator
        if (
            coordinator is not None
            and self.inspection.active_turn_id is not None
            and self._model_call_follows(pending)
            and (context_messages := coordinator.context_messages())
        ):
            logger.info(
                "sandbox_notice_steered",
                session_id=self.state.session_id,
                turn_id=self.inspection.active_turn_id,
                action_id=pending.action_id,
            )
            await self._steer_context_locked(context_messages)
        pending = self._transaction.committed_state.pending_command
        if pending is None:
            return False
        try:
            transition = await self._transaction.apply(
                pending.command,
                pending.determinism,
                consumed_action_id=pending.action_id,
            )
        except HarnessCommandRejectedError as rejection:
            await self._transaction.fail_rejected_staged_result(rejection)
            # Core refuses its own bugs this way too: a failed Turn alone would hide them.
            logger.warning(
                "staged_result_refused",
                session_id=self._transaction.committed_state.session_id,
                action_id=pending.action_id,
                reason=str(rejection),
            )
            failed = self._transaction.committed_state.pending_command
            assert failed is not None
            transition = await self._transaction.apply(
                failed.command,
                failed.determinism,
                consumed_action_id=failed.action_id,
            )
        self._compaction.settle(transition)
        try:
            self._emit_commit_events([transition])
        finally:
            await self._after_state_commit(start_new_actions=start_new_actions)
        return True

    async def _retry_failed_capability_sources(
        self,
        command: SessionCommand,
        *,
        start_new_actions: bool,
    ) -> None:
        """At a Turn start, install the sources a probe found recovered, or start a probe.

        A probe lists the sources that are still failed, and only those, within a short
        budget: the failed MCP sources, and the connectors when their catalog or one of them
        is unavailable. It runs beside the Turn it starts for: neither the command's admission
        nor the Turn's first model call waits for it. When a source answers, or fails for
        another reason, the next Turn start installs a new catalog from what the probe heard,
        without listing again. Nothing is installed while they still fail. After repeated
        failed probes, later ones wait for more Turn starts. That backoff is saved with the
        Session, so a reopened Session, such as a Workflow's next run, waits as long. No
        retry starts during a Turn, so a source that fails in one, through a refresh, is
        retried when the next Turn starts. A command that arrives while a Turn runs needs no
        retry for itself: a steer joins that Turn, which started on its catalog, and a message
        for the next Turn waits in the intake until this one ends, when the driver admits it
        and retries for it. A failure here never blocks the command: the Turn runs on the
        current catalog. A continuation between Turns waits for a running probe and installs
        what it found recovered, so the next run keeps it or the backoff; a close between Turns
        installs what a finished probe found. A close during a Turn cancels the probe, and what
        it heard is lost: a run that resumes that Turn probes again beside it.

        One Turn start decides once, whichever path admits it. Its command can reach this
        twice, as on a Workflow Host, where the message's Update admits it while the driver
        admits it too; and another command can arrive during an install. A caller that waited
        for a decision takes it.
        """

        if self._intake_closed or not self._may_start_turn(command):
            return
        # A replayed command only returns its receipt; it starts no Turn.
        receipt_key = _get_command_receipt_key(command, retention=CommandReceiptRetention.RECENT)
        if receipt_key in self._transaction.committed_state.command_receipts:
            return
        if (
            self.inspection.active_turn_id is not None
            or self._compacting
            or self._rewinding
            or self._catalog_with_failed_source() is None
        ):
            return
        turn_id = _started_turn_id(command)
        if self._failed_sources_decided_for(turn_id):
            return
        decided_before = self._failed_sources_decision.decisions
        try:
            # No Turn is active; a caller's ids, such as a parent Session's Action, are not ours.
            with self._log_ids(None):
                async with self._failed_sources_retry_lock:
                    if (
                        self._failed_sources_decision.decisions != decided_before
                        or self._failed_sources_decided_for(turn_id)
                        or self.inspection.active_turn_id is not None
                    ):
                        return
                    await self._retry_failed_capability_sources_locked(
                        turn_id, start_new_actions=start_new_actions
                    )
        finally:
            # Idleness counts a running retry, so its end is a change idle waiters await.
            self._condition_waiter.notify_changed()

    def _failed_sources_decided_for(self, turn_id: str | None) -> bool:
        return turn_id is not None and turn_id == self._failed_sources_decision.turn_id

    async def _probe_beside_a_resumed_turn(self, turn_id: str) -> None:
        """Decide for a Turn this Runtime resumes as its start would, such as in a Workflow's
        next run after a continuation during that Turn: the run that started it cancelled its
        probe and kept nothing the probe found. It counts as a Turn start for the backoff, and
        installs nothing during the Turn: the next Turn start takes what the probe finds.
        """

        if turn_id != self._turn_active_at_open:
            return
        self._turn_active_at_open = None
        if (
            self._closing
            or self._failed_sources_decided_for(turn_id)
            or self._failed_sources_probe is not None
            or self._recovered_sources is not None
            or self._catalog_with_failed_source() is None
        ):
            return
        try:
            async with self._failed_sources_retry_lock:
                if (
                    self._failed_sources_decided_for(turn_id)
                    or self._failed_sources_probe is not None
                    or self._recovered_sources is not None
                ):
                    return
                await self._retry_failed_capability_sources_locked(turn_id, start_new_actions=False)
        finally:
            self._condition_waiter.notify_changed()

    def _catalog_with_failed_source(self) -> SessionMaterialization | None:
        state = self._transaction.committed_state
        active = state.capability_materializations.get(state.active_capability_revision)
        if active is None or not any(
            isinstance(snapshot, FailedMcpSourceSnapshot)
            or (
                isinstance(
                    snapshot,
                    MistralConnectorSourceSnapshot | FailedMistralConnectorSourceSnapshot,
                )
                and has_unavailable_connectors(snapshot)
            )
            for snapshot in active.source_snapshots
        ):
            return None
        return active

    async def _retry_failed_capability_sources_locked(
        self, turn_id: str | None, *, start_new_actions: bool
    ) -> None:
        # Read again under the lock: the retry this one waited for may have installed it.
        active = self._catalog_with_failed_source()
        if active is None:
            return
        recovered, self._recovered_sources = self._recovered_sources, None
        if recovered is not None and recovered.revision != active.revision:
            _log_recovery_dropped(self._session_id_for_logs(), "catalog_replaced")
            recovered = None
        if recovered is not None:
            # The new catalog is probed from the next Turn start, as one that is configured.
            await self._install_recovered_sources(
                active, recovered.sources, turn_id=turn_id, start_new_actions=start_new_actions
            )
        elif self._failed_sources_probe is not None:
            # Still listing for an earlier Turn start: this one leaves the backoff as it is.
            with suppress(Exception):
                logger.info(
                    "failed_source_probe_still_running",
                    session_id=self._session_id_for_logs(),
                    turn_id=turn_id,
                )
        else:
            backoff = self._transaction.committed_state.failed_source_probe_backoff
            if backoff is None or backoff.revision != active.revision:
                # A new catalog, recovered or configured, may fail differently: probe it at once.
                backoff = FailedSourceProbeBackoff(revision=active.revision)
            if backoff.turn_starts_to_skip > 0:
                await self._save_failed_source_probe_backoff(
                    backoff.model_copy(
                        update={"turn_starts_to_skip": backoff.turn_starts_to_skip - 1}
                    )
                )
            elif not self._closing:
                self._start_failed_source_probe(active, backoff, turn_id=turn_id)
        self._failed_sources_decision = _FailedSourcesDecision(
            decisions=self._failed_sources_decision.decisions + 1, turn_id=turn_id
        )

    def _start_failed_source_probe(
        self,
        active: SessionMaterialization,
        backoff: FailedSourceProbeBackoff,
        *,
        turn_id: str | None,
    ) -> None:
        """Probe the failed sources of `active` beside the Turn; close cancels the probe."""

        task = asyncio.create_task(
            self._probe_failed_capability_sources(active, backoff, turn_id=turn_id),
            name="failed-capability-source-probe",
        )
        self._failed_sources_probe = task
        task.add_done_callback(self._failed_source_probe_finished)

    def _failed_source_probe_finished(self, task: asyncio.Task[None]) -> None:
        if self._failed_sources_probe is task:
            self._failed_sources_probe = None
        self._condition_waiter.notify_changed()
        if task.cancelled():
            return
        # The probe logs its own failures; anything else escaped it.
        error = task.exception()
        if error is not None:
            with suppress(Exception):
                logger.error(
                    "failed_source_probe_crashed",
                    session_id=self._session_id_for_logs(),
                    error_type=type(error).__name__,
                    error_stack=error_stack(error),
                )

    async def settle_failed_source_probe(self) -> None:
        """Between Turns, wait for the probe of the Session's failed capability sources, which
        its budget bounds, and install what it found, as the next Turn start would; it never
        raises.

        A Host that closes the Runtime after each Turn calls it before it reads the state it
        carries, so the reopened Session keeps the recovery or the backoff. During a Turn it does
        nothing: the probe is cancelled with the Runtime.
        """

        if self.inspection.active_turn_id is not None:
            return
        await self._settle_failed_source_probe(lambda: False)

    async def _settle_failed_source_probe(self, stop_requested: Callable[[], bool]) -> None:
        """Between Turns, wait for a running probe, which its budget bounds, and install what it
        found recovered, as the next Turn start would; it never raises.

        A stop, a close or a Turn to drive ends the wait: the probe is then cancelled with the
        Runtime, and a Turn that started meanwhile installs the recovery at its next start.
        """
        if self._failed_sources_probe is not None:
            await self._condition_waiter.wait_for_condition(
                lambda: (
                    self._failed_sources_probe is None
                    or self._closing
                    or stop_requested()
                    or bool(self._transaction.committed_state.turns_to_drive)
                )
            )
        await self._install_found_sources_between_turns()

    async def _install_found_sources_between_turns(self) -> None:
        """Install what the probe found, unless a Turn runs: its next start takes it then."""

        if self._recovered_sources is None:
            return
        with self._log_ids(None):
            async with self._failed_sources_retry_lock:
                active = self._catalog_with_failed_source()
                if self.inspection.active_turn_id is not None or self._closing:
                    # No install during a Turn: the next Turn start takes it.
                    return
                recovered, self._recovered_sources = self._recovered_sources, None
                if active is None or recovered is None:
                    return
                if recovered.revision != active.revision:
                    _log_recovery_dropped(self._session_id_for_logs(), "catalog_replaced")
                    return
                await self._install_recovered_sources(
                    active, recovered.sources, turn_id=None, start_new_actions=False
                )

    async def _cancel_failed_source_probe(self) -> None:
        task = self._failed_sources_probe
        if self._recovered_sources is not None:
            self._recovered_sources = None
            _log_recovery_dropped(self._session_id_for_logs(), "runtime_closed")
        if task is None:
            return
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    async def _save_failed_source_probe_backoff(self, backoff: FailedSourceProbeBackoff) -> None:
        """Commit the backoff, so a reopened Session, such as a Workflow's next run, keeps it.

        A commit that fails is logged and keeps the last saved backoff, which the next Turn
        start decides from: it never blocks the command.

        The probe lists beside the Turn and this commit copies the whole snapshot. It holds the
        input lock, as a Turn's apply and staging do, and the post-commit lock: after a result
        is staged, publication, abandonment and catalog pruning commit without the input lock.
        Either snapshot saved last would drop the other's change.
        """

        try:
            async with self._input_lock, self._post_commit_lock:
                await self._transaction.record_failed_source_probe_backoff(backoff)
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001
            with suppress(Exception):
                logger.warning(
                    "failed_source_probe_backoff_not_saved",
                    session_id=self._transaction.committed_state.session_id,
                    error_type=type(error).__name__,
                    error_stack=error_stack(error),
                )

    async def _probe_failed_capability_sources(
        self,
        active: SessionMaterialization,
        backoff: FailedSourceProbeBackoff,
        *,
        turn_id: str | None,
    ) -> None:
        try:
            recovered = await self._capability_manager.list_recovered_sources(
                active, timeout=_FAILED_SOURCE_PROBE_BUDGET_SECONDS
            )
            # A source that answers, or now fails for another reason, needs a new catalog.
            if recovered.changed(active.source_notices):
                self._recovered_sources = _RecoveredListing(
                    revision=active.revision, sources=recovered
                )
                with suppress(Exception):
                    logger.info(
                        "failed_source_probe_found_change",
                        session_id=self._session_id_for_logs(),
                        turn_id=turn_id,
                        revision=active.revision,
                    )
                return
            failed_probes = backoff.failed_probes + 1
            await self._save_failed_source_probe_backoff(
                FailedSourceProbeBackoff(
                    revision=active.revision,
                    failed_probes=failed_probes,
                    turn_starts_to_skip=_turn_starts_to_skip_after(failed_probes),
                )
            )
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001
            self._log_failed_source_retry_error(error, turn_id=turn_id)

    async def refresh_tools(
        self, source_ids: AbstractSet[str], *, connector_catalog: bool = False
    ) -> CapabilityRelistResult:
        """List the MCP sources `source_ids` names again, and the connector catalog when
        `connector_catalog` is set, then install what they list now; return what happened to
        the catalog.

        Every other source keeps the catalog it has. A source whose listing fails keeps what
        the catalog holds for it, and the result's `failures` names it. Nothing is installed
        when the sources list what the catalog holds, so the model's cached prompt stays. When
        another refresh installs a catalog while they list, they are listed once more against
        it; the outcome is `superseded` only when that happens twice. During a Turn, the new
        catalog takes effect at the Turn's next step, as the refresh tool's does; an Action
        already dispatched keeps the revision it started on. Raises
        `CapabilitySourceNotFoundError` when the Session has no source with one of the ids, or
        no connectors. The Session Protocol's `app_server/session/tools/refresh` calls it.
        Experimental: a minor release can change it.
        """

        attempts = 0
        while True:
            attempts += 1
            self._ensure_open()
            state = self._transaction.committed_state
            active = state.capability_materializations.get(state.active_capability_revision)
            if active is None:
                raise RuntimeError("the Session has no capability catalog to list again")
            relisted, failures = await self._capability_manager.list_sources_again(
                active, source_ids, connectors=connector_catalog
            )
            outcome = await self._install_listed_sources(active, relisted, start_new_actions=True)
            if outcome != "superseded" or attempts == _TOOLS_REFRESH_ATTEMPTS:
                break
        with suppress(Exception):
            logger.info(
                "tools_refreshed",
                session_id=self._session_id_for_logs(),
                outcome=outcome,
                attempts=attempts,
                listed_revision=active.revision,
                failed_source_count=len(failures.source_ids),
                connector_catalog_failed=failures.connectors,
                unavailable_connector_count=len(failures.connector_ids),
            )
        return CapabilityRelistResult(outcome=outcome, failures=failures)

    async def _install_recovered_sources(
        self,
        active: SessionMaterialization,
        recovered: ListedSources,
        *,
        turn_id: str | None,
        start_new_actions: bool,
    ) -> None:
        try:
            await self._install_listed_sources(
                active, recovered, start_new_actions=start_new_actions
            )
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001
            self._log_failed_source_retry_error(error, turn_id=turn_id)

    async def _install_listed_sources(
        self,
        active: SessionMaterialization,
        listed: ListedSources,
        *,
        start_new_actions: bool,
    ) -> CapabilityRefreshOutcome:
        """Install `active`'s catalog with the sources `listed` holds, as they listed now,
        unless another revision replaced `active` meanwhile or nothing changed."""

        state = self._transaction.committed_state
        refresh = await self._refresh_from_host(
            active.configuration,
            base_config=state.base_config,
            capability_manager=self._capability_manager,
            start_new_actions=start_new_actions,
            only_from_revision=active.revision,
            skip_unchanged=True,
            # The install lists nothing again: a source that hangs would stall it.
            known_mcp_listings=_known_mcp_listings(active, listed.mcp),
            known_connector_listing=_known_connector_listing(active, listed.connectors),
            updates_host_catalogs=False,
        )
        await self._stop_stdio_mcp_sources(refresh.replaced_stdio_sources)
        return refresh.outcome

    def _log_failed_source_retry_error(self, error: Exception, *, turn_id: str | None) -> None:
        with suppress(Exception):
            logger.warning(
                "capability_source_retry_failed",
                session_id=self._session_id_for_logs(),
                turn_id=turn_id,
                error_type=type(error).__name__,
                error_stack=error_stack(error),
            )

    def _session_id_for_logs(self) -> str:
        return self._transaction.committed_state.session_id

    async def _refresh_staged_capabilities(
        self,
        configuration: CapabilityConfiguration,
        *,
        start_new_actions: bool,
    ) -> None:
        """Install the catalog a staged result requires, or stage a failure instead once
        every attempt failed; then report the call's final outcome."""
        staged = self._transaction.committed_state.pending_command
        assert staged is not None
        [pending] = [
            pending
            for pending in self._transaction.committed_state.pending_actions
            if isinstance(pending, PendingHostAction)
            and pending.action.action_id == staged.action_id
        ]
        last_error: BaseException | None = None
        for _ in range(3):
            try:
                refresh = await self._refresh_from_host(
                    configuration,
                    base_config=self._transaction.committed_state.base_config,
                    capability_manager=self._capability_manager,
                    start_new_actions=start_new_actions,
                    updates_host_catalogs=False,
                )
                self._emit_refreshed_tool_finished(pending, staged.command)
                await self._stop_stdio_mcp_sources(refresh.replaced_stdio_sources)
                return
            except asyncio.CancelledError:
                raise
            except Exception as error:  # noqa: BLE001
                last_error = error
        assert last_error is not None
        async with self._input_lock:
            failure = await self._transaction.fail_pending_capability_refresh(str(last_error))
        await self._after_state_commit(start_new_actions=start_new_actions)
        self._emit_refreshed_tool_finished(pending, failure)

    def _emit_refreshed_tool_finished(
        self, pending: PendingHostAction, command: core_protocol.Event
    ) -> None:
        if self._sink is None:
            return
        finished = build_refreshed_tool_finished(
            pending,
            command,
            refreshed_at_unix_ms=self._determinism.time_unix_ms(),
            materialization=self._transaction.committed_state.capability_materializations.get(
                pending.capability_revision
            ),
        )
        if finished is not None:
            self._sink.emit(finished)

    async def _after_state_commit(self, *, start_new_actions: bool = True) -> None:
        self._condition_waiter.notify_changed()
        async with self._post_commit_lock:
            reserved = self._transaction.committed_state.event_producer.completion_events
            for ended in self._live_completions.keys() - reserved.keys():
                del self._live_completions[ended]
            outbox = self._transaction.committed_state.abandonment_outbox
            failed_before = bool(outbox) and (
                outbox[0].action_id == self._logged_abandonment_failure
            )
            with self._log_ids(None):
                # The cleanups of removed Actions go before the commit's events, which can end
                # their Turn (ARCHITECTURE.md, `runtime.capabilities`). Their tasks stop first,
                # so no waiter closes a callback as failed, and under the publication lock, as
                # a live output stopped mid-publication is lost.
                async with self._publication_lock:
                    self._reconcile_scheduler(start_new_actions=False)
                if not failed_before:
                    await self.retry_abandonments()
            await self.retry_publications()
            # Action tasks started here, and abandonments, bind their own Turn's id.
            with self._log_ids(None):
                # After the commit's events, so an Action they start cannot open its callback
                # before them.
                self._reconcile_scheduler(start_new_actions=start_new_actions)
                if failed_before:
                    # A cleanup that already failed holds back no commit's events.
                    await self.retry_abandonments()
            state = self._transaction.committed_state
            callback_turns = {pending.action.turn_id for pending in state.pending_actions}
            callback_turns.update(
                entry.pending.action.turn_id for entry in state.abandonment_outbox
            )
            if state.event_producer.active_turn is not None:
                callback_turns.add(state.event_producer.active_turn.turn_id)
            if self._app_calls_in_flight:
                # An app's call runs its Hooks in no Turn, so a Hook the caller answers opens its
                # callback under the empty turn id. The call stages no pending Action, so nothing
                # above holds that id, and dropping it here would fail a Hook that is still being
                # answered, as a guardrail that broke rather than one that gave a verdict.
                callback_turns.add("")
            self._capability_manager.retain_callback_turns(
                frozenset(turn_id for turn_id in callback_turns if turn_id is not None)
            )
            retired = await self._transaction.prune_capability_materializations(
                frozenset(self._app_calls_in_flight)
            )
            # These tasks outlive the Turn that may be committing, so they log without its id,
            # as does the retirement of capability revisions, which no Turn owns.
            with self._log_ids(None):
                await self._capability_installation.retire(retired)
                self._schedule_background_process_tasks()
                self._report_agent_result_deliveries()
                if self._result_delivery is not None and not self._closing:
                    self._result_delivery.schedule()
                self._schedule_child_holds()

    def _schedule_child_holds(self) -> None:
        if self._child_hold_delivery is not None and not self._closing:
            self._child_hold_delivery.schedule()

    def _pending_child_holds(self) -> list[SendCommandRequest]:
        """The stops that tell each child still to tell that this agent's stop holds it, oldest
        first.

        The child reads a stop from its parent that names no Turn of it: it holds its own
        Turns, and tells its own children.
        """
        binding = self._agents
        if binding is None:
            return []
        return [
            SendCommandRequest(
                sender_session_id=binding.topology.session_id,
                recipient_session_id=hold.session_id,
                command_id=hold.command_id,
                command=InterruptTurnCommand(
                    turn_id=f"{CHILD_HOLD_TURN_PREFIX}{hold.command_id}",
                    reason="The parent agent was stopped.",
                    idempotency_key=str(hold.command_id),
                    parent_session_id=binding.topology.session_id,
                ),
            )
            for hold in self._transaction.committed_state.idle_starts.children_to_hold
        ]

    async def _deliver_child_hold_before_input(self, child_session_id: UUID) -> None:
        if self._child_hold_delivery is not None:
            await self._child_hold_delivery.deliver_before_input(child_session_id)

    async def _settle_child_hold(self, request: SendCommandRequest) -> None:
        async with self._input_lock:
            await self._transaction.settle_child_hold(request.command_id)
        self._condition_waiter.notify_changed()

    def _next_agent_result(self) -> SendAgentResultRequest | None:
        state = self._transaction.committed_state
        binding = self._agents
        if (
            not state.pending_result_turns
            or binding is None
            or binding.topology.parent_session_id is None
        ):
            return None
        return _agent_result_request(binding, state, state.pending_result_turns[0])

    async def report_session_failure_to_parent(self, error: ProtocolError) -> None:
        """Send the parent a result for every Turn of this failed child Session.

        A Host calls this when an unexpected error ends the Session. Each Turn
        that will not finish gets `error` as a failed result.
        """

        await self.report_session_end_to_parent(FailedTermination(error=error))

    async def report_session_end_to_parent(
        self,
        termination: FailedTermination | CancelledTermination,
    ) -> None:
        """Send the parent a result for every Turn of this ending child Session.

        A Host calls this when the Session ends while Turns are unfinished, for
        example after an unexpected error or a forced end at a Session limit.
        Results the Runtime still owes keep their outcomes; each Turn that will
        not finish gets `termination`, so the parent's child operation does not
        stay running. A result uses the same command id as its normal delivery,
        so the parent admits it once. Delivery is best effort: a failure is logged.
        """

        binding = self._agents
        if binding is None or binding.topology.parent_session_id is None:
            return
        state = self._transaction.committed_state
        unfinished = list(state.turns_to_drive)
        active = state.event_producer.active_turn
        if active is not None and active.turn_id not in unfinished:
            unfinished.append(active.turn_id)
        requests = [
            _agent_result_request(binding, state, turn_id) for turn_id in state.pending_result_turns
        ]
        requests.extend(
            _agent_result_request(binding, state, turn_id, unfinished=termination)
            for turn_id in unfinished
            if turn_id not in state.terminal_turns
        )
        for request in requests:
            try:
                await binding.control_plane.send_command(request)
            except Exception as error:
                logger.exception(
                    "agent_result_delivery_failed",
                    source_session_id=str(request.sender_session_id),
                    source_turn_id=request.source_turn_id,
                    recipient_session_id=str(request.recipient_session_id),
                    operation_id=str(request.command_id),
                    error_type=type(error).__name__,
                )

    async def _settle_agent_result(self, turn_id: str, outcome: AgentResultDeliveryOutcome) -> None:
        async with self._input_lock:
            await self._transaction.settle_agent_result(turn_id, outcome)
        self._report_agent_result_deliveries()
        self._condition_waiter.notify_changed()

    def _report_agent_result_deliveries(self) -> None:
        state = self._transaction.committed_state
        for turn_id, outcome in state.result_delivery_outcomes.items():
            if turn_id in self._reported_result_deliveries:
                continue
            try:
                emit = logger.info if outcome.status == "delivered" else logger.warning
                emit(
                    "agent_result_delivery_settled",
                    session_id=state.session_id,
                    source_turn_id=turn_id,
                    delivery_outcome=outcome.status,
                    delivery_reason=outcome.reason if outcome.status == "undeliverable" else None,
                )
            except Exception:  # noqa: BLE001 - diagnostics never change delivery or Turn state.
                pass
        self._reported_result_deliveries = set(state.result_delivery_outcomes)

    def _emit_commit_events(
        self,
        transitions: list[core_protocol.SessionTransition],
    ) -> None:
        if any(
            isinstance(observation, core_protocol.ContextCompactedObservation)
            for transition in transitions
            for observation in transition.observations
        ):
            self._large_session_log.forget()
        self._emit_agent_events(transitions)
        self._emit_turn_outcomes(transitions)
        self._emit_compaction_outcomes(transitions)
        for transition in transitions:
            for observation in transition.observations:
                if isinstance(observation, core_protocol.TurnFailedObservation):
                    report_unlisted_turn_failure(observation.error.code)

    def _compaction_shares_image_route(self) -> bool:
        """Whether the compaction model is the agent's model on the agent's route."""
        if self._completion_config is None or self._compaction_route is None:
            return False
        return compaction_shares_image_route(self._completion_config, self._compaction_route.config)

    def _image_limit_route(self, config: CompletionConfig | None = None) -> tuple[str, str] | None:
        target = self._completion_config if config is None else config
        if target is None:
            return None
        endpoint = image_route_endpoint(target)
        return None if endpoint is None else (endpoint, target.model)

    def _emit_compaction_outcomes(
        self,
        transitions: list[core_protocol.SessionTransition],
    ) -> None:
        """Report each automatic compaction this commit ended, once: its observation is
        committed exactly once here. A manual compaction answers its caller instead."""
        sink = self._sink
        if sink is None:
            return
        model_facts = self._transaction.committed_state.config.settings.context.model_facts
        threshold = model_facts.compaction_threshold
        route = (
            self._compaction_route.config
            if self._compaction_route is not None
            else self._completion_config
        )
        for transition in transitions:
            for observation in transition.observations:
                if isinstance(observation, core_protocol.AutomaticContextCompactedObservation):
                    outcome: Literal["compacted", "failed"] = "compacted"
                    code: str | None = None
                    reason: Literal["tool_call", "empty_summary"] | None = None
                elif isinstance(
                    observation, core_protocol.AutomaticContextCompactionFailedObservation
                ):
                    outcome = "failed"
                    code = observation.error.code
                    reason = _compaction_failure_reason(observation.error)
                else:
                    continue
                sink.emit(
                    ContextCompactionFinished(
                        turn_id=observation.turn_id,
                        compaction_id=observation.compaction_id,
                        attempt=observation.attempt,
                        outcome=outcome,
                        compaction_threshold=threshold,
                        code=code,
                        reason=reason,
                        model=route.model if route is not None else None,
                        provider=completion_config_type(route) if route is not None else None,
                    )
                )

    def _emit_turn_outcomes(
        self,
        transitions: list[core_protocol.SessionTransition],
    ) -> None:
        """Report each Turn this commit ended: its end is committed exactly once here,
        whether a driver, an interrupt, or a cancel without a driver ended it."""
        sink = self._sink
        if sink is None:
            return
        ended_turn_times = self._transaction.ended_turn_times
        ended_turn_lineages = self._transaction.ended_turn_lineages
        state_bytes = self.held_state_bytes
        for transition in transitions:
            for observation in transition.observations:
                if not isinstance(
                    observation,
                    core_protocol.TurnCompletedObservation
                    | core_protocol.TurnFailedObservation
                    | core_protocol.TurnInterruptedObservation,
                ):
                    continue
                self._large_session_log.turn_ended(state_bytes)
                times = ended_turn_times.get(observation.turn_id)
                # A Turn started before its Session recorded start times has no known start.
                if times is None:
                    continue
                outcome, cause = classify_turn_result(observation)
                lineage = ended_turn_lineages.get(observation.turn_id)
                sink.emit(
                    TurnFinished(
                        turn_id=observation.turn_id,
                        outcome=outcome,
                        cause=cause,
                        started_at_unix_ms=times[0],
                        duration_seconds=_elapsed_seconds(*times),
                        code=(
                            observation.error.code
                            if isinstance(observation, core_protocol.TurnFailedObservation)
                            else None
                        ),
                        time_split=self._take_time_split(observation.turn_id, outcome, times),
                        root_turn_id=None if lineage is None else lineage.root_turn_id,
                        parent_turn_id=None if lineage is None else lineage.parent_turn_id,
                        state_bytes=state_bytes,
                    )
                )

    def _take_time_split(
        self, turn_id: str, outcome: HarnessApiOutcome, times: tuple[int, int]
    ) -> TurnTimeSplit | None:
        if outcome != "success":
            # The Turn ended before its tool calls and callback waits settled: their time
            # would show as overhead.
            self._turn_times.forget(turn_id)
            return None
        return self._turn_times.take_split(turn_id, *times)

    def _emit_unended_turn(self, turn_id: str, error: BaseException) -> None:
        """Report a Turn whose driver raised before Core ended it: cancelled when its task was
        cancelled or the Host names `error` a cancellation, else a Runtime failure, which is
        also logged with the error's type, never its message.

        A driver stopped by closing the Runtime has not failed: its Turn stays open in the
        Session and records its outcome when a later Runtime ends it.
        """
        if self._closing:
            return
        # A Turn that Core ended reported its outcome with that commit.
        if turn_id in self._transaction.committed_state.terminal_turns:
            return
        cancelled = self._driver_was_cancelled(error)
        if not cancelled:
            log_unended_turn_failure(
                session_id=self._transaction.committed_state.session_id,
                turn_id=turn_id,
                error=error,
            )
        started_at_unix_ms = self._transaction.committed_state.turn_started_at_unix_ms.get(turn_id)
        lineage = self._transaction.committed_state.turn_lineages.get(turn_id)
        self._turn_times.forget(turn_id)
        state_bytes = self.held_state_bytes
        self._large_session_log.turn_ended(state_bytes)
        if self._sink is None or started_at_unix_ms is None:
            return
        classification: HarnessApiClassification = (
            ("cancelled", "none") if cancelled else ("failure", "runtime_error")
        )
        outcome, cause = classification
        self._sink.emit(
            TurnFinished(
                turn_id=turn_id,
                outcome=outcome,
                cause=cause,
                started_at_unix_ms=started_at_unix_ms,
                duration_seconds=_elapsed_seconds(
                    started_at_unix_ms, self._determinism.time_unix_ms()
                ),
                root_turn_id=None if lineage is None else lineage.root_turn_id,
                parent_turn_id=None if lineage is None else lineage.parent_turn_id,
                state_bytes=state_bytes,
            )
        )

    def _driver_was_cancelled(self, error: BaseException) -> bool:
        """Whether a Turn's driver stopped because its own task was cancelled, or because the
        Host names its exception a cancellation. An `asyncio.CancelledError` raised while
        nobody cancelled the driver's task is a Runtime failure."""
        if isinstance(error, asyncio.CancelledError):
            task = asyncio.current_task()
            return task is not None and task.cancelling() > 0
        return isinstance(error, Exception) and self._is_cancellation(error)

    def _emit_agent_events(
        self,
        transitions: list[core_protocol.SessionTransition],
    ) -> None:
        sink = self._sink
        if sink is None:
            return
        state = self._transaction.committed_state
        session_id = state.session_id
        active_turn = state.event_producer.active_turn
        for not_run in _not_run_tools(self._transaction.unrun_tool_calls, transitions):
            sink.emit(not_run)
        for finished in _genai_core_tools_finished(state, transitions):
            sink.emit(finished)
        for transition in transitions:
            for observation in transition.observations:
                if isinstance(observation, core_protocol.TurnStartedObservation):
                    sink.emit(
                        AgentOperationStarted(
                            session_id=session_id,
                            turn_id=observation.turn_id,
                            input=observation.content,
                            message_entry_id=(
                                active_turn.history_entry_ids[0]
                                if active_turn is not None
                                and active_turn.turn_id == observation.turn_id
                                and active_turn.history_entry_ids
                                else None
                            ),
                        )
                    )
                    continue
                terminal = _genai_agent_terminal_observation(
                    session_id=session_id,
                    observation=observation,
                    operations=state.genai_agent_operations,
                    session_inputs=state.session_inputs,
                    tool_discovery_offered=self._transaction.offers_tool_discovery,
                )
                if terminal is not None:
                    sink.emit(terminal)

    def _reconcile_scheduler(
        self, *, start_new_actions: bool, suspend_model_wait: bool = False
    ) -> None:
        state = self._transaction.committed_state
        self._synchronize_background_process_handler(state)
        suspended = (
            {state.pending_command.action_id} if state.pending_command is not None else set()
        )
        if suspend_model_wait:
            suspended.update(
                pending.action.action_id
                for pending in state.pending_actions
                if is_model_wait(pending)
            )
        self._capability_executor.forget_settled_interrupted_calls(
            {pending.action.action_id for pending in state.pending_actions}
        )
        self._scheduler.reconcile(
            state.pending_actions,
            _RuntimeLiveOutput(self),
            suspended_action_ids=suspended,
            start_new_actions=start_new_actions,
        )

    def _turn_is_committed(self, turn_id: str) -> bool:
        if self.inspection.active_turn_id == turn_id:
            return True
        return any(
            isinstance(result, SessionCommandAccepted) and result.turn_id == turn_id
            for result in self._transaction.committed_state.command_receipts.values()
        )

    def _terminal_turn_result(self, turn_id: str) -> TurnRunResult | None:
        outcome = self._transaction.committed_state.terminal_turns.get(turn_id)
        if isinstance(outcome, CompletedRuntimeTurn):
            return TurnCompleted(
                output=core_protocol.ContentBlocksAdapter.validate_python(outcome.output)
            )
        if isinstance(outcome, FailedRuntimeTurn):
            return TurnFailed(error=outcome.error)
        if isinstance(outcome, InterruptedRuntimeTurn):
            return TurnInterrupted(reason=outcome.reason)
        return None

    def _synchronize_background_process_handler(self, state: RuntimeSessionState) -> None:
        if self._background_process_handler is None:
            return
        self._background_process_handler.synchronize(
            session_id=state.session_id,
            command_environment=state.config.settings.tools.command_environment,
            records=state.process_records,
            abandoned_starts=state.abandoned_process_starts,
        )

    def _schedule_background_process_tasks(self) -> None:
        supervisor = self._background_process_supervisor
        if supervisor is None or self._closing or self._closed or self._disposing:
            return
        state = self._transaction.committed_state
        self._process_watcher_wake.set()
        needs_polling = supervisor.needs_polling(
            state.process_records,
            state.abandoned_process_starts,
        )
        if not needs_polling:
            # Nothing is left to supervise, so a later supervision's failures are new.
            self._logged_process_supervision_errors.clear()
        if needs_polling and (self._supervisor_task is None or self._supervisor_task.done()):
            task = asyncio.create_task(
                self._supervise_background_processes(),
                name=f"harness-process-supervisor:{state.session_id}",
            )
            self._supervisor_task = task
            task.add_done_callback(self._supervisor_finished)

        pending_notifications = supervisor.pending_notifications(state.process_records)
        self._given_up_notifications.intersection_update(
            notification.id for notification in pending_notifications
        )
        if self._rewinding:
            self._deferred_notifications.update(
                notification.id for notification in pending_notifications
            )
            return
        # Each state commit gives a deferred notification a new round of attempts.
        self._deferred_notifications.clear()
        for notification in pending_notifications:
            if (
                notification.id in self._in_flight_notifications
                or notification.id in self._given_up_notifications
            ):
                continue
            task = asyncio.create_task(
                self._deliver_background_process_notification(notification),
                name=f"harness-process-notification:{notification.id}",
            )
            self._in_flight_notifications[notification.id] = task
            task.add_done_callback(
                lambda completed, notification_id=notification.id: self._notification_finished(
                    notification_id, completed
                )
            )

    async def _supervise_background_processes(self) -> None:
        supervisor = self._background_process_supervisor
        assert supervisor is not None
        change_cursor = self._transaction.committed_state.process_change_cursor
        failed_waits = 0

        async def _wait_before_retry() -> None:
            nonlocal failed_waits
            failed_waits += 1
            delay = self._process_watcher_policy.retry_delay(failed_waits)
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._process_watcher_wake.wait(), timeout=delay)

        while not self._closing and not self._disposing:
            # Cleared before the wait, so a state commit during a failed wait still cuts the
            # backoff after it short.
            self._process_watcher_wake.clear()
            # Read only: a commit replaces these records, so they stay as read across awaits.
            state = self._transaction.committed_state
            non_quiescent_action_ids = self._scheduler.non_quiescent_action_ids
            if not supervisor.needs_polling(
                state.process_records,
                state.abandoned_process_starts,
            ):
                return
            try:
                update = await supervisor.wait_and_reconcile(
                    session_id=state.session_id,
                    records=state.process_records,
                    abandoned_starts=state.abandoned_process_starts,
                    change_cursor=change_cursor,
                    non_quiescent_action_ids=non_quiescent_action_ids,
                )
            except asyncio.CancelledError:
                raise
            except BackgroundProcessOperationCancelledError:
                await _wait_before_retry()
                continue
            except BackgroundProcessOperationError as error:
                self._log_process_supervision_error(state.session_id, error)
                if error.code == "invalid_cursor":
                    if change_cursor > 0:
                        update = ProcessStateUpdate(change_cursor=0)
                    else:
                        update = supervisor.orphaned_update(
                            state.process_records,
                            state.abandoned_process_starts,
                        )
                        update.change_cursor = change_cursor
                elif error.code in {"sandbox_lost", "sandbox_unavailable"}:
                    update = supervisor.orphaned_update(
                        state.process_records,
                        state.abandoned_process_starts,
                    )
                else:
                    # Wait briefly at first, then double the delay up to the policy cap (or
                    # wake on the next state commit), so brief blips recover fast without
                    # spinning indefinitely during a sustained sandbox or host failure.
                    await _wait_before_retry()
                    continue
            else:
                self._logged_process_supervision_errors.clear()
            failed_waits = 0
            if update.change_cursor is not None:
                change_cursor = update.change_cursor
            if (
                not update.records
                and not update.abandoned_starts
                and not update.resolved_start_action_ids
            ):
                continue
            commit_failure_logged = False
            while not self._closing and not self._disposing:
                try:
                    await self._commit_process_state_update(update)
                except RuntimeCommitError as error:
                    if not commit_failure_logged:
                        with suppress(Exception):
                            logger.warning(
                                "background_process_state_commit_retrying",
                                session_id=state.session_id,
                                error_type=_cause_type(error),
                            )
                    commit_failure_logged = True
                    await asyncio.sleep(1)
                else:
                    break

    async def _deliver_background_process_notification(
        self,
        notification: core_protocol.HarnessNotification,
    ) -> None:
        failed_attempts = 0
        while not self._closing and not self._disposing:
            failure: Exception | core_protocol.CommandRejection
            try:
                result = await self._commit_background_process_notification(notification)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                if self._background_notification_committed(notification):
                    logger.warning(
                        "Background process notification committed; a step after the commit failed",
                        session_id=self._transaction.committed_state.session_id,
                        notification_id=notification.id,
                        error_type=type(error).__name__,
                        exc_info=error,
                    )
                    return
                failure = error
            else:
                if not isinstance(result, SessionCommandRejected):
                    return
                failure = result.rejection
            failed_attempts += 1
            failure_fields = _notification_failure_log_fields(failure)
            if not _is_transient_notification_failure(failure):
                # The same commit fails the same way; the next Runtime instance tries once more.
                self._given_up_notifications.add(notification.id)
                logger.error(
                    "Background process notification failed; not retrying",
                    session_id=self._transaction.committed_state.session_id,
                    notification_id=notification.id,
                    attempt=failed_attempts,
                    **failure_fields,
                )
                return
            if failed_attempts < self._notification_policy.max_attempts:
                logger.warning(
                    "Background process notification failed; retrying",
                    session_id=self._transaction.committed_state.session_id,
                    notification_id=notification.id,
                    attempt=failed_attempts,
                    **failure_fields,
                )
                await asyncio.sleep(capped_backoff_seconds(failed_attempts))
                continue
            # A state commit can run before this task's done callback; leave no in-flight
            # entry, so that commit schedules the notification again. Until then, the Session
            # can be idle, so a Host may release it and a reopened Runtime tries again.
            if self._in_flight_notifications.get(notification.id) is asyncio.current_task():
                del self._in_flight_notifications[notification.id]
            self._deferred_notifications.add(notification.id)
            logger.error(
                "Background process notification failed; retrying at the next state commit",
                session_id=self._transaction.committed_state.session_id,
                notification_id=notification.id,
                attempt=failed_attempts,
                **failure_fields,
            )
            return

    def _background_notification_committed(
        self,
        notification: core_protocol.HarnessNotification,
    ) -> bool:
        source = notification.source
        assert isinstance(source, core_protocol.BackgroundProcessNotificationSource)
        record = self._transaction.committed_state.process_records.get(source.process_id)
        return record is None or record.notification_submitted

    async def _submit_pending_disposal_notifications(
        self,
        supervisor: BackgroundProcessSupervisor,
    ) -> None:
        for notification in supervisor.pending_notifications(
            self._transaction.committed_state.process_records
        ):
            if notification.id in self._given_up_notifications:
                continue
            result = await self._commit_background_process_notification(notification)
            if isinstance(result, SessionCommandRejected):
                logger.error(
                    "Background process notification rejected",
                    session_id=self._transaction.committed_state.session_id,
                    notification_id=notification.id,
                    rejection_code=result.rejection.code,
                    error_type=type(result.rejection).__name__,
                )

    async def _commit_background_process_notification(
        self,
        notification: core_protocol.HarnessNotification,
    ) -> SessionCommandResult:
        source = notification.source
        assert isinstance(source, core_protocol.BackgroundProcessNotificationSource)
        async with self._input_lock:
            record = self._transaction.committed_state.process_records.get(source.process_id)

            if record is None:
                # Pruned records have already had their completion delivered to the model.
                return SessionCommandAccepted(turn_id=None, replayed=True)

            if (
                record.notification_submitted
                or record.status != source.status
                or record.exit_code != source.exit_code
            ):
                return SessionCommandAccepted(turn_id=None, replayed=True)

            await self._apply_staged_action_result(start_new_actions=False)
            entry = self._admission.process_end_entry(
                # A Session that stops, closes or ends keeps the end for a Turn it never runs.
                idle_starts_closed=self._intake_closed or self._closing or self._disposing,
            )
            if (
                (self._rewinding and not (self._closing or self._disposing))
                or (entry == "start" and self._compacting)
                or (
                    entry == "steer"
                    and any(
                        isinstance(action, core_protocol.PendingHookCallAction)
                        and action.hook == "pre_agent_turn"
                        for action in self.inspection.pending_actions
                    )
                )
            ):
                # Core starts no Turn during a manual compaction, and a process end waits for
                # the answer of the first `pre_agent_turn` Hook of the Turn it would steer: it
                # steers the Turn the Hook continues, or is admitted again once the Hook ends
                # it. The end stays unsubmitted until the next state commit, which the
                # compaction's end or the Hook's answer makes, submits it again.
                self._deferred_notifications.add(notification.id)
                if self._in_flight_notifications.get(notification.id) is asyncio.current_task():
                    del self._in_flight_notifications[notification.id]
                return SessionCommandAccepted(turn_id=None)
            if entry == "start":
                return await self._start_turn_on_process_end_locked(notification)
            if entry != "steer":
                return await self._hold_process_end_locked(
                    notification, idle_start_hold=None if entry == "pending" else entry
                )
            # The transaction commits the notification and marks it submitted together.
            return await self._commit_command_locked(
                NotificationCommand(notification=notification),
                start_new_actions=False,
                receipt_retention=CommandReceiptRetention.RECENT,
                reject_running_start=False,
                record_receipt=False,
            )

    def _at_idle_catalog_boundary(self) -> bool:
        state = self._transaction.committed_state
        return (
            self.inspection.status in ("idle", "completed", "failed")
            and state.pending_command is None
            and not state.pending_actions
        )

    async def _apply_pending_catalogs_if_idle_locked(self) -> None:
        if not self._at_idle_catalog_boundary():
            return
        committed_settings = self._transaction.committed_state.base_config.settings
        if (
            self._desired_catalogs == committed_settings.context.catalogs
            and self._desired_bash == committed_settings.tools.bash
        ):
            return
        await self._transaction.apply_idle_host_settings(
            catalogs=self._desired_catalogs,
            bash=self._desired_bash,
            emitted_at=self._determinism.next().time_unix_ms,
            non_quiescent_action_ids=self._scheduler.non_quiescent_action_ids,
        )

    async def _start_turn_on_process_end_locked(
        self, notification: core_protocol.HarnessNotification
    ) -> SessionCommandResult:
        """Start a Turn in this idle agent whose input is the process's end.

        The Turn id is derived from the notification, so a retried commit starts the same
        Turn; the commit marks the end submitted, so a replay starts none.
        """

        await self._apply_pending_catalogs_if_idle_locked()
        state = self._transaction.committed_state
        turn_id = _derived_turn_id(state.session_id, notification.id)
        core_commands: list[core_protocol.Event] = [
            *pending_input_events(state.pending_inputs),
            core_protocol.NotificationEvent(notification=notification),
            core_protocol.ContextInputEvent(turn_id=turn_id, mode="queue"),
        ]
        try:
            transitions = await self._transaction.apply_many(
                [(command, self._determinism.next()) for command in core_commands],
                # The Turn's history starts with the end that starts it.
                public_user_message=PublicNotificationInput(
                    turn_id=turn_id, notification=notification
                ),
                admitted_turn_id=turn_id,
                consume_pending_inputs=True,
                idle_start="automatic",
            )
        except HarnessCommandRejectedError as error:
            return SessionCommandRejected(turn_id=turn_id, rejection=error.rejection)
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=turn_id, rejection=core_protocol.QueueFullRejection()
            )
        try:
            self._emit_agent_events(transitions)
        finally:
            await self._after_state_commit(start_new_actions=False)
        self._announce_own_turn(turn_id)
        return SessionCommandAccepted(turn_id=turn_id)

    def _announce_own_turn(self, turn_id: str) -> None:
        """Tell the Host about a Turn no controller's input started; best effort, never awaited
        under the input lock."""

        announce = self._announce_own_turn_to_host
        if announce is None or self._closing:
            return

        async def send() -> None:
            try:
                await announce(turn_id)
            except Exception as error:  # noqa: BLE001 - the Turn runs; only its readers wait.
                with suppress(Exception):
                    logger.warning(
                        "own_turn_announcement_failed",
                        session_id=self._transaction.committed_state.session_id,
                        turn_id=turn_id,
                        error_type=type(error).__name__,
                    )

        task = asyncio.create_task(send(), name="own-turn-announcement")
        self._own_turn_announcements.add(task)
        task.add_done_callback(self._own_turn_announcements.discard)

    async def _hold_process_end_locked(
        self,
        notification: core_protocol.HarnessNotification,
        *,
        idle_start_hold: IdleStartHold | None,
    ) -> SessionCommandResult:
        """Keep a process's end for this idle agent's next Turn; Core gets it with that start.

        `idle_start_hold` says why the Turn the flag would start on it waits: a stop, or a
        spent budget of automatic Turns.
        """

        try:
            await self._transaction.hold_pending_inputs(
                [PendingNotificationInput(notification=notification)],
                emitted_at=self._determinism.time_unix_ms(),
                idle_start_hold=idle_start_hold,
            )
        except HarnessCommandRejectedError as error:
            return SessionCommandRejected(turn_id=None, rejection=error.rejection)
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=None, rejection=core_protocol.QueueFullRejection()
            )
        await self._after_state_commit(start_new_actions=False)
        return SessionCommandAccepted(turn_id=None)

    async def _commit_process_state_update(
        self,
        update: ProcessStateUpdate,
    ) -> None:
        state = self._transaction.committed_state
        if (
            not update.records
            and not update.abandoned_starts
            and not update.resolved_start_action_ids
            and (
                update.change_cursor is None or update.change_cursor == state.process_change_cursor
            )
        ):
            return
        async with self._input_lock:
            await self._transaction.update_process_state(
                update, emitted_at=self._determinism.time_unix_ms()
            )
            self._synchronize_background_process_handler(self._transaction.committed_state)
        if not self._disposing:
            try:
                await self._after_state_commit(start_new_actions=False)
            except Exception as error:
                try:
                    self._schedule_background_process_tasks()
                except Exception as scheduling_error:
                    error.add_note(
                        f"Failed to schedule background process tasks: {scheduling_error}"
                    )
                raise

    async def _commit_process_record(self, record: ProcessRecord) -> None:
        self._ensure_open()
        await self._commit_process_state_update(ProcessStateUpdate(records=[record]))

    async def _ensure_lifecycle_task(self, *, dispose: bool) -> asyncio.Task[None] | None:
        async with self._close_lock:
            if self._closed:
                if dispose and not self._disposing:
                    raise RuntimeError("Session Runtime is closed")
                return None
            if self._lifecycle_task is None:
                self._ensure_open()
            if dispose and not self._disposing:
                if self._transaction_teardown_started:
                    raise RuntimeError("Session Runtime is closed")
                self._disposing = True
            if self._lifecycle_task is None:
                loop = asyncio.get_running_loop()
                self._closing = True
                self._condition_waiter.notify_changed()
                self._scheduler.begin_close()
                # The task copies the caller's context, which may be another Session's Action.
                with self._log_ids(None):
                    self._lifecycle_task = loop.create_task(
                        self._close_owned_resources(),
                        name=f"harness-runtime-lifecycle:{self._transaction.committed_state.session_id}",
                    )
            return self._lifecycle_task

    async def _close_owned_resources(self) -> None:
        try:
            await self._stop_owned_resources()
        finally:
            self._closed = True
            self._lifecycle_task = None
            if self._sandbox_coordinator is not None:
                # Also after a failed step: a local Session reloads into a new Runtime over the
                # same sandbox, whose coordinator then listens for its losses.
                self._sandbox_coordinator.close()
                self._sandbox_coordinator = None
            self._result_delivery = None
            self._child_hold_delivery = None
            self._agent_executor.unbind_children()
            self._compaction.unbind()
            self._command_observer = None
            self._turn_scope = None

    async def _stop_owned_resources(self) -> None:
        if self._result_delivery is not None:
            await self._result_delivery.close()
        if self._child_hold_delivery is not None:
            await self._child_hold_delivery.close()
        # Closing for a continuation lets an announcement finish: the next run does not send it
        # again, so the Host's control plane would not read that Turn's events until its next
        # command. Disposing ends the Session, so it cancels them.
        if self._disposing:
            for announcement in list(self._own_turn_announcements):
                announcement.cancel()
        await asyncio.gather(*self._own_turn_announcements, return_exceptions=True)
        # App's calls past their limit whose clean-up still runs end before the Runtime closes
        # under them. Disposing ends the Session, so it cancels them again.
        if self._disposing:
            for unfinished in list(self._app_calls_unfinished):
                unfinished.cancel()
        await self._wait_for_unfinished_app_calls()
        # The stops of servers held for app's calls end first, as the next run does not know
        # what was held. Not cancelled, even when disposing: a Workflow would cancel a stop
        # activity that may have ended already. The Host's stop timeout bounds the wait.
        await asyncio.gather(*self._held_stdio_stops, return_exceptions=True)
        # The next run probes again: what a probe still listing hears back is not saved.
        await self._cancel_failed_source_probe()
        await self._cancel_background_process_tasks()
        await self._scheduler.close()
        await self._compaction.close()
        async with self._close_lock:
            dispose = self._disposing
            if not dispose:
                self._transaction_teardown_started = True
        primary_error = await self._dispose_background_processes() if dispose else None
        if dispose:
            async with self._close_lock:
                self._transaction_teardown_started = True
        close_error: BaseException | None = None
        try:
            async with self._advance_lock, self._input_lock:
                self._transaction.close()
            await self._capability_installation.close()
        except BaseException as error:
            close_error = error
        if primary_error is not None:
            if close_error is not None:
                primary_error.add_note(f"Runtime close also failed: {close_error}")
            raise primary_error
        if close_error is not None:
            raise close_error

    async def _cancel_background_process_tasks(self) -> None:
        background_tasks = [
            *(
                [self._supervisor_task]
                if self._supervisor_task is not None
                and self._supervisor_task is not asyncio.current_task()
                else []
            ),
            *(
                task
                for task in self._in_flight_notifications.values()
                if task is not asyncio.current_task()
            ),
        ]
        for task in background_tasks:
            task.cancel()
        if background_tasks:
            await asyncio.gather(*background_tasks, return_exceptions=True)
        self._supervisor_task = None
        self._in_flight_notifications.clear()

    def _supervisor_finished(self, task: asyncio.Task[None]) -> None:
        if self._supervisor_task is task:
            self._supervisor_task = None
        if task.cancelled():
            return
        error = task.exception()
        if error is not None:
            logger.error(
                "Background process supervisor failed",
                session_id=self._transaction.committed_state.session_id,
                error_type=type(error).__name__,
                exc_info=error,
            )

    def _notification_finished(
        self,
        notification_id: str,
        task: asyncio.Task[None],
    ) -> None:
        if self._in_flight_notifications.get(notification_id) is task:
            del self._in_flight_notifications[notification_id]
        self._condition_waiter.notify_changed()
        _consume_task_result(task)

    async def _publish_completion_delta(
        self,
        completion: CompletionEventState,
        delta: ModelCompletionDelta,
        *,
        live: bool = True,
    ) -> None:
        if self._closing or self._closed:
            return
        # A commit holds the input lock from its snapshot of the shown text until the call's
        # reservation is gone. A delta checks the reservation under it and takes its place in
        # the publication order before it lets go, so it is either in the snapshot and
        # published before the commit's completion, or dropped. The input lock is not held
        # while the delta is published, so a slow publisher does not hold up an interrupt.
        async with self._input_lock:
            if self._closing or self._closed:
                return
            if (
                completion.action_id
                not in self._transaction.committed_state.event_producer.completion_events
            ):
                # A commit ended the call, and its entries with it: a delta may not reopen them.
                return
            batch = build_completion_delta_batch(
                completion,
                delta,
                self._determinism.next().time_unix_ms,
                self._next_live_output_sequence,
            )
            self._next_live_output_sequence += 1
            if batch is None or not live:
                return
            await self._publication_lock.acquire()
        try:
            await self._event_publisher.publish(batch)
        except Exception as error:  # noqa: BLE001 - the committed events still carry the output.
            if completion.action_id != self._logged_live_output_failure:
                self._logged_live_output_failure = completion.action_id
                with suppress(Exception):
                    logger.warning(
                        "live_output_publication_failed",
                        session_id=self._transaction.committed_state.session_id,
                        turn_id=completion.turn_id,
                        action_id=completion.action_id,
                        error_type=type(error).__name__,
                    )
        finally:
            self._publication_lock.release()

    async def _publish_model_retry(
        self, action: core_protocol.LLMCallActionVariant, retry: ModelCallRetry | None
    ) -> None:
        turn_id = action.turn_id
        # A call with no Turn, such as a compaction between Turns, shows no retry.
        if turn_id is None or self._closing or self._closed:
            return
        # The same order as a completion delta: the call is checked, and the event takes its
        # place in the publication order, under the input lock a commit holds. So a retry
        # cannot outlive the Turn that ended its call: the Turn's end clears it in clients.
        async with self._input_lock:
            if self._closing or self._closed:
                return
            if not any(
                pending.action.action_id == action.action_id
                for pending in self._transaction.committed_state.pending_actions
            ):
                return
            batch = build_model_retry_batch(
                action_id=action.action_id,
                turn_id=turn_id,
                retry=retry,
                # Time only: next() would also draw a random seed, which a live update must not use.
                emitted_at=self._determinism.time_unix_ms(),
                sequence=self._next_live_output_sequence,
            )
            self._next_live_output_sequence += 1
            await self._publication_lock.acquire()
        try:
            await self._event_publisher.publish(batch)
        finally:
            self._publication_lock.release()

    async def _publish_tool_partial_result(
        self, action_id: str, partial: ProvidedToolInvocationSucceeded
    ) -> None:
        if self._closing or self._closed:
            return
        # The same order as a completion delta: the entry is checked, and the patch takes its place
        # in the publication order, under the input lock a commit holds. So a commit that completes
        # the entry either publishes after this patch or makes the check drop it.
        async with self._input_lock:
            if self._closing or self._closed:
                return
            opened = self._transaction.committed_state.event_producer.open_entries.get(action_id)
            if not isinstance(opened, OpenToolResultEntry):
                # The result committed and completed the entry: a late update may not reopen it.
                return
            batch = build_tool_partial_result_batch(
                entry_id=opened.entry_id,
                entry_index=opened.entry_index,
                partial=partial,
                # Time only: next() would also draw a random seed, which a live update must not use.
                emitted_at=self._determinism.time_unix_ms(),
                sequence=self._next_live_output_sequence,
            )
            self._next_live_output_sequence += 1
            await self._publication_lock.acquire()
        try:
            await self._event_publisher.publish(batch)
        finally:
            self._publication_lock.release()

    async def _publish_hook_notice(self, action_id: str, notice: HookNotice) -> None:
        if self._closing or self._closed:
            return
        async with self._input_lock, self._post_commit_lock:
            if self._closing or self._closed:
                return
            pending_action = next(
                (
                    pending.action
                    for pending in self._transaction.committed_state.pending_actions
                    if pending.action.action_id == action_id
                ),
                None,
            )
            if pending_action is None:
                return
            action_turn_id = getattr(pending_action, "turn_id", None)
            cancelled = await self._transaction.append_hook_notice(
                notice,
                emitted_at=self._determinism.time_unix_ms(),
                turn_id=action_turn_id if isinstance(action_turn_id, str) else None,
            )
        async with self._post_commit_lock:
            await self.retry_publications()
        if cancelled:
            raise asyncio.CancelledError

    def _model_change(
        self, config: CompletionConfig | None, switch_route: Callable[[], None] | None
    ) -> str | None:
        """The model a refresh's new completion route moves to, or `None` when it keeps it.

        Compares resolved configs, so a provider's default model counts as the model it names.
        """
        if switch_route is None or config is None or self._completion_config is None:
            return None
        if config.model == self._completion_config.model:
            return None
        return config.model

    def _prepare_completion_route(
        self,
        config: CompletionConfig | None,
        catalogue: CompletionCatalogueSnapshot | None,
        compaction: CompactionRoute | None,
    ) -> Callable[[], None] | None:
        """Build a refresh's new completion route, or `None` when it keeps the route.

        A Session opened without its completion config keeps the route its Host gave it.
        The route changes when the agent's model or the compaction route changes. The
        compaction route includes its catalogue: a refresh looks the compaction model up
        again, and Core adopts the window it gives, so its provider must too.
        """
        if config is None or self._completion_config is None:
            return None
        if config == self._completion_config and compaction == self._compaction_route:
            return None
        if not isinstance(self._route_executor, CompletionRouteExecutor):
            raise ValueError(
                "refresh cannot change AgentHarnessState completion on this Host; "
                "open a new Session to use another completion route"
            )
        return self._route_executor.prepare_completion_route(
            config, catalogue, compaction=compaction
        )

    def _ensure_open(self) -> None:
        if self._closing or self._closed or self._disposing:
            raise RuntimeError("Session Runtime is closed")

    def _log_process_supervision_error(
        self, session_id: str, error: BackgroundProcessOperationError
    ) -> None:
        # A stale cursor only restarts the listing from the beginning.
        if error.code == "invalid_cursor":
            return
        # Supervision restarts after every commit and retries with backoff, so emit one line
        # per error code until a reconciliation succeeds or nothing is left to supervise, even
        # when the codes alternate.
        if error.code in self._logged_process_supervision_errors:
            return
        self._logged_process_supervision_errors.add(error.code)
        # A lost or unavailable Sandbox orphans the processes immediately; non-retryable
        # bugs and retryable transport/sandbox failures both back off on retry.
        is_bug = not error.retryable and error.code not in {"sandbox_lost", "sandbox_unavailable"}
        emit = logger.error if is_bug else logger.warning
        # A diagnostic line never stops supervision from handling the error.
        with suppress(Exception):
            emit(
                "background_process_supervision_failed",
                session_id=session_id,
                error_code=error.code,
                retryable=error.retryable,
                error_type=type(error).__name__,
            )


def _endpoint_origin(config: CompletionConfig) -> str | None:
    """The origin of `config`'s endpoint, for logs (`shown_origin`)."""
    base_url = getattr(config, "base_url", None)
    return shown_origin(base_url) if isinstance(base_url, str) else None


def _cause_type(error: BaseException) -> str:
    """Name the error a commit error wraps, which says why the commit failed; else its own type."""

    cause = error.__cause__
    return type(cause if cause is not None else error).__name__


def _derived_turn_id(session_id: str, name: str) -> str:
    """A Turn id that every replay derives the same, from the Session and what starts the Turn."""

    return str(uuid5(session_uuid_namespace(session_id), name))


def _is_transient_notification_failure(
    failure: Exception | core_protocol.CommandRejection,
) -> bool:
    """Whether committing the same notification later can succeed.

    Transient: a full notification queue, which empties as the model reads it, and a journal
    that refused the save, such as a full disk. Permanent: a notification Core finds invalid,
    a state the journal cannot serialize, and any other error.
    """
    if isinstance(failure, core_protocol.QueueFullRejection):
        return True
    return isinstance(failure, RuntimeCommitError) and not isinstance(
        failure.__cause__, ValueError | TypeError
    )


def _notification_failure_log_fields(
    failure: Exception | core_protocol.CommandRejection,
) -> dict[str, object]:
    if isinstance(failure, Exception):
        # A commit error wraps the journal's own error, which is the one worth grouping.
        cause = failure.__cause__ if isinstance(failure, RuntimeCommitError) else None
        return {"error_type": type(cause or failure).__name__, "exc_info": failure}
    return {"rejection_code": failure.code, "error_type": type(failure).__name__}


def _consume_task_result(task: asyncio.Task[None]) -> None:
    if task.cancelled():
        return
    task.exception()


def _with_runtime_limits(
    config: core_protocol.HarnessConfig,
    limits: SessionIntakeLimits,
    program_policy: ProgramExecutionPolicy,
    wait_policy: ModelWaitPolicy,
    turn: core_protocol.TurnSettings,
) -> core_protocol.HarnessConfig:
    notifications = core_protocol.NotificationSettings(
        pending_count=limits.pending_commands,
        pending_bytes=limits.pending_bytes,
        recent_ids=limits.recent_results,
    )
    context = config.settings.context.model_copy(update={"notifications": notifications})
    programmatic = config.settings.tools.programmatic.model_copy(
        update={
            "max_elapsed_ms": program_policy.elapsed_budget_ms,
            "max_sleep_ms": program_policy.max_sleep_ms,
            "max_effects": program_policy.max_effects,
            "max_operations": program_policy.max_operations,
            "max_round_ms": program_policy.max_round_ms,
        }
    )
    tools = config.settings.tools.model_copy(
        update={
            "programmatic": programmatic,
            "max_wait_ms": wait_policy.max_timeout_ms,
            "model_wait": core_protocol.EnabledModelWait(),
        }
    )
    settings = config.settings.model_copy(
        update={
            "context": context,
            "tools": tools,
            "turn": turn,
        }
    )
    return config.model_copy(update={"settings": settings})


def _with_prompts(
    config: core_protocol.HarnessConfig, prompts: dict[str, JsonValue] | None
) -> core_protocol.HarnessConfig:
    settings = config.settings.model_copy(update={"prompts": prompts})
    return config.model_copy(update={"settings": settings})


def _with_action_id_namespace(
    config: core_protocol.HarnessConfig, id_epoch: str | None
) -> core_protocol.HarnessConfig:
    """Core sets its completion and compaction ids apart by the Session's id epoch."""
    return config.model_copy(update={"action_id_namespace": id_epoch})


def _with_model_facts_of(
    config: core_protocol.HarnessConfig, requested: core_protocol.HarnessConfig
) -> core_protocol.HarnessConfig:
    wanted = requested.settings.context
    context = config.settings.context.model_copy(
        update={
            "model_facts": wanted.model_facts,
            "compaction": wanted.compaction,
            "compaction_model_input_modalities": wanted.compaction_model_input_modalities,
            "compaction_model_window": wanted.compaction_model_window,
            "compaction_model_max_images": wanted.compaction_model_max_images,
        }
    )
    settings = config.settings.model_copy(
        update={"context": context, "route_instruction": requested.settings.route_instruction}
    )
    return config.model_copy(update={"settings": settings})


def _with_tool_settings(
    config: core_protocol.HarnessConfig, **updates: object
) -> core_protocol.HarnessConfig:
    tools = config.settings.tools.model_copy(update=updates)
    settings = config.settings.model_copy(update={"tools": tools})
    return config.model_copy(update={"settings": settings})


def _with_bash_timeout(
    config: core_protocol.HarnessConfig,
    bash_timeout: core_protocol.BashTimeoutSettings | None,
) -> core_protocol.HarnessConfig:
    return _with_tool_settings(config, bash_timeout=bash_timeout)


def _is_restored_mid_turn(state: RuntimeSessionState) -> bool:
    return (
        state.event_producer.active_turn is not None
        or state.pending_command is not None
        or bool(state.pending_actions)
    )


def _with_large_output_of(
    config: core_protocol.HarnessConfig, requested: core_protocol.HarnessConfig
) -> core_protocol.HarnessConfig:
    large_output: core_protocol.LargeOutputPolicy = requested.settings.tools.large_output
    if config.settings.tools.file_system.mode != "enabled":
        large_output = core_protocol.DisabledLargeOutputPolicy()
    return _with_tool_settings(config, large_output=large_output)


def _with_command_environment_of(
    config: core_protocol.HarnessConfig, requested: core_protocol.HarnessConfig
) -> core_protocol.HarnessConfig:
    current = config.settings.tools.command_environment
    wanted = requested.settings.tools.command_environment
    if (
        isinstance(current, core_protocol.DisabledCommandEnvironment)
        or isinstance(wanted, core_protocol.DisabledCommandEnvironment)
        or current == wanted
    ):
        return config
    return _with_tool_settings(config, command_environment=wanted)


def _journal_agent_types(
    state: RuntimeSessionState, requested: core_protocol.HarnessConfig
) -> list[core_protocol.AgentTypeDefinition]:
    """The agent types list the subagent configs `list_configs` and `spawn` read: those
    of the journal's active definition, which a restore keeps."""
    definition = state.agent_definitions.get(state.active_capability_revision)
    if definition is None:
        return requested.capabilities.agent_types
    return agent_type_definitions(definition.agent_config.subagents)


def _with_agent_types(
    config: core_protocol.HarnessConfig, agent_types: list[core_protocol.AgentTypeDefinition]
) -> core_protocol.HarnessConfig:
    capabilities = config.capabilities.model_copy(update={"agent_types": agent_types})
    return config.model_copy(update={"capabilities": capabilities})


def _with_tree_policy_of(
    config: core_protocol.HarnessConfig, requested: core_protocol.HarnessConfig
) -> core_protocol.HarnessConfig:
    update: dict[str, object] = {}
    current_subagents = config.settings.tools.subagents
    wanted_subagents = requested.settings.tools.subagents
    if isinstance(current_subagents, core_protocol.EnabledAgentTools) and isinstance(
        wanted_subagents, core_protocol.EnabledAgentTools
    ):
        update["subagents"] = current_subagents.model_copy(
            update={
                "idle_message_starts": wanted_subagents.idle_message_starts,
                "children_wake_idle_parent": wanted_subagents.children_wake_idle_parent,
                "concurrent_child_turn_limit": wanted_subagents.concurrent_child_turn_limit,
                "max_depth": wanted_subagents.max_depth,
                "current_depth": wanted_subagents.current_depth,
            }
        )
    current_processes = config.settings.tools.background_processes
    wanted_processes = requested.settings.tools.background_processes
    if isinstance(current_processes, core_protocol.EnabledBackgroundProcesses) and isinstance(
        wanted_processes, core_protocol.EnabledBackgroundProcesses
    ):
        update["background_processes"] = current_processes.model_copy(
            update={"ends_wake_idle_agent": wanted_processes.ends_wake_idle_agent}
        )
    if not update:
        return config
    tools = config.settings.tools.model_copy(update=update)
    return config.model_copy(
        update={"settings": config.settings.model_copy(update={"tools": tools})}
    )


def _builtins_not_served(
    saved: core_protocol.HarnessConfig,
    *,
    served: core_protocol.HarnessConfig,
) -> dict[str, tuple[str, object]]:
    """The built-in tool groups `saved` offers that the Host's `served` config does not.

    Keyed by the tools setting of each group: its name, then the `served` value that turns
    it off.
    """
    saved_tools = saved.settings.tools
    served_tools = served.settings.tools
    missing: dict[str, tuple[str, object]] = {}
    if saved_tools.file_system.mode == "enabled" and served_tools.file_system.mode != "enabled":
        missing["file_system"] = ("file tools", served_tools.file_system)
    if not isinstance(
        saved_tools.command_environment, core_protocol.DisabledCommandEnvironment
    ) and isinstance(served_tools.command_environment, core_protocol.DisabledCommandEnvironment):
        missing["command_environment"] = ("bash", served_tools.command_environment)
    if (
        saved_tools.background_processes.mode == "enabled"
        and served_tools.background_processes.mode != "enabled"
    ):
        missing["background_processes"] = (
            "background processes",
            served_tools.background_processes,
        )
    return missing


def _without_builtins_not_served(
    saved: core_protocol.HarnessConfig,
    *,
    served: core_protocol.HarnessConfig,
) -> core_protocol.HarnessConfig:
    """Turn off, as the Host's `served` config does, each built-in group it does not serve."""
    missing = _builtins_not_served(saved, served=served)
    if not missing:
        return saved
    update = {setting: value for setting, (_, value) in missing.items()}
    return saved.model_copy(
        update={
            "settings": saved.settings.model_copy(
                update={"tools": saved.settings.tools.model_copy(update=update)}
            )
        }
    )


def _unavailable_routes(
    prepared: Sequence[PreparedCapabilities], active_revision: int
) -> list[ActionExecutionRoute]:
    """The routes of the active revision bound to no handler in this build."""
    return [
        route
        for candidate in prepared
        if candidate.materialization.revision == active_revision
        for route in candidate.materialization.routes.values()
        if route.binding.id in candidate.bindings.unavailable
    ]


def _unavailable_tool_notices(
    prepared: Sequence[PreparedCapabilities], active_revision: int
) -> list[tuple[str, str, JsonValue]]:
    """One error notice per Tool of the active revision bound to no handler in this build."""
    return [
        (
            f"unavailable_on_build:tool:{route.tool.qualified_name}",
            f"Tool {route.tool.qualified_name!r} is not available on this build: its calls fail",
            {"reason": "unavailable_on_build", "tool": route.tool.qualified_name},
        )
        for route in _unavailable_routes(prepared, active_revision)
        if isinstance(route, ProvidedToolExecutionRoute)
    ]


def _unavailable_hooks(
    prepared: Sequence[PreparedCapabilities], active_revision: int
) -> list[HookExecutionRoute]:
    """The Hooks of the active revision bound to no handler in this build."""
    return [
        route
        for route in _unavailable_routes(prepared, active_revision)
        if isinstance(route, HookExecutionRoute)
    ]


def _dropped_hook_notice(route: HookExecutionRoute) -> tuple[str, str, JsonValue]:
    """The warning that a saved Hook this build lacks is skipped."""
    return (
        # Not the `unavailable_on_build:hook:` key of the error a lost Hook showed when it
        # failed closed: a Session that showed it still shows that its Hook is now skipped.
        f"dropped_on_build:hook:{route.hook_id}",
        f"Hook {route.hook_id!r} is not in this build: it is skipped",
        {"reason": "dropped_on_build", "hook": route.hook_id},
    )


def _unserved_builtin_notice(group: str) -> tuple[str, str, JsonValue]:
    return (
        f"unavailable_on_build:builtin:{group}",
        f"Built-in {group} not available on this build: turned off",
        {"reason": "unavailable_on_build", "builtin": group},
    )


def _with_migrated_builtins(
    restored: core_protocol.HarnessConfig,
    requested: core_protocol.HarnessConfig,
) -> core_protocol.HarnessConfig:
    """Adopt the requested built-in settings in state saved before they existed.

    Such state holds the legacy Core defaults: file tools on, skills only when configured, and
    programs and sleep on. It also kept the Host command environment below `full` access.
    """
    tools = restored.settings.tools
    if not (
        tools.file_system.mode == "enabled"
        and tools.skills.mode == "when_configured"
        and tools.programmatic.mode == "enabled"
        and tools.programmatic.sleep == "enabled"
    ):
        return restored
    wanted = requested.settings.tools
    programmatic = tools.programmatic.model_copy(
        update={"mode": wanted.programmatic.mode, "sleep": wanted.programmatic.sleep}
    )
    command_environment = tools.command_environment
    if isinstance(wanted.command_environment, core_protocol.DisabledCommandEnvironment):
        command_environment = wanted.command_environment
    migrated = tools.model_copy(
        update={
            "command_environment": command_environment,
            "file_system": wanted.file_system,
            "skills": wanted.skills,
            "programmatic": programmatic,
        }
    )
    return restored.model_copy(
        update={"settings": restored.settings.model_copy(update={"tools": migrated})}
    )


def _with_agent_tools(
    config: core_protocol.HarnessConfig, binding: AgentRuntimeBinding, *, wakes_idle: bool
) -> core_protocol.HarnessConfig:
    builtins = binding.definition.agent_config.builtins
    can_spawn = builtins.subagents and binding.policy.can_spawn(binding.topology.agent_path)
    # A child that cannot create children, because it is on the deepest allowed level or
    # turns subagents off, keeps messaging so it can still reach the rest of its tree. A
    # root that turns subagents off, or an agent without programs, has no agent tools.
    has_parent = binding.topology.parent_session_id is not None
    if not can_spawn and not (has_parent and builtins.programmatic_enabled):
        return config
    tools = config.settings.tools.model_copy(
        update={
            "subagents": core_protocol.EnabledAgentTools(
                operations=["list_configs", "list", "spawn", "send_message", "interrupt"]
                if can_spawn
                else ["send_message"],
                conversation_forking=True,
                idle_message_starts=binding.policy.idle_message_starts,
                # Core tells the model a child's result wakes it after its final answer, so
                # only when a child's input starts the idle parent
                # (`builtins.wake_idle_on_commands`).
                children_wake_idle_parent=wakes_idle,
                concurrent_child_turn_limit=binding.policy.concurrent_child_turn_limit,
                max_depth=binding.policy.max_depth,
                current_depth=agent_depth(binding.topology.agent_path),
            )
        }
    )
    return config.model_copy(
        update={"settings": config.settings.model_copy(update={"tools": tools})}
    )


def _with_subagent_tools(
    config: core_protocol.HarnessConfig, subagents: core_protocol.AgentToolFeature
) -> core_protocol.HarnessConfig:
    tools = config.settings.tools.model_copy(update={"subagents": subagents})
    return config.model_copy(
        update={"settings": config.settings.model_copy(update={"tools": tools})}
    )


def _with_session_tools(
    config: core_protocol.HarnessConfig, sessions: core_protocol.RuntimeToolFeature
) -> core_protocol.HarnessConfig:
    tools = config.settings.tools.model_copy(update={"sessions": sessions})
    return config.model_copy(
        update={"settings": config.settings.model_copy(update={"tools": tools})}
    )


def _with_background_process_mode(
    config: core_protocol.HarnessConfig,
    *,
    enabled: bool,
    ends_wake_idle_agent: bool,
) -> core_protocol.HarnessConfig:
    feature: core_protocol.BackgroundProcessFeature
    if enabled:
        # Core tells the model a process's end wakes it after its final answer, so only when
        # the tree policy lets a process's end start this idle agent's turn.
        feature = core_protocol.EnabledBackgroundProcesses(
            ends_wake_idle_agent=ends_wake_idle_agent
        )
    else:
        feature = core_protocol.DisabledRuntimeToolFeature()
    tools = config.settings.tools.model_copy(update={"background_processes": feature})
    settings = config.settings.model_copy(update={"tools": tools})
    return config.model_copy(update={"settings": settings})


def _started_turn_id(command: SessionCommand) -> str | None:
    if isinstance(command, StartTurnCommand):
        return command.turn_id
    if isinstance(command, SendMessageCommand | AgentMessageCommand):
        return command.new_turn_id
    return None


def _entered_turn_id(
    command: SessionCommand, context_entry: ContextOnlyEntry | None, active_turn_id: str | None
) -> str | None:
    """The Turn a command starts or steers; none for a notification, instructions, or context
    a stopping Session takes: they join whatever Turn Core runs, and start none. A context-only
    steer names the Turn whose model reads its context, which it does not extend."""

    if isinstance(command, NotificationCommand | InstructionsCommand):
        return None
    if isinstance(command, SendMessageCommand):
        if context_entry == "context":
            return None
        return command.new_turn_id if context_entry == "start" else active_turn_id
    assert not isinstance(command, AgentMessageCommand)
    return command.turn_id


def _traced_started_turn_id(command: SessionCommand) -> str | None:
    if (
        isinstance(command, StartTurnCommand | SendMessageCommand | AgentMessageCommand)
        and command.genai_trace_parent is not None
    ):
        return _started_turn_id(command)
    return None


def _genai_agent_terminal_observation(
    *,
    session_id: str,
    observation: core_protocol.Observation,
    operations: Mapping[str, GenAIAgentOperation],
    session_inputs: dict[str, JsonValue],
    tool_discovery_offered: Callable[[], bool],
) -> AgentOperationFinished | None:
    if isinstance(observation, core_protocol.TurnCompletedObservation):
        outcome = AgentOperationCompleted(
            output=observation.output,
            stop_reason=observation.stop_reason,
        )
    elif isinstance(observation, core_protocol.TurnFailedObservation):
        outcome = AgentOperationFailed(error=observation.error)
    elif isinstance(observation, core_protocol.TurnInterruptedObservation):
        outcome = AgentOperationInterrupted(reason=observation.reason)
    else:
        return None
    return AgentOperationFinished(
        session_id=session_id,
        turn_id=observation.turn_id,
        outcome=outcome,
        operation=operations.get(observation.turn_id),
        session_inputs=session_inputs,
        tool_discovery_offered=tool_discovery_offered(),
    )


def _not_run_tools(
    unrun_tool_calls: Mapping[str, ToolOperationNotRun],
    transitions: list[core_protocol.SessionTransition],
) -> list[ToolOperationNotRun]:
    """The not-run events of the tool calls Core settled without running them in these
    transitions, so a commit's calls are reported once, with its other events."""
    return [
        not_run
        for transition in transitions
        for observation in transition.observations
        if isinstance(
            observation,
            core_protocol.ToolResultCommittedObservation | core_protocol.ActionAbandonedObservation,
        )
        and (not_run := unrun_tool_calls.get(observation.action_id)) is not None
    ]


def _genai_core_tools_finished(
    state: RuntimeSessionState,
    transitions: list[core_protocol.SessionTransition],
) -> list[ToolOperationFinished]:
    """Build the Finished events of Core-executed tool calls that ended in these transitions.

    A call ends when Core reports `ToolExecutionFinished`, or is cancelled when
    its Turn ends first. The committed state still holds each operation that
    ended here; it is pruned at the next commit.
    """
    operations = state.genai_core_tool_operations
    if not operations:
        return []
    finished: list[ToolOperationFinished] = []
    emitted: set[tuple[str, str]] = set()
    for transition in transitions:
        for observation in transition.observations:
            outcome: ToolOperationCompleted | ToolOperationFailed | ToolOperationCancelled
            if isinstance(observation, core_protocol.ToolExecutionFinishedObservation):
                ended = [
                    operation
                    for operation in operations.values()
                    if operation.turn_id == observation.turn_id
                    and operation.call_id == observation.call_id
                ]
                outcome = (
                    ToolOperationCompleted(result=observation.result)
                    if isinstance(observation.result, core_protocol.ToolSuccessResult)
                    else ToolOperationFailed(result=observation.result)
                )
            elif isinstance(
                observation,
                core_protocol.TurnCompletedObservation
                | core_protocol.TurnFailedObservation
                | core_protocol.TurnInterruptedObservation,
            ):
                ended = [
                    operation
                    for operation in operations.values()
                    if operation.turn_id == observation.turn_id
                ]
                outcome = ToolOperationCancelled()
            else:
                continue
            for operation in ended:
                key = (operation.turn_id, operation.call_id)
                if key in emitted or operation.finished_at_unix_ms is None:
                    continue
                emitted.add(key)
                finished.append(_genai_core_tool_finished(operation, outcome))
    return finished


def _genai_core_tool_finished(
    operation: GenAICoreToolOperation,
    outcome: ToolOperationCompleted | ToolOperationFailed | ToolOperationCancelled,
) -> ToolOperationFinished:
    assert operation.finished_at_unix_ms is not None
    return ToolOperationFinished(
        # Core executes the call itself, so no Action exists; the call id stands in.
        action_id=operation.call_id,
        turn_id=operation.turn_id,
        call_id=operation.call_id,
        tool_name=operation.tool_name,
        category="runtime_builtin",
        duration_seconds=max(
            0, operation.finished_at_unix_ms - operation.operation.started_at_unix_ms
        )
        / 1000,
        outcome=outcome,
        operation=operation.operation,
        executed_by_core=True,
    )


def _session_command_to_core_events(
    command: SessionCommand,
    *,
    context_entry: ContextOnlyEntry | None = None,
    turn_id: str | None = None,
) -> list[core_protocol.Event]:
    if context_entry == "context":
        assert isinstance(command, SendMessageCommand | SteerTurnCommand) and command.context_only
        # Joins the model context only: it starts no Turn and extends none.
        return _context_message_events(command.model_context_messages)
    if context_entry in ("start", "steer"):
        assert isinstance(command, SendMessageCommand) and command.context_only
        assert turn_id is not None
        # The app's context is the Turn's input. Context the host or a capability adds comes
        # before it, as its own messages; a `pre_agent_turn` Hook reads both, in that order,
        # and replaces neither.
        return [
            *_context_message_events(command.host_context_messages),
            core_protocol.ContextInputEvent(
                turn_id=turn_id,
                mode="queue" if context_entry == "start" else "steer",
                content=[
                    block for context in command.context_messages for block in context.content
                ],
            ),
        ]
    if isinstance(command, StartTurnCommand | SteerTurnCommand):
        assert command.content is not None
        # Each context message stays its own message; the completion request shows it to
        # the model with the user message it came with.
        return [
            *_context_message_events(command.model_context_messages),
            core_protocol.UserMessageEvent(
                turn_id=command.turn_id,
                content=command.content,
                mode="queue" if isinstance(command, StartTurnCommand) else "steer",
                output_type=(
                    _core_output_type(command.output_type)
                    if command.output_type is not None
                    else None
                ),
            ),
        ]
    if isinstance(command, InterruptTurnCommand):
        return [
            core_protocol.InterruptEvent(
                expected_turn_id=command.turn_id,
                reason=command.reason,
            )
        ]
    if isinstance(command, NotificationCommand):
        return [core_protocol.NotificationEvent(notification=command.notification)]
    if isinstance(command, InstructionsCommand):
        return [command.change]
    raise AssertionError(f"unsupported Session command: {command!r}")


def _context_message_events(
    context_messages: list[ContextMessage],
) -> list[core_protocol.Event]:
    return [
        core_protocol.ContextMessageEvent(content=context.content) for context in context_messages
    ]


def _with_host_context(
    command: SessionCommand,
    context_messages: list[ContextMessage],
) -> SessionCommand:
    if not context_messages or not isinstance(
        command, StartTurnCommand | SteerTurnCommand | SendMessageCommand
    ):
        return command
    return command.model_copy(
        update={"host_context_messages": [*context_messages, *command.host_context_messages]}
    )


def _build_public_user_message(
    command: SessionCommand, context_entry: ContextOnlyEntry | None
) -> PublicUserMessage | PublicContextInput | None:
    if isinstance(command, SendMessageCommand) and context_entry == "start":
        # Context sent alone that starts a Turn is the reason the Turn runs; the host's is not.
        return PublicContextInput(
            turn_id=command.new_turn_id,
            context=command.context_messages,
            host_context_messages=command.host_context_messages,
        )
    if not isinstance(command, StartTurnCommand | SteerTurnCommand) or command.content is None:
        return None
    return PublicUserMessage(
        turn_id=command.turn_id,
        entry_id=command.message_entry_id,
        content=command.content,
        command_id=command.idempotency_key,
        entry_content=command.message_entry_content,
        entry_annotations=command.message_entry_annotations,
        context_messages=command.model_context_messages,
    )


def _known_mcp_listings(
    materialization: SessionMaterialization,
    recovered: Mapping[str, McpSourceListing],
) -> dict[str, McpSourceListing]:
    """The MCP listings an install that lists nothing again takes: the recovered ones, else
    those of `materialization`. A source not heard back from keeps the notice saying why it
    failed."""

    return known_mcp_listings(
        [
            snapshot
            for snapshot in materialization.source_snapshots
            if isinstance(snapshot, McpSourceSnapshot | FailedMcpSourceSnapshot)
        ],
        recovered,
        materialization.source_notices,
    )


def _known_connector_listing(
    materialization: SessionMaterialization,
    recovered: MistralConnectorHostListing | None,
) -> MistralConnectorListing | None:
    """The connector listing a retry installs: the recovered one, else the one already known."""

    if recovered is not None:
        return recovered
    snapshot = connector_snapshot(materialization)
    return None if snapshot is None else saved_connector_listing(snapshot)


@dataclass(frozen=True, slots=True)
class _CatalogRefresh:
    """What `SessionRuntime._refresh_from_host` did, and the stdio sources whose processes
    its caller stops once its own post-commit work is done."""

    outcome: CapabilityRefreshOutcome
    replaced_stdio_sources: list[McpStdioSourceConfiguration] = field(default_factory=list)


def _same_catalog(candidate: SessionMaterialization, active: SessionMaterialization) -> bool:
    """Whether `candidate` holds what `active` holds, apart from its revision number."""

    return candidate.model_copy(update={"revision": active.revision}) == active


def _replaced_stdio_sources(
    previous: SessionMaterialization | None, current: SessionMaterialization
) -> list[McpStdioSourceConfiguration]:
    """The stdio sources a refresh removed, or whose process it changed.

    A change to what the process does not run (tool selection, timeouts, name) keeps it.
    """
    if previous is None:
        return []
    return _replaced_stdio_sources_of(previous.stdio_sources(), current)


def _replaced_stdio_sources_of(
    sources: list[McpStdioSourceConfiguration], current: SessionMaterialization | None
) -> list[McpStdioSourceConfiguration]:
    """The `sources` whose process `current` does not run."""
    if current is None:
        return sources
    kept = {(source.id, source.process_key) for source in current.stdio_sources()}
    return [source for source in sources if (source.id, source.process_key) not in kept]


def _log_recovery_dropped(session_id: str, reason: str) -> None:
    """Log that what a probe found recovered is not installed; the next probe lists again."""
    with suppress(Exception):
        logger.info("failed_source_recovery_dropped", session_id=session_id, reason=reason)


class _RecoveredListing(NamedTuple):
    """What a probe heard back from the failed sources of the catalog at `revision`."""

    revision: int
    sources: ListedSources


class _FailedSourcesDecision(NamedTuple):
    """How many failed-source retries decided to probe or skip, and the Turn start of the last."""

    decisions: int
    turn_id: str | None


def _turn_starts_to_skip_after(failed_probes: int) -> int:
    """Turn starts to skip before the next probe, after this many failed probes in a row."""

    if failed_probes <= _FAILED_SOURCE_EAGER_PROBES:
        return 0
    gap = 2 ** (failed_probes - _FAILED_SOURCE_EAGER_PROBES)
    return min(gap, _FAILED_SOURCE_PROBE_GAP_CAP) - 1


def _may_start_turn(
    command: SessionCommand, agents: AgentRuntimeBinding | None, *, wakes_idle: bool
) -> bool:
    """Whether this command may start a Turn when none is active.

    Agent input starts a Turn only in some cases: a parent's task or message, and a child's
    message, result or Session end under the tree's flags. For a child's Session end this may
    over-report: an idle child's end starts nothing, and admission decides.
    """

    if isinstance(command, SendMessageCommand | StartTurnCommand):
        # Context alone starts a Turn too, unless a Hook or a stop takes it as model context.
        return True
    if isinstance(command, AgentMessageCommand):
        return agents is not None and agent_input_can_start_turn(
            command.message, agents, wakes_idle=wakes_idle
        )
    return False


def _is_refused_at_stop(command: SessionCommand, agents: AgentRuntimeBinding | None) -> bool:
    """Whether a closed message intake refuses this command; see ``close_message_intake``.

    A child's input that would wake this agent is not refused: admission keeps it as
    pending, so the child's result is not lost while its parent stops.
    """

    if isinstance(command, AgentMessageCommand):
        return agents is not None and agent_input_refused_at_stop(command.message, agents)
    if isinstance(command, SendMessageCommand | SteerTurnCommand) and command.context_only:
        # Taken as model context only, as a Hook's context during the stop must be.
        return False
    return isinstance(
        command, SteerTurnCommand | InstructionsCommand | SendMessageCommand | StartTurnCommand
    )


def _session_stopping_rejection(command: SessionCommand) -> SessionCommandRejected:
    if isinstance(command, AgentMessageCommand):
        # The sending agent's model reads this as a tool error.
        error = core_protocol.ProtocolError(
            code="subagent_unavailable",
            message="The recipient Session is stopping",
            retryable=False,
        )
    else:
        error = core_protocol.ProtocolError(
            code=SESSION_STOPPING_CODE,
            message="The Session is stopping and takes no new message",
            retryable=False,
        )
    if isinstance(command, StartTurnCommand | SteerTurnCommand):
        turn_id: str | None = command.turn_id
    elif isinstance(command, AgentMessageCommand):
        # The Turn the message would have started, as the Host names it when it refuses first.
        turn_id = command.new_turn_id
    else:
        turn_id = None
    return SessionCommandRejected(
        turn_id=turn_id,
        rejection=core_protocol.InvalidCommandRejection(error=error),
    )


def _get_command_receipt_key(
    command: SessionCommand,
    *,
    retention: CommandReceiptRetention,
) -> str | None:
    if isinstance(command, AgentMessageCommand):
        return str(command.message.message_id)
    if isinstance(command, NotificationCommand):
        return f"notification:{command.notification.id}"
    if isinstance(command, InterruptTurnCommand) and retention == CommandReceiptRetention.RECENT:
        return None
    if isinstance(command, SendMessageCommand):
        if command.idempotency_key is None:
            return None
        # Keeps message keys apart from Turn start and steer keys, which
        # default to the raw message entry id.
        return f"send_message:{command.idempotency_key}"
    if isinstance(command, InstructionsCommand):
        if command.idempotency_key is None:
            return None
        return f"instructions:{command.idempotency_key}"
    if command.idempotency_key is not None:
        return command.idempotency_key
    if isinstance(command, StartTurnCommand):
        return command.turn_id
    return None


def _command_api(command: SessionCommand) -> HarnessCommandApi | None:
    """Name the Harness API call a command answers; a notification is no call."""
    match command:
        case StartTurnCommand():
            return "turn_start"
        case SendMessageCommand() | AgentMessageCommand():
            return "message_send"
        case SteerTurnCommand():
            return "turn_steer"
        case InterruptTurnCommand(cause=None):
            return "turn_interrupt"
        case InterruptTurnCommand(cause="lifetime_limit" | "idle_limit"):
            # The Session's own limit ends the Turn; no client called.
            return None
        case InterruptTurnCommand():
            # Any other cause is the client cancelling the Session.
            return "cancel"
        case InstructionsCommand(change=core_protocol.InstructionsUpsertEvent()):
            return "instructions_upsert"
        case InstructionsCommand():
            return "instructions_delete"
        case NotificationCommand():
            return None


def _command_turn_id(command: SessionCommand) -> str | None:
    if isinstance(command, StartTurnCommand | SteerTurnCommand | InterruptTurnCommand):
        return command.turn_id
    return None


def _is_replayed(result: SessionCommandResult) -> bool:
    return isinstance(result, SessionCommandAccepted | AgentMessageAccepted) and result.replayed


def _elapsed_seconds(started_at_unix_ms: int, finished_at_unix_ms: int) -> float:
    return max(0, finished_at_unix_ms - started_at_unix_ms) / 1000


def _turn_not_active_rejection(turn_id: str, active_turn_id: str | None) -> SessionCommandRejected:
    return SessionCommandRejected(
        turn_id=turn_id,
        rejection=core_protocol.InvalidCommandRejection(
            error=core_protocol.ProtocolError(
                code=TURN_NOT_ACTIVE_CODE,
                message=(
                    f"Expected active Turn {turn_id!r} is stale; "
                    f"the active Turn is {active_turn_id!r}"
                ),
                retryable=False,
            )
        ),
    )


def _core_output_type(output_type: OutputType) -> core_protocol.OutputType:
    return core_protocol.OutputType(name=output_type.name, json_schema=output_type.json_schema)


def _build_intake_rejection(
    command: SessionCommand, error: SessionCommandQueueFullError
) -> core_protocol.InvalidCommandRejection | core_protocol.QueueFullRejection:
    """Refuse a command the pending intake cannot take.

    Input from another agent reaches the sending agent's model as a tool error, so one that
    could never fit is refused for good, with the reason. Client commands keep the queue-full
    refusal their hosts already handle.
    """
    if isinstance(error, SessionCommandTooLargeError) and isinstance(command, AgentMessageCommand):
        return _too_large_rejection()
    return core_protocol.QueueFullRejection()


def _too_large_rejection() -> core_protocol.InvalidCommandRejection:
    return core_protocol.InvalidCommandRejection(
        error=core_protocol.ProtocolError(
            code=_MESSAGE_TOO_LARGE_CODE,
            message="The message is larger than the recipient Session can take; send a smaller one",
            retryable=False,
        )
    )


def _build_replayed_command_result(result: SessionCommandResult) -> SessionCommandResult:
    if isinstance(result, SessionCommandAccepted | AgentMessageAccepted):
        return result.model_copy(update={"replayed": True}, deep=True)
    return result.model_copy(deep=True)


def _never_a_cancellation(_error: Exception) -> bool:
    return False


def _coroutine_is_closing() -> bool:
    """Whether the `finally` that calls this runs because its coroutine is closed, not cancelled.

    The garbage collector closes a coroutine whose loop was dropped, during whatever runs then. A
    closed coroutine cannot wait, and what it schedules through the running loop (a timer, a task)
    lands on the loop running then. On a Workflow's loop, such a timer is a command of another
    Workflow run.
    """
    return isinstance(sys.exception(), GeneratorExit)


async def _cancel_task[T](task: asyncio.Task[T] | None) -> None:
    if task is None or task.done():
        return
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


def _require_completed_turn(result: TurnRunResult) -> list[core_protocol.ContentBlock]:
    if isinstance(result, TurnCompleted):
        return result.output
    if isinstance(result, TurnFailed):
        raise HarnessCompletionFailedError(result.error)
    if isinstance(result, TurnInterrupted):
        raise HarnessInterruptedError(result.reason)
    raise RuntimeError("run-to-terminal policy requested continuation")


def _agent_result_request(
    binding: AgentRuntimeBinding,
    state: RuntimeSessionState,
    turn_id: str,
    *,
    unfinished: FailedTermination | CancelledTermination | None = None,
) -> SendAgentResultRequest:
    """Build the parent's result for one Turn: its outcome, or `unfinished` if it has none."""

    assert binding.topology.parent_session_id is not None
    outcome = state.terminal_turns.get(turn_id)
    termination: Termination
    if outcome is None:
        assert unfinished is not None, "A Turn without an outcome needs a termination"
        termination = unfinished
    else:
        termination = build_turn_termination(outcome)
    return SendAgentResultRequest(
        sender_session_id=binding.topology.session_id,
        recipient_session_id=binding.topology.parent_session_id,
        command_id=uuid5(binding.topology.session_id, f"result:{turn_id}"),
        source_turn_id=turn_id,
        termination=termination,
        parent_interruption_id=outcome.parent_interruption_id
        if isinstance(outcome, InterruptedRuntimeTurn)
        else None,
    )


__all__ = ["RefreshTurnActiveError", "SessionRuntime"]


def _compaction_failure_reason(
    error: core_protocol.ProtocolError,
) -> Literal["tool_call", "empty_summary"] | None:
    """Map a Core summary rejection to the Vibe CLI's `compaction_failed` reason.

    Core reports every summary-content rejection as `invalid_compaction_summary` with
    no details, so the reason is read from Core's fixed message, as the local harness
    projection (`_compaction_failure_reason`) does. Other codes have no such reason.
    """
    if error.code != "invalid_compaction_summary":
        return None
    if "tool call" in error.message.lower():
        return "tool_call"
    return "empty_summary"
