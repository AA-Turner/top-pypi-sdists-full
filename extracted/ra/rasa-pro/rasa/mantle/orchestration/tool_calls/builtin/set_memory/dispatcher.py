"""Write a batch ``set_memory`` call: at most one revision, then unset memory items.

The executor keeps the settable-field rules and the active frame. This class
owns the call's ordering: revision first, then eligibility re-read, then the
remaining writes.
"""

from __future__ import annotations

from contextlib import nullcontext
from typing import TYPE_CHECKING, Any, Callable, Dict, Mapping, Optional

import structlog

from rasa.mantle.memory.correctable import (
    CorrectableMemoryItem,
    correctable_set_memory_item_arguments,
)
from rasa.mantle.memory.manager import MemoryManager
from rasa.mantle.memory.validation_tools import (
    snapshot_accessible_memory,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.orchestration.dispatch_result import (
    DispatchResult,
    dispatch_error,
    dispatch_hint,
    dispatch_success,
)
from rasa.mantle.orchestration.lifecycle.stated_fields import ASK_BEFORE_QUESTION_REASON
from rasa.mantle.orchestration.settable_write import (
    CallToolFunc,
    write_settable_field,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction.discovery import (
    turn_write_boundary,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction.executor import (
    SettableFieldsForScope,
    SettableFieldsForTurn,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.outcomes import (
    already_set_outcome,
    failed_set_memory_outcome,
    field_written_this_turn,
    memory_entry_or_none,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.revision import (
    DEFERRED_REVISION_OUTCOME,
    CorrectableLookup,
    plan_set_memory_revisions,
    resolve_duplicate_set_memory_arguments,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.revision_applier import (
    RevisionApplier,
)
from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
from rasa.mantle.prompts.memory_lines import tool_result_value
from rasa.mantle.skills.stack_frame_helpers import stack_frame_by_id
from rasa.mantle.state.tracker_handle import TrackerHandle

if TYPE_CHECKING:
    from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
        UserFlowStackFrame,
    )
    from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
        OrderedBlockStackFrame,
        SkillStackFrame,
    )
    from rasa.mantle.orchestration.tool_calls.builtin.correction.executor import (
        CorrectionExecutor,
    )

structlogger = structlog.get_logger()


def _summarize_call(
    tool_args: Dict[str, Any],
    results: Dict[str, str],
    *,
    explained: bool,
    guidance: bool,
) -> DispatchResult:
    """Join per-argument results and set the status the history rule reads.

    A call that wrote and explained nothing is an error. Deferred, refused, or
    partially applied arguments are a hint. Anything else is a success.
    """
    summary = "; ".join(f"{name}: {results[name]}" for name in tool_args)
    if not explained:
        return dispatch_error(format_engine_refusal_as_json(summary))
    if guidance:
        return dispatch_hint(summary)
    return dispatch_success(summary)


class SetMemoryDispatcher:
    """Apply one batch ``set_memory`` call against the active turn's memory."""

    def __init__(
        self,
        *,
        correction: "CorrectionExecutor",
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        call_tool_func: CallToolFunc,
        verbatim_trigger_evaluator: VerbatimTriggerEvaluator,
        settable_fields_for_turn: SettableFieldsForTurn,
        settable_fields_for_scope: SettableFieldsForScope,
        ask_before_filling_field_at_step: Callable[[TrackerHandle], Optional[str]],
        blocked_memory_items: Callable[[TrackerHandle, str], frozenset[str]],
    ) -> None:
        """Store the correction executor and the lookups a batch call writes through."""
        self._correction = correction
        self._tool_funcs = tool_funcs
        self._call_tool_func = call_tool_func
        self._verbatim_trigger_evaluator = verbatim_trigger_evaluator
        self._settable_fields_for_turn = settable_fields_for_turn
        self._revision_applier = RevisionApplier(
            correction=correction, settable_fields_for_turn=settable_fields_for_turn
        )
        self._settable_fields_for_scope = settable_fields_for_scope
        self._ask_before_filling_field_at_step = ask_before_filling_field_at_step
        self._blocked_memory_items = blocked_memory_items

    async def dispatch(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: TrackerHandle,
    ) -> DispatchResult:
        """Handle a batch ``set_memory`` tool call.

        Writes each unset memory item the model provided that is settable this
        turn. Items outside that set are refused one by one, not for the whole
        call. Direct writes do not advance the step pointer; ``advance_steps``
        skips a filled collect step when it reaches it.

        At most one earlier value is revised per call, and that revision runs
        before the other writes. Each further changed earlier value is deferred
        to a later call, unless a rewind cleared its slot, in which case it is
        written as an unset item in this call. A same-value revision does not
        rewind. The item being asked right now is never a revision.

        Eligibility and the no-op set are read again after the revision, on the
        scope that was active when the call started. Revising a finished
        sub-skill re-enters it, but the caller's remaining writes, including an
        answer to its ``ask_before_filling`` question, stay in the caller's scope
        and keep the caller's provenance.

        Returns a :class:`DispatchResult` whose content is the semicolon-joined
        per-argument result for the LLM. A total no-op (every argument ineligible)
        is ``error``. Any deferred, refused, or partial argument is ``hint``.
        Only clean writes and same-value reaffirmations are ``success``. A
        revision the producer or validator rejects is a normal result, so the
        model can send another value.
        """
        frame = tracker_handle.active_frame
        if frame is None:
            return dispatch_error(
                format_engine_refusal_as_json(
                    "Cannot set memory items: no active skill."
                )
            )
        if not tool_args:
            return dispatch_error(
                format_engine_refusal_as_json("No memory items provided to set_memory.")
            )

        original_tool_args = tool_args
        # One snapshot for alias dedupe and revision classification: who's active,
        # what's still open to fill, what's allowed to revise.
        lookup = self._revision_applier.lookup(tracker_handle)
        # Dropped alias names are reported with the outcome of the name kept.
        conflict, tool_args, duplicate_aliases = resolve_duplicate_set_memory_arguments(
            tool_args, lookup
        )
        # Reject the whole call before any write: with two different values for one
        # item there is no safe value to keep, so partial application would guess.
        if conflict is not None:
            return dispatch_error(conflict)

        # Rewind has one anchor: the first change in argument order is applied,
        # the rest are deferred.
        plan = plan_set_memory_revisions(tool_args, lookup)
        noop_results = dict(plan.noops)
        # A same-value match or a deferred later revision is a tool result,
        # not an engine refusal: that refusal would say the call never ran.
        has_noop_match = bool(noop_results)
        revision_attempted = len(plan.applied) == 1
        extra_revisions_deferred = bool(plan.deferred)
        # Deferred revisions and refused/partial items stay in history as hints.
        has_guidance = extra_revisions_deferred

        memory = tracker_handle.memory
        skill_id, target_id = memory.resolve_scope(frame)
        memory_values_before = snapshot_accessible_memory(memory, skill_id)
        # Read before a re-entry moves the active step to the sub-skill.
        caller_overwrite_ok_field = self._ask_before_filling_field_at_step(
            tracker_handle
        )
        # Re-entry changes the active frame. The caller's question window was
        # decided before that move, so a later eligibility read must not treat
        # every ask_before_filling item of the caller as still blocked.
        caller_blocked = self._blocked_memory_items(tracker_handle, skill_id)

        results: Dict[str, str] = {
            field_name: DEFERRED_REVISION_OUTCOME for field_name, _item in plan.deferred
        }
        revision = await self._revision_applier.apply(
            plan, tool_args, lookup, tracker_handle
        )
        any_field_written = revision.any_field_written
        results.update(revision.results)
        results.update(revision.noops)
        if revision_attempted and not any_field_written:
            has_guidance = True
        settled = set(results)
        # Deferred memory items block the write loop; rewind may have cleared them.
        self._release_cleared_deferred_revisions(plan.deferred, settled, memory)
        if any(
            results.get(name) == DEFERRED_REVISION_OUTCOME for name, _ in plan.deferred
        ):
            has_guidance = True

        # Read after the correction above, not before: a rewind can clear a
        # memory item that was filled a moment ago, making it an ordinary unset
        # entry again this turn.
        (
            eligible,
            overwrite_ok_field,
            write_frame,
            blocked,
        ) = self._eligibility_after_revision(
            tracker_handle,
            frame,
            skill_id,
            target_id,
            caller_overwrite_ok_field,
            caller_blocked,
        )
        # A re-entry makes the revised sub-skill the active frame. Stamp the
        # caller's writes as the caller, or a later rewind of the sub-skill
        # would clear them and a rewind of the caller would keep them wrongly.
        # When the correction stays on the same frame, write_frame is None and
        # nullcontext() leaves the normal stamp, which is already the caller.
        provenance = (
            tracker_handle.stamp_writes_for_frame(write_frame)
            if write_frame is not None
            else nullcontext()
        )
        with provenance:
            (
                any_field_written,
                write_guidance,
            ) = await self._write_remaining_memory_items(
                tracker_handle=tracker_handle,
                memory=memory,
                skill_id=skill_id,
                tool_args=tool_args,
                results=results,
                settled=settled,
                eligible=eligible,
                overwrite_ok_field=overwrite_ok_field,
                blocked=blocked,
                any_field_written=any_field_written,
                lookup=lookup,
            )
        has_guidance = has_guidance or write_guidance

        if any_field_written:
            self._verbatim_trigger_evaluator.evaluate_when_triggers(
                skill_id,
                target_id,
                tracker_handle,
                memory_values_before=memory_values_before,
            )

        for primary, dupes in duplicate_aliases.items():
            message = results.get(primary)
            if message is None:
                continue
            for dupe in dupes:
                results[dupe] = message

        # A same-value match or an attempted or deferred revision is an explained
        # result, not a refusal that would say the call never ran.
        return _summarize_call(
            original_tool_args,
            results,
            explained=(
                any_field_written
                or has_noop_match
                or revision_attempted
                or extra_revisions_deferred
            ),
            guidance=has_guidance,
        )

    def _eligibility_after_revision(
        self,
        tracker_handle: TrackerHandle,
        frame: SkillStackFrame | OrderedBlockStackFrame | UserFlowStackFrame,
        skill_id: str,
        target_id: str,
        caller_overwrite_ok_field: Optional[str],
        caller_blocked: frozenset[str],
    ) -> tuple[
        set[str],
        Optional[str],
        Optional[SkillStackFrame | OrderedBlockStackFrame | UserFlowStackFrame],
        frozenset[str],
    ]:
        """Return the settable fields, the overwrite exception, and the write frame.

        A revision can re-enter a finished sub-skill and make it the active frame.
        Then eligibility is read for the caller's original scope, and the writes
        are stamped on the caller's frame. Otherwise the turn's own eligibility
        applies and no stamp frame is needed.
        """
        active_after = tracker_handle.active_frame
        if active_after is None or active_after.frame_id != frame.frame_id:
            eligible_fields, _descriptions = self._settable_fields_for_scope(
                tracker_handle,
                skill_id,
                target_id,
                overwrite_ok_field=caller_overwrite_ok_field,
                blocked=caller_blocked,
            )
            write_frame = stack_frame_by_id(tracker_handle, frame.frame_id) or frame
            return (
                set(eligible_fields),
                caller_overwrite_ok_field,
                write_frame,
                caller_blocked,
            )
        overwrite_ok_field = self._ask_before_filling_field_at_step(tracker_handle)
        blocked = self._blocked_memory_items(tracker_handle, skill_id)
        eligible_fields, _descriptions = self._settable_fields_for_turn(tracker_handle)
        return set(eligible_fields), overwrite_ok_field, None, blocked

    def _release_cleared_deferred_revisions(
        self,
        deferred_items: list[tuple[str, CorrectableMemoryItem]],
        settled: set[str],
        memory: MemoryManager,
    ) -> None:
        """Allow a second earlier-value argument to be written after a rewind.

        Each ``set_memory`` call revises at most one earlier value. Any other
        changed earlier values in the same call are deferred (the tool result
        asks for a follow-up call). Deferred names are in ``settled``, so
        :meth:`_write_remaining_memory_items` would not write them.

        The first revision can rewind the flow and clear memory items that were
        recorded later in the same skill. When a deferred memory item has no
        value after that rewind, the model's argument is a normal unset write,
        not another revision. This helper clears the deferred mark on
        those items only. If the memory item still has a value, the deferred
        outcome stays — only one revision runs.

        Args:
            deferred_items: Later revisions from the call, from
                :class:`~rasa.mantle.orchestration.tool_calls.builtin.set_memory.revision.RevisionPlan`.
            settled: Argument names already settled; released names are
                removed in place.
            memory: Live memory used to read whether each deferred item is set.
        """
        for field_name, item in deferred_items:
            entry = memory.get(item.skill_id, item.entry_name)
            if entry is not None and entry.value is not None:
                continue
            settled.discard(field_name)

    async def _write_remaining_memory_items(
        self,
        *,
        tracker_handle: TrackerHandle,
        memory: MemoryManager,
        skill_id: str,
        tool_args: Dict[str, Any],
        results: Dict[str, str],
        settled: set[str],
        eligible: set[str],
        overwrite_ok_field: Optional[str],
        blocked: frozenset[str],
        any_field_written: bool,
        lookup: CorrectableLookup,
    ) -> tuple[bool, bool]:
        """Write arguments not already settled by a correction or a no-op.

        Returns ``(any_field_written, has_guidance)``. Guidance means at least
        one argument was refused, deferred, or only partially applied.

        The turn boundary is read once here, after the rewind, and reused for
        every ineligible argument. *lookup* is the snapshot from the start of
        the call, which is the naming the model was shown.
        """
        boundary = turn_write_boundary(tracker_handle)
        has_guidance = False
        for field_name, value in tool_args.items():
            if field_name in settled:
                continue
            outcome, written = await self._apply_one_memory_item(
                tracker_handle=tracker_handle,
                memory=memory,
                skill_id=skill_id,
                field_name=field_name,
                value=value,
                eligible=eligible,
                overwrite_ok_field=overwrite_ok_field,
                blocked=blocked,
                lookup=lookup,
                boundary=boundary,
            )
            results[field_name] = outcome
            if written:
                any_field_written = True
            else:
                has_guidance = True
        return any_field_written, has_guidance

    async def _apply_one_memory_item(
        self,
        *,
        tracker_handle: TrackerHandle,
        memory: MemoryManager,
        skill_id: str,
        field_name: str,
        value: Any,
        eligible: set[str],
        overwrite_ok_field: Optional[str],
        blocked: frozenset[str],
        lookup: CorrectableLookup,
        boundary: tuple[dict[str, int], Optional[int]],
    ) -> tuple[str, bool]:
        """Write one ``set_memory`` argument; return ``(outcome, wrote)``."""
        if field_name not in eligible:
            if field_name in blocked:
                return f"not set: {ASK_BEFORE_QUESTION_REASON}", False
            return (
                self._ineligible_set_memory_outcome(
                    memory,
                    skill_id,
                    field_name,
                    tracker_handle=tracker_handle,
                    attempted_value=value,
                    lookup=lookup,
                    boundary=boundary,
                ),
                False,
            )

        if value is None:
            return f"not set: '{field_name}' requires a non-null value", False

        existing = memory_entry_or_none(memory, skill_id, field_name)
        if (
            existing is not None
            and existing.value is not None
            and field_name != overwrite_ok_field
        ):
            return (
                already_set_outcome(field_name, existing.value, pii=existing.field.pii),
                False,
            )

        write_result = await write_settable_field(
            tracker_handle,
            skill_id,
            field_name,
            value,
            self._tool_funcs,
            self._call_tool_func,
        )
        if write_result.ok:
            shown = tool_result_value(
                value, pii=existing is not None and existing.field.pii
            )
            return f"set to {shown}", True
        return failed_set_memory_outcome(field_name, write_result), False

    def _ineligible_set_memory_outcome(
        self,
        memory: MemoryManager,
        skill_id: str,
        field_name: str,
        *,
        tracker_handle: TrackerHandle,
        attempted_value: Any = None,
        lookup: CorrectableLookup,
        boundary: tuple[dict[str, int], Optional[int]],
    ) -> str:
        """Explain why a memory item was rejected as not settable this turn."""
        existing = memory_entry_or_none(memory, skill_id, field_name)
        if existing is not None and existing.value is not None:
            outcome = already_set_outcome(
                field_name,
                existing.value,
                attempted_value=attempted_value,
                written_this_turn=field_written_this_turn(
                    memory,
                    skill_id,
                    field_name,
                    tracker_handle,
                    boundary=boundary,
                ),
                pii=existing.field.pii,
            )
        else:
            offered = self._offered_set_memory_argument_for_entry(field_name, lookup)
            if offered is not None:
                outcome = (
                    f"not set: '{field_name}' is not settable under that name; "
                    f"use '{offered}'"
                )
            else:
                outcome = (
                    f"not set: '{field_name}' is not a settable memory "
                    "item for this skill right now"
                )
        structlogger.warning(
            "mantle.skill_executor.dispatch.set_memory.not_eligible",
            field_name=field_name,
        )
        return outcome

    def _offered_set_memory_argument_for_entry(
        self, entry_name: str, lookup: CorrectableLookup
    ) -> Optional[str]:
        """Return the schema argument name when *entry_name* alone is ambiguous."""
        named = correctable_set_memory_item_arguments(
            lookup.items, lookup.active_skill_id, lookup.unset_memory_item_names
        )
        for argument_name, item in named.items():
            if item.entry_name == entry_name and argument_name != entry_name:
                return argument_name
        return None
