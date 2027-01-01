"""Build the tool list offered to the model for one completion call.

Each built-in definition decides whether it is offered. Custom and MCP tools
are appended afterwards, except after a knowledge search, which withholds
them. Builder constraints then drop disabled tools and apply description
overrides.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, List

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.config.builtin_tool_constraints import (
    BuiltinToolConstraint,
    builtin_tool_enabled,
    constraint_tool_description,
)
from rasa.mantle.llm.custom_tool_schemas import append_custom_tool_schemas
from rasa.mantle.llm.tool_emit import canonicalize_tool_schemas
from rasa.mantle.llm.tool_names import FRAMEWORK_TOOL_NAMES
from rasa.mantle.orchestration.tool_calls.builtin.registry import BUILTIN_TOOLS
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext


def build_llm_tools_from_offer_context(
    context: ToolOfferContext,
) -> List[AgentToolSchema]:
    """Build the gated tool schema list from a frozen offer context.

    Walks the built-in registry in offer order and asks each definition
    whether it is offered. Custom and MCP tools follow, unless
    ``search_knowledge`` already ran this turn.
    """
    constraints = context.bootstrap.agent.orchestrator.tool_constraints
    schemas: List[AgentToolSchema | Dict[str, Any]] = []

    for tool in BUILTIN_TOOLS:
        if not tool.offered(context):
            continue
        schema = tool.build_schema(context)
        if schema is not None:
            schemas.append(schema)

    if not context.knowledge_searched:
        _append_custom_tools(schemas, context)

    return _finalize_builtin_tool_schemas(
        canonicalize_tool_schemas(schemas), constraints
    )


def _append_custom_tools(
    schemas: List[AgentToolSchema | Dict[str, Any]],
    context: ToolOfferContext,
) -> None:
    """Append gated custom and MCP schemas for the active skill, if any."""
    skill_catalog = context.bootstrap.skill_catalog
    active_skill = (
        skill_catalog.owning_skill_for_target_id(context.active_target_id)
        if context.active_target_id
        else None
    )
    mcp_tool_schemas = (
        context.mcp_runtime.mcp_tool_schemas
        if context.mcp_runtime is not None
        else None
    )
    append_custom_tool_schemas(
        schemas,
        skill_catalog=skill_catalog,
        active_skill=active_skill,
        active_target_id=context.active_target_id,
        skill_tool_funcs=context.bootstrap.tool_funcs,
        custom_tool_schema=context.bootstrap.custom_tool_schema,
        mcp_tool_schemas=mcp_tool_schemas,
        response_registry=context.bootstrap.response_registry,
        memory_values=context.memory_values,
    )


def _finalize_builtin_tool_schemas(
    schemas: List[AgentToolSchema],
    constraints: Mapping[str, BuiltinToolConstraint],
) -> List[AgentToolSchema]:
    """Drop disabled built-ins and apply builder description overrides."""
    return _apply_builtin_description_overrides(
        _drop_disabled_builtin_tools(schemas, constraints), constraints
    )


def _drop_disabled_builtin_tools(
    schemas: List[AgentToolSchema],
    constraints: Mapping[str, BuiltinToolConstraint],
) -> List[AgentToolSchema]:
    """Remove built-in tools the builder turned off.

    Offer rules run first. ``enabled: true`` does not add a tool those rules
    withheld.
    """
    return [
        schema for schema in schemas if builtin_tool_enabled(constraints, schema.name)
    ]


def _apply_builtin_description_overrides(
    schemas: List[AgentToolSchema],
    constraints: Mapping[str, BuiltinToolConstraint],
) -> List[AgentToolSchema]:
    """Replace built-in tool descriptions when the builder set ``description``."""
    updated: List[AgentToolSchema] = []
    for schema in schemas:
        if schema.name not in FRAMEWORK_TOOL_NAMES:
            updated.append(schema)
            continue
        description = constraint_tool_description(
            constraints, schema.name, schema.description
        )
        if description == schema.description:
            updated.append(schema)
        else:
            updated.append(schema.model_copy(update={"description": description}))
    return updated
