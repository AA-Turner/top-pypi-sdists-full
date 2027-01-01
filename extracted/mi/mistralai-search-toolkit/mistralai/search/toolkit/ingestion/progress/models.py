from pathlib import Path
from typing import Protocol

from pydantic import BaseModel


class ProgressInfo(BaseModel):
    """Progress information for document processing pipeline."""

    total_documents: int
    processed_documents: int
    processed_documents_successful: int
    processed_documents_errored: int
    chunks_processed: int


class ProgressCallback(Protocol):
    """Protocol for progress callback functions."""

    def __call__(self, progress: ProgressInfo) -> None:
        """Called with progress information during document processing.

        Args:
            progress: Current progress information
        """
        ...


class DocumentErrorCallback(Protocol):
    """Protocol for progress callback functions."""

    def __call__(self, errored_document_name: str) -> None:
        """Called with progress information during document processing.
        Args:
            errored_document_name: Name of the document that caused an error
        """
        ...


class DocumentProcessingError(Exception):
    """Exception raised when document processing fails."""

    def __init__(self, message: str, document_path: Path):
        super().__init__(message)
        self.document_path = document_path
