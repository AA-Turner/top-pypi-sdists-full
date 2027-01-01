"""Pure stack-shape helpers for skill preconditions.

Frame lists in, frame lists out. Tracker mutation and activation stay on
``SkillExecutor``.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import replace
from typing import Any, Optional, TypeGuard

from rasa.dialogue_understanding.stack.frames.dialogue_stack_frame import (
    DialogueStackFrame,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
    OrderedBlockStackFrame,
    SkillStackFrame,
)

_LIVE_RESOLVER_FRAME_TYPES = frozenset(
    {
        MantleStackFrameType.REGULAR,
        MantleStackFrameType.CALL,
    }
)


def live_resolver_family_len(
    frames: Sequence[DialogueStackFrame], resolver_skill_id: str
) -> int:
    """Count contiguous live frames of *resolver_skill_id* from the top."""
    count = 0
    for frame in reversed(frames):
        if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            break
        if frame.skill_id != resolver_skill_id:
            break
        if frame.frame_type not in _LIVE_RESOLVER_FRAME_TYPES:
            break
        count += 1
    return count


def split_live_resolver_family(
    frames: Sequence[DialogueStackFrame], resolver_skill_id: str
) -> tuple[list[DialogueStackFrame], list[DialogueStackFrame]]:
    """Split *frames* into ``(below, live resolver family from bottom to top)``."""
    family_len = live_resolver_family_len(frames, resolver_skill_id)
    frame_list = list(frames)
    if family_len == 0:
        return frame_list, []
    return frame_list[:-family_len], frame_list[-family_len:]


def promote_pending_consumer_frames(
    frames: Sequence[DialogueStackFrame], consumer_skill_id: str
) -> list[DialogueStackFrame]:
    """Turn PENDING frames of *consumer_skill_id* into their stored active type."""
    promoted: list[DialogueStackFrame] = []
    for frame in frames:
        if (
            isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
            and frame.skill_id == consumer_skill_id
            and frame.frame_type == MantleStackFrameType.PENDING
        ):
            promoted.append(
                replace(
                    frame,
                    frame_type=(
                        frame.previous_frame_type or MantleStackFrameType.REGULAR
                    ),
                    previous_frame_type=None,
                )
            )
        else:
            promoted.append(frame)
    return promoted


def get_pending_skill_hold(
    frames: Sequence[DialogueStackFrame], skill_id: str
) -> dict[str, Any] | None:
    """Return the hold on a pending *skill_id* frame, or ``None``."""
    for frame in frames:
        if (
            isinstance(frame, SkillStackFrame)
            and frame.skill_id == skill_id
            and frame.frame_type == MantleStackFrameType.PENDING
        ):
            return dict(frame.stated_fields or {})
    return None


def with_pending_skill_hold(
    frames: Sequence[DialogueStackFrame],
    skill_id: str,
    stated_fields: dict[str, Any] | None,
) -> list[DialogueStackFrame] | None:
    """Attach held stated_fields to *skill_id*'s pending frame.

    Returns ``None`` when that frame is not on the stack, so the caller does
    not emit a stack update that changes nothing.
    """
    updated: list[DialogueStackFrame] = []
    found = False
    for frame in frames:
        if (
            isinstance(frame, SkillStackFrame)
            and frame.skill_id == skill_id
            and frame.frame_type == MantleStackFrameType.PENDING
        ):
            updated.append(replace(frame, stated_fields=stated_fields or None))
            found = True
        else:
            updated.append(frame)
    if not found:
        return None
    return updated


def top_live_skill_frame(
    frames: Sequence[DialogueStackFrame],
) -> SkillStackFrame | None:
    """Return the skill wrapper of the top live span, if that skill is running.

    A blocks-only skill has its entry block on top, so the hold lives on the
    wrapper underneath, not on ``frames[-1]``.
    """
    if not frames:
        return None
    top = frames[-1]
    if not isinstance(top, (SkillStackFrame, OrderedBlockStackFrame)):
        return None
    if top.frame_type not in _LIVE_RESOLVER_FRAME_TYPES:
        return None
    family_len = live_resolver_family_len(frames, top.skill_id)
    if family_len == 0:
        return None
    wrapper = frames[-family_len]
    if isinstance(wrapper, SkillStackFrame) and wrapper.skill_id == top.skill_id:
        return wrapper
    return None


def clear_top_skill_hold(
    frames: Sequence[DialogueStackFrame],
) -> list[DialogueStackFrame] | None:
    """Drop a hold from the running skill's wrapper frame.

    Returns ``None`` when that wrapper has nothing to clear.
    """
    wrapper = top_live_skill_frame(frames)
    if wrapper is None:
        return None
    if not wrapper.stated_fields:
        return None
    family_len = live_resolver_family_len(frames, wrapper.skill_id)
    index = len(frames) - family_len
    return [
        *frames[:index],
        replace(wrapper, stated_fields=None),
        *frames[index + 1 :],
    ]


def is_pending_consumer_frame(
    frame: DialogueStackFrame,
) -> TypeGuard[SkillStackFrame | OrderedBlockStackFrame]:
    """Return whether *frame* is a skill or block frame parked as ``PENDING``."""
    return (
        isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
        and frame.frame_type == MantleStackFrameType.PENDING
    )


def queued_consumer_skill_ids(
    frames: Sequence[DialogueStackFrame],
) -> tuple[str, ...]:
    """Return the consumers queued directly under the top skill, bottom to top.

    Only the ``PENDING`` frames right below the top skill's live family count:
    those wait for the skill now running. A consumer behind a resolver that a
    digression has interrupted waits for that resolver, not for the digression
    on top, so it is not listed. A consumer parked with both its skill wrapper
    and a block frame is listed once.
    """
    if not frames:
        return ()
    top = frames[-1]
    if not isinstance(top, (SkillStackFrame, OrderedBlockStackFrame)):
        return ()
    family_len = live_resolver_family_len(frames, top.skill_id)
    if family_len == 0:
        return ()
    queued: list[str] = []
    for frame in reversed(frames[:-family_len]):
        if not is_pending_consumer_frame(frame):
            break
        if frame.skill_id not in queued:
            queued.insert(0, frame.skill_id)
    return tuple(queued)


def dropped_waiting_skill_ids(
    before: Sequence[str], after: Collection[str]
) -> tuple[str, ...]:
    """Return waiting skill ids that are gone from the stack after a cancel."""
    return tuple(skill_id for skill_id in before if skill_id not in after)


def drop_skill_frames(
    frames: Sequence[DialogueStackFrame], skill_id: str
) -> list[DialogueStackFrame]:
    """Return *frames* without any skill or ordered-block frame for *skill_id*."""
    return [
        frame
        for frame in frames
        if not (
            isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
            and frame.skill_id == skill_id
        )
    ]


def drop_top_pending_consumer(
    frames: Sequence[DialogueStackFrame],
) -> Optional[list[DialogueStackFrame]]:
    """Remove a top PENDING consumer, including its skill wrapper.

    Returns ``None`` when the top frame is not a pending consumer.
    """
    if not frames:
        return None
    new_frames = list(frames)
    top = new_frames[-1]
    if not isinstance(top, (SkillStackFrame, OrderedBlockStackFrame)):
        return None
    if top.frame_type != MantleStackFrameType.PENDING:
        return None
    if isinstance(top, OrderedBlockStackFrame):
        new_frames = [
            frame
            for frame in new_frames
            if not (
                isinstance(frame, SkillStackFrame) and frame.skill_id == top.skill_id
            )
        ]
    new_frames.pop()
    return new_frames
