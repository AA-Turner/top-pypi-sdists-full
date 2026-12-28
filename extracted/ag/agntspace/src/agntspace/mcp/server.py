"""MCP Server — exposes AgntSpace tools via Model Context Protocol.

Any MCP-compatible client (Claude Desktop, other agents, IDE extensions)
can connect and use AgntSpace's tools: email, vault, tasks, journal, etc.

All tool calls are contract-enforced.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from mcp.server import Server
from mcp.types import (
    CallToolRequestParams,
    CallToolResult,
    ListResourcesResult,
    ListToolsResult,
    PaginatedRequestParams,
    ReadResourceRequestParams,
    ReadResourceResult,
    Resource,
    TextContent,
    TextResourceContents,
    Tool,
)

if TYPE_CHECKING:
    from agntspace.agent.tools import ToolExecutor
    from agntspace.vault.reader import VaultReader

log = logging.getLogger(__name__)


# Tools that are safe to expose under the ``read_only`` token scope.
# Conservative allowlist by design — anything not listed here is blocked
# with a clear error. Adding a tool requires auditing its side effects.
# Callers that MUTATE the vault, network, or external systems must NEVER
# be added here regardless of how innocuous they look.
READ_ONLY_TOOLS: frozenset[str] = frozenset({
    "vault_search",                  # read-only FTS over markdown
    "recall_memory",                 # reads consolidated memory files
    "deep_memory_recall",            # reads graph + daily files
    "query_memory_graph",            # pure graph query (no writes)
    "query_knowledge",               # unified read over graph + vault + memory
    "list_tasks",                    # list, no mutation
    "list_projects",                 # list, no mutation
    "list_subagents",                # list, no mutation
    "journal_read_today",            # reads today's journal
    "read_inbox",                    # IMAP read (marking-as-read is server-side, not ours)
    "read_email",                    # IMAP fetch
    "web_search",                    # external network query, no vault write
    "get_tool_result",               # in-process payload retrieval by handle, no vault write
})


def _is_tool_allowed_for_scope(tool_name: str, scope: str) -> bool:
    """Return True if ``tool_name`` is authorized under ``scope``.

    Intentionally simple — the full contract enforcer still runs on
    every call. Scope is a NARROWING filter applied BEFORE the contract,
    not a replacement for it.
    """
    if scope == "full":
        return True
    if scope == "read_only":
        return tool_name in READ_ONLY_TOOLS
    # Unknown scope — fail closed. ``tokens._normalize_scope`` should
    # have prevented this, but defense in depth.
    return False


def create_mcp_server(
    tool_executor: ToolExecutor,
    vault_path: Path | None = None,
    vault_reader: VaultReader | None = None,
    scope: str = "full",
) -> Server:
    """Create an MCP server that exposes AgntSpace tools.

    ``scope`` narrows the tool surface per-session. Each SSE connection
    gets its own Server instance built with the caller's scope, so scope
    is never shared across sessions. The stdio launcher always uses
    ``full`` since it's a trusted local subprocess spawned by the user.
    """
    from agntspace.agent.tools import TOOL_DEFINITIONS

    # Normalize / fail-closed on unknown scope values. The token store
    # already normalizes, but callers may pass raw strings.
    if scope not in ("full", "read_only"):
        log.warning("create_mcp_server: unknown scope %r, defaulting to read_only", scope)
        scope = "read_only"

    # Technical identifier stays "agntspace" — it's the JSON key clients
    # use in their MCP server config and renaming is a breaking change.
    # The other fields are what humans (and LLMs listing servers) see.
    try:
        from agntspace.api.routes.health import _get_version
        _ver = _get_version()
    except Exception:
        _ver = None

    # ── MCP 2.x handler shape ────────────────────────────────────────
    #
    # 1.x registered these by decorator (``@server.list_tools()``). 2.0.0
    # removed those attributes entirely — ``dir(Server)`` has no
    # ``list_tools`` / ``call_tool`` / ``list_resources`` / ``read_resource``
    # — and takes handlers as ``on_*`` constructor kwargs instead. Each
    # handler gained a leading ``ServerRequestContext`` and now returns a
    # typed ``*Result`` rather than a bare list.
    #
    # That is why the dependency was capped at ``<2`` on 2026-07-29: the
    # decorators raise at ``create_mcp_server()`` CALL time, not import time,
    # so an import smoke test passes while the server is dead. Any future
    # check on this module must actually call the factory.
    #
    # The camelCase field aliases survive (``Tool(inputSchema=...)``,
    # ``Resource(mimeType=...)`` both construct under 2.0.0), so the model
    # literals below are unchanged from the 1.x version.
    #
    # This is a PURE PORT. ``CallToolResult`` can carry ``is_error=True``,
    # which would be more honest than 1.x's habit of returning error strings
    # as ordinary content — but changing that is a behaviour change, and
    # bundling one into a major-version migration makes any breakage
    # ambiguous. Left as a deliberate follow-up.

    async def _on_list_tools(
        _ctx: Any, _params: PaginatedRequestParams | None,
    ) -> ListToolsResult:
        """List all tools the session is authorized to call.

        Filtering here (rather than showing everything and blocking at
        call time) gives the client's LLM an honest picture of what it
        can do — it won't waste tokens deliberating over a tool we'd
        reject anyway. Full-scope sessions still see everything.
        """
        tools = []
        for td in TOOL_DEFINITIONS:
            if not _is_tool_allowed_for_scope(td["name"], scope):
                continue
            tools.append(Tool(
                name=td["name"],
                description=td.get("description", ""),
                inputSchema=td.get("input_schema", {"type": "object", "properties": {}}),
            ))
        return ListToolsResult(tools=tools)

    async def _on_call_tool(
        _ctx: Any, params: CallToolRequestParams,
    ) -> CallToolResult:
        """Execute a tool call with scope filter + contract enforcement.

        Scope check runs BEFORE the contract — a read-only token must
        never even reach the contract enforcer with a write action, so
        the contract's audit trail stays clean of noise-blocks.

        The tool name and arguments arrive on ``params`` in 2.x; they were
        positional function arguments under the 1.x decorator.
        """
        name = params.name
        arguments = params.arguments or {}
        log.info("MCP tool call: %s (scope=%s)", name, scope)

        # Scope narrowing — read-only tokens can't invoke mutating tools.
        if not _is_tool_allowed_for_scope(name, scope):
            return CallToolResult(content=[TextContent(
                type="text",
                text=(
                    f"Error: Tool '{name}' is not available under token scope "
                    f"'{scope}'. Mint a full-scope token to use it."
                ),
            )])

        # ToolExecutor.execute() is sync — safe to call directly
        result = tool_executor.execute(name, arguments)

        if result.get("error"):
            return CallToolResult(content=[
                TextContent(type="text", text=f"Error: {result['error']}"),
            ])

        if result.get("needs_confirmation"):
            return CallToolResult(content=[TextContent(
                type="text",
                text=f"Confirmation required: {result.get('reason', 'Contract requires approval for this action')}",
            )])

        return CallToolResult(content=[
            TextContent(type="text", text=json.dumps(result, indent=2, default=str)),
        ])

    def _visible(path: str) -> bool:
        from agntspace.security.contract import ContractEnforcer
        from agntspace.security.vault_privacy import strict_enabled

        gate = getattr(tool_executor, "_contract", None)
        if not isinstance(gate, ContractEnforcer):
            # A server with no backing Vault can advertise its static descriptors.
            return vault_reader is None and vault_path is None
        if path.casefold().endswith("contract.md") and strict_enabled(gate.rules):
            return False
        return not any(gate.is_under_gated_dir(p) for p in (path, f"system/identity/{path}"))

    async def _collect_resources() -> list[Resource]:
        """List vault identity files as MCP resources."""
        resources = [
            Resource(
                uri="agntspace://vault/SOUL.md",
                name="Agent Identity (SOUL.md)",
                mimeType="text/markdown",
            ),
            Resource(
                uri="agntspace://vault/CONTRACT.md",
                name="User-Agent Contract",
                mimeType="text/markdown",
            ),
            Resource(
                uri="agntspace://vault/memory/MEMORY.md",
                name="Long-term Memory",
                mimeType="text/markdown",
            ),
            Resource(
                uri="agntspace://vault/USER.md",
                name="User Profile",
                mimeType="text/markdown",
            ),
        ]
        # Add KB schemas as resources if vault available
        _reader = vault_reader
        _vpath = vault_path
        if _reader and _reader.paths:
            kb_dir = _reader.paths.resolve("knowledge")
            if kb_dir.is_dir():
                for kb in kb_dir.iterdir():
                    schema = kb / "SCHEMA.md"
                    if kb.is_dir() and schema.exists():
                        resources.append(Resource(
                            uri=f"agntspace://vault/knowledge/{kb.name}/SCHEMA.md",
                            name=f"KB: {kb.name} (schema)",
                            mimeType="text/markdown",
                        ))
        elif _vpath:
            # Fallback: try agntspace-knowledge/ at root level
            kb_dir = _vpath.parent / "agntspace-knowledge"
            if not kb_dir.is_dir():
                kb_dir = _vpath / "knowledge"
            if kb_dir.is_dir():
                for kb in kb_dir.iterdir():
                    schema = kb / "SCHEMA.md"
                    if kb.is_dir() and schema.exists():
                        resources.append(Resource(
                            uri=f"agntspace://vault/knowledge/{kb.name}/SCHEMA.md",
                            name=f"KB: {kb.name} (schema)",
                            mimeType="text/markdown",
                        ))
        return [r for r in resources if _visible(str(r.uri).removeprefix("agntspace://vault/"))]

    async def _on_list_resources(
        _ctx: Any, _params: PaginatedRequestParams | None,
    ) -> ListResourcesResult:
        return ListResourcesResult(resources=await _collect_resources())

    async def _read_resource_text(uri: str) -> str:
        """Read a vault file as MCP resource."""
        # Parse uri: agntspace://vault/path
        path = str(uri).removeprefix("agntspace://vault/")
        if not _visible(path) or uri not in {str(r.uri) for r in await _collect_resources()}:
            return "Error: resource unavailable"
        _reader = vault_reader
        _vpath = vault_path
        if _reader:
            # Use reader's resolve which handles VaultPaths
            try:
                doc = _reader.read(path)
                return doc.raw
            except FileNotFoundError:
                # Try identity dir
                try:
                    doc = _reader.read(f"system/identity/{path}")
                    return doc.raw
                except FileNotFoundError:
                    pass
        elif _vpath:
            full_path = _vpath / path
            if not full_path.exists():
                full_path = _vpath / "system" / "identity" / path
            if full_path.exists():
                return full_path.read_text(encoding="utf-8")
        return f"Error: resource not found: {path}"

    async def _on_read_resource(
        _ctx: Any, params: ReadResourceRequestParams,
    ) -> ReadResourceResult:
        text = await _read_resource_text(str(params.uri))
        return ReadResourceResult(contents=[TextResourceContents(
            uri=params.uri,
            mimeType="text/markdown",
            text=text,
        )])

    server = Server(
        "agntspace",
        # 2.x types ``version`` as ``str`` with a "" default; ``_ver`` is
        # None when the version lookup fails, which pydantic rejects.
        version=_ver or "",
        instructions=(
            "AgntSpace — your personal MCP. Exposes your vault: long-term "
            "memory, knowledge graph (entities + facts), tasks, projects, "
            "goals, journal, and per-KB wiki. Every tool call is gated by "
            "your CONTRACT.md permissions. Read SOUL.md and USER.md first "
            "to ground answers in who the user is."
        ),
        website_url="https://agntspace.com",
        on_list_tools=_on_list_tools,
        on_call_tool=_on_call_tool,
        on_list_resources=_on_list_resources,
        on_read_resource=_on_read_resource,
    )

    return server
