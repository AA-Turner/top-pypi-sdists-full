"""Definition of the built-in ``complete`` tool."""

from __future__ import annotations

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.tool_names import TOOL_COMPLETE
from rasa.mantle.orchestration.tool_calls.builtin.definition import (
    BuiltinTool,
    no_arg_tool_parameters,
)
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext
from rasa.mantle.skills.complete_offer import should_offer_complete

COMPLETE_SCHEMA = AgentToolSchema(
    name=TOOL_COMPLETE,
    description=(
        "Call it with your closing reply once the skill's work is done and "
        "the user has the result, including when they say they are done or "
        "move on to another topic. If the task still needs an answer "
        "from the user, do not call it. A reply that does not give that "
        "answer does not end the task."
    ),
    parameters=no_arg_tool_parameters(),
    strict=False,
)


def complete_offered(context: ToolOfferContext) -> bool:
    """Return whether ``complete`` is offered on this model call."""
    if context.knowledge_searched or context.active_target_id is None:
        return False
    return should_offer_complete(
        context.bootstrap.skill_catalog, context.active_target_id
    )


def build_complete_schema(context: ToolOfferContext) -> AgentToolSchema | None:
    """Return the ``complete`` schema when the tool is offered."""
    if not complete_offered(context):
        return None
    return COMPLETE_SCHEMA


COMPLETE_TOOL = BuiltinTool(
    name=TOOL_COMPLETE,
    build_schema=build_complete_schema,
    offered=complete_offered,
)
