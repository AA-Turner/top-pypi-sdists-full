"""Shared validation behavior for serializable Runtime domain values."""

import dataclasses
from collections.abc import Mapping
from enum import Enum
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, ValidationError
from pydantic_core import from_json

from .logging import get_logger

logger = get_logger(__name__)


class RuntimeModel(BaseModel):
    """Reject unknown fields in private Runtime checkpoints and port payloads."""

    model_config = ConfigDict(extra="forbid")


def validate_saved_state[ModelT: BaseModel](
    model: type[ModelT], value: str | bytes | object
) -> ModelT:
    """Read state an older build saved, ignoring the fields this build no longer has.

    A newer build reads the state of every older build still running (ADR 0050).
    A field the older build saved and this build removed is dropped at every
    depth, even in a model that forbids unknown fields. A model that keeps
    unknown fields, such as an MCP tool's extra metadata, still keeps them.
    Only unknown fields are tolerated: a missing required field or a wrong type
    still fails, as long as a saved field's value tells the members of each
    union in the state apart (``ambiguous_saved_unions`` checks it). ``value`` is
    JSON text, or the data JSON decodes to. A read that fails raises the strict
    read's error.
    """

    def validate(data: object, extra: Literal["ignore", "allow"] | None = None) -> ModelT:
        if isinstance(data, str | bytes):
            return model.model_validate_json(data, extra=extra)
        return model.model_validate(data, extra=extra)

    try:
        # State with no field this build removed reads exactly as it always did.
        return validate(value)
    except ValidationError as error:
        strict_error = error
    try:
        state = validate(value, extra="ignore")
    except Exception:
        raise strict_error from None
    data = from_json(value) if isinstance(value, str | bytes) else value
    # A rename without a mover now reads as the default: name each dropped field, never its value.
    logger.warning(
        "saved_state_unknown_fields_ignored",
        model=model.__name__,
        paths=_ignored_paths(state, data),
    )
    # Ignoring unknown fields picks the union member a strict read picks, when a
    # saved field's value tells the members apart (ADR 0050). Allowing them can pick
    # a smaller member from JSON text (pydantic 2.13), which takes the right member's
    # fields as unknown ones, so that read runs on decoded data and only lends the
    # unknown fields of the models that keep theirs.
    try:
        kept = validate(data, extra="allow")
    except Exception as error:
        logger.warning(
            "saved_state_kept_fields_dropped",
            model=model.__name__,
            error_type=type(error).__name__,
        )
        return state
    _restore_kept_fields(state, kept)
    return state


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


def _field_names_by_key(model: type[BaseModel]) -> dict[object, str]:
    """Each key a saved value of ``model`` may use for a field, with that field's name."""
    names: dict[object, str] = {}
    for name, field in model.model_fields.items():
        names[name] = name
        if field.alias is not None:
            names[field.alias] = name
        aliases = field.validation_alias
        choices = aliases.choices if isinstance(aliases, AliasChoices) else [aliases]
        names.update((choice, name) for choice in choices if isinstance(choice, str))
    return names


def _restore_kept_fields(state: BaseModel, kept: BaseModel) -> None:
    pending: list[tuple[object, object]] = [(state, kept)]
    while pending:
        target, source = pending.pop()
        # Where the two reads chose different types, the kept fields are lost, never misplaced.
        if type(target) is not type(source):
            continue
        if isinstance(target, BaseModel) and isinstance(source, BaseModel):
            unknown = source.__pydantic_extra__
            if unknown is not None and target.model_config.get("extra") == "allow":
                object.__setattr__(target, "__pydantic_extra__", dict(unknown))
                object.__setattr__(
                    target, "__pydantic_fields_set__", target.model_fields_set | unknown.keys()
                )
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


__all__ = ["RuntimeModel", "validate_saved_state"]
