import csv
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from io import StringIO
from typing import Any, override

from mistralai.search.toolkit.common.bytes import BlobLike, blob_to_bytes
from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    PagedDocumentChunk,
    PagedDocumentChunkMetadata,
    compute_id,
    compute_page_locator,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import UnparseableDocumentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor, join_pages, next_page_start
from mistralai.search.toolkit.ingestion.extractors.spreadsheet import (
    SpreadsheetDocument,
    SpreadsheetDocumentMetadata,
)


@dataclass(slots=True)
class NumbersOptions:
    """Configuration for Numbers extraction."""

    row_limit: int | None = None
    col_limit: int | None = None
    include_sheet_name: bool = True


class NumbersExtractor(DocumentExtractor):
    """Extractor for Apple Numbers documents (.numbers), yielding CSV per table."""

    def __init__(
        self,
        row_limit: int | None = None,
        col_limit: int | None = None,
        include_sheet_name: bool = True,
    ) -> None:
        try:
            import numbers_parser  # noqa: F401
        except ImportError:
            raise ImportError(
                "numbers-parser is required for NumbersExtractor. "
                "Install it with: uv add mistralai-search-toolkit[extractor-spreadsheet]"
            )
        super().__init__()
        self._options = NumbersOptions(
            row_limit=row_limit,
            col_limit=col_limit,
            include_sheet_name=include_sheet_name,
        )

    def iter_csv_pages(
        self,
        blob: BlobLike,
        *,
        options: NumbersOptions | None = None,
    ) -> Iterator[str]:
        """Yield CSV strings for each table in the Numbers document."""
        effective_options = options or self._options
        data = blob_to_bytes(blob)
        yield from self._iter_csv_pages(data, effective_options)

    def _iter_csv_pages(self, data: bytes, options: NumbersOptions) -> Iterator[str]:
        try:
            # numbers_parser requires a file path, so use a temporary file
            with tempfile.NamedTemporaryFile(suffix=".numbers", delete=True) as tmp:
                tmp.write(data)
                tmp.flush()
                from numbers_parser import Document as NumbersDocument

                doc = NumbersDocument(tmp.name)
                for sheet in doc.sheets:
                    for table in sheet.tables:
                        sheet_name = f"{sheet.name} - {table.name}"
                        yield self._serialize_table(sheet_name, table, options)
        except Exception as e:
            raise UnparseableDocumentError(f"Failed to extract tables from Numbers document: {e}") from e

    def _serialize_table(self, sheet_name: str, table: Any, options: NumbersOptions) -> str:
        buffer = StringIO()
        if options.include_sheet_name:
            buffer.write(f"Sheet: {sheet_name}\n")

        writer = csv.writer(buffer, lineterminator="\n")

        num_rows = table.num_rows
        num_cols = table.num_cols

        if options.row_limit is not None:
            num_rows = min(num_rows, options.row_limit)
        if options.col_limit is not None:
            num_cols = min(num_cols, options.col_limit)

        for row_idx in range(num_rows):
            row_values = []
            for col_idx in range(num_cols):
                cell = table.cell(row_idx, col_idx)
                row_values.append(cell.value if cell.value is not None else "")
            writer.writerow(row_values)

        return sanitize_text(buffer.getvalue())

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> SpreadsheetDocument:
        source_id = file.source_id
        chunks: list[PagedDocumentChunk] = []
        offset = 0
        for idx, csv_text in enumerate(self.iter_csv_pages(file.raw)):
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

        full_csv = join_pages(chunk.content for chunk in chunks)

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


__all__ = ["NumbersExtractor", "NumbersOptions"]
