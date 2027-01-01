"""Processor-owned runtime for MCP integrations."""

from __future__ import annotations

import asyncio
from collections.abc import Set
from datetime import timedelta
from typing import TYPE_CHECKING, Any, Mapping, Optional

import structlog

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.config.agent_spec import resolve_tool_timeout
from rasa.mantle.tools.mcp_connection_pool import MCPConnectionPool
from rasa.mantle.tools.mcp_import_spec import (
    MCPToolImport,
    MCPToolPattern,
    MCPToolReference,
    listed_tool_name_skip_reason,
    reject_conflicting_mcp_tool_name,
)
from rasa.mantle.tools.result import ToolResult
from rasa.shared.utils.mcp.server_connection import MCPServerConnection

if TYPE_CHECKING:
    from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
    from rasa.mantle.memory.memory_slice import MemorySlice

structlogger = structlog.get_logger()


class MCPRuntime:
    """Live MCP connections for one processor.

    Bootstrap holds import refs and server YAML. This object holds connections
    and the imported ``(skill, tool) → server / schema`` maps used at dispatch.

    For a skill ``banking`` importing ``mcp/core_banking:get_balance``::

        tool_to_server = {"banking": {"get_balance": "core_banking"}}
        mcp_tool_schemas = {
            "banking": {
                "get_balance": AgentToolSchema(
                    name="get_balance",
                    description="Return the balance for an account.",
                    parameters={
                        "type": "object",
                        "properties": {"account_id": {"type": "string"}},
                        "required": ["account_id"],
                    },
                    strict=False,
                )
            }
        }
    """

    def __init__(self, default_tool_timeout: Optional[float] = None) -> None:
        # Shared connection pool for all MCP servers.
        self.shared_connection_pool = MCPConnectionPool()

        # ``{skill_id: {tool_name: server_id}}`` — dispatch routing.
        self.tool_to_server: dict[str, dict[str, str]] = {}

        # ``{skill_id: {tool_name: tool_schema}}`` — allowlisted
        self.mcp_tool_schemas: dict[str, dict[str, AgentToolSchema]] = {}
        self._default_tool_timeout = resolve_tool_timeout(default_tool_timeout)

        # Drain state: ``close`` stops accepting calls, then waits for the ones
        # already running. ``_drained`` is set whenever ``_in_flight`` is zero.
        self._in_flight = 0
        self._closed = False
        self._drained = asyncio.Event()
        self._drained.set()

    def has_mcp_tool(self, skill_id: str, tool_name: str) -> bool:
        """Return whether *tool_name* is an imported MCP tool for *skill_id*."""
        return tool_name in self.tool_to_server.get(skill_id, {})

    def server_id_for(self, skill_id: str, tool_name: str) -> str:
        """Return the MCP server that provides *tool_name* for *skill_id*."""
        server_id = self.tool_to_server.get(skill_id, {}).get(tool_name)
        if server_id is None:
            raise RuntimeError(
                f"MCP tool {tool_name!r} is not imported by skill {skill_id!r}."
            )
        return server_id

    async def session_for(self, server_id: str) -> Any:
        """Return an active MCP session for *server_id*."""
        return await self.shared_connection_pool.get_connection(
            server_id
        ).ensure_active_session()

    async def prepare(self, static_data: "AgentBootstrap") -> None:
        """Connect imported servers, list tools, and bind allowlisted names."""
        mcp_tool_allowlist = static_data.mcp_tool_allowlist
        server_ids = {
            reference.server_id
            for references in mcp_tool_allowlist.values()
            for reference in references
        }
        if not server_ids:
            return

        settings = static_data.mcp_servers
        remote_tool_schemas_by_server: dict[str, dict[str, AgentToolSchema]] = {}
        prepared = False
        try:
            for server_id in sorted(server_ids):
                if settings is None or server_id not in settings.servers:
                    raise ValueError(
                        f"MCP server {server_id!r} is imported by a skill but is "
                        "missing from integrations.yml."
                    )
                config = settings.servers[server_id]
                connection = MCPServerConnection.from_config(
                    settings.to_connection_config(server_id)
                )
                await connection.connect()
                self.shared_connection_pool.add(server_id, connection, config)

                session = await connection.ensure_active_session()
                listed_tools = await session.list_tools()
                remote_tool_schemas_by_server[server_id] = {
                    tool.name: AgentToolSchema.from_mcp_tool(tool)
                    for tool in listed_tools.tools
                }

            self.tool_to_server, self.mcp_tool_schemas = _filter_imported_tools(
                mcp_tool_allowlist,
                remote_tool_schemas_by_server,
                static_data.tool_funcs,
            )
            prepared = True
        finally:
            # Close on Exception *and* BaseException (CancelledError) without
            # catching the latter. A cancelled prepare must not leave pooled
            # sessions open after a successful connect().
            if not prepared:
                await self.close()

    async def call_mcp_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Mapping[str, Any],
        *,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        memory_values: Optional[Mapping[str, Any]] = None,
        memory: Optional["MemorySlice"] = None,
    ) -> ToolResult:
        """Call an imported MCP tool through the shared connection pool.

        Pass ``memory`` to resolve ``meta_map.from_memory`` from the call scope,
        or ``memory_values`` when the caller already resolved field values.
        ``tool_call_metadata`` is then overlaid for this call's MCP ``_meta``
        only, and hook keys replace configured keys. Neither is written into
        tool arguments.
        """
        if self._closed:
            raise RuntimeError("MCP runtime is closed.")
        if memory is not None:
            from rasa.mantle.tools.mcp_meta import mcp_meta_runtime_values

            config = self.shared_connection_pool.get_config(server_id)
            memory_values = mcp_meta_runtime_values(config.meta_map, memory)
        self._in_flight += 1
        self._drained.clear()
        try:
            return await self._invoke_mcp_tool(
                server_id,
                tool_name,
                arguments,
                tool_call_metadata=tool_call_metadata,
                memory_values=memory_values,
            )
        finally:
            self._in_flight -= 1
            if self._in_flight == 0:
                self._drained.set()

    async def _invoke_mcp_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Mapping[str, Any],
        *,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        memory_values: Optional[Mapping[str, Any]] = None,
    ) -> ToolResult:
        from rasa.shared.utils.mcp.utils import build_mcp_meta, call_tool_with_meta

        config = self.shared_connection_pool.get_config(server_id)
        timeout_seconds = float(config.tool_timeout or self._default_tool_timeout)
        # Configured map first (static, then from_memory). Hook metadata is
        # already the MCP ``_meta`` dict; overlay it so hook keys replace
        # configured keys on collision.
        meta = build_mcp_meta(config.meta_map, dict(memory_values or {}))
        if tool_call_metadata:
            meta.update(tool_call_metadata)
            # Key names only. Values stay on the outbound MCP call.
            structlogger.debug(
                "mantle.mcp.tool_call_metadata",
                server_id=server_id,
                tool_name=tool_name,
                meta_keys=sorted(tool_call_metadata),
            )

        async with self.shared_connection_pool.lock_for(server_id):
            result = await call_tool_with_meta(
                await self.session_for(server_id),
                tool_name,
                dict(arguments),
                timedelta(seconds=timeout_seconds),
                meta,
            )

        if result.isError:
            structlogger.warning(
                "mantle.mcp.tool_call_failed",
                server_id=server_id,
                tool_name=tool_name,
                is_error=True,
            )
            raise RuntimeError(
                f"MCP tool {tool_name!r} on server {server_id!r} failed."
            )
        if result.structuredContent is not None:
            payload: Any = result.structuredContent
        else:
            payload = [content.model_dump() for content in result.content]
        return ToolResult(llm_response=payload)

    async def close(self) -> None:
        """Close all pooled connections after in-flight calls finish.

        Safe to call more than once. New calls are rejected once close starts.
        """
        self._closed = True
        await self._drained.wait()
        await self.shared_connection_pool.close()
        self.tool_to_server = {}
        self.mcp_tool_schemas = {}


