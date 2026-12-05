"""Workflow activities for Agents SDK-authored Harness capabilities.

User callables, remote MCP requests, and connector requests execute in
activities. The Workflow thread retains only serializable configuration and
binding identities.
"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from collections.abc import Set as AbstractSet
from contextlib import asynccontextmanager, nullcontext
from datetime import timedelta
from typing import cast
from uuid import UUID

import temporalio.activity
import temporalio.workflow
from pydantic import BaseModel, JsonValue
from temporalio.exceptions import ActivityError, ApplicationError, FailureError

from mistralai.vibe.harness.app_server.session.models.content import ContentBlock
from mistralai.vibe.harness.app_server.session.procedures.session import ContextMessage
from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.capabilities import (
    ActionResultReporter,
    CallableBoundCapabilityHandler,
    CallableRegistration,
    CallbackRegistration,
    CapabilityBindingReference,
    CapabilityInvocation,
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    CapabilityRegistrationRegistry,
    DirectCapabilityCallableAdapter,
    McpSourceConfiguration,
    McpToolCallRequest,
    McpToolCallResult,
    MistralConnectorCatalog,
    MistralConnectorConfiguration,
    ProvidedToolInvocation,
    capability_execution_error,
    capability_subject,
    pass_result_reporter,
)
from mistralai.vibe.harness.runtime.capabilities.models import McpStdioSourceConfiguration, json_size
from mistralai.vibe.harness.runtime.capabilities.plugins.dynamic import (
    DynamicCapabilityExecutionRequest,
    DynamicCapabilityExecutor,
    DynamicCapabilityRequest,
    DynamicCapabilityResult,
)
from mistralai.vibe.harness.runtime.capabilities.plugins.mcp import McpCapabilityHost, McpSourceUnavailableError
from mistralai.vibe.harness.runtime.capabilities.plugins.mistral_connectors import (
    MistralConnectorHost,
    MistralConnectorHostListing,
    MistralConnectorNotConnectedError,
    MistralConnectorNotFoundError,
    MistralConnectorVerificationUnavailableError,
    omit_tool_catalogs,
)
from mistralai.vibe.harness.runtime.hosts.mcp_http import McpHttpCapabilityHost
from mistralai.vibe.harness.runtime.hosts.mcp_stdio import McpStdioCapabilityHost
from mistralai.vibe.harness.runtime.hosts.workflows import (
    WORKFLOW_SANDBOX_EXECUTION,
    WorkflowActivityInvoker,
    WorkflowSessionEventPublisher,
    WorkflowToolResultActivityInvoker,
    WorkflowToolResultTarget,
    execute_dynamic_capability,
)
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import sealable_activity
from mistralai.vibe.harness.runtime.hosts.workflows.harness_definition import (
    WorkflowHarnessDefinition,
)
from mistralai.vibe.harness.runtime.hosts.workflows.heartbeat import ACTIVITY_HEARTBEAT_TIMEOUT, heartbeat_while_running
from mistralai.vibe.harness.runtime.hosts.workflows.mcp import (
    WorkflowMcpActivities,
    WorkflowMcpCapabilityHost,
    WorkflowMcpListToolsActivityRequest,
    WorkflowMcpListToolsActivityResult,
    WorkflowMcpStopProcessesActivityRequest,
    non_retryable_mcp_list_error,
)
from mistralai.vibe.harness.runtime.logging import bound_log_ids, get_logger
from mistralai.vibe.harness.runtime.processes import DEFAULT_BACKGROUND_PROCESS_LIMIT
from mistralai.vibe.harness.runtime.sandbox import (
    SANDBOX_PROVISIONING_FAILED,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxPort,
    SandboxProcessTransport,
    SandboxProvisioningError,
    SandboxReadFileRequest,
    SandboxReadFileResult,
    WorkflowSandboxCommandPreparationError,
    sandbox_command_preparation_failure_message,
    sandbox_provisioning_failure_message,
)
from mistralai.vibe.harness.runtime.sandbox_loss import is_sandbox_lost_error
from mistralai.vibe.harness.runtime.session.runtime import SessionRuntime
from mistralai.vibe.harness.runtime.session.state import RuntimeSessionState
from mistralai.vibe.harness.sandbox_helpers.processes.protocol import process_dispose_timeout_seconds
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import control_plane as worker_control_plane
from mistralai.vibe_agents.sdk.app.worker import hook_notice, model_clients, progress_notice, sandbox_access
from mistralai.vibe_agents.sdk.app.worker import session_inbound_sender as session_inbound_sender_module
from mistralai.vibe_agents.sdk.app.worker import skills as worker_skills
from mistralai.vibe_agents.sdk.app.worker.heartbeat import stop_when_cancelled
from mistralai.vibe_agents.sdk.assembly import (
    activity_inputs,
    assemble,
    capabilities,
    connectors,
    tool_identity,
    tool_results,
)
from mistralai.vibe_agents.sdk.assembly.activity_inputs import (
    CallableActivityInput,
    ConnectorActivityInput,
    HookActivityInput,
    ToolActivityInput,
)
from mistralai.vibe_agents.sdk.assembly.stateful import SavedStateTooLargeError, StateMap
from mistralai.vibe_agents.sdk.authoring import contracts, hook_call
from mistralai.vibe_agents.sdk.authoring.channels.session_inbounds import session_inbound_sender
from mistralai.vibe_agents.sdk.authoring.tool_errors import failed_tool_result
from mistralai.vibe_agents.sdk.resources import tools as resource_tools
from mistralai.vibe_agents.sdk.transport import remote as remote_transport
from mistralai.vibe_agents.session_workflow.skills import skill_id_from_uri
from mistralai.vibe_agents.sessions_client.api_models_v1 import (
    OwnSessionInstructionsDeleteRequest,
    OwnSessionInstructionsUpsertRequest,
    OwnSessionTurnSteerRequest,
)
from mistralai.workflows.core.temporal.context_handler_interceptor import define_context, retrieve_context

_CAPABILITY_ACTIVITY_NAME = "agents_sdk_harness_capability"
_TOOL_ACTIVITY_NAME = "agents_sdk_harness_tool"
_SANDBOX_CAPABILITY_ACTIVITY_NAME = "agents_sdk_harness_sandbox_capability"
_SANDBOX_TOOL_ACTIVITY_NAME = "agents_sdk_harness_sandbox_tool"
_MCP_LIST_ACTIVITY_NAME = "agents_sdk_harness_mcp_list_tools"
_DYNAMIC_ACTIVITY_NAME = "agents_sdk_harness_dynamic_capability"
# A stdio source's activities also take the Session ID and its sandbox connection. They are separate
# activities so that the others keep their inputs, which workers already running decode.
_MCP_LIST_STDIO_ACTIVITY_NAME = "agents_sdk_harness_mcp_list_stdio_tools"
_STDIO_DYNAMIC_ACTIVITY_NAME = "agents_sdk_harness_stdio_dynamic_capability"
_MCP_STOP_ACTIVITY_NAME = "agents_sdk_harness_mcp_stop_processes"
_MCP_STOP_TIMEOUT = timedelta(seconds=process_dispose_timeout_seconds(DEFAULT_BACKGROUND_PROCESS_LIMIT) + 30)
_CONNECTORS_LIST_ACTIVITY_NAME = "agents_sdk_harness_connectors_list"
_CONNECTORS_APPLY_ACTIVITY_NAME = "agents_sdk_harness_connectors_apply"
# The most tool catalog bytes a connector listing carries in its activity result: half of Temporal's 2 MB payload
# limit. It counts the catalogs only; the other half is left for the descriptors and the payload envelope, which
# escapes this JSON once more. A user's signed-in connectors can list more than 2 MB of tools; the Harness lists the
# tools of each stripped connector one source at a time.
_CARRIED_TOOL_CATALOGS_MAX_BYTES = 1_000_000
# The ApplicationError type that carries a MistralConnectorNotFoundError out of the activity.
_CONNECTOR_NOT_FOUND_ERROR_TYPE = "MistralConnectorNotFoundError"
_CONNECTOR_NOT_CONNECTED_ERROR_TYPE = "MistralConnectorNotConnectedError"
_CONNECTOR_VERIFICATION_UNAVAILABLE_ERROR_TYPE = "MistralConnectorVerificationUnavailableError"

# The heartbeat, not the timeout, detects a lost worker, so the timeout can leave room for long tools.
_TOOL_TIMEOUT = timedelta(minutes=30)
# Our own deadline ends a long tool call with a clear error before Temporal's limit is reached.
_TOOL_DEADLINE = _TOOL_TIMEOUT - timedelta(minutes=1)

logger = get_logger(__name__)


class CapabilityActivityResult(BaseModel):
    """The result of one authored capability call, with the value the next call of its row starts from.

    ``state`` is ``None`` when the row has no state or the call left its value unchanged.
    """

    result: CapabilityInvocationResult
    state: JsonValue | None = None


@sealable_activity(name=_CAPABILITY_ACTIVITY_NAME)
async def invoke_agent_capability(
    row: HookActivityInput,
    invocation: CapabilityInvocation,
    sandbox_connection: sandbox_access.CapabilitySandbox | None = None,
    state: JsonValue | None = None,
) -> CapabilityActivityResult:
    """Rebuild and invoke one authored Hook outside the Workflow thread.

    ``state`` is the row's saved value in the Workflow; ``None`` means the value fixed at assembly.
    """

    return await _invoke_agent_capability(row, invocation, sandbox_connection, state)


@sealable_activity(
    name=_TOOL_ACTIVITY_NAME,
    retry_policy_max_attempts=1,
    start_to_close_timeout=_TOOL_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
)
async def invoke_agent_tool(
    row: ToolActivityInput,
    invocation: CapabilityInvocation,
    state: JsonValue | None = None,
    result_target: WorkflowToolResultTarget | None = None,
) -> CapabilityActivityResult:
    """Invoke an authored Tool whose side effects must not repeat after a lost execution.

    ``result_target`` is where the call's partial results go; a Session that shows none passes none.
    """

    return await _invoke_tool(row, invocation, None, state, result_target)


@sealable_activity(
    name=_SANDBOX_TOOL_ACTIVITY_NAME,
    retry_policy_max_attempts=1,
    start_to_close_timeout=_TOOL_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
)
async def invoke_sandbox_tool(
    row: ToolActivityInput,
    invocation: CapabilityInvocation,
    sandbox_connection: sandbox_access.CapabilitySandbox,
    state: JsonValue | None = None,
    result_target: WorkflowToolResultTarget | None = None,
) -> CapabilityActivityResult:
    """Invoke a tool marked to reach the sandbox, such as ``materialize_resource``, as ``invoke_agent_tool`` does."""

    return await _invoke_tool(row, invocation, sandbox_connection, state, result_target)


async def _invoke_tool(
    row: ToolActivityInput,
    invocation: CapabilityInvocation,
    sandbox_connection: sandbox_access.CapabilitySandbox | None,
    state: JsonValue | None,
    result_target: WorkflowToolResultTarget | None = None,
) -> CapabilityActivityResult:
    reporter = (
        ActionResultReporter.open(lambda: WorkflowSessionEventPublisher.for_tool_result_target(result_target))
        if result_target is not None
        else None
    )
    returned = False
    try:
        # An interrupt stops the tool within about a second; the worker's heartbeat alone takes up to 48 s.
        async with heartbeat_while_running(), stop_when_cancelled():
            # Race the call against the deadline: a tool that ignores cancellation must not hold the call.
            # The call's task copies the reporter passed here, and the identity its tools call Mistral as.
            with pass_result_reporter(reporter), tool_identity.tools_act_as_session_user():
                call = asyncio.create_task(_invoke_agent_capability(row, invocation, sandbox_connection, state))
            try:
                done, _ = await asyncio.wait({call}, timeout=_TOOL_DEADLINE.total_seconds())
            except asyncio.CancelledError:
                _abandon(call)
                raise
            if call in done:
                returned = True
                return call.result()
            _abandon(call)
            # The call did not finish, so its value is not saved.
            return CapabilityActivityResult(result=_tool_timeout(invocation))
    finally:
        # Before the activity returns: no partial result may follow the result, even from a call
        # abandoned at its deadline.
        if reporter is not None:
            await reporter.aclose(send_unsent=returned)


# Abandoned tool calls stay referenced until they end, so the event loop does not drop them early.
_ABANDONED_TOOL_CALLS: set[asyncio.Task[CapabilityActivityResult]] = set()


def _abandon(call: asyncio.Task[CapabilityActivityResult]) -> None:
    """Cancel a tool call without waiting for it, and discard its late result or error."""

    call.cancel()
    _ABANDONED_TOOL_CALLS.add(call)
    call.add_done_callback(_discard_late_outcome)


def _discard_late_outcome(call: asyncio.Task[CapabilityActivityResult]) -> None:
    _ABANDONED_TOOL_CALLS.discard(call)
    if not call.cancelled():
        call.exception()


def _tool_timeout(invocation: CapabilityInvocation) -> CapabilityInvocationFailed:
    # A synchronous tool keeps running in its thread: Python cannot stop a thread, so only the wait ends.
    minutes = _TOOL_DEADLINE.total_seconds() / 60
    tool = invocation.tool.qualified_name if isinstance(invocation, ProvidedToolInvocation) else None
    return CapabilityInvocationFailed(
        error=core_protocol.ProtocolError(
            code="tool_timeout",
            message=(
                f"The tool did not finish within {minutes:g} minutes, so the call was ended."
                " It may or may not have taken effect."
            ),
            retryable=False,
            details={"tool": tool, "outcome": "unknown"},
        )
    )


@sealable_activity(name=_SANDBOX_CAPABILITY_ACTIVITY_NAME, retry_policy_max_attempts=1)
async def invoke_sandbox_capability(
    row: HookActivityInput,
    invocation: CapabilityInvocation,
    sandbox_connection: sandbox_access.HookSandboxConnection,
    state: JsonValue | None = None,
) -> CapabilityActivityResult:
    """Invoke sandbox-backed authoring without retrying side effects."""

    return await _invoke_agent_capability(row, invocation, sandbox_connection, state)


async def _invoke_agent_capability(
    row: CallableActivityInput,
    invocation: CapabilityInvocation,
    sandbox_connection: sandbox_access.HookSandboxConnection | None,
    state: JsonValue | None = None,
) -> CapabilityActivityResult:
    session_id = row.session_id
    if session_id is None:
        session_id = temporalio.activity.info().workflow_id
        if session_id is None:
            raise RuntimeError("Workflow capability activity has no Workflow ID")
        row = row.model_copy(update={"session_id": session_id})

    sandbox = await sandbox_access.open_activity_sandbox(sandbox_connection)
    resolver = capabilities.workflow_capability_resolver
    # This activity's one row reads its value from, and saves it to, a map of its own.
    state_key = resolver.state_key(row.capability_provider_id, row.binding_id)
    values = StateMap({state_key: state} if state_key is not None and state is not None else None)
    # A row whose function this worker lacks must not fail calls to the others. Registration
    # happens at worker boot on a pinned chain, so a retry cannot help.
    try:
        registration = resolver.build_capability_registration(row, sandbox=sandbox, values=values)
    except capabilities.CapabilityNotRegisteredError as error:
        return CapabilityActivityResult(result=_missing_capability_binding(str(error)))
    handler = CallableBoundCapabilityHandler(
        DirectCapabilityCallableAdapter(
            registration.callable,
            propagate_sandbox_loss=(sandbox_connection is not None and sandbox_connection.propagate_sandbox_loss),
        )
    )
    # Only a Hook sends its Session context, as on the local host.
    hook = isinstance(row, HookActivityInput)
    # The Hook or Tool's lines carry its Session, Turn and Action ids, as the model call's do.
    try:
        with (
            bound_log_ids(session_id=row.session_id, turn_id=invocation.turn_id, action_id=invocation.action_id),
            contracts.hook_session_sender(_WORKFLOW_HOOK_SESSION_SENDER) if hook else nullcontext(),
            # ctx.session.channels.inbounds, in a Tool or a Hook: calls to the Session's own Workflow.
            session_inbound_sender(
                session_inbound_sender_module.WorkflowSessionInboundSender(),
                session_id=session_id,
            ),
        ):
            async with (
                hook_call.hook_call_outputs(
                    cards=progress_notice.hook_progress_card, notices=hook_notice.post_hook_notice
                )
                if hook
                else nullcontext()
            ):
                result = await handler.invoke(invocation)
    except sandbox_access.SandboxNeeded:
        # This run ends here; the Workflow creates the sandbox, then runs the Hook again from its start.
        raise ApplicationError(
            "The hook used a sandbox that does not exist yet",
            type=sandbox_access.SANDBOX_NEEDED_ERROR_TYPE,
            non_retryable=True,
        ) from None
    saved = values.get(state_key) if state_key is not None else None
    return CapabilityActivityResult(result=result, state=saved if saved != state else None)


class _WorkflowHookSessionSender:
    """A Hook's calls to its own Session: the Session whose Workflow runs the Hook.

    Its context and its instructions go through the Agents API, which records them and sends them to
    the Session's Workflow as the Session's principal, as it does a client's ``turn/steer``,
    ``instructions/upsert`` and ``instructions/delete``: the worker never sends those to a Session's Workflow
    itself. The Session's own inbounds are the Workflow's state, which the controller only mirrors, so a Tool or
    Hook sends those straight to the Workflow (``session_inbound_sender``). A send that fails raises
    ``OwnSessionSendError``, the ``RuntimeError`` the Hook's Session client documents, with the Agents API's status
    and code; an instructions change the Session API
    transport types raises its error instead.
    """

    async def send_context(
        self, *, session_id: str, turn_id: str, idempotency_key: str, context: list[ContentBlock]
    ) -> None:
        # A steer of context only never starts or extends a Turn, so a post-agent Hook cannot loop.
        request = OwnSessionTurnSteerRequest(
            session_id=UUID(session_id),
            expected_turn_id=turn_id,
            idempotency_key=idempotency_key,
            context_messages=[ContextMessage(content=list(context))],
            source=wire.AGENTS_SDK_COMMAND_SOURCE,
        )
        await worker_control_plane.steer_own_session_turn(request)

    async def upsert_instructions(self, *, session_id: str, idempotency_key: str, key: str, content: str) -> None:
        request = OwnSessionInstructionsUpsertRequest(
            session_id=UUID(session_id),
            idempotency_key=idempotency_key,
            key=key,
            content=content,
            source=wire.AGENTS_SDK_COMMAND_SOURCE,
        )
        try:
            await worker_control_plane.upsert_own_session_instructions(request)
        except worker_control_plane.OwnSessionSendError as error:
            typed = _instructions_refusal(
                error, method="app_server/session/instructions/upsert", idempotency_key=idempotency_key
            )
            if typed is None:
                raise
            raise typed from error

    async def delete_instructions(self, *, session_id: str, idempotency_key: str, key: str) -> None:
        request = OwnSessionInstructionsDeleteRequest(
            session_id=UUID(session_id),
            idempotency_key=idempotency_key,
            key=key,
            source=wire.AGENTS_SDK_COMMAND_SOURCE,
        )
        try:
            await worker_control_plane.delete_own_session_instructions(request)
        except worker_control_plane.OwnSessionSendError as error:
            typed = _instructions_refusal(
                error, method="app_server/session/instructions/delete", idempotency_key=idempotency_key
            )
            if typed is None:
                raise
            raise typed from error


_WORKFLOW_HOOK_SESSION_SENDER = _WorkflowHookSessionSender()


def _instructions_refusal(
    error: worker_control_plane.OwnSessionSendError, *, method: str, idempotency_key: str
) -> Exception | None:
    # The procedures answer as the Session API does, so a Hook's change fails as a client's change does.
    if error.refusal is None:
        return None
    return remote_transport.command_refusal(error.refusal, method=method) or remote_transport.instructions_refusal(
        error.refusal, method=method, idempotency_key=idempotency_key
    )


def _missing_capability_binding(message: str) -> CapabilityInvocationFailed:
    return CapabilityInvocationFailed.model_validate(
        {"error": {"code": "missing_capability_binding", "message": message, "retryable": False}}
    )


class AgentsSdkCapabilityActivityInvoker(WorkflowToolResultActivityInvoker):
    """Pass complete invocations, and a tool call's result target, to the Agents SDK capability activity."""

    async def invoke_provided_tool(
        self,
        activity: Callable[..., Awaitable[object]],
        invocation: ProvidedToolInvocation,
    ) -> object:
        return await self.invoke(activity, invocation, None)

    async def invoke_provided_tool_with_result_target(
        self,
        activity: Callable[..., Awaitable[object]],
        invocation: ProvidedToolInvocation,
        result_target: WorkflowToolResultTarget,
    ) -> object:
        return await self.invoke(activity, invocation, result_target)

    async def invoke(
        self,
        activity: Callable[..., Awaitable[object]],
        *activity_args: object,
        **activity_kwargs: object,
    ) -> object:
        return await activity(*activity_args, **activity_kwargs)


