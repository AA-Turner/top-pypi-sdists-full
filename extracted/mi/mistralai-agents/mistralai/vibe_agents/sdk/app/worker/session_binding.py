"""Agents SDK product binding for Workflow-hosted Harness Sessions.

The decorated Workflow owns Vibe Agents inputs, signals, continuation, and
legacy event envelopes. ``WorkflowSessionHost`` owns Session execution.
"""

import asyncio
import contextlib
import functools
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass, replace
from datetime import timedelta
from types import MappingProxyType
from typing import Annotated, ClassVar, Final, Literal, assert_never
from uuid import UUID, uuid4

import temporalio.exceptions
import temporalio.workflow
from pydantic import Field, JsonValue, ValidationError
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.extra.workflows.encoding.payload_compressor import compressor_from_config
from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.app_server.session.models.common import EncryptedValue, HistoryEntryId
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.agents.admission import agent_input_refused_at_stop
from mistralai.vibe.harness.runtime.agents.commands import SESSION_FAILED_ERROR_CODE, session_end_message
from mistralai.vibe.harness.runtime.agents.control_plane import SendCommandRequest, SessionControlPlaneError
from mistralai.vibe.harness.runtime.agents.execution import AgentRuntimeBinding
from mistralai.vibe.harness.runtime.agents.models import (
    AgentTopology,
    ChildLineage,
    RootSandboxReference,
    StartSessionRequest,
)
from mistralai.vibe.harness.runtime.agents.policy import SubagentPolicy
from mistralai.vibe.harness.runtime.capabilities import CapabilitySourceSnapshot, MistralConnectorNotFoundError
from mistralai.vibe.harness.runtime.completion.config import parse_completion_config, serialize_completion_config
from mistralai.vibe.harness.runtime.completion.route_catalogue import catalogue_lookups_enabled
from mistralai.vibe.harness.runtime.configuration import agent_bash_max_timeout, agent_bash_timeout
from mistralai.vibe.harness.runtime.content import to_core_content, to_session_content
from mistralai.vibe.harness.runtime.errors import (
    HarnessCommandRejectedError,
    HarnessCompletionFailedError,
    ToolNameCollisionError,
    UnboundCapabilityRouteError,
    exception_chain,
)
from mistralai.vibe.harness.runtime.genai import GenAIAgentIdentity, GenAIRootTraceParent
from mistralai.vibe.harness.runtime.hosts.completion_notices import CompletionNoticePolicy
from mistralai.vibe.harness.runtime.hosts.local import LocalDeterminismSource
from mistralai.vibe.harness.runtime.hosts.local.conditions import AsyncioSessionConditionWaiter
from mistralai.vibe.harness.runtime.hosts.workflows import (
    EncryptedSessionV1HarnessEventPublisher,
    SessionV1HarnessEventPublisher,
    TemporalWorkflowConditionWaiter,
    WorkflowCapabilityCallbackPort,
    WorkflowCatalogueActivityRequest,
    WorkflowCatalogueActivityResult,
    WorkflowConditionWaiter,
    WorkflowDeterminismSource,
    WorkflowHostedSession,
    WorkflowSandboxExecution,
    WorkflowSessionHost,
    completion_catalogue,
)
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import seal_activity_payloads
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import (
    WorkflowHarnessDefinition,
)
from mistralai.vibe.harness.runtime.hosts.workflows.sandbox_activities import require_workflow_bash_max_timeout
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.observability import (
    CompletionObservationContext,
    ObservationContext,
    fan_out,
    observation_context_factory,
)
from mistralai.vibe.harness.runtime.sandbox import (
    DEFAULT_WORKSPACE,
    NoSandboxDefinition,
    SandboxCoordinator,
    SandboxDurability,
    SandboxProvisioningError,
    SandboxResource,
)
from mistralai.vibe.harness.runtime.session.active_turn import (
    ActiveTurnCommandAdmission,
    determine_active_turn_command_admission,
)
from mistralai.vibe.harness.runtime.session.callbacks import public_callback_id
from mistralai.vibe.harness.runtime.session.commands import (
    OUTPUT_TYPE_MISMATCH_CODE,
    TURN_NOT_ACTIVE_CODE,
    AgentMessageAccepted,
    AgentMessageCommand,
    ContextMessage,
    InstructionsCommand,
    InterruptTurnCommand,
    SendMessageCommand,
    SessionCommandAccepted,
    SessionCommandRejected,
    SessionCommandResult,
    StartTurnCommand,
    SteerTurnCommand,
)
from mistralai.vibe.harness.runtime.session.conditions import SessionConditionWaiter
from mistralai.vibe.harness.runtime.session.continuation import SessionContinuation
from mistralai.vibe.harness.runtime.session.events.publisher import SessionEventPublisher
from mistralai.vibe.harness.runtime.session.initial_turn import (
    InitialTurnRefusalReason,
    InitialTurnRefusedError,
    raise_if_initial_turn_refused,
)
from mistralai.vibe.harness.runtime.session.instructions import build_instructions_command
from mistralai.vibe.harness.runtime.session.intake import (
    DEFAULT_SESSION_INTAKE_LIMITS,
    PendingSessionCommand,
    SessionCommandQueueFullError,
    SessionIntakeLimits,
    pending_command_bytes,
)
from mistralai.vibe.harness.runtime.session.model_wait import DEFAULT_MODEL_WAIT_POLICY, ModelWaitPolicy
from mistralai.vibe.harness.runtime.session.programs import DEFAULT_PROGRAM_EXECUTION_POLICY, ProgramExecutionPolicy
from mistralai.vibe.harness.runtime.session.runtime import SessionRuntime
from mistralai.vibe.harness.runtime.session.state import RuntimeSessionState
from mistralai.vibe.harness.runtime.session.turn_policy import DEFAULT_TURN_EXECUTION_POLICY, TurnExecutionPolicy
from mistralai.vibe.harness.runtime.session.turns import TurnCompleted, TurnFailed, TurnRunResult
from mistralai.vibe.harness.session_values import CancelledTermination, OutputType, ProtocolError
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.errors import AgentProjectError
from mistralai.vibe_agents.sdk.app.worker import (
    active_turn,
    activities,
    child_definition,
    continuation,
    events,
    inbound_handlers,
    lifecycle,
    message_receipts,
    model_clients,
    revival,
    runtime_metrics,
    sandbox_access,
    sandbox_progress,
    session_caller,
    session_limits,
    session_settings,
    shared_worker_caller,
    start_input,
    startup_progress,
    usage_telemetry,
    user_org_tier,
)
from mistralai.vibe_agents.sdk.app.worker import callbacks as worker_callbacks
from mistralai.vibe_agents.sdk.app.worker import content_encryption as worker_content_encryption
from mistralai.vibe_agents.sdk.app.worker import control_plane as worker_control_plane
from mistralai.vibe_agents.sdk.app.worker import observability as turn_observability
from mistralai.vibe_agents.sdk.app.worker import session_inbounds as worker_session_inbounds
from mistralai.vibe_agents.sdk.app.worker import skills as worker_skills
from mistralai.vibe_agents.sdk.app.worker.command_admission import (
    COMMAND_UPDATE_REFUSED_ERROR_TYPE,
    closed_intake_reason,
    command_update_refused,
    is_session_stopping_refusal,
)
from mistralai.vibe_agents.sdk.app.worker.command_admission import (
    WorkflowPhase as _WorkflowPhase,
)
from mistralai.vibe_agents.sdk.app.worker.inbound_ledger import (
    DropEvent,
    InboundLedger,
    after_handler,
    after_refusal,
)
from mistralai.vibe_agents.sdk.app.worker.instructions_admission import admit_instructions
from mistralai.vibe_agents.sdk.app.worker.sandbox_lifecycle import SandboxLifecycleFactory
from mistralai.vibe_agents.sdk.app.worker.session_bootstrap import SessionBootstrap
from mistralai.vibe_agents.sdk.app.worker.session_failure import (
    INVALID_SHARED_WORKER_AGENT_ERROR_TYPE,
    ROOT_SANDBOX_NOT_LENDABLE_ERROR_TYPE,
    SessionCleanupFailedError,
    SessionFailure,
    classify_session_failure,
)
from mistralai.vibe_agents.sdk.assembly import assemble, sandbox_skills, shared_worker
from mistralai.vibe_agents.sdk.assembly import sandbox as sandbox_assembly
from mistralai.vibe_agents.sdk.assembly import session_inputs as session_input_assembly
from mistralai.vibe_agents.sdk.assembly import subagents as subagent_assembly
from mistralai.vibe_agents.sdk.assembly.stateful import SavedStateTooLargeError, StateMap
from mistralai.vibe_agents.sdk.authoring import agent as sdk_agent
from mistralai.vibe_agents.sdk.authoring import contracts
from mistralai.vibe_agents.sdk.authoring.channels.inbound import freeze_registry
from mistralai.vibe_agents.sdk.authoring.errors import (
    CodedSessionFailureError,
    SdkError,
    SessionDecryptionError,
    UnsupportedAgentFeatureError,
)
from mistralai.vibe_agents.sdk.content_encryption import worker_content_key
from mistralai.vibe_agents.sdk.sandbox.koyeb import open_borrowed_koyeb_sandbox
from mistralai.vibe_agents.sdk.sandbox.managed import managed_files_roots, managed_sandbox_delete_failure_kind
from mistralai.vibe_agents.sdk.sandbox.metrics import SandboxKind, SandboxReplacementReason
from mistralai.vibe_agents.sdk.sandbox.proxy_lifecycle import SandboxProxyIdentity
from mistralai.vibe_agents.sdk.sandbox.refusal import cause_chain, sandbox_create_refusal_error
from mistralai.vibe_agents.sdk.transport import telemetry
from mistralai.vibe_agents.session_workflow import session_v1_wire
from mistralai.vibe_agents.session_workflow.agent_settings import (
    changed_settings,
    settings_refusal_reasons,
    settings_the_agent_refuses,
)
from mistralai.vibe_agents.session_workflow.command_ids import instructions_command_id, message_command_id
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, InboundSessionStart, inbound_event_key
from mistralai.vibe_agents.session_workflow.initial_turn import build_start_input_turn_command
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    AddSessionInboundResult,
    ChannelRefusal,
    ChannelRefusalCode,
    RemoveSessionInboundInput,
    RemoveSessionInboundResult,
    StoredSessionInbound,
    WorkerSessionInbound,
    WorkflowChannelRefusalCode,
)
from mistralai.vibe_agents.session_workflow.update_inputs import (
    DeleteInstructionsInput,
    InstructionsUpdateInput,
    MessageUpdateInput,
    SendMessageInput,
    StartTurnInput,
    SteerTurnInput,
    UpsertInstructionsInput,
    _ContextOrMessageUpdateInput,
)
from mistralai.vibe_agents.session_workflow.user_message import read_user_message
from mistralai.workflows.core.config.config import config as workflow_config
from mistralai.workflows.core.temporal.payload_codec import MistralWorkflowsPayloadCodec

from .. import config

logger = get_logger(__name__)

_AGENT_WORKFLOW_TAG = "agents"
_SANDBOX_METRICS = runtime_metrics.WorkerSandboxMetrics()


def _sandbox_replacement_metric(
    sandbox: SandboxKind | None,
) -> Callable[[SandboxReplacementReason], None] | None:
    if sandbox is None:
        return None
    return lambda reason: runtime_metrics.record_sandbox_replacement(sandbox=sandbox, reason=reason)


_MAX_CARRIED_COMMAND_IDS = 1000
# The key of the inbound handlers' session state (``ctx.state``) among the Session's saved values.
_INBOUND_STATE_KEY = "agents_sdk.channels.inbound_state"
# How long a handler's prompt whose receipt row does not publish is sent again, while later events wait, and how
# long between two tries.
_INBOUND_RECEIPT_RETRY_LIMIT = inbound_handlers.INBOUND_HANDLER_TIMEOUT
_INBOUND_RECEIPT_RETRY_DELAY = timedelta(seconds=1)
# How many times a handler's prompt waits out a busy Session, each for up to ``SEND_MESSAGE_BUSY_WAIT_SECONDS``, before
# the Update fails with ``session_busy``: it then frees the Session's next events, and the router delivers it again.
_INBOUND_BUSY_ROUNDS = 2
# How long a Session the router started for an event its handler dropped waits before it ends.
_FIRST_DROP_GRACE = timedelta(seconds=1)
_LIMIT_STOP_REASONS: dict[wire.SessionLimitCause, str] = {
    wire.SessionLimitCause.LIFETIME_LIMIT: "The Session reached its maximum lifetime",
    wire.SessionLimitCause.IDLE_LIMIT: "The Session was idle for too long",
}


def _output_type_refusal(result: SessionCommandResult) -> tuple[str, str] | None:
    """The code and words of the Runtime's refusal of a Turn format, or None for any other answer."""
    if not isinstance(result, SessionCommandRejected):
        return None
    rejection = result.rejection
    if not isinstance(rejection, core_protocol.InvalidCommandRejection):
        return None
    if rejection.error.code == OUTPUT_TYPE_MISMATCH_CODE:
        return rejection.error.code, rejection.error.message
    return None


def _initial_message_too_large(limit: int) -> str:
    return f"The initial message exceeds the Session's command intake budget of {limit} bytes"


def _limit_cause(command: wire.SystemCommand) -> wire.SessionLimitCause | None:
    """Return the Session limit a stop names, ignoring causes this worker does not know."""
    if command.action != "stop" or command.cause is None:
        return None
    try:
        return wire.SessionLimitCause(command.cause)
    except ValueError:
        return None


def _interrupt_cause(command: wire.SystemCommand) -> str | None:
    """Return the cause a command gives the Turn it interrupts.

    A stop ends the session, so its Turn reads "cancelled", or the Session limit the stop names.
    """
    if command.action != "stop":
        return None
    return _limit_cause(command) or "cancelled"


AdmittedWorkflowMessage = continuation.AdmittedWorkflowMessage
CommandPublication = continuation.CommandPublication
MessageCommandPublication = continuation.MessageCommandPublication
UserMessagePublication = continuation.UserMessagePublication
ScopedInterruptPublication = continuation.ScopedInterruptPublication
UnscopedInterruptPublication = continuation.UnscopedInterruptPublication
WorkflowContinuationState = continuation.WorkflowContinuationState
WorkflowPublicationState = continuation.WorkflowPublicationState


class _WorkflowRuntimeStateSink:
    """Retain every committed Runtime state for the next Continue-As-New run."""

    def __init__(self, restored_state: RuntimeSessionState | None) -> None:
        self._state = restored_state

    def commit(self, state: RuntimeSessionState) -> None:
        self._state = state

    def latest_or(self, state: RuntimeSessionState) -> RuntimeSessionState:
        return self._state if self._state is not None else state


class SessionInputsUnresolvedError(CodedSessionFailureError, ValueError):
    """The deployed Agent declares Session inputs this Session was never given."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code=wire.SessionStartFailureCode.SESSION_INPUTS_UNRESOLVED)


class InitialMessageRejectedError(CodedSessionFailureError, ValueError):
    """The Session refused its first message, so the first Turn will never run."""

    def __init__(self, message: str, *, code: wire.SessionStartFailureCode) -> None:
        super().__init__(message, code=code)


class SessionChannelsRefusedError(CodedSessionFailureError):
    """The controller or the Session refused an inbound of the start request: the Session fails before it opens."""

    def __init__(self, refusal: ChannelRefusal) -> None:
        super().__init__(
            f"The session's starting inbounds were refused ({refusal.code}): {refusal.message}",
            code=wire.SessionStartFailureCode.CHANNEL_REFUSED,
        )
        self.refusal = refusal


class SessionLimitStopFailedError(CodedSessionFailureError):
    """The stop a Session limit asked for failed, so the Session cannot end through it."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code=wire.SessionRuntimeFailureCode.SESSION_LIMIT_STOP_FAILED)


class ContinuationTooLargeError(CodedSessionFailureError):
    """The state the Session carries to its next run is over Temporal's payload limit.

    Temporal refuses such a continue-as-new on every retry of the Workflow task, which then refuses every Update, so
    the Session could not even be stopped. Ending it failed is the way out. The messages the Session accepted for its
    next run end with it, so the message says the last ones may not have been handled.
    """

    def __init__(self) -> None:
        super().__init__(
            "This session reached a platform limit and couldn't continue. Your last messages may not have been "
            "handled. Start a new session to keep working.",
            code=wire.SessionRuntimeFailureCode.INTERNAL_ERROR,
        )


def _root_sandbox_reference(resource: SandboxResource, session_id: str) -> RootSandboxReference | None:
    """The Sandbox a root lends its children, refused when they could not borrow it.

    A root names a Sandbox it creates after its Workflow ID, and a child proves ownership
    against its root Session ID, so the two must be the same value. The controller always
    starts a Session under its Session ID; only a hand-made Workflow start can differ.
    """
    reference = resource.root_reference()
    execution_id = workflows.get_execution_id()
    if reference is not None and execution_id is not None and execution_id != session_id:
        raise ApplicationError(
            "Subagents can share this Session's sandbox only when its Workflow ID is its Session ID",
            type=ROOT_SANDBOX_NOT_LENDABLE_ERROR_TYPE,
            non_retryable=True,
        )
    return reference


def _frees_compute_when_idle(sandbox: contracts.Sandbox) -> bool:
    """Whether a root Session frees this sandbox's compute at its sandbox idle limit.

    The one place that decides it. Today a Mistral sandbox is deleted, since it costs while it waits;
    a sandbox on the user's machine or in the worker keeps its workspace.
    """

    return isinstance(sandbox, contracts.MistralSandbox)


def _root_sandbox_resolver(
    resource: SandboxResource, session_id: str
) -> Callable[[], Awaitable[RootSandboxReference | None]]:
    """Resolve the Sandbox a root lends a child it spawns now.

    A spawn depends on the root's Sandbox as bash does: it provisions the Sandbox if none is
    ready, and replaces one its provider confirms is gone, so the child never gets a lost one.
    So a root that spawns a child always has a Sandbox, even once lazy creation ships.
    """

    async def resolve() -> RootSandboxReference | None:
        try:
            await resource.ensure_lendable()
        except SandboxProvisioningError as error:
            # No child was started, so the spawn may be tried again later.
            raise SessionControlPlaneError(
                "sandbox_provisioning_failed",
                f"The sandbox this agent would share could not be created: {error}",
                retryable=error.retryable,
                settled=True,
            ) from error
        return _root_sandbox_reference(resource, session_id)

    return resolve


def _child_sandbox_resolver(
    sandbox: RootSandboxReference | None,
) -> Callable[[], Awaitable[RootSandboxReference | None]]:
    """A child lends its own children the root Sandbox it was spawned with."""

    async def resolve() -> RootSandboxReference | None:
        return sandbox

    return resolve


