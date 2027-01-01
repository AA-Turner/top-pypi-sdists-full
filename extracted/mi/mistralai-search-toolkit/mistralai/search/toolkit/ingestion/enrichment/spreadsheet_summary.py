"""Spreadsheet-aware summary enrichment.

`SpreadsheetSummaryEnricher` turns the structured metadata produced by
`StructuredSpreadsheetExtractor` into natural-language summaries: one per
document, or one per sheet. The LLM prompt is built from the extracted
metadata (sheet names, row/column counts, column types, formula counts)
plus a small rendered sample of each table — not the full content — so
calls stay cheap while describing what each sheet is.

Non-spreadsheet documents pass through unchanged (no LLM calls), so the
enricher is safe to add to any pipeline.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Sequence

from structlog import get_logger

from mistralai.search.toolkit.common.sync import WorkerPool
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    ChunkType,
    Document,
    DocumentChunk,
    PagedDocumentChunk,
    PagedDocumentChunkMetadata,
    compute_char_locator,
    compute_id,
    compute_page_locator,
)
from mistralai.search.toolkit.ingestion.enrichment.summary import (
    SummarizeRequestConfig,
    SummaryConfig,
    SummaryEnricher,
    SummaryGenerationError,
    text_parts_from_strings,
)
from mistralai.search.toolkit.ingestion.extractors.structured_spreadsheet import (
    StructuredSpreadsheetChunkMetadata,
)
from mistralai.search.toolkit.llm.base import ChatLLMProvider

logger = get_logger(__name__)

_SHEET_SAMPLE_LINES = 11  # title + separator + header + separator + first data rows
_SHEET_BRIEF_TEMPLATE = """Sheet "{name}" ({visibility}).
Columns: {columns}
Column types: {column_types}
Data rows: {row_count}
Formula count: {formula_count}
Sample:
{sample}"""
_BRIEF_SEPARATOR = "\n\n"


def _cut_at_line_end(text: str, max_chars: int) -> str:
    """Return the longest run of whole leading lines of ``text`` within ``max_chars``.

    Returns ``""`` when even the first line does not fit.
    """
    if len(text) <= max_chars:
        return text
    end = text.rfind("\n", 0, max_chars + 1)
    return text[:end] if end > 0 else ""


def _fit_briefs(briefs: Sequence[str], budget: int) -> list[str]:
    """Fit sheet briefs, each preceded by a separator, into ``budget`` characters.

    Briefs are served shortest first, each with an equal share of what is left, so the
    space a short brief does not use goes to the longer ones. A brief is cut at a line
    end; the sample comes last, so it is shortened first. A brief whose first
    (``Sheet "…"``) line does not fit is dropped; the outline still names that sheet.
    Order is kept.
    """
    fitted = [""] * len(briefs)
    remaining = budget
    order = sorted(range(len(briefs)), key=lambda index: len(briefs[index]))
    for position, index in enumerate(order):
        share = remaining // (len(order) - position) - len(_BRIEF_SEPARATOR)
        if share <= 0:
            continue
        fitted[index] = _cut_at_line_end(briefs[index], share)
        if fitted[index]:
            remaining -= len(_BRIEF_SEPARATOR) + len(fitted[index])
    return [brief for brief in fitted if brief]


class SpreadsheetSummaryChunkMetadata(PagedDocumentChunkMetadata):
    """Metadata for a spreadsheet summary chunk: which sheet it describes, if any."""

    sheet_name: str | None = None
    token_usage: int = 0


class SpreadsheetSummaryMode(StrEnum):
    """What to summarize: one summary for the whole workbook, or one per sheet."""

    DOCUMENT = "document"
    SHEETS = "sheets"


def _default_request_config() -> SummarizeRequestConfig:
    return SummarizeRequestConfig(
        prompt=(
            "Summarize what this spreadsheet contains and its purpose, in less than 5 lines. "
            "Use the provided metadata: sheet name and visibility, columns and column types, "
            "data row count, formula count, and a short table sample. If a metadata field is "
            "missing or empty, rely on the sample and do not invent values. Do not restate the data."
        ),
        max_chars_per_call=4096,
    )


@dataclass(slots=True)
class SpreadsheetSummaryConfig:
    """Configuration for `SpreadsheetSummaryEnricher`.

    LLM call settings live in ``request_config`` (a `SummarizeRequestConfig`, as in
    `SummaryEnricher`); its map-reduce options do not apply — every brief is a single call.
    The remaining fields are spreadsheet-specific.

    In sheets mode every summary chunk is embedded like any other chunk, so
    ``include_sheet_summary_chunks`` adds one embedding per sheet.
    """

    request_config: SummarizeRequestConfig = field(default_factory=_default_request_config)
    request_headers: dict[str, str] = field(default_factory=dict)  # extra HTTP headers for LLM calls
    mode: SpreadsheetSummaryMode = SpreadsheetSummaryMode.DOCUMENT
    include_summary_chunk: bool = True  # prepend a document summary chunk (ChunkType.SUMMARY) in document mode
    include_sheet_summary_chunks: bool = False  # emit a summary chunk after each sheet chunk (sheets mode)
    propagate_to_chunks: bool = False  # write metadata["summary"] on sheet chunks (sheets mode)
    populate_document_metadata: bool = True  # write summary + summary_chunk_id to document metadata
    fail_on_generation_error: bool = False
    concurrency: int = 10  # max concurrent per-sheet LLM calls (sheets mode)

    def __post_init__(self) -> None:
        if self.concurrency < 1:
            raise ValueError("concurrency must be at least 1")


class SpreadsheetSummaryEnricher:
    """Summarize a structured spreadsheet document from its extracted metadata."""

    def __init__(
        self,
        llm_provider: ChatLLMProvider,
        *,
        config: SpreadsheetSummaryConfig | None = None,
    ) -> None:
        self._config = config or SpreadsheetSummaryConfig()
        self._summarizer = SummaryEnricher(
            llm_provider,
            summary_config=SummaryConfig(
                request_config=self._config.request_config,
                request_headers=self._config.request_headers,
            ),
        )

    async def process(self, document: Document, context: IngestContext = IngestContext()) -> Document:
        """Summarize the document according to ``config.mode``.

        Documents without spreadsheet sheet chunks pass through unchanged.
        """
        sheet_chunks: list[tuple[int, DocumentChunk]] = [
            (index, chunk)
            for index, chunk in enumerate(document.chunks)
            if isinstance(chunk.metadata, StructuredSpreadsheetChunkMetadata) and chunk.chunk_type == ChunkType.CONTENT
        ]
        if not sheet_chunks:
            return document
        try:
            if self._config.mode == SpreadsheetSummaryMode.DOCUMENT:
                return await self._process_document(document, sheet_chunks, context)
            return await self._process_sheets(document, sheet_chunks, context)
        except SummaryGenerationError:
            if self._config.fail_on_generation_error:
                raise
            logger.warning("Spreadsheet summary enrichment failed", document_id=document.id)
            return document

    async def _summarize_brief(self, brief: str, context: IngestContext) -> tuple[str, int]:
        """Send a metadata brief to the LLM and return ``(summary_text, total_tokens)``.

        `SummaryEnricher.summarize_content` applies the ``request_config.max_chars_per_call``
        truncation before the call. Raises `SummaryGenerationError` if the LLM call fails.
        """
        return await self._summarizer.summarize_content(content_parts=text_parts_from_strings([brief]), context=context)

    def _sheet_brief(self, chunk: DocumentChunk) -> str:
        """Build the LLM input for one sheet chunk from its metadata and a sample."""
        metadata = chunk.metadata
        assert isinstance(metadata, StructuredSpreadsheetChunkMetadata)
        sample = "\n".join(chunk.content.splitlines()[:_SHEET_SAMPLE_LINES])
        return _SHEET_BRIEF_TEMPLATE.format(
            name=metadata.sheet_name,
            visibility="visible" if metadata.visible else "hidden",
            columns=", ".join(metadata.columns),
            column_types=", ".join(metadata.column_types),
            row_count=metadata.row_count,
            formula_count=len(metadata.formulas),
            sample=sample,
        )

    def _document_brief(self, document: Document, sheet_chunks: Sequence[DocumentChunk]) -> str:
        """Build the LLM input for the whole workbook: outline + one brief per sheet.

        With a ``max_chars_per_call`` budget, the sheet briefs share what the outline leaves
        (see `_fit_briefs`), so the call's truncation never drops the last sheets.
        """
        outlines = [chunk.content for chunk in document.chunks if chunk.chunk_type == ChunkType.SUMMARY]
        header = outlines[0] if outlines else f"Sheets: {len(sheet_chunks)}"
        briefs = [self._sheet_brief(chunk) for chunk in sheet_chunks]
        max_chars = self._config.request_config.max_chars_per_call
        if max_chars is not None:
            briefs = _fit_briefs(briefs, max_chars - len(header))
        return header + "".join(f"{_BRIEF_SEPARATOR}{brief}" for brief in briefs)

    async def _process_document(
        self, document: Document, sheet_chunks: Sequence[tuple[int, DocumentChunk]], context: IngestContext
    ) -> Document:
        if not (self._config.populate_document_metadata or self._config.include_summary_chunk):
            logger.warning(
                "Skipping document summary: neither populate_document_metadata nor include_summary_chunk is set"
            )
            return document
        brief = self._document_brief(document, [chunk for _, chunk in sheet_chunks])
        summary, tokens = await self._summarize_brief(brief, context)
        chunks = list(document.chunks)
        if self._config.populate_document_metadata:
            document = document.model_copy(
                update={"metadata": document.metadata.model_copy(update={"summary": summary})}
            )
        if self._config.include_summary_chunk:
            summary_chunk = self._build_summary_chunk(document, summary, sheet_name=None, tokens=tokens)
            if self._config.populate_document_metadata:
                document = document.model_copy(
                    update={"metadata": document.metadata.model_copy(update={"summary_chunk_id": summary_chunk.id})}
                )
            # The extractor's outline (a SUMMARY chunk) already leads: the summary chunk
            # follows it. Otherwise the summary chunk itself becomes the leading chunk.
            if chunks and chunks[0].chunk_type == ChunkType.SUMMARY:
                chunks = [chunks[0], summary_chunk, *chunks[1:]]
            else:
                chunks = [summary_chunk, *chunks]
        return document.model_copy(update={"chunks": chunks})

    async def _process_sheets(
        self, document: Document, sheet_chunks: Sequence[tuple[int, DocumentChunk]], context: IngestContext
    ) -> Document:
        if not (self._config.propagate_to_chunks or self._config.include_sheet_summary_chunks):
            logger.warning(
                "Skipping sheet summaries: neither propagate_to_chunks nor include_sheet_summary_chunks is set"
            )
            return document
        pool: WorkerPool[tuple[int, tuple[str, int] | None]] = WorkerPool(size=self._config.concurrency)
        for index, chunk in sheet_chunks:
            pool.submit(self._summarize_sheet(index, chunk, context))
        results = await pool.collect()
        summaries = {index: result for index, result in results if result is not None}
        if not summaries:
            return document
        chunks: list[DocumentChunk] = []
        for index, chunk in enumerate(document.chunks):
            result = summaries.get(index)
            metadata = chunk.metadata
            if result is not None and self._config.propagate_to_chunks:
                summary, _tokens = result
                chunk = chunk.model_copy(update={"metadata": metadata.model_copy(update={"summary": summary})})
            chunks.append(chunk)
            if result is not None and self._config.include_sheet_summary_chunks:
                summary, tokens = result
                sheet_name = metadata.sheet_name if isinstance(metadata, StructuredSpreadsheetChunkMetadata) else None
                page_number = metadata.page_number if isinstance(metadata, PagedDocumentChunkMetadata) else 1
                chunks.append(
                    self._build_summary_chunk(
                        document, summary, sheet_name=sheet_name, tokens=tokens, page_number=page_number
                    )
                )
        return document.model_copy(update={"chunks": chunks})

    async def _summarize_sheet(
        self, index: int, chunk: DocumentChunk, context: IngestContext
    ) -> tuple[int, tuple[str, int] | None]:
        try:
            summary, tokens = await self._summarize_brief(self._sheet_brief(chunk), context)
        except SummaryGenerationError:
            if self._config.fail_on_generation_error:
                raise
            logger.warning("Sheet summary generation failed", sheet_index=index)
            return index, None
        return index, (summary, tokens)

    def _build_summary_chunk(
        self, document: Document, summary: str, *, sheet_name: str | None, tokens: int, page_number: int = 1
    ) -> PagedDocumentChunk:
        """Build a synthetic ``ChunkType.SUMMARY`` chunk, as `SummaryEnricher` does.

        ``page_number`` defaults to 1 (document mode: the summary follows the outline on
        page 1); sheets mode passes the page of the sheet chunk the summary follows.

        A per-sheet summary is page-located (``summary:page:{n}:char:...``): a char-only
        locator would give two sheets with equal-length summaries the same chunk id,
        and indexing would keep a single sheet summary. The document-level summary keeps
        the char locator — it is unique per document, and a page locator would collide
        with the outline chunk (``summary:page:1:...``) at equal lengths.
        """
        if sheet_name is not None:
            locator = compute_page_locator(page_number, 0, len(summary), ChunkType.SUMMARY)
        else:
            locator = compute_char_locator(0, len(summary), ChunkType.SUMMARY)
        return PagedDocumentChunk(
            source_id=document.source_id,
            locator=locator,
            start_offset=0,
            end_offset=len(summary),
            parent_ref=compute_id(document.source_id),
            chunk_type=ChunkType.SUMMARY,
            content=summary,
            metadata=SpreadsheetSummaryChunkMetadata(
                sheet_name=sheet_name, token_usage=tokens, page_number=page_number
            ),
        )


__all__ = [
    "SpreadsheetSummaryChunkMetadata",
    "SpreadsheetSummaryConfig",
    "SpreadsheetSummaryEnricher",
    "SpreadsheetSummaryMode",
]
