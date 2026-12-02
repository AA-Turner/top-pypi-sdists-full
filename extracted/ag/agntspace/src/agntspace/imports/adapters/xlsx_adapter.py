"""Excel (.xlsx) source adapter — one table per sheet (openpyxl, optional dep).

First non-empty row is treated as the header. Reads computed VALUES only
(``data_only=True``); formula text and VBA are intentionally ignored.
"""

from __future__ import annotations

from pathlib import Path

from agntspace.imports.adapters.base import RawDataset, RawTable, build_table

__all__ = ["read_xlsx", "XlsxUnavailableError"]


class XlsxUnavailableError(RuntimeError):
    """openpyxl is not installed."""


def read_xlsx(path: str, *, extracted_at: str = "", table: str | None = None) -> RawDataset:
    try:
        import openpyxl  # noqa: PLC0415 — optional `documents` extra
    except ImportError as exc:  # pragma: no cover - dep-dependent
        raise XlsxUnavailableError(
            "openpyxl is not installed — required to read .xlsx files. "
            "Install with `pip install 'agntspace[documents]'`."
        ) from exc

    wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    tables: list[RawTable] = []
    try:
        for ws in wb.worksheets:
            if table and ws.title != table:
                continue
            row_iter = ws.iter_rows(values_only=True)
            header: list[str] = []
            for raw_row in row_iter:
                if any(c is not None and str(c).strip() != "" for c in raw_row):
                    header = [str(c).strip() if c is not None else f"col_{i+1}"
                              for i, c in enumerate(raw_row)]
                    break
            if not header:
                tables.append(RawTable(name=ws.title))
                continue
            rows: list[dict] = []
            for raw_row in row_iter:
                if not any(c is not None and str(c).strip() != "" for c in raw_row):
                    continue
                rows.append({header[i]: raw_row[i] if i < len(raw_row) else None
                             for i in range(len(header))})
            tables.append(build_table(ws.title, rows, column_order=header))
    finally:
        wb.close()
    return RawDataset(source_type="xlsx", source_path=str(Path(path)),
                      extracted_at=extracted_at, tables=tables)
