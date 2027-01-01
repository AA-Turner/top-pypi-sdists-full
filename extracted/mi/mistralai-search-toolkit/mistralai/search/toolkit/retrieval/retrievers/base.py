from abc import ABC, abstractmethod

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.search import SearchResult

DEFAULT_TOP_K = 10


class Retriever(ABC):
    """
    Abstract base class for retrievers that handle document retrieval from indices.

    Retrievers are responsible for:
    - Query transformation and expansion
    - Embedding generation (if needed)
    - Calling appropriate StoreIndex search methods
    - Post-processing (deduplication, reranking, fusion)
    - Result formatting and scoring normalization
    """

    retriever_id: str
    """Uniquely identifies the retriever instance."""

    def __init__(self) -> None:
        """Initialize the retriever."""
        self.retriever_id = f"retriever_{id(self)}"

    @abstractmethod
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
        Retrieve relevant chunks for a query.

        Args:
            query: Search query string
            top_k: Maximum number of results to return
            include_metadata: Whether to include metadata in results
            include_content: Whether to include content in results
            context: Retrieval context
            exclude_ids: Chunk ids to exclude from the results, honored by the
                backend at query time (e.g. to skip chunks already seen in an
                agentic loop)

        Returns:
            List of search results ordered by relevance
        """
        pass
