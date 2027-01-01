"""Completes skill frames and routes the stack once a skill finishes."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    List,
)

import structlog

from rasa.dialogue_understanding.stack.dialogue_stack import DialogueStack
from rasa.dialogue_understanding.stack.frames import DialogueStackFrame
from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.skills.catalog import (
    skill_has_prose,
)
from rasa.mantle.skills.skill_utils import (
    owning_skill_id_for_frame,
)
from rasa.mantle.skills.stack_frame_helpers import (
    catalog_step_id,
    target_id_for_frame,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    Event,
    OrderedBlockCompleted,
    SkillCompleted,
)

if TYPE_CHECKING:
    from rasa.mantle.orchestration.lifecycle.activation import Activation
    from rasa.mantle.orchestration.lifecycle.activation_frames import ActivationFrames
    from rasa.mantle.orchestration.lifecycle.collect_decisions import CollectDecisions
    from rasa.mantle.orchestration.lifecycle.frame_ops import FrameOps
    from rasa.mantle.orchestration.lifecycle.pending_precondition import (
        PendingPrecondition,
    )
    from rasa.mantle.orchestration.lifecycle.resume import Resume
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


class Complete:
    """Complete finished skill frames and route the remaining dialogue stack.

    Top-level transition collaborator sitting above :class:`Activation`,
    :class:`FrameOps`, :class:`Resume`, and :class:`PendingPrecondition`.
    Emits completion events, restores inline references, settles pending
    preconditions, and activates wrap-up when the stack empties.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        activation_frames: ActivationFrames,
        activation: Activation,
        frame_ops: FrameOps,
        collect_decisions: CollectDecisions,
        resume: Resume,
        pending_precondition: PendingPrecondition,
    ) -> None:
        self._activation_frames = activation_frames
        self._activation = activation
        self._frame_ops = frame_ops
        self._collect_decisions = collect_decisions
        self._resume = resume
        self._pending_precondition = pending_precondition
        self._skill_catalog = skill_catalog

    def complete_skill(
        self,
        tracker_handle: TrackerHandle,
        *,
        route_after: bool = True,
    ) -> None:
        """Pop the active frame and emit its completion events.

        Skill-level completions also append ``SkillCompleted`` (not ordered
        blocks / other internal frames). A blocks-only skill also ends when
        the popped block was its last ordered-block frame, so a block
        reached by same-skill ``link:`` finishes the skill.

        Post-completion routing (defaults first — project targets override on
        duplicate IDs), when *route_after* is true:

        * **Empty stack + non-default target** → activate ``builtin_completed``
          to ask if the user needs further help.
        * **INLINE_REFERENCE frame on top after completing a sub-block** →
          restore that parked same-skill block/main to ``REGULAR`` (LIFO;
          silent same-skill block park ends — no digression resume prompt).
        * **INLINE_REFERENCE internal sub-block(s) left after completing
          main** → cancel **every** unfinished parked same-skill sub-block
          (do not revive any of them).
        * **INTERRUPT frame on top + ``builtin_continue_interrupted``
          just completed** → check ``wants_to_resume`` memory entry:
            - Truthy → transition interrupted frame back to ``REGULAR``
              (resume), emit ``SkillResumed``.
            - Falsy → dismiss all interrupted frames.
        * **INTERRUPT frame on top + ``builtin_unsupported_request_handler``
          just completed**
          → resume the interrupted parent directly (scope digressions should
          return to the paused task without a separate resume prompt).
        * **INTERRUPT frame on top + other target just completed** → activate
          ``builtin_continue_interrupted`` to offer the resume choice.
        * **No INTERRUPT frame** → nothing; stack stands as-is.

        Pass ``route_after=False`` when another skill is about to start
        immediately after this completion, so wrap-up is not inserted in between.
        """
        new_stack = tracker_handle.stack.copy()
        if new_stack.is_empty():
            structlogger.warning("mantle.skill_executor.complete_skill.no_active_frame")
            return

        popped = new_stack.pop()
        if not isinstance(popped, (OrderedBlockStackFrame, SkillStackFrame)):
            structlogger.warning("mantle.skill_executor.complete_skill.non_user_frame")
            return

        compiled_target_id = target_id_for_frame(popped)
        last_block = self._completing_last_blocks_only_block(new_stack, popped)
        self._remove_block_only_skill_wrapper(new_stack, popped, last_block=last_block)

        tracker_handle.clear_pending_tool_confirmation_if_owned_by(
            frame_id=popped.frame_id,
            skill_id=popped.skill_id,
        )

        events: List[Event] = []
        completed_skill_id = owning_skill_id_for_frame(self._skill_catalog, popped)
        completed_block_id = self._activation_frames.authored_block_id(popped)
        # Block ends before the skill wrapper: OrderedBlockCompleted first,
        # then SkillCompleted.
        if completed_skill_id is not None and completed_block_id is not None:
            events.append(
                OrderedBlockCompleted(
                    skill_id=completed_skill_id,
                    block_id=completed_block_id,
                    step_id=catalog_step_id(popped),
                )
            )
        if completed_skill_id is not None and (
            last_block
            or self._activation_frames.should_emit_skill_completed(
                compiled_target_id, completed_skill_id
            )
        ):
            events.append(SkillCompleted(skill_id=completed_skill_id))
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)
        if route_after:
            self.route_after_skill_finished(
                popped, tracker_handle, restore_parked_sibling=True
            )

    def complete_active_skill_for_activate_leave(
        self,
        tracker_handle: TrackerHandle,
        skill_id: str,
    ) -> None:
        """Complete *skill_id* without wrap-up or resume routing.

        Used when activating another skill completes an active skill without
        ``complete_when`` and without progress (ordered-block frames always
        interrupt, so only the top skill frame is completed here).
        """
        if (
            not tracker_handle.stack.is_empty()
            and tracker_handle.active_skill_id == skill_id
        ):
            self.complete_skill(tracker_handle, route_after=False)

    def route_after_skill_finished(
        self,
        anchor: SkillStackFrame | OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
        *,
        restore_parked_sibling: bool,
    ) -> None:
        """Route after a skill's frames are already off the stack.

        A pending consumer whose resolver just finished is promoted or
        abandoned. An empty stack starts ``builtin_completed``. When
        *restore_parked_sibling* is set, a parked block of the finished skill
        is put back in charge. An interrupted frame underneath is offered the
        resume choice.

        Hybrid cross-skill links pass ``restore_parked_sibling=False``. Their
        open blocks are already cancelled, and restoring one would leave the
        skill half-open under the link target.

        Args:
            anchor: Frame that just finished. Precondition matching and
                interrupt routing use it.
            tracker_handle: Live tracker wrapper for this turn.
            restore_parked_sibling: Whether a parked same-skill block on top
                should resume.
        """
        if self._pending_precondition.try_finish_precondition_resolution(
            anchor, tracker_handle
        ):
            return
        if tracker_handle.stack.is_empty():
            self._activation.activate_builtin_completed_for(anchor, tracker_handle)
            return
        if restore_parked_sibling and self._handle_complete_inline_family(
            anchor, tracker_handle.stack.top(), tracker_handle
        ):
            return
        new_top = tracker_handle.stack.top()
        if isinstance(
            new_top, (SkillStackFrame, OrderedBlockStackFrame)
        ) and new_top.frame_type in (
            FlowStackFrameType.INTERRUPT,
            MantleStackFrameType.INTERRUPT,
        ):
            self._resume.route_complete_interrupt(anchor, new_top, tracker_handle)

    def _completing_last_blocks_only_block(
        self,
        new_stack: DialogueStack,
        popped: OrderedBlockStackFrame | SkillStackFrame,
    ) -> bool:
        """Return whether *popped* was the last block of a blocks-only skill.

        A ``link:`` to another block of the same skill leaves that block as
        the one still running. Finishing it ends the skill, because no entry
        frame remains underneath to resume.
        """
        if not isinstance(popped, OrderedBlockStackFrame):
            return False
        skill = self._skill_catalog.skill_by_id(popped.skill_id)
        if skill is None or skill_has_prose(skill):
            return False
        return not any(
            isinstance(frame, OrderedBlockStackFrame)
            and frame.skill_id == popped.skill_id
            for frame in new_stack.frames
        )

    def _remove_block_only_skill_wrapper(
        self,
        new_stack: DialogueStack,
        popped: OrderedBlockStackFrame | SkillStackFrame,
        *,
        last_block: bool = False,
    ) -> List[SkillStackFrame]:
        """Drop the skill frames under *popped* when the skill has nothing left.

        A block-only skill runs entirely inside its ordered blocks; the
        ``SkillStackFrame`` beneath has no prose step to fall back to, so
        leaving it would park the stack on a frame no catalog entry resolves.
        Hybrid skills keep their prose frame. *last_block* covers a block
        reached by same-skill ``link:``, which is not the entry.

        Returns:
            The removed skill frames, top-most first, so callers can emit
            lifecycle events for them.
        """
        if not isinstance(popped, OrderedBlockStackFrame):
            return []
        if not last_block and not self._activation_frames.is_skill_level_target(
            target_id_for_frame(popped), popped.skill_id
        ):
            return []

        def _is_wrapper(frame: DialogueStackFrame) -> bool:
            return (
                isinstance(frame, SkillStackFrame) and frame.skill_id == popped.skill_id
            )

        wrappers = [frame for frame in new_stack.frames if _is_wrapper(frame)]
        new_stack.frames = [
            frame for frame in new_stack.frames if not _is_wrapper(frame)
        ]
        return list(reversed(wrappers))

    def _handle_complete_inline_family(
        self,
        completed_frame: OrderedBlockStackFrame | SkillStackFrame,
        new_top: Any,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Handle same-family ``INLINE_REFERENCE`` left after a completion pop.

        Returns:
            ``True`` when inline handling finished the turn (caller should
            stop). ``False`` when this was not an inline-family top, or when
            parked subs were cancelled but a digression ``INTERRUPT`` may
            still remain — caller should continue digression routing.
        """
        # Same-family INLINE_REFERENCE left on top after the pop — two cases:
        #
        # 1) Completed a sub-block → restore what's under it (main or
        #    another same-skill block).
        #    e.g. [B INLINE_REFERENCE | B1 REGULAR] —complete B1→ [B REGULAR]
        #    Then return; the cancel branch below is not reached.
        #
        # 2) Completed the main → cancel parked unfinished subs (do not restore).
        #    e.g. [B1 INLINE | B2 INLINE | B] —complete B→ cancel B1/B2
        completed_target_id = target_id_for_frame(completed_frame)
        completed_skill_id = owning_skill_id_for_frame(
            self._skill_catalog, completed_frame
        )
        same_inline_family = (
            isinstance(new_top, (OrderedBlockStackFrame, SkillStackFrame))
            and new_top.frame_type == MantleStackFrameType.INLINE_REFERENCE
            and new_top.skill_id == completed_skill_id
        )
        if not same_inline_family:
            return False

        # Case 1: just completed an internal sub-block.
        if not self._activation_frames.is_skill_level_target(
            completed_target_id, completed_skill_id
        ):
            self._resume.restore_inline_reference_frame(new_top, tracker_handle)
            # Not gated on the turn's input: the model must not pick the next step
            # after a nested block, so the paused question is repeated as written.
            self._collect_decisions.request_collect_reask(tracker_handle)
            return True

        # Case 2: just completed the main; new_top is a parked sub-block.
        new_top_target_id = target_id_for_frame(new_top)
        if not self._skill_catalog.is_internal_target(new_top_target_id):
            return True

        self._frame_ops.cancel_parked_inline_sub_blocks(completed_frame, tracker_handle)
        if tracker_handle.stack.is_empty():
            self._activation.activate_builtin_completed_for(
                completed_frame, tracker_handle
            )
            return True
        # Older digression parent may remain under the wiped family.
        return False
