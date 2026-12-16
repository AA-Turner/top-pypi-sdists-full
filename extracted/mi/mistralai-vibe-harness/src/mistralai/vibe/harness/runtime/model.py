"""Shared validation behavior for serializable Runtime domain values."""

import dataclasses
import mmap
import os
import re
from collections.abc import Mapping
from enum import Enum
from pathlib import Path
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, ValidationError
from pydantic_core import from_json, to_json, to_jsonable_python

from .logging import get_logger

logger = get_logger(__name__)


class RuntimeModel(BaseModel):
    """Reject unknown fields in private Runtime checkpoints and port payloads."""

    model_config = ConfigDict(extra="forbid")


# A JSON string, matched whole, escapes included: what it holds never matches outside it.
JSON_STRING_PATTERN = rb'"(?:[^"\\]++|\\.)*+"'


def read_without_string_field(path: Path, key: str) -> bytes:
    """The JSON object saved at ``path``, with the string value of its top-level ``key``
    replaced by ``""``.

    The file is mapped, so the value is never copied into memory. ``key`` must be a field of
    the top-level object that comes before any nested object with a field of the same name.
    A value inside a JSON string never matches: its quotes are escaped. Blocking.
    """
    with path.open("rb") as handle:
        if os.fstat(handle.fileno()).st_size == 0:
            return b""
        with mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as data:
            field = re.compile(
                rb'"' + re.escape(key.encode()) + rb'"\s*:\s*(' + JSON_STRING_PATTERN + rb")"
            )
            match = field.search(data)
            if match is None:
                return data[:]
            begin, end = match.span(1)
            return data[:begin] + b'""' + data[end:]


def saved_state_json(value: BaseModel) -> bytes:
    """``value`` as the JSON bytes a saved file holds, the same as ``model_dump_json()``, with
    the unknown fields its read kept: a field a newer build saved survives this build's save
    (ADR 0050).

    Not ``model_dump_json``: its str takes four bytes per character once one character is
    above U+FFFF, and encoding it copies the whole state once more.
    """
    if not _unknown_fields_lent:
        # No read in this process kept an unknown field: skip the walk, which costs a few times
        # the dump on every save of a long Session.
        return type(value).__pydantic_serializer__.to_json(value)
    dumped = value.model_dump(mode="json")
    _add_unknown_fields(value, dumped)
    # The JSON dump keeps a non-finite float as a float, which ``model_dump_json`` writes as its
    # model says.
    return to_json(dumped, inf_nan_mode=value.model_config.get("ser_json_inf_nan", "null"))


def validate_carried_state[ModelT: BaseModel](model: type[ModelT], data: object) -> ModelT:
    """Read forward-only state that is never written back with ``saved_state_json``, such as a
    Continuation State: an older build never reads a newer one's (ADR 0050).

    State the strict read accepts is returned as read, without the reads and the walk that lend
    unknown fields: a model that keeps unknown fields by design holds them already. Only state the
    strict read refuses, after a release removed a field, is read as ``validate_saved_state``
    reads it, so a model that keeps unknown fields, such as an MCP tool's extra metadata, still
    keeps them. ``data`` is decoded data, not JSON text.
    """

    try:
        return model.model_validate(data)
    except ValidationError:
        # The strict read runs once more there: only the first run after such a release does.
        return validate_saved_state(model, data)


