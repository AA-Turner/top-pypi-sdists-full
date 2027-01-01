from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from mistralai.search.toolkit.document import ChunkType, compute_id
from mistralai.search.toolkit.search.filter import SearchFilter


class BaseSearchQuery(BaseModel):
    """Common query parameters shared by all search query types."""

    top_k: int = 10
    include_metadata: bool = True
    include_content: bool = True
    exclude_ids: set[str] = Field(default_factory=set)
    exclude_source_ids: set[str] = Field(default_factory=set)
    """Whole documents to leave out, by ``source_id``.

    Excluding every chunk of a document is not the same thing: a caller that reads results as
    documents -- see :mod:`mistralai.search.toolkit.retrieval.rerankers.documents` -- knows one
    chunk id per document, and the ones it has not seen come straight back. Filtering here rather
    than after the fetch also means the excluded rows do not consume ``top_k``.
    """
    filter: SearchFilter | None = None
    """Only chunks matching this — see :data:`~mistralai.search.toolkit.search.filter.SearchFilter`.

    Applied before ranking, like the exclusions, so a selective filter does not spend ``top_k`` on
    rows it would drop.
    """


class KeywordSearchQuery(BaseSearchQuery):
    """Query parameters for keyword-based search."""

    query: str


class ApproximateQueryOptions(BaseModel):
    """Options for approximate nearest neighbor (ANN) search."""

    max_candidates: int | None = None
    """ANN candidate pool size; ``None`` uses the backend default.

    Postgres maps this to ``hnsw.ef_search``. Vespa maps it to ``targetHits``
    for document-per-chunk queries without a custom query profile.
    """


class VectorSearchQuery(BaseSearchQuery):
    """Query parameters for vector similarity search, with optional keyword query for hybrid ranking."""

    embedding: list[float]
    query: str | None = None
    approximate_options: ApproximateQueryOptions = Field(default_factory=ApproximateQueryOptions)
    """Tuning for the approximate nearest neighbour search the backends perform."""


class SearchResultChunk(BaseModel):
    """Represents a text chunk retrieved from a search index.

    Atom identity fields:
        source_id:  Stable identifier for the source document (e.g. filepath, URL).
        locator:    Semantic position within the source (e.g. ``"chunk_idx:3"``).
        parent_ref: Deterministic ID of the parent document (``compute_id(source_id)``).
        id:         Deterministic chunk ID, auto-computed as ``compute_id(source_id, locator)``
                    when not explicitly provided.

    ``start_offset``/``end_offset`` mirror :class:`DocumentChunk`. They must be
    passed explicitly but may be ``None`` for indices that do not return offsets
    at search time (e.g. the Vespa multi-chunk schema).

    ``extra="allow"`` so non-metadata custom fields retrieved from the index (e.g.
    DOCUMENT_PER_CHUNK schema root fields) are exposed as first-class attributes
    rather than folded into ``metadata``. Document-level custom fields surface under
    a ``document_`` prefix (e.g. ``Article.title`` -> ``chunk.document_title``).
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    id: str = ""
    source_id: str
    locator: str
    start_offset: int | None  # inclusive
    end_offset: int | None  # exclusive
    chunk_type: ChunkType
    parent_ref: str | None = None
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def _fill_id(cls, values: Any) -> Any:
        """Compute ``id`` from ``source_id`` + ``locator`` when not explicitly provided."""
        if isinstance(values, dict) and not values.get("id"):
            source_id, locator = values.get("source_id"), values.get("locator")
            if source_id is not None and locator is not None:
                values["id"] = compute_id(source_id, locator)
        return values


class SearchResult(BaseModel):
    """Result from vector/keyword search."""

    model_config = ConfigDict(frozen=True)

    chunk: SearchResultChunk
    score: float
    distance: float | None = None
    retriever_id: str | None = None


class SearchResultGroup(BaseModel):
    """Results corresponding to a retrieval or processing flow."""

    group_id: str
    results: list[SearchResult]
