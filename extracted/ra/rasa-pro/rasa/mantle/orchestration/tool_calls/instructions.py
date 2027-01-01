"""Apply the ``ToolResult.next`` instructions queued by builder tools."""

from __future__ import annotations

from typing import Sequence

import structlog

from rasa.mantle.orchestration.custom_tools.invoker import (
    PendingInstruction,
    ToolInvoker,
)
from rasa.mantle.orchestration.executor_state import ExecutorTurnState
from rasa.mantle.orchestration.tool_calls.builtin.activate.handler import (
    ActivateHandler,
)
from rasa.mantle.state.pending_tool_confirmation import (
    DeferredInstruction,
    PendingToolConfirmation,
)
from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

# Bounds tool-driven handoffs per turn so tools that keep activating each other
# cannot loop the engine.
_MAX_TOOL_DRIVEN_ACTIVATIONS_PER_TURN = 10


class ToolInstructionRunner:
    """Queue and apply ``ToolResult.next`` instructions for the current turn.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        turn_state: ExecutorTurnState,
        tool_invoker: ToolInvoker,
        activate_handler: ActivateHandler,
    ) -> None:
        """Wire the runner to its collaborators."""
        self._turn_state = turn_state
        self._tool_invoker = tool_invoker
        self._activate_handler = activate_handler

    def run_pending(self, tracker_handle: TrackerHandle) -> None:
        """Apply queued ``ToolResult.next`` instructions in the order they were queued.

        Call once the producing tools' results are on the tracker (and, for an
        ``execute_tool`` step, after the step advanced). See :meth:`run` for the
        rules applied.

        Args:
            tracker_handle: Live tracker wrapper for the current turn.
        """
        self.run(self.take_pending(), tracker_handle)

    def take_pending(self) -> list[PendingInstruction]:
        """Remove and return the ``ToolResult.next`` instructions queued so far.

        The orchestrator takes them per tool call so a result hook that marks
        the call as failed can veto them before :meth:`run`.
        """
        return self._tool_invoker.drain_pending_instructions()

    def run(
        self,
        instructions: Sequence[PendingInstruction],
        tracker_handle: TrackerHandle,
    ) -> None:
        """Apply *instructions* in order once their producing tools are recorded.

        Each ``ActivateSkill`` goes through the same validation and activation
        as the LLM ``activate`` tool. Instructions that cannot be applied are
        logged and skipped. At most ``_MAX_TOOL_DRIVEN_ACTIVATIONS_PER_TURN``
        instructions run per turn; the rest are dropped with one error log.

        While a ``requires_confirmation`` ask is pending on the active frame
        the instructions are stored on that pending record instead of running:
        activating another skill would move the frame the pending state
        belongs to. They are re-queued once the user confirms or declines.

        Args:
            instructions: Queued instructions, oldest first.
            tracker_handle: Live tracker wrapper for the current turn.
        """
        if not instructions:
            return
        pending_confirmation = (
            tracker_handle.pending_tool_confirmation_for_active_frame()
        )
        if pending_confirmation is not None:
            self._defer_until_confirmation_resolved(
                instructions, pending_confirmation, tracker_handle
            )
            return
        pending = list(instructions)
        for index, item in enumerate(pending):
            if (
                self._turn_state.tool_driven_activation_count
                >= _MAX_TOOL_DRIVEN_ACTIVATIONS_PER_TURN
            ):
                self._log_cap_exceeded(
                    item.tool_name, dropped_count=len(pending) - index
                )
                return
            self._turn_state.tool_driven_activation_count += 1
            self._activate_handler.dispatch_skill_instruction(
                item.tool_name, item.instruction, tracker_handle
            )

    @staticmethod
    def _defer_until_confirmation_resolved(
        instructions: Sequence[PendingInstruction],
        pending_confirmation: PendingToolConfirmation,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Store *instructions* on the pending confirmation until it resolves."""
        deferred = [
            DeferredInstruction(tool_name=item.tool_name, instruction=item.instruction)
            for item in instructions
        ]
        tracker_handle.set_pending_tool_confirmation(
            pending_confirmation.model_copy(
                update={
                    "deferred_next": [*pending_confirmation.deferred_next, *deferred]
                }
            )
        )
        structlogger.info(
            "mantle.skill_executor.tool.next.deferred_pending_confirmation",
            tools=sorted({item.tool_name for item in instructions}),
            count=len(instructions),
            pending_tool=pending_confirmation.tool_name,
        )

    def _log_cap_exceeded(self, tool_name: str, dropped_count: int) -> None:
        """Log the per-turn instruction cap being hit, once per turn."""
        if self._turn_state.tool_driven_cap_logged:
            return
        self._turn_state.tool_driven_cap_logged = True
        structlogger.error(
            "mantle.skill_executor.tool.next.cap_exceeded",
            tool=tool_name,
            max_activations=_MAX_TOOL_DRIVEN_ACTIVATIONS_PER_TURN,
            dropped_count=dropped_count,
        )
