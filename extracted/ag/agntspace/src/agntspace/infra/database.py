"""SQLite database connection and schema management.

VAULT ISOLATION: each vault owns its own database at
root_dir/agntspace/agntspace.db. Conversations, decisions, dispatch logs,
canvas items — everything vault-specific — lives inside the vault folder
and travels with it. Switching vaults naturally switches databases.

The old shared location (~/.agntspace/agntspace.db) is migrated once on
first boot via ``_migrate_shared_db()`` in main.py.
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from pathlib import Path

import aiosqlite

log = logging.getLogger(__name__)


class ResilientConnection(aiosqlite.Connection):
    """aiosqlite connection that a failed statement can never wedge.

    THE BUG CLASS THIS KILLS (2026-07-14 boot-race incident, reproduced +
    test-locked in ``tests/unit/infra/test_db_wedge_guard.py``):

    aiosqlite inherits sqlite3's LEGACY isolation (``isolation_level=""``),
    which issues an implicit ``BEGIN DEFERRED`` before every DML statement.
    If that statement then FAILS — the canonical case is ``database is
    locked`` after the 30 s busy_timeout expires under multi-process boot
    contention — the implicit transaction is left OPEN, because nothing in
    the sqlite3 module rolls back on statement error. From that moment:

      1. the next SELECT on the connection pins a read snapshot INSIDE the
         dangling transaction,
      2. sibling processes keep advancing the WAL past that snapshot,
      3. every subsequent write on the connection fails INSTANTLY with
         ``database is locked`` (SQLITE_BUSY_SNAPSHOT — the busy handler is
         bypassed because retrying can't help while the stale snapshot is
         held), while reads keep serving the frozen snapshot.

    Observed live: web-process agntspace.db wedged for 13 minutes
    (multiplexer boot 11:58:26Z → restart 12:11:35Z), chat turns crashing at
    ``ConversationMemory.add_message``, PATCH title 500 in 14 ms, the
    pairing poll logging its 1010th instant lock error. The same class hit
    automation.db on 2026-07-13 (ProcessRegistry heartbeat + cron loop).

    THE FIX: every operation on an aiosqlite connection — execute,
    executemany, executescript, commit, and all cursor fetches — funnels
    through the single ``Connection._execute`` chokepoint, which queues a
    callable onto the connection's dedicated worker thread. We wrap that
    callable so that when it raises ``sqlite3.OperationalError`` and the
    raw connection is left inside a transaction, we ROLL BACK *on the
    worker thread, before re-raising* — atomically, so no other queued
    statement can slip into the poisoned transaction first. The caller
    still sees the original exception; the connection is simply never left
    dirty. A failed write degrades to one failed request/tick instead of a
    dead process.

    Scope note: only ``OperationalError`` triggers the rollback. That is
    exactly the class where the statement failed to acquire the write lock
    (leaving a read-snapshot transaction that wedges). ``IntegrityError``
    etc. are left to caller semantics — they don't produce the wedge.

    Version coupling: overrides the private ``_execute`` (aiosqlite 0.22.x).
    The wedge tests exercise the override end-to-end, so an aiosqlite
    upgrade that renames the internal fails the suite loudly instead of
    silently dropping the guard.
    """

    async def _connect(self):
        """Deterministic teardown when the CONNECT itself fails.

        aiosqlite 0.22.x's ``_connect`` calls ``stop()`` on failure but
        DISCARDS the future ``stop()`` returns, so the worker thread is
        still draining ``close_and_stop`` when the exception reaches the
        caller. If the caller's event loop then closes promptly — the
        canonical case is a test whose loop pytest-asyncio tears down right
        after ``pytest.raises`` — the thread's final
        ``call_soon_threadsafe`` hits a closed loop and dies with an
        unhandled ``RuntimeError('Event loop is closed')``. That is not
        theoretical: it red-lit CI on 2026-08-21 (a missing-file
        ``mode=ro`` open in test_search_mirror_ephemeral leaked its worker
        into the NEXT test, which the conftest leak-guard then failed).
        Joining the worker BEFORE re-raising means its final ack posts to a
        loop that is still alive, and a failed connect never leaks a
        thread. Same version-coupling note as ``_execute`` below: this
        overrides a private (aiosqlite 0.22.x), and the regression test
        pins the guarantee so an upstream rename fails loudly.
        """
        try:
            return await super()._connect()
        except BaseException:
            thread = self._thread
            if thread.is_alive():
                # Off the loop — join can wait on queued work. Bounded so a
                # pathological hang degrades to the old race, never a wedge.
                await asyncio.to_thread(thread.join, 5.0)
            raise

    async def _execute(self, fn, *args, **kwargs):
        def _guarded():
            try:
                return fn(*args, **kwargs)
            except sqlite3.OperationalError:
                raw = self._connection
                try:
                    if raw is not None and raw.in_transaction:
                        raw.rollback()
                        log.warning(
                            "ResilientConnection: statement failed with an "
                            "OperationalError inside an open transaction — "
                            "rolled back to prevent the SQLITE_BUSY_SNAPSHOT "
                            "connection wedge (fn=%r)",
                            fn,
                        )
                except Exception:
                    log.debug(
                        "ResilientConnection: recovery rollback failed",
                        exc_info=True,
                    )
                raise

        return await super()._execute(_guarded)


def resilient_connect(
    database: str | Path,
    *,
    uri: bool = False,
    iter_chunk_size: int = 64,
) -> ResilientConnection:
    """Drop-in replacement for :func:`aiosqlite.connect` returning a
    :class:`ResilientConnection`.

    Mirrors aiosqlite's own ``connect()`` factory (the connector runs on the
    connection's worker thread, so sqlite3's default ``check_same_thread=True``
    is satisfied). Every long-lived aiosqlite connection in AgntSpace MUST be
    opened through this factory — enforced by
    ``tests/arch/test_resilient_db_connections.py``.
    """

    def connector() -> sqlite3.Connection:
        return sqlite3.connect(str(database), uri=uri)

    return ResilientConnection(connector, iter_chunk_size)


async def transaction_watchdog(
    db: aiosqlite.Connection,
    *,
    name: str,
    interval: float = 30.0,
    strikes: int = 3,
) -> None:
    """Layer-2 safety net for the connection-wedge class: roll back a
    transaction that is stuck open with zero progress.

    The :class:`ResilientConnection` statement guard covers transactions
    poisoned by a FAILED statement. What it cannot see is a transaction whose
    statements all succeeded but whose owner never reached ``commit()`` — the
    canonical case is an asyncio task cancelled between ``execute`` and
    ``commit`` (shutdown races, WebSocket disconnects). Such a transaction
    holds the WAL write lock forever: every OTHER process's writes then burn
    their full 30 s busy_timeout and fail, and this process wedges the same
    way as the statement-failure case.

    Detection: sample ``in_transaction`` + ``total_changes`` every *interval*
    seconds. A transaction observed open for *strikes* consecutive samples
    with ``total_changes`` frozen is abandoned — no legitimate writer in this
    codebase sits inside a transaction for ~90 s making zero row changes (the
    longest observed healthy transaction is the ~3.4 s KB-compile commit).
    Response: log at ERROR (visible in errors.log + /logs) and roll back so
    both this connection and sibling processes recover without a restart.

    Structural safety net per Rule 12 — thresholds are deterministic
    plumbing, not strategy. Runs until cancelled (lifespan shutdown) or the
    connection closes.
    """
    stuck_ticks = 0
    last_changes = -1
    while True:
        await asyncio.sleep(interval)
        try:
            raw = db._connection  # noqa: SLF001 — None-safe closed-check
            if raw is None:
                return  # connection closed; nothing left to watch
            if raw.in_transaction:
                changes = raw.total_changes
                if changes == last_changes:
                    stuck_ticks += 1
                else:
                    stuck_ticks = 1
                    last_changes = changes
                if stuck_ticks >= strikes:
                    log.error(
                        "transaction_watchdog[%s]: transaction stuck open for "
                        "~%.0fs with no progress (total_changes=%d) — rolling "
                        "back to unwedge the connection. An abandoned "
                        "transaction here blocks every write on this "
                        "connection AND stalls sibling processes.",
                        name, stuck_ticks * interval, changes,
                    )
                    await db.rollback()
                    stuck_ticks = 0
                    last_changes = -1
            else:
                stuck_ticks = 0
                last_changes = -1
        except asyncio.CancelledError:
            raise
        except Exception:
            # Sampling must never kill the watchdog — a transient error on
            # one tick just means we look again next tick.
            log.debug(
                "transaction_watchdog[%s]: tick failed (non-fatal)",
                name, exc_info=True,
            )

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    token_count INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, created_at);

-- ── RETIRED SEARCH SUBSTRATE — DROPPED (retire slice 6.3, 2026-07-24) ──────
-- The four tables vault_fts / vault_index / vault_embeddings /
-- vault_embedding_meta are GONE. Search lives entirely in vault_search.db
-- (fts_docs / fts_index / vec_chunks / vec_index) since the Phase-2 retire;
-- these copies stopped being read or written a release earlier, survived one
-- release for rollback per Requirement #1, and are now removed. Fresh vaults
-- never create them; existing vaults drop them via the gated boot migration
-- ``drop_legacy_search_tables`` (infra/search_db.py), which fires
-- web/singleton-only once vault_search.db is confirmed populated. An arch test
-- (tests/arch/test_no_legacy_search_tables.py) asserts zero source references
-- remain. Do NOT re-add a CREATE here — that would resurrect the substrate the
-- migration exists to bury.

-- dispatch_log moved to audit.db in Stage B.2 round 4 (2026-05-05).
-- Schema is now owned by ``agent/orchestrator.py:init_dispatch_log_schema``.
-- Existing agntspace.db installs may still have the legacy table from
-- prior boots; the migration helper reads from it on first boot and the
-- table becomes stale thereafter. A far-future cleanup PR could DROP it.

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- Cross-process live-push signal (unified mirror, 2026-07-06). Channel
-- messages are stored by the SCHEDULER process; the chat WebSocket lives
-- in the WEB process. The scheduler INSERTs a row here after storing a
-- channel turn; the web process tails the table and pushes a reload frame
-- to any open socket for that conversation. SQLite (WAL) is the shared
-- cross-process substrate — same pattern as the work queue.
CREATE TABLE IF NOT EXISTS ws_push_signal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dm_allowlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    approved_at TEXT NOT NULL,
    UNIQUE(channel, sender_id)
);

CREATE TABLE IF NOT EXISTS dm_pairing (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    code TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE(channel, sender_id, code)
);

CREATE INDEX IF NOT EXISTS idx_dm_allowlist_lookup
    ON dm_allowlist(channel, sender_id);

CREATE TABLE IF NOT EXISTS canvas_items (
    id TEXT PRIMARY KEY,
    title TEXT DEFAULT '',
    content TEXT NOT NULL,
    content_type TEXT NOT NULL DEFAULT 'markdown',
    pinned INTEGER NOT NULL DEFAULT 0,
    collapsed INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    user_note TEXT DEFAULT '',
    pushed_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS canvas_snapshots (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    items_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

-- Regression tests: curated correlation_id chains the user wants to
-- preserve as expected-behavior baselines. Reuses the existing decision
-- log + correlation_id substrate; this table only adds the CURATION
-- layer (naming, description, archive, replay status tracking).
CREATE TABLE IF NOT EXISTS regression_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    correlation_id TEXT NOT NULL,
    captured_at TEXT NOT NULL,
    baseline_snapshot TEXT NOT NULL DEFAULT '{}',
    archived INTEGER NOT NULL DEFAULT 0,
    last_replay_correlation_id TEXT DEFAULT NULL,
    last_replay_status TEXT DEFAULT NULL,
    last_replay_at TEXT DEFAULT NULL,
    last_replay_diff TEXT DEFAULT NULL
);

CREATE INDEX IF NOT EXISTS idx_regression_correlation
    ON regression_tests(correlation_id);
CREATE INDEX IF NOT EXISTS idx_regression_archived
    ON regression_tests(archived, captured_at DESC);

-- scope_file_writes moved to audit.db in Stage B.2 round 3 (2026-05-05).
-- Schema is now owned by ``vault/scope_writes.py:_get_conn`` (the
-- ScopeWritesRecorder self-creates the table on first connection).
-- Existing agntspace.db installs may still have the legacy table from
-- prior boots; the migration helper reads from it on first boot and the
-- table becomes stale thereafter. A far-future cleanup PR could DROP it.
"""


