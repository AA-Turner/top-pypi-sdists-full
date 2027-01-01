"""Embedding-related exceptions."""

from mistralai.search.toolkit.errors import SearchToolkitException


class EmbeddingException(SearchToolkitException):
    """Exception raised when an embedding operation fails."""

    pass


class EmbedderException(EmbeddingException):
    """Exception raised when embedder fails.

    This exception wraps underlying errors that occur during embedding.
    """

    pass


class TooManyTokensException(EmbedderException):
    """Raised when a single input exceeds the embedder's per-input token limit.

    Callers can catch this to truncate or re-split the offending input and retry.

    Not retryable as-is: the limit is a property of this input, so resubmitting it unchanged fails
    the same way.
    """

    is_retryable = False

    def __init__(self, message: str, *, input_index: int, token_count: int, limit: int):
        super().__init__(message)
        self.input_index = input_index
        self.token_count = token_count
        self.limit = limit


class MissingEmbeddingError(EmbeddingException):
    """Raised when a chunk/query has no embedding and the index cannot embed."""


class DimensionMismatchError(EmbeddingException, ValueError):
    """Raised when a dimension does not match the expected value.

    Also a ``ValueError`` so Pydantic wraps it into a ``ValidationError`` when
    raised from a model validator, surfacing as a 422 rather than a 500.
    """

    def __init__(self, expected: int, actual: int) -> None:
        super().__init__(f"Dimension mismatch: expected {expected}, got {actual}")


class EmbeddingSizeMismatchError(EmbeddingException):
    """Raised when a produced embedding's width does not match the index's configured dimension.

    An index schema fixes its embedding dimension; feeding a vector of any other length is rejected
    by the backend with an opaque error. The index raises this as a precondition — before any write —
    so producing the wrong width (a wrong embedding model, or truncation left unconfigured) surfaces
    as a clear, catchable error carrying the ``expected``/``actual`` widths instead of a cryptic
    backend rejection mid-feed. It lives with the embedding errors because the responsibility is the
    embedding step's: emit vectors of the width the index expects.
    """

    def __init__(self, *, expected: int, actual: int, chunk_id: str | None = None) -> None:
        self.expected = expected
        self.actual = actual
        self.chunk_id = chunk_id
        location = f" for chunk {chunk_id!r}" if chunk_id else ""
        super().__init__(f"Embedding dimension mismatch{location}: index expects {expected}, got {actual}")
