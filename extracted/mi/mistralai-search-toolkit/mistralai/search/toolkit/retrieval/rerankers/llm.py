import json

from pydantic import BaseModel
from structlog import get_logger

from mistralai.search.toolkit.common.config import settings
from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.llm.base import LLMProvider
from mistralai.search.toolkit.retrieval.errors import RerankerException
from mistralai.search.toolkit.retrieval.rerankers.base import ReRanker
from mistralai.search.toolkit.search import SearchResult

logger = get_logger(__name__)


class RelevanceScore(BaseModel):
    """Model for LLM relevance scoring response. raises a RerankerException if it cannot get a response from LLM"""

    relevance_score: float = 0.0
    reasoning: str = ""


class LLMReRanker(ReRanker):
    """
    LLM-based reranker that uses a language model to score and rerank search results.
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        top_k: int | None = None,
    ):
        """
        Initialize the LLM reranker.

        Args:
            llm_provider: The LLM provider to use for scoring (must have config set)
            top_k: Maximum number of results to return after reranking (None for all)
        """
        self.llm_provider = llm_provider
        self.top_k = top_k

    async def rerank(
        self, query: str, search_results: list[SearchResult], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResult]:
        """
        Rerank search results using LLM-based relevance scoring.

        Args:
            query: The search query
            search_results: List of search results to rerank

        Returns:
            List of reranked search results, ordered by relevance (highest first)
        """
        try:
            if not search_results:
                return search_results

            logger.info(
                "Reranking results",
                query=query,
                search_result_count=len(search_results),
            )

            # score each result using the LLM
            scored_results = []
            for i, result in enumerate(search_results):
                score_response = await self._score_relevance(query, result, context)
                scored_results.append((result, score_response.relevance_score))

            # sort by relevance score (descending)
            scored_results.sort(key=lambda x: x[1], reverse=True)

            # extract reranked results
            reranked_results = [result for result, _ in scored_results]

            # apply top_k limit if specified
            if self.top_k is not None:
                reranked_results = reranked_results[: self.top_k]

            logger.info(
                "Reranking completed",
                query=query,
                top_result_score=scored_results[0][1],
            )
            return reranked_results
        except RerankerException:
            raise
        except Exception as exc:
            raise RerankerException(f"LLM reranking failed: {exc}") from exc

    async def _score_relevance(self, query: str, result: SearchResult, context: RetrievalContext) -> RelevanceScore:
        """
        Score the relevance of a single search result using the LLM.

        Args:
            query: The search query
            result: The search result to score

        Returns:
            RelevanceScore with score and reasoning
        """
        system_prompt = settings.relevance_scoring.system_prompt
        user_prompt = settings.relevance_scoring.user_prompt.format(
            query=query,
            content=result.chunk.content,
        )

        try:
            response = await self.llm_provider.call_llm_with_config(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                context=context,
            )

            if hasattr(response, "choices") and response.choices:
                content = response.choices[0].message.content
                try:
                    score_data = json.loads(content)
                    return RelevanceScore(**score_data)
                except (json.JSONDecodeError, ValueError) as exc:
                    raise RerankerException(f"LLM reranking failed: Failed to parse LLM response {exc}") from exc
            else:
                raise RerankerException("LLM reranking failed: No valid response from LLM")
        except RerankerException:
            raise
        except Exception as exc:
            raise RerankerException(f"LLM reranking failed: {exc}") from exc
