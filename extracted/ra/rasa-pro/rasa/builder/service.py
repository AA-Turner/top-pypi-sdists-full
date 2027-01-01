# mypy: disable-error-code=misc
import asyncio
import re
import subprocess
from contextlib import AsyncExitStack, aclosing, asynccontextmanager, nullcontext
from http import HTTPStatus
from typing import (
    TYPE_CHECKING,
    Any,
    AsyncGenerator,
    AsyncIterator,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    Union,
)
from urllib.parse import unquote

import structlog
from pydantic import ValidationError
from sanic import Blueprint, HTTPResponse, Sanic, response
from sanic.exceptions import BadRequest
from sanic.request import Request
from sanic.signals import Event
from sanic_openapi import openapi
from sanic_openapi.openapi3.types import Schema

import rasa
from rasa.api.tracker._storage_context import without_identity_guard
from rasa.builder import config as builder_config
from rasa.builder.agent_behavior import read_agent_behavior
from rasa.builder.agent_skills import list_agent_skills
from rasa.builder.commit_authors import (
    StudioUser,
    commit_info_for,
    studio_user_from_header,
)
from rasa.builder.config import (
    COPILOT_ASSISTANT_TRACKER_MAX_TURNS,
    COPILOT_TRACKER_CONTEXT_TIMEOUT_S,
    COPILOT_V2_SEND_TIMEOUT,
    HELLO_RASA_PROJECT_ID,
    LAKERA_ASSISTANT_HISTORY_GUARDRAIL_PROJECT_ID,
)
from rasa.builder.constants import (
    BUILDER_AUTH_POLICY_SLOT,
    HEADER_AGENT_ID,
    HEADER_ASSISTANT_ID,
    HEADER_BRANCH,
    HEADER_USER_ID,
    HEADER_USER_IDENTITY,
)
from rasa.builder.copilot.copilot_templated_message_provider import (
    copilot_internal_message_templates,
)
from rasa.builder.copilot.exceptions import (
    CopilotSendTimeoutException,
)
from rasa.builder.copilot.modes.plan.models import (
    NEW_AGENT_PLAN_KIND,
    OPEN_PLAN_STATUSES,
    PlanStatus,
)

if TYPE_CHECKING:
    from rasa.builder.copilot.deployment import ModelServiceAccess
    from rasa.builder.copilot.modes.plan.models import AgentPlanRecord
    from rasa.builder.copilot.modes.plan.store import SQLitePlanStore
    from rasa.builder.copilot.pydantic_ai.actions import ActionHandlers
    from rasa.builder.copilot.pydantic_ai.agent import PydanticAICopilot
    from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
    from rasa.builder.copilot.pydantic_ai.run_registry import CopilotRunRegistry
    from rasa.builder.copilot.pydantic_ai.thread_store import (
        SQLiteThreadStore,
        ThreadInfo,
    )
from rasa.builder.agent_parts import with_agent_parts
from rasa.builder.agent_sync import (
    AgentSyncRegistry,
    mark_studio_authenticated,
    request_sync_after_write,
)
from rasa.builder.behavior_editing import (
    BehaviorValidationError,
    update_behavior,
)
from rasa.builder.branches import (
    branch_changes,
    branches_besides_main,
    create_branch,
    discard_branch,
    list_branches,
    list_versions,
    publish_branch,
    restore_version_unlocked,
    update_branch_from_main,
)
from rasa.builder.copilot_workspace import BranchingWorkspace
from rasa.builder.download import create_bot_project_zip
from rasa.builder.eval_batches import get_eval_batch, list_eval_batches
from rasa.builder.eval_scenarios import list_eval_scenarios
from rasa.builder.exceptions import (
    VERSION_NOT_FOUND,
    AgentHasBranchesError,
    BranchAlreadyExistsError,
    BranchNotFoundError,
    BranchOperationError,
    BranchPublishError,
    BranchUpdateError,
    EvalBatchNotFoundError,
    InvalidAgentIdError,
    InvalidBranchNameError,
    InvalidUserIdError,
    VersionRestoreError,
)
from rasa.builder.git_access import GitAccessUnavailable, read_git_access
from rasa.builder.git_pull import (
    GitPullError,
    discard_to_remote_head,
    merge_remote_head,
    pull_imports,
)
from rasa.builder.git_push_record import (
    read_last_push,
    record_push,
    record_push_failure,
)
from rasa.builder.git_remote import (
    GitBranchBusyError,
    GitBranchDivergedError,
    GitBranchNameConflictError,
    GitCommandError,
    GitPartialPushError,
    GitPushError,
    count_unpushed_commits,
    fetch_for_pull,
    push_branch,
    push_failure_answer,
)
from rasa.builder.git_service import (
    CommitNotFoundError,
    GitOperationInProgressError,
)
from rasa.builder.job_manager import job_manager
from rasa.builder.job_runner import (
    JobKind,
    JobRunner,
    JobRunningError,
    open_job_runner,
)
from rasa.builder.jobs import (
    run_backup_to_bot_job,
    run_github_to_bot_job,
    run_prompt_to_bot_job,
    run_replace_all_files_job,
    run_rollback_job,
    run_template_to_bot_job,
)
from rasa.builder.llm_call import (
    LLMCallFailure,
    LLMCallStatus,
    LLMCallSuccess,
    llm_call_status,
    llm_call_timeout_seconds,
    run_llm_call,
)
from rasa.builder.llm_service import llm_service
from rasa.builder.logging_utils import (
    capture_exception_with_context,
)
from rasa.builder.models import (
    ActiveJob,
    AgentStateResponse,
    AgentStatus,
    ApiErrorResponse,
    AssistantInfo,
    BehaviorResponse,
    BehaviorUpdateRequest,
    BehaviorUpdateResponse,
    BehaviorValidationErrorResponse,
    BotData,
    BranchChanges,
    BranchListResponse,
    CommitDiffWithContentsResponse,
    CreateBranchRequest,
    EvalBatchListResponse,
    EvalBatchResponse,
    EvalScenariosResponse,
    GitAccess,
    GitHubToBotRequest,
    GitPullRequest,
    GitPullResponse,
    GitPullStatus,
    GitPushResponse,
    GitStatusResponse,
    JobCreateResponse,
    JobStatus,
    JobStatusEvent,
    LLMCallRequest,
    OpenPlan,
    PromptRequest,
    PublishBranchRequest,
    PublishResult,
    RestoreFromBackupRequest,
    RestoreResult,
    ServerSentEvent,
    SkillCreateRequest,
    SkillsResponse,
    SkillUpdateRequest,
    SkillUpdateResponse,
    TemplateRequest,
    ToolFileCreateRequest,
    ToolFileCreateResponse,
    ToolFileResponse,
    ToolFileUpdateRequest,
    ToolFileUpdateResponse,
    ToolFileValidationErrorResponse,
    ToolLoadError,
    ToolsResponse,
    UpdateBranchResult,
    VersionListResponse,
    VoiceListResponse,
)
from rasa.builder.project_generator.project_generator import ProjectGenerator
from rasa.builder.project_generator.project_utils import get_bot_files_from_archive
from rasa.builder.shared.tracker_context import TrackerContext
from rasa.builder.skill_editing import (
    SkillAlreadyExistsError,
    SkillNotFoundError,
    SkillValidationError,
    create_skill,
    update_skill,
)
from rasa.builder.tool_file_editing import (
    StaleToolFileError,
    ToolFileNotFoundError,
    ToolFileValidationError,
    create_tool_file,
    read_tool_file,
    save_tool_file,
)
from rasa.builder.tool_usage import tool_infos
from rasa.builder.validation_service import inspect_tools
from rasa.builder.voices import list_voices
from rasa.builder.workspace import (
    DEFAULT_BRANCH,
    Workspace,
    branch_checkout_path,
    is_agent_empty,
    main_workspace_key,
    resolve_main_workspace,
    resolve_workspace,
    validate_agent_id,
    validate_branch_name,
)
from rasa.core.agent import Agent
from rasa.core.channels.inspector import InspectorInputChannel
from rasa.core.exceptions import AgentNotReady
from rasa.model_manager.route_auth import reject_unauthenticated_request
from rasa.shared.core.flows.flows_list import FlowsList
from rasa.shared.core.flows.yaml_flows_io import get_flows_as_json
from rasa.shared.core.trackers import DialogueStateTracker, EventVerbosity
from rasa.shared.importers.utils import DOMAIN_KEYS
from rasa.shared.utils.mcp.utils import MAX_TOOL_NAME_LENGTH
from rasa.utils.json_utils import extract_values
from rasa.utils.openapi import model_to_schema

# Error message constants
AGENT_NOT_READY_ERROR = "Agent not ready"
INVALID_REQUEST_ERROR = "Invalid request"
LLM_CALL_FAILED_ERROR = "LLM call failed"
UNEXPECTED_ERROR_DETAIL = "Unexpected server error."

structlogger = structlog.get_logger()

_UNSAFE_USER_ID = re.compile(r"[\s\x00-\x1f\x7f]")

# Create the blueprint
bp = Blueprint("bot_builder", url_prefix="/api")

# Documents the header every route that operates on an agent workspace requires.
_AGENT_ID_HEADER = openapi.parameter(
    HEADER_AGENT_ID,
    description=(
        "Id of the agent whose workspace the request operates on. Required: a "
        "missing or invalid id is answered with a 400."
    ),
    _in="header",
    required=True,
    schema=str,
)


_OPEN_ROUTE_MARKER = "__open_without_studio_auth__"


def _open_without_studio_auth(handler: Callable) -> Callable:
    """Let a route through the Studio auth middleware."""
    setattr(handler, _OPEN_ROUTE_MARKER, True)
    return handler


@bp.on_request
async def require_studio_auth(request: Request) -> Optional[HTTPResponse]:
    """Require a Studio access token on every route not marked open."""
    if request.route is not None and getattr(
        request.route.handler, _OPEN_ROUTE_MARKER, False
    ):
        return None
    rejection = await reject_unauthenticated_request(
        request, error_response=_auth_error, policy_slot=BUILDER_AUTH_POLICY_SLOT
    )
    if rejection is None:
        mark_studio_authenticated(request)
    return rejection


def _auth_error(status: HTTPStatus, reason: str, message: str) -> HTTPResponse:
    """Return a rejected Studio auth check as the builder's error body."""
    return response.json(
        ApiErrorResponse(error=message, details={"reason": reason}).model_dump(),
        status=status,
    )


def _is_localhost_request(request: Request) -> bool:
    """Check if the request originates from localhost.

    Args:
        request: The incoming request

    Returns:
        True if the request is from localhost, False otherwise
    """
    # Check the actual client IP
    client_ip = request.ip
    localhost_ips = {"127.0.0.1", "::1", "localhost"}
    return client_ip in localhost_ips


# Exception handlers stay synchronous: sanic-cors can't add CORS headers to
# an async handler's response, and a browser can't read an error without them.
@bp.exception(InvalidAgentIdError)
def handle_invalid_agent_id(request: Request, exc: InvalidAgentIdError) -> HTTPResponse:
    """Reject a request that names no valid agent with a 400."""
    return response.json(
        ApiErrorResponse(
            error=INVALID_REQUEST_ERROR,
            details={"header": HEADER_AGENT_ID, "message": str(exc)},
        ).model_dump(),
        status=HTTPStatus.BAD_REQUEST,
    )


@bp.exception(InvalidUserIdError)
def handle_invalid_user_id(request: Request, exc: InvalidUserIdError) -> HTTPResponse:
    """Reject a request whose user id could forge a git trailer with a 400."""
    return response.json(
        ApiErrorResponse(
            error=INVALID_REQUEST_ERROR,
            details={"header": HEADER_USER_ID, "message": str(exc)},
        ).model_dump(),
        status=HTTPStatus.BAD_REQUEST,
    )


@bp.exception(InvalidBranchNameError)
def handle_invalid_branch_name(
    request: Request, exc: InvalidBranchNameError
) -> HTTPResponse:
    """Reject a request that names an invalid branch with a 400."""
    return response.json(
        ApiErrorResponse(
            error=INVALID_REQUEST_ERROR,
            details={"header": HEADER_BRANCH, "message": str(exc)},
        ).model_dump(),
        status=HTTPStatus.BAD_REQUEST,
    )


@bp.exception(BranchNotFoundError)
def handle_branch_not_found(request: Request, exc: BranchNotFoundError) -> HTTPResponse:
    """Reject a request that names a branch the agent does not have."""
    return response.json(
        ApiErrorResponse(
            error="Branch not found", details={"message": str(exc)}
        ).model_dump(),
        status=HTTPStatus.NOT_FOUND,
    )


@bp.exception(AgentHasBranchesError)
def handle_agent_has_branches(
    request: Request, exc: AgentHasBranchesError
) -> HTTPResponse:
    """Refuse to start an agent over while it has branches besides `main`."""
    return response.json(
        ApiErrorResponse(
            error=str(exc),
            details={"code": "agent_has_branches", "branches": exc.branches},
        ).model_dump(),
        status=HTTPStatus.CONFLICT,
    )


_COMMIT_SHA_PATTERN = re.compile(r"[0-9a-f]{7,40}")


def get_project_generator(request: Request) -> ProjectGenerator:
    """Return the generator of the agent named by the `X-Agent-Id` header.

    Route handlers call this outside their catch-all `except Exception` blocks,
    so that `InvalidAgentIdError` reaches `handle_invalid_agent_id` as a 400
    instead of being reported as a 500.

    Raises:
        InvalidAgentIdError: If the header is missing or not a valid id.
    """
    return resolve_workspace(request).project_generator


async def get_project_generator_to_start_over(request: Request) -> ProjectGenerator:
    """Return the generator of the agent's `main`, for a route that starts it over.

    Starting over replaces the agent's files and repository, so it ignores the
    `X-Branch` header and is refused while the agent has other branches.

    Raises:
        InvalidAgentIdError: If the header is missing or not a valid id.
        AgentHasBranchesError: If the agent has branches besides `main`.
    """
    return (await ensure_agent_has_only_main(request)).project_generator


async def ensure_agent_has_only_main(request: Request) -> Workspace:
    """Return the agent's `main` workspace, refusing an agent with other branches.

    Raises:
        InvalidAgentIdError: If the header is missing or not a valid id.
        AgentHasBranchesError: If the agent has branches besides `main`.
    """
    main = resolve_main_workspace(request)
    if branches := await branches_besides_main(main):
        raise AgentHasBranchesError(branches)
    return main


def get_agent_id(request: Request) -> str:
    """Return the id of the agent named by the `X-Agent-Id` header.

    Raises:
        InvalidAgentIdError: If the header is missing or not a valid id.
    """
    return resolve_main_workspace(request).agent_id


def get_assistant_id(request: Request) -> Optional[str]:
    """Return the assistant id of the `X-Assistant-Id` header.

    Returns:
        The URL-decoded id, or `None` when the header is missing or blank,
        as from an older Studio.
    """
    assistant_id = unquote(request.headers.get(HEADER_ASSISTANT_ID) or "")
    return assistant_id if assistant_id.strip() else None


def get_input_channel(request: Request) -> InspectorInputChannel:
    """Get the input channel from app context."""
    return request.app.ctx.input_channel


async def extract_bot_data_from_agent(agent: Agent) -> BotData:
    """Extract BotData from an Agent.

    Args:
        agent: The agent to extract data from

    Returns:
        BotData containing flows, domain, config, endpoints, and nlu data
    """
    domain = agent.domain.as_dict() if agent.domain else {}
    flows = (
        await agent.processor.get_flows()
        if agent.processor
        else FlowsList(underlying_flows=[])
    )
    return BotData(
        flows=get_flows_as_json(flows),
        domain=extract_values(domain, DOMAIN_KEYS),
    )


async def get_agent_status(request: Request) -> AgentStatus:
    """Get the status of the agent."""
    if request.app.ctx.agent is None:
        return AgentStatus.not_loaded
    agent: Agent = request.app.ctx.agent
    if agent.is_ready():
        return AgentStatus.ready
    return AgentStatus.not_ready


