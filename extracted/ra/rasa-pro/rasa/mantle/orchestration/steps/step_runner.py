"""Step loop for one turn: advances deterministic steps until the LLM takes over."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.steps.collect import CollectStepHandler
from rasa.mantle.orchestration.steps.control_flow import ControlFlowHandler
from rasa.mantle.orchestration.steps.execute import ExecuteStepHandler
from rasa.mantle.orchestration.steps.link_and_call import LinkCallHandler
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.outcome import StepLoopSignal, StepOutcome
from rasa.mantle.orchestration.steps.utter_and_autonomous import (
    UtterAutonomousHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction import CorrectionExecutor
from rasa.mantle.orchestration.turn_result import AgentResponse, ResponseMode
from rasa.mantle.skills.stack_frame_helpers import catalog_step_id, target_id_for_frame
from rasa.mantle.skills.steps import (
    AutonomousStep,
    CallStep,
    CollectStep,
    EndStep,
    ExecuteStep,
    LinkStep,
    RouteStep,
    SetMemoryStep,
    UtterStep,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.flows.steps.constants import END_STEP

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class StepDeps:
    """Collaborators the step loop reads for one turn."""

    max_deterministic_steps: int
    lifecycle: SkillLifecycle
    step_navigator: StepNavigator
    pending_hold: PendingHold
    correction: CorrectionExecutor
    control_flow: ControlFlowHandler
    link_call: LinkCallHandler
    utter_autonomous: UtterAutonomousHandler
    execute: ExecuteStepHandler
    collect: CollectStepHandler


class StepRunner:
    """Runs deterministic steps for a turn and applies deferred step completion."""

    def __init__(self, deps: StepDeps) -> None:
        self._deps = deps

    def completing_delivered_step_ends_active_target(
        self, tracker_handle: TrackerHandle
    ) -> bool:
        """Return whether ``complete_delivered_step`` would pop the active target.

        Used to tell a mid-target canned line (more script remains in this target)
        from a terminal utter. A parent frame may still be underneath, so
        popping this target is not the same as ending the turn.
        """
        deps = self._deps
        frame = tracker_handle.active_frame
        if frame is None:
            return False
        step = deps.lifecycle.resolve_catalog_step(frame)
        if step is None:
            return False
        next_id = deps.step_navigator.resolve_next_skill(
            getattr(step, "next", None), tracker_handle
        )
        return (
            next_id is None or next_id == END_STEP or isinstance(frame, SkillStackFrame)
        )

    def complete_delivered_step(self, tracker_handle: TrackerHandle) -> ResponseMode:
        """Advance past the step whose response was just delivered.

        Counterpart of an :class:`AgentResponse` returned with
        ``completes_current_step=True``: :meth:`advance_steps` left the frame
        on the producing step so the orchestrator could deliver the message
        first; this applies the deferred advancement/completion and reports
        how the turn should proceed.

        Returns:
            ``WAIT`` when completing emptied the stack, and ``CONTINUE`` when
            more deterministic or LLM-owned work remains.
        """
        deps = self._deps
        frame = tracker_handle.active_frame
        if frame is None:
            return ResponseMode.WAIT
        step = deps.lifecycle.resolve_catalog_step(frame)
        if step is None:
            structlogger.warning(
                "mantle.skill_executor.complete_delivered_step.unknown_step",
                target_id=target_id_for_frame(frame),
                step_id=catalog_step_id(frame),
            )
            return ResponseMode.WAIT
        # Only response-producing steps defer (they all carry ``next``);
        # ``getattr`` keeps the union narrow-safe for step kinds without it.
        deps.step_navigator.advance_or_complete(
            getattr(step, "next", None), frame, tracker_handle
        )
        residual_step = deps.lifecycle.active_catalog_step(tracker_handle)
        if residual_step is None:
            return ResponseMode.WAIT
        return ResponseMode.CONTINUE

    async def advance_steps(
        self,
        tracker_handle: TrackerHandle,
        *,
        defer_listen: bool = False,
    ) -> Optional[AgentResponse]:
        """Advance deterministic steps before invoking the LLM.

        Iterates through the current target steps and hands each one to the
        handler that owns its type. The loop continues while handlers return
        :attr:`StepLoopSignal.CONTINUE` and stops when they return
        :attr:`StepLoopSignal.BREAK` or an :class:`AgentResponse`.

        Step types handled (see the handler modules under ``steps/`` for details):

        * :class:`EndStep` → complete the active skill.
        * :class:`RouteStep` → evaluate branches, advance.
        * :class:`SetMemoryStep` → write memory entries, advance.
        * :class:`LinkStep` → complete current, activate linked target.
        * :class:`CallStep` → push called target frame.
        * :class:`UtterStep` (``utter_*``) → emit utterance (``WAIT`` or
          ``CONTINUE`` depending on the residual top step).
        * :class:`UtterStep` (other) → break so the model can continue.
        * :class:`ExecuteStep` → dispatch an inline tool, or end the turn for
          ``listen`` and ``hangup``.
        * :class:`CollectStep` → skip when filled, else ask/break.
        * :class:`AutonomousStep` → advance when condition met, else break.

        Args:
            tracker_handle: Live tracker wrapper for the current turn.
            defer_listen: When ``True`` and ``execute_tool: listen`` is reached
                with settable fields available, return without running it.
                ``hangup`` always commits.

        Returns:
            An :class:`AgentResponse` when a pre-LLM utterance was produced,
            or ``None`` when the LLM should decide the next action.
        """
        deps = self._deps
        for _ in range(deps.max_deterministic_steps):
            deps.lifecycle.settle_ready_pending_consumer(tracker_handle)
            await deps.pending_hold.apply_promoted(tracker_handle)
            frame = tracker_handle.active_frame
            if frame is None:
                break

            if isinstance(
                frame,
                (SkillStackFrame, OrderedBlockStackFrame),
            ):
                deps.correction.clear_note_if_caught_up(tracker_handle, frame)
            else:
                break

            compiled_target_id = target_id_for_frame(frame)
            target = deps.lifecycle.resolve_activation_target(compiled_target_id)
            if target is None:
                structlogger.warning(
                    "mantle.skill_executor.advance_steps.unknown_target",
                    target_id=compiled_target_id,
                )
                break

            step = deps.lifecycle.resolve_catalog_step(frame)
            if step is None:
                structlogger.warning(
                    "mantle.skill_executor.advance_steps.unknown_step",
                    target_id=compiled_target_id,
                    step_id=catalog_step_id(frame),
                )
                break

            structlogger.debug(
                "mantle.skill_executor.advance_steps.step",
                target_id=compiled_target_id,
                step_id=catalog_step_id(frame),
                step_type=type(step).__name__,
            )

            outcome: StepOutcome
            if isinstance(step, EndStep):
                outcome = deps.control_flow.handle_end(tracker_handle)
            elif isinstance(step, AutonomousStep):
                outcome = deps.utter_autonomous.handle_autonomous(
                    step, frame, tracker_handle
                )
            elif isinstance(frame, SkillStackFrame):
                structlogger.warning(
                    "mantle.skill_executor.advance_steps.unhandled_skill_step_type",
                    step_type=type(step).__name__,
                )
                break
            elif isinstance(step, RouteStep):
                outcome = deps.control_flow.handle_route(step, frame, tracker_handle)
            elif isinstance(step, SetMemoryStep):
                outcome = deps.control_flow.handle_set_memory(
                    step, frame, tracker_handle
                )
            elif isinstance(step, LinkStep):
                outcome = deps.link_call.handle_link(step, tracker_handle)
            elif isinstance(step, CallStep):
                outcome = deps.link_call.handle_call(step, frame, tracker_handle)
            elif isinstance(step, UtterStep):
                outcome = deps.utter_autonomous.handle_utter(step, tracker_handle)
            elif isinstance(step, ExecuteStep):
                outcome = await deps.execute.handle_execute(
                    step,
                    frame,
                    tracker_handle,
                    defer_listen=defer_listen,
                )
            elif isinstance(step, CollectStep) and isinstance(
                frame, OrderedBlockStackFrame
            ):
                outcome = deps.collect.handle_collect(step, frame, tracker_handle)
            else:
                structlogger.warning(
                    "mantle.skill_executor.advance_steps.unhandled_step_type",
                    step_type=type(step).__name__,
                )
                break

            if isinstance(outcome, AgentResponse):
                return outcome
            if outcome == StepLoopSignal.BREAK:
                break
            # StepLoopSignal.CONTINUE → next iteration
        else:
            self._log_step_limit_reached(tracker_handle)

        return None

    def _log_step_limit_reached(self, tracker_handle: TrackerHandle) -> None:
        """Warn that the step budget ran out while the skill had not finished.

        An emptied stack means the chain finished on its last allowed step, so
        nothing was cut off and no warning is due. The next step is not
        evaluated, so this also warns when that step would have paused for the
        user anyway.
        """
        frame = tracker_handle.active_frame
        if not isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame)):
            return
        structlogger.warning(
            "mantle.skill_executor.advance_steps.step_limit_reached",
            target_id=target_id_for_frame(frame),
            step_id=catalog_step_id(frame),
            limit=self._deps.max_deterministic_steps,
        )
