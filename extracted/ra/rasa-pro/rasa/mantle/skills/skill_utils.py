"""Tracker and event helpers shared by orchestration and prompts."""

from __future__ import annotations

import json
from collections.abc import Collection, Reversible, Sequence
from typing import TYPE_CHECKING, Any, Optional

import jsonpatch

from rasa.dialogue_understanding.stack.dialogue_stack import DialogueStack
from rasa.dialogue_understanding.stack.frames import DialogueStackFrame
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.builtin_skills import (
    BUILTIN_BUTTON_SKIPPED,
    BUILTIN_BUTTON_SKIPPED_TARGET_ID,
    BUILTIN_COMPLETED,
    BUILTIN_COMPLETED_TARGET_ID,
    BUILTIN_CONTINUE_INTERRUPTED,
    BUILTIN_CONTINUE_INTERRUPTED_TARGET_ID,
    BUILTIN_CUSTOMER_SATISFACTION,
    BUILTIN_CUSTOMER_SATISFACTION_TARGET_ID,
    BUILTIN_INTERNAL_ERROR,
    BUILTIN_INTERNAL_ERROR_TARGET_ID,
    BUILTIN_SESSION_START,
    BUILTIN_SESSION_START_TARGET_ID,
    BUILTIN_SILENCE_TIMEOUT,
    BUILTIN_SILENCE_TIMEOUT_TARGET_ID,
    BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
    BUILTIN_UNSUPPORTED_REQUEST_HANDLER_TARGET_ID,
)
from rasa.mantle.memory.session_init import (
    MEMORY_ROLLBACK_COUNT_METADATA_KEY,
    MEMORY_ROLLBACK_METADATA_KEY,
    writes_surviving_rollback,
)
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    entry_target_id_for_skill,
)
from rasa.mantle.skills.conditions import (
    ConditionEvaluationError,
    evaluate_expression,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.skills.stack_frame_helpers import MantlePathFrame, target_id_for_frame
from rasa.mantle.skills.steps import CollectStep
from rasa.mantle.turn_context.response_metadata import UTTER_ACTION_METADATA_KEY
from rasa.shared.core.events import (
    BotUttered,
    DialogueStackUpdated,
    MemoryCleared,
    MemorySet,
    OrderedBlockEntered,
    SkillActivated,
    SlotSet,
)

if TYPE_CHECKING:
    from rasa.mantle.memory.manager import MemoryManager

LIFECYCLE_DEFAULT_SKILL_IDS = frozenset(
    {
        BUILTIN_BUTTON_SKIPPED,
        BUILTIN_COMPLETED,
        BUILTIN_CONTINUE_INTERRUPTED,
        BUILTIN_CUSTOMER_SATISFACTION,
        BUILTIN_INTERNAL_ERROR,
        BUILTIN_SESSION_START,
        BUILTIN_SILENCE_TIMEOUT,
        BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
    }
)
LIFECYCLE_DEFAULT_SKILL_BY_BUNDLED_BLOCK_ID = {
    BUILTIN_BUTTON_SKIPPED_TARGET_ID: BUILTIN_BUTTON_SKIPPED,
    BUILTIN_COMPLETED_TARGET_ID: BUILTIN_COMPLETED,
    BUILTIN_CONTINUE_INTERRUPTED_TARGET_ID: BUILTIN_CONTINUE_INTERRUPTED,
    BUILTIN_CUSTOMER_SATISFACTION_TARGET_ID: BUILTIN_CUSTOMER_SATISFACTION,
    BUILTIN_INTERNAL_ERROR_TARGET_ID: BUILTIN_INTERNAL_ERROR,
    BUILTIN_SESSION_START_TARGET_ID: BUILTIN_SESSION_START,
    BUILTIN_SILENCE_TIMEOUT_TARGET_ID: BUILTIN_SILENCE_TIMEOUT,
    BUILTIN_UNSUPPORTED_REQUEST_HANDLER_TARGET_ID: BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
}
_WRAP_UP_OR_CSAT_SKILL_IDS = frozenset(
    {BUILTIN_COMPLETED, BUILTIN_CUSTOMER_SATISFACTION}
)
_DISCARD_BEFORE_ACTIVATE_SKILL_IDS = frozenset(
    {
        BUILTIN_COMPLETED,
        BUILTIN_CONTINUE_INTERRUPTED,
        BUILTIN_CUSTOMER_SATISFACTION,
    }
)


# Stamped on the stack update a correction rewind applies. Collect asks before
# that update belong to the pre-rewind walk and do not answer the question again.
CORRECTION_REWIND_METADATA_KEY = "correction_rewind"


def post_ask_answer_confirmed(events_list: list, slot_name: str) -> bool:
    """Return whether *slot_name* holds an answer written in *events_list*.

    *events_list* is the tail of the tracker after a collect's ask. A non-null
    ``MemorySet`` for the slot confirms it. A rollback restores one value and
    undoes the attempt plus any write a validation tool made in between. The
    slot stays confirmed only when that restored value equals an earlier
    post-ask answer that is still in force. Restoring a pre-ask value leaves
    the slot unconfirmed.
    """
    in_force: list[Any] = []
    for event in events_list:
        if not isinstance(event, (MemorySet, MemoryCleared)) or event.key != slot_name:
            continue
        metadata = event.metadata or {}
        if metadata.get(MEMORY_ROLLBACK_METADATA_KEY):
            restored = (
                event.value
                if isinstance(event, MemorySet) and event.value is not None
                else None
            )
            in_force = writes_surviving_rollback(
                in_force,
                restored,
                rollback_count=metadata.get(MEMORY_ROLLBACK_COUNT_METADATA_KEY),
            )
        elif isinstance(event, MemorySet) and event.value is not None:
            in_force.append(event.value)
    return bool(in_force)


def _rewind_stamp_applies(stamped: object, skill_id: Optional[str]) -> bool:
    """Return whether a rewind stamp moves *skill_id*'s ask window.

    The stamp is the list of skills whose frames were repositioned. With no
    *skill_id*, any such stamp applies.
    """
    if not isinstance(stamped, list) or not stamped:
        return False
    return skill_id is None or skill_id in stamped


def correction_rewind_scan_start(
    events_list: list,
    *,
    skill_id: Optional[str] = None,
    not_before: int = 0,
) -> int:
    """Return the index just after the latest matching correction rewind.

    Returns ``0`` when no rewind at or after *not_before* applies to
    *skill_id*. Events before *not_before* are skipped: a rewind older than
    the activation anchor cannot move that activation's ask window.
    """
    floor = max(0, not_before)
    for index in range(len(events_list) - 1, floor - 1, -1):
        metadata = getattr(events_list[index], "metadata", None)
        if isinstance(metadata, dict) and _rewind_stamp_applies(
            metadata.get(CORRECTION_REWIND_METADATA_KEY), skill_id
        ):
            return index + 1
    return 0


def collect_ask_scan_start(
    events_list: list,
    *,
    skill_id: str,
    block_id: Optional[str] = None,
    activation_index: Optional[int] = None,
    activation_resolved: bool = False,
) -> int:
    """Return where a collect ask search starts for this activation.

    The search starts at the latest activation anchor, or just after the latest
    correction rewind of this skill when that rewind is later. An ask delivered
    before the rewind does not count as the question for the re-walk. A rewind
    of another skill does not move this window.

    Pass *activation_index* with ``activation_resolved=True`` when the caller
    already found the anchor, including when that search returned ``None``.
    """
    if not activation_resolved:
        activation_index = find_activation_index(
            events_list, skill_id=skill_id, block_id=block_id
        )
    start = 0 if activation_index is None else activation_index
    floor = 0 if activation_index is None else activation_index + 1
    return max(
        start,
        correction_rewind_scan_start(events_list, skill_id=skill_id, not_before=floor),
    )


class StackReplayCache:
    """Stacks reconstructed from one tracker's dialogue updates.

    A turn scans several collect steps against one append-only log. The pair
    ``(tracker id, event count)`` identifies that log, so a later scan reuses
    the stacks instead of applying every patch again. A longer log, or another
    tracker, is replayed on its own. ``begin_user_turn`` clears the cache so a
    later turn cannot reuse a freed tracker's id.
    """

    def __init__(self) -> None:
        self._key: tuple[int, int] | None = None
        self._updates: list[tuple[int, DialogueStack]] | None = None

    def clear(self) -> None:
        """Drop the cached stacks."""
        self._key = None
        self._updates = None

    def stack_updates(
        self, tracker_id: int, events_list: list
    ) -> list[tuple[int, DialogueStack]]:
        """Return ``(event index, stack after that update)`` for *events_list*."""
        key = (tracker_id, len(events_list))
        if self._key == key and self._updates is not None:
            return self._updates
        updates = _stack_updates(events_list)
        self._key = key
        self._updates = updates
        return updates


def _stack_updates(events_list: list) -> list[tuple[int, DialogueStack]]:
    """Replay every dialogue-stack update in *events_list* from an empty stack."""
    stack = DialogueStack.empty()
    updates: list[tuple[int, DialogueStack]] = []
    for index, event in enumerate(events_list):
        if not isinstance(event, DialogueStackUpdated):
            continue
        stack = _stack_after_dialogue_update(stack, event)
        updates.append((index, stack))
    return updates


def _stack_after_dialogue_update(
    stack: DialogueStack, event: DialogueStackUpdated
) -> DialogueStack:
    """Return the stack after *event*.

    Test trackers store the resulting stack on the event and an empty patch,
    because they do not apply JSON patches. Production events only carry the
    patch. A patch that does not apply leaves the previous stack in place.
    """
    recorded = getattr(event, "new_stack", None)
    if isinstance(recorded, DialogueStack):
        return recorded.copy()
    try:
        return stack.update_from_patch(event.update)
    except (jsonpatch.JsonPatchException, json.JSONDecodeError):
        return stack


def _frame_with_id(stack: DialogueStack, frame_id: str) -> Optional[DialogueStackFrame]:
    """Return the frame with *frame_id* anywhere in *stack*, if present."""
    for frame in stack.frames:
        if frame.frame_id == frame_id:
            return frame
    return None


def collect_step_scan_start(
    events_list: list,
    *,
    skill_id: str,
    block_id: Optional[str],
    frame_id: str,
    step_id: str,
    activation_index: Optional[int] = None,
    activation_resolved: bool = False,
    replay: Optional[StackReplayCache] = None,
    tracker_id: Optional[int] = None,
) -> Optional[int]:
    """Return where this collect step's ask search starts.

    The start is the latest stack update that moved *frame_id* onto this step,
    or just after a later correction rewind of *skill_id*. A frame that is
    covered by a digression or a queued consumer keeps its window, because the
    frame itself never left this step. A bot message from an earlier step of
    the same block does not count, and neither does a rewind that has not
    entered this step again.

    When the history has no stack updates, fall back to
    :func:`collect_ask_scan_start`. A fixture that parks a frame without
    recording how it got there still scans from the activation. When stack
    updates exist but this frame never reached this step, return ``None``.
    """
    if not activation_resolved:
        activation_index = find_activation_index(
            events_list, skill_id=skill_id, block_id=block_id
        )
    # Frame ids are unique to one run, so an arrival of this frame onto the
    # step is this run's arrival. The activation only bounds a rewind, which
    # is a stamp on a stack update that can predate the activation anchor.
    window_floor = 0 if activation_index is None else activation_index + 1
    rewind_floor = correction_rewind_scan_start(
        events_list, skill_id=skill_id, not_before=window_floor
    )

    if replay is not None and tracker_id is not None:
        updates = replay.stack_updates(tracker_id, events_list)
    else:
        updates = _stack_updates(events_list)
    entry: Optional[int] = None
    # The step last seen on the frame. A frame absent from a stack update (a
    # peel that re-parks it) keeps this value, so its return is not an entry.
    last_step_id: Optional[str] = None
    for index, stack in updates:
        event = events_list[index]
        frame = _frame_with_id(stack, frame_id)
        if not isinstance(frame, OrderedBlockStackFrame):
            continue
        on_step = frame.step_id == step_id and (
            block_id is None or frame.block_id == block_id
        )
        metadata = getattr(event, "metadata", None)
        rewound = isinstance(metadata, dict) and _rewind_stamp_applies(
            metadata.get(CORRECTION_REWIND_METADATA_KEY), skill_id
        )
        arrived = on_step and last_step_id != step_id
        rewound_on_step = on_step and rewound and index >= window_floor
        if arrived or rewound_on_step:
            entry = index
        last_step_id = frame.step_id
    if not updates:
        return collect_ask_scan_start(
            events_list,
            skill_id=skill_id,
            block_id=block_id,
            activation_index=activation_index,
            activation_resolved=True,
        )
    if entry is None:
        return None
    return max(entry, rewind_floor)


def find_activation_index(
    events_list: list,
    *,
    skill_id: str,
    block_id: Optional[str] = None,
) -> Optional[int]:
    """Return the index of the most recent activation anchor for a skill or block.

    Without *block_id*, the anchor is the last ``SkillActivated`` for
    *skill_id*; with it, the last ``OrderedBlockEntered`` for that
    ``(skill_id, block_id)``. Returns ``None`` when no anchor exists.
    """
    for index in range(len(events_list) - 1, -1, -1):
        event = events_list[index]
        if block_id is None:
            if isinstance(event, SkillActivated) and event.skill_id == skill_id:
                return index
        elif (
            isinstance(event, OrderedBlockEntered)
            and event.skill_id == skill_id
            and event.block_id == block_id
        ):
            return index
    return None


def find_collect_ask_index(
    events_list: list,
    ask_text: Optional[str] = None,
    start_index: int = 0,
    response_name: Optional[str] = None,
) -> Optional[int]:
    """Return the index of the most recent matching collect ask ``BotUttered``.

    When *response_name* is set, prefer
    ``BotUttered.metadata[utter_action]`` equal to *response_name*. This
    identifies both verbatim and rephrased delivery, including custom-only
    asks whose text is empty, and it wins over a later bot message that
    happens to share *ask_text*. Fall back to ``BotUttered.text`` equal to
    *ask_text* for tracker events created before utter-action metadata was
    recorded. ``None`` *ask_text* skips that fallback.
    """
    slice_start = max(0, start_index)
    scoped_events = events_list[slice_start:]
    if response_name is not None:
        for index, event in enumerate(reversed(scoped_events)):
            if (
                isinstance(event, BotUttered)
                and isinstance(event.metadata, dict)
                and event.metadata.get(UTTER_ACTION_METADATA_KEY) == response_name
            ):
                return slice_start + len(scoped_events) - index - 1
    if ask_text is None:
        return None
    for index, event in enumerate(reversed(scoped_events)):
        if isinstance(event, BotUttered) and event.text == ask_text:
            return slice_start + len(scoped_events) - index - 1
    return None


def authored_collect_ask_was_delivered(
    events: list,
    response_name: str,
    ask_text: Optional[str] = None,
    *,
    skill_id: Optional[str] = None,
    block_id: Optional[str] = None,
    frame_id: Optional[str] = None,
    step_id: Optional[str] = None,
    replay: Optional[StackReplayCache] = None,
    tracker_id: Optional[int] = None,
) -> bool:
    """Return whether this collect's authored ask was already delivered.

    A prose reply repeats the question only after it has been posed. Matching
    uses :func:`find_collect_ask_index`: ``utter_action`` covers a rephrased
    delivery, and *ask_text* covers events recorded before that metadata
    existed. When *skill_id* is set, the search starts at that skill or
    block's latest activation so an earlier run of the same block does not
    count. A correction rewind of that skill moves the start to just after
    that rewind, so an ask from the pre-rewind walk does not count either.
    When *frame_id* and *step_id* are set, the search starts when that step
    became active, so an earlier step that reuses the same utterance does
    not count.
    """
    events_list = list(events)
    if skill_id is not None and frame_id is not None and step_id is not None:
        start_index = collect_step_scan_start(
            events_list,
            skill_id=skill_id,
            block_id=block_id,
            frame_id=frame_id,
            step_id=step_id,
            replay=replay,
            tracker_id=tracker_id,
        )
        if start_index is None:
            return False
    elif skill_id is not None:
        start_index = collect_ask_scan_start(
            events_list, skill_id=skill_id, block_id=block_id
        )
    else:
        start_index = correction_rewind_scan_start(events_list)
    return (
        find_collect_ask_index(
            events_list,
            ask_text,
            start_index=start_index,
            response_name=response_name,
        )
        is not None
    )


def should_record_digression(*, target_skill_id: Optional[str]) -> bool:
    """Return whether an INTERRUPT should stamp digression metadata for eval.

    ``True`` when the user switches to another skill (task digression). ``False``
    when activating the unsupported-request handler — that interrupt is stack
    bookkeeping behind ``cannot_help``, not a task switch; the eval report uses
    ``UnsupportedRequestClassified`` instead. The internal error and
    skipped-button skills are bookkeeping too: the engine answers an error or a
    stale tap and the user's task resumes.
    """
    return target_skill_id not in (
        BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
        BUILTIN_INTERNAL_ERROR,
        BUILTIN_BUTTON_SKIPPED,
    )


def entry_id_for_skill_id(catalog: SkillCatalog, skill_id: str) -> Optional[str]:
    """Return the catalog entry ID for *skill_id*, if that skill is loaded.

    Bundled lifecycle defaults compile to the ordered block
    ``{skill_id}__main``. A project prose override of the same skill id
    compiles as an entry whose id is ``skill_id``. Callers must not
    assume the bundled ordered-block id still exists.
    """
    skill = catalog.skill_by_id(skill_id)
    if skill is None:
        return None
    return entry_target_id_for_skill(skill)


def skill_for_stack_frame(
    catalog: SkillCatalog,
    frame: MantlePathFrame | None,
) -> Skill | None:
    """Return the skill that owns *frame*, if any."""
    if frame is None:
        return None
    return catalog.skill_by_id(frame.skill_id)


def owning_skill_id_for_frame(
    catalog: SkillCatalog, frame: MantlePathFrame
) -> Optional[str]:
    """Return the id of the skill that owns *frame*."""
    return frame.skill_id


def paused_user_task_frames(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
) -> dict[str, MantlePathFrame]:
    """Return the paused user tasks under the top frame, oldest first.

    A paused task is a skill or block frame parked as ``INTERRUPT``. Lifecycle
    defaults are not tasks, and a parked block of the skill on top belongs to
    that skill, not to a paused task. Each task maps to its topmost parked
    frame, which for a hybrid skill is the block it stopped in.

    A task under a ``call:`` or inline frame of another skill is left out:
    resume-in-place does not force-close those frames, so recording one of
    its items could neither resume it nor be saved.

    The ``set_memory`` schema offers these tasks' items, the prompt shows
    their open question, and dispatch resumes them, so all three read this
    one definition.
    """
    if len(frames) < 2:
        return {}
    top = frames[-1]
    active_skill_id = (
        owning_skill_id_for_frame(catalog, top)
        if isinstance(top, (SkillStackFrame, OrderedBlockStackFrame))
        else None
    )
    tasks: dict[str, MantlePathFrame] = {}
    for index, frame in enumerate(frames[:-1]):
        if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            continue
        if frame.frame_type != MantleStackFrameType.INTERRUPT:
            continue
        if lifecycle_skill_id_for_frame(catalog, frame) is not None:
            continue
        skill_id = owning_skill_id_for_frame(catalog, frame)
        if not skill_id or skill_id == active_skill_id:
            continue
        if _blocks_resume_in_place_above(frames[index + 1 :], skill_id):
            tasks.pop(skill_id, None)
            continue
        tasks[skill_id] = frame
    return tasks


def _blocks_resume_in_place_above(
    above: Sequence[DialogueStackFrame], skill_id: str
) -> bool:
    """Return whether a frame of another skill above stops resume-in-place.

    Mirrors ``SkillExecutor._frame_blocks_resume_in_place``: a ``call:`` or
    inline frame, or one that was parked from either, is never force-closed,
    and neither is a frame outside the skill path.
    """
    call_or_inline = (
        MantleStackFrameType.CALL,
        MantleStackFrameType.INLINE_REFERENCE,
    )
    for frame in above:
        if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            return True
        if frame.skill_id == skill_id:
            continue
        if (
            frame.frame_type in call_or_inline
            or frame.previous_frame_type in call_or_inline
        ):
            return True
    return False


def paused_task_waiting_items(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
) -> dict[str, str]:
    """Return, by skill id, the item each paused task's open question asks for.

    The question is open while the block is parked on its collect step,
    whatever is stored: an ``initial_value``, an authored write, or a value
    left from an earlier run does not answer it. The prompt's ``waiting for``
    line and the ``set_memory`` offer both read this.
    """
    items: dict[str, str] = {}
    for skill_id, frame in paused_user_task_frames(catalog, frames).items():
        item = waiting_collect_item(catalog, frame)
        if item is not None:
            items[skill_id] = item
    return items


def waiting_collect_item(
    catalog: SkillCatalog, frame: MantlePathFrame
) -> Optional[str]:
    """Return the memory item a paused block's collect step asked for, if any.

    A block parks on a collect step only after asking its question, so the
    user's next message may answer it. A prose skill has no step pointer, and
    a block parked on any other step is not waiting for an answer.
    """
    if not isinstance(frame, OrderedBlockStackFrame):
        return None
    target = catalog.resolve_activation_target(target_id_for_frame(frame))
    step = target.step_by_id(frame.step_id) if target is not None else None
    return step.collect if isinstance(step, CollectStep) else None


def lifecycle_skill_id_for_block(
    catalog: SkillCatalog, compiled_id: Optional[str]
) -> Optional[str]:
    """Return the lifecycle default owning *compiled_id*, including old ids."""
    if compiled_id is None:
        return None
    skill = catalog.owning_skill_for_target_id(compiled_id)
    if skill is not None and skill.is_default:
        return skill.id
    if compiled_id in LIFECYCLE_DEFAULT_SKILL_IDS:
        return compiled_id
    return LIFECYCLE_DEFAULT_SKILL_BY_BUNDLED_BLOCK_ID.get(compiled_id)


def lifecycle_skill_id_for_frame(
    catalog: SkillCatalog,
    frame: MantlePathFrame | None,
) -> Optional[str]:
    """Return the lifecycle default that owns *frame*, including old cursors."""
    if frame is None:
        return None
    skill = skill_for_stack_frame(catalog, frame)
    if skill is not None and skill.is_default:
        return skill.id
    skill_id = owning_skill_id_for_frame(catalog, frame)
    if skill_id in LIFECYCLE_DEFAULT_SKILL_IDS:
        return skill_id
    return LIFECYCLE_DEFAULT_SKILL_BY_BUNDLED_BLOCK_ID.get(target_id_for_frame(frame))


def is_wrap_up_or_csat_block(catalog: SkillCatalog, compiled_id: Optional[str]) -> bool:
    """Return whether *compiled_id* belongs to wrap-up or CSAT.

    Bundled defaults use the ordered block ``{skill_id}__main``; a prose
    override compiles as the skill id. Both shapes are discarded before a
    follow-up task is pushed.
    """
    return (
        lifecycle_skill_id_for_block(catalog, compiled_id) in _WRAP_UP_OR_CSAT_SKILL_IDS
    )


def should_discard_default_before_activate(
    catalog: SkillCatalog,
    active_frame: MantlePathFrame | None,
    target_skill: Optional[Skill],
) -> bool:
    """Return whether activation abandons the active lifecycle prompt."""
    active_skill_id = lifecycle_skill_id_for_frame(catalog, active_frame)
    return (
        active_skill_id in _DISCARD_BEFORE_ACTIVATE_SKILL_IDS
        and target_skill is not None
        and not target_skill.is_default
        and target_skill.id != active_skill_id
    )


def skills_with_progress_this_run(
    catalog: SkillCatalog,
    events: Reversible[Any],
    skill_ids: Collection[str],
) -> set[str]:
    """Return the skills in *skill_ids* that made progress in their current run.

    Progress since the skill's latest ``SkillActivated`` is either:

    * a value written to one of its own ``llm_settable`` memory items,
      something the model recorded from what the user said, or
    * an ``OrderedBlockEntered`` for one of its blocks: its guided part has
      started, whether or not that collected anything yet.

    Tool results and engine flags written from prose are not progress, and
    values left from an earlier run do not count. A skill with no
    ``SkillActivated`` in *events* counts its whole history: parking keeps
    the skill's work, so it is the safe side to err on.

    One pass from the newest event, which stops once every skill has either
    shown progress or reached its activation.
    """
    pending: dict[str, set[str]] = {}
    for skill_id in skill_ids:
        skill = catalog.skill_by_id(skill_id)
        if skill is not None:
            pending[skill_id] = {
                f"{skill_id}.{name}"
                for name, field in skill.memory.definition.all_fields().items()
                if field.llm_settable
            }
    found: set[str] = set()
    for event in reversed(events):
        if not pending:
            break
        if isinstance(event, SkillActivated) and event.skill_id in pending:
            del pending[event.skill_id]
            continue
        for skill_id, settable in list(pending.items()):
            if _is_progress_event(event, skill_id, settable):
                found.add(skill_id)
                del pending[skill_id]
    return found


def skills_with_met_completion_condition(
    catalog: SkillCatalog,
    memory: MemoryManager,
    skill_ids: Collection[str],
) -> set[str]:
    """Return the skills in *skill_ids* whose ``complete_when`` holds now.

    The condition reads memory and costs nothing. A condition that cannot be
    evaluated is not met.
    """
    met: set[str] = set()
    for skill_id in skill_ids:
        skill = catalog.skill_by_id(skill_id)
        spec = skill.complete_when if skill is not None else None
        if spec is None or not spec.condition:
            continue
        values = memory.condition_values(skill_id)
        try:
            if evaluate_expression(spec.condition, values):
                met.add(skill_id)
        except ConditionEvaluationError:
            continue
    return met


def _is_progress_event(event: Any, skill_id: str, settable: set[str]) -> bool:
    """Return whether *event* is progress of *skill_id*; see the caller."""
    if isinstance(event, OrderedBlockEntered):
        return event.skill_id == skill_id
    return (
        isinstance(event, (SlotSet, MemorySet))
        and event.key in settable
        and event.value is not None
    )
