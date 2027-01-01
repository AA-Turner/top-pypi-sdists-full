"""Step handlers for ``utter`` and ``autonomous`` steps."""

from __future__ import annotations

from typing import Any, Callable, Dict

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.outcome import StepLoopSignal, StepOutcome
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    button_source_scope_fields,
)
from rasa.mantle.skills.conditions import ConditionEvaluationError, evaluate_expression
from rasa.mantle.skills.stack_frame_helpers import target_id_for_frame
from rasa.mantle.skills.steps import AutonomousStep, UtterStep
from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

_UTTER_PREFIX = "utter_"


class UtterAutonomousHandler:
    """Runs the ``utter`` and ``autonomous`` steps of one turn."""

    def __init__(
        self,
        *,
        lifecycle: SkillLifecycle,
        step_navigator: StepNavigator,
        current_memory_values: Callable[[TrackerHandle], Dict[str, Any]],
    ) -> None:
        self._lifecycle = lifecycle
        self._step_navigator = step_navigator
        self._current_memory_values = current_memory_values

    def handle_utter(
        self,
        step: UtterStep,
        tracker_handle: TrackerHandle,
    ) -> StepOutcome:
        """Emit a canned utterance or yield to the model.

        ``utter_*`` actions are resolved to text and returned as an
        :class:`AgentResponse` with ``completes_current_step=True``. The
        orchestrator delivers the message first, then
        :meth:`complete_delivered_step` decides ``WAIT`` vs ``CONTINUE`` from
        the residual stack.

        Any other action name breaks the loop so the model receives the step
        as context. Waiting and ending the conversation are ``execute_tool``
        steps.
        """
        if step.utter.startswith(_UTTER_PREFIX):
            # The step is deliberately NOT advanced here: the orchestrator
            # delivers the text first and then calls
            # :meth:`complete_delivered_step`, so completion events land
            # after the ``BotUttered`` on the tracker (authored order) and
            # ``{session.*}`` placeholders still resolve against the live
            # frame (completion pops it).
            resolved = self._lifecycle.resolve_response_name(step.utter, tracker_handle)
            skill_id, target_id = tracker_handle.memory_scope()
            return AgentResponse(
                text=resolved.text,
                response_name=step.utter,
                rephrase=resolved.rephrase,
                buttons=resolved.buttons,
                button_source=resolved.button_source,
                variant_metadata=resolved.variant_metadata,
                custom=resolved.custom,
                completes_current_step=True,
                **button_source_scope_fields(
                    resolved.button_source, skill_id, target_id
                ),
            )
        # Custom action_*: TODO action server dispatch; break for now.
        return StepLoopSignal.BREAK

    def handle_autonomous(
        self,
        step: AutonomousStep,
        frame: OrderedBlockStackFrame | SkillStackFrame,
        tracker_handle: TrackerHandle,
    ) -> StepLoopSignal:
        """Advance past an autonomous step when its condition is met; otherwise break.

        When ``complete_when`` is set and evaluates to ``True`` the step is
        treated as done and the next step is resolved deterministically.
        When the condition is absent or not yet met the LLM handles this step.
        """
        if self._autonomous_step_is_complete(step, tracker_handle):
            self._step_navigator.advance_or_complete(step.next, frame, tracker_handle)
            return StepLoopSignal.CONTINUE
        return StepLoopSignal.BREAK

    def _autonomous_step_is_complete(
        self, step: AutonomousStep, tracker_handle: TrackerHandle
    ) -> bool:
        """Whether *step* has a ``complete_when`` condition that already holds."""
        if not step.complete_when:
            return False
        memory_values = self._current_memory_values(tracker_handle)
        try:
            return bool(evaluate_expression(step.complete_when, memory_values))
        except ConditionEvaluationError as exc:
            frame = tracker_handle.active_frame
            skill_id = frame.skill_id if frame is not None else None
            step_id = step.id or (
                getattr(frame, "step_id", None) if frame is not None else None
            )
            target = target_id_for_frame(frame) if frame is not None else None
            structlogger.error(
                "mantle.skill_executor.autonomous_step.complete_when_failed",
                skill_id=skill_id,
                step_id=step_id,
                target_id=target,
                error=str(exc),
                complete_when=step.complete_when,
            )
            return False
