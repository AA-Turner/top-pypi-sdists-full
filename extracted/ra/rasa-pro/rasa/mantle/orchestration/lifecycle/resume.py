"""Parks, resumes, and dismisses interrupted skill frames."""

from __future__ import annotations

import re
from typing import (
    TYPE_CHECKING,
    Any,
    List,
    Optional,
    Sequence,
)

import structlog

from rasa.dialogue_understanding.stack.frames import DialogueStackFrame
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.builtin_skills import (
    BUILTIN_BUTTON_SKIPPED,
    BUILTIN_CONTINUE_INTERRUPTED,
    BUILTIN_INTERNAL_ERROR,
    BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
    WANTS_TO_RESUME_ENTRY,
)
from rasa.mantle.memory.manager import (
    INTERRUPTED_SKILL_NAME_ENTRY,
)
from rasa.mantle.orchestration.lifecycle.skill_digression import (
    family_span_bounds,
    is_parked_frame,
    rehome_frames_above_resume_target,
    resume_block_above_inline_span,
    resume_in_place_tool_result,
    side_skills_that_may_close,
    skill_wrapper_below_call_chain,
    span_owner_skill_id,
)
from rasa.mantle.skills.skill import (
    Skill,
)
from rasa.mantle.skills.skill_utils import (
    entry_id_for_skill_id,
    lifecycle_skill_id_for_frame,
    skill_for_stack_frame,
    skills_with_met_completion_condition,
    skills_with_progress_this_run,
)
from rasa.mantle.skills.stack_frame_helpers import (
    catalog_step_id,
    target_id_for_frame,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    Event,
    SkillCompleted,
)

if TYPE_CHECKING:
    from rasa.mantle.orchestration.lifecycle.activation import Activation
    from rasa.mantle.orchestration.lifecycle.frame_ops import FrameOps
    from rasa.mantle.skills.catalog import SkillCatalog

structlogger = structlog.get_logger()


