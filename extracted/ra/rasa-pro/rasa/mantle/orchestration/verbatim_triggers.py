"""Verbatim trigger evaluator: queue fixed responses on tool and skill events.

Tool ``on_success`` / ``on_failure`` fire once a builder tool's result hooks have
run, so a hook that changes ``is_error`` decides which one fires; skill ``utter:``
entries fire on ``on: activate`` and on a ``when:`` condition expression. Queued
responses are emitted by the orchestrator in the same LLM turn
(``ResponseMode.CONTINUE``) before the next iteration.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, List, Optional

import structlog

from rasa.mantle.content.responses import has_deliverable_body
from rasa.mantle.orchestration.custom_tools.payload import (
    error_from_tool_payload,
)
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    ResolveUtteranceFunc,
    ResponseMode,
    button_source_scope_fields,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.conditions import (
    Condition,
    ConditionEvaluationError,
    GatedTool,
    evaluate_expression,
)

if TYPE_CHECKING:
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class _HeldToolOutcome:
    """A builder tool's outcome waiting for result hooks to settle ``is_error``."""

    tool_name: str
    raw_is_error: bool
    tool_gate: Optional[GatedTool]
    tracker_handle: TrackerHandle
    when_scope: Optional[tuple[str, str]]
    memory_values_before: dict[str, Any]


