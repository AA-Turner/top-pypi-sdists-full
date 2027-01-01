"""Resolves activation targets and active catalog steps."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Optional,
)

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.orchestration.call_return import virtual_catalog_step
from rasa.mantle.orchestration.lifecycle.collect_ask_state import CollectStepPosition
from rasa.mantle.skills.catalog import (
    ResolvedActivationTarget,
    skill_has_prose,
    virtual_prose_step_for_skill,
)
from rasa.mantle.skills.stack_frame_helpers import target_id_for_frame
from rasa.mantle.skills.steps import (
    BaseStep,
    CollectStep,
)
from rasa.mantle.state.tracker_handle import TrackerHandle

if TYPE_CHECKING:
    from rasa.mantle.skills.catalog import SkillCatalog


class StepLookup:
    """Resolve activation targets and active catalog steps.

    Query-only collaborator that maps compiled target ids and stack frames
    back to catalog skills and steps.
    """

    def __init__(self, *, skill_catalog: SkillCatalog) -> None:
        self._skill_catalog = skill_catalog

    def resolve_activation_target(
        self, target_id: str
    ) -> Optional[ResolvedActivationTarget]:
        """Return the :class:`ResolvedActivationTarget` for *target_id*, or ``None``."""
        return self._skill_catalog.resolve_activation_target(target_id)

    def resolve_catalog_step(
        self,
        frame: SkillStackFrame | OrderedBlockStackFrame,
    ) -> Optional[BaseStep]:
        """Return the catalog step for *frame*, or a virtual parked cursor.

        Callers can park on ``END`` even when the ordered block omits an
        explicit end step. A ``call:`` parks on ``<call_id>::after_call``
        until the callee returns; that cursor is a virtual route. Skill
        frames have no persisted ``step_id``; the virtual prose step is
        synthesized from the skill (not stored in ``body``).
        """
        if isinstance(frame, SkillStackFrame):
            skill = self._skill_catalog.skill_by_id(frame.skill_id)
            if skill is None or not skill_has_prose(skill):
                return None
            return virtual_prose_step_for_skill(skill)

        step_id = frame.step_id
        block = self._skill_catalog.ordered_block_for_target_id(
            target_id_for_frame(frame)
        )
        if block is None:
            return None
        step = block.step_by_id(step_id)
        if step is not None:
            return step
        return virtual_catalog_step(block.step_by_id, step_id)

    def active_catalog_step(self, tracker_handle: TrackerHandle) -> Optional[BaseStep]:
        """Return the step object for the active frame, or ``None``."""
        frame = tracker_handle.active_frame
        if frame is None:
            return None
        return self.resolve_catalog_step(frame)

    def active_collect_step(
        self, tracker_handle: TrackerHandle
    ) -> Optional[CollectStep]:
        """The active frame's :class:`CollectStep`, or ``None``.

        Used by the orchestrator to expose the active collect field (and its
        setter tool or batch ``set_memory`` tool) to the LLM while the
        conversation is parked on a collect step.
        """
        step = self.active_catalog_step(tracker_handle)
        return step if isinstance(step, CollectStep) else None

    def collect_step_position(
        self, tracker_handle: TrackerHandle
    ) -> Optional[CollectStepPosition]:
        """Return ``(frame_id, step_id)`` when the active step is a collect step."""
        frame = tracker_handle.active_frame
        if (
            not isinstance(frame, OrderedBlockStackFrame)
            or self.active_collect_step(tracker_handle) is None
        ):
            return None
        return frame.frame_id, frame.step_id
