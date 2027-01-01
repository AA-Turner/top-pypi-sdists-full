# <!-- @scry.entry
# id: code.benchmark-ledger-commit~bd5b4ba6
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "topic:record-commit"
#   - "record-commit"
#   - "topic:git"
#   - "git"
#   - "unit-c"
# summary: >
#   Commits the benchmark ledger files to git (unit C, C4 of
#   design.benchmark-lifecycle-loop~4ff27575 section 14). One round
#   reads no scry row (no writer keeps rows since question 1165); it
#   commits the changed
#   agent/runtime/tracks/*/state/benchmark-ledger.jsonl files (and the
#   unowned ledger agent/runtime/state/benchmark-ledger.jsonl), with their
#   month files state/benchmark-ledger/YYYY-MM.jsonl, in one
#   commit that holds ledger files only, subject "ledger: <time>, N
#   files", and appends a line to agent/runtime/state/ledger-commit.jsonl.
#   Cadence: the record commit step runs a ledger round right after
#   each of its own rounds, once an hour; by hand it is `reflect
#   benchmark ledger-commit`. A ledger has no size limit here; a ledger
#   the privacy guard refuses is left out and named in the log. The
#   month files a roll makes are committed in the same way. Also:
#   month files, benchmark-ledger/YYYY-MM.jsonl,
#   C4, who commits benchmark-ledger.jsonl, ledger commit cadence,
#   ledger files untracked, ledger-commit.jsonl fields, run_round.
# rationale: >
#   The ledger files were untracked, so one disk held the only copy of
#   the record. The record commit step already knows how to commit in
#   the shared checkout without taking another process's staged files;
#   this reuses its lock, its index-lock wait and its privacy guard.
# applies: >
#   asking why a ledger file is uncommitted, changing how often ledgers
#   are committed, reading ledger-commit.jsonl, debugging a failed
#   ledger commit round
# seeded_questions:
#   - "When are the benchmark ledger files committed to git?"
#   - "Why is a benchmark-ledger.jsonl file not committed?"
#   - "What is in agent/runtime/state/ledger-commit.jsonl?"
#   - "ledger commit round cadence hourly"
# implements:
#   - "design.benchmark-lifecycle-loop~4ff27575"
# @scry.entry.end -->
"""The ledger commit round (unit C, C4).

The round takes the record commit step's own lock, so the two never
run at once, and commits with ``git commit --only`` on the ledger paths
it names: nothing another process staged goes into the commit.
"""
# @scry.bind ledger-commit-impl~bd5b4ba6 design.benchmark-lifecycle-loop~4ff27575#Decision
from __future__ import annotations

import fcntl
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from agent.runtime import record_commit as rc
from agent.runtime.benchmark import ledger_months
from agent.runtime.benchmark.record_ledger import LEDGER_NAME

LOG_REL = "agent/runtime/state/ledger-commit.jsonl"
TRACKS_REL = "agent/runtime/tracks"
UNOWNED_REL = f"agent/runtime/state/{LEDGER_NAME}"
UNOWNED_ARCHIVE_REL = f"agent/runtime/state/{ledger_months.ARCHIVE_DIR}"


def current_of(path: str) -> str | None:
    """The current ledger a ledger file belongs to (itself, or the one a
    month file was moved out of); None when the path is no ledger file."""
    parts = path.split("/")
    if len(parts) > 1 and parts[-2] == ledger_months.ARCHIVE_DIR:
        if not ledger_months.MONTH_FILE.match(parts[-1]):
            return None
        parts = [*parts[:-2], LEDGER_NAME]
    current = "/".join(parts)
    if current == UNOWNED_REL or (
        len(parts) == 6 and current.startswith(TRACKS_REL + "/")
        and parts[4] == "state" and parts[5] == LEDGER_NAME
    ):
        return current
    return None


def is_ledger(path: str) -> bool:
    return current_of(path) is not None


def _committed(root: Path, path: str) -> set[str]:
    """The lines HEAD holds for a ledger file."""
    proc = subprocess.run(
        [rc._git_bin(), "--no-optional-locks", "show", f"HEAD:{path}"],
        cwd=str(root), capture_output=True, env=rc._git_env())
    if proc.returncode != 0:
        return set()
    return set(proc.stdout.decode("utf-8", "ignore").splitlines())


