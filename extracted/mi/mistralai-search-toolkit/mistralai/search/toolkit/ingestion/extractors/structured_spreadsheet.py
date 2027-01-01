"""Structured spreadsheet extraction: one markdown table per sheet, with cell-level metadata.

Unlike ``SpreadsheetExtractor`` (CSV text per sheet), this extractor keeps the structure of
each sheet: sheet chunk content is a markdown table of rendered values, while raw formulas,
cross-cell references, emphasis (fill/bold/borders), merged ranges and column types are
carried in chunk metadata. A workbook outline chunk (``ChunkType.SUMMARY``) is prepended
by default, and one sheet chunk is produced per non-empty sheet.
"""

import math
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from io import BytesIO
from typing import Any, Final, override

from pydantic import Field

from mistralai.search.toolkit.common.bytes import BlobLike, blob_to_bytes
from mistralai.search.toolkit.common.text import sanitize_text
from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import (
    ChunkType,
    Document,
    DocumentFileMetadata,
    ExtractorType,
    PagedDocumentChunk,
    PagedDocumentChunkMetadata,
    compute_id,
    compute_page_locator,
)
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import UnparseableDocumentError, UnsupportedContentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor, join_pages, next_page_start
from mistralai.search.toolkit.ingestion.extractors.mimetypes import DEFAULT_MIME_REGISTRY, XLSX_MIMETYPES
from mistralai.search.toolkit.ingestion.extractors.spreadsheet import _column_letter
from mistralai.search.toolkit.ingestion.models import MIMETYPE_METADATA_KEY

# Spreadsheet format bounds (Excel-compatible): no real sheet exceeds these, so a
# larger repeat or span claim is a crafted file, not data.
_MAX_SHEET_ROWS: Final[int] = 1_048_576
_MAX_SHEET_COLUMNS: Final[int] = 16_384
# Materialization budget per sheet: repeats are clamped per axis, but one content cell
# repeated over both axes would still expand to ~1e10 entries. Storing stops at this
# many cells per sheet; positions keep advancing, so stored cells stay absolute.
_MAX_MATERIALIZED_CELLS: Final[int] = 1_000_000


class StructuredSpreadsheetChunkMetadata(PagedDocumentChunkMetadata):
    sheet_name: str
    visible: bool = True
    columns: list[str] = Field(default_factory=list)
    column_types: list[str] = Field(default_factory=list)
    row_count: int = 0
    formulas: dict[str, str] = Field(default_factory=dict)
    references: list[str] = Field(default_factory=list)
    emphasis: dict[str, Any] = Field(default_factory=dict)
    merged_ranges: list[str] = Field(default_factory=list)
    formulas_available: bool = True
    styles_available: bool = True


class StructuredSpreadsheetDocumentMetadata(DocumentFileMetadata):
    extractor_type: ExtractorType = "structured_spreadsheet"
    total_pages: int
    sheet_names: list[str] = Field(default_factory=list)
    sheet_dependencies: dict[str, list[str]] = Field(default_factory=dict)


class StructuredSpreadsheetDocument(Document):
    metadata: StructuredSpreadsheetDocumentMetadata
    chunks: Sequence[PagedDocumentChunk]


@dataclass(slots=True)
class StructuredSpreadsheetOptions:
    """Configuration for structured spreadsheet extraction."""

    row_limit: int | None = None
    col_limit: int | None = None
    include_sheet_name: bool = True
    first_row_is_header: bool = True
    include_outline: bool = True
    max_cells: int = _MAX_MATERIALIZED_CELLS


@dataclass(slots=True)
class CellData:
    """One cell: its value plus the formula and emphasis flags read alongside it."""

    value: Any
    formula: str | None = None
    fill_color: str | None = None
    bold: bool = False
    bordered: bool = False

    @property
    def has_content(self) -> bool:
        """Whether the cell carries anything worth extracting: a value, a formula, or styling."""
        return (
            self.value is not None
            or self.formula is not None
            or self.fill_color is not None
            or self.bold
            or self.bordered
        )


@dataclass(slots=True)
class SheetData:
    """One worksheet, with cells keyed by absolute zero-based (row, column) position."""

    name: str
    visible: bool
    cells: dict[tuple[int, int], CellData]
    merged_ranges: list[tuple[int, int, int, int]] = field(default_factory=list)
    formulas_available: bool = True
    styles_available: bool = True
    truncated: bool = False  # cell materialization stopped at the budget


@dataclass(slots=True)
class _SheetView:
    """A sheet rendered for output: markdown text plus the metadata describing it."""

    markdown: str
    has_content: bool
    columns: list[str]
    column_types: list[str]
    row_count: int
    formulas: dict[str, str]
    references: list[str]
    emphasis: dict[str, Any]
    merged_ranges: list[str]


_XLS_MIMETYPES: Final[frozenset[str]] = frozenset({"application/vnd.ms-excel"})
_XLSB_MIMETYPES: Final[frozenset[str]] = frozenset({"application/vnd.ms-excel.sheet.binary.macroenabled.12"})
_ODS_MIMETYPES: Final[frozenset[str]] = frozenset(
    {
        "application/vnd.oasis.opendocument.spreadsheet",
        "application/vnd.oasis.opendocument.formula",
    }
)
# XLSX_MIMETYPES also lists the xls, xlsb and ODS mimetypes, so the engine-specific sets
# above have to be checked first.
_XLSX_ONLY_MIMETYPES: Final[frozenset[str]] = (
    frozenset[str](XLSX_MIMETYPES) - _XLS_MIMETYPES - _XLSB_MIMETYPES - _ODS_MIMETYPES
)

# Magic bytes of an OLE2 compound document, the container format of legacy .xls files.
_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"

