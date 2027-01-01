"""Run the one revision a ``set_memory`` call classified, then settle its other items.

The correction executor revises one earlier value and replays. This module owns
the call-level steps around that revision: the lookup it is matched against,
the no-op re-check after the rewind, and writing back same-value items the
rewind cleared.
"""

from __future__ import annotations

from contextlib import nullcontext
from typing import TYPE_CHECKING, Any, Dict, Sequence

from pydantic import BaseModel, ConfigDict

from rasa.mantle.memory.correctable import CorrectableMemoryItem
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.revision import (
    CorrectableLookup,
    RevisionPlan,
    correctable_item_for_argument,
)
from rasa.mantle.skills.stack_frame_helpers import stack_frame_by_id

if TYPE_CHECKING:
    from rasa.mantle.orchestration.tool_calls.builtin.correction.executor import (
        CorrectionExecutor,
        SettableFieldsForTurn,
    )
    from rasa.mantle.state.tracker_handle import TrackerHandle


class RevisionOutcome(BaseModel):
    """What the revision step adds to a ``set_memory`` call's per-argument results.

    *results* maps an argument name to its outcome: the revised item and any
    same-value item the rewind cleared and this call wrote back. *noops* holds
    the same-value items the rewind left in place. *any_field_written* is true
    when the revision or a write-back changed stored memory.
    """

    model_config = ConfigDict(frozen=True)

    results: Dict[str, str]
    any_field_written: bool
    noops: Dict[str, str]


class RevisionApplier:
    """Lookup, revision, and write-back for the single revision in one call."""

    def __init__(
        self,
        *,
        correction: CorrectionExecutor,
        settable_fields_for_turn: SettableFieldsForTurn,
    ) -> None:
        """Store the correction executor and the settable-field lookup for the turn."""
        self._correction = correction
        self._settable_fields_for_turn = settable_fields_for_turn

    def lookup(self, tracker_handle: TrackerHandle) -> CorrectableLookup:
        """Return the inputs a ``set_memory`` call matches its arguments against."""
        frame = tracker_handle.active_frame
        active_skill_id = None
        if frame is not None:
            active_skill_id, _target_id = tracker_handle.memory.resolve_scope(frame)
        return CorrectableLookup(
            active_skill_id=active_skill_id,
            unset_memory_item_names=set(
                self._settable_fields_for_turn(tracker_handle)[0]
            ),
            items=self._correction.find_correctable_memory_items(tracker_handle),
        )

    async def apply(
        self,
        plan: RevisionPlan,
        tool_args: Dict[str, Any],
        lookup: CorrectableLookup,
        tracker_handle: TrackerHandle,
    ) -> RevisionOutcome:
        """Apply the call's one revision, then settle the no-ops it may have cleared.

        With no revision in *plan*, the inputs come back unchanged and no frame
        moves.
        """
        results: Dict[str, str] = {}
        if not plan.applied:
            return RevisionOutcome(
                results=results, any_field_written=False, noops=dict(plan.noops)
            )

        field_name, item = plan.applied[0]
        outcome, any_field_written = await self._revise_item(
            item, tool_args[field_name], tracker_handle
        )
        results[field_name] = outcome
        # No-ops were classified before the rewind, so a cleared memory item
        # would still be reported as already set. Keep only the ones it left.
        kept_noops = self._reclassify_noops(plan.noops, tracker_handle, lookup)
        cleared_reaffirmations = [name for name in plan.noops if name not in kept_noops]
        # The rewind clears memory items downstream of the revised step,
        # including one this call only reaffirmed. Write that value back.
        if cleared_reaffirmations:
            restored, restored_written = await self._restore_cleared(
                tracker_handle,
                tool_args=tool_args,
                argument_names=cleared_reaffirmations,
                lookup=lookup,
            )
            results.update(restored)
            any_field_written = any_field_written or restored_written
        return RevisionOutcome(
            results=results, any_field_written=any_field_written, noops=kept_noops
        )

    async def _revise_item(
        self,
        item: CorrectableMemoryItem,
        value: Any,
        tracker_handle: TrackerHandle,
    ) -> tuple[str, bool]:
        """Revise one already-given value; return ``(outcome, stored_value_changed)``.

        The caller writes any unset memory items after this returns, so a rewind
        clear cannot drop them. A producer that rejects the value leaves the
        stored value in place and reports that nothing was written.
        """
        before = tracker_handle.get_slot(item.memory_key)
        outcome = await self._correction.revise(item, value, tracker_handle)
        return outcome, tracker_handle.get_slot(item.memory_key) != before

    def _reclassify_noops(
        self,
        noop_results: Dict[str, str],
        tracker_handle: TrackerHandle,
        lookup: CorrectableLookup,
    ) -> Dict[str, str]:
        """Keep the no-ops whose memory item still holds a value after the rewind.

        ``RevisionPlan`` (in ``set_memory.revision``) is built before the single
        correction runs. The rewind clears memory items
        downstream of the corrected step and never sets one to a new value. A
        no-op whose item is now empty was cleared, and the caller writes it back.
        One whose item still holds a value stays "already set", even when the
        re-entered skill can no longer read it.

        For example, the call revises ``reason`` and also sends
        ``shipping_type`` with the value already stored. When the rewind
        clears ``shipping_type`` — it is ask-before-filling, or it sits behind
        a branch on the corrected value — dropping its "already set" message
        lets the caller write the confirmed value back. An independent user
        collect is left in place and stays "already set".
        """
        kept: Dict[str, str] = {}
        for field_name, message in noop_results.items():
            item = correctable_item_for_argument(
                field_name,
                lookup.items,
                active_skill_id=lookup.active_skill_id,
                unset_memory_item_names=lookup.unset_memory_item_names,
            )
            if item is None:
                continue
            if tracker_handle.get_slot(item.memory_key) is not None:
                kept[field_name] = message
        return kept

    async def _restore_cleared(
        self,
        tracker_handle: TrackerHandle,
        *,
        tool_args: Dict[str, Any],
        argument_names: Sequence[str],
        lookup: CorrectableLookup,
    ) -> tuple[Dict[str, str], bool]:
        """Write back same-value memory items a rewind cleared.

        The match uses the items from before the rewind. Afterwards the memory
        item is empty, so it is no longer correctable, and the argument name is
        often the qualified memory key. Collect-owned values are written on the
        owning skill. Tool-produced values are restored by re-invoking the
        producer (see :meth:`CorrectionExecutor.restore_reaffirmed_field`).
        Writes are stamped with the frame that originally produced the value.
        """
        results: Dict[str, str] = {}
        any_written = False
        for field_name in argument_names:
            item = correctable_item_for_argument(
                field_name,
                lookup.items,
                active_skill_id=lookup.active_skill_id,
                unset_memory_item_names=lookup.unset_memory_item_names,
            )
            if item is None:
                continue
            write_frame = stack_frame_by_id(tracker_handle, item.frame_id)
            stamp = (
                tracker_handle.stamp_writes_for_frame(write_frame)
                if write_frame is not None
                else nullcontext()
            )
            with stamp:
                outcome, written = await self._correction.restore_reaffirmed_field(
                    item,
                    tool_args[field_name],
                    tracker_handle,
                )
            results[field_name] = outcome
            any_written = any_written or written
        return results, any_written
