# @scry.entry
# id: code.scry-recovery~6f9e3d43
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:scry-recovery"
#   - "scry-recovery"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:scry-db"
#   - "scry-db"
#   - "topic:auto-restore"
#   - "auto-restore"
# summary: >
#   Auto-restore-on-corruption helper for the scry SQLite cache, shared by
#   the doctor and wake-start. restore_from_backup serializes on
#   <data>/restore.lock, re-probes, skips when a scry daemon holds
#   .scry/runtime/daemon.lock or any process has project.db/-wal/-shm open
#   (/proc fd scan), then copies the best backup to project.db.restore-tmp,
#   runs integrity_check on it (immutable open), moves old -wal/-shm to
#   *.stale-<ts>, and os.replace's it in; the corrupt file is kept as
#   project.db.corrupt-auto-<iso>. Also scry_db_status (ok/locked/
#   fts_broken/corrupt) and repair_fts_tables. remove_unheld_empty_sidecars
#   deletes 0-byte -wal/-shm only when no daemon.lock and no /proc holder
#   (wake start + doctor use it). Also: scry recovery, auto
#   restore, daemon.lock probe, restore.lock, skipped_daemon,
#   skipped_in_use, stale WAL, cross-wired WAL, os.replace, best backup
#   selection, corrupt-auto excluded, file is not a database, vtable
#   constructor failed, fts repair, locked-vs-corrupt, 0-byte WAL cleanup,
#   SIGBUS shm, never unlink live sidecars, hold-check.
# rationale: >
#   The scry project.db corrupts under concurrent-wake write load.
#   v0.16.0+ busy_timeout + retry mitigations help but corruption still
#   recurs. Without auto-restore the live DB stays broken until a human
#   notices, blocking every other track that boots in the meantime.
# applies: >
#   detecting scry DB corruption, recovering scry at wake start, hardening
#   doctor scry-db-integrity check, replacing live project.db from backups
# seeded_questions:
#   - "How does scry auto-restore choose a backup?"
#   - "scry corruption recovery substrate"
#   - "best backup selection scry"
# @scry.entry.end
"""Auto-restore-on-corruption helper for the scry SQLite cache."""
from __future__ import annotations

import fcntl
import os
import shutil
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


# ---------------------------------------------------------------------------
# Error classification — hard corruption must be checked before vtable
# so an error message containing both kinds resolves to 'corrupt', not
# 'fts_broken'.
# ---------------------------------------------------------------------------

_HARD_CORRUPTION_FRAGMENTS = (
    "file is not a database",
    "database disk image is malformed",
    "not a database",
    "malformed",
)
_TRANSIENT_FRAGMENTS = (
    "database is locked",
    "disk i/o error",
)
# FTS-repairable error fragments — only reached after HARD_CORRUPTION
# and TRANSIENT are ruled out.  Both signal a broken-but-repairable
# FTS shadow table; in-place rebuild is the correct first response.
#   "vtable constructor failed" — FTS5 vtable can't be opened
#   "invalid fts5 file format" — FTS5 shadow tables corrupt; SQLite
#     suggests "run 'rebuild'" in the error message
_FTS_REPAIRABLE_FRAGMENTS = (
    "vtable constructor failed",
    "invalid fts5 file format",
)

# FTS probe retry config — 3 probes with ~10s gaps gives a ~30s window
# for a mid-write transient vtable error to clear before we classify
# the FTS tables as genuinely broken.
_FTS_PROBE_RETRIES = 3
_FTS_PROBE_DELAY_S = 10.0

# Content-based FTS5 tables — 'rebuild' syncs from the source table.
_FTS_CONTENT_TABLES = (
    "scry__doc_fts",
    "scry__anchor_fts",
    "scry__bind_fts",
    "scry__file_fts",
)
# Standalone FTS5 tables (no content= clause) — emptied and refilled
# from their source tables to avoid relying on a possibly-corrupt
# shadow _content table.
_FTS_STANDALONE_TABLES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    # (fts_table, source_table, (columns...))
    ("scry__doc_tag_fts", "scry__doc_tag", ("tag", "doc_id")),
    (
        "scry__doc_seeded_question_fts",
        "scry__doc_seeded_question",
        ("question", "doc_id"),
    ),
)


