"""Leaving the active skill when ``activate`` targets a non-``referenced_skills`` child.

Default: park it as a digression (``INTERRUPT``); when the other skill ends, offer
resume via ``builtin_continue_interrupted``.

**Same user turn** — active skill started after the latest ``UserUttered``
(``activate(A)`` then ``activate(B)`` on one customer message):

* No ``complete_when`` and no progress this run → complete A, start B.
* No ``complete_when`` but progress (memory or block entered) → digression.
* Unmet ``complete_when`` → keep A on the stack; return to A when B ends (no
  continue prompt).

**Earlier user turn** — active skill was running before the latest message:

* No ``complete_when``, nothing recorded this run → complete A, start B.
* No ``complete_when`` with progress, or unmet ``complete_when`` → digression.

**Always digress** (same-turn rules do not apply): ``call:`` frame on top, ordered
block on top, default skill, engine-managed skill.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import Enum
from typing import Any, Optional

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
)
from rasa.mantle.skills.skill import Skill
from rasa.shared.core.events import SkillActivated, UserUttered

_CALL_FRAME_VALUE = MantleStackFrameType.CALL.value


class ActivateLeavePolicy(str, Enum):
    """How to treat the active skill when ``activate`` targets another skill."""

    INTERRUPT = "interrupt"
    KEEP_REGULAR = "keep_regular"
    COMPLETE_THEN_START = "complete_then_start"


def skill_started_after_latest_user_message(
    events: Sequence[Any],
    skill_id: str,
) -> bool:
    """Return whether *skill_id* was activated after the latest user message.

    Both skills run under one customer message. If the skill was already
    active before that message, activating another skill is a digression.
    ``SkillResumed`` in the same turn is not treated like a new activation.
    """
    for event in reversed(events):
        if isinstance(event, UserUttered):
            return False
        if isinstance(event, SkillActivated) and event.skill_id == skill_id:
            return True
    return False


def resolve_activate_leave_policy(
    *,
    active_skill: Optional[Skill],
    events: Sequence[Any],
    active_frame_type: Any = None,
    active_is_ordered_block: bool = False,
    active_has_progress: bool = False,
) -> ActivateLeavePolicy:
    """Choose how to treat *active_skill* when activating another skill.

    Call only when ``activate`` would park the parent as a digression (not a
    declared reference). Defaults, engine-managed skills, ``CALL`` frames, and
    active ordered blocks always digress.
    """
    frame_type_value = getattr(active_frame_type, "value", active_frame_type)
    if frame_type_value == _CALL_FRAME_VALUE or active_is_ordered_block:
        return ActivateLeavePolicy.INTERRUPT
    if active_skill is None or active_skill.is_default or active_skill.engine_managed:
        return ActivateLeavePolicy.INTERRUPT
    if active_skill.complete_when is None:
        if active_has_progress:
            return ActivateLeavePolicy.INTERRUPT
        return ActivateLeavePolicy.COMPLETE_THEN_START
    if skill_started_after_latest_user_message(events, active_skill.id):
        return ActivateLeavePolicy.KEEP_REGULAR
    return ActivateLeavePolicy.INTERRUPT