def _needed_a_sandbox(error: BaseException) -> bool:
    current: BaseException | None = error
    while current is not None:
        if isinstance(current, ApplicationError) and current.type == sandbox_access.SANDBOX_NEEDED_ERROR_TYPE:
            return True
        current = current.__cause__
    return False


async def _call_with_session_sandbox(
    access: sandbox_access.SessionSandboxAccess,
    invocation: CapabilityInvocation,
    run: Callable[[sandbox_access.CapabilitySandbox], Awaitable[CapabilityActivityResult]],
) -> CapabilityActivityResult:
    """Run one sandbox tool's activity, provisioning the sandbox first when none is ready."""
    # Connecting counts as a sandbox-backed operation: after a confirmed loss this provisions the
    # replacement before the call runs.
    try:
        connection = await access.connect()
    except SandboxProvisioningError as error:
        return CapabilityActivityResult(
            result=CapabilityInvocationFailed(
                error=core_protocol.ProtocolError(
                    code=SANDBOX_PROVISIONING_FAILED,
                    message=sandbox_provisioning_failure_message(error),
                    retryable=error.retryable,
                    details={"stage": error.stage},
                )
            )
        )
    except WorkflowSandboxCommandPreparationError as error:
        # Raised before the call started: the sandbox is still there, and a later call prepares it again.
        return CapabilityActivityResult(
            result=CapabilityInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="tool_execution_unavailable",
                    message=sandbox_command_preparation_failure_message(error),
                    retryable=error.retryable,
                )
            )
        )
    return await _run_on_session_sandbox(access, invocation, connection, run)


