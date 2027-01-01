"""Field type inference for Mistral Search Index schemas.

Mirrors the postgres plugin's schema/columns.py: a ``MistralSearchIndexField`` annotation
overrides the inferred wire type, and ``field_mappings`` walks a ``Document`` subclass
to find custom (non canonical) fields and their wire field definitions.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum, auto
from types import UnionType
from typing import Any, Literal, Union, get_args, get_origin

from pydantic import BaseModel
from pydantic.fields import FieldInfo

from mistralai.search.toolkit.document import Document, DocumentChunk


class MistralSearchIndexFieldType(StrEnum):
    TEXT = auto()
    KEYWORD = auto()
    INT = auto()
    LONG = auto()
    FLOAT = auto()
    BOOL = auto()
    TIMESTAMP = auto()
    JSON = auto()
    DENSE_VECTOR = auto()
    TEXT_ARRAY = "text[]"
    KEYWORD_ARRAY = "keyword[]"
    INT_ARRAY = "int[]"
    LONG_ARRAY = "long[]"
    FLOAT_ARRAY = "float[]"
    BOOL_ARRAY = "bool[]"
    TIMESTAMP_ARRAY = "timestamp[]"


_SCALAR_MAP: dict[type, str] = {
    str: MistralSearchIndexFieldType.TEXT.value,
    bool: MistralSearchIndexFieldType.BOOL.value,
    int: MistralSearchIndexFieldType.LONG.value,
    float: MistralSearchIndexFieldType.FLOAT.value,
    datetime: MistralSearchIndexFieldType.TIMESTAMP.value,
}


@dataclass(frozen=True)
class MistralSearchIndexField:
    """Annotation overriding how a custom field maps to a wire field definition.

    Attach via ``Annotated[T, MistralSearchIndexField(...)]`` on a ``Document`` or
    ``DocumentChunk`` subclass field. The collection schema reads it at declaration
    time; any field left ``None`` falls back to type inference.
    """

    type: MistralSearchIndexFieldType | None = None
    indexed: bool | None = None
    required: bool | None = None
    default: Any | None = None
    ignore: bool = False


@dataclass(frozen=True)
class FieldMapping:
    """One custom field resolved to its wire definition."""

    name: str
    wire_type: str
    indexed: bool
    required: bool
    default: Any | None = None
    ignore: bool = False
    source: Literal["chunk", "document"] = "chunk"


def _strip_optional(annotation: Any) -> Any:
    origin = get_origin(annotation)
    if origin is Union or origin is UnionType:
        args = [arg for arg in get_args(annotation) if arg is not type(None)]
        if len(args) == 1:
            return args[0]
    return annotation


def _is_nullable(annotation: Any) -> bool:
    origin = get_origin(annotation)
    if origin is Union or origin is UnionType:
        return any(arg is type(None) for arg in get_args(annotation))
    return False


def _scalar_wire_type(annotation: Any) -> str | None:
    annotation = _strip_optional(annotation)
    if isinstance(annotation, type) and issubclass(annotation, StrEnum):
        return MistralSearchIndexFieldType.KEYWORD.value
    if isinstance(annotation, type):
        return _SCALAR_MAP.get(annotation)
    return None


def _infer_wire_type(annotation: Any) -> str | None:
    annotation = _strip_optional(annotation)
    scalar = _scalar_wire_type(annotation)
    if scalar is not None:
        return scalar
    if get_origin(annotation) is list:
        args = get_args(annotation)
        if len(args) == 1:
            element = _strip_optional(args[0])
            if isinstance(element, type) and issubclass(element, StrEnum):
                return MistralSearchIndexFieldType.KEYWORD_ARRAY.value
            element_scalar = _SCALAR_MAP.get(element)
            if element_scalar is not None:
                return f"{element_scalar}[]"
    if get_origin(annotation) is dict:
        return MistralSearchIndexFieldType.JSON.value
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return MistralSearchIndexFieldType.JSON.value
    return None


def _inferred_indexed(wire_type: str) -> bool:
    return wire_type in (
        MistralSearchIndexFieldType.TEXT.value,
        MistralSearchIndexFieldType.KEYWORD.value,
        MistralSearchIndexFieldType.DENSE_VECTOR.value,
    )


def _annotation_override(field_info: FieldInfo) -> MistralSearchIndexField | None:
    for meta in field_info.metadata:
        if isinstance(meta, MistralSearchIndexField):
            return meta
    return None


def _chunk_type_of(document_type: type[Document]) -> type[DocumentChunk]:
    args = get_args(document_type.model_fields["chunks"].annotation)
    if not args:
        return DocumentChunk
    element = args[0]
    if hasattr(element, "__metadata__"):
        element = get_args(element)[0]
    if isinstance(element, type) and issubclass(element, DocumentChunk):
        return element
    return DocumentChunk


def _mappings_for(
    model: type[BaseModel],
    base: type[BaseModel],
    source: Literal["chunk", "document"],
) -> list[FieldMapping]:
    custom_fields = model.model_fields.keys() - base.model_fields.keys()
    mappings: list[FieldMapping] = []
    for name in sorted(custom_fields):
        info = model.model_fields[name]
        override = _annotation_override(info) or MistralSearchIndexField()
        if override.ignore:
            continue
        wire_type = override.type.value if override.type is not None else _infer_wire_type(info.annotation)
        if wire_type is None:
            raise ValueError(
                f"No Mistral Search Index type mapping for field {name!r} of type {info.annotation!r}; "
                "add a MistralSearchIndexField(type=...) override or ignore it"
            )
        indexed = override.indexed if override.indexed is not None else _inferred_indexed(wire_type)
        required = override.required if override.required is not None else not _is_nullable(info.annotation)
        mappings.append(
            FieldMapping(
                name=name,
                wire_type=wire_type,
                indexed=indexed,
                required=required,
                default=override.default,
                source=source,
            )
        )
    return mappings


def field_mappings(document_type: type[Document]) -> list[FieldMapping]:
    """Custom (non canonical) field mappings for a Document type and its inferred chunk type.

    Document scope first, then chunk scope. The base ``Document`` yields no mappings.
    """
    chunk_type = _chunk_type_of(document_type)
    return _mappings_for(document_type, Document, "document") + _mappings_for(chunk_type, DocumentChunk, "chunk")


# Server-injected system fields that are not caller-declared custom fields.
# When reconstructing field mappings from a server response, these must be filtered out
# so the caller only sees its own declared fields, not the structural ones the server adds.
_SYSTEM_CHUNK_FIELDS = frozenset(
    {
        "id",
        "parent_ref",
        "chunk_type",
        "locator",
        "start_offset",
        "end_offset",
        "content",
        "content_embedding",
        "metadata",
    }
)
_SYSTEM_DOCUMENT_FIELDS = frozenset({"source_id", "document_id", "document_metadata"})


def _wire_field_to_mapping(name: str, definition: dict[str, Any], source: Literal["chunk", "document"]) -> FieldMapping:
    """Reconstruct a FieldMapping from a wire field definition dict."""
    return FieldMapping(
        name=name,
        wire_type=definition.get("type", ""),
        indexed=definition.get("indexed", False),
        required=definition.get("required", False),
        default=definition.get("default"),
        source=source,
    )


def field_mappings_from_wire(wire_schema: dict[str, Any]) -> list[FieldMapping]:
    """Reconstruct field mappings from a server wire schema dict.

    Filters out server-injected system fields so only caller-declared custom fields remain.
    """
    document_fields = wire_schema.get("document_fields", {})
    chunk_fields = wire_schema.get("chunk_fields", {})
    mappings: list[FieldMapping] = []
    for name, definition in sorted(document_fields.items()):
        if name not in _SYSTEM_DOCUMENT_FIELDS:
            mappings.append(_wire_field_to_mapping(name, definition, "document"))
    for name, definition in sorted(chunk_fields.items()):
        if name not in _SYSTEM_CHUNK_FIELDS:
            mappings.append(_wire_field_to_mapping(name, definition, "chunk"))
    return mappings