def _classify_error(msg: str) -> str:
    """Classify an error message.  Returns 'corrupt', 'locked', or 'fts_broken'.

    Hard-corruption fragments are checked first so that a message
    containing both a hard-corruption token and the vtable token is
    classified as 'corrupt', not 'fts_broken'.
    """
    lower = msg.lower()
    if any(f in lower for f in _HARD_CORRUPTION_FRAGMENTS):
        return "corrupt"
    if any(f in lower for f in _TRANSIENT_FRAGMENTS):
        return "locked"
    if any(f in lower for f in _FTS_REPAIRABLE_FRAGMENTS):
        return "fts_broken"
    return "corrupt"


def _probe_once(db_path: Path) -> str:
    """Single probe.  Returns 'ok', 'locked', 'fts_broken', or 'corrupt'."""
    try:
        conn = sqlite3.connect(str(db_path), timeout=30)
    except sqlite3.DatabaseError as exc:
        return _classify_error(str(exc))
    except Exception:
        return "corrupt"
    try:
        try:
            conn.execute("PRAGMA busy_timeout = 30000")
        except sqlite3.DatabaseError:
            return "corrupt"
        # Fast structural check: read sqlite_master (always at B-tree
        # page 1).  Full PRAGMA integrity_check scans the entire DB,
        # which is O(DB size) and blocks wake startup for minutes under
        # concurrent I/O load on large DBs.  A SELECT from
        # sqlite_master is O(1) and catches hard corruption reliably
        # ("file is not a database", "malformed").  The subsequent
        # SELECT from scry__doc and each FTS table provides adequate
        # functional validation.
        try:
            conn.execute(
                "SELECT count(*) FROM sqlite_master"
            ).fetchone()
        except sqlite3.DatabaseError as exc:
            return _classify_error(str(exc))
        try:
            conn.execute("SELECT count(*) FROM scry__doc").fetchone()
        except sqlite3.DatabaseError as exc:
            msg = str(exc).lower()
            if "no such table" in msg:
                return "ok"
            return _classify_error(str(exc))
        # Probe FTS tables separately — PRAGMA integrity_check may pass
        # while FTS vtables are still broken. Skip tables that don't
        # exist yet (freshly migrated DB awaiting `scry surface`).
        all_fts = list(_FTS_CONTENT_TABLES) + [t for t, _, _ in _FTS_STANDALONE_TABLES]
        for table in all_fts:
            try:
                conn.execute(f"SELECT count(*) FROM {table}").fetchone()
            except sqlite3.DatabaseError as exc:
                msg = str(exc).lower()
                if "no such table" in msg:
                    continue  # FTS not yet created — structurally fine
                return _classify_error(str(exc))
        return "ok"
    finally:
        try:
            conn.close()
        except Exception:
            pass


def scry_db_status(
    db_path: Path,
    *,
    _probe_delay: float = _FTS_PROBE_DELAY_S,
) -> str:
    """Return one of 'ok' | 'locked' | 'fts_broken' | 'corrupt'.

    Re-probes up to ``_FTS_PROBE_RETRIES`` times when the first probe
    returns 'fts_broken', sleeping ``_probe_delay`` seconds between
    attempts.  A transient vtable error from a mid-write FTS table
    clears within that window and returns 'ok'.  A vtable error that
    persists across all retries returns 'fts_broken', which the caller
    should attempt to repair in-place before quarantine+restore.

    ``_probe_delay`` is a testing seam; production callers use the
    default ``_FTS_PROBE_DELAY_S``.
    """
    if not db_path.exists():
        return "ok"
    for attempt in range(_FTS_PROBE_RETRIES):
        status = _probe_once(db_path)
        if status != "fts_broken":
            return status
        if attempt < _FTS_PROBE_RETRIES - 1:
            time.sleep(_probe_delay)
    return "fts_broken"


