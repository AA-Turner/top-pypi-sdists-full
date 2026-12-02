"""Separate SQLite file for the knowledge graph (SQL-primary storage, Phase 1).

Phase 1 of the SQL-primary storage restructure (see
``tasks/plan-sql-primary-storage.md``). The knowledge graph is the first
substrate to move because it is the highest-pain, zero-interop-value,
agent-derived layer: nobody hand-edits ``triples.json`` in Obsidian, and
the JSON-loaded-wholesale-into-memory model is the documented weakest
substrate (O(N) scans, orphan-slug merges, comma-prefix dedup pile-ups).

Three tables live here, all backfillable from the two existing JSON files
(``memory/graph/entities.json`` + ``memory/graph/triples.json``):

    entities          -- {slug: entity_dict}    (entities.json)
    entity_aliases    -- flattened alias index for O(1) resolve
    triples           -- [triple_dict, ...]      (triples.json)

Why a separate ``graph.db`` file (per the DB-split convention — see
``infra/finance_db.py``): sibling SQLite files have INDEPENDENT writer
locks. The KB pipeline holding the ``agntspace.db`` writer lock during a
heavy compile cannot starve graph writes, and vice versa.

DESIGN — "document + extracted columns". Each row carries the FULL original
dict verbatim in a ``data`` TEXT column (lossless: no field is ever dropped,
and a future field migration lands in ``data`` without an ALTER + backfill
rewrite), PLUS a set of typed columns extracted from the dict for the
query-load-bearing fields (subject/predicate/object, epistemic_status,
authority, system_layer, episode_id, validity window, bi-temporal markers).
Those columns are SQLite-indexed projections of ``data`` — real, queryable
SQL. Reconstructing the original triple/entity dict during a read is
byte-identical because ``data`` holds the source dict.

PHASE STATUS (this module = Phase 1, slice 1 — additive, zero behavior change):
  * ``init_graph_schema`` + ``backfill_graph_to_sqlite`` ship here.
  * Backfill is a TRUNCATE-then-load: it MATERIALIZES the current JSON into
    SQLite. Idempotent + resumable-by-rerun + always converges to
    (SQLite == JSON). Correct semantic while JSON is still the source of
    truth in Phase 1 (dual-write soak before reads flip).
  * NOT in this slice: the sync writer connection the eventual dual-write
    from ``KnowledgeGraph.add_triple`` (a sync path running off the event
    loop in ``graph_executor``) will need — mirror ``vault/scope_writes.py``'s
    raw ``sqlite3.Connection`` then. Also deferred: the partial-unique
    dedup index, the ``triple_justifications`` edge table (for recursive-CTE
    cascade), and the ``episodes`` table (no source JSON to backfill yet).
    Each lands when reads flip (Phase 1 step 4). See the plan doc.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import aiosqlite

from agntspace.infra.database import resilient_connect
from agntspace.infra.triple_ids import ID_SEQUENCES_DDL

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────────────────────────────────────

# Ordered DDL. Every statement is idempotent (IF NOT EXISTS). The typed
# columns are indexed projections of the lossless ``data`` column.
SCHEMA_DDL: tuple[str, ...] = (  # arch:deterministic
    # entities.json → {slug: entity_dict}
    """
    CREATE TABLE IF NOT EXISTS entities (
        slug            TEXT PRIMARY KEY,
        canonical_name  TEXT NOT NULL DEFAULT '',
        entity_type     TEXT NOT NULL DEFAULT '',
        authority       TEXT NOT NULL DEFAULT '',
        status          TEXT NOT NULL DEFAULT 'active',
        data            TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entities_name ON entities(canonical_name)",
    "CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(entity_type)",
    # Flattened alias index — powers the alias tier of EntityRegistry.resolve.
    """
    CREATE TABLE IF NOT EXISTS entity_aliases (
        slug         TEXT NOT NULL,
        alias_lower  TEXT NOT NULL,
        alias        TEXT NOT NULL,
        PRIMARY KEY (slug, alias_lower)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_alias_lower ON entity_aliases(alias_lower)",
    # triples.json → [triple_dict, ...]. ``id`` is assigned on insert in
    # load order (preserves list-position ordering); becomes the stable
    # identity when reads flip.
    """
    CREATE TABLE IF NOT EXISTS triples (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        json_id          INTEGER,
        subject          TEXT NOT NULL DEFAULT '',
        predicate        TEXT NOT NULL DEFAULT '',
        object           TEXT,
        object_literal   TEXT,
        status           TEXT NOT NULL DEFAULT 'active',
        epistemic_status TEXT NOT NULL DEFAULT '',
        authority        TEXT NOT NULL DEFAULT '',
        system_layer     TEXT NOT NULL DEFAULT 'neocortical',
        episode_id       TEXT,
        valid_from       TEXT,
        valid_until      TEXT,
        t_created        TEXT,
        t_expired        TEXT,
        confidence       REAL NOT NULL DEFAULT 0.0,
        data             TEXT NOT NULL
    )
    """,
    # json_id is the STABLE per-triple identity (the graph's own in-memory
    # triple id, preserved across sessions), UNIQUE so a delta flush can
    # upsert a single row (2026-07-06 audit: the multiplexed deployment needs
    # per-row delta writes so one process's flush can't clobber another's).
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_triples_json_id ON triples(json_id)",
    "CREATE INDEX IF NOT EXISTS idx_triples_subject ON triples(subject)",
    "CREATE INDEX IF NOT EXISTS idx_triples_object ON triples(object)",
    "CREATE INDEX IF NOT EXISTS idx_triples_predicate ON triples(predicate)",
    "CREATE INDEX IF NOT EXISTS idx_triples_status ON triples(status)",
    "CREATE INDEX IF NOT EXISTS idx_triples_epistemic ON triples(epistemic_status)",
    "CREATE INDEX IF NOT EXISTS idx_triples_layer ON triples(system_layer)",
    "CREATE INDEX IF NOT EXISTS idx_triples_episode ON triples(episode_id)",
    # id_sequences — the cross-process triple-id sequence (2026-08-23,
    # infra/triple_ids.py). Every process claims id blocks from ONE row here
    # so json_id can never collide across the multiplexed stack. Same DDL
    # string as the allocator's (both IF NOT EXISTS).
    ID_SEQUENCES_DDL,
    # Entity-embedding cache (tightening F1, 2026-07-19). The registry's
    # in-memory ``_embedding_cache`` died with every process, so the
    # merge-proposal cosine tier only ever saw whatever the last few
    # resolves happened to warm — effectively permanently cold. Rows are
    # per-MODEL (a swap invalidates by mismatch, never by silent reuse)
    # and carry the exact TEXT that was embedded (canonical name + aliases)
    # so a rename/re-alias makes the row stale → re-embed eligible.
    # ``vec`` is float32-packed little-endian. Written by the SYNC accessor
    # in entity_registry.py (worker threads); this DDL keeps the async
    # init path schema-complete.
    """
    CREATE TABLE IF NOT EXISTS entity_embeddings (
        slug        TEXT PRIMARY KEY,
        model       TEXT NOT NULL,
        text        TEXT NOT NULL,
        dim         INTEGER NOT NULL,
        vec         BLOB NOT NULL,
        updated_at  TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entity_embeddings_model ON entity_embeddings(model)",
)


# ─────────────────────────────────────────────────────────────────────────────
# Connection factories (mirror infra/finance_db.py PRAGMA discipline)
# ─────────────────────────────────────────────────────────────────────────────


async def get_graph_db(graph_path: Path) -> aiosqlite.Connection:
    """Open the graph.db connection with the same PRAGMAs as finance.db.

    Symmetric PRAGMA configuration across every connection to the same
    file is load-bearing (lesson from 2026-04-29 morning). WAL +
    busy_timeout=30000 + synchronous=NORMAL + wal_autocheckpoint=200, with
    a one-time TRUNCATE checkpoint at open to flush any pre-existing WAL.
    """
    graph_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): rollback-on-failed-statement guard —
    # see ResilientConnection in infra/database.py (wedge incident).
    db = await resilient_connect(graph_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA busy_timeout=30000")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA wal_autocheckpoint=200")
    try:
        await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.debug("graph.db wal_checkpoint failed (non-fatal)", exc_info=True)
    await db.commit()
    return db


