"""Validation and target-resolution helpers for ``activate`` and ``enter``."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
    format_not_routable_activate_refusal_as_json,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    dispatch_error,
    dispatch_hint,
)
from rasa.mantle.orchestration.lifecycle.ask_before_filling import (
    AskBeforeFilling,
)
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.prompts.state import paused_ordered_block_target_ids
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    entry_target_id_for_skill,
    ordered_blocks_in_body,
    skill_has_prose,
)
from rasa.mantle.skills.skill import Skill, format_ordered_block_target_id
from rasa.mantle.skills.skill_utils import (
    is_wrap_up_or_csat_block,
    target_id_for_frame,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.result import ActivateSkill

structlogger = structlog.get_logger()


def memory_values_as_after_reset(
    lifecycle: SkillLifecycle,
    tracker_handle: TrackerHandle,
    skill: Skill,
) -> dict[str, Any]:
    """Return the turn's memory with *skill*'s fields at their schema defaults.

    A new run resets that skill before the precondition is judged. A value
    left by a previous run must not open the gate, and neither does a
    value stated in this ``activate`` call.
    """
    values = dict(lifecycle.current_memory_values(tracker_handle))
    memory = tracker_handle.memory
    for name, field in skill.memory.definition.all_fields().items():
        try:
            slot_name = memory.resolve(skill.id, name)
        except ValueError:
            continue
        values[slot_name] = field.initial_value
    return values


def activate_failure_note(
    skill_catalog: SkillCatalog,
    lifecycle: SkillLifecycle,
    target_id: str,
    owning_skill: Optional[Skill],
) -> str:
    """Explain why ``activate`` could not start *target_id*.

    A missing target and a missing resolver skill both make activation
    return false. The resolver case is a configuration error.
    """
    if owning_skill is not None:
        binding = lifecycle.precondition_binding_for_skill(owning_skill)
        if binding is not None:
            resolver = skill_catalog.skill_by_id(binding.resolve_with)
            if resolver is None or entry_target_id_for_skill(resolver) is None:
                return format_engine_refusal_as_json(
                    "activate failed: precondition resolver "
                    f"'{binding.resolve_with}' is not configured."
                )
    return format_engine_refusal_as_json(
        f"activate failed: entry '{target_id}' not found."
    )


def enter_target_ids(
    skill_catalog: SkillCatalog,
    tracker_handle: TrackerHandle,
    memory_values: dict[str, Any],
) -> list[str]:
    """Return the ids ``enter`` accepts: candidates owned by the running skill."""
    active_target_id = tracker_handle.active_target_id
    return skill_catalog.same_skill_target_ids(
        skill_catalog.get_startable_candidate_target_ids(
            memory_values,
            active_target_id=active_target_id,
            paused_block_ids=paused_ordered_block_target_ids(
                tracker_handle.tracker, skill_catalog
            ),
        ),
        active_target_id,
    )


def activate_args_starting_the_skill(
    skill_catalog: SkillCatalog,
    tool_args: dict[str, Any],
    tracker_handle: TrackerHandle,
    memory_values: Mapping[str, Any],
) -> tuple[dict[str, Any], str | None]:
    """Start the owning skill when ``activate`` names one of its blocks.

    ``activate`` lists skill ids. A ``{skill_id}__{block_id}`` the model
    still sends is accepted when that block belongs to a startable skill.
    The call then starts the skill and leaves the block closed. A hybrid
    skill begins in its prose. A fully guided skill opens its entry block
    on its own once that skill id is active.

    Returns:
        The args to dispatch, and a refusal when the block's skill cannot
        be started. Args are unchanged when *target_id* is not a block, and
        when that block is already the active frame so the usual
        already-on-the-stack result still applies.
    """
    target_id = str(tool_args.get("target_id", ""))
    if (
        not target_id
        or skill_catalog.ordered_block_id_for_target(target_id) is None
        or tracker_handle.active_target_id == target_id
    ):
        return tool_args, None
    owning = skill_catalog.owning_skill_for_target_id(target_id)
    startable = set(skill_catalog.routable_skill_ids(dict(memory_values)))
    if owning is None or owning.id not in startable:
        return tool_args, format_not_routable_activate_refusal_as_json(target_id)
    rewritten = dict(tool_args)
    rewritten["target_id"] = owning.id
    return rewritten, None


def continue_running_skill(
    skill_catalog: SkillCatalog,
    tool_args: dict[str, Any],
    tracker_handle: TrackerHandle,
) -> str | None:
    """Leave the stack as is when ``activate`` names the running skill.

    After a knowledge search ``activate`` lists the running skill so the
    model can resume it. Resuming continues the live frame. Without this a
    skill id would lift the prose above an internal block.
    """
    target_id = str(tool_args.get("target_id", ""))
    owning = skill_catalog.owning_skill_for_target_id(target_id) if target_id else None
    if owning is None or owning.id != tracker_handle.active_skill_id:
        return None
    return f"'{owning.id}' is already running; continuing it."


def refuse_activate_of_enter_target(
    skill_catalog: SkillCatalog,
    tool_args: dict[str, Any],
    tracker_handle: TrackerHandle,
    memory_values: dict[str, Any],
    *,
    enter_offered: bool,
) -> str | None:
    """Refuse ``activate`` for a move that ``enter`` was offered to make.

    ``activate`` leaves the running skill; moves inside it belong to
    ``enter``. After a knowledge search ``enter`` is not offered, so
    ``activate`` keeps those ids and nothing is refused. *enter_offered*
    is the tool list from the iteration that produced this call.
    """
    if not enter_offered:
        return None
    target_id = str(tool_args.get("target_id", ""))
    if target_id not in set(
        enter_target_ids(skill_catalog, tracker_handle, memory_values)
    ):
        return None
    structlogger.warning(
        "mantle.skill_executor.activate.enter_target_refused",
        target_id=target_id,
    )
    return format_engine_refusal_as_json(
        f"Cannot activate '{target_id}': it is part of the running skill. "
        "Call `enter` with it instead."
    )


def promotes_stacked_same_skill_target(
    skill_catalog: SkillCatalog,
    target_id: str,
) -> bool:
    """Return whether a stacked same-skill id may be lifted to the top.

    A skill id promotes only when that skill has prose, so the model can
    return to it from an internal block. A blocks-only skill id is the
    wrapper frame; lifting it leaves the called block. A compiled block
    id still promotes.
    """
    skill = skill_catalog.skill_by_id(target_id)
    if skill is None:
        return True
    return skill_has_prose(skill)


def is_target_on_stack(target_id: str, tracker_handle: TrackerHandle) -> bool:
    """Return whether *target_id* already has a frame anywhere on the stack."""
    return any(
        target_id_for_frame(frame) == target_id
        for frame in tracker_handle.skill_and_block_frames()
    )


def activate_skill_target_id(
    skill_catalog: SkillCatalog,
    tool_name: str,
    instruction: ActivateSkill,
) -> Optional[str]:
    """Return the target id an ``ActivateSkill`` addresses, or ``None``.

    ``ordered_block`` names an ordered block of the skill; without it the
    skill's entry target is used. ``None`` (logged) when the skill is
    unknown, has no entry target, does not own the requested block, or the
    block is internal (``routable: false``), which ``call:`` steps refuse
    as well. Availability is the caller's check, made once it knows the
    target is not already on the stack.
    """
    skill = skill_catalog.skill_by_id(instruction.skill_id)
    if skill is None:
        target_id = None
    elif instruction.ordered_block is None:
        target_id = entry_target_id_for_skill(skill)
    elif any(
        block.block_id == instruction.ordered_block
        for block in ordered_blocks_in_body(skill)
    ):
        target_id = format_ordered_block_target_id(skill.id, instruction.ordered_block)
    else:
        target_id = None
    if target_id is None:
        structlogger.warning(
            "mantle.skill_executor.tool.next.unknown_target",
            tool=tool_name,
            skill_id=instruction.skill_id,
            ordered_block=instruction.ordered_block,
        )
        return None
    if skill_catalog.is_internal_target(target_id):
        structlogger.warning(
            "mantle.skill_executor.tool.next.internal_target",
            tool=tool_name,
            skill_id=instruction.skill_id,
            target_id=target_id,
        )
        return None
    return target_id


def refusal_for_activate_under_other_skill(
    target_id: str,
    active_target_id: Optional[str],
) -> str:
    """Return the refusal for resuming a skill that is not in charge.

    ``active_target_id`` is the skill that is still unfinished. When it
    is missing, the sentence names only the requested skill.

    Args:
        target_id: Skill or block the model asked to resume.
        active_target_id: Skill or block that is in charge, if any.

    Returns:
        The refusal text. The caller wraps it as an engine refusal.
    """
    if active_target_id is None:
        return f"Cannot resume '{target_id}': it is not the active skill."
    return (
        f"Cannot resume '{target_id}': '{active_target_id}' is still "
        f"active and unfinished. Finish '{active_target_id}' before "
        f"'{target_id}' can continue."
    )


def open_collect_continue_note(
    tracker_handle: TrackerHandle,
    *,
    lifecycle: SkillLifecycle,
    ask_before_filling: AskBeforeFilling,
) -> Optional[str]:
    """Name a collect field the live frame has not recorded since its ask.

    Shared by ``enter`` and ``activate`` when the target is already the
    live frame. The note names the field only. The value can be PII.

    Emit the field hint only when the ask is locatable since this collect
    step became active and there is no post-ask ``MemorySet`` for the
    field. A missing ask (rephrased delivery without ``utter_action``,
    placeholder mismatch) keeps the plain continue note.
    """
    step = lifecycle.active_collect_step(tracker_handle)
    frame = tracker_handle.active_frame
    if (
        step is None
        or frame is None
        or not isinstance(frame, OrderedBlockStackFrame)
        or step.utterance is None
    ):
        return None
    resolved = lifecycle.resolve_response_name(step.utterance, tracker_handle)
    memory = tracker_handle.memory
    skill_id, _ = memory.resolve_scope(frame)
    events = list(getattr(tracker_handle.tracker, "events", None) or [])
    ask_scan_start = ask_before_filling.step_scan_start(
        tracker_handle,
        events,
        skill_id=skill_id,
        block_id=lifecycle.authored_block_id(frame),
        frame_id=frame.frame_id,
        step_id=frame.step_id,
    )
    if ask_scan_start is None:
        return None
    ask_index = SkillLifecycle.find_collect_ask_index(
        events,
        resolved.text,
        start_index=ask_scan_start,
        response_name=step.utterance,
    )
    if ask_index is None:
        return None
    if lifecycle.answer_recorded_since_question(
        tracker_handle,
        memory,
        skill_id,
        step.collect,
        resolved.text,
        response_name=step.utterance,
        events_list=events,
        ask_index=ask_index,
        ask_scan_start=ask_scan_start,
    ):
        return None
    return (
        f"'{step.collect}' has not been recorded since it was asked. "
        "Record it with set_memory."
    )


def validate_activate_args(
    target_id: str,
    tracker_handle: TrackerHandle,
    memory_values: Dict[str, Any],
    *,
    skill_catalog: SkillCatalog,
    lifecycle: SkillLifecycle,
    ask_before_filling: AskBeforeFilling,
) -> DispatchResult | None:
    """Validate an ``activate`` request before stack mutation.

    ``target_id`` is a skill id, or ``{skill_id}__{block_id}`` for an
    ordered block. Returns a :class:`DispatchResult` when the call should
    stop early, or ``None`` when activation may proceed. A target that is
    on the stack under a different unfinished skill returns an engine
    refusal.
    """
    # The target already in charge is a real continue. A same-family frame
    # below the top is left for the later lift when promotion is allowed:
    # a top-only check would miss parent prose under its own block and
    # push a duplicate. A target on the stack that is not in that family
    # is refused. Saying it is continuing teaches the model that a
    # different unfinished skill stepped aside.
    active_target_id = tracker_handle.active_target_id
    if target_id and target_id == active_target_id:
        structlogger.debug(
            "mantle.skill_executor.dispatch.activate.already_on_stack",
            target_id=target_id,
            active_target_id=active_target_id,
        )
        note = f"'{target_id}' is already on the stack; continuing it."
        open_question = open_collect_continue_note(
            tracker_handle,
            lifecycle=lifecycle,
            ask_before_filling=ask_before_filling,
        )
        if open_question is None:
            return dispatch_hint(note)
        return dispatch_hint(f"{note} {open_question}")

    if target_id and is_target_on_stack(target_id, tracker_handle):
        same_skill_below_top = (
            active_target_id is not None
            and skill_catalog.is_same_inline_family(active_target_id, target_id)
            and is_target_frame_below_top(tracker_handle, target_id)
        )
        if same_skill_below_top and promotes_stacked_same_skill_target(
            skill_catalog, target_id
        ):
            return None
        if not same_skill_below_top:
            structlogger.debug(
                "mantle.skill_executor.dispatch.activate.already_on_stack",
                target_id=target_id,
                active_target_id=active_target_id,
            )
            return dispatch_error(
                format_engine_refusal_as_json(
                    refusal_for_activate_under_other_skill(target_id, active_target_id)
                )
            )

    allowed_target_ids = set(
        skill_catalog.get_startable_candidate_target_ids(
            memory_values,
            active_target_id=active_target_id,
            paused_block_ids=paused_ordered_block_target_ids(
                tracker_handle.tracker, skill_catalog
            ),
        )
    )
    # Skill commands may start allowlisted engine-managed ids (today
    # ``builtin_session_start``) even though they stay off the LLM
    # ``activate`` enum. Do not use ``can_start_from_command`` here: that
    # is true for every routable skill and would bypass turn-scoped
    # activate exclusions (for example a blocks-only skill id while a
    # called block is top).
    if (
        target_id not in allowed_target_ids
        and not skill_catalog.is_command_startable_engine_managed_entry(target_id)
    ):
        structlogger.warning(
            "mantle.skill_executor.dispatch.activate.not_activatable",
            target_id=target_id,
        )
        return dispatch_error(format_not_routable_activate_refusal_as_json(target_id))
    return None


def resolve_activate_frame_type(
    skill_catalog: SkillCatalog,
    active_target_id: Optional[str],
    target_id: str,
    owning_skill: Optional[Skill],
    parent_skill_id: Optional[str],
) -> tuple[Optional[FlowStackFrameType], Optional[str]]:
    """Choose the stack frame type for a new ``activate`` push.

    Returns ``(frame_type, None)`` on success, or ``(None, error)`` when the
    requested target is not a valid entry for a delegated skill.
    """
    # Same-skill internal: park current top inline, except prose → ordered
    # block (both stay ``regular``). Same-skill block↔block / main↔sub
    # still park (same-skill block switch).
    if skill_catalog.is_inline_sub_target_activation(active_target_id, target_id):
        if (
            active_target_id is not None
            and not skill_catalog.is_internal_target(active_target_id)
            and skill_catalog.ordered_block_id_for_target(active_target_id) is None
            and skill_catalog.ordered_block_id_for_target(target_id) is not None
        ):
            return FlowStackFrameType.REGULAR, None
        return FlowStackFrameType.INLINE_REFERENCE, None
    if active_target_id is None:
        return FlowStackFrameType.REGULAR, None
    if is_wrap_up_or_csat_block(skill_catalog, active_target_id):
        return FlowStackFrameType.REGULAR, None
    if parent_skill_id and skill_catalog.is_referenced_skill_target(
        parent_skill_id, target_id
    ):
        return FlowStackFrameType.REGULAR, None
    if parent_skill_id and skill_catalog.is_referenced_block_target(
        parent_skill_id, target_id
    ):
        return FlowStackFrameType.REGULAR, None
    # Do not activate a block that is not the skill's entry block.
    if (
        owning_skill is not None
        and parent_skill_id
        and owning_skill.id != parent_skill_id
        and skill_catalog.is_referenced_skill_id(parent_skill_id, owning_skill.id)
    ):
        entry_target_id = entry_target_id_for_skill(owning_skill)
        structlogger.warning(
            "mantle.skill_executor.dispatch.activate.wrong_entry_target",
            target_id=target_id,
            skill_id=owning_skill.id,
            entry_target_id=entry_target_id,
        )
        return None, format_engine_refusal_as_json(
            f"Cannot activate '{target_id}': delegated skill "
            f"'{owning_skill.id}' must be entered via entry target "
            f"'{entry_target_id}'."
        )
    return FlowStackFrameType.INTERRUPT, None


def is_target_frame_below_top(
    tracker_handle: TrackerHandle,
    target_id: str,
) -> bool:
    """Verify whether *target_id* already has a user frame under the active top.

    Used before an inline family switch: if the target is already on the
    stack below the current top, the lifecycle's
    ``reactivate_stacked_same_skill_block`` can reorder it instead of pushing
    a duplicate frame. Returns ``False``
    when the stack has fewer than two user frames or *target_id* is absent
    below the top.

    Matches ``OrderedBlockStackFrame`` and hybrid prose ``SkillStackFrame``
    (``skill_id`` equals *target_id*).
    """
    frames = tracker_handle.stack.frames
    if len(frames) <= 1:
        return False
    return any(
        isinstance(frame, (OrderedBlockStackFrame, SkillStackFrame))
        and target_id_for_frame(frame) == target_id
        for frame in frames[:-1]
    )
