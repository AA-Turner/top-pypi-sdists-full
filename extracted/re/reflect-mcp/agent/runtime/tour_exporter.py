# @scry.entry
# id: code.tour-exporter~2c7a2460
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   Tour mode's air feed exporter, a detached sidecar started by
#   reflect-dispatch each tick when agent/runtime/tour.yaml says
#   enabled. Reads what running wakes' transcripts gained and appends
#   what may be shown to the air log. No network or model call; fails
#   closed. `log --date` prints a day as plain text. Also:
#   tour_exporter, air feed, air log, run_pass, launch, /tmp/reflect-
#   tour-exporter.log, U1.
# rationale: >
#   A stream is a publication channel, so one piece of code decides what
#   may be shown.
# applies: >
#   debugging the air log, turning tour mode on, reading a day of the
#   air feed, changing when the exporter runs
# seeded_questions:
#   - "How do I read the tour air log?"
#   - "Why is the tour exporter publishing nothing?"
#   - "tour_exporter sidecar pass"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Tour mode's exporter — a detached sidecar, run like the progress summarizer.

Each pass reads what running wakes' transcripts gained and appends what
may be shown to the air log (agent/lib/tour_air.py). It makes no network
call and calls no model. It does nothing unless agent/runtime/tour.yaml
says ``enabled: true``. It fails closed: a config it cannot read stops
the pass, and a wake with a line it cannot read is dropped from the feed.

    python -m agent.runtime.tour_exporter              one pass
    python -m agent.runtime.tour_exporter log [--date] a day as plain text
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from agent.lib import secret_redact, tour_air
from agent.lib.root import resolve_project_root
from agent.lib.tour_marks import Marks
from agent.lib.tour_wake import WakeFeed, new_state
from agent.runtime.progress_summarizer import _read_running_instances

LOG = "/tmp/reflect-tour-exporter.log"
DEADLINE_S = 110
MAX_READ = 16 * 1024 * 1024
LATE_S = 300  # a wake first seen older than this airs counts, not history


def _say(msg: str) -> None:
    print(f"{dt.datetime.now(dt.timezone.utc):%FT%TZ} [tour-exporter] {msg}", flush=True)


def _started(wake_id: str, now: float) -> float:
    try:
        return dt.datetime.strptime(wake_id[:20], "%Y-%m-%dT%H-%M-%SZ").replace(
            tzinfo=dt.timezone.utc).timestamp()
    except ValueError:
        return now


def _read(feed: WakeFeed, transcript: Path) -> None:
    """Feed the complete new lines; drop the wake on one that cannot be read."""
    offset = feed.s["offset"]
    try:
        with transcript.open("rb") as f:
            f.seek(offset)
            raw = f.read(MAX_READ)
    except FileNotFoundError:
        return
    end = raw.rfind(b"\n") + 1
    if not end:
        if len(raw) >= MAX_READ:
            feed.drop()
        return
    feed.s["offset"] = offset + end
    try:
        for line in raw[:end].split(b"\n"):
            if line.strip():
                feed.line(json.loads(line.decode("utf-8")))
    except Exception as exc:  # noqa: BLE001 — fail closed
        _say(f"dropped {feed.wake}: {type(exc).__name__}")
        feed.drop()


def _redacted(value, secrets: Path):
    if isinstance(value, str):
        return secret_redact.redact(value, secrets)[0]
    if isinstance(value, dict):
        return {k: _redacted(v, secrets) for k, v in value.items()}
    return value


def run_pass(project_root: Path, now: dt.datetime | None = None) -> list[dict]:
    """One pass. Returns the events it logged."""
    now = now or dt.datetime.now(dt.timezone.utc)
    root = Path(os.path.realpath(project_root))
    state_path = root / tour_air.STATE_REL / "state.json"
    try:
        state = json.loads(state_path.read_text())
    except (OSError, ValueError):
        state = {}
    marks = Marks.load(root, state.get("roots") or {})
    if marks is None or not marks.enabled:
        return []
    wakes: dict = state.get("wakes") or {}
    tracks = root / "agent" / "runtime" / "tracks"
    running = {w: (t, n) for t, n, _dir, w in _read_running_instances(tracks)}
    events: list[dict] = []
    for wake_id in sorted(set(running) | set(wakes)):
        quiet = False
        if wake_id not in wakes:
            track, n = running[wake_id]
            started = _started(wake_id, now.timestamp())
            wakes[wake_id] = new_state(track, n, started, str(root))
            quiet = now.timestamp() - started > LATE_S
        s = wakes[wake_id]
        feed = WakeFeed(marks, wake_id, s, quiet)
        if not s["dropped"]:
            _read(feed, root / "agent" / "runtime" / "wakes" / s["track"]
                  / wake_id / "transcript.jsonl")
        if not s["dropped"]:
            feed.worktrees()
        if not s["dropped"]:
            feed.announce()
            stats = feed.stats(now.timestamp())
            changed = {k: v for k, v in stats.items() if k != "elapsed_s"}
            if wake_id not in running:
                if s["announced"]:
                    feed.emit("end", **stats)
            elif feed.aired and changed != s["stats"]:
                s["stats"] = changed
                feed.emit("stats", **stats)
        events.extend(feed.events)
        s["logged"] = s["logged"] or bool(feed.events)
        if wake_id not in running:
            del wakes[wake_id]

    secrets = secret_redact.secrets_dir()
    seq = int(state.get("seq") or 0)
    stamp = now.strftime(tour_air.STAMP)
    out = []
    for event in events:
        seq += 1
        out.append({"seq": seq, "at": stamp, **_redacted(event, secrets)})
    tour_air.append(root, out)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"seq": seq, "wakes": wakes, "roots": marks.roots}))
    os.replace(tmp, state_path)
    return out


def launch(project_root: Path) -> None:
    """Start one detached pass when the config turns the exporter on."""
    marks = Marks.load(project_root)
    if marks is None or not marks.enabled:
        return
    with open(LOG, "a") as log:
        subprocess.Popen(
            [sys.executable, "-m", "agent.runtime.tour_exporter"],
            cwd=str(project_root), start_new_session=True, stdout=log, stderr=log,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tour_exporter")
    sub = parser.add_subparsers(dest="cmd")
    show = sub.add_parser("log", help="print one UTC day of the air log")
    show.add_argument("--date", help="YYYY-MM-DD (today when left out)")
    args = parser.parse_args(argv)
    root = resolve_project_root()
    if args.cmd == "log":
        sys.stdout.write(tour_air.render_text(tour_air.read_events(root, args.date)))
        return 0
    lock = root / tour_air.STATE_REL / "exporter.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("w") as fd:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        signal.alarm(DEADLINE_S)
        try:
            run_pass(root)
        except Exception as exc:  # noqa: BLE001 — publish nothing
            _say(f"pass failed, nothing published: {type(exc).__name__}: {exc}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