async def _call_hook_on_session_sandbox(
    access: sandbox_access.SessionSandboxAccess,
    invocation: CapabilityInvocation,
    run: Callable[[sandbox_access.HookSandboxConnection], Awaitable[CapabilityActivityResult]],
) -> CapabilityActivityResult:
    """Run one Hook's activity as a sandbox call: calling it creates no sandbox, its first use of one does, and it runs
    again on the new sandbox. A Hook whose sandbox is lost runs again, once, with no sandbox: one that only inspects
    the sandbox sees none and creates none, and one that uses it runs again on a replacement. Nothing retries a Hook,
    as the model retries a tool."""
    existing = await access.connect_existing()
    if existing is not None:
        try:
            return await run(existing)
        except ActivityError as error:
            if not is_sandbox_lost_error(error):
                raise
            access.mark_lost(existing)
    try:
        return await run(access.deferred())
    except (ActivityError, ApplicationError) as error:
        if not _needed_a_sandbox(error):
            raise
    # The last attempt: a loss on the replacement fails the call, as for a sandbox tool.
    return await _call_with_session_sandbox(access, invocation, run)


async def _run_on_session_sandbox(
    access: sandbox_access.SessionSandboxAccess,
    invocation: CapabilityInvocation,
    connection: sandbox_access.CapabilitySandbox,
    run: Callable[[sandbox_access.CapabilitySandbox], Awaitable[CapabilityActivityResult]],
) -> CapabilityActivityResult:
    """Run one sandbox activity of a Hook or sandbox tool: a lost sandbox fails the call, not the Session."""
    try:
        return await run(connection)
    except ActivityError as error:
        if not is_sandbox_lost_error(error):
            raise
        access.mark_lost(connection)
        # Same failure as the local host: the Hook or Tool's name, its error's type and text. A
        # converted cause prefixes its type in str(), so take its message instead.
        cause = error.cause
        message = cause.message if isinstance(cause, FailureError) else str(error)
        error_type = cause.type if isinstance(cause, ApplicationError) and cause.type else "RuntimeError"
        return CapabilityActivityResult(
            result=CapabilityInvocationFailed(
                error=capability_execution_error(capability_subject(invocation), error_type, message)
            )
        )