# Health check endpoint
@bp.route("/", methods=["GET"])
@_open_without_studio_auth
@openapi.summary("Health check endpoint")
@openapi.description(
    "Returns the health status of the Bot Builder service including version "
    "information and authentication requirements"
)
@openapi.tag("health")
@openapi.response(
    200,
    {
        "application/json": {
            "status": str,
            "service": str,
            "rasa_version": str,
            "agent_status": str,
        }
    },
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def health(request: Request) -> HTTPResponse:
    """Health check endpoint."""
    return response.json(
        {
            "status": "ok",
            "service": "bot-builder",
            "rasa_version": rasa.__version__,
            "agent_status": await get_agent_status(request),
        }
    )


@bp.route("/internal/reload-agent", methods=["POST"])
@_open_without_studio_auth
async def reload_agent_internal(request: Request) -> HTTPResponse:
    """Internal endpoint the MCP server calls to reload the agent after training.

    This endpoint is protected and can only be called from localhost. The
    builder never loads an agent in its own process (Studio trains and serves
    it), so there is nothing to reload and it always answers "no agent found".
    """
    # Security: Only allow requests from localhost
    if not _is_localhost_request(request):
        structlogger.warning(
            "builder.service.reload_agent_internal.forbidden",
            event_info="Reload agent request from non-localhost rejected",
            client_ip=request.ip,
        )
        return response.json(
            ApiErrorResponse(
                error="Forbidden",
                details={"message": "This endpoint is only accessible from localhost"},
            ).model_dump(),
            status=HTTPStatus.FORBIDDEN,
        )

    structlogger.warning(
        "builder.service.reload_agent_internal.no_agent",
        event_info="No agent found to reload",
    )
    return response.json(
        {"success": False, "message": "No agent found"},
        status=HTTPStatus.NOT_FOUND,
    )


@bp.route("/internal/tracker/<session_id>", methods=["GET"])
@_open_without_studio_auth
async def get_tracker_internal(request: Request, session_id: str) -> HTTPResponse:
    """Internal endpoint to get tracker context for a session.

    This endpoint is protected and can only be called from localhost.
    It's used by the MCP server to fetch conversation context after
    sending test messages to the assistant.
    """
    # Security: Only allow requests from localhost
    if not _is_localhost_request(request):
        structlogger.warning(
            "builder.service.get_tracker_internal.forbidden",
            event_info="Get tracker request from non-localhost rejected",
            client_ip=request.ip,
        )
        return response.json(
            ApiErrorResponse(
                error="Forbidden",
                details={"message": "This endpoint is only accessible from localhost"},
            ).model_dump(),
            status=HTTPStatus.FORBIDDEN,
        )

    try:
        from rasa.builder.shared.tracker_context import TrackerContext

        agent: Optional[Agent] = request.app.ctx.agent
        if not agent or not agent.is_ready():
            return response.json(
                ApiErrorResponse(
                    error=AGENT_NOT_READY_ERROR,
                    details={"message": "No agent loaded or agent not ready"},
                ).model_dump(),
                status=HTTPStatus.CONFLICT,
            )

        # Showing a conversation is not continuing it, so one whose events
        # lost their identity is still served.
        with without_identity_guard():
            tracker = await agent.tracker_store.retrieve(session_id)
        if tracker is None:
            return response.json(
                ApiErrorResponse(
                    error="Tracker not found",
                    details={"session_id": session_id},
                ).model_dump(),
                status=HTTPStatus.NOT_FOUND,
            )

        tracker_context = TrackerContext.from_tracker(tracker, max_turns=50)
        if tracker_context is None:
            return response.json(
                {"conversation_turns": [], "current_state": {}},
            )

        return response.json(tracker_context.model_dump())

    except Exception as exc:
        capture_exception_with_context(
            exc,
            "builder.service.get_tracker_internal.error",
            tags={"endpoint": "/api/internal/tracker/<session_id>"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to get tracker",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/conversations/<conversation_id:path>/tracker", methods=["GET"])
@openapi.summary("Get conversation tracker")
@openapi.description(
    "Returns the current state of a conversation tracker including its events."
)
@openapi.tag("conversations")
@openapi.response(
    200,
    {"application/json": {"type": "object"}},
    description="Tracker state retrieved successfully",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=AGENT_NOT_READY_ERROR,
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def retrieve_tracker(request: Request, conversation_id: str) -> HTTPResponse:
    """Get a dump of a conversation's tracker including its events."""
    verbosity_str = request.args.get(
        "include_events", EventVerbosity.AFTER_RESTART.name
    ).upper()
    try:
        verbosity = EventVerbosity[verbosity_str]
    except KeyError:
        enum_values = ", ".join([e.name for e in EventVerbosity])
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR,
                details={
                    "message": (
                        "Invalid value for 'include_events'. "
                        f"Should be one of {enum_values}"
                    ),
                    "parameter": "include_events",
                },
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )

    try:
        agent: Optional[Agent] = request.app.ctx.agent
        if not agent or not agent.is_ready():
            return response.json(
                ApiErrorResponse(
                    error=AGENT_NOT_READY_ERROR,
                    details={"message": "No agent loaded or agent not ready"},
                ).model_dump(),
                status=HTTPStatus.CONFLICT,
            )

        if not agent.processor:
            return response.json(
                ApiErrorResponse(
                    error=AGENT_NOT_READY_ERROR,
                    details={"message": "Agent processor not available"},
                ).model_dump(),
                status=HTTPStatus.CONFLICT,
            )

        with without_identity_guard():
            tracker = await agent.processor.get_tracker(conversation_id)

        state = tracker.current_state(verbosity)
        return response.json(state)

    except Exception as exc:
        capture_exception_with_context(
            exc,
            "builder.service.retrieve_tracker.error",
            tags={"endpoint": "/api/conversations/<conversation_id>/tracker"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve tracker",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


def _parse_after(raw_after: str) -> Optional[int]:
    """Return ``raw_after`` as a non-negative int, or ``None`` if it is not one."""
    if raw_after.isascii() and raw_after.isdigit():
        return int(raw_after)
    return None


async def _send_events(stream: Any, events: AsyncGenerator[str, None]) -> None:
    """Send each formatted event to ``stream``, closing ``events`` on any exit.

    A client disconnect cancels the send, not the generator, so without
    ``aclosing`` the job runner keeps the reader until garbage collection.
    """
    async with aclosing(events):
        async for formatted_event in events:
            await stream.send(formatted_event)


async def _job_event_stream(
    request: Request, job_id: str, after_seq: int, caller_agent_id: str
) -> Optional[AsyncGenerator[str, None]]:
    """Return the job's formatted SSE events, or ``None`` for an unknown job.

    In-memory jobs come first, so today's jobs keep their stream; persisted
    jobs replay from ``after_seq`` and then follow. A job of another agent counts
    as unknown, and so does a job of a thread that the caller does not own.
    """
    in_memory_job = job_manager.get_job(job_id)
    if in_memory_job is not None:
        if not _job_belongs_to_agent(job_id, in_memory_job.agent_id, caller_agent_id):
            return None
        return (event.format() async for event in in_memory_job.event_stream())
    runner = job_runner_for_app(request.app)
    job = await runner.get_job(job_id)
    if job is None or not _job_belongs_to_agent(job_id, job.agent_id, caller_agent_id):
        return None
    if job.thread_id is not None and not await _caller_owns_thread(
        request, job.thread_id
    ):
        structlogger.info(
            "bot_builder_service.job_events.thread_owner_denied",
            job_id=job_id,
            thread_id=job.thread_id,
        )
        return None
    return _formatted_runner_events(runner, job_id, after_seq)


def _job_belongs_to_agent(
    job_id: str, job_agent_id: Optional[str], caller_agent_id: str
) -> bool:
    """Return whether the job is the caller's agent's; a job with no agent is."""
    if job_agent_id is None or job_agent_id == caller_agent_id:
        return True
    structlogger.info(
        "bot_builder_service.job_events.agent_denied",
        job_id=job_id,
        agent_id=caller_agent_id,
    )
    return False


async def _formatted_runner_events(
    runner: JobRunner, job_id: str, after_seq: int
) -> AsyncGenerator[str, None]:
    async with runner.subscribe(job_id, after_seq) as events:
        async for event in events:
            yield ServerSentEvent.build(event.name, event.wire_data()).format()


@bp.route("/job-events/<job_id>", methods=["GET"])
@openapi.summary("Stream job progress events")
@openapi.description(
    "Stream server-sent events (SSE) tracking real-time job progress.\n\n"
    "**Connect with:** `Accept: text/event-stream`.\n\n"
    "**SSE Event Example:**\n"
    "```text\n"
    "event: received\n"
    'data: {"status": "received"}\n'
    "```\n\n"
)
@openapi.tag("job-events")
@openapi.parameter(
    "job_id", str, location="path", description="The id of the job to stream events for"
)
@openapi.parameter(
    "after",
    int,
    location="query",
    description=(
        "Replay only events with a `seq` above this value, then follow. "
        "Defaults to 0. Ignored for jobs that are not persisted."
    ),
)
@openapi.response(
    200,
    {"text/event-stream": str},
    description="Server-sent events stream. See documentation for event types.",
    example=(
        "event: received\n"
        'data: {"status": "received"}\n'
        "\n"
        "event: generating\n"
        'data: {"status": "generating"}\n'
    ),
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "`after` is not a non-negative integer (`details.code` is "
        "`invalid_after`), or `X-Agent-Id` is missing or invalid "
        "(`details.header`)."
    ),
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "Unknown job_id, a job of another agent than `X-Agent-Id`, or a job "
        "that reports into a thread `X-User-Id` does not own."
    ),
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "The caller. Required for a job that reports into a thread: only the "
        "thread's owner can follow it."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def job_events(request: Request, job_id: str) -> HTTPResponse:
    caller_agent_id = get_agent_id(request)
    try:
        after_seq = _parse_after(request.args.get("after", "0"))
        if after_seq is None:
            return response.json(
                ApiErrorResponse(
                    error="`after` must be a non-negative integer.",
                    details={"code": "invalid_after"},
                ).model_dump(),
                status=400,
            )

        events = await _job_event_stream(request, job_id, after_seq, caller_agent_id)
        if events is None:
            return response.json(
                ApiErrorResponse(
                    error="Job not found", details={"job_id": job_id}
                ).model_dump(),
                status=404,
            )

        stream = await request.respond(content_type="text/event-stream")

        try:
            await _send_events(stream, events)
        except Exception as exc:
            # Handle exceptions within the SSE stream context
            capture_exception_with_context(
                exc,
                "bot_builder_service.job_events.streaming_error",
                extra={"job_id": job_id},
                tags={"endpoint": "/api/job-events/<job_id>"},
            )
            # Send error event in SSE format instead of JSON response
            error_event = JobStatusEvent.from_status(
                status=JobStatus.error.value,
                message=f"Failed to stream job events: {exc}",
            ).format()
            await stream.send(error_event)
        finally:
            await stream.eof()

        return stream
    except Exception as exc:
        # This exception handler only applies before stream.respond() is called
        capture_exception_with_context(
            exc,
            "bot_builder_service.job_events.unexpected_error",
            extra={"job_id": job_id},
            tags={"endpoint": "/api/job-events/<job_id>"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to stream job events", details={"error": str(exc)}
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/prompt-to-bot", methods=["POST"])
@openapi.summary("Generate bot from natural language prompt")
@openapi.description(
    "Creates a complete conversational AI bot from a natural language prompt. "
    "Returns immediately with a job ID. Connect to `/job-events/<job_id>` to "
    "receive server-sent events (SSE) for real-time progress tracking "
    "throughout the bot creation process.\n\n"
    "**SSE Event Flow** (via `/job-events/<job_id>`):\n"
    "1. `received` - Request received by server\n"
    "2. `generating` - Generating bot project files\n"
    "3. `generation_success` - Bot generation completed successfully\n"
    "4. `done` - Bot creation completed\n\n"
    "**Error Events:**\n"
    "- `generation_error` - Failed to generate bot from prompt\n"
    "- `validation_error` - Generated bot configuration is invalid\n"
    "- `error` - Unexpected error occurred\n\n"
    "**Usage:**\n"
    "1. Send POST request with Content-Type: application/json\n"
    "2. The response will be a JSON object `{job_id: ...}`\n"
    "3. Connect to `/job-events/<job_id>` for a server-sent event stream of progress."
)
@openapi.tag("bot-generation")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(PromptRequest)},
    description="Prompt request with natural language description.",
    required=True,
    example={
        "prompt": (
            "Create a customer support bot that can help users with order inquiries, "
            "product questions, and returns processing. The bot should be friendly "
            "and able to escalate to human agents when needed."
        )
    },
)
@openapi.response(
    200,
    {"application/json": model_to_schema(JobCreateResponse)},
    description="Job created. Poll or subscribe to /job-events/<job_id> for progress.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Validation error in request payload",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_prompt_to_bot(request: Request) -> HTTPResponse:
    """Handle prompt-to-bot generation requests."""
    project_generator = await get_project_generator_to_start_over(request)
    try:
        payload = PromptRequest(**request.json)
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"error": str(exc)}
            ).model_dump(),
            status=400,
        )

    try:
        # Allocate job and schedule background task
        job = job_manager.create_job(agent_id=get_agent_id(request))
        request.app.add_task(
            run_prompt_to_bot_job(
                request.app,
                project_generator,
                job,
                payload.prompt,
                request.headers.get(HEADER_USER_ID),
                get_assistant_id(request),
            )
        )
        return response.json(JobCreateResponse(job_id=job.id).model_dump(), status=200)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.prompt_to_bot.unexpected_error",
            tags={"endpoint": "/api/prompt-to-bot"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create prompt-to-bot job",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/template-to-bot", methods=["POST"])
@openapi.summary("Generate bot from predefined template")
@openapi.description(
    "Creates a complete conversational AI bot from a predefined template. "
    "Returns immediately with a job ID. Connect to `/job-events/<job_id>` to "
    "receive server-sent events (SSE) for real-time progress tracking "
    "throughout the bot creation process.\n\n"
    "**SSE Event Flow** (via `/job-events/<job_id>`):\n"
    "1. `received` - Request received by server\n"
    "2. `generating` - Initializing bot from template\n"
    "3. `generation_success` - Template initialization completed successfully\n"
    "4. `done` - Bot creation completed\n\n"
    "**Error Events:**\n"
    "- `generation_error` - Failed to initialize bot from template\n"
    "- `validation_error` - Template configuration is invalid\n"
    "- `error` - Unexpected error occurred\n\n"
    "**Usage:**\n"
    "1. Send POST request with Content-Type: application/json\n"
    "2. The response will be a JSON object `{job_id: ...}`\n"
    "3. Connect to `/job-events/<job_id>` for a server-sent event stream of progress."
)
@openapi.tag("bot-generation")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(TemplateRequest)},
    description="Template request with template name.",
    required=True,
    example={"template_name": "mantle"},
)
@openapi.response(
    200,
    {"application/json": model_to_schema(JobCreateResponse)},
    description="Job created. Poll or subscribe to /job-events/<job_id> for progress.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Validation error in request payload or invalid template name",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_template_to_bot(request: Request) -> HTTPResponse:
    """Create a new template-to-bot job and return job_id immediately."""
    project_generator = await get_project_generator_to_start_over(request)
    try:
        template_data = TemplateRequest(**request.json)
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"error": str(exc)}
            ).model_dump(),
            status=400,
        )

    try:
        # allocate job and schedule background task
        job = job_manager.create_job(agent_id=get_agent_id(request))
        request.app.add_task(
            run_template_to_bot_job(
                request.app,
                project_generator,
                job,
                template_data.template_name,
                get_assistant_id(request),
            )
        )
        return response.json(JobCreateResponse(job_id=job.id).model_dump(), status=200)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.template_to_bot.unexpected_error",
            tags={"endpoint": "/api/template-to-bot"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create template-to-bot job",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/github-to-bot", methods=["POST"])
@openapi.summary("Initialize bot from public GitHub repository")
@openapi.description(
    "Clones a public GitHub repository and initializes the bot from its contents. "
    "Returns immediately with a job ID. Connect to `/job-events/<job_id>` to "
    "receive server-sent events (SSE) for real-time progress tracking.\n\n"
    "**SSE Event Flow** (via `/job-events/<job_id>`):\n"
    "1. `received` - Request received by server\n"
    "2. `cloning` - Cloning the GitHub repository\n"
    "3. `clone_success` - Repository cloned successfully\n"
    "4. `validating` - Validating bot configuration\n"
    "5. `validation_success` - Validation passed\n"
    "6. `done` - Bot initialization completed\n\n"
    "**Error Events:**\n"
    "- `clone_error` - Failed to clone repository\n"
    "- `validation_error` - Repository cloned but configuration is invalid\n"
    "- `error` - Unexpected error occurred\n\n"
    "**Note:** This endpoint only supports public GitHub repositories. "
    "Private repositories are not supported."
)
@openapi.tag("bot-generation")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(GitHubToBotRequest)},
    description="GitHub repository details.",
    required=True,
    example={
        "repo_url": "https://github.com/myorg/my-bot.git",
        "branch": "main",
    },
)
@openapi.response(
    200,
    {"application/json": model_to_schema(JobCreateResponse)},
    description="Job created. Poll or subscribe to /job-events/<job_id> for progress.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Validation error in request payload",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_github_to_bot(request: Request) -> HTTPResponse:
    """Initialize bot from a public GitHub repository."""
    project_generator = await get_project_generator_to_start_over(request)
    try:
        payload = GitHubToBotRequest(**request.json)
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"error": str(exc)}
            ).model_dump(),
            status=400,
        )

    try:
        job = job_manager.create_job(agent_id=get_agent_id(request))
        request.app.add_task(
            run_github_to_bot_job(
                app=request.app,
                project_generator=project_generator,
                job=job,
                repo_url=payload.repo_url,
                branch=payload.branch,
            )
        )
        return response.json(JobCreateResponse(job_id=job.id).model_dump(), status=200)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.github_to_bot.unexpected_error",
            tags={"endpoint": "/api/github-to-bot"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create github-to-bot job",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/backup-to-bot", methods=["POST"])
@openapi.summary("Generate bot from backup archive")
@openapi.description(
    "Creates a complete conversational AI bot from a backup tar.gz archive. "
    "Returns immediately with a job ID. Connect to `/job-events/<job_id>` to "
    "receive server-sent events (SSE) for real-time progress tracking "
    "throughout the bot restoration process.\n\n"
    "**SSE Event Flow** (via `/job-events/<job_id>`):\n"
    "1. `received` - Request received by server\n"
    "2. `generating` - Extracting and restoring bot from backup\n"
    "3. `generation_success` - Backup restoration completed successfully\n"
    "4. `done` - Bot restoration completed\n\n"
    "**Error Events:**\n"
    "- `generation_error` - Failed to restore bot from backup\n"
    "- `validation_error` - Restored bot configuration is invalid\n"
    "- `error` - Unexpected error occurred\n\n"
    "**Usage:**\n"
    "1. Send POST request with Content-Type: application/json\n"
    "2. The response will be a JSON object `{job_id: ...}`\n"
    "3. Connect to `/job-events/<job_id>` for a server-sent event stream of progress."
)
@openapi.tag("bot-generation")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(RestoreFromBackupRequest)},
    description="Backup request with presigned URL to tar.gz archive.",
    required=True,
    example={"presigned_url": "https://s3.amazonaws.com/bucket/path?signature=..."},
)
@openapi.response(
    200,
    {"application/json": model_to_schema(JobCreateResponse)},
    description="Job created. Poll or subscribe to /job-events/<job_id> for progress.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Validation error in request payload or invalid presigned URL",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_backup_to_bot(request: Request) -> HTTPResponse:
    """Handle backup-to-bot restoration requests."""
    project_generator = await get_project_generator_to_start_over(request)
    try:
        payload = RestoreFromBackupRequest(**request.json)
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"error": str(exc)}
            ).model_dump(),
            status=400,
        )

    try:
        # Allocate job and schedule background task
        job = job_manager.create_job(agent_id=get_agent_id(request))
        request.app.add_task(
            run_backup_to_bot_job(
                request.app, project_generator, job, payload.presigned_url
            )
        )
        return response.json(JobCreateResponse(job_id=job.id).model_dump(), status=200)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.backup_to_bot.unexpected_error",
            tags={"endpoint": "/api/backup-to-bot"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create backup-to-bot job",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/files", methods=["GET"])
