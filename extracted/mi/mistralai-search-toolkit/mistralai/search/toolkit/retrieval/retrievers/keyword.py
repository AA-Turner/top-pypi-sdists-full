from typing import override

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.retrieval.errors import RetrieverException
from mistralai.search.toolkit.retrieval.retrievers.base import DEFAULT_TOP_K, Retriever
from mistralai.search.toolkit.search import KeywordSearchQuery, KeywordStoreIndex, SearchResult


class KeywordRetriever(Retriever):
    """
    Keyword-based retriever that uses BM25 or similar keyword matching.

    This retriever:
    - Performs keyword-based search
    - Returns results ranked by keyword relevance score
    """

    def __init__(self, client: KeywordStoreIndex):
        """
        Initialize the keyword retriever.

        Args:
            client: Keyword store client instance
        """
        super().__init__()
        self.client = client

    @override
    async def retrieve(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        include_metadata: bool = True,
        include_content: bool = True,
        context: RetrievalContext = RetrievalContext(),
        exclude_ids: set[str] | None = None,
    ) -> list[SearchResult]:
        """
        Retrieve relevant chunks using keyword-based search.

        Args:
            query: Search query string
            top_k: Maximum number of results to return
            include_metadata: Whether to include metadata in results
            include_content: Whether to include content in results
            context: Retrieval context
            exclude_ids: Chunk ids to exclude from the results

        Returns:
            List of search results ordered by keyword relevance score
        """
        try:
            search_query = KeywordSearchQuery(
                query=query,
                top_k=top_k,
                include_metadata=include_metadata,
                include_content=include_content,
                exclude_ids=exclude_ids or set(),
            )

            results = await self.client.search(search_query, context=context)

            # Set retriever_id on all results
            results = [result.model_copy(update={"retriever_id": self.retriever_id}) for result in results]

            # Sort results by score in descending order (highest first)
            results.sort(key=lambda x: x.score, reverse=True)

            return results
        except Exception as e:
            raise RetrieverException("Keyword retrieval failed") from e
