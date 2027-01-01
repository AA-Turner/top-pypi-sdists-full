"""Partition and validate scenario starting values for Mantle projects."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

from rasa.builder.copilot.mcp_server.tools.scenario import check_slot_type_compatibility
from rasa.mantle.memory.field import MemoryField
from rasa.mantle.memory.schema import ProjectMemorySchema

_PROJECT_SLOT_PREFIX = "project."

_MEMORY_TYPE_TO_SLOT_TYPE: Dict[str, str] = {
    "text": "text",
    "bool": "bool",
    "float": "float",
    "list": "list",
    "categorical": "categorical",
    "strict_categorical": "categorical",
}


def load_project_memory_schema(project_path: Path) -> ProjectMemorySchema:
    """Load project ``memory.yml`` from a Rasa project root."""
    return ProjectMemorySchema.from_yaml(project_path / "memory.yml")


def project_field_name_for_initial_slot_key(
    key: str, project_fields: Mapping[str, MemoryField]
) -> Optional[str]:
    """Return the bare project field name when ``key`` refers to one, else ``None``."""
    if key in project_fields:
        return key
    if key.startswith(_PROJECT_SLOT_PREFIX):
        bare = key[len(_PROJECT_SLOT_PREFIX) :]
        if bare in project_fields:
            return bare
    return None


def partition_initial_slots(
    initial_slots: Mapping[str, Any],
    project_memory: ProjectMemorySchema,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Split ``initial_slots`` into session-start metadata and post-start slot writes.

    Project fields marked ``seed: true`` are routed to session-start metadata
    using bare field names (matching channel gateways). All other entries stay
    on the tracker slot-injection path.

    Returns:
        A pair ``(session_start_metadata, post_session_start_slots)``.
    """
    session_start_metadata: Dict[str, Any] = {}
    post_session_start_slots: Dict[str, Any] = {}
    for key, value in initial_slots.items():
        field_name = project_field_name_for_initial_slot_key(key, project_memory.fields)
        if field_name is not None and project_memory.fields[field_name].seed:
            session_start_metadata[field_name] = value
        else:
            post_session_start_slots[key] = value
    return session_start_metadata, post_session_start_slots


def partition_initial_memory(
    initial_memory: Mapping[str, Any],
    project_memory: ProjectMemorySchema,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Split Mantle ``initial_memory`` into session-start metadata and memory writes.

    Project fields marked ``seed: true`` are routed to session-start metadata
    using bare field names (matching channel gateways). Other project fields are
    returned under their full ``project.<name>`` key, to be written after
    session start. Check the values first with :func:`check_initial_memory_errors`
    to report every problem at once.

    Returns:
        A pair ``(session_start_metadata, memory_writes)``.

    Raises:
        ValueError: If a key is not a project memory field.
    """
    session_start_metadata: Dict[str, Any] = {}
    memory_writes: Dict[str, Any] = {}
    for key, value in initial_memory.items():
        field_name = project_field_name_for_initial_slot_key(key, project_memory.fields)
        if field_name is None:
            raise ValueError(_not_a_project_field_message(key))
        if project_memory.fields[field_name].seed:
            session_start_metadata[field_name] = value
        else:
            memory_writes[f"{_PROJECT_SLOT_PREFIX}{field_name}"] = value
    return session_start_metadata, memory_writes


def _not_a_project_field_message(key: str) -> str:
    return (
        f"`setup.initial_memory` key '{key}' is not a project memory field "
        "declared in memory.yml. Only project fields can be set before the "
        "conversation starts."
    )


def check_initial_memory_errors(
    initial_memory: Mapping[str, Any],
    project_memory: ProjectMemorySchema,
) -> list[str]:
    """Validate Mantle ``initial_memory`` against project ``memory.yml``.

    Only project fields can be set before the conversation starts: a skill
    resets its own fields when it starts a new run, so a preset skill value
    would never be read.
    """
    errors: list[str] = []
    for key, value in initial_memory.items():
        field_name = project_field_name_for_initial_slot_key(key, project_memory.fields)
        if field_name is None:
            errors.append(_not_a_project_field_message(key))
            continue
        type_error = check_memory_field_value_compatibility(
            field_name, value, project_memory.fields[field_name]
        )
        if type_error is not None:
            errors.append(type_error)
    return errors


def check_memory_field_value_compatibility(
    field_name: str, value: Any, field: MemoryField
) -> Optional[str]:
    """Return an error when ``value`` does not match ``field``, else ``None``."""
    if value is None:
        return None
    if field.type == "int":
        if not isinstance(value, int) or isinstance(value, bool):
            return (
                f"Project memory field '{field_name}' has type 'int' but "
                f"initial value {value!r} is incompatible."
            )
        return None
    slot_type = _MEMORY_TYPE_TO_SLOT_TYPE.get(field.type)
    if slot_type is not None:
        type_error = check_slot_type_compatibility(field_name, value, slot_type)
        if type_error is not None:
            return type_error.replace("Slot", "Project memory field", 1)
    if field.enum_values and value not in field.enum_values:
        return (
            f"Project memory field '{field_name}' value {value!r} is not one of "
            f"{field.enum_values!r}."
        )
    return None
