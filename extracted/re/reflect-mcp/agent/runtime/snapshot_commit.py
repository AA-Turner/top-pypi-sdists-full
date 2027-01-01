# @scry.entry
# id: code.snapshot-commit~0dad621d
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:runtime", "runtime", "topic:git", "git", "topic:snapshot",
#        "snapshot", "topic:preserved-record", "preserved-record"]
# summary: >
#   The shared round of an hourly snapshot commit: take the record commit
#   step's lock, skip within the hour, commit only the paths a prepare
#   function names with git commit --only, skip on index.lock, append one
#   log line. Used by the question log and ask ledger snapshots. Also:
#   snapshot_commit, run_round, prepare, commit --only, index lock skip.
# rationale: >
#   Two records are committed on the same hourly clock; the skip and
#   commit rules live in one place.
# applies: >
#   adding another hourly snapshot commit, changing how a snapshot round
#   commits or skips, debugging a failed snapshot round
# seeded_questions:
#   - "How does an hourly snapshot commit work?"
#   - "snapshot round index lock skip"
# @scry.entry.end
"""One round of an hourly snapshot commit, shared by the rounds that
keep a runtime record in git (questions_snapshot, ask_ledger_snapshot).

One round, in order:

  1. take the record commit step's lock without waiting; held -> skip
  2. from a dispatcher start, skip when the round's log shows a commit
     within the last 55 minutes
  3. ``prepare`` names the paths of the snapshot (and may write them);
     ``git status`` of those paths; unchanged -> log and end
  4. an ``index.lock`` file exists -> skip (never waited on or removed)
  5. ``git commit --only -- <the changed paths>``

``--only`` takes the paths from the working tree and leaves every other
staged file staged and out of the commit.  A round never pushes and
never takes the land lock.  Every run appends one line to its log.
"""
from __future__ import annotations

import fcntl
import json
import time
from pathlib import Path
from typing import Any, Callable

from agent.runtime import record_commit as rc

# A dispatcher round starts 60 minutes after the last; 55 leaves room
# for the start jitter and still stops a second start inside the hour.
MIN_INTERVAL_SECONDS = 55 * 60

Prepare = Callable[[Path, dict], list[str]]


def read_log(root: Path, log_rel: str) -> list[dict[str, Any]]:
    try:
        text = (Path(root) / log_rel).read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _within_the_hour(root: Path, log_rel: str, now: float) -> bool:
    for rec in reversed(read_log(root, log_rel)):
        if rec.get("outcome") == "committed":
            at = rc._epoch(rec.get("began"))
            return at is not None and 0 <= now - at < MIN_INTERVAL_SECONDS
    return False


def _skip(rec: dict[str, Any], reason: str) -> None:
    rec.update(outcome="skipped", reason=reason)


def _commit(root: Path, rec: dict[str, Any], now: float, log_rel: str,
            subject: str, prepare: Prepare) -> None:
    if rec["trigger"] != "cli" and _within_the_hour(root, log_rel, now):
        return _skip(rec, "within the hour")
    paths = prepare(root, rec)
    changed: list[str] = []
    untracked: list[str] = []
    if paths:
        status = rc._git(root, "--no-optional-locks", "status", "--porcelain",
                         "--untracked-files=all", "--", *paths)
        if status.returncode != 0:
            raise RuntimeError(f"git status failed: {rc._err(status)}")
        for line in status.stdout.decode("utf-8", "replace").splitlines():
            changed.append(line[3:])
            if line[:2] == "??":
                untracked.append(line[3:])
    if not changed:
        rec["outcome"] = "unchanged"
        return
    if rc._git_path(root, "index.lock").exists():
        return _skip(rec, "index lock")
    if untracked:
        # git cannot commit --only a path it does not know; an
        # intent-to-add entry holds no content for another commit to take.
        proc = rc._git(root, "add", "--intent-to-add", "--", *untracked)
        if proc.returncode != 0:
            if b"index.lock" in (proc.stderr or b""):
                return _skip(rec, "index lock")
            raise RuntimeError(f"git add failed: {rc._err(proc)}")
    proc = rc._git(root, "commit", "--only", "-m", subject, "--", *changed)
    if proc.returncode != 0:
        if b"index.lock" in (proc.stderr or b""):
            return _skip(rec, "index lock")
        raise RuntimeError(f"git commit failed: {rc._err(proc)}")
    rec.update(outcome="committed", commit=rc._commit_hash(root, proc.stdout))


def run_round(root: Path, *, log_rel: str, subject: str, prepare: Prepare,
              trigger: str = "cli", now: float | None = None) -> dict[str, Any]:
    """Run one snapshot round in root and return its log line.

    outcome: "committed", "unchanged", "skipped" (``reason`` says why:
    index lock, within the hour, another round holds the step's lock) or
    "failed" (``error``).  Every outcome is appended to ``log_rel``.
    """
    root = Path(root)
    now = time.time() if now is None else now
    rec: dict[str, Any] = {"began": rc._iso(now), "trigger": trigger,
                           "outcome": "failed", "commit": None, "error": None}
    try:
        lock_path = rc._git_path(root, rc._LOCK_NAME)
        with open(lock_path, "a") as lock_fd:
            try:
                fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                _skip(rec, "another round holds the step's lock")
            else:
                _commit(root, rec, now, log_rel, subject, prepare)
    except Exception as exc:  # noqa: BLE001 — a round always logs
        rec.update(outcome="failed", error=f"{type(exc).__name__}: {exc}")
    rec["ended"] = rc._iso(time.time())
    try:
        log = root / log_rel
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
    except OSError:
        pass
    return rec


def describe(rec: dict[str, Any], noun: str, log_name: str) -> str:
    outcome = rec.get("outcome")
    if outcome == "committed":
        return f"{noun} snapshot {str(rec.get('commit') or '')[:9]}"
    if outcome == "unchanged":
        return f"{log_name} unchanged"
    if outcome == "skipped":
        return f"{noun} snapshot skipped: {rec.get('reason')}"
    return f"{noun} snapshot failed: {rec.get('error')}"