async def get_db(db_path: Path) -> aiosqlite.Connection:
    """Open an async SQLite connection. Creates the file if needed."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # resilient_connect (2026-07-14): failed statements roll back their
    # implicit transaction instead of wedging the connection — see
    # ResilientConnection docstring for the SQLITE_BUSY_SNAPSHOT incident.
    db = await resilient_connect(db_path)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    # busy_timeout: wait up to 30 s for a write lock instead of failing
    # instantly with "database is locked". Bumped 5s → 30s on 2026-04-29
    # after a Telegram receipt was silently lost — KB compile pipeline
    # was holding the lock for ~3.4s during graph + entity_registry saves
    # combined with decision_log writes per structural triple, easily
    # exceeding the prior 5s window on heavy vaults. The receipt's ledger
    # commit + chat-mirror + merchant upsert all failed silently because
    # they shared the same locked DB. 30 s comfortably covers the longest
    # observed compile transactions on a 1700+ article vault. Trade-off:
    # a single hung transaction now blocks new writes for up to 30s
    # instead of 5s — but a hung transaction at that scale is a real
    # incident that surfaces via heartbeat anyway, NOT a quiet drop.
    # Critical because the vault writes through a SEPARATE
    # sqlite3.Connection in vault/scope_writes.py (also WAL) during
    # pipeline operations — WAL allows concurrent readers but only ONE
    # writer at a time, so without this pragma our async writes
    # (orchestrator dispatch log, work queue enqueue, decision log, cost
    # tracker) race the sync scope-writes connection and lose.
    await db.execute("PRAGMA busy_timeout=30000")
    # synchronous=NORMAL is the recommended pairing with WAL — still crash-
    # safe (no committed data lost), just skips extra fsyncs that FULL adds.
    # Cuts commit latency noticeably on Windows where fsync is expensive.
    await db.execute("PRAGMA synchronous=NORMAL")
    # WAL auto-checkpoint at 200 pages (~800 KB). Default is 1000 pages
    # (~4 MB). Without this, on a busy vault the WAL file grew to 4+ MB
    # within a few hours and every read had to walk the entire WAL —
    # measured 8s+ on /api/health. Same fix that audit.db and automation.db
    # already have. Lower threshold = more frequent passive checkpoints,
    # but each checkpoint is small and runs in the background.
    await db.execute("PRAGMA wal_autocheckpoint=200")
    # One-time TRUNCATE checkpoint at open to flush any pre-existing WAL
    # accumulation (e.g. agntspace.db-wal sitting at 4 MB after hours of
    # uptime under the old auto-checkpoint default). Safe — WAL is durable
    # until checkpoint fires; the checkpoint just merges it back into the
    # main db file. After this call, agntspace.db-wal is empty (or nearly
    # so) and read latency drops.
    try:
        await db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.debug("agntspace.db wal_checkpoint failed (non-fatal)", exc_info=True)
    return db


async def get_db_read(db_path: Path) -> aiosqlite.Connection:
    """Open a READ-ONLY aiosqlite connection for the same file as :func:`get_db`.

    Why this exists (P2.2, 2026-05-11 night-4): a single :class:`aiosqlite.Connection`
    is backed by ONE dedicated worker thread; every operation on the connection
    queues through that thread. So even though SQLite WAL would happily allow
    concurrent readers across separate file-level connections, our read paths
    (chat history fetch, FTS search, dashboard polls) sit behind every in-flight
    write on the same connection — a multi-second KB-ingest commit gives every
    concurrent read a multi-second tail.

    The fix is structural: open a SECOND aiosqlite connection at ``mode=ro``.
    SQLite's WAL handles cross-connection concurrency cleanly (readers see a
    consistent snapshot, writers don't block readers); aiosqlite's per-connection
    serialization is what we're routing around.

    Read-only enforcement: the URI ``file:<path>?mode=ro`` means SQLite refuses
    any mutating statement at the engine level. A caller that accidentally
    routes a write through the read connection raises ``OperationalError`` —
    visible failure, not silent drift. This is the defense-in-depth layer; the
    primary discipline is that services route write methods through ``_db`` and
    read methods through ``_db_read``.

    PRAGMAs: ``journal_mode`` and ``synchronous`` are write-side concerns and
    are ignored on read-only connections. ``busy_timeout`` still applies (the
    reader waits for shared-lock acquisition, which is a non-issue under WAL
    but harmless to set). ``wal_autocheckpoint`` is similarly a write-side
    knob, not set here. Row factory matches :func:`get_db` so callers using
    ``aiosqlite.Row`` results work uniformly across both connections.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # URI form is required for ?mode=ro. ``uri=True`` activates URI parsing.
    db = await resilient_connect(f"file:{db_path}?mode=ro", uri=True)
    db.row_factory = aiosqlite.Row
    # busy_timeout still applies even on read-only — see PRAGMA docs.
    await db.execute("PRAGMA busy_timeout=30000")
    return db