def _get_fts_ddl(conn: sqlite3.Connection, table: str) -> str | None:
    """Return the CREATE VIRTUAL TABLE DDL for *table* from sqlite_master."""
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
        (table,),
    ).fetchone()
    return row[0] if row else None


def _restore_fts_config(conn: sqlite3.Connection, table: str) -> None:
    """Ensure the FTS5 ``_config`` shadow table has a valid ``version`` row.

    When FTS5's ``_config`` table is empty or missing, the vtable
    constructor fails with "invalid fts5 file format" and ``DROP TABLE``
    refuses to proceed (``xDestroy`` can't open the vtable).  Inserting
    a minimal valid version row lets ``xConnect`` succeed just enough
    for ``DROP TABLE`` to call ``xDestroy`` and clean up all shadow
    tables.

    For a corrupt ``_config`` that exists: clear and re-seed.
    For a missing ``_config``: create it with the minimal schema.
    Does not interact with the vtable itself — only plain B-tree ops.
    """
    try:
        conn.execute(f"DELETE FROM {table}_config")
        conn.execute(
            f"INSERT INTO {table}_config(k, v) VALUES(?, ?)", ("version", "4")
        )
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower():
            # Shadow table is completely absent; create it minimally so
            # xConnect has something to read.
            conn.execute(
                f"CREATE TABLE IF NOT EXISTS {table}_config "
                f"(k TEXT PRIMARY KEY, v TEXT)"
            )
            conn.execute(
                f"INSERT OR REPLACE INTO {table}_config(k, v) VALUES(?, ?)",
                ("version", "4"),
            )
        else:
            raise


def repair_fts_tables(db_path: Path) -> bool:
    """Attempt an in-place rebuild of all FTS tables in *db_path*.

    Strategy for each FTS table:
    1. Read original DDL from ``sqlite_master`` (a plain B-tree; works
       even when the FTS vtable itself is broken).
    2. Restore a minimal valid ``_config`` row (``version=4``) so the
       FTS5 vtable constructor can succeed for the subsequent DROP.
    3. ``DROP TABLE IF EXISTS`` — now ``xDestroy`` can open and clean up.
    4. Re-execute the original DDL to create fresh shadow tables.
    5. ``INSERT INTO t(t) VALUES('rebuild')`` to repopulate the index from
       the source content table (content FTS) or the source row table
       (standalone FTS).

    DDL statements in SQLite are auto-committed; ``BEGIN IMMEDIATE``
    cannot wrap vtable DDL and is therefore not used here.  The repair
    is not atomic: if it fails midway, the next probe either finds the
    DB healthy (partial repair succeeded) or ``fts_broken`` → another
    attempt, or ``corrupt`` → quarantine+restore.

    Returns True if a re-probe after the rebuild shows the DB is
    usable, False on any failure.
    """
    try:
        conn = sqlite3.connect(str(db_path), timeout=30)
        try:
            conn.execute("PRAGMA busy_timeout = 30000")

            # Collect DDL before modifying anything.  sqlite_master is a
            # plain B-tree so it's readable even with broken vtables.
            all_tables: list[tuple[str, str | None]] = []
            for table in _FTS_CONTENT_TABLES:
                all_tables.append((table, _get_fts_ddl(conn, table)))
            for fts_table, _src, _cols in _FTS_STANDALONE_TABLES:
                all_tables.append((fts_table, _get_fts_ddl(conn, fts_table)))

            for table, ddl in all_tables:
                if ddl is None:
                    continue  # table not yet created; skip
                # Step 1: restore minimal _config so xConnect can proceed.
                _restore_fts_config(conn, table)
                conn.commit()
                # Step 2: DROP (xDestroy works now that _config is valid).
                conn.execute(f"DROP TABLE IF EXISTS {table}")
                conn.commit()
                # Step 3: re-create with original DDL.
                conn.execute(ddl)
                conn.commit()
                # Step 4: rebuild FTS index from source content table.
                conn.execute(f"INSERT INTO {table}({table}) VALUES('rebuild')")
                conn.commit()

            # Standalone FTS tables: also refill from source rows because
            # 'rebuild' reads from the _content shadow table (which we just
            # recreated empty), not from the source row table.
            for fts_table, src_table, cols in _FTS_STANDALONE_TABLES:
                col_list = ", ".join(cols)
                conn.execute(
                    f"INSERT INTO {fts_table}({col_list}) "
                    f"SELECT {col_list} FROM {src_table}"
                )
                conn.commit()

        finally:
            try:
                conn.close()
            except Exception:
                pass
    except Exception as exc:
        _log(f"FTS in-place rebuild failed: {exc}")
        return False
    post = _probe_once(db_path)
    return post in ("ok", "locked")