@openapi.summary("Get bot files")
@openapi.description(
    "Retrieves the current bot configuration files including domain.yml, "
    "config.yml, flows.yml, NLU data, and other project files as a "
    "dictionary mapping file names to their string contents. "
    "Binary files are included in the response with `content: null`."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": {str: Optional[str]}},
    description="Bot files retrieved successfully",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_bot_files(request: Request) -> HTTPResponse:
    """Get current bot files."""
    project_generator = get_project_generator(request)
    try:
        bot_files = project_generator.get_bot_files()
        return response.json(bot_files)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_bot_files.unexpected_error",
            tags={"endpoint": "/api/files", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve bot files", details={"error": str(exc)}
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/tools", methods=["GET"])
@openapi.summary("Get agent tools")
@openapi.description(
    "Imports the agent's `@tool` modules the way `rasa train` does and lists "
    "the tools they define, plus every tool file that fails to load. Tools come "
    "from `skills/<skill_id>/tools.py`, `skills/<skill_id>/tools/*.py`, and the "
    "shared agent-root `tools/*.py`. A file in `errors` (an import error, a "
    "syntax error, or a reserved framework tool name) fails `rasa train` even "
    "when no skill uses its tools. Broken files are reported with status 200; "
    "`path` values match the keys of `GET /api/files`."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(ToolsResponse)},
    description="Tools and tool loading errors retrieved successfully",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_tools(request: Request) -> HTTPResponse:
    """Get the agent's tools and the tool files that fail to load."""
    project_generator = get_project_generator(request)
    try:
        inventory = await asyncio.to_thread(
            inspect_tools, project_generator.project_folder
        )
        tools = await asyncio.to_thread(
            tool_infos, project_generator.project_folder, inventory, inventory.tools
        )
        tools_response = ToolsResponse(
            tools=tools,
            errors=[
                ToolLoadError(path=error.path, message=error.message)
                for error in inventory.errors
            ],
        )
        return response.json(tools_response.model_dump())
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_tools.unexpected_error",
            tags={"endpoint": "/api/tools", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve tools",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/tool-files", methods=["GET"])
@openapi.summary("Get a tool file")
@openapi.description(
    "Returns the text of the file `path` at the branch HEAD, the HEAD's "
    "commit SHA, the tools a change of the file affects (as `GET /api/tools` "
    "lists them) and, if the file fails to load, why. `path` must be the "
    "`defined_in` of a tool (the tool file it is imported from, if any), or "
    "a tool file "
    "(`skills/<skill_id>/tools.py`, `skills/<skill_id>/tools/*.py` or "
    "`tools/*.py`) the runtime loads, even one that registers no tool; "
    "otherwise it is a 404. Send `commit_sha` back as `base_commit_sha` when "
    "saving the file."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.parameter(
    "path",
    description="Tool file, relative to the project root.",
    _in="query",
    required=True,
    schema=str,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(ToolFileResponse)},
    description="The tool file",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="`path` is missing",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The branch has no tool file at `path`",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def get_tool_file(request: Request) -> HTTPResponse:
    """Get a tool file at the branch HEAD with the tools it defines."""
    workspace = resolve_workspace(request)
    path = request.args.get("path")
    if not path:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR,
                details={"message": "Missing required query parameter `path`."},
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )
    try:
        tool_file = await read_tool_file(workspace, path)
    except ToolFileNotFoundError as exc:
        return response.json(
            ApiErrorResponse(error=str(exc), details={"path": exc.path}).model_dump(),
            status=HTTPStatus.NOT_FOUND,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_tool_file.unexpected_error",
            tags={"endpoint": "/api/tool-files", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve tool file",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(tool_file.model_dump())


@bp.route("/tool-files", methods=["PUT"])
@openapi.summary("Save a tool file")
@openapi.description(
    "Replaces the file `path` with `content` and commits it. Address the file by "
    "`defined_in` of a `GET /api/tools` entry; the 404 cases are those of `GET "
    "/api/tool-files`. With `base_commit_sha`, a file that changed since that "
    "commit is merged line by line with that change, so the save cannot undo it: "
    "`merged` is true and `content` is the saved text, which the editor must "
    "show instead of its own. Edits that overlap with the change, on the same or "
    "adjacent lines, are a 409 with `details.reason` `conflict`; an unknown "
    "commit, or one without the file, is a 409 with `stale`. Nothing is saved on "
    "a 409. The merged text is validated like any other; a 422 for it has "
    "`merged` true and `commit_sha` set to the branch HEAD. "
    "In a tool file, a tool named like a tool in another file of its skill (or of "
    "the shared `tools/` folder), a shared tool starting with `set_`, or a tool "
    f"name longer than {MAX_TOOL_NAME_LENGTH} characters, is a 422. "
    "The project is validated with the file before anything is committed; errors "
    "make it a 422, including removing or renaming a tool a skill still refers to. "
    "Saving a module that several tool files import changes the tools of all of "
    "them. A skill that only mentions a removed tool in its instructions gets a "
    "`builder.tool_edit.stale_mention` warning. On `main` the file is committed to "
    "a new draft branch; on a branch named by `X-Branch` it is committed to that "
    "branch. A file identical to the branch is not committed: `changed` is false "
    "and `commit_sha` is the branch HEAD. The file is kept even when it no longer "
    "defines any tool."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(ToolFileUpdateRequest)},
    description="The file, its new text, and the commit the text is based on.",
    required=True,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(ToolFileUpdateResponse)},
    description="The file was committed, or changed nothing",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Malformed request body",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The branch has no tool file at `path`",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "The file changed since `base_commit_sha` and could not be merged "
        "(`details.reason` is `conflict` for overlapping edits, `stale` for an "
        "unknown base; `details.commit_sha` is the branch HEAD)"
    ),
)
@openapi.response(
    422,
    {"application/json": model_to_schema(ToolFileValidationErrorResponse)},
    description=(
        f"A tool name is taken, reserved or longer than {MAX_TOOL_NAME_LENGTH} "
        "characters, or the project is invalid"
    ),
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def put_tool_file(request: Request) -> HTTPResponse:
    """Validate a tool file's new text and commit it."""
    workspace = resolve_workspace(request)
    try:
        update = ToolFileUpdateRequest.model_validate(request.json)
    except ValidationError as exc:
        return _malformed_body_response(exc)

    author = _studio_user(request)
    try:
        result = await save_tool_file(
            request.app.ctx.workspace_manager,
            workspace,
            update,
            author,
        )
    except ToolFileNotFoundError as exc:
        return response.json(
            ApiErrorResponse(error=str(exc), details={"path": exc.path}).model_dump(),
            status=HTTPStatus.NOT_FOUND,
        )
    except StaleToolFileError as exc:
        return _stale_tool_file_response(exc)
    except ToolFileValidationError as exc:
        return _invalid_tool_file_response(exc)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.put_tool_file.unexpected_error",
            tags={"endpoint": "/api/tool-files", "method": "PUT"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to save tool file",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(result.model_dump())


@bp.route("/tool-files", methods=["POST"])
@openapi.summary("Add a tool file")
@openapi.description(
    "Adds a tool as a file of its own and commits it. `content` must define "
    "exactly one `@tool` function; the file is named after it and its path is "
    "returned: `tools/<function name>.py` for a shared tool, or "
    "`skills/<skill_id>/tools/<function name>.py` with `skill_id`. The function "
    "name must use only English letters, digits and underscores. A `skill_id` "
    "naming no skill the runtime loads, a file that exists at that path "
    "(ignoring case), a tool name used in another tool file of the same skill "
    "(or of the shared `tools/` folder), a shared tool starting with `set_`, or "
    f"a tool name longer than {MAX_TOOL_NAME_LENGTH} characters is a 422. A skill "
    "tool that hides a shared tool the skill imports gets a "
    "`builder.tool_edit.shadows_shared_tool` warning. With `base_commit_sha`, a "
    "path that changed since that commit is a 409 and nothing is saved. The "
    "project is validated with the file before anything is committed; errors "
    "make it a 422. On `main` the file is committed to a new draft branch; on a "
    "branch named by `X-Branch` it is committed to that branch."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(ToolFileCreateRequest)},
    description="The text of the new file and the commit it is based on.",
    required=True,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(ToolFileCreateResponse)},
    description="The file was committed",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Malformed request body",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "The file's path changed since `base_commit_sha` (`details.reason` is "
        "`stale`; `details.commit_sha` is the branch HEAD)"
    ),
)
@openapi.response(
    422,
    {"application/json": model_to_schema(ToolFileValidationErrorResponse)},
    description=(
        "The file does not define exactly one tool, the skill is unknown, the "
        "file exists, the tool name is taken, reserved, longer than "
        f"{MAX_TOOL_NAME_LENGTH} characters or no valid file name, or the project "
        "is invalid"
    ),
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def post_tool_file(request: Request) -> HTTPResponse:
    """Validate a new shared or skill tool file and commit it."""
    workspace = resolve_workspace(request)
    try:
        create = ToolFileCreateRequest.model_validate(request.json)
    except ValidationError as exc:
        return _malformed_body_response(exc)

    try:
        result = await create_tool_file(
            request.app.ctx.workspace_manager, workspace, create, _studio_user(request)
        )
    except StaleToolFileError as exc:
        return _stale_tool_file_response(exc)
    except ToolFileValidationError as exc:
        return _invalid_tool_file_response(exc)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.post_tool_file.unexpected_error",
            tags={"endpoint": "/api/tool-files", "method": "POST"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to add tool file",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(result.model_dump())


def _malformed_body_response(exc: ValidationError) -> HTTPResponse:
    """Return the 400 for a request body its model rejects."""
    return response.json(
        ApiErrorResponse(
            error=INVALID_REQUEST_ERROR,
            details={
                "errors": exc.errors(
                    include_input=False, include_url=False, include_context=False
                )
            },
        ).model_dump(),
        status=HTTPStatus.BAD_REQUEST,
    )


def _stale_tool_file_response(exc: StaleToolFileError) -> HTTPResponse:
    """Return the 409 for a tool file changed since the commit a save is based on."""
    return response.json(
        ApiErrorResponse(
            error=str(exc),
            details={
                "path": exc.path,
                "reason": exc.reason,
                "commit_sha": exc.head_sha,
            },
        ).model_dump(),
        status=HTTPStatus.CONFLICT,
    )


def _invalid_tool_file_response(exc: ToolFileValidationError) -> HTTPResponse:
    """Return the 422 with the findings that refused a tool file."""
    return response.json(
        ToolFileValidationErrorResponse(
            error=str(exc),
            errors=exc.errors,
            warnings=exc.warnings,
            merged=exc.merged,
            commit_sha=exc.head_sha,
        ).model_dump(),
        status=HTTPStatus.UNPROCESSABLE_ENTITY,
    )


@bp.route("/skills", methods=["GET"])
@openapi.summary("Get agent skills")
@openapi.description(
    "Loads the agent's own skills from `skills/<skill_id>/` the way `rasa train` "
    "does (bundled default skills are not included) and lists one entry per "
    "skill folder. A skill whose `error` is set (e.g. invalid skill.md "
    "frontmatter or a missing skill.md) fails `rasa train`; its `name` and "
    "`description` are null. Folders starting with `_` are skipped. Each entry "
    "carries the raw contents of every file in its skill folder, keyed like "
    "`GET /api/files` (`null` for binary files). `tools` lists the tools the "
    "skill can use: `@tool` functions in its own tool files (found without "
    "importing them) and its `import_tools` entries, flagged when gated or "
    "confirmation-bound; use `GET /api/tools` for descriptions. `responses` "
    "lists every response the skill's `responses.yml` defines or its logic "
    "references, with where the winning definition lives and whether it is "
    "overridden or missing. Broken skills are reported with status 200 and "
    "empty `tools` and `responses`."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(SkillsResponse)},
    description="Skills retrieved successfully",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_skills(request: Request) -> HTTPResponse:
    """Get the agent's skill folders, with a load error for broken ones."""
    project_generator = get_project_generator(request)
    try:
        skills_response = await asyncio.to_thread(
            list_agent_skills, project_generator.project_folder
        )
        return response.json(skills_response.model_dump())
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_skills.unexpected_error",
            tags={"endpoint": "/api/skills", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve skills",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/skills", methods=["POST"])
@openapi.summary("Add a skill")
@openapi.description(
    "Creates the skill folder `skills/<id>/` with `skill.md` and, if sent, "
    "`responses.yml`, and commits it. The id is the folder name: lowercase "
    "letters, digits, `_` and `-`, starting with a letter or digit. An id "
    "already in `skills/`, compared case-insensitively, is a 409. The project "
    "is validated with the new skill before anything is committed; errors "
    "make it a 422 (this includes the reserved ids `project` and `system`). "
    "On `main` the skill is committed to a new draft branch; on a branch "
    "named by `X-Branch` it is committed to that branch."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(SkillCreateRequest)},
    description="Id and files of the new skill.",
    required=True,
)
@openapi.response(
    201,
    {"application/json": model_to_schema(SkillUpdateResponse)},
    description="The skill was committed",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Malformed request body or invalid id",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The branch already has a skill with this id",
)
@openapi.response(
    422,
    {"application/json": model_to_schema(BehaviorValidationErrorResponse)},
    description="The project with the new skill is invalid",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def post_skill(request: Request) -> HTTPResponse:
    """Validate a new skill folder and commit it."""
    workspace = resolve_workspace(request)
    try:
        new_skill = SkillCreateRequest.model_validate(request.json)
    except ValidationError as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR,
                details={
                    "errors": exc.errors(
                        include_input=False, include_url=False, include_context=False
                    )
                },
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )

    author = _studio_user(request)
    try:
        result = await create_skill(
            request.app.ctx.workspace_manager,
            workspace,
            new_skill,
            author,
        )
    except SkillAlreadyExistsError as exc:
        return response.json(
            ApiErrorResponse(
                error=str(exc), details={"skill_id": exc.skill_id}
            ).model_dump(),
            status=HTTPStatus.CONFLICT,
        )
    except SkillValidationError as exc:
        return response.json(
            BehaviorValidationErrorResponse(
                error=str(exc), errors=exc.errors, warnings=exc.warnings
            ).model_dump(),
            status=HTTPStatus.UNPROCESSABLE_ENTITY,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.post_skill.unexpected_error",
            tags={"endpoint": "/api/skills", "method": "POST"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create skill",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(result.model_dump(), status=HTTPStatus.CREATED)


@bp.route("/skills/<skill_id>", methods=["PATCH"])
@openapi.summary("Edit a skill's files")
@openapi.description(
    "Replaces `skill.md` and/or `responses.yml` of the existing skill "
    "`skills/<skill_id>/` and commits the result (`responses.yml` is created "
    "if the skill has none). The project is validated with the edit before "
    "anything is committed; errors make it a 422. On `main` the edit is "
    "committed to a new draft branch; on a branch named by `X-Branch` it is "
    "committed to that branch. Files identical to the branch are not "
    "committed: `changed` is false and `commit_sha` is the branch HEAD."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(SkillUpdateRequest)},
    description="The files to replace; send at least one.",
    required=True,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(SkillUpdateResponse)},
    description="The edit was committed, or changed nothing",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Malformed request body",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The branch has no such skill",
)
@openapi.response(
    422,
    {"application/json": model_to_schema(BehaviorValidationErrorResponse)},
    description="The project with the edit is invalid",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def patch_skill(request: Request, skill_id: str) -> HTTPResponse:
    """Validate new text of a skill's files and commit it."""
    workspace = resolve_workspace(request)
    try:
        update = SkillUpdateRequest.model_validate(request.json)
    except ValidationError as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR,
                details={
                    "errors": exc.errors(
                        include_input=False, include_url=False, include_context=False
                    )
                },
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )

    author = _studio_user(request)
    try:
        result = await update_skill(
            request.app.ctx.workspace_manager,
            workspace,
            skill_id,
            update,
            author,
        )
    except SkillNotFoundError as exc:
        return response.json(
            ApiErrorResponse(
                error=str(exc), details={"skill_id": exc.skill_id}
            ).model_dump(),
            status=HTTPStatus.NOT_FOUND,
        )
    except SkillValidationError as exc:
        return response.json(
            BehaviorValidationErrorResponse(
                error=str(exc), errors=exc.errors, warnings=exc.warnings
            ).model_dump(),
            status=HTTPStatus.UNPROCESSABLE_ENTITY,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.patch_skill.unexpected_error",
            tags={"endpoint": "/api/skills/<skill_id>", "method": "PATCH"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to update skill",
                details={"error": UNEXPECTED_ERROR_DETAIL},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(result.model_dump())


@bp.route("/eval/scenarios", methods=["GET"])
@openapi.summary("Get eval scenarios")
@openapi.description(
    "Lists every scenario file (`*.yml`/`*.yaml`) under `eval/scenarios/`, "
    "including nested folders, and validates each one the way `evaluate_agent` "
    "does. A scenario whose `error` is set fails validation; its parsed fields "
    "are null. Each entry carries the raw file contents (`null` if not UTF-8); "
    "`path` values match the keys of `GET /api/files`. Invalid scenarios are "
    "reported with status 200."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(EvalScenariosResponse)},
    description="Eval scenarios retrieved successfully",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_eval_scenarios(request: Request) -> HTTPResponse:
    """Get the agent's eval scenarios, with a validation error for broken ones."""
    project_generator = get_project_generator(request)
    try:
        scenarios_response = await asyncio.to_thread(
            list_eval_scenarios, project_generator.project_folder
        )
        return response.json(scenarios_response.model_dump())
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_eval_scenarios.unexpected_error",
            tags={"endpoint": "/api/eval/scenarios", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve eval scenarios",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/eval/batches", methods=["GET"])
@openapi.summary("List eval batches")
@openapi.description(
    "Lists every eval batch, a folder under `eval/results/` named after the time "
    "it started, newest first. Each entry carries the batch's `start.json` and "
    "`summary.json` unchanged (null while the batch has none) and when a file of "
    "the batch last changed."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(EvalBatchListResponse)},
    description="Eval batches retrieved successfully",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_eval_batches(request: Request) -> HTTPResponse:
    """List the agent's eval batches with their start and summary files."""
    project_generator = get_project_generator(request)
    try:
        batches = await asyncio.to_thread(
            list_eval_batches, project_generator.project_folder
        )
        return response.json(batches.model_dump())
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_eval_batches.unexpected_error",
            tags={"endpoint": "/api/eval/batches", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve eval batches",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/eval/batches/<batch_id>", methods=["GET"])
@openapi.summary("Get eval batch runs")
@openapi.description(
    "Returns every `<scenario_slug>/run_<N>.json` of one eval batch unchanged "
    "(`runs`), sorted by scenario slug and run index, and the runs still in "
    "progress (`started`): those with a `run_<N>.started.json` marker and no run "
    "file yet. A run in neither list has not started; compare against the "
    "scenarios and `run_count` in the batch's `start.json`. Run files that are "
    "not valid JSON yet, such as one still being written, are left out. Join "
    "runs to the batch summary from `GET /api/eval/batches` on `scenario_slug`."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(EvalBatchResponse)},
    description="Eval batch runs retrieved successfully",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Eval batch not found",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_eval_batch_runs(request: Request, batch_id: str) -> HTTPResponse:
    """Get the run files of one of the agent's eval batches."""
    project_generator = get_project_generator(request)
    try:
        batch = await asyncio.to_thread(
            get_eval_batch, project_generator.project_folder, batch_id
        )
        return response.json(batch.model_dump())
    except EvalBatchNotFoundError as exc:
        return response.json(
            ApiErrorResponse(
                error="Eval batch not found",
                details={"error": str(exc), "batch_id": batch_id},
            ).model_dump(),
            status=HTTPStatus.NOT_FOUND,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_eval_batch_runs.unexpected_error",
            tags={"endpoint": "/api/eval/batches/<batch_id>", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve eval batch",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/behavior", methods=["GET"])
@openapi.summary("Get agent behavior")
@openapi.description(
    "Parses the agent's `agent.yml` the way `rasa train` does and returns its "
    "behavior settings: `agent.language` (effective value, `en` if unset), "
    "`agent.persona`, `rules`, `orchestrator.text_rules`, "
    "`orchestrator.voice_rules`, and `prompts.routing_no_active_skill`. Unset "
    "text fields are empty strings. `content` always holds the raw agent.yml "
    "text (null if the file is missing or not UTF-8). When `agent.yml` is "
    "missing or fails to load (which also fails `rasa train`), `behavior` is "
    "null and `error` says why; this is still a 200 response. The file is "
    "never modified."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(BehaviorResponse)},
    description="Behavior settings retrieved successfully",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_behavior(request: Request) -> HTTPResponse:
    """Get the agent's behavior settings from agent.yml."""
    project_generator = get_project_generator(request)
    try:
        behavior_response = await asyncio.to_thread(
            read_agent_behavior, project_generator.project_folder
        )
        return response.json(behavior_response.model_dump())
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_behavior.unexpected_error",
            tags={"endpoint": "/api/behavior", "method": "GET"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve behavior", details={"error": str(exc)}
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/voices", methods=["GET"])
@openapi.summary("Voice menu")
@openapi.description(
    "Return the voices an agent can speak with, so the frontend renders its "
    "voice picker from the backend list instead of a hardcoded copy. Send one "
    "as `tts` to `PATCH /behavior`. Each voice speaks one `language` (primary "
    "BCP 47 subtag)."
)
@openapi.tag("bot-files")
@openapi.response(
    200,
    {"application/json": model_to_schema(VoiceListResponse)},
    description="Voice menu retrieved successfully",
)
async def get_voices(request: Request) -> HTTPResponse:
    """Return the voice menu."""
    voice_list = VoiceListResponse(voices=list_voices())
    return response.json(voice_list.model_dump())


@bp.route("/llm-call/status", methods=["GET"])
@openapi.summary("LLM call status")
@openapi.description(
    "Return whether `POST /llm-call` is configured and which model it uses. A set "
    "key is checked by listing the provider's models, which costs no tokens. "
    "The answer is reused for a minute, or for five seconds when the check "
    "timed out or the provider was unavailable. A failed check comes back in "
    "`error` as `AUTH_FAILED` (the provider rejected the key), "
    "`UPSTREAM_TIMEOUT` or `UNAVAILABLE`. Access to the model and other "
    "client errors from the provider are not checked."
)
@openapi.tag("llm-call")
@openapi.response(
    200,
    {"application/json": model_to_schema(LLMCallStatus)},
    description="LLM call status retrieved successfully",
)
async def get_llm_call_status(request: Request) -> HTTPResponse:
    """Return whether the LLM call is configured, and its model."""
    status = await llm_call_status()
    return response.json(status.model_dump(exclude_none=True))


@bp.route("/llm-call", methods=["POST"])
@openapi.summary("One LLM call")
@openapi.description(
    "Send one prompt to the builder's fixed model and return the answer. "
    "Provider and configuration errors also return 200, with an `error` object "
    "holding a stable `code`, so the caller can tell them apart from a broken "
    "request (400)."
)
@openapi.tag("llm-call")
@openapi.body(
    {"application/json": model_to_schema(LLMCallRequest)},
    description="The prompt and an optional JSON schema for the answer.",
    required=True,
)
@openapi.response(
    200,
    {
        "application/json": Schema(
            anyOf=[
                model_to_schema(LLMCallSuccess),
                model_to_schema(LLMCallFailure),
            ]
        )
    },
    description="The answer, or a failure with an error `code`.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "The body is not JSON or does not match the request model. "
        "`details.errors` never echoes the prompt."
    ),
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="An unexpected error. The response and the log never carry the prompt.",
)
async def post_llm_call(request: Request) -> HTTPResponse:
    """Run one LLM call and return its success or failure payload."""
    try:
        llm_call_request = LLMCallRequest.model_validate(request.json)
    except (BadRequest, ValidationError) as exc:
        return _invalid_llm_call_request_response(exc)

    try:
        result = await run_llm_call(
            llm_call_request.prompt,
            response_schema=llm_call_request.response_schema,
            schema_name=llm_call_request.schema_name,
            timeout_seconds=llm_call_timeout_seconds(
                request.app.config.RESPONSE_TIMEOUT
            ),
        )
    except Exception as exc:
        # The message or traceback can carry the prompt, so log only the type.
        structlogger.error(
            "bot_builder_service.llm_call.unexpected_error",
            error_type=type(exc).__name__,
        )
        return response.json(
            ApiErrorResponse(error=LLM_CALL_FAILED_ERROR, details=None).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(result.model_dump())


def _invalid_llm_call_request_response(
    exc: Union[BadRequest, ValidationError],
) -> HTTPResponse:
    """Build the 400 for a bad body, without echoing the prompt."""
    if isinstance(exc, ValidationError):
        details: dict[str, Any] = {
            "errors": exc.errors(
                include_input=False, include_url=False, include_context=False
            )
        }
    else:
        details = {"errors": [{"type": "json_invalid", "msg": "Body is not JSON."}]}
    return response.json(
        ApiErrorResponse(error=INVALID_REQUEST_ERROR, details=details).model_dump(),
        status=HTTPStatus.BAD_REQUEST,
    )


@bp.route("/behavior", methods=["PATCH"])
@openapi.summary("Edit agent behavior")
@openapi.description(
    "Changes the behavior settings in `agent.yml` and commits the result. "
    "The project is validated with the edit before anything is committed; "
    "errors make it a 422. On `main` the edit is committed to a new draft "
    "branch; on a branch named by `X-Branch` it is committed to that branch."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(BehaviorUpdateRequest)},
    description="The settings to change.",
    required=True,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(BehaviorUpdateResponse)},
    description="The edit was committed",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Malformed request body",
)
@openapi.response(
    422,
    {"application/json": model_to_schema(BehaviorValidationErrorResponse)},
    description="The project with the edit is invalid",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def patch_behavior(request: Request) -> HTTPResponse:
    """Validate an edit of the agent's behavior settings and commit it."""
    workspace = resolve_workspace(request)
    try:
        update = BehaviorUpdateRequest.model_validate(request.json)
    except ValidationError as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR,
                details={
                    "errors": exc.errors(
                        include_input=False, include_url=False, include_context=False
                    )
                },
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )

    author = _studio_user(request)
    try:
        result = await update_behavior(
            request.app.ctx.workspace_manager,
            workspace,
            update,
            author,
        )
    except BehaviorValidationError as exc:
        return response.json(
            BehaviorValidationErrorResponse(
                error=str(exc), errors=exc.errors, warnings=exc.warnings
            ).model_dump(),
            status=HTTPStatus.UNPROCESSABLE_ENTITY,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.patch_behavior.unexpected_error",
            tags={"endpoint": "/api/behavior", "method": "PATCH"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to update behavior", details={"error": str(exc)}
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )
    return response.json(result.model_dump())


@bp.route("/files", methods=["POST"])
@openapi.summary("Replace all bot files")
@openapi.description(
    "Replaces all bot configuration files with the provided files, deletes any "
    "files not included in the request (excluding .rasa/, eval/results/, models/ "
    "and builds/ directories), and validates the result. Returns immediately with "
    "a job ID. Connect to "
    "`/job-events/<job_id>` for real-time SSE progress tracking."
    "\n\n"
    "**File Management:**\n"
    "- All files in the request are written to the project folder\n"
    "- Files not included in the request are deleted from the project\n"
    "- Files/folders starting with `.rasa/`, `eval/results/`, `models/` or "
    "`builds/` are excluded from deletion\n\n"
    "**Binary Files:**\n"
    "- Binary files appear in GET response with `content: null`\n"
    "- To preserve a binary file: include it with `content: null`\n"
    "- To delete a binary file: omit it from the request\n"
    "- Binary files cannot be created, renamed, or modified through this endpoint\n"
    "- Sending `content: null` for text or non-existent files returns an error\n"
    '- Use empty string (`""`) if you want an empty text file\n\n'
    "**SSE Event Flow:** (available via /job-events/<job_id>)\n"
    "1. `received` - Request received by server\n"
    "2. `validating` - Validating bot configuration files. When the "
    "`X-Assistant-Id` header is set, `agent.yml` gets it as `agent.id`; if that "
    "replaced a different id, the payload has it as `replaced_agent_id`\n"
    "3. `validation_success` - File validation completed successfully\n"
    "4. `done` - Bot files replacement completed\n\n"
    "**Error Events (can occur at any time):**\n"
    "- `validation_error` - Bot configuration files are invalid\n"
    "- `copilot_analysis_start` - Copilot analysis started (includes `copilot_job_id` "
    "in payload)\n"
    "- `error` - Unexpected error occurred\n\n"
    "**Copilot Analysis Events:**\n"
    "When validation fails, a separate copilot analysis job is "
    "automatically started. The `copilot_analysis_start` event includes a "
    "`copilot_job_id` in the payload.\nConnect to `/job-events/<copilot_job_id>` to "
    "receive the following events:\n"
    "- `copilot_analyzing` - Copilot is analyzing errors and providing suggestions. "
    "Every payload carries `response_category` and `completeness`. The stream opens "
    "with the failing commit (`commit`, when there is one) and the error logs "
    "(`training_error_log`), then streams the analysis as text parts "
    "(`copilot_text_content_part_start`, `copilot_text_content_part_delta` with "
    "`content`, `copilot_text_content_part_end`) interleaved with `mcp_tool_call` "
    "events carrying `tool_name` and `status`.\n"
    "- `copilot_analysis_success` - Copilot analysis completed.\n"
    "- `copilot_analysis_error` - Copilot analysis failed\n\n"
    "**Usage:**\n"
    "1. Send POST request with Content-Type: application/json\n"
    "2. The response will be a JSON object `{job_id: ...}`\n"
    "3. Connect to `/job-events/<job_id>` for a server-sent event stream of progress."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": {str: Optional[str]}},
    description=(
        "A dictionary mapping file names to their complete content. "
        "All files in the project will be replaced with these files. "
        "Files not included in the request will be deleted from the project "
        "(except for .rasa/, eval/results/, models/ and builds/ directories). "
        "The file name should be the relative path from the project root."
    ),
    required=True,
    example={
        "domain.yml": (
            "version: '3.1'\n"
            "intents:\n  - greet\n  - goodbye\n"
            "responses:\n  utter_greet:\n  - text: 'Hello!'\n"
            "  utter_goodbye:\n  - text: 'Goodbye!'"
        ),
        "config.yml": (
            "version: '3.1'\n"
            "pipeline:\n  - name: WhitespaceTokenizer\n"
            "  - name: RegexFeaturizer\n  - name: LexicalSyntacticFeaturizer\n"
            "  - name: CountVectorsFeaturizer\n"
            "policies:\n  - name: MemoizationPolicy\n  - name: RulePolicy"
        ),
        "data/nlu.yml": (
            "version: '3.1'\n"
            "nlu:\n- intent: greet\n  examples: |\n    - hello\n    - hi"
        ),
    },
)
@openapi.response(
    200,
    {"application/json": model_to_schema(JobCreateResponse)},
    description=(
        "Job created. Poll or subscribe to /job-events/<job_id> "
        "for progress and SSE updates on file replacement and validation."
    ),
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Validation error in bot files",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
@openapi.parameter(
    HEADER_ASSISTANT_ID,
    description=(
        "Optional URL-encoded Studio project name, written to `agent.yml` as "
        "`agent.id`. Without it, the files are written unchanged."
    ),
    _in="header",
    required=False,
    schema=str,
)
@openapi.parameter(
    "X-Commit-Message",
    description=(
        "Optional custom commit message. If not provided, AI-generated message used."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def replace_all_bot_files(request: Request) -> HTTPResponse:
    """Replace all bot files with server-sent events for progress tracking."""
    project_generator = get_project_generator(request)
    try:
        bot_files = request.json
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"error": str(exc)}
            ).model_dump(),
            status=400,
        )

    try:
        commit_info = commit_info_for(
            _studio_user(request), request.headers.get("X-Commit-Message")
        )

        job = job_manager.create_job(agent_id=get_agent_id(request))
        request.app.add_task(
            run_replace_all_files_job(
                request.app,
                project_generator,
                job,
                bot_files,
                commit_info,
                assistant_id=get_assistant_id(request),
            )
        )
        return response.json(JobCreateResponse(job_id=job.id).model_dump(), status=200)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.replace_all_bot_files.unexpected_error",
            tags={"endpoint": "/api/files", "method": "POST"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to replace bot files", details={"error": str(exc)}
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/data", methods=["GET"])
@openapi.summary("Get bot data")
@openapi.description(
    "Retrieves the current bot data in CALM import format with flows, domain, "
    "config, endpoints, and NLU data"
)
@openapi.tag("bot-info")
@openapi.response(
    200,
    {"application/json": model_to_schema(BotData)},
    description="Bot data retrieved successfully",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=AGENT_NOT_READY_ERROR,
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_bot_data(request: Request) -> HTTPResponse:
    """Get current bot data in CALM import format."""
    try:
        agent: Optional[Agent] = request.app.ctx.agent
        if not agent:
            raise AgentNotReady(
                "Can't retrieve the data without an agent being loaded."
            )

        bot_data = await extract_bot_data_from_agent(agent)

        return response.json(bot_data.model_dump())
    except AgentNotReady as e:
        return response.json(
            ApiErrorResponse(
                error=AGENT_NOT_READY_ERROR,
                details={"error": str(e)},
            ).model_dump(),
            status=HTTPStatus.CONFLICT,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_bot_data.unexpected_error",
            tags={"endpoint": "/api/data"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve bot data",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/assistant", methods=["GET"])
@openapi.summary("Get assistant info")
@openapi.description(
    "Returns basic information about the loaded assistant, including the assistant id "
    "as configured in the model's metadata (from config.yml)."
)
@openapi.tag("bot-info")
@openapi.response(
    200,
    {"application/json": model_to_schema(AssistantInfo)},
    description="Assistant info retrieved successfully",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=AGENT_NOT_READY_ERROR,
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_bot_info(request: Request) -> HTTPResponse:
    """Return assistant info including assistant id from model metadata."""
    try:
        agent: Optional[Agent] = request.app.ctx.agent
        if not agent:
            raise AgentNotReady("Can't retrieve bot info without a loaded agent.")

        assistant_id: Optional[str] = (
            agent.processor.model_metadata.assistant_id
            if agent.processor
            and agent.processor.model_metadata
            and hasattr(agent.processor.model_metadata, "assistant_id")
            else None
        )

        return response.json(AssistantInfo(assistant_id=assistant_id).model_dump())
    except AgentNotReady as e:
        return response.json(
            ApiErrorResponse(
                error=AGENT_NOT_READY_ERROR,
                details={"error": str(e)},
            ).model_dump(),
            status=HTTPStatus.CONFLICT,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_bot_info.unexpected_error",
            tags={"endpoint": "/api/assistant"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to retrieve bot info",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


ZIP_ARCHIVE_FORMAT = "zip"

_SAFE_FILENAME_CHARACTERS = re.compile(r"[^A-Za-z0-9._-]")
_COMMIT_SHA_PATTERN = re.compile(r"[0-9a-f]{7,40}")


def _sanitize_archive_filename(project_name: str) -> str:
    """Reduce a caller-supplied project name to a safe download filename stem.

    The name reaches us as a query parameter and is echoed into the
    `Content-Disposition` response header, so anything that could break out of
    the header or the filename (quotes, newlines, path separators) is replaced
    with an underscore.

    Args:
        project_name: The raw `project_name` query parameter.

    Returns:
        A filename stem containing only letters, digits, dots, dashes and
        underscores, falling back to `bot-project` when nothing survives.
    """
    sanitized = _SAFE_FILENAME_CHARACTERS.sub("_", project_name).strip("._")
    return sanitized or "bot-project"


@bp.route("/download", methods=["GET"])
@openapi.summary("Download bot project as zip")
@openapi.description(
    "Downloads the current bot project files as a zip archive, for handing the "
    "project to a training service. It omits the .git directory, the copilot "
    "database and the license."
)
@openapi.tag("bot-files")
@_AGENT_ID_HEADER
@openapi.parameter(
    "exclude_models_directory",
    bool,
    location="query",
    description="Whether to exclude the models directory",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
@openapi.parameter(
    "project_name",
    description="Name of the project for the archive filename and pyproject.toml",
    _in="query",
    required=False,
    schema=str,
)
@openapi.parameter(
    "format",
    description="Archive format. Only 'zip' (the default) is supported.",
    _in="query",
    required=False,
    schema=str,
)
@openapi.parameter(
    "ref",
    description=(
        "Commit SHA to archive instead of the working tree. It must be in the "
        "history of the branch named by `X-Branch`."
    ),
    _in="query",
    required=False,
    schema=str,
)
@openapi.response(
    200,
    {"application/zip": bytes},
    description="Bot project downloaded successfully as zip",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Unsupported archive format requested, or `ref` is not a SHA",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="`ref` is not in the history of the requested branch",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
async def download_bot_project(request: Request) -> HTTPResponse:
    """Download bot project as a zip archive."""
    project_generator = get_project_generator(request)
    try:
        # Get query parameters
        exclude_models_directory = (
            request.args.get("exclude_models_directory", "true").lower() == "true"
        )
        project_name = request.args.get("project_name", "bot-project")
        archive_format = request.args.get("format", ZIP_ARCHIVE_FORMAT).lower()

        if archive_format != ZIP_ARCHIVE_FORMAT:
            return response.json(
                ApiErrorResponse(
                    error="Unsupported archive format",
                    details={
                        "format": archive_format,
                        "supported": ZIP_ARCHIVE_FORMAT,
                    },
                ).model_dump(),
                status=HTTPStatus.BAD_REQUEST,
            )

        ref = request.args.get("ref")
        if ref is None:
            bot_files = project_generator.get_bot_files(
                exclude_models_directory=exclude_models_directory
            )
        elif not _COMMIT_SHA_PATTERN.fullmatch(ref):
            return response.json(
                ApiErrorResponse(
                    error=INVALID_REQUEST_ERROR,
                    details={"field": "ref", "message": "Expected a commit SHA."},
                ).model_dump(),
                status=HTTPStatus.BAD_REQUEST,
            )
        elif not await project_generator.git_service.is_commit_reachable(ref):
            return response.json(
                ApiErrorResponse(
                    error="Commit not found",
                    details={
                        "ref": ref,
                        "message": "The commit is not in the history of this branch.",
                    },
                ).model_dump(),
                status=HTTPStatus.NOT_FOUND,
            )
        else:
            bot_files = get_bot_files_from_archive(
                await project_generator.git_service.archive_commit(ref),
                project_generator.project_folder,
                exclude_models_directory=exclude_models_directory,
            )

        archive_data = create_bot_project_zip(bot_files, project_name)

        structlogger.info(
            "bot_builder_service.download_bot_project.success",
            files_count=len(bot_files),
            archive_size=len(archive_data),
            project_name=project_name,
            archive_format=archive_format,
        )

        filename = f"{_sanitize_archive_filename(project_name)}.{archive_format}"
        return response.raw(
            archive_data,
            content_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.download_bot_project.unexpected_error",
            tags={"endpoint": "/api/download"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create bot project archive",
                details={"error": str(exc)},
            ).model_dump(),
            status=500,
        )


_USER_ID_HEADER_DOC = "User id owning the threads (X-User-Id). Required."
_MISSING_USER_ID_DOC = (
    "Missing or blank `X-User-Id` header (`details.code` is `missing_user_id`)."
)


@bp.route("/copilot/v2", methods=["POST"])
@openapi.summary("Copilot v2 (PydanticAI + AG-UI SSE)")
@openapi.description(
    "Production Copilot v2 endpoint. Streams AG-UI JSON events as "
    "Server-Sent Events using `data: {...}` lines."
)
@openapi.tag("copilot")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": {str: Any}},
    description=(
        "AG-UI RunAgentInput-shaped JSON with `threadId`, `runId`, and "
        "`messages` (list of objects with `role` and `content`). A click "
        "sends `state.action` (`type` and its fields), which code handles "
        "with no model call."
    ),
    required=True,
)
@openapi.response(
    200,
    {"text/event-stream": {str: Any}},
    description="SSE stream of AG-UI-shaped JSON objects, one per `data:` frame.",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The thread belongs to another user or another agent.",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The thread is on another branch; `details.branch` names it.",
)
@openapi.response(
    409,
    {"application/json": {str: Any}},
    description=(
        "A job writes the workspace (`error` is `job_running`), or a "
        "capability refused the `state.action` (`details.code` names why)."
    ),
)
@openapi.response(
    503,
    {"application/json": {str: Any}},
    description="Copilot v2 disabled (kill-switch). Frontend should fall back to v1.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        f"{_MISSING_USER_ID_DOC} Also an unknown `state.action` "
        "(`unknown_action`), or an action request that cannot be parsed "
        "(`invalid_request`)."
    ),
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "User id owning the thread (X-User-Id). Also scopes guardrail "
        "violations. Required."
    ),
    _in="header",
    required=True,
    schema=str,
)
async def copilot_v2(request: Request) -> Union[None, HTTPResponse]:
    """Stream AG-UI events for Copilot v2."""
    try:
        from rasa.builder.copilot.deployment import model_service_access_from_headers
        from rasa.builder.copilot.preflight import (
            guardrails_preflight,
            stream_violation_sse,
        )
        from rasa.builder.copilot.pydantic_ai import ag_ui_events
        from rasa.builder.copilot.pydantic_ai.actions import UNKNOWN_ACTION_CODE
        from rasa.builder.copilot.pydantic_ai.api import (
            encode_sse_event,
            parse_run_request,
            stream_copilot_v2_sse,
        )
        from rasa.builder.copilot.pydantic_ai.remote_eval import (
            remote_eval_target_from_headers,
        )
        from rasa.builder.copilot.pydantic_ai.run_errors import classify_run_error
        from rasa.builder.copilot.pydantic_ai.run_registry import (
            RunAlreadyRunningError,
        )
        from rasa.builder.copilot.pydantic_ai.sse_transport import (
            BoundedSender,
            stream_events,
        )
        from rasa.builder.copilot.pydantic_ai.types import RunHost

        # Grouped with the imports above because it shares their fate: the
        # trace reads the turn's user message through a module that requires
        # pydantic-ai, so without the extra there is no v2 turn to trace.
        from rasa.builder.telemetry.langfuse_integration.copilot_v2_langfuse_telemetry import (  # noqa: E501
            CopilotV2TurnTrace,
        )
    except ImportError:
        return response.json(
            {
                "error": "copilot_v2_missing_dependency",
                "message": (
                    "Copilot v2 requires pydantic-ai-slim. "
                    "Install with: pip install rasa-pro[copilot-v2]"
                ),
            },
            status=503,
        )

    # A client that sends `X-Branch` works on that branch and may let the
    # copilot branch off it; without the header the copilot works on `main`
    # only. Resolved before the stream starts, so an unknown or invalid branch
    # is a plain 404 or 400.
    branching = HEADER_BRANCH in request.headers
    workspace = (
        resolve_workspace(request) if branching else resolve_main_workspace(request)
    )
    agent_id = workspace.agent_id
    copilot_workspace = BranchingWorkspace(workspace, request.app.ctx.workspace_manager)
    # Gate on the caller and thread ownership before the response becomes an SSE
    # stream, so a refusal can still be a plain 400 or 404.
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    payload = _copilot_v2_payload(request)
    runtime = copilot_v2_runtime_for_app(request.app)
    # A malformed click is refused before the thread is claimed, so it leaves
    # no empty thread behind.
    state = payload.get("state")
    action_handler = None
    if isinstance(state, dict) and "action" in state:
        action_handler = runtime.action_handler(state["action"])
        if action_handler is None:
            return _coded_error_response(
                UNKNOWN_ACTION_CODE, "Unknown action.", HTTPStatus.BAD_REQUEST
            )
        try:
            action_request = parse_run_request(payload)
        except (KeyError, TypeError, ValueError) as exc:
            return _invalid_run_request_response(exc)
    # A chat run commits every file, so it holds the workspace until it ends: no
    # build may start under it, and it may not start under a build. A click's
    # handler takes its own claim, which refuses a click under a chat run or job.
    runner = job_runner_for_app(request.app)
    workspace_claim = (
        runner.claim_chat_run((workspace.agent_id, workspace.branch))
        if action_handler is None
        else nullcontext()
    )
    try:
        async with workspace_claim:
            run_thread_id = _copilot_v2_run_thread_id(request)
            if run_thread_id is not None:
                thread = await _claim_copilot_v2_thread(
                    request, run_thread_id, caller_id, workspace.branch
                )
                if thread is None:
                    return _thread_not_found_response()
                if thread.closed_at is not None:
                    return _thread_closed_response()
                if thread.branch != workspace.branch:
                    return _thread_on_another_branch_response(thread.branch)
            host = RunHost(
                project_path=str(copilot_workspace.path),
                agent_id=agent_id,
                user_id=caller_id,
                commit_author=_studio_user(request),
                assistant_id=get_assistant_id(request),
                agent_empty=workspace.branch == DEFAULT_BRANCH
                and await _is_agent_empty_for_chat(request),
                workspace=copilot_workspace if branching else None,
                git_service=workspace.git_service,
                remote_eval=remote_eval_target_from_headers(request.headers),
                model_service=model_service_access_from_headers(request.headers),
            )
            if action_handler is not None:
                action_deps = await runtime.build_run_context(action_request, host)
                return await _respond_to_copilot_v2_action(
                    request, action_handler, action_deps, caller_id
                )
            sse = await request.respond(content_type="text/event-stream")
            # Every write outside stream_events (which bounds its own) goes through
            # this sender, so no path to the client is an unbounded raw send.
            sender = BoundedSender(sse.send, COPILOT_V2_SEND_TIMEOUT)
            try:
                try:
                    run_request = parse_run_request(payload)
                except (KeyError, TypeError, ValueError) as exc:
                    await sender.send(
                        encode_sse_event(
                            ag_ui_events.run_error(
                                str(exc), ag_ui_events.RunErrorCode.INVALID_REQUEST
                            )
                        )
                    )
                    return None

                # Registered for the whole turn, pre-flight included, so the
                # stop route can reach it as soon as the client knows its id.
                async with copilot_run_registry_for_app(request.app).register(
                    run_request.thread_id, run_request.run_id, caller_id, agent_id
                ) as run_stop:
                    # Screen the request before the agent loop can run. The
                    # pre-flight is a host concern: it decides policy, the runtime
                    # only executes what survives it.
                    checker = llm_service.guardrails_policy_checker
                    outcome = await guardrails_preflight(checker)(
                        run_request, user_id=caller_id
                    )
                    if outcome.violation is not None:
                        async for frame in stream_violation_sse(
                            outcome.violation,
                            outcome.run_request,
                            thread_store=_get_copilot_v2_thread_store(request),
                        ):
                            await sender.send(frame)
                        return None

                    # Tracker-context resolver: reads the user's preview
                    # conversation from the deployment Studio shows. Resolution
                    # happens inside the stream, after RUN_STARTED, so the open SSE
                    # connection is never silent while the deployment or guardrails
                    # round-trips.
                    studio_deployment_id = (
                        host.remote_eval.deployment_id if host.remote_eval else None
                    )

                    async def _resolve_tracker_context(
                        session_id: Optional[str],
                    ) -> Optional[TrackerContext]:
                        return await _get_sanitized_tracker_context(
                            host.model_service,
                            studio_deployment_id,
                            session_id,
                            caller_id,
                        )

                    def _client_disconnected() -> bool:
                        return (
                            request.transport is None or request.transport.is_closing()
                        )

                    # Root Langfuse trace for the turn. The span is opened here,
                    # around the whole drain, rather than inside the stream: a
                    # client that disconnects mid-SSE unwinds the consumer without
                    # closing the generator, so a context manager inside it would
                    # leak the span on the commonest failure path. Awaiting
                    # ``stream_events`` in here runs ``__exit__`` on every path,
                    # including the send timeout handled below.
                    turn_trace = CopilotV2TurnTrace(
                        run_request=outcome.run_request,
                        user_id=caller_id,
                        project_id=HELLO_RASA_PROJECT_ID,
                    )
                    with turn_trace.observe():
                        await stream_events(
                            stream_copilot_v2_sse(
                                runtime,
                                outcome.run_request,
                                copilot_workspace,
                                host=host,
                                tracker_context_resolver=_resolve_tracker_context,
                                turn_trace=turn_trace,
                                run_stop=run_stop,
                            ),
                            sse.send,
                            _client_disconnected,
                        )
            except CopilotSendTimeoutException:
                # Nobody left to tell: another write to the same wedged transport
                # would hang unbounded and hold the request task open.
                structlogger.warning("bot_builder_service.copilot_v2.send_timed_out")
            except RunAlreadyRunningError as exc:
                structlogger.warning(
                    "bot_builder_service.copilot_v2.run_already_running",
                    thread_id=exc.thread_id,
                    run_id=exc.run_id,
                )
                try:
                    await sender.send(
                        encode_sse_event(
                            ag_ui_events.run_error(
                                str(exc), ag_ui_events.RunErrorCode.INVALID_REQUEST
                            )
                        )
                    )
                except Exception:
                    pass
            except Exception as exc:
                structlogger.exception(
                    "bot_builder_service.copilot_v2.error",
                    error=str(exc),
                )
                try:
                    await sender.send(
                        encode_sse_event(
                            ag_ui_events.run_error(str(exc), classify_run_error(exc))
                        )
                    )
                except Exception:
                    pass
            finally:
                await _close_sse(sse)
    except JobRunningError:
        return _job_running_response()
    return None


async def _respond_to_copilot_v2_action(
    request: Request,
    handler: "ActionHandlers",
    deps: "CopilotRunContext",
    caller_id: str,
) -> Optional[HTTPResponse]:
    """Run a click action with no model call and stream its complete AG-UI run.

    The handler runs before the response becomes an SSE stream, so a refused
    action is a plain 409, as a refused chat run. A user that guardrails block
    gets the policy violation run, and the click saves nothing.
    """
    from rasa.builder.copilot.preflight import (
        blocked_user_violation,
        stream_violation_sse,
    )
    from rasa.builder.copilot.pydantic_ai.actions import (
        ActionRefused,
        stream_action_run,
    )
    from rasa.builder.copilot.pydantic_ai.api import encode_sse_event

    action = deps.request.state["action"]
    blocked = await blocked_user_violation(
        caller_id, llm_service.guardrails_policy_checker
    )
    if blocked is not None:
        await _send_copilot_v2_frames(
            request, stream_violation_sse(blocked, deps.request)
        )
        return None
    try:
        async with asyncio.timeout(builder_config.COPILOT_V2_STREAM_EVENT_TIMEOUT):
            result = await handler.handle_action(action, deps)
    except ActionRefused as refusal:
        return _coded_error_response(refusal.code, refusal.message, refusal.status)
    except Exception:
        structlogger.exception(
            "bot_builder_service.copilot_v2.action_failed",
            action_type=action.get("type"),
            thread_id=deps.request.thread_id,
        )
        return response.json(
            ApiErrorResponse(error="The action failed.", details=None).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )

    events = stream_action_run(
        result,
        deps.request,
        thread_store=_get_copilot_v2_thread_store(request),
        timeout=builder_config.COPILOT_V2_STREAM_EVENT_TIMEOUT,
    )
    await _send_copilot_v2_frames(
        request, (encode_sse_event(event) async for event in events)
    )
    return None


async def _send_copilot_v2_frames(request: Request, frames: AsyncIterator[str]) -> None:
    """Open the SSE response, send every frame with a bounded send, then end it."""
    from rasa.builder.copilot.pydantic_ai.sse_transport import BoundedSender

    sse = await request.respond(content_type="text/event-stream")
    sender = BoundedSender(sse.send, COPILOT_V2_SEND_TIMEOUT)
    try:
        async for frame in frames:
            await sender.send(frame)
    except CopilotSendTimeoutException:
        structlogger.warning("bot_builder_service.copilot_v2.send_timed_out")
    finally:
        await _close_sse(sse)


def _copilot_v2_payload(request: Request) -> dict[str, Any]:
    """Return the run request body, or an empty one when it is not a JSON object."""
    try:
        payload: Any = request.json
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _invalid_run_request_response(exc: Exception) -> HTTPResponse:
    """Build the 400 returned for a run request that cannot be parsed."""
    return _coded_error_response(
        "invalid_request", f"Invalid run request: {exc}", HTTPStatus.BAD_REQUEST
    )


async def _close_sse(sse: Any) -> None:
    """End the response, bounded: the transport may be the reason we are here."""
    try:
        async with asyncio.timeout(COPILOT_V2_SEND_TIMEOUT):
            await sse.eof()
    except Exception as exc:
        structlogger.debug(
            "bot_builder_service.copilot_v2.eof_failed",
            error_type=type(exc).__name__,
        )


def _get_copilot_v2_thread_store(request: Request) -> "SQLiteThreadStore":
    """Return the per-app Copilot v2 thread store, creating it on first use."""
    return _copilot_v2_thread_store_for_app(request.app)


def _copilot_v2_thread_store_for_app(app: Sanic) -> "SQLiteThreadStore":
    """Return the app's Copilot v2 thread store, creating it on first use.

    Cached on ``app.ctx`` so the chat and history endpoints read the same
    store.
    """
    from rasa.builder.copilot.thread_history import open_copilot_thread_store

    store = getattr(app.ctx, "copilot_v2_thread_store", None)
    if store is None:
        store = open_copilot_thread_store()
        app.ctx.copilot_v2_thread_store = store
    return store


def _copilot_v2_caller_id(request: Request) -> Optional[str]:
    """Return the caller's ``X-User-Id``, or ``None`` when absent or blank.

    Raises:
        InvalidUserIdError: The id holds whitespace or control characters,
            which could forge a trailer in the git history.
    """
    user_id = (request.headers.get(HEADER_USER_ID) or "").strip() or None
    if user_id and _UNSAFE_USER_ID.search(user_id):
        raise InvalidUserIdError(
            f"{HEADER_USER_ID} must not contain whitespace or control characters"
        )
    return user_id


def _studio_user(request: Request) -> Optional[StudioUser]:
    """Return the user Studio's proxy names in ``X-User-Identity``, if any."""
    return studio_user_from_header(request.headers.get(HEADER_USER_IDENTITY))


def _coded_error_response(code: str, message: str, status: HTTPStatus) -> HTTPResponse:
    """Build the error response whose ``details.code`` names the refusal."""
    return response.json(
        ApiErrorResponse(error=message, details={"code": code}).model_dump(),
        status=status,
    )


def _copilot_v2_agent_id(request: Request) -> str:
    """Return the request's validated ``X-Agent-Id``.

    Unlike `get_agent_id`, this never creates the agent's workspace: the thread
    routes only need the id to scope threads.

    Raises:
        InvalidAgentIdError: If the header is missing or not a valid id.
    """
    agent_id = request.headers.get(HEADER_AGENT_ID)
    if not agent_id:
        raise InvalidAgentIdError(f"Missing required header: {HEADER_AGENT_ID}")
    validate_agent_id(agent_id)
    return agent_id


def _copilot_v2_branch(request: Request) -> str:
    """Return the request's validated ``X-Branch``, or `main` when it is absent.

    Raises:
        InvalidBranchNameError: If the header is not a valid branch name.
    """
    branch = request.headers.get(HEADER_BRANCH) or DEFAULT_BRANCH
    validate_branch_name(branch)
    return branch


def _missing_user_id_response() -> HTTPResponse:
    """Build the 400 returned when a thread route gets no usable ``X-User-Id``."""
    return _coded_error_response(
        "missing_user_id", f"Missing {HEADER_USER_ID} header", HTTPStatus.BAD_REQUEST
    )


def _thread_not_found_response() -> HTTPResponse:
    """Build the 404 returned for a thread of another user or agent."""
    return response.json(
        ApiErrorResponse(error="Thread not found", details=None).model_dump(),
        status=HTTPStatus.NOT_FOUND,
    )


def _thread_on_another_branch_response(branch: str) -> HTTPResponse:
    """Build the 409 returned for a run on a thread of another branch."""
    return response.json(
        ApiErrorResponse(
            error=f"This chat is on branch {branch}. Switch to it to continue.",
            details={"branch": branch},
        ).model_dump(),
        status=HTTPStatus.CONFLICT,
    )


def _thread_closed_response() -> HTTPResponse:
    """Build the 409 returned for a run on a thread whose branch was discarded."""
    return response.json(
        ApiErrorResponse(
            error="This chat's branch was discarded, so the chat is read-only.",
            details={"code": "thread_closed"},
        ).model_dump(),
        status=HTTPStatus.CONFLICT,
    )


async def _claim_copilot_v2_thread(
    request: Request, thread_id: str, caller_id: str, branch: str
) -> Optional["ThreadInfo"]:
    """Register the thread under the caller if new; return it, or None if not theirs.

    Adopts client-chosen thread ids as the first caller's own, on the request's
    agent and branch, so an id nobody has used yet is never readable by someone
    else. A thread of another user or agent is not theirs either.

    Raises:
        InvalidAgentIdError: If ``X-Agent-Id`` is missing or not a valid id.
    """
    from rasa.builder.copilot.pydantic_ai.thread_store import can_use_thread

    agent_id = _copilot_v2_agent_id(request)
    thread = await _get_copilot_v2_thread_store(request).ensure_thread(
        thread_id, caller_id, agent_id, branch
    )
    return thread if can_use_thread(thread, caller_id, agent_id) else None


def _copilot_v2_run_thread_id(request: Request) -> Optional[str]:
    """Return the thread id named in a run request body, if any.

    A body without a usable thread id gives ``None``: request parsing reports it
    later.
    """
    try:
        payload: Any = request.json
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    thread_id = payload.get("thread_id", payload.get("threadId"))
    return None if thread_id is None else str(thread_id)


def _thread_json(thread: "ThreadInfo") -> dict[str, Any]:
    """Serialize thread metadata for the threads endpoints."""
    return {
        "id": thread.id,
        "title": thread.title,
        "branch": thread.branch,
        "createdAt": thread.created_at,
        "updatedAt": thread.updated_at,
    }


@bp.route("/copilot/v2/threads", methods=["POST"])
@openapi.summary("Create a Copilot v2 thread")
@openapi.description(
    "Mint a new thread id and register the thread under the caller's `X-User-Id` "
    "and the request's `X-Agent-Id`."
)
@openapi.tag("copilot")
@openapi.response(
    201,
    {"application/json": {str: Any}},
    description=(
        "The new thread: `id`, `title`, `branch`, `createdAt` and `updatedAt`."
    ),
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=_MISSING_USER_ID_DOC,
)
@openapi.parameter(
    HEADER_USER_ID,
    description=_USER_ID_HEADER_DOC,
    _in="header",
    required=True,
    schema=str,
)
@_AGENT_ID_HEADER
async def copilot_v2_create_thread(request: Request) -> HTTPResponse:
    """Create a Copilot v2 thread owned by the caller."""
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    store = _get_copilot_v2_thread_store(request)
    thread = await store.create_thread(
        caller_id, _copilot_v2_agent_id(request), _copilot_v2_branch(request)
    )
    return response.json(_thread_json(thread), status=201)


@bp.route("/copilot/v2/threads", methods=["GET"])
@openapi.summary("List the caller's Copilot v2 threads")
@openapi.description(
    "Return the threads the caller's `X-User-Id` owns on the request's "
    "`X-Agent-Id`, across branches, newest activity first."
)
@openapi.tag("copilot")
@openapi.response(
    200,
    {"application/json": {str: Any}},
    description="JSON object with `threads`: a list of thread objects.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=_MISSING_USER_ID_DOC,
)
@openapi.parameter(
    HEADER_USER_ID,
    description=_USER_ID_HEADER_DOC,
    _in="header",
    required=True,
    schema=str,
)
@_AGENT_ID_HEADER
async def copilot_v2_list_threads(request: Request) -> HTTPResponse:
    """List the caller's Copilot v2 threads."""
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    store = _get_copilot_v2_thread_store(request)
    threads = await store.list_threads(caller_id, _copilot_v2_agent_id(request))
    return response.json({"threads": [_thread_json(thread) for thread in threads]})


@bp.route("/copilot/v2/threads/<thread_id>/messages", methods=["GET"])
@openapi.summary("Copilot v2 thread history")
@openapi.description(
    "Return the persisted AG-UI messages for a Copilot v2 thread in insertion " "order."
)
@openapi.tag("copilot")
@openapi.response(
    200,
    {"application/json": {str: Any}},
    description="JSON object with `threadId` and `messages` (AG-UI message list).",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The thread belongs to another user or another agent.",
)
@openapi.response(
    503,
    {"application/json": {str: Any}},
    description="Copilot v2 disabled (kill-switch). Frontend should fall back to v1.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=_MISSING_USER_ID_DOC,
)
@openapi.parameter(
    HEADER_USER_ID,
    description=_USER_ID_HEADER_DOC,
    _in="header",
    required=True,
    schema=str,
)
@_AGENT_ID_HEADER
async def copilot_v2_thread_messages(request: Request, thread_id: str) -> HTTPResponse:
    """Return stored Copilot v2 messages for a thread."""
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    if (
        await _claim_copilot_v2_thread(
            request, thread_id, caller_id, _copilot_v2_branch(request)
        )
        is None
    ):
        return _thread_not_found_response()
    store = _get_copilot_v2_thread_store(request)
    messages = await store.get_messages(thread_id)
    return response.json({"threadId": thread_id, "messages": messages})


_THREAD_DEPLOYMENT_HEADERS_DOC = (
    "Needs `X-User-Id` and `X-Agent-Id`, and Studio's relay token in "
    "`X-Model-Service-Authorization`."
)


async def _deployable_thread(
    request: Request, thread_id: str
) -> Union[HTTPResponse, Tuple["ThreadInfo", "ModelServiceAccess"]]:
    """Return the caller's thread and model service access, or the refusal."""
    from rasa.builder.copilot.deployment import model_service_access_from_headers
    from rasa.builder.copilot.pydantic_ai.thread_store import can_use_thread

    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    model_service = model_service_access_from_headers(request.headers)
    if model_service is None:
        return _model_service_unavailable_response()
    thread = await _get_copilot_v2_thread_store(request).get_thread(thread_id)
    if thread is None or not can_use_thread(
        thread, caller_id, _copilot_v2_agent_id(request)
    ):
        return _thread_not_found_response()
    return thread, model_service


def _bad_gateway_response(message: str) -> HTTPResponse:
    """Build a 502 with `message` as the error and no details."""
    return response.json(
        ApiErrorResponse(error=message, details=None).model_dump(),
        status=HTTPStatus.BAD_GATEWAY,
    )


def _model_service_unavailable_response() -> HTTPResponse:
    """Build the 400 for a request without a relay token or a model service."""
    return _coded_error_response(
        "model_service_unavailable",
        "The builder cannot reach the model service for this request.",
        HTTPStatus.BAD_REQUEST,
    )


async def _deploy_head_response(
    model_service: "ModelServiceAccess",
    workspace: Workspace,
    lease_holder: Optional[str],
) -> HTTPResponse:
    """Deploy HEAD of ``workspace``'s branch and build a deploy route's response."""
    from rasa.builder.copilot.deployment import (
        CopilotDeployer,
        CopilotDeployError,
        NothingToDeployError,
    )

    commit_sha = await workspace.git_service.get_current_commit_sha()
    deployer = CopilotDeployer(model_service, workspace.agent_id)
    try:
        deployment = await deployer.deploy_commit(
            workspace.project_generator, commit_sha, lease_holder
        )
    except NothingToDeployError as exc:
        return _coded_error_response("nothing_to_deploy", str(exc), HTTPStatus.CONFLICT)
    except CopilotDeployError as exc:
        return _bad_gateway_response(str(exc))
    return response.json(
        deployment.payload(workspace.branch), status=HTTPStatus.ACCEPTED
    )


_DEPLOY_BAD_GATEWAY_DOC = (
    "The model service refused the training, could not be reached or did not "
    "answer in time. After a timeout the deployment may still start."
)


@bp.route("/copilot/v2/threads/<thread_id>/deployment", methods=["POST"])
@openapi.summary("Deploy a Copilot v2 thread's branch")
@openapi.description(
    "Ask the model service to train and deploy HEAD of the thread's branch, "
    "leased by the thread's session. The lease moves off the session's older "
    "deployment, which stops once no session leases it. "
    f"{_THREAD_DEPLOYMENT_HEADERS_DOC}"
)
@openapi.tag("copilot")
@_AGENT_ID_HEADER
@openapi.response(
    202,
    {"application/json": {str: Any}},
    description=(
        "The training started: `deploymentId`, `commitSha` and `branch`. "
        "Follow it with the model service's `GET /training/<deploymentId>`."
    ),
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        f"{_MISSING_USER_ID_DOC} Also `model_service_unavailable` without a "
        "relay token or a `MODEL_SERVICE_URL`."
    ),
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="No such thread of this user and agent.",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "The thread's branch was discarded (`thread_closed`), or has no commit "
        "yet (`nothing_to_deploy`)."
    ),
)
@openapi.response(
    502,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=_DEPLOY_BAD_GATEWAY_DOC,
)
async def copilot_v2_deploy_thread(request: Request, thread_id: str) -> HTTPResponse:
    """Deploy HEAD of the thread's branch, leased by the thread's session."""
    from rasa.builder.copilot.deployment import copilot_lease_holder

    found = await _deployable_thread(request, thread_id)
    if isinstance(found, HTTPResponse):
        return found
    thread, model_service = found
    if thread.closed_at is not None:
        return _thread_closed_response()
    workspace = request.app.ctx.workspace_manager.get_or_create(
        thread.agent_id, thread.branch
    )
    return await _deploy_head_response(
        model_service, workspace, copilot_lease_holder(thread.id)
    )


@bp.route("/copilot/v2/threads/<thread_id>/deployment", methods=["DELETE"])
@openapi.summary("Release a Copilot v2 thread's deployments")
@openapi.description(
    "Release every lease the thread's session holds, for a session the user "
    "closed. The model service stops each deployment no session leases any "
    f"more. Works on a closed thread too. {_THREAD_DEPLOYMENT_HEADERS_DOC}"
)
@openapi.tag("copilot")
@_AGENT_ID_HEADER
@openapi.response(204, None, description="The session holds no lease any more.")
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        f"{_MISSING_USER_ID_DOC} Also `model_service_unavailable` without a "
        "relay token or a `MODEL_SERVICE_URL`."
    ),
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="No such thread of this user and agent.",
)
@openapi.response(
    502,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The model service failed or could not be reached.",
)
async def copilot_v2_release_thread(request: Request, thread_id: str) -> HTTPResponse:
    """Release every lease the thread's session holds."""
    from rasa.builder.copilot import lease_renewal
    from rasa.builder.copilot.deployment import copilot_lease_holder
    from rasa.builder.runtime.errors import RuntimeClientError

    found = await _deployable_thread(request, thread_id)
    if isinstance(found, HTTPResponse):
        return found
    thread, model_service = found
    try:
        await lease_renewal.release_leases(
            model_service, thread.agent_id, copilot_lease_holder(thread.id)
        )
    except RuntimeClientError as exc:
        return _bad_gateway_response(str(exc))
    return response.empty()


@bp.route("/copilot/v2/threads/<thread_id>/stop", methods=["POST"])
@openapi.summary("Stop a running Copilot turn")
@openapi.description(
    "Ask a running turn of the thread to stop. The turn's own stream then "
    "closes any open text and tool calls and ends with a `RUN_FINISHED` whose "
    '`result` is `{"stopped": true}`. Needs `X-User-Id` and `X-Agent-Id`: '
    "only the user and agent that started the turn may stop it."
)
@openapi.tag("copilot")
@_AGENT_ID_HEADER
@openapi.parameter(
    HEADER_USER_ID,
    description=_USER_ID_HEADER_DOC,
    _in="header",
    required=True,
    schema=str,
)
@openapi.body(
    {"application/json": {str: Any}},
    description="`runId` of the turn to stop (`run_id` is accepted too).",
    required=True,
)
@openapi.response(202, None, description="The turn was asked to stop.")
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=f"{_MISSING_USER_ID_DOC} Also `invalid_request` without a `runId`.",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "`run_not_running`: no turn of this user and agent with that id can "
        "be stopped on the thread. It may be unknown, someone else's, or past "
        "the point where it can stop, like its end-of-run hook."
    ),
)
async def copilot_stop_run(request: Request, thread_id: str) -> HTTPResponse:
    """Signal a running Copilot turn to stop."""
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    agent_id = _copilot_v2_agent_id(request)
    payload = _copilot_v2_payload(request)
    run_id = payload.get("runId", payload.get("run_id"))
    if not isinstance(run_id, str) or not run_id:
        return _coded_error_response(
            "invalid_request", "Missing runId.", HTTPStatus.BAD_REQUEST
        )
    registry = copilot_run_registry_for_app(request.app)
    if not registry.request_stop(thread_id, run_id, caller_id, agent_id):
        return _coded_error_response(
            "run_not_running",
            "No running turn with this id.",
            HTTPStatus.NOT_FOUND,
        )
    return response.empty(status=HTTPStatus.ACCEPTED)


@bp.route("/copilot/v2/models", methods=["GET"])
@openapi.summary("Copilot v2 model menu")
@openapi.description(
    "Return the models the Copilot v2 picker may offer, so the frontend renders "
    "its menu from the backend registry instead of a hardcoded copy."
)
@openapi.tag("copilot")
@openapi.response(
    200,
    {"application/json": {str: Any}},
    description=(
        "JSON object with `models`: a list of `{id, label, provider, "
        "supportsReasoning, default, available, unavailableReason}` in menu order."
    ),
)
@openapi.response(
    503,
    {"application/json": {str: Any}},
    description="Copilot v2 disabled (kill-switch). Frontend should fall back to v1.",
)
async def copilot_v2_models(request: Request) -> HTTPResponse:
    """Return the Copilot v2 model-picker menu."""
    # Import locally: the pydantic-ai extra is optional, so keep it out of
    # this module's import-time dependencies (mirrors the SSE endpoint).
    from rasa.builder.copilot.pydantic_ai.config import PydanticAIConfig
    from rasa.builder.copilot.pydantic_ai.model_registry import list_models

    return response.json({"models": list_models(PydanticAIConfig().model_name)})


def job_runner_for_app(app: Sanic) -> JobRunner:
    """Return the app's job runner, creating it with its job kinds on first use.

    Shares the Copilot history SQLite file (its own tables) and is cached on
    ``app.ctx`` like ``_get_agent_plan_store``.
    """
    runner = getattr(app.ctx, "job_runner", None)
    if runner is None:
        runner = open_job_runner()
        for job_kind in _mode_job_kinds(app):
            runner.register(job_kind)
        app.ctx.job_runner = runner
    return runner


def agent_sync_registry_for_app(app: Sanic) -> AgentSyncRegistry:
    """Return the app's registry of background pushes, made on first use."""
    registry = getattr(app.ctx, "agent_sync_registry", None)
    if registry is None:
        registry = AgentSyncRegistry()
        app.ctx.agent_sync_registry = registry
    return registry


@bp.signal(Event.HTTP_HANDLER_AFTER, exclusive=False)
async def request_agent_sync(request: Request) -> None:
    """Ask for a background push once a write call's handler has returned.

    Sanic dispatches this after the handler, which for a streamed Copilot
    turn is after the turn's commit. A failure here must not fail the call.
    """
    try:
        request_sync_after_write(request, agent_sync_registry_for_app(request.app))
    except InvalidAgentIdError:
        return
    except Exception as exc:
        capture_exception_with_context(exc, "bot_builder_service.agent_sync.failed")


def copilot_run_registry_for_app(app: Sanic) -> "CopilotRunRegistry":
    """Return the app's registry of running Copilot turns, made on first use.

    Cached on ``app.ctx`` like ``job_runner_for_app``. The chat route registers
    each turn in it and the stop route signals them through it.
    """
    from rasa.builder.copilot.pydantic_ai.run_registry import CopilotRunRegistry

    registry = getattr(app.ctx, "copilot_run_registry", None)
    if registry is None:
        registry = CopilotRunRegistry()
        app.ctx.copilot_run_registry = registry
    return registry


def _mode_job_kinds(app: Sanic) -> list[JobKind]:
    """Return the modes' job kinds, or none without the ``copilot-v2`` extra.

    The runner also serves routes outside Copilot, so it must start without
    the extra. A restart then only interrupts the modes' jobs.
    """
    try:
        from rasa.builder.copilot.modes.registry import mode_job_kinds
    except ImportError:
        structlogger.warning("bot_builder_service.mode_job_kinds_unavailable")
        return []
    return mode_job_kinds(_agent_plan_store_for_app(app), app.ctx.workspace_manager)


def copilot_v2_runtime_for_app(app: Sanic) -> "PydanticAICopilot":
    """Return the app's Copilot v2 runtime, wiring the modes on first use.

    Each mode's capability also handles the mode's clicks. Cached on
    ``app.ctx`` like ``job_runner_for_app``, which registers the modes' jobs.
    The local import needs the ``copilot-v2`` extra, which the chat route checks
    before it gets here.
    """
    from rasa.builder.copilot.modes.registry import mode_capabilities
    from rasa.builder.copilot.pydantic_ai.agent import PydanticAICopilot

    runtime = getattr(app.ctx, "pydantic_ai_runtime", None)
    if runtime is None:
        capabilities = mode_capabilities(
            _agent_plan_store_for_app(app),
            job_runner_for_app(app),
            app.ctx.workspace_manager,
        )
        runtime = PydanticAICopilot(
            thread_store=_copilot_v2_thread_store_for_app(app),
            capabilities=capabilities,
            action_handlers=capabilities,
        )
        app.ctx.pydantic_ai_runtime = runtime
    return runtime


def _agent_plan_store_for_app(app: Sanic) -> "SQLitePlanStore":
    """Return the app's agent plan store, creating it on first use.

    Shares the Copilot history SQLite file (its own tables) and is cached on
    ``app.ctx`` like ``_get_copilot_v2_thread_store``.
    """
    from rasa.builder.copilot.modes.plan.store import open_agent_plan_store

    store = getattr(app.ctx, "agent_plan_store", None)
    if store is None:
        store = open_agent_plan_store()
        app.ctx.agent_plan_store = store
    return store


def _get_agent_plan_store(request: Request) -> "SQLitePlanStore":
    return _agent_plan_store_for_app(request.app)


async def _get_agent_plan(request: Request, plan_id: str) -> "AgentPlanRecord | None":
    """Return the plan if this agent owns it and this user owns its thread."""
    record = await _get_agent_plan_store(request).get_plan(plan_id)
    if record is None or record.agent_id != get_agent_id(request):
        return None
    if record.thread_id is None or not await _caller_owns_thread(
        request, record.thread_id
    ):
        structlogger.info(
            "bot_builder_service.agent_plan.thread_owner_denied",
            plan_id=plan_id,
            thread_id=record.thread_id,
            user_id=_copilot_v2_caller_id(request),
        )
        return None
    return record


async def _caller_thread_ids(request: Request) -> set[str]:
    """Return the ids of the threads owned by the caller's `X-User-Id`."""
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return set()
    threads = await _get_copilot_v2_thread_store(request).list_threads(
        caller_id, _copilot_v2_agent_id(request)
    )
    return {thread.id for thread in threads}


async def _caller_owns_thread(request: Request, thread_id: str) -> bool:
    from rasa.builder.copilot.pydantic_ai.thread_store import can_use_thread

    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return False
    thread = await _get_copilot_v2_thread_store(request).get_thread(thread_id)
    return thread is not None and can_use_thread(
        thread, caller_id, _copilot_v2_agent_id(request)
    )


@bp.route("/agent-plans", methods=["GET"])
@openapi.summary("List agent build plans")
@openapi.description("Return non-discarded agent build plans, newest first.")
@openapi.tag("agent-plan")
@_AGENT_ID_HEADER
async def list_agent_plans(request: Request) -> HTTPResponse:
    """List non-discarded agent build plans, newest updated first."""
    records = await _get_agent_plan_store(request).list_plans(get_agent_id(request))
    own_thread_ids = await _caller_thread_ids(request)
    records = [record for record in records if record.thread_id in own_thread_ids]
    return response.json(
        {
            "plans": [
                {
                    "planId": record.plan_id,
                    "status": record.status.value,
                    "revision": record.latest_revision.revision,
                    "updatedAt": record.updated_at.isoformat(),
                    "name": record.latest_revision.plan.name,
                    "summary": record.latest_revision.plan.persona_summary,
                }
                for record in records
            ]
        }
    )


@bp.route("/agent-plans/<plan_id>", methods=["GET"])
@openapi.summary("Get an agent build plan")
@openapi.description("Return the full record, including the latest plan revision.")
@openapi.tag("agent-plan")
@_AGENT_ID_HEADER
async def get_agent_plan(request: Request, plan_id: str) -> HTTPResponse:
    """Return one agent build plan record, 404 when missing or discarded."""
    record = await _get_agent_plan(request, plan_id)
    if record is None or record.status == PlanStatus.DISCARDED:
        return response.json({"error": "not_found"}, status=404)
    return response.json(
        {
            "planId": record.plan_id,
            "status": record.status.value,
            "prompt": record.prompt,
            "revision": record.latest_revision.revision,
            "plan": record.latest_revision.plan.model_dump(mode="json"),
            "jobId": record.job_id,
            "threadId": record.thread_id,
            "kind": NEW_AGENT_PLAN_KIND,
            "createdAt": record.created_at.isoformat(),
            "updatedAt": record.updated_at.isoformat(),
        }
    )


def _job_running_response() -> HTTPResponse:
    return response.json(
        {
            "error": "job_running",
            "message": "Another job is running for this agent.",
        },
        status=409,
    )


@bp.route("/agent-state", methods=["GET"])
@openapi.summary("Get the agent's state for the caller")
@openapi.description(
    "Tells Studio on page load whether the agent is empty, which job runs, "
    "which of the caller's plans are open, and the caller's plan thread."
)
@openapi.tag("agent-plan")
@_AGENT_ID_HEADER
@openapi.parameter(
    HEADER_USER_ID,
    description=_USER_ID_HEADER_DOC,
    _in="header",
    required=True,
    schema=str,
)
@openapi.response(200, {"application/json": model_to_schema(AgentStateResponse)})
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=_MISSING_USER_ID_DOC,
)
async def agent_state(request: Request) -> HTTPResponse:
    """Return the agent's state as the caller sees it."""
    caller_id = _copilot_v2_caller_id(request)
    if caller_id is None:
        return _missing_user_id_response()
    main = resolve_main_workspace(request)
    empty, active_job, open_plans, plan_thread_id = await asyncio.gather(
        asyncio.to_thread(is_agent_empty, main),
        _active_job(request, main.agent_id),
        _open_plans(request, main.agent_id),
        _get_agent_plan_store(request).get_plan_thread(main.agent_id, caller_id),
    )
    state = AgentStateResponse(
        empty=empty,
        active_job=active_job,
        open_plans=open_plans,
        plan_thread_id=plan_thread_id,
    )
    return response.json(state.model_dump(mode="json"))


async def _open_plans(request: Request, agent_id: str) -> list[OpenPlan]:
    """Return the agent's `draft` and `failed` plans in the caller's threads."""
    own_thread_ids = await _caller_thread_ids(request)
    return [
        OpenPlan(
            id=record.plan_id,
            status=record.status,
            thread_id=record.thread_id,
        )
        for record in await _get_agent_plan_store(request).list_plans(agent_id)
        if record.thread_id in own_thread_ids and record.status in OPEN_PLAN_STATUSES
    ]


async def _is_agent_empty_for_chat(request: Request) -> bool:
    """Return whether the agent is empty, counting a broken repository as not empty.

    A chat run must not fail on the check: without plan mode it runs as today.
    """
    main = resolve_main_workspace(request)
    try:
        return await asyncio.to_thread(is_agent_empty, main)
    except (subprocess.CalledProcessError, OSError) as exc:
        structlogger.warning(
            "bot_builder_service.copilot_v2.agent_state_unknown",
            agent_id=main.agent_id,
            error_type=type(exc).__name__,
        )
        return False


async def _active_job(request: Request, agent_id: str) -> Optional[ActiveJob]:
    """Return the running job; its plan and thread only for the thread's owner.

    The job of the branch named in `X-Branch` comes first, such as an
    evaluation there, then the job on `main`, such as a build.
    """
    runner = job_runner_for_app(request.app)
    branch = request.headers.get(HEADER_BRANCH) or DEFAULT_BRANCH
    job = await runner.active_job((agent_id, branch))
    if job is None and branch != DEFAULT_BRANCH:
        job = await runner.active_job(main_workspace_key(agent_id))
    if job is None:
        return None
    owns_thread = job.thread_id is not None and await _caller_owns_thread(
        request, job.thread_id
    )
    return ActiveJob(
        id=job.id,
        kind=job.kind,
        branch=job.branch,
        last_seq=await runner.last_seq(job.id),
        plan_id=job.payload.get("plan_id") if owns_thread else None,
        thread_id=job.thread_id if owns_thread else None,
    )


@bp.route("/copilot/internal_message_templates/<template_name>", methods=["GET"])
@openapi.summary("Get templated response for copilot internal message")
@openapi.description(
    "Returns the templated response text for a given template name from the "
    "copilot internal message formatter. This endpoint provides access to the "
    "predefined templates used for formatting internal system messages."
)
@openapi.tag("copilot")
@openapi.parameter(
    "template_name",
    str,
    location="path",
    description=(
        "The template name to get the template for."
        "(e.g., 'training_error_log_analysis', 'e2e_testing_error_log_analysis')",
    ),
)
@openapi.response(
    200,
    {"application/json": {"template": str, "template_name": str}},
    description="Successfully retrieved the template for the given template name",
    example={
        "template": "The assistant training failed. Your task is ...",
        "template_name": "training_error_log_analysis",
    },
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Template not found for the given template name",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def get_copilot_internal_message_template(
    request: Request, template_name: str
) -> HTTPResponse:
    """Get templated response for copilot internal message formatter."""
    try:
        # Try to get the template for the given template name
        template = copilot_internal_message_templates().get(template_name)
        structlogger.info(
            "bot_builder_service.get_copilot_internal_message_template.template_found",
            template_name=template_name,
            template=template,
        )

        if template is None:
            structlogger.warning(
                "bot_builder_service.get_copilot_internal_message_template.not_found",
                template_name=template_name,
            )
            return response.json(
                ApiErrorResponse(
                    error="Template not found", details={"template_name": template_name}
                ).model_dump(),
                status=404,
            )

        return response.json({"template": template, "template_name": template_name})

    except Exception as e:
        structlogger.error(
            "bot_builder_service.get_copilot_internal_message_template.error",
            error=str(e),
            template_name=template_name,
        )
        return response.json(
            ApiErrorResponse(
                error="Internal server error", details={"template_name": template_name}
            ).model_dump(),
            status=500,
        )


@bp.route("/branches", methods=["GET"])
@openapi.summary("List the agent's branches")
@openapi.description(
    "Returns every branch of the agent's repository with its head commit, how "
    "far it is ahead of and behind `main`, and whether it has a checkout."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(BranchListResponse)},
    description="Branches listed successfully",
)
async def handle_list_branches(request: Request) -> HTTPResponse:
    """List the branches of the requesting agent."""
    main = resolve_main_workspace(request)
    branches = await list_branches(main, request.app.ctx.workspace_manager.root)
    return response.json(BranchListResponse(branches=branches).model_dump())


@bp.route("/versions", methods=["GET"])
@openapi.summary("List the agent's versions")
@openapi.description(
    "Returns the agent's published versions, newest first. Each version is a "
    "numbered tag on `main`."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(VersionListResponse)},
    description="Versions listed successfully",
)
async def handle_list_versions(request: Request) -> HTTPResponse:
    """List the versions of the requesting agent."""
    main = resolve_main_workspace(request)
    versions = await list_versions(main)
    return response.json(VersionListResponse(versions=versions).model_dump(mode="json"))


