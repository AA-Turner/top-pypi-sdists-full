# warnings -- types here assume that keys to dictionaries are strings
# this is true most of the time, but there are cases where we have integer indexes

import dataclasses
import datetime as dt
import enum
import functools
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Protocol,
    TypeVar,
    assert_never,
    overload,
)

import msgspec

from pkgs.argument_parser import (
    SourceEncoding,
    resolve_serialized_field_name,
    snake_to_camel_case,
)
from pkgs.object_reflection import get_object_fields, iterate_fields
from pkgs.serialization import (
    MISSING_SENTRY,
    OpaqueKey,
    SerialClassDataInspector,
    get_serial_class_data,
)

from ._get_type_for_serialization import SerializationType, cache_converter_for_type
from .native_storage import (
    is_storage_native_object_type,
    serialize_object_for_storage_natively,
)
from .reuse_containers import (
    ContainerConversion,
    convert_dict,
    convert_items,
    convert_iterable,
    convert_values,
)

# Inlined types which otherwise would import from types/base.py
JsonScalar = str | float | bool | Decimal | None | dt.datetime | dt.date
if TYPE_CHECKING:
    JsonValue = JsonScalar | Mapping[str, "JsonValue"] | Sequence["JsonValue"]
else:
    JsonValue = JsonScalar | dict[str, Any] | list[Any]

T = TypeVar("T")
V = TypeVar("V")


# IMPROVE: this match should be exhaustive over JsonValue, but mypy can't verify
# that Mapping()/Sequence() fully narrow the TYPE_CHECKING definition of JsonValue.
def convert_decimals_to_strings(obj: JsonValue) -> JsonValue:
    match obj:
        case Decimal():
            return str(obj)
        case str() | int() | float() | bool() | None | dt.datetime() | dt.date():
            return obj
        case Mapping():
            return {k: convert_decimals_to_strings(v) for k, v in obj.items()}
        case Sequence():
            return [convert_decimals_to_strings(v) for v in obj]
        case _ as unreachable:
            assert_never(unreachable)


class Dataclass(Protocol):
    __dataclass_fields__: ClassVar[dict[str, dataclasses.Field[Any]]]


def identity(x: T) -> T:
    return x


@overload
def key_convert_to_camelcase(o: str) -> str: ...


@overload
def key_convert_to_camelcase(o: int) -> int: ...


@overload
def key_convert_to_camelcase(o: str | int) -> str | int: ...


def key_convert_to_camelcase(o: Any) -> str | int:
    if isinstance(o, OpaqueKey):
        return o
    if isinstance(o, enum.StrEnum):
        return o.value
    if isinstance(o, str):
        return snake_to_camel_case(o)
    if isinstance(o, int):
        # we allow dictionaries to use integer keys
        return o
    raise ValueError("Unexpected key type", o)


def _serialize_object_fields(object_value: object) -> dict[str, JsonValue]:
    return {
        field_name: serialize_for_storage(value)
        for field_name, value in iterate_fields(object_value=object_value)
        if value is not MISSING_SENTRY
    }


def _serialize_object(object_value: object) -> dict[str, JsonValue]:
    object_type: type = type(object_value)
    if not is_storage_native_object_type(object_type=object_type):
        return _serialize_object_fields(object_value)
    serialized = serialize_object_for_storage_natively(object_value)
    assert isinstance(serialized, dict)
    return serialized


def _to_string_value(value: Any) -> str:
    assert isinstance(value, (Decimal, int)), (
        f"Expecting decimal or int, received: {value} (type={type(value)})"
    )
    return str(value)


class ObjectValueConversion(enum.StrEnum):
    TO_STRING = "to_string"
    STORAGE = "storage"
    API = "api"


@dataclasses.dataclass(kw_only=True, frozen=True, slots=True)
class _ObjectFieldConversion:
    field_name: str
    api_name: str
    value_conversion: ObjectValueConversion


def _resolve_value_conversion(
    *, serial_class_data: SerialClassDataInspector[T], field_name: str
) -> ObjectValueConversion:
    if serial_class_data.has_to_string_value(field_name):
        return ObjectValueConversion.TO_STRING
    if serial_class_data.has_unconverted_value(field_name):
        return ObjectValueConversion.STORAGE
    return ObjectValueConversion.API


@functools.lru_cache(maxsize=10000)
def _get_object_field_conversions(
    *, object_type: type[T]
) -> tuple[_ObjectFieldConversion, ...]:
    serial_class_data = get_serial_class_data(object_type)
    return tuple(
        _ObjectFieldConversion(
            field_name=field.name,
            api_name=resolve_serialized_field_name(
                serial_class_data=serial_class_data,
                field_name=field.name,
                source_encoding=SourceEncoding.API,
            ),
            value_conversion=_resolve_value_conversion(
                serial_class_data=serial_class_data, field_name=field.name
            ),
        )
        for field in get_object_fields(object_type=object_type)
    )


def convert_object_fields(
    *,
    object_value: object,
    value_conversion_funcs: Mapping[ObjectValueConversion, Callable[[object], V]],
) -> dict[str, V | None]:
    object_type: type = type(object_value)
    converted: dict[str, V | None] = {}
    for conversion in _get_object_field_conversions(object_type=object_type):
        value = getattr(object_value, conversion.field_name)
        if value is MISSING_SENTRY:
            continue
        converted[conversion.api_name] = (
            None
            if value is None
            else value_conversion_funcs[conversion.value_conversion](value)
        )
    return converted


