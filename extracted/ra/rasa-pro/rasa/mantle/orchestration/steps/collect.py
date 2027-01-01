"""Step handler for ``collect`` steps: skip, confirm, ask, or defer to the model."""

from __future__ import annotations

from typing import Any, Optional

import structlog

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.memory.field import MemoryEntry
from rasa.mantle.memory.manager import MemoryManager
from rasa.mantle.orchestration.executor_state import ExecutorTurnState
from rasa.mantle.orchestration.lifecycle.collect_ask_state import collect_position_of
from rasa.mantle.orchestration.lifecycle.collect_decisions import CollectStepAction
from rasa.mantle.orchestration.lifecycle.skill_lifecycle import SkillLifecycle
from rasa.mantle.orchestration.steps.navigation import StepNavigator
from rasa.mantle.orchestration.steps.outcome import StepLoopSignal, StepOutcome
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    ConfirmRephrase,
    ResolvedUtterance,
    ResponseMode,
    button_source_scope_fields,
)
from rasa.mantle.prompts.memory_lines import (
    PII_SET_PLACEHOLDER,
    skipped_collect_display_value,
)
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    resolved_memory_field_description,
)
from rasa.mantle.skills.stack_frame_helpers import target_id_for_frame
from rasa.mantle.skills.steps import CollectStep
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.turn_context import current_turn_context

structlogger = structlog.get_logger()


