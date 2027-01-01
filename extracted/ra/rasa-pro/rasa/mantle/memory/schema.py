"""Memory schema types for the Mantle runtime.

These are static, Pydantic models loaded from ``memory.yml`` at model-load
time. They describe the shape of a skill's memory — they carry no runtime
state.

- :class:`SkillMemorySchema` — one field map; ``visibility`` on each field.
- :class:`ProjectMemorySchema` — project-wide shared fields (YAML loader
  included).
- :class:`SkillMemoryContract` — maps skill ``memory.yml`` onto
  :class:`SkillMemorySchema`; stored on
  :class:`~rasa.mantle.skills.skill.Skill`.

**Slot name format** (enforced by
:class:`~rasa.mantle.memory.manager.MemoryManager`):

- Skill entry:   ``{skill_id}.{entry_name}``  (e.g. ``transfer_money.amount``)
- Project entry: ``project.{entry_name}``     (e.g. ``project.authenticated``)
- System entry:  ``system.{entry_name}``      (e.g. ``system.language``)
- Unknown:       ``{entry_name}`` verbatim    (DEBUG log emitted)
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field

from rasa.mantle.memory.field import MEMORY_FIELD_VISIBILITY_PRIVATE, MemoryField

MEMORY_YML_NOT_A_MAPPING_MESSAGE = (
    "memory.yml must be a mapping of field name to attributes, not {value_type}."
)

NON_MAPPING_FIELD_VALUE_MESSAGE = (
    "Memory field {name!r} must be a mapping of attributes, not {value_type}."
)

LEGACY_SCHEMA_SECTION_KEYS = frozenset({"public", "private"})

LEGACY_SCHEMA_WRAPPER_MESSAGE = (
    "memory.yml must be a flat map of field name to attributes. "
    "Flatten the file: remove the schema: wrapper and set visibility: private "
    "on fields that used to sit under private:."
)

RETIRED_ACCESS_MESSAGE = (
    "memory.yml no longer supports access:, deny_read:, or deny_write:. "
    "Remove those keys; declare field visibility with visibility: public or "
    "private on each field instead."
)

# Includes retired keys still accepted on parse (for example ``immutable``).
_MEMORY_FIELD_ATTRIBUTE_KEYS = frozenset(MemoryField.model_fields.keys()) | frozenset(
    {"immutable"}
)


def _legacy_public_private_sections(mapping: Mapping[str, Any]) -> bool:
    """Return whether *mapping* nests fields under ``public`` or ``private``."""
    for key in LEGACY_SCHEMA_SECTION_KEYS:
        section = mapping.get(key)
        if isinstance(section, Mapping):
            return True
    return False


def _is_legacy_schema_wrapper(raw: Mapping[str, Any]) -> bool:
    """Return whether *raw* is the retired ``schema:`` container shape."""
    if "schema" not in raw:
        return False
    schema_value = raw["schema"]
    if not isinstance(schema_value, Mapping):
        return False
    if not schema_value:
        return False
    if set(schema_value.keys()) <= LEGACY_SCHEMA_SECTION_KEYS:
        return True
    if set(schema_value.keys()) <= _MEMORY_FIELD_ATTRIBUTE_KEYS:
        return False
    if _legacy_public_private_sections(schema_value):
        return True
    return any(
        key not in _MEMORY_FIELD_ATTRIBUTE_KEYS and isinstance(value, Mapping)
        for key, value in schema_value.items()
    )


def _looks_like_legacy_public_private_section(section: Mapping[str, Any]) -> bool:
    """Return whether *section* nests field declarations, not one field's attrs."""
    if not section:
        return False
    return any(key not in _MEMORY_FIELD_ATTRIBUTE_KEYS for key in section)


def _has_legacy_top_level_public_private(raw: Mapping[str, Any]) -> bool:
    """Return whether *raw* still uses top-level ``public:`` / ``private:`` groups."""
    for section_key in LEGACY_SCHEMA_SECTION_KEYS:
        section = raw.get(section_key)
        if isinstance(section, Mapping) and _looks_like_legacy_public_private_section(
            section
        ):
            return True
    return False


def _reject_retired_memory_acl_top_level_keys(raw: Mapping[str, Any]) -> None:
    """Reject retired ACL keys, not legitimate fields named ``access`` / ``deny_*``."""
    access = raw.get("access")
    if isinstance(access, Mapping) and (
        "deny_read" in access or "deny_write" in access
    ):
        raise ValueError(RETIRED_ACCESS_MESSAGE)
    for key in ("deny_read", "deny_write"):
        if key in raw and isinstance(raw[key], list):
            raise ValueError(RETIRED_ACCESS_MESSAGE)


