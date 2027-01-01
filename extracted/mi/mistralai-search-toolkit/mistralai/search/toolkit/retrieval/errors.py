"""Retrieval-related exceptions."""

from mistralai.search.toolkit.errors import SearchToolkitException


class RetrieverException(SearchToolkitException):
    """
    Raised when retriever fails.
    This exception wraps underlying errors that occur during retrieval.
    """

    pass


class RerankerException(SearchToolkitException):
    """
    Raised when reranker fails.
    This exception wraps underlying errors that occur during reranking.
    Reranker should avoid falling back to existing score if it cannot rerank and raise an exception instead
    (that can be ignored by the client if necessary).
    """

    pass


class CacheException(SearchToolkitException):
    """Exception raised when cache operations fail.

    This exception wraps underlying errors that occur during cache operations,
    such as storage failures or retrieval errors.
    """

    pass
