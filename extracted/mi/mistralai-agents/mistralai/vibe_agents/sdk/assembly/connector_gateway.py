"""MCP requests to Mistral built-in connectors through the connectors gateway.

Built-in connectors are absent from the per-connector endpoints the generated client calls, so the
gateway, which the Vibe CLI and Le Chat call too, is the only route to them.
"""

import json
from urllib.parse import quote

from mcp import types as mcp_types
from pydantic import JsonValue

from mistralai.vibe.harness.runtime.capabilities import (
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCallSucceeded,
)
from mistralai.vibe.harness.runtime.hosts.mcp import build_mcp_tool_call_result
from mistralai.vibe.harness.runtime.hosts.mcp_results import from_mcp_result, with_structured_content_from_text

ACCEPT = "application/json, text/event-stream"
INITIALIZE_PARAMS: JsonValue = {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {"name": "mistralai-agents", "version": "1"},
}
_REQUEST_ID = 1
# Mistral's own MCP server, the one connector whose tool calls name the Session.
MISTRAL_MCP = "mistral_mcp"
# The request `_meta` key that names the Session a tool call belongs to, so the server's
# analytics join the Session's own model calls (their `metadata.session_id`).
SESSION_ID_META_KEY = "ai.mistral/session_id"
_ERROR_MAX_CHARS = 300


def path(connector_id_or_name: str) -> str:
    return f"/v1/connectors-gateway/{quote(connector_id_or_name, safe='')}/mcp"


def request(method: str, params: JsonValue) -> JsonValue:
    return {"jsonrpc": "2.0", "id": _REQUEST_ID, "method": method, "params": params}


def tool_call_params(
    tool_name: str, arguments: dict[str, JsonValue], *, meta: dict[str, JsonValue] | None
) -> JsonValue:
    params: dict[str, JsonValue] = {"name": tool_name, "arguments": arguments}
    if meta:
        params["_meta"] = meta
    return params


def session_meta(session_id: str | None) -> dict[str, JsonValue] | None:
    """The request `_meta` that names the Session; None without a Session id."""

    return {SESSION_ID_META_KEY: session_id} if session_id else None


def result(body: str, content_type: str) -> dict[str, object]:
    """Read the JSON-RPC result of one request, answered as JSON or as SSE events."""

    if content_type.lower().startswith("text/event-stream"):
        normalized = body.replace("\r\n", "\n").replace("\r", "\n")
        messages = [json.loads(data) for event in normalized.split("\n\n") if (data := _sse_data(event))]
    else:
        messages = [json.loads(body)]
    message = next(
        (item for item in messages if isinstance(item, dict) and item.get("id") == _REQUEST_ID),
        None,
    )
    if message is None:
        raise ValueError("The connectors gateway answered with no JSON-RPC response")
    error = message.get("error")
    if error is not None:
        raise RuntimeError(f"The connectors gateway refused the request: {str(error)[:_ERROR_MAX_CHARS]}")
    answer = message.get("result")
    if not isinstance(answer, dict):
        raise ValueError("The connectors gateway answered with no JSON-RPC result")
    return answer


def instructions(initialized: dict[str, object]) -> str | None:
    value = initialized.get("instructions")
    return value if isinstance(value, str) else None


def tool_call_result(answer: dict[str, object]) -> McpToolCallResult:
    result = mcp_types.CallToolResult.model_validate(answer)
    # As the MCP hosts do: the server's blocks, its structured content only when sent, and its
    # `_meta` as metadata. Their conversion reads the error flag by its wire name, `isError`, which
    # MCP 1 and 2 both accept.
    converted = build_mcp_tool_call_result(result)
    if isinstance(converted, McpToolCallSucceeded):
        return converted
    parts = with_structured_content_from_text(from_mcp_result(result))
    # A failure has no metadata, so the server's `_meta` stays in its annotations.
    return McpToolCallFailed(
        message=parts.error_message,
        content=parts.content,
        structured_content=parts.structured_content,
        annotations=parts.meta or {},
    )


def _sse_data(event: str) -> str:
    return "\n".join(
        line.removeprefix("data:").removeprefix(" ") for line in event.split("\n") if line.startswith("data:")
    )
