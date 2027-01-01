import asyncio
import inspect
from collections.abc import Awaitable, Callable
from typing import Any, Mapping, override

from mistralai.client import Mistral
from mistralai.client.models import TranscriptionResponse
from structlog import get_logger

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext, resolve_mistral_http_headers
from mistralai.search.toolkit.document import (
    Document,
    DocumentChunk,
    DocumentFileMetadata,
    ExtractorType,
    compute_char_locator,
    compute_id,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor

logger = get_logger(__name__)

UrlResolver = Callable[[File], str | Awaitable[str]]
UsageCallback = Callable[[int, Mapping[str, Any]], None | Awaitable[None]]


class AudioDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "audio"
    language: str | None = None
    audio_transcription_segments: list[dict[str, Any]] | None = None
    audio_transcription_stats: dict[str, Any] | None = None


class AudioDocument(Document):
    metadata: AudioDocumentMetadata


class MistralAudioTranscriptionExtractor(DocumentExtractor):
    """Audio transcription extractor that produces a Document with extractor_type='audio'.

    Uses the Mistral audio transcription API to transcribe audio files into text.

    Supports two input modes:
    - raw bytes: uploads `file.raw` directly via the SDK `file` parameter
    - remote URL: uses `file.path` as `file_url` when `file.raw` is empty
    """

    def __init__(
        self,
        client: Mistral | None = None,
        timeout_seconds: int = 900,
        model_name: str = "voxtral-mini-latest",
        language: str | None = None,
        diarize: bool = False,
        timestamp_granularities: list[str] | None = None,
        populate_content: bool = True,
        url_resolver: UrlResolver | None = None,
        on_usage: UsageCallback | None = None,
        http_headers: Mapping[str, str] | None = None,
    ):
        super().__init__()
        self.client = client or build_mistral_client()
        self.model_name: str = model_name
        self.timeout_seconds: int = timeout_seconds
        self.language: str | None = language
        self.diarize: bool = diarize
        self.timestamp_granularities: list[str] | None = timestamp_granularities
        self.populate_content: bool = populate_content
        self.url_resolver = url_resolver
        self.on_usage = on_usage
        self.http_headers = http_headers

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> AudioDocument:
        try:
            response = await asyncio.wait_for(
                self._perform_transcription(file, context=context),
                timeout=self.timeout_seconds,
            )
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Audio transcription timed out after {self.timeout_seconds}s for file '{file.name}'"
            ) from None

        source_id = file.source_id
        transcription_text = response.text or ""
        detected_language = response.language

        # Build segments metadata
        segments = response.segments or []

        # Build usage stats
        usage_stats = response.usage.model_dump(exclude_unset=True) if response.usage is not None else {}

        if self.on_usage is not None:
            await self._maybe_await(self.on_usage(1, usage_stats))

        # Build single page with full transcription
        if self.diarize and segments:
            lines = []
            for seg in segments:
                speaker = seg.speaker_id or "unknown"
                lines.append(f"**{speaker}**: {seg.text}")
            markdown = "\n\n".join(lines)
        else:
            markdown = transcription_text

        markdown = sanitize_text(markdown)

        chunks = [
            DocumentChunk(
                source_id=source_id,
                locator=compute_char_locator(0, len(markdown)),
                start_offset=0,
                end_offset=len(markdown),
                parent_ref=compute_id(source_id),
                content=markdown,
            )
        ]
        content = markdown if self.populate_content else ""

        return AudioDocument(
            source_id=source_id,
            content=content,
            chunks=chunks,
            metadata=AudioDocumentMetadata(
                filename=file.name,
                filepath=file.path,
                language=detected_language,
                audio_transcription_segments=(
                    [seg.model_dump(exclude_unset=True) for seg in segments] if segments else None
                ),
                audio_transcription_stats=usage_stats or None,
            ),
        )

    async def _perform_transcription(
        self,
        file: File,
        *,
        context: IngestContext = IngestContext(),
    ) -> TranscriptionResponse:
        """Perform async audio transcription request."""
        kwargs: dict[str, Any] = {
            "model": self.model_name,
        }

        if file.raw:
            from mistralai.client.models import File as MistralFile

            kwargs["file"] = MistralFile(
                file_name=file.name,
                content=file.raw,
            )
        else:
            url = await self._resolve_url(file)
            kwargs["file_url"] = url

        if self.language is not None:
            kwargs["language"] = self.language
        if self.diarize:
            kwargs["diarize"] = True
        if self.timestamp_granularities is not None:
            kwargs["timestamp_granularities"] = self.timestamp_granularities
        merged = await resolve_mistral_http_headers(dict(self.http_headers) if self.http_headers else {}, context)
        if merged:
            kwargs["http_headers"] = merged

        logger.info(
            "Performing audio transcription",
            model=self.model_name,
            file_name=file.name,
            has_raw_bytes=bool(file.raw),
        )

        return await self.client.audio.transcriptions.complete_async(**kwargs)

    async def _resolve_url(self, file: File) -> str:
        if self.url_resolver is not None:
            return str(await self._maybe_await(self.url_resolver(file)))
        url = (file.path or "").strip()
        if not url:
            raise ValueError(
                "MistralAudioTranscriptionExtractor requires either non-empty file.raw or a URL in file.path"
            )
        return url

    @staticmethod
    async def _maybe_await(value: Any) -> Any:
        if inspect.isawaitable(value):
            return await value
        return value


__all__ = ["MistralAudioTranscriptionExtractor"]