class WorkflowSessionBinding:
    """Own one Workflow Host, Runtime, callback store, and Sandbox resource."""

    def __init__(
        self,
        *,
        host: WorkflowSessionHost,
        runtime: SessionRuntime,
        sandbox: SandboxResource,
        callbacks: worker_callbacks.WorkflowCallbackStore,
        session_id: str,
        session_v1: bool,
        content_encrypted: bool = False,
        turn_tool_calls: runtime_metrics.TurnToolCalls,
        session_bootstrap: SessionBootstrap,
        condition_waiter: SessionConditionWaiter | None = None,
        publications: WorkflowPublicationState | None = None,
        runtime_state_sink: _WorkflowRuntimeStateSink | None = None,
        completion_http_headers: Mapping[str, str] | None = None,
        harness_observability: turn_observability.HarnessTurnObservability | None = None,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        genai_agent: GenAIAgentIdentity | None = None,
        sandbox_lifecycle: SandboxDurability | None = None,
        stateful_values: StateMap | None = None,
        skill_links: worker_skills.SkillLinks | None = None,
        agents: AgentRuntimeBinding | None = None,
        sandbox_kind: SandboxKind | None = None,
        frees_idle_sandbox: bool = False,
        new_sandbox_notice_pending: bool = False,
        carried_hosted_fields: dict[str, object] | None = None,
        inbound_events: usage_telemetry.InboundEventReporter | None = None,
        completion_identity: model_clients.SessionCompletionIdentity | None = None,
    ) -> None:
        self.host = host
        self.runtime = runtime
        self.sandbox = sandbox
        self.callbacks = callbacks
        # The Runtime's own waiter, so a Host wait wakes on the same changes the Runtime reports.
        self.condition_waiter = condition_waiter or (
            TemporalWorkflowConditionWaiter() if temporalio.workflow.in_workflow() else AsyncioSessionConditionWaiter()
        )
        self.session_id = session_id
        self.session_v1 = session_v1
        # Set at creation; a child Session has its root's value.
        self.content_encrypted = content_encrypted
        self.publications = publications or WorkflowPublicationState()
        # The capability registrations update this map after each successful stateful call.
        self.stateful_values = stateful_values if stateful_values is not None else StateMap()
        self._skill_links = skill_links
        self._agents = agents
        self._intake_limits = intake_limits
        self._genai_agent = genai_agent
        self._frees_idle_sandbox = frees_idle_sandbox
        self._sandbox_coordinator = SandboxCoordinator(
            runtime,
            self.condition_waiter,
            sandbox_lifecycle,
            sandbox=sandbox,
            session_id=session_id,
            on_replacement=_sandbox_replacement_metric(sandbox_kind),
            new_sandbox_notice_pending=new_sandbox_notice_pending,
        )
        self._runtime_state_sink = runtime_state_sink or _WorkflowRuntimeStateSink(None)
        self._session = WorkflowHostedSession(
            host=host, runtime=runtime, sandbox=sandbox, carried_fields=carried_hosted_fields
        )
        self._turn_scope_binder = turn_observability.TurnScopeBinder(
            harness_observability or turn_observability.get_harness_turn_observability(),
            completion_http_headers,
        )
        self.session_bootstrap = session_bootstrap
        # None with telemetry turned off.
        self._inbound_events = inbound_events
        self._completion_identity = completion_identity
        self.runtime_metrics = runtime_metrics.WorkflowRuntimeMetrics(
            now_unix_ms=_workflow_time_unix_ms,
            session_created_at_unix_ms=lambda: runtime.session_created_at_unix_ms,
            turns_to_drive=lambda: runtime.turns_to_drive,
            active_turn_id=lambda: runtime.inspection.active_turn_id,
            tool_calls=turn_tool_calls,
            bootstrap=self.session_bootstrap,
        )
        runtime.bind_command_observer(self._publish_command_result)
        runtime.bind_sandbox_coordinator(self._sandbox_coordinator)
        runtime.bind_turn_scope(self._turn_scope)

    def report_inbound_event(
        self,
        delivery: InboundEventDelivery,
        *,
        is_session_opener: bool,
        result: telemetry.InboundEventResult,
        turn_id: str | None = None,
    ) -> None:
        """Report what became of an event of the agent's inbounds, unless telemetry is off."""
        if self._inbound_events is None:
            return
        self._inbound_events.report(delivery, is_session_opener=is_session_opener, result=result, turn_id=turn_id)

    def active_capability_sources(self) -> list[CapabilitySourceSnapshot]:
        state = self.runtime.state
        return state.capability_materializations[state.active_capability_revision].source_snapshots

    def idle_sandbox_unused(self) -> bool:
        """Whether nothing needs the sandbox now: no Turn, not even one waiting on a callback, and no open
        child Session, which would keep using the sandbox it borrows."""

        return not self.runtime.turn_in_progress and not self.runtime.children_open

    async def free_idle_sandbox(self) -> bool:
        """Free a sandbox that costs while it waits; the next sandbox operation provisions a new one.

        Only a root Session on a Mistral sandbox frees it. Other sandboxes run on the user's own machine
        or inside the worker, and keep their workspace instead.
        """

        if not self._frees_idle_sandbox:
            return False
        return await self._sandbox_coordinator.release_sandbox(still_unused=self.idle_sandbox_unused)

    @property
    def activity_generation(self) -> int:
        """Counts the commands this Session received, so a caller that waited can tell it was busy."""

        return self._sandbox_coordinator.activity_generation

    def sandbox_durability(self) -> dict[str, JsonValue] | None:
        return self._sandbox_coordinator.durability()

    @classmethod
    async def open(
        cls,
        *,
        definition: WorkflowHarnessDefinition,
        sandbox: contracts.Sandbox,
        principal: wire.Principal | None,
        session_id: str,
        restored: WorkflowContinuationState | None = None,
        session_inputs: dict[str, JsonValue] | None = None,
        event_publisher: SessionEventPublisher | None = None,
        session_v1: bool = False,
        content_encrypted: bool = False,
        condition_waiter: WorkflowConditionWaiter | None = None,
        completion_http_headers: Mapping[str, str] | None = None,
        skills: sandbox_skills.SandboxSkillFiles | None = None,
        completion_http_headers_provider: Callable[[], Awaitable[Mapping[str, str]]] | None = None,
        completion_identity: model_clients.SessionCompletionIdentity | None = None,
        completion_observation_context: CompletionObservationContext | None = None,
        completion_metadata: Mapping[str, str] | None = None,
        subagent_policy: SubagentPolicy | None = None,
        control_plane: worker_control_plane.ActivitySessionControlPlane | None = None,
        child_session: StartSessionRequest | None = None,
        lineage: ChildLineage | None = None,
        program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
        completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
        wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
        turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
        intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
        callback_timeout: timedelta = config.DEFAULT_CALLBACK_TIMEOUT,
        sandbox_provisioning_timeout: timedelta = config.DEFAULT_SANDBOX_PROVISIONING_TIMEOUT,
        sandbox_pickup_timeout: timedelta = config.DEFAULT_SANDBOX_PICKUP_TIMEOUT,
        genai_agent: GenAIAgentIdentity | None = None,
        sandbox_lifecycle: SandboxDurability | None = None,
        agent_id: UUID | None = None,
        agent_on_upgrade: Literal["adopt", "keep"] = "adopt",
        agent_name: str | None = None,
        application_id: UUID | None = None,
        correlation_id: str | None = None,
        telemetry_enabled: bool = True,
        loads_linked_skills: bool = False,
        session_deadline_unix_seconds: float | None = None,
        credential_connector_names: Sequence[str] = (),
        initial_history: list[core_protocol.Message] | None = None,
        continuation: SessionContinuation | None = None,
        startup: startup_progress.StartupObserver = startup_progress.UNOBSERVED,
        starts_with_turn: bool = False,
        keyed_instructions: Sequence[harness_session.KeyedInstructions] = (),
        own_session_caller_headers: dict[str, str] | None = None,
        announce_own_turn: Callable[[str], Awaitable[None]] | None = None,
    ) -> "WorkflowSessionBinding":
        definition = definition.for_session(session_id)
        affinity_id = str(child_session.root_session_id) if child_session is not None else session_id
        definition = definition.model_copy(
            update={"agent_config": assemble.with_completion_affinity(definition.agent_config, affinity_id)}
        )
        # Rebuilt from the start input on every run, so a continue-as-new keeps attributing to the same Session.
        attribution = usage_telemetry.completion_attribution(
            session_id=session_id,
            principal=principal,
            parent_session_id=child_session.parent_session_id if child_session is not None else None,
            root_session_id=child_session.root_session_id if child_session is not None else None,
            agent_id=agent_id,
            application_id=application_id,
            correlation_id=correlation_id,
        )
        sandbox_adapter = sandbox_assembly.compile_sandbox(
            sandbox,
            proxy_identity=_sandbox_proxy_identity(principal),
            session_id=session_id,
            terminal_hook_failures=True,
            metrics=_SANDBOX_METRICS,
            session_deadline_unix_seconds=session_deadline_unix_seconds,
        )
        # Checked before the Sandbox is provisioned: a Session missing a declared
        # input can never run, so it must fail without side effects. A restored
        # Session uses its journaled inputs, which are authoritative.
        _bind_declared_session_inputs(
            definition,
            sandbox_adapter,
            restored.hosted.runtime.session_inputs if restored is not None else (session_inputs or {}),
            # A child borrows its root's live sandbox, and a sandbox restored with provider state
            # does not run on_create again. A Session continued onto a version that adds a
            # sandbox does, so its inputs are checked.
            sandbox_is_live=child_session is not None
            or (restored is not None and restored.hosted.sandbox.provider_state is not None),
        )
        # The bash timeouts this Session's Host runs, the agent's when it sets them, and their maximum
        # resolved once: the sandbox checks it as it opens and the Host is built with it, so they never
        # check different numbers.
        bash_timeout = agent_bash_timeout(definition.agent_config)
        bash_max_timeout = agent_bash_max_timeout(definition.agent_config)
        # Refused before the sandbox is provisioned, not when the Host is built after it.
        require_workflow_bash_max_timeout(bash_max_timeout)
        # A child borrows its root's environment through the root's open path; the
        # root alone owns that Sandbox's lifecycle.
        open_borrowed_sandbox = (
            sandbox._managed_backend().open_borrowed
            if isinstance(sandbox, contracts.MistralSandbox)
            else open_borrowed_koyeb_sandbox
        )
        sandbox_execution = WorkflowSandboxExecution(pickup_timeout=sandbox_pickup_timeout)
        root_skills = (
            worker_skills.root_skills(skills, restored.hosted.runtime if restored is not None else None)
            if child_session is None
            else None
        )
        sandbox_resource = (
            await open_borrowed_sandbox(
                child_session.sandbox,
                sandbox,
                sandbox_adapter,
                # The controller starts a child only under its owned parent's tree root; a direct
                # Workflow start can still choose this value.
                execution=sandbox_execution,
                root_session_id=child_session.root_session_id,
                restored=restored.hosted.sandbox if restored is not None else None,
                bash_max_timeout=bash_max_timeout,
            )
            if child_session is not None and child_session.sandbox is not None
            else await SandboxResource.open(
                NoSandboxDefinition(),
                execution=sandbox_execution,
                restored=restored.hosted.sandbox if restored is not None else None,
                host=sandbox_adapter,
                bash_max_timeout=bash_max_timeout,
            )
            if child_session is not None
            else await sandbox_assembly.open_sandbox_resource(
                sandbox_adapter,
                execution=sandbox_execution,
                bash_max_timeout=bash_max_timeout,
                restored=restored.hosted.sandbox if restored is not None else None,
                provisioning_timeout_seconds=sandbox_provisioning_timeout.total_seconds(),
                skills=root_skills.provisioning_step() if root_skills is not None else None,
                durability=sandbox_lifecycle,
            )
        )
        session_event_publisher = (
            event_publisher if event_publisher is not None else events.LegacyTaskSessionEventPublisher()
        )
        binding: WorkflowSessionBinding | None = None
        if child_session is None and isinstance(sandbox, contracts.MistralSandbox):
            progress = sandbox_progress.SandboxProvisioningProgress(
                session_event_publisher,
                sandbox=sandbox._managed_backend().sandbox_kind,
                # A sandbox created at open runs before any Turn.
                active_turn_id=lambda: binding.runtime.inspection.active_turn_id if binding is not None else None,
                now_unix_ms=_workflow_time_unix_ms,
            )
            sandbox_resource.on_provisioning(progress)
            # One publisher writes the notice: a second one would patch from a stale copy of it.
            sandbox_adapter.show_progress_with(progress.step)
        if (
            child_session is None
            and sandbox_assembly.needs_sandbox_at_open(
                sandbox, scans_workspace_skills=skills is not None and bool(skills.workspace)
            )
            # A sandbox freed or lost before Continue-As-New is replaced by the next operation that needs one,
            # not while the Session may still be idle.
            and not sandbox_resource.replacement_pending
        ):
            await sandbox_resource.provision_at_open()
        elif root_skills is not None and not root_skills.has_catalog:
            files_root = sandbox_resource.resolve_files_root(sandbox_skills.SKILLS_ROOT)
            if files_root is None:
                raise RuntimeError("A sandbox created on first use must accept skill files")
            await startup.stage_started("skills")
            await worker_skills.resolve_root_catalog(root_skills, files_root)
        runtime: SessionRuntime | None = None
        try:
            definition = definition.with_runtime_sandbox(
                sandbox=sandbox_resource.config,
                workdir=sandbox_resource.workspace,
            )
            # Served before the children's definition is taken, so a child inherits the catalog
            # and reads its parent's skill files instead of writing them again.
            definition, session_skill_host = await worker_skills.serve_skills(
                definition,
                sandbox_resource,
                skills,
                restored.hosted.runtime if restored is not None else None,
                child=child_session is not None,
                session_id=session_id,
                root=root_skills,
            )
            agents_binding = None
            if subagent_policy is not None:
                if control_plane is None:
                    raise ValueError("Subagents require a Session-control-plane binding")
                inherited_definition = _definition_children_inherit(definition)
                if child_session is None and sandbox_resource.is_ready:
                    # Refuse a Sandbox children could not borrow at open, not at their first spawn.
                    _root_sandbox_reference(sandbox_resource, session_id)
                agents_binding = AgentRuntimeBinding(
                    control_plane=control_plane,
                    topology=AgentTopology(
                        session_id=UUID(session_id),
                        root_session_id=child_session.root_session_id if child_session else UUID(session_id),
                        parent_session_id=child_session.parent_session_id if child_session else None,
                        agent_path=child_session.agent_path if child_session else "/root",
                    ),
                    policy=replace(
                        subagent_policy, concurrent_child_turn_limit=child_session.concurrent_child_turn_limit
                    )
                    if child_session
                    else subagent_policy,
                    definition=inherited_definition,
                    resolve_sandbox=_child_sandbox_resolver(child_session.sandbox)
                    if child_session
                    else _root_sandbox_resolver(sandbox_resource, session_id),
                    lineage=lineage or ChildLineage(),
                )
            callbacks = _build_callback_store(session_v1=session_v1)
            session_condition_waiter = condition_waiter or (
                TemporalWorkflowConditionWaiter()
                if temporalio.workflow.in_workflow()
                else AsyncioSessionConditionWaiter()
            )
            callback_port = WorkflowCapabilityCallbackPort(
                event_port=callbacks,
                signal_port=callbacks,
                time_unix_ms=_workflow_time_unix_ms,
            )
            # A child on its root's Sandbox hands capability activities the same connection as the root.
            has_sandbox = child_session is None or child_session.sandbox is not None
            stateful_values = StateMap(restored.stateful_values if restored is not None else None)

            capability_sandbox: sandbox_access.SessionSandboxAccess | None = None
            if has_sandbox and isinstance(sandbox, contracts.MistralSandbox):
                prepare = sandbox_adapter.prepare_capability_sandbox_access if sandbox._serves_sandbox_proxy else None
                capability_sandbox = sandbox_access.SessionSandboxAccess(
                    sandbox,
                    sandbox_resource,
                    prepare,
                )
            user_linked_skills = worker_skills.UserLinkedSkills(initial_history or (), child=child_session is not None)
            registrations = activities.build_workflow_registrations(
                definition,
                sandbox=capability_sandbox,
                values=stateful_values,
                caller_headers=own_session_caller_headers,
                completion_identity=completion_identity,
                user_linked_skills=user_linked_skills,
            )
            # Bound once the Runtime opens: a unified search call reads what the Session mounted from its state.
            session_state = activities.SessionStateReader()
            mcp_host = activities.build_workflow_mcp_host(
                definition,
                sandbox_access.McpSandboxAccess.for_session(sandbox, sandbox_resource, capability_sandbox)
                if has_sandbox
                else None,
                session_state=session_state,
            )
            connector_host = activities.build_workflow_connector_host(
                definition,
                credential_connector_names,
                on_listed=functools.partial(startup.stage_started, "connector_tools"),
            )
            process_composition = sandbox_assembly.compose_background_process_session(
                sandbox_resource,
                sandbox_adapter,
                enabled=(
                    restored is None
                    or restored.hosted.runtime.config.settings.tools.background_processes.mode == "enabled"
                ),
            )
            # A restored Session keeps the policy its journal recorded.
            large_output_policy: core_protocol.LargeOutputPolicy
            if restored is not None:
                large_output_policy = restored.hosted.runtime.config.settings.tools.large_output
            else:
                large_output_policy = sandbox_assembly.default_large_output_policy(sandbox_resource)
            large_output = sandbox_assembly.compose_large_output(
                sandbox_resource, large_output_policy, session_id=session_id
            )
            runtime_state_sink = _WorkflowRuntimeStateSink(None)
            harness_observability = turn_observability.get_harness_turn_observability()
            observability_sink = harness_observability.session_sink()
            turn_tool_calls = runtime_metrics.TurnToolCalls()
            session_bootstrap = (
                SessionBootstrap.from_continuation(restored)
                if restored is not None
                else SessionBootstrap.for_new_session(starts_with_turn=starts_with_turn)
            )
            session_telemetry = (
                usage_telemetry.SessionTelemetrySink(attribution, agent_name=agent_name, bootstrap=session_bootstrap)
                if telemetry_enabled and agent_name is not None
                else None
            )
            inbound_events = (
                usage_telemetry.InboundEventReporter(attribution, agent_name=agent_name)
                if telemetry_enabled and agent_name is not None
                else None
            )
            catalogue_lookup = None
            if completion_http_headers is not None and catalogue_lookups_enabled():
                # The fixed headers carry the lowest band, which each completion raises for its caller.
                # Catalogue answers are cached per worker process and shared by every caller, so the
                # lookup sends nothing caller-specific: leave the band out, or the gateway answers 404
                # for models above it.
                async def _lookup_catalogue(
                    request: WorkflowCatalogueActivityRequest,
                ) -> WorkflowCatalogueActivityResult:
                    headers = {
                        name: value
                        for name, value in (request.http_headers or {}).items()
                        if name.lower() != assemble.ORG_TIER_HEADER
                    }
                    return await completion_catalogue(request.model_copy(update={"http_headers": headers}))

                catalogue_lookup = _lookup_catalogue
            host = WorkflowSessionHost(
                restored_state=restored.hosted.runtime if restored is not None else None,
                # A continued run whose agent differs from the saved one, as after a deploy, adopts it or keeps
                # the saved one; a new run has nothing saved.
                agent_on_restore=agent_on_upgrade if restored is not None else "exact",
                event_publisher=session_event_publisher,
                determinism=_build_determinism_source(),
                runtime_builtin_tools=sandbox_skills.with_skill_file_hints(
                    process_composition.runtime_builtin_tools, definition.agent_config.skills
                ),
                callback_port=callback_port,
                callback_timeout=callback_timeout,
                # worker_callbacks.WorkflowCallbackStore already derives this id and maps it back in
                # submit_result; the canonical events must name the same one.
                public_callback_id=public_callback_id,
                mcp_host=mcp_host,
                connector_host=connector_host,
                skill_host=session_skill_host,
                activity_invoker=activities.AgentsSdkCapabilityActivityInvoker(),
                command_environment=sandbox_resource.command_environment,
                large_output=large_output.policy,
                bash_timeout=bash_timeout,
                bash_max_timeout=bash_max_timeout,
                filesystem=large_output.filesystem,
                condition_waiter=session_condition_waiter,
                completion_http_headers=completion_http_headers,
                # Off drops our attribution; the turn context still puts Session and Turn ids in the request.
                completion_metadata={**attribution.metadata, **(completion_metadata or {})}
                if telemetry_enabled
                else None,
                completion_observation_context=_session_observation_context(
                    attribution.observation_context if telemetry_enabled else None,
                    completion_observation_context,
                ),
                background_process_handler=process_composition.handler,
                completion_http_headers_provider=completion_http_headers_provider,
                runtime_state_commit_sink=(
                    runtime_state_sink.commit if process_composition.handler is not None else None
                ),
                # The host drops events while Workflow code replays, so spans exported on the
                # first run are not exported again.
                sink=fan_out(
                    observability_sink,
                    turn_tool_calls,
                    session_telemetry,
                    runtime_metrics.RUNTIME_METRICS_SINK,
                ),
                agents=agents_binding,
                announce_own_turn=announce_own_turn,
                program_policy=program_policy,
                completion_notice_policy=completion_notice_policy,
                wait_policy=wait_policy,
                turn_policy=turn_policy,
                intake_limits=intake_limits,
                completion_catalogue=catalogue_lookup,
            )
            restored_turn_scope = turn_observability.TurnScopeBinder(
                harness_observability, completion_http_headers
            ).scope(eligible=_restored_turn_traced(restored))
            if connector_host is not None:
                await startup.stage_started("connectors")
            async with restored_turn_scope:
                runtime = await host.open(
                    agent_config=definition.agent_config,
                    registrations=registrations,
                    session_id=session_id,
                    conversation=child_session.conversation if child_session is not None and restored is None else None,
                    session_inputs=session_inputs,
                    initial_history=initial_history,
                    continuation=continuation,
                    # The start's instructions are the root's: a child Session starts with none.
                    keyed_instructions=keyed_instructions if child_session is None else (),
                )
            session_state.bind(runtime)
            user_linked_skills.bind(lambda: runtime.inspection.instruction_keys)
            binding = cls(
                host=host,
                runtime=runtime,
                sandbox=sandbox_resource,
                callbacks=callbacks,
                condition_waiter=session_condition_waiter,
                session_id=session_id,
                session_v1=session_v1,
                content_encrypted=content_encrypted,
                publications=restored.publications if restored is not None else None,
                runtime_state_sink=runtime_state_sink,
                completion_http_headers=completion_http_headers,
                harness_observability=harness_observability,
                intake_limits=intake_limits,
                agents=agents_binding,
                genai_agent=genai_agent,
                sandbox_lifecycle=sandbox_lifecycle,
                stateful_values=stateful_values,
                sandbox_kind=(
                    sandbox._managed_backend().sandbox_kind if isinstance(sandbox, contracts.MistralSandbox) else None
                ),
                frees_idle_sandbox=child_session is None and _frees_compute_when_idle(sandbox),
                new_sandbox_notice_pending=restored.new_sandbox_notice_pending if restored is not None else False,
                carried_hosted_fields=restored.hosted.model_extra if restored is not None else None,
                turn_tool_calls=turn_tool_calls,
                session_bootstrap=session_bootstrap,
                inbound_events=inbound_events,
                completion_identity=completion_identity,
                skill_links=(
                    worker_skills.SkillLinks(
                        agent_config=definition.agent_config,
                        pending_bytes=intake_limits.pending_bytes,
                        loads_linked_skills=loads_linked_skills,
                        user_linked=user_linked_skills,
                    )
                    # Only a user's message links skills; a child gets its messages from its parent.
                    if session_v1 and child_session is None and (session_skill_host is not None or loads_linked_skills)
                    else None
                ),
            )
            return binding
        except BaseException as setup_error:
            if runtime is not None:
                try:
                    await runtime.dispose()
                except BaseException as cleanup_error:
                    setup_error.add_note(f"Runtime cleanup failed: {cleanup_error!r}")
            if restored is not None:
                # A restored Session's sandbox holds its workspace. Keep it, so that a retry on a
                # fixed worker resumes the Session instead of losing its files.
                sandbox_resource.prepare_continuation()
            try:
                await sandbox_resource.close()
            except BaseException as cleanup_error:
                setup_error.add_note(f"Sandbox cleanup failed: {cleanup_error!r}")
            raise

    async def run_message(self, command: wire.MessageCommand) -> str:
        admitted = await self.admit_message(command)
        if isinstance(admitted, SessionCommandRejected):
            raise HarnessCommandRejectedError(admitted.rejection)
        return await self.run_admitted_message(admitted)

    async def admit_message(
        self,
        command: wire.MessageCommand,
    ) -> AdmittedWorkflowMessage | SessionCommandRejected:
        """Translate one product Start and let Harness decide durable admission."""

        command_id, portable = self._prepare_command(command)
        if (
            self._skill_links is not None
            and not isinstance(portable, InterruptTurnCommand)
            and not self.runtime.has_command(command_id)
        ):
            portable = self._skill_links.note(command_id, portable)
        try:
            result = await self.runtime.receive_command(command_id, portable)
        except SessionCommandQueueFullError:
            self.publications.commands.pop(command_id, None)
            raise
        if isinstance(result, SessionCommandRejected):
            return result
        if result.turn_id is None:
            raise RuntimeError("Runtime accepted a Start without a Turn identity")
        await self._keep_linked_skills(portable)
        return AdmittedWorkflowMessage(
            turn_id=result.turn_id,
            idempotency_key=command_id,
        )

    async def run_admitted_message(self, admitted: AdmittedWorkflowMessage) -> str:
        """Drive a product Start that Harness already committed."""

        output = await self.runtime.run_until_turn_terminal(admitted.turn_id)
        return "".join(block.text for block in output if isinstance(block, core_protocol.TextContentBlock))

    def _turn_tracing_enabled(self, turn_id: str | None) -> bool:
        # Admission persists the GenAI parent only for eligible Turns. This remains
        # authoritative after Continue-As-New, when in-memory command state is gone.
        return turn_id is not None and self.runtime.has_genai_trace(turn_id)

    def _turn_scope(self, turn_id: str) -> AbstractAsyncContextManager[None]:
        self.runtime_metrics.turn_seen(turn_id)
        return self._turn_scope_binder.scope(eligible=self._turn_tracing_enabled(turn_id))

    def _prepare_command(
        self, command: wire.MessageCommand | wire.SystemCommand, *, source_id: str | None = None
    ) -> tuple[str, StartTurnCommand | SteerTurnCommand | InterruptTurnCommand]:
        command_id = source_id or _command_id(command) or str(workflows.workflow.uuid4())
        if isinstance(command, wire.MessageCommand):
            turn_id = command.expected_turn_id or command_id
            content = active_turn.command_content(command)
            message_entry_id = str(command.command_id) if command.command_id is not None else None
            context_messages = active_turn.context_messages(command)
            portable: StartTurnCommand | SteerTurnCommand | InterruptTurnCommand
            if command.expected_turn_id is None:
                portable = StartTurnCommand(
                    turn_id=turn_id,
                    content=content,
                    message_entry_id=message_entry_id,
                    context_messages=context_messages,
                    idempotency_key=command_id,
                    genai_trace_parent=_genai_trace_parent(
                        command.metadata, self.session_id, turn_id, self._genai_agent
                    ),
                    output_type=(
                        OutputType.model_validate(command.output_type) if command.output_type is not None else None
                    ),
                )
            else:
                # A steer never carries a format: the controller, which builds every MessageCommand,
                # refuses ``output_type`` together with ``expected_turn_id``.
                portable = SteerTurnCommand(
                    turn_id=turn_id,
                    content=content,
                    message_entry_id=message_entry_id,
                    context_messages=context_messages,
                    idempotency_key=command_id,
                )
            publication: CommandPublication = MessageCommandPublication(
                type="steer_message" if command.expected_turn_id is not None else "start_message",
                command=command,
                turn_id=turn_id,
            )
        else:
            portable = self.runtime.build_interrupt_command(
                command_id,
                expected_turn_id=command.expected_turn_id,
                reason=command.reason,
                cause=_interrupt_cause(command),
            )
            publication = (
                ScopedInterruptPublication() if command.expected_turn_id is not None else UnscopedInterruptPublication()
            )
        # Skipped when the Session holds the id already: a retry has its row, and another command's
        # answer must not publish one for this command.
        if not self.runtime.has_command(command_id):
            self.publications.commands.setdefault(command_id, publication)
        return command_id, portable

    async def receive_message(
        self,
        message: MessageUpdateInput,
        *,
        content: list[core_protocol.ContentBlock],
        context_messages: list[ContextMessage],
        command_id: str,
        message_entry_id: HistoryEntryId,
    ) -> SessionCommandResult | wire.SessionCommandVerdictReason:
        """Hand Harness one message Update's message and wait for its admission.

        ``content`` and ``context_messages`` are the message's blocks, already converted to Runtime
        content. ``command_id`` names any Turn the message starts. Returns the Runtime's admission,
        or why full intake refused the message. Joins the command that already holds ``command_id``,
        if any. The receipt row is published once, when the Runtime admits the message, from the
        content of the admitted command. A message of context only has no row.
        """

        known = self.runtime.has_command(command_id)
        context_only = _is_context_only(message)
        portable = self._message_command(
            message,
            content=content,
            command_id=command_id,
            message_entry_id=message_entry_id,
            context_messages=context_messages,
        )
        if not known and not context_only:
            self.publications.commands.setdefault(command_id, UserMessagePublication())
            if self._skill_links is not None:
                portable = self._skill_links.note(command_id, portable)
        result = await self.runtime.receive_command(command_id, portable)
        if isinstance(result, SessionCommandRejected) and isinstance(
            result.rejection, core_protocol.QueueFullRejection
        ):
            # The Runtime answers a full intake, or a message over its byte budget, with a queue-full
            # rejection it does not retain, so nothing of the message is held.
            self.publications.commands.pop(command_id, None)
            return await self._publish_overload(command_id, portable)
        if not context_only and isinstance(result, SessionCommandAccepted):
            await self._keep_linked_skills(portable)
        return result

    async def receive_instructions(
        self, command_id: str, command: InstructionsCommand
    ) -> SessionCommandResult | wire.SessionCommandVerdictReason:
        """Hand Harness one instructions change and wait for its admission.

        Returns the Runtime's answer, or why full intake refused the change. Joins the change that
        already holds ``command_id``, if any, so a retry replays the first answer.
        """

        result = await self.runtime.receive_command(command_id, command)
        if isinstance(result, SessionCommandRejected) and isinstance(
            result.rejection, core_protocol.QueueFullRejection
        ):
            return await self._publish_overload(command_id, command)
        return result

    async def _keep_linked_skills(
        self, command: StartTurnCommand | SteerTurnCommand | SendMessageCommand | InterruptTurnCommand
    ) -> None:
        """Hold each skill an admitted message links as instructions, which compaction keeps as it does not
        keep the message's note.

        Delivered one way, after the message: waiting for the change would hold the message's answer until
        the Turn's next Hook boundary, and would let a later message overtake it. Each change is named after
        its key, so the Runtime takes a skill linked again as a retry, while it keeps the receipt. A refusal,
        such as full instructions, is forgotten first, so a skill linked again is decided again.
        """

        if self._skill_links is None or isinstance(command, InterruptTurnCommand):
            return
        for key, content in self._skill_links.kept(command):
            command_id = instructions_command_id(self.session_id, key)
            try:
                await self.runtime.forget_rejection(command_id)
                await self.runtime.deliver_command(
                    command_id, build_instructions_command(key, content, idempotency_key=command_id)
                )
            except (RuntimeError, temporalio.exceptions.ActivityError) as error:
                # Best effort: a full intake, a closing Runtime, or another pending command's row that failed to
                # publish. The message is already admitted and stands without them, and its note still asks for
                # the skill.
                logger.warning("agents_sdk linked skill instructions refused", error_type=type(error).__name__)

    async def steer_active_turn(
        self,
        message: SteerTurnInput,
        *,
        content: list[core_protocol.ContentBlock],
        context_messages: list[ContextMessage],
        command_id: str,
        message_entry_id: HistoryEntryId,
    ) -> SessionCommandResult | wire.SessionCommandVerdictReason:
        """Steer the Turn ``message`` names only while it is active, then publish its user row.

        The Runtime compares and commits under its input lock, so a Turn that ends first is
        rejected with ``turn_not_active`` and nothing is applied. A steer of context only is never
        stale: the Runtime holds its context for the next Turn, and it publishes no row. A direct
        commit runs no command observer, so this publishes the row; a replayed commit publishes
        it again under the same task id. Raises ``ActivityError`` when the row is not published:
        the steer is committed.
        """

        command = _steer_command(
            message,
            content=content,
            command_id=command_id,
            message_entry_id=message_entry_id,
            context_messages=context_messages,
        )
        if self._exceeds_intake_budget(command_id, command):
            # Bounded as a buffered message is, though nothing is buffered.
            return wire.SessionCommandVerdictReason.MESSAGE_TOO_LARGE
        if self._skill_links is not None:
            command = self._skill_links.note(command_id, command)
        async with self._turn_scope(message.expected_turn_id):
            result = await self.runtime.submit_active_turn_command(command)
        if isinstance(result, SessionCommandAccepted):
            if command.content is None:
                # Context only names no entry, so it publishes no row.
                return result
            await lifecycle.emit_v1_message_receipt(
                message_entry_id,
                task_id=command_id,
                turn_id=message.expected_turn_id,
                content=to_session_content(command.content),
                annotations={},
                session_id=self.session_id,
            )
            await self._keep_linked_skills(command)
        return result

    def _message_command(
        self,
        message: MessageUpdateInput,
        *,
        content: list[core_protocol.ContentBlock],
        command_id: str,
        message_entry_id: HistoryEntryId,
        context_messages: list[ContextMessage],
    ) -> SendMessageCommand | StartTurnCommand | SteerTurnCommand:
        match message:
            case SteerTurnInput():
                return _steer_command(
                    message,
                    content=content,
                    command_id=command_id,
                    message_entry_id=message_entry_id,
                    context_messages=context_messages,
                )
            case StartTurnInput():
                return StartTurnCommand(
                    turn_id=command_id,
                    content=content,
                    message_entry_id=message_entry_id,
                    context_messages=context_messages,
                    idempotency_key=command_id,
                    genai_trace_parent=_genai_trace_parent(
                        message.metadata, self.session_id, command_id, self._genai_agent
                    ),
                    output_type=message.output_type,
                )
            case SendMessageInput():
                return SendMessageCommand(
                    new_turn_id=command_id,
                    content=None if message.context_only else content,
                    message_entry_id=None if message.context_only else message_entry_id,
                    context_messages=context_messages,
                    idempotency_key=command_id,
                    genai_trace_parent=_genai_trace_parent(
                        message.metadata, self.session_id, command_id, self._genai_agent
                    ),
                    output_type=message.output_type,
                )
            case _:
                assert_never(message)

    def submit_callback_result(
        self, result: harness_session.CallbackResult
    ) -> worker_callbacks.CallbackSubmission | worker_callbacks.CallbackRejection:
        return self.callbacks.submit_result(result)

    def agent_command_refused_while_stopping(self, command: AgentMessageCommand) -> bool:
        """Whether a stopping Session refuses this agent message; see ``agent_input_refused_at_stop``."""

        return self._agents is not None and agent_input_refused_at_stop(command.message, self._agents)

    async def receive_agent_command(
        self, command_id: str, command: AgentMessageCommand | InterruptTurnCommand
    ) -> SessionCommandResult:
        return await self.runtime.receive_command(command_id, command)

    async def deliver_command(
        self,
        command: wire.MessageCommand | wire.SystemCommand,
        *,
        source_id: str | None = None,
        stops_session: bool = False,
    ) -> wire.SessionCommandVerdictReason | None:
        """Deliver one command; return why full intake refused it, or None once delivered.

        With ``stops_session``, ``command`` is a stop the Workflow takes, which the intake holds
        past its limits; `refuse_oversized_stop` checked its size.
        """

        command_id, portable = self._prepare_command(command, source_id=source_id)
        if (
            self._skill_links is not None
            and not isinstance(portable, InterruptTurnCommand)
            and not self.runtime.has_command(command_id)
        ):
            portable = self._skill_links.note(command_id, portable)
        try:
            await self.runtime.deliver_command(command_id, portable, stops_session=stops_session)
        except SessionCommandQueueFullError:
            self.publications.commands.pop(command_id, None)
            return await self._publish_overload(command_id, portable)
        # Only a message already accepted: a refused one never reaches the model, and one a Hook holds
        # keeps only its note.
        if isinstance(self.runtime.get_command_result(command_id), SessionCommandAccepted):
            await self._keep_linked_skills(portable)
        return None

    async def buffer_command(
        self,
        command: wire.MessageCommand | wire.SystemCommand,
        *,
        source_id: str | None = None,
        stops_session: bool = False,
    ) -> wire.SessionCommandVerdictReason | None:
        """Buffer one command; return why full intake refused it, or None once buffered.

        ``stops_session`` is as for `deliver_command`.
        """

        command_id, portable = self._prepare_command(command, source_id=source_id)
        if (
            self._skill_links is not None
            and not isinstance(portable, InterruptTurnCommand)
            and not self.runtime.has_command(command_id)
        ):
            portable = self._skill_links.note(command_id, portable)
        try:
            await self.runtime.buffer_command(command_id, portable, stops_session=stops_session)
        except SessionCommandQueueFullError:
            self.publications.commands.pop(command_id, None)
            return await self._publish_overload(command_id, portable)
        return None

    async def refuse_oversized_stop(
        self, command: wire.SystemCommand, *, command_id: str
    ) -> wire.SessionCommandVerdictReason | None:
        """Refuse a stop larger than the intake's byte budget; return None for any other stop.

        Measured as the stop would be delivered now. The intake holds a stop past its limits, so
        this is a stop's only size check, made before the stop changes the Session.
        """

        interrupt = self.runtime.build_interrupt_command(
            command_id,
            expected_turn_id=command.expected_turn_id,
            reason=command.reason,
            cause=_interrupt_cause(command),
        )
        if not self._exceeds_intake_budget(command_id, interrupt):
            return None
        return await self._publish_overload(command_id, interrupt)

    async def join_stop(self, command: wire.SystemCommand, *, command_id: str) -> None:
        """Answer a stop that joins one already taken, keep that answer for its id, and publish its
        outcome row as its delivery would."""

        result = await self.runtime.answer_joined_stop(command_id, turn_id=command.expected_turn_id)
        if result is None or command.expected_turn_id is None:
            # A held id has its answer, and its row, already. A delivered unscoped stop publishes no
            # row either.
            return
        accepted = isinstance(result, SessionCommandAccepted)
        await lifecycle.emit_command_outcome(
            command_id,
            outcome="accepted" if accepted else "rejected",
            turn_id=command.expected_turn_id,
            reason=None if accepted else wire.SessionCommandVerdictReason.STALE_TURN.value,
            session_v1=self.session_v1,
        )

    async def reject_initial_message(self, rejected: SessionCommandRejected) -> None:
        """Publish the non-retryable refusal of an initial message the intake cannot hold."""

        if rejected.turn_id is None:
            raise RuntimeError("Runtime rejected a Start without a Turn identity")
        # A Start's Turn is named after its command, so the Turn id is the command id.
        await lifecycle.emit_command_outcome(
            rejected.turn_id,
            outcome="rejected",
            turn_id=rejected.turn_id,
            reason=wire.SessionCommandVerdictReason.MESSAGE_TOO_LARGE.value,
            session_v1=self.session_v1,
        )

    async def start_initial_turn(self, initial_turn: wire.SessionWorkflowInitialTurn) -> None:
        """Start the Session's first Turn with the Turn ID from the start input.

        On refusal, publish the Turn as failed and raise ``InitialMessageRejectedError``. Failing
        is better than idling until the inactivity timeout: the caller waits for this Turn, and
        nothing else tells it that the Turn will never run.
        """

        turn_id = initial_turn.turn_id
        if not self.session_v1:
            # Only Session v1 history rows carry Session content blocks. The controller checks this too.
            raise InitialMessageRejectedError(
                "initial_turn requires the Session v1 protocol",
                code=wire.SessionStartFailureCode.INITIAL_TURN_UNSUPPORTED,
            )
        try:
            command = build_start_input_turn_command(
                initial_turn,
                genai_trace_parent=_genai_trace_parent(
                    initial_turn.metadata, self.session_id, turn_id, self._genai_agent
                ),
            )
            self.publications.commands[turn_id] = UserMessagePublication()
            if self._skill_links is not None and not self.runtime.has_command(turn_id):
                command = self._skill_links.note(turn_id, command)
            raise_if_initial_turn_refused(await self.runtime.receive_command(turn_id, command))
            await self._keep_linked_skills(command)
        except InitialTurnRefusedError as error:
            raise await self._publish_initial_turn_refused(turn_id, error.reason) from error

    async def start_accepted_first_task(self, command_id: str, command: AgentMessageCommand) -> None:
        """Give the Runtime a child's first task, which the Workflow accepted while the Session opened.

        The parent was told that the task's Turn started. On refusal, as for a root's first Turn,
        publish that Turn as failed and raise ``InitialMessageRejectedError``, which carries the
        Runtime's rejection: the child fails, and its parent reads why.
        """

        turn_id = command.new_turn_id
        if turn_id is None:
            raise RuntimeError("A child's first task names the Turn it starts")
        result = await self.receive_agent_command(command_id, command)
        if not isinstance(result, SessionCommandRejected):
            return
        rejection = result.rejection
        if isinstance(rejection, core_protocol.QueueFullRejection):
            raise await self._publish_initial_turn_refused(turn_id, "too_large")
        detail = (
            f"{rejection.error.code}: {rejection.error.message}"
            if isinstance(rejection, core_protocol.InvalidCommandRejection)
            else rejection.code
        )
        raise await self._publish_initial_turn_refused(turn_id, "rejected", detail=detail)

    async def _publish_initial_turn_refused(
        self, turn_id: str, reason: InitialTurnRefusalReason, *, detail: str | None = None
    ) -> InitialMessageRejectedError:
        """Publish the first Turn as failed, and return the error that fails the Session.

        ``detail`` is the Runtime's rejection of a refused message, which the error then names.
        """

        match reason:
            case "too_large":
                code = wire.SessionCommandVerdictReason.MESSAGE_TOO_LARGE
                failure = InitialMessageRejectedError(
                    _initial_message_too_large(self._intake_limits.pending_bytes),
                    code=wire.SessionStartFailureCode.INITIAL_MESSAGE_TOO_LARGE,
                )
            case "rejected":
                code = wire.SessionCommandVerdictReason.MESSAGE_REJECTED
                failure = InitialMessageRejectedError(
                    "The Session cannot run the initial message" + (f" ({detail})" if detail is not None else ""),
                    code=wire.SessionStartFailureCode.INITIAL_MESSAGE_REJECTED,
                )
            case _:
                assert_never(reason)
        if self.session_v1:
            # Only Session v1 publishes Turn events; a root's first Turn requires it.
            await lifecycle.emit_v1_turn_refused(
                self.session_id,
                turn_id=turn_id,
                error=session_v1_wire.ProtocolError(message=str(failure), code=code.value),
            )
        return failure

    async def _publish_overload(
        self,
        command_id: str,
        command: StartTurnCommand | SteerTurnCommand | InterruptTurnCommand | SendMessageCommand | InstructionsCommand,
    ) -> wire.SessionCommandVerdictReason:
        # A command over the byte budget on its own can never fit, so it is refused for good
        # rather than as a retryable overload.
        too_large = self._exceeds_intake_budget(command_id, command)
        reason = (
            wire.SessionCommandVerdictReason.MESSAGE_TOO_LARGE
            if too_large
            else wire.SessionCommandVerdictReason.INTAKE_OVERLOADED
        )
        await lifecycle.emit_command_outcome(
            command_id,
            outcome="rejected",
            turn_id=None if isinstance(command, SendMessageCommand | InstructionsCommand) else command.turn_id,
            reason=reason.value,
            session_v1=self.session_v1,
            retryable=not too_large,
        )
        return reason

    def _exceeds_intake_budget(
        self,
        command_id: str,
        command: StartTurnCommand | SteerTurnCommand | InterruptTurnCommand | SendMessageCommand | InstructionsCommand,
    ) -> bool:
        # Measured as the Runtime measures a pending command.
        size = pending_command_bytes(PendingSessionCommand(command_id=command_id, command=command))
        return size > self._intake_limits.pending_bytes

    async def _publish_command_result(self, entry: PendingSessionCommand, result: SessionCommandResult) -> None:
        if isinstance(result, SessionCommandAccepted):
            if (
                self._completion_identity is not None
                and isinstance(entry.command, StartTurnCommand | SendMessageCommand)
                and result.turn_id is not None
                and not (result.steered or result.replayed)
            ):
                # The Runtime starts the Turn's first model call once the message's row below is posted: the
                # flags that call needs are read meanwhile, not after.
                self._completion_identity.prefetch_customer_headers()
        command_id = entry.command_id
        publication = self.publications.commands.get(command_id)
        if publication is None:
            return
        if isinstance(result, SessionCommandAccepted) and isinstance(publication, MessageCommandPublication):
            await lifecycle.emit_command_receipt(
                publication.command,
                turn_id=result.turn_id or publication.turn_id,
                session_id=self.session_id,
                session_v1=self.session_v1,
            )
        elif isinstance(result, SessionCommandAccepted) and isinstance(publication, UserMessagePublication):
            if not isinstance(entry.command, SendMessageCommand | StartTurnCommand) or entry.command.content is None:
                # Only `send_message`, `start_turn` and the first Turn publish a user message row,
                # and a `send_message` of context only publishes none. Any other command here is a bug.
                raise RuntimeError(
                    f"Command {command_id!r} publishes a user message row but holds a {entry.command.type} command"
                )
            await lifecycle.emit_v1_message_receipt(
                command_id if entry.command.message_entry_id is None else entry.command.message_entry_id,
                task_id=command_id,
                turn_id=result.turn_id,
                content=to_session_content(entry.command.content),
                annotations={},
                session_id=self.session_id,
            )
        elif isinstance(result, SessionCommandRejected) or isinstance(publication, ScopedInterruptPublication):
            outcome: Literal["accepted", "rejected"] = (
                "rejected" if isinstance(result, SessionCommandRejected) else "accepted"
            )
            reason: str | None = result.rejection.code if isinstance(result, SessionCommandRejected) else None
            if is_session_stopping_refusal(result):
                reason = wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS.value
            elif publication.type not in {"start_message", "send_message"} and reason in {
                "invalid_command",
                "invalid_state",
            }:
                reason = "stale_turn"
            await lifecycle.emit_command_outcome(
                command_id,
                outcome=outcome,
                turn_id=result.turn_id,
                reason=reason,
                session_v1=self.session_v1,
            )
        del self.publications.commands[command_id]

    async def close_for_continuation(
        self,
        *,
        settle_inbound: Callable[[], Awaitable[None]] | None = None,
    ) -> WorkflowContinuationState:
        """Close the Runtime before reading the state carried to the next run."""

        hosted = await self._session.export_continuation(settle_inbound=settle_inbound)
        # The sink holds the live state; keep the empty cache from export_continuation().
        runtime = self._runtime_state_sink.latest_or(hosted.runtime).model_copy(
            update={"model_input_cache": hosted.runtime.model_input_cache}
        )
        hosted = hosted.model_copy(update={"runtime": runtime})
        return WorkflowContinuationState(
            hosted=hosted,
            publications=self.publications.model_copy(deep=True),
            sandbox_lifecycle=self._sandbox_coordinator.durability(),
            new_sandbox_notice_pending=self._sandbox_coordinator.new_sandbox_notice_pending,
            stateful_values=self.stateful_values.values(),
        )

    async def discard_continuation(self) -> None:
        """Release what ``close_for_continuation`` kept for a next run that will not start."""

        await self._session.discard_continuation()

    async def close(self) -> None:
        await self._session.close()


