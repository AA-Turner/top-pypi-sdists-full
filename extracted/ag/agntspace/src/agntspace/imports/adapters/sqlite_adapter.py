"""SQLite source adapter — one table per user table (stdlib sqlite3, read-only).

Opens the DB in read-only URI mode so an external file is never mutated.
Skips the internal ``sqlite_*`` catalog tables.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from agntspace.imports.adapters.base import RawDataset, build_table

__all__ = ["read_sqlite"]


def read_sqlite(path: str, *, extracted_at: str = "", table: str | None = None) -> RawDataset:
    uri = f"file:{Path(path).as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    tables = []
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        names = [r[0] for r in cur.fetchall()]
        for tname in names:
            if table and tname != table:
                continue
            cur.execute(f'SELECT * FROM "{tname}"')  # noqa: S608 — name from sqlite_master, not user input
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = [dict(zip(cols, r, strict=False)) for r in cur.fetchall()]
            tables.append(build_table(tname, rows, column_order=cols))
    finally:
        conn.close()
    return RawDataset(source_type="sqlite", source_path=str(Path(path)),
                      extracted_at=extracted_at, tables=tables)
