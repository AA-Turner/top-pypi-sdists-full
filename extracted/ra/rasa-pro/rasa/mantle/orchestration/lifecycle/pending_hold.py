"""Hold stated values on a parked skill until that skill is active.

Stack updates for the hold live here. Starting the skill, and writing the
values once it is active, stay on ``SkillExecutor`` and are injected.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Protocol

from rasa.dialogue_understanding.stack.frames.dialogue_stack_frame import (
    DialogueStackFrame,
)
from rasa.dialogue_understanding.stack.frames.flow_stack_frame import (
    FlowStackFrameType,
)
from rasa.mantle.orchestration.dispatch_result import join_field_notes
from rasa.mantle.orchestration.lifecycle.stated_fields import (
    FieldStart,
    StatedFieldsWriter,
    hold_stated_fields,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.precondition_stack import (
    clear_top_skill_hold,
    get_pending_skill_hold,
    top_live_skill_frame,
    with_pending_skill_hold,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.state.tracker_handle import TrackerHandle


class _MemoryAfterReset(Protocol):
    def __call__(
        self, tracker_handle: TrackerHandle, skill: Skill
    ) -> dict[str, Any]: ...


class _ActivateWithPreconditions(Protocol):
    def __call__(
        self,
        target_id: str,
        tracker_handle: TrackerHandle,
        memory_values: dict[str, Any],
        *,
        frame_type: FlowStackFrameType = ...,
        new_frame_type: FlowStackFrameType = ...,
        skill_id: str | None = ...,
        block_id: str | None = ...,
        reset_memory: bool = ...,
    ) -> bool: ...


class _FailureNote(Protocol):
    def __call__(self, target_id: str, owning_skill: Skill | None) -> str: ...


class _Note(Protocol):
    def __call__(self) -> str | None: ...


class _ClearNote(Protocol):
    def __call__(self) -> None: ...


class PendingHold:
    """Keep an ``activate`` bag on a parked skill, then write it when it starts."""

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        stated_fields: StatedFieldsWriter,
        memory_after_reset: _MemoryAfterReset,
        activate_with_preconditions: _ActivateWithPreconditions,
        failure_note: _FailureNote,
        clear_parked_note: _ClearNote,
        take_parked_note: _Note,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._stated_fields_writer = stated_fields
        self._memory_after_reset = memory_after_reset
        self._activate_with_preconditions = activate_with_preconditions
        self._failure_note = failure_note
        self._clear_parked_note = clear_parked_note
        self._take_parked_note = take_parked_note
        self._note: str | None = None

    def is_waiting(self, frames: Sequence[DialogueStackFrame], skill_id: str) -> bool:
        """Return whether *skill_id* has a pending frame."""
        return get_pending_skill_hold(frames, skill_id) is not None

    def store(
        self,
        tracker_handle: TrackerHandle,
        skill_id: str,
        stated_fields: dict[str, Any] | None,
    ) -> None:
        """Persist a hold onto *skill_id*'s pending frame."""
        updated = with_pending_skill_hold(
            tracker_handle.stack.frames, skill_id, stated_fields
        )
        self._write_frames(tracker_handle, updated)

    def clear_active(self, tracker_handle: TrackerHandle) -> None:
        """Remove a hold from the running skill frame before it is written."""
        self._write_frames(
            tracker_handle, clear_top_skill_hold(tracker_handle.stack.frames)
        )

    def merge(
        self,
        tracker_handle: TrackerHandle,
        skill: Skill,
        fields: Any,
    ) -> str | None:
        """Add *fields* to a parked skill's hold. Does not write memory."""
        existing = get_pending_skill_hold(tracker_handle.stack.frames, skill.id)
        if existing is None:
            return None
        held = hold_stated_fields(skill, fields, existing)
        if held.values != existing:
            self.store(tracker_handle, skill.id, held.values or None)
        return held.note

    def take_notes(self) -> str | None:
        """Return and clear notes queued this turn for the next model request."""
        note, self._note = self._note, None
        return note

    def queue_note(self, note: str | None) -> None:
        """Keep *note* until this turn's next model request or tool result takes it."""
        if not note:
            return
        self._note = join_field_notes(self._note, note)

    async def apply_promoted(self, tracker_handle: TrackerHandle) -> None:
        """Write a hold once its skill is the running skill.

        The hold stays on the wrapper frame until this runs, including across a
        turn, so a value is stored only after the skill is active. A validation
        tool that rejects a value rolls that value back and leaves the skill
        running. A blocks-only skill has its entry block on top; the hold is
        on that skill's wrapper underneath. ``when:`` responses are judged once,
        after the write, so a fact the resolver stored still fires even when
        every held value is rejected.
        """
        frame = top_live_skill_frame(tracker_handle.stack.frames)
        if frame is None or not frame.stated_fields:
            return
        fields = dict(frame.stated_fields)
        skill = self._skill_catalog.skill_by_id(frame.skill_id)
        if skill is None:
            return
        self.clear_active(tracker_handle)
        self.queue_note(
            await self._stated_fields_writer.write(
                fields,
                tracker_handle,
                skill=skill,
                start=FieldStart.FRESH,
                run_triggers=False,
            )
        )
        if tracker_handle.active_skill_id == skill.id:
            self._stated_fields_writer.evaluate_when_triggers_for_run(
                skill, tracker_handle
            )

    def park(
        self,
        target_id: str,
        stated_fields: Mapping[str, Any] | None,
        tracker_handle: TrackerHandle,
        *,
        owning_skill: Skill,
        frame_type: FlowStackFrameType,
    ) -> str | None:
        """Park *owning_skill* and keep *stated_fields* on its frame.

        The precondition was already judged on stored memory and was not met.
        The bag is not written, so it cannot satisfy that check. A block the
        model named is not remembered: ``enter`` opens it once the skill runs.
        """
        self._clear_parked_note()
        if not self._activate_with_preconditions(
            target_id,
            tracker_handle,
            self._memory_after_reset(tracker_handle, owning_skill),
            frame_type=frame_type,
            skill_id=owning_skill.id,
            block_id=None,
            reset_memory=True,
        ):
            return self._failure_note(target_id, owning_skill)
        held = hold_stated_fields(owning_skill, stated_fields, None)
        if held.values:
            self.store(tracker_handle, owning_skill.id, held.values)
        return join_field_notes(held.note, self._take_parked_note())

    def _write_frames(
        self,
        tracker_handle: TrackerHandle,
        frames: list[DialogueStackFrame] | None,
    ) -> None:
        """Replace the stack when *frames* is a real change."""
        if frames is None:
            return
        new_stack = tracker_handle.stack.copy()
        new_stack.frames = frames
        tracker_handle.apply_events(
            tracker_handle.create_stack_update_events(new_stack)
        )


def dropped_waiting_skill_note(skill_ids: Sequence[str]) -> str | None:
    """Tell the model that waiting skills and their held values were dropped."""
    if not skill_ids:
        return None
    if len(skill_ids) == 1:
        return f"'{skill_ids[0]}' and its kept values were dropped"
    names = ", ".join(f"'{skill_id}'" for skill_id in skill_ids)
    return f"{names} and their kept values were dropped"
