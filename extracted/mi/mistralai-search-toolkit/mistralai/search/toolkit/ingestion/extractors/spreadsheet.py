import csv
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from io import BytesIO, StringIO
from itertools import islice
from typing import TYPE_CHECKING, override

if TYPE_CHECKING:
    import pandas as pd

from mistralai.search.toolkit.common.bytes import BlobLike, blob_to_bytes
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
from mistralai.search.toolkit.ingestion.errors import UnparseableDocumentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor, join_pages, next_page_start
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY


class SpreadsheetDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "spreadsheet"
    total_pages: int


class SpreadsheetDocument(Document):
    metadata: SpreadsheetDocumentMetadata
    chunks: Sequence[PagedDocumentChunk]


def _column_letter(index: int) -> str:
    """Convert a 1-based column index to Excel-style letters (1 -> A, 27 -> AA)."""
    if index < 1:
        raise ValueError("index must be >= 1")
    letters: list[str] = []
    while index:
        index, remainder = divmod(index - 1, 26)
        letters.append(chr(ord("A") + remainder))
    return "".join(reversed(letters))


@dataclass(slots=True)
class SpreadsheetOptions:
    """Configuration for spreadsheet extraction."""

    row_limit: int | None = None
    col_limit: int | None = None
    include_sheet_name: bool = True


class SpreadsheetExtractor(DocumentExtractor):
    """Extractor for spreadsheet documents (XLSX/XLS/ODS), yielding CSV per sheet.

    Uses the ``calamine`` engine for parsing.
    """

    def __init__(
        self,
        row_limit: int | None = None,
        col_limit: int | None = None,
        include_sheet_name: bool = True,
        *,
        populate_content: bool = True,
    ) -> None:
        try:
            import pandas  # noqa: F401
            import python_calamine  # noqa: F401
        except ImportError:
            raise ImportError(
                "pandas and python-calamine are required for SpreadsheetExtractor. "
                "Install them with: uv add mistralai-search-toolkit[extractor-spreadsheet]"
            ) from None
        super().__init__()
        self._options = SpreadsheetOptions(
            row_limit=row_limit,
            col_limit=col_limit,
            include_sheet_name=include_sheet_name,
        )
        self._populate_content = populate_content

    def _resolve_options(
        self,
        *,
        options: SpreadsheetOptions | None = None,
    ) -> SpreadsheetOptions:
        return options or self._options

    def iter_csv_pages(
        self,
        blob: BlobLike,
        *,
        options: SpreadsheetOptions | None = None,
        mimetype: str | None = None,
    ) -> Iterator[str]:
        """Yield CSV strings for each sheet in the spreadsheet blob."""

        effective_options = self._resolve_options(options=options)
        data = blob_to_bytes(blob)
        yield from self._iter_csv_pages(data, effective_options)

    def _iter_csv_pages(self, data: bytes, options: SpreadsheetOptions) -> Iterator[str]:
        import pandas as pd
        from pandas.errors import ParserError

        try:
            with BytesIO(data) as excel_buffer:
                xls = pd.ExcelFile(excel_buffer, engine="calamine")
                for sheet_name in xls.sheet_names:
                    usecols = None
                    if options.col_limit is not None:
                        usecols = f"A:{_column_letter(options.col_limit)}"
                    try:
                        sheet = pd.read_excel(
                            xls,
                            sheet_name=sheet_name,
                            header=0,
                            nrows=options.row_limit,
                            usecols=usecols,
                        )
                    except ParserError as e:
                        if options.col_limit is None or "out-of-bounds indices" not in str(e):
                            raise

                        # Some engines error when `usecols` exceeds available columns.
                        sheet = pd.read_excel(
                            xls,
                            sheet_name=sheet_name,
                            header=0,
                            nrows=options.row_limit,
                        )
                    yield self._serialize_sheet(str(sheet_name), sheet, options)
        except Exception as e:
            raise UnparseableDocumentError(f"Failed to convert spreadsheet data: {e}") from e

    def _serialize_sheet(self, sheet_name: str, sheet: "pd.DataFrame", options: SpreadsheetOptions) -> str:
        buffer = StringIO()
        if options.include_sheet_name:
            buffer.write(f"Sheet: {sheet_name}\n")

        column_names = list(sheet.columns)
        if options.col_limit is not None:
            column_names = column_names[: options.col_limit]

        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(column_names)

        rows = sheet.itertuples(index=False, name=None)
        if options.row_limit is not None:
            rows = islice(rows, options.row_limit)

        column_count = len(column_names)
        for row in rows:
            writer.writerow(row[:column_count])

        return sanitize_text(buffer.getvalue())

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> SpreadsheetDocument:
        resolved_mimetype = file.metadata.get(MIMETYPE_METADATA_KEY)
        source_id = file.source_id
        chunks: list[PagedDocumentChunk] = []
        offset = 0
        for idx, csv_text in enumerate(self.iter_csv_pages(file.raw, mimetype=resolved_mimetype)):
            start_offset = offset
            end_offset = offset + len(csv_text)
            chunks.append(
                PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(idx + 1, start_offset, end_offset),
                    start_offset=start_offset,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=csv_text,
                    metadata=PagedDocumentChunkMetadata(page_number=idx + 1),
                )
            )
            offset = next_page_start(end_offset)

        full_csv = join_pages(chunk.content for chunk in chunks) if self._populate_content else ""

        return SpreadsheetDocument(
            source_id=source_id,
            content=full_csv,
            chunks=chunks,
            metadata=SpreadsheetDocumentMetadata(
                filename=file.name,
                filepath=file.path,
                total_pages=len(chunks),
            ),
        )


__all__ = ["SpreadsheetExtractor", "SpreadsheetOptions"]
