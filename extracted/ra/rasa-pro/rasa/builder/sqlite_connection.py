"""Connections to the Copilot history database that its stores share."""

import sqlite3
from contextlib import contextmanager
from typing import Generator

BUSY_TIMEOUT_MS = 5000


@contextmanager
def open_sqlite_connection(db_path: str) -> Generator[sqlite3.Connection, None, None]:
    """Open a connection with WAL mode and the conservative shared pragmas.

    Several stores write to the same database file, so every connection opts
    into WAL mode, ``synchronous=NORMAL`` and a ``busy_timeout`` to keep
    concurrent writers from colliding. ``journal_mode`` is a persistent
    database-level setting; ``synchronous`` and ``busy_timeout`` are
    per-connection and so are re-applied each time.

    Args:
        db_path: Path to the SQLite database file.

    Yields:
        The open connection, closed when the block exits.
    """
    conn = sqlite3.connect(db_path, timeout=BUSY_TIMEOUT_MS / 1000)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        yield conn
    finally:
        conn.close()
