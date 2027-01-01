from typing import Protocol, runtime_checkable

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import Document


@runtime_checkable
class DocumentProcessor(Protocol):
    """A pipeline stage that transforms a Document and returns the updated Document."""

    async def process(self, document: Document, context: IngestContext = IngestContext()) -> Document: ...


__all__ = ["DocumentProcessor"]
