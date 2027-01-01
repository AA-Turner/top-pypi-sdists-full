# @scry.entry
# id: code.worktree-sweep-step~a850a438
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:runtime", "runtime", "topic:worktree", "worktree",
#        "topic:free-space", "free-space", "topic:dispatch", "dispatch",
#        "topic:reflect-land", "reflect-land", "worktree-sweep"]
# summary: >
#   The hourly worktree step (unit WT2 of
#   design.worktree-lifecycle-and-free-space~cce2e594). The dispatcher
#   calls start_if_due(root) on each live tick; when a round is due
#   (60 minutes after the last round began, and only once the log holds
#   one round a hand started) it starts one detached round. A round
#   reads bin/reflect-land's records in <git common dir>/reflect-land/
#   (queue tickets, <slug>.state files with outcome=running), keeps
#   each slug whose process still runs with its recorded start time,
#   and runs `bin/reflect-worktree sweep --keep-slug ...`, which removes
#   every covered worktree that is landed, clean and not in use. The
#   step removes nothing itself. Run by hand: python -m
#   agent.runtime.worktree_sweep [--dry-run]. Output of dispatcher
#   rounds: /tmp/reflect-worktree-sweep.log. Also: worktree sweep,
#   hourly sweep, remove landed worktrees, keep-slug, land queued,
#   land running, start_if_due, due, worktree-log.jsonl action sweep,
#   started_by hand dispatch, WT2, disk full worktrees.
# rationale: >
#   On 2026-12-17 /mnt/ext had 103 MB free and 18 of 38 worktrees were
#   fully on main: a wake that ends early never reaches "remove your
#   worktree". This step removes them when no wake asks.
# applies: >
#   changing when worktrees are removed automatically, debugging a
#   worktree that vanished, debugging a worktree that was not removed,
#   running the sweep by hand, changing bin/reflect-land's record format
# seeded_questions:
#   - "What removes landed worktrees every hour?"
#   - "Why was my worktree removed?"
#   - "When does the worktree sweep run?"
#   - "worktree sweep keep-slug land queued running"
#   - "How do I run the worktree sweep by hand?"
# implements:
#   - "design.worktree-lifecycle-and-free-space~cce2e594"
# @scry.entry.end
"""The hourly worktree step (rules ST1 to ST5).

    python -m agent.runtime.worktree_sweep [--root R] [--dry-run]
                                           [--trigger hand|dispatch]

The step knows when a round is due and which slugs have a land queued
or running.  It removes nothing: `bin/reflect-worktree sweep` does.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# The worktree log; bin/reflect-worktree LOG_REL.  A round's line has
# action "sweep", "began" and "started_by".
LOG_REL = "agent/runtime/state/worktree-log.jsonl"
COMMAND_REL = "bin/reflect-worktree"
ROUND_INTERVAL_SECONDS = 60 * 60
DISPATCH_LOG = "/tmp/reflect-worktree-sweep.log"


def _command(root: Path) -> Path:
    return Path(root) / COMMAND_REL


def _epoch(text: str | None) -> float | None:
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def read_rounds(root: Path) -> list[dict]:
    """The round lines of the worktree log, oldest first."""
    try:
        text = (Path(root) / LOG_REL).read_text(encoding="utf-8")
    except OSError:
        return []
    rounds = []
    for line in text.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("action") == "sweep":
            rounds.append(rec)
    return rounds


def due(root: Path, now: float | None = None) -> bool:
    """Rule ST1 and ST5: false where bin/reflect-worktree does not
    exist, and until the log holds one round a hand started; then true
    when the last round began 60 minutes ago or more."""
    if not _command(root).is_file():
        return False
    rounds = read_rounds(root)
    if not any(r.get("started_by") == "hand" for r in rounds):
        return False
    now = time.time() if now is None else now
    began = _epoch(rounds[-1].get("began"))
    return began is None or now - began >= ROUND_INTERVAL_SECONDS


# ---- the land's records (rule ST4) ------------------------------------------

def _stat_fields(pid: int) -> list[str]:
    try:
        text = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return []
    return text.rsplit(") ", 1)[-1].split()


def _process_is(pid_text: str, start_text: str) -> bool:
    """The record counts: its process runs, is not a zombie and has the
    recorded start time.  A pid or start time that is missing or not a
    number counts too: when the step cannot tell, it keeps."""
    if not pid_text.isdigit() or not start_text.isdigit():
        return True
    f = _stat_fields(int(pid_text))
    return bool(f) and f[0] != "Z" and len(f) > 19 and f[19] == start_text


def _read_record(path: Path) -> dict[str, str]:
    rec: dict[str, str] = {}
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return rec
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            rec[key.strip()] = value.strip()
    return rec


def git_common_dir(root: Path) -> Path | None:
    r = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--path-format=absolute",
         "--git-common-dir"], capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return Path(r.stdout.strip())


def land_slugs(root: Path) -> list[str]:
    """Each slug with a land queued (a ticket) or running (a state file
    with outcome=running) whose record counts by rule ST4."""
    common = git_common_dir(root)
    if common is None:
        return []
    land = common / "reflect-land"
    slugs: set[str] = set()
    queue = land / "queue"
    for ticket in (sorted(queue.iterdir()) if queue.is_dir() else []):
        if not ticket.is_file():
            continue
        rec = _read_record(ticket)
        if rec.get("slug") and _process_is(rec.get("pid", ""),
                                           rec.get("pid_start", "")):
            slugs.add(rec["slug"])
    for state in (sorted(land.glob("*.state")) if land.is_dir() else []):
        rec = _read_record(state)
        if rec.get("outcome") != "running":
            continue
        slug = rec.get("slug") or state.stem
        if slug and slug != "_" and _process_is(rec.get("pid", ""),
                                                 rec.get("pid_start", "")):
            slugs.add(slug)
    return sorted(slugs)


# ---- a round (rule ST3) -------------------------------------------------------

def run_round(root: Path, *, dry_run: bool = False,
              trigger: str = "hand") -> int:
    """Read the land's records, then run the checkout's own
    `bin/reflect-worktree sweep` with one --keep-slug per slug."""
    root = Path(root)
    command = _command(root)
    if not command.is_file():
        print(f"[worktree-sweep] {command} does not exist; nothing to do",
              flush=True)
        return 0
    keep = land_slugs(root)
    if dry_run:
        print(f"[worktree-sweep] would keep slugs: {', '.join(keep) or '-'}",
              flush=True)
    argv = [sys.executable, str(command), "sweep", "--started-by", trigger]
    for slug in keep:
        argv += ["--keep-slug", slug]
    if dry_run:
        argv.append("--dry-run")
    env = {**os.environ, "REFLECT_WORKTREE_REPO": str(root)}
    return subprocess.run(argv, cwd=str(root), env=env).returncode


def start_if_due(root: Path, now: float | None = None) -> bool:
    """Rule ST2: start one round as a detached process when one is due.
    Returns at once and never raises."""
    try:
        root = Path(root)
        if not due(root, now):
            return False
        with open(DISPATCH_LOG, "a") as log_fd:
            subprocess.Popen(
                [sys.executable, "-m", "agent.runtime.worktree_sweep",
                 "--root", str(root), "--trigger", "dispatch"],
                cwd=str(root), start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=log_fd, stderr=log_fd)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[worktree-sweep] start error: {exc}", file=sys.stderr)
        return False


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(
        prog="python -m agent.runtime.worktree_sweep",
        description="Run one round of the hourly worktree step.")
    parser.add_argument("--root", default=None,
                        help="project root (default: the reflect project root)")
    parser.add_argument("--trigger", choices=("hand", "dispatch"),
                        default="hand")
    parser.add_argument("--dry-run", action="store_true",
                        help="print what a round would keep, remove and "
                             "leave; change nothing")
    args = parser.parse_args(argv)
    if args.root:
        root = Path(args.root)
    else:
        from agent.lib.root import resolve_project_root  # noqa: PLC0415
        root = resolve_project_root()
    return run_round(root, dry_run=args.dry_run, trigger=args.trigger)


if __name__ == "__main__":
    sys.exit(main())
