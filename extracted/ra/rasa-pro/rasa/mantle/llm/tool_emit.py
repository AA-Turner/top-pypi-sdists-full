"""Emit offered tool schemas in the cache order the model sees.

Offer order and emit order are different. The registry appends built-ins in
the order a turn decides them; this module sorts the emitted list so the
cached prefix stays stable.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Sequence, Tuple

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.tool_names import (
    TOOL_ACTIVATE,
    TOOL_CANCEL,
    TOOL_CANNOT_HELP,
    TOOL_COMPLETE,
    TOOL_ENTER,
    TOOL_LISTEN,
    TOOL_RESOLVE_TOOL_CONFIRMATION,
    TOOL_SEARCH_KNOWLEDGE,
    TOOL_SET_MEMORY,
)

# Offered tools keep this order so the cached prefix runs up to the first
# tool that is absent or whose schema changed. Tools that change least often
# come first. Builder tools sit between listen and enter, in the order
# visible_custom_tool_names gives them. Dynamic tools, whose definitions
# change during a conversation, are shown last.
_TOOLS_BEFORE_BUILDER: Tuple[str, ...] = (
    TOOL_SEARCH_KNOWLEDGE,
    TOOL_CANNOT_HELP,
    TOOL_CANCEL,
    TOOL_COMPLETE,
    TOOL_LISTEN,
)
_TOOLS_AFTER_BUILDER: Tuple[str, ...] = (
    TOOL_ENTER,
    TOOL_ACTIVATE,
    TOOL_SET_MEMORY,
    TOOL_RESOLVE_TOOL_CONFIRMATION,
)
_BUILDER_TOOL_INDEX = len(_TOOLS_BEFORE_BUILDER)
_TOOL_INDEX: Dict[str, int] = {
    **{name: index for index, name in enumerate(_TOOLS_BEFORE_BUILDER)},
    **{
        name: _BUILDER_TOOL_INDEX + 1 + index
        for index, name in enumerate(_TOOLS_AFTER_BUILDER)
    },
}


def canonicalize_tool_schemas(
    schemas: Sequence[AgentToolSchema | Mapping[str, Any]],
) -> List[AgentToolSchema]:
    """Normalize mixed built-in dicts / ``AgentToolSchema`` to the canonical type."""
    return [
        schema
        if isinstance(schema, AgentToolSchema)
        else _builtin_agent_tool_schema(schema)
        for schema in schemas
    ]


def emit_litellm_tools(
    schemas: Sequence[AgentToolSchema | Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    """Convert canonical schemas (or OpenAI dicts) to LiteLLM/OpenAI JSON.

    Tools follow a fixed sequence, and only the tools passed in are emitted.
    The tool list is the start of the cached prefix.
    """
    emitted = [
        _to_litellm_tool(schema) for schema in canonicalize_tool_schemas(schemas)
    ]
    # Stable sort: builder tools share one index and keep the order they came in.
    return sorted(
        emitted,
        key=lambda tool: _TOOL_INDEX.get(_emitted_tool_name(tool), _BUILDER_TOOL_INDEX),
    )


def _to_litellm_tool(schema: AgentToolSchema) -> Dict[str, Any]:
    """Emit the LiteLLM/OpenAI JSON the completion API expects."""
    return schema.to_litellm_json_format()


def _builtin_agent_tool_schema(schema: Mapping[str, Any]) -> AgentToolSchema:
    """Lift a hard-coded OpenAI-shaped built-in schema into the canonical type."""
    return AgentToolSchema.from_litellm_json_format(dict(schema))


def _emitted_tool_name(tool: Mapping[str, Any]) -> str:
    """Return the function name of one emitted LiteLLM tool."""
    return str(tool["function"]["name"])
