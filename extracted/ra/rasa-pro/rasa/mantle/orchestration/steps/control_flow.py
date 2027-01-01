"""Step handlers for ``end``, ``route``, and ``set_memory`` steps."""

from __future__ import annotations

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.memory.manager import ProjectMemoryAlreadySetError
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.outcome import StepLoopSignal
from rasa.mantle.skills.steps import RouteStep, SetMemoryStep
from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()


class ControlFlowHandler:
    """Runs the ``end``, ``route``, and ``set_memory`` steps of one turn."""

    def __init__(
        self,
        *,
        step_navigator: StepNavigator,
        lifecycle: SkillLifecycle,
    ) -> None:
        self._step_navigator = step_navigator
        self._lifecycle = lifecycle

    def handle_end(self, tracker_handle: TrackerHandle) -> StepLoopSignal:
        """Complete the active skill on a :class:`EndStep`."""
        self._lifecycle.complete_skill(tracker_handle)
        return StepLoopSignal.CONTINUE

    def handle_route(
        self,
        step: RouteStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> StepLoopSignal:
        """Evaluate conditional branches and advance the step pointer.

        A ``RouteStep`` carries no user-visible behaviour — it exists to
        structure conditional routing in the target graph.
        """
        self._step_navigator.advance_or_complete(step.next, frame, tracker_handle)
        return StepLoopSignal.CONTINUE

    def handle_set_memory(
        self,
        step: SetMemoryStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> StepLoopSignal:
        """Apply memory-write events and advance the step pointer.

        Memory writes are applied *before* resolving the next step so that
        conditional ``next:`` branches that depend on the values written here
        see the updated state rather than stale ones. An unconfirmed
        ``ask_before_filling`` memory item stays hidden from those branches,
        the same way it is hidden from tool gates.

        Writes go through :class:`MemoryManager` (namespaced, schema-scoped).
        A :class:`MemoryWriteError` from an authored ``set_memory`` is a skill
        configuration error (writing an undeclared or otherwise unsettable
        entry) and is allowed to propagate rather than being silently
        swallowed. An already-set ``project.*`` field that is not
        ``mutable: true`` is expected after the first write: log
        (``mantle.skill_executor.set_memory.skipped_non_mutable_project_field``)
        and skip that key so the target can continue. Mutable project fields
        accept overwrites; ``writable_by`` violations still raise
        :class:`MemoryWriteError`.
        """
        memory = tracker_handle.memory
        skill_id, target_id = memory.resolve_scope(frame)
        for entry_name, value in step.set_memory.items():
            try:
                memory.set(skill_id, entry_name, value)
            except ProjectMemoryAlreadySetError:
                structlogger.warning(
                    "mantle.skill_executor.set_memory."
                    "skipped_non_mutable_project_field",
                    skill_id=skill_id,
                    target_id=target_id,
                    entry=entry_name,
                    skip_reason="project_not_mutable",
                )
        # Re-read frame after applying events: a new one may have been pushed.
        self._step_navigator.advance_or_complete(
            step.next, tracker_handle.active_frame or frame, tracker_handle
        )
        return StepLoopSignal.CONTINUE
