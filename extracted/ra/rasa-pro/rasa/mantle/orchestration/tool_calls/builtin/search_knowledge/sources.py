"""Search the local references index and connected knowledge stores.

Sources run together. One source that raises is omitted, and so is a store
that exceeds its time cap. Hits are concatenated, local index first, then each
store in configured order. Scores are not compared across sources.
"""

from __future__ import annotations

import asyncio
from typing import Any, Sequence

import structlog

from rasa.api.knowledge.v1.constants import DEFAULT_SEARCH_TIMEOUT_SECONDS
from rasa.api.knowledge.v1.types import SearchRequest
from rasa.core.information_retrieval import (
    InformationRetrieval,
    SearchResult,
    SearchResultList,
)
from rasa.mantle.config.knowledge_stores import (
    REFERENCES_STORE_ID,
    ConnectedKnowledgeStore,
)

structlogger = structlog.get_logger()


async def search_knowledge_sources(
    *,
    query: str,
    index: InformationRetrieval | None,
    stores: Sequence[ConnectedKnowledgeStore],
) -> SearchResultList:
    """Search every available source and merge the hits.

    Args:
        query: Query text after the knowledge-query hook. Not empty.
        index: Packaged references index, or ``None`` when the project has
            no ``references/`` files.
        stores: Stores connected at agent load, in ``integrations.yml`` order.

    Returns:
        Core search results. Each hit's metadata ``store`` is ``references``
        or the store id. An empty list means every source missed or failed.
    """
    searches: list[Any] = []
    if index is not None:
        searches.append(_search_index(index, query))
    searches.extend(_search_store(connected, query) for connected in stores)
    if not searches:
        return SearchResultList(results=[], metadata={})

    parts = await asyncio.gather(*searches)
    merged = [hit for part in parts for hit in part]
    return SearchResultList(results=merged, metadata={})


async def _search_index(index: InformationRetrieval, query: str) -> list[SearchResult]:
    """Return local-index hits, or none when retrieval fails.

    The index is not capped: it never was, and a slow embedding call there
    should not silently drop the project's own knowledge.
    """
    try:
        found = await index.search(query, tracker_state={})
        return [
            _stamp(hit.text, hit.metadata, hit.score, REFERENCES_STORE_ID)
            for hit in found.results
        ]
    except Exception as error:
        # One source must not cancel the others, and a hit that cannot be
        # copied is that source's failure, not the call's.
        structlogger.warning(
            "mantle.search_knowledge.failed",
            error_type=_failure_type(error),
        )
        return []


async def _search_store(
    connected: ConnectedKnowledgeStore, query: str
) -> list[SearchResult]:
    """Return one store's hits, or none when it errors, times out, or misreports."""
    try:
        found = await asyncio.wait_for(
            connected.store.search(SearchRequest(query=query)),
            timeout=DEFAULT_SEARCH_TIMEOUT_SECONDS,
        )
        return [
            _stamp(hit.text, hit.metadata, hit.score, connected.id)
            for hit in found.results
        ]
    except asyncio.TimeoutError:
        structlogger.warning(
            "mantle.knowledge_store.search.timed_out",
            store_id=connected.id,
            timeout_seconds=DEFAULT_SEARCH_TIMEOUT_SECONDS,
        )
        return []
    except Exception as error:
        # A custom store can return a hit that cannot be copied onto the core
        # type. That drops this store only.
        structlogger.warning(
            "mantle.knowledge_store.search.skipped",
            store_id=connected.id,
            error_type=_failure_type(error),
        )
        return []


def _failure_type(error: Exception) -> str:
    """Name the underlying failure, never its text.

    A store wraps client errors in its own exception type, so the wrapper alone
    cannot tell an auth failure from a missing collection. The text can name a
    path or embed the query, so only the type is logged.
    """
    return type(error.__cause__ or error).__name__


def _stamp(text: str, metadata: Any, score: Any, store_id: str) -> SearchResult:
    """Copy one hit onto the core result type and set its source id."""
    copied = dict(metadata) if isinstance(metadata, dict) else {}
    copied["store"] = store_id
    numeric_score = float(score) if score is not None else None
    return SearchResult(text=text, metadata=copied, score=numeric_score)
