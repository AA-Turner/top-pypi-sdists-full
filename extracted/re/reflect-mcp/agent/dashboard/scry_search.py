# @scry.entry
# id: code.scry-marker-search~518922a5
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:scry-link", "scry-link", "topic:dashboard", "dashboard",
#        "topic:search", "search", "scope:dashboard"]
# summary: >
#   Finds the file of a scry ID on disk when the index has no row, for the
#   /scry/<id> page and GET /api/v1/scry/{id}: first the files written in
#   the last hour, then one git grep per repo, 10 s limit. A file counts
#   only when the ID is the id of the marker at its head. Also: scry
#   fallback, grep for marker id, not in the scry index, unindexed scry
#   link, found by searching files, header_id.
# rationale: >
#   A link is often opened before scry has indexed the new file it names.
# applies: >
#   changing what a /scry link does on an index miss, changing which
#   folders are searched, debugging "found by searching files"
# seeded_questions:
#   - "What happens when a scry link's id is not indexed yet?"
#   - "scry grep fallback marker search"
# @scry.entry.end
"""Find the file of a scry ID on disk when the scry index cannot place it.

A link can be opened before scry has indexed the file it names. The
/scry/<id> page and GET /api/v1/scry/{id} then search the files for the
ID's own marker (question 1083, 2026-12-26). Two stages:

1. files written in the last hour, by walking the checkout and its linked
   project repos (this is the file a fresh link points at), and
2. when that finds nothing, one `git grep` per repo, in parallel.

A file counts only when the ID is the id of the marker at its head: saved
prompts and message copies hold the same `id:` line further down. The ID
is matched as a fixed string and no shell is used.
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

# One whole search, both stages, gives up after this many seconds.
TIME_LIMIT_S = 10.0
# Stage 1 reads files written within this many seconds.
RECENT_S = 3600.0
# The git grep stage runs once per ID in this many seconds, so the page's
# retries only repeat the cheap stage.
FULL_AGAIN_S = 90.0
# The marker must start within the first lines of its file.
HEAD_LINES = 40
HEAD_BYTES = 16384
MAX_MATCHES = 20
# A file found this long after its last write should have been indexed.
STALE_INDEX_S = 300.0

_SKIP_NAMES = frozenset({
    ".git", ".scry", ".venv", "venv", "node_modules", "__pycache__", "dist",
    "build", "ui_dist", ".next", "target", ".pytest_cache", "benchmark-runs",
})
_SKIP_REL = frozenset({"agent/secrets", "agent/runtime/wakes", "agent/projects"})
_SUFFIXES = frozenset({
    ".md", ".mdx", ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".html", ".css", ".yaml", ".yml", ".toml", ".sh", ".rs", ".go", ".sql",
    ".swift", ".kt", ".c", ".h", ".cpp", ".java", ".rb", ".txt",
})

_OPEN_RE = re.compile(r"^\s*(?:/\*+\s*)?(?:<!--|#|//|\*|--|;)?\s*(?:<!--\s*)?@scry\.entry\s*$")
_ID_RE = re.compile(r"^\s*(?:#|//|\*|--|;)?\s*id:\s*[\"']?([^\s\"']+)[\"']?\s*$")

_full_lock = threading.Lock()
_full_done: dict[tuple[str, str], float] = {}
_full_slots = threading.Semaphore(2)


@dataclass(frozen=True)
class SearchResult:
    paths: list[str]        # root-relative, sorted
    seconds: float
    timed_out: bool = False


def header_id(text: str) -> str | None:
    """The id of the marker at the head of a file, or None."""
    lines = text.split("\n", HEAD_LINES + 12)
    fenced = False
    for i, line in enumerate(lines[:HEAD_LINES]):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced or not _OPEN_RE.match(line):
            continue
        for field in lines[i + 1:i + 11]:
            m = _ID_RE.match(field)
            if m:
                return m.group(1)
        return None
    return None


def _projects(root: Path) -> list[tuple[str, Path]]:
    """(root-relative prefix, folder) of each linked or nested project."""
    base = root / "agent" / "projects"
    seen: set[str] = set()
    out: list[tuple[str, Path]] = []
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return out
    for name in names:
        folder = base / name
        real = os.path.realpath(folder)
        if name.startswith(".") or real in seen or not folder.is_dir():
            continue
        seen.add(real)
        out.append((f"agent/projects/{name}/", folder))
    return out


def _inside(path: str, homes: list[str], secrets: str) -> bool:
    """True for a file under the checkout or a linked project, outside secrets."""
    real = os.path.realpath(path)
    if real == secrets or real.startswith(secrets + os.sep):
        return False
    return any(real.startswith(h + os.sep) for h in homes)


def _holds(path: str, scry_id: str) -> bool:
    try:
        with open(path, "rb") as fh:
            head = fh.read(HEAD_BYTES)
    except OSError:
        return False
    if scry_id.encode() not in head:
        return False
    return header_id(head.decode("utf-8", "replace")) == scry_id


def _recent(root: Path, scry_id: str, deadline: float) -> tuple[list[str], bool]:
    since = time.time() - RECENT_S
    hits: list[str] = []
    stack: list[tuple[str, str]] = [("", str(root))]
    stack += [(prefix, str(folder)) for prefix, folder in _projects(root)]
    while stack:
        if time.monotonic() > deadline:
            return hits, True
        prefix, folder = stack.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for e in entries:
            rel = prefix + e.name
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name not in _SKIP_NAMES and rel not in _SKIP_REL:
                        stack.append((rel + "/", e.path))
                    continue
                if os.path.splitext(e.name)[1] not in _SUFFIXES or not e.is_file():
                    continue
                if e.stat().st_mtime < since:
                    continue
            except OSError:
                continue
            if _holds(e.path, scry_id):
                hits.append(rel)
    return hits, False


def _grep_repo(prefix: str, folder: Path, scry_id: str, deadline: float) -> tuple[list[str], bool]:
    left = deadline - time.monotonic()
    if left <= 0:
        return [], True
    # --untracked: a file written a moment ago is not committed yet, and
    # ignored files stay out. A project that is no repository has no index.
    mode = "--untracked" if (folder / ".git").exists() else "--no-index"
    argv = ["git", "-C", str(folder), "grep", "-l", "-z", "-F", "-I", mode,
            "-e", f"id: {scry_id}", "--", ".",
            ":(exclude)agent/secrets", ":(exclude)agent/runtime/wakes",
            ":(exclude)benchmark-runs", ":(exclude,glob)**/node_modules/**"]
    try:
        got = subprocess.run(argv, capture_output=True, timeout=left, check=False)
    except subprocess.TimeoutExpired:
        return [], True
    except OSError:
        log.exception("scry search: git grep did not run in %s", folder)
        return [], False
    names = [n.decode("utf-8", "surrogateescape") for n in got.stdout.split(b"\0") if n]
    return [prefix + n for n in names], False


def _full(root: Path, scry_id: str, deadline: float) -> tuple[list[str], bool]:
    repos = [("", root)] + _projects(root)
    if not _full_slots.acquire(timeout=max(0.0, deadline - time.monotonic())):
        return [], True
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            done = list(pool.map(lambda r: _grep_repo(r[0], r[1], scry_id, deadline), repos))
    finally:
        _full_slots.release()
    hits = [rel for found, _ in done for rel in found if _holds(str(root / rel), scry_id)]
    return hits, any(t for _, t in done)


def search(root: Path, scry_id: str, *, time_limit: float = TIME_LIMIT_S) -> SearchResult:
    """The files whose own marker has this ID. The caller has checked the ID's form."""
    started = time.monotonic()
    deadline = started + time_limit
    hits, timed_out = _recent(root, scry_id, deadline)
    stage = "recent"
    key = (str(root), scry_id)
    if not hits:
        stage = "full"
        with _full_lock:
            now = time.monotonic()
            for k in [k for k, at in _full_done.items() if now - at >= FULL_AGAIN_S]:
                del _full_done[k]
            due = key not in _full_done
            if due:
                _full_done[key] = now
        if due:
            hits, timed_out = _full(root, scry_id, deadline)
            if hits:
                with _full_lock:
                    _full_done.pop(key, None)
    homes = [os.path.realpath(root)] + [os.path.realpath(f) for _, f in _projects(root)]
    secrets = os.path.realpath(root / "agent" / "secrets")
    paths = sorted({h for h in hits if _inside(str(root / h), homes, secrets)})[:MAX_MATCHES]
    seconds = time.monotonic() - started
    for rel in paths:
        try:
            age = time.time() - (root / rel).stat().st_mtime
        except OSError:
            continue
        level = logging.WARNING if age > STALE_INDEX_S else logging.INFO
        log.log(level, "scry search: %s not in the index; %s stage found %s, written %.0f s ago "
                "(%.1f s to search)", scry_id, stage, rel, age, seconds)
    if timed_out:
        log.warning("scry search: %s stopped at the %.0f s limit", scry_id, time_limit)
    return SearchResult(paths=paths, seconds=seconds, timed_out=timed_out)