class Resume:
    """Route interrupted skill resumption, dismissal, and in-place return.

    Sits above :class:`Activation` and :class:`FrameOps`. Decides whether
    to resume a suspended target in place, offer ``continue_interrupted``,
    or dismiss an interrupt and tear down any abandoned caller family.
    """

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        activation: Activation,
        frame_ops: FrameOps,
    ) -> None:
        self._activation = activation
        self._frame_ops = frame_ops
        self._skill_catalog = skill_catalog

    def stack_keeps_paused_user_task(self, tracker_handle: TrackerHandle) -> bool:
        """Return whether a non-lifecycle ``INTERRUPT`` frame is still stacked."""
        for frame in tracker_handle.stack.frames:
            if not isinstance(
                frame,
                (SkillStackFrame, OrderedBlockStackFrame),
            ):
                continue
            if frame.frame_type != MantleStackFrameType.INTERRUPT:
                continue
            if lifecycle_skill_id_for_frame(self._skill_catalog, frame) is not None:
                continue
            return True
        return False

    def try_resume_suspended_target_in_place(
        self, target_id: str, tracker_handle: TrackerHandle
    ) -> Optional[str]:
        """Try to resume a target already parked (suspended) deeper in the stack.

        When the model re-issues ``activate`` for a task the user had
        digressed away from, treat it as *returning* to that task rather than
        starting a new one. A live user skill above the target is parked
        (``INTERRUPT``) and kept on the stack so it can be continued later.
        Lifecycle defaults above the target, including
        ``builtin_continue_interrupted``, are cancelled so the prompt itself
        does not linger (ENG-3020). Sibling ``INTERRUPT`` frames stay parked
        (ENG-3347). The target is lifted to the top and resumed in place
        (``SkillResumed``).

        Args:
            target_id: The target the LLM asked to (re)activate.
            tracker_handle: Live tracker wrapper for this turn.

        Returns:
            A short status note when resume-in-place was handled. ``None`` means
            this helper did *not* act — the caller must fall through to normal
            ``activate`` validation/promotion (not resume the suspended
            frame). That happens when there is no matching ``INTERRUPT`` frame,
            a non-user frame sits above the target, or a call/link/inline user
            frame sits above the target (see
            :meth:`_frame_blocks_resume_in_place`) — those must not be
            force-closed here.
        """
        frames = tracker_handle.stack.frames
        target_index = self._index_of_resume_target(frames, target_id)
        if target_index is None:
            # No matching INTERRUPT frame — defer to normal activate path.
            structlogger.debug(
                "mantle.skill_executor.try_resume_suspended_target_in_place.deferred.no_matching_interrupt",
                target_id=target_id,
                event_info=(
                    "Deferred resume-in-place: no INTERRUPT frame for this "
                    "target_id; caller falls through to activate validation."
                ),
            )
            return None

        frames_above = frames[target_index + 1 :]
        if any(self.frame_blocks_resume_in_place(frame) for frame in frames_above):
            structlogger.debug(
                "mantle.skill_executor.try_resume_suspended_target_in_place.deferred.blocked_frame_above",
                target_id=target_id,
                event_info=(
                    "Deferred resume-in-place: a call, inline, or non-user "
                    "frame sits above the target; caller falls through to "
                    "activate validation."
                ),
            )
            return None

        return self._cancel_digressions_above_and_resume_target(
            target_index=target_index,
            target_id=target_id,
            tracker_handle=tracker_handle,
        )

    def frame_blocks_resume_in_place(self, frame: DialogueStackFrame) -> bool:
        """Return whether resume-in-place must not force-close *frame*."""
        if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            call_or_inline = (
                MantleStackFrameType.CALL,
                MantleStackFrameType.INLINE_REFERENCE,
            )
            return (
                frame.frame_type in call_or_inline
                or frame.previous_frame_type in call_or_inline
            )
        return True

    def route_complete_interrupt(
        self,
        completed_frame: OrderedBlockStackFrame | SkillStackFrame,
        interrupt_top: SkillStackFrame | OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Route after completion when an ``INTERRUPT`` parent is on top."""
        completed_lifecycle_skill_id = lifecycle_skill_id_for_frame(
            self._skill_catalog, completed_frame
        )
        if completed_lifecycle_skill_id == BUILTIN_CONTINUE_INTERRUPTED:
            wants_to_resume = self._wants_to_resume_value(
                completed_frame, tracker_handle
            )
            if wants_to_resume is True:
                self._frame_ops.return_to_interrupted_frame(
                    interrupt_top, tracker_handle
                )
            elif wants_to_resume is False:
                self.dismiss_interrupt_frames(tracker_handle)
            else:
                self.offer_continue_interrupted(interrupt_top, tracker_handle)
            return

        if completed_lifecycle_skill_id in (
            BUILTIN_UNSUPPORTED_REQUEST_HANDLER,
            BUILTIN_INTERNAL_ERROR,
            BUILTIN_BUTTON_SKIPPED,
        ):
            # Scope handler, internal error and skipped-button skills are short
            # deterministic digressions; resume the paused task directly
            # instead of routing through continue_interrupted.
            self._frame_ops.return_to_interrupted_frame(interrupt_top, tracker_handle)
            return

        # Non-continuation skill completed with interrupt frames → offer choice.
        self.offer_continue_interrupted(interrupt_top, tracker_handle)

    @staticmethod
    def interrupted_task_display_name(
        frame: SkillStackFrame | OrderedBlockStackFrame,
        skill: Optional[Skill],
    ) -> str:
        """Short label for the paused task: normalized ``name`` or humanized id."""
        if skill is not None and skill.name:
            return _normalize_task_display_name(skill.name, skill.id)
        if skill is not None:
            return _humanize_identifier(skill.id)
        return _humanize_identifier(frame.skill_id)

    @staticmethod
    def interrupted_task_description_hint(
        skill: Optional[Skill], display_name: str
    ) -> str:
        """First-line skill description when it adds context beyond *display_name*."""
        if skill is None or not skill.description:
            return ""
        first_line = skill.description.strip().split("\n", 1)[0].strip().rstrip(".")
        if not first_line or first_line.lower() == display_name.lower():
            return ""
        return first_line

    @staticmethod
    def interrupted_task_resume_label(
        frame: SkillStackFrame | OrderedBlockStackFrame,
        skill: Optional[Skill],
    ) -> str:
        """User-facing paused-task label written to ``system.interrupted_skill_name``.

        Uses :meth:`_interrupted_task_display_name` plus an optional bracketed
        skill ``description`` when its first line adds context.
        """
        display_name = Resume.interrupted_task_display_name(frame, skill)
        hint = Resume.interrupted_task_description_hint(skill, display_name)
        if hint:
            return f"{display_name} ({hint})"
        return display_name

    def offer_continue_interrupted(
        self,
        interrupted_top: (SkillStackFrame | OrderedBlockStackFrame),
        tracker_handle: TrackerHandle,
    ) -> None:
        """Offer to resume a suspended (``INTERRUPT``) parent frame.

        Activate ``builtin_continue_interrupted`` so the user is asked whether to
        resume the interrupted task. When that default target is not loaded (e.g. a
        minimal test setup), auto-resume *interrupted_top* directly instead.

        Shared by :meth:`_complete_skill` and :meth:`_route_after_cancel`.
        """
        # ENG-3020 defense-in-depth: never offer the resume prompt for parked
        # engine default skills (e.g. wrap-up left INTERRUPT after
        # ``cannot_help``). New tasks from ``builtin_completed`` are handled
        # upstream (#6278); resume any other suspended default silently here.
        interrupted_compiled_id = target_id_for_frame(interrupted_top)
        if (
            lifecycle_skill_id_for_frame(self._skill_catalog, interrupted_top)
            is not None
        ):
            structlogger.debug(
                "mantle.skill_executor.offer_continue_interrupted.skip_default",
                target_id=interrupted_compiled_id,
            )
            self._frame_ops.resume_interrupted_frame(interrupted_top, tracker_handle)
            return

        continue_entry_id = entry_id_for_skill_id(
            self._skill_catalog, BUILTIN_CONTINUE_INTERRUPTED
        )
        if continue_entry_id is not None:
            self._activation.activate_frame(
                continue_entry_id,
                tracker_handle,
                block_id=self._skill_catalog.ordered_block_id_for_target(
                    continue_entry_id
                ),
            )
            skill = skill_for_stack_frame(self._skill_catalog, interrupted_top)
            skill_name = self.interrupted_task_resume_label(interrupted_top, skill)
            tracker_handle.memory.set_system(INTERRUPTED_SKILL_NAME_ENTRY, skill_name)
        else:
            self._frame_ops.return_to_interrupted_frame(interrupted_top, tracker_handle)

    def restore_inline_reference_frame(
        self,
        frame: OrderedBlockStackFrame | SkillStackFrame,
        session: TrackerHandle,
    ) -> None:
        """Restore a parked inline frame after a same-skill block completes.

        Called from :meth:`_complete_skill` when popping an inline sub-block leaves
        another family member (main or same-skill block) on top as
        ``INLINE_REFERENCE``. Restores ``previous_frame_type`` when set (else
        ``REGULAR``), clears ``previous``, and updates the stack only — no
        ``SkillResumed`` and no ``builtin_continue_interrupted`` (unlike digression
        resume). LIFO: the frame immediately under the completed sub-block becomes
        active.
        """
        if isinstance(frame, SkillStackFrame):
            mantle_restored_type = (
                frame.previous_frame_type or MantleStackFrameType.REGULAR
            )
            restored_frame: DialogueStackFrame = SkillStackFrame(
                frame_id=frame.frame_id,
                skill_id=frame.skill_id,
                frame_type=mantle_restored_type,
                previous_frame_type=None,
            )
            restored_frame_type_value = mantle_restored_type.value
        else:
            mantle_restored_type = (
                frame.previous_frame_type or MantleStackFrameType.REGULAR
            )
            restored_frame = OrderedBlockStackFrame(
                frame_id=frame.frame_id,
                skill_id=frame.skill_id,
                block_id=frame.block_id,
                step_id=frame.step_id,
                frame_type=mantle_restored_type,
                previous_frame_type=None,
            )
            restored_frame_type_value = mantle_restored_type.value
        restore_stack = session.stack.copy()
        restore_stack.update(restored_frame)
        structlogger.debug(
            "mantle.skill_executor.restore_inline_reference",
            target_id=target_id_for_frame(frame),
            step_id=catalog_step_id(frame),
            restored_frame_type=restored_frame_type_value,
        )
        session.apply_events(session.create_stack_update_events(restore_stack))

    def dismiss_interrupt_frames(self, session: TrackerHandle) -> None:
        """Cancel digression frames; abandon any hybrid skill left parked.

        Always removes ``INTERRUPT`` frames (declined digression resume).

        If parked same-family ``INLINE_REFERENCE`` / ``CALL`` frames remain,
        cancel them so declining resume abandons the whole hybrid skill (not
        LIFO restore). If a dismissed frame had ``previous_frame_type == CALL``,
        also abandon the outer caller (cancel callee ⇒ cancel caller) — including
        when parked same-skill INLINE blocks were under that CALL main. Examples::

            [main INLINE | pick_card INTERRUPT]  —decline pick_card→
            []  (main cancelled too)

            [caller | sub INLINE | main INTERRUPT(prev=CALL)]  —decline→
            []  (sub + caller cancelled too)

        When the stack is empty after that teardown, activate
        ``builtin_completed`` (same wrap-up as ``_cancel_skill`` / completing
        the inline main). Emits cancel events for each removed frame, then
        a stack update.
        """
        interrupt_frames = [
            frame
            for frame in session.stack.frames
            if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
            and frame.frame_type == MantleStackFrameType.INTERRUPT
        ]
        if not interrupt_frames:
            return

        dismissed_call_callee = any(
            self._frame_ops.frame_was_call(frame) for frame in interrupt_frames
        )

        new_stack = session.stack.copy()
        new_stack.frames = [
            frame
            for frame in new_stack.frames
            if not (
                isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
                and frame.frame_type == MantleStackFrameType.INTERRUPT
            )
        ]

        cancel_events: List[Any] = self._frame_ops.cancel_frames(
            session, interrupt_frames
        )
        cancel_events.extend(session.create_stack_update_events(new_stack))
        session.apply_events(cancel_events)

        # Declining resume of any hybrid-family member abandons the whole skill.
        # Topmost INTERRUPT is the digression target the user declined.
        wrap_up_anchor = interrupt_frames[-1]
        if session.stack.is_empty():
            self._activation.activate_builtin_completed_for(wrap_up_anchor, session)
            return

        new_top = session.stack.top()
        # Parked INLINE / CALL same-skill frames may remain under a declined
        # CALL main. Wipe that family first (with call_main_already_cancelled
        # when the dismissed frame was prev=CALL — the CALL/INTERRUPT main is
        # already gone). Teardown also abandons the outer caller when needed.
        # e.g. [caller | sub INLINE | main INTERRUPT(prev=CALL)] —decline→
        #      [caller | sub INLINE] → wipe sub + caller → [].
        if isinstance(
            new_top,
            (SkillStackFrame, OrderedBlockStackFrame),
        ) and self._frame_ops.should_teardown_family_after_cancel(
            wrap_up_anchor, new_top
        ):
            teardown_anchor = self._frame_ops.wipe_inline_family_after_cancel(
                wrap_up_anchor,
                session,
                call_main_already_cancelled=dismissed_call_callee,
            )
            if session.stack.is_empty():
                self._activation.activate_builtin_completed_for(
                    teardown_anchor, session
                )
            return

        # Digression-from-CALL with no hybrid same-skill frames left on top:
        # [caller REGULAR | callee INTERRUPT(prev=CALL)] —decline→ [caller]
        # → abandon caller the same way cancel-callee does.
        if dismissed_call_callee:
            self._abandon_caller_after_dismissed_call_interrupt(session, wrap_up_anchor)

    def _cancel_digressions_above_and_resume_target(
        self,
        *,
        target_index: int,
        target_id: str,
        tracker_handle: TrackerHandle,
    ) -> str:
        """Park the live skill, drop lifecycle prompts, then resume the span.

        The span is the matched frame plus the same-skill skill or block
        attached to it. A normal skill above that span is parked
        (``INTERRUPT``) and stays under the span, including a hybrid pair and
        a half-parked wrapper that was still ``REGULAR``. Lifecycle defaults
        (the continue prompt, wrap-up) are cancelled. A ``REGULAR`` cursor of
        the skill being resumed is cancelled so the span is not split from
        its own block. Sibling ``INTERRUPT`` frames stay. The top frame is
        then resumed.

        Returns the tool result describing whether a live skill was paused,
        a user digression was cancelled, or other paused tasks were kept.
        """
        events: List[Event] = []
        new_stack = tracker_handle.stack.copy()
        frames = list(new_stack.frames)
        span_start, span_end = family_span_bounds(frames, target_index)
        below = frames[:span_start]
        span = frames[span_start:span_end]
        above = frames[span_end:]
        target_skill_id = span_owner_skill_id(self._skill_catalog, span)

        side_skill_ids = side_skills_that_may_close(self._skill_catalog, above)
        frames_to_cancel, frames_to_interrupt, frames_to_complete, parked = (
            rehome_frames_above_resume_target(
                above,
                catalog=self._skill_catalog,
                target_skill_id=target_skill_id,
                skills_with_progress=(
                    skills_with_progress_this_run(
                        self._skill_catalog,
                        tracker_handle.tracker.events,
                        side_skill_ids,
                    )
                    if side_skill_ids
                    else ()
                ),
                skills_done=(
                    skills_with_met_completion_condition(
                        self._skill_catalog, tracker_handle.memory, side_skill_ids
                    )
                    if side_skill_ids
                    else ()
                ),
                events=tracker_handle.tracker.events,
            )
        )
        for frame in frames_to_interrupt:
            events.extend(self._frame_ops.events_for_interrupting_frame(frame))
        if frames_to_cancel:
            events.extend(
                self._frame_ops.cancel_frames(tracker_handle, frames_to_cancel)
            )
        # A closed aside ends when the user returns to the task it
        # interrupted, so no resume offer for it is left behind.
        for frame in frames_to_complete:
            tracker_handle.clear_pending_tool_confirmation_if_owned_by(
                frame_id=frame.frame_id,
                skill_id=frame.skill_id,
            )
            events.append(SkillCompleted(skill_id=frame.skill_id))

        new_stack.frames = below + above + span
        events.extend(tracker_handle.create_stack_update_events(new_stack))
        tracker_handle.apply_events(events)

        active_frame = tracker_handle.active_frame
        if active_frame is not None:
            self._frame_ops.return_to_interrupted_frame(active_frame, tracker_handle)

        structlogger.debug(
            "mantle.skill_executor.try_resume_suspended_target_in_place.resumed",
            target_id=target_id,
            cancelled_above=len(frames_to_cancel),
            completed_asides=[frame.skill_id for frame in frames_to_complete],
            parked_live_skill=parked,
            event_info=(
                "Resume-in-place handled: parked the live skill, finished "
                "closed asides, cancelled lifecycle prompts, kept sibling "
                "INTERRUPT frames, and resumed the suspended target."
            ),
        )
        return resume_in_place_tool_result(
            target_id,
            parked_live_skill=parked,
            cancelled_user_digression=any(
                lifecycle_skill_id_for_frame(self._skill_catalog, frame) is None
                for frame in frames_to_cancel
            ),
            kept_paused_task=self.stack_keeps_paused_user_task(tracker_handle),
            finished_aside=bool(frames_to_complete),
        )

    def _interrupt_frame_matches_activation(
        self, frame: DialogueStackFrame, target_id: str
    ) -> bool:
        """Return whether *frame* is the interrupted task *target_id* refers to."""
        if isinstance(frame, SkillStackFrame):
            return frame.frame_type == MantleStackFrameType.INTERRUPT and target_id in {
                frame.skill_id,
                target_id_for_frame(frame),
            }
        if not isinstance(frame, OrderedBlockStackFrame):
            return False
        if frame.frame_type != MantleStackFrameType.INTERRUPT:
            return False
        # Skill id matches the skill wrapper only. A block matches its compiled
        # target (or the owning block id), not the parent skill id.
        if target_id == target_id_for_frame(frame):
            return True
        owning = self._skill_catalog.owning_skill_for_target_id(target_id)
        block_id = self._skill_catalog.ordered_block_id_for_target(target_id)
        return (
            owning is not None
            and block_id is not None
            and frame.skill_id == owning.id
            and frame.block_id == block_id
        )

    def _index_of_resume_target(
        self,
        frames: Sequence[DialogueStackFrame],
        target_id: str,
    ) -> Optional[int]:
        """Return the frame ``activate(target_id)`` should resume.

        Prefers a parked ``INTERRUPT`` frame. When same-skill inline blocks
        sit between that skill and its parked block, the block is the target
        so ``activate(skill)`` lifts the family the same way ``activate(block)``
        does. Older stacks parked only the block and left the skill
        ``REGULAR`` or ``CALL``; that block is the target so the skill frame
        moves with it.
        """
        for index in range(len(frames) - 1, -1, -1):
            if self._interrupt_frame_matches_activation(frames[index], target_id):
                block_index = resume_block_above_inline_span(frames, index)
                return block_index if block_index is not None else index
        for index in range(len(frames) - 1, 0, -1):
            if self._is_half_parked_block_for_skill(frames, index, target_id):
                return index
        return None

    @staticmethod
    def _is_half_parked_block_for_skill(
        frames: Sequence[DialogueStackFrame],
        index: int,
        target_id: str,
    ) -> bool:
        """Return whether *index* is a paused block under a still-active wrapper.

        The wrapper was not parked with the block, so it is ``REGULAR`` or
        ``CALL`` rather than ``INTERRUPT``. Same-skill ``INLINE_REFERENCE``
        blocks may sit between the wrapper and the block. A same-skill
        ``call:`` also leaves the caller block ``REGULAR`` or ``CALL`` in
        between; that caller is part of the run being resumed.
        """
        block = frames[index]
        if not isinstance(block, OrderedBlockStackFrame):
            return False
        if block.frame_type != MantleStackFrameType.INTERRUPT:
            return False
        if block.skill_id != target_id:
            return False
        if block.previous_frame_type == MantleStackFrameType.INLINE_REFERENCE:
            return False
        under_block = skill_wrapper_below_call_chain(frames, index)
        if under_block is None:
            return False
        _wrapper_index, wrapper = under_block
        return wrapper.frame_type in (
            MantleStackFrameType.REGULAR,
            MantleStackFrameType.CALL,
        )

    def _wants_to_resume_value(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> Optional[bool]:
        """Return the explicit resume decision for a continue-interrupted frame."""
        memory = tracker_handle.memory
        resolved_skill_id, _ = memory.resolve_scope(frame)
        skill_id = (
            lifecycle_skill_id_for_frame(self._skill_catalog, frame)
            or resolved_skill_id
        )
        entry = memory.get(skill_id, WANTS_TO_RESUME_ENTRY)
        return entry.value if entry is not None else None

    def _abandon_caller_after_dismissed_call_interrupt(
        self,
        session: TrackerHandle,
        wrap_up_anchor: SkillStackFrame | OrderedBlockStackFrame,
    ) -> None:
        """Abandon the outer caller after declining a CALL digression.

        Used when interrupt dismiss left no same-family hybrid frames on top
        (e.g. ``[caller REGULAR | callee INTERRUPT(prev=CALL)]``). Cancels the
        owning parent, then wraps up with ``builtin_completed`` or re-offers
        continue if another ``INTERRUPT`` remains.
        """
        self._frame_ops.cancel_owning_parent_after_call_family_wipe(session)
        if session.stack.is_empty():
            self._activation.activate_builtin_completed_for(wrap_up_anchor, session)
            return

        new_top_after_caller = session.stack.top()
        if is_parked_frame(new_top_after_caller) and isinstance(
            new_top_after_caller,
            (SkillStackFrame, OrderedBlockStackFrame),
        ):
            self.offer_continue_interrupted(new_top_after_caller, session)


def _humanize_identifier(identifier: str) -> str:
    """Turn a skill id into a short user-facing label."""
    return identifier.replace("_", " ").strip().title()


def _normalize_task_display_name(name: str, skill_id: str) -> str:
    """Normalize a skill frontmatter ``name`` for user-facing resume prompts.

    Authors may set ``name`` to an internal id or PascalCase slug
    (``card_replace``, ``CardReplace``). When the value already contains
    spaces it is treated as natural language and returned unchanged.
    """
    label = name.strip()
    if not label:
        return label

    if " " in label:
        return label

    if label.replace("_", "").lower() == skill_id.replace("_", "").lower():
        if label.isupper():
            return label
        return _humanize_identifier(skill_id)

    # Insert spaces at PascalCase / camelCase boundaries
    # (e.g. CardReplace → Card Replace).
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", label)
    spaced = spaced.replace("_", " ").strip()
    if spaced.isupper():
        return spaced
    return spaced.title()