async def get_graph_db_read(graph_path: Path) -> aiosqlite.Connection:
    """Open a READ-ONLY aiosqlite connection on graph.db.

    For graph query paths (``query_entity`` / ``query_at`` / ``get_connected``
    / API routes) once reads flip in Phase 1 step 4 — decoupled from the
    graph's mutation writes so heavy KB-ingest triple bursts don't head-of-
    line-block dashboard graph queries. Harmless to ship now (no readers
    yet); mirrors ``get_finance_db_read``.
    """
    graph_path.parent.mkdir(parents=True, exist_ok=True)
    db = await resilient_connect(f"file:{graph_path}?mode=ro", uri=True)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA busy_timeout=30000")
    return db


async def init_graph_schema(db: aiosqlite.Connection) -> None:
    """Create the graph.db tables + indexes. Idempotent (IF NOT EXISTS).

    Safe to call on every boot — a no-op once the schema exists.
    """
    # Migrate a legacy triples table that predates the ``json_id`` column
    # (added 2026-07-06 for delta flushing) BEFORE running SCHEMA_DDL — the
    # json_id UNIQUE index in the DDL would otherwise fail ("no such column")
    # on an old table. ADD COLUMN is O(1) metadata-only in SQLite.
    try:
        row = await (await db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='triples'"
        )).fetchone()
        if row:
            cur = await db.execute("PRAGMA table_info(triples)")
            cols = {r[1] for r in await cur.fetchall()}
            if "json_id" not in cols:
                await db.execute("ALTER TABLE triples ADD COLUMN json_id INTEGER")
                await db.commit()
    except Exception:
        log.debug("graph.db json_id migration probe failed (non-fatal)", exc_info=True)
    for stmt in SCHEMA_DDL:
        await db.execute(stmt)
    await db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Backfill — materialize the JSON source of truth into SQLite
