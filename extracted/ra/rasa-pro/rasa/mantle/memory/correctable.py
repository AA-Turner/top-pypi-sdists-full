"""Correctable memory items and their ``set_memory`` argument names.

``CorrectableMemoryItem`` is a memory item the user can revise this turn.
The argument-name helpers choose the name ``set_memory`` offers for that
item. The schema builder and the revision classifier both call them, so the
name the model sees is the name the dispatcher accepts.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from pydantic import BaseModel, ConfigDict

from rasa.mantle.memory.field import MemoryField


class CorrectableMemoryItem(BaseModel):
    """A memory item eligible for cross-phase correction this turn.

    Attributes:
        memory_key: Qualified key the executor passes into
            :class:`~rasa.mantle.orchestration.tool_calls.builtin.correction.executor.CorrectionExecutor`
            (for example ``card_replace.shipping_type``). The model argument
            on ``set_memory`` is the bare entry name for the active skill, or
            this qualified key for another skill, as
            :func:`~rasa.mantle.memory.correctable.set_memory_item_argument_name`
            chooses. This module never parses or constructs the key.
        entry_name: Bare memory entry name (e.g. ``shipping_type``).
        skill_id: Skill that owns the memory entry (the skill whose
            ``memory.yml`` declares it). Writes, memory validation tools, and
            producer lookup use this id — not the skill of the stack frame
            that happened to stamp the latest memory write.
        target_id: Target id of the producing frame (replay identity). This is
            the target that wrote the value, which may belong to an ancestor
            when a parent frame stamps a child-owned slot. It is not
            necessarily a target of ``skill_id``.
        frame_id: Id of the stack frame that produced the value — the rewind
            target for replay drivers. For a ``requires_reentry`` item this is
            the id of the *completed* sub-skill frame (no longer on the
            current stack), recovered from write-provenance.
        step_id: Id of the collect step that produced the value.
        field: Static field declaration (type, description, enum values).
        resolved_description: Description the model sees for this field. The
            collect-step description when that step has one, otherwise the
            memory-field description.
        current_value: The value being corrected away from.
        requires_reentry: ``True`` when the producing frame is a sub-skill that
            already completed and popped, so applying the correction must
            *re-enter* it by reconstructing the stack from history rather than
            repositioning a frame still on the stack.
    """

    model_config = ConfigDict(frozen=True)

    memory_key: str
    entry_name: str
    skill_id: str
    target_id: str
    frame_id: str
    step_id: str
    field: MemoryField
    resolved_description: str | None = None
    current_value: Any = None
    requires_reentry: bool = False


def set_memory_item_argument_name(
    item: CorrectableMemoryItem,
    active_skill_id: Optional[str],
    reserved_argument_names: set[str],
) -> Optional[str]:
    """Choose the ``set_memory`` argument name for one correctable memory item.

    Unset memory items are named before this runs. This function names only an
    earlier value the user can revise.

    The active skill, skill A, uses the bare entry name, ``memory_item_A``.
    Any other skill, such as skill B, uses the qualified memory key,
    ``skill_B.memory_item_B``. "Other" covers a caller still on the stack and
    a finished sub-skill of such a caller, when either still has a correctable
    value. While skill B is active, an earlier ``skill_A.memory_item_A``
    keeps the qualified key. The qualified key keeps two skills that share an
    entry name from colliding.

    A bare name already reserved for an unset memory item falls back to the
    qualified key. Returns ``None`` when that name is also reserved, and the
    item is left out of the schema.

    Example:
        Active skill ``card_replace`` offers unset ``shipping_type`` and a
        correctable ``replacement_reason``. ``reserved_argument_names`` is
        ``{"shipping_type"}`` — the revision uses ``replacement_reason``. If
        both ``replacement_reason`` and ``card_replace.replacement_reason`` were
        reserved, the correctable item is omitted (``None``).
    """
    if active_skill_id is not None and item.skill_id == active_skill_id:
        if item.entry_name not in reserved_argument_names:
            return item.entry_name
    if item.memory_key not in reserved_argument_names:
        return item.memory_key
    return None


def correctable_set_memory_item_arguments(
    items: Sequence[CorrectableMemoryItem],
    active_skill_id: Optional[str],
    reserved_argument_names: set[str],
) -> Dict[str, CorrectableMemoryItem]:
    """Map each correctable memory item to the argument name ``set_memory`` offers.

    Naming follows :func:`set_memory_item_argument_name`. An argument name already
    reserved for an unset memory item is not reused.
    """
    named: Dict[str, CorrectableMemoryItem] = {}
    used = set(reserved_argument_names)
    for item in items:
        argument_name = set_memory_item_argument_name(item, active_skill_id, used)
        if argument_name is None:
            continue
        used.add(argument_name)
        named[argument_name] = item
    return named