def scry_db_is_healthy(db_path: Path) -> bool:
    """Return True iff *db_path* is not corrupt.

    Returns True for 'ok', 'locked' (busy-but-healthy), and
    'fts_broken' (main tables intact; FTS may need repair).
    Returns False only for 'corrupt'.

    New code should call ``scry_db_status`` directly to act on the
    full four-way split.
    """
    return scry_db_status(db_path, _probe_delay=0.0) != "corrupt"


# ---------------------------------------------------------------------------
# Restore: backup selection and the guarded, atomic install.
#
# The restore never swaps project.db by path while anything else has it
# open. SQLite keys -wal/-shm by path, so a swap under a live opener
# replays the old WAL onto the new file and the opener keeps writing
# into the old inode (lesson.scry-db-swap-under-live-daemon-crosswires-wal
# ~9ba6628f, lesson.scry-rebuild-swap-stale-wal-and-doctor-restore-loop
# ~76633749). Rules:
#   1. One restore at a time: flock on <data>/restore.lock, then re-probe.
#   2. A scry daemon holding .scry/runtime/daemon.lock owns the DB: skip.
#      Otherwise hold daemon.lock ourselves until the swap is done.
#   3. Any process with project.db, -wal or -shm open: skip.
#   4. Install by copy to project.db.restore-tmp, full integrity_check on
#      the temp (opened immutable), move old -wal/-shm aside as
#      *.stale-<ts>, then os.replace. The live path is never absent.
# ---------------------------------------------------------------------------

RESTORE_LOCK_NAME = "restore.lock"
RESTORE_TMP_SUFFIX = ".restore-tmp"
_RESTORE_LOCK_TIMEOUT_S = 600.0
_LOCK_POLL_S = 0.2

# Siblings that are never restore candidates: quarantined or known-bad
# copies, half-installed temps, and SQLite sidecars.
_EXCLUDED_BACKUP_MARKERS = (
    ".corrupt-",
    ".rebuild-swap-",
    ".malformed-",
    ".clobbered-",
    ".broken-",
    ".stale-",
    "-tmp",
    "-wal",
    "-shm",
    "-journal",
)


def _is_backup_candidate_name(db_name: str, name: str) -> bool:
    if name == db_name or not name.startswith(db_name):
        return False
    return not any(marker in name for marker in _EXCLUDED_BACKUP_MARKERS)


def _connect_immutable(path: Path) -> sqlite3.Connection:
    """Open *path* read-only and immutable: no locks, no -wal/-shm."""
    uri = Path(path).resolve().as_uri() + "?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True, timeout=2)


def _verified_doc_count(path: Path) -> int | None:
    """Full ``PRAGMA integrity_check`` on *path*; doc count when ok, else None."""
    try:
        conn = _connect_immutable(path)
        try:
            row = conn.execute("PRAGMA integrity_check").fetchone()
            if not row or row[0] != "ok":
                return None
            return conn.execute("SELECT count(*) FROM scry__doc").fetchone()[0]
        finally:
            conn.close()
    except Exception:
        return None


def best_scry_backup(db_path: Path) -> Path | None:
    """Pick the highest-doc-count integrity-ok backup adjacent to *db_path*.

    Ties go to the newest mtime. Quarantined and temp names are skipped
    (see ``_EXCLUDED_BACKUP_MARKERS``). Candidates are opened immutable,
    so probing a backup never creates sidecars beside it.
    """
    candidates: list[tuple[int, float, Path]] = []
    parent = db_path.parent
    if not parent.is_dir():
        return None
    for entry in parent.iterdir():
        if not entry.is_file():
            continue
        if not _is_backup_candidate_name(db_path.name, entry.name):
            continue
        if entry.stat().st_size < 4096:
            continue
        doc_count = _verified_doc_count(entry)
        if doc_count is None:
            continue
        candidates.append((doc_count, entry.stat().st_mtime, entry))
    if not candidates:
        return None
    candidates.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return candidates[0][2]


