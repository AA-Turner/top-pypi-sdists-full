"""Source adapters — file → generic ``RawDataset``.

One dispatch point (:func:`load_source`) over the four supported source types.
Each adapter is independently importable; the heavy/optional deps (openpyxl,
pyodbc) are imported lazily inside their adapter so this package loads anywhere.
"""

from __future__ import annotations

from agntspace.imports.adapters.base import (
    Column,
    RawDataset,
    RawTable,
    build_table,
    infer_column_type,
    json_safe,
)

__all__ = [
    "Column",
    "RawDataset",
    "RawTable",
    "SUPPORTED_SOURCES",
    "build_table",
    "infer_column_type",
    "json_safe",
    "load_source",
]

# source type → file extensions (for UI hints + validation)
SUPPORTED_SOURCES: dict[str, tuple[str, ...]] = {
    "csv": (".csv", ".tsv"),
    "xlsx": (".xlsx", ".xlsm"),
    "sqlite": (".sqlite", ".db", ".sqlite3"),
    "access": (".accdb", ".mdb"),
}


def load_source(
    source_type: str, path: str, *, extracted_at: str = "", table: str | None = None
) -> RawDataset:
    """Read a source file into a RawDataset. Raises ValueError on unknown type."""
    st = (source_type or "").strip().lower()
    if st == "csv":
        from agntspace.imports.adapters.csv_adapter import read_csv
        return read_csv(path, extracted_at=extracted_at, table=table)
    if st == "xlsx":
        from agntspace.imports.adapters.xlsx_adapter import read_xlsx
        return read_xlsx(path, extracted_at=extracted_at, table=table)
    if st == "sqlite":
        from agntspace.imports.adapters.sqlite_adapter import read_sqlite
        return read_sqlite(path, extracted_at=extracted_at, table=table)
    if st == "access":
        from agntspace.imports.adapters.access_adapter import read_access
        return read_access(path, extracted_at=extracted_at, table=table)
    raise ValueError(
        f"unknown source type {source_type!r} — supported: {', '.join(SUPPORTED_SOURCES)}"
    )