async def init_schema(db: aiosqlite.Connection) -> None:
    """Create tables if they don't exist, and run migrations."""
    await db.executescript(_SCHEMA)
    # Migration: add archived column to conversations
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN archived INTEGER NOT NULL DEFAULT 0")
    except Exception:
        pass  # column already exists
    # Migration: add provenance column to messages (JSON — kind, source_channel, etc.)
    try:
        await db.execute("ALTER TABLE messages ADD COLUMN provenance TEXT DEFAULT NULL")
    except Exception:
        pass  # column already exists
    # NOTE: the goal_id ALTER for dispatch_log used to live here. dispatch_log
    # moved to audit.db in Stage B.2 round 4 (2026-05-05); the new schema
    # owned by orchestrator.init_dispatch_log_schema() includes goal_id from
    # the start, so this ALTER is no longer needed against agntspace.db.
    # Migration: add artifact tracking to conversations (feedback loop)
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN artifact_type TEXT DEFAULT NULL")
    except Exception:
        pass
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN artifact_path TEXT DEFAULT NULL")
    except Exception:
        pass
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN artifact_meta TEXT DEFAULT NULL")
    except Exception:
        pass
    # Migration: per-conversation model override (free-model chat picker).
    # Empty string = "auto" (use the chat slot / configured model).
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN default_model TEXT DEFAULT ''")
    except Exception:
        pass
    # Migration: pin a conversation to the top of the sidebar.
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
    except Exception:
        pass
    # Migration (A1, 2026-09-02): a conversation bound to a bot — the agent
    # key whose persona answers in this thread. '' = the main agent.
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN agent_key TEXT DEFAULT ''")
    except Exception:
        pass
    # Migration (B5, 2026-09-06): group threads — a JSON list of participant
    # agent keys (join order); '' = an ordinary conversation.
    try:
        await db.execute("ALTER TABLE conversations ADD COLUMN participants TEXT DEFAULT ''")
    except Exception:
        pass
    # Migration: message branching (2026-07-07). ``is_active`` soft-deletes a
    # superseded reply (edit/regenerate) instead of destroying it — the reads
    # filter ``COALESCE(is_active,1)=1`` so only the active path renders/replays.
    # ``branch_group_id`` groups sibling assistant replies so the UI can show
    # ``< n/m >`` and switch between them. Pre-migration rows default to
    # is_active=1 (active) + branch_group_id=NULL (unbranched) — byte-identical
    # to pre-branching behavior.
    try:
        await db.execute("ALTER TABLE messages ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")
    except Exception:
        pass
    try:
        await db.execute("ALTER TABLE messages ADD COLUMN branch_group_id TEXT DEFAULT NULL")
    except Exception:
        pass
    # Migration: message branching Cut 2 (2026-07-07). ``restore_set`` is a JSON
    # list of message ids — the active-path TAIL a user-prompt version owned when
    # it was last superseded. Editing a user message snapshots its tail here so
    # switching back restores the EXACT downstream subtree (incl. nested branch
    # selections), not a naive time-range. NULL on assistant rows + unedited
    # user rows. See ConversationMemory.branch_user_message / switch_active_branch.
    try:
        await db.execute("ALTER TABLE messages ADD COLUMN restore_set TEXT DEFAULT NULL")
    except Exception:
        pass
    await db.commit()