@bp.route("/versions/<version:int>/restore", methods=["POST"])
@openapi.summary("Restore an earlier version of the agent")
@openapi.description(
    "Commits the files of the version onto `main` as a new commit and tags it "
    "as the next version. History is kept and branches are left as they are."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(RestoreResult)},
    description="Version restored",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such version",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "A job or git operation is running on `main`, `main` has uncommitted "
        "changes, or `main` already matches the version"
    ),
)
async def handle_restore_version(request: Request, version: int) -> HTTPResponse:
    """Restore an earlier version of the requesting agent onto `main`."""
    main = resolve_main_workspace(request)
    published_by = _copilot_v2_caller_id(request)
    runner = job_runner_for_app(request.app)
    try:
        async with runner.claim_workspace((main.agent_id, DEFAULT_BRANCH)):
            async with main.git_service.git_operation():
                result = await restore_version_unlocked(
                    main, version, published_by, _studio_user(request)
                )
    except JobRunningError:
        return _job_running_response()
    except (VersionRestoreError, GitOperationInProgressError) as exc:
        status = (
            HTTPStatus.NOT_FOUND
            if getattr(exc, "code", None) == VERSION_NOT_FOUND
            else HTTPStatus.CONFLICT
        )
        return _branch_error_response("Could not restore version", exc, status)
    return response.json(result.model_dump())


