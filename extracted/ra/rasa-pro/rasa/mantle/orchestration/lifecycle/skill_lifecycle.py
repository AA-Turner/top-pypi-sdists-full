"""Compose the skill lifecycle concerns for one turn."""

from __future__ import annotations

from typing import (
    Any,
    Dict,
    List,
    Optional,
    Sequence,
)

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.config.preconditions import (
    PreconditionBinding,
)
from rasa.mantle.memory.field import (
    MemoryEntry,
)
from rasa.mantle.memory.manager import (
    MemoryManager,
)
from rasa.mantle.orchestration.lifecycle.activation import Activation
from rasa.mantle.orchestration.lifecycle.activation_frames import ActivationFrames
from rasa.mantle.orchestration.lifecycle.ask_before_filling import (
    answer_recorded_since_question,
    find_collect_ask_index,
)
from rasa.mantle.orchestration.lifecycle.cancel import (
    Cancel,
    response_is_confirmation_question,
)
from rasa.mantle.orchestration.lifecycle.collect_ask_state import (
    CollectStepPosition,
)
from rasa.mantle.orchestration.lifecycle.collect_decisions import (
    CollectDecisions,
    CollectStepAction,
)
from rasa.mantle.orchestration.lifecycle.complete import Complete
from rasa.mantle.orchestration.lifecycle.deps import LifecycleDeps
from rasa.mantle.orchestration.lifecycle.frame_ops import FrameOps
from rasa.mantle.orchestration.lifecycle.memory_view import MemoryView
from rasa.mantle.orchestration.lifecycle.pending_precondition import (
    PendingPrecondition,
    PendingSettlement,
)
from rasa.mantle.orchestration.lifecycle.resume import Resume
from rasa.mantle.orchestration.lifecycle.settable_fields import SettableFields
from rasa.mantle.orchestration.lifecycle.step_lookup import StepLookup
from rasa.mantle.orchestration.turn_result import (
    ResolvedUtterance,
)
from rasa.mantle.skills.catalog import (
    ResolvedActivationTarget,
)
from rasa.mantle.skills.skill import (
    Skill,
)
from rasa.mantle.skills.steps import (
    BaseStep,
    CollectStep,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    Event,
)


