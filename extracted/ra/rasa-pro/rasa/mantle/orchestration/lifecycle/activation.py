"""Activates skills and pushes their frames onto the dialogue stack."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    List,
    Optional,
)

import structlog

from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.builtin_skills import (
    BUILTIN_BUTTON_SKIPPED,
    BUILTIN_COMPLETED,
    BUILTIN_INTERNAL_ERROR,
)
from rasa.mantle.config.preconditions import (
    PreconditionBinding,
)
from rasa.mantle.memory.manager import (
    ERROR_REASON_ENTRY,
)
from rasa.mantle.skills.catalog import (
    entry_target_id_for_skill,
)
from rasa.mantle.skills.skill import (
    Skill,
)
from rasa.mantle.skills.skill_utils import (
    entry_id_for_skill_id,
    lifecycle_skill_id_for_frame,
    owning_skill_id_for_frame,
)
from rasa.mantle.skills.stack_frame_helpers import (
    catalog_step_id,
    target_id_for_frame,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    Event,
    OrderedBlockEntered,
    SkillActivated,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from rasa.mantle.config.preconditions import PreconditionBinding
    from rasa.mantle.orchestration.lifecycle.activation_frames import ActivationFrames
    from rasa.mantle.orchestration.lifecycle.frame_ops import FrameOps
    from rasa.mantle.orchestration.lifecycle.step_lookup import StepLookup
    from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


class Activation:
    """Activate skills and manage engine-owned lifecycle defaults on the stack.

    Sits above :class:`StepLookup`, :class:`ActivationFrames`, and
    :class:`FrameOps`. Handles regular/interrupt/inline frame pushes,
    memory resets for new runs, stacked same-skill reactivation, and
    engine-managed skills (internal error, button skipped, wrap-up).
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        preconditions: Mapping[str, PreconditionBinding],
        verbatim_trigger_evaluator: VerbatimTriggerEvaluator,
        step_lookup: StepLookup,
        activation_frames: ActivationFrames,
        frame_ops: FrameOps,
    ) -> None:
        self._step_lookup = step_lookup
        self._activation_frames = activation_frames
        self._frame_ops = frame_ops
        self._skill_catalog = skill_catalog
        self._preconditions = preconditions
        self._verbatim_trigger_evaluator = verbatim_trigger_evaluator

    def activate(
        self,
        target_id: str,
        session: TrackerHandle,
        *,
        skill_id: Optional[str] = None,
        block_id: Optional[str] = None,
    ) -> bool:
        """Activate *target_id* on the stack as a regular frame.

        Public entry point used by callers outside the turn loop (e.g. the
        Mantle processor's session initialisation) to push the skill or
        ordered-block frame and emit its lifecycle events via the tracker
        handle. *target_id* is a skill id or a compiled block id. Returns
        ``True`` when the frame was pushed, ``False`` when *target_id* is
        unknown.

        When *block_id* is omitted, the authored ordered-block id is resolved
        from the catalog for compiled addresses. Callers that already know the
        block may pass it explicitly. ``_activate`` still emits
        ``OrderedBlockEntered`` only when a *block_id* is provided.
        """
        resolved_block_id = (
            block_id
            if block_id is not None
            else self._skill_catalog.ordered_block_id_for_target(target_id)
        )
        return self.activate_frame(
            target_id,
            session,
            skill_id=skill_id,
            block_id=resolved_block_id,
        )

    def discard_internal_error_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Drop the internal error skill and resume the skill it parked.

        Finishing the skill hands the task back through
        ``_return_to_interrupted_frame``. A skill cut short by a failure, a
        cancel, or the advance limit must end the same way, or the user's task
        stays parked behind a frame that no longer exists.

        Returns:
            ``True`` when the error skill was active and is now gone.
        """
        return self._discard_engine_skill_and_resume(
            tracker_handle, BUILTIN_INTERNAL_ERROR
        )

    def discard_button_skipped_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Drop the skipped-button skill and resume the skill it parked.

        Used when the skill is cut short by a cancel, an override that never
        ends, or a failure, so the user's task is not left parked behind it.

        Returns:
            ``True`` when the skill was active and is now gone.
        """
        return self._discard_engine_skill_and_resume(
            tracker_handle, BUILTIN_BUTTON_SKIPPED
        )

    def abandon_all_tasks(self, tracker_handle: TrackerHandle) -> None:
        """Cancel every skill and block frame on the stack, top to bottom.

        Used when the state of the whole conversation cannot be trusted. Unlike a
        user cancel, it skips the post-cancel routing, so the user is not offered
        a resume or a wrap-up on top of the error reply, and parked tasks are
        not resumed. Frames that are not skill or block frames stay.
        """
        frames = tracker_handle.stack.frames
        cancelled = [
            frame
            for frame in reversed(frames)
            if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
        ]
        if not cancelled:
            return
        new_stack = tracker_handle.stack.copy()
        new_stack.frames = [
            frame
            for frame in frames
            if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
        ]
        events = self._frame_ops.cancel_frames(tracker_handle, cancelled)
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)

    def is_internal_error_skill_active(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether the internal error skill is the active frame."""
        return self._is_engine_skill_active(tracker_handle, BUILTIN_INTERNAL_ERROR)

    def is_button_skipped_skill_active(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether the skipped-button skill is the active frame."""
        return self._is_engine_skill_active(tracker_handle, BUILTIN_BUTTON_SKIPPED)

    def activate_internal_error_skill(
        self,
        tracker_handle: TrackerHandle,
        *,
        reason: str,
    ) -> bool:
        """Start the internal error skill for an engine-handled error.

        Records *reason* as ``system.error_reason`` so the skill's gate step
        picks the matching reply, then activates it like a digression: any
        active skill is parked and resumes when the error skill completes, so the
        user keeps their task. The reason is engine-owned system memory, so an
        override of the skill cannot drop it. The skill reads the
        consecutive-error count as ``system.error_count``.

        Args:
            tracker_handle: Live tracker the skill runs on.
            reason: Why the engine is answering, one of ``InternalErrorReason``.

        Returns:
            ``True`` when the skill is now active. ``False`` when it is not
            loaded or is already running, so the caller must not start it again.
        """
        if self.is_internal_error_skill_active(tracker_handle):
            return False
        entry_id = entry_id_for_skill_id(self._skill_catalog, BUILTIN_INTERNAL_ERROR)
        if entry_id is None:
            return False

        tracker_handle.memory.set_system(ERROR_REASON_ENTRY, reason)

        return self._activate_engine_skill(
            entry_id,
            tracker_handle,
            skill_id=BUILTIN_INTERNAL_ERROR,
            reset_memory=False,
        )

    def activate_button_skipped_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Start the skipped-button skill for a tap that cannot be applied.

        Activates like a digression: any active skill is parked and resumes when
        the skill completes, so the user keeps their task. No digression is
        recorded, because the engine answers the tap and the task carries on.

        Returns:
            ``True`` when the skill is now active. ``False`` when it is not
            loaded or is already running, so the caller must not start it again.
        """
        if self.is_button_skipped_skill_active(tracker_handle):
            return False
        entry_id = entry_id_for_skill_id(self._skill_catalog, BUILTIN_BUTTON_SKIPPED)
        if entry_id is None:
            return False
        return self._activate_engine_skill(
            entry_id,
            tracker_handle,
            skill_id=BUILTIN_BUTTON_SKIPPED,
            reset_memory=True,
        )

    def activate_builtin_completed_after_knowledge(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Start ``builtin_completed`` after a knowledge answer on an empty stack.

        The caller has already spoken the answer. Returns ``False`` when a
        frame is still on the stack or the wrap-up skill is not loaded.
        """
        if not tracker_handle.stack.is_empty():
            return False
        completed_entry_id = entry_id_for_skill_id(
            self._skill_catalog, BUILTIN_COMPLETED
        )
        if completed_entry_id is None:
            return False
        self.activate_frame(
            completed_entry_id,
            tracker_handle,
            block_id=self._skill_catalog.ordered_block_id_for_target(
                completed_entry_id
            ),
        )
        return True

    def activation_target_id(self, target_id: str) -> str:
        """Map a skill id to the entry target id the stack actually pushes.

        A compiled block id is left unchanged. A skill id becomes that skill's
        entry: the skill id for prose, or the entry block's compiled id for a
        blocks-only skill.
        """
        skill = self._skill_catalog.skill_by_id(target_id)
        if skill is None:
            return target_id
        return entry_target_id_for_skill(skill) or target_id

    def discard_active_lifecycle_default(self, tracker_handle: TrackerHandle) -> bool:
        """Cancel the active lifecycle prompt without post-cancel routing."""
        new_stack = tracker_handle.stack.copy()
        popped = new_stack.pop()
        if not isinstance(popped, (SkillStackFrame, OrderedBlockStackFrame)):
            return False

        removed: list[SkillStackFrame | OrderedBlockStackFrame] = [popped]
        discarded_skill_id = lifecycle_skill_id_for_frame(self._skill_catalog, popped)
        if discarded_skill_id is None:
            return False
        while not new_stack.is_empty():
            family_frame = new_stack.top()
            if (
                not isinstance(
                    family_frame,
                    (SkillStackFrame, OrderedBlockStackFrame),
                )
                or owning_skill_id_for_frame(self._skill_catalog, family_frame)
                != discarded_skill_id
            ):
                break
            removed.append(new_stack.pop())

        tracker_handle.apply_events(
            [
                *self._frame_ops.cancel_frames(tracker_handle, removed),
                *tracker_handle.create_stack_update_events(new_stack),
            ]
        )
        return True

    def skill_is_on_user_stack(
        self,
        tracker_handle: TrackerHandle,
        skill_id: str,
    ) -> bool:
        """Return whether *skill_id* already owns a user frame on the stack."""
        return any(
            frame.skill_id == skill_id
            for frame in tracker_handle.skill_and_block_frames()
        )

    def reset_skill_memory_for_new_run(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        *,
        skill_id: Optional[str] = None,
    ) -> None:
        """Reset a skill's declared memory when this activation is a new run.

        Skip when the skill already has a frame on the stack (same run:
        in-flight ``call:``, duplicate activate). Callers that seeded
        memory or continue a same-skill ``link:`` pass
        ``reset_memory=False`` and never reach this helper.

        Fields that must be re-collected on every new run should leave
        ``initial_value`` unset; a non-``None`` schema default becomes the
        post-reset slot value.
        """
        skill = (
            self._skill_catalog.skill_by_id(skill_id)
            if skill_id is not None
            else self._skill_catalog.owning_skill_for_target_id(target_id)
        )
        if skill is None:
            return
        if self.skill_is_on_user_stack(tracker_handle, skill.id):
            return
        tracker_handle.memory.reset_entries_to_initial(
            skill.id,
            skill.memory.definition.all_fields(),
        )

    def precondition_binding_for_skill(
        self, skill: Skill
    ) -> PreconditionBinding | None:
        """Return the configured precondition binding for *skill*, if any."""
        if not skill.precondition:
            return None
        return self._preconditions.get(skill.precondition)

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
        """Push a new stack frame and emit the appropriate lifecycle events.

        The *frame_type* argument controls **how the existing top frame is
        treated**:

        * ``INTERRUPT`` → mark the current top frame as interrupted
          (digression path) before pushing; emits ``SkillInterrupted`` (and
          ``OrderedBlockInterrupted`` for block frames).
        * ``INLINE_REFERENCE`` → silently park the current top frame for a
          same-skill parent / inline-sub-block switch (no digression resume
          prompt).
        * ``REGULAR`` (default) → push directly without touching existing
          frames.

        Note: ``LINK`` is accepted as *frame_type* but behaves identically
        to ``REGULAR`` — no existing frame is modified. A link to another
        skill completes the source via :meth:`_complete_skill` before this
        method runs. A same-skill link to another ordered block pops only
        that block (``steps/link_and_call.py``) and leaves the skill
        frame in place.

        The *new_frame_type* argument controls the type of the **pushed**
        frame.  Defaults to ``REGULAR``; pass ``CALL`` when the new frame is a
        deterministic sub-block invoked by a ``call:`` step, so cancellation can
        treat it as part of the calling task (see :meth:`_cancel_skill`).

        Args:
            target_id: Skill id or compiled block id to activate.
            tracker_handle: Live tracker wrapper for this turn.
            frame_type: Determines interruption behaviour for the existing
                top frame.  Use ``INTERRUPT`` for digressions and
                ``INLINE_REFERENCE`` when pushing a new inline sub-block.
            new_frame_type: Frame type stored on the newly pushed frame.
                Use ``CALL`` for ``call:`` sub-blocks.
            skill_id: The owning skill ID, if known.  Stored on the stack
                frame for observability; does not affect routing.
            block_id: The bare ordered-block ID when entering a block.
            reset_memory: When ``True`` (default), reset declared
                skill memory before pushing the frame if this is a new run
                (skill not already on the stack). Pass ``False`` when the
                caller must keep memory it has just written, or for same-skill
                ``call:`` / ``link:`` so in-flight memory is preserved.
            defer_activation_side_effects: When ``True``, push stack frames
                only (no ``SkillActivated`` / ``OrderedBlockEntered``, memory
                reset, or activate utter triggers). Used for precondition ``pending``
                consumers.
            mantle_push_frame_type: When set, stored on pushed Mantle frames
                instead of deriving from *new_frame_type* (e.g. ``PENDING``).

        Returns:
            ``True`` if the frame was pushed; ``False`` when *target_id* is
            not found in the catalog, or when no skill/ordered-block frame
            applies (stack left unchanged).
        """
        # Only a blocks-only skill id changes, into its entry block.
        target_id = self.activation_target_id(target_id)
        if block_id is None:
            block_id = self._skill_catalog.ordered_block_id_for_target(target_id)
        target = self._step_lookup.resolve_activation_target(target_id)
        if target is None:
            structlogger.warning(
                "mantle.skill_executor.activate.unknown",
                target_id=target_id,
            )
            return False

        parent_skill_id, _ = tracker_handle.memory_scope()
        activated_skill_id, block_id, first_step = (
            self._activation_frames.resolve_activation_ids(
                target_id=target_id,
                target=target,
                skill_id=skill_id,
                block_id=block_id,
            )
        )

        if reset_memory and not defer_activation_side_effects:
            self.reset_skill_memory_for_new_run(
                target_id,
                tracker_handle,
                skill_id=skill_id,
            )

        events: List[Event] = []
        new_stack = tracker_handle.stack.copy()

        if frame_type in (
            FlowStackFrameType.INTERRUPT,
            FlowStackFrameType.INLINE_REFERENCE,
        ):
            new_stack, events = self._frame_ops.park_top_before_push(
                new_stack,
                events,
                park_type=frame_type,
                activated_target_id=target_id,
                first_step=first_step,
                skill_id=skill_id,
            )

        if not self._activation_frames.push_mantle_activation_frames(
            new_stack=new_stack,
            target_id=target_id,
            activated_skill_id=activated_skill_id,
            block_id=block_id,
            first_step=first_step,
            frame_type=frame_type,
            new_frame_type=new_frame_type,
            mantle_skill_frame_type=mantle_push_frame_type,
        ):
            return False

        if defer_activation_side_effects:
            events.extend(tracker_handle.create_stack_update_events(new_stack))
            tracker_handle.apply_events(events)
            return True

        skill_to_activate: Optional[str] = None
        if (
            activated_skill_id is not None
            and self._activation_frames.is_new_skill_entry(
                frame_type=frame_type,
                activated_skill_id=activated_skill_id,
                parent_skill_id=parent_skill_id,
            )
        ):
            skill_to_activate = activated_skill_id
            events.append(
                SkillActivated(
                    skill_id=skill_to_activate,
                    metadata=self._activation_frames.skill_activation_metadata(
                        tracker_handle
                    ),
                )
            )
        if activated_skill_id is not None and block_id is not None:
            events.append(
                OrderedBlockEntered(
                    skill_id=activated_skill_id,
                    block_id=block_id,
                )
            )
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)
        if skill_to_activate is not None:
            self._verbatim_trigger_evaluator.queue_activate_triggers(
                skill_to_activate, tracker_handle
            )
        return True

    def reactivate_stacked_same_skill_block(
        self,
        inline_target_id: str,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Move an existing same-skill path frame to the top.

        Targets ``SkillStackFrame`` (prose) or ``OrderedBlockStackFrame``.
        Marks every other same-skill family
        member ``INLINE_REFERENCE``, then appends the target as active again
        (restored prior type, or ``CALL`` / ``REGULAR``), preserving block
        ``step_id``. Stack update only — no digression interrupt/resume events.

        Hybrid stacks keep a prose ``SkillStackFrame`` under an active block.
        ``activate(skill_id)`` must promote that skill frame so parent-skill
        tools become available again (otherwise the LLM stays trapped in the
        block with ``Paused parent skill``).

        Returns:
            ``True`` when the target was found and reactivated; ``False`` otherwise.
        """
        # Work on a copy so we only commit via stack-update events.
        new_stack = tracker_handle.stack.copy()
        frames = list(new_stack.frames)

        # Locate the existing skill / block frame (must already
        # be on stack below the top — activate no-ops when it is already top).
        target_index: Optional[int] = None
        target_frame: Optional[OrderedBlockStackFrame | SkillStackFrame] = None
        for index, frame in enumerate(frames):
            if (
                isinstance(
                    frame,
                    (OrderedBlockStackFrame, SkillStackFrame),
                )
                and target_id_for_frame(frame) == inline_target_id
            ):
                target_index = index
                target_frame = frame
                break
        if target_index is None or target_frame is None:
            return False

        # Pull the target out; remaining frames keep relative order.
        frames.pop(target_index)

        # Mark every other same-skill family member INLINE_REFERENCE
        # (CALL → INLINE_REFERENCE with previous=CALL). Skill frames unchanged
        # when the target is a block; when the target is the skill, sibling
        # blocks park as INLINE_REFERENCE.
        updated_frames: List[Any] = [
            self._frame_ops.mark_same_skill_family_inline(frame, inline_target_id)
            for frame in frames
        ]

        # Reactivate target (must already be below the top — activate
        # no-ops when the target is already active on top):
        # * Active CALL below top (defensive) — keep CALL.
        #   previous is cleared while active, so ``previous or REGULAR`` would
        #   wrongly demote it. Before: [caller | main CALL | sub]
        #   → activate(main). After: [caller | sub INLINE | main CALL].
        # * Previously rewritten target — restore previous, else REGULAR.
        #   Before: [caller | main INLINE(prev=CALL) | sub]
        #   → activate(main). After: [caller | sub INLINE | main CALL].
        # * Hybrid prose under a block — promote SkillStackFrame to top.
        #   Before: [Skill REGULAR | Block REGULAR]
        #   → activate(skill_id). After: [Block INLINE | Skill REGULAR].
        if isinstance(target_frame, SkillStackFrame):
            if target_frame.frame_type == MantleStackFrameType.CALL:
                skill_reactivate_type = MantleStackFrameType.CALL
            else:
                skill_reactivate_type = (
                    target_frame.previous_frame_type or MantleStackFrameType.REGULAR
                )
            reactivated_frame: OrderedBlockStackFrame | SkillStackFrame = (
                SkillStackFrame(
                    frame_id=target_frame.frame_id,
                    skill_id=target_frame.skill_id,
                    frame_type=skill_reactivate_type,
                    previous_frame_type=None,
                )
            )
        else:
            mantle_reactivate_type = (
                target_frame.previous_frame_type or MantleStackFrameType.REGULAR
            )
            reactivated_frame = OrderedBlockStackFrame(
                frame_id=target_frame.frame_id,
                skill_id=target_frame.skill_id,
                block_id=target_frame.block_id,
                step_id=target_frame.step_id,
                frame_type=mantle_reactivate_type,
                previous_frame_type=None,
            )
        updated_frames.append(reactivated_frame)
        new_stack.frames = updated_frames
        structlogger.debug(
            "mantle.skill_executor.reactivate_stacked_same_skill_block",
            inline_target_id=inline_target_id,
            step_id=catalog_step_id(target_frame),
        )
        tracker_handle.apply_events(
            tracker_handle.create_stack_update_events(new_stack)
        )
        return True

    def activate_builtin_completed_for(
        self,
        popped: Optional[OrderedBlockStackFrame | SkillStackFrame],
        tracker_handle: TrackerHandle,
    ) -> None:
        """Activate ``builtin_completed`` for a wrapped-up non-default user skill.

        When the stack is empty after a user (non-default) skill ends, start
        the polite "anything else?" wrap-up. No-op for default skills or when
        the wrap-up skill is not loaded.
        """
        completed_entry_id = entry_id_for_skill_id(
            self._skill_catalog, BUILTIN_COMPLETED
        )
        if popped is None or completed_entry_id is None:
            return
        if lifecycle_skill_id_for_frame(self._skill_catalog, popped) is None:
            self.activate_frame(
                completed_entry_id,
                tracker_handle,
                block_id=self._skill_catalog.ordered_block_id_for_target(
                    completed_entry_id
                ),
            )

    def _discard_engine_skill_and_resume(
        self, tracker_handle: TrackerHandle, skill_id: str
    ) -> bool:
        """Discard *skill_id* if active and resume any parked interrupted frame."""
        if not self._is_engine_skill_active(tracker_handle, skill_id):
            return False
        if not self.discard_active_lifecycle_default(tracker_handle):
            return False
        parked = tracker_handle.active_frame
        if (
            isinstance(parked, (SkillStackFrame, OrderedBlockStackFrame))
            and parked.frame_type == MantleStackFrameType.INTERRUPT
        ):
            self._frame_ops.return_to_interrupted_frame(parked, tracker_handle)
        return True

    def _is_engine_skill_active(
        self, tracker_handle: TrackerHandle, skill_id: str
    ) -> bool:
        """Return whether the engine-managed skill *skill_id* is currently active."""
        return (
            lifecycle_skill_id_for_frame(
                self._skill_catalog, tracker_handle.active_frame
            )
            == skill_id
        )

    def _activate_engine_skill(
        self,
        entry_id: str,
        tracker_handle: TrackerHandle,
        *,
        skill_id: str,
        reset_memory: bool,
    ) -> bool:
        """Activate an engine-managed skill, interrupting any live task."""
        frame_type = (
            FlowStackFrameType.INTERRUPT
            if tracker_handle.active_target_id is not None
            else FlowStackFrameType.REGULAR
        )
        return self.activate_frame(
            entry_id,
            tracker_handle,
            frame_type=frame_type,
            skill_id=skill_id,
            block_id=self._skill_catalog.ordered_block_id_for_target(entry_id),
            reset_memory=reset_memory,
        )
