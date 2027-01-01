# @scry.entry
# id: code.record-commit~f1522a8e
# kind: code
# status: active
# weight: 0.9
# tags: ["scope:runtime", "runtime", "scope:substrate", "substrate",
#        "topic:record-commit", "record-commit", "topic:git", "git",
#        "topic:dispatch", "dispatch", "topic:preserved-record",
#        "preserved-record", "routing-log", "sent-log", "privacy-guard"]
# summary: >
#   The record commit step. One round lists the uncommitted paths that
#   match the record list (inbox mail, followups, wake reports, routing
#   and sent logs, decisions files, channel posts, the rendered
#   deliverable files under agent/records, the step's own log),
#   leaves out files that are ignored, binary, over 1 MiB or refused by
#   the privacy guard, stages the rest by name, commits those paths only
#   and appends one line to agent/runtime/state/record-commit.jsonl. The
#   dispatcher starts a round once an hour as a detached process; the
#   CLI runs one with `reflect record commit`. Also: record_commit.py,
#   run_round, scan, RECORD_LIST, start_if_due, due, record: commit
#   subject, reflect record status, substrate author, index.lock retry,
#   reflect-record-commit.lock, who commits the routing log.
# rationale: >
#   No process committed reflection's record files; 5,574 were untracked
#   on 2026-12-17. This module is the one committer
#   design.record-commit~c3d6a066 decides on.
# applies: >
#   changing the record list, changing what a round leaves out, debugging
#   a failed record commit, changing when the dispatcher starts a round,
#   reading record-commit.jsonl, asking why a record file is uncommitted
# seeded_questions:
#   - "Where is the record list defined in code?"
#   - "How does the record commit step call the privacy guard?"
#   - "When does the dispatcher start a record commit round?"
#   - "record commit round failed index.lock"
#   - "record-commit.jsonl line fields"
# implements:
#   - "design.record-commit~c3d6a066"
# @scry.entry.end
"""The record commit step: one round commits the record files.

Design: agent/design/design.record-commit~c3d6a066.md.

A round, in order:

  1. take the step's own lock; a round that finds it held ends
  2. list the uncommitted paths that match RECORD_LIST
  3. test each added or changed file: ignored, binary, large, guard
  4. stage the paths that passed, by name
  5. commit those paths only, by name, subject "record: ..."
  6. append one line to agent/runtime/state/record-commit.jsonl

The step reads record files and never changes or deletes one.  It
names every path it stages or commits, never skips the commit hooks,
never changes the working tree and never sends commits to a remote.
"""
from __future__ import annotations

import fcntl
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from agent.lib.inbox_write import write_message_file

LOG_REL = "agent/runtime/state/record-commit.jsonl"
# The spend guard's log of paid API calls (agent/lib/spend_guard.py LOG_REL).
PAID_API_LOG_REL = "agent/runtime/state/paid-api-calls.jsonl"
# The ledger commit round's log (agent/runtime/benchmark/ledger_commit.py
# LOG_REL).  The ledger files themselves are not on the record list: that
# round commits them, in commits that hold ledger files only.
LEDGER_LOG_REL = "agent/runtime/state/ledger-commit.jsonl"
# The question log snapshot round's log (agent/runtime/questions_snapshot.py
# LOG_REL).  The snapshot round commits agent/questions.jsonl itself, in
# a commit of its own; only its log is on the record list.
QUESTIONS_SNAPSHOT_LOG_REL = "agent/runtime/state/questions-snapshot.jsonl"
# The ask ledger snapshot round's log (agent/runtime/ask_ledger_snapshot.py
# LOG_REL).  That round commits the ledger's parts itself.
ASK_LEDGER_SNAPSHOT_LOG_REL = "agent/runtime/state/ask-ledger-snapshot.jsonl"
# bin/reflect-worktree's log of adds, claims, removals and refusals for
# free space (its LOG_REL; design.worktree-lifecycle-and-free-space
# ~cce2e594, rule W7).
WORKTREE_LOG_REL = "agent/runtime/state/worktree-log.jsonl"

# The record list.  The step commits paths that match it and nothing
# else.  This is the one place the list lives (design section 3).
# In a pattern, `*` is one path segment and `**` is any number of them.
RECORD_LIST: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("inbox", "Inbox mail", (
        "agent/runtime/tracks/*/inbox/**",
        "agent/runtime/tracks/*/.instances/*/inbox/**",
    )),
    ("followup", "Followups", (
        "agent/runtime/tracks/*/followup/**",
        "agent/runtime/tracks/*/.instances/*/followup/**",
    )),
    ("reports", "Wake reports", (
        "agent/runtime/tracks/*/reports/**",
    )),
    ("routing-log", "Routing log", (
        "agent/runtime/tracks/*/.instances/.routing-log.jsonl",
    )),
    ("sent-log", "Sent log", (
        "agent/runtime/tracks/*/.instances/.sent-log.jsonl",
    )),
    ("reallocation-log", "Reallocation log", (
        "agent/runtime/tracks/*/.instances/.reallocation-log.jsonl",
    )),
    ("interrupt-log", "Interrupt log", (
        "agent/runtime/tracks/*/interrupt.log",
        "agent/runtime/tracks/*/.instances/*/interrupt.log",
    )),
    ("decisions", "Decisions", (
        "agent/runtime/tracks/*/state/decisions.yaml",
        "agent/runtime/tracks/*/state/decisions.jsonl",
        "agent/runtime/tracks/*/.instances/*/state/decisions.yaml",
        "agent/runtime/tracks/*/.instances/*/state/decisions.jsonl",
    )),
    ("channels", "Channel posts", (
        "agent/channels/**/posts.jsonl",
    )),
    # One file per deliverable, rendered from the benchmark ledgers
    # (agent/runtime/benchmark/render_records.py OUT_REL).
    ("records", "Rendered records", (
        "agent/records/**",
    )),
    ("paid-api-log", "Paid API call log", (
        PAID_API_LOG_REL,
    )),
    ("worktree-log", "Worktree log", (
        WORKTREE_LOG_REL,
    )),
    ("step-log", "Step's log", (
        LOG_REL,
        LEDGER_LOG_REL,
        QUESTIONS_SNAPSHOT_LOG_REL,
        ASK_LEDGER_SNAPSHOT_LOG_REL,
    )),
)

