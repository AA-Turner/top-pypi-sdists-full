"""Coerce an untyped value to a memory field's declared type.

Lives next to :class:`~rasa.mantle.memory.field.MemoryField` so the memory
manager, the correction package and the settable-write path can all import it
without importing each other.
"""

from __future__ import annotations

import dataclasses
import functools
import json
import math
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, PydanticUserError, TypeAdapter
from pydantic_core import PydanticSerializationError

from rasa.mantle.constants import TOOL_TYPE_CACHE_SIZE
from rasa.mantle.memory.field import (
    MEMORY_FIELD_TYPE_ANY,
    MEMORY_FIELD_TYPE_BOOL,
    MEMORY_FIELD_TYPE_CATEGORICAL,
    MEMORY_FIELD_TYPE_FLOAT,
    MEMORY_FIELD_TYPE_INT,
    MEMORY_FIELD_TYPE_JSON,
    MEMORY_FIELD_TYPE_LIST,
    MEMORY_FIELD_TYPE_TEXT,
    MemoryField,
    has_valid_declaration,
    is_known_memory_type,
)

_NOT_ALLOWED_REASON = "is not an allowed value"

# Fields whose stored value is JSON, so a model, dataclass, date or Decimal inside
# one is stored as its JSON form. ``text`` and ``categorical`` fields still refuse
# them.
_JSON_STORED_TYPES = frozenset(
    {MEMORY_FIELD_TYPE_JSON, MEMORY_FIELD_TYPE_LIST, MEMORY_FIELD_TYPE_ANY, ""}
)


def fit_to_field_type(value: Any, field: MemoryField) -> tuple[Any, str | None]:
    """Return *value* converted to *field*'s declared type, or why it does not fit.

    Conversion is lossless only. Strings, numbers and booleans are converted
    by :func:`coerce_to_field_type` (``"4"`` or ``4.0`` for an integer,
    ``"yes"`` for a boolean, ``4109`` for text), a ``categorical`` value
    matches one of its ``enum_values`` ignoring case and surrounding spaces,
    returning the declared value (a whole-number float such as ``3.0`` names
    the integer member ``3``), and the text of a JSON object or array is
    parsed for a ``list`` or ``json`` field (``'[1, 2]'`` for a list). Anything
    still of the wrong type (``4.5`` for an integer, ``"a,b"`` for a list), a
    non-finite number, or a value outside ``enum_values`` does not fit.

    ``None`` always fits: it clears the field. Fields typed ``any`` (or with
    no type) accept every value. A ``categorical`` field without
    ``enum_values`` has no allowed value, so it accepts only ``None``.

    An ``Enum`` member is stored as its ``value`` in every field. For a ``json``,
    ``list`` or ``any`` field, a Pydantic model or dataclass instance is stored
    as its JSON-mode dump, a ``datetime`` or ``date`` as its ISO 8601 text and a
    ``Decimal`` as its text, including inside a list or object, so reads return
    plain JSON. A ``text`` or ``categorical`` field refuses such an instance.

    Args:
        value: Value about to be written.
        field: Declaration of the field being written.

    Returns:
        ``(converted_value, None)`` when the value fits, or
        ``(value, reason)`` with a short reason such as ``"must be an integer"``.
    """
    value = _with_plain_typed_objects(value, field)
    if _always_fits(value, field):
        return value, None
    if not has_valid_declaration(field):
        return value, _declaration_reason(field)
    if field.type == MEMORY_FIELD_TYPE_CATEGORICAL:
        return _allowed_categorical_value(field, value)
    if field.type in {MEMORY_FIELD_TYPE_LIST, MEMORY_FIELD_TYPE_JSON} and isinstance(
        value, str
    ):
        return _fit_json_text(value, field)
    coerced = coerce_to_field_type(value, field)
    return coerced, _type_mismatch(field.type, coerced)


