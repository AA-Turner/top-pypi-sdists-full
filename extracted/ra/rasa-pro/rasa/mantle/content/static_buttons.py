"""Static response buttons: payload parsing and schema-writable memory keys.

Payloads that start with the ``set:`` prefix are set-memory candidates and must
match ``set:memory.<skill_id>.<entry_name>=<value>`` (or
``set:memory.project.<entry_name>=<value>`` for project memory). Split on the
first ``=`` so values may contain ``=``. The reserved key
``set:memory.system.confirmation=true`` / ``false`` is a confirmation tap
(:func:`classify_confirmation_payload`), not a memory write. Anything else
that is not a ``set:`` payload is plain text and passes through unchanged.

:func:`is_set_memory_payload` is a prefix check only — not full grammar
validation. Malformed ``set:…`` strings fail in
:func:`parse_static_set_memory_payload`.

Write eligibility for engine ``set:`` taps (not ``set_memory``):

- The inbound payload must appear on the latest agent message's buttons
  (enforced by the inbound intercept, not this module).
- Skill-scoped ``memory.<skill_id>.<entry>``: write only when *skill_id* is
  the active skill and that skill declares the field.
- Project-scoped ``memory.project.<entry>``: write when the field is declared
  on project memory. The payload namespace is
  authoritative: the write targets ``project.<entry>`` even when the active skill
  also defines the same entry name. Do **not** require the field to be the active
  collect target or ``llm_settable``.
- Another skill's namespaced entries: skip.

Button-writable memory helpers live here (not on the skill catalog) so train
validation and runtime button intercepts share one schema rule set, separate
from LLM ``set_memory`` settability
(:func:`~rasa.mantle.skills.catalog.skill_settable_entry_names`).
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict

from rasa.mantle.memory.coercion import fit_to_field_type
from rasa.mantle.memory.field import MEMORY_FIELD_TYPE_CATEGORICAL, MemoryField
from rasa.mantle.memory.manager import PROJECT_NAMESPACE
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.skills.catalog import SkillCatalog

SET_MEMORY_PREFIX = "set:"
CONFIRM_TRUE = "set:memory.system.confirmation=true"
CONFIRM_FALSE = "set:memory.system.confirmation=false"
CONFIRM_PAYLOAD_PREFIX = "set:memory.system.confirmation="
_MEMORY_PREFIX = "memory."


class ParsedStaticSetMemoryPayload(BaseModel):
    """A validated static set-memory button payload."""

    model_config = ConfigDict(frozen=True)

    memory_key: str
    """Fully-qualified memory key (``{skill_id}.{entry_name}`` or
    ``project.{entry_name}``).
    """
    value: str
    """Literal value written on tap."""


class SetMemoryPayloadError(ValueError):
    """Raised when a ``set:`` payload is malformed."""


class InboundButtonPayloadKind(str, Enum):
    """How inbound user text relates to a static button payload."""

    TEXT = "text"
    SET_MEMORY = "set_memory"
    INVALID_SET_MEMORY = "invalid_set_memory"


class ConfirmationPayloadKind(str, Enum):
    """How inbound user text relates to the reserved confirmation key.

    Kept separate from :class:`InboundButtonPayloadKind`. The ``set:`` intercept
    treats every non-text kind as a memory write, and a confirmation tap is not
    one.

    ``not_confirmation`` is any other text, including a normal ``set:`` write
    and ``Set:`` with a capital S. That text keeps going, to the model or to a
    memory write. ``yes`` and ``no`` are exactly ``true`` and ``false``.
    ``other`` is this same key with any other value, such as ``yes``, ``1``,
    or ``True``. That tap is not a memory write and does not reach the model.
    """

    NOT_CONFIRMATION = "not_confirmation"
    YES = "yes"
    NO = "no"
    OTHER = "other"


class InboundButtonPayload(BaseModel):
    """Result of classifying inbound user text as a button payload."""

    model_config = ConfigDict(frozen=True)

    kind: InboundButtonPayloadKind
    parsed: ParsedStaticSetMemoryPayload | None = None


def is_set_memory_payload(payload: str) -> bool:
    """Return whether *payload* starts with the ``set:`` prefix.

    Prefix check only — not full grammar validation. Strings such as
    ``set: reminder`` are set-memory candidates and fail later in
    :func:`parse_static_set_memory_payload`. Case-sensitive: ``Set:`` is plain
    text.
    """
    return payload.startswith(SET_MEMORY_PREFIX)


def parse_static_set_memory_payload(payload: str) -> ParsedStaticSetMemoryPayload:
    """Parse a static ``set:`` button payload.

    Args:
        payload: Full payload string from ``responses.yml``.

    Returns:
        Parsed memory key and value.

    Raises:
        SetMemoryPayloadError: When *payload* is not plain text but does not
            match ``set:memory.<skill_id>.<entry_name>=<value>`` (or
            ``set:memory.project.<entry_name>=<value>``).
    """
    if not is_set_memory_payload(payload):
        raise SetMemoryPayloadError(
            f"Button payload {payload!r} is not a set-memory payload."
        )
    body = payload[len(SET_MEMORY_PREFIX) :]
    if "=" not in body:
        raise SetMemoryPayloadError(
            "Set-memory button payload must match "
            "'set:memory.<skill_id|project>.<entry_name>=<value>'."
        )
    ref_part, value = body.split("=", 1)
    if not value:
        raise SetMemoryPayloadError(
            "Set-memory button payload must include a non-empty value after '='."
        )
    ref_part = ref_part.strip()
    if ref_part.startswith("session."):
        raise SetMemoryPayloadError(
            "Legacy 'session.' set-memory refs are not supported; use 'memory.'."
        )
    if not ref_part.startswith(_MEMORY_PREFIX):
        raise SetMemoryPayloadError(
            "Set-memory button payload memory ref must start with 'memory.'."
        )
    skill_id_and_entry = ref_part[len(_MEMORY_PREFIX) :]
    if skill_id_and_entry.count(".") != 1:
        raise SetMemoryPayloadError(
            "Set-memory button payload memory ref must be "
            "'memory.<skill_id|project>.<entry_name>'."
        )
    skill_id, entry_name = skill_id_and_entry.split(".", 1)
    if not skill_id or not entry_name:
        raise SetMemoryPayloadError(
            "Set-memory button payload memory ref must be "
            "'memory.<skill_id|project>.<entry_name>'."
        )
    return ParsedStaticSetMemoryPayload(
        memory_key=f"{skill_id}.{entry_name}",
        value=value,
    )


def classify_inbound_button_payload(payload: str) -> InboundButtonPayload:
    """Classify inbound user text as plain text, valid ``set:``, or invalid ``set:``.

    Args:
        payload: User-message text as the channel delivered it (button tap
            or typed input).

    Returns:
        Classification. ``parsed`` is set only for
        :attr:`InboundButtonPayloadKind.SET_MEMORY`.
    """
    if not is_set_memory_payload(payload):
        return InboundButtonPayload(kind=InboundButtonPayloadKind.TEXT)
    try:
        parsed = parse_static_set_memory_payload(payload)
    except SetMemoryPayloadError:
        return InboundButtonPayload(kind=InboundButtonPayloadKind.INVALID_SET_MEMORY)
    return InboundButtonPayload(
        kind=InboundButtonPayloadKind.SET_MEMORY,
        parsed=parsed,
    )


def classify_confirmation_payload(payload: str) -> ConfirmationPayloadKind:
    """Classify inbound user text as a reserved confirmation tap, or not.

    Only the exact strings :data:`CONFIRM_TRUE` and :data:`CONFIRM_FALSE`
    agree or decline. Any other value on ``set:memory.system.confirmation=``,
    including ``yes``, ``1``, or ``True``, is
    :attr:`ConfirmationPayloadKind.OTHER`: it is not written to memory and
    cannot reach the model. ``Set:memory.system.confirmation=true`` does not
    start with ``set:``, so it stays typed text. The key is not a memory field.

    Args:
        payload: User-message text as the channel delivered it.

    Returns:
        The confirmation classification. Never a memory write.
    """
    if payload == CONFIRM_TRUE:
        return ConfirmationPayloadKind.YES
    if payload == CONFIRM_FALSE:
        return ConfirmationPayloadKind.NO
    if payload.startswith(CONFIRM_PAYLOAD_PREFIX):
        return ConfirmationPayloadKind.OTHER
    return ConfirmationPayloadKind.NOT_CONFIRMATION


def coerce_set_memory_button_value(raw_value: str, field: MemoryField) -> Any | None:
    """Coerce a ``set:`` button payload string to *field*'s type, or ``None``.

    Button payloads are always strings after the first ``=``. They are
    converted by :func:`~rasa.mantle.memory.coercion.fit_to_field_type`,
    so a payload is never accepted that the memory write would reject. A
    payload is authored, so a ``categorical`` payload must also name a declared
    value exactly: train-time validation reports near misses such as
    ``" rush"`` instead of letting them match ``rush``.
    """
    fitted, reason = fit_to_field_type(raw_value, field)
    if reason is not None:
        return None
    if field.type == MEMORY_FIELD_TYPE_CATEGORICAL and str(fitted) != raw_value:
        return None
    return fitted


def active_skill_can_write_set_memory(
    parsed: ParsedStaticSetMemoryPayload,
    *,
    active_skill_id: str | None,
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> bool:
    """Check whether the active skill may write *parsed* as an engine memory write.

    Does not require ``llm_settable`` or that the field is the active collect
    target. Skips another skill's namespaced entries. Uses the same declared-field
    rule as train validation.

    Args:
        parsed: Payload already parsed by :func:`parse_static_set_memory_payload`.
        active_skill_id: ``TrackerHandle.active_skill_id`` for this turn.
        skill_catalog: Loaded skill catalog (schemas).
        project_memory: Project ``memory.yml`` schema.

    Returns:
        ``True`` when the write should proceed; ``False`` to skip.
    """
    if active_skill_id is None:
        return False

    owner_id, entry_name = parsed.memory_key.split(".", 1)
    skill = skill_catalog.skill_by_id(active_skill_id)
    if skill is None:
        return False

    if owner_id == PROJECT_NAMESPACE:
        field = project_memory.fields.get(entry_name)
        if field is None:
            return False
        if field.writable_by and active_skill_id not in field.writable_by:
            return False
        return True

    if owner_id != active_skill_id:
        return False

    return entry_name in skill.memory.definition.all_fields()


def button_writable_memory_keys_for_skill(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
    observing_skill_id: str | None,
) -> frozenset[str]:
    """Return fully-qualified keys a ``set:`` button may write for one skill.

    **Schema-settable for engine button taps:** every declared skill field for
    *observing_skill_id*, plus project fields that skill may write (skips
    project entries whose ``writable_by`` excludes the observer). Does not
    require ``llm_settable`` or collect ownership.

    Distinct from:

    - :func:`~rasa.mantle.skills.catalog.skill_settable_entry_names` — LLM
      ``set_memory`` targets (``llm_settable`` ∪ collect-owned bare names).
    - This-turn writability — :func:`active_skill_can_write_set_memory`
      (declared own-skill and project fields against
      ``TrackerHandle.active_skill_id``).

    When *observing_skill_id* is ``None`` (no skill context), only project
    fields with empty ``writable_by`` are returned.
    """
    if observing_skill_id is None:
        return frozenset(
            f"{PROJECT_NAMESPACE}.{entry_name}"
            for entry_name, field in project_memory.fields.items()
            if not field.writable_by
        )

    skill = catalog.skills.get(observing_skill_id)
    if skill is None:
        return frozenset()

    keys: set[str] = set()

    for entry_name in skill.memory.definition.all_fields():
        keys.add(f"{observing_skill_id}.{entry_name}")

    for entry_name, field in project_memory.fields.items():
        if field.writable_by and observing_skill_id not in field.writable_by:
            continue
        keys.add(f"{PROJECT_NAMESPACE}.{entry_name}")

    return frozenset(keys)