# Where `git status` is asked to look.  Every pattern above is under one
# of these; a path is still tested against RECORD_LIST before use.
_STATUS_ROOTS = ("agent/runtime/tracks", "agent/channels", "agent/records", LOG_REL,
                 PAID_API_LOG_REL, LEDGER_LOG_REL, WORKTREE_LOG_REL,
                 QUESTIONS_SNAPSHOT_LOG_REL, ASK_LEDGER_SNAPSHOT_LOG_REL)

LEFT_OUT_REASONS = ("ignored", "binary", "large", "guard")
BINARY_PROBE_BYTES = 8000
LARGE_BYTES = 1024 * 1024

ROUND_INTERVAL_SECONDS = 60 * 60        # after a round that committed or found nothing
FAILED_RETRY_SECONDS = 10 * 60          # after a round that failed
INDEX_LOCK_WAIT_SECONDS = 60            # how long a round waits for git's index
INDEX_LOCK_POLL_SECONDS = 2
STAGE_TRIES = 50                        # `git add` runs in one round, at most
STAGE_SAME_AGAIN_TRIES = 2              # reruns of a failed `git add` with no path gone
STAGE_SAME_AGAIN_PAUSE_SECONDS = 1
ALERT_AFTER_ROUNDS = 3

AUTHOR_NAME = "substrate"
AUTHOR_EMAIL = "substrate@reflecttech.ai"
DISPATCH_LOG = "/tmp/reflect-record-commit.log"

_LOCK_NAME = "reflect-record-commit.lock"
_JOURNAL_NAME = "reflect-record-commit.staged"


def _glob_regex(pattern: str) -> re.Pattern[str]:
    out = []
    parts = pattern.split("/")
    for i, part in enumerate(parts):
        last = i == len(parts) - 1
        if part == "**":
            out.append(".+" if last else "(?:[^/]+/)*")
            continue
        out.append(re.escape(part).replace(r"\*", "[^/]+"))
        if not last:
            out.append("/")
    return re.compile("".join(out) + r"\Z")


_CLASS_REGEXES = tuple(
    (key, tuple(_glob_regex(p) for p in patterns))
    for key, _label, patterns in RECORD_LIST
)
CLASS_LABELS = {key: label for key, label, _p in RECORD_LIST}


def classify(path: str) -> str | None:
    """The record class a repository-relative path belongs to, or None."""
    for key, regexes in _CLASS_REGEXES:
        for rx in regexes:
            if rx.match(path):
                return key
    return None


# ---------------------------------------------------------------------------
# git
# ---------------------------------------------------------------------------

# A round started by hand inside a wake inherits the wake's git
# environment.  A record commit has no wake's name (design section 8),
# so these are dropped and the step commits as AUTHOR_NAME either way.
_ENV_DROP = (
    "GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX",
    "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE",
    "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE",
    "REFLECT_TRACK", "REFLECT_WAKE_ID", "REFLECT_INSTANCE",
    "REFLECT_GIT_SHIM_DEPTH",
)


def _is_shim(path: str) -> bool:
    try:
        with open(path, "rb") as fh:
            head = fh.read(256)
    except OSError:
        return False
    return head.startswith(b"#!") and b"reflect git shim" in head


def _git_bin() -> str:
    """The real git, not the reflect author shim a wake has on PATH."""
    real = os.environ.get("REFLECT_REAL_GIT", "")
    if real and os.path.isfile(real) and not _is_shim(real):
        return real
    for d in os.environ.get("PATH", "").split(os.pathsep):
        cand = os.path.join(d, "git")
        if d and os.path.isfile(cand) and os.access(cand, os.X_OK) \
                and not _is_shim(cand):
            return cand
    return "git"


def _git_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in _ENV_DROP}
    env.update(
        GIT_AUTHOR_NAME=AUTHOR_NAME, GIT_AUTHOR_EMAIL=AUTHOR_EMAIL,
        GIT_COMMITTER_NAME=AUTHOR_NAME, GIT_COMMITTER_EMAIL=AUTHOR_EMAIL,
        GIT_TERMINAL_PROMPT="0", LC_ALL="C",
    )
    return env