def scan(root: Path) -> dict[str, Any]:
    """Ledger files that differ from HEAD: ``commit`` (path, state) and
    ``left_out`` (path, reason). Changes nothing."""
    proc = subprocess.run(
        [rc._git_bin(), "--no-optional-locks", "status", "--porcelain=v1", "-z",
         "--untracked-files=all", "--no-renames", "--", TRACKS_REL, UNOWNED_REL,
         UNOWNED_ARCHIVE_REL],
        cwd=str(root), capture_output=True, env=rc._git_env())
    if proc.returncode != 0:
        raise RuntimeError(f"git status failed: {rc._err(proc)}")
    needles, guard_state = rc.load_guard(Path(root))
    out: dict[str, Any] = {"commit": [], "left_out": [], "guard": guard_state}
    for raw in proc.stdout.split(b"\0"):
        if len(raw) < 4:
            continue
        xy, path = raw[:2].decode("ascii", "replace"), os.fsdecode(raw[3:])
        if not is_ledger(path) or xy[1] == "D":
            continue
        state = "added" if xy == "??" or "A" in xy else "changed"
        try:
            text = (Path(root) / path).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if needles:
            hits = rc._guard_hits(text, needles)
            if hits and state == "changed":
                hits = rc._guard_hits(rc._added_lines(Path(root), path), needles)
            elif hits and current_of(path) != path:
                # A month file: its lines were committed as the current file.
                had = _committed(Path(root), current_of(path))
                hits = rc._guard_hits(
                    "\n".join(ln for ln in text.splitlines() if ln not in had), needles)
            if hits:
                out["left_out"].append((path, "guard: " + "; ".join(hits)))
                continue
        out["commit"].append((path, state))
    return out


def _commit(root: Path, rec: dict[str, Any]) -> None:
    plan = scan(root)
    rec["guard"] = plan["guard"]
    rec["left_out"] = [list(x) for x in plan["left_out"]]
    paths = [p for p, _s in plan["commit"]]
    rec["files"] = len(paths)
    if not paths:
        rec["outcome"] = "nothing"
        return
    rnd = rc._Round(Path(root))
    new = [p for p, s in plan["commit"] if s == "added"]
    if new:
        # A file git does not know cannot be named to `commit --only`.
        # An intent-to-add entry holds no content, so a plain commit by
        # another process takes nothing of it.
        proc = rnd.git("add", "--intent-to-add", "--pathspec-from-file=-",
                       "--pathspec-file-nul", stdin=rc._nul(new))
        if proc.returncode != 0:
            raise rc._RoundFailed(f"git add --intent-to-add failed: {rc._err(proc)}")
    n = len(paths)
    subject = (f"ledger: {rc._iso(rec['_began'])[:16]}Z, {n} "
               f"{'file' if n == 1 else 'files'}")
    body = ("Benchmark ledger files only (design.benchmark-lifecycle-loop"
            "~4ff27575 section 14, C4).")
    proc = rnd.git("commit", "--only", "-m", subject, "-m", body,
                   "--pathspec-from-file=-", "--pathspec-file-nul",
                   stdin=rc._nul(paths))
    if proc.returncode != 0:
        raise rc._RoundFailed(f"git commit failed: {rc._err(proc)}")
    rec.update(outcome="committed", commit=rc._commit_hash(Path(root), proc.stdout))


def run_round(root: Path, *, trigger: str = "cli") -> dict[str, Any]:
    """Run one ledger round in root and return its log line.

    outcome: "committed", "nothing", "failed", or "locked" (a record
    commit or ledger round holds the step's lock; nothing was done).
    """
    root = Path(root)
    began = time.time()
    rec: dict[str, Any] = {"began": rc._iso(began), "_began": began,
                           "trigger": trigger, "outcome": "failed",
                           "commit": None, "error": None}
    try:
        lock_path = rc._git_path(root, rc._LOCK_NAME)
    except RuntimeError as exc:
        rec.pop("_began")
        rec.update(error=str(exc), ended=rc._iso(time.time()))
        return rec
    with open(lock_path, "a") as lock_fd:
        try:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return {"began": rec["began"], "trigger": trigger, "outcome": "locked"}
        try:
            _commit(root, rec)
        except Exception as exc:  # noqa: BLE001 — a round always logs
            rec.update(outcome="failed", error=f"{type(exc).__name__}: {exc}")
        rec.pop("_began", None)
        rec["ended"] = rc._iso(time.time())
        try:
            log = root / LOG_REL
            log.parent.mkdir(parents=True, exist_ok=True)
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
        except OSError:
            pass
    return rec


def describe(rec: dict[str, Any]) -> str:
    outcome = rec.get("outcome")
    if outcome == "committed":
        text = f"ledger commit {str(rec.get('commit') or '')[:9]}: {rec.get('files')} file(s)"
    elif outcome == "nothing":
        text = "no ledger file changed"
    elif outcome == "locked":
        return "another round holds the step's lock; nothing was done"
    else:
        text = f"the ledger round failed: {rec.get('error')}"
    extra = [f"{rec[k]} {label}" for k, label in (
        ("snapshots", "snapshot line(s) written"),
        ("adopted", "of them for a row changed with no line"),
        ("rows_missing", "row(s) missing"),
        ("rows_differ", "row(s) differ from the ledger"),
    ) if rec.get(k)]
    if rec.get("left_out"):
        extra.append(f"{len(rec['left_out'])} left out")
    return text + ("; " + ", ".join(extra) if extra else "")