# Sheet names come in two forms. Both reference patterns below are composed from
# these fragments so the two syntaxes cannot drift apart. A quoted name escapes an
# apostrophe by doubling it ('O''Brien'); a bare name may contain spaces.
_QUOTED_SHEET_NAME = r"(?:[^']|'')+"
_BARE_SHEET_NAME = r"[A-Za-z_][A-Za-z0-9_ ]*"
# A reference: a cell (A1), a cell range (A1:B2), a whole-column range (B:B) or a
# whole-row range (1:1). Anchors ($) are tolerated but stripped before matching.
_CELL_REF = r"\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?|\$?[A-Z]{1,3}:\$?[A-Z]{1,3}|\$?\d+:\$?\d+"
# One endpoint of a 3D sheet span: a quoted or a bare sheet name.
_SHEET_ENDPOINT = "(?:'" + _QUOTED_SHEET_NAME + "'|" + _BARE_SHEET_NAME + ")"
# A 3D sheet span: two endpoints joined by a colon (Jan:Dec, 'Jan 1':'Dec 2').
# Colons are forbidden in sheet names, so a colon unambiguously marks a span.
_SHEET_SPAN = _SHEET_ENDPOINT + ":" + _SHEET_ENDPOINT
# The sheet part of a reference: a quoted name, a 3D span or a bare name, each
# followed by "!". The span alternative comes before the bare name so a 3D ref
# such as Jan:Dec!B2 is not read as a whole-column range on the current sheet.
_SHEET_PART = (
    "(?:'(?P<quoted>" + _QUOTED_SHEET_NAME + r")'!|(?P<span>" + _SHEET_SPAN + r")!|"
    "(?P<sheet>" + _BARE_SHEET_NAME + r")!)?"
)

# Matches "Sheet.A1" and the quoted ODS form "'My Sheet'.A1". The quoted
# alternative comes first so a dot inside a quoted name ('Q1.Report'.A1) is
# not mistaken for the sheet separator.
_SHEET_DOT_RE = re.compile("('" + _QUOTED_SHEET_NAME + "'|" + _BARE_SHEET_NAME + r")'?\.(?=" + _CELL_REF + ")")
# Matches an Excel formula reference: sheet!ref, 'Sheet'!ref, Jan:Dec!ref or a
# bare ref. Case-insensitive because Excel accepts lowercase references.
_CELL_REF_RE = re.compile(_SHEET_PART + "(?P<ref>" + _CELL_REF + ")", re.IGNORECASE)
# Stricter than the parse-side bare form: a sheet name renders unquoted only when
# it needs no quoting at all.
_PLAIN_SHEET_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# A string literal ("..."); its contents must not be scanned for references.
_STRING_LITERAL_RE = re.compile(r'"[^"]*"')
# The xsd:duration subset used by office:time-value: optional sign, optional days, then
# T-separated hours/minutes/seconds. Timesheet durations exceed 24h and may be negative.
_ODS_DURATION_RE = re.compile(r"^(-)?P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$")

_ODS_TABLE_NS = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
_ODS_OFFICE_NS = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
_ODS_STYLE_NS = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
_ODS_FO_NS = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"

_XLSX_MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_XLSX_OFFICE_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_XLSX_WORKSHEET_REL_TYPE = f"{_XLSX_OFFICE_REL_NS}/worksheet"


def _cell_ref(row: int, column: int) -> str:
    """Absolute A1-style reference for a zero-based (row, column) position."""
    return f"{_column_letter(column + 1)}{row + 1}"


