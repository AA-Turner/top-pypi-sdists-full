import datetime as dt
from collections.abc import Mapping
from enum import Enum, StrEnum
from typing import TypeVar

from pkgs.object_reflection import is_object_type

ConverterT = TypeVar("ConverterT")


class SerializationType(StrEnum):
    NAMED_TUPLE = "NAMED_TUPLE"
    ITERABLE = "ITERABLE"
    DICT = "DICT"
    OBJECT = "OBJECT"
    DATE = "DATE"
    TIMEDELTA = "TIMEDELTA"
    ENUM = "ENUM"
    UNKNOWN = "UNKNOWN"


def _get_serialization_type(obj_type: type) -> SerializationType:
    super_classes = set(obj_type.__mro__)

    # check is named tuple
    if tuple in super_classes and hasattr(obj_type, "_fields"):
        return SerializationType.NAMED_TUPLE

    if list in super_classes or set in super_classes or tuple in super_classes:
        return SerializationType.ITERABLE

    if dict in super_classes:
        return SerializationType.DICT

    if is_object_type(object_type=obj_type):
        return SerializationType.OBJECT

    if Enum in super_classes and str in super_classes:
        return SerializationType.ENUM

    if dt.date in super_classes:
        return SerializationType.DATE

    if dt.timedelta in super_classes:
        return SerializationType.TIMEDELTA

    return SerializationType.UNKNOWN


def cache_converter_for_type(
    *,
    converters_by_type: dict[type, ConverterT],
    converters: Mapping[SerializationType, ConverterT],
    obj_type: type,
) -> ConverterT:
    converter = converters[_get_serialization_type(obj_type)]
    converters_by_type[obj_type] = converter
    return converter
