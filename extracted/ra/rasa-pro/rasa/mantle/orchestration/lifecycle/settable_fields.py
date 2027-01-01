"""Computes which memory fields are eligible for ``set_memory`` on a turn."""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Iterable,
    Mapping,
    Optional,
)

from pydantic import BaseModel, ConfigDict

from rasa.mantle.builtin_skills import (
    BUILTIN_CONTINUE_INTERRUPTED,
    WANTS_TO_RESUME_ENTRY,
)
from rasa.mantle.memory.field import MemoryField
from rasa.mantle.memory.manager import MemoryManager
from rasa.mantle.orchestration.resume_gate import wants_to_resume_withheld
from rasa.mantle.skills.catalog import (
    collect_step_descriptions,
    resolved_memory_field_description,
    skill_settable_entry_names,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.state.tracker_handle import TrackerHandle

if TYPE_CHECKING:
    from rasa.mantle.orchestration.lifecycle.ask_before_filling import AskBeforeFilling
    from rasa.mantle.skills.catalog import SkillCatalog


class _SettableFieldsTurnContext(BaseModel):
    """Resolved scope for one ``settable_fields_for_turn`` call."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    memory: MemoryManager
    skill_id: str
    target_id: str
    overwrite_ok_field: Optional[str]


class SettableFields:
    """Compute which memory fields are eligible to be set on the current turn."""

    def __init__(
        self,
        *,
        skill_catalog: SkillCatalog,
        ask_before_filling: AskBeforeFilling,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._ask_before_filling = ask_before_filling

    def settable_fields_for_turn(
        self, tracker_handle: TrackerHandle
    ) -> tuple[list[str], dict[str, Optional[str]]]:
        """Return skill-wide settable entry names and descriptions for ``set_memory``.

        The settable set is skill ``llm_settable`` fields union collect
        targets, minus entries denied for the active frame
        scope. Project fields are never included.

        Already-filled entries are withheld from this list. A revision of one
        of them is classified when ``set_memory`` is called; it is not an
        ordinary write. The one exception is the active ``ask_before_filling``
        memory item, once its question has been delivered (or, with no
        utterance, the model has replied since that collect step became
        active): that step is always asked, so the answer can replace a value
        that was already there. Until then the memory item is withheld, so a
        model write cannot prefill it.

        ``wants_to_resume`` is withheld while the latest user message is the
        one that paused the task: that message opened a side topic, so it
        cannot also answer whether to go back. It is also withheld while that
        message did work for another task, because then it was answering that
        task's question, not the resume question.
        """
        frame = tracker_handle.active_frame
        if frame is None:
            return [], {}

        skill_id, target_id = tracker_handle.memory.resolve_scope(frame)
        return self.settable_fields_for_scope(
            tracker_handle,
            skill_id,
            target_id,
            overwrite_ok_field=self._ask_before_filling.name_at_active_step(
                tracker_handle
            ),
        )

    def blocked_ask_before_filling_names(
        self, tracker_handle: TrackerHandle, skill_id: str
    ) -> frozenset[str]:
        """Return ask_before_filling memory items ``set_memory`` must refuse."""
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None:
            return frozenset()
        return self._ask_before_filling.blocked_names(skill, tracker_handle)

    def settable_fields_for_scope(
        self,
        tracker_handle: TrackerHandle,
        skill_id: str,
        target_id: str,
        *,
        overwrite_ok_field: Optional[str],
        blocked: Optional[frozenset[str]] = None,
    ) -> tuple[list[str], dict[str, Optional[str]]]:
        """Return settable entry names for one skill scope, not the active frame.

        ``set_memory`` writes the scope that was active when the call started.
        A revision can re-enter a finished sub-skill and change the active
        frame before those writes run, so eligibility has to be recomputed
        for the original scope rather than for whatever frame is now on top.
        """
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None:
            return [], {}

        collect_owned = self._skill_catalog.collect_owned_entries.get(
            skill_id, frozenset()
        )
        settable_names = skill_settable_entry_names(skill, collect_owned=collect_owned)
        all_fields = skill.memory.definition.all_fields()
        # The active ``ask_before_filling`` collect field is always asked at its
        # step, so it stays settable even when already filled (overwrite allowed
        # via ``set_memory``) — the one exception to withholding filled entries.
        ctx = _SettableFieldsTurnContext(
            memory=tracker_handle.memory,
            skill_id=skill_id,
            target_id=target_id,
            overwrite_ok_field=overwrite_ok_field,
        )

        eligible: list[str] = []
        descriptions: dict[str, Optional[str]] = {}
        _append_settable_entries(
            eligible,
            descriptions,
            ctx,
            skill=skill,
            entry_names=settable_names,
            fields_by_name=all_fields,
            collect_descriptions=collect_step_descriptions(skill),
        )
        if skill_id == BUILTIN_CONTINUE_INTERRUPTED and wants_to_resume_withheld(
            tracker_handle
        ):
            if WANTS_TO_RESUME_ENTRY in eligible:
                eligible.remove(WANTS_TO_RESUME_ENTRY)
            descriptions.pop(WANTS_TO_RESUME_ENTRY, None)

        if blocked is None:
            blocked = self._ask_before_filling.blocked_names(skill, tracker_handle)
        if blocked:
            eligible = [name for name in eligible if name not in blocked]
            for name in blocked:
                descriptions.pop(name, None)

        return eligible, descriptions


def _is_settable_entry_eligible(
    ctx: _SettableFieldsTurnContext,
    entry_name: str,
    field: Optional[MemoryField],
) -> bool:
    """Return whether *entry_name* may appear on the batch ``set_memory`` tool."""
    if field is None:
        return False
    try:
        entry = ctx.memory.get(ctx.skill_id, entry_name)
    except ValueError:
        return False
    if (
        entry is not None
        and entry.value is not None
        and entry_name != ctx.overwrite_ok_field
    ):
        return False
    return True


def _append_settable_entries(
    eligible: list[str],
    descriptions: dict[str, Optional[str]],
    ctx: _SettableFieldsTurnContext,
    *,
    skill: Skill,
    entry_names: Iterable[str],
    fields_by_name: Mapping[str, MemoryField],
    collect_descriptions: Mapping[str, Optional[str]],
    skip_if_already_collected: bool = False,
) -> None:
    """Extend *eligible* / *descriptions* with entries that pass turn gating."""
    for entry_name in sorted(entry_names):
        if skip_if_already_collected and entry_name in descriptions:
            continue
        field = fields_by_name.get(entry_name)
        if not _is_settable_entry_eligible(ctx, entry_name, field):
            continue
        eligible.append(entry_name)
        descriptions[entry_name] = resolved_memory_field_description(
            skill,
            entry_name,
            collect_descriptions=collect_descriptions,
        )
