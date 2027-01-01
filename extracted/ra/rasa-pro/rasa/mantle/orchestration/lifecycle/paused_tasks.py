"""The ``set_memory`` offer for paused tasks, and how dispatch splits it.

While a task is paused under another skill, the user may answer or correct it
without first asking to go back. ``set_memory`` then offers the task's items
as ``<skill_id>.<item>``, and recording one resumes the task. This module owns
that offer: which items each paused task accepts, how they are described to
the model, and how a ``set_memory`` call is split between the active skill and
the one paused task it resumes.

Which frames count as paused tasks, and which item a paused block is waiting
for, are defined once in :mod:`rasa.mantle.skills.skill_utils` so the
prompt, this offer and dispatch agree.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import TYPE_CHECKING, Any, Optional

from pydantic import BaseModel, ConfigDict

from rasa.dialogue_understanding.stack.frames import DialogueStackFrame
from rasa.mantle.memory.field import MemoryField
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    collect_step_descriptions,
    resolved_memory_field_description,
)
from rasa.mantle.skills.skill_utils import (
    paused_task_waiting_items,
    paused_user_task_frames,
)
from rasa.mantle.skills.stack_frame_helpers import target_id_for_frame
from rasa.shared.core.events import Event, create_memory_write_event

if TYPE_CHECKING:
    from rasa.mantle.memory.manager import MemoryManager

SettableForScope = Callable[[str, str], tuple[list[str], dict[str, Optional[str]]]]
"""``(skill_id, target_id)`` to the item names and descriptions ``set_memory``
accepts for that scope, by the task's own rule."""


class PausedTaskItems(BaseModel):
    """Unfilled memory items one paused task would accept from ``set_memory``.

    Attributes:
        names: Bare item names, in the task's settable order.
        descriptions: Item name to the description the task itself uses.
        waiting_item: The item the paused block's collect step asked for, when
            the task stopped on one. Its question is still open.
    """

    model_config = ConfigDict(frozen=True)

    names: tuple[str, ...]
    descriptions: Mapping[str, Optional[str]]
    waiting_item: Optional[str] = None


class PausedTaskSplit(BaseModel):
    """A ``set_memory`` call split between the active skill and a paused task.

    Attributes:
        skill_id: The paused task to resume, or ``None``.
        items: Its items by bare name.
        other_args: The arguments for the active skill, unchanged.
        not_resumed: Qualified names of items for other paused tasks, which
            are not saved because only one task can resume.
    """

    model_config = ConfigDict(frozen=True)

    skill_id: Optional[str] = None
    items: dict[str, Any] = {}
    other_args: dict[str, Any] = {}
    not_resumed: tuple[str, ...] = ()


def paused_task_items(
    catalog: SkillCatalog,
    frames: Sequence[DialogueStackFrame],
    settable_for_scope: SettableForScope,
) -> dict[str, PausedTaskItems]:
    """Return the unfilled items each paused task would accept, by skill id.

    Eligibility is the task's own ``set_memory`` rule (*settable_for_scope*),
    so filled items are left out (they stay on the correction path) and
    ``ask_before_filling`` items stay blocked. The one exception is the item
    of the collect step a paused block stopped on: that question was asked
    before the pause, so the user's next message may answer it. It is offered
    whatever is stored (see
    :func:`~rasa.mantle.skills.skill_utils.paused_task_waiting_items`).
    """
    paused = paused_user_task_frames(catalog, frames)
    if not paused:
        return {}
    waiting_items = paused_task_waiting_items(catalog, frames)
    tasks: dict[str, PausedTaskItems] = {}
    for skill_id, frame in paused.items():
        names, descriptions = settable_for_scope(skill_id, target_id_for_frame(frame))
        waiting = waiting_items.get(skill_id)
        if waiting is not None and waiting not in names:
            names = [*names, waiting]
            skill = catalog.skill_by_id(skill_id)
            if skill is not None:
                descriptions = {
                    **descriptions,
                    waiting: resolved_memory_field_description(
                        skill,
                        waiting,
                        collect_descriptions=collect_step_descriptions(skill),
                    ),
                }
        if names:
            tasks[skill_id] = PausedTaskItems(
                names=tuple(names),
                descriptions=descriptions,
                waiting_item=waiting,
            )
    return tasks


