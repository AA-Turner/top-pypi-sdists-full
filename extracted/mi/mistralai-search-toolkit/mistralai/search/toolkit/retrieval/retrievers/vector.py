from typing import override

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.embedding import Embedder
from mistralai.search.toolkit.retrieval.errors import RetrieverException
from mistralai.search.toolkit.retrieval.retrievers.base import DEFAULT_TOP_K, Retriever
from mistralai.search.toolkit.search import SearchResult, VectorSearchQuery, VectorStoreIndex


class VectorRetriever(Retriever):
    """
    Vector-based retriever that uses semantic similarity search.

    This retriever:
    - Embeds the query using an embedder
    - Searches for similar vectors in the vector store
    - Returns results ranked by similarity score
    """

    def __init__(
        self,
        client: VectorStoreIndex,
        embedder: Embedder,
    ):
        """
        Initialize the vector retriever.

        Args:
            client: Vector store client instance
            embedder: Embedder for converting text to vectors
        """
        super().__init__()
        self.client = client
        self.embedder = embedder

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
        Retrieve relevant chunks using vector similarity search.

        Args:
            query: Search query string
            top_k: Maximum number of results to return
            include_metadata: Whether to include metadata in results
            include_content: Whether to include content in results
            context: Retrieval context
            exclude_ids: Chunk ids to exclude from the results

        Returns:
            List of search results ordered by similarity score
        """
        try:
            query_embedding = await self.embedder.embed_query(query, context=context)

            search_query = VectorSearchQuery(
                query=query,
                embedding=query_embedding,
                top_k=top_k,
                include_metadata=include_metadata,
                include_content=include_content,
                exclude_ids=exclude_ids or set(),
            )

            results = await self.client.search(query=search_query, context=context)

            # Set retriever_id on all results
            results = [result.model_copy(update={"retriever_id": self.retriever_id}) for result in results]

            # Sort results by score in descending order (highest first)
            results.sort(key=lambda x: x.score, reverse=True)

            return results
        except Exception as e:
            raise RetrieverException("Vector retrieval failed") from e
