from abc import abstractmethod
from typing import Protocol, runtime_checkable

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.search import SearchResult, SearchResultGroup


@runtime_checkable
class ReRanker(Protocol):
    """Re-ranks search results given a query."""

    @abstractmethod
    async def rerank(
        self, query: str, search_results: list[SearchResult], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResult]:
        """Rank the search results for a given query."""

        raise NotImplementedError


@runtime_checkable
class GroupedRanker(Protocol):
    """
    Ranks one or more grouped results.

    A grouped ranker may output a different number of grouped results than the
    input as required by the algorithm. For instance, rank fusion techniques may
    consume multiple result groups and provide a single output group with a
    unified rank.
    """

    @abstractmethod
    async def rank(
        self, query: str, result_groups: list[SearchResultGroup], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResultGroup]:
        """Rank using all result groups for a given query."""

        raise NotImplementedError
