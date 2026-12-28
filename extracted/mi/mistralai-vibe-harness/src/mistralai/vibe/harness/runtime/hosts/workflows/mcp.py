"""Workflow activity adapters for Runtime-owned MCP source ports."""

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import cast

from pydantic import Field
from temporalio.exceptions import ActivityError, ApplicationError

from ...capabilities.models import (
    McpInstructions,
    McpRemoteToolDefinition,
    McpSourceConfiguration,
    McpStdioSourceConfiguration,
    McpToolCallResult,
    McpToolCatalog,
)
from ...capabilities.plugins.dynamic import DynamicCapabilityResult
from ...capabilities.plugins.mcp import (
    MCP_SOURCE_UNAVAILABLE_ERRORS,
    McpAnswerRefusedError,
    McpCapabilityHost,
    McpFileInputResolver,
    McpProcessReleaser,
    McpSourceFailureReason,
    McpSourceUnavailableError,
    McpToolCallRequest,
    build_mcp_dynamic_capability_request,
)
from ...model import RuntimeModel
from .activity_failures import build_mcp_tool_failure
from .capabilities import WorkflowActivityInvoker, WorkflowActivityScheduler
from .dynamic_router import (
    DynamicCapabilityActivityCallable,
)

MCP_LIST_TOOLS_ACTIVITY_NAME = "harness_mcp_list_tools"
MCP_CATALOG_ACTIVITY_TIMEOUT = timedelta(minutes=5)
# No attempt can fix a credential, so retrying one only delays the Session's open.
_NOT_RETRIED_REASONS: frozenset[McpSourceFailureReason] = frozenset(
    {"credential_rejected", "oauth_required", "credential_unavailable"}
)


class WorkflowMcpListToolsActivityRequest(RuntimeModel):
    source: McpSourceConfiguration


class WorkflowMcpListToolsActivityResult(RuntimeModel):
    tools: list[McpRemoteToolDefinition]
    # Optional so a result from a worker that does not send it still validates, and left out
    # when unset so a result without instructions keeps the shape an older reader accepts.
    instructions: McpInstructions = Field(default=None, exclude_if=lambda value: value is None)


class WorkflowMcpStopProcessesActivityRequest(RuntimeModel):
    """The stdio sources whose processes to stop, or `None` for every one of the Session."""

    sources: list[McpStdioSourceConfiguration] | None


type WorkflowMcpListToolsActivityCallable = Callable[
    ..., Awaitable[WorkflowMcpListToolsActivityResult]
]
type WorkflowMcpStopProcessesActivityCallable = Callable[..., Awaitable[None]]


@dataclass(frozen=True, slots=True)
class WorkflowMcpActivities:
    list_tools: WorkflowMcpListToolsActivityCallable
    # Set by a host whose activities can run stdio MCP servers; without it there is nothing
    # to stop.
    stop_processes: WorkflowMcpStopProcessesActivityCallable | None = None


