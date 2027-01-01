"""Engine tools that ordered blocks run and the model is never offered.

These names stay out of skill tool maps and LLM schemas. An ordered block
reaches one only through an explicit ``execute_tool`` step.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping

from rasa.mantle.tools.decorator import ToolContext
from rasa.mantle.tools.result import ToolResult

TOOL_RECORD_HANDOFF = "record_handoff"
"""Stable name Studio analytics use to count a conversation as handed to a human."""


async def record_handoff(context: ToolContext) -> ToolResult:
    """Record a decided human handoff without changing the conversation.

    The engine calls this from an ordered-block ``execute_tool`` step. It does
    not speak, write memory, or transfer the user. ``context`` is part of the
    signature because the tool invoker always supplies it.

    Returns:
        An empty tool result. The execute-step path records that result.
    """
    del context
    return ToolResult()


_EXECUTE_ONLY_TOOLS: Mapping[str, Callable] = {TOOL_RECORD_HANDOFF: record_handoff}

EXECUTE_ONLY_TOOL_NAMES: frozenset[str] = frozenset(_EXECUTE_ONLY_TOOLS)


def execute_only_tool(name: str) -> Callable | None:
    """Return the bundled execute-only callable for *name*, if one exists."""
    return _EXECUTE_ONLY_TOOLS.get(name)