def build_workflow_registrations(
    definition: WorkflowHarnessDefinition,
    *,
    sandbox: sandbox_access.SessionSandboxAccess | None = None,
    values: StateMap | None = None,
    caller_headers: dict[str, str] | None = None,
    completion_identity: model_clients.SessionCompletionIdentity | None = None,
    user_linked_skills: worker_skills.UserLinkedSkills | None = None,
) -> CapabilityRegistrationRegistry:
    """Replace direct Python callables with activity-scheduling bindings.

    Only binding identities are needed here, so no worker function is built: a function this
    worker lacks fails its own calls (``missing_capability_binding``), not the whole Session.
    ``values`` holds the Workflow run's saved values: each activity of a stateful row starts from
    its row's value there, and a successful call's new value replaces it. Calls of one row run one
    at a time. ``caller_headers`` go to each Hook's activity in its context, for its sends to its own
    Session, and ``completion_identity`` for its own model calls as the Session's caller.
    ``materialize_resource`` copies only the Registry skills in ``user_linked_skills``, read at each call.
    """

    # Captured here, in the Workflow's main task, which holds the run's context, as for subagent procedures.
    hook_context = worker_control_plane.hook_activity_context(
        own_session_caller_headers=caller_headers, completion_identity=completion_identity
    )
    run_values = values if values is not None else StateMap()
    resolver = capabilities.workflow_capability_resolver
    # Built once per run, and replay, from one index of the tools and Hooks: each call carries only its row's.
    inputs = activity_inputs.callable_activity_inputs(definition)
    registrations: list[CallableRegistration | CallbackRegistration] = []
    sandbox_bindings = {
        capability.binding_id
        for capability in definition.capabilities
        if capability.kind == "hook"
        or (capability.kind == "tool" and resolver.reaches_sandbox(definition, capability.binding_id))
    }
    for capability in resolver.bound_capabilities(definition):
        reference = CapabilityBindingReference(id=capability.binding_id)
        if capability.kind == "callback":
            registrations.append(CallbackRegistration(reference=reference))
            continue
        state_key = resolver.state_key(definition.capability_provider_id, capability.binding_id)
        if (row := inputs.get(capability.binding_id)) is None:
            raise activity_inputs.missing_activity_input(definition, capability)
        if isinstance(row, activity_inputs.ToolActivityInput):
            tool_row = row

            # The SDK cannot know whether an authored tool is safe to run twice, so a lost call is not run again.
            async def call_tool(
                invocation: CapabilityInvocation,
                state: JsonValue | None,
                result_target: WorkflowToolResultTarget | None,
                *,
                access: sandbox_access.SessionSandboxAccess | None = (
                    sandbox if reference.id in sandbox_bindings else None
                ),
                bound_row: activity_inputs.ToolActivityInput = tool_row,
            ) -> CapabilityActivityResult:
                # Every argument is passed, so Temporal decodes each one by its declared type.
                if access is None:
                    return await invoke_agent_tool(bound_row, invocation, state, result_target)
                return await _call_with_session_sandbox(
                    access,
                    invocation,
                    lambda connection: invoke_sandbox_tool(bound_row, invocation, connection, state, result_target),
                )

            tool_call = _stateful_tool_call(reference.id, call_tool, state_key, run_values)
            if resolver.materializes_resources(definition, capability.binding_id):
                tool_call = _only_user_linked_skills(tool_call, user_linked_skills)
            registrations.append(CallableRegistration(reference=reference, callable=tool_call))
        else:
            hook_row = row

            async def call_hook(
                invocation: CapabilityInvocation,
                state: JsonValue | None,
                *,
                access: sandbox_access.SessionSandboxAccess | None = (
                    sandbox if reference.id in sandbox_bindings else None
                ),
                bound_hook_row: activity_inputs.HookActivityInput = hook_row,
            ) -> CapabilityActivityResult:
                if access is not None:

                    async def run(
                        connection: sandbox_access.HookSandboxConnection,
                    ) -> CapabilityActivityResult:
                        with define_context(hook_context):
                            return await invoke_sandbox_capability(bound_hook_row, invocation, connection, state)

                    return await _call_hook_on_session_sandbox(access, invocation, run)
                # Temporal drops all argument types when the input count differs from the declared parameters.
                with define_context(hook_context):
                    return await invoke_agent_capability(bound_hook_row, invocation, None, state)

            registrations.append(
                CallableRegistration(
                    reference=reference,
                    callable=_skipping_unmatched_tools(
                        _stateful_activity_call(reference.id, call_hook, state_key, run_values),
                        resolver.hook_match_tools(definition, capability.binding_id),
                    ),
                )
            )
    return CapabilityRegistrationRegistry(registrations)


