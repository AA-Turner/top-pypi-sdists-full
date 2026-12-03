"""Sibling SQLite file for the library content index (2026-11-24).

``sources.db`` answers one question the system could not answer before:
"does this base already hold a file with these bytes, and where?". Until now
every "have I seen this?" check was keyed by file name, path or modified
time (see ``docs/dev-history/2026-11-24-source-identity-step-1.md``), and
found the answer by scanning folders for a name.

Two tables:

* ``library_files`` is a DERIVED INDEX of each base's ``library/`` folder,
  one row per file with its size, modified time and SHA-256. The files stay
  the truth: ``LibraryIndex.reconcile`` diffs a directory walk against the
  stored ``(size, mtime_ns)`` before every read and re-hashes only what
  changed, so a row is never served without that check (the same posture as
  ``collections.db``).
* ``source_arrivals`` is a RECORD, not derived: each time a file arrives
  whose bytes the base already holds, the name it arrived under and what was
  done with it. It is what lets the watcher recognise a root file whose
  library copy has another name.

A sibling file gives the index its own writer lock (the per-substrate
convention: graph.db, articles.db, collections.db). The connection is SYNC
``sqlite3``: the callers are ingest's worker-thread helpers and the watcher's
``_sync_*`` scans, never the event loop.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS library_files (
    kb        TEXT NOT NULL,
    rel_path  TEXT NOT NULL,
    name      TEXT NOT NULL,
    size      INTEGER NOT NULL,
    mtime_ns  INTEGER NOT NULL,
    sha256    TEXT NOT NULL,
    PRIMARY KEY (kb, rel_path)
);
CREATE INDEX IF NOT EXISTS idx_library_files_sha ON library_files(sha256);
CREATE INDEX IF NOT EXISTS idx_library_files_size ON library_files(kb, size);
CREATE TABLE IF NOT EXISTS source_arrivals (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    kb        TEXT NOT NULL,
    sha256    TEXT NOT NULL,
    name      TEXT NOT NULL,
    filed_as  TEXT NOT NULL DEFAULT '',
    outcome   TEXT NOT NULL DEFAULT '',
    seen_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_source_arrivals_sha ON source_arrivals(sha256);
"""


def get_sources_db(path: Path) -> sqlite3.Connection:
    """Open ``sources.db`` with the split-standard PRAGMAs.

    ``check_same_thread=False``: ingest and the watcher call from different
    worker threads; ``LibraryIndex`` serialises every operation behind a
    lock.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.executescript(_SCHEMA)
    conn.commit()
    return conn
