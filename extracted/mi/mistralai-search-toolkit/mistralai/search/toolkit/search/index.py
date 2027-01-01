from enum import StrEnum
from typing import Protocol, TypeVar, runtime_checkable

from mistralai.search.toolkit.context import IngestContext, RetrievalContext
from mistralai.search.toolkit.document import ChunkPatch, ChunkType, Document, DocumentPatch, SourceId, VespaKey
from mistralai.search.toolkit.embedding import EmbeddingModel
from mistralai.search.toolkit.search.models import (
    BaseSearchQuery,
    KeywordSearchQuery,
    SearchResult,
    VectorSearchQuery,
)
from mistralai.search.toolkit.search.retriever import RetrieverT

SearchQueryT = TypeVar("SearchQueryT", bound=BaseSearchQuery, contravariant=True)


class NavigationDirection(StrEnum):
    NEXT = "next"
    PREVIOUS = "previous"


class GrepMode(StrEnum):
    PHRASE = "phrase"
    TERM = "term"


@runtime_checkable
class StoreIndex(Protocol[SearchQueryT]):
    """Writable store: search + document mutations + index lifecycle."""

    async def index_document(self, document: Document, context: IngestContext = IngestContext()) -> None:
        """Index a document in the store (create or replace).

        Args:
            document: Document to index
            context: Ingestion context

        Raises:
            IndexingError: If indexing fails
        """
        ...

    async def delete_document(self, doc_id: VespaKey, context: IngestContext = IngestContext()) -> None:
        """Delete a document from the store.

        Args:
            doc_id: ID of the document to delete
            context: Ingestion context
        """
        ...

    async def search(self, query: SearchQueryT, context: RetrievalContext = RetrievalContext()) -> list[SearchResult]:
        """Search the index using the provided query.

        Args:
            query: Search query parameters
            context: Retrieval context

        Returns:
            List of search results ordered by relevance score
        """
        ...


@runtime_checkable
class KeywordStoreIndex(StoreIndex[KeywordSearchQuery], Protocol):
    """Writable keyword store with index lifecycle."""


@runtime_checkable
class VectorStoreIndex(StoreIndex[VectorSearchQuery], Protocol):
    """Writable vector store with index lifecycle."""

    embedding_model: EmbeddingModel


