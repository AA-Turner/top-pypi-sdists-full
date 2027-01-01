from pathlib import Path
from types import MappingProxyType
from typing import Mapping, MutableMapping

from structlog import get_logger

from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.ingestion import MIMETYPE_METADATA_KEY, File
from mistralai.search.toolkit.ingestion.extractors.mimetypes import (
    DEFAULT_MIME_REGISTRY,
    MimeRegistry,
    MimeType,
    ProtocolKey,
)
from mistralai.search.toolkit.ingestion.pipelines.pipeline import Pipeline

logger = get_logger(__name__)

PipelinesByProtocol = Mapping[ProtocolKey, Pipeline]


class RoutedPipeline:
    """Route documents to protocol-specific pipelines based on mimetype/extension."""

    def __init__(
        self,
        pipelines: PipelinesByProtocol,
        *,
        mime_registry: MimeRegistry = DEFAULT_MIME_REGISTRY,
        protocol_overrides: Mapping[MimeType, ProtocolKey] | None = None,
    ) -> None:
        if not pipelines:
            raise ValueError("At least one protocol-specific pipeline must be provided")

        self._pipelines: dict[ProtocolKey, Pipeline] = dict(pipelines)
        self._mime_registry: MimeRegistry = mime_registry
        self._overrides: MutableMapping[MimeType, ProtocolKey] = dict(protocol_overrides) if protocol_overrides else {}

    def register_pipeline(self, protocol: ProtocolKey, pipeline: Pipeline) -> None:
        """Register or replace the pipeline for a given protocol key."""
        self._pipelines[protocol] = pipeline

    @property
    def pipelines(self) -> MappingProxyType[ProtocolKey, Pipeline]:
        """Read-only view of the protocol-to-pipeline mappings."""
        return MappingProxyType(self._pipelines)

    def get_pipeline(
        self,
        *,
        file: File,
        mimetype: str | None = None,
        extension: str | None = None,
    ) -> Pipeline:
        resolved_mimetype, _ = self._resolve_mimetype(
            file=file,
            mimetype=mimetype or file.metadata.get(MIMETYPE_METADATA_KEY),
            extension=extension,
        )
        protocol = self._protocol_for(resolved_mimetype)
        return self._select_pipeline(protocol)

    async def run_file(
        self,
        file: File,
        *,
        mimetype: str | None = None,
        extension: str | None = None,
        checkpoint_key: str | None = None,
    ) -> Document:
        """Run the appropriate pipeline for a single file.

        ``checkpoint_key`` is forwarded to the selected pipeline's ``run_file`` so extraction can be
        checkpointed when the pipeline has a ``checkpoint_store``.
        """
        resolved_mimetype, _ = self._resolve_mimetype(
            file=file,
            mimetype=mimetype or file.metadata.get(MIMETYPE_METADATA_KEY),
            extension=extension,
        )
        protocol = self._protocol_for(resolved_mimetype)
        pipeline = self._select_pipeline(protocol)

        logger.info(
            "Routing file '%s' (mimetype=%s, protocol=%s) to pipeline",
            file.path,
            resolved_mimetype,
            protocol,
        )
        file.metadata[MIMETYPE_METADATA_KEY] = resolved_mimetype
        return await pipeline.run_file(file=file, checkpoint_key=checkpoint_key)

    def _resolve_mimetype(
        self,
        *,
        file: File,
        mimetype: str | None,
        extension: str | None,
    ) -> tuple[MimeType, str | None]:
        # Prefer explicit hints, fall back to the file path extension.
        ext_hint = extension
        if not ext_hint:
            ext_hint = Path(file.path).suffix or Path(file.name).suffix
        if ext_hint:
            ext_hint = ext_hint.lstrip(".")

        return self._mime_registry.resolve(
            mimetype=mimetype,
            extension=ext_hint,
        )

    def _protocol_for(self, mimetype: MimeType) -> ProtocolKey:
        override = self._overrides.get(mimetype)
        if override is not None:
            return override
        return self._mime_registry.protocol_for(mimetype)

    def _select_pipeline(self, protocol: ProtocolKey) -> Pipeline:
        try:
            return self._pipelines[protocol]
        except KeyError as exc:
            raise ValueError(f"No pipeline configured for protocol '{protocol}'") from exc
