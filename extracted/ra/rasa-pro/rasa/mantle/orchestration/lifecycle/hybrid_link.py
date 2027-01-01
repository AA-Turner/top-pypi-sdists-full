"""Stack shape for ending a hybrid skill after a cross-skill ``link:``.

A hybrid skill keeps its prose frame under its ordered blocks, and switching
blocks parks the previous one. A link to another skill ends the whole skill,
so every frame of that skill above its caller goes in one step: the linking
block completes, any other open block is cancelled, and the prose frame
completes. Frame lists in, frame lists and events out. Tracker mutation and
post-completion routing stay on ``SkillExecutor``.
"""

from __future__ import annotations

from typing import List, Optional, Sequence

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.dialogue_understanding.stack.frames.dialogue_stack_frame import (
    DialogueStackFrame,
)
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.skills.cancel_events import (
    authored_block_id_for_frame,
    cancelled_events_for_frames,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill_utils import owning_skill_id_for_frame
from rasa.mantle.skills.stack_frame_helpers import MantlePathFrame, catalog_step_id
from rasa.shared.core.events import Event, OrderedBlockCompleted, SkillCompleted

structlogger = structlog.get_logger()


class HybridLinkFinish(BaseModel):
    """Stack and events for ending a hybrid skill after a cross-skill link.

    Attributes:
        remaining_frames: Frames left once the skill is gone, bottom first.
        removed_frames: Frames of the skill that were removed, top first.
            Callers clear any pending confirmation these frames own.
        events: ``OrderedBlockCompleted`` for the linking block when it is an
            authored block, then ``OrderedBlockCancelled`` for each other open
            block, then ``SkillCompleted`` when a non-block frame of the skill
            was removed.
        routing_anchor: Non-block frame that finished, or the linking block
            when the run had none. Post-completion routing starts here.
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    remaining_frames: List[DialogueStackFrame]
    removed_frames: List[MantlePathFrame]
    events: List[Event]
    routing_anchor: MantlePathFrame


def finish_hybrid_link_source(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
    skill_id: str,
) -> Optional[HybridLinkFinish]:
    """Return the stack and events that end *skill_id* after its block linked away.

    The top frame is the linking block. Below it, the contiguous run of
    frames that belong to *skill_id* is removed too. The walk compares skill
    ids, not frame types, so a ``call:`` prose frame is part of that run and
    a caller of another skill stops it. Other blocks are cancelled. A
    non-block frame in the run is the prose frame and is completed, never
    cancelled.

    Args:
        catalog: Skill catalog used to resolve owning skills and block ids.
        frames: Current stack frames, bottom first. Not modified.
        skill_id: Hybrid skill that owned the linking block.

    Returns:
        The resulting stack and events, or ``None`` when the top frame is not
        a block. ``None`` is logged and leaves the stack to the caller.
    """
    remaining = list(frames)
    linking_block = _pop_linking_block(remaining)
    if linking_block is None:
        return None
    family = _pop_skill_run(catalog, remaining, skill_id)
    open_blocks = [
        frame
        for frame in family
        if authored_block_id_for_frame(catalog, frame) is not None
    ]
    prose_frames = [
        frame for frame in family if authored_block_id_for_frame(catalog, frame) is None
    ]
    events: List[Event] = [
        *_linking_block_completed(catalog, linking_block),
        *cancelled_events_for_frames(catalog, open_blocks),
    ]
    if prose_frames:
        events.append(SkillCompleted(skill_id=skill_id))
    return HybridLinkFinish(
        remaining_frames=remaining,
        removed_frames=[linking_block, *family],
        events=events,
        routing_anchor=prose_frames[-1] if prose_frames else linking_block,
    )


def _pop_linking_block(
    frames: List[DialogueStackFrame],
) -> Optional[OrderedBlockStackFrame]:
    """Pop the linking block off *frames*, or return ``None`` if the top is not one."""
    if not frames:
        structlogger.warning("mantle.hybrid_link.link_step.no_active_frame")
        return None
    top = frames[-1]
    if not isinstance(top, OrderedBlockStackFrame):
        structlogger.warning(
            "mantle.hybrid_link.link_step.non_block_frame",
            frame_type=type(top).__name__,
        )
        return None
    frames.pop()
    return top


def _pop_skill_run(
    catalog: SkillCatalog, frames: List[DialogueStackFrame], skill_id: str
) -> List[MantlePathFrame]:
    """Pop the top run of frames that belong to *skill_id*, top first."""
    run: List[MantlePathFrame] = []
    while frames:
        top = frames[-1]
        if not isinstance(top, (SkillStackFrame, OrderedBlockStackFrame)):
            break
        if owning_skill_id_for_frame(catalog, top) != skill_id:
            break
        run.append(top)
        frames.pop()
    return run


def _linking_block_completed(
    catalog: SkillCatalog, linking_block: OrderedBlockStackFrame
) -> List[Event]:
    """Return ``OrderedBlockCompleted`` for the linking block, if it is a block."""
    completed_skill_id = owning_skill_id_for_frame(catalog, linking_block)
    completed_block_id = authored_block_id_for_frame(catalog, linking_block)
    if completed_skill_id is None or completed_block_id is None:
        return []
    return [
        OrderedBlockCompleted(
            skill_id=completed_skill_id,
            block_id=completed_block_id,
            step_id=catalog_step_id(linking_block),
        )
    ]
