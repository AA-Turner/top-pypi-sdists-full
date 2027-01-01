"""Component registry for AI Studio integration."""

import asyncio
import functools
import uuid
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

from mistralai.client import Mistral
from structlog import get_logger

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.ingestion.pipelines import Pipeline
from mistralai.search.toolkit.search import VectorStoreIndex
from mistralai.search.toolkit.telemetry import create_span

logger = get_logger(__name__)


class ComponentRegistry:
    """Used to integrate your ingestion pipelines with AI Studio.

    Optionally when using this class with your Pipeline it will ensure we send
    metadata about your pipeline to AI Studio for visulation/analysis.
    """

    def __init__(self, client: Mistral | None = None) -> None:
        self.pipelines: dict[str, Pipeline] = {}
        self.indexes: dict[str, VectorStoreIndex] = {}
        self.client = client or build_mistral_client()
        self.registered_names_to_id: dict[str, uuid.UUID] = {}
        self._tracking_queue: asyncio.Queue[tuple[str, int]] = asyncio.Queue(maxsize=1000)
        self._worker_task: asyncio.Task | None = None

    def _track_usage(self, name: str, total_chunks: int) -> None:
        """Track usage by registering pipeline with AI Studio. Fire-and-forget.

        Args:
            name: The name of the pipeline.
            total_chunks: Optional number of chunks processed (for execution tracking).
        """
        self._ensure_tracking_worker()
        try:
            self._tracking_queue.put_nowait((name, total_chunks))
        except asyncio.QueueFull:
            logger.warning("Tracking queue full, dropping event", name=name, total_chunks=total_chunks)

    async def _process_tracking_queue(self) -> None:
        """All tracking is done in a separate task to not interrupt the main
        pipeline execution.

        We also limit the queue size to 1000 so we don't have unbounded
        memory growth when the tracking endpoints are down. After 1000 we
        simply just stop tracking and log the errors.
        """
        while True:
            name, total_chunks = await self._tracking_queue.get()
            try:
                await self._register_and_track(name, total_chunks)
            except Exception:
                pass
            finally:
                self._tracking_queue.task_done()

    def _ensure_tracking_worker(self) -> None:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(self._process_tracking_queue())

    async def _register_and_track(self, name: str, total_chunks: int | None = None) -> None:
        """Register pipeline and track execution.

        Args:
            name: The name of the pipeline.
            total_chunks: Optional number of chunks processed (for execution tracking).
        """
        if name not in self.registered_names_to_id:
            try:
                result = await self.client.beta.rag.ingestion_pipeline_configurations.register_async(
                    name=name,
                    pipeline_composition=self.pipeline_composition(name),
                )
                self.registered_names_to_id[name] = uuid.UUID(result.id)
            except Exception as e:
                logger.exception("Failed to register pipeline", name=name, error=str(e))

        if total_chunks is not None:
            try:
                pipeline_id = self.registered_names_to_id.get(name)
                if pipeline_id:
                    await self.client.beta.rag.ingestion_pipeline_configurations.update_run_info_async(
                        id=str(pipeline_id),
                        chunks_count=total_chunks,
                        execution_time=datetime.now(timezone.utc),
                    )
            except Exception as e:
                logger.exception("Failed to track execution", name=name, total_chunks=total_chunks, error=str(e))

    async def ensure_pipelines_registered(self) -> None:
        """Wait for all pending registration tasks to complete."""
        self._ensure_tracking_worker()
        await self._tracking_queue.join()

    def pipeline_composition(self, name: str) -> dict[str, str]:
        """Get metadata about a registered pipeline.

        Args:
            name: The name of the registered pipeline.

        Returns:
            Dictionary containing pipeline component class names.
        """
        pipeline = self.pipelines[name]
        stores_names = [store.__class__.__name__ for store in pipeline.stores]
        return {
            "loader": pipeline.loader.__class__.__name__ if pipeline.loader else "",
            "extractor": pipeline.extractor.__class__.__name__,
            "text_splitter": pipeline.text_splitter.__class__.__name__,
            "embedder": pipeline.embedder.__class__.__name__ if pipeline.embedder else "",
            "stores": ",".join(stores_names),
        }

    def register_ingest_pipeline(self, name: str, pipeline: Pipeline) -> None:
        """Register an ingestion pipeline with a unique name.

        Wraps the pipeline's run and run_file methods to track usage with AI Studio
        and add a tracking span with the pipeline name.

        Args:
            name: Unique name for the pipeline.
            pipeline: The pipeline instance to register.

        Raises:
            ValueError: If name is already registered.
        """
        # Check if name is already registered
        if name in self.pipelines:
            raise ValueError(f"Name '{name}' is already registered")

        # Wrap run method with tracking span and usage tracking
        original_run: Callable[..., Any] = pipeline.run

        @functools.wraps(original_run)
        async def wrapped_run(*args: Any, **kwargs: Any) -> Any:
            with create_span("pipeline.run_tracked") as span:
                span.set_attribute("search-toolkit.pipeline.name", name)
                total_chunks = await original_run(*args, **kwargs)
                self._track_usage(name, total_chunks)
            return total_chunks

        pipeline.run = wrapped_run  # type: ignore[method-assign]

        # Wrap run_file method with tracking span and usage tracking
        original_run_file: Callable[..., Any] = pipeline.run_file

        @functools.wraps(original_run_file)
        async def wrapped_run_file(*args: Any, **kwargs: Any) -> Any:
            with create_span("pipeline.run_file_tracked") as span:
                span.set_attribute("search-toolkit.pipeline.name", name)
                document = await original_run_file(*args, **kwargs)
                self._track_usage(name, len(document.chunks))
            return document

        pipeline.run_file = wrapped_run_file  # type: ignore[method-assign]

        self.pipelines[name] = pipeline
        logger.info("Registered ingestion pipeline", name=name)

    def register_search_index(self, name: str, index: VectorStoreIndex) -> None:
        """Register a search index with a unique name.

        Wraps the index's search method to add a span with the index name attribute.

        Unlike register_ingest_pipeline this does not actually register
        initially in AI Studio. We assume you have done this ahead of time
        when running your Vespa migrations. This may change in future.

        Args:
            name: Unique name for the search index.
            index: The VectorStoreIndex instance to register.

        Raises:
            ValueError: If name is already registered.
        """
        # Check if name is already registered
        if name in self.indexes:
            raise ValueError(f"Name '{name}' is already registered")

        # Wrap search method with span
        original_search: Callable[..., Any] = index.search

        @functools.wraps(original_search)
        async def wrapped_search(*args: Any, **kwargs: Any) -> Any:
            with create_span("index.search_tracked") as span:
                span.set_attribute("search-toolkit.search_index.name", name)
                collection_name = getattr(index, "collection_name", None)
                if collection_name:
                    span.set_attribute("search-toolkit.search_index.collection.name", collection_name)
                return await original_search(*args, **kwargs)

        index.search = wrapped_search  # type: ignore[method-assign]

        self.indexes[name] = index
        logger.info("Registered search index", name=name)


__all__ = ["ComponentRegistry"]
