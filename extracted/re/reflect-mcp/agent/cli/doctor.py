"""Health check subcommand for the reflect CLI."""
from __future__ import annotations

import fcntl
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

from .output import OutputMode, print_list
from .ops.track import (
    _is_pid_alive,
    _read_lock_pid,
)
from .ops.root import resolve_project_root
from agent.lib import schedule_findings as _schedule_findings
from agent.lib.roots import pointer_file
from agent.lib.scry_path import resolve_project_db
from agent.runtime.track_flags import is_manual

def _track_names():
    from .ops.track import list_tracks
    return list_tracks()

DISPATCH_LOG = Path("/tmp/reflect-dispatch.log")

# Module-level sentinels — None means "resolve lazily at call time".
# Tests override these via patch() to control which paths run_checks() sees
# without affecting the MCP server's lazy-resolution behavior (which sets
# REFLECT_PROJECT *before* calling run_checks, not before importing doctor).
PROJECT_ROOT: "Path | None" = None  # type: ignore[assignment]
TRACKS_DIR: "Path | None" = None  # type: ignore[assignment]
SCRY_DB: "Path | None" = None  # type: ignore[assignment]
STATE_DB: "Path | None" = None  # type: ignore[assignment]


def _check(check_id: str, condition: bool, pass_msg: str, warn_msg: str, status_if_fail: str = "WARN") -> dict:
    if condition:
        return {"check": check_id, "status": "PASS", "message": pass_msg}
    return {"check": check_id, "status": status_if_fail, "message": warn_msg}


def _describe_root_step(root: Path) -> str:
    """Say which step of the resolution order (agent.lib.roots) chose *root*."""
    for name in ("REFLECT_PROJECT", "REFLECT_ROOT"):
        value = os.environ.get(name, "").strip()
        if value and Path(value).resolve() == root:
            return f"{name} env"
    try:
        cwd = Path.cwd().resolve()
        if root == cwd or root in cwd.parents:
            return "cwd walk-up"
    except OSError:
        pass
    try:
        if Path(pointer_file().read_text().splitlines()[0].strip()).expanduser() == root:
            return f"pointer file {pointer_file()}"
    except (OSError, RuntimeError, ValueError, IndexError):
        pass
    return "set by the caller"


def _is_site_packages(path: Path) -> bool:
    """Return True if path is inside a Python site-packages directory."""
    return any(
        p in ("site-packages", "dist-packages") for p in path.parts
    )