# ─────────────────────────────────────────────────────────────────────────────


def _entity_row(slug: str, ent: dict) -> tuple[str, str, str, str, str, str]:
    """Extract the indexed columns + lossless ``data`` for one entity.

    Returns ``(slug, canonical_name, entity_type, authority, status, data)``.
    Defensive ``.get()`` defaults — an older entity dict missing a field
    still produces a valid row; the field's absence is preserved in ``data``.
    """
    return (
        slug,
        str(ent.get("canonical_name") or ""),
        str(ent.get("entity_type") or ""),
        str(ent.get("authority") or ""),
        str(ent.get("status") or "active"),
        json.dumps(ent, separators=(",", ":"), ensure_ascii=False),
    )


def _triple_row(t: dict) -> tuple:
    """Extract indexed columns + lossless ``data`` for one triple.

    Column order matches the INSERT below (the autoincrement ``id`` is
    auto-assigned + omitted; ``json_id`` is the FIRST value — the stable
    in-memory triple id used as the delta-flush upsert key).
    ``confidence`` is coerced to float defensively; everything else is the
    raw value or NULL. The full dict lands in ``data`` for byte-identical
    reconstruction.
    """
    try:
        conf = float(t.get("confidence") or 0.0)
    except (TypeError, ValueError):
        conf = 0.0
    _jid = t.get("id")
    return (
        int(_jid) if isinstance(_jid, int) or (isinstance(_jid, str) and _jid.isdigit()) else None,
        str(t.get("subject") or ""),
        str(t.get("predicate") or ""),
        t.get("object"),
        t.get("object_literal"),
        str(t.get("status") or "active"),
        str(t.get("epistemic_status") or ""),
        str(t.get("authority") or ""),
        str(t.get("system_layer") or "neocortical"),
        t.get("episode_id"),
        t.get("valid_from"),
        t.get("valid_until"),
        t.get("t_created"),
        t.get("t_expired"),
        conf,
        json.dumps(t, separators=(",", ":"), ensure_ascii=False),
    )