def _reject_legacy_memory_yml_shape(raw: Mapping[str, Any]) -> None:
    """Raise when *raw* still uses a retired ``memory.yml`` container shape."""
    if _is_legacy_schema_wrapper(raw) or _has_legacy_top_level_public_private(raw):
        raise ValueError(LEGACY_SCHEMA_WRAPPER_MESSAGE)
    _reject_retired_memory_acl_top_level_keys(raw)


def _fields_from_mapping(raw: Any) -> dict[str, MemoryField]:
    """Parse a flat ``memory.yml`` document into declared fields.

    ``MemoryField`` forbids unknown keys, so a misspelled attribute (for
    example ``visiblity``) fails here instead of silently taking its default.

    Raises:
        ValueError: *raw* or a field value is not a mapping, or a field has
            invalid or unknown attributes.
    """
    if not isinstance(raw, Mapping):
        raise ValueError(
            MEMORY_YML_NOT_A_MAPPING_MESSAGE.format(value_type=type(raw).__name__)
        )
    fields: dict[str, MemoryField] = {}
    for name, attrs in raw.items():
        if not isinstance(attrs, Mapping):
            raise ValueError(
                NON_MAPPING_FIELD_VALUE_MESSAGE.format(
                    name=name, value_type=type(attrs).__name__
                )
            )
        fields[name] = MemoryField.model_validate(attrs)
    return fields


class SkillMemorySchema(BaseModel):
    """Memory schema for a single skill: one map of name to field.

    Each field's ``visibility`` decides who may read it. ``public`` fields
    are readable by any skill via
    :meth:`~rasa.mantle.memory.manager.MemoryManager.read_all`. ``private``
    fields are only readable while this skill is active.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    fields: dict[str, MemoryField] = Field(default_factory=dict)

    def all_fields(self) -> dict[str, MemoryField]:
        """Return every field as a flat dict."""
        return dict(self.fields)

    @property
    def public(self) -> dict[str, MemoryField]:
        """Fields readable by any skill (visibility is not private)."""
        return {
            name: field
            for name, field in self.fields.items()
            if field.visibility != MEMORY_FIELD_VISIBILITY_PRIVATE
        }

    @property
    def private(self) -> dict[str, MemoryField]:
        """Fields readable only while this skill is active."""
        return {
            name: field
            for name, field in self.fields.items()
            if field.visibility == MEMORY_FIELD_VISIBILITY_PRIVATE
        }


class ProjectMemorySchema(BaseModel):
    """Project-wide memory schema shared across all skills."""

    model_config = ConfigDict(frozen=True)

    fields: dict[str, MemoryField] = Field(default_factory=dict)

    @classmethod
    def from_yaml(cls, path: Path) -> "ProjectMemorySchema":
        """Load a project memory schema from a YAML file.

        The file should be a flat mapping of field name → field attributes::

            authenticated:
              type: bool
            account_id:
              type: text
              pii: true

        Args:
            path: Path to the YAML file. A missing file returns an empty schema.

        Returns:
            A loaded :class:`ProjectMemorySchema` instance.
        """
        if not path.exists():
            return cls()
        with path.open(encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        if isinstance(raw, Mapping):
            _reject_legacy_memory_yml_shape(raw)
        return cls(fields=_fields_from_mapping(raw))


class SkillMemoryContract(BaseModel):
    """Map skill ``memory.yml`` onto :class:`SkillMemorySchema`.

    :meth:`from_mapping` loads the flat name → field map.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    definition: SkillMemorySchema = Field(
        default_factory=SkillMemorySchema, alias="schema"
    )

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "SkillMemoryContract":
        """Load a flat skill ``memory.yml`` mapping.

        Args:
            raw: Top-level map of field name to attributes.

        Returns:
            A contract whose schema stores those fields.

        Raises:
            ValueError: The mapping still uses a retired container shape, or is
                not a flat map of field name to a mapping of valid attributes.
        """
        if isinstance(raw, Mapping):
            _reject_legacy_memory_yml_shape(raw)
        fields = _fields_from_mapping(raw)
        return cls.model_validate({"schema": SkillMemorySchema(fields=fields)})
