"""Main MCP server implementation for Rasa Copilot.

This server exposes Rasa-specific tools and resources for external
MCP clients to use via SSE/HTTP.

It follows the FastMCP pattern from the official MCP documentation:
https://modelcontextprotocol.io/docs/develop/build-server
https://gofastmcp.com/servers/tools

This server runs as a webserver alongside the Sanic server. run_server() takes
either a single project_folder or a workspaces_root serving every agent the
builder hosts.
"""

import asyncio
import functools
import os
import re
from contextlib import (
    asynccontextmanager,
    suppress,
)
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, AsyncIterator, Dict, List, Optional

import structlog
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.lowlevel.server import request_ctx
from pydantic import Field
from starlette.requests import Request
from starlette.responses import JSONResponse

from rasa.builder.copilot.constants import RASA_PROJECT_FOLDER_ENV_VAR
from rasa.builder.copilot.mcp_server.constants import (
    DEFAULT_EVAL_PARALLELISM,
    DEFAULT_RASA_SERVER_URL,
    EXPERIMENT_TIMESTAMP_FORMAT,
    INSTRUCTIONS_FILE_PATH,
    MAX_EVAL_PARALLELISM,
    MAX_EVALUATION_STATUS_WAIT_S,
    MAX_SCENARIOS_PER_BATCH,
    MCP_DEFAULT_HOST,
    MCP_DEFAULT_PORT,
    MCP_HTTP_HEALTH_URL_PATTERN,
    MCP_HTTP_URL_PATTERN,
    MCP_META_AGENT_ID,
    MCP_META_BRANCH,
    MCP_META_DEPLOYMENT_ID,
    MCP_TOOL_EVALUATE_AGENT,
    MCP_TOOL_GET_ASSISTANT_LOGS,
    MCP_TOOL_GET_DOMAIN_SCHEMA,
    MCP_TOOL_GET_E2E_SCHEMA,
    MCP_TOOL_GET_EVALUATION_STATUS,
    MCP_TOOL_GET_FLOW,
    MCP_TOOL_GET_FLOW_SCHEMA,
    MCP_TOOL_GET_RESPONSE,
    MCP_TOOL_GET_SLOT,
    MCP_TOOL_LIST_CUSTOM_ACTION_IMPLEMENTATIONS,
    MCP_TOOL_LIST_DEFAULT_ACTIONS,
    MCP_TOOL_LIST_DOMAIN_ACTIONS,
    MCP_TOOL_LIST_FLOWS,
    MCP_TOOL_LIST_RESPONSES,
    MCP_TOOL_LIST_SLOTS,
    MCP_TOOL_TALK_TO_ASSISTANT,
    MCP_TOOL_TRAIN_RASA_ASSISTANT,
    MCP_TOOL_VALIDATE_PROJECT,
    MCP_TOOL_VALIDATE_SCENARIO,
    MCP_TRANSPORT_STDIO,
    MCP_TRANSPORT_STREAMABLE_HTTP,
    MCP_V1_ONLY_TOOL_NAMES,
    REMOTE_EVAL_MAX_PARALLELISM,
    REMOTE_EVAL_MAX_RUN_COUNT,
    REMOTE_EVAL_MAX_SCENARIOS,
    SIMULATOR_MAX_TURNS,
)
from rasa.builder.copilot.mcp_server.models import (
    CustomActionsResponse,
    EvaluateAgentResponse,
    EvaluationStatusResponse,
    GetFlowResponse,
    GetResponseResponse,
    GetSlotResponse,
    ListCustomActionsResponse,
    ListDefaultActionsResponse,
    ListFlowsResponse,
    ListResponsesResponse,
    ListSlotsResponse,
    ScenarioResultSummary,
    ScenarioValidationResponse,
    SchemaResponse,
    SchemaType,
    TalkToAssistantResponse,
    TrainingResponse,
    ValidationResponse,
)
from rasa.builder.telemetry.segment_integration.mcp_tool_instrumentation import (
    instrument_mcp_tools,
)
from rasa.shared.engine_version import CALM_ENGINE_VERSION, MANTLE_ENGINE_VERSION
from rasa.shared.exceptions import RasaException
from rasa.shared.project_structure import has_mantle_project_layout

if TYPE_CHECKING:
    from typing import Awaitable, Callable, Tuple

    from rasa.builder.copilot.mcp_server.tools.artifact_writer import (
        ScenarioSummaryEntry,
    )
    from rasa.builder.copilot.mcp_server.tools.remote_eval import (
        RemoteEvalConnection,
    )

# NO heavy imports at module level - keep startup fast!
# All Rasa imports are lazy-loaded inside tools/resources/prompts

structlogger = structlog.get_logger()

# Project folder path, resolved once at startup by run_server() in
# single-folder mode (`rasa tools run`).
# All MCP tools read this via _get_project_folder().
_project_folder_path: Optional[str] = None

# Workspaces root, set instead of _project_folder_path when the server serves
# every agent the builder hosts; each tool call then names its agent.
_workspaces_root: Optional[Path] = None

# Server-level Rasa server URL, set once at startup by run_server().
# MCP tools use this as the default when the LLM does not provide an override.
_rasa_server_url: Optional[str] = None

_SCENARIO_VALIDATION_FAILED = "Scenario validation failed."
_START_FILE_NOT_WRITTEN = "Could not write batch start file."


def _check_slot_errors(
    initial_slots: dict,
    assertion_slot_names: list,
    assertion_slot_values: dict,
    known_slots: dict,
) -> list:
    """Return validation errors for domain-slot initial_slots and assertions."""
    from rasa.builder.copilot.mcp_server.tools.scenario import (
        check_slot_type_compatibility,
    )

    errors: list = []
    for slot_name, value in initial_slots.items():
        if slot_name not in known_slots:
            errors.append(
                f"Unknown slot '{slot_name}' in initial_slots: "
                f"not defined in the domain."
            )
            continue
        type_error = check_slot_type_compatibility(
            slot_name, value, known_slots[slot_name].type
        )
        if type_error:
            errors.append(type_error)
    for slot_name in assertion_slot_names:
        if slot_name not in known_slots:
            errors.append(
                f"Unknown slot '{slot_name}' in assertions: "
                f"not defined in the domain."
            )
            continue
        value = assertion_slot_values.get(slot_name)
        if value is not None:
            type_error = check_slot_type_compatibility(
                slot_name, value, known_slots[slot_name].type
            )
            if type_error:
                errors.append(type_error)
    return errors


def _check_initial_memory_errors(starting_values: dict, project_folder: str) -> list:
    """Validate Mantle starting memory against the project's ``memory.yml``."""
    import yaml  # type: ignore[import-untyped]

    from rasa.builder.copilot.mcp_server.tools.scenario_initial_setup import (
        check_initial_memory_errors,
        load_project_memory_schema,
    )

    try:
        project_memory = load_project_memory_schema(Path(project_folder))
    except (yaml.YAMLError, ValueError) as exc:
        return [f"Could not read memory.yml: {exc}"]
    return check_initial_memory_errors(starting_values, project_memory)


@asynccontextmanager
async def dummy_progress_reporter(
    ctx: Context, interval_seconds: int = 10
) -> AsyncIterator[None]:
    """Context manager that reports progress periodically to keep MCP alive.

    Use this for long-running operations that don't have built-in progress
    reporting. It continuously increments a progress counter at regular
    intervals until the context exits.

    Args:
        ctx: The MCP context to report progress to
        interval_seconds: How often to report progress (default: 10 seconds)

    Example:
        async with dummy_progress_reporter(ctx):
            await some_long_running_operation()
    """
    cancelled = asyncio.Event()

    async def _report_progress() -> None:
        progress = 0
        while True:
            await asyncio.sleep(interval_seconds)
            if cancelled.is_set():
                return
            progress += 1
            try:
                await ctx.report_progress(progress=progress)
            except Exception:
                pass

    task = asyncio.create_task(_report_progress())
    try:
        yield
    finally:
        cancelled.set()
        task.cancel()
        # Suppress CancelledError from our deliberately cancelled task.
        # External cancellations will still propagate after this finally block.
        with suppress(asyncio.CancelledError):
            await task