@dataclass(slots=True)
class _FirstTask:
    """A new child's first task, as the Agents API named it when it started the child.

    The parent's spawn waits for this task's answer, so a child that is still opening answers it
    at once and gives it to its Runtime when it opens.
    """

    session_id: UUID
    command_id: UUID
    turn_id: UUID
    # The decrypted task. Set by `_accept_first_task` when the task's Update arrives before the
    # Session opened; read by `_start_first_task`, which gives it to the Runtime.
    accepted: AgentMessageCommand | None = None


_MessageUpdateKind = Literal["inbound", "turnless", "message"]
"""What a message Update in flight is: an inbound event's delivery; a client's instructions change or steer, which
starts no Turn; or a client's message that can start one."""


class _MessageUpdatesInFlight:
    """The message Updates in flight, by kind, each counted from its start, before it waits for the Session to start:
    an Update still waiting is counted as what it is, never taken for another kind."""

    def __init__(self) -> None:
        self._counts: dict[_MessageUpdateKind, int] = {"inbound": 0, "turnless": 0, "message": 0}

    @contextlib.contextmanager
    def counting(self, kind: _MessageUpdateKind) -> Iterator[None]:
        self._counts[kind] += 1
        try:
            yield
        finally:
            self._counts[kind] -= 1

    @property
    def idle(self) -> bool:
        return not any(self._counts.values())

    @property
    def client_update(self) -> bool:
        """Whether a client's message or instructions change is being admitted."""

        return self._counts["turnless"] > 0 or self._counts["message"] > 0

    @property
    def client_message(self) -> bool:
        """Whether a client's message that can start a Turn is being admitted."""

        return self._counts["message"] > 0