def _only_user_linked_skills(
    call: Callable[[CapabilityInvocation, WorkflowToolResultTarget | None], Awaitable[CapabilityInvocationResult]],
    user_linked_skills: worker_skills.UserLinkedSkills | None,
) -> Callable[[CapabilityInvocation, WorkflowToolResultTarget | None], Awaitable[CapabilityInvocationResult]]:
    """``call``, but a call naming a Registry skill the user did not link fails in the Workflow, with no activity."""

    allowed = user_linked_skills if user_linked_skills is not None else worker_skills.UserLinkedSkills()

    async def invoke(
        invocation: CapabilityInvocation, result_target: WorkflowToolResultTarget | None = None
    ) -> CapabilityInvocationResult:
        uri = invocation.arguments.get("uri") if isinstance(invocation, ProvidedToolInvocation) else None
        if isinstance(uri, str) and (
            refusal := resource_tools.unlinked_skill_refusal(uri, allowed, child=allowed.child)
        ):
            logger.warning(
                "agents_sdk linked skill copy refused",
                reason="not_user_linked",
                skill_id=str(skill_id_from_uri(uri)),
                child=allowed.child,
            )
            failed = failed_tool_result(refusal, tool_errors="show", tool_id=resource_tools.MATERIALIZE_RESOURCE)
            return tool_results.to_provided_tool_result(failed, result_schema=None)
        return await call(invocation, result_target)

    return invoke


def _skipping_unmatched_tools(
    call: Callable[[CapabilityInvocation], Awaitable[CapabilityInvocationResult]],
    match_tools: tuple[str, ...] | None,
) -> Callable[[CapabilityInvocation], Awaitable[CapabilityInvocationResult]]:
    """``call``, but a tool call the Hook's ``match_tools`` leaves out returns unchanged, with no activity."""

    if match_tools is None:
        return call

    async def invoke(invocation: CapabilityInvocation) -> CapabilityInvocationResult:
        skipped = assemble.skipped_tool_call_hook(invocation, match_tools)
        return skipped if skipped is not None else await call(invocation)

    return invoke


def _stateful_activity_call(
    binding_id: str,
    call: Callable[[CapabilityInvocation, JsonValue | None], Awaitable[CapabilityActivityResult]],
    state_key: str | None,
    values: StateMap,
) -> Callable[[CapabilityInvocation], Awaitable[CapabilityInvocationResult]]:
    async def invoke(invocation: CapabilityInvocation) -> CapabilityInvocationResult:
        return await _run_with_row_state(
            binding_id, invocation, state_key, values, lambda state: call(invocation, state)
        )

    return invoke


def _stateful_tool_call(
    binding_id: str,
    call: Callable[
        [CapabilityInvocation, JsonValue | None, WorkflowToolResultTarget | None],
        Awaitable[CapabilityActivityResult],
    ],
    state_key: str | None,
    values: StateMap,
) -> Callable[[CapabilityInvocation, WorkflowToolResultTarget | None], Awaitable[CapabilityInvocationResult]]:
    """As ``_stateful_activity_call``, for a tool: its call also takes where its partial results go."""

    async def invoke(
        invocation: CapabilityInvocation, result_target: WorkflowToolResultTarget | None = None
    ) -> CapabilityInvocationResult:
        return await _run_with_row_state(
            binding_id,
            invocation,
            state_key,
            values,
            lambda state: call(invocation, state, result_target),
        )

    return invoke


async def _run_with_row_state(
    binding_id: str,
    invocation: CapabilityInvocation,
    state_key: str | None,
    values: StateMap,
    run: Callable[[JsonValue | None], Awaitable[CapabilityActivityResult]],
) -> CapabilityInvocationResult:
    """Run one call from its row's saved value, and save the value it returns. Calls of one row run one at a time."""

    if state_key is None:
        return (await run(None)).result
    async with values.lock(state_key):
        outcome = await run(values.get(state_key))
        if outcome.state is not None:
            try:
                values.set(state_key, outcome.state)
            except SavedStateTooLargeError as error:
                # The call does not count: the previous value stays, and the call fails.
                return CapabilityInvocationFailed(
                    error=core_protocol.ProtocolError(
                        code="capability_execution_failed",
                        message=f"Could not save the state of {binding_id!r}: {error}",
                        retryable=False,
                        details={**capability_subject(invocation).details(), "error_type": type(error).__name__},
                    )
                )
        return outcome.result


class SessionStateReader:
    """Reads the Session's Runtime state from Workflow code, once its Runtime is open; None before."""

    def __init__(self) -> None:
        self._runtime: SessionRuntime | None = None

    def bind(self, runtime: SessionRuntime) -> None:
        self._runtime = runtime

    def __call__(self) -> RuntimeSessionState | None:
        return self._runtime.state if self._runtime is not None else None


class ConnectorActivityInvoker(WorkflowActivityInvoker):
    """Prepend the connector input of one immutable Vibe Harness definition to a Workflow activity call.

    With ``session_state``, a unified search call also carries the connectors the Session mounted, read here in
    Workflow code: its activity opens a new connector resource, which could only list the user's catalog.

    Build it in the Workflow's main task: each call carries the execution token that task holds.
    """

    def __init__(
        self,
        definition: WorkflowHarnessDefinition,
        *,
        credential_connector_names: Sequence[str] = (),
        session_state: Callable[[], RuntimeSessionState | None] | None = None,
    ) -> None:
        self._input = activity_inputs.connector_activity_input(definition, credential_connector_names)
        self._session_state = session_state
        # Build this in the Workflow's main task: only that task's context holds the execution token.
        # Each call restores this context, so an Activity scheduled from a handler, such as the
        # Harness's probe of failed connectors at a turn start, still carries the token, as
        # `control_plane.ActivitySessionControlPlane` does.
        # TODO: remove this copy and the control plane's once the Workflows SDK's context interceptor
        # keeps the run's context in signal and Update handlers.
        context = retrieve_context()
        # Only a context with a token is worth restoring: one read outside the main task has none,
        # and restoring it would hide the token of a caller that has it.
        self._workflow_context = context if context is not None and context.execution_token else None

    async def invoke(
        self,
        activity: Callable[..., Awaitable[object]],
        *activity_args: object,
        **activity_kwargs: object,
    ) -> object:
        connector_input = self._input_for(activity, activity_args)
        with define_context(self._workflow_context):
            return await activity(connector_input, *activity_args, **activity_kwargs)

    def _input_for(
        self, activity: Callable[..., Awaitable[object]], activity_args: Sequence[object]
    ) -> ConnectorActivityInput:
        request = activity_args[0] if activity_args else None
        if (
            self._session_state is None
            or activity is not invoke_dynamic_capability
            or not isinstance(request, DynamicCapabilityRequest)
            # Reading the state copies it: only a call that may be unified search's pays for that.
            or not connectors.may_be_unified_search_source(request.route.source)
        ):
            return self._input
        state = self._session_state()
        if state is None or not connectors.is_unified_search_source(state, request.route.source.id):
            return self._input

        return self._input.model_copy(
            update={"unified_search_connectors": connectors.session_unified_search_connectors(state)}
        )


