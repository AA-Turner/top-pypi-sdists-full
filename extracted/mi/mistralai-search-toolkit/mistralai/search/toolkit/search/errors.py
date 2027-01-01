"""Index-related exceptions."""

from mistralai.search.toolkit.errors import SearchToolkitException


class IndexException(SearchToolkitException):
    """
    Raised when index operations fail.

    This exception wraps underlying errors that occur during index operations,
    such as connection failures, document upsert/delete, or query errors.
    """

    pass


class DocumentNotFoundError(IndexException):
    """Raised when a document is not found in the store."""

    def __init__(self, document_id: str) -> None:
        self.document_id = document_id
        super().__init__(f"Document not found: {document_id}")


class ChunkNotFoundError(IndexException):
    """Raised when a chunk is not found in the store."""

    def __init__(self, chunk_id: str) -> None:
        self.chunk_id = chunk_id
        super().__init__(f"Chunk not found: {chunk_id}")


class IndexingError(IndexException):
    """Raised when indexing a document fails."""

    pass


class SourceNotFoundError(IndexException):
    """Raised when a source is not found in the index."""

    def __init__(self, source_id: str) -> None:
        self.source_id = source_id
        super().__init__(f"Source not found: {source_id}")


class SearchError(IndexException):
    """Raised when a search query fails."""

    def __init__(self, message: str, query: str | None = None) -> None:
        self.query = query
        super().__init__(message)
