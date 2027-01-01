from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import override

from striprtf.striprtf import rtf_to_text

from mistralai.search.toolkit.common.mime_types import normalize_mimetype
from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    Document,
    DocumentFileMetadata,
    ExtractorType,
    PagedDocumentChunk,
    PagedDocumentChunkMetadata,
    compute_id,
    compute_page_locator,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import DocumentExtractorException, UnparseableDocumentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor
from mistralai.search.toolkit.ingestion.extractors.mimetypes import RTF_MIMETYPES
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY
from mistralai.search.toolkit.ingestion.text_splitters.base import TextSplitter


class PlainTextDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "text"
    encoding: str | None = None
    total_pages: int


class PlainTextDocument(Document):
    metadata: PlainTextDocumentMetadata
    chunks: Sequence[PagedDocumentChunk]


@dataclass(slots=True)
class PlainTextOptions:
    """Configuration for plain text extraction."""

    page_size: int = 2000
    encoding: str = "utf-8"
    decode_errors: str = "strict"
    strip_chars: list[str] | None = None
    rtf_encoding: str = "latin-1"
    tile_pages: bool = False


class PlainTextExtractor(DocumentExtractor):
    """Extractor for plain text-like documents (txt, md, code, csv, etc.)."""

    def __init__(
        self,
        page_size: int = 2000,
        encoding: str = "utf-8",
        decode_errors: str = "strict",
        strip_chars: list[str] | None = None,
        rtf_encoding: str = "latin-1",
        page_splitter: TextSplitter | None = None,  # when set, page_size is ignored
        tile_pages: bool = False,
    ) -> None:
        super().__init__()
        self._options = PlainTextOptions(
            page_size=page_size,
            encoding=encoding,
            decode_errors=decode_errors,
            strip_chars=strip_chars,
            rtf_encoding=rtf_encoding,
            tile_pages=tile_pages,
        )
        self._page_splitter = page_splitter

    def _resolve_options(
        self,
        *,
        options: PlainTextOptions | None = None,
        encoding: str | None = None,
        page_size: int | None = None,
    ) -> PlainTextOptions:
        base = options or self._options
        return PlainTextOptions(
            page_size=page_size or base.page_size,
            encoding=encoding or base.encoding,
            decode_errors=base.decode_errors,
            strip_chars=base.strip_chars,
            rtf_encoding=base.rtf_encoding,
            tile_pages=base.tile_pages,
        )

    def _decode_text(self, data: bytes, *, options: PlainTextOptions, mimetype: str | None = None) -> str:
        """Decode raw bytes to text, handling RTF."""
        normalized_mimetype = normalize_mimetype(mimetype or "")
        if normalized_mimetype in RTF_MIMETYPES:
            rtf_content = data.decode(options.rtf_encoding, errors=options.decode_errors)
            text: str = rtf_to_text(rtf_content, errors="ignore")
        else:
            text = data.decode(options.encoding, errors=options.decode_errors)
        if options.strip_chars:
            for ch in options.strip_chars:
                text = text.replace(ch, "")
        return sanitize_text(text)

    def _split_pages(self, text: str, options: PlainTextOptions) -> Iterator[str]:
        """Yield page-sized slices from already-decoded text."""
        if self._page_splitter is not None and options.tile_pages and text:
            fragments = self._page_splitter.split_text(text)
            starts = [0, *(fragment.start_offset for fragment in fragments[1:])]
            for start, end in zip(starts, [*starts[1:], len(text)], strict=True):
                yield text[start:end]
        elif self._page_splitter is not None:
            for chunk in self._page_splitter.split_text(text):
                yield chunk.content
        else:
            for i in range(0, len(text), options.page_size):
                yield text[i : i + options.page_size]

    def iter_pages(
        self,
        data: bytes,
        *,
        options: PlainTextOptions | None = None,
        encoding: str | None = None,
        page_size: int | None = None,
        mimetype: str | None = None,
    ) -> Iterator[str]:
        """Yield page-sized slices from the provided bytes."""
        effective_options = self._resolve_options(options=options, encoding=encoding, page_size=page_size)
        try:
            text = self._decode_text(data, options=effective_options, mimetype=mimetype)
            yield from self._split_pages(text, effective_options)
        except DocumentExtractorException:
            raise
        except Exception as e:
            raise UnparseableDocumentError(f"Failed to extract plain text: {e}") from e

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> PlainTextDocument:
        effective_options = self._options

        source_id = file.source_id
        resolved_mimetype = file.metadata.get(MIMETYPE_METADATA_KEY)
        try:
            full_text = self._decode_text(file.raw, options=effective_options, mimetype=resolved_mimetype)

            offset = 0
            chunks: list[PagedDocumentChunk] = []
            for idx, page_text in enumerate(self._split_pages(full_text, effective_options)):
                chunks.append(
                    PagedDocumentChunk(
                        source_id=source_id,
                        locator=compute_page_locator(idx + 1, offset, offset + len(page_text)),
                        start_offset=offset,
                        end_offset=offset + len(page_text),
                        parent_ref=compute_id(source_id),
                        content=page_text,
                        metadata=PagedDocumentChunkMetadata(page_number=idx + 1),
                    )
                )
                offset += len(page_text)
        except DocumentExtractorException:
            raise
        except Exception as e:
            raise UnparseableDocumentError(f"Failed to extract plain text: {e}") from e

        return PlainTextDocument(
            source_id=source_id,
            content=full_text,
            chunks=chunks,
            metadata=PlainTextDocumentMetadata(
                filename=file.name,
                filepath=file.path,
                total_pages=len(chunks),
                encoding=effective_options.encoding,
            ),
        )


__all__ = ["PlainTextExtractor", "PlainTextOptions"]
