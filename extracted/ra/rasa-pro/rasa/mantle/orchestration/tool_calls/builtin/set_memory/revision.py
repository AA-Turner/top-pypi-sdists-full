"""Classify a ``set_memory`` call into one revision and ordinary writes.

The schema and this module share :func:`correctable_set_memory_item_arguments`,
so the argument name the model sends is the name the schema offered. The
executor applies the first changed earlier value, then writes the remaining
unset memory items. Later changes in the same call wait for a following call.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.mantle.memory.coercion import value_as_stored
from rasa.mantle.memory.correctable import (
    CorrectableMemoryItem,
    correctable_set_memory_item_arguments,
)
from rasa.mantle.orchestration.custom_tools.payload import (
    format_engine_refusal_as_json,
)
from rasa.mantle.prompts.memory_lines import tool_result_value

structlogger = structlog.get_logger()

DEFERRED_REVISION_OUTCOME = (
    "not revised in this call: only the first earlier value is revised; "
    "send this in a later call"
)


class CorrectableLookup(BaseModel):
    """Inputs for matching ``set_memory`` arguments to earlier values this turn."""

    model_config = ConfigDict(frozen=True)

    active_skill_id: Optional[str]
    unset_memory_item_names: set[str]
    items: list[CorrectableMemoryItem]


class RevisionPlan(BaseModel):
    """How one ``set_memory`` call splits between one revision and the rest.

    *applied* holds at most one ``(argument name, item)``: the first changed
    earlier value. *deferred* holds the later changes that wait for a following
    call. *noops* maps an argument name to the message for a value already set.
    """

    model_config = ConfigDict(frozen=True)

    applied: list[tuple[str, CorrectableMemoryItem]]
    deferred: list[tuple[str, CorrectableMemoryItem]]
    noops: Dict[str, str]


def correctable_item_for_argument(
    argument_name: str,
    items: list[CorrectableMemoryItem],
    *,
    active_skill_id: Optional[str],
    unset_memory_item_names: set[str],
) -> Optional[CorrectableMemoryItem]:
    """Match a ``set_memory`` argument to the item the schema named that way.

    Names come from the same function that builds the schema. A bare name
    already used by an unset memory item is a fill, and a shared entry name matches
    the active skill. A qualified memory key still matches the item the
    schema listed under its bare name.
    """
    named = correctable_set_memory_item_arguments(
        items, active_skill_id, unset_memory_item_names
    )
    item = named.get(argument_name)
    if item is not None:
        return item
    for candidate in named.values():
        if candidate.memory_key == argument_name:
            return candidate
    return None


def resolve_duplicate_set_memory_arguments(
    tool_args: Dict[str, Any],
    lookup: CorrectableLookup,
) -> tuple[Optional[str], Dict[str, Any], Dict[str, list[str]]]:
    """Collapse argument names that name the same earlier value via an alias.

    :func:`correctable_item_for_argument` accepts both the bare entry name
    and the qualified ``memory_key`` for one item (see
    :func:`correctable_set_memory_item_arguments`), so a call naming both would
    otherwise look like two distinct revisions and refuse the whole call even
    when the values agree, or silently keep one and drop the other when they
    do not. Agreeing aliases collapse to one representative argument name;
    conflicting aliases refuse the call instead of guessing which value the
    user meant.

    Returns ``(refusal, deduped_tool_args, aliases)``. *refusal* is set only
    on a conflict, in which case the other two are unused. *aliases* maps
    the kept representative name to the dropped alias name(s), so the caller
    can report the same outcome under every name the model used.
    """
    groups: Dict[str, list[str]] = {}
    for field_name in tool_args:
        item = correctable_item_for_argument(
            field_name,
            lookup.items,
            active_skill_id=lookup.active_skill_id,
            unset_memory_item_names=lookup.unset_memory_item_names,
        )
        if item is not None:
            groups.setdefault(item.memory_key, []).append(field_name)

    by_memory_key = {item.memory_key: item for item in lookup.items}
    deduped = dict(tool_args)
    aliases: Dict[str, list[str]] = {}
    for memory_key, field_names in groups.items():
        if len(field_names) < 2:
            continue
        item = by_memory_key[memory_key]
        # Equality, not a set: a list or json value is not hashable, and
        # two aliases for one memory item must still compare.
        stored_values = [
            value_as_stored(tool_args[name], item.field) for name in field_names
        ]
        first_value = stored_values[0]
        if any(value != first_value for value in stored_values[1:]):
            names = ", ".join(field_names)
            refusal = format_engine_refusal_as_json(
                f"{names} name the same earlier value ('{item.entry_name}') "
                "with different values in one call; send one value for it."
            )
            return refusal, tool_args, {}
        primary, *dupes = field_names
        for dupe in dupes:
            deduped.pop(dupe, None)
            aliases.setdefault(primary, []).append(dupe)
    return None, deduped, aliases


def plan_set_memory_revisions(
    tool_args: Dict[str, Any],
    lookup: CorrectableLookup,
) -> RevisionPlan:
    """Split a deduplicated ``set_memory`` call into its one revision and the rest."""
    candidates, noops = _classify_revisions(tool_args, lookup)
    applied, deferred = _keep_first_revision(candidates)
    return RevisionPlan(applied=applied, deferred=deferred, noops=noops)


def _classify_revisions(
    tool_args: Dict[str, Any],
    lookup: CorrectableLookup,
) -> tuple[list[tuple[str, CorrectableMemoryItem]], Dict[str, str]]:
    """Split arguments into changed revisions and same-value no-ops.

    A revision matches a correctable item and changes its stored value. The
    active collect is absent from that list, so the current question stays on
    the normal write path. Results follow the argument order of *tool_args*,
    which is the order the model sent. The caller also dedupes two argument
    names for the same item before this runs, so each item appears at most
    once here.

    Returns ``(revisions, noops)``. Each revision is ``(argument_name, item)``:
    the name the model sent and the earlier value it matched. *noops* maps an
    argument name to the message that the stored value already matches.
    """
    revisions: list[tuple[str, CorrectableMemoryItem]] = []
    noops: Dict[str, str] = {}
    for field_name, value in tool_args.items():
        item = correctable_item_for_argument(
            field_name,
            lookup.items,
            active_skill_id=lookup.active_skill_id,
            unset_memory_item_names=lookup.unset_memory_item_names,
        )
        if item is None:
            continue
        proposed = value_as_stored(value, item.field)
        if proposed == item.current_value:
            shown = tool_result_value(proposed, pii=item.field.pii)
            noops[field_name] = (
                f"'{item.entry_name}' is already set to {shown}; "
                "no correction needed."
            )
            continue
        revisions.append((field_name, item))
    return revisions, noops


def _keep_first_revision(
    revisions: list[tuple[str, CorrectableMemoryItem]],
) -> tuple[
    list[tuple[str, CorrectableMemoryItem]], list[tuple[str, CorrectableMemoryItem]]
]:
    """Keep the first changed earlier value and defer every later one.

    *revisions* is in the order the model sent the arguments. Rewind has
    one anchor, so a second change in the same call is not applied.
    """
    if len(revisions) <= 1:
        return revisions, []
    deferred_names = ", ".join(name for name, _item in revisions[1:])
    structlogger.debug(
        "mantle.skill_executor.dispatch.set_memory.multiple_corrections",
        field_count=len(revisions),
        deferred_field_names=deferred_names,
    )
    return revisions[:1], revisions[1:]
