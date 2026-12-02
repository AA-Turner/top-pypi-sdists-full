"""CollectionsIndex — thread-safe query/upsert layer over collections.db.

A DERIVED INDEX of the markdown item files (see ``infra/collections_db.py``
for the architectural posture — markdown stays source of truth; this layer
exists so list reads are O(changed files re-parsed + 1 query) instead of
O(every file frontmatter-parsed), and so Phase 2 features (filters, sorts,
relations, rollups, CSV import) have a queryable substrate).

Contract for callers (``CollectionsService``):

* Methods raise ``sqlite3.Error`` naturally — the SERVICE owns fail-soft
  (any index failure falls back to the legacy file walk for reads; for
  writes the file is already on disk = truth, so an index miss merely
  means the next list's mtime reconcile re-parses that file). Index
  failures are recoverable derived state, NOT the finance-ledger
  "sentinel-as-success" class — but they still log at warning so a
  persistently-broken index is visible.
* Every operation is serialized behind one ``threading.Lock`` — the
  service runs on the event loop thread (routes) AND executor threads
  (agent tools) against a single ``check_same_thread=False`` connection.
* Ordering is ``created_at DESC, slug DESC`` — the same deterministic
  tie-break the service's legacy walk uses, so the parity test can assert
  byte-identical output between the two read paths.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from typing import Any

log = logging.getLogger(__name__)


class CollectionsIndex:
    """Thread-safe item index over a collections.db connection."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._lock = threading.Lock()

    # ── reconcile support ──────────────────────────────────────────

    def indexed_mtimes(self, collection_slug: str) -> dict[str, int]:
        """{item_slug: mtime_ns} for one collection — the reconcile baseline."""
        with self._lock:
            cur = self._conn.execute(
                "SELECT slug, mtime_ns FROM collection_items WHERE collection_slug = ?",
                (collection_slug,),
            )
            return {row["slug"]: int(row["mtime_ns"]) for row in cur.fetchall()}

    # ── writes ─────────────────────────────────────────────────────

    def upsert_item(
        self,
        collection_slug: str,
        item: dict[str, Any],
        *,
        mtime_ns: int,
    ) -> None:
        """INSERT OR REPLACE one item row from a service-shaped item dict.

        ``item`` carries the full body (service shape); only the 200-char
        preview is indexed — ``get_item`` reads the file for the rest.
        """
        body = str(item.get("body") or item.get("body_preview") or "")
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO collection_items "
                "(collection_slug, slug, title, created_at, updated_at, "
                " values_json, body_preview, mtime_ns) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    collection_slug,
                    item["slug"],
                    str(item.get("title") or ""),
                    str(item.get("created_at") or ""),
                    str(item.get("updated_at") or ""),
                    json.dumps(item.get("values") or {}, ensure_ascii=False, default=str),
                    body[:200],
                    int(mtime_ns),
                ),
            )
            self._conn.commit()

    def delete_item(self, collection_slug: str, item_slug: str) -> None:
        with self._lock:
            self._conn.execute(
                "DELETE FROM collection_items WHERE collection_slug = ? AND slug = ?",
                (collection_slug, item_slug),
            )
            self._conn.commit()

    def delete_items(self, collection_slug: str, item_slugs: list[str]) -> None:
        if not item_slugs:
            return
        with self._lock:
            self._conn.executemany(
                "DELETE FROM collection_items WHERE collection_slug = ? AND slug = ?",
                [(collection_slug, s) for s in item_slugs],
            )
            self._conn.commit()

    def delete_collection(self, collection_slug: str) -> None:
        with self._lock:
            self._conn.execute(
                "DELETE FROM collection_items WHERE collection_slug = ?",
                (collection_slug,),
            )
            self._conn.commit()

    # ── reads ──────────────────────────────────────────────────────

    def count(self, collection_slug: str) -> int:
        """TRUE row count for one collection (Rule 20 — never len-after-slice).

        Valid as the user-facing total only AFTER the service's mtime
        reconcile has run for this collection in the same call.
        """
        with self._lock:
            cur = self._conn.execute(
                "SELECT COUNT(*) FROM collection_items WHERE collection_slug = ?",
                (collection_slug,),
            )
            row = cur.fetchone()
            return int(row[0]) if row else 0

    def page(
        self,
        collection_slug: str,
        *,
        limit: int,
        offset: int,
    ) -> list[dict[str, Any]]:
        """One page, newest-first with deterministic slug tie-break.

        Returns service-list-shaped dicts (``values`` decoded from JSON,
        ``body_preview`` instead of ``body``).
        """
        with self._lock:
            cur = self._conn.execute(
                "SELECT slug, title, created_at, updated_at, values_json, body_preview "
                "FROM collection_items WHERE collection_slug = ? "
                "ORDER BY created_at DESC, slug DESC LIMIT ? OFFSET ?",
                (collection_slug, int(limit), int(offset)),
            )
            rows = cur.fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            try:
                values = json.loads(row["values_json"])
            except (TypeError, ValueError):
                values = {}
            out.append(
                {
                    "slug": row["slug"],
                    "title": row["title"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "values": values if isinstance(values, dict) else {},
                    "body_preview": row["body_preview"],
                }
            )
        return out
