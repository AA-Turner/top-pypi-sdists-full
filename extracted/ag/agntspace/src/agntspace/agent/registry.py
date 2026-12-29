"""Tool & Integration Registry — single source of truth.

Tools and integrations self-register. The system prompt, tool definitions,
and contract enforcement are all built dynamically from this registry.

Adding a new integration:
    registry.register_integration("gcal", lambda: gcal.is_connected, "Google Calendar")
    registry.register_tool(
        name="list_events",
        description="List upcoming calendar events",
        handler=gcal_handler,
        integration="gcal",
        contract_action="read_calendar",
        input_schema={...},
    )

That's it. The agent automatically knows about it.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

_CACHE_TTL = 60  # seconds — integration status cache lifetime


@dataclass
class ToolDef:
    """A registered tool."""

    name: str
    description: str
    input_schema: dict
    handler: Callable[..., Any] | None  # sync handler; None for async-only tools
    async_handler: Callable[..., Any] | None = None  # async version for direct await
    integration: str | None = None  # which integration this belongs to
    contract_action: str | None = None  # action name for contract check
    category: str = ""  # grouping for prompt display
    namespace: str = "misc"  # semantic namespace for filtering; see `agent/namespaces.py`


@dataclass
class IntegrationDef:
    """A registered integration."""

    name: str
    display_name: str
    description: str
    status_fn: Callable[[], bool]  # returns True if connected
    tools: list[str] = field(default_factory=list)
    # Bots A2 (2026-09-02): the user can connect this in Settings. Its tools
    # stay OFFERED while disconnected (flagged in the description) so a call
    # returns the structured not_connected refusal that drives the chat
    # connect card — a hidden tool can only produce "I have no such tool",
    # which is true and unhelpful, and a connect card never fires.
    connectable: bool = False
    # ARMS Phase 6 (2026-11-04): an app outside AgntSpace that the agent
    # reaches (a mail account, the agent's browser and the sites signed in to
    # it). The system map, Home's apps count and /connections list exactly
    # these; internal subsystems (vault, memory, finance, …) are not apps.
    # Separate from ``connectable`` on purpose: that one keeps the tools
    # offered while disconnected (the connect card), a different question.
    external: bool = False


class ToolRegistry:
    """Central registry for tools and integrations.

    All tools register here. The system prompt, LLM tool definitions,
    and contract enforcement are built from this registry.
    """

    def __init__(self) -> None:
        self._tools: dict[str, ToolDef] = {}
        self._integrations: dict[str, IntegrationDef] = {}
        self._contract: Any = None  # set later to avoid circular imports
        self._mcp_client: Any = None  # MCPClientManager, set post-init
        self._namespace_resolver: Any = None  # NamespaceResolver, set post-init
        # Caches — avoid calling status_fn() on every message
        self._tool_defs_cache: list[dict] | None = None
        self._tool_defs_cache_time: float = 0
        self._connected_cache: list[str] | None = None
        self._connected_cache_time: float = 0
        # B7: per-mode dict {"full": str, "compact": str} (None = cold; the
        # invalidation site below just resets to None either way).
        self._capabilities_cache: dict[str, str] | None = None
        self._capabilities_cache_time: float = 0

    def set_contract(self, contract: Any) -> None:
        """Set the contract enforcer for tool execution."""
        self._contract = contract

    def set_namespace_resolver(self, resolver: Any) -> None:
        """Attach the `NamespaceResolver` so tool registrations can auto-resolve
        their namespace from the YAML map. Call this BEFORE populating the
        registry so tools pick up the right namespace at registration time.
        """
        self._namespace_resolver = resolver
        self._tool_defs_cache = None

    # ── Registration ──

    def register_tool(
        self,
        name: str,
        description: str,
        input_schema: dict,
        handler: Callable[..., Any] | None,
        integration: str | None = None,
        contract_action: str | None = None,
        category: str = "",
        async_handler: Callable[..., Any] | None = None,
        namespace: str | None = None,
    ) -> None:
        """Register a tool. If integration is specified, links to it.

        ``namespace`` follows a 3-step resolution: (1) explicit kwarg wins,
        (2) otherwise look up the tool in the `NamespaceResolver` YAML map,
        (3) otherwise fall back to ``misc``. Callers can always override by
        passing an explicit namespace — useful for plugin-registered tools.
        """
        resolved_ns = namespace
        if not resolved_ns and self._namespace_resolver is not None:
            try:
                resolved_ns = self._namespace_resolver.namespace_for(name)
            except Exception:
                resolved_ns = None
        # 2026-05-09: warn on collision. Without this, plugin A registers
        # `send_email`, plugin B registers the same name, and B silently
        # wins — A is gone with no signal. Same architectural class as the
        # receipt-image FileTypeRegistry hijack pre-fix. Logging instead of
        # raising preserves legitimate hot-reload behavior; the user sees
        # the issue in the log without the loader breaking.
        prior = self._tools.get(name)
        if prior is not None:
            prior_int = prior.integration or "core"
            new_int = integration or "core"
            if prior_int != new_int:
                log.warning(
                    "tool registration collision: '%s' previously claimed by integration '%s', now overridden by '%s' — "
                    "second registration wins, but the conflict is silent to the agent. Rename one or use distinct integration scopes.",
                    name, prior_int, new_int,
                )
        self._tools[name] = ToolDef(
            name=name,
            description=description,
            input_schema=input_schema,
            handler=handler,
            async_handler=async_handler,
            integration=integration,
            contract_action=contract_action,
            category=category,
            namespace=resolved_ns or "misc",
        )
        if integration and integration in self._integrations:
            self._integrations[integration].tools.append(name)
        self._tool_defs_cache = None  # invalidate
        log.debug(
            "Tool registered: %s (integration: %s, namespace: %s)",
            name, integration or "core", resolved_ns or "misc",
        )

    def register_integration(
        self,
        name: str,
        display_name: str,
        description: str,
        status_fn: Callable[[], bool],
        *,
        connectable: bool = False,
        external: bool = False,
    ) -> None:
        """Register an integration with a live status check. ``connectable``
        keeps its tools offered while disconnected; ``external`` marks an app
        outside AgntSpace (see IntegrationDef)."""
        self._integrations[name] = IntegrationDef(
            name=name,
            display_name=display_name,
            description=description,
            status_fn=status_fn,
            connectable=connectable,
            external=external,
        )
        self._tool_defs_cache = None  # invalidate
        self._connected_cache = None
        self._capabilities_cache = None
        log.debug("Integration registered: %s", name)

    # ── For LLM ──

    def get_tool_definitions(
        self,
        *,
        namespaces: frozenset[str] | set[str] | None = None,
    ) -> list[dict]:
        """Get tool definitions in the format expected by the LLM.

        Only includes tools whose integration is connected (or core tools).
        Cached for up to 60s to avoid calling status_fn() on every message.

        Args:
            namespaces: when set, only include tools whose namespace is in
                this set (plus external MCP tools and always-misc tools).
                When None, return all tools (existing behavior — default
                everywhere except the orchestrator's namespace-narrowing
                path, which passes an explicit set).
        """
        now = time.monotonic()
        if namespaces is None and self._tool_defs_cache is not None and (now - self._tool_defs_cache_time) < _CACHE_TTL:
            return self._tool_defs_cache

        # Misc is always included so unlisted tools never get silently
        # hidden during rollout. Explicit opt-out would be a future
        # configuration — for now, misc is a safety net.
        ns_filter: set[str] | None = None
        if namespaces is not None:
            ns_filter = set(namespaces) | {"misc"}

        definitions = []
        for tool in self._tools.values():
            # Skip tools whose integration is disconnected — unless the user
            # can connect it (A2): those stay offered, marked, so a call yields
            # the structured refusal + connect card instead of silence.
            description = tool.description
            if tool.integration:
                integration = self._integrations.get(tool.integration)
                if integration and not integration.status_fn():
                    if not integration.connectable:
                        continue
                    description = (
                        f"{description} [NOT CONNECTED: {integration.display_name} is not set up. "
                        "Calling this returns how the user can connect it; never guess what it "
                        "would have returned.]"
                    )
            if ns_filter is not None and tool.namespace not in ns_filter:
                continue
            definitions.append({
                "name": tool.name,
                "description": description,
                "input_schema": tool.input_schema,
            })
        # Append external MCP tools — always included (they have no namespace
        # in our taxonomy and are already opt-in via MCP server config).
        if self._mcp_client:
            for ext in self._mcp_client.get_external_tool_definitions():
                definitions.append({
                    "name": ext["name"],
                    "description": ext.get("description", ""),
                    "input_schema": ext.get("input_schema", {"type": "object", "properties": {}}),
                })
        if namespaces is None:
            self._tool_defs_cache = definitions
            self._tool_defs_cache_time = now
        return definitions

    def get_contract_filtered_definitions(self) -> list[dict]:
        """Get tool definitions excluding contract-blocked tools.

        Unlike ``get_tool_definitions`` (which is integration-aware but
        contract-blind), this method additionally removes any tool whose
        ``contract_action`` is set to *block* in the current CONTRACT.md.
        Use this for the main chat loop so the LLM never wastes a round
        calling a tool the contract will refuse.

        Confirmation-level tools are kept — the user may approve them.
        MCP tools are filtered under ``call_mcp_tool`` for their server, the
        same target every tool path checks them under (SEC-01).
        """
        all_defs = self.get_tool_definitions()
        if not self._contract:
            return all_defs

        filtered: list[dict] = []
        for defn in all_defs:
            action, integration = self.contract_target(defn["name"])
            if action:
                try:
                    result = self._contract.check(action, integration=integration)
                    if not result.allowed and not result.requires_confirmation:
                        log.debug(
                            "Hiding tool %s from LLM — contract blocks %s",
                            defn["name"], action,
                        )
                        continue
                except Exception:
                    pass  # Degrade gracefully — include the tool
            filtered.append(defn)
        return filtered

    def contract_target(self, name: str) -> tuple[str | None, str | None]:
        """``(contract_action, integration)`` a tool call is checked under.

        The ONE resolution the agent's tool paths share: an MCP tool resolves
        to ``call_mcp_tool`` for its server (``mcp/contract_action.py``) —
        never to "no action", which is how MCP calls skipped every gate
        before SEC-01 — and a registered tool to its declared action.
        ``(None, None)`` means the tool declares no action.
        """
        from agntspace.mcp.contract_action import is_mcp_tool, mcp_contract_target  # noqa: PLC0415

        if is_mcp_tool(name):
            return mcp_contract_target(name, self._mcp_client)
        tool = self._tools.get(name)
        if tool and tool.contract_action:
            return tool.contract_action, tool.integration
        return None, None

    def get_capabilities_text(self, mode: str = "full") -> str:
        """Build the capabilities section for the system prompt (cached 60s).

        ``mode`` (B7, 2026-07-20):

        - ``full`` — legacy: every tool gets a ``- **name**: description``
          bullet. On cloud tool-bearing calls those same descriptions ALSO
          ride in the tools JSON — the audit measured ~27K chars of pure
          duplication in the stable prefix.
        - ``compact`` — category headers + tool-name lists + integration
          descriptions + the Reporting block, WITHOUT per-tool bullets.
          Semantics live in the tool schemas the model receives anyway;
          the section keeps the map, drops the duplicate legend.

        The mode is strategy — chosen by ``capabilities_mode`` in the
        skill-catalog YAML (shipped: compact; code fallback: full so a
        missing YAML changes nothing). Cached per mode.
        """
        if mode not in ("full", "compact"):
            mode = "full"
        now = time.monotonic()
        cached = self._capabilities_cache
        if (
            isinstance(cached, dict)
            and mode in cached
            and (now - self._capabilities_cache_time) < _CACHE_TTL
        ):
            return cached[mode]

        lines = [
            "# Capabilities",
            "",
            "You have tools available. Use them proactively when the user's request "
            "requires action — don't just describe what you could do, actually do it.",
            "",
        ]

        # Group tools by category/integration
        categories: dict[str, list[ToolDef]] = {}
        for tool in self._tools.values():
            key = tool.category or tool.integration or "core"
            categories.setdefault(key, []).append(tool)

        for cat, tools in categories.items():
            # Get integration info if this is an integration category
            integration = self._integrations.get(cat)
            if integration:
                header = f"## {integration.display_name}"
                desc = integration.description
            else:
                header = f"## {cat.title()}"
                desc = ""

            tool_names = ", ".join(t.name for t in tools)
            lines.append(f"{header} (Tools: {tool_names})")
            if desc:
                lines.append(desc)
            if mode == "full":
                for tool in tools:
                    lines.append(f"- **{tool.name}**: {tool.description}")
            lines.append("")

        lines.extend([
            "## Reporting",
            "",
            "After completing any action (tool use, task, search, email operation), briefly report:",
            "1. **What you did** — one sentence summary of the action taken",
            "2. **Result** — what happened (success, data found, error)",
            "3. **Next steps** — if there are follow-up actions the user should take or approve",
            "",
            "Keep reports concise. Don't just say \"Done\" — tell the user what was actually done.",
            "",
        ])

        result = "\n".join(lines)
        # Per-mode cache dict (B7). A stale-or-string legacy cache value is
        # replaced wholesale; both modes share one TTL window.
        cache = self._capabilities_cache
        if not isinstance(cache, dict) or (now - self._capabilities_cache_time) >= _CACHE_TTL:
            cache = {}
        cache[mode] = result
        self._capabilities_cache = cache
        self._capabilities_cache_time = now
        return result

    def get_connected_integrations(self) -> list[str]:
        """Get list of currently connected integrations (cached 60s)."""
        now = time.monotonic()
        if self._connected_cache is not None and (now - self._connected_cache_time) < _CACHE_TTL:
            return self._connected_cache

        connected = []
        for integration in self._integrations.values():
            try:
                if integration.status_fn():
                    tool_names = ", ".join(integration.tools) if integration.tools else "no tools"
                    connected.append(f"{integration.display_name} ({tool_names})")
            except Exception:
                pass
        self._connected_cache = connected
        self._connected_cache_time = now
        return connected

    # ── Execution ──

    def execute(self, tool_name: str, tool_input: dict) -> dict[str, Any]:
        """Execute a tool with contract enforcement."""
        tool = self._tools.get(tool_name)
        if not tool:
            return {"error": f"Unknown tool: {tool_name}"}

        # Contract check. Confirm-tier is strictly refused here (fail
        # closed): this sync entry point has no confirmation channel — the
        # gated paths are Agent._execute_tool / _execute_local_tool /
        # Orchestrator._dispatch_with_tools, which route confirm-tier calls
        # through the ConfirmationGate (2026-08-04).
        if tool.contract_action and self._contract:
            result = self._contract.check(tool.contract_action, integration=tool.integration)
            if not result.allowed:
                return {"error": f"Contract blocked: {result.reason}"}
            if result.requires_confirmation:
                return {
                    "error": (
                        f"Action '{tool.contract_action}' requires user "
                        f"confirmation and no confirmation channel is "
                        f"available on this path. The action was NOT "
                        f"performed."
                    ),
                    "needs_confirmation": True,
                    "action": tool_name,
                    "reason": result.reason,
                }

        # Execute
        if tool.handler is None:
            # Async-only tool (handler=None, async_handler set) — this sync
            # entry point can't await it. Callers needing async-only tools
            # must go through Agent._dispatch_tool.
            return {"error": f"Tool '{tool_name}' is async-only; use the async dispatch path"}
        try:
            return tool.handler(tool_input)
        except Exception as e:
            log.exception("Tool execution failed: %s", tool_name)
            return {"error": str(e)}

    # ── Introspection ──

    def list_tools(self) -> list[dict]:
        """List all registered tools (for API/debug)."""
        return [
            {
                "name": t.name,
                "description": t.description,
                "integration": t.integration,
                "category": t.category,
                "contract_action": t.contract_action,
            }
            for t in self._tools.values()
        ]

    def list_integrations(self) -> list[dict]:
        """List all registered integrations with status."""
        result = []
        for i in self._integrations.values():
            try:
                connected = i.status_fn()
            except Exception:
                connected = False
            result.append({
                "name": i.name,
                "display_name": i.display_name,
                "description": i.description,
                "connected": connected,
                "tools": i.tools,
                # 2026-09-06: the /connections ("Plugins") page lists only what the
                # USER can connect; internal subsystems (vault, memory, …) are not plugins.
                "connectable": bool(i.connectable),
                # ARMS Phase 6: what every surface lists as an app.
                "external": bool(i.external),
            })
        return result
