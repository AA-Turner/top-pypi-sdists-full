"""Synchronous dual-write sink for journal.db (SQL-primary storage Phase 4, slice 4.2).

The boot backfill (``infra/journal_db.py``) materializes the journal + memory
markdown into journal.db once at startup. Slice 4.2 keeps journal.db CURRENT
during the session: every journal/memory write (full ``write`` OR ``append`` —
journal entries are mutated heavily via append) TARGETED-mirrors the affected row
here, so a later read-flip (slice 4.3) reads live data.

THE CHOKE POINT: a single ``_journal_mirror_hook`` on ``VaultWriter`` fires after
EVERY ``write()`` AND ``append()``. The hook re-parses the just-written file via
``parse_journal_file`` (the same parser the boot backfill uses) and upserts the
one row. ``classify_journal_path`` self-guards — a non-journal/memory path (wiki,
index, library, settings, …) returns ``None`` BEFORE any file read, so firing on
unrelated writes is a cheap string-only no-op. One source of truth for "what a
file becomes" (the parser) shared by backfill + dual-write, so they never drift.

Why fire on append too (unlike the article sink, which is write-only): wiki
articles are full-file writes, but the journal service mutates a day's entry with
``append`` (``append_to_user`` / ``append_mood`` / …). A write-only hook would
miss every timestamped journal line. After an append the file on disk holds the
full new content, so a re-parse is faithful.

Why a SYNC sqlite3 connection (connect-per-call, WAL): the journal/memory write
paths are sync. A fresh connection per call avoids thread-affinity issues. Shares
the schema DDL + ``insert_sql`` + ``row_tuple`` with ``infra/journal_db.py`` (one
source of truth for the table shape).

Fail-soft: every method swallows errors (rolls back, logs) and returns falsey.
journal.db is a projection — a momentarily stale row is recovered by the next
edit or the next boot backfill, and nothing reads it during the soak. A brief
boot-window race (a dual-write racing the background TRUNCATE-then-load backfill)
self-heals the same way (same class as the articles.db + graph dual-write soaks).
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from agntspace.infra.journal_db import (
    _COLUMNS,
    SCHEMA_DDL,
    insert_sql,
    parse_journal_file,
    row_tuple,
)

if TYPE_CHECKING:
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)


class SqliteJournalSink:
    """Sync targeted dual-write sink for journal.db. Connect-per-call, fail-soft."""

    def __init__(self, journal_path: Path) -> None:
        self._path = journal_path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._connect()
        try:
            for stmt in SCHEMA_DDL:
                conn.execute(stmt)
            conn.commit()
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def upsert(self, table: str, row: dict) -> bool:
        """INSERT OR REPLACE one parsed row into ``table``. ``row`` is the
        ``parse_journal_file`` dict shape (every column populated). Keyed by the
        table's natural PK, so a same-date sibling of a different kind/layer is
        untouched. No-op (returns False) for an unknown table or empty row."""
        if table not in _COLUMNS or not isinstance(row, dict):
            return False
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute(insert_sql(table), row_tuple(table, row))
            conn.commit()
            return True
        except Exception:
            _rollback(conn)
            log.debug("journal.db upsert (%s) failed (non-fatal)", table, exc_info=True)
            return False
        finally:
            _close(conn)

    def delete(self, table: str, path: str) -> bool:
        """Remove a row by its logical ``path``. Every data table carries a
        ``path`` column (the file identity), so one uniform delete covers all
        five. Used by explicit file-delete sites (journal/memory files are
        normally append-only / overwritten, so this is rarely hit)."""
        if table not in _COLUMNS or not path:
            return False
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute(f"DELETE FROM {table} WHERE path = ?", (path,))
            conn.commit()
            return True
        except Exception:
            _rollback(conn)
            log.debug("journal.db delete (%s) failed (non-fatal)", table, exc_info=True)
            return False
        finally:
            _close(conn)

    def sync_all(self, tables: dict[str, list[dict]] | None) -> dict:
        """Full TRUNCATE-then-load across all data tables (sync mirror of
        ``backfill_journal_to_sqlite``) for the rare bulk paths. Atomic, fail-soft.
        Returns a per-table loaded count + ``total``."""
        tables = tables or {}
        report: dict[str, int] = {t: 0 for t in _COLUMNS}
        conn: sqlite3.Connection | None = None
        try:
            conn = self._connect()
            conn.execute("BEGIN")
            for table in _COLUMNS:
                conn.execute(f"DELETE FROM {table}")
            for table in _COLUMNS:
                rows = [
                    row_tuple(table, r)
                    for r in tables.get(table, [])
                    if isinstance(r, dict)
                ]
                conn.executemany(insert_sql(table), rows)
                report[table] = len(rows)
            conn.commit()
        except Exception:
            _rollback(conn)
            log.debug("journal.db sync_all failed (non-fatal)", exc_info=True)
            report = {t: 0 for t in _COLUMNS}
        finally:
            _close(conn)
        report["total"] = sum(report[t] for t in _COLUMNS)
        return report


def attach_journal_sink(
    writer: VaultWriter, sink: SqliteJournalSink | None, vault: VaultReader | None,
) -> None:
    """Register (or clear) the VaultWriter post-write journal mirror hook.

    Sets ``writer._journal_mirror_hook`` to a callable(relative_path) that fires
    after every ``write`` AND ``append``: it re-parses the file via
    ``parse_journal_file(vault, path)`` and upserts the one row. Passing
    ``sink=None`` (or ``vault=None``) clears the hook. The hook NEVER raises — the
    writer wraps the call in try/except so a mirror miss can't break the
    authoritative file write.
    """
    if sink is None or vault is None:
        writer._journal_mirror_hook = None  # noqa: SLF001
        return

    def _hook(relative_path: str) -> None:
        parsed = parse_journal_file(vault, relative_path)
        if parsed is None:
            return
        table, row = parsed
        sink.upsert(table, row)

    writer._journal_mirror_hook = _hook  # noqa: SLF001


def _rollback(conn: sqlite3.Connection | None) -> None:
    if conn is not None:
        try:
            conn.rollback()
        except Exception:
            pass


def _close(conn: sqlite3.Connection | None) -> None:
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
