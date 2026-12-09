"""Shared MCP SDK model conversions and MCP 1 / MCP 2 differences for host adapters."""

import importlib
from datetime import timedelta
from importlib.metadata import version
from types import ModuleType
from typing import Any

from mcp.types import AudioContent, CallToolResult, TextContent, Tool

from ..capabilities.models import (
    McpRemoteToolDefinition,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCallSucceeded,
)
from .mcp_results import from_mcp_result, log_replaced_content, unreadable_content_note

_MCP_2 = int(version("mcp").split(".", 1)[0]) >= 2
# MCP 2 builds its HTTP transport on httpx2 and takes timeouts in seconds; MCP 1 uses httpx and
# timedelta. The installed MCP version decides both, not whichever HTTP library happens to import.
MCP_HTTP: ModuleType = importlib.import_module("httpx2" if _MCP_2 else "httpx")
# The SDK's JSON-RPC error, matched by name: MCP 1 calls it `McpError`, MCP 2 `MCPError`.
MCP_ERROR_NAMES = frozenset({"McpError", "MCPError"})


def mcp_timeout(seconds: float) -> Any:
    return seconds if _MCP_2 else timedelta(seconds=seconds)


def mcp_streamable_http_options() -> dict[str, Any]:
    """Options for `streamable_http_client` lifting httpx2's default 1 MiB cap on one SSE event.

    A server may answer in JSON rather than SSE; MCP 1 has no cap.
    """

    return {"max_sse_event_size": None} if _MCP_2 else {}


# MCP models are read through their wire (camelCase) names: MCP 1 declares them as field names,
# MCP 2 as aliases of snake_case fields.
def build_mcp_remote_tool_definition(tool: Tool) -> McpRemoteToolDefinition:
    return McpRemoteToolDefinition.model_validate(
        tool.model_dump(mode="json", by_alias=True, exclude_none=True, exclude_unset=True)
    )


_AUDIO_NOTE = TextContent(
    type="text", text=unreadable_content_note("audio", "the model cannot read")
)


def build_mcp_tool_call_result(result: CallToolResult) -> McpToolCallResult:
    """The call's result as the server sent it: its blocks, its structured content and `_meta`.

    Structured content is set only when the server sent it; unset, Core parses the text.
    """

    payload = result.model_dump(mode="json", by_alias=True, exclude_none=True)
    if payload.get("isError"):
        text = "\n".join(block.text for block in result.content if isinstance(block, TextContent))
        return McpToolCallFailed(message=text or "MCP tool returned an error")
    # No completion provider takes audio, so a Turn holding it would fail: a note replaces it,
    # so the model knows the tool sent something it cannot read.
    log_replaced_content("audio", sum(isinstance(block, AudioContent) for block in result.content))
    content = [
        _AUDIO_NOTE if isinstance(block, AudioContent) else block for block in result.content
    ]
    parts = from_mcp_result(result.model_copy(update={"content": content}))
    fields: dict[str, object] = {"content": parts.content, "metadata": parts.meta or {}}
    if parts.has_structured_content:
        fields["structured_content"] = parts.structured_content
    return McpToolCallSucceeded.model_validate(fields)


__all__ = [
    "MCP_ERROR_NAMES",
    "MCP_HTTP",
    "build_mcp_remote_tool_definition",
    "build_mcp_tool_call_result",
    "mcp_streamable_http_options",
    "mcp_timeout",
]
