"""Capture the per-response custom-tool offer before tool calls run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

from rasa.mantle.content.responses import ResponseRegistry
from rasa.mantle.llm.custom_tool_schemas import visible_custom_tool_names_for_skill
from rasa.mantle.orchestration.custom_tools.constraints import ResponseToolOffer
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.mcp_runtime import MCPRuntime


@dataclass(frozen=True)
class ResponseOfferDeps:
    """Collaborators needed to compute the custom-tool offer for a model response."""

    skill_catalog: SkillCatalog
    lifecycle: SkillLifecycle
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]]
    response_registry: ResponseRegistry
    mcp_runtime: Optional[MCPRuntime] = None


def build_response_tool_offer(
    tracker_handle: TrackerHandle,
    *,
    deps: ResponseOfferDeps,
    knowledge_searched: bool = False,
) -> ResponseToolOffer:
    """Return the custom-tool offer for this model response.

    Captured once, before any call in the response runs. See
    :class:`ResponseToolOffer`.

    Args:
        tracker_handle: Live tracker for the current turn.
        deps: Collaborators for catalog, memory, local tools, and MCP runtime.
        knowledge_searched: When true, the offer contains no custom tools.

    Returns:
        The offer for the active skill and target. Names are empty after a
        knowledge search or when no skill is active.
    """
    active_skill_id, _ = tracker_handle.memory_scope()
    target_id = tracker_handle.active_target_id or ""
    memory_values = dict(deps.lifecycle.current_memory_values(tracker_handle))
    if knowledge_searched or not active_skill_id:
        return ResponseToolOffer(
            skill_id=active_skill_id or "",
            target_id=target_id,
            tool_names=frozenset(),
            memory_values=memory_values,
        )
    mcp_schemas = (
        deps.mcp_runtime.mcp_tool_schemas if deps.mcp_runtime is not None else None
    )
    tool_names = frozenset(
        visible_custom_tool_names_for_skill(
            deps.skill_catalog,
            active_skill_id,
            target_id,
            deps.tool_funcs,
            memory_values,
            mcp_schemas,
            deps.response_registry,
        )
    )
    return ResponseToolOffer(
        skill_id=active_skill_id,
        target_id=target_id,
        tool_names=tool_names,
        memory_values=memory_values,
    )
