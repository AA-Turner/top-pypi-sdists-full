"""Document text and metadata extraction using PyMuPDF.

Supports PDF and EPUB natively. With PyMuPDF Pro unlocked, also supports
DOCX, PPTX, DOC, PPT, HWP, and HWPX.

Compared to :class:`~mistralai.search.toolkit.ingestion.extractors.mistral_ocr.MistralOCRExtractor`:

* **Local processing** — text is extracted in-process via the PyMuPDF C library;
  no external API call or network round-trip is required.
* **No image / OCR support** — this extractor relies on the text layer embedded
  in the document. Scanned PDFs or image-only documents will produce empty
  output; use ``MistralOCRExtractor`` for those.
* **No image extraction** — embedded images and bounding-box annotations are
  not returned.
* **Document metadata** — title, author, subject, dates, etc. are extracted
  from the document's built-in metadata dict (PDF info dict / Office core
  properties). ``MistralOCRExtractor`` does not surface this metadata.
* **No API key or usage tracking** — there is no per-page billing; processing
  cost is purely local CPU.
* **ODT not supported** — unlike Mistral OCR, PyMuPDF cannot open
  OpenDocument Text files.
"""

import re
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, override

import structlog

if TYPE_CHECKING:
    import pymupdf

from mistralai.search.toolkit.common.text import markdown_cell, sanitize_text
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
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor, join_pages, next_page_start
from mistralai.search.toolkit.ingestion.extractors.mimetypes import ALL_CANONICAL_EXTENSION_BY_MIMETYPE
from mistralai.search.toolkit.ingestion.extractors.pymupdf_pro import (
    ensure_initialized,
    is_initialized,
)
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY


class PyMuPDFDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "pymupdf"
    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    creator: str | None = None
    producer: str | None = None
    creationDate: str | None = None
    modDate: str | None = None
    total_pages: int


class PyMuPDFDocument(Document):
    metadata: PyMuPDFDocumentMetadata
    chunks: Sequence[PagedDocumentChunk]


logger = structlog.get_logger(__name__)


def _table_to_markdown(rows: Sequence[Sequence[str | None]]) -> str:
    """A detected table as a markdown table, or ``""`` if there is nothing worth emitting.

    The header row is left empty and every detected row becomes a body row. Markdown demands a
    header, but PyMuPDF does not tell us which row is one -- in these filings the column labels
    are as often prose above the ruled area as the first row inside it. Promoting row one would
    silently eat a row of figures whenever the guess was wrong, and the point of this whole
    exercise is to keep figures attached to their columns.

    Rows are padded to the widest because a cell spanning columns yields a short row.
    """
    cleaned = [[markdown_cell(cell) for cell in row] for row in rows]
    cleaned = [row for row in cleaned if any(cell for cell in row)]
    # A single column is a list, not a table: the pipes would add nothing the plain text this
    # replaces does not already carry.
    if not cleaned or max(len(row) for row in cleaned) < 2:
        return ""

    width = max(len(row) for row in cleaned)
    lines = [f"| {' | '.join([''] * width)} |", f"| {' | '.join(['---'] * width)} |"]
    lines += [f"| {' | '.join(row + [''] * (width - len(row)))} |" for row in cleaned]
    return "\n".join(lines)


def _merge_adjacent(tables: Sequence[Any]) -> list[tuple[Any, list[list[str | None]]]]:
    """Group runs of vertically adjacent tables of equal width into one table each.

    PyMuPDF's line-based detection splits a ruled financial table into one table *per row* --
    nine of them on 3M's Geographic Areas page, each a single correct row. Emitted separately
    they are nine one-row tables, which is no more use than the flat text. Merged, they are the
    table that was on the page.

    Width equality is the whole test, plus source order. Two unrelated tables that happen to have
    the same column count and sit one above the other will be merged; the cost of that is a
    spurious blank-ish row between them, against the certainty of an unusable result otherwise.
    """
    import pymupdf

    merged: list[tuple[Any, list[list[str | None]]]] = []
    for table in tables:
        rows = [list(row) for row in table.extract()]
        if not rows:
            continue
        width = max(len(row) for row in rows)
        box = pymupdf.Rect(table.bbox)
        if merged and max(len(row) for row in merged[-1][1]) == width:
            previous_box, previous_rows = merged[-1]
            previous_rows.extend(rows)
            # The group's box grows to cover every table in the run, so a block anywhere inside
            # resolves to this group and the merged table is emitted once, in its place.
            merged[-1] = (previous_box | box, previous_rows)
        else:
            merged.append((box, rows))
    return merged


