"""Step handlers for ``link`` and ``call`` steps."""

from __future__ import annotations

from typing import Any, List

import structlog

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
)
from rasa.mantle.orchestration.call_return import call_return_cursor
from rasa.mantle.orchestration.lifecycle.hybrid_link import finish_hybrid_link_source
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.outcome import StepLoopSignal
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    resolve_call_activation_target_id,
    resolve_link_activation_target_id,
    skill_has_prose,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.skills.skill_utils import (
    owning_skill_id_for_frame,
    skill_for_stack_frame,
)
from rasa.mantle.skills.stack_frame_helpers import catalog_step_id
from rasa.mantle.skills.steps import CallStep, LinkStep
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import OrderedBlockCompleted

structlogger = structlog.get_logger()


class LinkCallHandler:
    """Runs the ``link`` and ``call`` steps of one turn."""

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        step_navigator: StepNavigator,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._step_navigator = step_navigator

    def handle_link(
        self,
        step: LinkStep,
        tracker_handle: TrackerHandle,
    ) -> StepLoopSignal:
        """Complete the current block and activate the linked target.

        A link to another ordered block of the same skill pops only that
        block. The skill frame stays, and the skill ends when the target
        block ends. A link from a hybrid skill to another skill finishes
        the source, including any of its blocks that are still open, before
        the target starts. A link from a skill with no prose completes that
        skill through the normal path. If the target is not found, the
        source is still completed to avoid a stuck stack, and an error is
        logged. If the target is off in this session, the source completes
        without starting it.
        """
        # Defensive: train validates this; refuse if validation was skipped.
        if self._skill_catalog.is_internal_target(step.link):
            structlogger.error(
                "mantle.skill_executor.link_step.internal_not_callable",
                link=step.link,
                message=(
                    "Linked target is an internal sub-block (routable: false) and "
                    "cannot be reached via link:; source target was not completed."
                ),
            )
            return StepLoopSignal.BREAK

        # Capture before the source frame is popped (same-skill link must
        # skip the new-run memory reset).
        source_frame = tracker_handle.active_frame
        caller_skill = skill_for_stack_frame(self._skill_catalog, source_frame)
        target_skill = self._skill_catalog.owning_skill_for_target_id(step.link)
        target_to_activate = resolve_link_activation_target_id(
            self._skill_catalog, step.link
        )
        same_skill_link = (
            caller_skill is not None
            and target_skill is not None
            and caller_skill.id == target_skill.id
        )
        same_skill_block_link = same_skill_link and (
            self._skill_catalog.ordered_block_id_for_target(target_to_activate)
            is not None
        )
        if same_skill_block_link:
            self._pop_block_keeping_skill(tracker_handle)
        elif caller_skill is not None and skill_has_prose(caller_skill):
            self._finish_hybrid_link_source(caller_skill, tracker_handle)
        else:
            self._lifecycle.complete_skill(tracker_handle)
        memory_values = self._lifecycle.current_memory_values(tracker_handle)
        if not same_skill_link and self._lifecycle.is_skill_off_this_session(
            target_skill, memory_values
        ):
            structlogger.warning(
                "mantle.skill_executor.link_step.target_unavailable",
                link=step.link,
                message=(
                    "Linked skill became unavailable this session; the source "
                    "was completed and the target was not activated."
                ),
            )
            return StepLoopSignal.CONTINUE
        if not self._lifecycle.activate_with_preconditions(
            target_to_activate,
            tracker_handle,
            memory_values,
            skill_id=target_skill.id if target_skill else None,
            block_id=self._skill_catalog.ordered_block_id_for_target(
                target_to_activate
            ),
            reset_memory=not same_skill_link,
        ):
            if (
                self._skill_catalog.resolve_activation_target(target_to_activate)
                is None
            ):
                structlogger.error(
                    "mantle.skill_executor.link_step.unknown_target",
                    link=step.link,
                    message=(
                        "Linked target not found; source target was completed but "
                        "the target was not activated. Check the skill.md link target."
                    ),
                )
            else:
                structlogger.warning(
                    "mantle.skill_executor.link_step.not_activated",
                    link=step.link,
                    message=(
                        "Linked target exists but was not started; source target "
                        "was completed. The precondition resolver logs why it refused."
                    ),
                )
        return StepLoopSignal.CONTINUE

    def handle_call(
        self,
        step: CallStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> StepLoopSignal:
        """Advance past the call site and push the called target as a new frame.

        A target that is off in this session is skipped: the caller advances
        and continues.
        """
        # Defensive: train validates this; refuse if validation was skipped.
        if self._skill_catalog.is_internal_target(step.call):
            structlogger.error(
                "mantle.skill_executor.call_step.internal_not_callable",
                call=step.call,
                message=(
                    "Called target is an internal sub-block (routable: false) and "
                    "cannot be reached via call:; caller was not advanced."
                ),
            )
            return StepLoopSignal.BREAK

        # A deterministic call: is not a user digression. Clear a stale INTERRUPT
        # marker (e.g. from a redundant activate) so callee completion does
        # not surface the resume prompt for work that never paused.
        if frame.frame_type == MantleStackFrameType.INTERRUPT:
            self._lifecycle.resume_interrupted_frame(frame, tracker_handle)
            active = tracker_handle.active_frame
            if isinstance(active, OrderedBlockStackFrame):
                frame = active

        # Park past the CallStep on a synthetic cursor before pushing the
        # callee so a return does not re-enter the call. The virtual route
        # resolves ``next`` (including omitted→END) after the callee pops.
        self._step_navigator.advance_step(
            frame, call_return_cursor(step), tracker_handle
        )
        target_skill = self._skill_catalog.owning_skill_for_target_id(step.call)
        target_to_activate = resolve_call_activation_target_id(
            self._skill_catalog, step.call
        )
        caller_skill = skill_for_stack_frame(self._skill_catalog, frame)
        same_skill_call = (
            caller_skill is not None
            and target_skill is not None
            and caller_skill.id == target_skill.id
        )
        memory_values = self._lifecycle.current_memory_values(tracker_handle)
        if not same_skill_call and self._lifecycle.is_skill_off_this_session(
            target_skill, memory_values
        ):
            structlogger.warning(
                "mantle.skill_executor.call_step.target_unavailable",
                call=step.call,
                message=(
                    "Called skill became unavailable this session; the call "
                    "was skipped and the caller continues."
                ),
            )
            return StepLoopSignal.CONTINUE
        self._lifecycle.activate_with_preconditions(
            target_to_activate,
            tracker_handle,
            memory_values,
            skill_id=target_skill.id if target_skill else None,
            block_id=self._skill_catalog.ordered_block_id_for_target(
                target_to_activate
            ),
            new_frame_type=FlowStackFrameType.CALL,
            reset_memory=not same_skill_call,
        )
        return StepLoopSignal.CONTINUE

    def _pop_block_keeping_skill(self, tracker_handle: TrackerHandle) -> None:
        """Pop the active block and keep the skill frame under it.

        Same-skill ``link:`` uses this so the handoff does not emit
        ``SkillCompleted``. The skill ends later, when its last block ends.
        """
        new_stack = tracker_handle.stack.copy()
        if new_stack.is_empty():
            structlogger.warning("mantle.skill_executor.link_step.no_active_frame")
            return

        popped = new_stack.pop()
        if not isinstance(popped, OrderedBlockStackFrame):
            structlogger.warning(
                "mantle.skill_executor.link_step.non_block_frame",
                frame_type=type(popped).__name__,
            )
            return

        tracker_handle.clear_pending_tool_confirmation_if_owned_by(
            frame_id=popped.frame_id,
            skill_id=popped.skill_id,
        )
        completed_skill_id = owning_skill_id_for_frame(self._skill_catalog, popped)
        events: List[Any] = []
        completed_block_id = self._lifecycle.authored_block_id(popped)
        if completed_skill_id is not None and completed_block_id is not None:
            events.append(
                OrderedBlockCompleted(
                    skill_id=completed_skill_id,
                    block_id=completed_block_id,
                    step_id=catalog_step_id(popped),
                )
            )
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)

    def _finish_hybrid_link_source(
        self,
        source_skill: Skill,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Finish a hybrid skill whose block linked to another skill.

        Applies one stack update from :func:`finish_hybrid_link_source` and
        clears a confirmation owned by a removed frame. Routing then matches
        any other skill ending, except a parked sibling is not restored.
        The caller activates the link target afterwards.

        A ``None`` result means the top frame is not a block, so the source
        stays. A link step runs from a block and does not produce that shape.

        Args:
            source_skill: Hybrid skill that owned the linking block.
            tracker_handle: Live tracker wrapper for this turn.
        """
        new_stack = tracker_handle.stack.copy()
        finish = finish_hybrid_link_source(
            self._skill_catalog, new_stack.frames, source_skill.id
        )
        if finish is None:
            return
        self._lifecycle.clear_pending_confirmation_for_removed_frames(
            tracker_handle, finish.removed_frames
        )
        new_stack.frames = list(finish.remaining_frames)
        tracker_handle.apply_events(
            [*finish.events, *tracker_handle.create_stack_update_events(new_stack)]
        )
        self._lifecycle.route_after_skill_finished(
            finish.routing_anchor,
            tracker_handle,
            restore_parked_sibling=False,
        )
