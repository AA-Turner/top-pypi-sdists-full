"""Resume, park, or start an ``activate`` target on the dialogue stack."""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.config.preconditions import precondition_satisfied
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    join_field_notes,
)
from rasa.mantle.orchestration.lifecycle.cancel_above_caller import (
    plan_cancel_above_caller,
)
from rasa.mantle.orchestration.lifecycle.paused_tasks import (
    leftover_answer_clear_events,
)
from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
from rasa.mantle.orchestration.lifecycle.skill_digression import (
    resume_in_place_tool_result,
)
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.lifecycle.stated_fields import (
    FieldStart,
    StatedFieldsWriter,
)
from rasa.mantle.orchestration.skill_activate_leave import (
    ActivateLeavePolicy,
    resolve_activate_leave_policy,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.dispatch_notes import (
    note_as_dispatch,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.validation import (
    activate_failure_note,
    memory_values_as_after_reset,
    resolve_activate_frame_type,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill import Skill
from rasa.mantle.skills.skill_utils import (
    paused_task_waiting_items,
    should_discard_default_before_activate,
    skills_with_progress_this_run,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import Event

structlogger = structlog.get_logger()


class _StartDecision(BaseModel):
    """How ``start`` should land *target_id* on the stack."""

    model_config = ConfigDict(frozen=True)

    park: bool
    frame_type: FlowStackFrameType
    has_bag: bool
    on_stack: bool
    activation_memory: Mapping[str, Any]
    complete_active_first: bool = False


class ActivateStarter:
    """Land an ``activate`` target on the stack for one turn.

    Stated values are written only after the target is active. A target that
    still waits on a precondition is parked on the pending hold instead.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        pending_hold: PendingHold,
        stated_fields: StatedFieldsWriter,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._pending_hold = pending_hold
        self._stated_fields = stated_fields

    async def resume_with_fields(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        owning_skill: Skill | None,
        active_skill_before: str | None,
        stated_fields: Any,
    ) -> DispatchResult | None:
        """Resume a parked skill in place and record *stated_fields* on it.

        Runs before validation. Validation does not move the stack, so an
        interrupted skill would be refused and the live skill would stay on
        top. A resume does not reset memory, except that a value stored on the
        question a paused block is waiting on is cleared once the resume has
        happened, when *stated_fields* answer it (see
        :func:`~rasa.mantle.orchestration.lifecycle.paused_tasks.leftover_answer_clear_events`).
        """
        if not target_id:
            return None
        waiting_item = (
            paused_task_waiting_items(
                self._skill_catalog, tracker_handle.stack.frames
            ).get(owning_skill.id)
            if owning_skill is not None and isinstance(stated_fields, dict)
            else None
        )
        resume_note = self._lifecycle.try_resume_suspended_target_in_place(
            target_id, tracker_handle
        )
        if resume_note is None:
            resume_note = self._try_cancel_callee_above_caller(
                target_id, tracker_handle
            )
        if resume_note is None:
            return None
        structlogger.debug(
            "mantle.skill_executor.dispatch.activate.resume_in_place_handled",
            target_id=target_id,
            event_info=("activate resume-in-place path handled the request."),
        )
        field_note = None
        if owning_skill is not None and owning_skill.id != active_skill_before:
            await self._pending_hold.apply_promoted(tracker_handle)
            if waiting_item is not None:
                tracker_handle.apply_events(
                    leftover_answer_clear_events(
                        tracker_handle.memory,
                        owning_skill.id,
                        waiting_item,
                        stated_fields,
                    )
                )
            field_note = join_field_notes(
                self._lifecycle.take_pending_hold_note(),
                await self._stated_fields.write(
                    stated_fields,
                    tracker_handle,
                    skill=owning_skill,
                    start=FieldStart.RESUME,
                    run_triggers=tracker_handle.active_skill_id == owning_skill.id,
                ),
            )
        return note_as_dispatch(join_field_notes(field_note, resume_note))

    def add_to_parked_hold(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        owning_skill: Skill | None,
        stated_fields: Any,
    ) -> DispatchResult | None:
        """Add *stated_fields* to a skill that is still waiting to start.

        Repeating the open question only happens when that skill is queued
        under the skill that is running now.
        """
        if (
            not target_id
            or owning_skill is None
            or not self._pending_hold.is_waiting(
                tracker_handle.stack.frames, owning_skill.id
            )
        ):
            return None
        field_note = self._pending_hold.merge(
            tracker_handle,
            owning_skill,
            stated_fields,
        )
        pending_note = self._lifecycle.reask_for_pending_consumer(
            target_id, tracker_handle
        )
        if pending_note is None and field_note is not None:
            pending_note = f"'{owning_skill.id}' is waiting to start."
        if pending_note is None and field_note is None:
            return None
        return note_as_dispatch(join_field_notes(field_note, pending_note))

    async def start(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
        *,
        owning_skill: Skill | None,
        active_skill_before: str | None,
        stated_fields: Any,
    ) -> str | None:
        """Start the activate target, writing stated fields only after it is active."""
        decision = self._plan_start(
            target_id,
            tracker_handle,
            memory_values,
            owning_skill=owning_skill,
            active_skill_before=active_skill_before,
            stated_fields=stated_fields,
        )
        if isinstance(decision, str):
            return decision
        if decision.complete_active_first and active_skill_before is not None:
            self._lifecycle.complete_active_skill_for_activate_leave(
                tracker_handle,
                active_skill_before,
            )
        if decision.park and owning_skill is not None:
            return self._pending_hold.park(
                target_id,
                stated_fields,
                tracker_handle,
                owning_skill=owning_skill,
                frame_type=decision.frame_type,
            )

        self._lifecycle.clear_parked_consumer_note()
        activated = self._lifecycle.activate_with_preconditions(
            target_id,
            tracker_handle,
            dict(decision.activation_memory),
            frame_type=decision.frame_type,
            skill_id=owning_skill.id if owning_skill else None,
            block_id=self._skill_catalog.ordered_block_id_for_target(target_id),
            reset_memory=True,
        )
        if not activated:
            return activate_failure_note(
                self._skill_catalog, self._lifecycle, target_id, owning_skill
            )
        field_note = None
        if decision.has_bag and owning_skill is not None:
            field_note = await self._stated_fields.write(
                stated_fields,
                tracker_handle,
                skill=owning_skill,
                start=FieldStart.RESUME if decision.on_stack else FieldStart.FRESH,
                run_triggers=tracker_handle.active_skill_id == owning_skill.id,
            )
        return join_field_notes(field_note, self._lifecycle.take_parked_consumer_note())

    def _try_cancel_callee_above_caller(
        self, target_id: str, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Cancel call/link callees above a stacked caller and leave it running.

        Used when the customer asks to return to a skill still on the stack
        under an unfinished ``call:`` or post-``call:``→``link:`` callee.
        Digression ``INTERRUPT`` resume is handled earlier; this path must not
        cancel the caller with the callee.

        Returns:
            A resume note when the callee span was abandoned, else ``None``
            (including unrelated ``REGULAR`` skills without a call/link).
        """
        frames = list(tracker_handle.stack.frames)
        plan = plan_cancel_above_caller(self._skill_catalog, frames, target_id)
        if plan is None:
            return None

        new_stack = tracker_handle.stack.copy()
        new_stack.frames = list(frames[: plan.span_end])
        events: List[Event] = self._lifecycle.cancel_frames(
            tracker_handle, list(plan.frames_to_cancel)
        )
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)

        structlogger.debug(
            "mantle.skill_executor.dispatch.activate.cancel_callee_above_caller",
            target_id=target_id,
            cancelled_above=len(plan.frames_to_cancel),
            event_info=(
                "Abandoned call/link callees above the stacked caller so "
                "activate can continue that skill."
            ),
        )
        return resume_in_place_tool_result(
            target_id,
            parked_live_skill=False,
            cancelled_user_digression=False,
            abandoned_stacked_callee=True,
            kept_paused_task=self._lifecycle.stack_keeps_paused_user_task(
                tracker_handle
            ),
        )

    def _plan_start(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
        *,
        owning_skill: Skill | None,
        active_skill_before: str | None,
        stated_fields: Any,
    ) -> _StartDecision | str:
        """Return how to start the activate target, or a refusal string."""
        active_target_id = tracker_handle.active_target_id
        complete_active_first = False
        if should_discard_default_before_activate(
            self._skill_catalog, tracker_handle.active_frame, owning_skill
        ):
            if not self._lifecycle.discard_active_lifecycle_default(tracker_handle):
                return format_engine_refusal_as_json(
                    "activate failed: could not discard the active default skill."
                )
            frame_type = FlowStackFrameType.REGULAR
        else:
            parent_skill_id, _ = tracker_handle.memory_scope()
            resolved_frame_type, frame_type_error = resolve_activate_frame_type(
                self._skill_catalog,
                active_target_id,
                target_id,
                owning_skill,
                parent_skill_id,
            )
            if frame_type_error is not None:
                return frame_type_error
            if resolved_frame_type is None:
                return format_engine_refusal_as_json(
                    f"activate failed: could not resolve frame type for '{target_id}'."
                )
            frame_type = resolved_frame_type

        starts_other_skill = (
            owning_skill is not None and owning_skill.id != active_skill_before
        )
        has_bag = (
            starts_other_skill
            and owning_skill is not None
            and isinstance(stated_fields, dict)
            and bool(stated_fields)
        )
        binding = (
            self._lifecycle.precondition_binding_for_skill(owning_skill)
            if owning_skill is not None
            else None
        )
        on_stack = owning_skill is not None and self._lifecycle.skill_is_on_user_stack(
            tracker_handle, owning_skill.id
        )
        activation_memory = memory_values
        if owning_skill is not None and binding is not None and not on_stack:
            activation_memory = memory_values_as_after_reset(
                self._lifecycle, tracker_handle, owning_skill
            )
        if (
            frame_type == FlowStackFrameType.INTERRUPT
            and active_skill_before is not None
        ):
            active_skill = self._skill_catalog.skill_by_id(active_skill_before)
            events = getattr(tracker_handle.tracker, "events", None) or ()
            active_frame = tracker_handle.active_frame
            active_has_progress = (
                tracker_handle.pending_tool_confirmation_for_active_frame() is not None
                or active_skill_before
                in skills_with_progress_this_run(
                    self._skill_catalog,
                    events,
                    {active_skill_before},
                )
            )
            waits_on_active_resolver = (
                binding is not None
                and not on_stack
                and binding.resolve_with == active_skill_before
                and not precondition_satisfied(binding, activation_memory)
            )
            leave_policy = resolve_activate_leave_policy(
                active_skill=active_skill,
                events=events,
                active_frame_type=(
                    active_frame.frame_type if active_frame is not None else None
                ),
                active_is_ordered_block=isinstance(
                    active_frame, OrderedBlockStackFrame
                ),
                active_has_progress=active_has_progress,
            )
            if leave_policy is ActivateLeavePolicy.COMPLETE_THEN_START:
                frame_type = FlowStackFrameType.REGULAR
                complete_active_first = not waits_on_active_resolver
            elif leave_policy is ActivateLeavePolicy.KEEP_REGULAR:
                frame_type = FlowStackFrameType.REGULAR
        park = (
            has_bag
            and binding is not None
            and not on_stack
            and owning_skill is not None
            and not precondition_satisfied(binding, activation_memory)
        )
        return _StartDecision(
            park=park,
            frame_type=frame_type,
            has_bag=has_bag,
            on_stack=on_stack,
            activation_memory=activation_memory,
            complete_active_first=complete_active_first,
        )