def _filter_imported_tools(
    mcp_tool_allowlist: Mapping[str, tuple[MCPToolImport, ...]],
    remote_tool_schemas_by_server: Mapping[str, Mapping[str, AgentToolSchema]],
    skill_tool_funcs: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, AgentToolSchema]]]:
    """Keep imported tools and expand patterns against the listed names.

    Concrete imports fail when the named tool is missing. A pattern admits each
    listed name that :meth:`MCPToolPattern.matches`. A name that is not
    provider-safe is omitted. A collision with another import or with a name in
    *skill_tool_funcs* fails.
    """
    tool_to_server: dict[str, dict[str, str]] = {}
    mcp_tool_schemas: dict[str, dict[str, AgentToolSchema]] = {}
    for skill_id, references in mcp_tool_allowlist.items():
        local_tool_names = frozenset(skill_tool_funcs.get(skill_id, {}))
        skill_tool_to_server: dict[str, str] = {}
        skill_tool_schemas: dict[str, AgentToolSchema] = {}
        concrete_imports = [
            reference
            for reference in references
            if isinstance(reference, MCPToolReference)
        ]
        patterns = sorted(
            (
                reference
                for reference in references
                if isinstance(reference, MCPToolPattern)
            ),
            key=lambda pattern: (pattern.server_id, pattern.tool_name_prefix),
        )
        for reference in concrete_imports:
            server_tools = _listed_tools(
                skill_id, reference.server_id, remote_tool_schemas_by_server
            )
            tool_schema = server_tools.get(reference.tool_name)
            if tool_schema is None:
                raise ValueError(
                    f"MCP server {reference.server_id!r} does not expose imported "
                    f"tool {reference.tool_name!r} for skill {skill_id!r}."
                )
            skill_tool_to_server[reference.tool_name] = reference.server_id
            skill_tool_schemas[reference.tool_name] = tool_schema
        for pattern in patterns:
            server_tools = _listed_tools(
                skill_id, pattern.server_id, remote_tool_schemas_by_server
            )
            for tool_name in _admitted_pattern_names(
                skill_id,
                pattern,
                server_tools,
                skill_tool_to_server,
                local_tool_names,
            ):
                skill_tool_to_server[tool_name] = pattern.server_id
                skill_tool_schemas[tool_name] = server_tools[tool_name]
        if skill_tool_to_server:
            tool_to_server[skill_id] = skill_tool_to_server
            mcp_tool_schemas[skill_id] = skill_tool_schemas
    return tool_to_server, mcp_tool_schemas


