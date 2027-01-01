"""Resolve compiled target and catalog step ids from Mantle path frames.

Stack frames store skill / block ids (and a step cursor on ordered blocks),
not compiled ``target_id``. Helpers here derive compiled target / catalog step
ids for callers that still need them (executor, prompts, provenance, correction),
and find the collect step the caller is answering.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.skills.catalog import (
    _SYNTHETIC_STEP_ID,
)
from rasa.mantle.skills.catalog import (
    target_id_for_frame as compiled_target_id_for_frame,
)
from rasa.mantle.skills.steps import CollectStep

if TYPE_CHECKING:
    from rasa.dialogue_understanding.stack.dialogue_stack import DialogueStack
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

SYNTHETIC_PROSE_STEP_ID = _SYNTHETIC_STEP_ID

MantlePathFrame = SkillStackFrame | OrderedBlockStackFrame


def target_id_for_frame(frame: MantlePathFrame) -> str:
    """Return the compiled target id currently executing *frame*."""
    return compiled_target_id_for_frame(frame)


def catalog_step_id(frame: MantlePathFrame) -> str:
    """Return the catalog step id currently executing *frame*.

    Skill frames persist no ``step_id``; prose always maps to
    :data:`SYNTHETIC_PROSE_STEP_ID`. Ordered-block frames use their stored
    cursor.
    """
    if isinstance(frame, SkillStackFrame):
        return SYNTHETIC_PROSE_STEP_ID
    return frame.step_id


def catalog_step_id_or_none(frame: Optional[MantlePathFrame]) -> Optional[str]:
    """Return :func:`catalog_step_id` for *frame*, or ``None`` if absent."""
    if frame is None:
        return None
    return catalog_step_id(frame)


__all__ = [
    "SYNTHETIC_PROSE_STEP_ID",
    "MantlePathFrame",
    "find_collect_step_being_answered",
    "catalog_step_id",
    "catalog_step_id_or_none",
    "stack_frame_by_id",
    "target_id_for_frame",
]


def stack_frame_by_id(
    tracker_handle: "TrackerHandle", frame_id: str
) -> Optional[SkillStackFrame | OrderedBlockStackFrame]:
    """Return the stack frame with *frame_id*, or ``None`` when it was popped."""
    for candidate in tracker_handle.stack.frames:
        if getattr(candidate, "frame_id", None) == frame_id:
            if isinstance(candidate, (SkillStackFrame, OrderedBlockStackFrame)):
                return candidate
    return None


def find_collect_step_being_answered(
    stack: "DialogueStack", skill_catalog: "SkillCatalog"
) -> Optional[CollectStep]:
    """Return the collect step the caller is answering, if any.

    That is the step of the ordered block on top of the stack, when it is a
    collect step.

    Args:
        stack: The conversation's dialogue stack.
        skill_catalog: Catalog that holds the compiled ordered blocks.

    Returns:
        The collect step waiting for an answer, or ``None`` when the current
        step is not a collect step.
    """
    frame = stack.top()
    if not isinstance(frame, OrderedBlockStackFrame):
        return None
    target_id = target_id_for_frame(frame)
    block = skill_catalog.ordered_block_for_target_id(target_id)
    if block is None:
        structlogger.warning(
            "mantle.stack_frame_helpers.ordered_block_missing",
            target_id=target_id,
            step_id=frame.step_id,
        )
        return None
    step = block.step_by_id(frame.step_id)
    return step if isinstance(step, CollectStep) else None
