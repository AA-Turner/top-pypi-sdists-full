"""Definition of the built-in ``search_knowledge`` tool."""

from __future__ import annotations

from typing import Any

from rasa.mantle.llm.tool_names import TOOL_SEARCH_KNOWLEDGE
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext

_TOOL_FUNCTION = "function"


def search_knowledge_offered(context: ToolOfferContext) -> bool:
    """Return whether ``search_knowledge`` is offered on this model call."""
    return context.knowledge_search_is_offered()


def build_search_knowledge_schema(
    context: ToolOfferContext,
) -> dict[str, Any] | None:
    """Return the ``search_knowledge`` schema when the tool is offered.

    Offered whenever a knowledge base is configured. The model calls it to look
    up information it needs to answer the user; results come back as a tool
    message and the model may search again with a refined query before answering.
    """
    if not search_knowledge_offered(context):
        return None
    return {
        "type": _TOOL_FUNCTION,
        "function": {
            "name": TOOL_SEARCH_KNOWLEDGE,
            "description": (
                "Search the configured knowledge base for information needed to "
                "answer the user's question. Call this for informational questions "
                "before answering; you may call it again with a refined query."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "What to look up, as a natural-language query.",
                    }
                },
                "required": ["query"],
            },
        },
    }


SEARCH_KNOWLEDGE_TOOL = BuiltinTool(
    name=TOOL_SEARCH_KNOWLEDGE,
    build_schema=build_search_knowledge_schema,
    offered=search_knowledge_offered,
)
