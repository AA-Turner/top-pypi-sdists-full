"""Convert Mantle search results back to the CALM result dataclasses."""

from __future__ import annotations

from typing import Any

from rasa.core.information_retrieval.information_retrieval import (
    SearchResult,
    SearchResultList,
)


def to_core_search_results(results: Any) -> SearchResultList:
    """Copy a Mantle ``SearchResultList`` into the CALM dataclass."""
    return SearchResultList(
        results=[
            SearchResult(
                text=item.text,
                metadata=dict(item.metadata),
                score=item.score,
            )
            for item in results.results
        ],
        metadata=dict(results.metadata),
    )
