"""Handle ``cancel`` tool calls."""

from __future__ import annotations

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.orchestration.custom_tools.constraints import ToolConstraintsExecutor
from rasa.mantle.orchestration.dispatch_result import DispatchResult
from rasa.mantle.orchestration.lifecycle.pending_hold import dropped_waiting_skill_note
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.tool_calls.builtin.activate.dispatch_notes import (
    note_as_dispatch,
)
from rasa.mantle.skills.conditions import (
    RequiresConfirmation,
    is_confirmation_gate_active,
)
from rasa.mantle.skills.precondition_stack import (
    dropped_waiting_skill_ids,
    queued_consumer_skill_ids,
)
from rasa.mantle.state.tracker_handle import TrackerHandle


class CancelHandler:
    """Dispatch ``cancel`` tool calls to cancel or confirm-cancel the active skill.

    Built once in ``SkillExecutor.__init__`` with keyword-only collaborators.
    It has no back-reference to the executor.
    """

    def __init__(
        self,
        *,
        lifecycle: SkillLifecycle,
        tool_constraints: ToolConstraintsExecutor,
        cancel_skill_confirmation: RequiresConfirmation | None,
    ) -> None:
        """Wire the handler to its collaborators."""
        self._lifecycle = lifecycle
        self._tool_constraints = tool_constraints
        self._cancel_skill_confirmation = cancel_skill_confirmation

    def dispatch(self, tracker_handle: TrackerHandle) -> DispatchResult:
        """Cancel the active skill frame, pausing for confirmation when configured.

        A call with no active frame stays a no-op: the tool is not offered
        then, so the confirmation pause is skipped.
        """
        # Not offered without an active frame, but dispatch still runs a
        # call the model was not shown. Skip the pause so it stays a no-op.
        confirmation = self._cancel_skill_confirmation
        if (
            is_confirmation_gate_active(confirmation)
            and tracker_handle.active_frame is not None
            and confirmation is not None
        ):
            return note_as_dispatch(
                self._tool_constraints.run_cancel_skill(
                    confirmation=confirmation,
                    tracker_handle=tracker_handle,
                )
            )
        waiting = queued_consumer_skill_ids(tracker_handle.stack.frames)
        self._lifecycle.cancel_skill(tracker_handle)
        remaining = {
            frame.skill_id
            for frame in tracker_handle.stack.frames
            if isinstance(frame, (SkillStackFrame, OrderedBlockStackFrame))
        }
        return note_as_dispatch(
            dropped_waiting_skill_note(dropped_waiting_skill_ids(waiting, remaining))
        )
