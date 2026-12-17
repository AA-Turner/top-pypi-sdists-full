from __future__ import annotations

import json
from typing import Any, TypeVar

from bitfab.payload_budget import MAX_SPAN_CARRIER_BYTES, byte_length

HISTORY_BUDGET_BYTES = int(MAX_SPAN_CARRIER_BYTES * 0.7)

MAX_ITEMS_PER_GROUP = 64
_LIST_BYTES_PER_ITEM = len(", ")

T = TypeVar("T")


def turn_output(
    messages: list[str], tool_calls: list[dict[str, Any]], interrupted: bool
) -> dict[str, Any]:
    return {"messages": messages, "toolCalls": tool_calls, "interrupted": interrupted}


def parse_json(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    try:
        return json.loads(value)
    except ValueError:
        return value


def turn_trace_name(conversation: str, conversation_id: str, index: int) -> str:
    return f"{conversation} {conversation_id}, turn {index}"


def serialized_bytes(value: Any) -> int:
    return byte_length(json.dumps(value, default=str))


def most_recent_within_budget(
    items: list[T], budget: int = HISTORY_BUDGET_BYTES
) -> tuple[list[T], int]:
    start = len(items)
    used = 0
    count = 1
    while start > 0:
        count = min(count, start)
        group = items[start - count : start]
        size = serialized_bytes(group) - _LIST_BYTES_PER_ITEM * count
        if used + size > budget:
            if count == 1:
                break
            count = 1
            continue
        start -= count
        used += size
        average = max(used // (len(items) - start), 1)
        count = max(min(count * 2, MAX_ITEMS_PER_GROUP, (budget - used) // average), 1)
    return items[start:], start
