"""Cancels skill frames and tears down the families they belong to."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Optional,
)

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.builtin_skills import (
    BUILTIN_CONTINUE_INTERRUPTED,
)
from rasa.mantle.skills.conditions import (
    RequiresConfirmation,
    is_confirmation_gate_active,
)
from rasa.mantle.skills.skill_utils import (
    lifecycle_skill_id_for_frame,
)
from rasa.mantle.skills.validation import confirmation_ask_response_names
from rasa.mantle.state.tracker_handle import TrackerHandle

if TYPE_CHECKING:
    from rasa.mantle.orchestration.lifecycle.activation import Activation
    from rasa.mantle.orchestration.lifecycle.frame_ops import FrameOps
    from rasa.mantle.orchestration.lifecycle.resume import Resume
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


def response_is_confirmation_question(
    response_name: str | None,
    *,
    skill_catalog: SkillCatalog,
    cancel_skill_confirmation: RequiresConfirmation | None,
) -> bool:
    """Return whether *response_name* is an active confirmation question.

    Includes cancel's ask. A denial response is not a question unless a
    gate also names it as ``utter_for_confirmation``.
    """
    if response_name is None:
        return False
    if response_name in confirmation_ask_response_names(skill_catalog):
        return True
    return (
        is_confirmation_gate_active(cancel_skill_confirmation)
        and cancel_skill_confirmation is not None
        and cancel_skill_confirmation.utter_for_confirmation == response_name
    )


class Cancel:
    """Cancel active skills and route the stack after teardown.

    Sits above :class:`Activation`, :class:`FrameOps`, and :class:`Resume`.
    Coordinates frame cancellation through call chains and delegates
    post-cancel routing (family teardown, wrap-up, or interrupt resume).
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        activation: Activation,
        frame_ops: FrameOps,
        resume: Resume,
    ) -> None:
        self._activation = activation
        self._frame_ops = frame_ops
        self._resume = resume
        self._skill_catalog = skill_catalog

    def cancel_skill(self, tracker_handle: TrackerHandle) -> bool:
        """Abandon the active task, emitting cancel events per cancelled frame.

        Cancels from the top of the stack down to **and including** the first
        non-``CALL`` skill or block frame (see
        :meth:`_cancel_from_top_through_calls`).

        * **``call:`` sub-block** — a called frame is a ``CALL`` frame that
          belongs to its parent task, so abandoning it walks up and cancels the
          parent chain too (the parent was waiting on the called frame's result).
        * **Digression** — the interrupting target sits on top as a ``REGULAR``
          frame above the ``INTERRUPT``-marked parent, so the walk stops after
          the digression and leaves the suspended parent in place.

        This method only performs stack bookkeeping — it does not carry a reason
        on the event.

        Post-cancel routing (see :meth:`_route_after_cancel`):

        * **``builtin_continue_interrupted`` cancelled** (user said "drop it"
          via ``cancel`` instead of ``wants_to_resume=false``) →
          :meth:`_dismiss_interrupt_frames` — abandon the paused parent / hybrid
          family. Do **not** re-offer the resume prompt.
        * **Empty stack** (non-default task) → activate ``builtin_completed``.
        * **``INLINE_REFERENCE`` or ``CALL`` left on top** (cancelled a
          hybrid-skill family member) → cancel remaining same-family parked
          frames (whole skill abandon). If a wiped frame was or had been
          ``CALL`` (``previous=CALL``), or the walk already cancelled a
          same-family ``CALL`` main under parked ``INLINE`` frames, also
          abandon the outer call chain / owning parent. If the stack is then
          empty → wrap-up; if an older ``INTERRUPT`` digression parent
          remains → offer ``builtin_continue_interrupted`` for that parent.
        * **``INTERRUPT`` parent left on top** → activate
          ``builtin_continue_interrupted`` to offer resuming it, matching
          ``_complete_skill``.
        """
        if tracker_handle.active_frame is None:
            structlogger.warning("mantle.skill_executor.cancel_skill.no_active_frame")
            return False

        # Walk from the top down, cancelling CALL frames and the first non-CALL
        # user frame (the owning task). Returns:
        # - deepest_cancelled: that first non-CALL frame (or None)
        # - cancelled_hybrid_call_in_walk: True if a same-family CALL hybrid main
        #   was cancelled before that frame — routing must still abandon the
        #   outer caller (e.g. [caller | sub INLINE | main CALL] → left [caller])
        deepest_cancelled, cancelled_hybrid_call_in_walk = (
            self._frame_ops.cancel_from_top_through_calls(tracker_handle)
        )

        # Declining the resume prompt via cancel must abandon the paused
        # parent stack — same outcome as wants_to_resume=false → _complete_skill.
        # Otherwise _route_after_cancel would re-offer continue_interrupted.
        cancelled_lifecycle_skill_id = (
            lifecycle_skill_id_for_frame(self._skill_catalog, deepest_cancelled)
            if deepest_cancelled is not None
            else None
        )
        if cancelled_lifecycle_skill_id == BUILTIN_CONTINUE_INTERRUPTED:
            self._resume.dismiss_interrupt_frames(tracker_handle)
            return True

        self._route_after_cancel(
            deepest_cancelled,
            tracker_handle,
            cancelled_hybrid_call_in_walk=cancelled_hybrid_call_in_walk,
        )
        return True

    def _route_after_cancel(
        self,
        deepest_cancelled: Optional[SkillStackFrame | OrderedBlockStackFrame],
        tracker_handle: TrackerHandle,
        *,
        cancelled_hybrid_call_in_walk: bool = False,
    ) -> None:
        """Route the conversation after :meth:`_cancel_skill` popped frames.

        Post-cancel routing:

        * empty stack → ``builtin_completed`` wrap-up (non-default task only);
        * ``INLINE_REFERENCE`` or ``CALL`` same-family top → cancel remaining
          family frames (main and/or parked inline sub-blocks) so the hybrid
          skill is abandoned as a whole; when a wiped frame was or had been
          ``CALL`` (``previous=CALL``), or the walk already cancelled a
          same-family ``CALL`` main, also abandon the outer call chain; then
          re-evaluate the (possibly new) stack top. Examples (after the active
          frame was already cancelled)::

              # Cancelled an inline sub-block → abandon the rest of the family
              deepest=sub-block, top=[main INLINE]  → wipe main → []
              deepest=sub-block, top=[caller | main INLINE(prev=CALL)]
                  → wipe main, then caller → []
              deepest=sub-block, top=[older INTERRUPT | main INLINE]
                  → wipe main → [older INTERRUPT] → resume offer

              # Cancelled promoted CALL main → wipe parked sub-blocks, then caller
              deepest=sub-block, top=[caller | sub INLINE]
                  → wipe sub; CALL already cancelled in walk → cancel caller → []
              deepest=sub-block, top=[caller]
                  → CALL already cancelled in walk → cancel caller → []

              # Cancelled main → wipe parked sub-blocks still below
              deepest=main, top=[sub-block INLINE]  → wipe sub-block(s) → []

        * a genuine suspended (``INTERRUPT``) parent → offer
          ``builtin_continue_interrupted``, falling back to a direct resume when
          the default target is not loaded.

        Hybrid wipe and digression resume are sequential: abandoning an inline
        family that was started as a digression can reveal an older ``INTERRUPT``
        parent that still needs a resume offer.
        """
        new_stack = tracker_handle.stack

        if new_stack.is_empty():
            self._activation.activate_builtin_completed_for(
                deepest_cancelled, tracker_handle
            )
            return

        new_top = new_stack.top()  # Frame revealed after cancel popped the active one.
        if (
            deepest_cancelled is not None
            and self._frame_ops.should_teardown_family_after_cancel(
                deepest_cancelled, new_top
            )
        ):
            # Cancel any frame in a hybrid skill abandons the whole skill:
            # the active frame is already gone; wipe remaining parked family.
            # e.g. [main INLINE | sub REGULAR] —cancel sub→ [] (main wiped too)
            # or [older INTERRUPT | main INLINE | sub] —cancel sub→ [older INTERRUPT]
            # or [A REGULAR | main CALL | sub] —cancel sub→ wipe main, then A → []
            if self._teardown_inline_family_after_cancel(
                deepest_cancelled,
                tracker_handle,
                call_main_already_cancelled=cancelled_hybrid_call_in_walk,
            ):
                return  # Stack empty — wrap-up already activated.
            new_top = tracker_handle.stack.top()
        elif cancelled_hybrid_call_in_walk and deepest_cancelled is not None:
            # Walk cancelled CALL main + the first INLINE under it; no family left
            # on top (only the outer caller). Still abandon that caller.
            # e.g. [caller | sub INLINE | main CALL] —cancel→ [caller] —here→ []
            owning_parent = self._frame_ops.cancel_owning_parent_after_call_family_wipe(
                tracker_handle
            )
            if tracker_handle.stack.is_empty():
                self._activation.activate_builtin_completed_for(
                    owning_parent or deepest_cancelled, tracker_handle
                )
                return
            new_top = tracker_handle.stack.top()

        if not (
            isinstance(
                new_top,
                (SkillStackFrame, OrderedBlockStackFrame),
            )
            and new_top.frame_type == MantleStackFrameType.INTERRUPT
        ):
            return  # Revealed top is not INTERRUPT — no digression routing.

        # Genuine suspended parent (digression) → offer to resume it.
        self._resume.offer_continue_interrupted(new_top, tracker_handle)

    def _teardown_inline_family_after_cancel(
        self,
        anchor: SkillStackFrame | OrderedBlockStackFrame,
        session: TrackerHandle,
        *,
        call_main_already_cancelled: bool = False,
    ) -> bool:
        """Finish hybrid cancel: wipe parked family, outer caller, and wrap up."""
        wrap_up_anchor = self._frame_ops.wipe_inline_family_after_cancel(
            anchor,
            session,
            call_main_already_cancelled=call_main_already_cancelled,
        )
        if session.stack.is_empty():
            self._activation.activate_builtin_completed_for(wrap_up_anchor, session)
            return True
        return False
