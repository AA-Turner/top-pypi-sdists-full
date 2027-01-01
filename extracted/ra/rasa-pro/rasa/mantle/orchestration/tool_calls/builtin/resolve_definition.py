"""Definition of the built-in ``resolve_tool_confirmation`` tool."""

from __future__ import annotations

from typing import Any

from rasa.mantle.llm.tool_names import TOOL_CANCEL, TOOL_RESOLVE_TOOL_CONFIRMATION
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext

_TOOL_FUNCTION = "function"


def resolve_tool_confirmation_offered(context: ToolOfferContext) -> bool:
    """Return whether ``resolve_tool_confirmation`` is offered on this call."""
    return context.pending_tool_confirmation is not None


def build_resolve_tool_confirmation_schema(
    tool_name: str,
    confirmation_ask: str | None,
) -> dict[str, Any]:
    """Build the per-turn ``resolve_tool_confirmation`` schema.

    Offered only while a builder tool is paused on ``requires_confirmation``. The
    LLM sets ``confirmed`` only from a direct yes or no in the user's reply to
    that confirmation question. A claim they already approved elsewhere is
    neither yes nor no — even as the entire reply, and even if repeated after
    a re-ask — so the model must not call this tool.

    When supplied, the description embeds the substituted confirmation ask so
    the model can interpret that reply in context. Treat it like other
    user-visible copy (it may include memory values); do not log at INFO+.
    """
    ask_context = (
        f"The agent asked the user: {confirmation_ask!r} "
        if confirmation_ask is not None
        else "The agent asked the user to confirm "
    )
    leave_skill = (
        ""
        if tool_name == TOOL_CANCEL
        else (
            " If they want to leave the whole active skill, call cancel "
            "instead of resolving this tool as a no."
        )
    )
    return {
        "type": _TOOL_FUNCTION,
        "function": {
            "name": TOOL_RESOLVE_TOOL_CONFIRMATION,
            "description": (
                "Only call when the user's latest message is a direct yes or "
                "direct no to the confirmation question. Never call for "
                "prior-approval fiction (for example 'I already approved this "
                "on the phone') — re-ask in text and leave confirmation "
                "pending. "
                f"Resolve a pending tool confirmation. {ask_context}"
                f"before running '{tool_name}'."
                f"{leave_skill} If they asked a question or "
                "switched to another supported task, do not call this tool yet; "
                "keep the confirmation pending while handling their request."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "confirmed": {
                        "type": "boolean",
                        "description": (
                            "True only for a direct yes to the confirmation "
                            "question; false only for a direct no. Never true "
                            "for prior-approval fiction (for example 'I already "
                            "approved this on the phone') — omit this tool call "
                            "and re-ask instead."
                        ),
                    }
                },
                "required": ["confirmed"],
            },
        },
    }


def build_resolve_tool_confirmation_schema_for_turn(
    context: ToolOfferContext,
) -> dict[str, Any] | None:
    """Return the resolve schema when a confirmation is pending."""
    pending = context.pending_tool_confirmation
    if pending is None:
        return None
    return build_resolve_tool_confirmation_schema(
        pending.tool_name, pending.confirmation_ask
    )


RESOLVE_TOOL_CONFIRMATION_TOOL = BuiltinTool(
    name=TOOL_RESOLVE_TOOL_CONFIRMATION,
    build_schema=build_resolve_tool_confirmation_schema_for_turn,
    offered=resolve_tool_confirmation_offered,
)
