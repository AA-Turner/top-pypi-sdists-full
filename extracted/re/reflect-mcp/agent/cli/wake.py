"""Wake subcommands for the reflect CLI."""
from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .output import OutputMode, print_list, print_table
from .ops.root import resolve_project_root
from .ops.track import (
    _effective_tracks_dir,
    _is_pid_alive,
    _read_lock_pid,
    list_tracks as _track_names,
)


def _running_wakes() -> list[dict]:
    tracks_dir = _effective_tracks_dir()
    results = []
    for name in _track_names():
        track_dir = tracks_dir / name
        lock_path = track_dir / "wake.lock"
        if not lock_path.exists():
            continue
        pid = _read_lock_pid(lock_path)
        if pid is None:
            continue
        if not _is_pid_alive(pid):
            continue

        # Calculate runtime
        runtime_secs = None
        lws_path = track_dir / "last-wake-start.timestamp"
        try:
            start_ts = int(lws_path.read_text().strip())
            runtime_secs = int(time.time()) - start_ts
        except (OSError, ValueError):
            pass

        pause_file = track_dir / "pause.requested"
        state = "paused" if pause_file.exists() else "running"
        results.append({
            "track": name,
            "pid": pid,
            "runtime": runtime_secs,
            "state": state,
        })
    return results


def cmd_wake_list(args) -> None:
    mode = OutputMode(args.output)
    wakes = _running_wakes()

    if not wakes:
        if mode == OutputMode.HUMAN:
            print("No wakes currently running.")
        else:
            import json
            print(json.dumps([], indent=2))
        return

    rows = [
        [w["track"], w["pid"], f"{w['runtime']}s" if w["runtime"] is not None else "-", w["state"]]
        for w in wakes
    ]
    print_table(["track", "pid", "runtime", "state"], rows, mode)


def cmd_wake_start(args) -> None:
    import json as _json
    root = resolve_project_root()
    name = args.track
    force = getattr(args, "force", False)
    do_await = getattr(args, "await_", False)
    timeout_secs = getattr(args, "timeout", None)
    mode = OutputMode(args.output)
    track_dir = _effective_tracks_dir() / name

    if not track_dir.exists():
        print(f"Track '{name}' not found.", file=sys.stderr)
        sys.exit(1)

    # Human-track gate: refuse to wake a human-inbox track. A track that
    # carries ``human.flag`` is a surface for human-targeted messages, not
    # an agent. The dispatcher's cron path already excludes these; this is
    # the matching gate on the manual-start path.
    try:
        from agent.runtime.track_flags import is_human as _is_human
        if _is_human(track_dir):
            print(
                f"refused: track '{name}' carries human.flag; "
                "human-inbox tracks are never wake-fired.",
                file=sys.stderr,
            )
            sys.exit(2)
    except SystemExit:
        raise
    except Exception:
        pass

    # Kill-switch gate (spec.emergency-kill-switch~2c92b50f FR3).
    # Panic refuses; graceful allows (with stderr notice).
    try:
        from agent.lib.killswitch import HaltMode, check_halt
        _halt_mode = check_halt(root)
        if _halt_mode is HaltMode.PANIC:
            print(
                "panic.flag is set; clear it "
                "(rm agent/runtime/locks/panic.flag) to resume.",
                file=sys.stderr,
            )
            sys.exit(2)
        if _halt_mode is HaltMode.GRACEFUL:
            print("manual start during graceful halt", file=sys.stderr)
    except SystemExit:
        raise
    except Exception:
        # Defensive: never block manual start on a precheck import error.
        pass

    lock_path = track_dir / "wake.lock"

    if lock_path.exists():
        pid = _read_lock_pid(lock_path)
        alive = pid is not None and _is_pid_alive(pid)

        if alive and not force:
            print(
                f"Wake already running for '{name}' (pid {pid}). "
                "Use --force to override.",
                file=sys.stderr,
            )
            sys.exit(1)

        if alive and force:
            print(f"Stopping existing wake (pid {pid})...")
            stop_file = track_dir / "stop.requested"
            stop_file.touch()

            # Wait up to 30s for the process to exit
            deadline = time.time() + 30
            while time.time() < deadline:
                if not _is_pid_alive(pid):
                    break
                time.sleep(1)
            else:
                print(f"Process {pid} did not exit after 30s, sending SIGKILL...")
                try:
                    import signal
                    os.kill(pid, signal.SIGKILL)
                except (OSError, ProcessLookupError):
                    pass

            # Clean up lock and stop file
            try:
                lock_path.unlink()
            except OSError:
                pass
            try:
                stop_file.unlink()
            except OSError:
                pass

    if do_await:
        # Atomic start-and-await: no race window between start and await.
        from .ops.wake import start_wake_await
        result = start_wake_await(name, timeout_secs=timeout_secs)
        if mode == OutputMode.JSON:
            print(_json.dumps(result, indent=2))
        else:
            state = result["state"]
            duration = result.get("duration_secs", 0)
            report = result.get("report_path")
            wake_id = result.get("wake_id", "")
            print(f"Wake {wake_id} finished: {state} ({duration}s)")
            if report:
                print(f"  report: {report}")
            if "error" in result:
                print(f"  error: {result['error']}", file=sys.stderr)
        return

    # Spawn the wake as a detached subprocess so the CLI process (and any
    # enclosing session) survives.  Using os.execvpe here would *replace*
    # the current process, which crashes any Claude/agent session that
    # invoked `reflect wake start` via a Bash tool call.
    import subprocess
    from pathlib import Path as _Path

    # This starts instance 0 on the track's own model: the lock checked
    # above is the track-level wake.lock. hand_start_env (ops/wake.py,
    # shared with start_wake) drops the caller's REFLECT_INSTANCE and,
    # inside a wake, its REFLECT_MODEL.
    from .ops.wake import hand_start_env
    env = hand_start_env(name)
    log_path = _Path(f"/tmp/reflect-wake-{name}.log")
    try:
        log_fh = log_path.open("w")
        proc = subprocess.Popen(
            [sys.executable, "-m", "agent.runtime.wake"],
            env=env,
            cwd=str(root),
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=log_fh,
        )
        log_fh.close()
        print(f"Wake started for '{name}' (pid {proc.pid}), log: {log_path}")
    except Exception as exc:
        print(f"Failed to start wake: {exc}", file=sys.stderr)
        sys.exit(1)