def _with_plain_typed_objects(value: Any, field: MemoryField) -> Any:
    """Return *value* with its typed objects replaced by plain values.

    A value nested too deeply to walk is returned unchanged, so its models are
    refused by the JSON check instead of crashing the write.
    """
    if isinstance(value, Enum):
        return value.value
    if field.type not in _JSON_STORED_TYPES:
        return value
    try:
        return _plain_json(value, active=set())
    except RecursionError:
        return value


def _plain_json(value: Any, active: set[int]) -> Any:
    """Return *value* with ``Enum`` members, models, dates and decimals made JSON.

    A container with nothing to replace is returned as the same object.

    A container already on the walk (a list that contains itself) is returned as
    it is, so the JSON check reports it rather than recursing forever. A depth
    limit would not do here: a container that holds itself twice would take
    exponential time to reach it.
    """
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if _is_model_instance(value):
        return _model_as_json(value)
    if not isinstance(value, (list, dict)) or id(value) in active:
        return value
    active.add(id(value))
    try:
        if isinstance(value, list):
            items = [_plain_json(item, active) for item in value]
            changed = any(new is not old for new, old in zip(items, value))
            return items if changed else value
        entries = {key: _plain_json(item, active) for key, item in value.items()}
        changed = any(entries[key] is not item for key, item in value.items())
        return entries if changed else value
    finally:
        active.discard(id(value))


def _is_model_instance(value: Any) -> bool:
    """Return whether *value* is a Pydantic model or a dataclass instance."""
    if isinstance(value, type):
        return False
    return isinstance(value, BaseModel) or dataclasses.is_dataclass(value)


def _model_as_json(value: Any) -> Any:
    """Return the JSON-mode dump of a model, or *value* itself if it cannot be dumped.

    Keeping the instance lets the JSON check refuse it with a reason, instead of
    the write failing with an exception.
    """
    try:
        # The schema names properties by alias, so the stored value keeps the
        # shape the LLM sent and the model can validate it again.
        return _json_adapter(type(value)).dump_python(value, mode="json", by_alias=True)
    except (PydanticSerializationError, PydanticUserError):
        return value


@functools.lru_cache(maxsize=TOOL_TYPE_CACHE_SIZE)
def _json_adapter(model_type: type[Any]) -> TypeAdapter[Any]:
    """Return a cached adapter for a model type, which is costly to build."""
    return TypeAdapter(model_type)


def value_as_stored(value: Any, field: MemoryField) -> Any:
    """Return *value* as a write to *field* would store it, or unchanged if refused.

    For comparing a proposed value with the stored one, so that ``'["a"]'`` or
    ``" Lost "`` is seen as the list or the declared value it would become.

    Args:
        value: Value about to be written.
        field: Declaration of the field being written.

    Returns:
        The fitted value, or *value* itself when it does not fit.
    """
    fitted, reason = fit_to_field_type(value, field)
    return value if reason is not None else fitted


def unconverted_type_mismatch(value: Any, field: MemoryField) -> str | None:
    """Return why *value* does not fit *field* as it is, or ``None`` when it does.

    The strict counterpart to :func:`fit_to_field_type`, for values used
    without passing through a memory write: a value that would only fit after
    conversion (``"4"`` for an ``int``, ``"Lost"`` for categorical ``lost``)
    does not fit. JSON text for a ``list`` or ``json`` field is not parsed
    either. ``None`` always fits, and so does anything for a field typed
    ``any``. A ``categorical`` field without ``enum_values``, or a field with an
    unknown type, accepts only ``None``.

    Args:
        value: Value to check.
        field: Declaration of the field the value is for.

    Returns:
        ``None`` when the value fits unchanged, else a short reason such as
        ``"must be an integer"`` or ``"is not an allowed value"``.
    """
    if _always_fits(value, field):
        return None
    if not has_valid_declaration(field):
        return _declaration_reason(field)
    if field.type == MEMORY_FIELD_TYPE_CATEGORICAL:
        return None if is_declared_enum_member(value, field) else _NOT_ALLOWED_REASON
    return _type_mismatch(field.type, value)


