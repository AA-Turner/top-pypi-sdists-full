# @scry.entry
# id: code.killswitch~6f67fd98
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:kill-switch"
#   - "kill-switch"
#   - "topic:emergency-stop"
#   - "emergency-stop"
#   - "scope:substrate"
#   - "substrate"
#   - "halt.flag"
#   - "panic.flag"
#   - "topic:dispatcher"
#   - "dispatcher"
# summary: >
#   Two-tier emergency kill-switch helper. Provides check_halt() →
#   {normal, graceful, panic} based on existence of
#   agent/runtime/locks/{halt,panic}.flag, plus panic_hunt() which SIGKILL's
#   wake.lock-registered reflect-wake processes (cmdline-guarded) and logs
#   each kill to agent/runtime/locks/panic.log. Implements
#   spec.emergency-kill-switch~2c92b50f FR1, FR2 (precheck input), FR4
#   (process-hunt). Also: killswitch, check_halt, panic_hunt, halt.flag,
#   panic.flag, dispatcher precheck, process-group SIGKILL, cmdline guard,
#   panic.log, INV-EXISTENCE-IS-SIGNAL, INV-PANIC-PRECEDES-GRACEFUL,
#   INV-CMDLINE-GUARD.
# rationale: >
#   Centralizes the kill-switch primitives so dispatcher precheck and
#   `reflect wake start` gate call the same helper (spec INV-MANUAL-PARITY).
#   Keeps the hot-path (check_halt) to two os.path.exists calls and the
#   destructive sweep (panic_hunt) self-contained for testing.
# applies: implementing dispatcher halt precheck, gating reflect wake start, arming panic, writing kill-switch tests, debugging a halt that did not honor a flag
# seeded_questions:
#   - "How does check_halt decide between normal/graceful/panic?"
#   - "Where do halt.flag and panic.flag live?"
#   - "How does panic_hunt avoid killing arbitrary PIDs?"
#   - "killswitch module entry point"
#   - "panic process-hunt cmdline guard"
#   - "What writes to panic.log?"
# implements:
#   - spec.emergency-kill-switch~2c92b50f#FR1
#   - spec.emergency-kill-switch~2c92b50f#FR4
# @scry.entry.end
"""Two-tier emergency kill-switch helpers.

Implements spec.emergency-kill-switch~2c92b50f. Two filesystem sentinels:

- agent/runtime/locks/halt.flag    — graceful halt
- agent/runtime/locks/panic.flag   — panic halt

Existence is the signal (INV-EXISTENCE-IS-SIGNAL). File body is operator
metadata only.
"""
from __future__ import annotations

import errno
import os
import signal
import time
from enum import Enum
from pathlib import Path
from typing import Iterable, Optional

from agent.lib.root import resolve_project_root

# ── Public API ────────────────────────────────────────────────────────────


class HaltMode(str, Enum):
    NORMAL = "normal"
    GRACEFUL = "graceful"
    PANIC = "panic"


LOCKS_REL = Path("agent/runtime/locks")
HALT_FLAG_NAME = "halt.flag"
PANIC_FLAG_NAME = "panic.flag"
PANIC_LOG_NAME = "panic.log"

# Substring required in /proc/<pid>/cmdline for panic_hunt to signal a PID
# (INV-CMDLINE-GUARD).
CMDLINE_WHITELIST = "reflect-wake"


def _locks_dir(project_root: Optional[Path] = None) -> Path:
    root = project_root or resolve_project_root()
    return root / LOCKS_REL


def halt_flag_path(project_root: Optional[Path] = None) -> Path:
    return _locks_dir(project_root) / HALT_FLAG_NAME


def panic_flag_path(project_root: Optional[Path] = None) -> Path:
    return _locks_dir(project_root) / PANIC_FLAG_NAME


def panic_log_path(project_root: Optional[Path] = None) -> Path:
    return _locks_dir(project_root) / PANIC_LOG_NAME


def check_halt(project_root: Optional[Path] = None) -> HaltMode:
    """Return current halt mode.

    Two os.path.exists() calls at most (FR2.4). Panic checked first
    (INV-PANIC-PRECEDES-GRACEFUL). Missing locks dir → NORMAL (FR1.3).
    """
    panic = panic_flag_path(project_root)
    if panic.exists():
        return HaltMode.PANIC
    halt = halt_flag_path(project_root)
    if halt.exists():
        return HaltMode.GRACEFUL
    return HaltMode.NORMAL