def cmd_wake_await(args) -> None:
    """CLI handler for `reflect wake await <track>`."""
    import json as _json
    from .ops.wake import await_wake
    name = args.track
    timeout_secs = getattr(args, "timeout", None)
    next_wake = getattr(args, "next_", False)
    mode = OutputMode(args.output)

    result = await_wake(name, timeout_secs=timeout_secs, next_wake=next_wake)

    if mode == OutputMode.JSON:
        print(_json.dumps(result, indent=2))
        return

    state = result["state"]
    duration = result.get("duration_secs", 0)
    report = result.get("report_path")
    wake_id = result.get("wake_id") or ""
    error = result.get("error")
    reason = result.get("reason")

    if state == "no-wake-running":
        print(f"No wake currently running for '{name}'.")
    else:
        label = f"Wake {wake_id} " if wake_id else ""
        print(f"{label}finished: {state} ({duration}s)")
        if report:
            print(f"  report: {report}")
        if error:
            print(f"  error: {error}", file=sys.stderr)
        if reason:
            print(f"  reason: {reason}")


def cmd_wake_stop(args) -> None:
    name = args.track
    track_dir = _effective_tracks_dir() / name

    if not track_dir.exists():
        print(f"Track '{name}' not found.", file=sys.stderr)
        sys.exit(1)

    stop_file = track_dir / "stop.requested"
    stop_file.touch()
    print(f"Stop requested for '{name}'. The wake will wind down gracefully.")


def cmd_wake_pause(args) -> None:
    from .ops.wake import pause_wake
    name = args.track
    result = pause_wake(name)
    if result["ok"]:
        print(result["message"])
    else:
        print(result["message"], file=sys.stderr)
        sys.exit(1)


def cmd_wake_resume(args) -> None:
    from .ops.wake import resume_wake
    name = args.track
    result = resume_wake(name)
    if result["ok"]:
        print(result["message"])
    else:
        print(result["message"], file=sys.stderr)
        sys.exit(1)


def _parse_wakes_tsv() -> list[dict]:
    wakes_tsv = resolve_project_root() / "agent" / "runtime" / "wakes.tsv"
    if not wakes_tsv.exists():
        return []
    rows = []
    try:
        lines = wakes_tsv.read_text().splitlines()
        if not lines:
            return []
        headers = lines[0].split("\t")
        for line in lines[1:]:
            if not line.strip():
                continue
            parts = line.split("\t")
            row = dict(zip(headers, parts))
            # Normalize legacy cost_usd column → api_equivalent_usd
            if "cost_usd" in row and "api_equivalent_usd" not in row:
                row["api_equivalent_usd"] = row.pop("cost_usd")
            rows.append(row)
    except OSError:
        pass
    return rows


def _get_wake_track(wake_id: str) -> Optional[str]:
    """Try to read track.name from wake directory."""
    wake_dir = resolve_project_root() / "agent" / "runtime" / "wakes" / wake_id
    track_name_file = wake_dir / "track.name"
    try:
        return track_name_file.read_text().strip()
    except OSError:
        return None


def cmd_wake_history(args) -> None:
    mode = OutputMode(args.output)
    track_filter = getattr(args, "track", None)
    limit = getattr(args, "limit", 20)

    rows = _parse_wakes_tsv()

    if track_filter:
        # Filter by track if track.name file exists; else show all (no info to filter by)
        filtered = []
        for row in rows:
            wake_track = _get_wake_track(row.get("wake_id", ""))
            if wake_track is None or wake_track == track_filter:
                filtered.append(row)
        rows = filtered

    rows = rows[-limit:]

    if not rows:
        if mode == OutputMode.HUMAN:
            print("No wake history found.")
        else:
            import json
            print(json.dumps([], indent=2))
        return

    headers = ["wake_id", "started_at", "ended_at", "slept_clean", "num_turns", "api_equivalent_usd", "early_break_reason"]

    if mode == OutputMode.HUMAN:
        table_rows = []
        for row in rows:
            started = row.get("started_at", "")
            ended = row.get("ended_at", "")
            # Format timestamps if numeric
            try:
                started = datetime.fromtimestamp(int(started), tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
            except (ValueError, OSError):
                pass
            try:
                ended = datetime.fromtimestamp(int(ended), tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
            except (ValueError, OSError):
                pass

            # Duration
            duration = "-"
            try:
                s = int(row.get("started_at", ""))
                e = int(row.get("ended_at", ""))
                duration = f"{e - s}s"
            except (ValueError, TypeError):
                pass

            table_rows.append([
                row.get("wake_id", ""),
                started,
                duration,
                row.get("slept_clean", ""),
                row.get("num_turns", ""),
                row.get("api_equivalent_usd") or row.get("cost_usd", ""),
                row.get("early_break_reason", "")[:40],
            ])
        print_table(
            ["wake_id", "started_at", "duration", "clean", "turns", "api_equiv_usd", "reason"],
            table_rows,
            mode,
        )
    else:
        import json
        out = [{h: row.get(h, "") for h in headers} for row in rows]
        print(json.dumps(out, indent=2))
