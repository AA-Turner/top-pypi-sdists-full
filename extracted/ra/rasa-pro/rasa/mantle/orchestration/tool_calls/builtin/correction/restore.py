"""Put back a same-value memory item a correction rewind cleared.

A revision that repeats a value the rewind dropped is not a new correction.
Tool-produced values are re-derived by re-invoking the original producer.
Collect-owned and direct writes go through the settable write path.
"""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    Mapping,
    Optional,
)

import structlog

from rasa.mantle.memory.validation_tools import is_memory_validation_tool
from rasa.mantle.orchestration.settable_write import CallToolFunc, write_settable_field
from rasa.mantle.orchestration.tool_calls.builtin.correction.coercion import (
    coerce_to_field_type,
    reinvoke_arguments,
)
from rasa.mantle.prompts.memory_lines import tool_result_value
from rasa.mantle.skills.conditions import is_confirmation_gate_active
from rasa.mantle.state.provenance import provenance_for_slot_by_frame

if TYPE_CHECKING:
    from rasa.mantle.memory.correctable import CorrectableMemoryItem
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.provenance import WriteProvenance
    from rasa.mantle.state.tracker_handle import TrackerHandle
    from rasa.mantle.tools.mcp_runtime import MCPRuntime

structlogger = structlog.get_logger()


async def restore_reaffirmed_field(
    item: "CorrectableMemoryItem",
    reaffirmed_value: Any,
    tracker_handle: "TrackerHandle",
    *,
    skill_catalog: "SkillCatalog",
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
    call_tool_func: CallToolFunc,
    mcp_runtime: Optional["MCPRuntime"],
) -> tuple[str, bool]:
    """Put back a same-value memory item a post-revision rewind cleared.

    Tool-produced values are re-derived by re-invoking the original producer
    with arguments refreshed from memory. A producer that requires
    confirmation is not run: the item stays unset and the result tells the
    model to call that tool again. Collect-owned and direct writes use the
    normal settable write path with *reaffirmed_value*. The model may
    repeat a bool as text (``"yes"``); the value stored is the coerced one,
    so a bool slot stays a bool.

    Returns:
        The model-facing outcome and whether the value was written back.
    """
    reaffirmed_value = coerce_to_field_type(reaffirmed_value, item.field)
    provenance = provenance_for_slot_by_frame(
        tracker_handle.tracker.events,
        item.memory_key,
        item.frame_id,
    )
    if provenance is None or not provenance.produced_by_tool:
        return await _restore_reaffirmed_via_settable_write(
            item,
            reaffirmed_value,
            tracker_handle,
            tool_funcs=tool_funcs,
            call_tool_func=call_tool_func,
        )

    if is_memory_validation_tool(provenance.tool):
        return await _restore_reaffirmed_via_settable_write(
            item,
            reaffirmed_value,
            tracker_handle,
            tool_funcs=tool_funcs,
            call_tool_func=call_tool_func,
        )

    producer = tool_funcs.get(item.skill_id, {}).get(provenance.tool)
    is_mcp = bool(
        mcp_runtime is not None
        and mcp_runtime.has_mcp_tool(item.skill_id, provenance.tool)
    )
    if producer is None and not is_mcp:
        structlogger.warning(
            "mantle.skill_executor.dispatch.set_memory.restore.producer_missing",
            field=item.memory_key,
            producer=provenance.tool,
            skill_id=item.skill_id,
        )
        return (
            f"not set: cannot restore '{item.entry_name}': the tool that "
            f"produced it ({provenance.tool}) is unavailable.",
            False,
        )

    # The rewind cleared this value. Writing it back runs the producer again.
    # Skip that when the tool requires confirmation: leave the field unset and
    # tell the model to call the tool so the user can confirm the new run.
    if _producer_needs_confirmation(skill_catalog, item.skill_id, provenance.tool):
        return (
            f"not set: '{item.entry_name}' was cleared by the revision; "
            f"call {provenance.tool} again so the user can confirm it.",
            False,
        )

    before = current_memory_value(item, tracker_handle)
    invoke_args = _producer_arguments_for_restore(
        provenance, item, reaffirmed_value, tracker_handle
    )
    await call_tool_func(
        producer,
        provenance.tool,
        invoke_args,
        tracker_handle,
        item.skill_id,
    )
    after = current_memory_value(item, tracker_handle)
    if after == before:
        return (
            f"not set: could not restore '{item.entry_name}' from "
            f"{provenance.tool}.",
            False,
        )
    shown = tool_result_value(after, pii=item.field.pii)
    return f"set to {shown}", True


async def _restore_reaffirmed_via_settable_write(
    item: "CorrectableMemoryItem",
    reaffirmed_value: Any,
    tracker_handle: "TrackerHandle",
    *,
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
    call_tool_func: CallToolFunc,
) -> tuple[str, bool]:
    write_result = await write_settable_field(
        tracker_handle,
        item.skill_id,
        item.entry_name,
        reaffirmed_value,
        tool_funcs,
        call_tool_func,
    )
    if write_result.ok:
        shown = tool_result_value(reaffirmed_value, pii=item.field.pii)
        return f"set to {shown}", True
    reason = write_result.error or "write rejected"
    return (
        f"not set: could not restore '{item.entry_name}': {reason}",
        False,
    )


def _producer_needs_confirmation(
    skill_catalog: "SkillCatalog", skill_id: str, tool_name: str
) -> bool:
    """Return whether *tool_name* on *skill_id* pauses for confirmation."""
    skill = skill_catalog.skills.get(skill_id)
    if skill is None:
        return False
    for gate in skill.tools:
        if gate.name == tool_name:
            return is_confirmation_gate_active(gate.requires_confirmation)
    return False


def _producer_arguments_for_restore(
    provenance: "WriteProvenance",
    item: "CorrectableMemoryItem",
    reaffirmed_value: Any,
    tracker_handle: "TrackerHandle",
) -> Dict[str, Any]:
    """Build producer args for a restore re-invoke.

    Refreshes each recorded argument from memory so a sibling revision is
    visible to dependent tools. The model's repeated value is applied only
    when the restored field is an input the producer was originally called
    with, not when the tool derives the field from other state.
    """
    memory = tracker_handle.memory
    args = dict(provenance.arguments)
    for key in list(args.keys()):
        try:
            entry = memory.get(item.skill_id, key)
        except ValueError:
            continue
        if entry is not None:
            args[key] = entry.value

    if item.entry_name in args:
        return reinvoke_arguments(args, item.entry_name, reaffirmed_value)
    return args


def current_memory_value(
    target: "CorrectableMemoryItem", tracker_handle: "TrackerHandle"
) -> Any:
    """Read a correctable memory item's current value via the memory manager.

    Correction always goes through the memory manager rather than reading the
    raw tracker slot, so the memory-item abstraction (scoping, resolution)
    stays the single source of truth. A denied or unset read yields ``None``.
    """
    entry = tracker_handle.memory.get(target.skill_id, target.entry_name)
    return entry.value if entry is not None else None
