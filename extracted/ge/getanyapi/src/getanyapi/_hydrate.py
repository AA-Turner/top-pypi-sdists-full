"""Tolerant response hydration for generated Python SKU models.

The AnyAPI gateway owns schema normalization, but canonical SKU output schemas
still evolve (for example, relaxing a required field to nullable/optional,
adding a new enum value, or widening a field type). A pinned Python SDK must
never crash a caller's paid run with a Pydantic ``ValidationError`` when a SKU
data payload drifts from the schema snapshot baked into that release.

The gateway transport envelope (``provider``, ``costUsd``, ``items``,
``replayed``, ``output.found``, and the unretained-replay guard) remains
strictly validated; only the SKU data payload and paginated item models fall
back to recursive ``model_construct`` hydration when ``model_validate`` raises
``ValidationError``.
"""

from __future__ import annotations

import types
from typing import Annotated, Any, TypeVar, Union, cast, get_args, get_origin

from pydantic import BaseModel, ValidationError
from pydantic_core import PydanticUndefined

from .types import (
    AnyBareRunResult,
    AnyRunResult,
    BareRunResult,
    OutputFound,
    RunResult,
)

__all__ = [
    "hydrate_model",
    "parse_bare_run_result",
    "parse_run_result",
]

M = TypeVar("M", bound=BaseModel)
_NONE_TYPE = type(None)
_UNION_ORIGINS = (Union, types.UnionType)


def _set_fields(instance: BaseModel, values: dict[str, Any]) -> None:
    """Populate fields directly without validation or kwarg-name collisions."""
    for name, val in values.items():
        object.__setattr__(instance, name, val)


def _attach_extra(instance: BaseModel, extras: dict[str, Any]) -> None:
    """Attach extra wire keys onto an open ``BaseModel`` instance."""
    if instance.__pydantic_extra__ is None:
        object.__setattr__(instance, "__pydantic_extra__", dict(extras))
    else:
        instance.__pydantic_extra__.update(extras)


def _construct_envelope(
    target_cls: type[M],
    source: BaseModel,
    output_value: Any,
) -> M:
    """Copy a validated generic envelope onto its typed sibling with hydrated output."""
    fields_set = set(source.model_fields_set)
    values: dict[str, Any] = {
        name: getattr(source, name)
        for name in source.__class__.model_fields
        if name != "output"
    }
    values["output"] = output_value
    instance = target_cls.model_construct(_fields_set=fields_set)
    _set_fields(instance, values)
    extra = source.model_extra
    if extra and target_cls.model_config.get("extra") == "allow":
        _attach_extra(instance, extra)
    return instance


def parse_run_result(raw: dict[str, Any], data_model: type[M]) -> RunResult[M]:
    """Parse a found-data run response, hydrating ``data`` tolerantly on schema drift.

    Valid responses take the fast ``RunResult[data_model].model_validate`` path.
    Unretained idempotent replays still raise ``AnyAPIError``; malformed
    transport envelopes (missing ``items``, wrong ``provider``, invalid
    ``found`` wrapper) still raise ``ValidationError``.
    """
    typed_cls = RunResult[data_model]  # type: ignore[valid-type]
    try:
        return typed_cls.model_validate(raw)
    except ValidationError as exc:
        validation_error = exc

    envelope = AnyRunResult.model_validate(raw)
    if isinstance(envelope.output, OutputFound):
        raw_data: Any = envelope.output.data
        if not isinstance(raw_data, dict):
            raise validation_error
        hydrated_data = hydrate_model(data_model, cast("dict[str, Any]", raw_data))
        found_cls = OutputFound[data_model]  # type: ignore[valid-type]
        found_output = found_cls.model_construct(
            _fields_set=set(envelope.output.model_fields_set)
        )
        _set_fields(found_output, {"found": True, "data": hydrated_data})
        return _construct_envelope(typed_cls, envelope, found_output)
    return _construct_envelope(typed_cls, envelope, envelope.output)


