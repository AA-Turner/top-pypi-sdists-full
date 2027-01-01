from typing import override

from structlog import get_logger

from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    Document,
    DocumentChunk,
    DocumentFileMetadata,
    ExtractorType,
    compute_char_locator,
    compute_id,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import UnparseableDocumentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor
from mistralai.search.toolkit.ingestion.extractors.html_converter import (
    HtmlToMarkdownConverter,
    get_default_converter,
)

logger = get_logger(__name__)


class HTMLDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "html"


class HTMLDocument(Document):
    metadata: HTMLDocumentMetadata


class HTMLExtractor(DocumentExtractor):
    """Extractor for HTML documents, producing markdown-backed pages."""

    def __init__(
        self,
        encoding: str = "utf-8",
        decode_errors: str = "strict",
        *,
        converter: HtmlToMarkdownConverter | None = None,
    ) -> None:
        super().__init__()
        self._converter = converter or get_default_converter()
        self._encoding = encoding
        self._decode_errors = decode_errors

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> HTMLDocument:
        source_id = file.source_id
        try:
            html_str = file.raw.decode(self._encoding, errors=self._decode_errors)
            markdown = sanitize_text(self._converter.convert(html_str))
        except Exception as e:
            raise UnparseableDocumentError(f"Failed to convert HTML to markdown: {e}") from e

        chunk = DocumentChunk(
            source_id=source_id,
            locator=compute_char_locator(0, len(markdown)),
            start_offset=0,
            end_offset=len(markdown),
            parent_ref=compute_id(source_id),
            content=markdown,
        )

        return HTMLDocument(
            source_id=source_id,
            content=markdown,
            chunks=[chunk],
            metadata=HTMLDocumentMetadata(
                filename=file.name,
                filepath=file.path,
            ),
        )


__all__ = ["HTMLExtractor"]
