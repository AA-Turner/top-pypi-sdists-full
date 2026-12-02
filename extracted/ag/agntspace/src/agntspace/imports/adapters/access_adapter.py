"""Microsoft Access (.accdb/.mdb) source adapter — Windows-only (pyodbc + ACE).

Enumerates every user table via the ODBC catalog (skipping the internal
``MSys*`` tables) and ``SELECT *`` each. Guarded import so the package loads
on macOS/Linux/CI where pyodbc + the ACE driver aren't present.
"""

from __future__ import annotations

from pathlib import Path

from agntspace.imports.adapters.base import RawDataset, build_table

__all__ = ["read_access", "AccessUnavailableError"]

_DRIVER = "Microsoft Access Driver (*.mdb, *.accdb)"


class AccessUnavailableError(RuntimeError):
    """pyodbc or the ACE ODBC driver is not available."""


def _connect(db_path: str):
    try:
        import pyodbc  # noqa: PLC0415 — optional Windows-only `imports` extra
    except ImportError as exc:  # pragma: no cover - platform-dependent
        raise AccessUnavailableError(
            "pyodbc is not installed — required to read .accdb files. "
            "Install with `pip install 'agntspace[imports]'` (Windows + the "
            "Microsoft Access Database Engine / ACE ODBC driver)."
        ) from exc
    if not any("Access" in d and "accdb" in d for d in pyodbc.drivers()):  # pragma: no cover
        raise AccessUnavailableError(
            f"No '{_DRIVER}' ODBC driver found. Install the Microsoft Access "
            "Database Engine Redistributable."
        )
    return pyodbc.connect(f"Driver={{{_DRIVER}}};Dbq={db_path};", readonly=True)


def read_access(path: str, *, extracted_at: str = "", table: str | None = None) -> RawDataset:
    conn = _connect(path)
    tables = []
    try:
        cur = conn.cursor()
        names = [
            row.table_name for row in cur.tables(tableType="TABLE")
            if not str(row.table_name).startswith("MSys")
        ]
        for tname in names:
            if table and tname != table:
                continue
            cur.execute(f"SELECT * FROM [{tname}]")
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = [dict(zip(cols, row, strict=False)) for row in cur.fetchall()]
            tables.append(build_table(tname, rows, column_order=cols))
    finally:
        conn.close()
    return RawDataset(source_type="access", source_path=str(Path(path)),
                      extracted_at=extracted_at, tables=tables)
