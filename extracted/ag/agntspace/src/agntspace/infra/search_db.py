"""vault_search.db — unified vector + FTS store (SQL-primary storage Phase 2).

The `sqlite-vec` `vec0` vector table + FTS5 + index bookkeeping live in a
dedicated `vault_search.db` — its own writer lock, per the per-substrate-lock
convention that gave the graph its own `graph.db`.

**State (retire complete, 2026-07-23):** this is the SOLE search store. Every
read (hybrid / semantic / FTS) serves from it, and the index pipelines
(`VaultSearch.index_vault` / `VaultEmbeddings.index_vault` + the message
indexers) maintain it with self-contained skip-state (`fts_index` /
`vec_index`) — an EMPTY vault_search.db is fully repopulated by the pipelines
themselves, which is what replaced the boot backfill this module used to carry.
The agntspace.db copies (`vault_fts` / `vault_index` / `vault_embeddings` /
`vault_embedding_meta`) are no longer read or written; their DDL survives one
release (Requirement #1: never delete the substrate in the release that stops
using it) and a gated boot migration drops them next.

**Degraded mode, not a fallback.** `sqlite-vec` (MIT, Tier-1 clean) is a BASE
dependency since retire slice 6.0, but the runtime gate stays: some distro
Pythons build stdlib `sqlite3` without extension loading, and musllinux /
win_arm64 have no wheel. On those installs `sqlite_vec_available()` returns
False, the store is staged WITHOUT the vec0 table (`fts_docs` / `fts_index` are
stdlib FTS5), and semantic/hybrid degrade to KEYWORD-ONLY — the product
regression the owner signed off on 2026-07-13 (Design Decision A). Boot is
never blocked.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path

import aiosqlite

from agntspace.infra.database import resilient_connect

log = logging.getLogger(__name__)

# Embedding dimensionality — bge-m3 (the default in vault/embeddings.py). The
# vec0 column width is fixed at table-create time; a model swap to a different
# dim requires a rebuild (tracked via search_meta.embed_model).
EMBED_DIM = 1024

# vec0 stores the vector; the ``+``-prefixed auxiliary columns ride alongside so
# a KNN result carries provenance (path/chunk_index/hash) without a second join.
#
# ``distance_metric=cosine`` is load-bearing (slice 2.2): ranking is COSINE
# (vault/embeddings.py:_cosine is the reference the KNN test pins against), but vec0's
# default ``ORDER BY distance`` is L2/Euclidean. An L2 table would give subtly
# wrong neighbour ordering once a slice reads vec_chunks. The slice-2.1 table
# was created with the default L2 metric; ``init_search_schema`` migrates it
# (drop-then-recreate — safe, the table is empty + unread) via the marker below.
_COSINE_MARKER = "distance_metric=cosine"

# Source-migration prerequisite (2026-07-10): vec_chunks carries the chunk TEXT
# alongside the vector, so the store serves chunk-level semantic/hybrid results
# WITHOUT borrowing doc-level text from fts_docs — which is what let it become
# the SOLE source when the retire dropped agntspace.db's vault_embeddings. A
# pre-chunk_text table (schema 2.2) is drop-then-recreated by the migration
# below (which now also clears vec_index so the pipeline re-embeds — see
# _migrate_to_cosine_metric).
_CHUNK_TEXT_MARKER = "+chunk_text"

# The FTS5 corpus. Named ``fts_docs`` (NOT ``vault_fts``, the retired
# agntspace.db table it grew out of) so the same table name never lives in two DB files — the
# DB-isolation invariant (tests/arch/test_db_table_isolation.py) — exactly like
# the vec0 data moved from ``vault_embeddings`` blobs into a differently-named
# ``vec_chunks``. per-document (path,title,content), not chunked.
_FTS_TOKENIZE = "porter unicode61"

# Schema split (retire slice 6.0, Design Decision A — approved 2026-07-13):
# the vec0 virtual table needs the sqlite-vec extension; EVERYTHING ELSE is
# stdlib SQLite (FTS5 + plain tables). Staging them separately lets a
# no-sqlite-vec install (musllinux / extension-loading-disabled interpreter)
# still get a working keyword-search store — the degraded mode that replaced
# the legacy fallback the retire removed.
_VEC_DDL: tuple[str, ...] = (
    f"""CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks USING vec0(
        embedding float[{EMBED_DIM}] {_COSINE_MARKER},
        +path TEXT,
        +chunk_index INTEGER,
        +content_hash TEXT,
        +chunk_text TEXT
    )""",
)
_PLAIN_DDL: tuple[str, ...] = (
    f"""CREATE VIRTUAL TABLE IF NOT EXISTS fts_docs USING fts5(
        path,
        title,
        content,
        tokenize='{_FTS_TOKENIZE}'
    )""",
    # Source-migration step 4b (2026-07-12): the mirror's OWN index bookkeeping,
    # making vault_search.db self-contained — maintainable + rebuildable by the
    # index pipelines alone. ``fts_index``
    # carries the FTS corpus's skip-state (and the
    # frontmatter slug the SQL read path joins for wiki routing); ``vec_index``
    # is the per-path skip-state for ``vec_chunks`` (a small real table is
    # cheaper than full-scanning a vec0 virtual table). Distinct names from the
    # retired agntspace.db tables per the DB-isolation invariant.
    """CREATE TABLE IF NOT EXISTS fts_index (
        path         TEXT PRIMARY KEY,
        title        TEXT,
        content_hash TEXT NOT NULL DEFAULT '',
        slug         TEXT DEFAULT '',
        mtime_ns     INTEGER DEFAULT 0,
        indexed_at   TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS vec_index (
        path         TEXT PRIMARY KEY,
        content_hash TEXT NOT NULL DEFAULT '',
        indexed_at   TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS search_meta (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""",
)


@lru_cache(maxsize=1)
def sqlite_vec_available() -> bool:
    """True iff `sqlite-vec` is importable AND loadable on this interpreter's
    sqlite3 build (some builds disable extension loading). Checked once + cached.

    Never raises — a False return means "stage keyword-only (no vec0 table)".
    """
    import sqlite3

    try:
        import sqlite_vec
    except Exception:
        log.info(
            "sqlite-vec not installed — vault_search.db stages without vec0; "
            "search degrades to keyword-only (no semantic/hybrid)."
        )
        return False
    try:
        conn = sqlite3.connect(":memory:")
        try:
            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.execute("SELECT vec_version()").fetchone()
        finally:
            conn.close()
        return True
    except Exception:
        log.warning(
            "sqlite-vec installed but not loadable on this sqlite3 build — vec0 "
            "table not staged; search degrades to keyword-only.",
            exc_info=True,
        )
        return False


async def _load_vec(db: aiosqlite.Connection) -> None:
    """Load the sqlite-vec extension onto an open aiosqlite connection."""
    import sqlite_vec

    await db.enable_load_extension(True)
    await db.load_extension(sqlite_vec.loadable_path())
    await db.enable_load_extension(False)


async def get_search_db(
    search_path: Path, *, with_vec: bool | None = None,
) -> aiosqlite.Connection:
    """Open vault_search.db with the standard PRAGMA discipline (same shape as
    get_graph_db). ``with_vec`` (default: ``sqlite_vec_available()``) gates
    loading the vec0 extension — retire slice 6.0: a no-vec install opens the
    store for its plain-SQLite tables (keyword search) without the extension.
    """
    if with_vec is None:
        with_vec = sqlite_vec_available()
    search_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): rollback-on-failed-statement guard —
    # see ResilientConnection in infra/database.py (wedge incident).
    db = await resilient_connect(search_path)
    db.row_factory = aiosqlite.Row
    if with_vec:
        await _load_vec(db)
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA busy_timeout=30000")
    await db.execute("PRAGMA synchronous=NORMAL")
    await db.execute("PRAGMA wal_autocheckpoint=200")
    # One-time WAL checkpoint(TRUNCATE) on open reclaims a prior run's bloated
    # WAL (PASSIVE autocheckpoint above moves frames INTO the main DB but never
    # SHRINKS the -wal file; it can balloon to hundreds of MB — 399/573 MB
    # observed 2026-07-09 — and deadlock the next cold boot's index pass).
    # ** Gated to the single-process case only. ** Under the multiplexer THREE
    # processes open this DB near-simultaneously; a TRUNCATE then hits
    # SQLITE_BUSY on the others' read-marks AND blocks up to busy_timeout (30 s),
    # so it can't reclaim and only SLOWS the boot. The multiplexed reclaim runs
    # once in the start-all LAUNCHER before it spawns the children
    # (``truncate_search_wal``) — the only guaranteed single-connection moment.
    # Matches the research_persistence / get_audit_db on-open pattern for the
    # singleton path. Fail-soft.
    if os.environ.get("AGNTSPACE_MULTIPLEXED") != "1":
        try:
            await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            log.debug(
                "vault_search.db wal_checkpoint(TRUNCATE) on open failed (non-fatal)",
                exc_info=True,
            )
    await db.commit()
    return db


async def open_search_db_ephemeral(
    search_path: Path, *, readonly: bool = True,
) -> aiosqlite.Connection:
    """Open a SHORT-LIVED vault_search.db connection for the worker/scheduler
    processes (source-migration step 3).

    Those processes must not hold a persistent connection — an idle read-mark
    in the -shm blocks the web process's periodic ``wal_checkpoint(TRUNCATE)``
    and the WAL balloons (the contention the web-only gate fixed). Instead
    they open one of these around a single query (``readonly=True``) or one
    index pass's write-through (``readonly=False``), then close it — marks
    exist only during brief activity.

    Deliberately does NO schema work: ``mode=ro`` / ``mode=rw`` URIs can never
    CREATE the file, and no DDL runs here — the web process owns migrations
    (the multi-process DROP+recreate race, 2026-07-11). A missing/unstaged
    file raises ``sqlite3.OperationalError`` — callers catch and degrade to no
    results for that query. No on-open WAL truncate either (that's the launcher's /
    web's job; an ephemeral client must not stall on other holders' marks).
    """
    uri = search_path.resolve().as_uri() + ("?mode=ro" if readonly else "?mode=rw")
    db = await resilient_connect(uri, uri=True)
    try:
        db.row_factory = aiosqlite.Row
        # Retire slice 6.0: vec0 loads only when available — a no-vec install
        # still serves keyword search from the plain-SQLite tables.
        if sqlite_vec_available():
            await _load_vec(db)
        await db.execute(f"PRAGMA busy_timeout={5000 if readonly else 30000}")
        if not readonly:
            await db.execute("PRAGMA synchronous=NORMAL")
    except BaseException:
        await db.close()
        raise
    return db


def truncate_search_wal(db_path: str | Path) -> tuple[int, int, int] | None:
    """Synchronous, dependency-free WAL reclaim for vault_search.db.

    Called by the ``start-all`` launcher BEFORE it spawns the three multiplexed
    children — the only single-connection moment where ``wal_checkpoint(TRUNCATE)``
    is guaranteed to reclaim a prior run's bloated -wal file. (Once the three
    children are up, each holds a read-mark and a TRUNCATE from any of them —
    or from the periodic task — hits SQLITE_BUSY, so the file never shrinks and
    the cold-boot index pass deadlocks racing it.)

    Plain ``sqlite3`` — a WAL checkpoint is a file-level op that never touches
    the ``vec0`` virtual table, so the ``sqlite-vec`` extension is NOT needed
    (proven live: the 399/573 MB manual reclaims used plain sqlite3). Short
    ``busy_timeout`` so a mid-restart overlap with a still-dying old daemon
    doesn't stall the launch. Returns SQLite's ``(busy, log, checkpointed)`` or
    ``None`` (missing file / error). **Never raises.**
    """
    import sqlite3

    p = Path(db_path)
    if not p.exists():
        return None
    try:
        con = sqlite3.connect(str(p), timeout=5)
        try:
            con.execute("PRAGMA busy_timeout=3000")
            row = con.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            con.commit()
            return tuple(row) if row else None  # type: ignore[return-value]
        finally:
            con.close()
    except Exception:
        log.debug("truncate_search_wal failed (non-fatal) for %s", p, exc_info=True)
        return None


async def checkpoint_wal(db: aiosqlite.Connection) -> tuple[int, int, int] | None:
    """Best-effort ``PRAGMA wal_checkpoint(TRUNCATE)`` on an already-open
    connection.

    Returns SQLite's ``(busy, log_frames, checkpointed)`` row, or ``None`` on
    failure / empty result. **Never raises.** The periodic checkpoint task
    calls this on the long-lived mirror connection so the vault_search.db WAL
    can't balloon during a session (heavy re-embed / dual-writes) and deadlock
    the next cold boot — the runtime companion to the on-open TRUNCATE above.
    A ``busy`` (non-zero first element) result is expected when another of the
    multiplexed processes holds a read-mark; the next tick retries.
    """
    try:
        cur = await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        row = await cur.fetchone()
        await cur.close()
        await db.commit()
        return tuple(row) if row else None  # type: ignore[return-value]
    except Exception:
        log.debug(
            "vault_search.db periodic wal_checkpoint(TRUNCATE) failed (non-fatal)",
            exc_info=True,
        )
        return None


async def _migrate_to_cosine_metric(db: aiosqlite.Connection) -> bool:
    """Drop-and-recreate ``vec_chunks`` when its schema is out of date, so the
    ``CREATE`` below re-materializes it correctly.

    Two triggers:
      * **L2-era table** (slice 2.1, default metric) — the legacy search ranks
        by cosine, so an L2 table would rank neighbours subtly wrong.
      * **pre-chunk_text table** (schema 2.2) — the source migration adds a
        ``+chunk_text`` aux column so the mirror can serve chunk-level text
        (and later become the sole source); an old table without it is dropped.

    Dropping the vectors REQUIRES clearing ``vec_index`` in the same
    transaction. Before the retire this was optional — the boot backfill
    repopulated ``vec_chunks`` from ``vault_embeddings``, so a stale skip-state
    was harmless. There is no such source any more: ``vec_index`` IS the
    pipeline's skip-state, so leaving rows that claim "path X is embedded at
    hash H" against a table with no vectors makes ``index_vault`` skip every
    path and semantic search return nothing, silently and permanently. Clearing
    it costs a re-embed (~2.5 h on a large vault, in the background, keyword
    search unaffected) and is the only correct behaviour.

    Returns True iff a legacy table was dropped. Never raises — a detection
    failure leaves the existing table in place (the parity test is the
    backstop)."""
    try:
        cur = await db.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='vec_chunks'"
        )
        row = await cur.fetchone()
        await cur.close()
    except Exception:
        return False
    if row is None:
        return False  # fresh DB — the cosine CREATE makes it correct directly
    existing_sql = (row[0] or "").lower()
    if _COSINE_MARKER in existing_sql and _CHUNK_TEXT_MARKER in existing_sql:
        return False  # already cosine + carries chunk_text — nothing to migrate
    reason = (
        "add chunk_text column"
        if _COSINE_MARKER in existing_sql
        else "L2->cosine metric"
        if _CHUNK_TEXT_MARKER in existing_sql
        else "L2->cosine + chunk_text"
    )
    # vec0's DROP cleans up its shadow tables (vec_chunks_chunks/_rowids/…) too.
    await db.execute("DROP TABLE vec_chunks")
    # Same transaction: the skip-state must never outlive the vectors it
    # describes (see the docstring — this is what makes the re-embed happen).
    # Tolerate its absence: a DB staged before vec_index existed has no
    # skip-state to clear, and this function must never raise into boot.
    try:
        await db.execute("DELETE FROM vec_index")
    except Exception:
        log.debug("vec_index clear skipped (table absent)", exc_info=True)
    await db.commit()
    log.warning(
        "vault_search.db: recreating vec_chunks (%s) and clearing vec_index — "
        "the vault will be re-embedded in the background. Keyword search is "
        "unaffected; semantic results return as the re-embed progresses.",
        reason,
    )
    return True


async def init_search_schema(
    db: aiosqlite.Connection, *, embed_model: str = "", with_vec: bool | None = None,
) -> None:
    """Create the store's tables. Idempotent (IF NOT EXISTS). Records the
    embed model + dim in ``search_meta`` so a future model/dim swap is detectable
    (VaultEmbeddings.init_schema reads it and wipes on mismatch).

    ``with_vec`` (default: ``sqlite_vec_available()``) gates the vec0 virtual
    table — the schema split of retire slice 6.0. A no-vec install stages the
    plain-SQLite tables only (fts_docs/fts_index/vec_index/search_meta), which
    is everything keyword search needs; the connection must have been opened
    with the same ``with_vec`` (see ``get_search_db``)."""
    if with_vec is None:
        with_vec = sqlite_vec_available()
    if with_vec:
        await _migrate_to_cosine_metric(db)
        for stmt in _VEC_DDL:
            await db.execute(stmt)
    for stmt in _PLAIN_DDL:
        await db.execute(stmt)
    await db.execute(
        "INSERT INTO search_meta(key, value) VALUES('embed_dim', ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (str(EMBED_DIM),),
    )
    if embed_model:
        await db.execute(
            "INSERT INTO search_meta(key, value) VALUES('embed_model', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (embed_model,),
        )
    await db.commit()


async def ensure_search_db(search_path: Path, *, embed_model: str = "") -> bool:
    """Boot helper: create vault_search.db + its schema. Returns True when the
    store is staged, False on failure. **Never raises** — a failure leaves this
    process without search until the next boot retries.

    Retire slice 6.0: no longer gated on sqlite-vec — a no-vec install stages
    the plain-SQLite tables (fts_docs/fts_index/vec_index/search_meta), which
    is everything keyword search needs; the vec0 table is added only when the
    extension is loadable (and appears automatically on a later boot if the
    install gains it — the DDL is idempotent).
    """
    try:
        db = await get_search_db(search_path)
        try:
            await init_search_schema(db, embed_model=embed_model)
        finally:
            await db.close()
        return True
    except Exception:
        log.exception(
            "vault_search.db init failed — search is unavailable in this "
            "process. Will retry next boot."
        )
        return False


async def _get_search_meta(db: aiosqlite.Connection, key: str) -> str | None:
    try:
        cur = await db.execute("SELECT value FROM search_meta WHERE key = ?", (key,))
        row = await cur.fetchone()
        await cur.close()
        return row[0] if row else None
    except Exception:
        return None


async def _set_search_meta(db: aiosqlite.Connection, key: str, value: str) -> None:
    try:
        await db.execute(
            "INSERT INTO search_meta(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
    except Exception:
        log.debug("search_meta set failed for %s (non-fatal)", key, exc_info=True)


# ── Retire slice 6.3 — drop the dead legacy search tables from agntspace.db ──
#
# The four tables the Phase-2 retire stopped using (2026-07-23). Their DDL
# survived one release in infra/database.py per Requirement #1 (never delete the
# substrate in the release that flips the read); this migration removes them in
# the NEXT release, gated on a populated store. `vault_fts` is an FTS5 virtual
# table — its DROP cleans up the shadow tables; `vault_embeddings`'s idx_emb_path
# index drops with the table.
_LEGACY_SEARCH_TABLES: tuple[str, ...] = (  # arch:deterministic — fixed schema identifiers (the four retired agntspace.db tables to drop), not tunable strategy
    "vault_fts",
    "vault_embeddings",
    "vault_embedding_meta",
    "vault_index",
)
_LEGACY_DROPPED_SENTINEL = "legacy_dropped"


async def _table_exists(db: aiosqlite.Connection, name: str) -> bool:
    cur = await db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1", (name,)
    )
    row = await cur.fetchone()
    await cur.close()
    return row is not None


async def _count_rows(db: aiosqlite.Connection, table: str) -> int:
    # `table` is ALWAYS a fixed literal from this module (never user input), so
    # the interpolation is injection-safe.
    cur = await db.execute(f"SELECT COUNT(*) FROM {table}")
    row = await cur.fetchone()
    await cur.close()
    return int(row[0]) if row else 0


async def _legacy_tables_present(db: aiosqlite.Connection) -> list[str]:
    """Which of the four legacy tables still exist in agntspace.db. This
    presence check IS the migration's idempotency — it converges to a no-op
    once the tables are gone, independent of the sentinel."""
    placeholders = ",".join("?" * len(_LEGACY_SEARCH_TABLES))
    cur = await db.execute(
        f"SELECT name FROM sqlite_master WHERE type='table' AND name IN ({placeholders})",
        _LEGACY_SEARCH_TABLES,
    )
    rows = await cur.fetchall()
    await cur.close()
    return [r[0] for r in rows]


async def _store_populated(search_path: Path) -> bool:
    """True iff vault_search.db can currently serve — the guard that stops the
    drop from firing against an EMPTY mirror (the rollback path). `fts_docs`
    must hold rows (keyword mirror populated); `vec_chunks`, when the install
    has vec0, must too (its blobs are the embedding rebuild path). ANY
    uncertainty resolves to False — never drop what we cannot confirm is safe."""
    if not search_path.exists():
        return False
    try:
        db = await get_search_db(search_path)
    except Exception:
        return False
    try:
        if not await _table_exists(db, "fts_docs") or await _count_rows(db, "fts_docs") <= 0:
            return False
        # vec_chunks exists only on a vec-capable install; when present it must
        # also be populated (counting it needs the vec0 extension get_search_db
        # loads — a can't-count here means we can't confirm, so defer).
        if await _table_exists(db, "vec_chunks") and await _count_rows(db, "vec_chunks") <= 0:
            return False
        return True
    except Exception:
        log.debug("6.3 legacy-drop: populated check failed (non-fatal)", exc_info=True)
        return False
    finally:
        await db.close()


def _unlink_hnsw_sidecar(internal_dir: Path) -> None:
    """Remove the retired hnswlib ANN sidecar (`vault_embeddings.hnsw` + its
    `.meta.json`), plus any other `*.hnsw` / `*.hnsw.meta.json` left in the
    agntspace internal dir. Best-effort filesystem cleanup — the ANN code was
    deleted in the retire, so these files are orphaned dead weight."""
    try:
        targets = [
            *internal_dir.glob("*.hnsw"),
            *internal_dir.glob("*.hnsw.meta.json"),
        ]
    except Exception:
        return
    for f in targets:
        try:
            f.unlink()
            log.info("6.3 legacy-drop: removed retired ANN sidecar %s", f.name)
        except Exception:
            log.debug("6.3 legacy-drop: could not unlink %s (non-fatal)", f, exc_info=True)


async def drop_legacy_search_tables(
    shared_db: aiosqlite.Connection,
    search_path: Path,
    *,
    version: str,
) -> bool:
    """Retire slice 6.3: drop the four dead legacy search tables (vault_fts /
    vault_index / vault_embeddings / vault_embedding_meta) from agntspace.db,
    plus unlink any leftover hnswlib ANN sidecar.

    Three-layer defense (plan STEP 6.3):
      1. an arch test asserts zero source references to the four tables remain;
      2. a `search_meta.legacy_dropped=<version>` sentinel records the sweep;
      3. THIS function re-checks table presence every boot — the presence check
         IS the idempotency, so it converges even if the sentinel write is lost.

    GATED on a populated vault_search.db (`_store_populated`): the drop never
    fires while the mirror is empty, because an empty mirror rebuilds from files
    and — until it has — the legacy rows are the only other copy. The CALLER
    gates on WEB/SINGLETON (`should_serve_http`): a destructive DDL must not race
    across the three multiplexed processes.

    Never raises into boot. Returns True iff it dropped a table this call."""
    try:
        present = await _legacy_tables_present(shared_db)
    except Exception:
        log.debug("6.3 legacy-drop: presence check failed (non-fatal)", exc_info=True)
        return False
    if not present:
        return False  # already clean — the convergent idempotency

    if not await _store_populated(search_path):
        log.info(
            "6.3 legacy-drop deferred — vault_search.db not populated yet; the "
            "legacy tables stay as the rebuild path until the mirror fills."
        )
        return False

    try:
        for table in present:
            # `present` is drawn from the fixed _LEGACY_SEARCH_TABLES allowlist.
            await shared_db.execute(f"DROP TABLE IF EXISTS {table}")
        await shared_db.commit()
    except Exception:
        log.warning(
            "6.3 legacy-drop: DROP failed (non-fatal — retries next boot)",
            exc_info=True,
        )
        return False

    _unlink_hnsw_sidecar(search_path.parent)

    # Sentinel — a best-effort audit record; the presence check above is the
    # real idempotency, so a failed write only costs one redundant no-op boot.
    try:
        sdb = await get_search_db(search_path)
        try:
            await _set_search_meta(sdb, _LEGACY_DROPPED_SENTINEL, version)
            await sdb.commit()
        finally:
            await sdb.close()
    except Exception:
        log.debug("6.3 legacy-drop: sentinel write skipped (non-fatal)", exc_info=True)

    log.warning(
        "Retire slice 6.3: dropped %d legacy search table(s) from agntspace.db "
        "(%s). Search has served entirely from vault_search.db since the "
        "Phase-2 retire; these were redundant copies.",
        len(present), ", ".join(present),
    )
    return True