def _page_text_with_tables(pdf_page: Any) -> str:
    """Page text with any detected tables rendered as markdown, in reading order.

    ``get_text("text")`` flattens a table into a column of orphaned cells: the values arrive in
    document order but the header row is hundreds of characters away, so nothing downstream can
    tell which figure belongs to which column. In a financial filing that is usually the answer
    to the question being asked.

    The tables are **appended to** the page's text, not substituted into it, and that is the
    whole safety property here. Substituting reads better -- the table sits where it belongs --
    but it means deleting the text a detected table covers, and PyMuPDF's detection is not
    reliable enough on these documents to delete anything on its strength. Measured on 3M's
    Geographic Areas page: detection found 9 of the table's rows and missed the rest, so
    replacing the region dropped "Latin America and Canada" and its figures from the page
    entirely while leaving a table that looked complete. Appending cannot lose a figure; the
    cost is that a table's contents appear twice on the page.

    Falls back to the plain text alone if anything in the table pass raises -- it is a heuristic
    over ruling lines, and a page that defeats it should still be indexed. The guard covers
    rendering as well as detection: locating a table and reading its cells are separate PyMuPDF
    calls that fail separately, and a page that survives ``find_tables`` can still raise in
    ``extract()`` or on a degenerate ``bbox``. Narrowing it to detection alone would abort the
    whole document over one awkward page -- exactly what this fallback exists to prevent.
    """
    plain: str = str(pdf_page.get_text("text")).strip()
    try:
        found = pdf_page.find_tables()
        if not found.tables:
            return plain
        rendered = [markdown for _box, rows in _merge_adjacent(found.tables) if (markdown := _table_to_markdown(rows))]
    except Exception:  # noqa: BLE001 - the table pass is best-effort; the text layer is the contract
        logger.debug("Table extraction failed; using plain text for this page", page=pdf_page.number)
        return plain

    if not rendered:
        return plain
    return "\n\n".join([plain, *rendered]).strip()


_PDF_DATE_RE = re.compile(
    r"^D?:?"
    r"(?P<Y>\d{4})"
    r"(?P<m>\d{2})?"
    r"(?P<d>\d{2})?"
    r"(?P<H>\d{2})?"
    r"(?P<M>\d{2})?"
    r"(?P<S>\d{2})?"
    r"(?P<tz>[Z+-].*)?"
    r"$"
)

_TZ_OFFSET_RE = re.compile(r"^(?P<sign>[+-])(?P<h>\d{2})'(?P<m>\d{2})'?$")


def _parse_pdf_date(date_str: str) -> datetime | None:
    """Parse a PDF date string like ``D:20230115103000+05'30'`` into a datetime.

    The PDF spec (ISO 32000) defines the format as::

        D:YYYYMMDDHHmmSSOHH'mm'

    where ``O`` is ``+``, ``-``, or ``Z``.
    """
    if not date_str:
        return None

    match = _PDF_DATE_RE.match(date_str.strip())
    if not match:
        return None

    try:
        year = int(match.group("Y"))
        month = int(match.group("m") or 1)
        day = int(match.group("d") or 1)
        hour = int(match.group("H") or 0)
        minute = int(match.group("M") or 0)
        second = int(match.group("S") or 0)
    except (ValueError, TypeError):
        return None

    tz_str = match.group("tz")
    tzinfo = timezone.utc
    if tz_str and tz_str != "Z":
        tz_match = _TZ_OFFSET_RE.match(tz_str)
        if tz_match:
            sign = 1 if tz_match.group("sign") == "+" else -1
            offset = timedelta(
                hours=int(tz_match.group("h")),
                minutes=int(tz_match.group("m")),
            )
            tzinfo = timezone(sign * offset)

    try:
        return datetime(year, month, day, hour, minute, second, tzinfo=tzinfo)
    except ValueError:
        return None


