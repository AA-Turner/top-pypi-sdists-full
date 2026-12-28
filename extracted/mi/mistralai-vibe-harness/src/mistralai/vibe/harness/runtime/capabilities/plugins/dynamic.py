"""Runtime-owned payloads for dynamically discovered capability routes."""

from typing import Annotated, Literal, Protocol

from pydantic import Field

from ...model import RuntimeModel
from ..file_pointers import FileInputPointer
from ..mcp_annotations import McpAppMetadata
from ..models import (
    McpSourceConfiguration,
    McpToolCallFailed,
    McpToolCallResult,
    ProvidedToolInvocation,
    ProvidedToolKey,
)


class DynamicMcpToolRoute(RuntimeModel):
    """Pinned MCP route metadata saved by capability materialization."""

    kind: Literal["mcp_tool"] = "mcp_tool"
    source: McpSourceConfiguration
    remote_tool_name: Annotated[str, Field(min_length=1)]
    mcp_app: McpAppMetadata | None = None
    file_input: FileInputPointer | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    def expected_route_id(self) -> str:
        return f"mcp:{self.source.id}:{self.remote_tool_name}"


type DynamicCapabilityRoute = DynamicMcpToolRoute


class DynamicCapabilityRequest(RuntimeModel):
    """Complete Runtime-owned request passed to the stable dynamic router."""

    route_id: Annotated[str, Field(min_length=1)]
    invocation: ProvidedToolInvocation
    route: DynamicCapabilityRoute


class DynamicCapabilityResult(RuntimeModel):
    """Result envelope returned by the stable dynamic router."""

    result: McpToolCallResult
    duration_ms: Annotated[int, Field(ge=0)] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    """How long the call to the server ran, in milliseconds. ``None`` when no call was made."""


class DynamicCapabilityExecutionRequest(RuntimeModel):
    """Validated product-effect request passed below the Harness router."""

    invocation: ProvidedToolInvocation
    route: DynamicCapabilityRoute


class DynamicCapabilityExecutor(Protocol):
    """Narrow product executor for a validated dynamic capability request."""

    async def invoke_dynamic_capability(
        self,
        request: DynamicCapabilityExecutionRequest,
    ) -> McpToolCallResult: ...


def validate_dynamic_capability_request(
    request: DynamicCapabilityRequest,
) -> DynamicCapabilityExecutionRequest | McpToolCallFailed:
    """Validate route identity and tool key before product I/O runs."""

    if request.route_id != request.route.expected_route_id():
        return McpToolCallFailed(
            message=(
                f"Dynamic capability route id {request.route_id!r} does not match "
                f"{request.route.expected_route_id()!r}"
            )
        )
    expected_tool = ProvidedToolKey(
        namespace=request.route.source.namespace,
        name=request.route.remote_tool_name,
    )
    if request.invocation.tool != expected_tool:
        return McpToolCallFailed(
            message=(
                "Dynamic capability invocation tool "
                f"{request.invocation.tool.qualified_name!r} does not match "
                f"{expected_tool.qualified_name!r}"
            )
        )
    return DynamicCapabilityExecutionRequest(
        invocation=request.invocation,
        route=request.route,
    )


__all__ = [
    "DynamicCapabilityExecutionRequest",
    "DynamicCapabilityExecutor",
    "DynamicCapabilityRequest",
    "DynamicCapabilityResult",
    "DynamicCapabilityRoute",
    "DynamicMcpToolRoute",
    "validate_dynamic_capability_request",
]