# One engine-specific block of INSTRUCTIONS.md, markers included.
_ENGINE_BLOCK_PATTERN = re.compile(
    r"<!-- engine:(?P<engine_version>\w+) -->\n(?P<body>.*?)<!-- /engine -->\n",
    re.DOTALL,
)


def _load_instructions(engine_version: str = CALM_ENGINE_VERSION) -> str:
    """Load the MCP server instructions for one engine.

    INSTRUCTIONS.md marks engine-specific text with `<!-- engine:<version> -->`
    ... `<!-- /engine -->` blocks. Blocks for *engine_version* keep their text
    without the markers; blocks for any other engine are dropped.

    Args:
        engine_version: An engine version from `rasa.shared.engine_version`.

    Returns:
        The instructions text for that engine.
    """
    return _ENGINE_BLOCK_PATTERN.sub(
        lambda block: (
            block["body"] if block["engine_version"] == engine_version else ""
        ),
        INSTRUCTIONS_FILE_PATH.read_text(),
    )


# Initialize FastMCP server with metadata and configuration
_MCP_SERVER_NAME = "rasa-MCP-tools"
mcp = FastMCP(
    name=_MCP_SERVER_NAME,
    instructions=_load_instructions(),
)
instrument_mcp_tools(mcp, mcp_server=_MCP_SERVER_NAME)


@mcp.custom_route("/health", methods=["GET"])  # type: ignore[misc]
async def health_check(request: Request) -> JSONResponse:
    """Health endpoint for the MCP server.

    Available for HTTP transports only. Routes registered via @mcp.custom_route
    are excluded from auth requirements, making this safe to use as a
    lightweight liveness probe.

    Returns:
        JSONResponse with {"status": "ok"}
    """
    return JSONResponse({"status": "ok"})


def adapt_server_for_mantle(project_folder: str) -> None:
    """Remove CALM-v1-only tools and instructions from the server for Mantle.

    Single-folder mode only, called at startup from _set_project_folder. With
    a workspaces root every agent shares this registry, so Copilot v2 filters
    the tools per run instead (see _offers_mcp_tool in
    rasa.builder.copilot.pydantic_ai.agent). Repeat calls are harmless -
    mcp.remove_tool() raises ToolError for an already-removed tool, which is
    suppressed below.

    mcp.remove_tool() both drops the tool from tools/list and makes a direct
    call to it raise a ToolError, so no separate call-time check is needed.
    The Mantle instructions replace the CALM ones before any client connects,
    so no client is told about the removed tools.
    """
    if not has_mantle_project_layout(Path(project_folder).resolve()):
        return

    for tool_name in MCP_V1_ONLY_TOOL_NAMES:
        with suppress(ToolError):
            mcp.remove_tool(tool_name)

    # FastMCP exposes instructions read-only; the low-level server sends this
    # attribute in every initialize response.
    mcp._mcp_server.instructions = _load_instructions(MANTLE_ENGINE_VERSION)

    structlogger.info(
        "mcp_server.server.mantle_tools_hidden",
        event_info="Hid CALM-v1-only tools and instructions for a Mantle project",
        hidden_tool_count=len(MCP_V1_ONLY_TOOL_NAMES),
    )


def _set_project_folder(folder: Optional[str]) -> None:
    """Store the project folder path for use by MCP tools.

    Falls back to the RASA_PROJECT_FOLDER environment variable when *folder*
    is not provided.  Call this once at startup; tools read the stored value
    via _get_project_folder().
    """
    global _project_folder_path
    _project_folder_path = folder or os.getenv(RASA_PROJECT_FOLDER_ENV_VAR)
    if _project_folder_path is not None:
        adapt_server_for_mantle(_project_folder_path)


def _set_workspaces_root(root: str) -> None:
    """Store the workspaces root for use by MCP tools.

    Call this once at startup instead of _set_project_folder() when the
    server serves every agent workspace under *root*. Unlike
    _set_project_folder() it hides no tools, since every agent shares the
    registry.
    """
    global _workspaces_root
    _workspaces_root = Path(root).resolve()


def _current_call_meta() -> Dict[str, Any]:
    """Return the extra `_meta` fields of the tool call in progress, if any."""
    request_context = request_ctx.get(None)
    if request_context is None or request_context.meta is None:
        return {}
    return request_context.meta.model_extra or {}


def _current_call_branch() -> Optional[str]:
    """Return the branch the tool call in progress acts on, `main` if it names none.

    Returns None when `_meta.branch` is not a string. The name is not
    validated further: a call that touches files validates it when it resolves
    the workspace, and a lookup keyed by an unknown branch finds nothing.
    """
    from rasa.builder.workspace import DEFAULT_BRANCH

    branch = _current_call_meta().get(MCP_META_BRANCH, DEFAULT_BRANCH)
    return branch if isinstance(branch, str) else None


def _workspace_folder_for_current_call(root: Path) -> Path:
    """Resolve the project folder for the tool call in progress, under *root*.

    Reads the agent id, and optionally the branch, from the current call's
    request `_meta` (the contextvar set by the MCP server for the duration of
    the call), so each concurrent call resolves its own workspace
    independently. Without a branch the call acts on the agent's `main`
    checkout. The checkout of another branch is created by the builder, never
    here, so it must already exist.

    Raises:
        RasaException: If the call carries no `_meta.agent_id`, the id is not a
            valid agent id, `_meta.branch` is not a valid branch name, or the
            workspace has no folder.
    """
    meta = _current_call_meta()
    agent_id = meta.get(MCP_META_AGENT_ID)
    if not isinstance(agent_id, str) or not agent_id:
        raise RasaException(
            "This MCP server serves several agents, so every tool call "
            f"must name one in _meta.{MCP_META_AGENT_ID}."
        )

    # Lazy import: server.py keeps heavy imports out of module scope.
    from rasa.builder.exceptions import InvalidAgentIdError, InvalidBranchNameError
    from rasa.builder.workspace import (
        DEFAULT_BRANCH,
        validate_agent_id,
        validate_branch_name,
        workspace_folder,
    )

    branch = meta.get(MCP_META_BRANCH, DEFAULT_BRANCH)
    try:
        validate_agent_id(agent_id)
        validate_branch_name(branch if isinstance(branch, str) else "")
    except (InvalidAgentIdError, InvalidBranchNameError) as exc:
        raise RasaException(str(exc)) from exc

    folder = workspace_folder(root, agent_id, branch)
    if not folder.is_dir():
        raise RasaException(f"Agent '{agent_id}' has no workspace.")

    return folder


def _set_rasa_server_url(url: Optional[str]) -> None:
    """Store the Rasa server URL for use by MCP tools.

    Call this once at startup; tools read the stored value via
    _get_rasa_server_url().
    """
    global _rasa_server_url
    _rasa_server_url = url or DEFAULT_RASA_SERVER_URL


def _get_rasa_server_url() -> str:
    """Return the Rasa server URL stored by _set_rasa_server_url."""
    return _rasa_server_url or DEFAULT_RASA_SERVER_URL


def _get_project_folder() -> str:
    """Return the project folder for the tool call in progress.

    In workspaces mode (_set_workspaces_root was called) this resolves the
    calling agent's folder from the current call's _meta, so each call may see
    a different folder. In single-folder mode it returns the folder stored by
    _set_project_folder, the same for every call.

    Returns:
        Project folder path as string

    Raises:
        RasaException: In workspaces mode, if the call names no valid agent or
            that agent has no workspace folder. In single-folder mode, if
            _set_project_folder has not been called or neither the argument
            nor the RASA_PROJECT_FOLDER env var was set.
    """
    if _workspaces_root is not None:
        return str(_workspace_folder_for_current_call(_workspaces_root))

    if _project_folder_path is None:
        raise RasaException(
            "Project folder not configured. Ensure run_server() is called with "
            f"a project_folder argument or the {RASA_PROJECT_FOLDER_ENV_VAR} "
            "environment variable is set before the server starts."
        )

    return _project_folder_path


