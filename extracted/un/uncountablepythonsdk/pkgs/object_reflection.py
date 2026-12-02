from __future__ import annotations

import dataclasses
import functools
import typing
from collections.abc import Callable, Hashable, Iterator, Mapping

import msgspec

if typing.TYPE_CHECKING:
    from _typeshed import DataclassInstance

DataclassT = typing.TypeVar("DataclassT", bound="DataclassInstance")
StructT = typing.TypeVar("StructT", bound=msgspec.Struct)
ObjectT = typing.TypeVar("ObjectT")
ObjectInstance: typing.TypeAlias = "DataclassInstance | msgspec.Struct"


@dataclasses.dataclass(frozen=True, slots=True)
class NoDefault:
    pass


NO_DEFAULT = NoDefault()


@dataclasses.dataclass(frozen=True, slots=True)
class DefaultValue:
    value: object


@dataclasses.dataclass(frozen=True, slots=True)
class DefaultFactory:
    factory: Callable[[], object]


ObjectFieldDefault = NoDefault | DefaultValue | DefaultFactory


@dataclasses.dataclass(frozen=True, slots=True)
class ObjectField:
    name: str
    default: ObjectFieldDefault = NO_DEFAULT


def _is_dataclass_type(
    object_type: object,
) -> typing.TypeGuard[type[DataclassInstance]]:
    return isinstance(object_type, type) and dataclasses.is_dataclass(object_type)


def _is_dataclass_instance(
    value: object,
) -> typing.TypeGuard[DataclassInstance]:
    return not isinstance(value, type) and dataclasses.is_dataclass(value)


def is_struct_type(object_type: object) -> typing.TypeGuard[type[msgspec.Struct]]:
    return isinstance(object_type, type) and issubclass(object_type, msgspec.Struct)


def is_object_type(
    object_type: object,
) -> typing.TypeGuard[type[ObjectInstance]]:
    return _is_dataclass_type(object_type) or is_struct_type(object_type)


def is_object_instance(
    value: object,
) -> typing.TypeGuard[ObjectInstance]:
    return _is_dataclass_instance(value=value) or isinstance(value, msgspec.Struct)


def _are_field_values_hashable(*, object_value: ObjectInstance) -> bool:
    return all(
        is_hashable_value(field_value)
        for _, field_value in iterate_fields(object_value=object_value)
    )


def is_hashable_value(value: object) -> typing.TypeGuard[Hashable]:
    if isinstance(value, msgspec.Struct):
        struct_config = value.__struct_config__
        if not struct_config.eq:
            return True
        return struct_config.frozen and _are_field_values_hashable(object_value=value)
    if _is_dataclass_instance(value):
        if not isinstance(value, Hashable):
            return False
        return type(value).__hash__ is object.__hash__ or _are_field_values_hashable(
            object_value=value
        )
    if isinstance(value, (tuple, frozenset)):
        return all(is_hashable_value(item) for item in value)
    return isinstance(value, Hashable)


def _build_object_field_default(
    *,
    default: object,
    default_factory: object,
    no_default: object,
) -> ObjectFieldDefault:
    if default is not no_default:
        return DefaultValue(value=default)
    if default_factory is no_default:
        return NO_DEFAULT
    assert callable(default_factory)
    return DefaultFactory(factory=default_factory)


def _build_dataclass_fields(
    *,
    object_type: type[DataclassInstance],
) -> tuple[ObjectField, ...]:
    fields: list[ObjectField] = []
    for field in dataclasses.fields(object_type):
        fields.append(
            ObjectField(
                name=field.name,
                default=_build_object_field_default(
                    default=field.default,
                    default_factory=field.default_factory,
                    no_default=dataclasses.MISSING,
                ),
            )
        )
    return tuple(fields)


def _build_struct_fields(
    *,
    object_type: type[msgspec.Struct],
) -> tuple[ObjectField, ...]:
    fields: list[ObjectField] = []
    for field in msgspec.structs.fields(object_type):
        fields.append(
            ObjectField(
                name=field.name,
                default=_build_object_field_default(
                    default=field.default,
                    default_factory=field.default_factory,
                    no_default=msgspec.NODEFAULT,
                ),
            )
        )
    return tuple(fields)


@functools.lru_cache(maxsize=10000)
def _build_object_fields(
    *,
    object_type: type[object],
) -> tuple[ObjectField, ...]:
    if _is_dataclass_type(object_type):
        return _build_dataclass_fields(object_type=object_type)
    if is_struct_type(object_type):
        return _build_struct_fields(object_type=object_type)
    raise TypeError(f"Unsupported object type: {object_type}")


def get_object_fields(*, object_type: type) -> tuple[ObjectField, ...]:
    return _build_object_fields(object_type=object_type)


def iterate_fields(*, object_value: object) -> Iterator[tuple[str, object]]:
    for field in get_object_fields(object_type=type(object_value)):
        yield field.name, getattr(object_value, field.name)


def dict_fields(*, object_value: object) -> dict[str, object]:
    return dict(iterate_fields(object_value=object_value))


@typing.overload
def replace_object(
    *, value: DataclassT, changes: Mapping[str, object]
) -> DataclassT: ...


@typing.overload
def replace_object(*, value: StructT, changes: Mapping[str, object]) -> StructT: ...


@typing.overload
def replace_object(*, value: ObjectT, changes: Mapping[str, object]) -> ObjectT: ...


def replace_object(*, value: object, changes: Mapping[str, object]) -> object:
    if _is_dataclass_instance(value):
        return dataclasses.replace(value, **changes)
    if isinstance(value, msgspec.Struct):
        return msgspec.structs.replace(value, **changes)
    raise TypeError(f"Unsupported object value: {value}")