def _git(root: Path, *args: str, stdin: bytes | None = None
         ) -> subprocess.CompletedProcess:
    """Run git in root.  Paths in a pathspec are read literally."""
    return subprocess.run(
        [_git_bin(), "--literal-pathspecs", *args],
        cwd=str(root), input=stdin, capture_output=True, env=_git_env(),
    )


def _err(proc: subprocess.CompletedProcess) -> str:
    text = (proc.stderr or b"").decode("utf-8", "replace").strip()
    if not text:
        text = (proc.stdout or b"").decode("utf-8", "replace").strip()
    return text or f"git ended with status {proc.returncode}"


def _nul(paths) -> bytes:
    return b"".join(os.fsencode(p) + b"\0" for p in paths)


def _git_path(root: Path, name: str) -> Path:
    proc = _git(root, "rev-parse", "--git-path", name)
    if proc.returncode != 0:
        raise RuntimeError(f"not a git repository: {root}: {_err(proc)}")
    return (root / os.fsdecode(proc.stdout).strip()).resolve()


# ---------------------------------------------------------------------------
# The privacy guard
# ---------------------------------------------------------------------------

def load_guard(root: Path) -> tuple[dict[str, str], str]:
    """The privacy guard's own list of what it refuses.

    Returns (needles, state).  needles maps a lower-case string the
    guard refuses to a label that says what it is; the label never
    holds the string.  state is "used", "none" (the project has no such
    hook, so no file is left out for this reason) or "unusable" (the
    hook is there but its list could not be read; the hook itself still
    refuses a commit that holds one).
    """
    try:
        hook = _git_path(root, "hooks") / "reflect_privacy_guard.py"
    except RuntimeError:
        return {}, "none"
    if not hook.is_file():
        return {}, "none"
    try:
        spec = importlib.util.spec_from_file_location(
            "_reflect_privacy_guard_for_record_commit", hook)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        needles = module.needles()
        return {str(k).lower(): str(v) for k, v in needles.items() if k}, "used"
    except Exception:
        return {}, "unusable"


def _guard_hits(text: str, needles: dict[str, str]) -> list[str]:
    low = text.lower()
    return sorted({label for needle, label in needles.items() if needle in low})


def _added_lines(root: Path, path: str) -> str:
    """The lines the working copy adds to HEAD's copy: what the guard
    tests when the file is committed."""
    proc = _git(root, "diff", "--no-color", "--no-ext-diff", "-U0", "--text",
                "HEAD", "--", path)
    diff = proc.stdout.decode("utf-8", "ignore")
    return "\n".join(line[1:] for line in diff.splitlines()
                     if line.startswith("+") and not line.startswith("+++"))


# ---------------------------------------------------------------------------
# What a round would do
# ---------------------------------------------------------------------------

@dataclass
class Item:
    path: str
    cls: str
    state: str          # added | changed | deleted
    size: int = 0


@dataclass
class Plan:
    commit: list[Item] = field(default_factory=list)
    # (path, class, reason, detail); reason is one of LEFT_OUT_REASONS
    left_out: list[tuple[str, str, str, str]] = field(default_factory=list)
    # (path, class, why): record paths the round does not touch
    skipped: list[tuple[str, str, str]] = field(default_factory=list)
    guard: str = "none"

    @property
    def has_work(self) -> bool:
        """True when there is a path to commit other than the step's
        own log (design section 4: a log-only round commits nothing)."""
        return any(i.cls != "step-log" for i in self.commit)

    def counts(self) -> dict:
        by_class = {key: {"added": 0, "changed": 0, "deleted": 0}
                    for key, _l, _p in RECORD_LIST}
        for item in self.commit:
            by_class[item.cls][item.state] += 1
        left = {reason: 0 for reason in LEFT_OUT_REASONS}
        labels: dict[str, int] = {}
        for _p, _c, reason, detail in self.left_out:
            left[reason] += 1
            if reason == "guard":
                for label in detail.split("; "):
                    labels[label] = labels.get(label, 0) + 1
        skipped: dict[str, int] = {}
        for _p, _c, why in self.skipped:
            skipped[why] = skipped.get(why, 0) + 1
        return {
            "files": len(self.commit),
            "added": sum(1 for i in self.commit if i.state == "added"),
            "changed": sum(1 for i in self.commit if i.state == "changed"),
            "deleted": sum(1 for i in self.commit if i.state == "deleted"),
            "bytes": sum(i.size for i in self.commit),
            "by_class": by_class,
            "left_out": left,
            "guard_labels": labels,
            "skipped": skipped,
        }


def _read_for_tests(root: Path, path: str) -> tuple[bytes, int] | None:
    """(content, size) of a regular file or a link, read without
    following a link.  None when the path is gone or is neither."""
    full = os.path.join(str(root), path)
    try:
        st = os.lstat(full)
    except OSError:
        return None
    if not (stat.S_ISLNK(st.st_mode) or stat.S_ISREG(st.st_mode)):
        return None
    try:
        if stat.S_ISLNK(st.st_mode):
            data = os.fsencode(os.readlink(full))
            return data, len(data)
        if st.st_size > LARGE_BYTES:
            with open(full, "rb") as fh:
                return fh.read(BINARY_PROBE_BYTES), st.st_size
        with open(full, "rb") as fh:
            return fh.read(), st.st_size
    except (FileNotFoundError, NotADirectoryError):
        return None             # gone since the lstat above


