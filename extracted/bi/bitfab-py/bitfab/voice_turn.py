from __future__ import annotations

import json
from typing import Any, TypeVar

from bitfab.payload_budget import MAX_SPAN_CARRIER_BYTES, byte_length

HISTORY_BUDGET_BYTES = int(MAX_SPAN_CARRIER_BYTES * 0.7)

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
    kept: list[T] = []
    used = 0
    for item in reversed(items):
        size = serialized_bytes(item)
        if used + size > budget:
            break
        kept.append(item)
        used += size
    kept.reverse()
    return kept, len(items) - len(kept)