def _listed_tools(
    skill_id: str,
    server_id: str,
    remote_tool_schemas_by_server: Mapping[str, Mapping[str, AgentToolSchema]],
) -> Mapping[str, AgentToolSchema]:
    """Return the tools *server_id* listed, or raise when it was not connected."""
    server_tools = remote_tool_schemas_by_server.get(server_id)
    if server_tools is None:
        raise ValueError(
            f"Skill {skill_id!r} references unconfigured MCP server {server_id!r}."
        )
    return server_tools


def _admitted_pattern_names(
    skill_id: str,
    pattern: MCPToolPattern,
    server_tools: Mapping[str, AgentToolSchema],
    skill_tool_to_server: Mapping[str, str],
    local_tool_names: Set[str],
) -> list[str]:
    """Return listed names *pattern* adds, or fail on a name collision.

    *skill_tool_to_server* holds the names already admitted for the skill. A
    name already admitted from the same server is kept once. A name that is too
    long or not provider-safe is omitted. ``matches`` is the only matching step.
    """
    pattern_label = pattern.import_reference()
    matched_names = sorted(
        tool_name for tool_name in server_tools if pattern.matches(tool_name)
    )
    if not matched_names:
        structlogger.warning(
            "mantle.mcp.import_pattern.no_match",
            skill_id=skill_id,
            server_id=pattern.server_id,
            pattern=pattern_label,
        )
        return []

    admitted_names: list[str] = []
    for tool_name in matched_names:
        if skill_tool_to_server.get(tool_name) == pattern.server_id:
            continue
        skip_reason = listed_tool_name_skip_reason(tool_name)
        if skip_reason is not None:
            structlogger.warning(
                "mantle.mcp.import_pattern.skipped",
                skill_id=skill_id,
                server_id=pattern.server_id,
                pattern=pattern_label,
                tool_name=tool_name,
                reason=skip_reason,
            )
            continue
        reject_conflicting_mcp_tool_name(
            skill_id,
            pattern_label,
            tool_name,
            seen_tool_names=skill_tool_to_server.keys(),
            local_tool_names=local_tool_names,
        )
        admitted_names.append(tool_name)
    structlogger.info(
        "mantle.mcp.import_pattern.resolved",
        skill_id=skill_id,
        server_id=pattern.server_id,
        pattern=pattern_label,
        tool_count=len(admitted_names),
        tool_names=admitted_names,
    )
    return admitted_names
