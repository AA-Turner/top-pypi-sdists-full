"""Handle ``complete`` tool calls."""

from __future__ import annotations

from typing import Any, Mapping

from rasa.mantle.orchestration.dispatch_result import DispatchResult, dispatch_error
from rasa.mantle.orchestration.lifecycle.pending_hold import PendingHold
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.skill_completion import SkillCompletionGate
from rasa.mantle.orchestration.tool_calls.builtin.activate.dispatch_notes import (
    note_as_dispatch,
)
from rasa.mantle.state.tracker_handle import TrackerHandle


class CompleteHandler:
    """Dispatch ``complete`` tool calls to finish the active skill frame.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        completion_gate: SkillCompletionGate,
        lifecycle: SkillLifecycle,
        pending_hold: PendingHold,
    ) -> None:
        """Wire the handler to its collaborators."""
        self._completion_gate = completion_gate
        self._lifecycle = lifecycle
        self._pending_hold = pending_hold

    async def dispatch(
        self,
        tracker_handle: TrackerHandle,
        memory_values: Mapping[str, Any],
    ) -> DispatchResult:
        """Complete the active skill frame when the completion gate allows it.

        Returns an error ``DispatchResult`` if the gate refuses completion;
        otherwise completes the skill, promotes any pending-hold consumer, and
        returns the resulting dispatch note.
        """
        refuse = self._completion_gate.refuse_complete_tool(
            tracker_handle, memory_values
        )
        if refuse is not None:
            return dispatch_error(refuse)
        self._lifecycle.complete_skill(tracker_handle)
        await self._pending_hold.apply_promoted(tracker_handle)
        return note_as_dispatch(self._lifecycle.take_pending_hold_note())
