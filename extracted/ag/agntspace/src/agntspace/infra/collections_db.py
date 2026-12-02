"""Sibling SQLite file for the Collections item index.

Collections Phase 2 (2026-06-11). One table — ``collection_items`` — a
DERIVED INDEX of the markdown items under ``agntspace-collections/``.

Architectural posture (deliberately DIFFERENT from graph.db's SQL-primary
trajectory):

* **Markdown stays the source of truth.** Items are user-editable files
  (Obsidian, any editor); the index is a projection. Architectural
  Requirement #1 is untouched — no governance gate involved.
* **Freshness via mtime reconcile, not trust.** ``CollectionsService``
  diffs an ``os.scandir`` pass of the items dir against the indexed
  ``mtime_ns`` per slug on every list read: new/changed files re-parse,
  vanished files drop. Hand-edits in Obsidian win within one read.
  Stored rows are never served without that reconcile, so the classic
  "index silently stale after out-of-band edit" failure mode is
  structurally closed (lessons.md: stacked-TTL / silent-staleness class).
* **Lossless-on-disk, lossy-in-index is fine here.** Unlike graph.db's
  document+extracted-columns hybrid (which must reconstruct byte-identical
  dicts because it is BECOMING primary), this index stores only what list
  reads need: extracted sort/display columns + ``values_json`` +
  ``body_preview``. The full body lives in the file; ``get_item`` reads
  the file directly.
* **Sibling file = independent writer lock** per the db-split discipline
  (audit.db / automation.db / finance.db / graph.db precedent). Collection
  writes are user-paced and tiny, but isolation is free and permanent.

Connection is SYNC ``sqlite3`` — CollectionsService is synchronous end to
end (VaultWriter markdown writes), called from FastAPI routes (loop
thread) AND agent tool handlers (executor thread pool), so the connection
opens with ``check_same_thread=False`` and ``CollectionsIndex`` serializes
every operation behind a ``threading.Lock``. PRAGMA discipline matches
the rest of the split (WAL + busy_timeout=30000 + synchronous=NORMAL —
symmetric-configuration lesson from 2026-04-29).
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

log = logging.getLogger(__name__)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS collection_items (
    collection_slug TEXT NOT NULL,
    slug            TEXT NOT NULL,
    title           TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT '',
    updated_at      TEXT NOT NULL DEFAULT '',
    values_json     TEXT NOT NULL DEFAULT '{}',
    body_preview    TEXT NOT NULL DEFAULT '',
    mtime_ns        INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (collection_slug, slug)
);
CREATE INDEX IF NOT EXISTS idx_citems_created
    ON collection_items(collection_slug, created_at DESC, slug DESC);
"""


def get_collections_db(path: Path) -> sqlite3.Connection:
    """Open the collections.db connection with split-standard PRAGMAs.

    ``check_same_thread=False`` because the service runs on both the event
    loop thread (routes) and executor threads (agent tools); the caller
    (``CollectionsIndex``) owns the serializing lock.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA wal_autocheckpoint=200")
    try:
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.Error:
        log.debug("collections.db wal_checkpoint failed (non-fatal)", exc_info=True)
    conn.commit()
    return conn


def init_collections_schema(conn: sqlite3.Connection) -> None:
    """Create the index table. Idempotent — safe on every boot."""
    conn.executescript(_SCHEMA)
    conn.commit()
