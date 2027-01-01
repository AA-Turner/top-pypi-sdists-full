"""Handle ``resolve_tool_confirmation`` tool calls."""

from __future__ import annotations

from typing import Any, Dict

from rasa.mantle.orchestration.custom_tools.constraints import ToolConstraintsExecutor
from rasa.mantle.state.tracker_handle import TrackerHandle


class ResolveToolConfirmationHandler:
    """Dispatch ``resolve_tool_confirmation`` to resume or cancel a paused tool.

    Built once in ``SkillExecutor.__init__`` with the shared tool-constraints
    collaborator. It has no back-reference to the executor.
    """

    def __init__(self, *, tool_constraints: ToolConstraintsExecutor) -> None:
        """Wire the handler to its collaborators."""
        self._tool_constraints = tool_constraints

    async def dispatch(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> str:
        """Resume or cancel the paused builder tool, then advance any execute pause."""
        return await self._tool_constraints.resolve_and_advance(
            tool_args, tracker_handle
        )
