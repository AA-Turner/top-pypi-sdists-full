"""Stack-rewind helpers for applying a correction.

Functions that compute the clear-set and rebuilt dialogue stack the replay
drivers apply after a correction. They never mutate the tracker; they return
memory keys / a new stack for the driver in :mod:`.executor` to apply, and log
which clear anchor they chose.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Dict, List, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.dialogue_stack_frame import (
    DialogueStackFrame,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.memory.manager import PROJECT_NAMESPACE
from rasa.mantle.skills.conditions import ConditionEvaluationError, extract_memory_keys
from rasa.mantle.skills.steps import BaseStep, CollectStep, ExecuteStep, Step
from rasa.mantle.state.provenance import (
    ACTIVATE_WRITE_TOOL,
    WriteProvenance,
    read_provenance,
)
from rasa.shared.core.events import is_memory_write_event

if TYPE_CHECKING:
    from rasa.dialogue_understanding.stack.dialogue_stack import DialogueStack
    from rasa.mantle.memory.correctable import CorrectableMemoryItem
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()


def memory_items_to_clear_after_collect_step(
    tracker_handle: "TrackerHandle",
    collect_step_id: str,
    step_ids_in_order: Sequence[str],
    frame_ids: set[str],
    keep_memory_keys: set[str],
) -> List[str]:
    """Return memory keys to clear when aligning an activate-prefill to its collect.

    Used when the corrected value was first written on ``activate`` (early
    ``position``) but the stack resumes at the owning collect. Clears only
    values whose **origin** producing step sits strictly after that collect in
    *step_ids_in_order* (same frame). Ancestor-step writes (e.g. a fetch before
    the collect) are kept.

    "After" is the step's index in *step_ids_in_order*, which is declaration
    order, not execution order: ``next`` jumps and route-back loops are not
    modelled. Keys whose origin step is unknown (or not in the list) are kept,
    so this clear fails open: it can leave stale downstream memory but never
    drops memory it cannot place. Kept-because-unplaceable keys are counted in
    a debug log.

    A key is placed by its **first** write: a pre-collect cache that a later
    step merely re-stamps stays kept (the loader step does not re-run on
    resume, so clearing it would reintroduce the reload loop). A key first
    written pre-collect and rewritten after the collect is therefore kept; the
    post-collect writer re-runs on resume and overwrites it.
    """
    step_index = {step_id: index for index, step_id in enumerate(step_ids_in_order)}
    collect_index = step_index.get(collect_step_id)
    if collect_index is None:
        return []

    origin_frame: Dict[str, Optional[str]] = {}
    origin_step: Dict[str, Optional[str]] = {}
    order: List[str] = []
    for event in tracker_handle.tracker.events:
        if not is_memory_write_event(event):
            continue
        provenance = read_provenance(event)
        if provenance is None:
            continue
        if event.key not in origin_frame:
            order.append(event.key)
            origin_frame[event.key] = provenance.frame_id
            origin_step[event.key] = provenance.step

    project_prefix = f"{PROJECT_NAMESPACE}."
    cleared: List[str] = []
    unplaceable: List[str] = []
    for memory_key in order:
        if memory_key in keep_memory_keys or memory_key.startswith(project_prefix):
            continue
        if origin_frame.get(memory_key) not in frame_ids:
            continue
        wrote_at = origin_step.get(memory_key)
        if wrote_at is None or wrote_at not in step_index:
            unplaceable.append(memory_key)
            continue
        if step_index[wrote_at] > collect_index:
            cleared.append(memory_key)
    if unplaceable:
        structlogger.debug(
            "mantle.correction.clear_anchor.unplaceable_origin_step_kept",
            collect_step=collect_step_id,
            kept_count=len(unplaceable),
            memory_keys=unplaceable,
        )
    return cleared


def memory_items_to_clear_for_correction_rewind(
    tracker_handle: "TrackerHandle",
    target: CorrectableMemoryItem,
    frame_ids: set[str],
    keep_memory_keys: set[str],
    *,
    anchor_position: Optional[int],
    original: Optional[WriteProvenance],
    steps: Sequence[BaseStep],
) -> List[str]:
    """Return memory keys to clear for a correction rewind.

    Activate-prefilled fields whose ``target.step_id`` is an owning
    :class:`~rasa.mantle.skills.steps.CollectStep` use that collect as the clear
    boundary **on the target frame only** (keeps same-frame ancestor-step
    writes such as a pre-collect cache). Other frames in *frame_ids* (re-entry
    ancestors) still clear by write ``position``, so stale parent eligibility /
    auth after the call is dropped. Fallback rewind steps and non-activate
    originals stay on write ``position`` for every frame in *frame_ids*.

    Sibling fields stated in the same activate bag are stamped at the same
    early step as the corrected one, so they are kept: the user stated them
    and only the corrected value changed.
    """
    step_ids_in_order = [step.id for step in steps]
    owning_collect_step_ids = {
        step.id for step in steps if isinstance(step, CollectStep)
    }
    if (
        original is not None
        and original.tool == ACTIVATE_WRITE_TOOL
        and target.step_id
        and target.step_id in owning_collect_step_ids
    ):
        structlogger.info(
            "mantle.correction.clear_anchor.activate_aligned_to_collect",
            memory_key=target.memory_key,
            write_step=original.step,
            collect_step=target.step_id,
            frame_id=target.frame_id,
            skill_id=target.skill_id,
        )
        cleared = memory_items_to_clear_after_collect_step(
            tracker_handle,
            target.step_id,
            step_ids_in_order,
            {target.frame_id},
            keep_memory_keys,
        )
        ancestor_frames = frame_ids - {target.frame_id}
        if ancestor_frames and anchor_position is not None:
            cleared.extend(
                slots_to_clear_after_rewind(
                    tracker_handle,
                    anchor_position,
                    ancestor_frames,
                    keep_memory_keys,
                )
            )
        return cleared
    if anchor_position is None:
        return []
    return slots_to_clear_after_rewind(
        tracker_handle, anchor_position, frame_ids, keep_memory_keys
    )


def slots_to_clear_after_rewind(
    tracker_handle: "TrackerHandle",
    anchor_position: int,
    frame_ids: set[str],
    keep_slots: set[str],
) -> List[str]:
    """Return slots produced by *frame_ids* after the rewind anchor, to clear.

    Clearing scope: only state the **rewound chain** produced *after* the anchor
    position. *frame_ids* is the set of frames being rewound — a single frame
    for a same-frame correction, or the ancestor(s) plus the re-entered
    sub-skill frame for a cross-skill re-entry.     This drops abandoned-branch
    derived state (e.g. a lock set on a branch the user left, or eligibility
    computed for the old sub-skill choice) while preserving values owned by
    frames *outside* the rewound chain — independent cross-skill identity a
    coarser "clear everything after" would wrongly discard. A read-set of what
    each tool actually read is not available. Replay drivers pass independent
    later collects — a user answer whose step is not behind a branch on the
    corrected value — in *keep_slots*. Everything else the rewound chain wrote
    after the anchor is still cleared.

    Ownership keys off each slot's **origin** (earliest producing frame), not its
    latest writer: a project-scoped value a sub-skill produced (e.g. the chosen
    card id) and an ancestor later merely *re-stamped* (an eligibility recompute
    re-writing the same id) still belongs to the sub-skill. Keying off the latest
    writer would let the re-stamp pull that still-valid cross-skill identity into
    the rewound frame's clear set and wrongly wipe it, forcing the customer to
    re-select an unchanged card.

    *keep_slots* (the corrected slots themselves, plus anything the correction's
    apply step just re-wrote) are never cleared. ``project.*`` slots are never
    cleared either: project memory stays set for the rest of the session even
    when a later hook write originated on the rewound frame.
    """
    latest_position: Dict[str, int] = {}
    origin_frame: Dict[str, Optional[str]] = {}
    order: List[str] = []
    for event in tracker_handle.tracker.events:
        if not is_memory_write_event(event):
            continue
        provenance = read_provenance(event)
        if provenance is None:
            continue
        if event.key not in latest_position:
            order.append(event.key)
            origin_frame[event.key] = provenance.frame_id
        latest_position[event.key] = provenance.position

    project_prefix = f"{PROJECT_NAMESPACE}."
    return [
        slot
        for slot in order
        if slot not in keep_slots
        and not slot.startswith(project_prefix)
        and origin_frame.get(slot) in frame_ids
        and latest_position[slot] > anchor_position
    ]


def independent_collects_to_keep(
    tracker_handle: "TrackerHandle",
    skill_catalog: "SkillCatalog",
    target: "CorrectableMemoryItem",
    *,
    anchor_position: Optional[int],
) -> set[str]:
    """Return later user collects on the corrected frame that rewind must keep.

    A collect is kept when the user wrote it, its earliest write is on the
    corrected frame, and no earlier step in that block branches on the
    corrected value or on a slot this rewind already clears. A tool-written
    flag derived from the corrected value is such a slot, so a branch on that
    flag clears collects listed after it. A user collect listed before that
    branch is still kept. Tool-derived slots stay clearable, including a
    collect a tool filled. Collects listed after one of these branches stay
    clearable too: that over-clears a collect the branch does not actually
    reach, which is the safe direction until a read-set exists. A collect
    marked ``ask_before_filling`` stays clearable as well: that answer
    confirmed the earlier values, and the question has to be asked again. A
    collect named by a tool's ``requires`` predicate that does not also name
    the corrected value stays clearable too, so stale consent cannot open the
    gate for the corrected value.

    Args:
        tracker_handle: Conversation whose write provenance is scanned.
        skill_catalog: Catalog that owns the corrected frame's block.
        target: The memory item being corrected.
        anchor_position: Position of the corrected value's original write,
            captured before the correction itself is stored. A later write of
            that value must not move this gate.

    Returns:
        Fully-qualified slot names to add to the rewind keep set. Empty when
        the target has no ordered block, or no collect qualifies.
    """
    resolved = skill_catalog.resolve_activation_target(target.target_id)
    if resolved is None:
        return set()
    requires_slots = _tool_requires_slots_to_clear(
        skill_catalog, target, resolved.steps
    )
    if requires_slots is None:
        return set()
    write_facts = _slot_write_facts(tracker_handle)
    cleared = _slots_rewind_clears_without_keep(
        tracker_handle,
        target,
        resolved.steps,
        write_facts,
        anchor_position,
        excluded_slots=requires_slots,
    )
    spared: set[str] = set()
    gated = False
    for step in resolved.steps:
        if isinstance(step, CollectStep) and not gated and not step.ask_before_filling:
            slot = _collect_slot_name(tracker_handle, target.skill_id, step.collect)
            if (
                slot is not None
                and slot not in requires_slots
                and _collect_is_independent_user_write(
                    slot,
                    corrected_key=target.memory_key,
                    frame_id=target.frame_id,
                    write_facts=write_facts,
                )
            ):
                spared.add(slot)
        if _step_branches_on(step, target.memory_key, cleared):
            gated = True
    return spared


def reconstruct_stack_for_reentry(
    tracker_handle: "TrackerHandle",
    popped_frame_id: str,
    target_step_id: str,
) -> Optional["DialogueStack"]:
    """Return a stack that re-enters a completed sub-skill at *target_step_id*.

    Ported from v1's ``reset_stack_on_tracker_to_prior_state``, adapted to CALM
    v2 primitives. Finds the most recent historical stack state in which
    *popped_frame_id* was the top (active) frame, then rebuilds from that
    snapshot with the sub-skill frame's step pointer set back to
    *target_step_id*. Because the parent frame in that snapshot sits at its
    call-return step, this also rewinds the ancestor so its post-call steps
    re-run (re-evaluating routes, re-running replay-safe tools) for the
    corrected value once the re-entered sub-skill completes again.

    Unlike v1 there is no ``NEXT:`` continuation marker — Mantle re-walks from
    the literal ``step_id`` — and call frames are matched by their exact
    ``frame_id`` (carried on write-provenance) rather than ``frame_type``, since
    Mantle pushes calls as ``REGULAR`` frames. Returns ``None`` when no
    historical state had that frame on top (e.g. a value prefilled without the
    sub-skill ever executing), leaving the caller to apply the value only.
    """
    previous_stack_states = getattr(
        tracker_handle.tracker, "previous_stack_states", None
    )
    if previous_stack_states is None:
        return None

    reference: Optional["DialogueStack"] = None
    for snapshot in previous_stack_states():
        frames = snapshot.frames
        if frames and getattr(frames[-1], "frame_id", None) == popped_frame_id:
            reference = snapshot

    if reference is None:
        structlogger.debug(
            "mantle.correction.reentry_no_reference_snapshot",
            popped_frame_id=popped_frame_id,
            target_step_id=target_step_id,
        )
        return None

    structlogger.debug(
        "mantle.correction.reentry_reference_found",
        popped_frame_id=popped_frame_id,
        target_step_id=target_step_id,
        reference_frames=[
            (
                getattr(frame, "skill_id", None) or getattr(frame, "target_id", None),
                getattr(frame, "step_id", None),
            )
            for frame in reference.frames
        ],
    )
    new_stack = reference.copy()
    frames = new_stack.frames
    for index, frame in enumerate(frames):
        if getattr(frame, "frame_id", None) == popped_frame_id:
            frames[index] = _frame_at_step(frame, target_step_id)
            break
    new_stack.frames = frames
    return new_stack


def _frame_at_step(
    frame: DialogueStackFrame, target_step_id: str
) -> DialogueStackFrame:
    """Return a copy of *frame* repositioned to *target_step_id* when it has one.

    Skill frames have no persisted step cursor; they are copied as the same
    class. ``previous_frame_type`` is preserved so parked CALL / interrupt
    identity survives rewind and re-entry.
    """
    if isinstance(frame, OrderedBlockStackFrame):
        return OrderedBlockStackFrame(
            frame_id=frame.frame_id,
            skill_id=frame.skill_id,
            block_id=frame.block_id,
            step_id=target_step_id,
            frame_type=frame.frame_type,
            previous_frame_type=frame.previous_frame_type,
        )
    if isinstance(frame, SkillStackFrame):
        return SkillStackFrame(
            frame_id=frame.frame_id,
            skill_id=frame.skill_id,
            frame_type=frame.frame_type,
            previous_frame_type=frame.previous_frame_type,
        )
    return frame


def build_rewound_stack(
    tracker_handle: "TrackerHandle", target_frame_id: str, target_step_id: str
) -> Optional["DialogueStack"]:
    """Return a new stack with *target_frame_id* repositioned to *target_step_id*.

    The target frame's step pointer is moved back to the corrected step so the
    next ``advance_steps`` re-walks the target forward from there (re-evaluating
    routes, re-running replay-safe tools, re-asking cleared collects). Frames
    above the target — unfinished work started after the corrected step — are
    dropped so the rewound target drives again. Returns ``None`` when the target
    frame is not on the current stack (e.g. a sub-skill that already completed —
    handled by the cross-skill path, not this driver).
    """
    new_stack = tracker_handle.stack.copy()
    frames = new_stack.frames
    target_index = next(
        (
            i
            for i, frame in enumerate(frames)
            if getattr(frame, "frame_id", None) == target_frame_id
        ),
        None,
    )
    if target_index is None:
        return None

    kept = frames[: target_index + 1]
    kept[-1] = _frame_at_step(kept[-1], target_step_id)
    new_stack.frames = kept
    return new_stack


@dataclass(frozen=True)
class _SlotWriteFacts:
    """Earliest frame, latest tool, and latest write position per slot."""

    origin_frame: Dict[str, Optional[str]]
    latest_tool: Dict[str, Optional[str]]
    latest_position: Dict[str, int]


def _slot_write_facts(tracker_handle: "TrackerHandle") -> _SlotWriteFacts:
    """Return each slot's earliest frame, latest tool, and latest position.

    Unstamped writes are ignored, matching :func:`slots_to_clear_after_rewind`.
    A latest tool of ``None`` is a user or engine fill, not a derivation.
    """
    origin_frame: Dict[str, Optional[str]] = {}
    latest_tool: Dict[str, Optional[str]] = {}
    latest_position: Dict[str, int] = {}
    for event in tracker_handle.tracker.events:
        if not is_memory_write_event(event):
            continue
        provenance = read_provenance(event)
        if provenance is None:
            continue
        if event.key not in origin_frame:
            origin_frame[event.key] = provenance.frame_id
        latest_tool[event.key] = provenance.tool
        latest_position[event.key] = provenance.position
    return _SlotWriteFacts(
        origin_frame=origin_frame,
        latest_tool=latest_tool,
        latest_position=latest_position,
    )


def _slots_rewind_clears_without_keep(
    tracker_handle: "TrackerHandle",
    target: "CorrectableMemoryItem",
    steps: Sequence[Step],
    write_facts: _SlotWriteFacts,
    anchor_position: Optional[int],
    *,
    excluded_slots: set[str],
) -> set[str]:
    """Return slots rewind clears before the keep rule decides.

    A user collect can still be kept. Everything else written on the corrected
    frame after the corrected value is already going to be cleared, including
    a tool-written flag. A later branch that mentions one of these slots gates
    the collects after it. *anchor_position* is the original write, not a
    later correction of the same slot.
    """
    if anchor_position is None:
        return set()
    keepable: set[str] = set()
    for step in steps:
        if not isinstance(step, CollectStep) or step.ask_before_filling:
            continue
        slot = _collect_slot_name(tracker_handle, target.skill_id, step.collect)
        if (
            slot is not None
            and slot not in excluded_slots
            and _collect_is_independent_user_write(
                slot,
                corrected_key=target.memory_key,
                frame_id=target.frame_id,
                write_facts=write_facts,
            )
        ):
            keepable.add(slot)
    return {
        slot
        for slot, position in write_facts.latest_position.items()
        if write_facts.origin_frame.get(slot) == target.frame_id
        and position > anchor_position
        and slot != target.memory_key
        and slot not in keepable
    }


def _tool_requires_slots_to_clear(
    skill_catalog: "SkillCatalog",
    target: "CorrectableMemoryItem",
    steps: Sequence[Step],
) -> Optional[set[str]]:
    """Return slots named by tool ``requires`` predicates that omit the corrected key.

    A tool gate whose ``requires`` predicate does not mention the corrected
    value would still pass on re-walk if its gated collect were kept (e.g. a
    consent flag collected after the corrected field). Predicates that also
    name ``target.memory_key`` are intentionally skipped by this key-based
    check (including disjunctive ``or`` expressions) because they are
    re-evaluated on re-walk. Returns ``None`` when any ``requires`` predicate
    fails to parse so callers fail closed.
    """
    gates = list(skill_catalog.resolve_tool_gates(target.skill_id, target.target_id))
    for step in steps:
        if isinstance(step, ExecuteStep):
            gate = skill_catalog.effective_tool_gate(
                target.skill_id, target.target_id, step.execute_tool
            )
            if gate is not None:
                gates.append(gate)

    requires_slots: set[str] = set()
    for gate in gates:
        if not gate.requires:
            continue
        try:
            keys = extract_memory_keys(gate.requires)
        except ConditionEvaluationError:
            return None
        if target.memory_key in keys:
            continue
        requires_slots.update(keys)
    return requires_slots


def _collect_slot_name(
    tracker_handle: "TrackerHandle", skill_id: str, entry_name: str
) -> Optional[str]:
    """Return the tracker slot a collect entry resolves to, if it resolves."""
    try:
        return tracker_handle.memory.resolve(skill_id, entry_name)
    except ValueError:
        return None


def _collect_is_independent_user_write(
    slot: str,
    *,
    corrected_key: str,
    frame_id: str,
    write_facts: _SlotWriteFacts,
) -> bool:
    """Test whether *slot* is a user answer owned by the corrected frame."""
    if slot == corrected_key:
        return False
    return (
        slot in write_facts.latest_tool
        and write_facts.latest_tool[slot] is None
        and write_facts.origin_frame.get(slot) == frame_id
    )


def _step_branches_on(step: Step, memory_key: str, cleared_slots: set[str]) -> bool:
    """Test whether *step* routes on the corrected value or a cleared slot.

    An expression that does not parse is treated as a dependency, so later
    collects stay clearable.
    """
    branches = getattr(step, "next", None)
    if not isinstance(branches, Sequence) or isinstance(branches, str):
        return False
    for branch in branches:
        expression = getattr(branch, "if_", None)
        if not isinstance(expression, str) or not expression:
            continue
        try:
            keys = extract_memory_keys(expression)
        except ConditionEvaluationError:
            return True
        if memory_key in keys or keys & cleared_slots:
            return True
    return False