@asynccontextmanager
async def _open_connector_resource(
    connector_input: ConnectorActivityInput,
) -> AsyncIterator[
    tuple[
        connectors.AgentsSdkConnectorResource,
        MistralConnectorConfiguration,
    ]
    | None
]:
    resolver = capabilities.workflow_capability_resolver
    credential_connector_names = connector_input.credential_connector_names
    slots = resolver.build_connector_slots(connector_input)
    discovery = resolver.build_connector_discovery(connector_input)
    if not resolver.requires_connector_host(connector_input, credential_connector_names):
        yield None
        return

    runtime_connector_config = connectors.runtime_connector_configuration(
        connector_input.connectors, credential_connector_names
    )
    connector_resource = connectors.AgentsSdkConnectorResource.from_workflow_context(
        slots,
        discovery=discovery,
        configuration=runtime_connector_config,
        credential_connector_names=credential_connector_names,
        session_id=connector_input.session_id,
        session_connectors=lambda: connector_input.unified_search_connectors,
    )
    try:
        yield connector_resource, runtime_connector_config
    finally:
        await connector_resource.close()


@asynccontextmanager
async def _open_mcp_host(
    connector_input: ConnectorActivityInput,
    source: McpSourceConfiguration,
) -> AsyncIterator[McpCapabilityHost]:
    if isinstance(source, McpStdioSourceConfiguration):
        # A stdio source reaches this activity, not its stdio twin, only when the Session has no sandbox.
        raise ApplicationError(
            f"stdio MCP source {source.id!r} needs the Session's sandbox, and this Session has none it can run in",
            type="McpStdioSandboxUnavailable",
            non_retryable=True,
        )
    if not connectors.is_agents_sdk_connector_source(source):
        yield McpHttpCapabilityHost()
        return

    async with _open_connector_resource(connector_input) as opened:
        if opened is None:
            raise RuntimeError(f"No authored connector can route source {source.id!r}")
        connector_resource, _ = opened
        yield connector_resource


@asynccontextmanager
async def _open_stdio_mcp_host(
    session_id: str,
    source: McpStdioSourceConfiguration,
    sandbox_connection: sandbox_access.McpSandboxConnection | None,
) -> AsyncIterator[McpCapabilityHost]:
    """Run ``source``'s server in the Session's sandbox, through a Host that lives as long as this activity.

    The processes outlive the Host: the next activity's Host finds them again in the process server's records.
    """

    if sandbox_connection is None:
        raise ApplicationError(
            f"stdio MCP source {source.id!r} needs the Session's sandbox, and this Session has none it can run in",
            type="McpStdioSandboxUnavailable",
            non_retryable=True,
        )
    driver = await sandbox_connection.attach()
    host = McpStdioCapabilityHost(
        SandboxProcessTransport(
            _ActivityProcessSandbox(driver, replaces_on_loss=sandbox_connection.propagate_sandbox_loss),
            calls=WORKFLOW_SANDBOX_EXECUTION,
        ),
        session_id=session_id,
    )
    try:
        yield host
    finally:
        await host.close()


class _ActivityProcessSandbox:
    """A sandbox the Workflow made ready, as the background-process transport reads it inside one activity.

    The activity does not replace a lost sandbox: the loss fails it, and the Workflow replaces the sandbox.
    """

    def __init__(self, driver: SandboxPort, *, replaces_on_loss: bool) -> None:
        self._driver = driver
        self._replaces_on_loss = replaces_on_loss

    @property
    def workspace(self) -> str:
        return self._driver.workspace

    @property
    def is_ready(self) -> bool:
        return True

    @property
    def replacement_pending(self) -> bool:
        return False

    @property
    def replaces_on_loss(self) -> bool:
        return self._replaces_on_loss

    async def execute(self, request: SandboxExecuteRequest) -> SandboxExecuteResult:
        return await self._driver.execute(request)

    async def read_file(self, request: SandboxReadFileRequest) -> SandboxReadFileResult:
        return await self._driver.read_file(request)


@sealable_activity(name=_MCP_LIST_ACTIVITY_NAME)
async def list_mcp_tools(
    connector_input: ConnectorActivityInput,
    request: WorkflowMcpListToolsActivityRequest,
) -> WorkflowMcpListToolsActivityResult:
    async with _open_mcp_host(connector_input, request.source) as host:
        return await _list_tools(host, request)


@sealable_activity(name=_MCP_LIST_STDIO_ACTIVITY_NAME)
async def list_stdio_mcp_tools(
    connector_input: ConnectorActivityInput,
    request: WorkflowMcpListToolsActivityRequest,
    session_id: str,
    sandbox_connection: sandbox_access.McpSandboxConnection | None,
) -> WorkflowMcpListToolsActivityResult:
    """List a stdio source's tools, from its server in the Session's sandbox. ``connector_input`` is unused."""

    del connector_input
    if not isinstance(request.source, McpStdioSourceConfiguration):
        raise ValueError(f"source {request.source.id!r} is not a stdio MCP source")
    async with _open_stdio_mcp_host(session_id, request.source, sandbox_connection) as host:
        return await _list_tools(host, request)


async def _list_tools(
    host: McpCapabilityHost, request: WorkflowMcpListToolsActivityRequest
) -> WorkflowMcpListToolsActivityResult:
    try:
        catalog = await host.list_tools(request.source)
    except McpSourceUnavailableError as error:
        final = non_retryable_mcp_list_error(error)
        if final is None:
            raise
        raise final from error
    return WorkflowMcpListToolsActivityResult(tools=catalog.tools, instructions=catalog.instructions)


class _ActivityDynamicCapabilityExecutor(DynamicCapabilityExecutor):
    def __init__(self, host: McpCapabilityHost) -> None:
        self._host = host

    async def invoke_dynamic_capability(
        self,
        request: DynamicCapabilityExecutionRequest,
    ) -> McpToolCallResult:
        return await self._host.call_tool(
            McpToolCallRequest(
                action_id=request.invocation.action_id,
                turn_id=request.invocation.turn_id,
                source=request.route.source,
                remote_tool_name=request.route.remote_tool_name,
                arguments=request.invocation.arguments,
                call_id=request.invocation.call_id,
                mcp_app=request.route.mcp_app,
            )
        )


@sealable_activity(
    name=_DYNAMIC_ACTIVITY_NAME,
    retry_policy_max_attempts=1,
    start_to_close_timeout=_TOOL_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
)
async def invoke_dynamic_capability(
    connector_input: ConnectorActivityInput,
    request: DynamicCapabilityRequest,
) -> DynamicCapabilityResult:
    """Call an MCP or connector tool, whose side effects must not repeat after a lost execution."""

    async with (
        heartbeat_while_running(),
        stop_when_cancelled(),
        _open_mcp_host(connector_input, request.route.source) as host,
    ):
        return await execute_dynamic_capability(
            _ActivityDynamicCapabilityExecutor(host),
            request,
        )