def is_declared_enum_member(value: Any, field: MemoryField) -> bool:
    """Return whether *value* is one of *field*'s ``enum_values``, by type and value.

    Python's ``in`` treats ``True == 1`` and ``1.0 == 1`` as equal, so it would
    let a boolean or a float stand in for an integer member and store a value
    that is not the declared one. Here the type must match too. A field without
    ``enum_values`` has no members, so nothing is one.

    Args:
        value: Value to look up.
        field: Declaration of the ``categorical`` field.

    Returns:
        ``True`` when *value* equals one of the field's ``enum_values`` with the
        same type.
    """
    return any(
        type(allowed) is type(value) and allowed == value
        for allowed in field.enum_values
    )


def coerce_to_field_type(value: Any, field: MemoryField) -> Any:
    """Coerce an LLM-supplied *value* to the field's declared type.

    A boolean field may arrive as the string ``"true"``, because one schema
    value covers fields of different types.
    Coercion is best-effort: on any failure the original value is returned and
    the producer or validator decides whether to accept it. A non-finite float
    (``NaN``, infinity) is left unchanged too, so a caller can refuse it
    instead of storing a value strict JSON cannot round-trip.
    """
    if isinstance(value, float) and not math.isfinite(value):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _coerce_number(value, field)
    if not isinstance(value, str):
        return value
    declared = field.type
    text = value.strip()
    try:
        if declared == "bool":
            lowered = text.lower()
            if lowered in {"true", "yes", "1"}:
                return True
            if lowered in {"false", "no", "0"}:
                return False
            return value
        if declared == MEMORY_FIELD_TYPE_INT:
            return int(text)
        if declared == "float":
            number = float(text)
            if not math.isfinite(number):
                return value
            return number
    except (TypeError, ValueError):
        return value
    return value


def _allowed_categorical_value(
    field: MemoryField, value: Any
) -> tuple[Any, str | None]:
    """Return the allowed value *value* names, matching text without case.

    A whole-number float is read as the integer, as it is for an ``int`` field,
    so ``3.0`` names ``3``, and text members spelled ``"3.0"`` or ``"3"``
    alike; a boolean never names a member of another type.
    """
    if is_declared_enum_member(value, field):
        return value, None
    if isinstance(value, bool):
        return value, _NOT_ALLOWED_REASON
    spellings = [value]
    if isinstance(value, float) and value.is_integer():
        whole_number = int(value)
        if is_declared_enum_member(whole_number, field):
            return whole_number, None
        spellings.append(whole_number)
    for spelling in spellings:
        wanted = str(spelling).strip().casefold()
        for allowed in field.enum_values:
            if str(allowed).strip().casefold() == wanted:
                return allowed, None
    return value, _NOT_ALLOWED_REASON


def _fit_json_text(text: str, field: MemoryField) -> tuple[Any, str | None]:
    """Parse *text* for a ``list`` or ``json`` field and check the result.

    The channel and tool paths both deliver structured values as text, and a
    bare string is never valid for these types, so parsing cannot change the
    meaning of a value that was already acceptable.
    """
    try:
        parsed = json.loads(text)
    except (ValueError, RecursionError):
        # RecursionError: a deeply nested payload must be refused, not crash the turn.
        return text, _type_mismatch(field.type, text)
    reason = _type_mismatch(field.type, parsed)
    return (text, reason) if reason is not None else (parsed, None)


def _always_fits(value: Any, field: MemoryField) -> bool:
    """Return whether a null, or any value for an untyped field, needs no check."""
    return value is None or field.type in {MEMORY_FIELD_TYPE_ANY, ""}


def _declaration_reason(field: MemoryField) -> str:
    """Return why a field with an invalid declaration can hold no value."""
    if not is_known_memory_type(field.type):
        return f"cannot be stored, because the field has an unknown type {field.type!r}"
    return "cannot be stored, because the field declares no enum_values"


