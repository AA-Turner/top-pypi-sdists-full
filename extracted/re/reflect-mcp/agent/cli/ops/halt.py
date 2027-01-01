# @scry.entry
# id: code.cli-halt~6f67fd99
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:kill-switch"
#   - "kill-switch"
#   - "topic:cli"
#   - "cli"
#   - "halt.flag"
#   - "panic.flag"
#   - "reflect-halt"
#   - "reflect-panic"
# summary: >
#   CLI verb implementations for `reflect halt arm/clear/status` and
#   `reflect panic arm/clear` (spec.emergency-kill-switch~2c92b50f FR6).
#   Thin wrappers around touch/rm of halt.flag / panic.flag plus the
#   panic process-hunt. Also: reflect halt arm, reflect halt clear,
#   reflect halt status, reflect panic arm, reflect panic clear,
#   killswitch CLI, --wait drain.
# rationale: >
#   Provides operator-ergonomic verbs that write metadata headers and
#   trigger the panic process-hunt synchronously, while preserving
#   plain-touch/rm parity (FR6.2).
# applies: arming the kill-switch from the CLI, clearing it, checking halt status, draining via --wait
# seeded_questions:
#   - "How do I arm graceful halt?"
#   - "reflect halt arm CLI"
#   - "How does --wait drain in-flight wakes?"
#   - "reflect panic arm what does it do"
# implements:
#   - spec.emergency-kill-switch~2c92b50f#FR6
#   - spec.emergency-kill-switch~2c92b50f#DR2
# @scry.entry.end
"""CLI verbs for halt / panic kill-switch (FR6)."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from agent.lib.killswitch import (
    HaltMode,
    check_halt,
    ensure_locks_dir,
    halt_flag_path,
    panic_flag_path,
    panic_log_path,
    panic_hunt,
)
from agent.lib.root import resolve_project_root


def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write_flag_body(flag: Path, op: str, reason: str | None) -> None:
    """Write metadata header into the flag file (FR1.5).

    Header is operator-readable; the dispatcher never parses it.
    """
    parts = [
        f"armed-at: {_iso_now()}",
        f"op: {op}",
        f"reason: {reason or ''}",
        "",
    ]
    flag.write_text("\n".join(parts), encoding="utf-8")


def _list_live_wake_pids(root: Path) -> list[tuple[str, int, Path]]:
    """Return [(track, pid, lock_path), ...] for currently-live wake.lock entries."""
    out: list[tuple[str, int, Path]] = []
    for tracks_root in (root / "agent" / "runtime" / "tracks",):
        if not tracks_root.is_dir():
            continue
        for track in sorted(tracks_root.iterdir()):
            if track.is_symlink():  # an old name of a track already visited
                continue
            lock = track / "wake.lock"
            if not lock.is_file():
                continue
            try:
                raw = lock.read_text(encoding="utf-8").strip()
                pid = int(raw.splitlines()[0].strip())
            except (OSError, ValueError, IndexError):
                continue
            try:
                os.kill(pid, 0)
                out.append((track.name, pid, lock))
            except (ProcessLookupError, PermissionError, OSError):
                pass
    # project-nested
    projects = root / "agent" / "projects"
    if projects.is_dir():
        for proj in sorted(projects.iterdir()):
            if proj.name.startswith("."):
                continue
            t = proj / "agent" / "runtime" / "tracks"
            if not t.is_dir():
                continue
            for track in sorted(t.iterdir()):
                lock = track / "wake.lock"
                if not lock.is_file():
                    continue
                try:
                    raw = lock.read_text(encoding="utf-8").strip()
                    pid = int(raw.splitlines()[0].strip())
                except (OSError, ValueError, IndexError):
                    continue
                try:
                    os.kill(pid, 0)
                    out.append((track.name, pid, lock))
                except (ProcessLookupError, PermissionError, OSError):
                    pass
    return out


# ── halt verbs ────────────────────────────────────────────────────────────


def cmd_halt_arm(args) -> None:
    root = resolve_project_root()
    ensure_locks_dir(root)
    flag = halt_flag_path(root)
    reason = getattr(args, "reason", None)
    wait = getattr(args, "wait", False)
    timeout = getattr(args, "timeout", 600)

    try:
        _write_flag_body(flag, op="halt-arm", reason=reason)
    except OSError as e:
        print(f"halt arm failed: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"halt.flag armed at {flag}")

    if not wait:
        return

    deadline = time.time() + timeout
    drained: set[str] = set()
    while True:
        live = _list_live_wake_pids(root)
        live_tracks = {t for t, _, _ in live}
        # Print newly-drained tracks
        # (any track that was live earlier but isn't now)
        remaining_now = live_tracks
        if not remaining_now:
            for track, _pid, _lock in live:
                pass  # nothing live
            print("DRAINED all", flush=True)
            return
        if time.time() > deadline:
            for track, pid, _lock in live:
                print(f"TIMEOUT\t{track}\t{pid}", flush=True)
            sys.exit(1)
        time.sleep(2)


def cmd_halt_clear(args) -> None:
    root = resolve_project_root()
    flag = halt_flag_path(root)
    try:
        flag.unlink()
        print(f"halt.flag cleared at {flag}")
    except FileNotFoundError:
        print("halt.flag not present (no-op)")
    except OSError as e:
        print(f"halt clear failed: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_halt_status(args) -> None:
    root = resolve_project_root()
    mode = check_halt(root)
    halt = halt_flag_path(root)
    panic = panic_flag_path(root)
    plog = panic_log_path(root)

    print(f"mode: {mode.value}")
    if halt.exists():
        body = halt.read_text(encoding="utf-8", errors="replace")
        print("---")
        print(f"halt.flag: {halt}")
        print(body.rstrip())
    if panic.exists():
        body = panic.read_text(encoding="utf-8", errors="replace")
        print("---")
        print(f"panic.flag: {panic}")
        print(body.rstrip())

    if plog.is_file():
        try:
            lines = plog.read_text(encoding="utf-8", errors="replace").splitlines()
            tail = lines[-10:]
            print("---")
            print(f"panic.log (last {len(tail)} of {len(lines)}):")
            for line in tail:
                print(f"  {line}")
        except OSError:
            pass


# ── panic verbs ───────────────────────────────────────────────────────────


def cmd_panic_arm(args) -> None:
    root = resolve_project_root()
    ensure_locks_dir(root)
    flag = panic_flag_path(root)
    reason = getattr(args, "reason", None)

    try:
        _write_flag_body(flag, op="panic-arm", reason=reason)
    except OSError as e:
        print(f"panic arm failed: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"panic.flag armed at {flag}", flush=True)
    print("running panic process-hunt ...", flush=True)
    results = panic_hunt(root)

    killed = [r for r in results if r["result"] in {"killed", "killed-pgroup"}]
    skipped = [r for r in results if r["result"] not in {"killed", "killed-pgroup"}]

    print(f"hunt: killed={len(killed)} skipped={len(skipped)}")
    for r in results:
        pid = r.get("pid")
        print(f"  {r['track']}\t{pid}\t{r['result']}")


def cmd_panic_clear(args) -> None:
    root = resolve_project_root()
    flag = panic_flag_path(root)
    try:
        flag.unlink()
        print(f"panic.flag cleared at {flag}")
        print(
            "post-panic state-summary will be emitted on the next "
            "dispatcher tick."
        )
    except FileNotFoundError:
        print("panic.flag not present (no-op)")
    except OSError as e:
        print(f"panic clear failed: {e}", file=sys.stderr)
        sys.exit(1)