# Shared INSERT statements + row builders — used by BOTH the async backfill
# (boot, this module) and the sync sink (runtime, infra/sqlite_graph_sink.py)
# so the table shape has one source of truth.
INSERT_ENTITY_SQL = (
    "INSERT INTO entities (slug, canonical_name, entity_type, authority, status, data) "
    "VALUES (?, ?, ?, ?, ?, ?)"
)
INSERT_ALIAS_SQL = (
    "INSERT OR IGNORE INTO entity_aliases (slug, alias_lower, alias) VALUES (?, ?, ?)"
)
INSERT_TRIPLE_SQL = (
    # INSERT OR REPLACE keyed on the UNIQUE json_id: a full backfill (empty
    # table) plain-inserts; a delta flush upserts the single changed row
    # without disturbing sibling processes' rows. json_id is the leading value.
    "INSERT OR REPLACE INTO triples (json_id, subject, predicate, object, object_literal, status, "
    "epistemic_status, authority, system_layer, episode_id, valid_from, valid_until, "
    "t_created, t_expired, confidence, data) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
DELETE_TRIPLE_SQL = "DELETE FROM triples WHERE json_id = ?"
INSERT_OR_REPLACE_ENTITY_SQL = (
    "INSERT OR REPLACE INTO entities (slug, canonical_name, entity_type, authority, status, data) "
    "VALUES (?, ?, ?, ?, ?, ?)"
)
DELETE_ENTITY_SQL = "DELETE FROM entities WHERE slug = ?"
DELETE_ALIAS_FOR_SLUG_SQL = "DELETE FROM entity_aliases WHERE slug = ?"


def build_entity_rows(entities: dict | None) -> tuple[list, list, int]:
    """Build ``(entity_rows, alias_rows, entities_skipped)`` for bulk insert.

    Aliases are flattened + lower-deduped per entity. Non-dict entity values
    and blank/non-string aliases are skipped (entities counted in the int).
    """
    entity_rows: list[tuple] = []
    alias_rows: list[tuple] = []
    skipped = 0
    for slug, ent in (entities or {}).items():
        if not isinstance(ent, dict):
            skipped += 1
            continue
        entity_rows.append(_entity_row(str(slug), ent))
        seen: set[str] = set()
        for alias in ent.get("aliases") or []:
            if not isinstance(alias, str) or not alias.strip():
                continue
            low = alias.lower()
            if low in seen:
                continue
            seen.add(low)
            alias_rows.append((str(slug), low, alias))
    return entity_rows, alias_rows, skipped


def build_triple_rows(triples: list | None) -> tuple[list, int]:
    """Build ``(triple_rows, triples_skipped)`` for bulk insert.

    Non-dict triple items are skipped (counted in the int).
    """
    triple_rows: list[tuple] = []
    skipped = 0
    for t in triples or []:
        if not isinstance(t, dict):
            skipped += 1
            continue
        triple_rows.append(_triple_row(t))
    return triple_rows, skipped


async def backfill_graph_to_sqlite(
    db: aiosqlite.Connection,
    *,
    entities: dict | None,
    triples: list | None,
    batch_size: int = 1000,
) -> dict:
    """Materialize the JSON graph (entities + triples) into graph.db.

    TRUNCATE-then-load: clears the three tables then bulk-inserts from the
    parsed JSON. Idempotent — re-running converges to (SQLite == JSON),
    which is the correct semantic while JSON is still the source of truth
    (Phase 1 dual-write soak). Atomic: the whole reload is one transaction,
    so a crash mid-load leaves the prior state intact.

    Pure over parsed data — the caller loads ``entities.json`` /
    ``triples.json`` (via the existing VaultReader resolve→read_text path)
    and passes the parsed structures. Keeps this trivially testable.

    Conservative on malformed input: a non-dict entity value or a non-dict
    triple item is skipped (counted), never raised. ``entities=None`` /
    ``triples=None`` / empty are valid (fresh vault) and contribute zeros.

    Returns::

        {
            "entities_loaded": int,
            "aliases_loaded": int,
            "triples_loaded": int,
            "entities_skipped": int,
            "triples_skipped": int,
        }
    """
    report = {
        "entities_loaded": 0,
        "aliases_loaded": 0,
        "triples_loaded": 0,
        "entities_skipped": 0,
        "triples_skipped": 0,
    }

    await db.execute("BEGIN")
    try:
        # TRUNCATE — clear the projection before re-materializing.
        await db.execute("DELETE FROM entity_aliases")
        await db.execute("DELETE FROM entities")
        await db.execute("DELETE FROM triples")

        # entities + aliases (OR IGNORE on aliases collapses a duplicate
        # (slug, alias_lower) rather than aborting the batch).
        entity_rows, alias_rows, report["entities_skipped"] = build_entity_rows(entities)
        for i in range(0, len(entity_rows), batch_size):
            await db.executemany(INSERT_ENTITY_SQL, entity_rows[i : i + batch_size])
        report["entities_loaded"] = len(entity_rows)
        for i in range(0, len(alias_rows), batch_size):
            await db.executemany(INSERT_ALIAS_SQL, alias_rows[i : i + batch_size])
        report["aliases_loaded"] = len(alias_rows)

        # triples
        triple_rows, report["triples_skipped"] = build_triple_rows(triples)
        for i in range(0, len(triple_rows), batch_size):
            await db.executemany(INSERT_TRIPLE_SQL, triple_rows[i : i + batch_size])
        report["triples_loaded"] = len(triple_rows)

        await db.commit()
    except Exception:
        await db.rollback()
        log.exception("graph backfill failed; rolled back, prior state intact")
        raise

    return report


def load_graph_json(
    entities_path: Path,
    triples_path: Path,
) -> tuple[dict, list]:
    """Read the on-disk JSON source of truth into parsed structures.

    Sync — the caller invokes it via ``asyncio.to_thread`` so the (few-MB)
    ``json.loads`` doesn't block the event loop. Returns
    ``(entities_dict, triples_list)`` for :func:`backfill_graph_to_sqlite`.

    Fail-soft per file: a missing file (fresh vault) → empty; an unreadable
    or corrupt-JSON file → logged + empty for THAT file. A wrong-shape root
    (entities not a dict / triples not a list) → empty for that file. Never
    raises — graph.db materialization is additive and must never break boot.
    """
    entities: dict = {}
    triples: list = []

    try:
        if entities_path.exists():
            parsed = json.loads(entities_path.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                entities = parsed
            else:
                log.warning(
                    "graph entities.json root is %s, expected dict; treating as empty",
                    type(parsed).__name__,
                )
    except Exception:
        log.exception("failed to read/parse %s; treating entities as empty", entities_path)

    try:
        if triples_path.exists():
            parsed_t = json.loads(triples_path.read_text(encoding="utf-8"))
            if isinstance(parsed_t, list):
                triples = parsed_t
            else:
                log.warning(
                    "graph triples.json root is %s, expected list; treating as empty",
                    type(parsed_t).__name__,
                )
    except Exception:
        log.exception("failed to read/parse %s; treating triples as empty", triples_path)

    return entities, triples