# ============================================================================
# TOOLS - Functions that can be called by the LLM
# ============================================================================


@mcp.tool(
    name=MCP_TOOL_VALIDATE_PROJECT,
    description="Validate the assistant project configuration and training data",
    annotations={
        "title": "Validate Project",
        "readOnlyHint": True,  # Only validates, doesn't modify
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def validate_project(ctx: Context) -> ValidationResponse:
    """Validate the assistant project configuration and training data.

    Runs comprehensive validation checks on domain, flows, config, and training data.
    This operation can take 60+ seconds for large projects.
    Always run this after making changes before training.
    """
    from rasa.builder.copilot.mcp_server.tools.validation_training import (
        validate_assistant_project,
    )

    await ctx.info("Starting project validation...")
    project_folder = _get_project_folder()

    result = await validate_assistant_project(project_folder)

    await ctx.info("Validation complete")
    return result


@mcp.tool(
    name=MCP_TOOL_VALIDATE_SCENARIO,
    description=("Validate a scenario YAML file for syntax and assertion correctness."),
    annotations={
        "title": "Validate Scenario",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def validate_scenario(
    ctx: Context,
    scenario_path: Annotated[
        str,
        Field(description="Relative path to the scenario YAML file within the project"),
    ],
    domain_folder: Annotated[
        Optional[str],
        Field(
            description=(
                "Folder containing domain YAML files, relative to project root. "
                "Defaults to 'domain'. In CALM projects, used to verify that "
                "slot names in initial_slots are defined in the domain."
            )
        ),
    ] = "domain",
) -> ScenarioValidationResponse:
    """Validate a scenario YAML file for syntax and assertion correctness."""
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        list_project_slots,
    )
    from rasa.builder.copilot.mcp_server.tools.scenario import (
        EvalScenarioError,
        get_assertion_slot_names,
        get_assertion_slot_values,
        load_scenario,
    )
    from rasa.builder.copilot.mcp_server.tools.utils import validate_subfolder_path
    from rasa.utils.io import InvalidPathException

    await ctx.info("Validating scenario...")
    project_folder = _get_project_folder()

    try:
        path = validate_subfolder_path(Path(project_folder).resolve(), scenario_path)
    except InvalidPathException as exc:
        return ScenarioValidationResponse(
            success=False,
            errors=[str(exc)],
            message=_SCENARIO_VALIDATION_FAILED,
        )

    try:
        scenario = load_scenario(path)
    except EvalScenarioError as exc:
        return ScenarioValidationResponse(
            success=False,
            errors=[str(exc)],
            message=_SCENARIO_VALIDATION_FAILED,
        )

    errors: list[str] = []

    is_mantle = has_mantle_project_layout(Path(project_folder).resolve())
    assertion_slot_names = (
        [] if is_mantle else get_assertion_slot_names(scenario.goals.assertions)
    )

    # Mantle (CALM v2) projects have no domain/slots concept, so
    # list_project_slots would legitimately find zero slots and every
    # asserted slot name would be flagged as "unknown" - a false positive.
    # They get the memory.yml check on starting values instead.
    if is_mantle:
        if scenario.setup.starting_values:
            errors.extend(
                _check_initial_memory_errors(
                    scenario.setup.starting_values, project_folder
                )
            )
    elif scenario.setup.starting_values or assertion_slot_names:
        slots_response = await list_project_slots(project_folder, domain_folder)
        if slots_response.success:
            known_slots = {slot.name: slot for slot in slots_response.slots}
            assertion_slot_values = get_assertion_slot_values(scenario.goals.assertions)
            errors.extend(
                _check_slot_errors(
                    scenario.setup.starting_values,
                    assertion_slot_names,
                    assertion_slot_values,
                    known_slots,
                )
            )
        else:
            errors.append(f"Could not load domain slots: {slots_response.error}")

    if errors:
        return ScenarioValidationResponse(
            success=False,
            errors=errors,
            message=_SCENARIO_VALIDATION_FAILED,
        )

    await ctx.info("Scenario validation complete.")
    return ScenarioValidationResponse(
        success=True,
        errors=[],
        message="Scenario is valid.",
    )


@mcp.tool(
    name=MCP_TOOL_TRAIN_RASA_ASSISTANT,
    description="Train the Rasa assistant with the current project configuration",
    annotations={
        "title": "Train Rasa Assistant",
        "readOnlyHint": False,  # Creates model files
        "destructiveHint": False,  # Doesn't overwrite existing models
        "idempotentHint": False,  # Each training may produce different results
        "openWorldHint": False,
    },
    structured_output=True,
)
async def train_rasa_assistant(ctx: Context) -> TrainingResponse:
    """Train the Rasa assistant with the current project configuration.

    This trains a new model using the current domain, flows, and training data.
    Training can take several minutes for large projects.
    Only call this after validation passes successfully.
    """
    from rasa.builder.copilot.mcp_server.tools.validation_training import (
        train_assistant,
    )

    await ctx.info("Starting model training...")
    project_folder = _get_project_folder()

    async with dummy_progress_reporter(ctx):
        result = await train_assistant(project_folder)

    await ctx.info("Training complete")
    return result


@mcp.tool(
    name=MCP_TOOL_GET_ASSISTANT_LOGS,
    description="Get recent log entries from the Rasa assistant for troubleshooting",
    annotations={
        "title": "Assistant Logs",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": False,
    },
)
async def get_assistant_logs() -> str:
    """Get recent assistant logs for debugging and context.

    Provides access to the most recent log entries from the Rasa assistant,
    useful for troubleshooting errors and understanding system behavior.
    """
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        get_assistant_logs as _get_assistant_logs,
    )

    return await _get_assistant_logs()


@mcp.tool(
    name=MCP_TOOL_TALK_TO_ASSISTANT,
    description=(
        "Test the assistant by sending a sequence of messages and verifying responses. "
        "Use this to validate conversation flows work as expected after making changes."
    ),
    annotations={
        "title": "Talk to Assistant",
        "readOnlyHint": False,  # Creates conversation state
        "openWorldHint": False,
        "idempotentHint": False,  # Each call creates a new conversation
    },
    structured_output=True,
)
async def talk_to_assistant(
    ctx: Context,
    messages: Annotated[
        list[str],
        Field(
            description=(
                "List of user messages to send to the assistant in sequence. "
                "Each message will be sent one after another, waiting for the "
                "assistant's response before sending the next."
            ),
            examples=[
                ["Hello", "I want to book a flight", "To New York"],
                ["Hi there", "What can you help me with?"],
            ],
        ),
    ],
    rasa_server_url: Annotated[
        Optional[str],
        Field(
            description=(
                "Base URL of the running Rasa server "
                "(e.g. http://localhost:5005). "
                "Only set this to override the server URL configured at "
                "startup. Leave empty to use the default."
            ),
            default=None,
        ),
    ] = None,
) -> TalkToAssistantResponse:
    """Test the assistant by sending messages and getting the conversation results.

    Sends each message to the trained assistant in order and returns:
    - The assistant's responses to each message
    - The complete tracker context showing conversation state, slots, and flow status

    Use this after training to verify that:
    - The assistant responds correctly to user inputs
    - Flows are triggered as expected
    - Slots are filled properly
    - The conversation follows the intended path

    Returns a structured response with the conversation history and tracker context.
    """
    from rasa.builder.copilot.mcp_server.tools.bot_interaction import (
        talk_to_assistant as _talk_to_assistant,
    )

    if not messages:
        return TalkToAssistantResponse(
            success=False,
            session_id="",
            message_count=0,
            conversation=[],
            tracker_context=None,
            error="No messages provided",
        )

    resolved_url = rasa_server_url or _get_rasa_server_url()

    await ctx.info(f"Starting conversation with {len(messages)} message(s)...")

    async with dummy_progress_reporter(ctx):
        result = await _talk_to_assistant(messages, resolved_url)

    await ctx.info("Conversation completed")
    return result


@mcp.tool(
    name=MCP_TOOL_LIST_CUSTOM_ACTION_IMPLEMENTATIONS,
    description=(
        "List all custom actions in the project. Returns action name, class name, "
        "and file path (relative to project root) for each action. "
        "Use file_path to read the implementation.\n\n"
        "The tool automatically detects the actions folder from endpoints.yml or uses "
        "'actions' as default.\n\nResponse interpretation:\n"
        "- If error is set: Actions folder not found. "
        "Read endpoints.yml or ask user for location.\n"
        "- If count=0 and no error: Actions folder exists, "
        "but contains no actions (valid state).\n"
        "- If count>0: Successfully found actions."
    ),
    annotations={
        "title": "List Custom Actions",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def list_custom_actions(
    actions_folder: Annotated[
        Optional[str],
        Field(
            description=(
                "Path to the actions folder/package to scan, relative to "
                "project root. Can be a simple folder name (e.g., 'actions') "
                "or a nested path (e.g., 'my_package/actions'). If not "
                "provided, auto-detects from endpoints.yml or defaults to "
                "'actions'. Absolute paths and path traversal (..) are not "
                "allowed."
            )
        ),
    ] = None,
) -> CustomActionsResponse:
    """List all custom action implementations in the project.

    Scans Python files in the actions folder and returns information about
    each custom action class found, including:
    - Action name (from the name() method)
    - Class name
    - File path

    If actions_folder is not specified, attempts to detect it from
    endpoints.yml. Falls back to "actions" if not found.

    If the actions folder cannot be found, the error field will be set with guidance.
    In this case, read endpoints.yml or ask the user for the correct location.
    """
    from rasa.builder.copilot.mcp_server.tools.custom_actions import (
        list_custom_action_implementations,
    )

    project_folder = _get_project_folder()
    return await list_custom_action_implementations(project_folder, actions_folder)


@mcp.tool(
    name=MCP_TOOL_LIST_FLOWS,
    description=(
        "List all Rasa Flows definitions in the project. "
        "Returns flow ID, name, and file path for each flow. "
        "By default, searches in the 'data/' folder. "
        "Use data_folder to specify a different directory containing flow YAML files."
    ),
    annotations={
        "title": "List Project Flow Definitions",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def list_project_flow_definitions(
    data_folder: Optional[str] = "data",
) -> ListFlowsResponse:
    """List all flow definitions in the project.

    Args:
        data_folder: Folder containing flow files. Defaults to 'data/'.

    Scans for flow definition YAML files and returns basic metadata.
    Use get_project_file to read full flow definitions.
    """
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        list_project_flows,
    )

    project_folder = _get_project_folder()
    return await list_project_flows(project_folder, data_folder)


@mcp.tool(
    name=MCP_TOOL_LIST_SLOTS,
    description=(
        "List all Rasa Slot definitions from the project domain file(s). "
        "Returns slot name, type, and file path for each slot. "
        "By default, searches in the 'domain/' folder or 'domain.yml'. "
        "Use domain_folder to specify a directory with domain YAML files."
    ),
    annotations={
        "title": "List Project Slot Definitions",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def list_project_slot_definitions(
    domain_folder: Optional[str] = "domain",
) -> ListSlotsResponse:
    """List all slot definitions in the project's domain.

    Args:
        domain_folder: Folder containing domain files. Defaults to 'domain/'.

    Scans domain YAML files and returns basic slot metadata.
    Use get_project_file to read full slot configurations.
    """
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        list_project_slots,
    )

    project_folder = _get_project_folder()
    return await list_project_slots(project_folder, domain_folder)


@mcp.tool(
    name=MCP_TOOL_LIST_RESPONSES,
    description=(
        "List all response (utterances) definitions from the project domain file(s). "
        "Returns response name and file path for each response. "
        "By default, searches in the 'domain/' folder or 'domain.yml'. "
        "Use domain_folder to specify a directory with domain YAML files."
    ),
    annotations={
        "title": "List Project Response Definitions",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def list_project_response_definitions(
    domain_folder: Optional[str] = "domain",
) -> ListResponsesResponse:
    """List all response definitions in the project's domain.

    Args:
        domain_folder: Folder containing domain files. Defaults to 'domain/'.

    Scans domain YAML files and returns basic response metadata.
    Use get_project_file to read full response templates.
    """
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        list_project_responses,
    )

    project_folder = _get_project_folder()
    return await list_project_responses(project_folder, domain_folder)


@mcp.tool(
    name=MCP_TOOL_GET_FLOW,
    description=(
        "Get a single flow by flow ID (YAML key) or flow name. "
        "Returns flow metadata and full definition (steps, triggers, etc.)."
    ),
    annotations={
        "title": "Get Flow",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_flow(
    flow_id: Annotated[
        str,
        Field(description="Flow ID (YAML key) or human-readable flow name"),
    ],
    data_folder: Optional[str] = "data",
) -> GetFlowResponse:
    """Get a single flow by ID or name."""
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        get_project_flow,
    )

    project_folder = _get_project_folder()
    return await get_project_flow(project_folder, flow_id, data_folder)


@mcp.tool(
    name=MCP_TOOL_GET_SLOT,
    description=(
        "Get a single slot by name. "
        "Returns slot metadata and full definition from the domain."
    ),
    annotations={
        "title": "Get Slot",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_slot(
    slot_name: Annotated[str, Field(description="Slot name")],
    domain_folder: Optional[str] = "domain",
) -> GetSlotResponse:
    """Get a single slot by name."""
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        get_project_slot,
    )

    project_folder = _get_project_folder()
    return await get_project_slot(project_folder, slot_name, domain_folder)


@mcp.tool(
    name=MCP_TOOL_GET_RESPONSE,
    description=(
        "Get a single response (utterance) by name. "
        "Returns response metadata and full definition (text, image, buttons, etc.)."
    ),
    annotations={
        "title": "Get Response",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_response(
    response_name: Annotated[
        str, Field(description="Response name (e.g. utter_greet)")
    ],
    domain_folder: Optional[str] = "domain",
) -> GetResponseResponse:
    """Get a single response by name."""
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        get_project_response,
    )

    project_folder = _get_project_folder()
    return await get_project_response(project_folder, response_name, domain_folder)


@mcp.tool(
    name=MCP_TOOL_LIST_DOMAIN_ACTIONS,
    description=(
        "List all Rasa's Custom Actions that are declared in the domain file(s). "
        "Returns action name and file path where the action is registered. "
        "By default, searches in the 'domain/' folder or 'domain.yml'. "
        "Use domain_folder to specify a directory with domain YAML files. "
        "Note: This lists domain declarations, not Python implementations."
    ),
    annotations={
        "title": "List Project Custom Actions in Domain",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def list_project_custom_actions_in_domain(
    domain_folder: Optional[str] = "domain",
) -> ListCustomActionsResponse:
    """List all custom action declarations in the project's domain.

    Args:
        domain_folder: Folder containing domain files. Defaults to 'domain/'.

    Scans domain YAML files for action declarations.
    This returns domain config, not Python implementations.
    """
    from rasa.builder.copilot.mcp_server.tools.project_context import (
        list_project_custom_actions,
    )

    project_folder = _get_project_folder()
    return await list_project_custom_actions(project_folder, domain_folder)


@mcp.tool(
    name=MCP_TOOL_LIST_DEFAULT_ACTIONS,
    description=(
        "List all default/built-in action names provided by Rasa. "
        "These actions are available without any configuration. "
        "Users can override these to customize behavior. "
        "See Rasa documentation for details on what each action does."
    ),
    annotations={
        "title": "List Default Action Names",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def list_default_action_names() -> ListDefaultActionsResponse:
    """List all default/built-in action names provided by Rasa.

    Returns the list of action names that Rasa provides out of the box.
    Users can override these in their project to customize behavior.
    See Rasa documentation for details on each action's purpose.
    """
    from rasa.shared.core.constants import DEFAULT_ACTION_NAMES

    return ListDefaultActionsResponse(
        success=True,
        actions=list(DEFAULT_ACTION_NAMES),
    )


@mcp.tool(
    name=MCP_TOOL_GET_FLOW_SCHEMA,
    description=(
        "Get the official Rasa flow schema. Returns a JSON Schema (the schema "
        "document itself is in JSON format). Use to validate assistant flows in "
        "project YAML files or to generate new flows. The schema describes: flow "
        "name and description, step types, branching logic (if/then/else), "
        "calling another flow, collect steps and slots, flow guards, and more. "
        "By default returns the CALM-only flow schema without NLU-related "
        "properties."
    ),
    annotations={
        "title": "Get Flow Schema",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_flow_schema(calm_only: bool = True) -> SchemaResponse:
    """Return the Rasa flow schema (JSON Schema format)."""
    from rasa.builder.copilot.mcp_server.tools.rasa_schemas import (
        get_flow_schema as _get_flow_schema,
    )

    try:
        return _get_flow_schema(calm_only=calm_only)
    except Exception as e:
        return SchemaResponse(
            success=False,
            schema_type=SchemaType.FLOW,
            schema_content="",
            error=str(e),
        )


@mcp.tool(
    name=MCP_TOOL_GET_DOMAIN_SCHEMA,
    description=(
        "Get the official Rasa domain schema. Returns a YAML schema (the schema "
        "document is in YAML schema format). Use to validate domain YAML or generate "
        "domain files. The schema describes: slots, custom actions, responses "
        "(utterance templates), and more. By default returns the CALM-only domain "
        "schema without NLU-related properties."
    ),
    annotations={
        "title": "Get Domain Schema",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_domain_schema(calm_only: bool = True) -> SchemaResponse:
    """Return the Rasa domain schema in YAML schema format (includes responses).

    Args:
        calm_only: Whether to return only the CALM-related properties of the domain
            schema.
    """
    from rasa.builder.copilot.mcp_server.tools.rasa_schemas import (
        get_full_domain_schema as _get_full_domain_schema,
    )

    try:
        return _get_full_domain_schema(calm_only=calm_only)

    except Exception as e:
        return SchemaResponse(
            success=False,
            schema_type=SchemaType.DOMAIN,
            schema_content="",
            error=str(e),
        )


@mcp.tool(
    name=MCP_TOOL_GET_E2E_SCHEMA,
    description=(
        "Get the official Rasa Assistant E2E test schema. Returns a YAML schema (the "
        "schema document is in YAML schema format). Use to validate e2e test YAML or "
        "generate e2e tests. The schema describes: test cases, steps (user and bot "
        "messages), fixtures, metadata, stub custom actions, and assertions."
    ),
    annotations={
        "title": "Get E2E Schema",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_e2e_schema() -> SchemaResponse:
    """Return the Rasa e2e test schema in YAML schema format."""
    from rasa.builder.copilot.mcp_server.tools.rasa_schemas import (
        get_e2e_schema as _get_e2e_schema,
    )

    try:
        return _get_e2e_schema()
    except Exception as e:
        return SchemaResponse(
            success=False,
            schema_type=SchemaType.E2E,
            schema_content="",
            error=str(e),
        )


@mcp.tool(
    name=MCP_TOOL_EVALUATE_AGENT,
    description=(
        "Run goal-driven evaluations against a running Rasa assistant. "
        "Takes one or more scenarios and runs them concurrently. "
        "Loads eval/conftest.yml for LLM configuration, simulates each "
        "conversation using an LLM-as-user, evaluates deterministic assertions "
        "against tracker events, and scores qualitative criteria with an LLM "
        "judge. Results are written to eval/results/<experiment_timestamp>/. "
        "A run is marked passed only when all assertions and all scenario criteria "
        "pass. Quality metrics (helpfulness, coherence, task_completion, etc.) are "
        "recorded for observability but do not gate the pass/fail verdict — add a "
        "criterion if a metric outcome must be a hard requirement."
    ),
    annotations={
        "title": "Evaluate Agent",
        "readOnlyHint": False,  # Writes result files to disk
        "openWorldHint": False,
        "idempotentHint": False,
    },
    structured_output=True,
)
async def evaluate_agent(
    ctx: Context,
    scenario_paths: Annotated[
        List[str],
        Field(
            description=(
                "Relative paths to the scenario YAML files within the project "
                "(e.g. "
                "['eval/scenarios/happy_path/card_replace_damaged_happy.yml']). "
                "Pass every scenario for this session in a single call: they "
                "are evaluated concurrently and share one experiment summary. "
                "A single scenario is just a one-element list."
            )
        ),
    ],
    experiment_timestamp: Annotated[
        Optional[str],
        Field(
            description=(
                "Experiment folder name (e.g. '2026-04-21_14-30-22'). "
                "Leave empty and the server names the batch after the current "
                "time; the response returns the name. To split a batch across "
                "several evaluate_agent calls, pass the first call's "
                "experiment_timestamp to the rest so every scenario lands under "
                "eval/results/<experiment_timestamp>/. "
                "Use scenario_paths for several scenarios and run_count for "
                "repeat runs — do not call evaluate_agent twice for the same "
                "scenario with the same timestamp."
            ),
        ),
    ] = None,
    run_count: Annotated[
        int,
        Field(
            description=(
                "Number of times to run each scenario. "
                "Multiple runs surface flakiness in LLM-driven conversations. "
                "This multiplies with the number of scenarios: the batch is "
                "run_count x len(scenario_paths) executions, so raise it and "
                "the scenario count together with care. When a batch is split "
                "across several calls sharing one experiment_timestamp, pass the "
                "same run_count on each: start.json keeps the first call's value."
            ),
            ge=1,
            le=10,
        ),
    ] = 1,
    parallelism: Annotated[
        int,
        Field(
            description=(
                "Maximum number of (scenario, run) executions in flight at "
                "once across the whole batch. One execution is many LLM "
                "calls, not one: a simulation-role call per turn (up to "
                f"{SIMULATOR_MAX_TURNS}), the agent's own calls behind "
                "each turn, then one or two evaluation-role calls. Raise it "
                "only when both the Rasa server and the LLM provider have "
                "headroom."
            ),
            ge=1,
            le=MAX_EVAL_PARALLELISM,
        ),
    ] = DEFAULT_EVAL_PARALLELISM,
    rasa_server_url: Annotated[
        Optional[str],
        Field(
            description=(
                "Base URL of the running Rasa server (e.g. http://localhost:5005). "
                "Leave empty to use the server URL configured at startup."
            ),
        ),
    ] = None,
    show_tracker_events: Annotated[
        bool,
        Field(
            description=(
                "When true, append important tracker events grouped by user turn "
                "to the Tracker Events section of each run_N.txt report. Use this "
                "to diagnose where a conversation went off track. Off by default; "
                "it only adds report detail and does not change pass/fail."
            ),
        ),
    ] = False,
    run_name: Annotated[
        Optional[str],
        Field(
            description=(
                "A short human-readable name for this batch of runs, e.g. "
                "'Refund flow regression'. "
                "Optional; blank is omitted. Names longer than 120 characters are "
                "truncated. Stored in "
                "eval/results/<experiment_timestamp>/start.json next to the "
                "results. "
                "When a batch is split across several calls sharing one "
                "experiment_timestamp, pass the same name on each."
            ),
        ),
    ] = None,
) -> EvaluateAgentResponse:
    """Run evaluation scenarios and write per-run reports and experiment summary."""
    from rasa.builder.copilot.mcp_server.tools.artifact_writer import (
        BatchScenario,
        safe_name,
        write_batch_start_file,
    )
    from rasa.builder.copilot.mcp_server.tools.eval_config import (
        EvalConfigError,
        build_llm_client,
        load_conftest,
        load_prompt_template,
    )
    from rasa.builder.copilot.mcp_server.tools.evaluate_agent import run_scenarios
    from rasa.builder.copilot.mcp_server.tools.remote_eval import RemoteEvalError
    from rasa.builder.copilot.mcp_server.tools.scenario import (
        EvalScenarioError,
        load_scenario,
    )
    from rasa.builder.copilot.mcp_server.tools.utils import validate_subfolder_path
    from rasa.e2e_test.constants import EVAL_BATCH_ID_PATTERN
    from rasa.utils.io import InvalidPathException

    project_path = Path(_get_project_folder()).resolve()

    try:
        remote = _remote_eval_connection_for_current_call()
    except RemoteEvalError as exc:
        return EvaluateAgentResponse(
            success=False, message=_REMOTE_EVAL_UNAVAILABLE, error=str(exc)
        )
    if remote is not None:
        limit_error = _remote_eval_limit_error(len(scenario_paths), run_count)
        if limit_error is not None:
            return EvaluateAgentResponse(
                success=False, message=_REMOTE_EVAL_LIMIT_EXCEEDED, error=limit_error
            )
        parallelism = min(parallelism, REMOTE_EVAL_MAX_PARALLELISM)

    if not scenario_paths:
        return EvaluateAgentResponse(
            success=False,
            message=_SCENARIO_VALIDATION_FAILED,
            error="scenario_paths must contain at least one scenario path.",
        )

    if len(scenario_paths) > MAX_SCENARIOS_PER_BATCH:
        return EvaluateAgentResponse(
            success=False,
            message=_SCENARIO_VALIDATION_FAILED,
            error=(
                f"Too many scenarios in one call: got {len(scenario_paths)}, "
                f"maximum is {MAX_SCENARIOS_PER_BATCH}. Split them across "
                "several calls sharing one experiment_timestamp."
            ),
        )

    # The caller may not know the time (the Copilot has no clock), so a name
    # it would have to make up is generated here instead.
    if experiment_timestamp is None:
        experiment_timestamp = datetime.now(timezone.utc).strftime(
            EXPERIMENT_TIMESTAMP_FORMAT
        )
    # The batch endpoints only list folders named this way, so a batch written
    # under any other name would never reach Studio.
    if not EVAL_BATCH_ID_PATTERN.fullmatch(experiment_timestamp):
        return EvaluateAgentResponse(
            success=False,
            message="Invalid experiment_timestamp.",
            error=(
                f"experiment_timestamp must be formatted as %Y-%m-%d_%H-%M-%S "
                f"(e.g. '2026-04-21_14-30-22'), got {experiment_timestamp!r}."
            ),
        )

    try:
        conftest = load_conftest(project_path)
    except EvalConfigError as exc:
        return EvaluateAgentResponse(
            success=False, message="Could not load eval/conftest.yml.", error=str(exc)
        )

    try:
        simulation_llm_client = build_llm_client(conftest.simulation.llm)
        eval_llm_client = build_llm_client(conftest.evaluation.llm)
    except EvalConfigError as exc:
        return EvaluateAgentResponse(
            success=False, message="Could not build LLM client.", error=str(exc)
        )

    simulated_user_prompt: Optional[str] = None
    if conftest.simulation.simulated_user_prompt:
        try:
            simulated_user_prompt = load_prompt_template(
                project_path, conftest.simulation.simulated_user_prompt
            )
        except EvalConfigError as exc:
            return EvaluateAgentResponse(
                success=False,
                message="Could not load simulation prompt template.",
                error=str(exc),
            )

    criteria_judge_prompt: Optional[str] = None
    if conftest.evaluation.criteria_judge_prompt:
        try:
            criteria_judge_prompt = load_prompt_template(
                project_path, conftest.evaluation.criteria_judge_prompt
            )
        except EvalConfigError as exc:
            return EvaluateAgentResponse(
                success=False,
                message="Could not load criteria judge prompt template.",
                error=str(exc),
            )

    metrics_judge_prompt: Optional[str] = None
    if conftest.evaluation.metrics_judge_prompt:
        try:
            metrics_judge_prompt = load_prompt_template(
                project_path, conftest.evaluation.metrics_judge_prompt
            )
        except EvalConfigError as exc:
            return EvaluateAgentResponse(
                success=False,
                message="Could not load metrics judge prompt template.",
                error=str(exc),
            )

    acknowledgement_judge_prompt: Optional[str] = None
    if conftest.evaluation.acknowledgement_judge_prompt:
        try:
            acknowledgement_judge_prompt = load_prompt_template(
                project_path, conftest.evaluation.acknowledgement_judge_prompt
            )
        except EvalConfigError as exc:
            return EvaluateAgentResponse(
                success=False,
                message="Could not load acknowledgement judge prompt template.",
                error=str(exc),
            )

    # Every path is validated and loaded up front: a typo in the last path
    # should fail before any run starts, not after the batch has already
    # spent LLM calls on the earlier ones.
    scenarios = []
    scenario_files: List[str] = []
    slug_origin: Dict[str, str] = {}
    for scenario_path in scenario_paths:
        try:
            validated_path = validate_subfolder_path(project_path, scenario_path)
            scenario = load_scenario(validated_path)
            safe_name(scenario.slug)
        except (InvalidPathException, EvalScenarioError, ValueError) as exc:
            return EvaluateAgentResponse(
                success=False,
                message=_SCENARIO_VALIDATION_FAILED,
                error=f"{scenario_path}: {exc}",
            )
        # A scenario's slug is its filename stem, and both the per-run report
        # directory and the summary are keyed on it. Two paths with the same
        # basename would therefore overwrite each other's run files and drop
        # one entry from the summary, with nothing reported. Reject instead.
        # Compared case-insensitively: macOS and Windows filesystems would
        # collide 'Happy_Path' with 'happy_path' even though the slugs differ.
        slug_key = scenario.slug.casefold()
        if slug_key in slug_origin:
            return EvaluateAgentResponse(
                success=False,
                message=_SCENARIO_VALIDATION_FAILED,
                error=(
                    f"Duplicate scenario name '{scenario.slug}': "
                    f"'{slug_origin[slug_key]}' and '{scenario_path}' "
                    "would write to the same results folder and overwrite "
                    "each other. Rename one or evaluate them separately."
                ),
            )
        slug_origin[slug_key] = scenario_path
        scenarios.append(scenario)
        scenario_files.append(validated_path.relative_to(project_path).as_posix())

    def write_start_file() -> None:
        write_batch_start_file(
            project_path,
            experiment_timestamp,
            run_name,
            run_count,
            [
                BatchScenario(
                    scenario_slug=scenario.slug,
                    scenario_name=scenario.name,
                    scenario_type=scenario.type,
                    scenario_path=scenario_file,
                )
                for scenario, scenario_file in zip(scenarios, scenario_files)
            ],
        )

    resolved_url = rasa_server_url or _get_rasa_server_url()
    run_batch = functools.partial(
        run_scenarios,
        scenarios=scenarios,
        project_path=project_path,
        experiment_timestamp=experiment_timestamp,
        run_count=run_count,
        parallelism=parallelism,
        # A Studio deployment comes from the request, never from the model.
        rasa_server_url=remote.base_url if remote is not None else resolved_url,
        simulation_llm_client=simulation_llm_client,
        eval_llm_client=eval_llm_client,
        eval_llm_config=conftest.evaluation.llm,
        simulated_user_prompt=simulated_user_prompt,
        criteria_judge_prompt=criteria_judge_prompt,
        metrics_judge_prompt=metrics_judge_prompt,
        acknowledgement_judge_prompt=acknowledgement_judge_prompt,
        show_tracker_events=show_tracker_events,
        simulation_max_concurrent_llm_calls=(
            conftest.simulation.max_concurrent_llm_calls
        ),
        eval_max_concurrent_llm_calls=conftest.evaluation.max_concurrent_llm_calls,
        remote=remote,
        latency_measured_via="model_service" if remote is not None else "direct",
    )

    if remote is not None:
        return await _start_remote_batch(
            remote,
            run_batch,
            project_path,
            experiment_timestamp,
            runs_total=len(scenarios) * run_count,
            write_start_file=write_start_file,
        )

    try:
        await asyncio.to_thread(write_start_file)
    except Exception as exc:
        return EvaluateAgentResponse(
            success=False,
            message=_START_FILE_NOT_WRITTEN,
            error=str(exc),
        )

    await ctx.info(
        f"Running {len(scenarios)} scenario(s) × {run_count} "
        f"at parallelism {parallelism} (experiment: {experiment_timestamp})..."
    )
    async with dummy_progress_reporter(ctx):
        response = await _summarize_batch(
            run_batch(), project_path, experiment_timestamp
        )
    await ctx.info(f"Evaluation finished: {response.message}")
    return response


async def _summarize_batch(
    batch: "Awaitable[Tuple[List[ScenarioSummaryEntry], float]]",
    project_path: Path,
    experiment_timestamp: str,
) -> EvaluateAgentResponse:
    """Await a batch, write its experiment summary and build the tool response.

    Shared by the local path, which awaits it inside the tool call, and the
    Studio path, which awaits it in a background task after the call returned.
    """
    from rasa.builder.copilot.mcp_server.tools.artifact_writer import (
        write_experiment_summary,
    )

    # run_scenarios owns the batch timeout internally so that exhausting it
    # degrades to partial results; the summary below is written either way.
    summary_entries, batch_elapsed_s = await batch

    # Called exactly once per invocation regardless of batch size, which is
    # what keeps summary.json's read-modify-write free of concurrent writers.
    try:
        summary_path = write_experiment_summary(
            project_path,
            experiment_timestamp,
            summary_entries,
            wall_clock_s=batch_elapsed_s,
        )
    except Exception as exc:
        return EvaluateAgentResponse(
            success=False,
            message="Could not write experiment summary.",
            error=str(exc),
        )

    runs_passed = sum(entry.runs_passed for entry in summary_entries)
    runs_total = sum(entry.runs_total for entry in summary_entries)
    runs_errored = sum(entry.runs_errored for entry in summary_entries)

    message = (
        f"{runs_passed}/{runs_total} runs passed "
        f"across {len(summary_entries)} scenario(s)."
    )
    # Nothing was evaluated, so there is no verdict on the agent to report.
    # Before this tool ran scenarios concurrently a timed-out batch returned
    # success=False; keeping that for the total-failure case stops "0/N passed"
    # from reading as a regression in the agent under test. A batch where some
    # runs did complete stays successful -- those results are still worth
    # having, and runs_errored carries the caveat.
    nothing_ran = runs_total > 0 and runs_errored == runs_total
    if runs_errored:
        # Counted as failures, but the cause is the evaluation harness rather
        # than the agent -- say so, or the caller reads it as a regression.
        message += (
            f" {runs_errored} run(s) failed for harness reasons (timed out, "
            "cancelled, or errored) rather than on their merits; each still "
            "has a run file recording what happened."
        )

    return EvaluateAgentResponse(
        success=not nothing_ran,
        error=(
            "Every requested run timed out or errored; nothing was evaluated."
            if nothing_ran
            else None
        ),
        experiment_timestamp=experiment_timestamp,
        scenario_results=[
            ScenarioResultSummary(
                scenario_name=entry.scenario_name,
                scenario_slug=entry.scenario_slug,
                runs_total=entry.runs_total,
                runs_passed=entry.runs_passed,
                runs_errored=entry.runs_errored,
            )
            for entry in summary_entries
        ],
        summary_path=summary_path.as_posix(),
        message=message,
    )


async def _start_remote_batch(
    remote: "RemoteEvalConnection",
    run_batch: "Callable[..., Awaitable[Tuple[List[ScenarioSummaryEntry], float]]]",
    project_path: Path,
    experiment_timestamp: str,
    runs_total: int,
    write_start_file: "Callable[[], None]",
) -> EvaluateAgentResponse:
    """Check the deployment, start the batch in the background and return.

    A batch runs for minutes, longer than one MCP request may take, so the
    model collects the result with get_evaluation_status instead.

    ``write_start_file`` runs, in a thread, as the batch's first step, once the
    deployment is running and the branch has no batch in progress, so a rejected
    request leaves ``start.json`` alone. A failure there ends the batch before
    any run starts and is reported through get_evaluation_status.
    """
    from rasa.builder.copilot.mcp_server.tools.eval_errors import RasaServerAuthError
    from rasa.builder.copilot.mcp_server.tools.remote_eval import (
        RemoteEvalError,
        check_deployment_running,
        start_batch,
    )

    async def _run(on_run_finished: "Callable[[], None]") -> EvaluateAgentResponse:
        try:
            await asyncio.to_thread(write_start_file)
        except Exception as exc:
            structlogger.exception(
                "evaluate_agent.remote.start_file_failed",
                deployment_id=remote.deployment_id,
                experiment_timestamp=experiment_timestamp,
            )
            return EvaluateAgentResponse(
                success=False,
                experiment_timestamp=experiment_timestamp,
                deployment_id=remote.deployment_id,
                message=_START_FILE_NOT_WRITTEN,
                error=str(exc),
            )
        return await _remote_batch_result(
            remote,
            run_batch(on_run_finished=on_run_finished),
            project_path,
            experiment_timestamp,
        )

    try:
        await check_deployment_running(remote)
        start_batch(
            remote.agent_id,
            remote.branch,
            experiment_timestamp,
            remote.deployment_id,
            runs_total,
            _run,
        )
    except (RemoteEvalError, RasaServerAuthError) as exc:
        return EvaluateAgentResponse(
            success=False, message=_REMOTE_EVAL_UNAVAILABLE, error=str(exc)
        )

    return EvaluateAgentResponse(
        success=True,
        status="running",
        experiment_timestamp=experiment_timestamp,
        deployment_id=remote.deployment_id,
        message=(
            f"Started {runs_total} run(s) against deployment "
            f"'{remote.deployment_id}'. Call {MCP_TOOL_GET_EVALUATION_STATUS} "
            f"with experiment_timestamp '{experiment_timestamp}' until its "
            "status is 'complete'."
        ),
    )


async def _remote_batch_result(
    remote: "RemoteEvalConnection",
    batch: "Awaitable[Tuple[List[ScenarioSummaryEntry], float]]",
    project_path: Path,
    experiment_timestamp: str,
) -> EvaluateAgentResponse:
    """Run a Studio batch to completion and return its result, never raising.

    It runs in a background task that nothing awaits until a status call
    collects it, so every failure becomes a response the model can relay.
    """
    from rasa.builder.copilot.mcp_server.tools.eval_errors import (
        EvalScenarioError,
        RasaServerAuthError,
    )
    from rasa.builder.copilot.mcp_server.tools.remote_eval import (
        RemoteEvalError,
        has_uncommitted_changes,
        undeployed_commit_count,
    )

    try:
        response = await _summarize_batch(batch, project_path, experiment_timestamp)
    except (RemoteEvalError, RasaServerAuthError, EvalScenarioError) as exc:
        return EvaluateAgentResponse(
            success=False,
            experiment_timestamp=experiment_timestamp,
            deployment_id=remote.deployment_id,
            message=_REMOTE_EVAL_UNAVAILABLE,
            error=str(exc),
        )
    except Exception:
        structlogger.exception(
            "evaluate_agent.remote.batch_failed",
            deployment_id=remote.deployment_id,
            experiment_timestamp=experiment_timestamp,
        )
        return EvaluateAgentResponse(
            success=False,
            experiment_timestamp=experiment_timestamp,
            deployment_id=remote.deployment_id,
            message=_REMOTE_EVAL_UNAVAILABLE,
            error="The evaluation failed unexpectedly. See the builder logs.",
        )

    return response.model_copy(
        update={
            "deployment_id": remote.deployment_id,
            "undeployed_commits": await undeployed_commit_count(
                project_path, remote.deployment_id
            ),
            "uncommitted_changes": await has_uncommitted_changes(project_path),
        }
    )


@mcp.tool(
    name=MCP_TOOL_GET_EVALUATION_STATUS,
    description=(
        "Check an evaluation batch that evaluate_agent started in the "
        "background against a Studio deployment. Waits up to wait_seconds for "
        "it to finish, then reports progress or, once complete, the full "
        "evaluate_agent result. Call it again while status is 'running'."
    ),
    annotations={
        "title": "Get Evaluation Status",
        "readOnlyHint": True,
        "openWorldHint": False,
        "idempotentHint": True,
    },
    structured_output=True,
)
async def get_evaluation_status(
    ctx: Context,
    experiment_timestamp: Annotated[
        str,
        Field(
            description=(
                "The experiment_timestamp evaluate_agent returned when it "
                "started the batch."
            )
        ),
    ],
    wait_seconds: Annotated[
        int,
        Field(
            description=(
                "How long to wait for the batch to finish before reporting "
                "progress. The default waits as long as allowed."
            ),
            ge=0,
            le=MAX_EVALUATION_STATUS_WAIT_S,
        ),
    ] = MAX_EVALUATION_STATUS_WAIT_S,
) -> EvaluationStatusResponse:
    """Report on, or collect the result of, a background evaluation batch."""
    from rasa.builder.copilot.mcp_server.tools.remote_eval import find_batch

    agent_id = _current_call_meta().get(MCP_META_AGENT_ID)
    branch = _current_call_branch()
    batch = (
        find_batch(agent_id, branch, experiment_timestamp)
        if isinstance(agent_id, str) and agent_id and branch is not None
        else None
    )
    if batch is None:
        return EvaluationStatusResponse(
            status="not_found",
            experiment_timestamp=experiment_timestamp,
            message=(
                f"No evaluation '{experiment_timestamp}' is known for this "
                "agent. It may have been replaced by a newer one, or the "
                "builder restarted; start it again with evaluate_agent."
            ),
        )

    if batch.is_running:
        await batch.wait(wait_seconds)
    if batch.is_running:
        return EvaluationStatusResponse(
            status="running",
            experiment_timestamp=experiment_timestamp,
            deployment_id=batch.deployment_id,
            runs_done=batch.runs_done,
            runs_total=batch.runs_total,
            message=(
                f"{batch.runs_done}/{batch.runs_total} runs finished. Still "
                "running: call again to keep waiting."
            ),
        )

    result: EvaluateAgentResponse = batch.task.result()
    return EvaluationStatusResponse(
        status="complete",
        experiment_timestamp=experiment_timestamp,
        deployment_id=batch.deployment_id,
        runs_done=batch.runs_done,
        runs_total=batch.runs_total,
        result=result,
        message=result.message,
    )


_REMOTE_EVAL_UNAVAILABLE = "Could not evaluate the Studio deployment."
_REMOTE_EVAL_LIMIT_EXCEEDED = "Evaluation request exceeds the Studio limits."


def _remote_eval_connection_for_current_call() -> "Optional[RemoteEvalConnection]":
    """Return the Studio deployment the current call targets, if it names one.

    Raises:
        RemoteEvalError: If the call names a deployment that cannot be used.
    """
    from rasa.builder import config as builder_config
    from rasa.builder.copilot.mcp_server.tools.remote_eval import (
        RemoteEvalError,
        remote_eval_connection_from_meta,
    )

    meta = _current_call_meta()
    if not meta.get(MCP_META_DEPLOYMENT_ID):
        return None
    agent_id = meta.get(MCP_META_AGENT_ID)
    if not isinstance(agent_id, str) or not agent_id:
        raise RemoteEvalError("The request named a deployment but no agent.")
    branch = _current_call_branch()
    if branch is None:
        raise RemoteEvalError("The branch name is not valid.")
    return remote_eval_connection_from_meta(
        meta, agent_id, branch, builder_config.MODEL_SERVICE_URL
    )


def _remote_eval_limit_error(scenario_count: int, run_count: int) -> Optional[str]:
    """Return why a batch is too large for a Studio deployment, if it is."""
    if scenario_count > REMOTE_EVAL_MAX_SCENARIOS:
        return (
            f"Got {scenario_count} scenarios; a Studio deployment takes at most "
            f"{REMOTE_EVAL_MAX_SCENARIOS} per call. Split them across calls "
            "sharing one experiment_timestamp."
        )
    if run_count > REMOTE_EVAL_MAX_RUN_COUNT:
        return (
            f"Got run_count={run_count}; a Studio deployment allows at most "
            f"{REMOTE_EVAL_MAX_RUN_COUNT} runs per scenario."
        )
    return None


# ============================================================================
# RESOURCES - File-like static data that can be read by clients
# ============================================================================

# Note: Dynamic resource templates (uri_template) are not
# supported in mcp.server.fastmcp


# ============================================================================
# SERVER INITIALIZATION
# ============================================================================


def run_server(
    host: str = MCP_DEFAULT_HOST,
    port: int = MCP_DEFAULT_PORT,
    transport: str = MCP_TRANSPORT_STREAMABLE_HTTP,
    project_folder: Optional[str] = None,
    rasa_server_url: Optional[str] = None,
    workspaces_root: Optional[str] = None,
) -> None:
    """Run the MCP server.

    This is the entry point for the MCP server. It can be started standalone
    via `rasa tools run` or embedded alongside the Sanic server (builder mode).

    The resolved project folder (or workspaces root) is stored as module-level
    state so that MCP tools can access it via _get_project_folder() without
    reading environment variables at request time.

    IMPORTANT: When using stdio transport, the caller MUST ensure all logging
    goes to stderr, not stdout. The MCP stdio protocol requires stdout to
    contain ONLY JSON-RPC messages. Any other output will corrupt the protocol
    and break IDE client connections.

    Args:
        host: Host to bind the server to (only used for streamable-http).
        port: Port to bind the server to (only used for streamable-http).
        transport: FastMCP transport to use – MCP_TRANSPORT_STDIO or
            MCP_TRANSPORT_STREAMABLE_HTTP (default: MCP_TRANSPORT_STREAMABLE_HTTP
            for backward compatibility with the embedded builder server).
        project_folder: Path to the Rasa project folder, for single-folder
            mode. Ignored when workspaces_root is given. If neither is
            provided, falls back to the RASA_PROJECT_FOLDER environment
            variable.
        rasa_server_url: Base URL of the running Rasa server
            (e.g. ``http://localhost:5005``).  Stored as the server-level default that
            MCP tools use when the caller (LLM) does not provide an explicit override.
            - `rasa tools run` passes the value from `RunConfig` (default
              `http://localhost:5005`);
            - builder mode passes the co-hosted builder URL.
        workspaces_root: Root folder holding one sub-folder per agent. When
            given, the server serves every agent workspace under it instead
            of a single project_folder, and each tool call must name its
            agent in `_meta` (MCP_META_AGENT_ID) for _get_project_folder() to
            resolve.
    """
    try:
        if workspaces_root is not None:
            _set_workspaces_root(workspaces_root)
            serves = {"workspaces_root": str(_workspaces_root)}
        else:
            _set_project_folder(project_folder)
            serves = {"project_folder": _get_project_folder()}
        _set_rasa_server_url(rasa_server_url)

        structlogger.info(
            "mcp_server.server.starting",
            event_info="Starting MCP server",
            transport=transport,
            host=host if transport != MCP_TRANSPORT_STDIO else None,
            port=port if transport != MCP_TRANSPORT_STDIO else None,
            **serves,
        )

        if transport == MCP_TRANSPORT_STDIO:
            structlogger.info(
                "mcp_server.server.ready",
                event_info="MCP server ready (stdio mode)",
                transport=transport,
            )
            mcp.run(transport=MCP_TRANSPORT_STDIO)
        else:
            mcp.settings.host = host
            mcp.settings.port = port
            structlogger.info(
                "mcp_server.server.ready",
                event_info="MCP server ready (http mode)",
                transport=transport,
                host=host,
                port=port,
                url=MCP_HTTP_URL_PATTERN.format(host=host, port=port),
                health_url=MCP_HTTP_HEALTH_URL_PATTERN.format(host=host, port=port),
            )
            mcp.run(transport=MCP_TRANSPORT_STREAMABLE_HTTP)

    except Exception as e:
        structlogger.error(
            "mcp_server.server.startup_error",
            event_info="Failed to start MCP server",
            error=str(e),
        )
        import sys

        sys.exit(1)