# Written by the dispatcher at every tick (agent/runtime/dispatch.py): the
# halt mode that tick ran in.  It says "panic" from the first tick under
# panic until the first tick after `reflect panic clear` has run.
LAST_TICK_MODE_NAME = ".last-tick-mode"


def panic_in_effect(project_root: Optional[Path] = None) -> bool:
    """True from `reflect panic` until the first dispatcher run after
    `reflect panic clear` has finished its clean-up.

    That is the time in which a dead wake.lock is the trace of a wake
    killed on the originator's order (panic_hunt), not of a crash: the
    panic flag is set, or the flag is gone and the dispatcher has not
    yet run its post-panic step (the last tick's mode is still
    "panic").  A reader that removes a dead lock in this time starts no
    crash wait (agent/runtime/lib/crash_wait.py).

    Reads two files and writes nothing.  Any error reads as False.
    """
    try:
        if panic_flag_path(project_root).exists():
            return True
        last = _locks_dir(project_root) / LAST_TICK_MODE_NAME
        return last.is_file() and last.read_text(encoding="utf-8").strip() == "panic"
    except Exception:  # noqa: BLE001
        return False


def ensure_locks_dir(project_root: Optional[Path] = None) -> Path:
    """mkdir -p the locks dir; return its path."""
    d = _locks_dir(project_root)
    d.mkdir(parents=True, exist_ok=True)
    return d


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _append_panic_log(line: str, project_root: Optional[Path] = None) -> None:
    try:
        ensure_locks_dir(project_root)
        with open(panic_log_path(project_root), "a", encoding="utf-8") as f:
            f.write(line if line.endswith("\n") else line + "\n")
    except Exception:
        # Defensive: never block the panic path on logging failure.
        pass


def _read_cmdline(pid: int) -> str:
    """Return /proc/<pid>/cmdline as a single string (nulls → spaces).

    Returns "" if unavailable (non-Linux, race, perm denied).
    """
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            raw = f.read()
        return raw.replace(b"\x00", b" ").decode("utf-8", errors="replace")
    except OSError:
        return ""


def _iter_wake_locks(project_root: Path) -> Iterable[Path]:
    """Yield all wake.lock paths under tracks/*/wake.lock — global,
    project-nested, and synthetic instance sub-locks
    (tracks/*/.instances/*/wake.lock per
    design.synthetic-track-instances~e05399ab §Q1).
    """
    tracks_dir = project_root / "agent" / "runtime" / "tracks"
    if tracks_dir.is_dir():
        for track in sorted(tracks_dir.iterdir()):
            if track.name.startswith("."):
                continue
            lock = track / "wake.lock"
            if lock.is_file():
                yield lock
            # Synthetic instances: .instances/{n}/wake.lock
            instances_dir = track / ".instances"
            if instances_dir.is_dir():
                for inst in sorted(instances_dir.iterdir()):
                    if not inst.is_dir() or inst.name.startswith("."):
                        continue
                    inst_lock = inst / "wake.lock"
                    if inst_lock.is_file():
                        yield inst_lock
    projects_dir = project_root / "agent" / "projects"
    if projects_dir.is_dir():
        for proj in sorted(projects_dir.iterdir()):
            if proj.name.startswith("."):
                continue
            t = proj / "agent" / "runtime" / "tracks"
            if not t.is_dir():
                continue
            for track in sorted(t.iterdir()):
                if track.name.startswith("."):
                    continue
                lock = track / "wake.lock"
                if lock.is_file():
                    yield lock
                # Synthetic instances
                instances_dir = track / ".instances"
                if instances_dir.is_dir():
                    for inst in sorted(instances_dir.iterdir()):
                        if not inst.is_dir() or inst.name.startswith("."):
                            continue
                        inst_lock = inst / "wake.lock"
                        if inst_lock.is_file():
                            yield inst_lock


def _track_name_from_lock(lock_path: Path) -> str:
    return lock_path.parent.name