def daemon_lock_path(db_path: Path) -> Path:
    """``<scry dir>/runtime/daemon.lock`` for ``<scry dir>/data/project.db``."""
    return db_path.parent.parent / "runtime" / "daemon.lock"


def daemon_lock_held(lock_path: Path) -> bool:
    """True when another open file description holds *lock_path*.

    Non-blocking ``flock(LOCK_EX|LOCK_NB)``, released at once. A lock
    file that exists but cannot be opened counts as held: when in doubt,
    do not touch the DB.
    """
    if not lock_path.exists():
        return False
    try:
        fd = os.open(str(lock_path), os.O_RDONLY)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return True
    else:
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def _acquire_flock(lock_path: Path, timeout_s: float) -> int | None:
    """Exclusive flock on *lock_path*, polling up to *timeout_s*.

    Returns the fd (caller releases with ``_release_flock``) or None on
    timeout. ``timeout_s=0`` is a single non-blocking try.
    """
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_RDWR | os.O_CREAT, 0o644)
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            if time.monotonic() >= deadline:
                os.close(fd)
                return None
            time.sleep(_LOCK_POLL_S)


def _release_flock(fd: int) -> None:
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def open_file_holders(paths: list[Path]) -> list[int]:
    """PIDs (this process included) with any of *paths* open.

    Matches by (st_dev, st_ino) through ``/proc/<pid>/fd``, so it sees
    holders that opened the file under another name. Processes whose fd
    table cannot be read are skipped. Returns [] when /proc is missing.
    """
    targets: set[tuple[int, int]] = set()
    for path in paths:
        try:
            st = os.stat(path)
        except OSError:
            continue
        targets.add((st.st_dev, st.st_ino))
    if not targets or not os.path.isdir("/proc"):
        return []
    holders: list[int] = []
    for entry in os.scandir("/proc"):
        if not entry.name.isdigit():
            continue
        fd_dir = f"/proc/{entry.name}/fd"
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            try:
                st = os.stat(f"{fd_dir}/{fd}")
            except OSError:
                continue
            if (st.st_dev, st.st_ino) in targets:
                holders.append(int(entry.name))
                break
    return holders


def _sidecars(db_path: Path) -> list[Path]:
    return [Path(str(db_path) + suffix) for suffix in ("-wal", "-shm")]


def _move_sidecars_aside(db_path: Path, stamp: str) -> list[str]:
    """Rename existing -wal/-shm to ``*.stale-<stamp>``. Raises on failure."""
    moved: list[str] = []
    for sidecar in _sidecars(db_path):
        if sidecar.exists():
            target = sidecar.with_name(f"{sidecar.name}.stale-{stamp}")
            sidecar.rename(target)
            moved.append(target.name)
    return moved


def _remove_restore_tmp(tmp: Path) -> None:
    for path in (tmp, *_sidecars(tmp)):
        try:
            path.unlink()
        except FileNotFoundError:
            pass


