"""CSV source adapter — one table named after the file stem (stdlib only)."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from agntspace.imports.adapters.base import RawDataset, build_table

__all__ = ["read_csv"]


def read_csv(path: str, *, extracted_at: str = "", table: str | None = None) -> RawDataset:
    p = Path(path)
    raw = p.read_text(encoding="utf-8-sig", errors="replace")
    # Sniff the delimiter; fall back to comma.
    try:
        dialect = csv.Sniffer().sniff(raw[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(raw), dialect=dialect)
    headers = list(reader.fieldnames or [])
    rows = [{k: (v if v is not None else "") for k, v in row.items() if k is not None}
            for row in reader]
    name = table or p.stem or "data"
    return RawDataset(
        source_type="csv", source_path=str(p), extracted_at=extracted_at,
        tables=[build_table(name, rows, column_order=headers)],
    )
