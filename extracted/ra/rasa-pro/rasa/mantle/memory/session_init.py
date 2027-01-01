"""Session-start initialization for declared Mantle memory defaults."""

from __future__ import annotations

from collections import deque
from typing import TYPE_CHECKING, Any

import structlog

from rasa.mantle.memory.coercion import fit_to_field_type
from rasa.mantle.memory.field import MemoryField
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.shared.core.events import (
    Event,
    MemorySet,
    Restarted,
    SessionStarted,
    SlotSet,
    is_memory_write_event,
)

if TYPE_CHECKING:
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

MEMORY_ORIGIN_METADATA_KEY = "origin"
INITIAL_VALUE_ORIGIN = "initial_value"
MEMORY_ROLLBACK_METADATA_KEY = "memory_rollback"
MEMORY_ROLLBACK_COUNT_METADATA_KEY = "memory_rollback_count"
_PROJECT_NAMESPACE = "project"


def apply_session_initial_values(
    handle: TrackerHandle,
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> None:
    """Apply declared ``initial_value`` defaults at session start.

    Writes every project and skill memory field that declares a non-``None``
    ``initial_value`` and is not already populated on the tracker. Each write
    is tagged with ``metadata={"origin": "initial_value"}`` so downstream
    write-once checks can distinguish declared defaults from conversation
    writes.

    Args:
        handle: Tracker handle for the current session.
        skill_catalog: Catalog containing skill memory schemas.
        project_memory: Project-level memory schema.
    """
    events: list[Event] = []

    for field_name, field in project_memory.fields.items():
        slot_name = f"{_PROJECT_NAMESPACE}.{field_name}"
        event = _build_initial_value_event(handle, slot_name, field)
        if event is not None:
            events.append(event)

    for skill_id, skill in skill_catalog.skills.items():
        for field_name, field in skill.memory.definition.all_fields().items():
            slot_name = f"{skill_id}.{field_name}"
            event = _build_initial_value_event(handle, slot_name, field)
            if event is not None:
                events.append(event)

    if events:
        handle.apply_events(events)


def has_project_conversation_write(
    handle: TrackerHandle,
    resolved_name: str,
) -> bool:
    """Return whether *resolved_name* has a conversation write in the current session.

    Scans tracker events in the current session (after the latest
    ``SessionStarted`` or ``Restarted`` boundary). ``MemorySet`` events tagged
    with ``origin="initial_value"`` represent declared defaults rather than
    conversation writes, and writes undone by ``memory_rollback`` events do not
    consume a write-once slot. Falls back to
    ``handle.get_slot(resolved_name) is not None`` when no write events for the
    slot are present on the tracker (e.g., stub handles or pre-existing state).

    Args:
        handle: Tracker handle for the current session.
        resolved_name: Fully-qualified project memory slot name.

    Returns:
        ``True`` if a non-default, non-rolled-back write is currently in force
        for the session, ``False`` otherwise.
    """
    tracker = getattr(handle, "tracker", None)
    events = getattr(tracker, "events", None)
    if not isinstance(events, (list, tuple, deque)):
        return handle.get_slot(resolved_name) is not None

    session_events = _current_session_events(events)
    in_force: list[Any] = []
    saw_slot_event = False
    for event in session_events:
        if not is_memory_write_event(event) or event.key != resolved_name:
            continue
        saw_slot_event = True
        if _is_initial_value_event(event):
            continue
        metadata = event.metadata or {}
        if metadata.get(MEMORY_ROLLBACK_METADATA_KEY):
            restored = (
                event.value
                if isinstance(event, (MemorySet, SlotSet)) and event.value is not None
                else None
            )
            in_force = writes_surviving_rollback(
                in_force,
                restored,
                rollback_count=metadata.get(MEMORY_ROLLBACK_COUNT_METADATA_KEY),
            )
        elif isinstance(event, (MemorySet, SlotSet)) and event.value is not None:
            in_force.append(event.value)
        else:
            in_force.clear()

    if in_force:
        return True
    if saw_slot_event:
        return False
    return handle.get_slot(resolved_name) is not None


def writes_surviving_rollback(
    writes: list[Any],
    restored: Any,
    rollback_count: Any = None,
) -> list[Any]:
    """Return writes still in force after a rollback restores *restored*.

    Restoring ``None`` never leaves a prior write in force. Otherwise, when
    *rollback_count* is a non-negative integer (stamped by
    ``restore_memory_snapshot``), it gives the exact number of non-null writes
    applied during the rejected window, so those trailing writes are dropped
    deterministically. When absent, falls back to matching *restored* against
    an earlier write whose value was subsequently changed (for persisted
    rollback events recorded without a count).
    """
    if restored is None:
        return []
    if (
        isinstance(rollback_count, int)
        and not isinstance(rollback_count, bool)
        and rollback_count >= 0
    ):
        return list(writes) if rollback_count == 0 else writes[:-rollback_count]
    survivor: int | None = None
    for index, value in enumerate(writes):
        changed_after = any(later != restored for later in writes[index + 1 :])
        if value == restored and changed_after:
            survivor = index
    if survivor is None:
        return []
    return writes[: survivor + 1]


def _current_session_events(
    events: list[Event] | tuple[Event, ...] | deque[Event],
) -> list[Event]:
    """Return events occurring after the latest ``SessionStarted`` or ``Restarted``."""
    session_events: list[Event] = []
    for event in reversed(events):
        if isinstance(event, (SessionStarted, Restarted)):
            break
        session_events.append(event)
    session_events.reverse()
    return session_events


def _is_initial_value_event(event: Event) -> bool:
    """Return whether *event* is a session-start ``initial_value`` write."""
    if not isinstance(event, MemorySet) or not event.metadata:
        return False
    return bool(event.metadata.get(MEMORY_ORIGIN_METADATA_KEY) == INITIAL_VALUE_ORIGIN)


def _build_initial_value_event(
    handle: TrackerHandle,
    slot_name: str,
    field: MemoryField,
) -> MemorySet | None:
    """Return a tagged ``MemorySet`` event for a single field default, or ``None``."""
    if field.initial_value is None:
        return None
    if handle.get_slot(slot_name) is not None:
        return None

    fitted, reason = fit_to_field_type(field.initial_value, field)
    if reason is not None:
        structlogger.warning(
            "mantle.memory.session_init.invalid_initial_value",
            slot_name=slot_name,
            field_type=field.type,
            reason=reason,
        )
        return None

    return MemorySet(
        slot_name,
        fitted,
        metadata={MEMORY_ORIGIN_METADATA_KEY: INITIAL_VALUE_ORIGIN},
    )
