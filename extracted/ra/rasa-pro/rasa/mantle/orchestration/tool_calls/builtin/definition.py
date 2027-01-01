"""One definition of a built-in tool: name, schema, and when it is offered.

The handler is bound later, when the dispatcher is built, because each
handler needs collaborators the definition itself must not import.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext

BuiltinSchema = AgentToolSchema | dict[str, Any]
"""A built-in schema, either canonical or the older OpenAI-shaped dict."""


@dataclass(frozen=True)
class BuiltinTool:
    """Name, schema, and offer rule for one built-in tool.

    ``build_schema`` and ``offered`` read only ``ToolOfferContext``. They
    must not import the executor or the orchestrator.
    """

    name: str
    build_schema: Callable[[ToolOfferContext], Optional[BuiltinSchema]]
    offered: Callable[[ToolOfferContext], bool]


def no_arg_tool_parameters() -> dict[str, Any]:
    """Return a JSON-schema object with no properties."""
    return {
        "type": "object",
        "properties": {},
        "required": [],
        "additionalProperties": False,
    }
