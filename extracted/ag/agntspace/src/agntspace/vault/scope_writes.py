"""Per-correlation-scope write tracking for turn-level revert.

Every ``VaultWriter.write()`` / ``append()`` that fires inside a
correlation scope leaves a breadcrumb in the ``scope_file_writes`` table:
the path, a pre-write content snapshot (copied into ``.history/``), and
whether the file was created or modified. A later "revert scope"
operation reads the breadcrumbs and restores the files — deleting
creates, rolling back modifications.

Design choices:

  - **Non-blocking recording (2026-07-13 sync-write-on-loop fix)**:
    ``record()`` is called from the SYNCHRONOUS ``VaultWriter.write()``
    body, which very often runs directly on the event loop. It used to
    INSERT+COMMIT inline on a dedicated sqlite3 connection with
    ``busy_timeout=30000`` — audit.db is shared with the async
    DecisionLogger / ActivityLogger / CostTracker, so under a cascade
    (daily cycle, memory→wiki bridge) each contended record blocked the
    CALLER — and therefore the whole event loop — for up to 30 s. Chained
    writes produced the observed 30–81 s loop freezes that wedged the
    scheduler terminally (2026-07-13 incident). ``record()`` now only
    ENQUEUES the row (O(µs), ``written_at`` stamped at enqueue so
    ordering reflects true write order) and a daemon drain thread does
    the batched INSERT+COMMIT off every caller's thread. ``flush()``
    waits for the queue to drain — the read paths (revert/preview) and
    tests call it so read-after-write stays deterministic.

  - **Fresh snapshot per scope**: we don't rely on VaultWriter's
    existing ``.history/`` versioning, which is gated on
    ``_is_versionable()`` (wiki files only) and deduplicates by hash.
    Revert needs a snapshot for EVERY file and must not be confused by
    hash-dedup skips. So we save a scope-tagged copy under
    ``.history/`` with a name that encodes the correlation_id.

  - **Graceful degradation**: every step is wrapped in try/except.
    A broken recorder never breaks vault writes. Revert only touches
    files whose rows we successfully wrote; rows still queued at a hard
    crash are lost (best-effort trail, same contract as before — a
    recording failure was always silent-degrade).
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger(__name__)

# Backstop for a permanently-broken drain (corrupt DB, disk full): the pending
# queue never grows past this; the OLDEST rows drop first (debug-logged). At
# one row per vault write, 10k rows ≈ far more than any real cascade produces
# between successful drains.
_MAX_PENDING_ROWS = 10_000

# When a drain batch fails (sqlite error / lock storm), the drain thread
# re-queues the batch and backs off this long before retrying — it is OFF the
# event loop, so waiting here is free for the rest of the process.
_DRAIN_RETRY_SECONDS = 1.0


@dataclass
class ScopeWriteRow:
    """In-memory row shape for revert preview + execution."""

    id: int
    correlation_id: str
    path: str
    action: str  # 'create' | 'modify'
    pre_hash: str | None
    history_version: str | None
    post_hash: str | None
    written_at: str


@dataclass
class RevertPreviewEntry:
    """Human-readable preview row for the UI."""

    path: str
    action: str
    will_do: str  # 'delete' | 'restore' | 'skip_missing_history'
    reason: str = ""


class ScopeWritesRecorder:
    """Non-blocking recorder + async reader/revert-runner.

    One instance per process. ``record()`` enqueues; a daemon drain thread
    owns the dedicated ``sqlite3.Connection`` (guarded by a lock for the
    init_schema/close interplay) and performs the batched INSERTs — so a
    contended audit.db can only ever stall the drain thread, never the
    caller (and never the event loop). Reads/reverts run from async code
    over the caller-provided aiosqlite handle.
    """

    def __init__(self, db_path: Path) -> None:
        self._db_path = Path(db_path)
        self._lock = threading.Lock()
        # Defer connection until first use — avoids touching the DB at
        # import time (tests construct paths that may not exist yet).
        self._conn: sqlite3.Connection | None = None
        # Pending rows + drain-thread coordination. `_enqueued`/`_written`
        # are monotonic counters so flush() can wait for "everything
        # enqueued so far has landed" without tracking identities.
        self._cond = threading.Condition()
        self._pending: list[tuple] = []
        self._enqueued = 0
        self._written = 0
        self._stop = False
        self._drain_thread: threading.Thread | None = None

    def _ensure_drain_thread(self) -> None:
        """Start the daemon drain thread on first use. Caller holds _cond."""
        t = self._drain_thread
        if t is not None and t.is_alive():
            return
        t = threading.Thread(
            target=self._drain_loop,
            name="scope-writes-drain",
            daemon=True,
        )
        self._drain_thread = t
        t.start()

    def _drain_loop(self) -> None:
        """Daemon thread: batch-write pending rows until stopped.

        A failed batch is re-queued at the FRONT (order preserved) and
        retried after a backoff — blocking HERE is free, that's the whole
        point. The pending cap bounds memory if the DB is broken forever.
        """
        while True:
            with self._cond:
                while not self._pending and not self._stop:
                    self._cond.wait(timeout=1.0)
                if self._stop and not self._pending:
                    return
                batch = self._pending
                self._pending = []
            try:
                with self._lock:
                    conn = self._get_conn()
                    conn.executemany(
                        """INSERT INTO scope_file_writes
                           (correlation_id, path, action, pre_hash,
                            history_version, post_hash, written_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        batch,
                    )
                    conn.commit()
                with self._cond:
                    self._written += len(batch)
                    self._cond.notify_all()
            except Exception:  # noqa: BLE001 — the drain thread must survive anything
                log.debug(
                    "scope_writes: drain batch of %d failed — retrying in %.1fs",
                    len(batch), _DRAIN_RETRY_SECONDS, exc_info=True,
                )
                with self._cond:
                    if self._stop:
                        # Shutdown with a broken DB: drop the batch (the
                        # trail was always best-effort) instead of spinning.
                        self._written += len(batch)
                        self._cond.notify_all()
                        return
                    self._pending = batch + self._pending
                time.sleep(_DRAIN_RETRY_SECONDS)

    def flush(self, timeout: float = 5.0) -> bool:
        """Block until every row enqueued BEFORE this call has been written
        (or ``timeout`` elapses). Returns True when fully drained.

        Called by the revert/preview read paths and tests so
        read-after-write is deterministic; production callers treat a
        False return as "trail may be missing its newest rows" — the same
        best-effort semantics recording always had.
        """
        deadline = time.monotonic() + timeout
        with self._cond:
            target = self._enqueued
            while self._written < target:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._cond.wait(timeout=min(remaining, 0.25))
        return True

    def init_schema(self) -> None:
        """Eagerly open the connection + create the schema.

        ``_get_conn()`` does this lazily on the first ``record()`` call,
        which is fine in production. Tests + boot-time migrations may
        need the schema to exist BEFORE any record fires (e.g. so a
        readers-only async aiosqlite path can SELECT from the same DB
        file). Calling this once after construction is the deterministic
        way to guarantee the table exists on disk.
        """
        # Just trigger the lazy path — _get_conn does the schema work.
        with self._lock:
            self._get_conn()

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            # ``timeout=30.0`` matches the aiosqlite ``busy_timeout=30000``
            # pragma in ``infra/database.py``. Bumped 5.0 → 30.0 on
            # 2026-04-29 after a Telegram receipt was silently lost when
            # the KB compile pipeline held this connection for ~3.4s and
            # the aiosqlite side timed out at 5s. Both connections must
            # use the same wait window — otherwise the side with the
            # shorter timeout always loses, which is exactly the
            # asymmetric failure that produced the 2026-04-29 incident.
            self._conn = sqlite3.connect(
                str(self._db_path),
                check_same_thread=False,
                timeout=30.0,
            )
            # Align PRAGMAs with the aiosqlite path. As of 2026-05-05
            # (Stage B.2 round 3), the recorder runs against audit.db,
            # not agntspace.db — same file the async DecisionLogger /
            # CostTracker / ErrorLogger use. Sibling SQLite files have
            # independent writer locks, so KB-pipeline contention on
            # agntspace.db cannot starve audit.db scope writes anymore.
            # The PRAGMA values must match the aiosqlite ``get_decisions_db``
            # path in infra/decisions_db.py — symmetric configuration is
            # load-bearing across the split (lesson from 2026-04-29).
            # Each PRAGMA wrapped in try/except so a corrupted DB or
            # unsupported mode doesn't crash the recorder — recording
            # failure must NEVER abort the actual vault write.
            for pragma in (
                "PRAGMA journal_mode=WAL",
                "PRAGMA synchronous=NORMAL",
                "PRAGMA busy_timeout=30000",
                "PRAGMA wal_autocheckpoint=200",
            ):
                try:
                    self._conn.execute(pragma)
                except sqlite3.Error:
                    pass
            # Self-create the schema. Before the B.2 round 3 split, the
            # table was declared in ``infra/database.py:_SCHEMA`` and
            # init_schema ran against agntspace.db. Since the recorder
            # may now point at audit.db (not agntspace.db), we own the
            # schema locally so the recorder works against any DB file
            # without depending on a sibling module's init order.
            # Idempotent — CREATE TABLE IF NOT EXISTS.
            try:
                self._conn.executescript("""
                    CREATE TABLE IF NOT EXISTS scope_file_writes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        correlation_id TEXT NOT NULL,
                        path TEXT NOT NULL,
                        action TEXT NOT NULL,
                        pre_hash TEXT DEFAULT NULL,
                        history_version TEXT DEFAULT NULL,
                        post_hash TEXT DEFAULT NULL,
                        written_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_scope_writes_correlation
                        ON scope_file_writes(correlation_id, written_at);
                    CREATE INDEX IF NOT EXISTS idx_scope_writes_path
                        ON scope_file_writes(path);
                """)
                self._conn.commit()
            except sqlite3.Error:
                pass  # logged at debug; recording failures degrade silently
        return self._conn

    def record(
        self,
        *,
        correlation_id: str,
        path: str,
        action: str,
        pre_hash: str | None,
        history_version: str | None,
        post_hash: str | None,
    ) -> None:
        """Enqueue one breadcrumb — called from VaultWriter's write body,
        which frequently runs ON the event loop; this must never block.

        The row's ``written_at`` is stamped HERE (enqueue time) so revert's
        written_at ordering reflects the true write order even when the
        drain batches rows later. Never raises — a recording failure must
        not abort the actual vault write that just succeeded.
        """
        if not correlation_id or not path or action not in ("create", "modify"):
            return
        row = (
            correlation_id, path, action, pre_hash,
            history_version, post_hash,
            datetime.now(UTC).isoformat(),
        )
        try:
            with self._cond:
                if self._stop:
                    return
                if len(self._pending) >= _MAX_PENDING_ROWS:
                    # Broken drain backstop: drop the OLDEST row so the
                    # newest breadcrumbs (most likely to be reverted) win.
                    self._pending.pop(0)
                    self._written += 1  # keep flush() accounting consistent
                    log.debug("scope_writes: pending cap hit — dropped oldest row")
                self._pending.append(row)
                self._enqueued += 1
                self._ensure_drain_thread()
                self._cond.notify()
        except Exception:
            log.debug("scope_writes: enqueue failed", exc_info=True)

    def close(self, *, drain_timeout: float = 5.0) -> None:
        """Stop the drain thread (after a bounded final drain) + close the
        connection. Rows still pending after ``drain_timeout`` are dropped
        with a debug log — shutdown must never hang on a contended DB."""
        drained = True
        try:
            drained = self.flush(timeout=drain_timeout)
        except Exception:
            drained = False
        with self._cond:
            self._stop = True
            if not drained and self._pending:
                log.debug(
                    "scope_writes: close dropped %d undrained row(s)",
                    len(self._pending),
                )
                self._written += len(self._pending)
                self._pending.clear()
            self._cond.notify_all()
        t = self._drain_thread
        if t is not None and t.is_alive():
            t.join(timeout=2.0)
        # Bounded lock acquire: the drain thread holds _lock while a batch is
        # mid-INSERT (up to busy_timeout under contention). Shutdown must not
        # wait that out — a daemon thread + process exit reclaim the handle.
        if self._lock.acquire(timeout=2.0):
            try:
                if self._conn is not None:
                    try:
                        self._conn.close()
                    except sqlite3.Error:
                        pass
                    self._conn = None
            finally:
                self._lock.release()
        else:
            log.debug("scope_writes: close skipped conn close (drain busy)")

    # ── Async reads (use the shared aiosqlite handle the service passes in) ──

    @staticmethod
    async def list_for_scope(db, correlation_id: str) -> list[ScopeWriteRow]:
        cursor = await db.execute(
            """SELECT id, correlation_id, path, action, pre_hash,
                      history_version, post_hash, written_at
               FROM scope_file_writes
               WHERE correlation_id = ?
               ORDER BY written_at ASC, id ASC""",
            (correlation_id,),
        )
        rows = await cursor.fetchall()
        return [
            ScopeWriteRow(
                id=int(r[0]),
                correlation_id=str(r[1]),
                path=str(r[2]),
                action=str(r[3]),
                pre_hash=r[4],
                history_version=r[5],
                post_hash=r[6],
                written_at=str(r[7]),
            )
            for r in rows
        ]

    @staticmethod
    async def preview_revert(
        db, correlation_id: str, vault_root: Path, contract=None,
    ) -> list[RevertPreviewEntry]:
        """Return what a revert would do, without touching anything."""
        rows = await ScopeWritesRecorder.list_for_scope(db, correlation_id)
        out: list[RevertPreviewEntry] = []
        for row in rows:
            if _hidden_write(row, contract):
                continue
            entry = _describe_revert(row, vault_root)
            out.append(entry)
        return out

    @staticmethod
    async def revert(
        db, correlation_id: str, vault_root: Path, writer,
    ) -> dict:
        """Restore files touched in a correlation scope.

        For 'create' rows: delete the file if it exists.
        For 'modify' rows: restore pre-write content from the saved
        snapshot in ``.history/``. When the snapshot is missing (ever
        deleted by the user's history-cleanup), the file is left alone
        and the entry reports ``skip_missing_history``.

        Returns a dict: ``{restored, deleted, skipped, errors}``. Each
        is a list of file paths + reason strings the UI can render.
        Never raises — the caller always gets a summary.
        """
        rows = await ScopeWritesRecorder.list_for_scope(db, correlation_id)
        contract = getattr(writer, "_privacy_contract", None)
        rows = [r for r in rows if not _hidden_write(r, contract)]
        if not rows:
            return {
                "restored": [], "deleted": [],
                "skipped": [], "errors": [],
                "total_touched": 0,
            }

        restored: list[str] = []
        deleted: list[str] = []
        skipped: list[dict] = []
        errors: list[dict] = []

        # Iterate newest-first so later writes are undone before earlier
        # ones — avoids cascading writes if a file was modified twice in
        # the same scope.
        for row in reversed(rows):
            target = (vault_root / row.path).resolve()
            # Safety: target must be inside the vault.
            try:
                target.relative_to(vault_root.resolve())
            except ValueError:
                errors.append({"path": row.path, "error": "path outside vault"})
                continue

            if row.action == "create":
                if target.is_file():
                    try:
                        target.unlink()
                        deleted.append(row.path)
                    except OSError as exc:
                        errors.append({"path": row.path, "error": str(exc)})
                else:
                    skipped.append({"path": row.path, "reason": "already_absent"})
                continue

            if row.action == "modify":
                snapshot = row.history_version
                if not snapshot:
                    skipped.append({
                        "path": row.path,
                        "reason": "no_pre_write_snapshot",
                    })
                    continue
                snapshot_path = Path(snapshot)
                if not snapshot_path.is_absolute():
                    snapshot_path = (vault_root / snapshot_path).resolve()
                if (snapshot_path.resolve().parent != target.parent / ".history"
                        or not snapshot_path.name.startswith(target.stem + "_")
                        or snapshot_path.resolve() != snapshot_path or not snapshot_path.is_file()):
                    skipped.append({
                        "path": row.path,
                        "reason": "snapshot_missing",
                    })
                    continue
                try:
                    content = snapshot_path.read_text(encoding="utf-8")
                    # Use the writer's trusted_scope so the runtime guard
                    # is satisfied — revert is a legitimate internal op.
                    with writer.trusted_scope("scope_revert"):
                        await writer.awrite(
                            row.path,
                            content,
                            versioned=False,
                            trust_reason="scope_revert",
                        )
                    restored.append(row.path)
                except Exception as exc:
                    errors.append({
                        "path": row.path,
                        "error": f"{type(exc).__name__}: {exc}",
                    })
                continue

            skipped.append({"path": row.path, "reason": f"unknown_action:{row.action}"})

        return {
            "restored": restored,
            "deleted": deleted,
            "skipped": skipped,
            "errors": errors,
            "total_touched": len(rows),
        }