@sealable_activity(
    name=_STDIO_DYNAMIC_ACTIVITY_NAME,
    retry_policy_max_attempts=1,
    start_to_close_timeout=_TOOL_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
)
async def invoke_stdio_dynamic_capability(
    connector_input: ConnectorActivityInput,
    request: DynamicCapabilityRequest,
    session_id: str,
    sandbox_connection: sandbox_access.McpSandboxConnection | None,
) -> DynamicCapabilityResult:
    """Call a stdio source's tool on its server in the Session's sandbox; a lost execution is not resent.

    ``connector_input`` is unused.
    """

    del connector_input
    source = request.route.source
    if not isinstance(source, McpStdioSourceConfiguration):
        raise ValueError(f"source {source.id!r} is not a stdio MCP source")
    async with (
        heartbeat_while_running(),
        stop_when_cancelled(),
        _open_stdio_mcp_host(session_id, source, sandbox_connection) as host,
    ):
        return await execute_dynamic_capability(
            _ActivityDynamicCapabilityExecutor(host),
            request,
        )


def build_workflow_mcp_host(
    definition: WorkflowHarnessDefinition,
    sandbox: sandbox_access.McpSandboxAccess | None = None,
    session_state: Callable[[], RuntimeSessionState | None] | None = None,
) -> WorkflowMcpCapabilityHost:
    """The MCP Host of a Session's Workflow. ``session_state`` reads its Runtime state, for unified search calls."""

    invoker = ConnectorActivityInvoker(definition, session_state=session_state)
    if sandbox is None or definition.session_id is None:
        # No sandbox runs a stdio server: a stdio source fails in its list activity, and nothing is stopped.
        return WorkflowMcpCapabilityHost(
            activities=WorkflowMcpActivities(list_tools=list_mcp_tools),
            dynamic_activity=invoke_dynamic_capability,
            activity_invoker=invoker,
        )
    return WorkflowMcpCapabilityHost(
        activities=WorkflowMcpActivities(list_tools=list_mcp_tools, stop_processes=stop_mcp_processes),
        dynamic_activity=invoke_dynamic_capability,
        activity_invoker=_StdioMcpSandboxInvoker(invoker, sandbox, definition.session_id),
    )


@sealable_activity(
    name=_MCP_STOP_ACTIVITY_NAME,
    # The process server's own dispose budget, plus the time to reach the sandbox; the retry policy bounds
    # the whole, so the Workflow sets no timer of its own around it.
    start_to_close_timeout=_MCP_STOP_TIMEOUT,
    # A stop replays its receipt, so another attempt is safe.
    retry_policy_max_attempts=3,
)
async def stop_mcp_processes(
    connector_input: ConnectorActivityInput,
    request: WorkflowMcpStopProcessesActivityRequest,
    session_id: str,
    sandbox_connection: sandbox_access.McpSandboxConnection | None,
) -> None:
    """Stop the Session's stdio MCP servers: those of ``request.sources``, or with ``None`` all of them,
    by disposing of the Session's process server. ``connector_input`` is unused. Without a sandbox, no
    server runs, so there is nothing to stop."""

    del connector_input
    if sandbox_connection is None:
        return
    driver = await sandbox_connection.attach()
    host = McpStdioCapabilityHost(
        SandboxProcessTransport(
            _ActivityProcessSandbox(driver, replaces_on_loss=sandbox_connection.propagate_sandbox_loss),
            calls=WORKFLOW_SANDBOX_EXECUTION,
        ),
        session_id=session_id,
    )
    try:
        if request.sources is None:
            await host.dispose_processes()
        else:
            await host.stop_sources(request.sources)
    finally:
        await host.close()


class _StdioMcpSandboxInvoker(WorkflowActivityInvoker):
    """Run a stdio MCP source's activities as their stdio twins, handed the Session ID and its sandbox.

    The sandbox is provisioned on first use. Other sources' activities run unchanged, with their inputs.
    """

    def __init__(
        self, inner: WorkflowActivityInvoker, sandbox: sandbox_access.McpSandboxAccess, session_id: str
    ) -> None:
        self._inner = inner
        self._sandbox = sandbox
        self._session_id = session_id

    async def invoke(
        self,
        activity: Callable[..., Awaitable[object]],
        *activity_args: object,
        **activity_kwargs: object,
    ) -> object:
        if activity is stop_mcp_processes:
            # Stopping never provisions a sandbox: with none, no server runs.
            existing = await self._sandbox.connect_existing()
            if existing is None:
                return None
            return await self._inner.invoke(
                activity,
                *activity_args,
                session_id=self._session_id,
                sandbox_connection=existing,
                **activity_kwargs,
            )
        stdio_activity = _STDIO_MCP_ACTIVITIES.get(activity)
        if stdio_activity is None or not _is_stdio_mcp_activity(activity_args):
            return await self._inner.invoke(activity, *activity_args, **activity_kwargs)
        connection = await self._sandbox.connect()
        try:
            return await self._inner.invoke(
                stdio_activity,
                *activity_args,
                session_id=self._session_id,
                sandbox_connection=connection,
                **activity_kwargs,
            )
        except ActivityError as error:
            if is_sandbox_lost_error(error):
                # The next call provisions a replacement, where the server starts again.
                self._sandbox.mark_lost(connection)
            raise


_STDIO_MCP_ACTIVITIES: dict[Callable[..., Awaitable[object]], Callable[..., Awaitable[object]]] = {
    list_mcp_tools: list_stdio_mcp_tools,
    invoke_dynamic_capability: invoke_stdio_dynamic_capability,
}


def _is_stdio_mcp_activity(activity_args: Sequence[object]) -> bool:
    request = activity_args[0] if activity_args else None
    if isinstance(request, WorkflowMcpListToolsActivityRequest):
        return isinstance(request.source, McpStdioSourceConfiguration)
    if isinstance(request, DynamicCapabilityRequest):
        return isinstance(request.route.source, McpStdioSourceConfiguration)
    return False


@sealable_activity(name=_CONNECTORS_LIST_ACTIVITY_NAME)
async def list_connectors(
    connector_input: ConnectorActivityInput,
    configuration: MistralConnectorConfiguration,
    without_tool_catalogs: object | None = None,
) -> MistralConnectorHostListing:
    """List the connectors, leaving out the tool catalogs of ``without_tool_catalogs`` (a list of MCP source ids)."""

    async with _open_connector_resource(connector_input) as opened:
        if opened is None:
            return []
        host, _ = opened
        try:
            listing = await host.list_connectors(configuration)
            # Temporal records this result in the Workflow history: leave out the tools the Session already mounted.
            listing = omit_tool_catalogs(listing, frozenset(cast(list[str], without_tool_catalogs or [])))
            return _with_carried_catalogs_capped(listing)
        except MistralConnectorNotFoundError as error:
            # A wrong name stays wrong, so Temporal must not retry the activity. The Agents SDK's
            # connector resource reports a wrong name as an unsupported connector instead; this
            # is for a resource that still raises it.
            raise ApplicationError(
                str(error),
                error.connector_name,
                list(error.close_matches),
                type=_CONNECTOR_NOT_FOUND_ERROR_TYPE,
                non_retryable=True,
            ) from error


