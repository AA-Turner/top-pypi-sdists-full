"""Dispatch skill-defined custom and MCP tools for an LLM tool call."""

from __future__ import annotations

from typing import Any, Callable, Dict, Mapping, Optional

import structlog

from rasa.mantle.content.response_references import button_source_names_for_skill
from rasa.mantle.content.responses import ResponseRegistry
from rasa.mantle.memory.validation_tools import is_memory_validation_tool
from rasa.mantle.orchestration.custom_tools.constraints import (
    ResponseToolOffer,
    ToolConstraintsExecutor,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.mcp_runtime import MCPRuntime

structlogger = structlog.get_logger()


class CustomToolHandler:
    """Dispatch LLM calls to skill-defined local and MCP tools.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        response_registry: ResponseRegistry,
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        mcp_runtime: Optional[MCPRuntime],
        tool_constraints: ToolConstraintsExecutor,
    ) -> None:
        """Wire the handler to its collaborators."""
        self._skill_catalog = skill_catalog
        self._response_registry = response_registry
        self._tool_funcs = tool_funcs
        self._mcp_runtime = mcp_runtime
        self._tool_constraints = tool_constraints

    def is_builder_defined_tool(self, skill_id: str, tool_name: str) -> bool:
        """Return whether the skill exposes *tool_name* locally or via MCP import."""
        if tool_name in self._tool_funcs.get(skill_id, {}):
            return True
        return bool(
            self._mcp_runtime is not None
            and self._mcp_runtime.has_mcp_tool(skill_id, tool_name)
        )

    async def dispatch(
        self,
        *,
        tool_name: str,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
        memory_values: Mapping[str, Any],
        active_skill_id: str,
        active_target_id: str,
        tool_call_metadata: Optional[Mapping[str, Any]] = None,
        knowledge_searched: bool = False,
        response_offer: Optional[ResponseToolOffer] = None,
    ) -> str:
        """Delegate a gated builder tool to the tool execution runtime.

        Memory validation tools and tools that back a button source are internal
        and refused here, so the model cannot call them directly.
        """
        if is_memory_validation_tool(tool_name):
            structlogger.warning(
                "mantle.skill_executor.dispatch.memory_validation_tool.blocked",
                tool_name=tool_name,
            )
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' is internal and cannot be called directly."
            )
        if tool_name in button_source_names_for_skill(
            self._skill_catalog,
            self._response_registry,
            active_skill_id,
        ):
            structlogger.warning(
                "mantle.skill_executor.dispatch.button_source.blocked",
                tool_name=tool_name,
            )
            return format_engine_refusal_as_json(
                f"Tool '{tool_name}' is internal and cannot be called directly."
            )
        tools_for_skill = self._tool_funcs.get(active_skill_id, {})
        return await self._tool_constraints.dispatch_builder_tool(
            tool_name=tool_name,
            tool_args=tool_args,
            tracker_handle=tracker_handle,
            memory_values=memory_values,
            active_skill_id=active_skill_id,
            active_target_id=active_target_id,
            tool_func=tools_for_skill.get(tool_name),
            tool_call_metadata=tool_call_metadata,
            knowledge_searched=knowledge_searched,
            response_offer=response_offer,
        )
