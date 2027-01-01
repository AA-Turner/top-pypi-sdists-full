"""Definition of the built-in ``cancel`` tool."""

from __future__ import annotations

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.tool_names import TOOL_CANCEL
from rasa.mantle.orchestration.tool_calls.builtin.definition import (
    BuiltinTool,
    no_arg_tool_parameters,
)
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext

CANCEL_SCHEMA = AgentToolSchema(
    name=TOOL_CANCEL,
    description=(
        "Abandon the active skill only when the user clearly cancels the whole "
        "task. Declining an optional step or follow-up, or asking to return "
        "to the task, does not cancel it. If the scope is unclear, ask before "
        "cancelling."
    ),
    parameters=no_arg_tool_parameters(),
    strict=False,
)


def cancel_offered(context: ToolOfferContext) -> bool:
    """Return whether ``cancel`` is offered on this model call."""
    return not context.knowledge_searched and context.active_target_id is not None


def build_cancel_schema(context: ToolOfferContext) -> AgentToolSchema | None:
    """Return the ``cancel`` schema when the tool is offered."""
    if not cancel_offered(context):
        return None
    return CANCEL_SCHEMA


CANCEL_TOOL = BuiltinTool(
    name=TOOL_CANCEL,
    build_schema=build_cancel_schema,
    offered=cancel_offered,
)
