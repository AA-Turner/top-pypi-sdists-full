# @scry.entry
# id: code.tour-worktree~d7c78ce8
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:tour-mode", "tour-mode", "topic:diff", "diff",
#        "topic:worktree", "worktree", "topic:git", "git"]
# summary: >
#   What a wake changed, read from its claimed worktrees, for both tour
#   mode feeds (plan unit U6): the working tree against its merge base
#   with main plus untracked files, in the linked worktrees whose
#   .reflect-claim names the wake; never a main checkout. A change is
#   given once, as the hunks since the last look; what an Edit or Write
#   call already showed is taken out, and what the worktree held at claim
#   time is not new work. The last hunk of a file also carries the whole
#   file, for the signed-in /tour. Writes nothing. Also: shell command diffs,
#   heredoc edits, WorktreeTracker, claimed_worktrees, U6.
# rationale: >
#   Most of a wake's edits are shell heredocs, which no Edit or Write
#   call shows, so both feeds have to read the change from git.
# applies: >
#   changing which worktree changes /tour or the air log shows, debugging
#   a missing or doubled diff
# seeded_questions:
#   - "How does tour mode show files changed by shell commands?"
#   - "Why is a heredoc edit missing from the tour feed?"
#   - "worktree diff claim wake tour"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""A wake's changes, read from the worktrees it has claimed.

``WorktreeTracker.scan`` returns what changed since the last scan as the
two event shapes the tour feeds already have:

    {"type": "edit",  "path": <absolute>, "old": str, "new": str}
    {"type": "write", "path": <absolute>, "content": str}

The last event of a file also has ``full``: {"before": str, "after": str},
the whole file, for the signed-in page only (agent/lib/tour_full.py).

