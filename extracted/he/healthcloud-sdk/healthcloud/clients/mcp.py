from __future__ import annotations

from ..config import Environment
from ..models.generated.mcp import JsonRpcRequest, JsonRpcResponse, McpAudience, ToolCallRequest
from .base import TypedClient


class MCPClient(TypedClient):
    """Generic JSON-RPC 2.0 client for the HC MCP gateway.

    ``McpAudience`` covers every ``POST /<audience>`` route the gateway
    declares in OpenAPI. The generic methods accept every audience.
    ``patient``/``fieldagent``/``person`` remain as thin, backward-compatible
    wrappers around ``rpc``.
    """

    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "mcp", access_token, timeout, base_url_override)

    def rpc(self, audience: McpAudience, request: JsonRpcRequest) -> JsonRpcResponse:
        return self.model(JsonRpcResponse, self.post(f"/{audience}", json=request.to_dict()))

    def patient(self, request: JsonRpcRequest) -> JsonRpcResponse:
        return self.rpc("patient", request)

    def fieldagent(self, request: JsonRpcRequest) -> JsonRpcResponse:
        return self.rpc("fieldagent", request)

    def person(self, request: JsonRpcRequest) -> JsonRpcResponse:
        return self.rpc("person", request)

    def initialize(self, audience: McpAudience = "patient") -> JsonRpcResponse:
        return self.rpc(audience, JsonRpcRequest(method="initialize", params={}, id=1))

    def notify_initialized(self, audience: McpAudience = "patient") -> None:
        """``notifications/initialized`` — the gateway replies HTTP 204 (no body)."""
        self.post(f"/{audience}", json={"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})

    def list_tools(self, audience: McpAudience = "patient") -> JsonRpcResponse:
        """Return complete tool descriptors, including optional annotations."""
        return self.rpc(audience, JsonRpcRequest(method="tools/list", params={}, id=2))

    def call_tool(self, audience: McpAudience, request: ToolCallRequest, id: int = 3) -> JsonRpcResponse:
        return self.rpc(audience, JsonRpcRequest(method="tools/call", params=request.to_dict(), id=id))
