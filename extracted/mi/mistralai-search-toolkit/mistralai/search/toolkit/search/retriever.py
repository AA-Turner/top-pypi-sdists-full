"""Retriever query models for the Retriever query DSL.

A retriever describes *what* to match and *how* to rank it: a keyword
retriever matches text against a field, a nearest-neighbour retriever ranks by
embedding distance. Both carry an optional ``Filter`` to narrow the candidate
set before ranking.

The types are backend-agnostic: they carry no embedder, no SQL, no HTTP. An
index that implements ``RetrievableIndex`` interprets them.

These are the single source of truth: ``search/studio`` imports them rather
than defining its own copies.
"""

from __future__ import annotations

from abc import ABC
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field, model_validator

from mistralai.search.toolkit.search.filter import Filter

MAX_TOP_K = 1000
"""Upper bound on ``top_k`` so an oversized request is rejected before the backend builds a large scan."""

DEFAULT_TOP_K = 20
"""Default page size when the caller omits ``top_k``."""

FilterT = TypeVar("FilterT", bound=Filter)
"""TypeVar for the filter union a backend accepts on its retrievers."""


class BaseRetriever(BaseModel, ABC, frozen=True):
    top_k: int = Field(default=DEFAULT_TOP_K, gt=0, le=MAX_TOP_K)
    """The number of elements to retrieve."""

    type: str
    """Discriminator value. Each subclass narrows this to a ``Literal`` (with a
    default) so the discriminated union dispatches on it. Declared on the base
    so ``retriever.type`` is statically visible without narrowing the union."""


class BaseLeafRetriever(BaseRetriever, Generic[FilterT], ABC, frozen=True):
    """A retriever that produces a ranking directly: a building block of composites."""


LeafT = TypeVar("LeafT", bound=BaseLeafRetriever)


class BaseCompositeRetriever(BaseRetriever, Generic[LeafT], ABC, frozen=True):
    """A retriever that fuses or combines other retrievers rather than ranking directly."""

    retrievers: list[LeafT] = Field(min_length=1)
    """Child retrievers to combine. Each must return at least ``top_k`` candidates
    (its own ``top_k`` must be >= this retriever's ``top_k``)."""


class CoreKeywordRetriever(BaseLeafRetriever[FilterT], frozen=True):
    """
    Retrieve document chunks with similar keywords to the given query.

    Note that generally non-useful "stopwords" that will appear in most every
    document ('and', 'but', 'a' in English for example) are skipped.
    """

    type: Literal["keyword"] = "keyword"

    query: str
    """The query string from which to match keywords."""

    operator: Literal["or", "and"] = "or"
    """
    How to match the keywords from the query to the target text:
        - ``or``: any of the keywords being present is counted as a match
        - ``and``: all of the keywords must be present for a match
    """

    filter: FilterT | None = None
    """An optional filter to apply to results that match the query string."""

    field: str | None = None
    """
    Field to match keywords against.
    If not given, defaults to the 'content' field found on all chunks.
    """


class CoreNearestNeighbourRetriever(BaseLeafRetriever[FilterT], frozen=True):
    """Retrieve document chunks whose embeddings are closest to the query's."""

    type: Literal["nearest_neighbour"] = "nearest_neighbour"

    query: str | None = None
    """Optional raw query text; informational only. The caller is responsible for embedding."""

    query_embedding: list[float] | None = Field(default=None, min_length=1)
    """
    Precomputed query vector.

    Required when calling an index that has no embedder, or whenever the
    caller wants to skip server-side embedding. The ``RetrievableIndex``
    protocol itself never embeds: it expects a vector here.
    """

    field: str | None = None
    """
    Field containing an embedding to rank against.
    Defaults to 'content_embedding'.
    """

    filter: FilterT | None = None
    """An optional filter to apply to results that match the query."""

    max_candidates: int | None = Field(default=None, ge=1, le=1000)
    """ANN candidate pool size; ``None`` leaves the choice to the backend.

    Must be at least ``top_k`` (enforced by the backend), since the candidate
    list bounds the result set.
    """

    @model_validator(mode="after")
    def validate_bounds(self) -> CoreNearestNeighbourRetriever:
        if self.query is None and self.query_embedding is None:
            raise ValueError("One of query or query_embedding is required")
        return self


class CoreRRFRetriever(BaseCompositeRetriever[LeafT], Generic[LeafT, FilterT], frozen=True, serialize_by_alias=True):
    """Fuse child retriever rankings via reciprocal rank fusion."""

    type: Literal["rrf"] = "rrf"

    weights_in: list[float] | None = Field(default=None, alias="weights", serialization_alias="weights")
    """One weight per child retriever, or ``None`` for equal weight (resolved
    by the ``weights`` property). When provided, must be the same length as
    ``retrievers`` and all positive."""

    rank_constant: int = Field(default=60, gt=0)
    """RRF rank constant. Lower emphasises top ranks, higher smooths them."""

    filter: FilterT | None = None
    """Optional filter pushed down to every child retriever, ANDed onto any
    filter the child already carries."""

    @property
    def weights(self) -> list[float]:
        """One weight per child retriever; equal weight (1.0 each) when omitted."""
        if self.weights_in is None:
            return [1.0] * len(self.retrievers)
        return self.weights_in

    @model_validator(mode="after")
    def _check_weights(self) -> CoreRRFRetriever:
        if self.weights_in is None:
            return self
        if len(self.weights_in) != len(self.retrievers):
            raise ValueError("weights must have the same length as retrievers")
        if any(w <= 0 for w in self.weights_in):
            raise ValueError("weights must be positive")
        return self

    @model_validator(mode="after")
    def _check_child_top_k(self) -> CoreRRFRetriever:
        too_small = [i for i, r in enumerate(self.retrievers) if r.top_k < self.top_k]
        if too_small:
            raise ValueError(f"each child retriever top_k must be >= the RRF top_k (offenders at indices {too_small})")
        return self


RetrieverT = TypeVar("RetrieverT", bound=BaseRetriever, contravariant=True)
"""TypeVar for the retriever union a backend accepts. Used by ``RetrievableIndex``."""
