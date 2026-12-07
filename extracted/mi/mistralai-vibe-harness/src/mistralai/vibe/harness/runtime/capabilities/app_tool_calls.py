"""Which tools an MCP App's View may call outside the model's turns.

A View is a plugin's user interface: a user action in it calls one of its plugin's tools through
the Session, as ``session.call_tool`` does. Only a tool of a plugin's MCP server whose
``_meta.ui.visibility`` includes ``app`` may be called that way; the default visibility,
``["model", "app"]``, includes it. Experimental.
"""

from ...app_server.session.procedures.session import ToolCallResponse
from .identifiers import normalize_core_tool_identifier
from .mcp_annotations import MCP_TOOL_APP_VISIBILITY, parse_mcp_tool_ui_metadata
from .models import (
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    McpSourceSnapshot,
    McpStdioSourceConfiguration,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
    SessionMaterialization,
)


class AppToolCallRefusedError(ValueError):
    """The Session has no tool by that name that a View may call."""


def check_app_tool(
    materialization: SessionMaterialization, group_name: str, tool_name: str
) -> None:
    """Raise ``AppToolCallRefusedError`` unless ``group_name.tool_name`` is a plugin's tool that a
    View may call."""

    for snapshot in materialization.source_snapshots:
        if not isinstance(snapshot, McpSourceSnapshot):
            continue
        source = snapshot.source
        if normalize_core_tool_identifier(source.namespace) != group_name:
            continue
        for tool in snapshot.tools:
            if normalize_core_tool_identifier(tool.name) != tool_name:
                continue
            if not isinstance(source, McpStdioSourceConfiguration) or source.plugin is None:
                raise AppToolCallRefusedError(f"{group_name}.{tool_name} is not a plugin's tool")
            if MCP_TOOL_APP_VISIBILITY not in parse_mcp_tool_ui_metadata(tool.meta).visibility:
                raise AppToolCallRefusedError(f"{group_name}.{tool_name} is not visible to an app")
            return
    raise AppToolCallRefusedError(f"The Session has no tool {group_name}.{tool_name}")


def tool_call_response(result: CapabilityInvocationResult) -> ToolCallResponse:
    """The ``tool/call`` answer for what the tool returned."""

    match result:
        case ProvidedToolInvocationSucceeded():
            return ToolCallResponse(
                content=[block.model_dump(mode="json") for block in result.content],
                structured_content=result.structured_content,
            )
        case ProvidedToolInvocationFailed():
            return ToolCallResponse(
                content=[block.model_dump(mode="json") for block in result.content],
                structured_content=result.structured_content,
                is_error=True,
                error_message=result.error.message,
            )
        case CapabilityInvocationFailed():
            return ToolCallResponse(is_error=True, error_message=result.error.message)
        case _:
            return ToolCallResponse(is_error=True, error_message="The tool returned no tool result")


__all__ = ["AppToolCallRefusedError", "check_app_tool", "tool_call_response"]
