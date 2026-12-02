from __future__ import annotations

import inspect
import types
import typing
from enum import Enum

from pkgs.serialization import MissingSentryType


def is_union(field_type: typing.Any) -> bool:
    origin = typing.get_origin(field_type)
    return origin is typing.Union or origin is types.UnionType


def is_optional(field_type: typing.Any) -> bool:
    return is_union(field_type) and type(None) in typing.get_args(field_type)


def is_missing(field_type: typing.Any) -> bool:
    if not is_union(field_type):
        return False
    args = typing.get_args(field_type)
    return not (len(args) == 0 or args[0] is not MissingSentryType)


def is_string_enum_class(object_type: type[typing.Any]) -> bool:
    return (
        inspect.isclass(object_type)
        and issubclass(object_type, Enum)
        and issubclass(object_type, str)
    )


def is_namedtuple_type(x: typing.Any) -> bool:
    if not hasattr(x, "__annotations__"):
        return False

    if not hasattr(x, "__bases__"):
        return False

    b = x.__bases__
    if len(b) != 1 or b[0] is not tuple:
        return False
    return all(isinstance(n, str) for n in x._fields)
