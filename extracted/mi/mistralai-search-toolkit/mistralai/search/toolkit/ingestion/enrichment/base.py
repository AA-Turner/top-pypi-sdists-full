from abc import ABC, abstractmethod

from mistralai.search.toolkit.common.sync import WorkerPool
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import Document, DocumentChunk
from mistralai.search.toolkit.ingestion.processor import DocumentProcessor


class ChunkEnricher(DocumentProcessor, ABC):
    """Abstract base class for per-chunk enrichment during ingestion.

    ``process`` fans ``enrich_chunk`` out over the document's chunks. Subclasses implement
    ``enrich_chunk`` for per-chunk work. Document-level stages should implement ``DocumentProcessor``
    (a ``process`` method) directly rather than subclassing this.
    """

    def __init__(self, concurrency: int = 10) -> None:
        self._concurrency = concurrency

    async def process(self, document: Document, context: IngestContext = IngestContext()) -> Document:
        """Enrich the document's chunks and return the updated document (DocumentProcessor)."""
        pool: WorkerPool[DocumentChunk] = WorkerPool(size=self._concurrency)
        for chunk in document.chunks:
            pool.submit(self.enrich_chunk(document, chunk, context=context))
        return document.model_copy(update={"chunks": await pool.collect()})

    @abstractmethod
    async def enrich_chunk(
        self, document: Document, chunk: DocumentChunk, context: IngestContext = IngestContext()
    ) -> DocumentChunk:
        """Enrich a single chunk with custom metadata."""
        ...