class SkillLifecycle:
    """Skill lifecycle for one turn, split across concern objects.

    Each concern owns one part of the lifecycle and receives only its
    lower-layer collaborators directly (no circular back-reference to this
    facade). Callers see a single surface.
    """

    def __init__(self, deps: LifecycleDeps) -> None:
        self._skill_catalog = deps.skill_catalog
        self._cancel_skill_confirmation = deps.cancel_skill_confirmation
        self._memory_view = MemoryView(
            skill_catalog=deps.skill_catalog,
            ask_before_filling=deps.ask_before_filling,
            response_registry=deps.response_registry,
            is_confirmation_question=self.response_is_confirmation_question,
        )
        self._step_lookup = StepLookup(skill_catalog=deps.skill_catalog)
        self._settable_fields = SettableFields(
            skill_catalog=deps.skill_catalog,
            ask_before_filling=deps.ask_before_filling,
        )
        self._collect_decisions = CollectDecisions(
            turn_state=deps.turn_state,
            ask_before_filling=deps.ask_before_filling,
            step_lookup=self._step_lookup,
            memory_view=self._memory_view,
        )
        self._activation_frames = ActivationFrames(
            skill_catalog=deps.skill_catalog,
            step_lookup=self._step_lookup,
        )
        self._frame_ops = FrameOps(
            skill_catalog=deps.skill_catalog,
            turn_state=deps.turn_state,
            activation_frames=self._activation_frames,
            collect_decisions=self._collect_decisions,
        )
        self._activation = Activation(
            skill_catalog=deps.skill_catalog,
            preconditions=deps.preconditions,
            verbatim_trigger_evaluator=deps.verbatim_trigger_evaluator,
            step_lookup=self._step_lookup,
            activation_frames=self._activation_frames,
            frame_ops=self._frame_ops,
        )
        self._resume = Resume(
            skill_catalog=deps.skill_catalog,
            activation=self._activation,
            frame_ops=self._frame_ops,
        )
        self._cancel = Cancel(
            skill_catalog=deps.skill_catalog,
            activation=self._activation,
            frame_ops=self._frame_ops,
            resume=self._resume,
        )
        self._pending_precondition = PendingPrecondition(
            skill_catalog=deps.skill_catalog,
            turn_state=deps.turn_state,
            verbatim_trigger_evaluator=deps.verbatim_trigger_evaluator,
            pending_hold=deps.pending_hold,
            step_lookup=self._step_lookup,
            memory_view=self._memory_view,
            collect_decisions=self._collect_decisions,
            activation_frames=self._activation_frames,
            activation=self._activation,
        )
        self._complete = Complete(
            skill_catalog=deps.skill_catalog,
            activation_frames=self._activation_frames,
            activation=self._activation,
            frame_ops=self._frame_ops,
            collect_decisions=self._collect_decisions,
            resume=self._resume,
            pending_precondition=self._pending_precondition,
        )

    def request_collect_reask(self, tracker_handle: TrackerHandle) -> None:
        """Ask the active collect again on the next lap of this turn."""
        return self._collect_decisions.request_collect_reask(tracker_handle)

    def resolve_activation_target(
        self, target_id: str
    ) -> Optional[ResolvedActivationTarget]:
        """Return the :class:`ResolvedActivationTarget` for *target_id*, or ``None``."""
        return self._step_lookup.resolve_activation_target(target_id)

    def active_collect_step(
        self, tracker_handle: TrackerHandle
    ) -> Optional[CollectStep]:
        """The active frame's :class:`CollectStep`, or ``None``."""
        return self._step_lookup.active_collect_step(tracker_handle)

    def collect_question_already_asked(self, tracker_handle: TrackerHandle) -> bool:
        """Whether the active collect step still counts as already asked."""
        return self._collect_decisions.collect_question_already_asked(tracker_handle)

    def engine_repeats_active_collect(self, tracker_handle: TrackerHandle) -> bool:
        """Whether the active collect on this tracker is repeated."""
        return self._collect_decisions.engine_repeats_active_collect(tracker_handle)

    def collect_question_follows_text_reply(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Whether a text-only model reply must be followed by the collect's ask."""
        return self._collect_decisions.collect_question_follows_text_reply(
            tracker_handle
        )

    def settable_fields_for_turn(
        self, tracker_handle: TrackerHandle
    ) -> tuple[list[str], dict[str, Optional[str]]]:
        """Return skill-wide settable names and descriptions for ``set_memory``."""
        return self._settable_fields.settable_fields_for_turn(tracker_handle)

    def activate(
        self,
        target_id: str,
        session: TrackerHandle,
        *,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
    ) -> bool:
        """Activate *target_id* on the stack as a regular frame."""
        return self._activation.activate(
            target_id, session, skill_id=skill_id, block_id=block_id
        )

    def discard_active_lifecycle_default(self, tracker_handle: TrackerHandle) -> bool:
        """Cancel the active lifecycle prompt without post-cancel routing."""
        return self._activation.discard_active_lifecycle_default(tracker_handle)

    def discard_internal_error_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Drop the internal error skill and resume the skill it parked."""
        return self._activation.discard_internal_error_skill(tracker_handle)

    def discard_button_skipped_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Drop the skipped-button skill and resume the skill it parked."""
        return self._activation.discard_button_skipped_skill(tracker_handle)

    def abandon_all_tasks(self, tracker_handle: TrackerHandle) -> None:
        """Cancel every skill and block frame on the stack, top to bottom."""
        return self._activation.abandon_all_tasks(tracker_handle)

    def is_internal_error_skill_active(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether the internal error skill is the active frame."""
        return self._activation.is_internal_error_skill_active(tracker_handle)

    def is_button_skipped_skill_active(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether the skipped-button skill is the active frame."""
        return self._activation.is_button_skipped_skill_active(tracker_handle)

    def activate_internal_error_skill(
        self, tracker_handle: TrackerHandle, *, reason: str
    ) -> bool:
        """Start the internal error skill for an engine-handled error."""
        return self._activation.activate_internal_error_skill(
            tracker_handle, reason=reason
        )

    def activate_button_skipped_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Start the skipped-button skill for a tap that cannot be applied."""
        return self._activation.activate_button_skipped_skill(tracker_handle)

    def take_pending_hold_note(self) -> Optional[str]:
        """Return and clear notes queued on the hold during this turn."""
        return self._pending_precondition.take_pending_hold_note()

    def activate_builtin_completed_after_knowledge(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Start ``builtin_completed`` after a knowledge answer on an empty stack."""
        return self._activation.activate_builtin_completed_after_knowledge(
            tracker_handle
        )

    def current_memory_values(self, tracker_handle: TrackerHandle) -> Dict[str, Any]:
        """Return current memory values keyed by fully-qualified slot name."""
        return self._memory_view.current_memory_values(tracker_handle)

    def current_memory_entries(
        self, tracker_handle: TrackerHandle
    ) -> Dict[str, MemoryEntry]:
        """Return current memory entries keyed by fully-qualified slot name."""
        return self._memory_view.current_memory_entries(tracker_handle)

    def resolve_response_name(
        self,
        response_name: str,
        tracker_handle: TrackerHandle,
        *,
        substitute_placeholders: bool = True,
    ) -> ResolvedUtterance:
        """Resolve a named response to text, rephrase, buttons, and custom JSON."""
        return self._memory_view.resolve_response_name(
            response_name,
            tracker_handle,
            substitute_placeholders=substitute_placeholders,
        )

    def collect_step_position(
        self, tracker_handle: TrackerHandle
    ) -> Optional[CollectStepPosition]:
        """Return ``(frame_id, step_id)`` when the active step is a collect step."""
        return self._step_lookup.collect_step_position(tracker_handle)

    def resolve_catalog_step(
        self, frame: SkillStackFrame | OrderedBlockStackFrame
    ) -> Optional[BaseStep]:
        """Return the catalog step for *frame*, or a virtual parked cursor."""
        return self._step_lookup.resolve_catalog_step(frame)

    def active_catalog_step(self, tracker_handle: TrackerHandle) -> Optional[BaseStep]:
        """Return the step object for the active frame, or ``None``."""
        return self._step_lookup.active_catalog_step(tracker_handle)

    def blocked_ask_before_filling_names(
        self, tracker_handle: TrackerHandle, skill_id: str
    ) -> frozenset[str]:
        """Return ask_before_filling memory items ``set_memory`` must refuse."""
        return self._settable_fields.blocked_ask_before_filling_names(
            tracker_handle, skill_id
        )

    def settable_fields_for_scope(
        self,
        tracker_handle: TrackerHandle,
        skill_id: str,
        target_id: str,
        *,
        overwrite_ok_field: Optional[str],
        blocked: Optional[frozenset[str]] = None,
    ) -> tuple[list[str], dict[str, Optional[str]]]:
        """Return settable entry names for one skill scope, not the active frame."""
        return self._settable_fields.settable_fields_for_scope(
            tracker_handle,
            skill_id,
            target_id,
            overwrite_ok_field=overwrite_ok_field,
            blocked=blocked,
        )

    def activation_target_id(self, target_id: str) -> str:
        """Map a skill id to the entry target id the stack actually pushes."""
        return self._activation.activation_target_id(target_id)

    def skill_is_on_user_stack(
        self, tracker_handle: TrackerHandle, skill_id: str
    ) -> bool:
        """Return whether *skill_id* already owns a user frame on the stack."""
        return self._activation.skill_is_on_user_stack(tracker_handle, skill_id)

    def precondition_binding_for_skill(
        self, skill: Skill
    ) -> PreconditionBinding | None:
        """Return the configured precondition binding for *skill*, if any."""
        return self._activation.precondition_binding_for_skill(skill)

    def activate_with_preconditions(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        memory_values: Dict[str, Any],
        *,
        frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        new_frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
        reset_memory: bool = True,
    ) -> bool:
        """Activate *target_id*, or pending and its resolver."""
        return self._pending_precondition.activate_with_preconditions(
            target_id,
            tracker_handle,
            memory_values,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
            skill_id=skill_id,
            block_id=block_id,
            reset_memory=reset_memory,
        )

    def clear_parked_consumer_note(self) -> None:
        """Drop a parked-consumer note before a new park writes its own."""
        return self._pending_precondition.clear_parked_consumer_note()

    def take_parked_consumer_note(self) -> Optional[str]:
        """Return and clear the note left by the last park under a live resolver."""
        return self._pending_precondition.take_parked_consumer_note()

    def reask_for_pending_consumer(
        self, target_id: str, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Handle ``activate`` for a consumer already queued under its resolver."""
        return self._pending_precondition.reask_for_pending_consumer(
            target_id, tracker_handle
        )

    def settle_ready_pending_consumer(
        self, tracker_handle: TrackerHandle
    ) -> PendingSettlement | None:
        """Promote a pending skill on top whose precondition is already met."""
        return self._pending_precondition.settle_ready_pending_consumer(tracker_handle)

    def activate_frame(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        *,
        frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        new_frame_type: FlowStackFrameType = FlowStackFrameType.REGULAR,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
        reset_memory: bool = True,
        defer_activation_side_effects: bool = False,
        mantle_push_frame_type: MantleStackFrameType | None = None,
    ) -> bool:
        """Push a new stack frame and emit the appropriate lifecycle events."""
        return self._activation.activate_frame(
            target_id,
            tracker_handle,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
            skill_id=skill_id,
            block_id=block_id,
            reset_memory=reset_memory,
            defer_activation_side_effects=defer_activation_side_effects,
            mantle_push_frame_type=mantle_push_frame_type,
        )

    def authored_block_id(
        self, frame: SkillStackFrame | OrderedBlockStackFrame
    ) -> Optional[str]:
        """Return the authored ordered-block ID for *frame*, if it is a block."""
        return self._activation_frames.authored_block_id(frame)

    def clear_pending_confirmation_for_removed_frames(
        self,
        tracker_handle: TrackerHandle,
        frames: Sequence[SkillStackFrame | OrderedBlockStackFrame],
    ) -> None:
        """Clear a pending confirmation when a bulk stack edit removes its owner."""
        return self._frame_ops.clear_pending_confirmation_for_removed_frames(
            tracker_handle, frames
        )

    def cancel_frames(
        self,
        tracker_handle: TrackerHandle,
        frames: Sequence[SkillStackFrame | OrderedBlockStackFrame],
    ) -> List[Event]:
        """Cancel *frames* and drop any pending confirmation they own."""
        return self._frame_ops.cancel_frames(tracker_handle, frames)

    def reactivate_stacked_same_skill_block(
        self, inline_target_id: str, tracker_handle: TrackerHandle
    ) -> bool:
        """Move an existing same-skill path frame to the top."""
        return self._activation.reactivate_stacked_same_skill_block(
            inline_target_id, tracker_handle
        )

    def stack_keeps_paused_user_task(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether a non-lifecycle ``INTERRUPT`` frame is still stacked."""
        return self._resume.stack_keeps_paused_user_task(tracker_handle)

    def try_resume_suspended_target_in_place(
        self, target_id: str, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Try to resume a target already parked (suspended) deeper in the stack."""
        return self._resume.try_resume_suspended_target_in_place(
            target_id, tracker_handle
        )

    def complete_skill(
        self, tracker_handle: TrackerHandle, *, route_after: bool = True
    ) -> None:
        """Pop the active frame and emit its completion events."""
        return self._complete.complete_skill(tracker_handle, route_after=route_after)

    def complete_active_skill_for_activate_leave(
        self, tracker_handle: TrackerHandle, skill_id: str
    ) -> None:
        """Complete *skill_id* without wrap-up or resume routing."""
        return self._complete.complete_active_skill_for_activate_leave(
            tracker_handle, skill_id
        )

    def cancel_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Abandon the active task, emitting cancel events per cancelled frame."""
        return self._cancel.cancel_skill(tracker_handle)

    def resume_interrupted_frame(
        self, frame: SkillStackFrame | OrderedBlockStackFrame, session: TrackerHandle
    ) -> None:
        """Restore a parked ``INTERRUPT`` frame and emit ``SkillResumed``."""
        return self._frame_ops.resume_interrupted_frame(frame, session)

    def dismiss_interrupt_frames(self, session: TrackerHandle) -> None:
        """Cancel digression frames; abandon any hybrid skill left parked."""
        return self._resume.dismiss_interrupt_frames(session)

    def route_after_skill_finished(
        self,
        anchor: SkillStackFrame | OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
        *,
        restore_parked_sibling: bool,
    ) -> None:
        """Route after a skill's frames are already off the stack."""
        return self._complete.route_after_skill_finished(
            anchor, tracker_handle, restore_parked_sibling=restore_parked_sibling
        )

    def collect_step_action(
        self,
        step: CollectStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> CollectStepAction:
        """Decide what the collect step does on its next lap, without side effects."""
        return self._collect_decisions.collect_step_action(step, frame, tracker_handle)

    def is_skill_off_this_session(
        self, skill: Optional[Skill], memory_values: Dict[str, Any]
    ) -> bool:
        """Return whether *skill* is ``unavailable: true`` or off in this session."""
        return self._pending_precondition.is_skill_off_this_session(
            skill, memory_values
        )

    def response_is_confirmation_question(self, response_name: str | None) -> bool:
        """Return whether *response_name* is an active confirmation question."""
        return response_is_confirmation_question(
            response_name,
            skill_catalog=self._skill_catalog,
            cancel_skill_confirmation=self._cancel_skill_confirmation,
        )

    def answer_recorded_since_question(
        self,
        tracker_handle: TrackerHandle,
        memory: MemoryManager,
        skill_id: str,
        entry_name: str,
        ask_text: str,
        *,
        response_name: Optional[str] = None,
        events_list: Optional[list] = None,
        ask_index: Optional[int] = None,
        ask_scan_start: int = 0,
    ) -> bool:
        """True when *entry_name*'s slot was written after the most recent ask."""
        return answer_recorded_since_question(
            tracker_handle,
            memory,
            skill_id,
            entry_name,
            ask_text,
            response_name=response_name,
            events_list=events_list,
            ask_index=ask_index,
            ask_scan_start=ask_scan_start,
        )

    @staticmethod
    def find_collect_ask_index(
        events_list: list,
        ask_text: str,
        start_index: int = 0,
        response_name: Optional[str] = None,
    ) -> Optional[int]:
        """Return the index of the most recent matching collect ask in *events_list*."""
        return find_collect_ask_index(events_list, ask_text, start_index, response_name)
