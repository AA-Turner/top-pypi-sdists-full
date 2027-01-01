"""Keypad (DTMF) collect writes through the validated settable-field path."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

from rasa.mantle.memory.coercion import fit_to_field_type
from rasa.mantle.memory.validation_tools import snapshot_accessible_memory
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.settable_write import (
    CallToolFunc,
    SettableWriteResult,
    write_settable_field,
)
from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.state.tracker_handle import TrackerHandle


@dataclass(frozen=True)
class DtmfCollectDeps:
    """Collaborators needed to validate and apply a keypad collect write."""

    skill_catalog: SkillCatalog
    lifecycle: SkillLifecycle
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]]
    call_tool_func: CallToolFunc
    verbatim_trigger_evaluator: VerbatimTriggerEvaluator


async def write_dtmf_collect_value(
    tracker_handle: TrackerHandle,
    field_name: str,
    value: str,
    *,
    deps: DtmfCollectDeps,
) -> SettableWriteResult:
    """Write keypad input to the active collect through the settable path.

    The active collect check prevents a completed buffer from writing after
    the engine has moved to another step. This path applies schema coercion
    and reuses the normal write policy, memory validation tools, provenance,
    and ``when`` trigger evaluation.

    Args:
        tracker_handle: Handle for the current engine turn.
        field_name: Collect field targeted when the digits were buffered.
        value: Completed keypad input.
        deps: Collaborators for catalog lookup, eligibility, validation, and triggers.

    Returns:
        The validated memory-write outcome.
    """
    frame = tracker_handle.active_frame
    active_collect = deps.lifecycle.active_collect_step(tracker_handle)
    # Do not retarget digits if the active collect changed while queued.
    if (
        frame is None
        or active_collect is None
        or active_collect.dtmf is None
        or active_collect.collect != field_name
    ):
        return SettableWriteResult(
            ok=False,
            error="The DTMF collect is no longer active.",
        )

    # Enforce the same memory-write eligibility as set_memory.
    eligible_fields, _ = deps.lifecycle.settable_fields_for_turn(tracker_handle)
    if field_name not in eligible_fields:
        return SettableWriteResult(
            ok=False,
            error="The active DTMF collect is not writable.",
        )

    memory = tracker_handle.memory
    skill_id, target_id = memory.resolve_scope(frame)
    skill = deps.skill_catalog.skill_by_id(skill_id)
    field = (
        skill.memory.definition.all_fields().get(field_name)
        if skill is not None
        else None
    )
    if field is None:
        return SettableWriteResult(
            ok=False,
            error="The active DTMF collect field is not declared.",
        )

    coerced_value, mismatch = fit_to_field_type(value, field)
    if mismatch is not None:
        return SettableWriteResult(
            ok=False,
            error="The DTMF input does not match the collect field type.",
        )

    # Preserve pre-write values for false-to-true `when:` triggers.
    memory_values_before = snapshot_accessible_memory(memory, skill_id)
    result = await write_settable_field(
        tracker_handle,
        skill_id,
        field_name,
        coerced_value,
        deps.tool_funcs,
        deps.call_tool_func,
    )
    # Apply queued validation events before evaluating `when:` triggers.
    tracker_handle.apply_events(tracker_handle.drain_memory_validation_events())
    if result.ok:
        deps.verbatim_trigger_evaluator.evaluate_when_triggers(
            skill_id,
            target_id,
            tracker_handle,
            memory_values_before=memory_values_before,
        )
    return result
