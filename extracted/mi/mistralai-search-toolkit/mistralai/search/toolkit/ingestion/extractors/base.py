from abc import ABC, abstractmethod
from collections.abc import Iterable

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.ingestion import File

_PAGE_SEPARATOR = "\n\n"


def join_pages(pages: Iterable[str]) -> str:
    """Join pages, sheets or slides into the document content that chunk offsets refer to."""
    return _PAGE_SEPARATOR.join(pages)


def next_page_start(end_offset: int) -> int:
    """Offset in the `join_pages` content where the page after the one ending at `end_offset` starts."""
    return end_offset + len(_PAGE_SEPARATOR)


class DocumentExtractor(ABC):
    """Abstract base class for document extraction pipelines."""

    def __init__(self) -> None:
        pass

    @abstractmethod
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> Document:
        """Extract content from a file and returns a Document object."""
        pass
