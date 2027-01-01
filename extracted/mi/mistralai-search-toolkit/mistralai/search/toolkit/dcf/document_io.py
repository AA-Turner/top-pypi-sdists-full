"""Split an extracted toolkit ``Document`` into a text part and a structure part, and rejoin it.

``serialize_document`` handles the hard half — an extracted document is several concrete chunk and
metadata classes, and the registry round-trips them without downcasting.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict

from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.document.serialization import (
    DocumentTypeRegistry,
    SerializedDocument,
    deserialize_document,
    serialize_document,
)

CONTENT_FIELD = "content"
CHUNKS_FIELD = "chunks"

# Vectors, and the model that produced them. A container holds neither (§2): they are a projection
# made at index time, and the index is where they live. Serialising a chunk carries them along
# because `DocumentChunk` declares them, so they are dropped on the way into `structure` — always,
# not only when unset, since a populated one would be an embedding stored in a container.
EMBEDDING_FIELDS = ("embedding",)
EMBEDDING_METADATA_FIELDS = ("embedder_name",)


class SplitDocumentError(ValueError):
    """Raised when a stored pair of parts cannot be put back together."""


class SplitDocument(BaseModel):
    """An extracted document as the two parts a container stores it in."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    content: str
    """The document's text. Written verbatim to ``parts/content.md``."""

    structure: SerializedDocument
    """Everything else — document metadata and per-chunk offsets. Written to ``parts/structure.json``."""


def split_document(document: Document, registry: DocumentTypeRegistry) -> SplitDocument:
    """Reduce a document to its text and the addressing data needed to rebuild it."""
    serialized = serialize_document(document, registry)
    payload = dict(serialized.payload)
    content = payload.get(CONTENT_FIELD) or ""

    payload[CONTENT_FIELD] = ""
    payload[CHUNKS_FIELD] = [
        _without_embedding(_without_slice_text(chunk, content)) for chunk in payload.get(CHUNKS_FIELD, [])
    ]

    return SplitDocument(
        content=content,
        structure=serialized.model_copy(update={"payload": payload}),
    )


def join_document(content: str, structure: SerializedDocument, registry: DocumentTypeRegistry) -> Document:
    """Rebuild the document ``split_document`` took apart."""
    payload = dict(structure.payload)
    payload[CONTENT_FIELD] = content
    payload[CHUNKS_FIELD] = [_with_slice_text(chunk, content) for chunk in payload.get(CHUNKS_FIELD, [])]

    return deserialize_document(structure.model_copy(update={"payload": payload}), registry)


def _slice_for(chunk: dict[str, Any], content: str) -> str | None:
    """The content this chunk's own offsets name, or ``None`` if they do not name one."""
    start, end = chunk.get("start_offset"), chunk.get("end_offset")
    if not isinstance(start, int) or not isinstance(end, int):
        return None
    if start < 0 or end > len(content) or start > end:
        return None
    return content[start:end]


def _without_slice_text(chunk: dict[str, Any], content: str) -> dict[str, Any]:
    """Drop this chunk's text if the content part already holds it at these offsets."""
    if chunk.get(CONTENT_FIELD) != _slice_for(chunk, content):
        return chunk
    reduced = dict(chunk)
    del reduced[CONTENT_FIELD]
    return reduced


def _without_embedding(chunk: dict[str, Any]) -> dict[str, Any]:
    """The chunk without its vector, or the name of what produced one."""
    reduced = {key: value for key, value in chunk.items() if key not in EMBEDDING_FIELDS}
    metadata = reduced.get("metadata")
    if isinstance(metadata, dict):
        reduced["metadata"] = {k: v for k, v in metadata.items() if k not in EMBEDDING_METADATA_FIELDS}
    return reduced


def _with_slice_text(chunk: dict[str, Any], content: str) -> dict[str, Any]:
    """Put back the text dropped on the way out. A chunk that kept its own is left alone."""
    if CONTENT_FIELD in chunk:
        return chunk
    text = _slice_for(chunk, content)
    if text is None:
        raise SplitDocumentError(
            f"Chunk {chunk.get('id', '<unknown>')!r} carries no text and its offsets "
            f"({chunk.get('start_offset')}, {chunk.get('end_offset')}) do not name a slice of a "
            f"{len(content)}-character content part; the two parts were written apart or one was truncated"
        )
    return {**chunk, CONTENT_FIELD: text}


__all__ = [
    "CHUNKS_FIELD",
    "EMBEDDING_FIELDS",
    "EMBEDDING_METADATA_FIELDS",
    "CONTENT_FIELD",
    "SplitDocument",
    "SplitDocumentError",
    "join_document",
    "split_document",
]