@bp.route("/branches", methods=["POST"])
@openapi.summary("Create a branch of the agent")
@openapi.description(
    "Creates a branch from the head of `main`, or from `from_ref` (a branch "
    "name or commit SHA). The branch gets a checkout the first time a request "
    "names it in the `X-Branch` header."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(CreateBranchRequest)},
    description="Name of the branch and where it starts.",
    required=True,
)
@openapi.response(
    201,
    {"application/json": model_to_schema(BranchListResponse)},
    description="Branch created; the response lists all branches",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid branch name",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="`from_ref` names no branch or commit of the agent",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The branch exists already, or another git operation is running",
)
async def handle_create_branch(request: Request) -> HTTPResponse:
    """Create a branch of the requesting agent."""
    main = resolve_main_workspace(request)
    try:
        payload = CreateBranchRequest(**(request.json or {}))
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"message": str(exc)}
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )

    try:
        await create_branch(main, payload.name, payload.from_ref)
    except InvalidBranchNameError as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR,
                details={"field": "name", "message": str(exc)},
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )
    except (BranchAlreadyExistsError, GitOperationInProgressError) as exc:
        return response.json(
            ApiErrorResponse(
                error="Could not create branch", details={"message": str(exc)}
            ).model_dump(),
            status=HTTPStatus.CONFLICT,
        )

    branches = await list_branches(main, request.app.ctx.workspace_manager.root)
    return response.json(
        BranchListResponse(branches=branches).model_dump(), status=HTTPStatus.CREATED
    )