def _format_value(value: Any) -> str:
    """Render a cell value for markdown content: no ``nan``, no midnight times, no trailing ``.0``."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value):
            return ""
        return str(int(value)) if value.is_integer() else str(value)
    if isinstance(value, datetime):
        if value.time() == time(0, 0):
            return value.date().isoformat()
        return value.isoformat(sep=" ")
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, timedelta):
        # Durations render as [-]H:MM:SS so totals past 24h keep their hours (25:30:00).
        total_micros = (value.days * 86400 + value.seconds) * 1_000_000 + value.microseconds
        sign = "-" if total_micros < 0 else ""
        hours, remainder = divmod(abs(total_micros), 3_600_000_000)
        minutes, remainder = divmod(remainder, 60_000_000)
        seconds, micros = divmod(remainder, 1_000_000)
        text = f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{text}.{micros:06d}" if micros else text
    return str(value)


def _escape_markdown_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")


def _value_kind(value: Any) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, datetime):
        return "datetime"
    if isinstance(value, date):
        return "date"
    if isinstance(value, (time, timedelta)):
        return "duration"
    return "string"


def _infer_column_type(values: list[Any]) -> str:
    if not values:
        return "empty"
    kinds = {_value_kind(value) for value in values}
    if len(kinds) == 1:
        return kinds.pop()
    if kinds <= {"integer", "number"}:
        return "number"
    return "mixed"


def _unescape_sheet_name(quoted: str) -> str:
    """Unescape a quoted sheet name: Excel doubles apostrophes inside quotes."""
    return quoted.replace("''", "'")


def _sheet_endpoint_name(endpoint: str) -> str:
    """Reduce a 3D span endpoint to the plain sheet name: strip quotes, unescape."""
    if endpoint.startswith("'"):
        return _unescape_sheet_name(endpoint[1:-1])
    return endpoint


def _parse_references(formula: str, current_sheet: str) -> list[tuple[str, str]]:
    """Extract ``(sheet, cell-or-range)`` references from a formula string.

    Best-effort and heuristic: ODS ``of:=`` prefixes and ``[.A1]``-style brackets are
    normalized, string literals are blanked out, sheet-qualified references keep their
    sheet (with doubled apostrophes unescaped), 3D sheet spans (``Jan:Dec!B2``) are
    recorded as ``Jan:Dec``, and bare references resolve to the current sheet.
    Matching is case-insensitive. Function names (``LOG10(``) and longer identifiers
    are skipped.
    """
    text = formula
    if text.startswith("of:="):
        text = text[len("of:=") :]
    elif text.startswith("="):
        text = text[1:]
    # Blank out string literals so quoted text is not mistaken for references.
    text = _STRING_LITERAL_RE.sub(lambda match: " " * (match.end() - match.start()), text)
    text = text.replace("[.", "").replace(":.", ":").replace("[", "").replace("]", "").replace("$", "")
    text = _SHEET_DOT_RE.sub(r"\1!", text)

    references: list[tuple[str, str]] = []
    for match in _CELL_REF_RE.finditer(text):
        start, end = match.span()
        if end < len(text) and text[end] == "(":
            continue  # function name such as LOG10(
        if start > 0 and (text[start - 1].isalnum() or text[start - 1] in "_.$"):
            continue  # part of a longer identifier
        quoted = match.group("quoted")
        span = match.group("span")
        if quoted is not None:
            sheet = _unescape_sheet_name(quoted)
        elif span is not None:
            first, _, last = span.partition(":")
            sheet = f"{_sheet_endpoint_name(first)}:{_sheet_endpoint_name(last)}"
        else:
            sheet = match.group("sheet") or current_sheet
        references.append((sheet, match.group("ref")))
    return references


def _qualify_sheet_name(sheet: str) -> str:
    if _PLAIN_SHEET_NAME_RE.match(sheet):
        return sheet
    return f"'{sheet.replace(chr(39), chr(39) * 2)}'"


def _qualify_reference(sheet: str, ref: str) -> str:
    if ":" in sheet:
        # A 3D sheet span such as Jan:Dec: each endpoint is quoted on its own.
        first, _, last = sheet.partition(":")
        return f"{_qualify_sheet_name(first)}:{_qualify_sheet_name(last)}!{ref}"
    return f"{_qualify_sheet_name(sheet)}!{ref}"


def _hex_color(rgb: str) -> str | None:
    """Normalize a hex RGB string to uppercase, or None when it is not hex."""
    if len(rgb) != 6:
        return None
    try:
        int(rgb, 16)
    except ValueError:
        return None
    return rgb.upper()


def _engine_for_mimetype(mimetype: str) -> str:
    if mimetype in _XLSB_MIMETYPES:
        return "xlsb"
    if mimetype in _XLS_MIMETYPES:
        return "xls"
    if mimetype in _ODS_MIMETYPES:
        return "ods"
    if mimetype in _XLSX_ONLY_MIMETYPES:
        return "xlsx"
    raise UnsupportedContentError(f"Unsupported spreadsheet mimetype: {mimetype!r}")


def _sniff_engine(data: bytes) -> str:
    """Identify the spreadsheet format from magic bytes when no mimetype or extension is known."""
    if data.startswith(_OLE2_MAGIC):
        # OLE2 compound file: legacy .xls (.xlsb is a ZIP container).
        return "xls"
    if data[:2] == b"PK":
        try:
            with zipfile.ZipFile(BytesIO(data)) as archive:
                names = set(archive.namelist())
        except zipfile.BadZipFile as e:
            raise UnsupportedContentError(f"Unrecognized spreadsheet container: {e}") from e
        if "xl/workbook.bin" in names:
            return "xlsb"
        if "xl/workbook.xml" in names:
            return "xlsx"
        if "content.xml" in names:
            return "ods"
    raise UnsupportedContentError("Unrecognized spreadsheet format")


def _select_engine(data: bytes, *, mimetype: str | None, extension: str | None) -> str:
    """Pick the parsing engine: mimetype first, then extension, then magic-byte sniffing."""
    if mimetype or extension:
        resolved_mimetype, _ = DEFAULT_MIME_REGISTRY.resolve(mimetype=mimetype, extension=extension)
        if resolved_mimetype in _XLS_MIMETYPES:
            # The generic Excel mimetype covers both .xls and .xlsx, so it identifies
            # nothing: trust the extension when there is one, else sniff the magic bytes.
            if not extension:
                return _sniff_engine(data)
            resolved_mimetype, _ = DEFAULT_MIME_REGISTRY.resolve(mimetype=None, extension=extension)
        return _engine_for_mimetype(resolved_mimetype)
    return _sniff_engine(data)


def _read_sheets(
    data: bytes,
    *,
    mimetype: str | None = None,
    extension: str | None = None,
    max_cells: int = _MAX_MATERIALIZED_CELLS,
) -> list[SheetData]:
    """Read every sheet of a spreadsheet blob with the engine selected for its format."""
    engine = _select_engine(data, mimetype=mimetype, extension=extension)
    try:
        if engine == "xlsx":
            return _read_xlsx(data, max_cells=max_cells)
        if engine == "ods":
            return _read_ods(data, max_cells=max_cells)
        if engine == "xls":
            return _read_xls(data, max_cells=max_cells)
        return _read_xlsb(data, max_cells=max_cells)
    except UnsupportedContentError:
        raise
    except Exception as e:
        raise UnparseableDocumentError(f"Failed to convert spreadsheet data: {e}") from e


def _store_row(
    cells: dict[tuple[int, int], CellData],
    row_index: int,
    row_cells: list[tuple[int, CellData]],
    max_cells: int,
) -> bool:
    """Store a row's content cells if they all fit in the ``max_cells`` budget.

    Rows are stored whole, so a capped sheet never renders a half row. Returns False
    when the row does not fit: the caller stops reading the sheet and marks it
    truncated, so no later row leaves a gap in the table.
    """
    if len(cells) + len(row_cells) > max_cells:
        return False
    for column_index, cell in row_cells:
        cells[(row_index, column_index)] = cell
    return True


def _extension_from_name(name: str | None) -> str | None:
    if not name:
        return None
    base = name.split("?", 1)[0].split("#", 1)[0].rsplit("/", 1)[-1]
    if "." not in base:
        return None
    return base.rsplit(".", 1)[-1].lower() or None


def _formula_text(value: Any) -> str | None:
    """The raw formula string of a cell value, or None for plain values."""
    if isinstance(value, str):
        return value if value.startswith("=") else None
    text = getattr(value, "text", None)  # openpyxl ArrayFormula
    return text if isinstance(text, str) else None


def _xlsx_emphasis(cell: Any) -> tuple[str | None, bool, bool]:
    """(fill color, bold, bordered) for an openpyxl cell."""
    from openpyxl.styles.colors import COLOR_INDEX

    if cell.fill is None:
        # Read-only mode pads rows with EmptyCell placeholders, which carry no style.
        return None, False, False
    fill_color = None
    fill = cell.fill
    if fill.fill_type == "solid":
        fg = fill.fgColor
        if fg.type == "rgb" and isinstance(fg.rgb, str) and len(fg.rgb) >= 6:
            # "AARRGGBB": Excel ignores the alpha channel for solid fills, and openpyxl
            # prepends a "00" alpha to 6-digit colors, so keep the last 6 digits.
            fill_color = _hex_color(fg.rgb[-6:])
        elif fg.type == "theme":
            fill_color = f"theme:{fg.theme}"
        elif fg.type == "indexed" and isinstance(fg.indexed, int) and 0 <= fg.indexed < len(COLOR_INDEX):
            # Excel stores many solid fills as indexed palette colors; COLOR_INDEX is
            # the same palette the xls path resolves through xlrd's colour_map.
            fill_color = _hex_color(COLOR_INDEX[fg.indexed][-6:])
    bold = bool(cell.font.b)
    border = cell.border
    # A border side can be None (styles.xml may omit the side elements entirely).
    bordered = any(
        side_obj is not None and side_obj.style
        for side_obj in (getattr(border, side, None) for side in ("left", "right", "top", "bottom"))
    )
    return fill_color, bold, bordered


def _xlsx_sheet_paths(archive: zipfile.ZipFile) -> dict[str, str]:
    """Map worksheet names to their XML paths inside the xlsx archive.

    Read-only worksheets do not expose their XML path, so it is resolved through the
    workbook: ``xl/workbook.xml`` maps sheet names to relationship ids, and the workbook
    rels map them to sheet files. Only worksheet relationships are kept; chartsheets
    carry no cell data.
    """
    targets: dict[str, str] = {}
    rels_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for rel in rels_root:
        if rel.get("Type") != _XLSX_WORKSHEET_REL_TYPE:
            continue
        target = rel.get("Target") or ""
        if target.startswith("/"):
            path = target[1:]
        elif target.startswith("xl/"):
            path = target
        else:
            path = f"xl/{target}"
        targets[rel.get("Id") or ""] = path
    paths: dict[str, str] = {}
    workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
    for sheet in workbook_root.iter(f"{{{_XLSX_MAIN_NS}}}sheet"):
        sheet_path = targets.get(sheet.get(f"{{{_XLSX_OFFICE_REL_NS}}}id") or "")
        if sheet_path is not None:
            paths[sheet.get("name") or ""] = sheet_path
    return paths


def _xlsx_merged_ranges(data: bytes) -> dict[str, list[tuple[int, int, int, int]]]:
    """Merged ranges per worksheet name, parsed from the xlsx XML.

    Read-only worksheets do not expose ``merged_cells``, so the ``<mergeCell>`` refs are
    read straight from each sheet's XML. ``iterparse`` streams the XML, so memory stays
    flat even on sheets whose dimension covers a large grid.
    """
    from openpyxl.utils.cell import range_boundaries

    merged_ranges: dict[str, list[tuple[int, int, int, int]]] = {}
    with zipfile.ZipFile(BytesIO(data)) as archive:
        for name, path in _xlsx_sheet_paths(archive).items():
            refs: list[str] = []
            with archive.open(path) as src:
                for _event, elem in ET.iterparse(src, events=("end",)):
                    if elem.tag == f"{{{_XLSX_MAIN_NS}}}mergeCell":
                        ref = elem.get("ref")
                        if ref:
                            refs.append(ref)
                    elem.clear()
            sheet_ranges: list[tuple[int, int, int, int]] = []
            for ref in refs:
                min_col, min_row, max_col, max_row = range_boundaries(ref)
                sheet_ranges.append((min_row - 1, min_col - 1, max_row - 1, max_col - 1))
            merged_ranges[name] = sheet_ranges
    return merged_ranges


def _read_xlsx(data: bytes, *, max_cells: int = _MAX_MATERIALIZED_CELLS) -> list[SheetData]:
    """Read xlsx/xlsm/xltx with openpyxl in read-only mode: one stream for values and
    styles, one for formulas.

    Read-only mode keeps memory flat on sheets whose bounds cover a large grid: a
    formatted column or a single far-away cell would otherwise make ``iter_rows``
    materialize every cell in the grid. Rows and columns are counted from the cells
    themselves (``reset_dimensions``) rather than the declared dimension. At most
    ``max_cells`` cells are stored per sheet.
    """
    import openpyxl

    values_workbook: openpyxl.Workbook | None = None
    formulas_workbook: openpyxl.Workbook | None = None
    try:
        values_workbook = openpyxl.load_workbook(BytesIO(data), data_only=True, read_only=True)
        formulas_workbook = openpyxl.load_workbook(BytesIO(data), data_only=False, read_only=True)
        merged_ranges = _xlsx_merged_ranges(data)
        sheets: list[SheetData] = []
        for worksheet, formula_sheet in zip(values_workbook.worksheets, formulas_workbook.worksheets, strict=True):
            worksheet.reset_dimensions()
            formula_sheet.reset_dimensions()
            cells: dict[tuple[int, int], CellData] = {}
            truncated = False
            value_rows = worksheet.iter_rows(min_row=1, min_col=1)
            formula_rows = formula_sheet.iter_rows(min_row=1, min_col=1)
            for row_index, (row, formula_row) in enumerate(zip(value_rows, formula_rows, strict=True)):
                row_cells: list[tuple[int, CellData]] = []
                for column_index, (cell, formula_cell) in enumerate(zip(row, formula_row, strict=True)):
                    formula = _formula_text(formula_cell.value)
                    fill_color, bold, bordered = _xlsx_emphasis(cell)
                    cell_data = CellData(
                        value=cell.value, formula=formula, fill_color=fill_color, bold=bold, bordered=bordered
                    )
                    if cell_data.has_content:
                        row_cells.append((column_index, cell_data))
                if not _store_row(cells, row_index, row_cells, max_cells):
                    truncated = True
                    break
            sheets.append(
                SheetData(
                    name=worksheet.title,
                    visible=worksheet.sheet_state == "visible",
                    cells=cells,
                    merged_ranges=merged_ranges.get(worksheet.title, []),
                    formulas_available=True,
                    styles_available=True,
                    truncated=truncated,
                )
            )
        return sheets
    finally:
        if values_workbook is not None:
            values_workbook.close()
        if formulas_workbook is not None:
            formulas_workbook.close()


def _ods_int(raw: Any, default: int) -> int:
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def _ods_bounded(value: int, limit: int, position: int) -> int:
    """Clamp an ODS repeat/span attribute so ``position + value`` stays within ``limit``.

    The expansion loops materialize one entry per repeat, so an unbounded attribute
    lets a tiny crafted file hang or exhaust memory during ingestion.
    """
    return max(0, min(value, limit - position))


def _ods_cell_value(cell: Any) -> Any:
    from odf.text import P

    value_type = cell.getAttrNS(_ODS_OFFICE_NS, "value-type")
    if value_type in ("float", "percentage", "currency"):
        raw = cell.getAttrNS(_ODS_OFFICE_NS, "value")
        return float(raw) if raw is not None else None
    if value_type == "boolean":
        return cell.getAttrNS(_ODS_OFFICE_NS, "boolean-value") == "true"
    if value_type == "date":
        raw = cell.getAttrNS(_ODS_OFFICE_NS, "date-value")
        if raw is None:
            return None
        if "T" in raw:
            return datetime.fromisoformat(raw)
        return date.fromisoformat(raw)
    if value_type == "time":
        raw = cell.getAttrNS(_ODS_OFFICE_NS, "time-value")
        if raw is None:
            return None
        match = _ODS_DURATION_RE.match(raw)
        if match is None:
            return None
        sign, days, hours, minutes, seconds = match.groups()
        delta = timedelta(
            days=int(days or 0),
            hours=int(hours or 0),
            minutes=int(minutes or 0),
            seconds=float(seconds or 0),
        )
        return -delta if sign else delta
    if value_type == "string":
        # Cell text lives in text:p paragraphs; reading the raw element text would also
        # pick up the indentation of pretty-printed files.
        text = "\n".join(str(paragraph) for paragraph in cell.getElementsByType(P))
        return text if text else None
    return None


def _ods_style_map(document: Any) -> dict[str, tuple[str | None, bool, bool]]:
    """Map cell-style names to (fill color, bold, bordered), resolved from automatic styles."""
    from odf.style import Style

    styles: dict[str, tuple[str | None, bool, bool]] = {}
    for style in document.getElementsByType(Style):
        if style.getAttrNS(_ODS_STYLE_NS, "family") != "table-cell":
            continue
        name = style.getAttrNS(_ODS_STYLE_NS, "name")
        if not name:
            continue
        fill_color = None
        bold = False
        bordered = False
        for child in style.childNodes:
            qname = getattr(child, "qname", None)
            if qname == (_ODS_STYLE_NS, "table-cell-properties"):
                color = child.getAttrNS(_ODS_FO_NS, "background-color")
                if color and color not in ("none", "transparent"):
                    fill_color = _hex_color(color.lstrip("#"))
                border = child.getAttrNS(_ODS_FO_NS, "border")
                if border and border.split()[0] not in ("none", "hidden"):
                    bordered = True
                for side in ("left", "right", "top", "bottom"):
                    border = child.getAttrNS(_ODS_FO_NS, f"border-{side}")
                    if border and border.split()[0] not in ("none", "hidden"):
                        bordered = True
                        break
            elif qname == (_ODS_STYLE_NS, "text-properties"):
                weight = child.getAttrNS(_ODS_FO_NS, "font-weight")
                if weight in ("bold", "bolder") or (weight is not None and weight.isdigit() and int(weight) >= 600):
                    bold = True
        styles[name] = (fill_color, bold, bordered)
    return styles


def _read_ods(data: bytes, *, max_cells: int = _MAX_MATERIALIZED_CELLS) -> list[SheetData]:
    """Read ODS with odfpy: values, formulas and automatic cell styles in one pass.

    At most ``max_cells`` cells are materialized per sheet.
    """
    from odf.office import Spreadsheet
    from odf.opendocument import load
    from odf.table import Table, TableRow

    document = load(BytesIO(data))
    # `document.spreadsheet` is the body's first child, which is a whitespace text node in
    # pretty-printed files, so the element is located by type instead.
    spreadsheets = document.getElementsByType(Spreadsheet)
    if not spreadsheets:
        raise UnsupportedContentError("Not an OpenDocument spreadsheet")
    style_map = _ods_style_map(document)
    sheets: list[SheetData] = []
    tables = [table for spreadsheet in spreadsheets for table in spreadsheet.getElementsByType(Table)]
    for table in tables:
        cells: dict[tuple[int, int], CellData] = {}
        merged_ranges: list[tuple[int, int, int, int]] = []
        materialized = 0
        truncated = False
        row_index = 0
        for row in table.getElementsByType(TableRow):
            row_repeat = _ods_bounded(
                _ods_int(row.getAttrNS(_ODS_TABLE_NS, "number-rows-repeated"), default=1),
                _MAX_SHEET_ROWS,
                row_index,
            )
            row_cells: list[tuple[int, CellData]] = []
            row_spans: list[tuple[int, int, int, int]] = []
            column_index = 0
            for child in row.childNodes:
                qname = getattr(child, "qname", None)
                if qname == (_ODS_TABLE_NS, "covered-table-cell"):
                    # Covered cells stand for number-columns-repeated empty columns inside
                    # a merge and carry no value of their own.
                    column_index += _ods_bounded(
                        _ods_int(child.getAttrNS(_ODS_TABLE_NS, "number-columns-repeated"), default=1),
                        _MAX_SHEET_COLUMNS,
                        column_index,
                    )
                    continue
                if qname != (_ODS_TABLE_NS, "table-cell"):
                    continue
                column_repeat = _ods_bounded(
                    _ods_int(child.getAttrNS(_ODS_TABLE_NS, "number-columns-repeated"), default=1),
                    _MAX_SHEET_COLUMNS,
                    column_index,
                )
                column_span = max(
                    1,
                    _ods_bounded(
                        _ods_int(child.getAttrNS(_ODS_TABLE_NS, "number-columns-spanned"), default=1),
                        _MAX_SHEET_COLUMNS,
                        column_index,
                    ),
                )
                row_span = max(
                    1,
                    _ods_bounded(
                        _ods_int(child.getAttrNS(_ODS_TABLE_NS, "number-rows-spanned"), default=1),
                        _MAX_SHEET_ROWS,
                        row_index,
                    ),
                )
                value = _ods_cell_value(child)
                formula = child.getAttrNS(_ODS_TABLE_NS, "formula")
                fill_color, bold, bordered = style_map.get(
                    child.getAttrNS(_ODS_TABLE_NS, "style-name") or "", (None, False, False)
                )
                cell = CellData(value=value, formula=formula, fill_color=fill_color, bold=bold, bordered=bordered)
                if cell.has_content:
                    for column_offset in range(column_repeat):
                        row_cells.append((column_index + column_offset, cell))
                if column_span > 1 or row_span > 1:
                    row_spans.append(
                        (row_index, column_index, row_index + row_span - 1, column_index + column_span - 1)
                    )
                # A span describes a merge (recorded above), not extra columns: the merge's
                # covered cells occupy them, so only the repeat count advances the position.
                column_index += column_repeat
            # The budget bounds how many cells one sheet may store: repeats are clamped
            # per axis, but one content cell repeated over both axes still expands to
            # ~1e10 entries. Copies past the budget are not stored; positions keep
            # advancing, so stored cells keep their absolute coordinates.
            stored_copies = 0
            if row_cells:
                stored_copies = min(row_repeat, max(0, (max_cells - materialized) // len(row_cells)))
                for offset in range(stored_copies):
                    for cell_column, cell in row_cells:
                        cells[(row_index + offset, cell_column)] = cell
                materialized += stored_copies * len(row_cells)
                truncated = truncated or stored_copies < row_repeat
            # A merge belongs to the row: every stored copy of the row carries a
            # translated copy of it. Rows without content copy no cells, so they keep
            # the single entry (their repeat count is often huge).
            merge_repeats = stored_copies if row_cells else 1
            for offset in range(merge_repeats):
                for row_start, column_start, row_end, column_end in row_spans:
                    merged_ranges.append((row_start + offset, column_start, row_end + offset, column_end))
            # Empty rows carry no cells; their repeat count (often huge) is skipped.
            row_index += row_repeat
        sheets.append(
            SheetData(
                name=table.getAttrNS(_ODS_TABLE_NS, "name") or "",
                visible=table.getAttrNS(_ODS_TABLE_NS, "visibility") != "collapse",
                cells=cells,
                merged_ranges=merged_ranges,
                formulas_available=True,
                styles_available=True,
                truncated=truncated,
            )
        )
    return sheets


def _xls_value(cell: Any, book: Any, xlrd: Any) -> Any:
    if cell.ctype == xlrd.XL_CELL_TEXT:
        return cell.value
    if cell.ctype == xlrd.XL_CELL_NUMBER:
        number = float(cell.value)
        # xlrd reports every number as a float; keep integers integers.
        return int(number) if number.is_integer() and abs(number) < 1e15 else number
    if cell.ctype == xlrd.XL_CELL_DATE:
        value = xlrd.xldate_as_datetime(cell.value, book.datemode)
        # A time-only serial (< 1) is a clock time, not a date: keep it a time so the
        # table renders 08:30:00 instead of a phantom 1899-12-30 date, like the xlsx path.
        if 0 <= cell.value < 1:
            return value.time()
        return value
    if cell.ctype == xlrd.XL_CELL_BOOLEAN:
        return bool(cell.value)
    if cell.ctype == xlrd.XL_CELL_ERROR:
        return xlrd.biffh.error_text_from_code.get(cell.value, str(cell.value))
    return None


def _xls_emphasis(book: Any, cell: Any) -> tuple[str | None, bool, bool]:
    """(fill color, bold, bordered) for an xlrd cell, resolved through its XF record."""
    xf = book.xf_list[cell.xf_index]
    fill_color = None
    background = xf.background
    if background.fill_pattern:
        rgb = book.colour_map.get(background.pattern_colour_index)
        if rgb is not None:
            fill_color = f"{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
    font = book.font_list[xf.font_index]
    bold = font.weight >= 600
    border = xf.border
    bordered = any(getattr(border, f"{side}_line_style") for side in ("top", "bottom", "left", "right"))
    return fill_color, bold, bordered


def _read_xls(data: bytes, *, max_cells: int = _MAX_MATERIALIZED_CELLS) -> list[SheetData]:
    """Read legacy .xls with xlrd: values and styles (xlrd discards formulas).

    At most ``max_cells`` cells are stored per sheet.
    """
    import xlrd

    book = xlrd.open_workbook(file_contents=data, formatting_info=True)
    sheets: list[SheetData] = []
    for sheet in book.sheets():
        cells: dict[tuple[int, int], CellData] = {}
        truncated = False
        for row_index in range(sheet.nrows):
            row_cells: list[tuple[int, CellData]] = []
            for column_index in range(sheet.ncols):
                cell = sheet.cell(row_index, column_index)
                value = _xls_value(cell, book, xlrd)
                fill_color, bold, bordered = _xls_emphasis(book, cell)
                cell_data = CellData(value=value, fill_color=fill_color, bold=bold, bordered=bordered)
                if cell_data.has_content:
                    row_cells.append((column_index, cell_data))
            if not _store_row(cells, row_index, row_cells, max_cells):
                truncated = True
                break
        # xlrd merged cells are (row_low, row_high_exclusive, column_low, column_high_exclusive).
        merged_ranges = [
            (row_low, column_low, row_high - 1, column_high - 1)
            for row_low, row_high, column_low, column_high in sheet.merged_cells
        ]
        sheets.append(
            SheetData(
                name=sheet.name,
                visible=sheet.visibility == 0,
                cells=cells,
                merged_ranges=merged_ranges,
                formulas_available=False,
                styles_available=True,
                truncated=truncated,
            )
        )
    return sheets


def _calamine_value(value: Any) -> Any:
    # calamine reports every number as a float; keep integers integers.
    if isinstance(value, float) and not math.isnan(value) and value.is_integer() and abs(value) < 1e15:
        return int(value)
    return value


def _read_xlsb(data: bytes, *, max_cells: int = _MAX_MATERIALIZED_CELLS) -> list[SheetData]:
    """Read .xlsb with python-calamine: values only (no formulas, no styles).

    At most ``max_cells`` cells are stored per sheet. The budget bounds stored cells
    only: calamine still builds each sheet's full value grid first.
    """
    from python_calamine import CalamineWorkbook, SheetTypeEnum, SheetVisibleEnum

    workbook = CalamineWorkbook.from_filelike(BytesIO(data))
    sheets: list[SheetData] = []
    for sheet_metadata in workbook.sheets_metadata:
        if sheet_metadata.typ != SheetTypeEnum.WorkSheet:
            continue  # chartsheets carry no cell grid
        worksheet = workbook.get_sheet_by_name(sheet_metadata.name)
        cells: dict[tuple[int, int], CellData] = {}
        truncated = False
        # skip_empty_area=False keeps leading empty rows so positions stay absolute.
        for row_index, row in enumerate(worksheet.to_python(skip_empty_area=False)):
            row_cells = [
                (column_index, CellData(value=_calamine_value(value)))
                for column_index, value in enumerate(row)
                if value is not None and value != ""
            ]
            if not _store_row(cells, row_index, row_cells, max_cells):
                truncated = True
                break
        merged_ranges = [
            (row_start, column_start, row_end, column_end)
            for (row_start, column_start), (row_end, column_end) in (worksheet.merged_cell_ranges or [])
        ]
        sheets.append(
            SheetData(
                name=sheet_metadata.name,
                visible=sheet_metadata.visible == SheetVisibleEnum.Visible,
                cells=cells,
                merged_ranges=merged_ranges,
                formulas_available=False,
                styles_available=False,
                truncated=truncated,
            )
        )
    return sheets


def _empty_sheet_view() -> _SheetView:
    return _SheetView(
        markdown="",
        has_content=False,
        columns=[],
        column_types=[],
        row_count=0,
        formulas={},
        references=[],
        emphasis={},
        merged_ranges=[],
    )


def _header_name(cell: CellData | None, column: int) -> str:
    """Header cell text, falling back to the column letter when the cell is empty."""
    if cell is None or cell.value is None:
        return _column_letter(column + 1)
    return _escape_markdown_cell(_format_value(cell.value)) or _column_letter(column + 1)


def _build_sheet_view(sheet: SheetData, options: StructuredSpreadsheetOptions) -> _SheetView:
    """Render one sheet as a markdown table and collect the metadata describing it.

    The markdown table holds rendered values only; formulas, references, emphasis and
    merged ranges are collected as metadata over the same extracted range (after
    ``col_limit``/``row_limit``), with cell references kept absolute.
    """
    content_positions = [(row, column) for (row, column), cell in sheet.cells.items() if cell.has_content]
    if not content_positions:
        return _empty_sheet_view()

    max_row = max(row for row, _ in content_positions)
    max_column = max(column for _, column in content_positions)
    if options.col_limit is not None:
        max_column = min(max_column, options.col_limit - 1)

    table_cells = {
        (row, column): cell for (row, column), cell in sheet.cells.items() if row <= max_row and column <= max_column
    }

    def cells_in_row(row: int) -> list[CellData | None]:
        return [table_cells.get((row, column)) for column in range(max_column + 1)]

    # Rows with content, derived from the content positions rather than a range scan: ODS
    # files repeat empty rows up to the sheet size, so the last content row can be far away.
    content_rows = sorted({row for row, column in content_positions if column <= max_column})
    if not content_rows:
        return _empty_sheet_view()

    if options.first_row_is_header:
        columns = [_header_name(cell, column) for column, cell in enumerate(cells_in_row(0))]
        data_rows = [row for row in content_rows if row != 0]
    else:
        columns = [_column_letter(column + 1) for column in range(max_column + 1)]
        data_rows = list(content_rows)
    if options.row_limit is not None:
        data_rows = data_rows[: options.row_limit]

    rendered_rows = set(data_rows)
    if options.first_row_is_header:
        rendered_rows.add(0)

    lines: list[str] = []
    if options.include_sheet_name:
        lines.append(f"## Sheet: {_escape_markdown_cell(sheet.name)}")
        lines.append("")
    lines.append("| " + " | ".join(columns) + " |")
    lines.append("| " + " | ".join("---" for _ in columns) + " |")
    for row in data_rows:
        rendered = [
            _escape_markdown_cell(_format_value(cell.value)) if cell is not None else "" for cell in cells_in_row(row)
        ]
        lines.append("| " + " | ".join(rendered) + " |")
    markdown = sanitize_text("\n".join(lines) + "\n")

    formulas: dict[str, str] = {}
    references: set[str] = set()
    for (row, column), cell in sorted(table_cells.items()):
        if row not in rendered_rows or cell.formula is None:
            continue
        ref = _cell_ref(row, column)
        formulas[ref] = cell.formula
        for referenced_sheet, target in _parse_references(cell.formula, sheet.name):
            references.add(_qualify_reference(referenced_sheet, target))

    emphasis: dict[str, Any] = {}
    if sheet.styles_available:
        fill: dict[str, list[str]] = {}
        bold: list[str] = []
        bordered: list[str] = []
        for (row, column), cell in sorted(table_cells.items()):
            if row not in rendered_rows:
                continue
            ref = _cell_ref(row, column)
            if cell.fill_color is not None:
                fill.setdefault(cell.fill_color, []).append(ref)
            if cell.bold:
                bold.append(ref)
            if cell.bordered:
                bordered.append(ref)
        if fill:
            emphasis["fill"] = fill
        if bold:
            emphasis["bold"] = bold
        if bordered:
            emphasis["bordered"] = bordered

    # Merges follow the rendered rows, like formulas and emphasis: a merge beyond
    # row_limit describes rows the chunk does not render.
    merged_ranges = sorted(
        f"{_cell_ref(row_start, column_start)}:{_cell_ref(row_end, column_end)}"
        for row_start, column_start, row_end, column_end in sheet.merged_ranges
        if row_start in rendered_rows and column_start <= max_column
    )

    column_types: list[str] = []
    for column in range(max_column + 1):
        values: list[Any] = []
        for row in data_rows:
            data_cell = table_cells.get((row, column))
            if data_cell is not None and data_cell.value is not None:
                values.append(data_cell.value)
        column_types.append(_infer_column_type(values))

    return _SheetView(
        markdown=markdown,
        has_content=True,
        columns=columns,
        column_types=column_types,
        row_count=len(data_rows),
        formulas=formulas,
        references=sorted(references),
        emphasis=emphasis,
        merged_ranges=merged_ranges,
    )


def _expand_sheet_span(span: str, sheet_names: list[str]) -> list[str]:
    """Expand a 3D sheet span (Jan:Dec) to the sheets between its endpoints.

    Falls back to the raw span when an endpoint is not in the workbook.
    """
    first, _, last = span.partition(":")
    if first not in sheet_names or last not in sheet_names:
        return [span]
    start, end = sorted((sheet_names.index(first), sheet_names.index(last)))
    return sheet_names[start : end + 1]


def _sheet_formula_summary(sheet: SheetData, sheets: Sequence[SheetData]) -> tuple[int, set[str]]:
    """Count a sheet's formulas and collect the other sheets they reference, over all cells.

    A 3D span (``Jan:Dec``) expands to the sheets between its endpoints, in workbook order,
    without the sheet itself when it lies inside the span.
    """
    sheet_names = [item.name for item in sheets]
    formula_count = 0
    referenced_sheets: set[str] = set()
    for cell in sheet.cells.values():
        if cell.formula is None:
            continue
        formula_count += 1
        for referenced_sheet, _target in _parse_references(cell.formula, sheet.name):
            if referenced_sheet == sheet.name:
                continue
            if ":" in referenced_sheet:
                referenced_sheets.update(
                    name for name in _expand_sheet_span(referenced_sheet, sheet_names) if name != sheet.name
                )
            else:
                referenced_sheets.add(referenced_sheet)
    return formula_count, referenced_sheets


def _build_outline(sheets: Sequence[SheetData], options: StructuredSpreadsheetOptions) -> str:
    """Render the workbook outline: one line per sheet, computed over each full sheet.

    The outline is independent of ``row_limit``/``col_limit``, so it still describes
    sheets whose sheet chunk was truncated.
    """
    lines = ["## Workbook outline", ""]
    for sheet in sheets:
        visibility = "hidden" if not sheet.visible else "visible"
        name = _escape_markdown_cell(sheet.name)
        content_positions = [(row, column) for (row, column), cell in sheet.cells.items() if cell.has_content]
        if not content_positions:
            # A truncated sheet may hold content that the cell budget dropped entirely:
            # report the cap instead of "empty" so the outline does not claim the sheet
            # has no data.
            if sheet.truncated:
                lines.append(f"- {name} ({visibility}): stored cells capped at {options.max_cells}")
            else:
                lines.append(f"- {name} ({visibility}): empty")
            continue
        max_column = max(column for _, column in content_positions)
        content_rows = {row for row, _ in content_positions}
        if options.first_row_is_header:
            columns = [_header_name(sheet.cells.get((0, column)), column) for column in range(max_column + 1)]
            row_count = len(content_rows - {0})
        else:
            columns = [_column_letter(column + 1) for column in range(max_column + 1)]
            row_count = len(content_rows)
        line = f"- {name} ({visibility}): columns [{', '.join(columns)}]; rows {row_count}"
        if sheet.formulas_available:
            formula_count, referenced_sheets = _sheet_formula_summary(sheet, sheets)
            line += f"; formulas {formula_count}"
            if referenced_sheets:
                line += f"; references [{', '.join(sorted(referenced_sheets))}]"
        if sheet.truncated:
            line += f"; stored cells capped at {options.max_cells}"
        lines.append(line)
    return sanitize_text("\n".join(lines) + "\n")


class StructuredSpreadsheetExtractor(DocumentExtractor):
    """Extractor for spreadsheet documents (XLSX/XLSM/XLTX/XLS/XLSB/ODS), one markdown table per sheet.

    Sheet chunk content holds rendered cell values only; raw formulas, cross-cell references,
    emphasis (fill/bold/borders), merged ranges and column types are carried in chunk
    metadata. A workbook outline chunk (``ChunkType.SUMMARY``) is prepended by default
    (``include_outline``), and one sheet chunk is produced per non-empty sheet.
    """

    def __init__(
        self,
        row_limit: int | None = None,
        col_limit: int | None = None,
        include_sheet_name: bool = True,
        first_row_is_header: bool = True,
        include_outline: bool = True,
        max_cells: int = _MAX_MATERIALIZED_CELLS,
        *,
        populate_content: bool = True,
    ) -> None:
        try:
            import odf  # noqa: F401  (the odfpy distribution)
            import openpyxl  # noqa: F401
            import python_calamine  # noqa: F401
            import xlrd  # noqa: F401
        except ImportError:
            raise ImportError(
                "odfpy, openpyxl, python-calamine and xlrd are required for StructuredSpreadsheetExtractor. "
                "Install them with: uv add mistralai-search-toolkit[extractor-spreadsheet]"
            ) from None
        if max_cells < 1:
            raise ValueError("max_cells must be at least 1")
        super().__init__()
        self._options = StructuredSpreadsheetOptions(
            row_limit=row_limit,
            col_limit=col_limit,
            include_sheet_name=include_sheet_name,
            first_row_is_header=first_row_is_header,
            include_outline=include_outline,
            max_cells=max_cells,
        )
        self._populate_content = populate_content

    def _resolve_options(
        self,
        *,
        options: StructuredSpreadsheetOptions | None = None,
    ) -> StructuredSpreadsheetOptions:
        return options or self._options

    def iter_markdown_pages(
        self,
        blob: BlobLike,
        *,
        options: StructuredSpreadsheetOptions | None = None,
        mimetype: str | None = None,
    ) -> Iterator[str]:
        """Yield one markdown table per non-empty sheet in the spreadsheet blob."""
        effective_options = self._resolve_options(options=options)
        data = blob_to_bytes(blob)
        for sheet in _read_sheets(data, mimetype=mimetype, max_cells=effective_options.max_cells):
            view = _build_sheet_view(sheet, effective_options)
            if view.has_content:
                yield view.markdown

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> StructuredSpreadsheetDocument:
        resolved_mimetype = file.metadata.get(MIMETYPE_METADATA_KEY)
        extension = _extension_from_name(file.path) or _extension_from_name(file.name)
        data = blob_to_bytes(file.raw)
        source_id = file.source_id

        chunks: list[PagedDocumentChunk] = []
        sheet_names: list[str] = []
        sheet_dependencies: dict[str, list[str]] = {}
        offset = 0
        page_number = 0
        sheets = _read_sheets(data, mimetype=resolved_mimetype, extension=extension, max_cells=self._options.max_cells)
        if self._options.include_outline and sheets:
            page_number += 1
            outline = _build_outline(sheets, self._options)
            end_offset = len(outline)
            chunks.append(
                PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(page_number, 0, end_offset, ChunkType.SUMMARY),
                    start_offset=0,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=outline,
                    chunk_type=ChunkType.SUMMARY,
                    metadata=PagedDocumentChunkMetadata(page_number=page_number),
                )
            )
            offset = next_page_start(end_offset)
        for sheet in sheets:
            sheet_names.append(sheet.name)
            view = _build_sheet_view(sheet, self._options)
            if not view.has_content:
                continue
            page_number += 1
            start_offset = offset
            end_offset = offset + len(view.markdown)
            chunks.append(
                PagedDocumentChunk(
                    source_id=source_id,
                    locator=compute_page_locator(page_number, start_offset, end_offset),
                    start_offset=start_offset,
                    end_offset=end_offset,
                    parent_ref=compute_id(source_id),
                    content=view.markdown,
                    metadata=StructuredSpreadsheetChunkMetadata(
                        page_number=page_number,
                        sheet_name=sheet.name,
                        visible=sheet.visible,
                        columns=view.columns,
                        column_types=view.column_types,
                        row_count=view.row_count,
                        formulas=view.formulas,
                        references=view.references,
                        emphasis=view.emphasis,
                        merged_ranges=view.merged_ranges,
                        formulas_available=sheet.formulas_available,
                        styles_available=sheet.styles_available,
                    ),
                )
            )
            if sheet.formulas_available:
                _, referenced = _sheet_formula_summary(sheet, sheets)
                if referenced:
                    sheet_dependencies[sheet.name] = sorted(referenced)
            offset = next_page_start(end_offset)

        full_content = join_pages(chunk.content for chunk in chunks) if self._populate_content else ""

        return StructuredSpreadsheetDocument(
            source_id=source_id,
            content=full_content,
            chunks=chunks,
            metadata=StructuredSpreadsheetDocumentMetadata(
                filename=file.name,
                filepath=file.path,
                total_pages=len(chunks),
                sheet_names=sheet_names,
                sheet_dependencies=sheet_dependencies,
            ),
        )


__all__ = ["StructuredSpreadsheetExtractor", "StructuredSpreadsheetOptions"]