def _extract_doc_metadata(file: File, doc: "pymupdf.Document") -> PyMuPDFDocumentMetadata:
    """Extract cleaned metadata from a PyMuPDF Document."""
    raw: dict[str, str | None] = doc.metadata or {}
    kwargs: dict[str, Any] = {"filename": file.name, "filepath": file.path}

    for key in ("title", "author", "subject", "keywords", "creator", "producer"):
        value = raw.get(key)
        if value:
            kwargs[key] = value

    for key in ("creationDate", "modDate"):
        value = raw.get(key)
        if value:
            parsed = _parse_pdf_date(value)
            kwargs[key] = parsed.isoformat() if parsed else value

    kwargs["total_pages"] = doc.page_count

    return PyMuPDFDocumentMetadata(**kwargs)


class PyMuPDFExtractor(DocumentExtractor):
    """Extracts text and metadata from documents using PyMuPDF.

    This extractor performs local, in-process text extraction using the
    embedded text layer of the document. It does not perform OCR and will
    not extract text from scanned or image-only documents — use
    :class:`~mistralai.search.toolkit.ingestion.extractors.mistral_ocr.MistralOCRExtractor`
    for those cases.

    For formats requiring PyMuPDF Pro (DOCX, PPTX, DOC, PPT, HWP, HWPX),
    a valid license key must be provided.
    """

    # MIME types that require PyMuPDF Pro to be unlocked.
    PRO_ONLY_MIMETYPES: frozenset[str] = frozenset(
        {
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "application/msword",
            "application/vnd.ms-powerpoint",
            "application/x-hwp",
            "application/haansofthwp",
            "application/vnd.hancom.hwpx",
            "application/hwp+zip",
        }
    )

    def __init__(
        self,
        *,
        pymupdf_pro_license_key: str | None = None,
        content_type: str | None = None,
        extract_tables: bool = False,
    ) -> None:
        """
        Args:
            extract_tables: render detected tables as markdown instead of letting
                ``get_text`` flatten them into orphaned cells. Costs a table-detection pass per
                page -- roughly 30x the plain-text extraction on a dense filing, though still
                local and still far below an OCR call. Off by default: it changes the text every
                existing caller gets out of a table, and the cost is not worth paying for a
                corpus without them.
        """
        super().__init__()
        try:
            import pymupdf  # noqa: F401
        except ImportError:
            raise ImportError(
                "PyMuPDF is required for PyMuPDFExtractor. "
                "Install it with: uv add 'mistralai-search-toolkit[extractor-pymupdf]'"
            ) from None
        if pymupdf_pro_license_key:
            ensure_initialized(pymupdf_pro_license_key)
        self._content_type = content_type
        self._extract_tables = extract_tables

    @property
    def pro_enabled(self) -> bool:
        """Whether PyMuPDF Pro has been unlocked."""
        return is_initialized()

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> PyMuPDFDocument:
        """Extract text and metadata from a file.

        The PyMuPDF filetype hint comes from the constructor's ``content_type``, else from the file's
        ``MIMETYPE_METADATA_KEY`` metadata, so one instance can serve many file types.
        """
        content_type: str | None = self._content_type or file.metadata.get(MIMETYPE_METADATA_KEY)
        filetype = ALL_CANONICAL_EXTENSION_BY_MIMETYPE.get(content_type, "") if content_type else None

        import pymupdf

        source_id = file.source_id
        doc = pymupdf.open(stream=file.raw, filetype=filetype)
        try:
            chunks: list[PagedDocumentChunk] = []
            text_parts: list[str] = []
            offset = 0

            for i, pdf_page in enumerate(doc.pages()):
                raw_text = _page_text_with_tables(pdf_page) if self._extract_tables else pdf_page.get_text("text")
                page_text = sanitize_text(raw_text.strip())
                page_number = i + 1
                if page_text:
                    start_offset = offset
                    end_offset = offset + len(page_text)
                    text_parts.append(page_text)
                    chunks.append(
                        PagedDocumentChunk(
                            source_id=source_id,
                            locator=compute_page_locator(page_number, start_offset, end_offset),
                            start_offset=start_offset,
                            end_offset=end_offset,
                            parent_ref=compute_id(source_id),
                            content=page_text,
                            metadata=PagedDocumentChunkMetadata(page_number=page_number),
                        )
                    )
                    offset = next_page_start(end_offset)

            content = join_pages(text_parts)
            metadata = _extract_doc_metadata(file, doc)
        finally:
            doc.close()

        return PyMuPDFDocument(
            source_id=source_id,
            content=content,
            chunks=chunks,
            metadata=metadata,
        )