@runtime_checkable
class NavigableIndex(Protocol):
    """Positional navigation capability for chunk-per-document indices.

    Only backends that store one Vespa document per chunk (DOCUMENT_PER_CHUNK)
    implement this protocol. Callers can check capability at runtime with
    ``isinstance(index, NavigableIndex)``.
    """

    async def navigate(
        self,
        source_id: SourceId,
        start_offset: int,
        end_offset: int,
        direction: NavigationDirection,
        *,
        top_k: int = 1,
        content_type: ChunkType = ChunkType.CONTENT,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        """Return adjacent chunks from a position within a source.

        Offsets follow the ``[start, end)`` half-open convention used by
        ``DocumentChunk``. ``NEXT`` fetches chunks whose
        ``chunk.start_offset >= end_offset``; ``PREVIOUS`` fetches chunks
        whose ``chunk.end_offset <= start_offset``.

        To compose an ``open`` window around a chunk, combine
        ``navigate(..., start_offset=chunk.start_offset, direction=PREVIOUS)``
        and ``navigate(..., end_offset=chunk.end_offset, direction=NEXT)``.

        ``NEXT`` returns the first ``top_k`` chunks after ``end_offset``.
        ``PREVIOUS`` returns the last ``top_k`` chunks before ``start_offset``.
        Results are unranked and returned in reading order (ascending ``start_offset``),
        filtered by ``content_type`` (default ``ChunkType.CONTENT``).

        Args:
            source_id: Stable identifier of the source document.
            start_offset: Boundary for ``PREVIOUS`` navigation (inclusive).
            end_offset: Boundary for ``NEXT`` navigation (exclusive).
            direction: ``NEXT`` to move forward, ``PREVIOUS`` to move backward.
            top_k: Maximum number of adjacent chunks to return.
            content_type: Filter results to this chunk type.
            context: Retrieval context (carries ``group_id`` for streaming mode).

        Returns:
            Nearest chunks in the requested direction, in reading order (ascending
            ``start_offset``). Empty list if no chunk exists in the requested
            direction (source boundary reached).

        Raises:
            SourceNotFoundError: If ``source_id`` does not match any existing source.
        """
        ...

    async def read(
        self,
        source_id: SourceId,
        start_offset: int | None,
        end_offset: int | None,
        *,
        content_type: ChunkType = ChunkType.CONTENT,
        top_k: int = 20,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        """Return chunks contained within a character span of a source.

        Offsets follow the ``[start, end)`` half-open convention used by
        ``DocumentChunk``. Fetches chunks whose span falls entirely within
        the requested range (i.e. ``chunk.start_offset >= start_offset``
        and ``chunk.end_offset <= end_offset``). Pass ``None`` for either
        bound to leave it open (read from the beginning, or to the end).

        Results are unranked and returned in reading order (ascending ``start_offset``),
        filtered by ``content_type`` (default ``ChunkType.CONTENT``).

        Args:
            source_id: Stable identifier of the source document.
            start_offset: Inclusive lower bound (``None`` = from start of source).
            end_offset: Exclusive upper bound (``None`` = to end of source).
            content_type: Filter results to this chunk type.
            top_k: Maximum number of chunks to return.
            context: Retrieval context (carries ``group_id`` for streaming mode).

        Returns:
            Chunks in reading order (ascending ``start_offset``). Empty list if no
            chunk falls within the requested range.

        Raises:
            SourceNotFoundError: If ``source_id`` does not match any existing source.
        """
        ...

    async def get_chunk(
        self,
        chunk_id: VespaKey,
        *,
        context: RetrievalContext = RetrievalContext(),
    ) -> SearchResult | None:
        """Fetch a single chunk by its canonical identifier.

        Resolves ``chunk_id`` (the ``id`` field of a ``SearchResultChunk``) to
        its full ``SearchResult``, including ``source_id``, ``start_offset``,
        and ``end_offset``. Returns ``None`` if no chunk with that id exists.

        The primary use case is implementing ``open(chunk_id)`` at the MCP /
        tool layer: rather than forcing callers to carry ``(source_id,
        start_offset, end_offset)`` from a search hit, the tool passes only the
        opaque ``chunk_id`` and the server resolves position before dispatching
        ``navigate`` calls.

        Args:
            chunk_id: Canonical chunk identifier (the ``id`` field of a
                ``SearchResultChunk``).
            context: Retrieval context (carries ``group_id`` for streaming mode).

        Returns:
            The ``SearchResult`` for the chunk with ``score=0.0``, or ``None``
            if not found.
        """
        ...

    async def grep(
        self,
        source_id: SourceId,
        pattern: str,
        *,
        mode: GrepMode = GrepMode.PHRASE,
        content_type: ChunkType = ChunkType.CONTENT,
        top_k: int = 5,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        """Lexical text match within a single source — no vector or semantic ranking.

        Searches for ``pattern`` in the ``content`` field of chunks belonging to
        ``source_id``. The pattern is passed as a bound query parameter (no escaping
        or injection concern).

        The ``mode`` controls how the pattern is tokenised:

        - ``"phrase"`` (default): consecutive ordered terms — all tokens must appear
          in the exact order given.
        - ``"term"``: independent terms — all tokens must match, but in any position.

        What counts as a token is backend-defined, and the backends differ. Vespa matches
        whole tokens through its linguistic pipeline, so ``"cat"`` does not match
        ``"category"`` and punctuation between terms is irrelevant. SQL backends match a
        case-insensitive substring instead, so ``"cat"`` does match ``"category"`` and a
        phrase is sensitive to the exact whitespace between its terms. Consult the
        implementation's own docstring before relying on either behaviour.

        Results are unranked and returned in reading order (ascending ``start_offset``),
        filtered by ``content_type`` (default ``ChunkType.CONTENT``).

        Args:
            source_id: Stable identifier of the source document.
            pattern: Raw text pattern to search for.
            mode: ``"phrase"`` (default) or ``"term"``.
            content_type: Filter results to this chunk type.
            top_k: Maximum number of chunks to return.
            context: Retrieval context (carries ``group_id`` for streaming mode).

        Returns:
            Chunks in reading order (ascending ``start_offset``). Empty list if no
            chunk matches the pattern.

        Raises:
            SourceNotFoundError: If ``source_id`` does not match any existing source.
        """
        ...


INDEXED_VERSION_KEY = "indexed_version"
"""``Document.metadata`` key carrying the token a document was indexed with — see ``VersionedIndex``."""


@runtime_checkable
class VersionedIndex(Protocol):
    """Reports the version token a document carried when it was last indexed.

    Lets a writer skip work it has already done. Before calling ``index_document`` it stamps an
    opaque token into ``Document.metadata`` under ``INDEXED_VERSION_KEY`` — a digest of whatever
    it considers its inputs — and asks here what token the store currently holds. It re-indexes
    when the answer differs from the token it would produce now.

    Holding that record in the index rather than beside it is what makes it correct per
    collection: two collections are two stores and answer independently, so a document indexed
    into both cannot invalidate its own record in either. Somewhere else to put it always has to
    be keyed by which index it describes.

    The token is opaque to the store — compared for equality, never parsed. Backends persist
    document metadata already, so implementing this is a read of what ``index_document`` was
    given, not a new thing to store.

    Only backends that can retrieve document metadata by id implement this protocol. Callers
    check capability at runtime with ``isinstance(index, VersionedIndex)``, and must treat its
    absence as "cannot show this is current" rather than as an error.
    """

    async def indexed_version(self, document_id: str, context: RetrievalContext = RetrievalContext()) -> str | None:
        """Return the token ``document_id`` was last indexed with.

        Args:
            document_id: The ``id`` of the indexed document.
            context: Retrieval context.

        Returns:
            The token, or ``None`` both for a document the store does not hold and for one
            indexed without a token. The two are not distinguished because they mean the same
            thing to a caller: nothing here shows the document is current.
        """
        ...


@runtime_checkable
class PatchableIndex(Protocol):
    """Partial-update (patch) capability for chunk-per-document indices.

    Only backends that store one Vespa document per chunk (DOCUMENT_PER_CHUNK)
    implement this protocol. Callers can check capability at runtime with
    ``isinstance(index, PatchableIndex)``.

    A patch carries only the fields the caller explicitly sets; anything left unset
    is untouched. Metadata is merged key by key (a value assigns, ``None`` removes),
    consistent with how full-document ingest drops ``None`` metadata.
    """

    async def patch_document(
        self, document_id: VespaKey, patch: DocumentPatch, context: IngestContext = IngestContext()
    ) -> None:
        """Apply ``patch`` to every chunk of the source document.

        Each set field takes the same value on all chunks. Without ``metadata``,
        the call can return before every chunk shows the new values.

        Raises:
            DocumentNotFoundError: If no chunk exists for ``document_id``.
        """
        ...

    async def patch_chunk(
        self, chunk_id: VespaKey, patch: ChunkPatch, context: IngestContext = IngestContext()
    ) -> None:
        """Apply ``patch`` to a single chunk.

        Raises:
            ChunkNotFoundError: If no chunk with ``chunk_id`` exists.
        """
        ...


@runtime_checkable
class RetrievableIndex(Protocol[RetrieverT]):
    """Retriever-query capability.

    Indices that support the Retriever query DSL implement this protocol
    alongside ``StoreIndex``. Callers check capability at runtime with
    ``isinstance(index, RetrievableIndex)``.

    Generic over the retriever union a backend accepts: each backend binds
    ``RetrievableIndex`` to its own closed retriever union, so the retriever
    types it supports are a type-level constraint.

    Unlike ``StoreIndex.search``, which takes a backend-specific
    ``SearchQuery``, ``retrieve`` takes a backend-agnostic ``Retriever`` that
    describes what to match (keyword text or a precomputed embedding) and how
    to filter it. The index interprets it.
    """

    async def retrieve(
        self,
        retriever: RetrieverT,
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResult]:
        """Search the index using a Retriever query (keyword or nearest-neighbour).

        Args:
            retriever: The retriever query describing what to match and how.
            context: Retrieval context.

        Returns:
            List of search results ordered by relevance score.
        """
        ...