def _type_mismatch(field_type: str, value: Any) -> str | None:
    """Return why *value* does not fit *field_type*, or ``None`` when it does."""
    if field_type == MEMORY_FIELD_TYPE_TEXT and not isinstance(value, str):
        return "must be text"
    if field_type == MEMORY_FIELD_TYPE_INT and (
        isinstance(value, bool) or not isinstance(value, int)
    ):
        return "must be an integer"
    if field_type == MEMORY_FIELD_TYPE_FLOAT and is_non_finite_float(value):
        return "must be a finite number"
    if field_type == MEMORY_FIELD_TYPE_FLOAT and (
        isinstance(value, bool) or not isinstance(value, (int, float))
    ):
        return "must be a number"
    if field_type == MEMORY_FIELD_TYPE_BOOL and not isinstance(value, bool):
        return "must be true or false"
    if field_type == MEMORY_FIELD_TYPE_LIST and not isinstance(value, list):
        return "must be a list"
    if field_type == MEMORY_FIELD_TYPE_JSON and not isinstance(value, (dict, list)):
        return "must be JSON"
    if field_type in {MEMORY_FIELD_TYPE_LIST, MEMORY_FIELD_TYPE_JSON}:
        return _json_content_problem(value)
    return None


def _json_content_problem(value: Any) -> str | None:
    """Return why *value* cannot round-trip as JSON, or ``None`` when it can.

    Memory values are stored in tracker events that are serialized to JSON and
    replayed, so every item must survive that unchanged: only text, numbers
    (finite), booleans, ``None``, lists, and objects with text keys. A tuple or
    an int key would silently come back as a list or a text key, and a set or
    a datetime would fail later, at persistence, instead of at the write.

    Walks the containers with an explicit stack, so a deeply nested value
    cannot exhaust the recursion limit. A container is on the ``active`` path
    from when it is entered until all its children are done, so a value that
    contains itself is refused while one shared between branches is not.
    """
    active: set[int] = set()
    pending: list[tuple[Any, bool]] = [(value, False)]
    while pending:
        item, leaving = pending.pop()
        if leaving:
            active.discard(id(item))
        elif isinstance(item, (dict, list)):
            if id(item) in active:
                return "must not contain itself"
            problem = _bad_key(item) if isinstance(item, dict) else None
            if problem is not None:
                return problem
            active.add(id(item))
            pending.append((item, True))
            children = item.values() if isinstance(item, dict) else item
            pending.extend((child, False) for child in children)
        elif isinstance(item, float):
            if not math.isfinite(item):
                return "must not contain NaN or infinity"
        elif item is not None and not isinstance(item, (str, int)):
            return f"must contain only JSON values (found {type(item).__name__})"
    return None


def _bad_key(mapping: dict[Any, Any]) -> str | None:
    """Return why *mapping* has a key JSON cannot keep as it is, or ``None``."""
    for key in mapping:
        if not isinstance(key, str):
            return f"must contain only JSON values (found a {type(key).__name__} key)"
    return None


def _coerce_number(value: int | float, field: MemoryField) -> Any:
    """Store a number as text, or read a whole-number float as an integer."""
    if field.type == MEMORY_FIELD_TYPE_TEXT:
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)
    if (
        field.type == MEMORY_FIELD_TYPE_INT
        and isinstance(value, float)
        and value.is_integer()
    ):
        return int(value)
    return value


def is_non_finite_float(value: Any) -> bool:
    """Return whether *value* is a non-finite float, including as text.

    ``"nan"`` and ``"inf"`` count, because :func:`float` accepts them and a
    later write would persist ``NaN`` or ``Infinity``. Text that is not a
    number does not count; that is a plain type mismatch.
    """
    if isinstance(value, bool):
        return False
    if isinstance(value, float):
        return not math.isfinite(value)
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return False
        return not math.isfinite(number)
    return False