def _with_carried_catalogs_capped(listing: MistralConnectorHostListing) -> MistralConnectorHostListing:
    """Return ``listing`` with its largest tool catalogs set to None until the rest fit in
    ``_CARRIED_TOOL_CATALOGS_MAX_BYTES``.

    Keeping the smallest lets the most connectors skip their own listing; the Harness lists the tools of each
    stripped connector.
    """

    catalog = MistralConnectorCatalog.from_listing(listing)
    sizes = {
        index: json_size(connector.tool_catalog)
        for index, connector in enumerate(catalog.connectors)
        if connector.tool_catalog is not None
    }
    if sum(sizes.values()) <= _CARRIED_TOOL_CATALOGS_MAX_BYTES:
        return listing
    kept: set[int] = set()
    carried_bytes = 0
    for index in sorted(sizes, key=sizes.__getitem__):
        if carried_bytes + sizes[index] > _CARRIED_TOOL_CATALOGS_MAX_BYTES:
            break
        kept.add(index)
        carried_bytes += sizes[index]
    connectors = [
        connector if index in kept else connector.model_copy(update={"tool_catalog": None})
        for index, connector in enumerate(catalog.connectors)
    ]
    return catalog.model_copy(update={"connectors": connectors})


@sealable_activity(name=_CONNECTORS_APPLY_ACTIVITY_NAME)
async def apply_connected_connectors(
    connector_input: ConnectorActivityInput,
    connector_ids: list[str],
) -> dict[str, dict[str, str]] | None:
    # An explicit empty outcome map distinguishes new confirmation from legacy None.
    async with _open_connector_resource(connector_input) as opened:
        if opened is None:
            return {}
        host, _ = opened
        try:
            applied = await host.apply_connected_connectors(connector_ids)
        except MistralConnectorVerificationUnavailableError as error:
            raise ApplicationError(
                str(error),
                list(error.connector_ids),
                list(error.unavailable_connector_ids),
                error.access_outcomes_json(),
                type=_CONNECTOR_VERIFICATION_UNAVAILABLE_ERROR_TYPE,
                non_retryable=False,
            ) from None
        except MistralConnectorNotConnectedError as error:
            # The user has to connect again; a retry would only repeat the same answer. The
            # outcomes, when the host gave them, ride as a second detail.
            outcomes = error.access_outcomes_json()
            raise ApplicationError(
                str(error),
                list(error.connector_ids),
                *(() if outcomes is None else (outcomes,)),
                type=_CONNECTOR_NOT_CONNECTED_ERROR_TYPE,
                non_retryable=True,
            ) from error
        return {} if applied is None else {key: dict(value) for key, value in applied.items()}


class WorkflowConnectorCapabilityHost(MistralConnectorHost):
    """Run connector discovery and authentication effects through activities."""

    def __init__(
        self,
        definition: WorkflowHarnessDefinition,
        credential_connector_names: Sequence[str] = (),
        on_listed: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self._credential_connector_names = tuple(credential_connector_names)
        self._on_listed = on_listed
        self._invoker = ConnectorActivityInvoker(
            definition, credential_connector_names=self._credential_connector_names
        )

    def offers_credentials_only_connectors(self) -> bool:
        return bool(self._credential_connector_names)

    async def list_connectors(
        self,
        configuration: MistralConnectorConfiguration,
        *,
        without_tool_catalogs: AbstractSet[str] = frozenset(),
    ) -> MistralConnectorHostListing:
        try:
            result = await self._invoker.invoke(list_connectors, configuration, sorted(without_tool_catalogs))
        except ActivityError as error:
            not_found = _connector_not_found(error)
            if not_found is None:
                raise
            raise not_found from error
        if self._on_listed is not None:
            await self._on_listed()
        return cast(MistralConnectorHostListing, result)

    async def apply_connected_connectors(self, connector_ids: list[str]) -> dict[str, dict[str, str]] | None:
        try:
            applied = await self._invoker.invoke(apply_connected_connectors, connector_ids)
        except ActivityError as error:
            unavailable = _connector_verification_unavailable(error)
            if unavailable is not None:
                raise unavailable from None
            not_connected = _connector_not_connected(error)
            if not_connected is None:
                raise
            raise not_connected from error
        # The Runtime checks what it says; a wrong shape fails the sign-in loudly there.
        if applied is None:
            unverified = {
                name: {"credentials": "unverified"}
                for name in connector_ids
                if name in self._credential_connector_names
            }
            if unverified:
                raise MistralConnectorVerificationUnavailableError(
                    list(unverified), list(unverified), access_outcomes=unverified
                )
        return cast(dict[str, dict[str, str]] | None, applied)


def _connector_not_found(error: ActivityError) -> MistralConnectorNotFoundError | None:
    """Rebuild the not-found error the activity raised, so the Session fails with its message."""

    cause = error.cause
    if not isinstance(cause, ApplicationError) or cause.type != _CONNECTOR_NOT_FOUND_ERROR_TYPE:
        return None
    match cause.details:
        case (str() as connector_name, list() as close_matches):
            return MistralConnectorNotFoundError(connector_name, close_matches=[str(name) for name in close_matches])
        case _:
            return None


def _connector_not_connected(error: ActivityError) -> MistralConnectorNotConnectedError | None:
    """Rebuild the not-connected error the activity raised, so the Harness reports a failed sign-in.

    Its details are the ids, then, from a worker that sends them, their access outcomes: a
    history recorded before outcomes existed still replays. Details the error does not accept
    leave the original activity error to fail loudly.
    """

    cause = error.cause
    if not isinstance(cause, ApplicationError) or cause.type != _CONNECTOR_NOT_CONNECTED_ERROR_TYPE:
        return None
    match cause.details:
        case (list() as connector_ids,):
            return MistralConnectorNotConnectedError([str(connector_id) for connector_id in connector_ids])
        case (list() as connector_ids, dict() as access_outcomes):
            try:
                return MistralConnectorNotConnectedError(connector_ids, access_outcomes=access_outcomes)
            except (TypeError, ValueError, AttributeError):
                return None
        case _:
            return None


def _connector_verification_unavailable(error: ActivityError) -> MistralConnectorVerificationUnavailableError | None:
    """Rebuild the verification failure the activity raised, with its per-access outcomes.

    Details the carrier does not accept leave the original activity error to fail loudly.
    """

    cause = error.cause
    if not isinstance(cause, ApplicationError) or cause.type != _CONNECTOR_VERIFICATION_UNAVAILABLE_ERROR_TYPE:
        return None
    match cause.details:
        case (list() as connector_ids, list() as unavailable_ids, dict() as access_outcomes):
            try:
                return MistralConnectorVerificationUnavailableError(
                    connector_ids,
                    unavailable_ids,
                    access_outcomes=access_outcomes,
                )
            except (TypeError, ValueError, AttributeError):
                return None
        case _:
            return None


def build_workflow_connector_host(
    definition: WorkflowHarnessDefinition,
    credential_connector_names: Sequence[str] = (),
    on_listed: Callable[[], Awaitable[None]] | None = None,
) -> WorkflowConnectorCapabilityHost | None:
    """Build the connector host when the Harness has any connector to resolve.

    A discovered set counts as much as an authored one: a Harness whose only connector
    declaration is ``all_connectors()`` still resolves its connectors through this host.
    """

    if not capabilities.workflow_capability_resolver.requires_connector_host(definition, credential_connector_names):
        return None
    return WorkflowConnectorCapabilityHost(definition, credential_connector_names, on_listed)


__all__ = [
    "AgentsSdkCapabilityActivityInvoker",
    "CapabilityActivityResult",
    "WorkflowConnectorCapabilityHost",
    "build_workflow_connector_host",
    "build_workflow_registrations",
    "build_workflow_mcp_host",
    "ConnectorActivityInvoker",
    "SessionStateReader",
]
