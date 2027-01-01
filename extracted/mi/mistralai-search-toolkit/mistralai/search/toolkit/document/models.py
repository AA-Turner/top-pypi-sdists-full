import re
import uuid
from collections.abc import Sequence
from enum import StrEnum
from typing import Any, NewType, Self

from pydantic import BaseModel, ConfigDict, Field, SerializeAsAny, model_validator
from typing_extensions import Literal

# Extractor types shipped with the toolkit. Typed as an open union so implementers can
# define their own extractors with custom extractor_type values; the literals only document
# the built-in ones and provide autocompletion.
ExtractorType = (
    Literal["ocr", "html", "spreadsheet", "structured_spreadsheet", "text", "email", "audio", "pymupdf"] | str
)


class ChunkType(StrEnum):
    CONTENT = "content"
    IMAGE_ANNOTATION = "image_annotation"
    SUMMARY = "summary"
    TABLE = "table"
    ANNOTATION = "annotation"


# Branded id types over ``str`` via ``NewType``. Plain ``str`` at runtime (identity), so
# pydantic / JSON serialization is unaffected; distinct to mypy so a raw-vs-computed mix-up
# fails to type-check instead of silently no-op'ing. Downcasts to ``str`` are implicit; only
# entry-point upcasts need a wrap.
SourceId = NewType("SourceId", str)
"""The raw, externally-stable id of a source document (a DB row id, a Notion page id,
a Slack channel id). Carried on ``Document.source_id``, ``DocumentChunk.source_id``,
``File.source_id``, and the selection params of ``read`` / ``grep`` / ``navigate``."""

VespaKey = NewType("VespaKey", str)
"""The deterministic id ``compute_id(SourceId[, locator])`` produces (UUID5 of
``source_id`` or ``source_id:locator``). The stored key for a document or chunk in the
index; carried on ``Document.id``, ``DocumentChunk.id``, and the selection params of
``delete_document`` / ``patch_document`` / ``get_chunk`` / ``patch_chunk``."""


