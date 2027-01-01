"""Definition of the built-in ``cannot_help`` tool."""

from __future__ import annotations

from typing import Any

from rasa.mantle.llm.tool_names import TOOL_CANNOT_HELP
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext

_TOOL_FUNCTION = "function"


def cannot_help_offered(context: ToolOfferContext) -> bool:
    """Return whether ``cannot_help`` is offered on this model call."""
    return context.knowledge_searched or not context.knowledge_search_is_offered()


def build_cannot_help_schema(context: ToolOfferContext) -> dict[str, Any] | None:
    """Return the ``cannot_help`` schema when the tool is offered.

    The model calls this only when neither the active skill nor any available
    routable skill can fulfil the request. An in-domain informational gap gets a
    "not certain" reply, not a decline. ``in_domain`` selects the request type:
    ``true`` when the request is within the agent's domain but not a supported
    task (in-domain out-of-scope), ``false`` when it is unrelated to the agent's
    domain (out-of-domain out-of-scope). Dispatch activates the bundled,
    builder-customizable decline skill, which utters the matching decline and
    ends the turn.
    """
    if not cannot_help_offered(context):
        return None
    return {
        "type": _TOOL_FUNCTION,
        "function": {
            "name": TOOL_CANNOT_HELP,
            "description": (
                "Call this when the user asks for something no active or listed "
                "routable skill can answer or act on. The engine sends the "
                "decline, so do not write one in the reply. Set in_domain true "
                "when the request is about what this agent does but it cannot "
                "perform that task, and false when the request is unrelated to "
                "this agent's domain. If a knowledge search found nothing, say "
                "you are not certain instead."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "in_domain": {
                        "type": "boolean",
                        "description": (
                            "True if the request is within this agent's domain "
                            "but unsupported; False if outside its domain."
                        ),
                    }
                },
                "required": ["in_domain"],
            },
        },
    }


CANNOT_HELP_TOOL = BuiltinTool(
    name=TOOL_CANNOT_HELP,
    build_schema=build_cannot_help_schema,
    offered=cannot_help_offered,
)