class VerbatimTriggerEvaluator:
    """Queue verbatim responses for tool outcomes and skill utter triggers."""

    def __init__(
        self,
        skill_catalog: SkillCatalog,
        resolve_utterance: ResolveUtteranceFunc,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._resolve_utterance = resolve_utterance
        self._responses_this_turn: List[AgentResponse] = []
        self._held_tool_outcome: Optional[_HeldToolOutcome] = None

    def begin_user_turn(self) -> None:
        """Reset per-turn verbatim state at the start of a user turn."""
        self._responses_this_turn = []
        self._held_tool_outcome = None

    def consume_responses(self) -> List[AgentResponse]:
        """Return and clear verbatim responses queued during the turn.

        An outcome still held is settled from the raw result first, so a path
        that never runs result hooks still gets its response.
        """
        self.settle_held_tool_outcome()
        responses = self._responses_this_turn
        self._responses_this_turn = []
        return responses

    def hold_tool_outcome(
        self,
        *,
        tool_name: str,
        raw_result: str | None,
        tracker_handle: TrackerHandle,
        when_scope: Optional[tuple[str, str]],
        memory_values_before: dict[str, Any],
    ) -> None:
        """Hold *tool_name*'s outcome until its result hooks have run.

        Result hooks can change ``is_error``, so the ``on_success`` /
        ``on_failure`` response is only chosen in :meth:`finish_tool_outcome`.
        Only one outcome is held at a time; an earlier unfinished one is
        settled from its raw result first.

        Args:
            tool_name: Builder tool that just ran.
            raw_result: Raw tool result payload, before any result hook.
            tracker_handle: Tracker handle for the running turn.
            when_scope: ``(skill_id, target_id)`` whose ``when:`` triggers are
                evaluated after the outcome response, or ``None`` when no frame
                is active.
            memory_values_before: Memory snapshot taken before the tool ran.
        """
        self.settle_held_tool_outcome()
        self._held_tool_outcome = self._held_outcome_for(
            tool_name=tool_name,
            raw_result=raw_result,
            tracker_handle=tracker_handle,
            when_scope=when_scope,
            memory_values_before=memory_values_before,
        )

    def finish_tool_outcome(self, tool_name: str, *, is_error: bool) -> None:
        """Queue the held outcome's response for the final post-hook *is_error*.

        The ``when:`` triggers follow the outcome response. A no-op when
        nothing is held for *tool_name*, e.g. for a confirmation pause record.
        """
        held = self._held_tool_outcome
        if held is None or held.tool_name != tool_name:
            return
        self._finish(held, is_error=is_error)

    def settle_held_tool_outcome(self) -> None:
        """Finish a still-held outcome with its raw ``is_error``."""
        held = self._held_tool_outcome
        if held is not None:
            self._finish(held, is_error=held.raw_is_error)

    def queue_tool_outcome(
        self,
        *,
        tool_name: str,
        raw_result: str | None,
        tracker_handle: TrackerHandle,
    ) -> None:
        """Queue ``on_success`` / ``on_failure`` from the raw result at once.

        For callers without result hooks. Does not evaluate ``when:`` triggers.
        """
        held = self._held_outcome_for(
            tool_name=tool_name,
            raw_result=raw_result,
            tracker_handle=tracker_handle,
            when_scope=None,
            memory_values_before={},
        )
        self._queue_outcome_response(held, is_error=held.raw_is_error)

    def queue_activate_triggers(
        self, skill_id: str, tracker_handle: TrackerHandle
    ) -> None:
        """Queue skill ``utter:`` entries with ``on: activate`` for *skill_id*."""
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None:
            return

        frame = tracker_handle.active_frame
        if frame is None:
            return

        frame_id = frame.frame_id
        for trigger in skill.verbatim_triggers:
            if not trigger.on_activate:
                continue
            if tracker_handle.activate_trigger_already_fired(
                frame_id, trigger.response_name
            ):
                continue
            self._queue_response(
                response_name=trigger.response_name,
                tracker_handle=tracker_handle,
                source="activate",
                skill_id=skill_id,
            )
            tracker_handle.mark_activate_trigger_fired(frame_id, trigger.response_name)

    def evaluate_when_triggers(
        self,
        skill_id: str,
        target_id: str,
        tracker_handle: TrackerHandle,
        *,
        memory_values_before: dict[str, Any] | None = None,
    ) -> None:
        """Queue skill ``utter:`` entries whose ``when:`` condition first matches."""
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None:
            return

        frame = tracker_handle.active_frame
        if frame is None:
            return

        frame_id = frame.frame_id
        memory_values = tracker_handle.memory.condition_values(skill_id)

        for trigger in skill.verbatim_triggers:
            when = trigger.when_condition
            if when is None:
                continue

            matches_now = self._when_condition_matches(
                when, memory_values, skill_id, trigger.response_name
            )
            if memory_values_before is not None:
                matched_before = self._when_condition_matches(
                    when, memory_values_before, skill_id, trigger.response_name
                )
            else:
                matched_before = tracker_handle.when_trigger_matched_before(
                    frame_id, trigger.response_name
                )

            if matches_now and not matched_before:
                self._queue_response(
                    response_name=trigger.response_name,
                    tracker_handle=tracker_handle,
                    source="when",
                    skill_id=skill_id,
                    target_id=target_id,
                )

            tracker_handle.record_when_trigger_match(
                frame_id, trigger.response_name, matches_now
            )

    def _when_condition_matches(
        self,
        condition: Condition,
        memory_values: dict[str, Any],
        skill_id: str,
        response_name: str,
    ) -> bool:
        """Evaluate a ``when:`` condition, treating an unevaluable one as no match.

        Train-time validation rejects unparseable conditions, so this guards the
        runtime-only cases (e.g. ordering operators on incompatible value types).
        Fails closed: an utter that cannot be evaluated is not emitted.
        """
        try:
            return bool(evaluate_expression(condition, memory_values))
        except ConditionEvaluationError:
            structlogger.warning(
                "mantle.verbatim_trigger.when_eval_error",
                skill_id=skill_id,
                response_name=response_name,
            )
            return False

    def _held_outcome_for(
        self,
        *,
        tool_name: str,
        raw_result: str | None,
        tracker_handle: TrackerHandle,
        when_scope: Optional[tuple[str, str]],
        memory_values_before: dict[str, Any],
    ) -> _HeldToolOutcome:
        """Build the outcome for *tool_name*, resolving its gate now."""
        raw_is_error, _ = error_from_tool_payload(raw_result)
        return _HeldToolOutcome(
            tool_name=tool_name,
            raw_is_error=raw_is_error,
            tool_gate=self._tool_gate_for(tool_name, tracker_handle),
            tracker_handle=tracker_handle,
            when_scope=when_scope,
            memory_values_before=memory_values_before,
        )

    def _finish(self, held: _HeldToolOutcome, *, is_error: bool) -> None:
        """Queue the outcome response, then the ``when:`` triggers it enables."""
        self._held_tool_outcome = None
        self._queue_outcome_response(held, is_error=is_error)
        if held.when_scope is None:
            return

        skill_id, target_id = held.when_scope
        self.evaluate_when_triggers(
            skill_id,
            target_id,
            held.tracker_handle,
            memory_values_before=held.memory_values_before,
        )

    def _queue_outcome_response(
        self, held: _HeldToolOutcome, *, is_error: bool
    ) -> None:
        """Queue the gate's ``on_failure`` or ``on_success`` response for *is_error*.

        Logs when *is_error* differs from the raw result's flag, i.e. when a
        result hook changed the outcome. Does nothing without a gate or a
        response name for that outcome.
        """
        tool_gate = held.tool_gate
        if tool_gate is None:
            return

        if is_error != held.raw_is_error:
            structlogger.info(
                "mantle.tool_outcome.result_hook_override",
                tool_name=held.tool_name,
                raw_is_error=held.raw_is_error,
                is_error=is_error,
            )

        response_name = tool_gate.on_failure if is_error else tool_gate.on_success
        if not response_name:
            return

        self._queue_response(
            response_name=response_name,
            tracker_handle=held.tracker_handle,
            source="tool_outcome",
            tool_name=held.tool_name,
            is_error=is_error,
        )

    def _queue_response(
        self,
        *,
        response_name: str,
        tracker_handle: TrackerHandle,
        source: str,
        tool_name: str | None = None,
        is_error: bool | None = None,
        skill_id: str | None = None,
        target_id: str | None = None,
    ) -> None:
        """Resolve *response_name* and append it to the per-turn queue."""
        resolved = self._resolve_utterance(response_name, tracker_handle)
        if not has_deliverable_body(resolved.text, resolved.custom):
            if source == "tool_outcome":
                structlogger.warning(
                    "mantle.tool_outcome.empty_resolved_utter",
                    tool_name=tool_name,
                    response_name=response_name,
                )
            else:
                structlogger.warning(
                    "mantle.verbatim_trigger.empty",
                    response_name=response_name,
                    source=source,
                )
            return

        if source == "tool_outcome":
            structlogger.info(
                "mantle.tool_outcome.queued",
                tool_name=tool_name,
                response_name=response_name,
                is_error=is_error,
            )
        elif source == "activate":
            structlogger.info(
                "mantle.verbatim_trigger.activate_queued",
                skill_id=skill_id,
                response_name=response_name,
            )
        elif source == "when":
            structlogger.info(
                "mantle.verbatim_trigger.when_queued",
                skill_id=skill_id,
                response_name=response_name,
            )

        scoped_skill, scoped_target = tracker_handle.memory_scope()
        producing_skill = skill_id or scoped_skill
        producing_target = target_id or scoped_target
        self._responses_this_turn.append(
            AgentResponse(
                text=resolved.text,
                mode=ResponseMode.CONTINUE,
                rephrase=resolved.rephrase,
                response_name=response_name,
                buttons=resolved.buttons,
                button_source=resolved.button_source,
                variant_metadata=resolved.variant_metadata,
                custom=resolved.custom,
                **button_source_scope_fields(
                    resolved.button_source,
                    producing_skill,
                    producing_target,
                ),
            )
        )

    def _tool_gate_for(
        self, tool_name: str, tracker_handle: TrackerHandle
    ) -> Optional[GatedTool]:
        """Return the gate whose outcome utters apply to *tool_name*.

        Uses :meth:`SkillCatalog.effective_tool_gate` so a tool run from an
        ordered-block ``execute_tool`` step still resolves the skill-level
        ``on_success`` / ``on_failure`` names — target-scoped gates alone are
        empty for a non-routable sub-block.
        """
        skill_id, target_id = tracker_handle.memory_scope()
        active_target_id = tracker_handle.active_target_id or target_id or ""
        return self._skill_catalog.effective_tool_gate(
            skill_id, active_target_id, tool_name
        )