def _branch_error_response(
    error: str, exc: Exception, status: int = HTTPStatus.CONFLICT
) -> HTTPResponse:
    details = (
        {"code": exc.code, "message": str(exc)}
        if isinstance(exc, BranchOperationError)
        else {"message": str(exc)}
    )
    return response.json(
        ApiErrorResponse(error=error, details=details).model_dump(),
        status=status,
    )


@asynccontextmanager
async def _held_for_branch_removal(
    request: Request, main: Workspace, name: str, also_main: bool
) -> AsyncIterator[Optional[Workspace]]:
    """Claim and lock what publishing or discarding a branch touches.

    Waits for a push of the agent first: a push holds no git lock, and would
    otherwise lose the checkout it runs in.

    Yields:
        The branch's checkout, or `None` if it has none.
    """
    validate_branch_name(name)
    if name == DEFAULT_BRANCH:
        raise InvalidBranchNameError(
            f"'{DEFAULT_BRANCH}' cannot be published or discarded."
        )
    manager = request.app.ctx.workspace_manager
    runner = job_runner_for_app(request.app)
    sync = agent_sync_registry_for_app(request.app).for_agent(
        main.agent_id, main.git_service
    )
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(sync.lock)
        await stack.enter_async_context(runner.claim_workspace((main.agent_id, name)))
        if also_main:
            await stack.enter_async_context(
                runner.claim_workspace((main.agent_id, DEFAULT_BRANCH))
            )
        await stack.enter_async_context(main.git_service.git_operation())
        checkout = None
        if branch_checkout_path(manager.root, main.agent_id, name).is_dir():
            checkout = manager.get_or_create(main.agent_id, name)
            await stack.enter_async_context(checkout.git_service.git_operation())
        yield checkout


