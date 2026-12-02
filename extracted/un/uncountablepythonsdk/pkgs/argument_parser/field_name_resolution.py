from __future__ import annotations

from typing import TypeVar, assert_never

from pkgs.serialization import SerialClassDataInspector

from .case_convert import snake_to_camel_case
from .parser_options import SourceEncoding

T = TypeVar("T")


def resolve_serialized_field_name(
    *,
    serial_class_data: SerialClassDataInspector[T],
    field_name: str,
    source_encoding: SourceEncoding,
) -> str:
    match source_encoding:
        case SourceEncoding.API:
            emit_api_override = serial_class_data.get_emit_api_override(field_name)
            if emit_api_override is not None:
                assert not serial_class_data.has_unconverted_key(field_name), (
                    f"serial class field {field_name!r} appears in both "
                    "emit_api_overrides and unconverted_keys; the features cannot "
                    "be combined"
                )
                return emit_api_override
            if not serial_class_data.has_unconverted_key(field_name):
                return snake_to_camel_case(field_name)
            return field_name
        case SourceEncoding.STORAGE:
            return field_name
        case _ as unreachable:
            assert_never(unreachable)
