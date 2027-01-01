import asyncio
from collections.abc import Sequence
from typing import TypeAlias

from pydantic import BaseModel, Field
from structlog import get_logger

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.retrieval.pre_processors import (
    LLMQueryExtension,
    LLMQueryRewriter,
    QueryExtensionResult,
    QueryRewriteResult,
)
from mistralai.search.toolkit.retrieval.rerankers import GroupedRanker, ReRanker
from mistralai.search.toolkit.retrieval.results import concat_results
from mistralai.search.toolkit.retrieval.retrievers import Retriever
from mistralai.search.toolkit.retrieval.retrievers.base import DEFAULT_TOP_K
from mistralai.search.toolkit.search import SearchResult, SearchResultGroup

logger = get_logger(__name__)


Rankers: TypeAlias = list[ReRanker | GroupedRanker]


class QueryEngineResult(BaseModel):
    """Result of a query engine search."""

    original_query: str = Field(description="The original user query")
    search_query: str = Field(description="The query used for search (may be rewritten or extended)")
    results: list[SearchResult] = Field(description="Final search results")
    rewrite_result: QueryRewriteResult | None = Field(default=None, description="Optional query rewrite result")
    extension_result: QueryExtensionResult | None = Field(default=None, description="Optional query extension result")


class QueryEngine:
    """
    Pipeline that orchestrates the retrieval steps.

    Supports:
    - Query rewriting (optional)
    - Query extension (optional) - generates multiple sub-queries
    - Retrieval from indices
    - Result reranking (optional)
    """

    retriever: list["Retriever"]
    query_rewriter: LLMQueryRewriter | None
    query_extension: LLMQueryExtension | None
    rerankers: Rankers

    def __init__(
        self,
        retriever: "Retriever | Sequence[Retriever]",
        query_rewriter: LLMQueryRewriter | None = None,
        query_extension: LLMQueryExtension | None = None,
        rerankers: Rankers | None = None,
    ) -> None:
        """
        Initialize the query engine.

        Args:
            retriever: The retriever to use for document search
            query_rewriter: Optional query rewriter for improving queries
            query_extension: Optional query extension for generating sub-queries
            rerankers: Optional list of rerankers to apply in sequence for improving result ranking.
        """
        self.retriever = list(retriever) if isinstance(retriever, Sequence) else [retriever]
        for item in self.retriever:
            if not isinstance(item, Retriever):
                raise TypeError(
                    "a QueryEngine retriever must be a mistralai.search.toolkit.retrieval.retrievers.Retriever, "
                    "such as VectorRetriever(client=index, embedder=embedder) or KeywordRetriever(client=index); "
                    f"got {type(item).__module__}.{type(item).__qualname__}. A retriever model built from a query, "
                    "such as mistral_search_index.retriever.KeywordRetriever(query=...), runs with "
                    "index.retrieve(retriever) instead"
                )
        self.query_rewriter = query_rewriter
        self.query_extension = query_extension
        self.rerankers = rerankers or []

    async def search(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        include_metadata: bool = True,
        include_content: bool = True,
        context: RetrievalContext = RetrievalContext(),
        exclude_ids: set[str] | None = None,
    ) -> QueryEngineResult:
        """
        Perform a search using the query engine pipeline.

        Args:
            query: Original search query string
            top_k: Maximum number of results to return
            include_metadata: Whether to include metadata in results
            include_content: Whether to include content in results
            context: Retrieval context
            exclude_ids: Chunk ids to exclude from retrieval, honored by the
                backend at query time (e.g. to skip chunks already seen in an
                agentic loop)

        Returns:
            QueryEngineResult containing results and metadata
        """
        # Step 1: Query Rewriting (if enabled)
        search_query: str = query

        rewrite_result: QueryRewriteResult | None = None
        if self.query_rewriter:
            logger.debug("Rewriting query", query=query)
            rewrite_result = await self.query_rewriter.rewrite(query=query, context=context)
            search_query = rewrite_result.rewritten_query
            logger.debug("Query rewritten", search_query=search_query)
        else:
            logger.debug(
                "No query rewriter configured, using original query",
                query=query,
            )

        # Step 1.5: Query Extension (if enabled) - generates sub-queries but doesn't use them in this method
        # Query extension is typically used in workflows that need to search with multiple queries
        extension_result: QueryExtensionResult | None = None
        if self.query_extension:
            logger.debug("Extending query", query=query)
            extension_result = await self.query_extension.extend(query=query, context=context)
            logger.debug(
                "Query extended",
                sub_queries_count=len(extension_result.extended_queries),
            )

        # Step 2: Document Retrieval
        logger.debug("Retrieving documents for query", search_query=search_query)
        result_groups = await self._retrieve_all(
            query=search_query,
            top_k=top_k,
            include_metadata=include_metadata,
            include_content=include_content,
            context=context,
            exclude_ids=exclude_ids,
        )
        logger.debug(
            "Retrieved documents",
            retrievers_count=len(self.retriever),
        )

        # Rerank results
        result_groups = await self._rerank(
            query=query,  # always use original query for reranking
            groups=result_groups,
            context=context,
        )

        # Flatten result groups if not fused by a ranker (single group expected)
        final_results = concat_results(*(group.results for group in result_groups))

        return QueryEngineResult(
            original_query=query,
            search_query=search_query,
            results=final_results,
            rewrite_result=rewrite_result,
            extension_result=extension_result,
        )

    async def _rerank(
        self,
        *,
        query: str,
        groups: list[SearchResultGroup],
        context: RetrievalContext = RetrievalContext(),
    ) -> list[SearchResultGroup]:
        """Reranks all grouped search results using the provided rankers."""

        if not self.rerankers or not groups:
            return groups

        current: list[SearchResultGroup] = groups

        for i, ranker in enumerate(self.rerankers, start=1):
            logger.info(
                "Ranking result groups with ranker",
                result_groups_count=len(current),
                ranker_index=i,
                rankers_count=len(self.rerankers),
            )
            if isinstance(ranker, GroupedRanker):
                current = await ranker.rank(query=query, result_groups=current, context=context)
                continue

            try:
                async with asyncio.TaskGroup() as tg:
                    tasks = [
                        tg.create_task(
                            ranker.rerank(
                                query=query,
                                search_results=group.results,
                                context=context,
                            )
                        )
                        for group in current
                    ]
            except ExceptionGroup as eg:
                if len(eg.exceptions) == 1:
                    raise eg.exceptions[0] from eg.exceptions[0].__cause__
                raise

            current = [
                SearchResultGroup(group_id=group.group_id, results=task.result()) for group, task in zip(current, tasks)
            ]

            logger.info(
                "Ranker completed",
                ranker_index=i,
                rankers_count=len(self.rerankers),
                result_groups_remaining=len(current),
            )
        return current

    async def _retrieve_all(
        self,
        *,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        include_metadata: bool = True,
        include_content: bool = True,
        context: RetrievalContext = RetrievalContext(),
        exclude_ids: set[str] | None = None,
    ) -> list[SearchResultGroup]:
        """
        Execute multiple retrievers in parallel and return their results.

        All retrievers are executed concurrently and results are returned in the
        same order as the input retrievers list. Each SearchResultGroup uses a group_id
        that matches the corresponding retriever's retriever_id property.

        Args:
            query: Search query string.
            top_k: Maximum number of results to return.
            include_metadata: Whether to include metadata in results.
            include_content: Whether to include content in results.
            context: Retrieval context.
            exclude_ids: Chunk ids to exclude from retrieval.

        Returns:
            List of SearchResultGroup, where each group's group_id matches the
            retriever_id of the corresponding retriever.

        Raises:
            SearchError: If a single retriever fails.
            ExceptionGroup: If multiple retrievers fail.
        """

        try:
            async with asyncio.TaskGroup() as tg:
                tasks = [
                    tg.create_task(
                        retriever.retrieve(
                            query=query,
                            top_k=top_k,
                            include_metadata=include_metadata,
                            include_content=include_content,
                            context=context,
                            exclude_ids=exclude_ids,
                        )
                    )
                    for retriever in self.retriever
                ]
        except ExceptionGroup as eg:
            if len(eg.exceptions) == 1:
                raise eg.exceptions[0] from eg.exceptions[0].__cause__
            raise

        return [
            SearchResultGroup(group_id=retriever.retriever_id, results=task.result())
            for retriever, task in zip(self.retriever, tasks)
        ]