@asynccontextmanager
async def _held_for_branch_update(
    request: Request, main: Workspace, name: str
) -> AsyncIterator[Workspace]:
    """Claim and lock the checkout of a branch, and nothing else."""
    validate_branch_name(name)
    if name == DEFAULT_BRANCH:
        raise InvalidBranchNameError(f"'{DEFAULT_BRANCH}' cannot be updated.")
    runner = job_runner_for_app(request.app)
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(runner.claim_workspace((main.agent_id, name)))
        checkout = request.app.ctx.workspace_manager.get_or_create(main.agent_id, name)
        await stack.enter_async_context(checkout.git_service.git_operation())
        yield checkout


@bp.route("/branches/<name:path>/publish", methods=["POST"])
@openapi.summary("Publish a branch of the agent")
@openapi.description(
    "Merges the branch into `main`, tags the merge as the next version, and "
    "deletes the branch and its checkout. Its Copilot threads move to `main`. "
    "The name may contain `/`; send it percent-encoded."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(PublishBranchRequest)},
    description="Optional comment stored on the new version.",
    required=False,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(PublishResult)},
    description="Branch published",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid branch name, or `main`",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such branch",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "A job or git operation is running, `main` has uncommitted changes, "
        "the branch is out of date, or it has nothing to publish"
    ),
)
async def handle_publish_branch(request: Request, name: str) -> HTTPResponse:
    """Publish a branch of the requesting agent as a new version."""
    name = unquote(name)
    main = resolve_main_workspace(request)
    published_by = _copilot_v2_caller_id(request)
    try:
        payload = PublishBranchRequest(**(request.json or {}))
    except Exception as exc:
        return response.json(
            ApiErrorResponse(
                error=INVALID_REQUEST_ERROR, details={"message": str(exc)}
            ).model_dump(),
            status=HTTPStatus.BAD_REQUEST,
        )
    try:
        async with _held_for_branch_removal(request, main, name, True) as checkout:
            result = await publish_branch(
                main,
                checkout,
                name,
                payload.comment,
                published_by,
                _studio_user(request),
            )
    except JobRunningError:
        return _job_running_response()
    except (BranchPublishError, GitOperationInProgressError) as exc:
        return _branch_error_response("Could not publish branch", exc)
    except InvalidBranchNameError as exc:
        return _invalid_branch_name_response(exc)

    request.app.ctx.workspace_manager.forget(main.agent_id, name)
    await _get_copilot_v2_thread_store(request).move_branch_threads(
        main.agent_id, name, DEFAULT_BRANCH
    )
    return response.json(result.model_dump())


@bp.route("/branches/<name:path>/update", methods=["POST"])
@openapi.summary("Update a branch of the agent from main")
@openapi.description(
    "Merge main into the branch. Where both changed the same part, the "
    "branch's version is kept; `kept_from_branch` lists those files. "
    "The name may contain `/`; send it percent-encoded."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(UpdateBranchResult)},
    description="Branch updated, or already up to date",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid branch name, or `main`",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such branch",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "A job or git operation is running on the branch, it has uncommitted "
        "changes, or the update could not be completed"
    ),
)
async def handle_update_branch(request: Request, name: str) -> HTTPResponse:
    """Update a branch of the requesting agent from `main`."""
    name = unquote(name)
    main = resolve_main_workspace(request)
    try:
        async with _held_for_branch_update(request, main, name) as checkout:
            result = await update_branch_from_main(
                checkout, name, _studio_user(request)
            )
    except JobRunningError:
        return _job_running_response()
    except (BranchUpdateError, GitOperationInProgressError) as exc:
        return _branch_error_response("Could not update branch", exc)
    except InvalidBranchNameError as exc:
        return _invalid_branch_name_response(exc)
    return response.json(result.model_dump())


@bp.route("/branches/<name:path>/changes", methods=["GET"])
@openapi.summary("List the files a branch changed")
@openapi.description(
    "Lists the files the branch added, changed and removed since it left "
    "`main`. The name may contain `/`; send it percent-encoded."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(BranchChanges)},
    description="The branch's changes",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid branch name, or `main`",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such branch",
)
async def handle_branch_changes(request: Request, name: str) -> HTTPResponse:
    """List the files a branch of the requesting agent changed."""
    name = unquote(name)
    main = resolve_main_workspace(request)
    try:
        changes = await branch_changes(main, name)
    except InvalidBranchNameError as exc:
        return _invalid_branch_name_response(exc)
    return response.json(changes.model_dump())


@bp.route("/branches/<name:path>/deployment", methods=["POST"])
@openapi.summary("Deploy a branch of the agent")
@openapi.description(
    "Ask the model service to train and deploy HEAD of the branch, for a "
    "branch no Copilot session works on. No session leases the deployment. "
    "Needs `X-Model-Service-Authorization`. The name may contain `/`; send it "
    "percent-encoded."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    202,
    {"application/json": {str: Any}},
    description=(
        "The training started: `deploymentId`, `commitSha` and `branch`. "
        "Follow it with the model service's `GET /training/<deploymentId>`."
    ),
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid branch name, or `model_service_unavailable`.",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such branch",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The branch has no commit yet (`nothing_to_deploy`).",
)
@openapi.response(
    502,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=_DEPLOY_BAD_GATEWAY_DOC,
)
async def handle_deploy_branch(request: Request, name: str) -> HTTPResponse:
    """Deploy HEAD of a branch of the requesting agent, with no lease."""
    from rasa.builder.copilot.deployment import model_service_access_from_headers

    name = unquote(name)
    model_service = model_service_access_from_headers(request.headers)
    if model_service is None:
        return _model_service_unavailable_response()
    main = resolve_main_workspace(request)
    try:
        workspace = request.app.ctx.workspace_manager.get_or_create(main.agent_id, name)
    except InvalidBranchNameError as exc:
        return _invalid_branch_name_response(exc)
    return await _deploy_head_response(model_service, workspace, None)


@bp.route("/branches/<name:path>", methods=["DELETE"])
@openapi.summary("Discard a branch of the agent")
@openapi.description(
    "Deletes the branch and its checkout without merging it, and closes its "
    "Copilot threads. The name may contain `/`; send it percent-encoded."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(204, description="Branch discarded")
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid branch name, or `main`",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such branch",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="A job or git operation is running on the branch",
)
async def handle_discard_branch(request: Request, name: str) -> HTTPResponse:
    """Discard a branch of the requesting agent."""
    name = unquote(name)
    main = resolve_main_workspace(request)
    try:
        async with _held_for_branch_removal(request, main, name, False) as checkout:
            await discard_branch(main, name, checkout)
    except JobRunningError:
        return _job_running_response()
    except GitOperationInProgressError as exc:
        return _branch_error_response("Could not discard branch", exc)
    except InvalidBranchNameError as exc:
        return _invalid_branch_name_response(exc)

    request.app.ctx.workspace_manager.forget(main.agent_id, name)
    await _get_copilot_v2_thread_store(request).close_branch_threads(
        main.agent_id, name
    )
    return response.empty(status=HTTPStatus.NO_CONTENT)


