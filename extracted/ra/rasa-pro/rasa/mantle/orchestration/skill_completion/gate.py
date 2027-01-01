"""Hard gate for the LLM ``complete`` tool.

Owns pending-confirmation / ordered-block refusals and skill-level
``complete_when`` condition checks. Internal ``_complete_skill`` /
ordered-block ``END`` paths do not use this gate.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    is_ordered_block_target_id,
)
from rasa.mantle.skills.conditions import (
    ConditionEvaluationError,
    evaluate_expression,
)
from rasa.mantle.skills.skill import ORDERED_BLOCK_TARGET_ID_SEPARATOR
from rasa.mantle.state.tracker_handle import TrackerHandle


class SkillCompletionGate:
    """Collaborator that refuses LLM ``complete`` when exit is not allowed."""

    def __init__(self, skill_catalog: SkillCatalog) -> None:
        self._skill_catalog = skill_catalog

    def refuse_complete_tool(
        self,
        tracker_handle: TrackerHandle,
        memory_values: Mapping[str, Any],
    ) -> Optional[str]:
        """Gate the LLM ``complete`` tool; return error JSON or ``None``.

        Does not run for block ``END`` / internal ``_complete_skill`` callers.
        """
        pending_error = self._refused_for_pending_confirmation(tracker_handle)
        if pending_error is not None:
            return format_engine_refusal_as_json(pending_error)

        block_error = self._refused_in_ordered_block(tracker_handle)
        if block_error is not None:
            return format_engine_refusal_as_json(block_error)

        unmet = self._unmet_complete_when_conditions(tracker_handle, memory_values)
        if unmet:
            return format_engine_refusal_as_json(
                format_complete_gate_error(unmet_conditions=unmet)
            )
        return None

    def _refused_for_pending_confirmation(
        self,
        tracker_handle: TrackerHandle,
    ) -> Optional[str]:
        """Refuse when the active frame still awaits tool confirmation."""
        pending = tracker_handle.pending_tool_confirmation_for_active_frame()
        if pending is None:
            return None
        return (
            "Cannot complete skill while tool confirmation is pending for "
            f"'{pending.tool_name}'. Call @tool.resolve_tool_confirmation first."
        )

    def _refused_in_ordered_block(
        self,
        tracker_handle: TrackerHandle,
    ) -> Optional[str]:
        """Refuse when the top frame is an ordered block of the active skill."""
        skill_id, target_id = tracker_handle.memory_scope()
        if not skill_id or not target_id:
            return None
        if not is_ordered_block_target_id(skill_id, target_id):
            return None
        prefix = f"{skill_id}{ORDERED_BLOCK_TARGET_ID_SEPARATOR}"
        block_id = (
            target_id[len(prefix) :] if target_id.startswith(prefix) else target_id
        )
        return f"Cannot complete skill while ordered block '{block_id}' is in progress."

    def _unmet_complete_when_conditions(
        self,
        tracker_handle: TrackerHandle,
        memory_values: Mapping[str, Any],
    ) -> list[str]:
        """Return the skill-level ``complete_when.condition`` when it is not true."""
        skill_id, _ = tracker_handle.memory_scope()
        if not skill_id:
            return []
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None or skill.complete_when is None:
            return []
        condition = skill.complete_when.condition
        if not condition:
            return []
        try:
            if evaluate_expression(condition, dict(memory_values)):
                return []
        except ConditionEvaluationError:
            pass
        return [condition]


def format_complete_gate_error(*, unmet_conditions: Sequence[str]) -> str:
    """Stable multi-line refuse message for unmet completion requirements."""
    lines = ["Cannot complete skill yet."]
    for condition in unmet_conditions:
        lines.append(f"- condition: {condition}")
    return "\n".join(lines)
