"""The MCP SDK names Probe uses, on mcp 1.x (FastMCP) and 2.x (MCPServer), so one install serves both.

Harbor 0.26 needs mcp>=2.3; environments holding mcp<2 must still install (DESIGN.md).
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

from mcp.server.transport_security import TransportSecuritySettings

try:
    from mcp.server.mcpserver import MCPServer as BaseServer
    from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
    from mcp.shared.exceptions import MCPError as McpError

    IS_V2 = True
except ModuleNotFoundError:  # mcp 1.x: 2.x's `mcp.server.mcpserver` does not exist yet
    from mcp.server.fastmcp import FastMCP as BaseServer  # type: ignore[assignment,no-redef]
    from mcp.server.fastmcp.exceptions import ToolError  # type: ignore[assignment,no-redef]
    from mcp.shared.exceptions import McpError  # type: ignore[attr-defined,no-redef]

    UnexpectedToolError = None  # type: ignore[assignment,misc]
    IS_V2 = False

__all__ = [
    "IS_V2",
    "BaseServer",
    "HttpOptions",
    "McpError",
    "ToolError",
    "TransportSecuritySettings",
    "connect_in_memory",
    "get_error_text",
    "get_field",
    "get_http_module",
    "is_error",
    "make_call_request",
    "make_http_app",
    "make_server_kwargs",
    "open_http_streams",
]


@dataclass(frozen=True)
class HttpOptions:
    """How the streamable-HTTP app serves: 1.x takes these at construction, 2.x when the app is made."""

    is_json_response: bool = False
    is_stateless: bool = False
    transport_security: TransportSecuritySettings | None = None


def make_server_kwargs(http: HttpOptions) -> dict[str, Any]:
    """The constructor keywords `BaseServer` takes for `http` (none on 2.x)."""
    if IS_V2:
        return {}
    return {
        "json_response": http.is_json_response,
        "stateless_http": http.is_stateless,
        "transport_security": http.transport_security,
    }


def make_http_app(server: Any, http: HttpOptions, path: str) -> Any:
    """`server`'s streamable-HTTP ASGI app, mounted at `path`."""
    if IS_V2:
        return server.streamable_http_app(
            streamable_http_path=path,
            json_response=http.is_json_response,
            stateless_http=http.is_stateless,
            transport_security=http.transport_security,
        )
    server.settings.streamable_http_path = path
    return server.streamable_http_app()


def get_field(model: Any, wire_name: str, default: Any = None) -> Any:
    """A wire model's field by its JSON name (`inputSchema`): 1.x names the attribute so, 2.x `input_schema`."""
    if hasattr(model, wire_name):
        return getattr(model, wire_name)
    return getattr(model, re.sub(r"(?<!^)(?=[A-Z])", "_", wire_name).lower(), default)


def is_error(result: Any) -> bool:
    """Whether a `CallToolResult` is a tool error."""
    return bool(get_field(result, "isError", False))


def get_error_text(exc: BaseException) -> str:
    """A tool failure's text as 1.x words it: 2.x drops an unexpected error's own text, which Probe keeps."""
    if UnexpectedToolError is not None and isinstance(exc, UnexpectedToolError) and exc.__cause__ is not None:
        return f"{exc}: {exc.__cause__}"
    return str(exc)


def make_call_request(name: str, arguments: dict[str, Any] | None) -> Any:
    """A `tools/call` request for `ClientSession.send_request`: 1.x wraps it in `ClientRequest`, 2.x takes it as is."""
    from mcp import types

    request = types.CallToolRequest(params=types.CallToolRequestParams(name=name, arguments=arguments))
    return request if IS_V2 else types.ClientRequest(request)


def get_http_module() -> Any:
    """The HTTP library the SDK's client speaks: `httpx` on 1.x, `httpx2` on 2.x."""
    if IS_V2:
        import httpx2

        return httpx2
    import httpx

    return httpx


@asynccontextmanager
async def open_http_streams(url: str, http_client: Any) -> AsyncIterator[tuple[Any, Any]]:
    """`(read, write)` streams to a streamable-HTTP MCP at `url` (1.x also yields a session id getter)."""
    from mcp.client.streamable_http import streamable_http_client

    async with streamable_http_client(url, http_client=http_client) as streams:
        yield streams[0], streams[1]


@asynccontextmanager
async def connect_in_memory(server: Any) -> AsyncIterator[Any]:
    """An initialized client connected to `server` in-process (tests): `list_tools`, `call_tool`."""
    if IS_V2:
        from mcp import Client

        async with Client(server) as client:
            yield client
        return
    from mcp.shared.memory import create_connected_server_and_client_session

    async with create_connected_server_and_client_session(server) as session:
        yield session