def run_checks() -> list[dict]:
    # Lazy path resolution — must happen at call time, not import time, so that
    # the MCP server (which sets REFLECT_PROJECT before calling this) resolves to
    # the correct project root rather than the startup-time cwd.
    # Module-level sentinels (PROJECT_ROOT, TRACKS_DIR, SCRY_DB, STATE_DB) are
    # None by default; tests override them via patch() to inject test fixtures.
    import agent.cli.doctor as _mod
    _project_root = _mod.PROJECT_ROOT if _mod.PROJECT_ROOT is not None else resolve_project_root()
    _tracks_dir = _mod.TRACKS_DIR if _mod.TRACKS_DIR is not None else (_project_root / "agent" / "runtime" / "tracks")
    _scry_db = _mod.SCRY_DB if _mod.SCRY_DB is not None else resolve_project_db(_project_root)
    _state_db = _mod.STATE_DB if _mod.STATE_DB is not None else (_project_root / "agent" / "runtime" / "state.db")
    # Alias to local names for readability throughout this function
    PROJECT_ROOT = _project_root  # noqa: N806
    TRACKS_DIR = _tracks_dir  # noqa: N806
    SCRY_DB = _scry_db  # noqa: N806
    STATE_DB = _state_db  # noqa: N806

    results = []

    # 0. project-root resolution — report root + step, warn if site-packages
    _root_step = _describe_root_step(PROJECT_ROOT)
    _in_site = _is_site_packages(PROJECT_ROOT)
    if _in_site:
        results.append({
            "check": "project-root",
            "status": "WARN",
            "message": (
                f"project root resolved to {PROJECT_ROOT} "
                f"(via {_root_step}) — this is inside site-packages; "
                "tools will read the package install dir, not your project. "
                "Start Claude Code from inside your reflect project, or add "
                "\"env\": {\"REFLECT_PROJECT\": \"/path/to/project\"} to the "
                "MCP server entry in ~/.claude.json."
            ),
        })
    else:
        results.append({
            "check": "project-root",
            "status": "PASS",
            "message": f"project root: {PROJECT_ROOT} (via {_root_step})",
        })

    # 1. dispatch tick — crontab (Linux) or LaunchAgent (macOS)
    if sys.platform == "darwin":
        from .ops.launchd import (
            is_launchagent_loaded,
            launchagent_label,
        )
        label = launchagent_label(PROJECT_ROOT)
        has_launchd = is_launchagent_loaded(label)

        # Also check crontab so we can warn about doubled ticks.
        try:
            out = subprocess.run(
                ["crontab", "-l"],
                capture_output=True,
                text=True,
            )
            has_cron = "reflect-dispatch" in out.stdout
        except (OSError, subprocess.SubprocessError):
            has_cron = False

        if has_launchd and has_cron:
            results.append({
                "check": "dispatch-tick",
                "status": "WARN",
                "message": (
                    f"dispatch tick: both LaunchAgent ({label}) and crontab are "
                    "active — ticks will be doubled. Remove the crontab entry "
                    "(`crontab -e`) or uninstall the LaunchAgent "
                    "(`reflect launchd uninstall`)."
                ),
            })
        elif has_launchd:
            results.append(_check(
                "dispatch-tick",
                True,
                f"dispatch tick: LaunchAgent loaded ({label})",
                "",  # unreachable
            ))
        elif has_cron:
            results.append({
                "check": "dispatch-tick",
                "status": "WARN",
                "message": (
                    "dispatch tick: crontab line found, but on macOS cron runs "
                    "outside the user login session and cannot read the Claude "
                    "Keychain credential. Run `reflect launchd install` to switch "
                    "to a LaunchAgent (required for CLI-path and subscription-path)."
                ),
            })
        else:
            results.append(_check(
                "dispatch-tick",
                False,
                "",  # unreachable
                (
                    "dispatch tick: not installed — no LaunchAgent loaded "
                    f"({label}) and no crontab line. "
                    "Run `reflect launchd install` to set up the dispatch tick."
                ),
            ))
    else:
        # Linux / other: check crontab only.
        try:
            out = subprocess.run(
                ["crontab", "-l"],
                capture_output=True,
                text=True,
            )
            has_dispatch = "reflect-dispatch" in out.stdout
        except (OSError, subprocess.SubprocessError):
            has_dispatch = False
        results.append(_check(
            "dispatch-tick",
            has_dispatch,
            "dispatch tick: crontab contains reflect-dispatch",
            "dispatch tick: not in crontab — dispatcher may not be running",
        ))

    # 2. dispatch log freshness (5 min)
    if DISPATCH_LOG.exists():
        age = time.time() - DISPATCH_LOG.stat().st_mtime
        fresh = age < 300
        results.append(_check(
            "dispatch-log-fresh",
            fresh,
            f"dispatch log updated {int(age)}s ago",
            f"dispatch log is stale ({int(age)}s ago) — cron may not be firing",
        ))
    else:
        results.append({
            "check": "dispatch-log-fresh",
            "status": "WARN",
            "message": f"dispatch log not found at {DISPATCH_LOG}",
        })

    # Per-track checks
    now = time.time()
    for name in _track_names():
        track_dir = TRACKS_DIR / name
        lock_path = track_dir / "wake.lock"

        is_disabled = is_manual(track_dir)

        if lock_path.exists() and not is_disabled:
            # Zombie lock: try to acquire a non-blocking flock.
            # If we CAN acquire it, no wake is holding it (idle — fine).
            # If we CANNOT, a wake is running — that's expected when active.
            # A "zombie" is: flock held, but the pid that should own it is dead.
            # Since pids aren't written to the lock file, we detect this by
            # checking if the lock is held AND no reflect-wake process for this
            # track is running.
            try:
                with open(lock_path, "r") as fd:
                    held = False
                    try:
                        fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                        fcntl.flock(fd.fileno(), fcntl.LOCK_UN)
                        # Lock not held — track is idle, no check needed
                    except BlockingIOError:
                        held = True
                if held:
                    # Lock IS held — check if a reflect-wake process exists for this track
                    try:
                        ps_out = subprocess.run(
                            ["pgrep", "-f", f"REFLECT_TRACK={name}"],
                            capture_output=True, text=True
                        )
                        has_process = ps_out.returncode == 0 and ps_out.stdout.strip()
                    except OSError:
                        has_process = True  # can't check; assume OK
                    results.append(_check(
                        f"zombie-lock-{name}",
                        bool(has_process),
                        f"lock held by live wake process",
                        f"lock held but no reflect-wake process found for {name} — zombie lock",
                    ))
            except OSError:
                pass

            # Stuck lock: mtime > 1 hour
            try:
                lock_age = now - lock_path.stat().st_mtime
                results.append(_check(
                    f"stuck-lock-{name}",
                    lock_age < 3600,
                    f"lock age {int(lock_age)}s is within 1 hour",
                    f"lock has been held for {int(lock_age)}s (>{3600}s) — possible stuck wake",
                ))
            except OSError:
                pass

    # Read credential scheme via the shared bootstrap (loads reflect.env,
    # same as wake.py does). bootstrap_reflect_credentials() is idempotent.
    try:
        from agent.lib.credentials import bootstrap_reflect_credentials
        bootstrap_reflect_credentials()
    except Exception:
        pass
    credential_scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")
    use_api = bool(os.environ.get("REFLECT_USE_API"))
    _proxy_scheme = not credential_scheme or credential_scheme == "proxy"
    if use_api and not credential_scheme:
        _proxy_scheme = False  # legacy REFLECT_USE_API=1

    if _proxy_scheme:
        # Proxy: TCP reachability
        proxy_reachable = False
        try:
            with socket.create_connection(("127.0.0.1", 9000), timeout=1):
                proxy_reachable = True
        except (OSError, socket.timeout):
            proxy_reachable = False
        results.append(_check(
            "proxy-running",
            proxy_reachable,
            "Claude OAuth proxy is reachable at 127.0.0.1:9000",
            "Claude OAuth proxy not reachable at 127.0.0.1:9000 — start with"
            " `reflect proxy` or the systemd unit; set REFLECT_USE_API=1 to bypass",
            status_if_fail="WARN",
        ))

        # Proxy: credentials validity
        creds_path = Path.home() / ".claude" / ".credentials.json"
        if creds_path.exists():
            try:
                creds = json.loads(creds_path.read_text())
                expires_at = creds.get("claudeAiOauth", {}).get("expiresAt", 0)
                # expiresAt is in milliseconds
                expires_ts = expires_at / 1000.0
                now_ts = time.time()
                if expires_ts > now_ts + 7 * 86400:
                    results.append({
                        "check": "proxy-credentials-valid", "status": "PASS",
                        "message": (
                            f"OAuth token valid; expires "
                            f"{time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime(expires_ts))}"
                        )})
                elif expires_ts > now_ts:
                    days_left = int((expires_ts - now_ts) / 86400)
                    results.append({
                        "check": "proxy-credentials-valid", "status": "WARN",
                        "message": (
                            f"OAuth token expires in {days_left}d"
                            " — run `claude --version` to refresh"
                        )})
                else:
                    results.append({
                        "check": "proxy-credentials-valid", "status": "FAIL",
                        "message": (
                            "OAuth token expired — run `claude --version` to refresh,"
                            " or set REFLECT_USE_API=1 to bypass"
                        )})
            except (json.JSONDecodeError, OSError, KeyError, TypeError) as e:
                results.append({
                    "check": "proxy-credentials-valid", "status": "WARN",
                    "message": f"Could not parse {creds_path}: {e}"})
        else:
            results.append({
                "check": "proxy-credentials-valid", "status": "WARN",
                "message": (
                    f"Credentials file not found at {creds_path}"
                    " — proxy may not authenticate"
                )})

    elif credential_scheme == "cli":
        # CLI scheme: check that the bundled CLI is logged in.
        import shutil
        try:
            import claude_agent_sdk as _sdk_mod
            _bundled = (
                Path(_sdk_mod.__file__).parent / "_bundled" / "claude"
            )
            if _bundled.exists():
                cli_bin = str(_bundled)
            else:
                cli_bin = shutil.which("claude") or ""
        except Exception:
            cli_bin = shutil.which("claude") or ""

        if not cli_bin:
            results.append({
                "check": "cli-login", "status": "FAIL",
                "message": (
                    "Claude Code CLI binary not found — install claude_agent_sdk"
                    " or ensure `claude` is on PATH"
                )})
        else:
            # Run `claude auth status` with the five CLI-cleared vars removed
            # from the subprocess env so an exported key/base-url cannot change
            # the answer.
            _CLEARED = (
                "ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY",
                "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK",
                "CLAUDE_CODE_USE_VERTEX",
            )
            clean_env = {k: v for k, v in os.environ.items() if k not in _CLEARED}
            try:
                proc = subprocess.run(
                    [cli_bin, "auth", "status", "--output-format", "json"],
                    capture_output=True, text=True, timeout=10,
                    env=clean_env,
                )
                raw = proc.stdout.strip()
                auth_data = json.loads(raw) if raw else {}
                logged_in = bool(auth_data.get("loggedIn", False))
                auth_method = auth_data.get("authMethod", "unknown")
                if logged_in:
                    results.append({
                        "check": "cli-login", "status": "PASS",
                        "message": (
                            f"Claude Code CLI is logged in"
                            f" (authMethod={auth_method})"
                        )})
                else:
                    results.append({
                        "check": "cli-login", "status": "FAIL",
                        "message": (
                            "Claude Code CLI is not logged in"
                            " — run `claude login` to authenticate"
                        )})
            except subprocess.TimeoutExpired:
                results.append({
                    "check": "cli-login", "status": "WARN",
                    "message": "claude auth status timed out (10s)"})
            except (json.JSONDecodeError, OSError, Exception) as e:
                results.append({
                    "check": "cli-login", "status": "WARN",
                    "message": f"claude auth status failed: {e}"})

    # scry DB + state DB — check per project root.
    #
    # When reflect-mcp is installed via `uv tool install` without REFLECT_PROJECT
    # set, PROJECT_ROOT resolves to the install-site directory (not the user's
    # project).  In that case SCRY_DB won't exist at the install site, so we fall
    # back to iterating linked project targets (agent/projects/ symlinks).
    # This produces per-project PASS/WARN entries rather than one spurious WARN
    # pointing at the install-site.  See v0.3.2 CHANGELOG.
    _db_roots: list[tuple[str, Path]] = []  # (label_suffix, project_root)
    if SCRY_DB.exists():
        # Primary root is correct (in-tree dev or REFLECT_PROJECT set) — use it.
        _db_roots.append(("", PROJECT_ROOT))
    else:
        # Primary root has no scry DB — look at linked project targets.
        _projects_dir = PROJECT_ROOT / "agent" / "projects"
        if _projects_dir.is_dir():
            for _entry in sorted(_projects_dir.iterdir()):
                if _entry.name.startswith("."):
                    continue
                if _entry.is_dir() and (
                    _entry.is_symlink() or (_entry / "agent").is_dir()
                ):
                    _db_roots.append((f"-{_entry.name}", _entry.resolve()))
        if not _db_roots:
            # No linked projects found; fall back to primary root so we at least
            # emit a diagnostic (WARN) rather than silently skipping.
            _db_roots.append(("", PROJECT_ROOT))

    for _suffix, _root in _db_roots:
        _scry_db = resolve_project_db(_root)
        results.append(_check(
            f"scry-db{_suffix}",
            _scry_db.exists() and os.access(_scry_db, os.R_OK),
            f"scry DB readable at {_scry_db}",
            f"scry DB not readable at {_scry_db}",
        ))
        # Integrity check: verify the DB is a valid SQLite file, and warn about
        # stale WAL/SHM sidecars that can corrupt a newly-swapped-in database.
        #
        # WAL/SHM files are NORMAL SQLite WAL-mode artifacts — they are created
        # and managed by SQLite during ordinary operation.  They only become
        # problematic when they are STALE: left over from a previous DB session
        # after the DB file itself was replaced (e.g. during scry recovery).
        # Staleness heuristic: a sidecar whose mtime is more than 60s older
        # than the DB's mtime was probably not written alongside the current DB.
        _STALE_THRESHOLD_S = 60
        if _scry_db.exists():
            _wal = Path(str(_scry_db) + "-wal")
            _shm = Path(str(_scry_db) + "-shm")
            # Auto-cleanup of 0-byte WAL/SHM sidecars, only when no scry
            # daemon holds daemon.lock and no process has the DB or the
            # sidecars open. A 0-byte WAL is normal under a live daemon
            # (TRUNCATE checkpoints); unlinking it there corrupts the DB.
            from agent.lib.scry_recovery import remove_unheld_empty_sidecars

            for _sc_name, _sc_action, _sc_detail in remove_unheld_empty_sidecars(
                _scry_db
            ):
                if _sc_action == "deleted":
                    _status, _msg = "PASS", f"stale 0-byte WAL deleted: {_sc_name}"
                elif _sc_action == "skipped_in_use":
                    _status, _msg = (
                        "PASS",
                        f"0-byte {_sc_name} left in place: {_sc_detail}",
                    )
                else:
                    _status, _msg = (
                        "WARN",
                        f"0-byte WAL sidecar found but could not delete "
                        f"{_sc_name}: {_sc_detail}",
                    )
                results.append({
                    "check": f"scry-db-wal-cleanup{_suffix}",
                    "status": _status,
                    "message": _msg,
                })
            _sidecar_paths = [f for f in (_wal, _shm) if f.exists()]
            _has_sidecars = bool(_sidecar_paths)
            # Determine staleness: sidecars are stale if the DB is more than
            # _STALE_THRESHOLD_S newer than the newest sidecar.
            _stale_sidecars: list[Path] = []
            if _has_sidecars:
                _db_mtime = _scry_db.stat().st_mtime
                for _sc in _sidecar_paths:
                    if _db_mtime - _sc.stat().st_mtime > _STALE_THRESHOLD_S:
                        _stale_sidecars.append(_sc)
            _integrity_inconclusive = False  # set True if check was skipped (busy)
            try:
                _conn = sqlite3.connect(str(_scry_db), timeout=30)
                _conn.execute("PRAGMA busy_timeout = 30000")
                _row = _conn.execute("PRAGMA integrity_check").fetchone()
                _conn.close()
                _integrity_ok = bool(_row and _row[0] == "ok")
            except sqlite3.DatabaseError as _dbe:
                _dbe_msg = str(_dbe).lower()
                if any(f in _dbe_msg for f in (
                    "database is locked", "disk i/o error",
                )):
                    # Contended — not corrupt; skip restore this tick,
                    # but surface it so callers know the check was
                    # inconclusive rather than silently passing.
                    _integrity_ok = True
                    _integrity_inconclusive = True
                    results.append({
                        "check": f"scry-db-integrity{_suffix}",
                        "status": "WARN",
                        "message": (
                            f"scry DB integrity check skipped — DB busy "
                            f"({str(_dbe)}). Likely another process holds a "
                            "write lock. Retry once it is idle."
                        ),
                    })
                else:
                    # Includes "vtable constructor failed: scry__bind_fts"
                    # which indicates real DB corruption (not a missing FTS
                    # module — confirmed 2026-12-07 by manual inspection of
                    # the corrupt file).
                    _integrity_ok = False
            # Auto-restore on confirmed corruption: quarantine the broken
            # file and copy in the best integrity-ok backup. Fail-soft;
            # the recovery helper logs to stderr regardless of outcome.
            if not _integrity_ok:
                try:
                    from agent.lib.scry_recovery import auto_restore_if_corrupt
                    _recovery = auto_restore_if_corrupt(_scry_db)
                except Exception as _e:  # never crash the doctor run
                    _recovery = {"status": "error", "message": str(_e)}
                if _recovery.get("status") == "restored":
                    results.append({
                        "check": f"scry-db-auto-restore{_suffix}",
                        "status": "PASS",
                        "message": (
                            f"corrupt scry DB auto-restored from "
                            f"{_recovery.get('from')} "
                            f"(corrupt file preserved as "
                            f"{_recovery.get('quarantine')})"
                        ),
                    })
                    _integrity_ok = True
                    _sidecar_paths = [
                        f for f in (_wal, _shm) if f.exists()
                    ]
                    _has_sidecars = bool(_sidecar_paths)
                    _stale_sidecars = []
                elif _recovery.get("status") == "no_backup":
                    results.append({
                        "check": f"scry-db-auto-restore{_suffix}",
                        "status": "WARN",
                        "message": (
                            f"corrupt scry DB quarantined as "
                            f"{_recovery.get('quarantine')} but no usable "
                            "backup was found — run `scry surface` from the "
                            "project root to rebuild"
                        ),
                    })
                elif str(_recovery.get("status", "")).startswith("skipped"):
                    # Guarded skip: a scry daemon owns the DB, another
                    # process has it open, or another restore is running.
                    # Swapping the file under any of them corrupts it.
                    results.append({
                        "check": f"scry-db-auto-restore{_suffix}",
                        "status": "WARN",
                        "message": (
                            "scry DB looks corrupt; auto-restore skipped: "
                            f"{_recovery.get('message')}"
                        ),
                    })
                elif _recovery.get("status") == "error":
                    results.append({
                        "check": f"scry-db-auto-restore{_suffix}",
                        "status": "WARN",
                        "message": (
                            "scry auto-restore failed: "
                            f"{_recovery.get('message')}"
                        ),
                    })
            if _integrity_inconclusive:
                pass  # WARN already appended in the except branch above
            elif _integrity_ok and not _stale_sidecars:
                _note = (
                    " (WAL mode active)"
                    if _has_sidecars and not _stale_sidecars
                    else ""
                )
                results.append({
                    "check": f"scry-db-integrity{_suffix}",
                    "status": "PASS",
                    "message": f"scry DB is valid SQLite{_note}",
                })
            elif _integrity_ok and _stale_sidecars:
                _stale_names = " ".join(f.name for f in _stale_sidecars)
                results.append({
                    "check": f"scry-db-integrity{_suffix}",
                    "status": "WARN",
                    "message": (
                        f"scry DB valid but stale WAL/SHM sidecars present "
                        f"({_stale_names}) — these predate the current DB and "
                        "may corrupt it after a swap. If corruption occurs: "
                        "confirm no scry process holds the DB (lsof / fuser), "
                        "then move the DB file and both sidecars aside together "
                        "with a timestamped suffix, and rebuild with "
                        "`scry surface`. Never delete the WAL — it may hold "
                        "committed writes not yet checkpointed."
                    ),
                })
            else:
                _msg = f"scry DB at {_scry_db} is not a valid SQLite database"
                if _has_sidecars:
                    _sidecar_names = " ".join(f.name for f in _sidecar_paths)
                    _msg += (
                        f" — WAL/SHM sidecars present ({_sidecar_names})."
                        " To recover: (1) confirm no scry process holds the"
                        " DB (check with `lsof` or `fuser`; look for"
                        " `scry serve` processes); (2) move the DB file and"
                        " both sidecars aside together with a timestamped"
                        " suffix — do NOT delete the WAL, which may hold"
                        " committed writes not yet checkpointed; (3) rebuild"
                        " with `scry surface` from the project root."
                    )
                else:
                    _msg += (
                        " — confirm no scry process holds the DB, then run"
                        " `scry surface` from the project root to rebuild"
                    )
                results.append({
                    "check": f"scry-db-integrity{_suffix}",
                    "status": "ERROR",
                    "message": _msg,
                })
        _state_db = _root / "agent" / "runtime" / "state.db"
        results.append(_check(
            f"state-db{_suffix}",
            _state_db.exists(),
            f"state DB exists at {_state_db}",
            f"state DB not found at {_state_db} (optional)",
        ))

    # Multi-project checks
    projects_dir = PROJECT_ROOT / "agent" / "projects"
    if projects_dir.is_dir():
        for entry in sorted(projects_dir.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_symlink():
                alive = entry.is_dir()
                results.append(_check(
                    f"project-link-{entry.name}",
                    alive,
                    f"symlink {entry.name} -> {os.readlink(str(entry))} resolves",
                    f"dead symlink {entry.name} -> {os.readlink(str(entry))} (target gone)",
                    status_if_fail="ERROR",
                ))
                if alive:
                    # Check reverse-pointer marker exists
                    from .project import _marker_path, _orch_hash, PROJECT_ROOT as PR
                    target = entry.resolve()
                    marker = _marker_path(target)
                    results.append(_check(
                        f"project-marker-{entry.name}",
                        marker.exists(),
                        f"orchestrator marker exists for {entry.name}",
                        f"orchestrator marker missing for {entry.name} — run `reflect project link {entry.name}` to heal",
                    ))
            elif entry.is_dir() and (entry / "agent").is_dir():
                # Nested project — real dir at agent/projects/<name> with its own agent/ subtree.
                from .project import _marker_path
                marker = _marker_path(entry)
                results.append(_check(
                    f"project-nested-{entry.name}",
                    marker.exists(),
                    f"nested project {entry.name} registered",
                    f"nested project {entry.name} missing marker — run `reflect project link {entry}` to heal",
                ))
            else:
                results.append({
                    "check": f"project-entry-{entry.name}",
                    "status": "WARN",
                    "message": f"agent/projects/{entry.name} is not a symlink or nested project",
                })

    # Inbox staleness: unread .md files older than 60min in active track inboxes
    STALE_INBOX_THRESHOLD = 3600  # 60 minutes
    for name in _track_names():
        track_dir = TRACKS_DIR / name
        if (track_dir / "human.flag").exists():
            continue
        if is_manual(track_dir):
            continue
        inbox_dir = track_dir / "inbox"
        if not inbox_dir.is_dir():
            continue
        unread = [f for f in inbox_dir.iterdir() if f.is_file() and f.suffix == ".md"]
        for msg in unread:
            try:
                age = now - msg.stat().st_mtime
            except OSError:
                continue
            if age > STALE_INBOX_THRESHOLD:
                results.append({
                    "check": f"stale-inbox-{name}",
                    "status": "WARN",
                    "message": f"unread inbox message {msg.name} in {name} is {int(age/60)}min old",
                })

    # Stale sandbox worktrees
    try:
        wt_out = subprocess.run(
            ["git", "worktree", "list", "--porcelain"],
            capture_output=True, text=True, cwd=str(PROJECT_ROOT),
        )
        for line in wt_out.stdout.splitlines():
            if line.startswith("worktree ") and ".sandbox-" in line:
                wt_path = line.split("worktree ", 1)[1]
                results.append({
                    "check": "stale-sandbox",
                    "status": "WARN",
                    "message": f"stale sandbox worktree: {wt_path} — run `git worktree remove {wt_path}` to clean up",
                })
    except (OSError, subprocess.SubprocessError):
        pass

    # Orphaned sandbox branches (reflect/sandbox-* with no worktree)
    try:
        br_out = subprocess.run(
            ["git", "branch", "--list", "reflect/sandbox-*"],
            capture_output=True, text=True, cwd=str(PROJECT_ROOT),
        )
        active_sandboxes = set()
        for line in wt_out.stdout.splitlines():
            if line.startswith("branch refs/heads/reflect/sandbox-"):
                active_sandboxes.add(line.split("refs/heads/")[1])
        for line in br_out.stdout.splitlines():
            branch = line.strip().lstrip("* ")
            if branch and branch not in active_sandboxes:
                results.append({
                    "check": "orphan-sandbox-branch",
                    "status": "WARN",
                    "message": f"orphaned sandbox branch: {branch} — run `git branch -D {branch}` to clean up",
                })
    except (OSError, subprocess.SubprocessError):
        pass

    # Preserved DIRTY sandboxes recorded in track status.yaml.
    # DIRTY sandboxes are intentionally kept — they contain work. Doctor
    # surfaces them as INFO so the owning track knows they need attention.
    try:
        import yaml as _yaml_dr
        for _track_name in _track_names():
            _st_path = TRACKS_DIR / _track_name / "status.yaml"
            if not _st_path.exists():
                continue
            try:
                _st_data = _yaml_dr.safe_load(_st_path.read_text())
            except Exception:
                continue
            if not isinstance(_st_data, dict):
                continue
            _preserved = _st_data.get("preserved_sandboxes")
            if not isinstance(_preserved, list) or not _preserved:
                continue
            for _sb in _preserved:
                if not isinstance(_sb, dict):
                    continue
                _wake_id = _sb.get("wake_id", "?")
                _branch = _sb.get("branch", "?")
                _why = _sb.get("exit_reason", "?")
                results.append({
                    "check": f"preserved-sandbox-{_track_name}-{_wake_id}",
                    "status": "INFO",
                    "message": (
                        f"preserved DIRTY sandbox in {_track_name}: "
                        f"wake={_wake_id} branch={_branch} "
                        f"exit={_why} — merge or discard, then remove from "
                        f"status.yaml preserved_sandboxes"
                    ),
                })
    except Exception:
        pass

    # Telemetry check
    try:
        from agent.lib.telemetry import get_status as _get_telemetry_status
        _tel = _get_telemetry_status()
        if _tel["env_disabled"]:
            results.append({
                "check": "telemetry",
                "status": "INFO",
                "message": "disabled via environment variable (DO_NOT_TRACK or REFLECT_TELEMETRY=0)",
            })
        elif not _tel["file_enabled"]:
            results.append({
                "check": "telemetry",
                "status": "INFO",
                "message": "disabled — run `reflect telemetry on` to re-enable",
            })
        elif not _tel["notice_shown"]:
            results.append({
                "check": "telemetry",
                "status": "INFO",
                "message": "pending disclosure — notice will appear on next terminal run",
            })
        else:
            _last = _tel["last_sent_at"] or "never"
            results.append({
                "check": "telemetry",
                "status": "PASS",
                "message": (
                    f"enabled · install_id {_tel['install_id'][:8]}... · "
                    f"last sent {_last} · "
                    "run `reflect telemetry off` to disable"
                ),
            })
    except Exception:
        pass

    # Auth-failed spell check: report any track in a login-failure backoff.
    # Also checks `claude auth status` once globally.
    try:
        from agent.lib.auth_failed import read_auth_failed_state as _af_read
        _af_any = False
        for _af_track in _track_names():
            _af_track_dir = TRACKS_DIR / _af_track
            if (_af_track_dir / "human.flag").exists():
                continue
            _af_state = _af_read(_af_track_dir)
            if _af_state is None:
                continue
            _af_any = True
            _af_first = _af_state.get("first_failed_at", "?")
            _af_last = _af_state.get("last_failed_at", "?")
            _af_count = _af_state.get("consecutive_count", "?")
            _af_retry_ts = int(_af_state.get("retry_at") or 0)
            _af_retry_iso = ""
            try:
                import datetime as _af_dt
                _af_retry_iso = _af_dt.datetime.fromtimestamp(
                    _af_retry_ts, tz=_af_dt.timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ")
            except Exception:
                _af_retry_iso = str(_af_retry_ts)
            _af_alerted = _af_state.get("alert_sent_at") and "yes" or "no"
            results.append({
                "check": f"auth-failed-{_af_track}",
                "status": "WARN",
                "message": (
                    f"{_af_track}: auth_failed spell — {_af_count}x, "
                    f"first {_af_first}, last {_af_last}, "
                    f"retry at {_af_retry_iso}, originator alerted: {_af_alerted}. "
                    f"Fix: run `claude auth login` then `reflect wake start {_af_track}`."
                ),
            })
        if _af_any:
            # Also probe the CLI login state so the originator can confirm.
            try:
                _auth_proc = subprocess.run(
                    ["claude", "auth", "status"],
                    capture_output=True, text=True, timeout=10,
                )
                _auth_ok = _auth_proc.returncode == 0
                _auth_out = (_auth_proc.stdout or "").strip().split("\n")[0]
                results.append({
                    "check": "claude-auth-status",
                    "status": "PASS" if _auth_ok else "WARN",
                    "message": (
                        _auth_out or ("logged in" if _auth_ok else "not logged in")
                    ),
                })
            except (OSError, subprocess.TimeoutExpired, subprocess.SubprocessError) as _ae:
                results.append({
                    "check": "claude-auth-status",
                    "status": "WARN",
                    "message": f"could not run `claude auth status`: {_ae}",
                })
    except Exception:
        pass

    results.append(_check_unfinished_inbox_files(TRACKS_DIR))
    results.append(_check_playwright_driver())

    _halted = None
    try:
        from agent.lib.killswitch import HaltMode, check_halt

        _halt_mode = check_halt(PROJECT_ROOT)
        if _halt_mode is not HaltMode.NORMAL:
            _halted = _halt_mode.value
    except Exception:  # noqa: BLE001 - a check must not break doctor
        pass
    results.extend(_check_schedules(TRACKS_DIR, halted=_halted))
    try:
        from agent.lib import question_lint as _question_lint
        results.extend(_question_lint.doctor_rows(root=PROJECT_ROOT))
    except Exception:  # noqa: BLE001 - a check must not break doctor
        pass
    from .doctor_roots import check_roots
    results.extend(check_roots(PROJECT_ROOT))
    from .doctor_install import check_install
    results.append(check_install(PROJECT_ROOT))
    results.append(_check_docs_link(PROJECT_ROOT))
    results.append(_check_scry_dir(PROJECT_ROOT))
    results.append(_check_questions_snapshot(PROJECT_ROOT))
    results.append(_check_ask_ledger_snapshot(PROJECT_ROOT))
    results.append(_check_reflect_env_names(PROJECT_ROOT))
    results.append(_check_action_item_files(TRACKS_DIR))
    try:
        from agent.runtime import inbox_answers as _inbox_answers
        results.append(_inbox_answers.health(PROJECT_ROOT))
    except Exception:  # noqa: BLE001 - a check must not break doctor
        pass

    return results


# The question log's snapshot job runs hourly; a log whose last line is
# older than this means the dispatcher has not started it.
QUESTIONS_SNAPSHOT_STALE_SECS = 3 * 3600
# Consecutive skipped runs (index lock) before the job is reported.
QUESTIONS_SNAPSHOT_SKIPS = 3


def _check_reflect_env_names(project_root: Path) -> dict:
    """Names in a reflect.env file that no code reads (values are not shown)."""
    from agent.lib import reflect_env  # noqa: PLC0415

    unknown = reflect_env.unknown_names(project_root)
    return _check(
        "reflect-env-names",
        not unknown,
        "every name set in reflect.env is one the code reads",
        "reflect.env sets names no code reads, so they have no effect: "
        + "; ".join(unknown),
    )


def _check_questions_snapshot(project_root: Path, *, now=None) -> dict:
    """The hourly snapshot commit of agent/questions.jsonl."""
    return _check_snapshot("questions-snapshot", "questions_snapshot",
                           project_root, now)


def _check_ask_ledger_snapshot(project_root: Path, *, now=None) -> dict:
    """The hourly snapshot commit of the ask ledger."""
    return _check_snapshot("ask-ledger-snapshot", "ask_ledger_snapshot",
                           project_root, now)


def _check_action_item_files(tracks_dir: Path) -> dict:
    """Action items are requests in the question registry, so an open item
    file is one that never moved (or was written by older code)."""
    try:
        from agent.cli.ops import action_item as ai  # noqa: PLC0415
        left = [p.name for p, _h, _d in ai._scan(Path(tracks_dir), completed=False)]
    except Exception as exc:  # noqa: BLE001 - a check must not break doctor
        return {"check": "action-item-files", "status": "WARN",
                "message": f"action item files could not be read: {exc}"}
    return _check("action-item-files", not left,
                  "no open action item is outside the question registry",
                  f"{len(left)} open action item file(s) outside the question registry: "
                  f"{', '.join(left[:3])}. Run `reflect action-item migrate`.")


def _check_snapshot(check: str, module: str, project_root: Path, now) -> dict:
    """An hourly snapshot commit job (agent/runtime/<module>.py): WARN when
    its last run failed, when the last several runs were skipped, or when
    it has not run for hours.  A job that has never run is not reported."""
    import importlib  # noqa: PLC0415
    import time as _time  # noqa: PLC0415

    try:
        from agent.runtime import record_commit as rc  # noqa: PLC0415
        job = importlib.import_module(f"agent.runtime.{module}")

        lines = job.read_log(Path(project_root))
        if not lines:
            return {"check": check, "status": "PASS",
                    "message": "the snapshot job has not run yet"}
        last = lines[-1]
        if last.get("outcome") == "failed":
            return {"check": check, "status": "WARN",
                    "message": f"the last snapshot run failed: {last.get('error')}"}
        tail = lines[-QUESTIONS_SNAPSHOT_SKIPS:]
        if len(tail) == QUESTIONS_SNAPSHOT_SKIPS and all(
                x.get("outcome") == "skipped" for x in tail):
            return {"check": check, "status": "WARN",
                    "message": f"the last {len(tail)} snapshot runs were skipped: "
                               f"{last.get('reason')}"}
        at = rc._epoch(last.get("began"))
        now = _time.time() if now is None else now
        if at is not None and now - at > QUESTIONS_SNAPSHOT_STALE_SECS:
            return {"check": check, "status": "WARN",
                    "message": f"the snapshot job has not run since {last.get('began')}"}
        return {"check": check, "status": "PASS",
                "message": f"last run {last.get('began')}: {last.get('outcome')}"}
    except Exception as exc:  # noqa: BLE001 - a check must not break doctor
        return {"check": check, "status": "WARN",
                "message": f"could not read the snapshot log: {exc}"}


# A schedule that has been due this long and has not fired is reported.
# The rules and the constant live in agent/lib/schedule_findings.py.
SCHEDULE_OVERDUE_SECS = _schedule_findings.SCHEDULE_OVERDUE_SECS
_schedule_enabled_on_disk = _schedule_findings.enabled_on_disk


def _check_schedules(tracks_dir: Path, *, now=None, halted=None) -> list[dict]:
    """Report schedule files the scheduler will not fire (design DR12).

    Every ``<track>/schedule/*.yaml`` under ``tracks_dir`` is loaded
    with the scheduler's own function,
    ``agent.lib.tick._load_and_validate_schedule``, so this check and
    the scheduler cannot disagree about which files are valid.

    Rows:
      schedule-files       FAIL: enabled files the loader refuses.
      schedule-files-disabled
                           WARN: refused files with ``enabled: false``.
      schedule-recipient   FAIL / WARN (disabled): accepted schedules
                           whose recipient is not a folder under
                           ``tracks_dir``.
      schedule-template    FAIL / WARN (disabled): accepted schedules
                           whose message fails the scheduler's
                           frontmatter validation
                           (``agent.lib.tick._scheduled_message``); the
                           scheduler skips them each time they are due.
      schedule-due-error   FAIL: enabled accepted schedules for which
                           ``_is_due`` raises (skipped on every tick).
      schedule-check-error
                           FAIL: enabled schedules whose check's last run
                           was an error (design.schedule-checks~0a841a52,
                           section 9).
      schedule-overdue     WARN: enabled accepted schedules due for
                           more than SCHEDULE_OVERDUE_SECS that have
                           not fired, on tracks whose schedules the
                           dispatcher evaluates
                           (``agent.lib.tick._schedules_evaluated``).

    ``now`` is a naive UTC datetime (default: the clock).  ``halted``
    is the halt mode's name when the dispatcher is halted; no schedule
    is evaluated then, so the overdue row is not computed.
    """
    try:
        return _check_schedules_inner(tracks_dir, now=now, halted=halted)
    except Exception as exc:  # noqa: BLE001 - a check must not break doctor
        return [{
            "check": "schedule-files",
            "status": "WARN",
            "message": f"could not check schedule files: {exc}",
        }]


def _check_schedules_inner(tracks_dir: Path, *, now, halted) -> list[dict]:
    # The findings come from the one function the dispatcher's schedule
    # message also reads (design DR12.1); this only joins them as rows.
    scan = _schedule_findings.collect(tracks_dir, now=now)
    minutes = _schedule_findings.SCHEDULE_OVERDUE_SECS // 60
    files = scan.files
    tracks_with_files = scan.tracks_with_files

    def items(row: str, status: str) -> list[str]:
        return [
            f"{f.shown}: {f.reason}" for f in scan.findings
            if f.row == row and f.status == status
        ]

    refused_on = items("schedule-files", "FAIL")
    refused_off = items("schedule-files-disabled", "WARN")
    recipient_on = items("schedule-recipient", "FAIL")
    recipient_off = items("schedule-recipient", "WARN")
    template_on = items("schedule-template", "FAIL")
    template_off = items("schedule-template", "WARN")
    due_errors = items("schedule-due-error", "FAIL")
    overdue = items("schedule-overdue", "WARN")

    rows: list[dict] = []
    relax = (
        " Make the file load, or set `enabled: false`. An interval "
        "schedule that has never fired fires at the next tick once "
        "its file loads."
    )
    if refused_on:
        rows.append({
            "check": "schedule-files",
            "status": "FAIL",
            "message": (
                f"{len(refused_on)} enabled schedule file(s) the scheduler "
                "refuses and never fires: " + "; ".join(refused_on) + "." + relax
            ),
        })
    else:
        rows.append({
            "check": "schedule-files",
            "status": "PASS",
            "message": (
                f"{files} schedule file(s) in {tracks_with_files} track(s); "
                "the scheduler refuses no enabled file"
            ),
        })
    if refused_off:
        rows.append({
            "check": "schedule-files-disabled",
            "status": "WARN",
            "message": (
                f"{len(refused_off)} schedule file(s) with `enabled: false` "
                "that the scheduler would refuse if switched on: "
                + "; ".join(refused_off) + "."
            ),
        })

    if recipient_on or recipient_off:
        rows.append({
            "check": "schedule-recipient",
            "status": "FAIL" if recipient_on else "WARN",
            "message": (
                f"{len(recipient_on) + len(recipient_off)} schedule(s) send "
                "to a track that does not exist, so nothing is delivered: "
                + "; ".join(
                    recipient_on + [f"{i} (enabled: false)" for i in recipient_off]
                ) + "."
            ),
        })
    else:
        rows.append({
            "check": "schedule-recipient",
            "status": "PASS",
            "message": "every accepted schedule's recipient is a track folder",
        })

    if template_on or template_off:
        rows.append({
            "check": "schedule-template",
            "status": "FAIL" if template_on else "WARN",
            "message": (
                f"{len(template_on) + len(template_off)} schedule(s) whose "
                "template the scheduler skips each time it is due (the "
                "frontmatter needs from, to, at and kind): "
                + "; ".join(
                    template_on + [f"{i} (enabled: false)" for i in template_off]
                ) + "."
            ),
        })
    else:
        rows.append({
            "check": "schedule-template",
            "status": "PASS",
            "message": (
                "every accepted schedule's message passes the scheduler's "
                "frontmatter validation"
            ),
        })

    if due_errors:
        rows.append({
            "check": "schedule-due-error",
            "status": "FAIL",
            "message": (
                f"{len(due_errors)} enabled schedule(s) the scheduler skips "
                "on every tick because their due time cannot be worked out: "
                + "; ".join(due_errors) + "."
            ),
        })

    failing = [
        f for f in scan.findings
        if f.row == _schedule_findings.CHECK_ERROR_ROW
    ]
    if failing:
        rows.append({
            "check": "schedule-check-error",
            "status": "FAIL",
            "message": (
                f"{len(failing)} schedule check(s) whose last run was an "
                "error, so nothing fires until they work: "
                + "; ".join(
                    f"{f.shown}: {f.reason.rstrip('.')} (errors in a row: "
                    f"{f.check_failure.count}, since {f.check_failure.since})"
                    for f in failing
                )
                + ". Try one with `reflect schedule check <track> <id>`."
            ),
        })

    if halted:
        rows.append({
            "check": "schedule-overdue",
            "status": "INFO",
            "message": (
                f"not checked: the dispatcher is halted ({halted}) and "
                "evaluates no schedule"
            ),
        })
    elif overdue:
        rows.append({
            "check": "schedule-overdue",
            "status": "WARN",
            "message": (
                f"{len(overdue)} enabled schedule(s) due for more than "
                f"{minutes} min and not fired, on tracks the dispatcher "
                "evaluates: " + "; ".join(overdue) + ". See the track's "
                "/tmp/reflect-tick-<track>.log for the scheduler's reason."
            ),
        })
    else:
        rows.append({
            "check": "schedule-overdue",
            "status": "PASS",
            "message": (
                f"no enabled schedule on an evaluated track has been due "
                f"for more than {minutes} min without firing"
            ),
        })
    return rows


def _check_playwright_driver(driver: "tuple[str, str] | None" = None) -> dict:
    """Start the Playwright driver of this install and report whether it runs.

    browser_fetch (agent/runtime/tools.py) talks to Chromium through
    Playwright's driver: a bundled node binary running cli.js. When that
    node cannot start, every browser_fetch call fails with "Connection
    closed while reading from the driver", which names no cause. This
    check runs `node cli.js --version` and, on failure, prints the
    driver's own error line. Playwright 1.65.0 and later bundle a node
    that needs libatomic.so.1, which some hosts lack (2026-12-18).

    ``driver`` is (node_path, cli_path); tests pass a stub. None means
    the running install's driver.
    """
    import tempfile

    check_id = "playwright-driver"
    node = "?"
    try:
        if driver is None:
            from playwright._impl._driver import compute_driver_executable

            driver = tuple(compute_driver_executable())  # type: ignore[assignment]
        node, cli = driver  # type: ignore[misc]
        proc = subprocess.run(
            [node, cli, "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=tempfile.gettempdir(),
        )
    except ImportError as exc:
        return {
            "check": check_id,
            "status": "WARN",
            "message": f"playwright is not importable, browser_fetch cannot run: {exc}",
        }
    except subprocess.TimeoutExpired:
        return {
            "check": check_id,
            "status": "FAIL",
            "message": (
                f"the Playwright driver did not answer --version within 30 s "
                f"({node}); browser_fetch will fail"
            ),
        }
    except Exception as exc:  # noqa: BLE001 - a check must not break doctor
        return {
            "check": check_id,
            "status": "FAIL",
            "message": f"the Playwright driver cannot start: {exc}; browser_fetch will fail",
        }
    out = (getattr(proc, "stdout", "") or "").strip()
    err = getattr(proc, "stderr", "") or ""
    if getattr(proc, "returncode", 1) == 0 and out:
        return {
            "check": check_id,
            "status": "PASS",
            "message": f"Playwright driver starts ({out.splitlines()[0]}; {node})",
        }
    err_lines = [ln.strip() for ln in (err or out).splitlines() if ln.strip()]
    first = err_lines[0] if err_lines else f"exit code {getattr(proc, 'returncode', '?')}, no output"
    return {
        "check": check_id,
        "status": "FAIL",
        "message": (
            f"the Playwright driver cannot start, so browser_fetch fails: {first} "
            f"(node: {node}). Install a playwright whose bundled node runs on "
            "this host, or set PLAYWRIGHT_NODEJS_PATH to a working node."
        ),
    }


def _check_scry_dir(project_root: Path) -> dict:
    """Warn when the project has no scry setup.

    `scry init` makes `.scry/` with a `config.toml`.  A wake's heartbeat
    log can create `.scry/runtime/` on its own, so the folder alone does
    not count; the config file does.  A project made before `.scry/`
    existed keeps its scry in `agent/drivers/@local/scry/` and passes.
    """
    check_id = "scry-dir"
    has = (
        (project_root / ".scry" / "config.toml").is_file()
        or (project_root / ".scry" / "data" / "project.db").is_file()
        or (project_root / "agent" / "drivers" / "@local" / "scry").is_dir()
    )
    if has:
        return {"check": check_id, "status": "PASS",
                "message": "scry is set up in this project"}
    return {"check": check_id, "status": "WARN",
            "message": "no .scry/ directory: this project has no scry, so "
                       "wakes cannot search past reports, lessons or "
                       "designs. Run `scry init` and `reflect docs index` "
                       "in the project folder"}


def _check_docs_link(project_root: Path, docs_dir: "Path | None" = None) -> dict:
    """Report whether the project's link to the shipped docs is current.

    The link is `agent/reflect-docs/`, made by `reflect docs index`.
    `reflect doctor --fix` repairs it.  A source checkout needs none.
    """
    check_id = "reflect-docs-link"
    try:
        from .ops import docs_index

        if docs_index.is_source_checkout(project_root, docs_dir):
            return {"check": check_id, "status": "PASS",
                    "message": "source checkout: the shipped docs are "
                               "indexed in place"}
        s = docs_index.link_state(project_root, docs_dir)
        missing_all = not s["ok"] and not s["stale"] and not s["blocked"]
        if missing_all and not (project_root / docs_index.LINK_DIR).exists():
            return {"check": check_id, "status": "WARN",
                    "message": "reflect-docs link missing: run "
                               "`reflect docs index` (or `reflect doctor "
                               "--fix`)"}
        if s["stale"] or s["missing"] or s["extra"]:
            parts = [f"{k}: {', '.join(s[k])}"
                     for k in ("stale", "missing", "extra") if s[k]]
            return {"check": check_id, "status": "WARN",
                    "message": "reflect-docs link stale ("
                               + "; ".join(parts)
                               + "): run `reflect docs index` (or "
                               "`reflect doctor --fix`)"}
        return {"check": check_id, "status": "PASS",
                "message": f"reflect-docs link current "
                           f"({len(s['ok'])} entries)"}
    except Exception as exc:  # noqa: BLE001 - a check must not break doctor
        return {"check": check_id, "status": "WARN",
                "message": f"could not check the reflect-docs link: {exc}"}


def _fix_docs_link(project_root: Path) -> "str | None":
    """`reflect doctor --fix`: run `reflect docs index` when the link is
    stale or missing.  Returns a line to print, or None when nothing
    needed fixing."""
    from .ops import docs_index

    if docs_index.is_source_checkout(project_root):
        return None
    if not docs_index.is_stale(project_root):
        return None
    res = docs_index.index_docs(project_root)
    line = f"fix: reflect docs index -> {res['status']}"
    if res["error"]:
        line += f" ({res['error']})"
    return line


def _check_unfinished_inbox_files(tracks_dir: Path) -> dict:
    """List inbox files that are unfinished and at least 10 minutes old.

    An unfinished file (empty, or a frontmatter block still open) is not
    routed or consumed (agent/runtime/inbox_ready.py). One that stays
    unfinished is a message somebody meant to send and did not.
    """
    check_id = "unfinished-inbox-files"
    try:
        from agent.runtime.inbox_ready import STALE_SECS, stale_unfinished

        found: list[str] = []
        if tracks_dir.is_dir():
            for td in sorted(tracks_dir.iterdir()):
                if not td.is_dir() or td.is_symlink() or td.name.startswith("."):
                    continue
                for path, reason, age in stale_unfinished(td):
                    try:
                        shown = path.relative_to(tracks_dir)
                    except ValueError:
                        shown = path
                    found.append(f"{shown} ({reason}, {age // 60} min)")
        if not found:
            return {
                "check": check_id,
                "status": "PASS",
                "message": (
                    f"no unfinished inbox files older than {STALE_SECS // 60} min"
                ),
            }
        return {
            "check": check_id,
            "status": "WARN",
            "message": (
                f"{len(found)} unfinished inbox file(s) not delivered: "
                + "; ".join(found)
                + ". Write the message with `reflect track send` or one "
                "atomic write, or delete the leftover file."
            ),
        }
    except Exception as exc:  # noqa: BLE001 - a check must not break doctor
        return {
            "check": check_id,
            "status": "WARN",
            "message": f"could not scan for unfinished inbox files: {exc}",
        }


def cmd_doctor(args) -> None:
    mode = OutputMode(args.output)
    if getattr(args, "fix", False):
        try:
            line = _fix_docs_link(resolve_project_root())
        except Exception as exc:  # noqa: BLE001
            line = f"fix: reflect docs index failed ({exc})"
        if line and mode != OutputMode.JSON:
            print(line)
    checks = run_checks()

    if mode == OutputMode.JSON:
        print(json.dumps(checks, indent=2))
    else:
        # Human output
        from rich.console import Console
        from rich.table import Table

        try:
            from rich.markup import escape as rich_escape

            console = Console()
            table = Table(show_header=True, header_style="bold")
            table.add_column("check")
            table.add_column("status")
            table.add_column("message")
            _STATUS_STYLES: dict[str, str] = {
                "PASS": "green",
                "WARN": "yellow",
                "ERROR": "red",
                "FAIL": "red",
                "INFO": "dim blue",
            }
            for c in checks:
                status = c["status"]
                style = _STATUS_STYLES.get(status, "")
                if style:
                    status_cell = f"[{style}]{status}[/{style}]"
                else:
                    status_cell = rich_escape(status)
                table.add_row(
                    c["check"],
                    status_cell,
                    rich_escape(c["message"]),
                )
            console.print(table)
        except ImportError:
            # Plain text fallback
            for c in checks:
                print(f"[{c['status']}] {c['check']}: {c['message']}")

    # Exit codes: 2 for ERROR or FAIL, 1 for WARN, 0 otherwise.
    statuses = {c["status"] for c in checks}
    if "ERROR" in statuses or "FAIL" in statuses:
        sys.exit(2)
    elif "WARN" in statuses:
        sys.exit(1)
    else:
        sys.exit(0)