def validate_saved_state[ModelT: BaseModel](
    model: type[ModelT], value: str | bytes | object
) -> ModelT:
    """Read saved state that another build may have saved, keeping the fields this build lacks.

    An older build may have saved a field this build removed, and a newer build a field this
    build never had (ADR 0050). The reader cannot tell the two apart and keeps both, at every
    depth, even in a model that forbids or ignores unknown fields: the model reads as it would
    without them, and ``saved_state_json`` writes them back. A model's own dump omits them,
    except where the model keeps unknown fields by design, such as an MCP tool's extra metadata.
    Only unknown fields are tolerated: a missing required field or a wrong type still fails, as
    long as a saved field's value tells the members of each union in the state apart
    (``ambiguous_saved_unions`` checks it). ``value`` is JSON text, or the data JSON decodes to.
    A read that fails raises the strict read's error.
    """

    def validate(data: object, extra: Literal["ignore", "allow"] | None = None) -> ModelT:
        return model.model_validate(data, extra=extra)

    data = value
    if isinstance(value, str | bytes):
        # Every read below runs on the decoded data, so the models they build share its
        # strings: one decoded copy of the file, not one per read.
        try:
            data = from_json(value)
        except ValueError:
            # The strict read's error for text that is not JSON.
            return model.model_validate_json(value)
    try:
        # State with no field this build removed reads exactly as it always did.
        state = validate(data)
        strict_read_failed = False
    except ValidationError as strict_error:
        try:
            state = validate(data, extra="ignore")
        except Exception:
            raise strict_error from None
        strict_read_failed = True
    if strict_read_failed:
        # A rename without a mover now reads as the default: name each dropped field, never its
        # value.
        logger.warning(
            "saved_state_unknown_fields_ignored",
            model=model.__name__,
            paths=_ignored_paths(state, data),
        )
    # Ignoring unknown fields picks the union member a strict read picks, when a
    # saved field's value tells the members apart (ADR 0050). Allowing them can pick
    # a smaller member from JSON text (pydantic 2.13), which takes the right member's
    # fields as unknown ones, so the reads run on decoded data, and the allow read only
    # lends each model its unknown fields where both reads chose the same types.
    try:
        kept = validate(data, extra="allow")
    except Exception as error:
        logger.warning(
            "saved_state_kept_fields_dropped",
            model=model.__name__,
            error_type=type(error).__name__,
        )
        return state
    # Fast path: when the strict/ignore read and the allow read produce the same model,
    # there are no unknown fields to lend, so skip the walk. pydantic __eq__ compares
    # __pydantic_extra__ (empty when there are no unknown fields) and nested models,
    # so it correctly detects the common case with no work to do.
    if state == kept:
        return state
    _restore_kept_fields(state, kept)
    return state


def keep_unknown_fields[ModelT: BaseModel](
    value: ModelT, saved: BaseModel | None, *, nested: bool = False
) -> ModelT:
    """``value``, a model built to replace ``saved``, holding the unknown fields that
    ``validate_saved_state`` kept for ``saved`` itself, so that ``saved_state_json`` writes
    them back.

    Only ``saved``'s own fields, unless ``nested``: then also those of each model nested in
    ``value`` at the place, by field name and dictionary key, of a saved model of the same type.
    A list item is matched by nothing, since a rebuilt list may hold other items at an index.
    """
    pending: list[tuple[object, object]] = [(value, saved)]
    while pending:
        target, source = pending.pop()
        if target is source or type(target) is not type(source):
            continue
        if isinstance(target, BaseModel) and isinstance(source, BaseModel):
            unknown = vars(source).get(_UNKNOWN_FIELDS)
            if unknown:
                vars(target)[_UNKNOWN_FIELDS] = dict(unknown)
            if nested:
                pending.extend(
                    (target.__dict__.get(name), source.__dict__.get(name))
                    for name in type(target).model_fields
                )
        elif isinstance(target, dict) and isinstance(source, dict):
            pending.extend((item, source[key]) for key, item in target.items() if key in source)
    return value


def saved_unknown_fields(value: BaseModel | None) -> dict[str, object] | None:
    """Unknown fields ``validate_saved_state`` kept directly on ``value``, or ``None``."""
    unknown = None if value is None else vars(value).get(_UNKNOWN_FIELDS)
    return dict(unknown) if unknown else None


def restore_unknown_fields[ModelT: BaseModel](
    value: ModelT, fields: Mapping[str, object] | None
) -> ModelT:
    """Attach previously extracted unknown fields onto ``value`` (ADR 0050)."""
    if fields:
        vars(value)[_UNKNOWN_FIELDS] = dict(fields)
    return value