class WorkflowMcpCapabilityHost(McpCapabilityHost, McpFileInputResolver, McpProcessReleaser):
    """Runtime MCP Host port that schedules Harness-owned Workflow activities."""

    def __init__(
        self,
        *,
        activities: WorkflowMcpActivities,
        dynamic_activity: DynamicCapabilityActivityCallable,
        activity_invoker: WorkflowActivityInvoker | None = None,
        resolves_file_inputs: bool = False,
        rewrites_file_inputs: bool | None = None,
    ) -> None:
        if rewrites_file_inputs and not resolves_file_inputs:
            raise ValueError("rewrites_file_inputs requires resolves_file_inputs")
        self._activities = activities
        self._dynamic_activity = dynamic_activity
        self._resolves_file_inputs = resolves_file_inputs
        self._rewrites_file_inputs = (
            resolves_file_inputs if rewrites_file_inputs is None else rewrites_file_inputs
        )
        self._activity_invoker = (
            activity_invoker if activity_invoker is not None else WorkflowActivityScheduler()
        )

    async def list_tools(
        self,
        source: McpSourceConfiguration,
    ) -> McpToolCatalog:
        try:
            result = await self._activity_invoker.invoke(
                cast(Callable[..., Awaitable[object]], self._activities.list_tools),
                WorkflowMcpListToolsActivityRequest(source=source),
            )
        except ActivityError as error:
            unavailable = _source_unavailable_error(error)
            if unavailable is None:
                raise
            raise unavailable from error
        listed = WorkflowMcpListToolsActivityResult.model_validate(result)
        return McpToolCatalog(tools=listed.tools, instructions=listed.instructions)

    async def call_tool(
        self,
        request: McpToolCallRequest,
    ) -> McpToolCallResult:
        try:
            result = await self._activity_invoker.invoke(
                cast(Callable[[object], Awaitable[object]], self._dynamic_activity),
                build_mcp_dynamic_capability_request(request),
            )
        except ActivityError as error:
            # First: it re-raises a cancel or a lost Worker, which a source error must not hide.
            failure = build_mcp_tool_failure(error)
            # As for a listing: the Runtime tells the model why, such as a rejected credential.
            unavailable = _source_unavailable_error(error)
            if unavailable is not None:
                raise unavailable from error
            return failure
        validated = DynamicCapabilityResult.model_validate(result)
        return validated.result.model_copy(update={"duration_ms": validated.duration_ms})

    @property
    def resolves_file_inputs(self) -> bool:
        return self._resolves_file_inputs

    @property
    def rewrites_file_inputs(self) -> bool:
        return self._rewrites_file_inputs

    @property
    def releases_processes(self) -> bool:
        return self._activities.stop_processes is not None

    async def stop_sources(self, sources: Sequence[McpStdioSourceConfiguration]) -> None:
        if sources:
            await self._stop_processes(list(sources))

    async def dispose_processes(self) -> None:
        await self._stop_processes(None)

    async def _stop_processes(self, sources: list[McpStdioSourceConfiguration] | None) -> None:
        stop_processes = self._activities.stop_processes
        if stop_processes is None:
            return
        await self._activity_invoker.invoke(
            cast(Callable[..., Awaitable[object]], stop_processes),
            WorkflowMcpStopProcessesActivityRequest(sources=sources),
        )


def non_retryable_mcp_list_error(error: McpSourceUnavailableError) -> ApplicationError | None:
    """Return the error a list-tools activity raises to fail at once, or `None` to retry `error`.

    It keeps the type name and message the Workflow Host rebuilds the Runtime error from.
    """
    # An answer the cap refused comes again as it was: no attempt can read it.
    if error.reason not in _NOT_RETRIED_REASONS and not isinstance(error, McpAnswerRefusedError):
        return None
    # A host's own subclass travels as the registered class it extends: only those are rebuilt.
    registered = next(
        cls for cls in type(error).__mro__ if MCP_SOURCE_UNAVAILABLE_ERRORS.get(cls.__name__) is cls
    )
    return ApplicationError(str(error), type=registered.__name__, non_retryable=True)


def _source_unavailable_error(error: ActivityError) -> McpSourceUnavailableError | None:
    # The activity failure keeps only the raised error's type name and message, which is enough
    # to rebuild a Runtime error and tell the model why the source is unavailable.
    cause = error.cause
    if not isinstance(cause, ApplicationError) or cause.type is None:
        return None
    error_type = MCP_SOURCE_UNAVAILABLE_ERRORS.get(cause.type)
    if error_type is None:
        return None
    return error_type(cause.message)


__all__ = [
    "MCP_CATALOG_ACTIVITY_TIMEOUT",
    "MCP_LIST_TOOLS_ACTIVITY_NAME",
    "WorkflowMcpActivities",
    "WorkflowMcpCapabilityHost",
    "WorkflowMcpListToolsActivityCallable",
    "WorkflowMcpListToolsActivityRequest",
    "WorkflowMcpListToolsActivityResult",
    "WorkflowMcpStopProcessesActivityCallable",
    "WorkflowMcpStopProcessesActivityRequest",
    "non_retryable_mcp_list_error",
]
