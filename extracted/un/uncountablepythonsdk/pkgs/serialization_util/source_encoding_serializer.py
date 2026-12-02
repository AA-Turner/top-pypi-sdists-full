from typing import assert_never

from pkgs.argument_parser import SourceEncoding

from .serialization_helpers import JsonValue, serialize_for_api, serialize_for_storage


def serialize_for_source_encoding(
    obj: object, *, source_encoding: SourceEncoding
) -> JsonValue:
    match source_encoding:
        case SourceEncoding.API:
            return serialize_for_api(obj)
        case SourceEncoding.STORAGE:
            return serialize_for_storage(obj)
        case _:
            assert_never(source_encoding)