class CollectStepHandler:
    """Runs the ``collect`` steps of one turn."""

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        lifecycle: SkillLifecycle,
        turn_state: ExecutorTurnState,
        step_navigator: StepNavigator,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._lifecycle = lifecycle
        self._turn_state = turn_state
        self._step_navigator = step_navigator

    def handle_collect(
        self,
        step: CollectStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> StepOutcome:
        """Skip past a filled collect step or ask the question and pause.

        Outcomes:

        * Memory entry already filled (and ``ask_before_filling`` is off) →
          advance the step pointer and return ``CONTINUE`` so the loop
          processes the next step.
        * ``ask_before_filling`` on, user has replied since the ask, the memory
          value is set (including ``False`` for bool fields), and a ``MemorySet``
          for the field appears after the ask utterance
          (:meth:`SkillLifecycle.answer_recorded_since_question`) → advance and return
          ``CONTINUE``.
        * Advanced with a value earlier this turn and the field is empty again
          → emit the utterance and return ``WAIT``. The parked-ask and
          answered-but-unrecorded deferrals do not apply
          (:meth:`_consume_collect_ask`).
        * Otherwise → emit the configured utterance once per block activation
          (``WAIT``), then defer to the LLM on later turns in that activation
          so the reply is recorded via ``set_memory`` (``BREAK`` when the
          user has already replied but the answer has not yet been recorded
          after the ask). The ask search starts at the latest activation
          anchor for this skill and block (:func:`find_activation_index`).
          When that anchor is missing, the search starts at the beginning of
          the tracker. A requested re-ask emits the utterance again instead,
          including when ``ask_before_filling`` is set and the field is
          already filled. A correction rewind moves the search to just after
          that rewind, so the utterance is emitted again.

          If no utterance is configured the LLM asks naturally (``BREAK``).
        """
        action = self._lifecycle.collect_step_action(step, frame, tracker_handle)
        if action is CollectStepAction.DEFER_PARKED:
            self._release_parked_collect_deferral(frame, step)
        if (
            action is CollectStepAction.DEFER
            or action is CollectStepAction.DEFER_PARKED
        ):
            return StepLoopSignal.BREAK
        if action is CollectStepAction.SKIP_EXISTING_VALUE:
            memory = tracker_handle.memory
            skill_id, _target_id = memory.resolve_scope(frame)
            entry = memory.get(skill_id, step.collect)
            self._record_skipped_collect(memory, skill_id, step.collect, entry)
            self._consume_collect_ask(frame)
            self._step_navigator.advance_or_complete(step.next, frame, tracker_handle)
            return StepLoopSignal.CONTINUE
        if action is CollectStepAction.ADVANCE_ANSWERED:
            self._consume_collect_ask(frame)
            self._step_navigator.advance_or_complete(step.next, frame, tracker_handle)
            return StepLoopSignal.CONTINUE

        utterance = step.utterance
        if utterance is None:
            return StepLoopSignal.BREAK
        memory = tracker_handle.memory
        skill_id, _target_id = memory.resolve_scope(frame)
        entry = memory.get(skill_id, step.collect)
        memory_value = entry.value if entry is not None else None
        resolved = self._lifecycle.resolve_response_name(utterance, tracker_handle)
        if step.ask_before_filling and memory_value is not None:
            return self._abf_confirm_collect_response(
                step, entry, memory_value, resolved, utterance, tracker_handle
            )
        skill_id, target_id = tracker_handle.memory_scope()
        return AgentResponse(
            text=resolved.text,
            mode=ResponseMode.WAIT,
            response_name=utterance,
            rephrase=resolved.rephrase,
            buttons=resolved.buttons,
            button_source=resolved.button_source,
            variant_metadata=resolved.variant_metadata,
            custom=resolved.custom,
            **button_source_scope_fields(resolved.button_source, skill_id, target_id),
        )

    def _abf_confirm_collect_response(
        self,
        step: CollectStep,
        entry: Optional[MemoryEntry],
        memory_value: Any,
        resolved: ResolvedUtterance,
        utterance: str,
        tracker_handle: TrackerHandle,
    ) -> AgentResponse:
        """Emit a confirm-rephrase ask for a prefilled ask_before_filling collect.

        The value was prefilled (e.g. via ``set_memory``) but ``ask_before_filling``
        requires explicit user confirmation before the collect advances.
        """
        skill_id, target_id = tracker_handle.memory_scope()
        skill = self._skill_catalog.skill_by_id(skill_id)
        field_description = (
            resolved_memory_field_description(skill, step.collect)
            if skill is not None
            else None
        )
        confirm_value = (
            PII_SET_PLACEHOLDER
            if entry is not None and entry.field.pii
            else memory_value
        )
        return AgentResponse(
            text=resolved.text,
            mode=ResponseMode.WAIT,
            response_name=utterance,
            rephrase=ConfirmRephrase(
                field=step.collect,
                value=confirm_value,
                field_description=field_description,
            ),
            buttons=resolved.buttons,
            button_source=resolved.button_source,
            variant_metadata=resolved.variant_metadata,
            custom=resolved.custom,
            **button_source_scope_fields(resolved.button_source, skill_id, target_id),
        )

    def _record_skipped_collect(
        self,
        memory: MemoryManager,
        skill_id: str,
        entry_name: str,
        entry: Optional[MemoryEntry],
    ) -> None:
        """Stash a skip fact on the current turn for the mixed-control prompt."""
        if entry is None or entry.value is None:
            return
        try:
            turn = current_turn_context()
        except LookupError:
            return
        turn.record_skipped_collect(
            field_name=memory.resolve(skill_id, entry_name),
            display_value=skipped_collect_display_value(entry),
        )

    def _release_parked_collect_deferral(
        self, frame: OrderedBlockStackFrame, step: CollectStep
    ) -> None:
        """Release the parked marker once the step defers to the model."""
        self._turn_state.collect_ask.release_parked(collect_position_of(frame))
        structlogger.debug(
            "mantle.skill_executor.collect.deferred_to_llm_while_parked",
            target_id=target_id_for_frame(frame),
            step_id=frame.step_id,
            collect=step.collect,
        )

    def _consume_collect_ask(self, frame: OrderedBlockStackFrame) -> None:
        """Record that this collect advanced with a value, ending its ask.

        Both signals that route an empty collect to the LLM — the
        parked-at-turn-start marker and the answered-but-unrecorded check —
        describe an ask still waiting for its answer. Once that answer has been
        taken and the step left, a later lap of the same turn landing back here
        is a new question and asks again.
        """
        self._turn_state.collect_ask.consume(collect_position_of(frame))
