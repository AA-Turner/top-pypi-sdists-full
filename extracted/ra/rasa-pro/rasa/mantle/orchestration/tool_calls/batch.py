"""Reorder and strip a model tool-call batch before it is dispatched.

The model can emit ``listen`` beside other tools, or ``set_memory`` after a
stack change. One place owns those adjustments so the turn loop does not grow a
second copy.
"""

from __future__ import annotations

from typing import List

from rasa.mantle.llm.tool_names import (
    TOOL_ACTIVATE,
    TOOL_CANCEL,
    TOOL_COMPLETE,
    TOOL_ENTER,
    TOOL_LISTEN,
    TOOL_SET_MEMORY,
)
from rasa.shared.providers.llm.llm_response import LLMToolCall


def without_listen(tool_calls: List[LLMToolCall]) -> List[LLMToolCall]:
    """Return tool calls with ``listen`` removed so mixed batches keep other intent.

    Response routing and the post-search latch both use this, so those two
    sites cannot drift.
    """
    return [tool_call for tool_call in tool_calls if tool_call.tool_name != TOOL_LISTEN]


_STACK_CHANGING_TOOLS = frozenset(
    {TOOL_ACTIVATE, TOOL_ENTER, TOOL_COMPLETE, TOOL_CANCEL}
)


def set_memory_before_first_stack_change(
    tool_calls: List[LLMToolCall],
) -> List[LLMToolCall]:
    """Run every ``set_memory`` just before the first call that changes the stack.

    ``set_memory`` belongs to the skill that was running when the tools were
    offered. Run after ``activate``, ``enter``, ``complete`` or ``cancel``, it
    would write the skill that call made current, or none. Tools that are not
    ``set_memory`` keep their order.
    """
    start_at = next(
        (
            index
            for index, tool_call in enumerate(tool_calls)
            if tool_call.tool_name in _STACK_CHANGING_TOOLS
        ),
        None,
    )
    if start_at is None:
        return tool_calls
    prefix = tool_calls[:start_at]
    later_fields = [
        tool_call
        for tool_call in tool_calls[start_at + 1 :]
        if tool_call.tool_name == TOOL_SET_MEMORY
    ]
    rest = [
        tool_call
        for tool_call in tool_calls[start_at:]
        if tool_call.tool_name != TOOL_SET_MEMORY
    ]
    return [*prefix, *later_fields, *rest]
