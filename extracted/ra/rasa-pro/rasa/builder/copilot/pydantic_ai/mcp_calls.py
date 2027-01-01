"""How a Copilot run calls the builder's MCP server for its own agent."""

from __future__ import annotations

from typing import Any

try:
    from pydantic_ai import RunContext
    from pydantic_ai.mcp import CallToolFunc, ToolResult
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.mcp_server.constants import (
    MCP_META_AGENT_ID,
    MCP_META_BRANCH,
    MCP_META_DEPLOYMENT_ID,
    MCP_META_MODEL_SERVICE_AUTHORIZATION,
    MCP_TOOL_EVALUATE_AGENT,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext

# Retry budget of one MCP tool call. An ``MCPToolset`` left at ``None`` takes the
# agent's tool retries, which differ per agent, so every Copilot MCP toolset pins it.
MCP_TOOL_MAX_RETRIES = 1


async def call_mcp_tool_for_agent(
    ctx: RunContext[CopilotRunContext],
    call_tool: CallToolFunc,
    name: str,
    tool_args: dict[str, Any],
) -> ToolResult:
    """Name the run's agent and branch in the call's `_meta` for the MCP server.

    The MCP server serves every agent the builder hosts, so every Copilot agent
    and subagent that calls it passes this as its ``process_tool_call``.

    An ``evaluate_agent`` call also names the Studio deployment and carries the
    model service's bearer. No other tool gets the token.
    """
    metadata = {MCP_META_AGENT_ID: ctx.deps.agent_id} if ctx.deps.agent_id else None
    if metadata is not None and ctx.deps.workspace is not None:
        metadata[MCP_META_BRANCH] = ctx.deps.workspace.branch
    remote_eval = ctx.deps.remote_eval
    if (
        metadata is not None
        and name == MCP_TOOL_EVALUATE_AGENT
        and remote_eval is not None
    ):
        metadata[MCP_META_DEPLOYMENT_ID] = remote_eval.deployment_id
        metadata[MCP_META_MODEL_SERVICE_AUTHORIZATION] = (
            remote_eval.authorization.get_secret_value()
        )
    return await call_tool(name, tool_args, metadata=metadata)