def scan(root: Path) -> Plan:
    """List what a round would commit, leave out and skip.  Changes
    nothing: `git status` runs without taking git's index lock."""
    root = Path(root)
    proc = subprocess.run(
        [_git_bin(), "--no-optional-locks", "--literal-pathspecs", "status",
         "--porcelain=v1", "-z", "--untracked-files=all",
         "--ignored=matching", "--no-renames", "--", *_STATUS_ROOTS],
        cwd=str(root), capture_output=True, env=_git_env())
    if proc.returncode != 0:
        raise RuntimeError(f"git status failed: {_err(proc)}")
    needles, guard_state = load_guard(root)
    plan = Plan(guard=guard_state)

    for raw in proc.stdout.split(b"\0"):
        if len(raw) < 4:
            continue
        xy = raw[:2].decode("ascii", "replace")
        path = os.fsdecode(raw[3:])
        cls = classify(path.rstrip("/"))
        if cls is None:
            continue
        if xy == "!!":
            plan.left_out.append((path, cls, "ignored", ""))
            continue
        if xy == "??":
            if path.endswith("/"):      # a repository nested in the tree
                plan.skipped.append((path, cls, "not a file"))
                continue
            state = "added"
        elif xy[0] != " " or xy[1] in "UA":
            # Its index entry differs from HEAD: another process staged
            # it.  It stays staged and uncommitted (design 5, item 3).
            plan.skipped.append((path, cls, "staged by another process"))
            continue
        elif xy[1] == "D":
            plan.commit.append(Item(path, cls, "deleted"))
            continue
        elif xy[1] in "MT":
            state = "changed"
        else:
            continue

        got = _read_for_tests(root, path)
        if got is None:
            if os.path.lexists(os.path.join(str(root), path)):
                plan.skipped.append((path, cls, "not a file"))
            continue                    # gone since git listed it
        data, size = got
        if b"\0" in data[:BINARY_PROBE_BYTES]:
            plan.left_out.append((path, cls, "binary", ""))
            continue
        if size > LARGE_BYTES:
            plan.left_out.append((path, cls, "large", f"{size} bytes"))
            continue
        if needles:
            hits = _guard_hits(data.decode("utf-8", "ignore"), needles)
            if hits and state == "changed":
                hits = _guard_hits(_added_lines(root, path), needles)
            if hits:
                plan.left_out.append((path, cls, "guard", "; ".join(hits)))
                continue
        plan.commit.append(Item(path, cls, state, size))
    return plan


