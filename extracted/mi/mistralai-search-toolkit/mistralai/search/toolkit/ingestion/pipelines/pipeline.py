import asyncio
import warnings
from collections.abc import Awaitable, Callable, Iterator
from pathlib import Path
from typing import Sequence

from opentelemetry import trace
from structlog import get_logger

from mistralai.search.toolkit.common.io import create_safe_filename
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import Document, DocumentTypeRegistry
from mistralai.search.toolkit.embedding import Embedder
from mistralai.search.toolkit.errors import root_cause
from mistralai.search.toolkit.ingestion import DocumentProcessor, File
from mistralai.search.toolkit.ingestion.extractors import DocumentExtractor
from mistralai.search.toolkit.ingestion.loaders import FileLoader
from mistralai.search.toolkit.ingestion.pipelines.io import (
    load_extraction_checkpoint,
    save_extraction_checkpoint,
)
from mistralai.search.toolkit.ingestion.progress import (
    DocumentErrorCallback,
    DocumentProcessingError,
    ProgressCallback,
    ProgressInfo,
)
from mistralai.search.toolkit.ingestion.text_splitters import TextSplitter
from mistralai.search.toolkit.search import StoreIndex, VectorStoreIndex
from mistralai.search.toolkit.storage import FilesystemStorage, ObjectStorageFactory
from mistralai.search.toolkit.telemetry import create_span, traced_pipeline_method

logger = get_logger(__name__)


