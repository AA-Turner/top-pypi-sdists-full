"""Low-level stack frame cancellation, parking, and raw resume operations."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Dict,
    List,
    Optional,
    Sequence,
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
from rasa.mantle.orchestration.lifecycle.skill_digression import (
    interrupted_skill_wrapper_below_block,
    is_parked_frame,
    park_frame,
    park_hybrid_skill_wrapper,
)
from rasa.mantle.skills.cancel_events import (
    cancelled_events_for_frames,
)
from rasa.mantle.skills.skill_utils import (
    owning_skill_id_for_frame,
    should_record_digression,
)
from rasa.mantle.skills.stack_frame_helpers import (
    catalog_step_id,
    target_id_for_frame,
)
from rasa.mantle.state.repair_metadata import DigressionMetadata
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    Event,
    OrderedBlockInterrupted,
    OrderedBlockResumed,
    SkillInterrupted,
    SkillResumed,
)

if TYPE_CHECKING:
    from rasa.mantle.orchestration.executor_state import ExecutorTurnState
    from rasa.mantle.orchestration.lifecycle.activation_frames import ActivationFrames
    from rasa.mantle.orchestration.lifecycle.collect_decisions import CollectDecisions
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


class FrameOps:
    """Low-level stack frame cancellation, parking, and raw resume primitives.

    Shared stack-mutation layer sitting above :class:`ActivationFrames` and
    :class:`CollectDecisions`, and below :class:`Activation`,
    :class:`Resume`, and :class:`Cancel`. Emits cancellation/interrupt/
    resume events without performing high-level activation or routing.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        turn_state: ExecutorTurnState,
        activation_frames: ActivationFrames,
        collect_decisions: CollectDecisions,
    ) -> None:
        self._activation_frames = activation_frames
        self._collect_decisions = collect_decisions
        self._skill_catalog = skill_catalog
        self._turn_state = turn_state

    def clear_pending_confirmation_for_removed_frames(
        self,
        tracker_handle: TrackerHandle,
        frames: Sequence[SkillStackFrame | OrderedBlockStackFrame],
    ) -> None:
        """Clear a pending confirmation when a bulk stack edit removes its owner."""
        for frame in frames:
            tracker_handle.clear_pending_tool_confirmation_if_owned_by(
                frame_id=frame.frame_id,
                skill_id=owning_skill_id_for_frame(self._skill_catalog, frame),
            )

    def cancel_frames(
        self,
        tracker_handle: TrackerHandle,
        frames: Sequence[SkillStackFrame | OrderedBlockStackFrame],
    ) -> List[Event]:
        """Cancel *frames* and drop any pending confirmation they own.

        Returns ``OrderedBlockCancelled`` / ``SkillCancelled`` events; callers
        persist the stack update themselves.
        """
        self.clear_pending_confirmation_for_removed_frames(tracker_handle, frames)
        return self._cancelled_events_for_frames(frames)

    def frame_was_call(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
    ) -> bool:
        """True if *frame* is ``CALL``, or parked with ``previous=CALL``."""
        return (
            frame.frame_type == MantleStackFrameType.CALL
            or frame.previous_frame_type == MantleStackFrameType.CALL
        )

    def cancel_owning_parent_after_call_family_wipe(
        self, tracker_handle: TrackerHandle
    ) -> Optional[SkillStackFrame | OrderedBlockStackFrame]:
        """Cancel outer callers left after a wiped ``CALL`` hybrid family.

        Cancelling a ``CALL`` callee also abandons its caller chain. Walks from
        the stack top, cancelling through ``CALL`` frames, and stops at the
        first non-``CALL`` owning frame (returned). Leaves ``INTERRUPT``
        digression parents for a resume offer.
        """
        new_stack = tracker_handle.stack.copy()
        cancelled_frames: List[SkillStackFrame | OrderedBlockStackFrame] = []
        owning_frame: Optional[SkillStackFrame | OrderedBlockStackFrame] = None

        while not new_stack.is_empty():
            keep_walking, owning_frame = self._pop_next_caller_to_cancel(
                new_stack, cancelled_frames
            )
            if not keep_walking:
                break

        if not cancelled_frames:
            return None

        events: List[Any] = self.cancel_frames(tracker_handle, cancelled_frames)

        if owning_frame is None:
            structlogger.warning(
                "mantle.skill_executor.cancel_owning_parent.no_owning_user_frame",
                cancelled=len(cancelled_frames),
            )

        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)
        return owning_frame

    def cancel_parked_inline_sub_blocks(
        self,
        completed_main: OrderedBlockStackFrame | SkillStackFrame,
        session: TrackerHandle,
    ) -> None:
        """Cancel every parked same-skill inline sub-block after main completes.

        Completing the main while unfinished sub-blocks remain as
        ``INLINE_REFERENCE`` must not restore them; cancel all matching
        internals so the skill does not leave orphaned sub-blocks. Example::

            [sub_a INLINE | sub_b INLINE | main REGULAR]  —complete main→
            []  (both sub-blocks cancelled)
        """
        new_stack = session.stack.copy()
        cancelled: List[OrderedBlockStackFrame] = []
        remaining: List[Any] = []
        completed_skill_id = owning_skill_id_for_frame(
            self._skill_catalog, completed_main
        )
        completed_target_id = target_id_for_frame(completed_main)
        for frame in new_stack.frames:
            if (
                isinstance(frame, OrderedBlockStackFrame)
                and frame.frame_type == MantleStackFrameType.INLINE_REFERENCE
                and frame.skill_id == completed_skill_id
            ):
                cancelled.append(frame)
            else:
                remaining.append(frame)
        if not cancelled:
            return
        new_stack.frames = remaining
        structlogger.debug(
            "mantle.skill_executor.cancel_parked_inline_sub_blocks",
            main_target_id=completed_target_id,
            cancelled_target_ids=[target_id_for_frame(frame) for frame in cancelled],
        )
        session.apply_events(
            [
                *self.cancel_frames(session, cancelled),
                *session.create_stack_update_events(new_stack),
            ]
        )

    def cancel_from_top_through_calls(
        self, tracker_handle: TrackerHandle
    ) -> tuple[
        Optional[SkillStackFrame | OrderedBlockStackFrame],
        bool,
    ]:
        """Cancel the active frame and any ``call:`` chain it belongs to.

        Walks from the top down, emitting cancel events for each frame,
        until (and including) the first non-``CALL`` skill or block frame. ``CALL``
        frames are callees of the frame below them, so cancelling a callee also
        abandons the caller that was waiting on it. A digression on top as
        ``REGULAR`` stops the walk after that frame and leaves a suspended
        ``INTERRUPT`` parent in place.

        Examples below are **this walk only** (not full ``_cancel_skill``).
        Return value is the first non-``CALL`` cancelled. Same-family hybrid
        cleanup (cancel B when b1 was cancelled, then outer caller) happens
        afterwards in :meth:`_route_after_cancel`::

            [A REGULAR | B CALL | b1 REGULAR]  # b1 = inline sub-block of B
                —walk→ cancels b1; returns b1; left [A | B CALL]
                —route→ wipe B, then A → []

            [A REGULAR | B CALL]
                —walk→ cancels B then A; returns A; left []

            [A REGULAR | B CALL | C CALL]
                —walk→ cancels C, B, then A; returns A; left []

            [A INTERRUPT | digression REGULAR]
                —walk→ cancels digression; returns digression; left [A INTERRUPT]

            # Promoted CALL hybrid main with parked inline sub-block(s) under it:
            [caller REGULAR | sub INLINE | main CALL]
                —walk→ cancels main then sub; returns sub; left [caller]
                # second return value True → route must still cancel caller

        Returns:
            ``(deepest_cancelled, cancelled_hybrid_call_in_walk)`` where
            *deepest_cancelled* is the first non-``CALL`` cancelled frame (or
            ``None``), and *cancelled_hybrid_call_in_walk* is ``True`` when a
            same-family ``CALL`` hybrid main was cancelled before that frame
            (so post-cancel routing still needs to abandon the outer caller).
        """
        new_stack = tracker_handle.stack.copy()
        events: List[Any] = []
        cancelled_frames: List[SkillStackFrame | OrderedBlockStackFrame] = []
        deepest_cancelled: Optional[SkillStackFrame | OrderedBlockStackFrame] = None

        while not new_stack.is_empty():
            top = new_stack.top()
            if isinstance(top, SkillStackFrame):
                new_stack.pop()
                cancelled_frames.append(top)
                tracker_handle.clear_pending_tool_confirmation_if_owned_by(
                    frame_id=top.frame_id,
                    skill_id=top.skill_id,
                )
                if top.frame_type == MantleStackFrameType.CALL:
                    continue
                deepest_cancelled = top
                break
            if isinstance(top, OrderedBlockStackFrame):
                new_stack.pop()
                cancelled_frames.append(top)
                tracker_handle.clear_pending_tool_confirmation_if_owned_by(
                    frame_id=top.frame_id,
                    skill_id=top.skill_id,
                )
                if top.frame_type == MantleStackFrameType.CALL:
                    continue
                deepest_cancelled = top
                self._pop_owning_skill_if_present(
                    new_stack, cancelled_frames, top.skill_id
                )
                break
            break

        if not cancelled_frames:
            return None, False

        events.extend(self._cancelled_events_for_frames(cancelled_frames))

        if deepest_cancelled is None:
            # CALL-only stack (no non-CALL owner) — malformed; still emit
            # the CALL cancellations below, then return None.
            structlogger.warning(
                "mantle.skill_executor.cancel_skill.no_owning_user_frame",
                cancelled=len(cancelled_frames),
            )

        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)

        # Needed when cancel hits a *promoted* CALL hybrid main (main on top)
        # with parked same-family INLINE sub-block(s) underneath::
        #
        #   [caller REGULAR | sub… INLINE | main CALL]
        #       —this walk→ cancels main CALL, then first INLINE; left [caller]
        #         (or [caller | remaining INLINE…])
        #
        # Family wipe only sees frames still on the stack, so it never observes
        # that CALL main and would skip outer-caller cleanup. Flag True so
        # _route_after_cancel still cancels *caller*. Not set when cancel starts
        # on an inline child with main INLINE(prev=CALL) parked below — that
        # frame is wiped later and triggers caller cleanup from cancelled_family.
        cancelled_hybrid_call_in_walk = deepest_cancelled is not None and any(
            self.frame_was_call(frame)
            and self._frames_share_skill_family(deepest_cancelled, frame)
            for frame in cancelled_frames
        )
        return deepest_cancelled, cancelled_hybrid_call_in_walk

    def mark_same_skill_family_inline(self, frame: Any, inline_target_id: str) -> Any:
        """Set same-skill family members to ``INLINE_REFERENCE`` under a reactivation.

        Non-family frames and ``SkillStackFrame`` are returned unchanged.
        Same-skill ordered blocks (including ``CALL``) become
        ``INLINE_REFERENCE``, remembering the prior active type in
        ``previous_frame_type``.
        """
        if not isinstance(frame, OrderedBlockStackFrame):
            return frame
        target_skill = self._skill_catalog.owning_skill_for_target_id(inline_target_id)
        if target_skill is None or frame.skill_id != target_skill.id:
            return frame
        return park_frame(frame, FlowStackFrameType.INLINE_REFERENCE)

    def should_teardown_family_after_cancel(
        self,
        deepest_cancelled: SkillStackFrame | OrderedBlockStackFrame,
        new_top: DialogueStackFrame,
    ) -> bool:
        """Return whether remaining frames are parked family of *deepest_cancelled*."""
        if not isinstance(
            new_top,
            (SkillStackFrame, OrderedBlockStackFrame),
        ):
            return False
        if not self._frames_share_skill_family(deepest_cancelled, new_top):
            return False
        if isinstance(new_top, SkillStackFrame):
            return new_top.frame_type in (
                MantleStackFrameType.INLINE_REFERENCE,
                MantleStackFrameType.CALL,
            )
        return True

    def wipe_inline_family_after_cancel(
        self,
        anchor: SkillStackFrame | OrderedBlockStackFrame,
        session: TrackerHandle,
        *,
        call_main_already_cancelled: bool = False,
    ) -> SkillStackFrame | OrderedBlockStackFrame:
        """Wipe remaining same-family parked frames and outer caller if needed.

        Returns the anchor frame to use when the caller wraps up an empty stack
        with ``builtin_completed``.
        """
        cancelled_family = self._cancel_remaining_inline_family(anchor, session)
        wrap_up_anchor: SkillStackFrame | OrderedBlockStackFrame = anchor
        call_main_abandoned = call_main_already_cancelled or any(
            self.frame_was_call(frame) for frame in cancelled_family
        )
        if call_main_abandoned:
            owning_parent = self.cancel_owning_parent_after_call_family_wipe(session)
            if owning_parent is not None:
                wrap_up_anchor = owning_parent
        return wrap_up_anchor

    def events_for_interrupting_frame(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
        interrupt_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Event]:
        """Return interrupt events for *frame* without mutating the stack.

        Block ends before the skill wrapper: ``OrderedBlockInterrupted`` first,
        then ``SkillInterrupted``. Digression metadata lives on
        ``SkillInterrupted``.
        """
        events: List[Event] = []
        skill_id = owning_skill_id_for_frame(self._skill_catalog, frame)
        block_id = self._activation_frames.authored_block_id(frame)
        step_id = catalog_step_id(frame)
        if skill_id is not None and block_id is not None:
            events.append(
                OrderedBlockInterrupted(
                    skill_id=skill_id,
                    block_id=block_id,
                    step_id=step_id,
                )
            )
        if skill_id is not None:
            events.append(
                SkillInterrupted(
                    skill_id=skill_id,
                    step_id=step_id,
                    metadata=interrupt_metadata,
                )
            )
        return events

    def park_top_before_push(
        self,
        new_stack: DialogueStack,
        events: List[Event],
        *,
        park_type: FlowStackFrameType,
        activated_target_id: str,
        first_step: str,
        skill_id: Optional[str],
    ) -> tuple[DialogueStack, List[Event]]:
        """Park or interrupt the current top before pushing a new frame.

        Called from :meth:`_activate` when *park_type* is ``INTERRUPT`` or
        ``INLINE_REFERENCE``. Returns the updated stack and event list.

        * ``INTERRUPT`` — digression park via :meth:`_park_top_as_interrupted`
          (``CALL`` tops become ``INTERRUPT`` with ``previous=CALL``).
        * ``INLINE_REFERENCE`` — silent same-skill park (``CALL`` tops become
          ``INLINE_REFERENCE`` with ``previous=CALL``).
        """
        current_top = new_stack.top()
        if current_top is None:
            return new_stack, events
        if isinstance(current_top, SkillStackFrame):
            # Same-skill INLINE parks blocks only; bare skill tops stay regular.
            if park_type != FlowStackFrameType.INTERRUPT:
                return new_stack, events
        elif not isinstance(current_top, OrderedBlockStackFrame):
            return new_stack, events

        if park_type == FlowStackFrameType.INTERRUPT:
            # Attach digression metadata on SkillInterrupted for the eval report
            # (skipped for cannot_help / unsupported-request handler).
            interrupt_metadata = None
            if should_record_digression(target_skill_id=skill_id):
                interrupt_metadata = DigressionMetadata(
                    to_target_id=activated_target_id,
                    to_step_id=first_step,
                    to_skill_id=skill_id,
                ).as_event_metadata()
            new_stack, events, _interrupted = self._park_top_as_interrupted(
                new_stack, events, interrupt_metadata=interrupt_metadata
            )
            return new_stack, events

        new_stack.update(park_frame(current_top, park_type))
        structlogger.debug(
            "mantle.skill_executor.activate.inline_reference",
            parked_target_id=target_id_for_frame(current_top),
            activated_target_id=activated_target_id,
        )
        return new_stack, events

    def resume_interrupted_frame(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
        session: TrackerHandle,
    ) -> None:
        """Restore a parked ``INTERRUPT`` frame and emit ``SkillResumed``.

        Restores ``previous_frame_type`` (e.g. ``CALL``) when set; otherwise
        ``REGULAR``. Clears ``previous_frame_type`` once active again.
        """
        if isinstance(frame, SkillStackFrame):
            restored_skill_type = (
                frame.previous_frame_type or MantleStackFrameType.REGULAR
            )
            resumed_frame: DialogueStackFrame = SkillStackFrame(
                frame_id=frame.frame_id,
                skill_id=frame.skill_id,
                frame_type=restored_skill_type,
                previous_frame_type=None,
            )
        else:
            restored_block_type = (
                frame.previous_frame_type or MantleStackFrameType.REGULAR
            )
            resumed_frame = OrderedBlockStackFrame(
                frame_id=frame.frame_id,
                skill_id=frame.skill_id,
                block_id=frame.block_id,
                step_id=frame.step_id,
                frame_type=restored_block_type,
                previous_frame_type=None,
            )
        resume_stack = session.stack.copy()
        resume_stack.update(resumed_frame)
        if isinstance(resumed_frame, OrderedBlockStackFrame):
            self._restore_parked_skill_wrapper(resume_stack, resumed_frame)
        resume_events: List[Event] = []
        resumed_skill_id = owning_skill_id_for_frame(self._skill_catalog, frame)
        if resumed_skill_id is not None:
            resume_events.append(
                SkillResumed(
                    skill_id=resumed_skill_id,
                    step_id=catalog_step_id(frame),
                )
            )
        resumed_block_id = self._activation_frames.authored_block_id(frame)
        if resumed_skill_id is not None and resumed_block_id is not None:
            resume_events.append(
                OrderedBlockResumed(
                    skill_id=resumed_skill_id,
                    block_id=resumed_block_id,
                    step_id=catalog_step_id(frame),
                )
            )
        session.apply_events(
            [
                *resume_events,
                *session.create_stack_update_events(resume_stack),
            ]
        )

    def return_to_interrupted_frame(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Resume a parked frame, and repeat its collect once the input was handled.

        Before the model, a button, or a skill command has handled the message,
        the message may still be the collect's answer, so the step hands it to
        the model.
        """
        self.resume_interrupted_frame(frame, tracker_handle)
        if self._turn_state.input_handled_this_turn:
            self._collect_decisions.request_collect_reask(tracker_handle)

    def _cancelled_events_for_frames(
        self,
        frames: Sequence[SkillStackFrame | OrderedBlockStackFrame],
    ) -> List[Event]:
        """Emit cancel events for the given frames.

        Writes ``OrderedBlockCancelled`` per block frame and ``SkillCancelled``
        once per skill. Shared with the A2A cancel handler through
        :func:`~rasa.mantle.skills.cancel_events.cancelled_events_for_frames`.
        """
        return cancelled_events_for_frames(self._skill_catalog, frames)

    def _frame_is_call_type(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
    ) -> bool:
        """True if *frame* is currently ``CALL`` (unlike :meth:`_frame_was_call`)."""
        return frame.frame_type == MantleStackFrameType.CALL

    def _frames_share_skill_family(
        self,
        left: SkillStackFrame | OrderedBlockStackFrame,
        right: SkillStackFrame | OrderedBlockStackFrame,
    ) -> bool:
        """Return whether *left* and *right* belong to the same skill family."""
        left_skill = owning_skill_id_for_frame(self._skill_catalog, left)
        right_skill = owning_skill_id_for_frame(self._skill_catalog, right)
        return left_skill is not None and left_skill == right_skill

    def _pop_owning_skill_if_present(
        self,
        new_stack: DialogueStack,
        cancelled_frames: List[SkillStackFrame | OrderedBlockStackFrame],
        skill_id: Optional[str],
    ) -> None:
        """Pop a same-skill ``SkillStackFrame`` sitting under a cancelled block."""
        if skill_id is None or new_stack.is_empty():
            return
        below = new_stack.top()
        if isinstance(below, SkillStackFrame) and below.skill_id == skill_id:
            new_stack.pop()
            cancelled_frames.append(below)

    def _pop_next_caller_to_cancel(
        self,
        new_stack: DialogueStack,
        cancelled_frames: List[SkillStackFrame | OrderedBlockStackFrame],
    ) -> tuple[
        bool,
        Optional[SkillStackFrame | OrderedBlockStackFrame],
    ]:
        """Pop the next caller while abandoning the chain after a wiped ``CALL`` family.

        Returns ``(True, None)`` if a ``CALL`` was popped (keep walking);
        ``(False, owning_frame)`` if a non-``CALL`` owner was popped;
        ``(False, None)`` if top is interrupt / non-path (nothing popped).
        """
        top = new_stack.top()
        if is_parked_frame(top):
            return False, None
        if isinstance(top, SkillStackFrame):
            new_stack.pop()
            cancelled_frames.append(top)
            if self._frame_is_call_type(top):
                return True, None
            return False, top
        if isinstance(top, OrderedBlockStackFrame):
            new_stack.pop()
            cancelled_frames.append(top)
            if self._frame_is_call_type(top):
                return True, None
            self._pop_owning_skill_if_present(new_stack, cancelled_frames, top.skill_id)
            return False, top
        return False, None

    def _cancel_remaining_inline_family(
        self,
        anchor: SkillStackFrame | OrderedBlockStackFrame,
        session: TrackerHandle,
    ) -> List[SkillStackFrame | OrderedBlockStackFrame]:
        """Cancel every remaining parked frame in *anchor*'s inline family.

        Used by :meth:`_route_after_cancel` after the active frame is already
        gone. Unlike :meth:`_cancel_parked_inline_sub_blocks` (complete-main only
        cancels internals), this also cancels a parked **main** so cancelling
        any family member abandons the whole hybrid skill. Examples::

            [main INLINE | sub-block REGULAR]  —cancel sub-block→
            []  (main cancelled too)

            [caller REGULAR | main CALL | sub-block REGULAR]
                —cancel sub-block (already gone) / this helper→  [caller REGULAR]
                # then _cancel_owning_parent_after_call_family_wipe → []

        Same-family ``INLINE_REFERENCE`` (parked main / same-skill blocks,
        including a hybrid main with ``previous=CALL``) and any still-active
        ``CALL`` hybrid main are cancelled. Returns the cancelled frames
        (empty when nothing matched).
        """
        new_stack = session.stack.copy()
        cancelled: List[SkillStackFrame | OrderedBlockStackFrame] = []
        remaining: List[Any] = []
        anchor_skill_id = owning_skill_id_for_frame(self._skill_catalog, anchor)
        for frame in new_stack.frames:
            if (
                isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
                and anchor_skill_id is not None
                and frame.skill_id == anchor_skill_id
            ):
                cancelled.append(frame)
            else:
                remaining.append(frame)
        if not cancelled:
            return []  # No parked same-family members left.
        new_stack.frames = remaining
        structlogger.debug(
            "mantle.skill_executor.cancel_remaining_inline_family",
            anchor_target_id=target_id_for_frame(anchor),
            cancelled_target_ids=[target_id_for_frame(frame) for frame in cancelled],
        )
        session.apply_events(
            [
                *self.cancel_frames(session, cancelled),
                *session.create_stack_update_events(new_stack),
            ]
        )
        return cancelled

    def _park_top_as_interrupted(
        self,
        new_stack: DialogueStack,
        events: List[Event],
        interrupt_metadata: Optional[Dict[str, Any]] = None,
    ) -> tuple[
        DialogueStack,
        List[Event],
        Optional[SkillStackFrame | OrderedBlockStackFrame],
    ]:
        """Rewrite the top user frame to ``INTERRUPT`` and record ``SkillInterrupted``.

        Returns the updated stack, event list, and the interrupted frame (or
        ``None`` when the top is not a skill or block frame).

        Stores the prior active type in ``previous_frame_type`` so a
        ``CALL`` callee can be restored or cancel-walked after the digression.

        *interrupt_metadata* is stamped on the ``SkillInterrupted`` event. The
        activate digression path passes digression metadata for the eval
        report (see :func:`should_record_digression`).
        """
        current_top = new_stack.top()
        if current_top is None or not isinstance(
            current_top,
            (SkillStackFrame, OrderedBlockStackFrame),
        ):
            return new_stack, events, None
        interrupted_frame = park_frame(current_top, FlowStackFrameType.INTERRUPT)
        new_stack.update(interrupted_frame)
        park_hybrid_skill_wrapper(new_stack.frames, current_top)
        events = [
            *events,
            *self.events_for_interrupting_frame(
                current_top, interrupt_metadata=interrupt_metadata
            ),
        ]
        return new_stack, events, interrupted_frame

    @staticmethod
    def _restore_parked_skill_wrapper(
        stack: DialogueStack,
        resumed_block: OrderedBlockStackFrame,
    ) -> None:
        """Restore the skill wrapper parked with *resumed_block*.

        Family park marks the wrapper ``INTERRUPT`` when the block is
        interrupted. Resuming the block (digression complete, or
        ``activate`` of the skill/block) puts that wrapper back to its
        previous active type. ``SkillResumed`` is emitted for the block.
        """
        under_block = interrupted_skill_wrapper_below_block(stack.frames)
        if under_block is None:
            return
        index, wrapper = under_block
        if wrapper.skill_id != resumed_block.skill_id:
            return
        if wrapper.frame_type != MantleStackFrameType.INTERRUPT:
            return
        # Inline parks have their own restore. A ``CALL`` wrapper parked with
        # its block must come back as ``CALL``.
        if wrapper.previous_frame_type == MantleStackFrameType.INLINE_REFERENCE:
            return
        restored = wrapper.previous_frame_type or MantleStackFrameType.REGULAR
        stack.frames[index] = SkillStackFrame(
            frame_id=wrapper.frame_id,
            skill_id=wrapper.skill_id,
            frame_type=restored,
            previous_frame_type=None,
        )
