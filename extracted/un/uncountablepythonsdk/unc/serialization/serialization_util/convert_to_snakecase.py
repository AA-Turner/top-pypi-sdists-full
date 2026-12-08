from typing import (
    TYPE_CHECKING,
    Any,
)

from ..argument_parser import camel_to_snake_case
from ..missing_sentry import MISSING_SENTRY
from ..opaque_key import OpaqueKey

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .serialization_helpers import JsonValue


def _key_convert_to_snake_case(o: Any) -> Any:
    if isinstance(o, OpaqueKey):
        return o
    if isinstance(o, str):
        return camel_to_snake_case(o)
    return o


def convert_dict_to_snake_case(
    data: "Mapping[str, JsonValue]",
) -> "dict[str, JsonValue]":
    return {
        _key_convert_to_snake_case(k): convert_dict_to_snake_case(v)
        if isinstance(v, dict)
        else v
        for k, v in data.items()
        if v != MISSING_SENTRY
    }