def split_paused_task_items(
    tool_args: Mapping[str, Any],
    offered: Mapping[str, Collection[str]],
    paused_order: Sequence[str],
) -> PausedTaskSplit:
    """Split ``set_memory`` arguments into one paused task's items and the rest.

    An argument belongs to a paused task when its name is ``<skill_id>.<item>``
    and *offered* lists that item for that task. When the call names several
    paused tasks, the one nearest the top of the stack (last in
    *paused_order*, oldest first) resumes: that moves the fewest frames. The
    other tasks' items are reported as not saved rather than dropped.
    """
    named: dict[str, dict[str, Any]] = {}
    other_args: dict[str, Any] = {}
    for name, value in tool_args.items():
        skill_id, _, item = name.partition(".")
        if item and item in offered.get(skill_id, ()):
            named.setdefault(skill_id, {})[item] = value
        else:
            other_args[name] = value
    if not named:
        return PausedTaskSplit(other_args=other_args)
    target = next(skill_id for skill_id in reversed(paused_order) if skill_id in named)
    not_resumed = tuple(
        f"{skill_id}.{item}"
        for skill_id, items in named.items()
        if skill_id != target
        for item in items
    )
    return PausedTaskSplit(
        skill_id=target,
        items=named[target],
        other_args=other_args,
        not_resumed=not_resumed,
    )


def not_resumed_note(target: str, not_resumed: Sequence[str]) -> Optional[str]:
    """Return the note for items of paused tasks that were not resumed."""
    if not not_resumed:
        return None
    return (
        f"Not saved: {', '.join(sorted(not_resumed))}. Only '{target}' was "
        "resumed; record these once their task is running again."
    )


def leftover_answer_clear_events(
    memory: MemoryManager,
    skill_id: str,
    waiting_item: Optional[str],
    stated: Mapping[str, Any],
) -> list[Event]:
    """Return the write that clears a stored value of the question being answered.

    A value stored for the collect a paused block stopped on does not answer
    it (an ``initial_value``, an authored write, a value left from an earlier
    run). Kept, the resume would treat the user's answer as a correction of
    the question still being asked, refuse it, and then walk past the
    question with the old value.
    """
    if waiting_item is None or waiting_item not in stated:
        return []
    entry = memory.get(skill_id, waiting_item)
    if entry is None or entry.value is None:
        return []
    return [create_memory_write_event(memory.resolve(skill_id, waiting_item), None)]


def with_paused_task_offer(
    catalog: SkillCatalog,
    paused: Mapping[str, PausedTaskItems],
    settable_fields: Optional[Sequence[str]],
    settable_descriptions: Optional[Mapping[str, Optional[str]]],
) -> tuple[list[str], dict[str, Optional[str]], dict[str, MemoryField]]:
    """Add paused tasks' items to the active skill's ``set_memory`` offer.

    Each item is offered as ``<skill_id>.<item>`` with its own type, so the
    model records it under the name dispatch resumes the task for. The item
    a paused collect step asked for is described as that open question.

    Returns:
        The settable names, their descriptions, and the memory fields of the
        added names.
    """
    fields = list(settable_fields or [])
    descriptions = dict(settable_descriptions or {})
    extra_memory_fields: dict[str, MemoryField] = {}
    for skill_id, items in paused.items():
        skill = catalog.skill_by_id(skill_id)
        skill_fields = skill.memory.definition.all_fields() if skill else {}
        for item in items.names:
            name = f"{skill_id}.{item}"
            if name in fields:
                continue
            fields.append(name)
            if item == items.waiting_item:
                lead = (
                    f"The user's answer to the open question of the paused "
                    f"task '{skill_id}'. Set it only when the user's message "
                    f"answers that question."
                )
            else:
                lead = (
                    f"A memory item of the paused task '{skill_id}'. Set it "
                    f"only when the user's message states it."
                )
            own = items.descriptions.get(item) or ""
            descriptions[name] = f"{lead} Recording it resumes that task. {own}".strip()
            if item in skill_fields:
                extra_memory_fields[name] = skill_fields[item]
    return fields, descriptions, extra_memory_fields
