"""MCP utilities."""

import re
from datetime import timedelta
from typing import TYPE_CHECKING, Any, Dict, Optional

import structlog

if TYPE_CHECKING:
    from mcp.client.session import ClientSession
    from mcp.types import CallToolResult

    from rasa.core.config.available_endpoints import MCPMetaMapConfig

structlogger = structlog.get_logger()

# A tool name reaches the LLM as the function name in the tool schema.
# OpenAI-compatible providers accept letters, digits, ``_`` and ``-`` up to this
# length, and reject the request otherwise. MCP itself is more permissive, so
# remote names have to be checked against these before they are offered.
MAX_TOOL_NAME_LENGTH = 64

# Characters a tool name may contain before providers start rejecting it.
PROVIDER_UNSAFE_TOOL_NAME_CHARS = re.compile(r"[^A-Za-z0-9_\-]")

PROVIDER_SAFE_TOOL_NAME_PATTERN = re.compile(
    rf"^[A-Za-z0-9_-]{{1,{MAX_TOOL_NAME_LENGTH}}}$"
)


async def call_tool_with_meta(
    session: "ClientSession",
    tool_name: str,
    arguments: Dict[str, Any],
    read_timeout_seconds: timedelta,
    meta: Dict[str, Any],
) -> "CallToolResult":
    """Call MCP session call_tool, passing meta if the SDK supports it.

    Older MCP SDK versions do not accept a meta parameter; this function
    falls back to calling without meta in that case.
    """
    if meta:
        structlogger.debug(
            "mcp_agent.execute_mcp_tool.meta_keys",
            tool_name=tool_name,
            meta_keys=list(meta.keys()),
        )
        try:
            return await session.call_tool(
                tool_name,
                arguments,
                read_timeout_seconds=read_timeout_seconds,
                meta=meta,
            )
        except TypeError:
            # SDK version does not support meta parameter
            pass
    return await session.call_tool(
        tool_name,
        arguments,
        read_timeout_seconds=read_timeout_seconds,
    )


def mcp_server_exists(mcp_server: str) -> bool:
    """Check if an MCP server exists in the configured endpoints.

    Args:
        mcp_server: The name of the MCP server to check.

    Returns:
        True if the MCP server exists, False otherwise.
    """
    from rasa.core.config.configuration import Configuration

    endpoints = Configuration.get_instance().endpoints
    if (mcp_server_list := endpoints.mcp_servers) is None:
        return False

    mcp_server_names = [server.name for server in mcp_server_list]
    return mcp_server in mcp_server_names


def build_mcp_meta(
    meta_map_config: Optional["MCPMetaMapConfig"],
    runtime_values: Dict[str, Any],
) -> Dict[str, Any]:
    """Build the _meta dict for an MCP tool call from config and runtime values.

    Static entries are added first. ``from_slots`` (keyed by slot name) and
    ``from_memory`` (keyed by memory field name) are applied after that, so a
    runtime value replaces a static entry with the same ``param``. A missing
    runtime value is sent as ``None``.
    """
    if not meta_map_config:
        return {}
    meta: Dict[str, Any] = {}
    if meta_map_config.static:
        meta.update(meta_map_config.static)
    if meta_map_config.from_slots:
        for slot_entry in meta_map_config.from_slots:
            meta[slot_entry.param] = runtime_values.get(slot_entry.slot)
    if meta_map_config.from_memory:
        for memory_entry in meta_map_config.from_memory:
            # Later entries win when multiple fields map to the same param.
            meta[memory_entry.param] = runtime_values.get(memory_entry.field)
    return meta