def _invalid_branch_name_response(exc: InvalidBranchNameError) -> HTTPResponse:
    return response.json(
        ApiErrorResponse(
            error=INVALID_REQUEST_ERROR,
            details={"field": "name", "message": str(exc)},
        ).model_dump(),
        status=HTTPStatus.BAD_REQUEST,
    )


@bp.route("/git/status", methods=["GET"])
@openapi.summary("Get Git repository status")
@openapi.description(
    "Returns the current Git repository status including current branch, "
    "uncommitted changes status, and the checkout's last push."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(GitStatusResponse)},
    description="Git status retrieved successfully",
    example={
        "current_branch": "main",
        "uncommitted_changes": False,
        "last_push": {
            "pushed_at": "2026-12-10T12:00:00Z",
            "status": "pushed",
            "branch": "main",
            "commit_sha": "4f2a9c1",
            "error_code": None,
            "error": None,
        },
    },
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_git_status(request: Request) -> HTTPResponse:
    """Handle Git status requests."""
    project_generator = get_project_generator(request)
    try:
        git_service = project_generator.git_service
        current_branch = await git_service.get_current_branch()

        git_status = GitStatusResponse(
            current_branch=current_branch,
            uncommitted_changes=await git_service.has_uncommitted_changes(),
            last_push=await read_last_push(git_service, current_branch),
            unpushed_commits=await count_unpushed_commits(git_service),
        )

        return response.json(git_status.model_dump(mode="json"))
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.git_status.unexpected_error",
            tags={"endpoint": "/api/git/status"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to get Git status",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/git/push", methods=["POST"])
@openapi.summary("Push the agent to its Git repository")
@openapi.description(
    "Pushes with the repository, short-lived credential and commit author that "
    "Studio's proxy sends in `X-Git-Access`: the agent's `main`, with its "
    "history, to the repository's default branch, and the branch named by "
    "`X-Branch` to the remote branch of the same name. A remote with unrelated "
    "commits gets a merge commit authored by the Studio user and co-authored "
    "by Rasa, which says what it changes. A remote that shares "
    "history but has commits the agent lacks is refused. Never force-pushes or "
    "rewrites history. Takes no body."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(GitPushResponse)},
    description="The remote branch holds the agent's files",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent is missing",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="No repository is connected, or the user may not push the agent",
)
@openapi.response(
    409,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Another git operation is in progress, the branch has the "
    "name of the repository's default branch, or the repository has commits "
    "the agent does not have",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="A git command on the agent's own repository failed",
)
@openapi.response(
    502,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Studio could not give access, or the remote could not be "
    "reached or rejected the push",
)
async def handle_git_push(request: Request) -> HTTPResponse:
    """Push the agent's files to the repository Studio has connected to it."""
    agent_id = get_agent_id(request)
    try:
        access = read_git_access(request.headers)
    except GitAccessUnavailable:
        return _bad_gateway_response("Studio could not give access to the repository")
    if access is None:
        return response.json(
            ApiErrorResponse(
                error="No repository is connected, or you may not push this agent",
                details=None,
            ).model_dump(),
            status=HTTPStatus.NOT_FOUND,
        )

    checkout = resolve_workspace(request)
    git_service = checkout.project_generator.git_service
    main = resolve_main_workspace(request)
    main_git_service = main.project_generator.git_service
    sync = agent_sync_registry_for_app(request.app).for_agent(
        main.agent_id, main_git_service
    )
    try:
        async with sync.lock:
            sync.forget_failures()
            result = await push_branch(git_service, main_git_service, access)
    except GitOperationInProgressError as exc:
        return _branch_error_response("Git operation in progress", exc)
    except GitCommandError as exc:
        status = _report_push_failure(agent_id, checkout.branch, access, exc)
        answer = push_failure_answer(exc)
        await record_push_failure(git_service, checkout.branch, answer)
        return _coded_error_response(answer.code, answer.message, status)
    await record_push(git_service, checkout.branch, result)
    return response.json(result.model_dump())


def _report_push_failure(
    agent_id: str, branch: str, access: GitAccess, exc: GitCommandError
) -> HTTPStatus:
    """Log a failed push and return the HTTP status that answers it."""
    # Git's output names the repository, so it goes to the log only.
    if isinstance(exc, GitPartialPushError):
        exc = exc.cause
    if isinstance(
        exc, (GitBranchNameConflictError, GitBranchDivergedError, GitBranchBusyError)
    ):
        return HTTPStatus.CONFLICT
    if isinstance(exc, GitPushError):
        structlogger.warning(
            "bot_builder_service.git_push.rejected",
            agent_id=agent_id,
            branch=branch,
            default_branch=access.branch,
            returncode=exc.returncode,
            failure=exc.failure.value,
            error=str(exc),
        )
        return HTTPStatus.BAD_GATEWAY
    structlogger.error(
        "bot_builder_service.git_push.repository_failed",
        agent_id=agent_id,
        branch=branch,
        returncode=exc.returncode,
        error=str(exc),
    )
    return HTTPStatus.INTERNAL_SERVER_ERROR


def _git_error(
    status: HTTPStatus, error: str, details: Optional[Dict[str, Any]] = None
) -> HTTPResponse:
    return response.json(
        ApiErrorResponse(error=error, details=details).model_dump(), status=status
    )


async def _git_pull_response(
    checkout: Workspace,
    status: GitPullStatus,
    conflict_authors: Optional[List[str]] = None,
    updated: bool = False,
) -> HTTPResponse:
    result = GitPullResponse(
        status=status,
        head=await checkout.git_service.get_current_commit_sha() or None,
        updated=updated,
        conflict_authors=conflict_authors or [],
    )
    log = structlogger.debug if status == GitPullStatus.OK else structlogger.info
    log(
        "bot_builder_service.git_pull",
        agent_id=checkout.agent_id,
        branch=checkout.branch,
        status=status.value,
        head=result.head,
    )
    return response.json(result.model_dump(mode="json"))


@bp.route("/git/pull", methods=["POST"])
@openapi.summary("Pull the agent's branch from its Git repository")
@openapi.description(
    "Merges the remote branch that Studio's proxy names in `X-Git-Access` into "
    "the branch named by `X-Branch`. Every sync outcome is HTTP 200 with a "
    "`status`: `ok`, `conflict` (with `conflict_authors`), `branch_deleted`, "
    "`uncommitted_changes`, `unsafe_content`, `unreachable`, `access_refused`, "
    "`busy` or `agent_id_mismatch`. `head` is the head of the branch after the "
    "pull and comes with every status. `updated` is true only when this pull "
    "moved the branch, so of the clients that pull at the same time, one sees "
    "it. A pull into an empty agent imports the repository and fills a missing "
    "`agent.id` with the `X-Assistant-Id`. The import answers "
    "`agent_id_mismatch` when the repository's `agent.id` is another one, "
    "`unsafe_content` when its `agent.yml` cannot take the id, and does not "
    "run while the agent has another branch."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.body(
    {"application/json": model_to_schema(GitPullRequest)},
    required=False,
)
@openapi.response(
    200,
    {"application/json": model_to_schema(GitPullResponse)},
    description="The outcome of the pull",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description=(
        "The agent, the branch or the body is invalid, or a pull into an empty "
        "agent has no `X-Assistant-Id`"
    ),
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The agent has no such branch",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="The pull failed in the local repository",
)
async def handle_git_pull(request: Request) -> HTTPResponse:
    """Pull the agent's branch from the repository Studio has connected to it."""
    checkout = resolve_workspace(request)
    try:
        body = GitPullRequest.model_validate(request.json or {})
    except ValidationError as exc:
        return _git_error(
            HTTPStatus.BAD_REQUEST,
            INVALID_REQUEST_ERROR,
            {"message": str(exc)},
        )
    local_head = await checkout.git_service.get_current_commit_sha() or None
    try:
        access = read_git_access(request.headers)
    except GitAccessUnavailable:
        return await _git_pull_response(checkout, GitPullStatus.UNREACHABLE)
    if access is None:
        return await _git_pull_response(checkout, GitPullStatus.ACCESS_REFUSED)
    if checkout.branch != DEFAULT_BRANCH and checkout.branch == access.branch:
        return _git_error(
            HTTPStatus.BAD_REQUEST,
            INVALID_REQUEST_ERROR,
            {"header": HEADER_BRANCH},
        )
    try:
        fetched = await fetch_for_pull(
            checkout.git_service,
            access,
            checkout.branch,
            local_head,
            discard=body.discard_local,
        )
        if isinstance(fetched, GitPullStatus):
            return await _git_pull_response(checkout, fetched)
        async with (
            job_runner_for_app(request.app).claim_workspace(
                (checkout.agent_id, checkout.branch)
            ),
            checkout.git_service.git_operation(),
        ):
            assistant_id = get_assistant_id(request)
            if assistant_id is None and await pull_imports(checkout):
                return _git_error(
                    HTTPStatus.BAD_REQUEST,
                    INVALID_REQUEST_ERROR,
                    {"header": HEADER_ASSISTANT_ID},
                )
            head_before = await checkout.git_service.get_current_commit_sha()
            if body.discard_local and body.expected_head:
                merged = await discard_to_remote_head(
                    checkout, fetched, body.expected_head, assistant_id
                )
            else:
                merged = await merge_remote_head(checkout, fetched, assistant_id)
            updated = head_before != await checkout.git_service.get_current_commit_sha()
    except (JobRunningError, GitOperationInProgressError):
        return await _git_pull_response(checkout, GitPullStatus.BUSY)
    except (
        GitPullError,
        GitCommandError,
        ValueError,
        subprocess.CalledProcessError,
    ) as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.git_pull.failed",
            tags={"endpoint": "/api/git/pull"},
        )
        return _git_error(
            HTTPStatus.INTERNAL_SERVER_ERROR, "Pulling from the repository failed"
        )
    return await _git_pull_response(
        checkout, merged.status, merged.conflict_authors, updated
    )


@bp.route("/commits", methods=["GET"])
@openapi.summary("Get commit history")
@openapi.description(
    "Returns the Git commit history for the project repository. "
    "Each commit includes SHA, author, timestamp, and message information."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.parameter(
    "limit",
    description="Maximum number of commits to return (default: 50, max: 100)",
    _in="query",
    required=False,
    schema=int,
)
@openapi.parameter(
    "since",
    description=(
        "Commit SHA (7-40 hex characters). Lists only the non-merge commits that "
        "`since..HEAD` adds, each with `parts`: the agent parts it changed "
        "(`behavior`, `integrations`, `skill:<id>`, `other`)."
    ),
    _in="query",
    required=False,
    schema=str,
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="`since` is not a known commit",
)
@openapi.response(
    200,
    {"application/json": {"commits": list}},
    description="Commit history retrieved successfully",
    example={
        "commits": [
            {
                "sha": "abc123def456",
                "short_sha": "abc123d",
                "author": "user",
                "email": "user@example.com",
                "timestamp": 1640995200,
                "co_authored_by": None,
                "message": "Update files",
            }
        ]
    },
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_get_commits(request: Request) -> HTTPResponse:
    """Handle get commits requests."""
    project_generator = get_project_generator(request)
    since = request.args.get("since")
    if since is not None and not (
        _COMMIT_SHA_PATTERN.fullmatch(since)
        and await project_generator.git_service.is_commit(since)
    ):
        return _git_error(
            HTTPStatus.BAD_REQUEST,
            INVALID_REQUEST_ERROR,
            {"parameter": "since", "message": "Not a known commit."},
        )
    try:
        limit = min(int(request.args.get("limit", 50)), 100)
        git_service = project_generator.git_service
        commits = await git_service.get_commit_history(limit, since=since)
        if since:
            commits = await with_agent_parts(git_service, commits)
        return response.json({"commits": commits})
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_commits.unexpected_error",
            tags={"endpoint": "/api/commits"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to get commit history",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/commits/<commit_sha>/rollback", methods=["POST"])
@openapi.summary("Rollback to commit")
@openapi.description(
    "Rollback the project to a specific commit. This creates a background job "
    "that checks out the specified commit and validates the rolled back files. "
    "Returns immediately with a job ID. Connect to `/job-events/<job_id>` "
    "to receive server-sent events (SSE) for real-time progress tracking.\n\n"
    "**SSE Event Flow** (via `/job-events/<job_id>`):\n"
    "1. `received` - Request received by server\n"
    "2. `rolling_back` - Rolling back to the specified commit\n"
    "3. `rollback_success` - Commit checkout completed\n"
    "4. `validating` - Validating the rolled back files\n"
    "5. `validation_success` - Validation passed\n"
    "6. `done` - Rollback completed\n\n"
    "**Error Events:**\n"
    "- `rollback_error` - Failed to rollback to the commit\n"
    "- `validation_error` - Rolled back files are invalid\n"
    "- `error` - Unexpected error occurred\n\n"
    "**Usage:**\n"
    "1. Send POST request\n"
    "2. The response will be a JSON object `{job_id: ...}`\n"
    "3. Connect to `/job-events/<job_id>` for a server-sent event stream of progress."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(JobCreateResponse)},
    description="Job created. Poll or subscribe to /job-events/<job_id> for progress.",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid commit SHA",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_rollback_to_commit(request: Request, commit_sha: str) -> HTTPResponse:
    """Handle rollback to commit requests."""
    project_generator = get_project_generator(request)
    try:
        # Validate commit SHA format
        if not commit_sha or len(commit_sha) < 7:
            return response.json(
                ApiErrorResponse(
                    error="Invalid commit SHA", details={"commit_sha": commit_sha}
                ).model_dump(),
                status=400,
            )

        job = job_manager.create_job(agent_id=get_agent_id(request))
        request.app.add_task(
            run_rollback_job(
                request.app, project_generator, job, commit_sha, _studio_user(request)
            )
        )
        return response.json(JobCreateResponse(job_id=job.id).model_dump(), status=200)
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.rollback_to_commit.unexpected_error",
            tags={"endpoint": "/api/commits/<commit_sha>/rollback"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to create rollback job",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


@bp.route("/commits/<commit_sha>/diff-with-contents", methods=["GET"])
@openapi.summary("Get commit diff with contents")
@openapi.description(
    "Returns all original and modified file contents for a specific commit. "
    "Binary files are included with `content_original` and `content_modified` "
    "as `null`. Renamed files include `path_original` and `path_modified`."
)
@openapi.tag("git")
@_AGENT_ID_HEADER
@openapi.response(
    200,
    {"application/json": model_to_schema(CommitDiffWithContentsResponse)},
    description="Commit diff with contents retrieved successfully",
)
@openapi.response(
    400,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Invalid commit SHA",
)
@openapi.response(
    404,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Commit not found",
)
@openapi.response(
    500,
    {"application/json": model_to_schema(ApiErrorResponse)},
    description="Internal server error",
)
@openapi.parameter(
    HEADER_USER_ID,
    description=(
        "Optional user id to associate requests (e.g., for telemetry/guardrails)."
    ),
    _in="header",
    required=False,
    schema=str,
)
async def handle_get_commit_diff_with_contents(
    request: Request, commit_sha: str
) -> HTTPResponse:
    """Handle get commit diff with contents requests."""
    project_generator = get_project_generator(request)
    try:
        # Validate commit SHA format
        if not commit_sha or len(commit_sha) < 7:
            return response.json(
                ApiErrorResponse(
                    error="Invalid commit SHA", details={"commit_sha": commit_sha}
                ).model_dump(),
                status=400,
            )

        diff_data = await project_generator.git_service.get_commit_diff_with_contents(
            commit_sha
        )
        return response.json(diff_data.model_dump())
    except CommitNotFoundError as exc:
        return response.json(
            ApiErrorResponse(
                error="Commit not found",
                details={"error": str(exc), "commit_sha": commit_sha},
            ).model_dump(),
            status=HTTPStatus.NOT_FOUND,
        )
    except Exception as exc:
        capture_exception_with_context(
            exc,
            "bot_builder_service.get_commit_diff_with_contents.unexpected_error",
            tags={"endpoint": "/api/commits/<commit_sha>/diff-with-contents"},
        )
        return response.json(
            ApiErrorResponse(
                error="Failed to get commit diff with contents",
                details={"error": str(exc)},
            ).model_dump(),
            status=HTTPStatus.INTERNAL_SERVER_ERROR,
        )


async def _get_sanitized_tracker_context(
    model_service: Optional["ModelServiceAccess"],
    deployment_id: Optional[str],
    session_id: Optional[str],
    user_id: Optional[str],
) -> Optional[TrackerContext]:
    """Load, trim, and guardrail-sanitize the tracker context for one session.

    The conversation is read from the deployment Studio shows, because the
    session id belongs to Studio's preview chat on that deployment. When no
    guardrails checker is configured the context passes through unsanitized
    (v1 parity). A missing session, model service or deployment, and any read
    failure, give ``None``, so the Copilot turn runs without the context.

    Args:
        model_service: The model service and the caller's Studio token, if
            Studio sent them.
        deployment_id: The deployment Studio named for the turn, if any.
        session_id: Studio's preview conversation session id, if any.
        user_id: The hello-rasa user id used by the guardrails check, or
            ``None`` when the request carried no usable ``X-User-Id`` header.

    Returns:
        The (sanitized) tracker context, or ``None`` when unavailable.
    """
    if not session_id or model_service is None or not deployment_id:
        return None
    tracker = await _read_preview_conversation(model_service, deployment_id, session_id)
    tracker_context = TrackerContext.from_tracker(
        tracker, max_turns=COPILOT_ASSISTANT_TRACKER_MAX_TURNS
    )
    if (
        tracker_context is not None
        and llm_service.guardrails_policy_checker is not None
    ):
        tracker_context = await llm_service.guardrails_policy_checker.check_assistant_chat_for_policy_violations(  # noqa: E501
            tracker_context=tracker_context,
            hello_rasa_user_id=user_id,
            hello_rasa_project_id=HELLO_RASA_PROJECT_ID,
            lakera_project_id=LAKERA_ASSISTANT_HISTORY_GUARDRAIL_PROJECT_ID,
        )
    return tracker_context


async def _read_preview_conversation(
    model_service: "ModelServiceAccess", deployment_id: str, session_id: str
) -> Optional[DialogueStateTracker]:
    """Return Studio's preview conversation, or ``None`` when it cannot be read.

    One try within a short budget: the turn waits for this before it starts.
    """
    from rasa.builder.copilot.conversations import read_conversation
    from rasa.builder.runtime.errors import RuntimeClientError

    try:
        async with asyncio.timeout(COPILOT_TRACKER_CONTEXT_TIMEOUT_S):
            return await read_conversation(
                model_service, deployment_id, session_id, retries=False
            )
    except (RuntimeClientError, TimeoutError, ValueError) as exc:
        # The session id and error text can carry user content; log the type.
        structlogger.info(
            "bot_builder_service.copilot_v2.tracker_context_unavailable",
            deployment_id=deployment_id,
            error_type=type(exc).__name__,
        )
        return None