def panic_hunt(
    project_root: Optional[Path] = None,
    *,
    _kill_fn=None,
    _killpg_fn=None,
    _getpgid_fn=None,
    _cmdline_reader=None,
) -> list[dict]:
    """One-shot process-hunt sweep (FR4).

    Reads every wake.lock under tracks (global + project-nested), verifies
    each PID against the cmdline whitelist, then SIGKILLs the wake's
    process group. Each event is appended to panic.log and returned as a
    dict in the result list.

    Args (testing-only): override the kill/killpg/getpgid/cmdline-reader
    callables to make the sweep observable without touching real PIDs.
    """
    root = project_root or resolve_project_root()
    ensure_locks_dir(root)

    kill_fn = _kill_fn or os.kill
    killpg_fn = _killpg_fn or os.killpg
    getpgid_fn = _getpgid_fn or os.getpgid
    cmdline_reader = _cmdline_reader or _read_cmdline

    results: list[dict] = []

    for lock in _iter_wake_locks(root):
        track = _track_name_from_lock(lock)
        try:
            raw = lock.read_text(encoding="utf-8", errors="replace").strip()
        except FileNotFoundError:
            _record(results, track, None, "parse-error", lock=str(lock),
                    reason="vanished", project_root=root)
            continue
        except OSError as e:
            _record(results, track, None, "parse-error", lock=str(lock),
                    reason=str(e), project_root=root)
            continue

        if not raw:
            _record(results, track, None, "parse-error", lock=str(lock),
                    reason="empty", project_root=root)
            continue

        first_line = raw.splitlines()[0].strip()
        try:
            pid = int(first_line)
        except ValueError:
            _record(results, track, None, "parse-error", lock=str(lock),
                    reason=f"non-integer: {first_line!r}",
                    project_root=root)
            continue

        # Liveness (FR4.3)
        try:
            kill_fn(pid, 0)
        except ProcessLookupError:
            _record(results, track, pid, "already-dead", project_root=root)
            continue
        except PermissionError:
            # Still alive (kernel told us so by refusing).
            pass
        except OSError as e:
            if e.errno == errno.ESRCH:
                _record(results, track, pid, "already-dead",
                        project_root=root)
                continue
            # Treat any other error as live and try to kill.

        # Cmdline guard (FR4.4 / INV-CMDLINE-GUARD)
        cmdline = cmdline_reader(pid)
        if CMDLINE_WHITELIST not in cmdline:
            _record(results, track, pid, "cmdline-mismatch",
                    cmdline=cmdline, project_root=root)
            continue

        # SIGKILL the process group; fall back to single-PID (FR4.5)
        try:
            pgid = getpgid_fn(pid)
            killpg_fn(pgid, signal.SIGKILL)
            _record(results, track, pid, "killed-pgroup", pgid=pgid,
                    project_root=root)
        except OSError:
            try:
                kill_fn(pid, signal.SIGKILL)
                _record(results, track, pid, "killed", project_root=root)
            except OSError as e2:
                _record(results, track, pid, "parse-error",
                        reason=f"kill-failed: {e2}", project_root=root)

    return results


def _record(
    results: list[dict],
    track: str,
    pid: Optional[int],
    result: str,
    *,
    project_root: Path,
    **extra,
) -> None:
    entry = {"ts": _iso_now(), "track": track, "pid": pid, "result": result}
    entry.update(extra)
    results.append(entry)
    # panic.log line: ISO\ttrack\tpid\tresult
    pid_s = str(pid) if pid is not None else "-"
    _append_panic_log(
        f"{entry['ts']}\t{track}\t{pid_s}\t{result}",
        project_root=project_root,
    )


# ── Post-panic state-summary (FR5) ───────────────────────────────────────


SUMMARY_HEADER = "post-panic state summary"


def _emit(out, line: str) -> None:
    print(line, file=out, flush=True)