def has_unknown_fields(value: BaseModel) -> bool:
    """Whether ``value`` or a nested model holds unknown fields ``validate_saved_state`` kept."""
    if not _unknown_fields_lent:
        return False
    pending: list[BaseModel] = [value]
    while pending:
        item = pending.pop()
        if vars(item).get(_UNKNOWN_FIELDS):
            return True
        for field in item.__dict__.values():
            if isinstance(field, BaseModel):
                pending.append(field)
            elif isinstance(field, list | tuple | Mapping):
                vals = field.values() if isinstance(field, Mapping) else field
                pending.extend(v for v in vals if isinstance(v, BaseModel))
    return False


def without_unknown_fields[ModelT: BaseModel](value: ModelT) -> ModelT:
    """``value`` holding none of the unknown fields ``validate_saved_state`` kept, at any depth:
    a copy of a saved model carries them, and a model built from that copy to replace another
    saved model must not write them back."""
    pending: list[object] = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, BaseModel):
            vars(item).pop(_UNKNOWN_FIELDS, None)
            pending.extend(item.__dict__.get(name) for name in type(item).model_fields)
        elif isinstance(item, Mapping):
            pending.extend(item.values())
        elif isinstance(item, list | tuple):
            pending.extend(item)
    return value


def _ignored_paths(state: BaseModel, data: object) -> list[str]:
    """The paths in ``data`` of the fields that ``state`` dropped where its model refuses them.

    Read from the member each union chose, so a field of the chosen member is never named, and as
    paths in the saved data, without union member names.
    """
    paths: list[str] = []
    pending: list[tuple[object, object, tuple[str | int, ...]]] = [(state, data, ())]
    while pending:
        target, source, path = pending.pop()
        if isinstance(target, BaseModel) and isinstance(source, Mapping):
            names = _field_names_by_key(type(target))
            for key, item in source.items():
                name = names.get(key)
                if name is not None:
                    pending.append((target.__dict__.get(name), item, (*path, key)))
                elif target.model_config.get("extra") == "forbid":
                    paths.append(".".join(map(str, (*path, key))))
        elif dataclasses.is_dataclass(target) and not isinstance(target, type):
            if isinstance(source, Mapping):
                pending.extend(
                    (getattr(target, field.name), source[field.name], (*path, field.name))
                    for field in dataclasses.fields(target)
                    if field.name in source
                )
        elif isinstance(target, Mapping) and isinstance(source, Mapping):
            # A JSON key is text, read back as an int, a UUID or an enum key.
            saved = {str(key): item for key, item in source.items()}
            for key, item in target.items():
                saved_key = str(key.value if isinstance(key, Enum) else key)
                if saved_key in saved:
                    pending.append((item, saved[saved_key], (*path, saved_key)))
        elif isinstance(target, list | tuple) and isinstance(source, list | tuple):
            if len(target) == len(source):
                pending.extend(
                    (item, raw, (*path, index))
                    for index, (item, raw) in enumerate(zip(target, source, strict=True))
                )
    return sorted(paths)


def _saved_key(key: object) -> str:
    """The text a map key is saved as in JSON: ``1`` as "1", ``True`` as "true"."""
    jsonable = to_jsonable_python(key)
    return jsonable if isinstance(jsonable, str) else to_json(jsonable).decode()


def _field_names_by_key(model: type[BaseModel]) -> dict[object, str]:
    """Each key a saved value of ``model`` may use for a field, with that field's name."""
    names: dict[object, str] = {}
    for name, field in model.model_fields.items():
        names[name] = name
        names.update((alias, name) for alias in (field.alias, field.serialization_alias) if alias)
        aliases = field.validation_alias
        choices = aliases.choices if isinstance(aliases, AliasChoices) else [aliases]
        names.update((choice, name) for choice in choices if isinstance(choice, str))
    return names


# Where a model that forbids or ignores unknown fields holds the ones its saved state had.
_UNKNOWN_FIELDS = "__saved_state_unknown_fields__"
# Whether a read in this process lent a model unknown fields; until one does, no model holds any
# that its own dump leaves out.
_unknown_fields_lent = False