def _hidden_write(row, contract) -> bool:
    if contract is None:
        return False
    return (contract.is_strictly_private(row.path) is True
            or bool(row.history_version and contract.is_strictly_private(row.history_version) is True))


def _describe_revert(row: ScopeWriteRow, vault_root: Path) -> RevertPreviewEntry:
    """Pure helper — what WOULD a revert do for this row."""
    if row.action == "create":
        target = (vault_root / row.path).resolve()
        will_do = "delete" if target.is_file() else "skip_missing_history"
        return RevertPreviewEntry(
            path=row.path,
            action="create",
            will_do=will_do,
            reason="file created in scope; revert deletes it"
            if will_do == "delete" else "file already removed",
        )
    if row.action == "modify":
        snap = row.history_version
        if not snap:
            return RevertPreviewEntry(
                path=row.path, action="modify",
                will_do="skip_missing_history",
                reason="no pre-write snapshot was captured",
            )
        snapshot_path = Path(snap)
        if not snapshot_path.is_absolute():
            snapshot_path = (vault_root / snapshot_path).resolve()
        if snapshot_path.is_file():
            return RevertPreviewEntry(
                path=row.path, action="modify",
                will_do="restore",
                reason=f"restore from {snapshot_path.name}",
            )
        return RevertPreviewEntry(
            path=row.path, action="modify",
            will_do="skip_missing_history",
            reason="snapshot file was removed from .history/",
        )
    return RevertPreviewEntry(
        path=row.path, action=row.action,
        will_do="skip_missing_history",
        reason=f"unknown action '{row.action}'",
    )


def compute_hash(content: str) -> str:
    """Short, stable hash for content comparison (matches VaultWriter.)"""
    return hashlib.md5(content.encode("utf-8")).hexdigest()[:12]