def compute_id(source_id: SourceId, locator: str | None = None) -> VespaKey:
    """Compute a deterministic UUID5 hash from source_id and optional locator."""
    if locator is None:
        return VespaKey(str(uuid.uuid5(uuid.NAMESPACE_DNS, source_id)))
    return VespaKey(str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{source_id}:{locator}")))


def compute_char_locator(start_offset: int, end_offset: int, chunk_type: ChunkType = ChunkType.CONTENT) -> str:
    """Build a chunk locator from character offsets, prefixed by the chunk type when not CONTENT."""
    locator = f"char:{start_offset}-{end_offset}"
    if chunk_type != ChunkType.CONTENT:
        locator = f"{chunk_type}:{locator}"
    return locator


def compute_page_locator(
    page_number: int,
    start_offset: int,
    end_offset: int,
    chunk_type: ChunkType = ChunkType.CONTENT,
) -> str:
    """Build a chunk locator for a paginated source, prefixed by the chunk type when not CONTENT."""
    locator = f"page:{page_number}:char:{start_offset}-{end_offset}"
    if chunk_type != ChunkType.CONTENT:
        locator = f"{chunk_type}:{locator}"
    return locator


_CHAR_LOCATOR_RE = re.compile(r"char:\d+-\d+")


def replace_char_locator(locator: str, start_offset: int, end_offset: int) -> str:
    """Replace the char range of a locator with new offsets, preserving the rest of its structure.

    The ``char:start-end`` segment is replaced in place wherever it appears (it need not be at the
    end). If the locator has no char segment, the new one is appended.
    """
    char_segment = f"char:{start_offset}-{end_offset}"
    new_locator, replaced = _CHAR_LOCATOR_RE.subn(char_segment, locator)
    if replaced:
        return new_locator
    return f"{locator}:{char_segment}" if locator else char_segment


class _ImmutableMetadata(BaseModel):
    # A typed field left at its `None` default is treated as "not provided", so it
    # behaves like an absent key across `in`, `[]`, and `get()` rather than like a
    # key mapped to `None`.
    model_config = ConfigDict(extra="allow", frozen=True)

    def __getitem__(self, key: str) -> Any:
        if key in type(self).model_fields:
            value = getattr(self, key)
            if value is None:
                raise KeyError(key)
            return value
        extra = self.model_extra or {}
        try:
            return extra[key]
        except KeyError:
            raise KeyError(key) from None

    def __contains__(self, key: object) -> bool:
        if isinstance(key, str) and key in type(self).model_fields:
            return getattr(self, key) is not None
        return key in (self.model_extra or {})

    def get(self, key: str, default: Any = None) -> Any:
        if key in type(self).model_fields:
            value = getattr(self, key)
            return value if value is not None else default
        return (self.model_extra or {}).get(key, default)

    def __bool__(self) -> bool:
        if any(getattr(self, f) is not None for f in type(self).model_fields):
            return True
        return bool(self.model_extra)


class DocumentMetadata(_ImmutableMetadata):
    """Extensible, immutable metadata for a Document, agnostic of the source type."""

    extractor_type: ExtractorType | None = None
    pipeline_version: str | None = None


class DocumentFileMetadata(DocumentMetadata):
    """Metadata for a Document extracted from a file source."""

    filename: str
    filepath: str


class DocumentChunkMetadata(_ImmutableMetadata):
    """Extensible, immutable metadata for a DocumentChunk."""

    embedder_name: str | None = None


class PagedDocumentChunkMetadata(DocumentChunkMetadata):
    """Chunk metadata for paginated sources, where the page number is always known."""

    page_number: int


def _metadata_keys(metadata: Any) -> set[str]:
    """Keys carried by a ``metadata`` input (a model instance or a raw dict), ignoring None.

    Runs on every Document/DocumentChunk construction, so it reads keys directly rather
    than serializing values via ``model_dump``.
    """
    if isinstance(metadata, BaseModel):
        declared = {name for name in type(metadata).model_fields if getattr(metadata, name) is not None}
        extra = {key for key, value in (metadata.model_extra or {}).items() if value is not None}
        return declared | extra
    if isinstance(metadata, dict):
        return {key for key, value in metadata.items() if value is not None}
    return set()


def _reject_field_metadata_overlap(cls: type[BaseModel], data: Any) -> None:
    """Forbid a model field name from also appearing as a metadata key.

    Such a key is ambiguous when persisted (e.g. the Vespa DOCUMENT_PER_CHUNK schema
    promotes a field and its metadata namesake to the same root field), so it is
    rejected at construction. Runs in ``mode="before"`` against the raw input, so it
    is skipped for non-dict inputs (e.g. mock instances).
    """
    if not isinstance(data, dict):
        return
    clash = sorted(cls.model_fields.keys() & _metadata_keys(data.get("metadata")))
    if clash:
        raise ValueError(f"{cls.__name__} fields {clash} must not also appear in metadata; remove one")


class DocumentChunk(BaseModel):
    """Represents a text chunk with embedding vector."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: VespaKey = VespaKey("")
    source_id: SourceId
    locator: str
    start_offset: int  # inclusive
    end_offset: int  # exclusive
    parent_ref: str | None = None
    chunk_type: ChunkType = ChunkType.CONTENT
    content: str
    # SerializeAsAny so metadata subtypes serialize by their runtime type (subclass fields kept).
    metadata: SerializeAsAny[DocumentChunkMetadata] = Field(default_factory=DocumentChunkMetadata)
    embedding: list[float] | None = None

    @model_validator(mode="before")
    @classmethod
    def _autocompute_id(cls, data: Any) -> Any:
        """Derive a deterministic id from source_id + locator when one isn't provided."""
        if isinstance(data, dict) and not data.get("id"):
            source_id, locator = data.get("source_id"), data.get("locator")
            if source_id is not None and locator is not None:
                data = {**data, "id": compute_id(source_id, locator)}
        return data

    @model_validator(mode="before")
    @classmethod
    def _no_field_metadata_overlap(cls, data: Any) -> Any:
        _reject_field_metadata_overlap(cls, data)
        return data

    @property
    def is_embedded(self) -> bool:
        return self.embedding is not None


class PagedDocumentChunk(DocumentChunk):
    """A DocumentChunk originating from a paginated source, with a known page number."""

    metadata: SerializeAsAny[PagedDocumentChunkMetadata]


class Document(BaseModel):
    """Represents a fully extracted document from any extractor."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: VespaKey = VespaKey("")
    source_id: SourceId
    content: str
    # SerializeAsAny so chunk/metadata subtypes serialize by their runtime type (subclass fields
    # like PagedDocumentChunk.page_number or DocumentFileMetadata.filename survive round-trips).
    chunks: Sequence[SerializeAsAny[DocumentChunk]] = Field(default_factory=list)
    metadata: SerializeAsAny[DocumentMetadata] = Field(default_factory=DocumentMetadata)

    @model_validator(mode="before")
    @classmethod
    def _autocompute_id(cls, data: Any) -> Any:
        """Derive a deterministic id from source_id when one isn't provided."""
        if isinstance(data, dict) and not data.get("id"):
            source_id = data.get("source_id")
            if source_id is not None:
                data = {**data, "id": compute_id(source_id)}
        return data

    @model_validator(mode="before")
    @classmethod
    def _no_field_metadata_overlap(cls, data: Any) -> Any:
        _reject_field_metadata_overlap(cls, data)
        return data


class ChunkPatch(BaseModel):
    """Partial update to a single chunk's fields.

    Only fields explicitly set are changed (a value assigns; an omitted field is left
    unchanged). Metadata is merged key by key downstream (a value assigns, ``None``
    removes). ``content`` and ``embedding`` are structurally required and may be
    reassigned but not cleared to ``None``; the caller owns embedding consistency.

    Subclass in parallel with a ``DocumentChunk`` subclass to patch first-class
    custom fields.
    """

    model_config = ConfigDict(extra="forbid")

    content: str | None = None
    embedding: list[float] | None = None
    metadata: DocumentChunkMetadata | None = None

    @model_validator(mode="before")
    @classmethod
    def _no_field_metadata_overlap(cls, data: Any) -> Any:
        _reject_field_metadata_overlap(cls, data)
        return data

    @model_validator(mode="after")
    def _reject_clearing_required_fields(self) -> Self:
        for name in ("content", "embedding"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be cleared to None; omit it to leave it unchanged")
        return self


class DocumentPatch(BaseModel):
    """Partial update to document-scoped fields, applied uniformly to every chunk.

    Document-scoped fields are physically identical on every chunk of the source
    document, so a document patch yields the same value on all of them. Subclass in
    parallel with a ``Document`` subclass to patch first-class custom fields.
    """

    model_config = ConfigDict(extra="forbid")

    metadata: DocumentMetadata | None = None

    @model_validator(mode="before")
    @classmethod
    def _no_field_metadata_overlap(cls, data: Any) -> Any:
        _reject_field_metadata_overlap(cls, data)
        return data
