"""Ingestion-related exceptions."""

from mistralai.search.toolkit.errors import SearchToolkitException


class DocumentExtractorException(SearchToolkitException):
    """
    Raised when documentation extractor fails.

    This exception wraps underlying errors that occur during document extraction, including:
    - External API errors
    - Processing library errors
    """

    pass


class HtmlConversionError(DocumentExtractorException):
    """Raised when HTML-to-Markdown conversion fails.

    Not retryable: a conversion failure is deterministic — the same input
    fails identically on every attempt.
    """

    @property
    def is_retryable(self) -> bool:
        return False


class UnparseableDocumentError(DocumentExtractorException):
    """Raised when a document's bytes cannot be parsed (e.g. a truncated or corrupt PDF).

    The failure is deterministic — the same bytes fail identically on every
    attempt — so it declares itself non-retryable, letting consumers fail fast
    instead of exhausting their retry budget.
    """

    @property
    def is_retryable(self) -> bool:
        return False


class UnsplittablePdfError(DocumentExtractorException, RuntimeError):
    """Raised when a PDF cannot be split into parts within the OCR size limits.

    Not retryable: the part sizes depend only on the file and the limits.
    """

    @property
    def is_retryable(self) -> bool:
        return False


class UnsupportedContentError(DocumentExtractorException):
    """Raised when an extractor receives content it does not support.

    Covers unsupported extensions, mimetypes, attachment shapes, and missing
    extractor protocols.  The failure is deterministic — the content will not
    become supported on retry — so it declares itself non-retryable.
    """

    @property
    def is_retryable(self) -> bool:
        return False


class MissingDependencyError(DocumentExtractorException):
    """Raised when an optional extraction library is not installed.

    A missing dependency is a configuration gap that will not resolve on retry,
    so it declares itself non-retryable.
    """

    @property
    def is_retryable(self) -> bool:
        return False


class OcrProviderException(DocumentExtractorException):
    """Raised when the OCR provider SDK call fails.

    Retryability follows the underlying HTTP status code preserved in
    ``__cause__``: 429 and 5xx are retryable, everything else (including a
    missing status code) is terminal.
    """

    @property
    def is_retryable(self) -> bool:
        sc = getattr(self.__cause__, "status_code", None)
        if not isinstance(sc, int):
            return False
        return sc == 429 or sc >= 500


class FileLoaderException(SearchToolkitException):
    """Exception raised when file loading fails.

    This exception wraps underlying file system or network errors that occur
    during file loading operations.
    """

    pass


class FileSizeLimitExceededException(FileLoaderException):
    """Exception raised when a file exceeds the maximum allowed size.

    This exception is raised by FileLoader when attempting to load a file
    that exceeds the configured max_file_size limit.

    Not retryable: the size is a property of this file, so reloading it fails the same way.
    """

    is_retryable = False


class TextSplitterException(SearchToolkitException):
    """Exception raised when text splitting fails.

    This exception wraps underlying errors that occur during text splitting,
    including tokenization errors, invalid input, or splitter configuration issues.
    """

    pass