def _fsync_dir(directory: Path) -> None:
    try:
        fd = os.open(str(directory), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _log(msg: str) -> None:
    print(f"⚠️  scry auto-restore: {msg}", file=sys.stderr)


def _skip(status: str, msg: str, **extra) -> dict:
    _log(msg)
    return {"status": status, "message": msg, **extra}


def restore_from_backup(
    db_path: Path,
    *,
    status_probe=None,
    lock_timeout_s: float = _RESTORE_LOCK_TIMEOUT_S,
) -> dict:
    """Quarantine a corrupt live DB and install the best backup. Fail-soft.

    Shared by the doctor (``auto_restore_if_corrupt``) and the wake-start
    path (``agent.runtime.wake._auto_restore_scry_if_corrupt``). The
    caller has already decided the DB is corrupt (or FTS repair failed).

    Status values:
      ``healthy``         — after taking the restore lock the DB re-probed
                            ok (another caller already restored it)
      ``restored``        — backup installed; keys ``from``, ``quarantine``,
                            ``stale_sidecars``
      ``no_backup``       — quarantined, no usable backup; live path absent
      ``skipped_daemon``  — a scry daemon holds daemon.lock; untouched
      ``skipped_in_use``  — a process has the DB or a sidecar open
                            (``pids``); untouched
      ``skipped_busy``    — another restore held restore.lock too long
      ``error``           — failure (see ``message``)
    Never raises.
    """
    # Order matters: restore.lock first, daemon.lock second. A peer
    # restore holds daemon.lock during its swap; probing daemon.lock
    # before queueing on restore.lock would mistake that peer for a
    # daemon. Nothing touches the DB before both probes pass.
    probe = status_probe or (lambda p: scry_db_status(p, _probe_delay=0.0))
    daemon_lock = daemon_lock_path(db_path)
    try:
        restore_fd = _acquire_flock(
            db_path.parent / RESTORE_LOCK_NAME, lock_timeout_s
        )
    except OSError as exc:
        return _skip("error", f"could not open the restore lock: {exc}")
    if restore_fd is None:
        return _skip(
            "skipped_busy",
            f"another restore held {RESTORE_LOCK_NAME} for over "
            f"{lock_timeout_s:.0f}s — leaving {db_path.name} alone",
        )
    try:
        return _restore_locked(db_path, probe, daemon_lock)
    except Exception as exc:  # never raise into a wake or doctor run
        return _skip("error", f"restore failed: {exc}")
    finally:
        _release_flock(restore_fd)


def _restore_locked(db_path: Path, probe, daemon_lock: Path) -> dict:
    """Body of ``restore_from_backup``; caller holds restore.lock."""
    if not db_path.exists():
        return {"status": "healthy", "message": "live DB absent; nothing to restore"}
    if probe(db_path) in ("ok", "locked"):
        _log("live DB re-probed healthy after waiting for the restore lock")
        return {"status": "healthy", "message": "re-probed healthy under restore lock"}
    # Probe daemon.lock and keep holding it through the swap, so no
    # daemon starts mid-install.
    daemon_fd = _acquire_flock(daemon_lock, 0)
    if daemon_fd is None:
        return _skip(
            "skipped_daemon",
            f"live DB looks corrupt but a scry daemon owns it "
            f"({daemon_lock}) — leaving {db_path.name} and its sidecars alone",
        )
    try:
        holders = open_file_holders([db_path, *_sidecars(db_path)])
        if holders:
            return _skip(
                "skipped_in_use",
                f"live DB looks corrupt but pids {holders} have it or its "
                "sidecars open — leaving it alone; stop them, then restore",
                pids=holders,
            )
        stamp = _utc_stamp()
        quarantine = db_path.with_name(f"{db_path.name}.corrupt-auto-{stamp}")
        backup = best_scry_backup(db_path)
        if backup is None:
            db_path.rename(quarantine)
            stale = _move_sidecars_aside(db_path, stamp)
            _log(
                f"live DB corrupt — quarantined as {quarantine.name}; no "
                "usable backup found, live DB left absent. Run `scry "
                "surface` from the project root to rebuild."
            )
            return {
                "status": "no_backup",
                "quarantine": quarantine.name,
                "stale_sidecars": stale,
            }
        tmp = db_path.with_name(db_path.name + RESTORE_TMP_SUFFIX)
        _remove_restore_tmp(tmp)
        try:
            shutil.copy2(str(backup), str(tmp))
            if _verified_doc_count(tmp) is None:
                return _skip(
                    "error",
                    f"copy of {backup.name} failed integrity_check — "
                    "live DB left in place",
                )
            try:
                os.link(db_path, quarantine)
            except OSError:
                shutil.copy2(str(db_path), str(quarantine))
            stale = _move_sidecars_aside(db_path, stamp)
            os.replace(tmp, db_path)
            _fsync_dir(db_path.parent)
        finally:
            _remove_restore_tmp(tmp)
    finally:
        _release_flock(daemon_fd)
    if probe(db_path) == "corrupt":
        return _skip(
            "error",
            f"copy from {backup.name} still corrupt after install — run "
            "`scry surface` from the project root to rebuild.",
        )
    _log(
        f"live DB corrupt — quarantined as {quarantine.name}, restored from "
        f"{backup.name}"
        + (f", old sidecars kept as {', '.join(stale)}" if stale else "")
        + ". Index may be stale; the file watcher will catch up."
    )
    return {
        "status": "restored",
        "from": backup.name,
        "quarantine": quarantine.name,
        "stale_sidecars": stale,
    }


def auto_restore_if_corrupt(db_path: Path) -> dict:
    """Detect + recover a corrupt/broken scry DB at *db_path*. Fail-soft.

    Status values: ``healthy`` (ok or locked), ``fts_repaired`` (FTS
    rebuilt in place), or any status of ``restore_from_backup``.
    Never raises.
    """
    if not db_path.exists():
        return {"status": "healthy"}
    # Use 0-delay retries here: auto_restore_if_corrupt is called from
    # both the doctor (interactive, must be fast) and wake-start. The
    # 30-second window for mid-write transients is applied by the
    # wake-start path's _scry_db_status call before it reaches here.
    db_status = scry_db_status(db_path, _probe_delay=0.0)
    if db_status in ("ok", "locked"):
        return {"status": "healthy"}

    if db_status == "fts_broken":
        _log("FTS tables broken — attempting in-place rebuild")
        if repair_fts_tables(db_path):
            _log("FTS in-place rebuild succeeded")
            return {"status": "fts_repaired"}
        _log("FTS in-place rebuild failed — falling through to quarantine+restore")

    return restore_from_backup(db_path)


def remove_unheld_empty_sidecars(db_path: Path) -> list[tuple[str, str, str]]:
    """Delete 0-byte ``-wal``/``-shm`` sidecars only when nothing uses them.

    A 0-byte WAL is the normal state after ``wal_checkpoint(TRUNCATE)``
    while connections are open, and a 0-byte SHM is what a connection
    sees for a moment while it sets the file up. Unlinking either under
    a live connection gives the database two WAL/SHM files: writers on
    the old inode and new openers on the new one stop seeing each
    other's frames (corruption), and a mapping of a shrunk SHM raises
    SIGBUS. So nothing is removed while a scry daemon holds
    ``.scry/runtime/daemon.lock`` or any process has the DB or either
    sidecar open.

    Returns ``(sidecar_name, action, detail)`` per 0-byte sidecar found;
    action is ``deleted``, ``skipped_in_use`` or ``error``. Empty list
    when there was nothing to clean.
    """
    empty: list[Path] = []
    for sidecar in _sidecars(db_path):
        try:
            if sidecar.stat().st_size == 0:
                empty.append(sidecar)
        except OSError:
            continue
    if not empty:
        return []

    if daemon_lock_held(daemon_lock_path(db_path)):
        why = "scry daemon holds daemon.lock"
        return [(s.name, "skipped_in_use", why) for s in empty]
    holders = open_file_holders([db_path, *_sidecars(db_path)])
    if holders:
        why = f"open in pid(s) {', '.join(str(p) for p in sorted(holders))}"
        return [(s.name, "skipped_in_use", why) for s in empty]

    results: list[tuple[str, str, str]] = []
    for sidecar in empty:
        try:
            sidecar.unlink()
            results.append((sidecar.name, "deleted", "0-byte, no holders"))
        except FileNotFoundError:
            continue
        except OSError as exc:
            results.append((sidecar.name, "error", str(exc)))
    return results


__all__ = [
    "remove_unheld_empty_sidecars",
    "scry_db_status",
    "scry_db_is_healthy",
    "best_scry_backup",
    "daemon_lock_path",
    "daemon_lock_held",
    "open_file_holders",
    "restore_from_backup",
    "repair_fts_tables",
    "auto_restore_if_corrupt",
]