def _convert_object(object_value: object) -> dict[str, JsonValue]:
    return convert_object_fields(
        object_value=object_value, value_conversion_funcs=API_VALUE_CONVERSION_FUNCS
    )


_SERIALIZATION_FUNCS_STANDARD = {
    SerializationType.ENUM: lambda x: str(x.value),
    SerializationType.DATE: lambda x: x.isoformat(),
    SerializationType.TIMEDELTA: lambda x: x.total_seconds(),
    SerializationType.UNKNOWN: identity,
}

_CONVERSION_SERIALIZATION_FUNCS: dict[SerializationType, Callable[[Any], JsonValue]] = {
    **_SERIALIZATION_FUNCS_STANDARD,
    SerializationType.NAMED_TUPLE: lambda x: convert_items(
        x._asdict().items(), _API_CONVERSION
    ),
    SerializationType.ITERABLE: lambda x: convert_values(x, _API_CONVERSION),
    SerializationType.DICT: lambda x: convert_items(x.items(), _API_CONVERSION),
    SerializationType.OBJECT: _convert_object,
}
_API_CONVERTERS_BY_TYPE: dict[type, Callable[[Any], JsonValue]] = {}


@overload
def serialize_for_api(obj: None) -> None: ...


@overload
def serialize_for_api(obj: dict[str, Any]) -> dict[str, JsonValue]: ...


@overload
def serialize_for_api(obj: Dataclass) -> dict[str, JsonValue]: ...


@overload
def serialize_for_api(obj: Any) -> JsonValue: ...


def serialize_for_api(obj: Any) -> JsonValue:
    """
    Serialize to a parsed-JSON format suitably encoded for API output.

    Use the CachedParser.parse_api to parse this data.
    """
    converter = _API_CONVERTERS_BY_TYPE.get(type(obj))
    if converter is None:
        converter = cache_converter_for_type(
            converters_by_type=_API_CONVERTERS_BY_TYPE,
            converters=_CONVERSION_SERIALIZATION_FUNCS,
            obj_type=type(obj),
        )
    return converter(obj)


_API_CONVERSION: ContainerConversion[str, object, JsonValue] = ContainerConversion(
    convert_key=key_convert_to_camelcase,
    convert_value=serialize_for_api,
)


_SERIALIZATION_FUNCS_DICT: dict[
    SerializationType, Callable[[Any], dict[str, JsonValue]]
] = {
    SerializationType.DICT: lambda x: convert_dict(x, _STORAGE_CONVERSION),
    SerializationType.OBJECT: _serialize_object,
}
_STORAGE_DICT_CONVERTERS_BY_TYPE: dict[type, Callable[[Any], dict[str, JsonValue]]] = {}


_SERIALIZATION_FUNCS: dict[SerializationType, Callable[[Any], JsonValue]] = {
    **_SERIALIZATION_FUNCS_STANDARD,
    **_SERIALIZATION_FUNCS_DICT,
    SerializationType.ENUM: lambda x: x.value,
    SerializationType.DATE: msgspec.to_builtins,
    SerializationType.NAMED_TUPLE: lambda x: convert_dict(
        x._asdict(), _STORAGE_CONVERSION
    ),
    SerializationType.ITERABLE: lambda x: convert_iterable(x, _STORAGE_CONVERSION),
}
_STORAGE_CONVERTERS_BY_TYPE: dict[type, Callable[[Any], JsonValue]] = {}


def serialize_for_storage(obj: Any) -> JsonValue:
    """
    Convert a value into the pseudo-JSON form for
    storage in the DB, file, or other non-API use.

    Use the CachedParser.parse_storage to parse this data.
    """
    converter = _STORAGE_CONVERTERS_BY_TYPE.get(type(obj))
    if converter is None:
        converter = cache_converter_for_type(
            converters_by_type=_STORAGE_CONVERTERS_BY_TYPE,
            converters=_SERIALIZATION_FUNCS,
            obj_type=type(obj),
        )
    return converter(obj)


_STORAGE_CONVERSION: ContainerConversion[str, object, JsonValue] = ContainerConversion(
    convert_key=identity,
    convert_value=serialize_for_storage,
)


def serialize_for_storage_dict(
    obj: Mapping[str, object] | Dataclass | msgspec.Struct,
) -> dict[str, JsonValue]:
    """
    Same as serialize for storage but guarantees outer object is a dictionary
    """
    converter = _STORAGE_DICT_CONVERTERS_BY_TYPE.get(type(obj))
    if converter is None:
        converter = cache_converter_for_type(
            converters_by_type=_STORAGE_DICT_CONVERTERS_BY_TYPE,
            converters=_SERIALIZATION_FUNCS_DICT,
            obj_type=type(obj),
        )
    return converter(obj)


API_VALUE_CONVERSION_FUNCS: dict[
    ObjectValueConversion, Callable[[object], JsonValue]
] = {
    ObjectValueConversion.TO_STRING: _to_string_value,
    ObjectValueConversion.STORAGE: serialize_for_storage,
    ObjectValueConversion.API: serialize_for_api,
}
