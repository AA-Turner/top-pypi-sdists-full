"""Read path candidate for graph.db (SQL-primary storage Phase 1, slice 4a).

Reads entities + triples back OUT of graph.db, reconstructing the original
dicts byte-for-byte from the lossless ``data`` column. This is the candidate
the eventual read-flip (slice 4b) will route ``query_entity`` / ``resolve``
through — but 4a is ADDITIVE: this module is standalone, nothing in the live
graph uses it yet, and a parity test proves reconstruction == source so the
cutover is trustworthy when it happens.

Why this lands NOW (no governance change, no graph.py edit): the read-flip
itself (wiring graph.py's query methods to read here behind a feature flag)
is the behavior-changing, governance-gated, graph.py-touching step. Building
+ proving the reader first is pure additive scaffolding that de-risks it.

SYNC + read-only connection (``mode=ro``): mirrors how the live graph's query
path runs (sync, off the event loop in graph_executor). check_same_thread=
False + a lock makes it safe to call from the to_thread worker pool. Fail-soft:
a missing/corrupt graph.db leaves ``_conn=None`` and every method returns
empty — so the eventual flip can fall back to the JSON path cleanly.

NOTE (4b scope, not here): the live ``query_entity`` also applies effective-
weight filtering + sorting + access-counter side effects, and ``resolve``'s
tiers 3-4 (embedding cosine, SequenceMatcher) need state not in graph.db.
This reader covers the FOUNDATION — fetch the same triple dicts for an entity,
and the exact/canonical/alias resolve tiers (1, 1b, 2). The weighting + fuzzy
tiers compose on top during the actual flip.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
from pathlib import Path

log = logging.getLogger(__name__)


class SqliteGraphReader:
    """Reconstruct entities + triples from graph.db. Sync, read-only, fail-soft."""

    def __init__(self, graph_path: Path) -> None:
        self._path = graph_path
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None
        try:
            if graph_path.exists():
                self._conn = sqlite3.connect(
                    f"file:{graph_path}?mode=ro", uri=True, check_same_thread=False
                )
                self._conn.row_factory = sqlite3.Row
                self._conn.execute("PRAGMA busy_timeout=30000")
        except Exception:
            log.exception("SqliteGraphReader: failed to open %s read-only", graph_path)
            self._conn = None

    @property
    def available(self) -> bool:
        return self._conn is not None

    def get_entity(self, slug: str) -> dict | None:
        """Return the full entity dict for ``slug`` (reconstructed from data), or None."""
        if self._conn is None or not slug:
            return None
        try:
            with self._lock:
                row = self._conn.execute(
                    "SELECT data FROM entities WHERE slug = ?", (slug,)
                ).fetchone()
            return json.loads(row[0]) if row else None
        except Exception:
            log.exception("SqliteGraphReader.get_entity(%r) failed", slug)
            return None

    def resolve(self, name: str) -> str | None:
        """Resolve a name to a slug via tiers 1 (exact slug), 1b (canonical), 2 (alias).

        Mirrors the first three tiers of ``EntityRegistry.resolve``. Tiers 3-4
        (embedding / fuzzy) are not backed by graph.db and compose on top during
        the read-flip. Returns the canonical slug or None.
        """
        if self._conn is None or not name or not name.strip():
            return None
        low = name.lower()
        try:
            with self._lock:
                # Tier 1 — exact slug
                row = self._conn.execute(
                    "SELECT slug FROM entities WHERE slug = ?", (name,)
                ).fetchone()
                if row:
                    return row[0]
                # Tier 1b — exact canonical name (case-insensitive)
                row = self._conn.execute(
                    "SELECT slug FROM entities WHERE LOWER(canonical_name) = ?", (low,)
                ).fetchone()
                if row:
                    return row[0]
                # Tier 2 — alias index
                row = self._conn.execute(
                    "SELECT slug FROM entity_aliases WHERE alias_lower = ?", (low,)
                ).fetchone()
                return row[0] if row else None
        except Exception:
            log.exception("SqliteGraphReader.resolve(%r) failed", name)
            return None

    def query_entity(self, slug: str, *, active_only: bool = True) -> list[dict]:
        """Return triple dicts where ``slug`` is the SUBJECT (reconstructed from data).

        Mirrors the raw fetch the live ``query_entity`` operates on (subject =
        entity, active triples), ordered by id (load order). Effective-weight
        filtering + sorting + access side effects are applied on top during the
        flip — this is the lossless underlying fetch.
        """
        if self._conn is None or not slug:
            return []
        sql = "SELECT data FROM triples WHERE subject = ?"
        if active_only:
            sql += " AND status = 'active'"
        sql += " ORDER BY id"
        try:
            with self._lock:
                rows = self._conn.execute(sql, (slug,)).fetchall()
            out: list[dict] = []
            for r in rows:
                try:
                    out.append(json.loads(r[0]))
                except Exception:
                    log.debug("SqliteGraphReader: skipped a triple with unparseable data")
            return out
        except Exception:
            log.exception("SqliteGraphReader.query_entity(%r) failed", slug)
            return []

    def triples_about(self, slug: str, *, active_only: bool = True) -> list[dict]:
        """Return triple dicts where ``slug`` is the OBJECT (reconstructed from data).

        The inbound-edge counterpart of ``query_entity`` (entity-as-object).
        Useful for the eventual ``get_connected`` flip.
        """
        if self._conn is None or not slug:
            return []
        sql = "SELECT data FROM triples WHERE object = ?"
        if active_only:
            sql += " AND status = 'active'"
        sql += " ORDER BY id"
        try:
            with self._lock:
                rows = self._conn.execute(sql, (slug,)).fetchall()
            out: list[dict] = []
            for r in rows:
                try:
                    out.append(json.loads(r[0]))
                except Exception:
                    log.debug("SqliteGraphReader: skipped a triple with unparseable data")
            return out
        except Exception:
            log.exception("SqliteGraphReader.triples_about(%r) failed", slug)
            return []

    def all_entities(self) -> dict[str, dict]:
        """Reconstruct EVERY entity dict, keyed by slug (the boot-load path for
        slice 4b). Lossless via the ``data`` column — the returned dicts are
        byte-identical to what ``entities.json`` would have held. Fail-soft:
        returns ``{}`` on any error so the caller falls back to JSON."""
        if self._conn is None:
            return {}
        try:
            with self._lock:
                rows = self._conn.execute("SELECT slug, data FROM entities").fetchall()
            out: dict[str, dict] = {}
            for r in rows:
                try:
                    out[r[0]] = json.loads(r[1])
                except Exception:
                    log.debug("SqliteGraphReader.all_entities: skipped unparseable row %r", r[0])
            return out
        except Exception:
            log.exception("SqliteGraphReader.all_entities failed")
            return {}

    def all_triples(self) -> list[dict]:
        """Reconstruct EVERY triple dict, ordered by id (the boot-load path for
        slice 4b). Lossless via the ``data`` column — byte-identical to
        ``triples.json``. Includes non-active triples (the in-memory graph
        keeps superseded/retracted rows). Fail-soft: returns ``[]`` on error."""
        if self._conn is None:
            return []
        try:
            with self._lock:
                rows = self._conn.execute("SELECT data FROM triples ORDER BY id").fetchall()
            out: list[dict] = []
            for r in rows:
                try:
                    out.append(json.loads(r[0]))
                except Exception:
                    log.debug("SqliteGraphReader.all_triples: skipped unparseable row")
            return out
        except Exception:
            log.exception("SqliteGraphReader.all_triples failed")
            return []

    def counts(self) -> dict:
        """Return ``{entities, aliases, triples, active_triples}`` for diagnostics."""
        empty = {"entities": 0, "aliases": 0, "triples": 0, "active_triples": 0}
        if self._conn is None:
            return empty
        try:
            with self._lock:
                e = self._conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
                a = self._conn.execute("SELECT COUNT(*) FROM entity_aliases").fetchone()[0]
                t = self._conn.execute("SELECT COUNT(*) FROM triples").fetchone()[0]
                at = self._conn.execute(
                    "SELECT COUNT(*) FROM triples WHERE status = 'active'"
                ).fetchone()[0]
            return {"entities": e, "aliases": a, "triples": t, "active_triples": at}
        except Exception:
            log.exception("SqliteGraphReader.counts failed")
            return empty

    def close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None