def format_plan(plan: Plan, *, paths: bool = False) -> str:
    """The plan as text for `reflect record status` and `--dry-run`."""
    c = plan.counts()
    lines = []
    if not plan.commit:
        lines.append("Nothing to commit.")
    elif not plan.has_work:
        lines.append("Nothing to commit: the only uncommitted record path "
                     "is the step's own log.")
    else:
        lines.append(f"A round would commit {c['files']} file(s), "
                     f"{c['bytes'] / 1e6:.1f} MB: {c['added']} added, "
                     f"{c['changed']} changed, {c['deleted']} deleted.")
    lines.append("")
    lines.append(f"{'Class':<15}{'Added':>7}{'Changed':>9}{'Deleted':>9}"
                 f"{'Left out':>10}")
    left_by_class: dict[str, int] = {}
    for _p, cls, _r, _d in plan.left_out:
        left_by_class[cls] = left_by_class.get(cls, 0) + 1
    for key, label, _p in RECORD_LIST:
        row = c["by_class"][key]
        lines.append(f"{label:<15}{row['added']:>7}{row['changed']:>9}"
                     f"{row['deleted']:>9}{left_by_class.get(key, 0):>10}")
    lines.append(f"{'Total':<15}{c['added']:>7}{c['changed']:>9}"
                 f"{c['deleted']:>9}{len(plan.left_out):>10}")
    lines.append("")
    lines.append("Left out, by reason: " + ", ".join(
        f"{reason} {c['left_out'][reason]}" for reason in LEFT_OUT_REASONS)
        + ".")
    for label, n in sorted(c["guard_labels"].items()):
        lines.append(f"  guard: {n} file(s) hold {label}")
    if plan.guard == "none":
        lines.append("  This project has no privacy guard hook; no file is "
                     "left out for that reason.")
    elif plan.guard == "unusable":
        lines.append("  The privacy guard hook is there but its list could "
                     "not be read; no file was tested against it.")
    for why, n in sorted(c["skipped"].items()):
        lines.append(f"Skipped, {why}: {n}.")
    if plan.left_out:
        lines.append("")
        lines.append("Files left out:")
        for path, _cls, reason, detail in sorted(plan.left_out):
            lines.append(f"  {reason:<8}{path}"
                         + (f"  ({detail})" if detail else ""))
    if plan.skipped:
        lines.append("")
        lines.append("Record paths skipped:")
        for path, _cls, why in sorted(plan.skipped):
            lines.append(f"  {path}  ({why})")
    if paths and plan.commit:
        lines.append("")
        lines.append("Files to commit:")
        for item in sorted(plan.commit, key=lambda i: i.path):
            lines.append(f"  {item.state:<8}{item.path}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# The step's log
# ---------------------------------------------------------------------------

def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def _epoch(text: str | None) -> float | None:
    try:
        return datetime.strptime(text or "", "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def read_log(root: Path) -> list[dict]:
    """The rounds in the step's log, oldest first.  A line that is not
    a JSON object is passed over."""
    rounds: list[dict] = []
    try:
        text = (Path(root) / LOG_REL).read_text(encoding="utf-8")
    except OSError:
        return rounds
    for line in text.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("outcome"):
            rounds.append(rec)
    return rounds


def _append_log(root: Path, rec: dict) -> None:
    path = Path(root) / LOG_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")


def _stuck(rec: dict) -> bool:
    """A round that had something to commit and committed nothing."""
    return bool(rec.get("had_work")) and rec.get("outcome") != "committed"


def _alert_due(earlier: list[dict], rec: dict) -> bool:
    """True when rec is the third stuck round in a row or later, and no
    message was written since the last round that committed."""
    rounds = earlier + [rec]
    row = 0
    for r in reversed(rounds):
        if not _stuck(r):
            break
        row += 1
    if row < ALERT_AFTER_ROUNDS:
        return False
    for r in reversed(earlier):
        if r.get("outcome") == "committed":
            break
        if r.get("alerted"):
            return False
    return True


def _post_alert(root: Path, rec: dict, now: float) -> Path:
    """One message to the originator's inbox, `from: substrate`, with
    git's last error (the pattern of scry_staleness_alert)."""
    inbox = Path(root) / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromtimestamp(now, tz=timezone.utc)
    path = inbox / f"{stamp.strftime('%Y-%m-%dT%H-%M-%SZ')}-record-commit-failing.md"
    error = "\n".join("    " + line for line in
                      (rec.get("error") or "(git gave no message)").splitlines())
    write_message_file(path, f"""\
---
from: substrate
to: originator
at: {stamp.strftime("%Y-%m-%dT%H:%M:%SZ")}
kind: report
subject: "Record commit: {ALERT_AFTER_ROUNDS} rounds in a row committed nothing"
summary: "The record commit step is failing: record files are on disk and not in git. The body has git's error and what to run."
---

The record commit step had record files to commit in its last
{ALERT_AFTER_ROUNDS} rounds and committed none of them. Inbox mail,
followups, wake reports and the routing and sent logs written since
the last record commit are on disk and not in git.

Git's last error:

{error}

To see what the next round would commit and leave out:

    reflect record status

To run one round by hand:

    reflect record commit

The step's log is `{LOG_REL}`. No second message is written until a
round has committed. Design: `design.record-commit~c3d6a066`.
""", encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# A round
# ---------------------------------------------------------------------------

class _RoundFailed(Exception):
    pass


class _Round:
    def __init__(self, root: Path):
        self.root = root
        self.lock_deadline: float | None = None
        # Set by stage() when a `git add` of the round failed: how many
        # times `git add` ran and how many paths were gone.
        self.staging: dict | None = None

    def git(self, *args: str, stdin: bytes | None = None
            ) -> subprocess.CompletedProcess:
        """Run a git command that writes the index.  When another
        process holds git's index lock, wait and try again for up to
        INDEX_LOCK_WAIT_SECONDS in the round, then fail the round."""
        while True:
            proc = _git(self.root, *args, stdin=stdin)
            if proc.returncode == 0 or b"index.lock" not in (proc.stderr or b""):
                return proc
            now = time.monotonic()
            if self.lock_deadline is None:
                self.lock_deadline = now + INDEX_LOCK_WAIT_SECONDS
            if now >= self.lock_deadline:
                raise _RoundFailed(
                    f"git's index stayed locked for {INDEX_LOCK_WAIT_SECONDS} "
                    f"seconds: {_err(proc)}")
            time.sleep(INDEX_LOCK_POLL_SECONDS)

    def unstage(self, paths: list[str]) -> None:
        """Set the index entries of paths back to HEAD's.  The working
        tree is not touched."""
        if paths:
            self.git("reset", "-q", "--pathspec-from-file=-",
                     "--pathspec-file-nul", stdin=_nul(paths))

    def in_index(self, paths) -> set[str]:
        """Those of paths that git tracks: they have an index entry."""
        paths = sorted(paths)
        tracked: set[str] = set()
        for i in range(0, len(paths), 200):
            proc = _git(self.root, "ls-files", "-z", "--cached", "--",
                        *paths[i:i + 200])
            if proc.returncode != 0:
                raise _RoundFailed(f"git ls-files failed: {_err(proc)}")
            tracked.update(os.fsdecode(p)
                           for p in proc.stdout.split(b"\0") if p)
        return tracked

    def stage(self, paths: list[str], deleted=()) -> list[str]:
        """`git add` the named paths and return the ones that were
        handed to the `git add` that worked.  deleted names the paths
        the round already lists as deletions.

        A path that is gone when git reads it makes `git add` fail and
        stage nothing (design section 5, item 14).  Wakes consume mail
        and the dispatcher's routing pass renames held messages while a
        round runs, so this happens in ordinary rounds.  git 2.43 says
        it in one of three ways, by the moment the file went (read from
        builtin/add.c, read-cache.c and object-file.c of v2.43.0; the
        first two were also seen by removing files under a running
        `git add`):

          before git lists the directory (untracked files only):
            fatal: pathspec 'P' did not match any files
          after the listing, before git reads the file's size and
          times (untracked and tracked files):
            fatal: unable to stat 'P': No such file or directory
          after that, before git opens the file:
            error: open("P"): No such file or directory
            error: unable to index file 'P'
            fatal: adding files failed    (tracked: updating files failed)

        A tracked file that is gone before git looks at it is no
        error: `git add` stages its deletion.

        The step does not read git's message to decide.  When `git add`
        fails it looks at which named paths are not on disk now:

          - an untracked one is dropped from the list;
          - a tracked one stays: the next `git add` stages its deletion;
          - then `git add` runs again.

        When no named path is gone, the failed `git add` is run again
        STAGE_SAME_AGAIN_TRIES times, STAGE_SAME_AGAIN_PAUSE_SECONDS
        apart, because a held message is away from its path for a
        moment and back before the step can look.  If it still fails,
        the round fails with git's message.  STAGE_TRIES bounds the
        whole loop.
        """
        paths = list(paths)
        tries = 0
        same_again = 0
        known = set(deleted)             # not on disk, and expected so
        tracked_gone: set[str] = set()   # found gone here, left on the list
        left_out: list[str] = []
        try:
            while paths:
                proc = self.git("add", "--pathspec-from-file=-",
                                "--pathspec-file-nul", stdin=_nul(paths))
                tries += 1
                if proc.returncode == 0:
                    return paths
                if tries >= STAGE_TRIES:
                    raise _RoundFailed(
                        f"git add failed {tries} times while files were "
                        f"being removed; the last message: {_err(proc)}")
                gone = {p for p in paths if p not in known
                        and not os.path.lexists(
                            os.path.join(str(self.root), p))}
                tracked = self.in_index(gone) if gone else set()
                untracked = gone - tracked
                newly = tracked - tracked_gone
                if untracked or newly:
                    paths = [p for p in paths if p not in untracked]
                    left_out.extend(sorted(untracked))
                    tracked_gone |= newly
                    same_again = 0
                    continue
                if same_again >= STAGE_SAME_AGAIN_TRIES:
                    raise _RoundFailed(f"git add failed: {_err(proc)}")
                same_again += 1
                time.sleep(STAGE_SAME_AGAIN_PAUSE_SECONDS)
            return paths
        finally:
            if tries > 1:
                self.staging = {"git_add_runs": tries,
                                "gone_left_out": len(left_out),
                                "gone_deleted": len(tracked_gone)}


def _commit_message(began: float, counts: dict) -> tuple[str, str]:
    n = counts["files"]
    subject = (f"record: {_iso(began)[:16]}Z, {n} "
               f"{'file' if n == 1 else 'files'}")
    body = ["Committed by the record commit step "
            "(design.record-commit~c3d6a066).", "",
            f"{'Class':<15}{'Added':>7}{'Changed':>9}{'Deleted':>9}"]
    for key, label, _p in RECORD_LIST:
        row = counts["by_class"][key]
        body.append(f"{label:<15}{row['added']:>7}{row['changed']:>9}"
                    f"{row['deleted']:>9}")
    body.append(f"{'Total':<15}{counts['added']:>7}{counts['changed']:>9}"
                f"{counts['deleted']:>9}")
    body.append("")
    body.append("Left out, by reason: " + ", ".join(
        f"{r} {counts['left_out'][r]}" for r in LEFT_OUT_REASONS) + ".")
    for why, k in sorted(counts["skipped"].items()):
        body.append(f"Skipped, {why}: {k}.")
    return subject, "\n".join(body)


def _still_there(root: Path, items: list[Item]) -> list[Item]:
    """items as a commit made now would hold them: an added file that
    is gone is dropped, a changed file that is gone is a deletion."""
    out = []
    for item in items:
        if item.state == "deleted" \
                or os.path.lexists(os.path.join(str(root), item.path)):
            out.append(item)
        elif item.state == "changed":
            out.append(Item(item.path, item.cls, "deleted"))
    return out


def _commit_hash(root: Path, commit_stdout: bytes) -> str:
    """The commit `git commit` just made, read from its own first line
    of output ("[main 1a2b3c4] subject").  HEAD is not asked first:
    another process can commit in the same moment."""
    first = (commit_stdout or b"").split(b"\n", 1)[0]
    m = re.match(rb"\[[^\]]*?\b([0-9a-f]{7,40})\]", first)
    ref = m.group(1).decode("ascii") + "^{commit}" if m else "HEAD"
    proc = _git(root, "rev-parse", "--verify", "--quiet", ref)
    if proc.returncode != 0:
        proc = _git(root, "rev-parse", "HEAD")
    return proc.stdout.decode("ascii", "replace").strip()


def _counts_of_commit(root: Path, sha: str, planned: Plan) -> dict | None:
    """The file counts of commit sha, read from the commit."""
    proc = _git(root, "diff-tree", "--root", "--no-commit-id",
                "--name-status", "-r", "--no-renames", "-z", sha)
    if proc.returncode != 0:
        return None
    sizes = {item.path: item.size for item in planned.commit}
    names = {"A": "added", "D": "deleted"}
    held = Plan(left_out=planned.left_out, skipped=planned.skipped,
                guard=planned.guard)
    fields = proc.stdout.split(b"\0")
    for code, raw in zip(fields[0::2], fields[1::2]):
        path = os.fsdecode(raw)
        cls = classify(path)
        if cls is None:
            return None         # not a commit this step made
        state = names.get(code.decode("ascii", "replace")[:1], "changed")
        held.commit.append(Item(path, cls, state,
                                0 if state == "deleted" else sizes.get(path, 0)))
    return held.counts()


def _nothing(plan: Plan) -> dict:
    """The log fields of a round that commits nothing: no file counts,
    the same left-out and skipped counts."""
    empty = Plan(left_out=plan.left_out, skipped=plan.skipped,
                 guard=plan.guard)
    return {**empty.counts(), "outcome": "nothing"}


def _do_round(rnd: _Round, rec: dict, journal: Path) -> None:
    root = rnd.root
    # A round that was killed between `git add` and `git commit` left
    # its paths staged and named in the journal.  Unstage them, so they
    # are not taken for paths another process staged.
    if journal.is_file():
        left = [os.fsdecode(p) for p in journal.read_bytes().split(b"\0") if p]
        rnd.unstage(left)
        journal.unlink()

    plan = scan(root)
    rec.update(plan.counts())
    rec["guard"] = plan.guard
    rec["had_work"] = plan.has_work
    if not plan.has_work:
        rec.update(_nothing(plan))
        return

    by_path = {item.path: item for item in plan.commit}
    journal.write_bytes(_nul(by_path))
    staged: list[str] = []
    try:
        staged = rnd.stage(list(by_path),
                           {p for p, i in by_path.items()
                            if i.state == "deleted"})
        # What is staged now, of the paths this round named.  A file
        # that went back to HEAD's content since the listing is not in
        # the commit and not in its counts.
        proc = _git(root, "diff", "--cached", "--name-status",
                    "--no-renames", "-z")
        if proc.returncode != 0:
            raise _RoundFailed(f"git diff --cached failed: {_err(proc)}")
        fields = proc.stdout.split(b"\0")
        final = Plan(left_out=plan.left_out, skipped=plan.skipped,
                     guard=plan.guard)
        names = {"A": "added", "D": "deleted"}
        for code, raw in zip(fields[0::2], fields[1::2]):
            item = by_path.get(os.fsdecode(raw))
            if item is None or item.path not in staged:
                continue
            state = names.get(code.decode("ascii", "replace")[:1], "changed")
            final.commit.append(Item(item.path, item.cls, state,
                                     0 if state == "deleted" else item.size))
        # `git commit --only` reads the named paths from the working
        # tree again.  A file removed since `git add` read it (a message
        # a wake has just consumed) is then not in the commit, or is in
        # it as a deletion.  Count it that way.  Its path stays in the
        # list handed to git, so git drops its index entry.
        commit_paths = [i.path for i in final.commit]
        final.commit = _still_there(root, final.commit)
        rec.update(final.counts())
        if not final.has_work:
            rec.update(_nothing(plan), had_work=False)
            return              # the finally clause unstages
        subject, body = _commit_message(rec["_began"], rec)
        proc = rnd.git("commit", "--only", "-m", subject, "-m", body,
                       "--pathspec-from-file=-", "--pathspec-file-nul",
                       stdin=_nul(commit_paths))
        if proc.returncode != 0:
            raise _RoundFailed(f"git commit failed: {_err(proc)}")
        staged = []
        sha = _commit_hash(root, proc.stdout)
        rec.update(outcome="committed", commit=sha)
        # The log gives what the commit holds.  When a file was removed
        # in the moment between the count above and git's own read, the
        # subject's count is higher; the log then keeps both numbers.
        actual = _counts_of_commit(root, sha, final)
        if actual is not None and actual["files"] != rec["files"]:
            rec["subject_files"] = rec["files"]
            rec.update(actual)
    finally:
        if rnd.staging:
            rec["staging"] = rnd.staging
        if staged:
            # The commit was not made.  Unstage what this round staged,
            # so a plain `git commit` by another wake cannot take it.
            try:
                rnd.unstage(staged)
                journal.unlink(missing_ok=True)
            except _RoundFailed:
                pass            # the journal stays for the next round
        else:
            journal.unlink(missing_ok=True)


def run_round(root: Path, *, trigger: str = "cli") -> dict:
    """Run one round in root and return its log line as a dict.

    outcome is "committed", "nothing" (nothing to commit, or only the
    step's own log), "failed", or "locked" (another round holds the
    step's lock; nothing was done and no line was logged).
    """
    root = Path(root)
    began = time.time()
    rec: dict = {"began": _iso(began), "_began": began, "trigger": trigger,
                 "outcome": "failed", "commit": None, "error": None,
                 "had_work": True, "alerted": False}
    try:
        lock_path = _git_path(root, _LOCK_NAME)
        journal = _git_path(root, _JOURNAL_NAME)
    except RuntimeError as exc:
        rec.pop("_began")
        rec.update(error=str(exc), ended=_iso(time.time()))
        return rec
    with open(lock_path, "a") as lock_fd:
        try:
            fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return {"began": rec["began"], "trigger": trigger,
                    "outcome": "locked"}
        try:
            _do_round(_Round(root), rec, journal)
        except _RoundFailed as exc:
            rec.update(outcome="failed", error=str(exc))
        except Exception as exc:  # noqa: BLE001 — a round always logs
            rec.update(outcome="failed",
                       error=f"{type(exc).__name__}: {exc}")
        rec.pop("_began", None)
        now = time.time()
        rec["ended"] = _iso(now)
        try:
            if _alert_due(read_log(root), rec):
                _post_alert(root, rec, now)
                rec["alerted"] = True
        except Exception as exc:  # noqa: BLE001
            rec["alert_error"] = f"{type(exc).__name__}: {exc}"
        _append_log(root, rec)
    return rec


# ---------------------------------------------------------------------------
# The dispatcher start
# ---------------------------------------------------------------------------

def due(root: Path, now: float | None = None) -> bool:
    """Whether the dispatcher starts a round now.

    No round is started until the log holds one round that committed:
    the first round is run by hand (design 5, item 13).  After that a
    round starts when the last round that committed, or found nothing
    to commit, began 60 minutes ago or more, and 10 minutes after a
    round that failed ended.
    """
    rounds = read_log(root)
    if not any(r.get("outcome") == "committed" for r in rounds):
        return False
    now = time.time() if now is None else now
    last = rounds[-1]
    if last.get("outcome") == "failed":
        at = _epoch(last.get("ended")) or _epoch(last.get("began"))
        wait = FAILED_RETRY_SECONDS
    else:
        at = _epoch(last.get("began"))
        wait = ROUND_INTERVAL_SECONDS
    return at is None or now - at >= wait


def start_if_due(root: Path, now: float | None = None) -> bool:
    """Start one round as a detached process when one is due.  Returns
    at once; the caller does not wait for the round.  Never raises."""
    try:
        root = Path(root)
        if not due(root, now):
            return False
        with open(DISPATCH_LOG, "a") as log_fd:
            subprocess.Popen(
                [sys.executable, "-m", "agent.runtime.record_commit",
                 "--trigger", "dispatch", "--root", str(root)],
                cwd=str(root), start_new_session=True,
                stdin=subprocess.DEVNULL, stdout=log_fd, stderr=log_fd)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[record-commit] start error: {exc}", file=sys.stderr)
        return False


def describe(rec: dict) -> str:
    """One line that says how a round ended."""
    outcome = rec.get("outcome")
    if outcome == "committed":
        return (f"record commit {rec.get('commit', '')[:9]}: "
                f"{rec.get('files')} file(s) ({rec.get('added')} added, "
                f"{rec.get('changed')} changed, {rec.get('deleted')} deleted)")
    if outcome == "nothing":
        return "nothing to commit"
    if outcome == "locked":
        return "another round holds the step's lock; nothing was done"
    return f"the round failed: {rec.get('error')}"


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(
        prog="python -m agent.runtime.record_commit",
        description="Run one round of the record commit step.")
    parser.add_argument("--root", default=None,
                        help="project root (default: the reflect project root)")
    parser.add_argument("--trigger", default="cli")
    parser.add_argument("--dry-run", action="store_true",
                        help="print what a round would do; change nothing")
    args = parser.parse_args(argv)
    if args.root:
        root = Path(args.root)
    else:
        from agent.lib.root import resolve_project_root
        root = resolve_project_root()
    if args.dry_run:
        print(format_plan(scan(root)))
        return 0
    rec = run_round(root, trigger=args.trigger)
    print(f"[record-commit] {rec.get('began')} {describe(rec)}", flush=True)
    if rec.get("outcome") != "locked":
        _ledger_round(root, args.trigger)
        _questions_snapshot_round(root, args.trigger)
        _ask_ledger_snapshot_round(root, args.trigger)
    return 1 if rec.get("outcome") == "failed" else 0


def _ledger_round(root: Path, trigger: str) -> None:
    """Run the benchmark ledger round after a record round: the ledger
    files are committed on the same clock, in a commit of their own.
    Never raises."""
    try:
        from agent.runtime.benchmark import ledger_commit  # noqa: PLC0415
        rec = ledger_commit.run_round(root, trigger=trigger)
        print(f"[ledger-commit] {rec.get('began')} "
              f"{ledger_commit.describe(rec)}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[ledger-commit] round error: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)


def _questions_snapshot_round(root: Path, trigger: str) -> None:
    """Run the question log snapshot round after the ledger round: the
    log is committed on the same hourly clock, in a commit of its own.
    Never raises."""
    try:
        from agent.runtime import questions_snapshot  # noqa: PLC0415
        rec = questions_snapshot.run_round(root, trigger=trigger)
        print(f"[questions-snapshot] {rec.get('began')} "
              f"{questions_snapshot.describe(rec)}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[questions-snapshot] round error: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)


def _ask_ledger_snapshot_round(root: Path, trigger: str) -> None:
    """Run the ask ledger snapshot round on the same hourly clock, in a
    commit of its own.  Never raises."""
    try:
        from agent.runtime import ask_ledger_snapshot  # noqa: PLC0415
        rec = ask_ledger_snapshot.run_round(root, trigger=trigger)
        print(f"[ask-ledger-snapshot] {rec.get('began')} "
              f"{ask_ledger_snapshot.describe(rec)}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[ask-ledger-snapshot] round error: {type(exc).__name__}: {exc}",
              file=sys.stderr, flush=True)


if __name__ == "__main__":
    sys.exit(main())
