from collections.abc import Callable
from typing import Any

from ._get_type_for_serialization import SerializationType, cache_converter_for_type
from .reuse_containers import (
    ContainerConversion,
    convert_dict,
    convert_items,
    convert_iterable,
)
from .serialization_helpers import (
    API_VALUE_CONVERSION_FUNCS,
    ObjectValueConversion,
    convert_object_fields,
    identity,
    key_convert_to_camelcase,
    serialize_for_api,
)


def _convert_object(value: object) -> dict[str, object]:
    return convert_object_fields(
        object_value=value, value_conversion_funcs=_VALUE_CONVERSION_FUNCS
    )


_ENCODING_FUNCS: dict[SerializationType, Callable[[Any], object]] = {
    SerializationType.NAMED_TUPLE: lambda x: convert_items(
        x._asdict().items(), _CONVERSION
    ),
    SerializationType.ITERABLE: lambda x: convert_iterable(x, _CONVERSION),
    SerializationType.DICT: lambda x: convert_dict(x, _CONVERSION),
    SerializationType.OBJECT: _convert_object,
    SerializationType.DATE: serialize_for_api,
    SerializationType.TIMEDELTA: serialize_for_api,
    SerializationType.ENUM: identity,
    SerializationType.UNKNOWN: identity,
}
_CONVERTERS_BY_TYPE: dict[type, Callable[[Any], object]] = {}


def serialize_for_api_encoding_reusing_input(obj: object) -> object:
    converter = _CONVERTERS_BY_TYPE.get(type(obj))
    if converter is None:
        converter = cache_converter_for_type(
            converters_by_type=_CONVERTERS_BY_TYPE,
            converters=_ENCODING_FUNCS,
            obj_type=type(obj),
        )
    return converter(obj)


_CONVERSION: ContainerConversion[str | int, object, object] = ContainerConversion(
    convert_key=key_convert_to_camelcase,
    convert_value=serialize_for_api_encoding_reusing_input,
)

_VALUE_CONVERSION_FUNCS: dict[ObjectValueConversion, Callable[[object], object]] = {
    **API_VALUE_CONVERSION_FUNCS,
    ObjectValueConversion.API: serialize_for_api_encoding_reusing_input,
}
