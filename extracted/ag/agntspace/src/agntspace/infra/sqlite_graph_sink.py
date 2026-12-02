"""Synchronous re-materializer for graph.db (SQL-primary storage Phase 1, slice 3).

The boot backfill (``infra/graph_db.py``) materializes the JSON into graph.db
once at startup. Slice 3 keeps graph.db in sync DURING the session: after every
background save-flush, the graph's current in-memory state is re-materialized
into graph.db. This is the dual-write soak — graph.db tracks the JSON source of
truth so a later read-flip (slice 4) reads current data.

Why "re-materialize on flush" instead of inline per-mutation dual-write: the
graph's ``save()`` is already coalesced into a background flusher (``main.py``).
The flusher is the SINGLE chokepoint where ALL mutations get persisted. Hooking
there gives the same invariant (graph.db == in-memory state after each flush)
with ZERO edits to the 14k-line ``memory/graph.py`` mutation methods — which
matters while that file has in-flight parallel work. True inline per-mutation
dual-write is a later refinement once graph.py is free to edit.

Why a SYNC sqlite3 connection (not aiosqlite): the flusher runs OFF the event
loop (``asyncio.to_thread``), and the graph's own save path is sync. A fresh
connection is opened per ``sync_from`` call (cheap with WAL) so there is no
thread-affinity issue with the ``to_thread`` worker pool — each call is
self-contained on its own connection.

Shares the schema DDL + INSERT statements + row builders with
``infra/graph_db.py`` (one source of truth for the table shape).
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from pathlib import Path

from agntspace.infra.graph_db import (
    DELETE_ALIAS_FOR_SLUG_SQL,
    DELETE_ENTITY_SQL,
    DELETE_TRIPLE_SQL,
    INSERT_ALIAS_SQL,
    INSERT_ENTITY_SQL,
    INSERT_OR_REPLACE_ENTITY_SQL,
    INSERT_TRIPLE_SQL,
    SCHEMA_DDL,
    build_entity_rows,
    build_triple_rows,
)

log = logging.getLogger(__name__)


def _row_hash(data_blob: str) -> str:
    """Short content hash of a triple/entity ``data`` blob (change signal)."""
    return hashlib.blake2b(data_blob.encode("utf-8"), digest_size=8).hexdigest()


class SqliteGraphSink:
    """Sync re-materializer for graph.db. Connect-per-call, fail-soft.

    Constructed once (ensures the schema). ``sync_from`` is then called from
    the background save-flusher thread on every flush that wrote JSON.
    """

    def __init__(self, graph_path: Path, *, full_sync_allowed: bool = True) -> None:
        self._path = graph_path
        # Only the graph-build OWNER (process_mode.should_own_graph_build) may
        # TRUNCATE+reload graph.db. A sibling's in-memory graph is a projection
        # loaded FROM graph.db — on a fresh vault's first multiplexed boot that
        # projection is empty, and until 2026-09-07 its first flush truncated
        # whatever the owner had just written. A non-owner always writes deltas.
        self._full_sync_allowed = bool(full_sync_allowed)
        if not self._full_sync_allowed:
            log.info("graph.db sink: delta-only (not the graph-build owner; a full TRUNCATE+reload is the owner's)")
        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Per-PROCESS snapshots of what THIS sink last wrote to graph.db, keyed
        # by stable identity (json_id / slug) → content hash. sync_from() diffs
        # the current in-memory state against these and writes ONLY the delta,
        # so one process's flush can never clobber a sibling process's rows
        # (2026-07-06 audit: the multiplexed-deployment whole-graph-clobber bug).
        self._triple_snap: dict[int, str] = {}
        self._entity_snap: dict[str, str] = {}
        # True until a full materialize has populated json_id everywhere; forces
        # the first sync to TRUNCATE+reload (migration / empty-db path).
        self._needs_full_sync = True
        # json_ids this process minted that ANOTHER process had already written
        # (2026-08-23 cross-process collision guard). Permanently foreign: we
        # never write them, never adopt them into the snapshot, and log each
        # once. Non-empty means triple ids are not cross-process unique — the
        # SqliteTripleIdAllocator is missing or failed; the rows are withheld,
        # not silently overwritten.
        self._collided: set[int] = set()
        conn = self._connect()
        try:
            self._ensure_schema_locked(conn)
            self._load_snapshot_locked(conn)
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._path))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn

    def _ensure_schema_locked(self, conn: sqlite3.Connection) -> None:
        """Create tables + indexes, migrating an old triples table that predates
        the ``json_id`` column (added 2026-07-06 for delta flushing)."""
        # Migrate BEFORE running SCHEMA_DDL: the json_id UNIQUE index in the DDL
        # would fail on a legacy table that lacks the column.
        try:
            has_triples = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='triples'"
            ).fetchone()
            if has_triples:
                cols = {r[1] for r in conn.execute("PRAGMA table_info(triples)")}
                if "json_id" not in cols:
                    conn.execute("ALTER TABLE triples ADD COLUMN json_id INTEGER")
                    self._needs_full_sync = True  # legacy rows have NULL json_id
                    conn.commit()
        except Exception:
            log.debug("graph.db json_id migration probe failed (non-fatal)", exc_info=True)
        for stmt in SCHEMA_DDL:
            conn.execute(stmt)
        conn.commit()

    def _load_snapshot_locked(self, conn: sqlite3.Connection) -> None:
        """Seed the snapshots from graph.db's CURRENT rows so the first
        ``sync_from`` after boot is a delta (not a full clobber). If any triple
        row lacks a json_id (freshly-migrated), force a one-time full sync."""
        try:
            total_ct = conn.execute("SELECT COUNT(*) FROM triples").fetchone()[0]
            null_ct = conn.execute(
                "SELECT COUNT(*) FROM triples WHERE json_id IS NULL"
            ).fetchone()[0]
            for jid, data in conn.execute(
                "SELECT json_id, data FROM triples WHERE json_id IS NOT NULL"
            ):
                self._triple_snap[int(jid)] = _row_hash(data or "")
            for slug, data in conn.execute("SELECT slug, data FROM entities"):
                self._entity_snap[str(slug)] = _row_hash(data or "")
            # We can delta from boot iff graph.db is populated AND every triple
            # already carries a json_id (nothing to migrate). An empty db or any
            # NULL-json_id (freshly-ALTERed) row forces one full sync first.
            if total_ct and not null_ct:
                self._needs_full_sync = False
            elif not self._full_sync_allowed:
                # Empty or half-migrated db and we are not the owner: never
                # truncate; our deltas insert what we hold, the owner migrates.
                log.info("graph.db sink: full sync disabled (not the graph-build owner; db %s)", "empty" if not total_ct else "has legacy rows")
                self._needs_full_sync = False
        except Exception:
            # Can't read a snapshot → be safe, do a full sync first.
            log.debug("graph.db snapshot seed failed; forcing full sync", exc_info=True)
            self._triple_snap.clear()
            self._entity_snap.clear()
            self._needs_full_sync = self._full_sync_allowed

    def sync_from(self, entities: dict | None, triples: list | None) -> dict:
        """Persist the in-memory graph into graph.db as a DELTA.

        Only rows this process CHANGED since its last sync are written (upsert
        by json_id / slug) and rows it removed are deleted — so a concurrent
        sibling process's flush cannot overwrite rows it never touched. Falls
        back to a full TRUNCATE+reload on the first sync / after a schema
        migration (when json_id isn't populated yet). NEVER raises — a failed
        sync rolls back, logs, leaves the snapshot untouched, and the next
        flush retries.

        Returns ``{ok, entities_loaded, aliases_loaded, triples_loaded,
        entities_skipped, triples_skipped, mode, …}``.

        ``ok`` is True only after a successful commit (including a no-op
        delta). Callers that clear coalesced pending state MUST wait on
        ``ok`` — clearing before the sink lands is the G1a failure mode
        (pending gone, graph.db stale, no retry without a new mutation).
        """
        report = {
            "ok": False,
            "entities_loaded": 0, "aliases_loaded": 0, "triples_loaded": 0,
            "entities_skipped": 0, "triples_skipped": 0, "mode": "delta",
            "triples_collided": 0,
        }
        conn: sqlite3.Connection | None = None
        try:
            entity_rows, alias_rows, report["entities_skipped"] = build_entity_rows(entities)
            triple_rows, report["triples_skipped"] = build_triple_rows(triples)
            conn = self._connect()
            # Delta needs a stable json_id per triple. If any row lacks one
            # (degenerate / legacy data — never in a real vault, every triple
            # carries an id) fall back to a full sync so removals still reflect.
            do_full = self._full_sync_allowed and (self._needs_full_sync or any(r[0] is None for r in triple_rows))
            if do_full:
                report["mode"] = "full"
                self._full_sync_locked(conn, entity_rows, alias_rows, triple_rows, report)
            else:
                self._delta_sync_locked(conn, entity_rows, alias_rows, triple_rows, report)
            report["ok"] = True
        except Exception:
            report["ok"] = False
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
            log.exception("graph.db sync_from failed; projection left at prior state")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        return report

    def update_entity(self, slug: str, entity: dict, *, busy_timeout_ms: int = 3000) -> bool:
        """Targeted single-entity upsert for a POINT mutation (e.g. retype).

        A single ``entity_type`` change must NOT pay ``sync_from``'s O(graph)
        cost (build + hash all ~11k triple rows) — and certainly not that cost
        multiplied across a multiplexed deploy's sibling broadcast (the observed
        30-80s-per-retype bug). Writes ONE ``entities`` row (INSERT OR REPLACE);
        never touches triples or aliases (a retype changes neither). Keeps
        ``_entity_snap`` honest so the next full flush won't re-detect it as
        dirty.

        Uses a SHORT ``busy_timeout`` (default 3s, vs the 30s the flusher uses):
        under a multiplexed deploy a sibling's full-flush can hold the graph.db
        write lock for tens of seconds, and the caller (retype route) marks the
        graph dirty so its OWN save-flusher persists the change regardless — so
        here we FAIL FAST rather than block the request. Fail-soft: rolls back +
        returns False; the dirty-flag flush heals. Returns True iff written.
        """
        conn: sqlite3.Connection | None = None
        try:
            entity_rows, _aliases, _skipped = build_entity_rows({slug: entity})
            if not entity_rows:
                return False
            row = entity_rows[0]
            conn = sqlite3.connect(str(self._path))
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
            conn.execute(INSERT_OR_REPLACE_ENTITY_SQL, row)
            conn.commit()
            self._entity_snap[slug] = _row_hash(row[-1])
            return True
        except Exception:
            log.debug("update_entity(%s) failed; next full sync heals", slug, exc_info=True)
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
            return False
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _full_sync_locked(self, conn, entity_rows, alias_rows, triple_rows, report) -> None:
        """TRUNCATE+reload (the legacy path) — used once on migration/empty db,
        then rebuild both snapshots from what we just wrote."""
        conn.execute("BEGIN")
        conn.execute("DELETE FROM entity_aliases")
        conn.execute("DELETE FROM entities")
        conn.execute("DELETE FROM triples")
        conn.executemany(INSERT_ENTITY_SQL, entity_rows)
        conn.executemany(INSERT_ALIAS_SQL, alias_rows)
        conn.executemany(INSERT_TRIPLE_SQL, triple_rows)
        conn.commit()
        report["entities_loaded"] = len(entity_rows)
        report["aliases_loaded"] = len(alias_rows)
        report["triples_loaded"] = len(triple_rows)
        self._triple_snap = {r[0]: _row_hash(r[-1]) for r in triple_rows if r[0] is not None}
        self._entity_snap = {r[0]: _row_hash(r[-1]) for r in entity_rows}
        self._needs_full_sync = False

    def _delta_sync_locked(self, conn, entity_rows, alias_rows, triple_rows, report) -> None:
        """Write only the rows that changed vs this process's snapshot."""
        # ── Triples ──
        cur_t: dict[int, tuple] = {r[0]: r for r in triple_rows if r[0] is not None}
        changed_t = [
            r for jid, r in cur_t.items()
            if self._triple_snap.get(jid) != _row_hash(r[-1])
        ]
        removed_t = [jid for jid in self._triple_snap if jid not in cur_t]

        # ── Cross-process collision guard (2026-08-23) ──
        # A changed row whose json_id this process has NEVER persisted or
        # loaded is a row it minted. If graph.db already holds that id, a
        # SIBLING minted the same id for a different fact (the process-local
        # counter bug) and INSERT OR REPLACE would silently destroy the
        # sibling's row — the live vault lost ~75% of its episodic triples
        # this way. Refuse: withhold OUR row, count it, log once per id.
        # The allocator (infra/triple_ids.py) makes this unreachable in
        # normal operation; this is the rail that keeps a regression loud.
        new_jids = [r[0] for r in changed_t if r[0] not in self._triple_snap and r[0] not in self._collided]
        fresh_collisions: set[int] = set()
        for i in range(0, len(new_jids), 500):
            chunk = new_jids[i:i + 500]
            marks = ",".join("?" * len(chunk))
            fresh_collisions.update(
                int(j) for (j,) in conn.execute(
                    f"SELECT json_id FROM triples WHERE json_id IN ({marks})", chunk,
                )
            )
        if fresh_collisions:
            self._collided |= fresh_collisions
            log.error(
                "graph.db delta: refusing to overwrite %d triple row(s) another process "
                "wrote under the same json_id (%s%s). Triple ids are not cross-process "
                "unique in this process — its rows under these ids are WITHHELD, not "
                "persisted. Check that the triple-id allocator is wired "
                "(infra/triple_ids.SqliteTripleIdAllocator).",
                len(fresh_collisions),
                ", ".join(str(j) for j in sorted(fresh_collisions)[:10]),
                ", …" if len(fresh_collisions) > 10 else "",
            )
        if self._collided:
            withheld = [r for r in changed_t if r[0] in self._collided]
            if withheld:
                report["triples_collided"] = len(withheld)
                changed_t = [r for r in changed_t if r[0] not in self._collided]
        # ── Entities (slug key) + their aliases ──
        cur_e: dict[str, tuple] = {r[0]: r for r in entity_rows}
        changed_e = [
            r for slug, r in cur_e.items()
            if self._entity_snap.get(slug) != _row_hash(r[-1])
        ]
        removed_e = [slug for slug in self._entity_snap if slug not in cur_e]
        aliases_by_slug: dict[str, list] = {}
        for a in alias_rows:
            aliases_by_slug.setdefault(a[0], []).append(a)

        if not (changed_t or removed_t or changed_e or removed_e):
            report["mode"] = "delta-noop"
            return

        conn.execute("BEGIN")
        if changed_t:
            conn.executemany(INSERT_TRIPLE_SQL, changed_t)
        for jid in removed_t:
            conn.execute(DELETE_TRIPLE_SQL, (jid,))
        for r in changed_e:
            slug = r[0]
            conn.execute(INSERT_OR_REPLACE_ENTITY_SQL, r)
            conn.execute(DELETE_ALIAS_FOR_SLUG_SQL, (slug,))
            if aliases_by_slug.get(slug):
                conn.executemany(INSERT_ALIAS_SQL, aliases_by_slug[slug])
        for slug in removed_e:
            conn.execute(DELETE_ENTITY_SQL, (slug,))
            conn.execute(DELETE_ALIAS_FOR_SLUG_SQL, (slug,))
        conn.commit()

        # Update snapshots to match what we just persisted. Collided ids stay
        # out of the snapshot forever: adopting one would make the next content
        # change look like "our" row and overwrite the sibling after all.
        for jid, r in cur_t.items():
            if jid in self._collided:
                continue
            self._triple_snap[jid] = _row_hash(r[-1])
        for jid in removed_t:
            self._triple_snap.pop(jid, None)
        for slug, r in cur_e.items():
            self._entity_snap[slug] = _row_hash(r[-1])
        for slug in removed_e:
            self._entity_snap.pop(slug, None)

        report["triples_loaded"] = len(changed_t)
        report["entities_loaded"] = len(changed_e)
        report["aliases_loaded"] = sum(len(aliases_by_slug.get(r[0], [])) for r in changed_e)