def _restore_kept_fields(state: BaseModel, kept: BaseModel) -> None:
    global _unknown_fields_lent
    pending: list[tuple[object, object]] = [(state, kept)]
    while pending:
        target, source = pending.pop()
        # Both reads reuse a model instance passed in the input: nothing to lend there. Where the
        # two reads chose different types, the kept fields are lost, never misplaced.
        if target is source or type(target) is not type(source):
            continue
        if isinstance(target, BaseModel) and isinstance(source, BaseModel):
            unknown = source.__pydantic_extra__
            if unknown is not None and target.model_config.get("extra") == "allow":
                object.__setattr__(target, "__pydantic_extra__", dict(unknown))
                object.__setattr__(
                    target, "__pydantic_fields_set__", target.model_fields_set | unknown.keys()
                )
            elif unknown:
                # Out of the model's fields, its dump, its equality and its hash, but carried by
                # its copies: the model reads and compares as it would without them.
                vars(target)[_UNKNOWN_FIELDS] = dict(unknown)
                _unknown_fields_lent = True
            pending.extend(
                (target.__dict__.get(name), source.__dict__.get(name))
                for name in type(target).model_fields
            )
        elif dataclasses.is_dataclass(target) and not isinstance(target, type):
            pending.extend(
                (getattr(target, field.name), getattr(source, field.name))
                for field in dataclasses.fields(target)
            )
        elif isinstance(target, dict) and isinstance(source, dict):
            pending.extend((value, source[key]) for key, value in target.items() if key in source)
        elif isinstance(target, list | tuple) and isinstance(source, list | tuple):
            if len(target) == len(source):
                pending.extend(zip(target, source, strict=True))


def _add_unknown_fields(value: BaseModel, dumped: dict[str, Any]) -> bool:
    """Add to ``dumped``, the JSON-mode dump of ``value``, the unknown fields its models hold.

    A model's own dump omits them where its model forbids or ignores them, and omits a model that
    holds some where its field leaves that model out as a default: such a model is written with
    them. A value whose dump does not have the shape of the value, such as a field
    with its own serializer, is left as dumped. True when a field was added.
    """
    added = False
    pending: list[tuple[object, object]] = [(value, dumped)]
    while pending:
        target, saved = pending.pop()
        if isinstance(target, BaseModel) and isinstance(saved, dict):
            names = _field_names_by_key(type(target))
            pending.extend(
                (target.__dict__.get(name), item)
                for key, item in saved.items()
                if (name := names.get(key)) is not None
            )
            for name, key in _default_omitting_fields(type(target)):
                omitted = target.__dict__.get(name)
                if key not in saved and isinstance(omitted, BaseModel):
                    omitted_dump = omitted.model_dump(mode="json")
                    if _add_unknown_fields(omitted, omitted_dump):
                        saved[key] = omitted_dump
                        added = True
            for key, item in target.__dict__.get(_UNKNOWN_FIELDS, {}).items():
                if key not in saved:
                    saved[key] = item
                    added = True
        elif dataclasses.is_dataclass(target) and not isinstance(target, type):
            if isinstance(saved, dict):
                pending.extend(
                    (getattr(target, field.name), saved[field.name])
                    for field in dataclasses.fields(target)
                    if field.name in saved
                )
        elif isinstance(target, Mapping) and isinstance(saved, dict):
            for key, item in target.items():
                saved_key = _saved_key(key)
                if saved_key in saved:
                    pending.append((item, saved[saved_key]))
        elif isinstance(target, list | tuple) and isinstance(saved, list):
            if len(target) == len(saved):
                pending.extend(zip(target, saved, strict=True))
    return added


def _default_omitting_fields(model: type[BaseModel]) -> tuple[tuple[str, str], ...]:
    """The name and dump key of each field of ``model`` that its dump may leave out as a default."""
    by_alias = model.model_config.get("serialize_by_alias")
    return tuple(
        (name, field.serialization_alias if by_alias and field.serialization_alias else name)
        for name, field in model.model_fields.items()
        if field.exclude_if is not None and not field.exclude
    )


__all__ = [
    "JSON_STRING_PATTERN",
    "RuntimeModel",
    "has_unknown_fields",
    "keep_unknown_fields",
    "read_without_string_field",
    "restore_unknown_fields",
    "saved_state_json",
    "saved_unknown_fields",
    "validate_carried_state",
    "validate_saved_state",
    "without_unknown_fields",
]
