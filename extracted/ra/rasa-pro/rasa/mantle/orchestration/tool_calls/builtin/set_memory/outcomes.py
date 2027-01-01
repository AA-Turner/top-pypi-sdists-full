"""Stateless helpers for per-memory-item outcomes a ``set_memory`` call returns.

They read memory and log warnings. They never write memory.
"""

from __future__ import annotations

from typing import Any, Optional

import structlog

from rasa.mantle.memory.field import MemoryEntry
from rasa.mantle.memory.manager import MemoryManager
from rasa.mantle.orchestration.settable_write import SettableWriteResult
from rasa.mantle.orchestration.tool_calls.builtin.correction.discovery import (
    value_written_this_turn,
)
from rasa.mantle.prompts.memory_lines import tool_result_value
from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()


def already_set_outcome(
    field_name: str,
    existing_value: Any,
    *,
    attempted_value: Any = None,
    written_this_turn: bool = False,
    pii: bool = False,
) -> str:
    """Explain a refused overwrite of a value this call cannot revise.

    A PII field is shown as the set placeholder, including the value this
    call tried to write.
    """
    stored = tool_result_value(existing_value, pii=pii)
    if (
        written_this_turn
        and attempted_value is not None
        and attempted_value != existing_value
    ):
        attempted = tool_result_value(attempted_value, pii=pii)
        return (
            f"not set: '{field_name}' was set to {stored} "
            f"earlier in this turn; {attempted} was not applied"
        )
    return f"not set: '{field_name}' is already set to {stored}"


def memory_entry_or_none(
    memory: MemoryManager, skill_id: str, field_name: str
) -> Optional[MemoryEntry]:
    """Return a memory entry, or ``None`` when the entry is undeclared."""
    try:
        return memory.get(skill_id, field_name)
    except ValueError:
        return None


def field_written_this_turn(
    memory: MemoryManager,
    skill_id: str,
    field_name: str,
    tracker_handle: TrackerHandle,
    *,
    boundary: Optional[tuple[dict[str, int], Optional[int]]] = None,
) -> bool:
    """Return whether this memory item's latest write is from the current turn.

    *boundary* is the ``(latest_write_index, user_message_index)`` pair from
    :func:`~rasa.mantle.orchestration.tool_calls.builtin.correction.discovery.turn_write_boundary`.
    One ``set_memory`` call passes the same pair for every argument.
    """
    try:
        slot_name = memory.resolve(skill_id, field_name)
    except ValueError:
        return False
    return value_written_this_turn(tracker_handle, slot_name, boundary=boundary)


def failed_set_memory_outcome(
    field_name: str, write_result: SettableWriteResult
) -> str:
    """Format a denied or validation-failed ``set_memory`` write for the LLM."""
    reason = write_result.error or "write rejected"
    if write_result.memory_validation_failed:
        structlogger.warning(
            "mantle.skill_executor.dispatch.set_memory.memory_validation_failed",
            field_name=field_name,
            reason=reason,
        )
        return f"not set: memory validation tool failed: {reason}"

    structlogger.warning(
        "mantle.skill_executor.dispatch.set_memory.denied",
        field_name=field_name,
        reason=reason,
    )
    return reason
