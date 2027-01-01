"""Step handlers for ``execute`` steps: inline tool calls and turn-control tools."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Callable

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.llm.tool_names import (
    TOOL_HANGUP,
    TOOL_LISTEN,
    TURN_CONTROL_EXECUTE_TOOL_NAMES,
)
from rasa.mantle.orchestration.custom_tools.constraints import (
    ExecuteStepControl,
    ToolConstraintsExecutor,
)
from rasa.mantle.orchestration.custom_tools.invoker import ToolInvoker
from rasa.mantle.orchestration.executor_state import ExecutorTurnState
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.outcome import StepLoopSignal, StepOutcome
from rasa.mantle.orchestration.tool_calls.custom import CustomToolHandler
from rasa.mantle.orchestration.tool_calls.instructions import ToolInstructionRunner
from rasa.mantle.orchestration.turn_result import AgentResponse, ResponseMode
from rasa.mantle.skills.steps import ExecuteStep
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.tools.execute_only import execute_only_tool

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class ExecuteStepDeps:
    """Collaborators the execute step handlers read for one turn."""

    lifecycle: SkillLifecycle
    step_navigator: StepNavigator
    tool_constraints: ToolConstraintsExecutor
    custom_tool_handler: CustomToolHandler
    tool_invoker: ToolInvoker
    tool_instructions: ToolInstructionRunner
    turn_state: ExecutorTurnState
    tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]]


class ExecuteStepHandler:
    """Runs the ``execute`` steps of one turn."""

    def __init__(self, deps: ExecuteStepDeps) -> None:
        self._deps = deps

    async def handle_execute(
        self,
        step: ExecuteStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
        defer_listen: bool = False,
    ) -> StepOutcome:
        """Dispatch an inline tool call and advance past the execute step.

        ``tool_constraints`` (``requires`` / ``requires_confirmation``) apply here the
        same way as LLM tool dispatch. A ``requires_confirmation`` pause leaves the
        frame on this step, returns a WAIT ask, and stores pending state so
        ``resolve_tool_confirmation`` can run or cancel the tool and then advance.
        On a later turn, while that pending state remains for this step, return
        ``BREAK`` so the orchestrator reaches the LLM (which offers resolve)
        instead of re-entering the gate and ending the turn on an empty WAIT.

        A bundled execute-only tool such as ``record_handoff`` is resolved before
        the skill's own tools and runs without ``tool_constraints``; it cannot
        pause for confirmation.

        When the named tool is not registered (typo or MCP import did not bind),
        fail closed: stay on the step and return ``BREAK`` so the orchestrator
        reaches the LLM rather than skipping the step.

        ``listen`` and ``hangup`` are handled before that lookup. They end the
        turn instead of continuing into later steps or the model.

        Args:
            step: The execute step to run.
            frame: The frame currently on that step.
            tracker_handle: Live tracker wrapper for the current turn.
            defer_listen: When ``True``, hold ``listen`` while settable fields
                remain. ``hangup`` always runs.
        """
        deps = self._deps
        if step.execute_tool in TURN_CONTROL_EXECUTE_TOOL_NAMES:
            return await self._handle_turn_control(
                step,
                frame,
                tracker_handle,
                defer_listen=defer_listen,
            )
        # Resolve the tool-registry skill id via the same target-to-skill mapping
        # used for memory and the LLM schema, so the inline tool is found even
        # when the frame carries no skill_id (otherwise the tool is silently
        # dropped, leaving downstream templates un-rendered and collect steps
        # looping).
        active_skill_id, _ = tracker_handle.memory.resolve_scope(frame)
        tools_for_skill = deps.tool_funcs.get(active_skill_id, {})
        bundled_tool = execute_only_tool(step.execute_tool)
        tool_func = (
            bundled_tool
            if bundled_tool is not None
            else tools_for_skill.get(step.execute_tool)
        )

        if bundled_tool is not None or deps.custom_tool_handler.is_builder_defined_tool(
            active_skill_id, step.execute_tool
        ):
            gated_outcome = await deps.tool_constraints.dispatch_execute_step(
                step=step,
                tracker_handle=tracker_handle,
                active_skill_id=active_skill_id,
                tool_func=tool_func,
            )
            if gated_outcome is ExecuteStepControl.YIELD_TO_LLM:
                return StepLoopSignal.BREAK
            if gated_outcome is not None:
                return gated_outcome
        else:
            structlogger.warning(
                "mantle.skill_executor.advance_steps.execute_tool_missing",
                tool=step.execute_tool,
            )
            return StepLoopSignal.BREAK

        # Re-read frame after the tool call: the tool may have applied events.
        resumed = tracker_handle.active_frame or frame
        if isinstance(resumed, OrderedBlockStackFrame):
            deps.step_navigator.advance_or_complete(step.next, resumed, tracker_handle)
        if deps.tool_invoker.transfer_sent:
            return AgentResponse(text="", mode=ResponseMode.WAIT)
        # Must follow the advance: activating first would apply ``step.next``
        # to the newly pushed frame and strand this target on the execute step.
        deps.tool_instructions.run_pending(tracker_handle)
        return StepLoopSignal.CONTINUE

    async def _handle_turn_control(
        self,
        step: ExecuteStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
        *,
        defer_listen: bool,
    ) -> AgentResponse:
        """End the turn for an ordered-block ``listen`` or ``hangup`` step.

        ``listen`` with *defer_listen* and settable fields still open returns
        ``WAIT`` without advancing or recording, so the caller can write those
        fields and run the step again. ``hangup`` always advances: the call is
        ending, and holding it would add a model call on the way out.

        The tool event is recorded before the step advances. A terminal
        ``next`` pops the frame, and recording afterwards would stamp the
        parent skill, or none. An empty listen or hangup is stored as
        ``{name}: done``.

        Args:
            step: The execute step naming ``listen`` or ``hangup``.
            frame: The frame currently on that step.
            tracker_handle: Live tracker wrapper for the current turn.
            defer_listen: When ``True``, hold ``listen`` while settable fields
                remain.

        Returns:
            An empty ``WAIT`` response. ``hangup`` also sets the turn-local
            hangup request the processor turns into a channel hangup.
        """
        deps = self._deps
        if (
            step.execute_tool == TOOL_LISTEN
            and defer_listen
            and deps.lifecycle.settable_fields_for_turn(tracker_handle)[0]
        ):
            return AgentResponse(text="", mode=ResponseMode.WAIT)
        await deps.tool_constraints._record_execute_tool_event(
            tracker_handle,
            tool_name=step.execute_tool,
            arguments={},
            result=f"{step.execute_tool}: done",
        )
        deps.step_navigator.advance_or_complete(step.next, frame, tracker_handle)
        if step.execute_tool == TOOL_HANGUP:
            deps.turn_state.hangup_requested = True
        return AgentResponse(text="", mode=ResponseMode.WAIT)