def emit_post_panic_summary(
    project_root: Optional[Path] = None,
    *,
    out=None,
    cleanup_stale_locks: bool = True,
) -> list[Path]:
    """Emit the one-shot post-panic state summary (FR5).

    Writes to `out` (stdout if None) AND appends to panic.log with a
    delimiting header (FR5.7). Optionally unlinks stale wake.lock files
    (FR5.8). Returns the list of stale lock paths it cleaned up.

    INV-SUMMARY-ONE-SHOT is the caller's contract — this function emits
    unconditionally when called.
    """
    import sys as _sys

    root = project_root or resolve_project_root()
    if out is None:
        out = _sys.stdout

    ts = _iso_now()
    header = f"{SUMMARY_HEADER} — {ts} — review before normal operation"
    lines: list[str] = [header]

    # Section A: stale wake.lock files
    stale: list[tuple[str, int, Path]] = []
    for lock in _iter_wake_locks(root):
        track = _track_name_from_lock(lock)
        try:
            raw = lock.read_text(encoding="utf-8", errors="replace").strip()
            pid = int(raw.splitlines()[0].strip())
        except (OSError, ValueError, IndexError):
            continue
        try:
            os.kill(pid, 0)
            # alive — not stale
        except ProcessLookupError:
            stale.append((track, pid, lock))
        except PermissionError:
            # alive
            pass
        except OSError:
            stale.append((track, pid, lock))

    if stale:
        for track, pid, lock in stale:
            lines.append(f"STALE\t{track}\t{pid}\t{lock}")
    else:
        lines.append("STALE\tnone")

    # Section B + C: followup counts (and blocked counts)
    followup_counts = _per_track_followup_counts(root)
    for track, (active, blocked) in followup_counts.items():
        lines.append(f"FOLLOWUP\t{track}\t{active}")
    for track, (active, blocked) in followup_counts.items():
        lines.append(f"BLOCKED\t{track}\t{blocked}")

    # Section D: heartbeat ages
    hb_ages = _per_track_heartbeat_ages(root)
    for track, age in hb_ages.items():
        if age is None:
            lines.append(f"HEARTBEAT\t{track}\tnever")
        else:
            lines.append(f"HEARTBEAT\t{track}\t{int(age)}")

    # Emit to stdout/out
    for line in lines:
        _emit(out, line)

    # Append to panic.log with delimiter
    log_lines = ["=== post-panic state-summary ==="] + lines + [
        "=== end post-panic state-summary ==="
    ]
    _append_panic_log("\n".join(log_lines), project_root=root)

    cleaned: list[Path] = []
    if cleanup_stale_locks:
        for _, _, lock in stale:
            try:
                lock.unlink()
                cleaned.append(lock)
            except OSError:
                pass
    return cleaned


def _iter_track_dirs(root: Path) -> Iterable[Path]:
    tracks_dir = root / "agent" / "runtime" / "tracks"
    if tracks_dir.is_dir():
        for track in sorted(tracks_dir.iterdir()):
            if track.is_dir() and not track.name.startswith("."):
                yield track
    projects_dir = root / "agent" / "projects"
    if projects_dir.is_dir():
        for proj in sorted(projects_dir.iterdir()):
            if proj.name.startswith("."):
                continue
            t = proj / "agent" / "runtime" / "tracks"
            if not t.is_dir():
                continue
            for track in sorted(t.iterdir()):
                if track.is_dir() and not track.name.startswith("."):
                    yield track


def _per_track_followup_counts(root: Path) -> dict[str, tuple[int, int]]:
    """Return {track_name: (active_count, blocked_count)}."""
    out: dict[str, tuple[int, int]] = {}
    for track in _iter_track_dirs(root):
        fdir = track / "followup"
        if not fdir.is_dir():
            out[track.name] = (0, 0)
            continue
        active = sum(
            1 for p in fdir.iterdir()
            if p.is_file() and p.suffix == ".md" and not p.name.startswith(".")
        )
        blocked_dir = fdir / "blocked-on-trigger"
        blocked = 0
        if blocked_dir.is_dir():
            blocked = sum(
                1 for p in blocked_dir.iterdir()
                if p.is_file() and p.suffix == ".md"
            )
        out[track.name] = (active, blocked)
    return out


def _per_track_heartbeat_ages(root: Path) -> dict[str, Optional[float]]:
    """Return {track_name: age_in_seconds | None}."""
    out: dict[str, Optional[float]] = {}
    # Reflection writes a global heartbeat.log; per-track age comes from
    # the latest entry naming that track. Cheap pass: read the global log
    # once if it exists.
    hb = root / "agent" / "drivers" / "@local" / "scry" / "runtime" / "heartbeat.log"
    last_by_track: dict[str, float] = {}
    if hb.is_file():
        try:
            with open(hb, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) < 2:
                        continue
                    ts_s, track_name = parts[0], parts[1]
                    try:
                        # Accept either 2026-05-22T17:27:14Z or
                        # 2026-05-22T17-27-14Z
                        norm = ts_s.replace("-", ":", 100)
                        # restore date dashes (first two)
                        # Simpler: parse with strptime trying both shapes
                        from datetime import datetime as _dt, timezone as _tz
                        parsed = None
                        for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H-%M-%SZ"):
                            try:
                                parsed = _dt.strptime(ts_s, fmt).replace(tzinfo=_tz.utc)
                                break
                            except ValueError:
                                pass
                        if parsed is None:
                            continue
                        last_by_track[track_name] = parsed.timestamp()
                    except Exception:
                        continue
        except OSError:
            pass

    now = time.time()
    for track in _iter_track_dirs(root):
        ts = last_by_track.get(track.name)
        out[track.name] = (now - ts) if ts is not None else None
    return out
