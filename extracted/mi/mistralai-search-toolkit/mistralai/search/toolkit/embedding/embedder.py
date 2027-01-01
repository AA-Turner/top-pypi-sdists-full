from abc import ABC, abstractmethod

from pydantic import BaseModel

from mistralai.search.toolkit.context import IngestContext, RetrievalContext
from mistralai.search.toolkit.document import Document, DocumentChunk


class EmbeddingResult(BaseModel):
    """Result of an embedding operation.

    Attributes:
        embeddings: List of embeddings generated for the inputs.
            Each embedding is represented as a list of floats.

        total_tokens: Total number of tokens processed during the embedding operation.
    """

    embeddings: list[list[float]]
    total_tokens: int


class Embedder(ABC):
    """Protocol that all embedders must implement.

    This abstract base class defines the interface for embedders.
    All embedders must implement the methods defined in this class.

    Embedders operate on plain strings. Chunk-to-string extraction
    and embedding-to-chunk assignment are caller responsibilities.
    """

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    @abstractmethod
    async def embed(
        self,
        texts: list[str],
        context: IngestContext | RetrievalContext = RetrievalContext(),
    ) -> EmbeddingResult:
        """Embed a list of strings.

        Args:
            texts: List of text strings to embed.
            context: Call context forwarded from callers: a retrieval context from
                ``embed_query``, an ingest context from ``embed_chunks`` and ``process``.
                Implementations may use it to propagate per-request metadata (e.g. custom
                HTTP headers).

        Returns:
            EmbeddingResult with embeddings and total token count.
        """
        pass

    async def embed_chunks(
        self, chunks: list[DocumentChunk], context: IngestContext = IngestContext()
    ) -> list[DocumentChunk]:
        """Embed a list of chunks and return copies with embeddings set.

        Convenience method that extracts text from chunks, embeds them,
        and returns new DocumentChunk objects with the embedding field populated.

        Args:
            chunks: List of DocumentChunk objects to embed.
            context: Ingest context, passed to ``embed``.

        Returns:
            List of DocumentChunk copies with embedding set.
        """
        if not chunks:
            return []
        result = await self.embed([c.content for c in chunks], context=context)
        return [
            chunk.model_copy(
                deep=True,
                update={"embedding": embedding, "embedder_name": self.model_name},
            )
            for chunk, embedding in zip(chunks, result.embeddings)
        ]

    async def embed_query(self, text: str, context: RetrievalContext = RetrievalContext()) -> list[float]:
        """Embed a single query string and return just the embedding vector.

        Convenience method for retrieval use cases where only the
        embedding vector is needed.

        Args:
            text: Query text to embed.
            context: Retrieval context.

        Returns:
            The embedding vector as a list of floats.
        """
        result = await self.embed([text], context=context)
        return result.embeddings[0]

    async def process(self, document: Document, context: IngestContext = IngestContext()) -> Document:
        """Embed the document's chunks and return the updated document (DocumentProcessor).

        The ingest context is passed to ``embed``, so per-call metadata such as HTTP headers goes
        with every embedding request.
        """
        if not document.chunks:
            return document
        result = await self.embed([chunk.content for chunk in document.chunks], context=context)
        embedded_chunks = [
            chunk.model_copy(
                update={
                    "embedding": embedding,
                    "metadata": chunk.metadata.model_copy(update={"embedder_name": self.model_name}),
                }
            )
            for chunk, embedding in zip(document.chunks, result.embeddings)
        ]
        updated_metadata = document.metadata.model_copy(update={"embed_total_tokens": result.total_tokens})
        return document.model_copy(update={"chunks": embedded_chunks, "metadata": updated_metadata})
