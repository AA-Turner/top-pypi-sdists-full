"""Mantle-owned types for the knowledge store public surface.

User-facing request/settings/result shapes use Pydantic so they validate at the
boundary. Connection settings use plain ``params``; search takes query text and
threshold only.
"""

from __future__ import annotations

from typing import Any, Mapping

from pydantic import BaseModel, ConfigDict, Field


class Document(BaseModel):
    """A single retrievable document on the Mantle knowledge API."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    """One hit returned from a knowledge store search."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    score: float | None = None

    @classmethod
    def from_document(cls, document: Document) -> SearchResult:
        return cls(text=document.text, metadata=dict(document.metadata))


class SearchResultList(BaseModel):
    """Collection of search hits plus optional metadata."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    results: list[SearchResult] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_document_list(cls, documents: list[Document]) -> SearchResultList:
        return cls(
            results=[SearchResult.from_document(doc) for doc in documents],
            metadata={"total_results": len(documents)},
        )


class SearchRequest(BaseModel):
    """Mantle search arguments: query text and a score threshold.

    Result count stays backend-default.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    query: str = Field(min_length=1)
    threshold: float = 0.0


class KnowledgeStoreSettings(BaseModel):
    """Connection / store settings without ``EndpointConfig``.

    Custom stores and builtins read connection keys from ``params``.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    params: Mapping[str, Any] = Field(default_factory=dict)