def parse_bare_run_result(raw: dict[str, Any], data_model: type[M]) -> BareRunResult[M]:
    """Parse a bare run response, hydrating ``output`` tolerantly on schema drift."""
    typed_cls = BareRunResult[data_model]  # type: ignore[valid-type]
    try:
        return typed_cls.model_validate(raw)
    except ValidationError as exc:
        validation_error = exc

    envelope = AnyBareRunResult.model_validate(raw)
    raw_output: Any = envelope.output
    if not isinstance(raw_output, dict):
        raise validation_error
    hydrated_data = hydrate_model(data_model, cast("dict[str, Any]", raw_output))
    return _construct_envelope(typed_cls, envelope, hydrated_data)


def hydrate_model(model_cls: type[M], value: Any) -> M:
    """Validate ``value`` into ``model_cls``, falling back to tolerant construction.

    On schema drift, declared fields map wire aliases to Python attributes,
    nested models and model lists hydrate recursively (so valid sibling items
    still get full validation), missing required fields default to ``None``,
    and unknown keys round-trip through ``.model_extra`` on open models.
    """
    if isinstance(value, model_cls):
        return value
    if not isinstance(value, dict):
        return cast("M", value)

    raw_dict = cast("dict[str, Any]", value)
    try:
        return model_cls.model_validate(raw_dict)
    except ValidationError:
        pass

    if not model_cls.__pydantic_complete__:
        model_cls.model_rebuild()

    values: dict[str, Any] = {}
    fields_set: set[str] = set()
    consumed: set[str] = set()

    for field_name, field_info in model_cls.model_fields.items():
        alias = field_info.alias
        if alias is not None and alias in raw_dict:
            consumed.add(alias)
            values[field_name] = _hydrate_value(raw_dict[alias], field_info.annotation)
            fields_set.add(field_name)
        elif field_name in raw_dict:
            consumed.add(field_name)
            values[field_name] = _hydrate_value(
                raw_dict[field_name], field_info.annotation
            )
            fields_set.add(field_name)
        elif field_info.default is not PydanticUndefined:
            values[field_name] = field_info.default
        elif field_info.default_factory is not None:
            values[field_name] = cast("Any", field_info.default_factory)()
        else:
            values[field_name] = None

    instance = model_cls.model_construct(_fields_set=fields_set)
    _set_fields(instance, values)

    if model_cls.model_config.get("extra") == "allow":
        extras = {k: v for k, v in raw_dict.items() if k not in consumed}
        if extras:
            _attach_extra(instance, extras)

    return instance


def _unwrap_annotated(annotation: Any) -> Any:
    while get_origin(annotation) is Annotated:
        args = get_args(annotation)
        if not args:
            return annotation
        annotation = args[0]
    return annotation


def _hydrate_value(value: Any, annotation: Any) -> Any:
    raw: Any = value
    if raw is None or annotation is None:
        return raw

    ann = _unwrap_annotated(annotation)
    origin = get_origin(ann)

    if origin in _UNION_ORIGINS:
        members = [
            _unwrap_annotated(arg)
            for arg in get_args(ann)
            if arg is not _NONE_TYPE
        ]
        if isinstance(raw, dict):
            for member in members:
                if isinstance(member, type) and issubclass(member, BaseModel):
                    return hydrate_model(member, value)
            for member in members:
                if get_origin(member) is dict:
                    return _hydrate_value(value, member)
        elif isinstance(raw, list):
            for member in members:
                if get_origin(member) is list:
                    return _hydrate_value(value, member)
        return value

    if isinstance(ann, type) and issubclass(ann, BaseModel):
        return hydrate_model(ann, value) if isinstance(raw, dict) else value

    if origin is list:
        if isinstance(raw, list):
            args = get_args(ann)
            elem_type: Any = args[0] if args else Any
            items = cast("list[Any]", value)
            return [_hydrate_value(elem, elem_type) for elem in items]
        return value

    if origin is dict:
        if isinstance(raw, dict):
            args = get_args(ann)
            if len(args) == 2:
                val_type: Any = args[1]
                mapping = cast("dict[Any, Any]", value)
                return {k: _hydrate_value(v, val_type) for k, v in mapping.items()}
        return value

    return value
