"""Detect call/link callees stacked above a still-running caller.

Used by ``activate`` when the customer asks to return to a skill that is on
the stack under an unfinished ``call:`` or post-``call:``→``link:`` leftover.
The executor cancels only the frames this module names; digression
``INTERRUPT`` resume stays on the digression path.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from rasa.dialogue_understanding.stack.frames.dialogue_stack_frame import (
    DialogueStackFrame,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.orchestration.call_return import CALL_RETURN_SUFFIX
from rasa.mantle.orchestration.lifecycle.skill_digression import family_span_bounds
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.stack_frame_helpers import target_id_for_frame

UserStackFrame = SkillStackFrame | OrderedBlockStackFrame


@dataclass(frozen=True)
class CancelAboveCallerPlan:
    """Frames above a caller family that ``activate`` should abandon."""

    span_end: int
    frames_to_cancel: tuple[UserStackFrame, ...]


def plan_cancel_above_caller(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
    target_id: str,
) -> CancelAboveCallerPlan | None:
    """Return the cancel plan for *target_id*, or ``None`` when not applicable.

    Returns ``None`` for digression stacks (handled elsewhere), empty stacks,
    and unrelated ``REGULAR`` skills stacked without a call/link leftover.
    """
    span = _caller_span_under_callees(catalog, frames, target_id)
    if span is None:
        return None
    span_start, span_end = span
    if not _frames_above_are_abandonable_callee(catalog, frames, span_start, span_end):
        return None

    # Top-to-bottom so cancelled_events_for_frames keeps the active step_id
    # on SkillCancelled and nested callees cancel from the tip first.
    cancel_frames = tuple(
        frame
        for frame in reversed(frames[span_end:])
        if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
    )
    if not cancel_frames:
        return None
    return CancelAboveCallerPlan(span_end=span_end, frames_to_cancel=cancel_frames)


def _same_skill_caller_frame(frame: DialogueStackFrame, skill_id: str) -> bool:
    """Return whether *frame* is a live caller-side frame of *skill_id*.

    ``CALL`` frames of the same skill are re-entrant callees, not the caller
    span. ``INTERRUPT`` / ``PENDING`` are parked and never count as running.
    """
    if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
        return False
    if frame.skill_id != skill_id:
        return False
    return frame.frame_type not in (
        MantleStackFrameType.INTERRUPT,
        MantleStackFrameType.PENDING,
        MantleStackFrameType.CALL,
    )


def _caller_span_under_callees(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
    target_id: str,
) -> Optional[tuple[int, int]]:
    """Return ``[start, end)`` for a live caller under callees.

    ``PENDING`` precondition consumers are not running callers — activating
    them must not cancel their resolver ``CALL`` frame. Same-skill ``CALL``
    frames are callees (re-entrant) when a REGULAR/inline caller exists;
    activating that CALL target mid nested-call uses the CALL frame as the
    span tip instead.
    """
    owning = catalog.owning_skill_for_target_id(target_id)
    if owning is None:
        return None

    preferred_top: Optional[int] = None
    call_tops: list[int] = []
    # Guided call: keeps the callee block REGULAR under a same-skill CALL
    # skill frame. Those REGULAR frames belong to the re-entrant callee, not
    # the outer caller — stop advancing preferred_top once a CALL appears.
    seen_same_skill_call = False
    for index, frame in enumerate(frames):
        if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            continue
        if frame.skill_id != owning.id:
            continue
        if frame.frame_type in (
            MantleStackFrameType.INTERRUPT,
            MantleStackFrameType.PENDING,
        ):
            continue
        if frame.frame_type == MantleStackFrameType.CALL:
            call_tops.append(index)
            seen_same_skill_call = True
            continue
        if seen_same_skill_call:
            continue
        preferred_top = index

    def _span_ending_at(top: int) -> Optional[tuple[int, int]]:
        if top >= len(frames) - 1:
            return None
        span_start, _ = family_span_bounds(frames, top)
        # Contiguous same-skill caller frames above the digression helper's
        # span still belong to the caller (e.g. skill + block after
        # call:→link:). Do not walk into same-skill CALL callees.
        span_end = top + 1
        while span_end < len(frames) and _same_skill_caller_frame(
            frames[span_end], owning.id
        ):
            span_end += 1
        if span_end >= len(frames):
            return None
        return span_start, span_end

    def _span_matches_target(span: tuple[int, int]) -> bool:
        if target_id == owning.id:
            return True
        span_start, span_end = span
        return any(
            target_id_for_frame(frame) == target_id
            for frame in frames[span_start:span_end]
        )

    if preferred_top is not None:
        preferred_span = _span_ending_at(preferred_top)
        if preferred_span is not None and _span_matches_target(preferred_span):
            return preferred_span

    matching_call_tops = [
        index for index in call_tops if target_id_for_frame(frames[index]) == target_id
    ]
    if matching_call_tops:
        return _span_ending_at(matching_call_tops[-1])

    if preferred_top is None and call_tops:
        call_span = _span_ending_at(call_tops[-1])
        if call_span is not None and _span_matches_target(call_span):
            return call_span

    return None


def _is_call_leftover_frame(frame: DialogueStackFrame) -> bool:
    """Return whether *frame* belongs to a live ``call:`` leftover chain.

    Digression ``INTERRUPT`` is never a call leftover — even when
    ``previous_frame_type`` was ``CALL`` before the park.
    """
    if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
        return False
    if frame.frame_type == MantleStackFrameType.INTERRUPT:
        return False
    if frame.frame_type == MantleStackFrameType.CALL:
        return True
    # Parked block / inline of the callee (hybrid call), still part of the chain.
    return frame.previous_frame_type == MantleStackFrameType.CALL


def _has_contiguous_call_leftover_chain(
    above: Sequence[DialogueStackFrame],
) -> bool:
    """Return whether *above* starts with a contiguous call leftover chain.

    The first user frame must be ``CALL``. Further frames may stay in the
    chain while they are call leftovers (nested ``CALL``, or parked pieces of
    that call). An ``INTERRUPT`` above the live call (digression) means the
    call is not abandonable this way — refuse instead of cancelling the
    digression. An unrelated ``REGULAR`` before any ``CALL`` is not a
    leftover either.
    """
    started = False
    for frame in above:
        if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            continue
        if frame.frame_type == MantleStackFrameType.INTERRUPT:
            return False
        if not started:
            if frame.frame_type != MantleStackFrameType.CALL:
                return False
            started = True
            continue
        if not _is_call_leftover_frame(frame):
            # End of the call chain (e.g. REGULAR digression above the
            # callee). The unfinished call is still real.
            break
    return started


def _frames_above_are_abandonable_callee(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
    span_start: int,
    span_end: int,
) -> bool:
    """Return whether frames above the caller span are a call/link leftover."""
    above = frames[span_end:]
    if not above:
        return False

    if _has_contiguous_call_leftover_chain(above):
        return True

    # Post-call:→link: leftover: no CALL frame remains; caller is parked on the
    # post-call cursor and a different skill sits above. Mid-call digression
    # parks the callee as INTERRUPT(previous=CALL) — refuse that shape. A
    # link target parked by a later digression is INTERRUPT(previous=REGULAR)
    # and must still be cancellable with the digression.
    if any(
        isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
        and frame.frame_type == MantleStackFrameType.INTERRUPT
        and frame.previous_frame_type == MantleStackFrameType.CALL
        for frame in above
    ):
        return False

    if not _span_awaits_return_from_call(frames[span_start:span_end]):
        return False

    caller_skill_id = None
    for frame in frames[span_start:span_end]:
        if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            caller_skill_id = frame.skill_id
            break
    if caller_skill_id is None:
        return False
    return any(
        isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
        and frame.skill_id != caller_skill_id
        for frame in above
    )


def _span_awaits_return_from_call(span: Sequence[DialogueStackFrame]) -> bool:
    """Return whether *span* is parked on a synthetic post-``call:`` cursor.

    Only ``::after_call`` counts. Matching an authored ``CallStep.next`` (or
    ``END``) would also match a caller that already returned and is executing
    that step — activate must not cancel a live REGULAR delegation above it.
    """
    for frame in span:
        if not isinstance(frame, OrderedBlockStackFrame) or not frame.step_id:
            continue
        if frame.step_id.endswith(CALL_RETURN_SUFFIX):
            return True
    return False
