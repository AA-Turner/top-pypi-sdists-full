"""Pure mappers between toolkit Document/SearchResult and the Mistral Search Index REST wire format.

No I/O, no HTTP, no SDK imports. Mirrors the postgres plugin's mapping.py split.
"""

from typing import Any

from mistralai.search.toolkit.document import ChunkType, Document, DocumentChunk
from mistralai.search.toolkit.mistral_search_index.models import (
    NavigationChunkResponse,
    SearchHitResponse,
)
from mistralai.search.toolkit.search import SearchResult, SearchResultChunk

# Fields the server computes from source_id/locator; callers must not provide them.
_SERVER_COMPUTED = frozenset({"id", "document_id"})

# Canonical Document fields excluded from the wire document scope.
_DOC_CANONICAL = frozenset({"source_id", "content", "chunks", "metadata", "id"}) | _SERVER_COMPUTED

# Canonical DocumentChunk fields excluded from the wire chunk scope.
_CHUNK_CANONICAL = (
    frozenset(
        {
            "id",
            "source_id",
            "locator",
            "start_offset",
            "end_offset",
            "chunk_type",
            "content",
            "metadata",
            "embedding",
            "parent_ref",
        }
    )
    | _SERVER_COMPUTED
)

# Fields already consumed by the SearchResultChunk constructor; the rest are custom.
_CHUNK_RESPONSE_CANONICAL = frozenset(
    {"id", "source_id", "locator", "start_offset", "end_offset", "chunk_type", "parent_ref", "content", "metadata"}
)


def _custom_fields(model: Any, canonical: frozenset[str]) -> dict[str, Any]:
    dumped = model.model_dump(mode="json", exclude_none=True)
    return {key: value for key, value in dumped.items() if key not in canonical and key not in _SERVER_COMPUTED}


def chunk_to_input_chunk(document: Document, chunk: DocumentChunk) -> dict[str, Any]:
    """Map one toolkit chunk to a wire chunk dict for the REST ingest endpoint."""
    if chunk.embedding is None:
        raise ValueError(f"chunk {chunk.id!r} has no embedding; content_embedding is required for ingest")
    wire: dict[str, Any] = {
        "content": chunk.content,
        "locator": chunk.locator,
        "start_offset": chunk.start_offset,
        "end_offset": chunk.end_offset,
        "chunk_type": chunk.chunk_type.value,
        "content_embedding": chunk.embedding,
    }
    if chunk.parent_ref is not None:
        wire["parent_ref"] = chunk.parent_ref
    metadata = chunk.metadata.model_dump(mode="json", exclude_none=True)
    if metadata:
        wire["metadata"] = metadata
    wire.update(_custom_fields(chunk, _CHUNK_CANONICAL))
    return wire


def document_to_input_documents(document: Document) -> list[dict[str, Any]]:
    """Map one toolkit Document to a single element list for the REST ingest endpoint."""
    wire_doc: dict[str, Any] = {"source_id": document.source_id}
    document_metadata = document.metadata.model_dump(mode="json", exclude_none=True)
    if document_metadata:
        wire_doc["document_metadata"] = document_metadata
    wire_doc.update(_custom_fields(document, _DOC_CANONICAL))
    wire_doc["chunks"] = [chunk_to_input_chunk(document, chunk) for chunk in document.chunks]
    return [wire_doc]


def hit_to_search_result(hit: SearchHitResponse, index_name: str) -> SearchResult:
    """Map one wire search hit to a toolkit SearchResult."""
    chunk_data = hit.chunk
    chunk = SearchResultChunk(
        id=chunk_data.id,
        source_id=chunk_data.source_id,
        locator=chunk_data.locator,
        start_offset=chunk_data.start_offset,
        end_offset=chunk_data.end_offset,
        chunk_type=ChunkType(chunk_data.chunk_type),
        parent_ref=chunk_data.parent_ref,
        content=chunk_data.content,
        metadata=chunk_data.metadata,
    )
    custom = {k: v for k, v in chunk_data.model_dump(mode="json").items() if k not in _CHUNK_RESPONSE_CANONICAL}
    if custom:
        chunk = chunk.model_copy(update=custom)
    return SearchResult(
        chunk=chunk,
        score=hit.score,
        distance=hit.distance,
        retriever_id=index_name,
    )


def nav_chunk_to_search_result(chunk: NavigationChunkResponse, index_name: str) -> SearchResult:
    """Map one unranked navigation chunk to a toolkit ``SearchResult``.

    Navigation results carry no score or distance; the protocol fixes them at
    ``score=0.0`` / ``distance=None`` (mirroring ``PostgresStoreIndex``).
    """
    built = SearchResultChunk(
        id=chunk.id,
        source_id=chunk.source_id,
        locator=chunk.locator,
        start_offset=chunk.start_offset,
        end_offset=chunk.end_offset,
        chunk_type=ChunkType(chunk.chunk_type),
        parent_ref=chunk.parent_ref,
        content=chunk.content,
        metadata=chunk.metadata,
    )
    custom = {k: v for k, v in chunk.model_dump(mode="json").items() if k not in _CHUNK_RESPONSE_CANONICAL}
    if custom:
        built = built.model_copy(update=custom)
    return SearchResult(
        chunk=built,
        score=0.0,
        distance=None,
        retriever_id=index_name,
    )