class _UnifiedHarnessControlPlaneWorkflow(workflows.InteractiveWorkflow):
    # Set per agent by ``_define_session_workflow``: the ids of the inbounds the agent declares, and the name
    # their handlers are registered under (``inbound_handlers.register_inbounds``). None for a shared worker.
    _inbound_ids: ClassVar[frozenset[str]] = frozenset()
    _inbound_registry_name: ClassVar[str] = ""
    # Why every Session of this Workflow refuses inbounds of its own, whatever it is asked: a
    # ``session_inbounds.ChannelRefusalCode``, or None when it takes them.
    _session_inbounds_refused: ClassVar[str | None] = None

    def __init__(self) -> None:
        super().__init__()
        # The Updates this run accepted: Temporal refuses every Update past a per-run limit, so a Session with its own
        # history limit continues as new before it (_WorkflowContinuationPolicy). Each handler counts itself; a handler
        # runs only for an accepted Update, and again on replay, so the count is the same. The base class's
        # ``__submit_input`` Update is not counted: the Session never waits for input through it.
        self._accepted_updates = 0
        # Runs one inbound handler at a time, in delivery order: later events wait.
        self._inbound_lock = asyncio.Lock()
        # The inbound events this Session handled, failed and owes a delivery, and its opening event, carried across
        # Continue-As-New: the validator refuses a later delivery of a handled one.
        self._inbound_ledger = InboundLedger()
        # The event the router started this Session for, when it did (``inbound_start``).
        self._inbound_start: InboundSessionStart | None = None
        # Whether the Session is encrypted, from its start input: only then does it open sealed values.
        self._content_encrypted = False
        # The event keys of the deliveries in _handle_inbound_event, the one holding the lock included.
        self._inbound_keys_in_flight: list[str] = []
        # The agent's declared inbound ids as this run's history recorded them, read again when an event names another.
        self._declared_inbound_ids: frozenset[str] | None = None
        # The Session's own inbounds. Each run binds them to what sends them to the controller once it resolved its
        # caller, before it takes a change; unbound, as for a worker with no controller, they take none.
        self._session_inbounds = worker_session_inbounds.SessionInboundSet(type(self)._inbound_registry_name)
        self._turn_seen = False
        self._ended_on_dropped_first_event = False
        # The check that ends the Session then, a Workflow Task after the work it waited for.
        self._opener_drop_check: asyncio.Task[None] | None = None
        self._binding: WorkflowSessionBinding | None = None
        self._command_handlers_in_flight = 0
        self._stop_requested = False
        # The ids of the stops being delivered: a retry of one waits for its delivery, rather than
        # rely on the Runtime's input lock serving that delivery first.
        self._stops_delivering: set[str] = set()
        # The Turns that a delivered stop names or ends: a later stop for one of them joins that stop.
        self._stopped_turns: set[str] = set()
        # The stops at a limit closing the message intake: with the stops being delivered, they
        # keep the serve loop going, so a Turn committed meanwhile is driven to the stop's interrupt.
        self._limit_stops_closing = 0
        # The Session limit that stopped this Session, if one did.
        self._end_cause: wire.SessionLimitCause | None = None
        # Whether this run stopped the Session at a limit itself, rather than a stop command naming one.
        self._stopped_at_own_limit = False
        self._phase = _WorkflowPhase.STARTING
        # A new child's first task, which it accepts while it opens. Set once the Agents API vouched for the child;
        # a stop, or the Session announcing that it waits, withdraws it unless it was already accepted.
        self._first_task: _FirstTask | None = None
        self._single_turn = False
        self._child = False
        # The message Updates in flight, counted apart from command handlers: continuation waits
        # for these only after closing the binding, which ends their wait for admission.
        self._message_updates = _MessageUpdatesInFlight()
        # Serializes the receipt lookup, the Runtime admission, and the receipt update of
        # send_message, so a concurrent retry of one command sees the first receipt instead of
        # admitting again.
        self._send_message_lock = asyncio.Lock()
        self._message_receipts = message_receipts.MessageReceiptLedger()
        # Names each send_message after its idempotency key. Kept past the binding, as receipts are.
        self._session_id: str | None = None
        # The binding's carried processed callback ids, kept past the binding, so a retry of an
        # accepted answer is answered after the Session ends.
        self._processed_callback_ids: list[str] = []

    @workflows.workflow.query(name="sandbox_durability")
    def sandbox_durability(self) -> dict[str, JsonValue] | None:
        binding = self._binding
        if binding is None:
            return None
        return binding.sandbox_durability()

    @workflows.workflow.update(name="admit_command")
    async def admit_command(self, request: SendCommandRequest) -> SessionCommandResult:
        self._accepted_updates += 1
        await workflows.workflow.wait_condition(
            lambda: self._phase is not _WorkflowPhase.STARTING or self._is_first_task(request)
        )
        if self._phase is _WorkflowPhase.STARTING:
            accepted = await self._accept_first_task(request)
            if accepted is not None:
                return accepted
            await workflows.workflow.wait_condition(lambda: self._phase is not _WorkflowPhase.STARTING)
        binding = self._binding
        if binding is None or self._phase is not _WorkflowPhase.ACCEPTING_COMMANDS:
            raise command_update_refused(
                wire.SessionCommandVerdictReason.SESSION_CONTINUING
                if self._phase is _WorkflowPhase.CONTINUING
                else wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
            )
        if str(request.recipient_session_id) != binding.runtime.session_id:
            raise _invalid_command_update("Command recipient does not identify this Session")
        self._command_handlers_in_flight += 1
        try:
            command = request.command
            if isinstance(command, AgentMessageCommand):
                command = await self._open_agent_command(request, command)
                request = request.model_copy(update={"command": command})
            elif isinstance(command, InterruptTurnCommand):
                if command.parent_session_id != request.sender_session_id or command.idempotency_key != str(
                    request.command_id
                ):
                    raise _invalid_command_update("Parent interruption identities do not match authenticated routing")
            else:
                raise _invalid_command_update(
                    "This Session procedure accepts resolved agent input or parent interruption"
                )
            command_id = str(request.command_id)
            if (
                self._stop_requested
                and isinstance(command, AgentMessageCommand)
                and not binding.runtime.has_command(command_id)
                and binding.agent_command_refused_while_stopping(command)
            ):
                # A stopping Session starts no Turn, so it refuses input that would start one, with
                # the code a sender gets for a Session that has ended: a task, or a message the
                # tree's policy lets start an idle child. Decided on arrival, also while a Turn runs:
                # the stop ends that Turn before the Runtime takes the input, which would then start
                # a Turn. Results, Session-end reports and interrupts are still taken, and a command
                # it already took keeps its answer.
                return SessionCommandRejected(
                    turn_id=command.new_turn_id,
                    rejection=core_protocol.InvalidCommandRejection(
                        error=core_protocol.ProtocolError(
                            code="subagent_unavailable",
                            message="The recipient Session is stopping",
                            retryable=False,
                        )
                    ),
                )
            try:
                return await binding.receive_agent_command(command_id, command)
            except RuntimeError:
                # The Session ended while the command waited, and closing it ended that wait.
                # Raising the RuntimeError would fail the Workflow task on every replay.
                if self._phase is _WorkflowPhase.TERMINAL:
                    raise command_update_refused(
                        wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
                    ) from None
                raise
        finally:
            self._command_handlers_in_flight -= 1

    async def _open_agent_command(
        self, request: SendCommandRequest, command: AgentMessageCommand
    ) -> AgentMessageCommand:
        """Open a sealed agent request and check its identities against the authenticated routing."""

        try:
            command = await worker_content_encryption.open_agent_command(command, encrypted=self._content_encrypted)
        except (SessionDecryptionError, ValueError):
            # `from None`: Temporal stores the cause, and a validation error quotes the opened request.
            raise _invalid_command_update("The sealed agent request does not open with this worker's key") from None
        if (
            command.message.source.session_id != request.sender_session_id
            or command.message.recipient.session_id != request.recipient_session_id
        ):
            raise _invalid_command_update("Agent message identities do not match authenticated routing")
        return command

    def _is_first_task(self, request: SendCommandRequest) -> bool:
        """Whether ``request`` is the new child's first task, which it accepts while it opens."""

        first = self._first_task
        command = request.command
        return (
            first is not None
            and isinstance(command, AgentMessageCommand)
            and request.command_id == first.command_id
            and command.new_turn_id == str(first.turn_id)
        )

    async def _accept_first_task(self, request: SendCommandRequest) -> AgentMessageAccepted | None:
        """Accept the child's first task while the Session opens; `_serve` gives it to the Runtime once open.

        Opening a child takes seconds (skills, connectors, MCP tool lists). The parent's spawn waits
        for this answer, so the child answers now instead of after the open. The task is the only
        Turn a new child can start, and the Agents API already counted the child against its
        parent's subagent limit, so the answer is known: the Turn the task names starts. A repeat
        of the accepted task gets that answer, replayed, as the Runtime answers a repeat once open.
        If the Session then fails to open or refuses the task, the child fails, and the Agents API
        tells the parent that the child Session ended, with the Runtime's reason.

        Returns None when the request must wait for the open instead: a stop or the open's end
        withdrew the task first, or another command reuses its ids. It is then answered as any
        command is.
        """

        first, command = self._first_task, request.command
        if first is None or not isinstance(command, AgentMessageCommand):  # _is_first_task checked both
            return None
        if request.recipient_session_id != first.session_id:
            raise _invalid_command_update("Command recipient does not identify this Session")
        opened = await self._open_agent_command(request, command)
        if self._first_task is not first:
            return None
        if first.accepted is None:
            first.accepted = opened
            return AgentMessageAccepted(turn_id=str(first.turn_id), disposition="started")
        if opened == first.accepted:
            return AgentMessageAccepted(turn_id=str(first.turn_id), disposition="started", replayed=True)
        return None

    def _take_first_task(self) -> bool:
        """Whether the child accepted its first task while it opened; if not, the task now waits for the open.

        Called as the Session announces that it opened: a first task accepted later would follow
        the Session's idle status rather than precede it.
        """

        first = self._first_task
        if first is not None and first.accepted is None:
            self._first_task = None
        return self._first_task is not None

    async def _start_first_task(self, binding: WorkflowSessionBinding) -> None:
        """Give the Runtime the first task accepted while the Session opened, before it takes other commands."""

        first = self._first_task
        if first is not None and first.accepted is not None:
            await binding.start_accepted_first_task(str(first.command_id), first.accepted)
            self._first_task = None

    async def _await_open(self, command: wire.SessionWorkflowCommand) -> None:
        """Wait for the Session to open before handling ``command``.

        A stop that arrives first withdraws the child's first task unless it was already accepted:
        the task then waits for the open and the stop, as any command does, and is refused.
        """

        if (
            self._phase is _WorkflowPhase.STARTING
            and isinstance(command, wire.SystemCommand)
            and command.action == "stop"
            and self._first_task is not None
            and self._first_task.accepted is None
        ):
            self._first_task = None
        while self._phase is _WorkflowPhase.STARTING:
            await workflows.workflow.wait_condition(lambda: self._phase is not _WorkflowPhase.STARTING)

    @workflows.workflow.update(name="submit_command_for_verdict")
    async def submit_command_for_verdict(self, command: wire.SessionWorkflowCommand) -> wire.SessionCommandVerdict:
        """Accept or refuse a compare-and-set command or a Start, and say which.

        The Session is the only authority on which Turn is running, so the caller cannot be
        told whether its ``expected_turn_id`` still holds by anything outside this Workflow.
        Answering here rather than through a later event is what lets a refused steer be a
        refusal instead of silence, on either session protocol.

        A Start (a message naming no Turn) is refused while a Turn runs. The Runtime decides
        that as it admits the Start, which it always does during delivery, so the answer read
        back here is the Runtime's own and has no window. Session v1 publishes no entry for a
        refused Start, so this answer is the only one its caller gets. That refusal depends on
        timing, not on the Start, so it is forgotten once answered here: the same id starts a
        Turn after the running one ends, as a strict local start does. A Start delivered by
        signal keeps its refusal, so a redelivery by signal stays refused. On Session v1 a later
        Start through this Update with that id is decided again, since nothing was published
        for the signal's refusal; the legacy protocol published it, so the refusal stands there.

        The comparison is made before the command is delivered, so a refused command is never
        applied. When the Runtime resolves the command immediately, its own verdict is read
        back and wins over the comparison. Other than that Start, an exact retry of a command
        the Runtime refused gets the same refusal again.

        One window remains and is not covered: a Turn that ends between the comparison and a
        deferred resolution is reported accepted. The Runtime rejects it later, and on the
        legacy protocol the command-outcome entry still carries that; Session v1 has no such
        entry, so a late rejection is not reported there.
        """

        self._accepted_updates += 1
        await self._await_open(command)
        binding = self._binding
        if binding is None or self._phase is _WorkflowPhase.TERMINAL:
            return wire.SessionCommandVerdict(
                accepted=False,
                reason=wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS,
            )
        command_id = _command_id(command)
        if (
            command_id in self._stops_delivering
            and isinstance(command, wire.SystemCommand)
            and command.expected_turn_id is not None
        ):
            # A retry of a stop that names a Turn, while that stop is delivered, waits for the
            # delivery, which may refuse it, and then reads the answer it left: comparing the Turn
            # now would refuse it as stale once the stop ended that Turn.
            await binding.condition_waiter.wait_for_condition(lambda: command_id not in self._stops_delivering)
        if (
            refused := _runtime_refusal(binding, command, command_id, lambda: self._active_turn_id(binding))
        ) is not None:
            # The Runtime keeps its answer for the id, so a retry is refused as the first attempt
            # was, rather than reported as a command already taken. A Start refused here because a
            # Turn was running was delivered by signal. Session v1 published nothing for that
            # refusal, so this caller is the first to hear of it: the Start is decided again now.
            # The legacy protocol published the refusal, so it stands there.
            if not (
                binding.session_v1
                and command_id is not None
                and refused.reason == wire.SessionCommandVerdictReason.TURN_ACTIVE
            ):
                return refused
            await binding.runtime.forget_running_start_refusal(command_id)
            # Read again: another Update for this id may have forgotten the refusal first, while
            # this one waited for the Runtime, and started the Turn. The refusal read above is
            # then stale, and the checks below report that Start as taken.
            if (
                refused := _runtime_refusal(binding, command, command_id, lambda: self._active_turn_id(binding))
            ) is not None:
                return refused
        if _command_was_observed(binding, command_id) or (
            command_id in self._stops_delivering
            and isinstance(command, wire.SystemCommand)
            and command.expected_turn_id is None
        ):
            # Checked before the phase: an exact retry of a command already taken is idempotent
            # whatever the Session is doing now, and reporting it refused would make a steer that
            # landed look like it did not. A stop being delivered that names no Turn is taken, also
            # while it waits for the Runtime to close its message intake; one that names a Turn
            # waited above for its delivery.
            return wire.SessionCommandVerdict(
                accepted=True,
                reason=wire.SessionCommandVerdictReason.ALREADY_OBSERVED,
            )
        if self._phase is _WorkflowPhase.CONTINUING:
            # A continue-as-new is in flight, so this command would be handed to the next run
            # and applied there without its Turn ever being compared. Refuse rather than
            # report an acceptance the comparison did not actually back.
            return wire.SessionCommandVerdict(
                accepted=False,
                reason=wire.SessionCommandVerdictReason.SESSION_CONTINUING,
            )
        if self._session_stopping and isinstance(command, wire.MessageCommand) and command.expected_turn_id is None:
            # A stop was taken, so the Session runs no new Turn: a Start is refused, as the message
            # Update refuses one. An idle stop leaves the phase open until the serve loop ends, so
            # the phase alone would accept a Start that never runs. A steer into the running Turn
            # is still compared below.
            return wire.SessionCommandVerdict(
                accepted=False,
                reason=wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS,
            )

        expected_turn_id = (
            command.expected_turn_id if isinstance(command, wire.MessageCommand | wire.SystemCommand) else None
        )
        active_turn_id = self._active_turn_id(binding)
        if expected_turn_id is not None and expected_turn_id != active_turn_id:
            if (
                isinstance(command, wire.SystemCommand)
                and command.action in ("stop", "interrupt")
                and binding.runtime.holds_idle_starts_after_stop
            ):
                # The stop ends no Turn, but under the experimental `hold_after_stop` it still holds
                # the Turns the agent would start on its own until the controller's next one (ADR
                # 0042). The answer stays stale. Each stale stop mints its own replay-stable id:
                # `turn/interrupt` derives `command_id` from `expected_turn_id`, so reusing it would
                # make a second stale stop of that Turn derive child-hold ids the children already took.
                await binding.runtime.hold_idle_starts_for_stale_stop(
                    expected_turn_id,
                    stop_id=str(workflows.workflow.uuid4() if temporalio.workflow.in_workflow() else uuid4()),
                )
            return wire.SessionCommandVerdict(
                accepted=False,
                reason=wire.SessionCommandVerdictReason.STALE_TURN,
                active_turn_id=active_turn_id,
            )

        refusal = await self._submit(command)
        if refusal is wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS:
            # The Session ended while the command was delivered; its closed Runtime has no Turn to name.
            return wire.SessionCommandVerdict(accepted=False, reason=refusal)
        if refusal is not None:
            # Full intake dropped the command and published its rejection; reporting the
            # comparison alone would call a command that was never applied accepted.
            return wire.SessionCommandVerdict(
                accepted=False,
                reason=refusal,
                active_turn_id=self._active_turn_id(binding),
            )
        if (
            refused := _runtime_refusal(binding, command, command_id, lambda: self._active_turn_id(binding))
        ) is not None:
            # The Runtime resolved the command while it was being delivered and refused it, which
            # happens when resolution is immediate, and always for a Start. Reporting the
            # comparison alone would call that accepted.
            if refused.reason == wire.SessionCommandVerdictReason.TURN_ACTIVE and command_id is not None:
                # The caller is told now, so the id stays free for a retry once the Turn ends.
                await binding.runtime.forget_running_start_refusal(command_id)
            return refused
        return wire.SessionCommandVerdict(accepted=True, active_turn_id=active_turn_id)

    @workflows.workflow.update(name=wire.SEND_MESSAGE_UPDATE_NAME)
    async def send_message(self, message: SendMessageInput) -> wire.SessionMessageVerdict:
        """Start a Turn or steer the running one with one message, and name that Turn.

        While Harness cannot take user input, the Update waits a bounded time, then refuses
        the message as busy with nothing applied, so the caller retries the same key.
        A retry of an accepted message gets the original Turn back, whatever its content (ADR 0049).
        A single-turn Session refuses every message, steers included. A message of context only
        never waits, and its verdict names no entry and no Turn.
        """

        self._accepted_updates += 1
        return await self._take_message(message)

    @workflows.workflow.update(name=wire.START_TURN_UPDATE_NAME)
    async def start_turn(self, message: StartTurnInput) -> wire.SessionMessageVerdict:
        """Start a Turn named after ``command_id``, only while no Turn runs.

        The Runtime decides at admission, so a running Turn answers ``turn_active`` and nothing
        is kept: the same id starts the Turn once the running one ends, as a strict local start
        does. A retry of an accepted start replays its Turn, as does a start the ``/commands``
        path took under the same id, whatever its message (ADR 0049).
        """

        self._accepted_updates += 1
        return await self._take_message(message)

    @workflows.workflow.update(name=wire.STEER_TURN_UPDATE_NAME)
    async def steer_turn(self, message: SteerTurnInput) -> wire.SessionMessageVerdict:
        """Steer ``expected_turn_id``, only while it is the active Turn.

        The Runtime compares and commits under its input lock, so a Turn that ends first answers
        ``stale_turn`` and nothing is applied. A steer of context only is never stale and never
        starts or extends a Turn: it joins the running Turn's model context, or waits for the next
        Turn and names none. While Harness cannot take user input, it answers
        ``session_busy`` at once, as the local runtime does. A retry of an accepted steer replays
        it, as does a steer the ``/commands`` path took under the same id.
        """

        self._accepted_updates += 1
        return await self._take_message(message)

    @contextlib.asynccontextmanager
    async def _verdict_update(self, kind: _MessageUpdateKind) -> AsyncIterator[None]:
        """Count a client's Update that answers with a verdict, from its start, and wait for the Session to start.

        Counted from the start, so the Workflow does not return before the Update answers, and an inbound event that
        runs while the Update waits for the Session to start (after a Continue-As-New) sees it as what it is.
        """

        try:
            with self._message_updates.counting(kind):
                while self._phase is _WorkflowPhase.STARTING:
                    await workflows.workflow.wait_condition(lambda: self._phase is not _WorkflowPhase.STARTING)
                yield
        finally:
            # A message refused after a dropped opening event leaves the Session with nothing to do.
            self._check_dropped_opener_later()

    async def _take_message(self, message: MessageUpdateInput) -> wire.SessionMessageVerdict:
        # Every outcome is a verdict: an ApplicationError would read as the input schema's refusal,
        # which the control plane takes as nothing applied.
        # A steer joins the active Turn (or holds context for the next Turn) or is refused: it never
        # starts one. A context-only send_message starts a Turn when idle (ADR 0042), so it counts as
        # a message.
        turnless = isinstance(message, SteerTurnInput)
        async with self._verdict_update("turnless" if turnless else "message"):
            if self._session_id is None:
                # The Session failed before it could take commands.
                return _refuse_message(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
            try:
                message = await worker_content_encryption.open_user_message(message, encrypted=self._content_encrypted)
            except (SessionDecryptionError, ValueError):
                # A sealed part that does not open with this worker's key: nothing is applied.
                return _refuse_message(wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
            # Taken before the lock, so the lock wait counts against the SDK's busy wait too.
            busy_deadline = asyncio.get_running_loop().time() + wire.SEND_MESSAGE_BUSY_WAIT_SECONDS
            if isinstance(message, SendMessageInput):
                command_id = message_command_id(self._session_id, message.idempotency_key)
                if message.context_only:
                    # Never busy: it starts a Turn or steers the running one in every phase, so it
                    # skips the lock. The Runtime dedupes by id.
                    return await self._decide_message(message, command_id=command_id, busy_deadline=busy_deadline)
                # Holding the lock while busy keeps concurrent messages in arrival order.
                async with self._send_message_lock:
                    return await self._decide_message(message, command_id=command_id, busy_deadline=busy_deadline)
            # A start or steer replays by id alone (ADR 0049). Neither waits, so both skip the lock a
            # busy send_message holds, as on the local runtime. The Runtime dedupes a concurrent retry
            # by id.
            return await self._decide_message(message, command_id=str(message.command_id), busy_deadline=busy_deadline)

    async def _decide_message(
        self,
        message: MessageUpdateInput,
        *,
        command_id: str,
        busy_deadline: float,
    ) -> wire.SessionMessageVerdict:
        message_entry_id = command_id if message.message_entry_id is None else message.message_entry_id
        content: list[core_protocol.ContentBlock] | None
        context_messages: list[ContextMessage] = []
        try:
            if not isinstance(message, SteerTurnInput) and isinstance(message.output_type, EncryptedValue):
                # This worker cannot decrypt a sealed output type, so it refuses the message.
                raise ValueError("encrypted output type")
            blocks, contexts = read_user_message(message)
            content = to_core_content(blocks)
            context_messages = [ContextMessage(content=to_core_content(context.content)) for context in contexts]
        except ValueError:
            content = None
        context_only = _is_context_only(message)
        context_only_steer = isinstance(message, SteerTurnInput) and message.context_only
        while True:
            # Before the stop check, so a retry of an accepted message is not refused for a later stop.
            receipt = self._message_receipts.get(command_id)
            if receipt is not None:
                # A retry replays by id alone, whatever its content (ADR 0049).
                if receipt.refused:
                    return _refuse_message(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
                if receipt.rejected:
                    return _refuse_message(
                        wire.SessionCommandVerdictReason.MESSAGE_REJECTED,
                        code=receipt.rejection_code,
                        message=receipt.rejection_message,
                    )
                if receipt.context_delivered:
                    if context_only:
                        # Held without a Turn, so it names no Turn.
                        return wire.SessionMessageVerdict(accepted=True)
                    # The key delivered context, which names no Turn, and a message must name one.
                    # This checks the request's kind, not its content.
                    return _refuse_message(wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
                if receipt.turn_id is not None:
                    if context_only:
                        # Context names the Turn it started or steered and no entry, also under a
                        # key that a message named first.
                        return _accept_message(None, turn_id=receipt.turn_id, steered=receipt.steered)
                    # Set with turn_id on this build; the check only narrows the type.
                    first_entry_id = (
                        receipt.message_entry_id if receipt.message_entry_id is not None else message_entry_id
                    )
                    return _accept_message(first_entry_id, turn_id=receipt.turn_id, steered=receipt.steered)
            binding = self._binding
            # A single-turn Session admits only its initial message, before any handler runs, and
            # non-extending context steers, which its Hooks steer into that Turn.
            if binding is None or self._session_stopping or (self._single_turn and not context_only_steer):
                return _refuse_message(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
            if context_only and self._child:
                # Only the Session's own Hooks send context alone, and the Session API takes no
                # message/send or turn/steer for a subagent's Session, so neither does its Hook.
                return _refuse_message(wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
            if not binding.session_v1 and not context_only_steer:
                # Only Session v1 rows carry Session content blocks; the controller checks this first.
                # A context-only steer publishes no row, so a Hook sends it in any Session.
                # The Session is open but can never take this message: final, but not closed.
                return _refuse_message(wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
            if content is None:
                # After the replay and the stop check, so an accepted key keeps its answer and a
                # closed Session answers as closed, and before any wait, since no Turn can run it.
                # The rejected receipt reserves the key: a retry is rejected again, as for a message
                # Harness rejects.
                if receipt is None:
                    receipt = self._message_receipts.begin(command_id)
                receipt.rejected = True
                return _refuse_message(wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
            if receipt is None and _command_was_observed(binding, command_id):
                # The same command, sent first through /commands, before Continue-As-New, or with a
                # receipt the ledger has since dropped: join it for its answer. The join names the
                # entry the Runtime kept for the key's first command.
                break
            if self._phase is _WorkflowPhase.CONTINUING:
                return _refuse_message(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
            # Only send_message waits: a start would be refused while a Turn runs, and a steer
            # answers busy at once, as the local runtime does. Context only never waits: Harness
            # takes it in every phase, so a pre-agent Hook can steer it into its own Turn.
            if not isinstance(message, SendMessageInput) or context_only or not _session_is_busy(binding):
                break
            # Busy: nothing is buffered, so a refusal leaves no trace.
            if not await self._wait_out_busy_session(binding, busy_deadline):
                return _refuse_message(wire.SessionCommandVerdictReason.SESSION_BUSY)

        if receipt is None:
            # Stored before admission, so a message carried across Continue-As-New keeps its receipt.
            receipt = self._message_receipts.begin(command_id)
        if isinstance(message, SteerTurnInput) and not binding.runtime.has_command(command_id):
            # One the Runtime holds, buffered by /commands in this run or carried from the last, is
            # joined below instead, so it applies once.
            return await self._commit_steer(
                binding,
                message,
                content=content,
                context_messages=context_messages,
                command_id=command_id,
                message_entry_id=message_entry_id,
                receipt=receipt,
            )
        try:
            result = await binding.receive_message(
                message,
                content=content,
                context_messages=context_messages,
                command_id=command_id,
                message_entry_id=message_entry_id,
            )
        except RuntimeError:
            # Closing the binding ends the wait for admission.
            if (reason := closed_intake_reason(self._phase)) is not None:
                return _refuse_message(reason)
            raise
        except temporalio.exceptions.ActivityError as error:
            # A row of the admission pass failed to publish: this message's or another command's.
            # The Runtime keeps an admitted message pending and publishes its row in the driver's
            # next admission pass; a retry with the same id replays the admission.
            logger.warning(
                "Message receipt row not published; a retry replays the admission",
                command_id=command_id,
                error_type=type(error).__name__,
            )
            return _refuse_message(wire.SessionCommandVerdictReason.RECEIPT_UNPUBLISHED)
        if isinstance(result, wire.SessionCommandVerdictReason):
            # Full intake took nothing, so the same message can be sent again.
            return self._refuse_unapplied(command_id, result)
        if is_session_stopping_refusal(result):
            # The stop came first: the Runtime committed nothing and keeps its refusal of the
            # buffered command. The receipt stays too, so a retry stays refused, also after
            # Continue-As-New.
            receipt.refused = True
            self._message_receipts.keep(command_id, receipt)
            return _refuse_message(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
        if isinstance(result, SessionCommandRejected) and isinstance(message, StartTurnInput):
            if _is_running_start_refusal(result.rejection):
                # Named so the caller can wait for that Turn and retry. The Runtime took it at
                # admission: the Turn can end before this handler resumes.
                active_turn_id = result.active_turn_id
                if active_turn_id is None:
                    # A refusal replayed from its receipt names no Turn. The replay did not yield,
                    # so the running Turn read now is the one that blocks this id, as on /commands.
                    active_turn_id = binding.runtime.inspection.active_turn_id
                # The caller is told now, so the id starts a Turn once the running one ends.
                await binding.runtime.forget_running_start_refusal(command_id)
                return self._refuse_unapplied(
                    command_id, wire.SessionCommandVerdictReason.TURN_ACTIVE, active_turn_id=active_turn_id
                )
        if isinstance(result, SessionCommandRejected) and isinstance(message, SteerTurnInput):
            # Only a steer /commands took gets here; that path reports Core's refusal as stale too.
            return self._refuse_unapplied(command_id, wire.SessionCommandVerdictReason.STALE_TURN)
        if not isinstance(result, SessionCommandAccepted):
            # Harness applied nothing and keeps this answer for the command id, so a retry is
            # rejected the same way rather than refused as an id another command took. Core's
            # invalid_command gets here, and the Runtime's refusal of the message's Turn format,
            # whose code and words the verdict carries: the caller learns the format is the cause.
            receipt.rejected = True
            if (format_refusal := _output_type_refusal(result)) is not None:
                receipt.rejection_code, receipt.rejection_message = format_refusal
            return _refuse_message(
                wire.SessionCommandVerdictReason.MESSAGE_REJECTED,
                code=receipt.rejection_code,
                message=receipt.rejection_message,
            )
        return self._accept_admitted(message, command_id, result, message_entry_id=message_entry_id, receipt=receipt)

    async def _commit_steer(
        self,
        binding: WorkflowSessionBinding,
        message: SteerTurnInput,
        *,
        content: list[core_protocol.ContentBlock],
        context_messages: list[ContextMessage],
        command_id: str,
        message_entry_id: HistoryEntryId,
        receipt: continuation.MessageReceiptRecord,
    ) -> wire.SessionMessageVerdict:
        """Steer the named Turn under the Runtime's input lock, and answer the commit.

        The Runtime keeps no answer for a steer it refuses here, so the ledger keeps none either.
        A committed steer keeps its receipt, even when its row is not published.
        """

        try:
            result = await binding.steer_active_turn(
                message,
                content=content,
                context_messages=context_messages,
                command_id=command_id,
                message_entry_id=message_entry_id,
            )
        except RuntimeError:
            # Closing the binding refuses the commit. Nothing was buffered, so no run holds the steer.
            if self._phase is _WorkflowPhase.CONTINUING:
                return self._refuse_unapplied(command_id, wire.SessionCommandVerdictReason.SESSION_CONTINUING)
            if self._phase is _WorkflowPhase.TERMINAL:
                return self._refuse_unapplied(
                    command_id, wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
                )
            raise
        except temporalio.exceptions.ActivityError as error:
            # The steer is committed but its row is not. The receipt stays, so /commands sees the
            # id as taken: the Runtime keys a direct commit apart from what has_command reads. Its
            # Turn stays unset, so a retry commits again, which the Runtime replays, and publishes
            # the row.
            receipt.committed = True
            self._message_receipts.keep(command_id, receipt)
            logger.warning(
                "Steer receipt row not published; a retry publishes it",
                command_id=command_id,
                error_type=type(error).__name__,
            )
            return _refuse_message(wire.SessionCommandVerdictReason.RECEIPT_UNPUBLISHED)
        if isinstance(result, wire.SessionCommandVerdictReason):
            return self._refuse_unapplied(command_id, result)
        if isinstance(result, SessionCommandAccepted):
            return self._accept_admitted(
                message, command_id, result, message_entry_id=message_entry_id, receipt=receipt
            )
        if (
            isinstance(result, SessionCommandRejected)
            and isinstance(result.rejection, core_protocol.InvalidCommandRejection)
            and result.rejection.error.code == TURN_NOT_ACTIVE_CODE
        ):
            return self._refuse_unapplied(command_id, wire.SessionCommandVerdictReason.STALE_TURN)
        if is_session_stopping_refusal(result):
            return self._refuse_unapplied(command_id, wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
        if _session_is_busy(binding):
            # A pre-agent Hook started after the busy check: refused for now only.
            return self._refuse_unapplied(command_id, wire.SessionCommandVerdictReason.SESSION_BUSY)
        return self._refuse_unapplied(command_id, wire.SessionCommandVerdictReason.MESSAGE_REJECTED)

    def _accept_admitted(
        self,
        message: MessageUpdateInput,
        command_id: str,
        result: SessionCommandAccepted,
        *,
        message_entry_id: HistoryEntryId,
        receipt: continuation.MessageReceiptRecord,
    ) -> wire.SessionMessageVerdict:
        # A concurrent copy of this start or steer may have been refused and dropped the receipt.
        self._message_receipts.keep(command_id, receipt)
        context_only = _is_context_only(message)
        if context_only and result.turn_id is None:
            # Held for the next Turn, so it names no Turn. It stays accepted while the Session
            # stops.
            receipt.context_delivered = True
            return wire.SessionMessageVerdict(accepted=True)
        if result.turn_id is None:
            # The Runtime replayed a context-only command under this id, which names no Turn: the key
            # delivered context, and a message must name a Turn. This checks the request's kind, not
            # its content.
            receipt.context_delivered = True
            return _refuse_message(wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
        # The Runtime committed the message and published its rows, so it stays accepted while the
        # Session stops, and a retry replays that answer. A message that starts a Turn names that
        # Turn; a steer, or a send the Runtime joined to the active Turn, names the running Turn.
        # Context only does so too (ADR 0042), but names no entry.
        joined_running_turn = isinstance(message, SteerTurnInput) or result.steered
        receipt.turn_id = result.turn_id
        receipt.steered = joined_running_turn
        if context_only:
            # Keep the entry id if the Runtime replayed a message that this key named first, so the
            # message's retry still gets it (ADR 0049).
            receipt.message_entry_id = result.message_entry_id
            return _accept_message(None, turn_id=result.turn_id, steered=joined_running_turn)
        # The entry of the key's first message, which every retry names too: the Runtime keeps it
        # with the command, also for a command this call joined.
        first_entry_id = result.message_entry_id if result.message_entry_id is not None else message_entry_id
        receipt.message_entry_id = first_entry_id
        return _accept_message(first_entry_id, turn_id=result.turn_id, steered=joined_running_turn)

    def _refuse_unapplied(
        self, command_id: str, reason: wire.SessionCommandVerdictReason, *, active_turn_id: str | None = None
    ) -> wire.SessionMessageVerdict:
        """Refuse a message that left no answer behind, dropping its receipt so a retry starts over."""

        self._message_receipts.discard_unanswered(command_id)
        return _refuse_message(reason, active_turn_id=active_turn_id)

    @workflows.workflow.update(name=wire.UPSERT_INSTRUCTIONS_UPDATE_NAME)
    async def upsert_instructions(self, change: UpsertInstructionsInput) -> wire.SessionCommandVerdict:
        """Set the instructions held under ``change.key``; the model reads them at its next call.

        Starts no Turn, so a single-turn Session takes it too. A retry with the same idempotency
        key replays the first answer without applying the change again.
        """

        self._accepted_updates += 1
        return await self._take_instructions(change)

    @workflows.workflow.update(name=wire.DELETE_INSTRUCTIONS_UPDATE_NAME)
    async def delete_instructions(self, change: DeleteInstructionsInput) -> wire.SessionCommandVerdict:
        """Remove the instructions held under ``change.key``, as ``upsert_instructions`` sets them."""

        self._accepted_updates += 1
        return await self._take_instructions(change)

    async def _take_instructions(self, change: InstructionsUpdateInput) -> wire.SessionCommandVerdict:
        async with self._verdict_update("turnless"):
            return await admit_instructions(
                change,
                session_id=self._session_id,
                binding=self._binding,
                child=self._child,
                stopping=self._session_stopping,
                phase=lambda: self._phase,
            )

    @workflows.workflow.update(name=wire.ADD_SESSION_INBOUND_UPDATE_NAME)
    async def add_session_inbound(self, inbound: WorkerSessionInbound) -> AddSessionInboundResult:
        """Add one inbound to the Session's own, once the controller set it up: its id, or a refusal.

        Every refusal is a result. Only a continuing Session raises, from the validator or the handler, so the sender
        sends the same inbound to the next run. Adding an inbound the Session holds, with the same class and fields,
        answers its id.
        """

        self._accepted_updates += 1
        async with self._verdict_update("turnless"):
            refused = self._session_inbounds_refusal()
            if refused is not None:
                return AddSessionInboundResult(refusal=worker_session_inbounds.refusal(refused))
            return await self._session_inbounds.add(inbound, declared=self._reserved_inbound_ids())

    @add_session_inbound.validator  # type: ignore[attr-defined] # Temporal's update handler, typed as a Callable by the Workflow SDK
    def _validate_add_session_inbound(self, _inbound: WorkerSessionInbound) -> None:
        self._refuse_session_inbounds_change_while_continuing()

    @workflows.workflow.update(name=wire.REMOVE_SESSION_INBOUND_UPDATE_NAME)
    async def remove_session_inbound(self, change: RemoveSessionInboundInput) -> RemoveSessionInboundResult:
        """Remove one of the Session's own inbounds, or its origin: whether it held it, or a refusal.

        Removing the origin, the agent inbound the router started the Session for, frees its route: the next event
        for it starts a new Session. As ``add_session_inbound``, only a continuing Session raises. An inbound of its
        own the Session holds is removed even on a build that refuses them, such as one carried over from an earlier
        build when the agent began to act as its user.
        """

        self._accepted_updates += 1
        async with self._verdict_update("turnless"):
            refused = self._session_inbounds_refusal(removing=change.inbound_id)
            if refused is not None:
                return RemoveSessionInboundResult(refusal=worker_session_inbounds.refusal(refused))
            return await self._session_inbounds.remove(
                change.inbound_id,
                origin=self._inbound_start.inbound_id if self._inbound_start is not None else None,
            )

    @remove_session_inbound.validator  # type: ignore[attr-defined] # Temporal's update handler, typed as a Callable by the Workflow SDK
    def _validate_remove_session_inbound(self, change: RemoveSessionInboundInput) -> None:
        # The payload may reach the validator as JSON, as for ``_validate_inbound_event``.
        raw: object = change
        inbound_id = raw.get("inbound_id") if isinstance(raw, dict) else getattr(raw, "inbound_id", None)
        self._refuse_session_inbounds_change_while_continuing(
            removing=inbound_id if isinstance(inbound_id, str) else None
        )

    @workflows.workflow.query(name=wire.LIST_SESSION_INBOUNDS_QUERY_NAME)
    def list_session_inbounds(self) -> list[str]:
        """The ids of the Session's inbounds: its origin first, unless it removed it, then its own in added order."""

        return self._session_inbounds.ids(self._inbound_start.inbound_id if self._inbound_start is not None else None)

    def _refuse_session_inbounds_change_while_continuing(self, *, removing: str | None = None) -> None:
        # Retryable: the next run holds the same inbounds and takes the change. Any other refusal is a result, from
        # the handler, which sees what the validator cannot in a run's first Workflow Task, such as a child Session.
        if self._phase is not _WorkflowPhase.CONTINUING:
            return
        if self._never_holds_inbounds_refusal(removing) is not None:
            # Every run refuses it: the handler answers its code now rather than the sender retrying it to no end.
            return
        raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_CONTINUING)

    def _reserved_inbound_ids(self) -> frozenset[str]:
        """The ids no inbound of the Session's own may take: the agent's declared ones, and its origin's, which a deploy
        may have dropped since, and which stays the origin's once released, so the list, a remove and an event never
        mistake one for the other."""

        origin = self._inbound_start.inbound_id if self._inbound_start is not None else None
        declared = type(self)._inbound_ids
        return declared if origin is None or origin in declared else declared | {origin}

    def _never_holds_inbounds(self, *, child: bool, encrypted: bool, single_turn: bool) -> str | None:
        """Why this Session can never hold inbounds of its own, or None: the one order of these refusals, for its start
        and for each later change."""

        if type(self)._session_inbounds_refused is not None:
            return type(self)._session_inbounds_refused
        if child:
            return ChannelRefusalCode.CHILD_SESSION
        if encrypted:
            # An event reaches the Session as the controller got it, and its handler's Activity is not sealed.
            return ChannelRefusalCode.ENCRYPTED_SESSION
        if single_turn:
            # A single-turn Session ends after its only Turn: no event of an inbound it adds would ever prompt it.
            return WorkflowChannelRefusalCode.SESSION_ENDING
        return None

    def _never_holds_inbounds_refusal(self, removing: str | None) -> str | None:
        """``_never_holds_inbounds`` for this Session's change, None for the removal of an inbound of its own it holds:
        a build that refuses them may hold some carried over from an earlier build, which must stay removable."""

        if removing is not None and self._session_inbounds.stored(removing) is not None:
            return None
        return self._never_holds_inbounds(
            child=self._child, encrypted=self._content_encrypted, single_turn=self._single_turn
        )

    def _session_inbounds_refusal(self, *, removing: str | None = None) -> str | None:
        """Why the Session takes no change to its inbounds now, after it started, or None. ``removing`` is the id a
        remove names."""

        never = self._never_holds_inbounds_refusal(removing)
        if never is not None:
            # Before CONTINUING: the next run would refuse it all the same.
            return never
        if self._phase is _WorkflowPhase.CONTINUING:
            # The validator let it through before the Session began to continue: the next run takes it.
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        if self._binding is None or self._phase is not _WorkflowPhase.ACCEPTING_COMMANDS or self._session_stopping:
            return WorkflowChannelRefusalCode.SESSION_ENDING
        return None

    async def _apply_start_inbounds(self, params: wire.SessionWorkflowStartInput, *, child: bool) -> None:
        """Take the inbounds the start request gave, or end the Session failed before it opens.

        Raises:
            SessionChannelsRefusedError: when the Session or the controller refused one of them.
        """

        if params.channels is None or not params.channels.inbounds:
            return
        refused = self._never_holds_inbounds(
            child=child, encrypted=params.content_encrypted, single_turn=_single_turn(params)
        )
        start_refusal = (
            worker_session_inbounds.refusal(refused)
            if refused is not None
            else await self._session_inbounds.apply_start(
                params.channels.inbounds, declared=self._reserved_inbound_ids()
            )
        )
        if start_refusal is not None:
            raise SessionChannelsRefusedError(start_refusal)

    @workflows.workflow.update(name=wire.DELIVER_INBOUND_EVENT_UPDATE_NAME)
    async def deliver_inbound_event(self, delivery: InboundEventDelivery) -> JsonValue:
        """Run the handler of one of the agent's inbounds on one event, then start or steer a Turn with its prompt.

        The handler runs in one local activity, so it never runs in Workflow code, and a replay reads its prompt
        from history. One handler runs at a time, in delivery order. A prompt starts a Turn, or joins the running
        one; a handler that sends none drops the event, and one that fails on every attempt fails the Update with
        ``INBOUND_HANDLER_FAILED``, its event counted as handled. The validator refuses an event the Session
        handled, and a second delivery while the first runs waits for it, then answers; both answer
        ``INBOUND_HANDLER_FAILED`` again when the handler failed. A Session that is continuing or ending refuses the
        event with the reason as the message, so the router delivers it again later.
        """

        self._accepted_updates += 1
        with self._message_updates.counting("inbound"):
            await self._handle_inbound_event(delivery)
        # Annotated JsonValue, since the Workflow SDK refuses an Update annotated None: it answers null.
        return None

    @deliver_inbound_event.validator  # type: ignore[attr-defined] # Temporal's update handler, typed as a Callable by the Workflow SDK
    def _validate_inbound_event(self, delivery: InboundEventDelivery) -> None:
        # Runs before the Update is accepted, so an event refused here stays out of history. Temporal checks that
        # its parameters are the Update's, but passes the payload as the Workflow SDK's wrapper takes it: JSON.
        raw: object = delivery
        inbound_id = raw.get("inbound_id") if isinstance(raw, dict) else getattr(raw, "inbound_id", None)
        dedup_key = raw.get("dedup_key") if isinstance(raw, dict) else getattr(raw, "dedup_key", None)
        if not isinstance(inbound_id, str):
            raise inbound_handlers.inbound_not_declared()
        key = inbound_event_key(inbound_id, dedup_key) if isinstance(dedup_key, str) else None
        known = self._inbound_ledger.known(key) if key is not None else "new"
        handled = known != "new"
        if not handled and (self._phase is not _WorkflowPhase.STARTING or type(self)._session_inbounds_refused):
            # While the Session starts, the validator sees none of its restored state (in a run's first Workflow
            # Task, Temporal validates Updates before the Workflow runs), so it lets any id through and the handler
            # checks it once started: such an event is in history even when refused. A Session that never holds
            # inbounds of its own needs no restored state to check one.
            self._check_inbound_id(inbound_id)
        # Before the phase checks: an event this Session handled was delivered, whatever the Session does now.
        inbound_handlers.refuse_handled_event(known)
        if self._phase is _WorkflowPhase.CONTINUING:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        if self._session_stopping:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)

    def _check_inbound_id(self, inbound_id: str) -> None:
        """Refuse an event for an inbound the Session does not hold: neither one its agent declares, its origin
        once it removed it excepted, nor one of its own. An event for an inbound being added is refused for now.

        The validator's order: it runs on the running code, never on replay, so an id the code declares is taken
        first, even while an own inbound of that id is being added."""

        origin = self._inbound_start.inbound_id if self._inbound_start is not None else None
        released = self._session_inbounds.origin_released and inbound_id == origin
        if released:
            raise inbound_handlers.inbound_not_declared()
        # The agent's declared inbounds first: an own inbound added under an id a later release declares never
        # takes that inbound's events. On a build that refuses inbounds of its own, the Session takes none of the
        # events of those it carried over from an earlier build, until it removes them.
        own = type(self)._session_inbounds_refused is None and self._session_inbounds.stored(inbound_id) is not None
        if inbound_id in type(self)._inbound_ids or own:
            return
        if self._session_inbounds.pending(inbound_id):
            # The controller set up the inbound's trigger before the Session heard its answer: deliver it again. The
            # contract has no reason for this, so it reuses the one the router already delivers again on.
            raise _InboundRefusedForNow(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        raise inbound_handlers.inbound_not_declared()

    async def _check_inbound_id_as_recorded(self, inbound_id: str) -> None:
        """``_check_inbound_id`` from the handler, which replay runs again: the agent's declared ids are the ones
        history recorded, not the code's, so a Session replays as it ran on a later deploy that declares or drops an
        inbound.

        The handler's order: its own inbounds first, held or being added, then, only for an id it does not hold, the
        declared ids as history recorded their read (a local activity), so a replay or a redeploy cannot change the
        verdict."""

        origin = self._inbound_start.inbound_id if self._inbound_start is not None else None
        if self._session_inbounds.origin_released and inbound_id == origin:
            raise inbound_handlers.inbound_not_declared()
        # Held, as history rebuilds it: a run's build, which may refuse inbounds of its own, was checked live by the
        # validator.
        if self._session_inbounds.stored(inbound_id) is not None:
            return
        if self._session_inbounds.pending(inbound_id):
            raise _InboundRefusedForNow(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        # Read once per run, and again for an id the last read did not have, such as one a deploy since declares.
        if self._declared_inbound_ids is None or inbound_id not in self._declared_inbound_ids:
            self._declared_inbound_ids = await inbound_handlers.declared_inbound_ids_locally(
                type(self)._inbound_registry_name
            )
        if inbound_id not in self._declared_inbound_ids:
            raise inbound_handlers.inbound_not_declared()

    def _own_inbound(self, inbound_id: str) -> StoredSessionInbound | None:
        """The Session's own inbound an event is for, None for one its agent declares.

        Its order: the running code's declared ids first, so the agent's declared inbound wins, and the stored inbound
        only for an id the running code does not declare."""

        return None if inbound_id in type(self)._inbound_ids else self._session_inbounds.stored(inbound_id)

    async def _handle_inbound_event(self, delivery: InboundEventDelivery) -> None:
        while self._phase is _WorkflowPhase.STARTING:
            await workflows.workflow.wait_condition(lambda: self._phase is not _WorkflowPhase.STARTING)
        key = inbound_event_key(delivery.inbound_id, delivery.dedup_key)
        self._inbound_keys_in_flight.append(key)
        try:
            await self._handle_inbound_event_locked(delivery, key)
        except _InboundRefusedForNow:
            # Not an event the Session owes a delivery of: the inbound may yet be refused.
            raise
        except ApplicationError as error:
            if error.type == COMMAND_UPDATE_REFUSED_ERROR_TYPE:
                self._inbound_ledger.owe(key)
            elif error.type == inbound_handlers.INBOUND_EVENT_REFUSED_ERROR_TYPE:
                # Owed from a delivery refused for now, but its inbound is gone: no delivery will be taken.
                self._inbound_ledger.forget_owed(key)
            raise
        finally:
            self._inbound_keys_in_flight.remove(key)
            # The opening event's drop, or work that kept the Session from ending on it, is over.
            self._check_dropped_opener_later()

    async def _handle_inbound_event_locked(self, delivery: InboundEventDelivery, key: str) -> None:
        """Handle one event, one at a time."""

        async with self._inbound_lock:
            known = self._inbound_ledger.known(key)
            if known != "new":
                # Delivered again while the first delivery ran, which answered for the event: answer as it did.
                logger.info("inbound_event_duplicate", inbound_id=delivery.inbound_id, dedup_key=delivery.dedup_key)
                if known == "failed":
                    raise inbound_handlers.inbound_handler_failed()
                return
            # Before anything else reads the event: the validator let any id through while the Session started, and
            # the Session may have removed the inbound while the event waited.
            await self._check_inbound_id_as_recorded(delivery.inbound_id)
            # Before the refusals below: a delivery refused for now, such as one queued behind another while the
            # Session began to continue, keeps its place as the opening event for its next delivery.
            opener = self._inbound_ledger.take_opener(self._inbound_start, delivery)
            if not opener and self._inbound_ledger.opener_drop_pending:
                # A client's message being admitted may start a Turn: wait for its verdict, so that only a message the
                # Session took keeps the dropped handlers' state, and a refused one leaves the Session unopened.
                await workflows.workflow.wait_condition(self._client_message_decided)
            self._refuse_inbound_unless_accepting()
            binding = self._binding
            if binding is None:
                raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
            # The opening event was dropped and nothing else ran in this Session, so this event is handled as the
            # first event of a new Session, as after the router starts one: the handler gets starts_session and an
            # empty state, and an inbound with per(..., create=False) drops the event.
            unopened = self._inbound_ledger.unopened(opener=opener, has_work=self._session_has_work(binding))
            if unopened:
                logger.info(
                    "inbound_event_in_unopened_session",
                    session_id=self._session_id,
                    inbound_id=delivery.inbound_id,
                    dedup_key=delivery.dedup_key,
                )
                if binding.stateful_values.get(_INBOUND_STATE_KEY) is not None:
                    # The dropped handlers' state does not carry over. Cannot raise SavedStateTooLargeError: {} is
                    # never larger than the dict it replaces.
                    binding.stateful_values.set(_INBOUND_STATE_KEY, {})
            saved = binding.stateful_values.get(_INBOUND_STATE_KEY)
            state = saved if isinstance(saved, dict) else None
            try:
                outcome = await inbound_handlers.run_handler_locally(
                    inbound_handlers.InboundHandlerInput(
                        workflow_name=type(self)._inbound_registry_name,
                        delivery=delivery,
                        state=state,
                        starts_session=opener or unopened,
                        stored=self._own_inbound(delivery.inbound_id),
                    )
                )
            except temporalio.exceptions.FailureError as error:
                if temporalio.exceptions.is_cancelled_exception(error):
                    raise
                # The handler raised on every attempt, timed out, or refused the event: the event counts as
                # handled, the Session goes on, and the Update fails so the router shows the failure.
                logger.error(
                    "inbound_handler_failed",
                    session_id=self._session_id,
                    inbound_id=delivery.inbound_id,
                    dedup_key=delivery.dedup_key,
                    error_type=type(error.cause or error).__name__,
                    error_message=str(error.cause or error),
                )
                binding.report_inbound_event(
                    delivery, is_session_opener=opener, result=inbound_handlers.inbound_handler_failure_result(error)
                )
                self._inbound_ledger.fail(key, opener=opener)
                raise inbound_handlers.inbound_handler_failed() from None
            # The Session may have begun to continue or stop while the handler ran: the router delivers the
            # event again, to the next run or the next Session, which runs the handler again.
            self._refuse_inbound_unless_accepting()
            state_too_large = False
            if outcome.state is not None:
                try:
                    # Saved before the prompt is offered, so that the room it takes is held while the prompt waits:
                    # an admitted prompt never loses its state. A refused one gives it back below.
                    binding.stateful_values.set(_INBOUND_STATE_KEY, outcome.state)
                except SavedStateTooLargeError as error:
                    logger.error(
                        "inbound_handler_state_too_large",
                        session_id=self._session_id,
                        inbound_id=delivery.inbound_id,
                        dedup_key=delivery.dedup_key,
                        error_message=str(error),
                    )
                    state_too_large = True
            # The Workflow's intake checks the prompt's size when it is offered: only the state counts here.
            step = after_handler(prompt=outcome.prompt, too_large=state_too_large)
            if isinstance(step, DropEvent):
                if step.result == "dropped":
                    logger.info("inbound_event_dropped", inbound_id=delivery.inbound_id, dedup_key=delivery.dedup_key)
                binding.report_inbound_event(delivery, is_session_opener=opener, result=step.result)
                self._inbound_ledger.drop(key, opener=opener)
                return
            verdict = await self._admit_inbound_prompt(step.prompt, context=outcome.context, key=key)
            if isinstance(verdict, _InboundPromptTaken):
                binding.report_inbound_event(
                    delivery, is_session_opener=opener, result="handled", turn_id=verdict.turn_id
                )
                self._inbound_ledger.record(key)
                return
            refused = after_refusal(verdict.reason)
            logger.warning(
                "inbound_prompt_refused",
                session_id=self._session_id,
                inbound_id=delivery.inbound_id,
                dedup_key=delivery.dedup_key,
                reason=verdict.reason,
                code=verdict.code,
                message=verdict.message,
                dropped=isinstance(refused, DropEvent),
            )
            if outcome.state is not None:
                self._restore_inbound_state(binding, delivery, state)
            if isinstance(refused, DropEvent):
                # No delivery of this event can be admitted, such as a prompt over the size limit: drop it, as a
                # failed handler's.
                binding.report_inbound_event(delivery, is_session_opener=opener, result=refused.result)
                self._inbound_ledger.drop(key, opener=opener)
                return
            # Not admitted for now: the router delivers it again, and the handler starts from the state it had.
            raise command_update_refused(refused.reason)

    def _restore_inbound_state(
        self, binding: WorkflowSessionBinding, delivery: InboundEventDelivery, state: dict[str, JsonValue] | None
    ) -> None:
        """Give back the state a handler had before the event whose prompt the Session refused."""

        try:
            binding.stateful_values.set(_INBOUND_STATE_KEY, state if state is not None else {})
        except SavedStateTooLargeError as error:
            # Only when the handler shrank its state and other saved values grew while the prompt waited: the
            # handler's state stays as it left it, and the next delivery of the event starts from there.
            logger.error(
                "inbound_handler_state_not_restored",
                session_id=self._session_id,
                inbound_id=delivery.inbound_id,
                dedup_key=delivery.dedup_key,
                error_message=str(error),
            )

    def _client_message_decided(self) -> bool:
        """Whether no client's message that can start a Turn is being admitted, or the Session has work or no binding
        anyway, so that the message's verdict changes nothing."""

        binding = self._binding
        return not self._message_updates.client_message or binding is None or self._session_has_work(binding)

    def _session_has_work(self, binding: WorkflowSessionBinding) -> bool:
        """Whether a Turn ran, runs or waits to run in the Session, it was asked to stop, or it holds inbounds of its
        own, whose events it waits for."""

        return (
            self._turn_seen
            or binding.runtime.turn_to_interrupt is not None
            or bool(binding.runtime.turns_to_drive)
            or self._stop_requested
            or self._session_inbounds.holds_own()
        )

    def _check_dropped_opener_later(self) -> None:
        """After a dropped opening event, check a Workflow Task later whether the Session ends on it.

        Called when the drop is recorded and whenever an event or a message that kept the Session open is over, so
        the Session ends once the last of them is. In a Task of its own: ending in the Task that records a handler's
        result fails it when another delivery arrived meanwhile, and the handler then runs again in the retried Task.
        """

        if not self._inbound_ledger.opener_drop_pending or (
            self._opener_drop_check is not None and not self._opener_drop_check.done()
        ):
            return
        self._opener_drop_check = asyncio.create_task(self._end_if_only_dropped_event_after_grace())

    async def _end_if_only_dropped_event_after_grace(self) -> None:
        # A run that continued the Session checks once it takes commands.
        await workflows.workflow.wait_condition(lambda: self._phase is not _WorkflowPhase.STARTING)
        await temporalio.workflow.sleep(_FIRST_DROP_GRACE)
        self._end_if_only_dropped_event()

    def _end_if_only_dropped_event(self) -> None:
        """End a Session the router started when the event it was started for was dropped and nothing else is to do.

        It ends as completed, so the router's key is free for the next event. Not when a Turn ran or runs, or when
        the Session is stopping or continuing; not yet when another event or a client's message is being delivered,
        or an event refused for now waits for the router to deliver it again: the end of that delivery checks again.
        """

        binding = self._binding
        if self._phase is _WorkflowPhase.CONTINUING:
            # The next run checks: Continue-As-New carries the pending end.
            return
        if binding is None or self._session_has_work(binding) or self._phase is not _WorkflowPhase.ACCEPTING_COMMANDS:
            # The Session runs, or ends, for another reason: it never ends on the dropped event.
            self._inbound_ledger.opener_drop_pending = False
            return
        if (
            # Another event being delivered, or one whose prompt the Session refused for now: ending would leave its
            # next delivery no Session. A second delivery of the dropped event, which the router sends when the handler
            # outlasts its Update, answers at once and does not count.
            self._inbound_ledger.holds_session_open(self._inbound_keys_in_flight)
            # A client's message or instructions change being admitted, which the end would refuse.
            or self._message_updates.client_update
        ):
            return
        logger.info("inbound_session_ended_on_dropped_first_event", session_id=self._session_id)
        self._inbound_ledger.opener_drop_pending = False
        self._ended_on_dropped_first_event = True
        # As a stop at a limit with no Turn to interrupt: the serve loop ends without a command outcome.
        self._stop_requested = True
        binding.condition_waiter.notify_changed()

    def _refuse_inbound_unless_accepting(self) -> None:
        if self._phase is _WorkflowPhase.CONTINUING:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        if self._phase is not _WorkflowPhase.ACCEPTING_COMMANDS or self._session_stopping:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)

    async def _admit_inbound_prompt(
        self, prompt: str, *, context: str | None, key: str
    ) -> "_InboundPromptTaken | wire.SessionMessageVerdict":
        """Start a Turn with a handler's prompt, or steer the running Turn with it, as ``send_message`` does.

        Returns the Turn once the Session took the prompt, else the verdict that refused it.
        """

        message = SendMessageInput(
            message=[{"type": "text", "text": prompt}],
            # Read by the model just before the prompt, as a context entry, never as the user's words.
            context_messages=[{"content": [{"type": "text", "text": context}]}] if context is not None else [],
            # Named after the event, so a retry of this admission is the same message.
            idempotency_key=f"inbound:{key}",
            source=wire.AGENTS_SDK_COMMAND_SOURCE,
        )
        # The Workflow event loop clock is the deterministic Workflow time.
        receipt_deadline = asyncio.get_running_loop().time() + _INBOUND_RECEIPT_RETRY_LIMIT.total_seconds()
        busy_rounds = 0
        while True:
            verdict = await self._take_message(message)
            if verdict.accepted or verdict.reason == wire.SessionCommandVerdictReason.MESSAGE_CARRIED_OVER:
                # Taken, or held by the Runtime for the next run, which starts its Turn.
                return _InboundPromptTaken(turn_id=verdict.turn_id)
            if verdict.reason == wire.SessionCommandVerdictReason.SESSION_BUSY:
                # A pre-agent Hook runs, and the message waited it out as long as send_message does: again, a few
                # times, then the router delivers the event again, so later events do not pile up behind this one.
                busy_rounds += 1
                if busy_rounds < _INBOUND_BUSY_ROUNDS:
                    continue
            if (
                verdict.reason == wire.SessionCommandVerdictReason.RECEIPT_UNPUBLISHED
                and asyncio.get_running_loop().time() < receipt_deadline
            ):
                await temporalio.workflow.sleep(_INBOUND_RECEIPT_RETRY_DELAY)
                continue
            return verdict

    @workflows.workflow.update(name=wire.SUBMIT_CALLBACK_RESULT_UPDATE_NAME)
    async def submit_callback_result(
        self,
        sealed_or_plain: Annotated[
            harness_session.EncryptedCallbackResult | harness_session.CallbackResult,
            Field(union_mode="left_to_right"),
        ],
    ) -> wire.SessionCommandVerdict:
        """Answer one callback, named by its public id, and say what became of the answer.

        The callback id names the answer (ADR 0049): an id already accepted replays as accepted,
        also after the Session ended, and outputs are not compared. Otherwise the callback store
        decides. Every outcome is a verdict, as for the message Updates. Once the Session started,
        nothing awaits between the checks, so the handler needs no lock and no handler count.
        In an encrypted Session the client seals the answer; it is opened first.
        """

        self._accepted_updates += 1
        # The start restores the accepted ids, so wait for it before any check.
        while self._phase is _WorkflowPhase.STARTING:
            await workflows.workflow.wait_condition(lambda: self._phase is not _WorkflowPhase.STARTING)
        # Before opening: an accepted id replays as accepted, whatever its sealed bytes.
        if sealed_or_plain.callback_id in self._processed_callback_ids:
            return wire.SessionCommandVerdict(accepted=True, reason=wire.SessionCommandVerdictReason.ALREADY_OBSERVED)
        try:
            result = await worker_content_encryption.open_callback_result(
                sealed_or_plain, encrypted=self._content_encrypted
            )
        except (SessionDecryptionError, ValueError):
            return wire.SessionCommandVerdict(accepted=False, reason=wire.SessionCommandVerdictReason.MESSAGE_REJECTED)
        # Opening awaited, so another Update may have taken the same id meanwhile.
        if result.callback_id in self._processed_callback_ids:
            return wire.SessionCommandVerdict(accepted=True, reason=wire.SessionCommandVerdictReason.ALREADY_OBSERVED)
        binding = self._binding
        if binding is None or self._phase is _WorkflowPhase.TERMINAL:
            return wire.SessionCommandVerdict(
                accepted=False, reason=wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
            )
        submission = binding.submit_callback_result(result)
        if isinstance(submission, worker_callbacks.CallbackRejection):
            return wire.SessionCommandVerdict(
                accepted=False, reason=wire.SessionCommandVerdictReason.CALLBACK_REJECTED, message=submission.reason
            )
        if submission is not worker_callbacks.CallbackSubmission.ACCEPTED:
            return wire.SessionCommandVerdict(accepted=False, reason=_CALLBACK_REFUSAL_REASONS[submission])
        # Session v1 publishes no receipt row for an answer: the Runtime publishes its resolution.
        _record_processed_callback(self._processed_callback_ids, result.callback_id)
        return wire.SessionCommandVerdict(accepted=True)

    async def _wait_out_busy_session(self, binding: WorkflowSessionBinding, deadline: float) -> bool:
        """Return True if the busy wait ended before ``deadline``.

        Only a wake hint: the next attempt checks admission again.
        """

        # The Workflow event loop clock is the deterministic Workflow time.
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            return False
        try:
            await workflows.workflow.wait_condition(
                lambda: (
                    self._phase is not _WorkflowPhase.ACCEPTING_COMMANDS
                    or self._stop_requested
                    or not _session_is_busy(binding)
                ),
                timeout=remaining,
            )
        except TimeoutError:
            return False
        return True

    @workflows.workflow.signal(name="submit_command")
    async def submit_command(self, command: wire.SessionWorkflowCommand) -> None:
        await self._submit(command)

    async def _submit(self, command: wire.SessionWorkflowCommand) -> wire.SessionCommandVerdictReason | None:
        """Handle one command; return why it was refused (full intake, too large, or Session ended), or None."""

        await self._await_open(command)
        binding = self._binding
        if binding is None or self._phase is _WorkflowPhase.TERMINAL:
            return None
        command_id = _command_id(command)
        self._command_handlers_in_flight += 1
        try:
            if isinstance(command, wire.SystemCommand) and command.action == "stop":
                return await self._handle_stop(binding, command, command_id=command_id)
            return await self._handle_command(binding, command, command_id=command_id)
        finally:
            self._command_handlers_in_flight -= 1

    async def _handle_stop(
        self,
        binding: WorkflowSessionBinding,
        command: wire.SystemCommand,
        *,
        command_id: str | None,
    ) -> wire.SessionCommandVerdictReason | None:
        """Take a stop; refuse only one too large for the intake, before it changes the Session.

        A full intake takes the stop: the stop ends every command pending in the Session. A stop
        that arrives once another was taken joins it: the Runtime keeps its answer, and it is not
        delivered. Only when it ends a Turn that no delivered stop ends is it delivered too, so
        that the Turn does not run on: a first stop that named a Turn not running ended none.
        """

        # Drawn once, so the size check measures the stop under the id it is delivered with.
        command_id = command_id or str(workflows.workflow.uuid4() if temporalio.workflow.in_workflow() else uuid4())
        if command_id in self._stops_delivering:
            # A retry of a stop being delivered waits for it, then reads the answer it left.
            await binding.condition_waiter.wait_for_condition(lambda: command_id not in self._stops_delivering)
            return None
        if binding.runtime.has_command(command_id):
            # A retry of a stop the Runtime already answered reads that answer: it is not taken again.
            return None
        refusal = await binding.refuse_oversized_stop(command, command_id=command_id)
        if refusal is not None:
            return refusal
        # The Turn this stop ends if delivered: the one it names, else the Runtime's target.
        target = binding.runtime.turn_to_interrupt
        joined = self._stop_requested and (
            target is None or target in self._stopped_turns or command.expected_turn_id not in (None, target)
        )
        # Set before the stop is delivered, so a Turn boundary meanwhile does not continue as new.
        self._stop_requested = True
        # A joined stop naming a Turn that a stop would not end is refused, so it sets no end cause.
        refused_join = joined and command.expected_turn_id not in (None, target)
        if self._end_cause is None and not refused_join:
            # A parent that ended at a limit stops its children with the same cause.
            self._end_cause = _limit_cause(command)
            if self._end_cause is not None:
                binding.condition_waiter.notify_changed()
        if joined:
            await binding.join_stop(command, command_id=command_id)
            return None
        stopped_turn = command.expected_turn_id or target
        if stopped_turn is not None:
            self._stopped_turns.add(stopped_turn)
        self._stops_delivering.add(command_id)
        try:
            return await self._handle_command(binding, command, command_id=command_id)
        finally:
            self._stops_delivering.discard(command_id)
            binding.condition_waiter.notify_changed()

    async def _handle_command(
        self,
        binding: WorkflowSessionBinding,
        command: wire.SessionWorkflowCommand,
        *,
        command_id: str | None,
    ) -> wire.SessionCommandVerdictReason | None:
        stopping = isinstance(command, wire.SystemCommand) and command.action == "stop"
        if not isinstance(
            command,
            wire.MessageCommand | wire.CallbackResultCommand | wire.SystemCommand,
        ):
            return None
        if isinstance(command, wire.SystemCommand) and command.action != "interrupt":
            if command.action != "stop":
                return None

        if isinstance(command, wire.CallbackResultCommand):
            processed = binding.publications.processed_callback_ids
            if command_id is not None and command_id in processed:
                return None
            try:
                result = worker_callbacks.callback_result_from_command(command)
            except ValueError as error:
                # An answer with an invalid content block is refused; a signal has no reply, so the reason is logged.
                logger.warning(
                    "Refused a callback result; the callback stays open",
                    callback_id=str(command.callback_id),
                    reason=str(error),
                )
                return None
            submission = binding.submit_callback_result(result)
            if submission is not worker_callbacks.CallbackSubmission.ACCEPTED:
                return None

            await lifecycle.emit_command_receipt(
                command,
                session_id=binding.session_id,
                session_v1=binding.session_v1,
            )
            if command_id is not None:
                _record_processed_callback(processed, command_id)
            return None
        if stopping and self._phase is _WorkflowPhase.ACCEPTING_COMMANDS:
            # The Runtime commits no message from here: a Turn it committed before is interrupted,
            # and a message it has not committed yet is refused. With no Turn to interrupt yet, the
            # close waits for an admission in progress, so a Turn it starts is seen below. With
            # one, it does not wait, so the stop reaches the intake ahead of input sent after it.
            await binding.runtime.close_message_intake(wait_for_admission=binding.runtime.turn_to_interrupt is None)
            if (
                isinstance(command, wire.SystemCommand)
                and command.expected_turn_id is None
                and (committed := binding.runtime.turn_to_interrupt) is not None
            ):
                # A Turn committed while the close waited is the one this stop ends, so a later
                # stop joins this one instead of interrupting it again.
                self._stopped_turns.add(committed)
        if (
            stopping
            and isinstance(command, wire.SystemCommand)
            and command.expected_turn_id is None
            and self._phase is _WorkflowPhase.ACCEPTING_COMMANDS
            and binding.runtime.turn_to_interrupt is None
        ):
            # No Turn to interrupt: the stop ends the serve loop and is accepted, as a stop at a limit is.
            # A Turn that has ended but that its driver has not finished yet ends before the loop does.
            binding.condition_waiter.notify_changed()
            return None
        if (
            self._session_stopping
            and isinstance(command, wire.MessageCommand)
            and command.expected_turn_id is None
            and not _command_was_observed(binding, command_id)
        ):
            # A stop was taken, so the Session runs no new Turn. A Start sent by signal is refused
            # as the Updates refuse one, rather than delivered with a receipt and never run. The
            # verdict Update refuses it before it gets here. An exact retry of a Start already
            # taken is not refused.
            reason = wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
            if command_id is None:
                # Delivery names a Start sent with no id; this names it the same way, so its refusal
                # is published too. Deterministic in a Workflow; tests drive the binding outside one.
                command_id = str(workflows.workflow.uuid4() if temporalio.workflow.in_workflow() else uuid4())
            # A Start's Turn is named after its command, so the Turn id is the command id.
            await lifecycle.emit_command_outcome(
                command_id,
                outcome="rejected",
                turn_id=command_id,
                reason=reason.value,
                session_v1=binding.session_v1,
            )
            return reason
        try:
            if self._phase is _WorkflowPhase.CONTINUING:
                refusal = await binding.buffer_command(command, source_id=command_id, stops_session=stopping)
            else:
                # The product command id is the Runtime identity, so retries and receipts match it.
                refusal = await binding.deliver_command(command, source_id=command_id, stops_session=stopping)
        except RuntimeError:
            # The Session ended while delivery waited, for the Runtime's input lock or a capability
            # source's retry for example, and closing it ended that delivery. Raising here would fail
            # the Workflow task on every replay.
            if self._phase is _WorkflowPhase.TERMINAL:
                # A stop is taken: the Session it asks to stop has ended, maybe while the stop waited
                # for the input lock. Refusing it would tell the caller the Session still runs.
                return None if stopping else wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
            raise
        return refusal

    async def stop_at_limit(self, cause: wire.SessionLimitCause) -> None:
        """Stop the Session because it reached `cause`, as a stop command would."""

        self._end_cause = cause
        self._stopped_at_own_limit = True
        binding = self._binding
        if binding is not None:
            if self._phase is _WorkflowPhase.ACCEPTING_COMMANDS:
                # Set before the close, so a Turn boundary while it waits does not continue as new.
                self._stop_requested = True
                self._limit_stops_closing += 1
                try:
                    # As a stop command does, so a Turn the Runtime is starting is seen or refused,
                    # and a stop for a running Turn reaches the intake ahead of input sent after it.
                    await binding.runtime.close_message_intake(
                        wait_for_admission=binding.runtime.turn_to_interrupt is None
                    )
                    if binding.runtime.turn_to_interrupt is not None:
                        await self._submit_limit_stop(cause)
                        return
                finally:
                    self._limit_stops_closing -= 1
                    binding.condition_waiter.notify_changed()
            if binding.runtime.turn_to_interrupt is None:
                # No Turn to interrupt: end the serve loop without a command outcome for a client.
                self._stop_requested = True
                binding.condition_waiter.notify_changed()
                return
        await self._submit_limit_stop(cause)

    async def _submit_limit_stop(self, cause: wire.SessionLimitCause) -> None:
        await self._submit(
            wire.SystemCommand(
                # Deterministic in a Workflow; tests drive the binding outside one.
                command_id=workflows.workflow.uuid4() if temporalio.workflow.in_workflow() else uuid4(),
                action="stop",
                reason=_LIMIT_STOP_REASONS[cause],
                cause=cause.value,
            )
        )

    def begin_continuation(self) -> None:
        """Route new signals into the serialized handoff before cleanup awaits."""

        if self._phase is not _WorkflowPhase.ACCEPTING_COMMANDS:
            raise RuntimeError(f"Cannot continue a Workflow in phase {self._phase.value!r}")
        self._phase = _WorkflowPhase.CONTINUING

    def attach_binding(
        self, binding: WorkflowSessionBinding, *, single_turn: bool = False, child: bool = False
    ) -> None:
        if self._phase is not _WorkflowPhase.STARTING:
            raise RuntimeError(f"Cannot attach a binding in phase {self._phase.value!r}")
        self._binding = binding
        self._single_turn = single_turn
        self._child = child
        self._session_id = binding.session_id
        # Kept past the binding, so a retry of an accepted message is answered after the Session ends.
        self._message_receipts = message_receipts.MessageReceiptLedger(binding.publications.message_receipts)
        self._processed_callback_ids = binding.publications.processed_callback_ids
        self._phase = _WorkflowPhase.ACCEPTING_COMMANDS

    def mark_terminal(self) -> None:
        self._phase = _WorkflowPhase.TERMINAL
        self._binding = None

    @property
    def continuation_started(self) -> bool:
        return self._phase is _WorkflowPhase.CONTINUING

    @property
    def terminal(self) -> bool:
        return self._phase is _WorkflowPhase.TERMINAL

    @property
    def command_handlers_idle(self) -> bool:
        return self._command_handlers_in_flight == 0

    def _active_turn_id(self, binding: WorkflowSessionBinding) -> str | None:
        if self._phase is _WorkflowPhase.TERMINAL:
            # The Session ended while a command was delivered, and its closed Runtime runs no Turn.
            return None
        return binding.runtime.inspection.active_turn_id

    async def drain_command_handlers(self) -> None:
        await workflows.workflow.wait_condition(lambda: self.command_handlers_idle)

    @property
    def message_handlers_idle(self) -> bool:
        return self._message_updates.idle

    @property
    def _stop_taking_effect(self) -> bool:
        """A stop is closing the message intake or being delivered, so serving goes on until it ends."""
        return bool(self._stops_delivering) or self._limit_stops_closing > 0

    @property
    def _session_stopping(self) -> bool:
        return self._phase is _WorkflowPhase.TERMINAL or self._stop_requested


def _invalid_command_update(message: str) -> ApplicationError:
    # An ApplicationError rejects only this Update (the Workflows API answers 422); any other
    # exception would fail the Workflow Task and replay it, stalling the Session.
    return ApplicationError(message, type="INVALID_COMMAND_UPDATE", non_retryable=True)


class _InboundRefusedForNow(ApplicationError):
    """An event for an inbound the Session is adding: refused as a continuing Session refuses one, so the router
    delivers it again, but not owed a delivery, since the inbound may yet be refused."""

    def __init__(self, reason: wire.SessionCommandVerdictReason) -> None:
        super().__init__(reason.value, type=COMMAND_UPDATE_REFUSED_ERROR_TYPE, non_retryable=True)


# The start refusals that say the worker or its controller failed, not the start request.
_START_REFUSALS_TO_LOG: Final = frozenset(
    {
        WorkflowChannelRefusalCode.UNAVAILABLE.value,
        WorkflowChannelRefusalCode.NO_CONTROL_PLANE.value,
        WorkflowChannelRefusalCode.UNSUPPORTED.value,
    }
)


def _workflow_clock() -> float:
    # The Workflow event loop's clock is the deterministic Workflow time.
    return asyncio.get_running_loop().time()


def _runtime_refusal(
    binding: WorkflowSessionBinding,
    command: wire.SessionWorkflowCommand,
    command_id: str | None,
    active_turn_id: Callable[[], str | None],
) -> wire.SessionCommandVerdict | None:
    """The refusal of a message or interrupt the Runtime rejected, or None if it did not.

    Reads the active Turn only for a refusal: that read raises once a continue-as-new has closed
    the Runtime, and the verdict of a command the Runtime did not refuse does not need it.
    """

    if command_id is None or not isinstance(command, wire.MessageCommand | wire.SystemCommand):
        return None
    result = binding.runtime.get_command_result(command_id)
    if not isinstance(result, SessionCommandRejected):
        return None
    reason = wire.SessionCommandVerdictReason.STALE_TURN
    if is_session_stopping_refusal(result):
        reason = wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
    elif isinstance(command, wire.MessageCommand) and command.expected_turn_id is None:
        # A Start is refused because a Turn is running, or otherwise for good.
        reason = (
            wire.SessionCommandVerdictReason.TURN_ACTIVE
            if _is_running_start_refusal(result.rejection)
            else wire.SessionCommandVerdictReason.MESSAGE_REJECTED
        )
    return wire.SessionCommandVerdict(accepted=False, reason=reason, active_turn_id=active_turn_id())


def _steer_command(
    message: SteerTurnInput,
    *,
    content: list[core_protocol.ContentBlock],
    command_id: str,
    message_entry_id: HistoryEntryId,
    context_messages: list[ContextMessage],
) -> SteerTurnCommand:
    # A steer of context only carries no content and names no entry: the Runtime keeps it for the
    # next Turn when the named Turn no longer runs.
    return SteerTurnCommand(
        turn_id=message.expected_turn_id,
        content=None if message.context_only else content,
        message_entry_id=None if message.context_only else message_entry_id,
        context_messages=context_messages,
        idempotency_key=command_id,
    )


def _is_running_start_refusal(rejection: core_protocol.CommandRejection) -> bool:
    return isinstance(rejection, core_protocol.InvalidStateRejection) and rejection.state == "running"


_CALLBACK_REFUSAL_REASONS: dict[worker_callbacks.CallbackSubmission, wire.SessionCommandVerdictReason] = {
    worker_callbacks.CallbackSubmission.SETTLED: wire.SessionCommandVerdictReason.CALLBACK_SETTLED,
    worker_callbacks.CallbackSubmission.UNKNOWN: wire.SessionCommandVerdictReason.CALLBACK_UNKNOWN,
}


@dataclass(frozen=True, slots=True)
class _InboundPromptTaken:
    """The Session took a handler's prompt: it started or steered ``turn_id``, None while the next run holds it."""

    turn_id: str | None


def _record_processed_callback(processed: list[str], callback_id: str) -> None:
    """Remember an accepted answer by its id, within the carried window, so a retry replays."""

    processed.append(callback_id)
    del processed[:-_MAX_CARRIED_COMMAND_IDS]


def _session_is_busy(binding: WorkflowSessionBinding) -> bool:
    """Whether Harness takes no user input now, while a pre-agent Hook runs."""

    return (
        determine_active_turn_command_admission(binding.runtime.inspection) is ActiveTurnCommandAdmission.INTERRUPT_ONLY
    )


def _command_was_observed(binding: WorkflowSessionBinding, command_id: str | None) -> bool:
    if command_id is None:
        return False
    return (
        command_id in binding.publications.commands
        # Pending too: a command buffered without a publication, such as an agent message, holds the id.
        or binding.runtime.has_command(command_id)
        or command_id in binding.publications.processed_callback_ids
        or command_id in binding.publications.message_receipts
    )


# Both builders run in Workflow code on every run of a Session's chain: they must be deterministic (no I/O, clock or
# randomness) and never raise, or the Session fails at start.
# Builds a Session's request metadata from its start input, the attested caller (None for a Session that runs for no
# user) and the Session tree's root id (None for a root).
type SessionCompletionMetadataBuilder = Callable[
    [wire.SessionWorkflowStartInput, wire.Principal | None, UUID | None], Mapping[str, str]
]
# The request metadata a worker adds to the model calls of every Session it runs, for the provider's attribution:
# fixed, or built for each Session. A worker with SDK telemetry off (`AGENTS_SDK_TELEMETRY_ENABLED=false`) sends none
# of it.
type WorkerCompletionMetadata = Mapping[str, str] | SessionCompletionMetadataBuilder
# Builds the attributes a Session adds to the observation context of each of its model calls, for the worker's own
# observability sinks. Its keys override the SDK's attribution there (`customer_id`, `user_id`, ...), not the Session's
# `session_id`. It must not return `message_id` or `first_message_id`: the Harness copies them into request metadata.
type CompletionObservationAttributesBuilder = Callable[[wire.SessionWorkflowStartInput], Mapping[str, str]]


def build_workflow_class(
    *,
    name: str,
    agent: sdk_agent.AgentAuthoring,
    harness: contracts.Harness,
    subagent_policy: SubagentPolicy | None = None,
    session_control_plane: worker_control_plane.WorkflowSessionControlPlaneBinding | None = None,
    program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
    completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
    wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
    turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
    intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
    sandbox_lifecycle_factory: SandboxLifecycleFactory | None = None,
    completion_metadata: WorkerCompletionMetadata | None = None,
    completion_observation_attributes: CompletionObservationAttributesBuilder | None = None,
    sends_user_training_choice: bool = False,
) -> type:
    """Build the decorated control-plane Workflow around a Harness Session Host."""
    if worker_content_key() is not None and agent._channels() is not None:
        raise AgentProjectError(
            "This agent declares inbounds or outbounds (channels=), which encrypted Sessions do not take: an outbound "
            "posts the Session's content, and the Session's channels are stored in clear. Unset "
            "AGENTS_SDK_ENCRYPTION_KEY or drop channels=."
        )
    # Every worker that runs this Workflow, whoever starts it, keys its codec for encrypted Sessions.
    worker_content_encryption.use_worker_payload_encryption()

    # A static policy has nothing to call without a binding. Every deployed worker has a binding,
    # but only an agent with subagents or a subagent policy serves them: anyone who can start the
    # Workflow writes the start input's policy and child Session, so they cannot enable subagents.
    if subagent_policy is not None and session_control_plane is None:
        raise ValueError("A subagent policy requires a Session-control-plane binding")
    declares_subagents = agent._to_agent_config().effective_subagent_policy() is not None
    serves_subagents = session_control_plane is not None and (subagent_policy is not None or declares_subagents)
    if serves_subagents:
        _reject_unborrowable_subagent_sandbox(harness.sandbox)
    if isinstance(harness.sandbox, contracts.MistralSandbox):
        from mistralai.vibe_agents.sdk.sandbox.koyeb import (  # noqa: PLC0415
            register_koyeb_sandbox_activities,
        )

        register_koyeb_sandbox_activities()
        runtime_metrics.observe_koyeb_sandboxes()
    settings = config.get_app_settings()
    # A Hook sends to its own Session through the binding, so every bound Workflow registers it, keyed
    # by the Workflow type its Activities report. Only a Workflow that serves subagents runs them.
    if session_control_plane is not None:
        worker_control_plane.register_control_plane_binding(name, session_control_plane)
    frozen_agent = agent.model_copy()
    frozen_harness = harness.copy_for_isolation()
    # Run before _reject_stateful_workflow_hooks: assembly names specific unsupported hooks (e.g.
    # ExecutorCredentials) precisely, instead of the generic "stateful hook" message.
    frozen_assembly = session_settings.assemble_deployed_agent(frozen_agent, frozen_harness, name=name)
    frozen_definition = frozen_assembly.harness_definition
    on_behalf_of = contracts.requires_on_behalf_of(frozen_harness, frozen_agent.subagents)
    # Before any Session starts: a Session's sandbox write resolves its references through the
    # resolver this registers and the local skill bytes it keeps in this process.
    frozen_skills = worker_skills.prepare(frozen_assembly.skills)
    _reject_stateful_workflow_hooks(frozen_harness, frozen_agent.subagents)
    frozen_sandbox = frozen_harness.sandbox
    # Their handlers run in a local activity, which finds them by this Workflow's name.
    inbound_ids = inbound_handlers.register_inbounds(name, frozen_agent._channels(), agent_name=frozen_agent.name)
    # The classes a Session's own inbound may be built from: those the agent's code imported, by now.
    freeze_registry()

    customize = session_settings.builder(
        frozen_agent, frozen_harness, name=name, on_behalf_of=on_behalf_of, skills=frozen_skills
    )
    # Read once: the copied Agent shares its dict, and every Session must start from what was built.
    start_instructions = frozen_agent._start_instructions()

    async def run(
        self: _UnifiedHarnessControlPlaneWorkflow,
        params: wire.SessionWorkflowStartInput,
    ) -> wire.SessionWorkflowOutput:
        return await _serve(
            self,
            frozen_definition,
            frozen_sandbox,
            params,
            settings,
            session_input_classes=frozen_assembly.session_input_classes,
            skills=frozen_skills,
            subagent_policy=subagent_policy,
            control_plane_binding_id=name if serves_subagents else None,
            own_session_binding_id=name if session_control_plane is not None else None,
            program_policy=program_policy,
            completion_notice_policy=completion_notice_policy,
            wait_policy=wait_policy,
            turn_policy=turn_policy,
            intake_limits=intake_limits,
            # The authored description, not the generated workflow description fallback.
            agent_description=frozen_agent.description,
            sandbox_lifecycle_factory=sandbox_lifecycle_factory,
            completion_metadata=completion_metadata,
            completion_observation_attributes=completion_observation_attributes,
            sends_user_training_choice=sends_user_training_choice,
            on_behalf_of=on_behalf_of,
            # Read from the tools the assembly gave the agent, so a note never names a tool it lacks.
            loads_linked_skills=frozen_assembly.loads_linked_skills,
            customize=customize,
            start_instructions=start_instructions,
        )

    return _define_session_workflow(
        run,
        name=name,
        on_behalf_of=on_behalf_of,
        settings=settings,
        inbound_ids=inbound_ids,
        # An event would prompt the Session with its user's credentials.
        session_inbounds_refused=ChannelRefusalCode.USER_IDENTITY if on_behalf_of else None,
    )


def build_shared_worker_workflow_class(*, on_behalf_of: bool) -> type:
    """Build the Session Workflow that runs the data-only Agent named by each Session's input.

    A Session pins its Agent through the start input, which continue-as-new and resurrection
    carry forward, so a redeploy of the Agent only changes the Sessions that start after it.
    """

    name = wire.shared_worker_workflow_name(on_behalf_of=on_behalf_of)
    settings = config.get_app_settings()

    async def run(
        self: _UnifiedHarnessControlPlaneWorkflow,
        params: wire.SessionWorkflowStartInput,
    ) -> wire.SessionWorkflowOutput:
        try:
            # Before anything runs: anyone can start this Workflow with any input. The caller the
            # previous run attested is read through the same load as the rest of its state.
            restored = continuation.build_continuation_state(params)
            caller, compliance_headers = await shared_worker_caller.bind_session_to_caller(
                params, carried=restored.caller if restored is not None else None
            )
            agent_settings, definition, sandbox = _compile_shared_worker_agent(
                params, name=name, on_behalf_of=on_behalf_of
            )
        except Exception as error:
            if (temporal_error := _error_for_temporal(error)) is not None:
                raise temporal_error
            return await _refuse_before_serving(self, params, error)
        # Names the Agent in GenAI traces, as a code-defined Agent's description does.
        description = agent_settings.description
        return await _serve(
            self,
            definition,
            sandbox,
            params,
            settings,
            agent_description=description,
            on_behalf_of=on_behalf_of,
            verified_caller=caller,
            compliance_headers=compliance_headers,
            # The compile already holds the Session's settings, merged with the agent's and checked.
            customize=lambda _customization: session_settings.SessionAgent(definition, sandbox, None),
            start_instructions=tuple(
                harness_session.KeyedInstructions(key=key, content=content)
                for key, content in (agent_settings.keyed_instructions or {}).items()
            ),
        )

    return _define_session_workflow(
        run,
        name=_name_before_configured_prefix(name),
        on_behalf_of=on_behalf_of,
        settings=settings,
        session_inbounds_refused=ChannelRefusalCode.SHARED_WORKER,
    )


async def _refuse_before_serving(
    workflow: _UnifiedHarnessControlPlaneWorkflow, params: wire.SessionWorkflowStartInput, error: Exception
) -> wire.SessionWorkflowOutput:
    """End a Session failed before it opens, as `_serve` ends one."""

    logger.warning(
        "session_refused_before_serving",
        session_id=str(params.session_id),
        error_type=type(error).__name__,
        error_message=str(error),
    )
    workflow.mark_terminal()
    await _settle_handlers(workflow)
    return _failed_output(classify_session_failure(error))


def _name_before_configured_prefix(name: str) -> str:
    # A shared worker usually runs with WORKFLOW_NAME_PREFIX=__shared- so that the Workflow SDK's own
    # Workflows get the prefix a reserved namespace requires. The SDK then prefixes every defined
    # name, so the name is defined without the prefix it already carries.
    prefix = workflow_config.worker.workflow_name_prefix
    if not prefix:
        return name
    if not name.startswith(prefix):
        raise ValueError(f"WORKFLOW_NAME_PREFIX {prefix!r} would rename {name!r}; the control plane routes to {name!r}")
    return name.removeprefix(prefix)


def _compile_shared_worker_agent(
    params: wire.SessionWorkflowStartInput,
    *,
    name: str,
    on_behalf_of: bool,
) -> tuple[wire.AgentSettings, WorkflowHarnessDefinition, contracts.Sandbox]:
    # Every failure here is permanent for this input, so it ends the Session instead of failing a
    # Workflow task that Temporal would retry forever.
    if params.shared_worker_agent is None:
        raise _invalid_shared_worker_agent(f"Agent {params.agent_name!r} has no shared worker definition")
    # Settings from a newer control plane can carry a field this worker does not know: `AgentSettings` refuses it
    # (`extra="forbid"`).
    try:
        agent_settings = wire.AgentSettings.model_validate(params.shared_worker_agent)
    except ValidationError as error:
        raise _invalid_shared_worker_agent(
            f"Agent {params.agent_name!r} cannot run on the shared worker: {error}"
        ) from error
    # A child Session runs with its tree's settings, which its lineage carries.
    customization = start_input.read_root_customization(params)
    if customization is not None and changed_settings(customization):
        agent_settings = _with_session_settings(agent_settings, customization, agent_name=params.agent_name)
    # The compile checks the settings against the shared worker's policy again: anyone can start the shared
    # Workflow with any settings. Only the SDK's own rules (SdkError, which the compile also raises for a value
    # that the authoring types refuse) blame the Agent. Anything else is a worker defect, which ends the
    # Session with an internal error.
    try:
        definition, sandbox = shared_worker.compile_shared_worker_settings(
            agent_settings,
            agent_name=params.agent_name,
            capability_provider_id=name,
        )
    except SdkError as error:
        raise _invalid_shared_worker_agent(
            f"Agent {params.agent_name!r} cannot run on the shared worker: {error}"
        ) from error
    # The sandbox as built fills every value the settings leave out from this worker's defaults. Checked here,
    # not in the compile: a deploy compiles too, with the deploy machine's defaults, which the worker replaces.
    if isinstance(sandbox, contracts.MistralSandbox) and (
        limit_issues := wire.shared_worker_sandbox_limit_issues(sandbox)
    ):
        raise _invalid_shared_worker_agent(
            f"Agent {params.agent_name!r} cannot run on the shared worker: {'; '.join(limit_issues)}"
        )
    if wire.shared_worker_requires_on_behalf_of(agent_settings) and not on_behalf_of:
        raise _invalid_shared_worker_agent(
            f"Agent {params.agent_name!r} needs the executing user's credentials; route it to "
            f"{wire.SHARED_WORKER_ON_BEHALF_OF_WORKFLOW_NAME}"
        )
    return agent_settings, definition, sandbox


def _with_session_settings(
    agent_settings: wire.AgentSettings, customization: wire.SessionAgentCustomization, *, agent_name: str
) -> wire.AgentSettings:
    """The agent's settings with the Session's over them: the shared worker runs them, and checks them, as one agent."""
    if refused := settings_the_agent_refuses(customization, platform_agent=False, on_worker=True):
        raise _invalid_shared_worker_agent(
            f"Agent {agent_name!r} cannot run on the shared worker with agent settings {', '.join(refused)}"
        )
    patch = wire.AgentSettingsPatch.model_validate(
        customization.model_dump(mode="json", include=set(wire.AgentSettingsPatch.model_fields))
    )
    try:
        return wire.apply_patch(agent_settings, patch)
    except ValueError as error:
        raise _invalid_shared_worker_agent(
            f"Agent {agent_name!r} cannot run on the shared worker with these agent settings: "
            + settings_refusal_reasons(error)
        ) from None


def _invalid_shared_worker_agent(message: str) -> temporalio.exceptions.ApplicationError:
    return temporalio.exceptions.ApplicationError(
        message, type=INVALID_SHARED_WORKER_AGENT_ERROR_TYPE, non_retryable=True
    )


def _define_session_workflow(
    run: Callable[[_UnifiedHarnessControlPlaneWorkflow, wire.SessionWorkflowStartInput], Awaitable[object]],
    *,
    name: str,
    on_behalf_of: bool,
    settings: config.AppSettings,
    inbound_ids: frozenset[str] = frozenset(),
    session_inbounds_refused: str | None = None,
) -> type:
    # Every worker that serves a Session Workflow, whoever runs it, records its model attempts; a Session's tool calls
    # reach the same sink through its Workflow-side sinks.
    runtime_metrics.observe_model_attempts()
    run.__name__ = "run"
    run.__qualname__ = "UnifiedHarnessControlPlaneWorkflow.run"
    cls = type(
        "UnifiedHarnessControlPlaneWorkflow",
        (_UnifiedHarnessControlPlaneWorkflow,),
        {
            "run": workflows.workflow.entrypoint(run),
            "__plugin_metadata__": {"tags": [_AGENT_WORKFLOW_TAG]},
            "_inbound_ids": inbound_ids,
            "_inbound_registry_name": name,
            "_session_inbounds_refused": session_inbounds_refused,
        },
    )
    return workflows.workflow.define(
        name=name,
        enforce_determinism=False,
        execution_timeout=settings.execution_timeout,
        on_behalf_of=on_behalf_of,
    )(cls)


def _bind_declared_session_inputs(
    definition: WorkflowHarnessDefinition,
    sandbox: sandbox_assembly.AgentsSdkSandbox,
    session_inputs: Mapping[str, JsonValue],
    *,
    sandbox_is_live: bool,
) -> None:
    try:
        session_input_assembly.bind_session_inputs(
            definition.agent_config, sandbox, session_inputs, sandbox_is_live=sandbox_is_live
        )
    except ValueError as error:
        raise SessionInputsUnresolvedError(str(error)) from error


def _session_observation_context(
    attribution: ObservationContext | None,
    turn_context: CompletionObservationContext | None,
) -> CompletionObservationContext | None:
    if attribution is None or turn_context is None:
        return attribution or turn_context
    turn_factory = observation_context_factory(turn_context)

    def for_turn(turn_id: str | None) -> ObservationContext:
        turn = turn_factory(turn_id)
        return ObservationContext(attributes={**attribution.attributes, **(turn.attributes if turn else {})})

    return for_turn


def _sandbox_proxy_identity(principal: wire.Principal | None) -> SandboxProxyIdentity | None:
    if principal is None or principal.user_id is None:
        return None
    return SandboxProxyIdentity(
        customer_id=str(principal.customer_id),
        user_id=str(principal.user_id),
        workspace_id=str(principal.workspace_id),
        organization_id=str(principal.organization_id),
    )


def _reject_unborrowable_subagent_sandbox(sandbox: contracts.Sandbox) -> None:
    """Fail the build when a Workflow with subagents has a Sandbox its children cannot share.

    Any such Sandbox would otherwise fail when the root Session opens, not when it is built.
    """

    if contracts.subagents_can_share_sandbox(sandbox):
        return
    raise UnsupportedAgentFeatureError(
        "subagents_with_unborrowable_sandbox",
        (
            f"a Workflow with subagents cannot use {type(sandbox).__name__}: child Sessions share the "
            "root's Sandbox, and only MistralSandbox can be shared today. Use MistralSandbox or "
            "NoSandbox, or build the Workflow without a subagent policy"
        ),
    )


def _reject_stateful_workflow_hooks(
    harness: contracts.Harness,
    subagents: Sequence[assemble.AuthoredSubagent] = (),
) -> None:
    """Reject Hooks that keep state outside their fields.

    An activity rebuilds each Hook from its class and saved fields, so anything else is lost. Every
    ``agents.Subagent`` in the tree, nested ones included, runs its Hooks through the same
    activities as the root, so each level is checked. Assembly has already checked that each Hook
    can be rebuilt.
    """

    layers: list[tuple[tuple[str, ...], Sequence[contracts.Hook]]] = [
        ((), (*harness.guardrails, *harness.hooks)),
        *((path, layer.hooks or ()) for path, layer in subagent_assembly.authored_subagent_layers(subagents)),
    ]
    for path, hooks in layers:
        for hook in hooks:
            owner = f" on subagent {'/'.join(path)!r}" if path else ""
            reason = contracts.legacy_hook_reason(hook)
            if reason is not None:
                raise UnsupportedAgentFeatureError(
                    "stateful_workflow_hook",
                    (
                        f"stateful Hook {type(hook).__name__}{owner} cannot run through Workflow activities: "
                        f"{reason}; declare it as a field or PrivateAttr"
                    ),
                )


async def _resolve_session_caller(
    settings: config.AppSettings,
    *,
    on_behalf_of: bool,
    acts_as_caller: bool = False,
    carried: wire.Principal | None = None,
) -> wire.Principal | None:
    """The attested caller, or None for a Workflow that acts for no user and forwards no identity.

    Identity headers and a control-plane binding that acts as the caller make internal services act
    as the caller, so they need it attested: resolving it fails the Session when the execution does
    not run on behalf of a user. A continued run passes the caller its first run attested, `carried`:
    another answer fails the Session, and no answer keeps the carried caller.
    """
    if not on_behalf_of and not settings.use_identity_headers and not acts_as_caller:
        return None
    try:
        caller = await session_caller.resolve_session_caller()
    except Exception as error:
        if carried is None or not session_caller.unanswered(error):
            raise
        logger.warning("session_caller_unanswered_kept_carried_caller", exc_info=True)
        return carried
    if carried is not None and caller != carried:
        raise session_caller.another_caller()
    return caller


def _build_event_publisher(
    params: wire.SessionWorkflowStartInput,
    *,
    session_v1: bool,
) -> SessionEventPublisher:
    if session_v1 and params.content_encrypted:
        return EncryptedSessionV1HarnessEventPublisher(
            session_id=str(params.session_id),
            lifecycle_emitter=events.emit_workflow_task_lifecycle,
            lifecycle_batch_emitter=events.emit_workflow_task_lifecycles,
        )
    if session_v1:
        return SessionV1HarnessEventPublisher(
            session_id=str(params.session_id),
            lifecycle_emitter=events.emit_workflow_task_lifecycle,
            lifecycle_batch_emitter=events.emit_workflow_task_lifecycles,
        )
    return events.LegacyTaskSessionEventPublisher()


def _continue_as_new_input(
    params: wire.SessionWorkflowStartInput, state: continuation.WorkflowContinuationState
) -> wire.SessionWorkflowStartInput:
    # Every worker is versioned: the next run is this build or a newer one. A rollback below this release makes it
    # older, and that build refuses the latest version. The version itself is the Harness's (ADR 0044).
    carried = continuation.build_continue_as_new_input(params, state)
    if not params.content_encrypted:
        return carried
    return worker_content_encryption.sealed_continue_as_new_input(carried)


# Temporal refuses a payload over 2 MiB. The size checked is the codec's output, nonces included: the margin covers
# the context metadata the Workflows interceptor adds to the input it really sends.
CONTINUATION_PAYLOAD_LIMIT_BYTES = 2 * 1024 * 1024 - 64 * 1024


async def _require_continuation_fits(
    continued: wire.SessionWorkflowStartInput, binding: WorkflowSessionBinding, *, session_id: str
) -> None:
    """Raise :class:`ContinuationTooLargeError` when Temporal would refuse ``continued`` as the next run's input.

    The close for continuation kept the sandbox for the next run: without one, it is released first.
    """

    size = await _encoded_continuation_size(continued)
    if size is None:
        return
    if size <= CONTINUATION_PAYLOAD_LIMIT_BYTES:
        runtime_metrics.record_continue_as_new_input(size, outcome="continued")
        return
    runtime_metrics.record_continue_as_new_input(size, outcome="refused")
    logger.warning(
        "session_continuation_too_large",
        session_id=session_id,
        encoded_bytes=size,
        limit_bytes=CONTINUATION_PAYLOAD_LIMIT_BYTES,
    )
    refusal = ContinuationTooLargeError()
    try:
        await binding.discard_continuation()
    except Exception as cleanup_error:
        # The refusal stays why the Session failed.
        logger.warning(
            "session_continuation_sandbox_release_failed",
            session_id=session_id,
            error_type=type(cleanup_error).__name__,
            error_message=str(cleanup_error),
        )
        refusal.add_note(f"Releasing the sandbox kept for the next run failed: {cleanup_error!r}")
    raise refusal


async def _encoded_continuation_size(continued: wire.SessionWorkflowStartInput) -> int | None:
    """The size of ``continued`` as this worker's codec sends it to Temporal; None when the codec offloads it, or
    outside a Workflow, where no payload converter sends it."""

    if not temporalio.workflow.in_workflow():
        return None
    worker = workflow_config.worker
    offloading = worker.temporal_payload_offloading
    if offloading is not None and offloading.storage_config is not None:
        return None
    payload = temporalio.workflow.payload_converter().to_payload(continued)
    compression = worker.temporal_payload_compression
    codec = MistralWorkflowsPayloadCodec(
        payload_offloading_config=None,
        payload_encryption_config=worker.temporal_payload_encryption,
        payload_compression_config=compression,
    )
    if compression is not None:
        # The codec shares the worker codec's cached compressor, which the event loop uses at the same time: a zstd
        # compressor is not thread safe, and this runs on a Workflow thread. This one is the check's own.
        codec.payload_encoder.compressor = compressor_from_config(compression.algorithm_config)
    (encoded,) = await codec.encode([payload])
    return encoded.ByteSize()


def _build_callback_store(*, session_v1: bool) -> worker_callbacks.WorkflowCallbackStore:
    """A Session v1 Session publishes its callbacks once, as the Session v1 events of its publisher."""
    return worker_callbacks.WorkflowCallbackStore(legacy_rows=not session_v1)


def _definition_children_inherit(definition: WorkflowHarnessDefinition) -> WorkflowHarnessDefinition:
    """The definition a Session derives its children from: no sandbox, and a normalized completion.

    Typed provider settings retain environment references, never resolved API keys.
    """

    completion = parse_completion_config(definition.agent_config.completion)
    inherited = definition.with_runtime_sandbox(sandbox=None, workdir=definition.agent_config.workdir)
    return inherited.model_copy(
        update={
            "agent_config": inherited.agent_config.model_copy(
                update={"completion": serialize_completion_config(completion)}
            )
        }
    )


def _skill_files_root(sandbox: contracts.Sandbox) -> child_definition.FilesRoot | None:
    """Where this worker's sandbox writes a Session's skill folders, which its children's catalogs name.

    Children borrow their root's Sandbox, and only a MistralSandbox can be borrowed
    (`contracts.subagents_can_share_sandbox`). It writes each folder under a folder of its own, and a
    catalog saved before its files root moved names that folder under the previous root.
    """

    # TODO(previous-files-root): `managed_files_root` once no Session from before the files root moved can run.
    return managed_files_roots if isinstance(sandbox, contracts.MistralSandbox) else None


def _borrowed_workspace(sandbox: contracts.Sandbox) -> str | None:
    """The workspace a child works in on its root's sandbox, where the root finds workspace skills without a root.

    Only a MistralSandbox lends a workspace, and its backends' drivers all work in the same folder. Settled by the
    worker, never by the child's request, so the child's skill catalog can be checked before its sandbox opens.
    """

    return DEFAULT_WORKSPACE if isinstance(sandbox, contracts.MistralSandbox) else None


async def _serve(
    workflow: _UnifiedHarnessControlPlaneWorkflow,
    definition: WorkflowHarnessDefinition,
    sandbox: contracts.Sandbox,
    params: wire.SessionWorkflowStartInput,
    settings: config.AppSettings,
    *,
    # Empty for a data-only Agent, which has no Session input classes.
    session_input_classes: Mapping[str, type[contracts.SessionInput]] = MappingProxyType({}),
    skills: sandbox_skills.SandboxSkillFiles | None = None,
    subagent_policy: SubagentPolicy | None = None,
    control_plane_binding_id: str | None = None,
    # The binding a Hook sends to its own Session with: every bound Workflow's, which serves subagents or not.
    own_session_binding_id: str | None = None,
    program_policy: ProgramExecutionPolicy = DEFAULT_PROGRAM_EXECUTION_POLICY,
    completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
    wait_policy: ModelWaitPolicy = DEFAULT_MODEL_WAIT_POLICY,
    turn_policy: TurnExecutionPolicy = DEFAULT_TURN_EXECUTION_POLICY,
    intake_limits: SessionIntakeLimits = DEFAULT_SESSION_INTAKE_LIMITS,
    agent_description: str | None = None,
    sandbox_lifecycle_factory: SandboxLifecycleFactory | None = None,
    completion_metadata: WorkerCompletionMetadata | None = None,
    completion_observation_attributes: CompletionObservationAttributesBuilder | None = None,
    # Whether each model call of a Session with a user carries that user's training-data consent, read before the call,
    # which lets the gateway capture it. A root Session also reads its user's own band from the Agents API. Off, the
    # worker reads neither; `compliance_headers` may still carry a consent the caller binding read.
    sends_user_training_choice: bool = False,
    on_behalf_of: bool = False,
    loads_linked_skills: bool = False,
    # The shared worker's caller, already checked against the execution's recorded caller, and the compliance
    # headers Albe records for it. Every other worker resolves its caller below.
    verified_caller: wire.Principal | None = None,
    compliance_headers: Mapping[str, str] | None = None,
    # Builds the agent with a Session tree's settings. Without it, the worker takes no setting beyond the
    # completion's.
    customize: session_settings.Customize | None = None,
    # The instructions a new root Session starts with. A continued run restores the live ones instead. A
    # revived run opens a new Runtime with no Core state, so it starts with them again, as with its config.
    start_instructions: Sequence[harness_session.KeyedInstructions] = (),
) -> wire.SessionWorkflowOutput:
    limit_clock: session_limits.SessionLimitClock | None = None
    binding: WorkflowSessionBinding | None = None
    own_session_plane: worker_control_plane.ActivitySessionControlPlane | None = None
    startup: startup_progress.StartupObserver = startup_progress.UNOBSERVED
    last_message: str | None = None
    failure: SessionFailure | None = None
    termination = wire.TerminationReason.COMPLETED
    primary_error: BaseException | None = None
    turn_finished = False
    # Which inbound of the start request was refused, when the Session fails on it.
    start_refusal: ChannelRefusal | None = None
    # A stop carried across Continue-As-New still owes the carried Turns their interrupt outcome.
    carried_turn_ids: set[str] = set()

    def record_turn_result(turn_id: str, result: TurnRunResult) -> None:
        nonlocal last_message, turn_finished
        turn_finished = True
        workflow._turn_seen = True
        carried_turn_ids.discard(turn_id)
        if binding is not None:
            binding.runtime_metrics.turn_finished(turn_id, result)
        if isinstance(result, TurnCompleted):
            last_message = "".join(
                block.text for block in result.output if isinstance(block, core_protocol.TextContentBlock)
            )
        elif isinstance(result, TurnFailed):
            if _single_turn(params):
                raise HarnessCompletionFailedError(result.error)

    try:
        try:
            # Before anything reads the start input: an encrypted Session's values reach it sealed.
            params = await worker_content_encryption.open_start_input(params)
        except start_input.StartInputRefusal as error:
            raise start_input.reject_start_input(params, error) from error
        workflow._content_encrypted = params.content_encrypted
        if params.content_encrypted:
            seal_activity_payloads()
        # The worker's hook reads the opened start input; if it raises, the Session fails like any start error.
        session_attributes = (
            completion_observation_attributes(params) if completion_observation_attributes is not None else {}
        )

        def observation_context_for_turn(turn_id: str | None) -> ObservationContext:
            attributes = {**session_attributes, "session_id": str(params.session_id)}
            if turn_id is not None:
                attributes["first_message_id"] = turn_id
            return ObservationContext(attributes=attributes)

        root_definition = definition
        restored = continuation.build_continuation_state(params)
        carried_limits = restored.limits if restored is not None else None
        workflow._inbound_start = params.inbound_start
        if restored is not None:
            workflow._inbound_ledger = InboundLedger(
                handled_inbound_events=list(restored.handled_inbound_events),
                failed_inbound_events=list(restored.failed_inbound_events),
                opener_dedup_key=restored.opener_dedup_key,
                opener_drop_pending=restored.opener_drop_pending,
                inbound_redeliveries_owed=list(restored.inbound_redeliveries_owed),
            )
            workflow._turn_seen = restored.turn_seen
            workflow._session_inbounds.restore(restored.session_inbounds)
            workflow._check_dropped_opener_later()
            workflow._stop_requested = restored.stop_requested
            if carried_limits is not None and carried_limits.end_cause is not None:
                workflow._end_cause = wire.SessionLimitCause(carried_limits.end_cause)
        started_at_unix_ms = (
            carried_limits.started_at_unix_ms if carried_limits is not None else _workflow_time_unix_ms()
        )
        upgrades = _takes_upgrades(
            params,
            upgrade_check_interval_seconds=settings.upgrade_check_interval_seconds,
            versioned=_worker_versioned(),
        )
        limits = session_limits.SessionLimits(
            lifetime_deadline_unix_ms=started_at_unix_ms + int(settings.lifetime_limit_seconds * 1000),
            # Worker configuration only: the per-Session `inactive_timeout_seconds` is for the VCW Workflow.
            idle_limit_ms=int(settings.idle_timeout_seconds * 1000),
            sandbox_release_after_idle_ms=int(settings.sandbox_release_after_idle_seconds * 1000),
            grace_seconds=settings.limit_grace_seconds,
            upgrade_check_interval_ms=int(settings.upgrade_check_interval_seconds * 1000) if upgrades else None,
        )
        # Before the start input: a child derives its definition and skills from its root's, which the settings change.
        authored_sandbox = sandbox
        definition, sandbox, skills = session_settings.apply(params, definition, sandbox, skills, customize)
        accepted = start_input.read_start_input(
            params,
            definition,
            static_subagent_policy=subagent_policy,
            bound=control_plane_binding_id is not None,
            skill_files=skills,
            files_root=_skill_files_root(sandbox),
            workspace=_borrowed_workspace(sandbox),
        )
        definition, child_session, subagent_policy = (
            accepted.definition,
            accepted.child_session,
            accepted.subagent_policy,
        )
        lineage, session_v1 = accepted.lineage, accepted.session_v1
        event_publisher = _build_event_publisher(params, session_v1=session_v1)
        startup = startup_progress.startup_observer(
            event_publisher,
            now_unix_ms=_workflow_time_unix_ms,
            new_root=restored is None and child_session is None,
        )
        await startup.stage_started("session")
        # From this worker's own root definition and authored Sandbox, before either is specialized.
        credential_connector_names = start_input.credential_connector_names(root_definition, authored_sandbox, lineage)
        # Never from the start input, which the caller writes. Resolved on every run: each run has
        # its own execution token, which the Workflows API attests for the user who started the first.
        principal = (
            verified_caller
            if verified_caller is not None
            else await _resolve_session_caller(
                settings,
                on_behalf_of=on_behalf_of,
                acts_as_caller=worker_control_plane.acts_as_caller(own_session_binding_id),
                carried=restored.caller if restored is not None else None,
            )
        )
        control_plane = (
            worker_control_plane.ActivitySessionControlPlane(
                control_plane_binding_id, caller=principal, content_encrypted=params.content_encrypted
            )
            if control_plane_binding_id is not None
            else None
        )
        # Any bound Session, with subagents or without, has the Agents API read the events of a Turn its
        # Runtime starts on its own, as under `builtins.wake_idle_on_commands`: no command woke the projector.
        own_session_plane = (
            control_plane
            if control_plane is not None
            else worker_control_plane.ActivitySessionControlPlane(
                own_session_binding_id, caller=principal, content_encrypted=params.content_encrypted
            )
            if own_session_binding_id is not None
            else None
        )
        completion_http_headers: dict[str, str] | None = None
        completion_http_headers_provider: Callable[[], Awaitable[Mapping[str, str]]] | None = None
        completion_identity: model_clients.SessionCompletionIdentity | None = None
        if settings.use_identity_headers and principal is not None:
            completion_identity = model_clients.SessionCompletionIdentity.for_caller(
                principal,
                sends_user_training_choice=sends_user_training_choice,
                correlation_id=params.correlation_id,
                compliance_headers=compliance_headers,
            )
            completion_http_headers = completion_identity.headers
            completion_http_headers_provider = completion_identity.customer_headers
            # The user's own band: read while the Session opens, and awaited by the first model call.
            if (
                completion_identity.vibe_training_user is not None
                and control_plane is not None
                and child_session is None
            ):
                completion_http_headers_provider = user_org_tier.with_user_org_tier(
                    completion_identity.customer_headers, control_plane, params.session_id
                )
        # A binding that calls as each Session's caller needs the caller to name.
        inbounds_putter = (
            worker_control_plane.SessionInboundsControlPlane(own_session_binding_id, caller=principal)
            if own_session_binding_id is not None
            and (principal is not None or not worker_control_plane.acts_as_caller(own_session_binding_id))
            else None
        )
        # On every run, a continued one included, before the start's inbounds and before the binding opens, which every
        # add and remove waits for. Without a putter, the set refuses each change ``no_control_plane``.
        workflow._session_inbounds.bind(
            inbounds_putter, session_id=str(params.session_id), chain_id=_chain_id, now=_workflow_clock
        )
        if child_session is not None:
            if control_plane is None:
                # read_start_input already refuses an unbound child; never let one skip the check.
                raise start_input.reject_start_input(
                    params,
                    start_input.StartInputRefusal(
                        "Child Session requires the configured Session-control-plane binding",
                        code=wire.SessionStartFailureCode.START_INPUT_INVALID,
                    ),
                )
            # Before anything opens: no sandbox is attached and no tool runs for a child the
            # Agents API did not start. A continued run is not asked again: only a genuine
            # Continue-As-New restores a state, and its chain's first run was verified.
            if restored is None:
                await start_input.verify_child_session(params, child_session, control_plane)
                workflow._first_task = _FirstTask(
                    session_id=params.session_id,
                    command_id=child_session.command_id,
                    turn_id=child_session.turn_id,
                )
        # Only a root's first execution: a continued run restores its Runtime, and a child is never revived.
        revived = (
            await revival.revived_run(params, control_plane, _chain_id())
            if params.is_session_resurrection and restored is None and child_session is None
            else None
        )
        # Before anything opens, so a refused start opens no sandbox. Only a Session's first run: the next ones hold
        # the inbounds it took.
        if restored is None:
            await workflow._apply_start_inbounds(params, child=child_session is not None)
        # The coordinator sees only direct children, so a deeper tree could write while it checkpoints.
        sandbox_lifecycle = (
            sandbox_lifecycle_factory(
                params, principal, restored.sandbox_lifecycle if restored is not None else None, _chain_id()
            )
            if sandbox_lifecycle_factory is not None
            and child_session is None
            and (subagent_policy is None or not subagent_policy.children_can_spawn)
            else None
        )
        try:
            binding = await WorkflowSessionBinding.open(
                definition=definition,
                credential_connector_names=credential_connector_names,
                sandbox=sandbox,
                principal=principal,
                session_id=str(params.session_id),
                session_inputs=session_input_assembly.with_omitted_optional_inputs(
                    session_input_classes, params.session_inputs or {}
                ),
                restored=restored,
                skills=skills,
                event_publisher=event_publisher,
                session_v1=session_v1,
                content_encrypted=params.content_encrypted,
                subagent_policy=subagent_policy,
                control_plane=control_plane,
                child_session=child_session,
                lineage=lineage,
                program_policy=program_policy,
                completion_notice_policy=completion_notice_policy,
                wait_policy=wait_policy,
                turn_policy=turn_policy,
                intake_limits=intake_limits,
                callback_timeout=settings.callback_timeout,
                sandbox_provisioning_timeout=timedelta(seconds=settings.sandbox_provisioning_timeout_seconds),
                sandbox_pickup_timeout=timedelta(seconds=settings.sandbox_pickup_timeout_seconds),
                agent_on_upgrade=settings.agent_on_upgrade,
                completion_http_headers_provider=completion_http_headers_provider,
                completion_observation_context=observation_context_for_turn,
                completion_metadata=_session_completion_metadata(
                    completion_metadata,
                    params,
                    principal,
                    root_session_id=child_session.root_session_id if child_session is not None else None,
                ),
                completion_http_headers=completion_http_headers,
                completion_identity=completion_identity,
                genai_agent=_genai_agent(params, child_session, agent_description),
                sandbox_lifecycle=sandbox_lifecycle,
                agent_id=params.agent_id,
                agent_name=params.agent_name,
                application_id=params.application_id,
                correlation_id=params.correlation_id,
                telemetry_enabled=settings.telemetry_enabled,
                loads_linked_skills=loads_linked_skills,
                # The Session can still run during the grace a stop at its lifetime limit gets.
                session_deadline_unix_seconds=limits.lifetime_deadline_unix_ms / 1000 + limits.grace_seconds,
                initial_history=revived.messages if revived is not None else None,
                continuation=revived.continuation if revived is not None else None,
                startup=startup,
                starts_with_turn=isinstance(params.initial_command, wire.MessageCommand)
                or params.initial_turn is not None,
                keyed_instructions=start_instructions,
                own_session_caller_headers=worker_control_plane.caller_headers(own_session_binding_id, principal),
                announce_own_turn=functools.partial(own_session_plane.wake_session_events, params.session_id)
                if own_session_plane is not None
                else None,
            )
        except ValueError as error:
            # A child's start request carries fields its caller wrote (conversation, sandbox, context,
            # Session inputs), which the binding reads as it opens: refuse them as the start input is
            # refused. A Session input error has its own answer, which names only identifiers, and a
            # capability error its own failure code.
            if child_session is None or isinstance(
                error, SessionInputsUnresolvedError | ToolNameCollisionError | UnboundCapabilityRouteError
            ):
                raise
            raise start_input.reject_start_input(params, error) from error
        if _single_turn(params):
            # From the commit that ends its one Turn, no context or wake starts another, though
            # the Workflow learns of that end, and stops, only later.
            binding.runtime.close_message_intake_at_turn_end()
        await startup.finished(None)
        binding.runtime_metrics.run_started(enabled=settings.runtime_metrics_enabled)
        if restored is None:
            binding.runtime_metrics.session_opened(binding.active_capability_sources)
            if revived is not None and not revived.history_restored:
                # Before the Session's started events: the Agents API judges a fork's start from the rows stored
                # once its waiting status is, so the notice must already be among them.
                await revival.publish_history_not_restored(
                    event_publisher,
                    session_id=str(params.session_id),
                    chain_id=_chain_id(),
                    now_unix_ms=_workflow_time_unix_ms,
                )
            await lifecycle.emit_session_started(params, first_task_accepted=workflow._take_first_task())
            if isinstance(params.initial_command, wire.MessageCommand):
                admitted = await binding.admit_message(params.initial_command)
                if isinstance(admitted, SessionCommandRejected) and isinstance(
                    admitted.rejection, core_protocol.QueueFullRejection
                ):
                    # The intake is empty at start, so this message alone exceeds it and no retry
                    # can fit. Fail the Session rather than idle until the inactivity timeout.
                    await binding.reject_initial_message(admitted)
                    raise InitialMessageRejectedError(
                        _initial_message_too_large(intake_limits.pending_bytes),
                        code=wire.SessionStartFailureCode.INITIAL_MESSAGE_TOO_LARGE,
                    )
            elif params.initial_turn is not None:
                await binding.start_initial_turn(params.initial_turn)
            await workflow._start_first_task(binding)
        elif restored.stop_requested:
            # The last run took the stop while it continued as new: no message it carried starts a Turn.
            await binding.runtime.close_message_intake()
            carried_turn_ids.update(binding.runtime.turns_to_drive)
        workflow.attach_binding(binding, single_turn=_single_turn(params), child=child_session is not None)
        runtime = binding.runtime

        def stop_requested() -> bool:
            if _single_turn(params) and turn_finished:
                return True
            if not workflow._stop_requested or workflow._stop_taking_effect:
                # A stop still closing the intake or being delivered may yet interrupt a Turn.
                return False
            # Wait only for carried Turns, and Turns a stop ends, still to be driven: a stopped Turn
            # committed while the stop closed the intake ends by the stop's interrupt once driven.
            # A finished Turn the Runtime drops from turns_to_drive without driving it never
            # reaches on_turn_finished.
            to_drive = carried_turn_ids | workflow._stopped_turns
            return not to_drive or to_drive.isdisjoint(runtime.turns_to_drive)

        callbacks = binding.callbacks

        def between_turns() -> bool:
            return not runtime.turn_in_progress and not runtime.children_working

        limit_clock = session_limits.SessionLimitClock(
            limits,
            is_idle=lambda: session_limits.session_is_idle(runtime, callbacks),
            stopped_by=lambda: workflow._end_cause,
            now_unix_ms=_workflow_time_unix_ms,
            condition_waiter=binding.condition_waiter,
            idle_since_unix_ms=carried_limits.idle_since_unix_ms if carried_limits is not None else None,
            sandbox_idle_handled=carried_limits.sandbox_idle_handled if carried_limits is not None else False,
            free_since_unix_ms=carried_limits.free_since_unix_ms if carried_limits is not None else None,
            upgrade_eligible=between_turns,
            sandbox_unused=binding.idle_sandbox_unused,
        )
        continuation_policy = _WorkflowContinuationPolicy(
            lambda: workflow._stop_requested,
            between_turns=between_turns,
            turn_finished=lambda: turn_finished,
            upgrade_check_interval_ms=limits.upgrade_check_interval_ms,
            history_limit=_HistoryLimit.from_settings(settings),
            accepted_updates=lambda: workflow._accepted_updates,
        )
        result = await _serve_within_limits(
            workflow,
            binding,
            limit_clock,
            limits,
            binding.runtime.serve(
                on_turn_finished=record_turn_result,
                stop_requested=stop_requested,
                continuation_policy=continuation_policy,
                error_ends_session=functools.partial(_error_ends_session, single_turn=_single_turn(params)),
            ),
        )
        if result == "continuation":
            workflow.begin_continuation()
            await workflow.drain_command_handlers()
            # Read once the handlers drained: one of them may have admitted a Turn.
            upgrade = continuation_policy.upgrade_requested()
            binding.runtime_metrics.continuation_requested(upgrade=upgrade)
            state = await binding.close_for_continuation(settle_inbound=workflow.drain_command_handlers)
            state.stop_requested = workflow._stop_requested
            binding.session_bootstrap.write_continuation(state)
            state.caller = principal
            state.limits = continuation.SessionLimitState(
                started_at_unix_ms=started_at_unix_ms,
                idle_since_unix_ms=limit_clock.idle_since_unix_ms,
                sandbox_idle_handled=limit_clock.sandbox_idle_was_handled,
                free_since_unix_ms=limit_clock.free_since_unix_ms,
                end_cause=workflow._end_cause,
            )
            # Closing ended every message Update's wait for admission; each one answers in this run.
            await _drain_message_handlers(workflow)
            # After the drain: an event whose prompt the Runtime carries over counts as handled.
            inbound_ledger = workflow._inbound_ledger
            state.handled_inbound_events = list(inbound_ledger.handled_inbound_events)
            state.failed_inbound_events = list(inbound_ledger.failed_inbound_events)
            state.turn_seen = workflow._turn_seen
            state.opener_dedup_key = inbound_ledger.opener_dedup_key
            state.opener_drop_pending = inbound_ledger.opener_drop_pending
            state.inbound_redeliveries_owed = list(inbound_ledger.inbound_redeliveries_owed)
            # After the drain too: a change the controller answered meanwhile is in the set.
            state.session_inbounds = workflow._session_inbounds.export()
            # Read after the drain: an answered prompt may have kept or given back its handler's state.
            state.stateful_values = binding.stateful_values.values()
            continued = _continue_as_new_input(params, state)
            await _require_continuation_fits(continued, binding, session_id=str(params.session_id))
            workflows.workflow.continue_as_new(continued, auto_upgrade=upgrade)
            raise RuntimeError("continue_as_new returned instead of restarting the Workflow")
        if result == "forced_end":
            # The stop at a limit did not end the Session within its grace period. The Turns it
            # leaves unfinished are cancelled, so the parent's child operations do not stay running.
            termination = wire.TerminationReason.STOPPED
            cause = workflow._end_cause
            await binding.runtime.report_session_end_to_parent(
                CancelledTermination(reason=_LIMIT_STOP_REASONS[cause] if cause else None, cause=cause)
            )
        elif workflow._stop_requested and not workflow._ended_on_dropped_first_event:
            termination = wire.TerminationReason.STOPPED
    except asyncio.CancelledError as error:
        primary_error = error
        termination = wire.TerminationReason.STOPPED
    except (
        HarnessCompletionFailedError,
        InitialMessageRejectedError,
        SessionInputsUnresolvedError,
        SessionChannelsRefusedError,
        start_input.StartInputRejectedError,
    ) as error:
        # The Session's own answer to its input or its only Turn, which needs no log. An input error's
        # cause can carry the rejected input value.
        primary_error = error
        failure = classify_session_failure(error)
        if isinstance(error, SessionChannelsRefusedError):
            start_refusal = error.refusal
            if start_refusal.code in _START_REFUSALS_TO_LOG:
                # Not the start request's fault: the worker or its controller could not take the inbounds.
                logger.warning(
                    "session_start_inbounds_failed", session_id=str(params.session_id), code=start_refusal.code
                )
    except MistralConnectorNotFoundError as error:
        # No retry fixes a wrong connector name, so the Session fails with a message that names it.
        # The Agents SDK's connector resource reports a wrong name as an unsupported connector
        # instead; this is for a resource that still raises it.
        primary_error = error
        failure = classify_session_failure(error)
        if binding is not None:
            await binding.runtime.report_session_failure_to_parent(
                ProtocolError(message=str(error), code=SESSION_FAILED_ERROR_CODE)
            )
    except ContinuationTooLargeError as error:
        # Logged with its size where it was refused: the parent still learns its child failed.
        primary_error = error
        failure = classify_session_failure(error)
        if binding is not None:
            await binding.runtime.report_session_failure_to_parent(
                ProtocolError(
                    message=session_end_message("failed", failure.final_message), code=SESSION_FAILED_ERROR_CODE
                )
            )
    except Exception as error:
        primary_error = error
        if (temporal_error := _error_for_temporal(error)) is not None:
            raise temporal_error
        # Temporal would retry the Workflow task until the execution timeout, holding the child's slot
        # and ignoring interrupts. End the Session failed instead.
        failure = classify_session_failure(error)
        _log_session_failure(str(params.session_id), error, failure)
        if binding is not None:
            # The Session's error is the plain reason; the parent's results word it.
            await binding.runtime.report_session_failure_to_parent(
                ProtocolError(
                    message=session_end_message("failed", failure.final_message), code=SESSION_FAILED_ERROR_CODE
                )
            )
    except BaseException as error:
        primary_error = error
        raise
    finally:
        workflow.mark_terminal()
        if binding is not None:
            binding.runtime_metrics.run_ended(
                failed=_run_failed(failure, primary_error),
                failure_code=failure.code if failure is not None else None,
            )
        try:
            if binding is not None and (
                cleanup_failure := await _close_workflow_binding(binding, primary_error=primary_error)
            ):
                failure = classify_session_failure(cleanup_failure)
        finally:
            # After the close, which ends every message Update's wait for admission, so none waits
            # forever.
            await _settle_handlers(workflow)
            # A Session that ends before it is ready ends its startup notice too; a ready one ignores this.
            # Last, so a cancel cut here skips no cleanup. An evicted Workflow's coroutine is being finalized:
            # it cannot await a publication, as _close_workflow_binding says.
            if primary_error is not None and not isinstance(primary_error, GeneratorExit):
                try:
                    await startup.finished(primary_error)
                except asyncio.CancelledError:
                    pass  # A late cancel keeps the termination already chosen.
    if (
        own_session_plane is not None
        and workflow._child
        and workflow._stopped_at_own_limit
        and workflow._end_cause is not None
    ):
        await _wake_own_projection_at_limit_end(own_session_plane, params.session_id, workflow._end_cause)
    if failure is not None:
        output = _failed_output(failure, start_refusal=start_refusal)
    else:
        end_cause = workflow._end_cause if termination is wire.TerminationReason.STOPPED else None
        output = wire.SessionWorkflowOutput(
            final_message=last_message,
            public_final_message=lifecycle.public_final_message(termination, end_cause),
            termination_reason=termination,
            end_cause=end_cause,
        )
    if params.content_encrypted:
        # Readable by the control plane: a client reads the last answer from the encrypted events.
        return output.model_copy(update={"final_message": None})
    return output


async def _wake_own_projection_at_limit_end(
    own_session_plane: worker_control_plane.ActivitySessionControlPlane,
    session_id: UUID,
    cause: wire.SessionLimitCause,
) -> None:
    """Have the Agents API read the end of a child that stopped at its limit, so its parent learns of it.

    A child that stops itself at its limit ends with no command from the Agents API, which stops reading a
    Session that waits, however its run then ends: without this, the parent keeps the child open, and its
    sandbox, until a reconciler finds the end. Best effort: the run ends as it would whatever the answer.
    """

    try:
        await own_session_plane.wake_session_events_at_run_end(session_id)
    except asyncio.CancelledError:
        pass  # A late cancel keeps the termination already chosen.
    except Exception as error:
        failed = (error.cause or error) if isinstance(error, temporalio.exceptions.FailureError) else error
        logger.warning(
            "session_limit_end_wake_failed",
            session_id=str(session_id),
            cause=cause.value,
            error_type=type(failed).__name__,
            error_message=str(failed),
        )


def _failed_output(
    failure: SessionFailure, *, start_refusal: ChannelRefusal | None = None
) -> wire.SessionWorkflowOutput:
    # A failed Session reports its error, or none, never its last answer.
    return wire.SessionWorkflowOutput(
        final_message=failure.final_message,
        public_final_message=lifecycle.public_final_message(wire.TerminationReason.FAILED),
        failure_code=failure.code,
        termination_reason=wire.TerminationReason.FAILED,
        # Only for its own failure: a cleanup that failed after it names its own code.
        start_refusal=start_refusal if failure.code is wire.SessionStartFailureCode.CHANNEL_REFUSED else None,
    )


def _log_session_failure(session_id: str, error: Exception, failure: SessionFailure) -> None:
    hook_failure = next(
        (cause for cause in cause_chain(error) if isinstance(cause, sandbox_assembly.SandboxHookFailedError)),
        None,
    )
    if hook_failure is not None:
        # Its cause is the agent's own exception, and its notes say whether the sandbox delete failed.
        logger.warning("Sandbox hook on_create failed", exc_info=hook_failure)
    elif sandbox_create_refusal_error(error) is not None:
        # A refused create says what to fix, so it is the user's to act on, not a worker fault.
        logger.warning("session_sandbox_create_refused", session_id=session_id, error_message=failure.final_message)
    elif failure.code is wire.WorkspaceSetupFailureCode.SANDBOX_SETUP_SCRIPT_FAILED:
        logger.warning("session_sandbox_setup_failed", session_id=session_id, error_message=failure.final_message)
    else:
        # Rendering a traceback on the workflow thread can outlast Temporal's 2s deadlock check.
        logger.error(
            "session_workflow_failed_unexpectedly",
            session_id=session_id,
            error_type=type(error).__name__,
            error_message=str(error),
            failure_code=failure.code.value,
        )


async def _settle_handlers(workflow: _UnifiedHarnessControlPlaneWorkflow) -> None:
    """Answer every Update still in flight once the Session is terminal.

    Command handlers drain too: a refused stop still publishing its outcome when a taken stop ends the
    Session answers its Update instead of failing with the Workflow.
    """

    try:
        await _drain_message_handlers(workflow)
        if not workflow.command_handlers_idle:
            await workflow.drain_command_handlers()
    except asyncio.CancelledError:
        pass  # A late cancel keeps the termination already chosen.


def _session_completion_metadata(
    metadata: WorkerCompletionMetadata | None,
    params: wire.SessionWorkflowStartInput,
    principal: wire.Principal | None,
    *,
    root_session_id: UUID | None,
) -> Mapping[str, str] | None:
    if not callable(metadata):
        return metadata
    return metadata(params, principal, root_session_id)


async def _serve_within_limits(
    workflow: _UnifiedHarnessControlPlaneWorkflow,
    binding: WorkflowSessionBinding,
    clock: session_limits.SessionLimitClock,
    limits: session_limits.SessionLimits,
    serve: Awaitable[Literal["stopped", "continuation"]],
) -> Literal["stopped", "continuation", "forced_end"]:
    """Serve the Session until it ends, stopping it at its idle or lifetime limit.

    Idle for its sandbox idle time, a root Session frees its sandbox and goes on serving: the next
    sandbox operation provisions a new one. A child Session, which borrows its root's sandbox, stops
    there instead, as at its idle limit.

    A stop at a limit ends the Session through its normal terminal path. If it has not ended
    after the grace period, for example because a step ignores cancellation, serving is
    cancelled and the result is `forced_end`. If the stop itself fails, serving is cancelled and
    the error is raised, so the Session fails. Serving stays on this task, so it admits carried
    commands before any other Workflow task runs, as it did without the limits.
    """

    serving_task = asyncio.current_task()
    if serving_task is None:
        raise RuntimeError("A Session is served from an asyncio task")
    forced = False
    watch_error: Exception | None = None

    async def stop_and_wait_for_grace() -> None:
        # Sandbox idle points free the sandbox and keep serving; the first limit stops the Session once.
        while workflow._end_cause is None:
            event = await clock.wait_for_limit()
            if workflow._end_cause is not None:
                break
            if isinstance(event, wire.SessionLimitCause):
                cause = event
            elif not workflow._child:
                await _suspend_at_idle_limit(binding, clock)
                continue
            else:
                # A child borrows its root's sandbox: staying open would keep the root from freeing it.
                cause = wire.SessionLimitCause.IDLE_LIMIT
            logger.info("session_limit_reached", session_id=binding.session_id, cause=cause.value)
            await workflow.stop_at_limit(cause)
        # A stop that names a limit, from this clock or from an ending parent, has the same grace,
        # and keeps its cause. A Session that ends within the grace period cancels this wait.
        await binding.condition_waiter.wait_for_condition(lambda: False, timeout_seconds=limits.grace_seconds)

    async def watch() -> None:
        nonlocal forced, watch_error
        try:
            await stop_and_wait_for_grace()
        except Exception as error:
            # Serving must not outlive a failed limit stop: only Temporal's timeout would end it.
            watch_error = error
        else:
            logger.warning("session_limit_stop_timed_out", session_id=binding.session_id, cause=workflow._end_cause)
            forced = True
        serving_task.cancel()

    watching = asyncio.ensure_future(watch())
    try:
        return await serve
    except asyncio.CancelledError:
        if watch_error is not None:
            serving_task.uncancel()
            if temporalio.exceptions.is_cancelled_exception(watch_error):
                raise watch_error from None
            raise SessionLimitStopFailedError(str(watch_error)) from watch_error
        if not forced:
            raise
        serving_task.uncancel()
        return "forced_end"
    finally:
        watching.cancel()


async def _suspend_at_idle_limit(binding: WorkflowSessionBinding, clock: session_limits.SessionLimitClock) -> None:
    """Free the sandbox of a Session idle past its sandbox idle time, and keep the Session open.

    The clock reports that point only while nothing uses the sandbox; the release checks it again after
    any wait of its own.
    """

    clock.sandbox_idle_handled()
    activity = binding.activity_generation
    freed = False
    try:
        freed = await binding.free_idle_sandbox()
    except Exception as error:
        if temporalio.exceptions.is_cancelled_exception(error):
            raise
        # The Session goes on: its next sandbox command gets a new sandbox, and the old one's lease ends it.
        logger.warning("session_idle_sandbox_release_failed", session_id=binding.session_id, error=repr(error))
    if binding.activity_generation != activity:
        # A command arrived while the clock was not looking: its work starts a new idle period.
        clock.session_was_busy()
    if freed:
        logger.info("session_idle_sandbox_released", session_id=binding.session_id)


def _error_ends_session(error: Exception, *, single_turn: bool) -> bool:
    """Whether an error from driving a Turn ends the Session, which otherwise fails only that Turn.

    The Session ends when it is single-turn, on an error Temporal must handle, while a cancellation of the serving
    task is still requested (the Workflow's own), and on a cancellation or an error with its own Session failure code
    (a lost sandbox, a failed commit, a missing connector) anywhere in the chain: also when another error carries it
    or was raised while handling it. Otherwise only the Turn fails.

    An expired `asyncio.timeout` (a `TimeoutError` carrying the cancellation it withdrew from the task) fails only
    its Turn: that cancellation is how the deadline stopped its code. (Over an activity or a child Workflow, Temporal
    raises the operation's own cancellation instead, and the Session ends.)

    Runs on the serving task, which a Workflow cancellation cancels.
    """

    if single_turn or _error_for_temporal(error) is not None:
        return True
    task = asyncio.current_task()
    if task is not None and task.cancelling() > 0:
        return True
    carrier: BaseException | None = None
    for cause in exception_chain(error):
        if classify_session_failure(cause).code != wire.SessionRuntimeFailureCode.INTERNAL_ERROR:
            return True
        if temporalio.exceptions.is_cancelled_exception(cause) and not isinstance(carrier, TimeoutError):
            return True
        carrier = cause
    return False


def _error_for_temporal(error: Exception) -> Exception | None:
    """The error the Workflow must raise for Temporal itself to handle `error`, or None if the Session ends on it.

    A cancellation, raised as it is, cancels the Workflow. A nondeterminism error is raised on its own, also when
    it is the cause of another error or was being handled when another was raised. It then fails only the Workflow
    task, which a worker with the fixed code replays. Raised inside a `FailureError`, it would fail the whole
    execution. Every other error, an activity's included, is recorded in the history, so ending the Session failed
    on it replays the same way.
    """

    if temporalio.exceptions.is_cancelled_exception(error):
        return error
    return next(
        (cause for cause in exception_chain(error) if isinstance(cause, temporalio.workflow.NondeterminismError)), None
    )


async def _close_workflow_binding(
    binding: WorkflowSessionBinding,
    *,
    primary_error: BaseException | None,
) -> SessionCleanupFailedError | None:
    """Keep an active Workflow failure primary if binding cleanup also fails.

    With no active failure, return the cleanup failure, which fails the Session, unless it is a managed sandbox's
    failed delete.
    """

    if isinstance(primary_error, GeneratorExit):
        # Coroutine finalization cannot await cleanup or act in another Workflow's context.
        return None
    try:
        await binding.close()
    except BaseException as cleanup_error:
        if primary_error is not None:
            primary_error.add_note(f"Workflow binding cleanup failed: {cleanup_error!r}")
            return None
        if not isinstance(cleanup_error, Exception):
            raise
        if (temporal_error := _error_for_temporal(cleanup_error)) is not None:
            raise temporal_error
        if (sandbox_kind := managed_sandbox_delete_failure_kind(cleanup_error)) is not None:
            # The Session keeps its end: its provider deletes the sandbox anyway, as after a failed idle release.
            cause = cleanup_error.__cause__ or cleanup_error
            # A failed activity's cause names the exception the activity raised.
            error_type = (cause.type if isinstance(cause, temporalio.exceptions.ApplicationError) else None) or type(
                cause
            ).__name__
            logger.warning(
                "session_sandbox_delete_failed",
                session_id=binding.session_id,
                sandbox=sandbox_kind,
                error_type=error_type,
                error_message=str(cause),
            )
            runtime_metrics.record_sandbox_delete_failure(sandbox=sandbox_kind, error_type=error_type)
            return None
        # Temporal would retry the Workflow task until the execution timeout, and each retry
        # replays the same recorded cleanup failure. Fail the Session instead.
        logger.error(
            "session_cleanup_failed", error_type=type(cleanup_error).__name__, error_message=str(cleanup_error)
        )
        failure = SessionCleanupFailedError(f"Workflow binding cleanup failed: {cleanup_error}")
        failure.__cause__ = cleanup_error
        return failure
    return None


async def _drain_message_handlers(workflow: _UnifiedHarnessControlPlaneWorkflow) -> None:
    if not workflow.message_handlers_idle:
        await workflows.workflow.wait_condition(lambda: workflow.message_handlers_idle)


def _is_context_only(message: MessageUpdateInput) -> bool:
    return isinstance(message, _ContextOrMessageUpdateInput) and message.context_only


def _accept_message(
    message_entry_id: HistoryEntryId | None, *, turn_id: str, steered: bool
) -> wire.SessionMessageVerdict:
    return wire.SessionMessageVerdict(
        accepted=True, message_entry_id=message_entry_id, turn_id=turn_id, steered=steered
    )


def _refuse_message(
    reason: wire.SessionCommandVerdictReason,
    *,
    active_turn_id: str | None = None,
    code: str | None = None,
    message: str | None = None,
) -> wire.SessionMessageVerdict:
    return wire.SessionMessageVerdict(
        accepted=False, reason=reason, active_turn_id=active_turn_id, code=code, message=message
    )


def _command_id(command: wire.SessionWorkflowCommand) -> str | None:
    return str(command.command_id) if command.command_id is not None else None


def _genai_agent(
    params: wire.SessionWorkflowStartInput,
    child_session: StartSessionRequest | None,
    agent_description: str | None,
) -> GenAIAgentIdentity | None:
    """The agent a Session's Turns run as, for their `invoke_agent` spans."""
    # A child Session carries its root's agent fields. Its Turns are started by its
    # parent's agent tool calls, whose trace parent names the subagent instead.
    if child_session is not None:
        return None
    return GenAIAgentIdentity.of(name=params.agent_name, id=str(params.agent_id), description=agent_description)


def _genai_trace_parent(
    metadata: wire.CommandMetadata | None,
    session_id: str,
    turn_id: str,
    agent: GenAIAgentIdentity | None,
) -> GenAIRootTraceParent | None:
    """Map an eligible command's serialized trace context to its Turn's GenAI parent."""
    return turn_observability.genai_trace_parent(
        metadata.observability if metadata is not None else None,
        session_id=session_id,
        turn_id=turn_id,
        agent=agent,
    )


def _restored_turn_traced(restored: WorkflowContinuationState | None) -> bool:
    if restored is None:
        return False
    state = restored.hosted.runtime
    active_turn = state.event_producer.active_turn
    return active_turn is not None and active_turn.turn_id in state.genai_agent_operations


def _single_turn(params: wire.SessionWorkflowStartInput) -> bool:
    return isinstance(params.app_context, dict) and params.app_context.get("single_turn") is True


def _continue_as_new_suggested() -> bool:
    try:
        return temporalio.workflow.info().is_continue_as_new_suggested()
    except Exception:
        return False


@dataclass(frozen=True, slots=True, kw_only=True)
class _HistoryLimit:
    """The history size and event count at which a Session continues as new, instead of Temporal's suggestion."""

    max_bytes: int
    max_events: int

    @classmethod
    def from_settings(cls, settings: config.AppSettings) -> "_HistoryLimit | None":
        if settings.continue_as_new_history_bytes is None or settings.continue_as_new_history_events is None:
            return None
        return cls(max_bytes=settings.continue_as_new_history_bytes, max_events=settings.continue_as_new_history_events)


def _history_full(limit: _HistoryLimit | None) -> bool:
    """Whether the history is large enough to continue as new: by the worker's limit, or else by Temporal's
    suggestion."""
    if limit is None:
        return _continue_as_new_suggested()
    if not temporalio.workflow.in_workflow():
        return False
    # Temporal records both in the started event of the current Workflow task, so a replay reads the same values.
    info = temporalio.workflow.info()
    return info.get_current_history_size() >= limit.max_bytes or info.get_current_history_length() >= limit.max_events


_UPDATES_BEFORE_CONTINUATION = 1_800
"""The accepted Updates after which a Session with its own history limit continues as new. Temporal refuses every
Update of a run from 2,000 (``limit.workflowExecution.maxTotalUpdates``) and suggests continuing as new at 90% of it;
with its own limit, the Session does not read that suggestion, so it counts them itself. Like the suggestion, it is
checked between steps, so more than 200 Updates during one long step can still reach Temporal's limit."""


def _target_version_changed() -> bool:
    return workflows.workflow.is_target_version_changed()


def _run_age() -> timedelta:
    return temporalio.workflow.now() - temporalio.workflow.info().start_time


def _takes_upgrades(
    params: wire.SessionWorkflowStartInput, *, upgrade_check_interval_seconds: float, versioned: bool
) -> bool:
    """Whether the Session moves to the build new Sessions start on, between Turns.

    An unversioned worker has no other build to move to. A Session started on its agent version by ID stays on that
    version, and the build holds the version's code, unless the Session runs on the shared worker: there the build
    holds no agent code, and the Session's definition comes with its start input on every build.
    """
    if upgrade_check_interval_seconds <= 0 or not versioned:
        return False
    return not params.started_by_agent_id or params.shared_worker_agent is not None


def _worker_versioned() -> bool:
    # The worker's own versioning config, as the Workflows SDK checks it to run PINNED. Temporal reports a
    # default build id for an unversioned worker too, so the Workflow's current version cannot tell.
    versioning = workflow_config.worker.versioning
    return bool(versioning.enabled and versioning.deployment_name and versioning.build_id)


class _WorkflowContinuationPolicy:
    """Continue-As-New when the history is large enough, by the worker's limit or else by Temporal's suggestion, or
    between Turns once another build of the agent is current, at most once per Turn or check interval, unless a stop
    already owes its outcome here."""

    def __init__(
        self,
        stop_requested: Callable[[], bool] = lambda: False,
        *,
        between_turns: Callable[[], bool] = lambda: False,
        turn_finished: Callable[[], bool] = lambda: False,
        upgrade_check_interval_ms: int | None = None,
        history_limit: _HistoryLimit | None = None,
        accepted_updates: Callable[[], int] = lambda: 0,
    ) -> None:
        self._stop_requested = stop_requested
        self._between_turns = between_turns
        self._turn_finished = turn_finished
        self._upgrade_check_interval_ms = upgrade_check_interval_ms
        self._history_limit = history_limit
        self._accepted_updates = accepted_updates

    def continuation_requested(self) -> bool:
        # A stopping Workflow drives its interrupted Turn to an outcome instead of carrying it.
        if self._stop_requested():
            return False
        return (
            _history_full(self._history_limit)
            or self._updates_full()
            or (self._may_move() and self.upgrade_requested())
        )

    def _updates_full(self) -> bool:
        # Without its own limit, the Session reads Temporal's suggestion, which covers the Update limit too.
        return self._history_limit is not None and self._accepted_updates() >= _UPDATES_BEFORE_CONTINUATION

    def upgrade_requested(self) -> bool:
        """Whether the next run starts on the build that new Sessions start on.

        Only between Turns: the state that crosses builds is then the state a Turn resumes from, never a
        Turn in progress.
        """

        if self._upgrade_check_interval_ms is None or self._stop_requested():
            return False
        return self._between_turns() and _target_version_changed()

    def _may_move(self) -> bool:
        # A run continues as new to upgrade only once it has finished a Turn or run one check interval: some
        # Temporal servers say another build is current to a run already on that build, so the move lands on the
        # same build, and the new run would otherwise move again at once. A Turn needs a message, so moves at Turn
        # ends cannot loop either. A run that continues as new anyway, its history full, still upgrades: that
        # cannot repeat at once.
        check_every_ms = self._upgrade_check_interval_ms
        if check_every_ms is None:
            return False
        return self._turn_finished() or _run_age() >= timedelta(milliseconds=check_every_ms)


def _build_determinism_source() -> LocalDeterminismSource | WorkflowDeterminismSource:
    if not temporalio.workflow.in_workflow():
        return LocalDeterminismSource()
    return WorkflowDeterminismSource(
        time_unix_ms=_workflow_time_unix_ms,
        random_seed=lambda: temporalio.workflow.random().getrandbits(32),
    )


def _run_failed(failure: SessionFailure | None, primary_error: BaseException | None) -> bool:
    if failure is not None:
        return True
    return isinstance(primary_error, Exception) and not _caused_by_cancellation(primary_error)


def _caused_by_cancellation(error: BaseException) -> bool:
    # Mirrors Nuage's contains_cancellation so both engines label the same Turns cancelled.
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, asyncio.CancelledError) or temporalio.exceptions.is_cancelled_exception(current):
            return True
        current = current.__cause__
    return False


def _workflow_time_unix_ms() -> int:
    if temporalio.workflow.in_workflow():
        return int(temporalio.workflow.now().timestamp() * 1000)
    return int(time.time() * 1000)


def _chain_id() -> str:
    # The id of the chain's first run: the same in every run of the chain and when a run replays or is reset, and new
    # for each revival, unlike the Workflow id.
    return temporalio.workflow.info().first_execution_run_id


__all__ = [
    "AdmittedWorkflowMessage",
    "WorkflowContinuationState",
    "WorkflowPublicationState",
    "WorkflowSessionBinding",
    "build_workflow_class",
]