class Pipeline:
    """Ingestion pipeline for processing documents through extraction, chunking, embedding, and storage."""

    def __init__(
        self,
        loader: FileLoader | None,
        extractor: DocumentExtractor,
        text_splitter: TextSplitter,
        stores: StoreIndex | Sequence[StoreIndex],
        embedder: Embedder | None = None,
        processors: DocumentProcessor | Sequence[DocumentProcessor] | None = None,
        checkpoint_dir: Path | str | None = None,
        checkpoint_store: ObjectStorageFactory | None = None,
        pipeline_version: str = "1.0.0",
        # Appended rather than grouped with the other checkpoint options: inserting a parameter
        # mid-signature would rebind any existing positional call.
        document_types: DocumentTypeRegistry | None = None,
    ):
        """Initialize the ingestion pipeline.

        Args:
            loader: Optional loader used when ingesting from local document paths (for example `run_dir`).
                When you already have a `mistralai.search.toolkit.models.File` with bytes
                or a URL, pass `loader=None` and call `run_file(...)`.
            extractor: Document extractor for processing files
            text_splitter: Text splitter for chunking documents
            stores: One or more store indices to index documents into
            embedder: Optional embedder for creating vector embeddings
            processors: Optional document processors (chunk enrichers, summarizers, ...) run in order after splitting
            document_types: Registry naming the concrete document, chunk and metadata classes used
                by this pipeline. Types shipped by the toolkit resolve without it. Classes of your
                own must be registered here to be checkpointed at all: an unregistered one cannot
                be named in a way the next run could read back, so its extraction is not cached.
            pipeline_version: Version stamped onto each document's metadata at ingestion time
            checkpoint_store: Factory returning an `ObjectStorage` used to save/load extraction
                checkpoints. Works with any backend (filesystem, blob, ...) and, unlike
                `checkpoint_dir`, is honored by `run_file` (keyed on the caller's `checkpoint_key`).
            checkpoint_dir: Deprecated. Local directory for filesystem-backed extraction checkpoints;
                use `checkpoint_store` instead. Only honored on the path-based `run`/`run_dir` flow.
        """
        logger.info("Initializing Pipeline")

        self.loader = loader
        self.extractor = extractor
        self.text_splitter = text_splitter
        self.embedder = embedder
        self.pipeline_version = pipeline_version
        self.document_types = document_types

        if isinstance(stores, StoreIndex):
            self.stores: list[StoreIndex] = [stores]
        else:
            self.stores = list(stores)

        self._has_vector_store = self._validate_stores()

        if processors is None:
            self.processors: list[DocumentProcessor] = []
        elif isinstance(processors, DocumentProcessor):
            self.processors = [processors]
        else:
            self.processors = list(processors)

        self.checkpoint_dir = Path(checkpoint_dir) if checkpoint_dir else None
        if checkpoint_store is not None:
            self._checkpoint_store_factory: ObjectStorageFactory | None = checkpoint_store
        elif self.checkpoint_dir is not None:
            warnings.warn(
                "Pipeline(checkpoint_dir=...) is deprecated; pass checkpoint_store=<ObjectStorageFactory> instead.",
                DeprecationWarning,
                stacklevel=2,
            )
            _checkpoint_dir = self.checkpoint_dir
            self._checkpoint_store_factory = lambda: FilesystemStorage(_checkpoint_dir)
        else:
            self._checkpoint_store_factory = None

        self._processors: list[DocumentProcessor] = [self.text_splitter, *self.processors]
        # _validate_stores() already raised if a vector store is configured without an embedder,
        # so this narrowing never silently drops embedding.
        if self._has_vector_store and self.embedder is not None:
            self._processors.append(self.embedder)

        logger.info("Pipeline initialized successfully")

    def _validate_stores(self) -> bool:
        """Validate store configuration and return whether a vector store is present."""
        if not self.stores:
            raise ValueError("At least one store must be provided")

        has_vector_store = any(isinstance(s, VectorStoreIndex) for s in self.stores)
        if has_vector_store and self.embedder is None:
            raise ValueError("An embedder must be provided when using a vector store")

        return has_vector_store

    def _stamp_pipeline_version(self, document: Document) -> Document:
        """Record the pipeline version on the document's metadata."""
        return document.model_copy(
            update={"metadata": document.metadata.model_copy(update={"pipeline_version": self.pipeline_version})}
        )

    async def _extract_with_checkpoint(
        self,
        *,
        key: str | None,
        produce: Callable[[], Awaitable[Document]],
    ) -> Document:
        """Return the cached extraction for ``key``, else ``produce()`` it and cache the result.

        No caching happens when ``key`` is None or no ``checkpoint_store`` is configured. The store is
        created and entered as an async context manager per operation (as ``FileLoader`` does), so
        backends that open/close a client in ``__aenter__``/``__aexit__`` are handled.
        """
        factory = self._checkpoint_store_factory
        extractor_type = type(self.extractor).__name__
        if factory is not None and key is not None:
            async with factory() as storage:
                cached = await load_extraction_checkpoint(
                    storage, key, extractor_type=extractor_type, document_types=self.document_types
                )
            if cached is not None:
                return cached
        document = await produce()
        if factory is not None and key is not None:
            async with factory() as storage:
                await save_extraction_checkpoint(
                    storage, key, document, extractor_type, document_types=self.document_types
                )
        return document

    @traced_pipeline_method("pipeline.index_document")
    async def _index_document(self, *, document: Document, context: IngestContext = IngestContext()) -> None:
        """Index document to all configured stores."""
        for store in self.stores:
            await store.index_document(document, context=context)

    @traced_pipeline_method("pipeline.process")
    async def _process(self, *, document: Document, context: IngestContext = IngestContext()) -> Document:
        for processor in self._processors:
            with create_span(f"pipeline.process.{type(processor).__name__}"):
                document = await processor.process(document, context=context)
        return document

    async def process_extracted_document(
        self, *, document: Document, context: IngestContext = IngestContext()
    ) -> Document:
        """Run the chunk processing and indexing for a document that has already been extracted."""
        document = await self._process(document=document, context=context)
        await self._index_document(document=document, context=context)
        return document

    @traced_pipeline_method("pipeline.extract_document")
    async def _extract_document(
        self,
        doc_path: Path,
        use_checkpoint: bool = True,
        context: IngestContext = IngestContext(),
    ) -> Document:
        async def _produce() -> Document:
            # Only runs on a checkpoint miss, so the loader is only required then.
            if self.loader is None:
                raise ValueError("loader is required when running on document paths")
            file = await self.loader.load_file(doc_path)
            logger.debug("Running extractor for file", file_path=file.path)
            return await self.extractor.extract(file, context=context)

        key = create_safe_filename(doc_path) if use_checkpoint else None
        document = await self._extract_with_checkpoint(key=key, produce=_produce)
        return self._stamp_pipeline_version(document)

    async def _process_single_document(
        self,
        doc_path: Path,
        semaphore: asyncio.Semaphore,
        use_checkpoint: bool = True,
        context: IngestContext = IngestContext(),
    ) -> int:
        """Process a single document through extraction, chunking, and indexing.

        Args:
            doc_path: Path to the document to process
            semaphore: Semaphore to control concurrency
            use_checkpoint: Whether to use checkpointing for extraction
            context: Ingestion context

        Returns:
            List of chunks from the processed document
        """
        async with semaphore:
            try:
                document: Document = await self._extract_document(
                    doc_path=doc_path,
                    use_checkpoint=use_checkpoint,
                    context=context,
                )
                document = await self._process(document=document, context=context)
                await self._index_document(document=document, context=context)
                return len(document.chunks)
            except Exception as e:  # noqa: BLE001
                raise DocumentProcessingError(str(e), doc_path) from e

    @traced_pipeline_method("pipeline.run_file")
    async def run_file(
        self,
        file: File,
        *,
        context: IngestContext = IngestContext(),
        checkpoint_key: str | None = None,
    ) -> Document:
        """Process a single File through extraction, chunking, and indexing, without having to pass a loader.

        When the pipeline has a ``checkpoint_store`` and ``checkpoint_key`` is provided, the extraction
        result is loaded from (and otherwise saved to) that store, so a repeat run — e.g. a retry after
        a later stage failed, or a re-ingestion — skips re-extraction (e.g. re-running OCR). Pass no
        ``checkpoint_key`` to disable checkpointing for this call.
        """
        logger.info("Running extractor for file", file_path=file.path)
        document = await self._extract_with_checkpoint(
            key=checkpoint_key,
            produce=lambda: self.extractor.extract(file, context=context),
        )
        document = self._stamp_pipeline_version(document)
        return await self.process_extracted_document(document=document, context=context)

    @traced_pipeline_method("pipeline.run")
    async def run(
        self,
        documents: str | Path | Sequence[str | Path] | Iterator[str | Path],
        max_concurrent_documents: int = 5,
        use_checkpoint: bool = True,
        progress_callback: ProgressCallback | None = None,
        document_error_callback: DocumentErrorCallback | None = None,
        context: IngestContext = IngestContext(),
    ) -> int:
        """Run the ingestion pipeline on the given documents.

        Args:
            documents: Single document path, directory path, sequence, or iterator of paths
            max_concurrent_documents: Maximum number of documents to process concurrently
            use_checkpoint: Whether to use checkpointing for extraction
            progress_callback: Optional callback function to receive progress updates
            document_error_callback: Optional callback function to receive document error notifications
            context: Ingestion context

        Returns:
            Number of chunks processed and stored
        """
        logger.info("Starting ingestion pipeline")
        if self.loader is None:
            raise ValueError("loader is required when running on document paths")

        if isinstance(documents, (str, Path)):
            document_paths = [Path(documents)]
        else:
            document_paths = [Path(p) for p in documents]

        logger.info("Found PDF files to process", files_count=len(document_paths))

        # process documents in parallel with concurrency control
        logger.info(
            "Processing documents with max concurrency",
            documents_count=len(document_paths),
            max_concurrent_documents=max_concurrent_documents,
        )
        semaphore = asyncio.Semaphore(max_concurrent_documents)

        batch_size = max(max_concurrent_documents * 3, 100)
        total_chunks = 0
        processed_documents_successful = 0
        processed_documents_errored = 0
        for batch_start in range(0, len(document_paths), batch_size):
            batch_end = min(batch_start + batch_size, len(document_paths))
            batch_paths = document_paths[batch_start:batch_end]

            document_tasks = [
                asyncio.create_task(
                    self._process_single_document(
                        doc_path=doc_path,
                        semaphore=semaphore,
                        use_checkpoint=use_checkpoint,
                        context=context,
                    )
                )
                for doc_path in batch_paths
            ]

            # Process tasks as they complete within this batch
            for i, task in enumerate(asyncio.as_completed(document_tasks)):
                try:
                    chunks_processed: int = await task
                    total_chunks += chunks_processed
                    processed_documents_successful += 1

                except DocumentProcessingError as e:
                    logger.error("Error processing document", error=str(e), root_cause=str(root_cause(e)))
                    processed_documents_errored += 1
                    if document_error_callback:
                        document_error_callback(str(e.document_path))

                if progress_callback:
                    progress_info = ProgressInfo(
                        total_documents=len(document_paths),
                        processed_documents=i + batch_start + 1,
                        processed_documents_successful=processed_documents_successful,
                        processed_documents_errored=processed_documents_errored,
                        chunks_processed=total_chunks,
                    )
                    progress_callback(progress_info)

        logger.info("Ingestion pipeline completed", total_chunks=total_chunks)
        trace.get_current_span().set_attribute("chunk.count", total_chunks)
        return total_chunks


__all__ = ["Pipeline"]