Its state is JSON: per worktree, the text of each changed file as last
seen. Nothing here writes to disk; git runs with optional locks off so
that a read never takes a wake's index lock.
"""
from __future__ import annotations

import difflib
import os
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

CLAIM_NAME = ".reflect-claim"
MAX_FILE = 300_000
MAX_FILES = 200
MAX_HUNKS = 6
CONTEXT = 2


class WorktreeError(RuntimeError):
    """A worktree could not be read; nothing of it may be shown."""


def _git(folder: str, *args: str, ok: tuple[int, ...] = (0,)) -> bytes | None:
    """git's output, or None when it exits with a code in ``ok`` past 0."""
    try:
        done = subprocess.run(
            ["git", "-C", folder, *args], capture_output=True, timeout=10,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise WorktreeError(f"git {args[0]}: {exc}") from exc
    if done.returncode not in ok:
        raise WorktreeError(f"git {args[0]} exited {done.returncode} in {folder}")
    return done.stdout if done.returncode == 0 else None


def read_claim(worktree: str) -> dict[str, str] | None:
    try:
        text = Path(worktree, CLAIM_NAME).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    pairs = (line.partition("=") for line in text.splitlines())
    return {k.strip(): v.strip() for k, sep, v in pairs if sep}


def claimed_worktrees(repos: list[str], wake_id: str) -> list[tuple[str, str, dict]]:
    """(repo, worktree, claim) for the linked worktrees of ``repos`` whose
    claim names ``wake_id``. A repo's main checkout is never among them."""
    out: list[tuple[str, str, dict]] = []
    for repo in dict.fromkeys(os.path.realpath(r) for r in repos):
        if not os.path.exists(os.path.join(repo, ".git")):
            continue
        listed = _git(repo, "worktree", "list", "--porcelain").decode("utf-8", "replace")
        folders = [ln[len("worktree "):] for ln in listed.splitlines() if ln.startswith("worktree ")]
        for folder in folders[1:]:       # the first is the main checkout
            if os.path.realpath(folder) == repo or not os.path.isdir(folder):
                continue
            claim = read_claim(folder)
            if claim and claim.get("wake_id") == wake_id:
                out.append((repo, os.path.realpath(folder), claim))
    return out


def _text(raw: bytes | None) -> str | None:
    """The file's text; None for no file. Raises ValueError for a file
    that is not shown (too long or binary)."""
    if raw is None:
        return None
    if len(raw) > MAX_FILE or b"\0" in raw:
        raise ValueError("not a text file the feed shows")
    return raw.decode("utf-8", "replace")


def _current(path: str) -> tuple[str | None, float | None]:
    """(text, mtime) of the file in the worktree; a symlink is not followed."""
    try:
        st = os.lstat(path)
    except OSError:
        return None, None
    if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_FILE:
        raise ValueError("not a regular file the feed shows")
    with open(path, "rb") as f:
        return _text(f.read(MAX_FILE + 1)), st.st_mtime


def file_text(path: str) -> str | None:
    """A regular text file's content, or None. Raises ValueError for one
    that is not shown."""
    return _current(path)[0]


def _epoch(value: str | None) -> float:
    try:
        return datetime.strptime(value or "", "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).timestamp()
    except ValueError:
        return 0.0


def _candidates(worktree: str) -> list[str]:
    """Files that differ from the merge base with the main branch, and
    untracked files git does not ignore."""
    base = None
    for main in ("main", "master", "origin/HEAD"):
        found = _git(worktree, "merge-base", "HEAD", main, ok=(0, 1, 128))
        if found:
            base = found.decode().strip()
            break
    if base is None:
        raise WorktreeError(f"no main branch to compare with in {worktree}")
    names = _git(worktree, "diff", "--name-only", "--no-renames", "-z", base)
    names += _git(worktree, "ls-files", "--others", "--exclude-standard", "-z")
    found = [n.decode("utf-8", "replace") for n in names.split(b"\0") if n]
    return [n for n in dict.fromkeys(found) if os.path.basename(n) != CLAIM_NAME]


def _busy(worktree: str) -> bool:
    """A rebase or merge is under way: the files hold half-made text."""
    for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD"):
        where = _git(worktree, "rev-parse", "--git-path", name).decode().strip()
        if os.path.exists(os.path.join(worktree, where)):
            return True
    return False


def _claim_head(worktree: str, claim: dict) -> str:
    """The commit checked out when the wake claimed the worktree."""
    head = claim.get("head", "")
    if head and _git(worktree, "cat-file", "-e", f"{head}^{{commit}}", ok=(0, 1, 128)) is not None:
        return head
    before = _git(worktree, "rev-list", "-1", f"--before={claim.get('claimed_at', '')}", "HEAD")
    return before.decode().strip() or "HEAD"


def _absorb(base: str | None, cur: str | None, call: dict) -> tuple[str | None, str | None, bool]:
    """Take one Edit or Write call out of the difference base -> cur.
    Returns (base, cur, seen): seen is False while the call's change is
    not in the file yet."""
    new = call.get("new", "")
    if call["name"] == "Write":
        if cur == new or call.get("done"):
            return new, cur, True
        return base, cur, False
    old = call.get("old", "")
    count = -1 if call.get("all") else 1
    in_cur = bool(new) and cur is not None and new in cur
    gone = not new and bool(old) and cur is not None and old not in cur
    if not (in_cur or gone or call.get("done")):
        return base, cur, False
    if old and base is not None and old in base:
        return base.replace(old, new, count), cur, True
    if in_cur:      # something else made the text it replaced: undo it in cur
        return base, cur.replace(new, old, count), True
    return base, cur, True


def _hunks(path: str, base: str | None, cur: str | None) -> list[dict]:
    if base is None:
        return [] if cur is None else [{"type": "write", "path": path, "content": cur,
                                        "full": {"before": "", "after": cur}}]
    a = base.splitlines()
    b = (cur or "").splitlines()
    out = []
    for group in difflib.SequenceMatcher(None, a, b, False).get_grouped_opcodes(CONTEXT):
        out.append({"type": "edit", "path": path,
                    "old": "\n".join(a[group[0][1]:group[-1][2]]),
                    "new": "\n".join(b[group[0][3]:group[-1][4]])})
    out = out[:MAX_HUNKS]
    if out:      # the last hunk, the one a viewer is left on, has the whole file
        out[-1]["full"] = {"before": base, "after": cur or ""}
    return out


class WorktreeTracker:
    """What has been seen of one wake's worktrees."""

    def __init__(self, state: dict | None = None):
        state = state if state is not None else {}
        #: worktree -> {"files": {rel: text or None}}
        self.trees: dict = state.setdefault("trees", {})
        #: Edit and Write calls whose change is not yet taken out.
        self.calls: list = state.setdefault("calls", [])
        self.state = state
        #: (repo, path inside it) of every file the last scan found to be
        #: the wake's work, shown or not: the private-path rule reads it.
        self.touched: list[tuple[str, str]] = []

    def call(self, call_id: str, name: str, path: str, inp: dict) -> None:
        """Note an Edit or Write call (``path`` absolute) when it is made."""
        if name == "Edit":
            entry = {"old": str(inp.get("old_string", "")), "new": str(inp.get("new_string", "")),
                     "all": bool(inp.get("replace_all"))}
        elif name == "Write":
            entry = {"new": str(inp.get("content", ""))}
        else:
            return
        self.calls.append({"id": call_id, "name": name, "path": os.path.realpath(path),
                           "done": False, "age": 0, **entry})

    def result(self, call_id: str, failed: bool) -> None:
        for call in list(self.calls):
            if call["id"] == call_id:
                if failed:
                    self.calls.remove(call)
                else:
                    call["done"] = True

    def scan(self, repos: list[str], wake_id: str, quiet: bool = False,
             keep: Callable[[str], bool] | None = None) -> list[dict]:
        """What changed since the last scan. ``quiet`` only records what
        is there; a file ``keep`` refuses is neither read nor remembered.
        Raises WorktreeError when a worktree cannot be read."""
        events: list[dict] = []
        claimed = claimed_worktrees(repos, wake_id)
        self.touched = []
        for gone in set(self.trees) - {w for _, w, _ in claimed}:
            del self.trees[gone]
        for repo, worktree, claim in claimed:
            if not _busy(worktree):
                events += self._scan_tree(repo, worktree, claim, quiet, keep)
        # A call that is done has had its look; one that is not waits once more.
        for call in self.calls:
            call["age"] += 1
        self.calls[:] = [c for c in self.calls if not c["done"] and c["age"] < 30]
        return events

    def _scan_tree(self, repo: str, worktree: str, claim: dict, quiet: bool,
                   keep: Callable[[str], bool] | None) -> list[dict]:
        files = self.trees.setdefault(worktree, {"files": {}})["files"]
        claimed_at = _epoch(claim.get("claimed_at"))
        head = None
        events: list[dict] = []
        names = dict.fromkeys([*_candidates(worktree), *files])
        for rel in list(names)[:MAX_FILES]:
            path = os.path.join(worktree, rel)
            try:
                changed_at = os.lstat(path).st_mtime
            except OSError:
                changed_at = None        # deleted
            if changed_at is None or changed_at >= claimed_at - 1:
                self.touched.append((repo, rel))
            # A folder on the way that is a link could lead anywhere.
            if not os.path.realpath(os.path.dirname(path)).startswith(worktree):
                continue
            if keep is not None and not keep(path):
                files.pop(rel, None)
                continue
            try:
                cur, mtime = _current(path)
            except (ValueError, OSError):
                continue
            calls = [c for c in self.calls if c["path"] == path]
            if rel in files:
                base = files[rel]
            elif quiet or (mtime is not None and mtime < claimed_at - 1):
                files[rel] = cur         # held at claim time: not new work
                continue
            else:
                head = head or _claim_head(worktree, claim)
                raw = _git(worktree, "cat-file", "blob", f"{head}:{rel}", ok=(0, 128))
                try:
                    base = _text(raw)
                except ValueError:
                    continue
                if mtime is None and base is None:
                    continue
            shown = cur
            for call in calls:
                base, shown, seen = _absorb(base, shown, call)
                if seen:
                    self.calls.remove(call)
            files[rel] = cur
            if not quiet and base != shown:
                events += _hunks(path, base, shown)
        return events
