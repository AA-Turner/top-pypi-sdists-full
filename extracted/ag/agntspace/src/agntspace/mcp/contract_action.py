"""The contract action every MCP tool call is checked under (SEC-01, 2026-12-27).

A tool on a connected MCP server is opaque: AgntSpace cannot know whether it
reads, writes or sends, and the server's own description of it is text the
server wrote. Until 2026-12-27 the agent's tool paths skipped the contract
check, the confirmation gate, the untrusted-content escalation and the trust
check for every ``mcp_*`` name, so a reviewed server's tools ran unasked —
even in a turn that had just read an email or a web page (issue #596).

Every MCP call is now checked as ONE contract action, ``call_mcp_tool``, which
the shipped contract puts on the ``confirm`` tier. The integration passed with
it names the server (``mcp:<server>``), so the user can decide per server with
the contract's existing ``overrides:`` (``mcp:github: allow_send`` to stop
asking for one server they trust, ``mcp:mail: block_all`` to refuse one) —
the block tier and default-deny still decide first.

``is_mcp_tool`` is THE predicate: the dispatcher sends exactly these names to
the MCP client, and every gate resolves exactly these names to this action,
so the two can never disagree about which calls are MCP calls.
"""

from __future__ import annotations

from typing import Any

#: The prefix every MCP tool name carries (``mcp_{server}_{tool}``, built in
#: ``MCPClientManager.connect_server``).
MCP_TOOL_PREFIX = "mcp_"  # arch:deterministic — tool-name namespace, not policy

#: The contract action an MCP tool call is checked under. Its tier lives in
#: CONTRACT.md and its trust domain in trust-evolution/config/domains.yaml.
MCP_CONTRACT_ACTION = "call_mcp_tool"  # arch:deterministic — contract action identifier

#: Integration names for MCP calls: ``mcp:<server>``, or ``mcp`` when the
#: tool's server is not known (an unknown or pending tool, which the client
#: refuses anyway).
MCP_INTEGRATION = "mcp"  # arch:deterministic — integration identifier


def is_mcp_tool(tool_name: Any) -> bool:
    """True for a name the dispatcher routes to the MCP client."""
    return isinstance(tool_name, str) and tool_name.startswith(MCP_TOOL_PREFIX)


def mcp_server_of(tool_name: str, mcp_client: Any) -> str:
    """The server a visible or pending MCP tool belongs to; ``""`` when the
    client is absent or does not know the tool."""
    if mcp_client is None:
        return ""
    finder = getattr(mcp_client, "server_for_tool", None)
    if not callable(finder):
        return ""
    try:
        server = finder(tool_name)
    except Exception:  # noqa: BLE001 — an unknown server still gates as plain "mcp"
        return ""
    return server if isinstance(server, str) else ""


def mcp_integration(server: str) -> str:
    """The integration name the contract's ``overrides:`` key on."""
    return f"{MCP_INTEGRATION}:{server}" if server else MCP_INTEGRATION


def mcp_contract_target(tool_name: str, mcp_client: Any) -> tuple[str, str]:
    """``(contract_action, integration)`` for one MCP tool call."""
    return MCP_CONTRACT_ACTION, mcp_integration(mcp_server_of(tool_name, mcp_client))
