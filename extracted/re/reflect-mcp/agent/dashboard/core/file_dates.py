# @scry.entry
# id: code.dashboard-core-file-dates~35a858ca
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:file-explorer",
#        "file-explorer", "topic:git", "git", "topic:dates", "dates",
#        "scope:reflect-mcp", "reflect-mcp", "dashboard-core",
#        "file-dates"]
# summary: >
#   When a file the dashboard serves was created and last changed.
#   file_dates(p) returns created, created_source, updated and
#   updated_source: times are ISO 8601 UTC strings, a source is "git" or
#   "file". Created is the author date of the oldest commit that added
#   the file, following renames; a file never committed gets the file
#   system's birth time where the system reports one, else None. Updated
#   is the author date of the last commit that changed the file, or the
#   file's modification time when it has uncommitted changes or was never
#   committed. Git runs in the repository that owns the resolved path, so
#   a file under a symlinked agent/projects/<name> is read from that
#   project's own history. Answers are cached per path, HEAD and file
#   stat; the created date of a committed file is cached per path alone.
#   version(p) is the cheap string the cache and the ETag are keyed on.
#   Also: file created date, last updated date, git log diff-filter A
#   follow, first commit, last commit, mtime, birth time, statx,
#   GIT_OPTIONAL_LOCKS, logs/HEAD, dates cache, /api/v1/fs/dates.
# rationale: >
#   The Files page shows both dates. The git calls take 0.2 to 1.5 s on
#   a busy box, so they are cached and served by their own request, away
#   from the file body.
# applies: >
#   changing where the Files page dates come from, debugging a wrong or
#   missing created date, adding a date to another dashboard page,
#   running git from the dashboard for a file in a linked project
# seeded_questions:
#   - "Where do the Files page created and updated dates come from?"
#   - "How does the dashboard find the git repo that owns a file?"
#   - "Why does a file show file time and not a commit date?"
#   - "file dates cache per path and commit"
# @scry.entry.end
# @scry.bind dates spec.reflect-dashboard-file-explorer~5b95e282#FR13
"""Created and last-updated dates of a served file: git first, file time second."""
from __future__ import annotations

import os
import subprocess
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

GIT_TIMEOUT = 10.0          # seconds one git call may take
_MAX = 4096                 # entries kept per cache

_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="file-dates")
_LOCK = threading.Lock()
_REPOS: OrderedDict = OrderedDict()     # folder -> (top, git dir) or None
_CREATED: OrderedDict = OrderedDict()   # (top, rel) -> ISO time of the first commit
_DATES: OrderedDict = OrderedDict()     # (path, version) -> answer

NONE = {"created": None, "created_source": None, "updated": None, "updated_source": None}


def clear_cache() -> None:
    with _LOCK:
        _REPOS.clear()
        _CREATED.clear()
        _DATES.clear()


def _get(cache: OrderedDict, key):
    with _LOCK:
        if key in cache:
            cache.move_to_end(key)
            return True, cache[key]
    return False, None


def _put(cache: OrderedDict, key, value) -> None:
    with _LOCK:
        cache[key] = value
        cache.move_to_end(key)
        while len(cache) > _MAX:
            cache.popitem(last=False)


def _git(cwd: Path, *args: str) -> str | None:
    """Output of one read-only git call; None when it fails or times out.

    GIT_OPTIONAL_LOCKS=0: a status call must not take the index lock of
    a checkout that other processes commit in.
    """
    try:
        r = subprocess.run(["git", "--literal-pathspecs", "-C", str(cwd), *args],
                           capture_output=True, text=True, timeout=GIT_TIMEOUT,
                           env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _repo(folder: Path) -> tuple[Path, Path] | None:
    """(top folder, git dir) of the repository that holds ``folder``."""
    key = str(folder)
    hit, got = _get(_REPOS, key)
    if hit:
        return got
    out = _git(folder, "rev-parse", "--show-toplevel", "--absolute-git-dir")
    lines = (out or "").splitlines()
    got = (Path(lines[0]).resolve(), Path(lines[1])) if len(lines) == 2 else None
    _put(_REPOS, key, got)
    return got


def _head(repo: tuple[Path, Path]) -> str:
    """A string that changes whenever the checkout's HEAD moves."""
    try:
        st = (repo[1] / "logs" / "HEAD").stat()
        return f"{st.st_mtime_ns}:{st.st_size}"
    except OSError:
        return (_git(repo[0], "rev-parse", "HEAD") or "").strip()


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git_iso(line: str) -> str | None:
    try:
        return _iso(datetime.fromisoformat(line.strip()).timestamp())
    except ValueError:
        return None


def _birth(p: Path, st: os.stat_result) -> float | None:
    """The file system's birth time, where the system reports one."""
    bt = getattr(st, "st_birthtime", None)
    if bt:
        return float(bt)
    try:    # Linux before Python has statx: GNU stat prints 0 when unknown
        r = subprocess.run(["stat", "-c", "%W", str(p)], capture_output=True, text=True, timeout=2)
        v = int(r.stdout.strip() or 0) if r.returncode == 0 else 0
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return float(v) if v > 0 else None


def _target(p: Path):
    """(resolved path, stat, owning repo or None); None for a folder or a missing file."""
    try:
        rp = p.resolve()
        st = rp.stat()
    except OSError:
        return None
    if not rp.is_file():
        return None
    return rp, st, _repo(rp.parent)


def version(p: Path) -> str:
    """Cheap key of everything the dates depend on: HEAD and the file's stat."""
    t = _target(p)
    if t is None:
        return "-"
    _rp, st, repo = t
    return f"{_head(repo) if repo else ''}|{st.st_mtime_ns}:{st.st_size}"


def file_dates(p: Path) -> dict:
    """created, created_source, updated, updated_source for one file."""
    t = _target(p)
    if t is None:
        return dict(NONE)
    rp, st, repo = t
    key = (str(rp), f"{_head(repo) if repo else ''}|{st.st_mtime_ns}:{st.st_size}")
    hit, got = _get(_DATES, key)
    if hit:
        return dict(got)
    got, complete = _read(rp, st, repo)
    if complete:
        _put(_DATES, key, got)
    return dict(got)


def _read(rp: Path, st: os.stat_result, repo) -> tuple[dict, bool]:
    """The dates, and whether every git call answered (only then cached)."""
    by_file = {"updated": _iso(st.st_mtime), "updated_source": "file"}
    last = status = added = None
    if repo is not None:
        top = repo[0]
        try:
            rel = rp.relative_to(top).as_posix()
        except ValueError:
            rel = None
        if rel is not None:
            ckey = (str(top), rel)
            known, first = _get(_CREATED, ckey)
            f_last = _POOL.submit(_git, top, "log", "-1", "--format=%aI", "--", rel)
            f_status = _POOL.submit(_git, top, "status", "--porcelain", "--", rel)
            f_added = None if known else _POOL.submit(
                _git, top, "log", "--diff-filter=A", "--follow", "--format=%aI", "--", rel)
            last, status = f_last.result(), f_status.result()
            added = first if known else f_added.result()
            if last is None or status is None or added is None:
                return {"created": None, "created_source": None, **by_file}, False
            if not known:
                lines = added.strip().splitlines()
                added = (_git_iso(lines[-1]) if lines else None) or ""
                if added:
                    _put(_CREATED, ckey, added)
    last_iso = _git_iso(last.splitlines()[0]) if last and last.strip() else None
    if last_iso is None:
        # Never committed (untracked, ignored, or outside any repository).
        birth = _birth(rp, st)
        return {"created": _iso(birth) if birth else None,
                "created_source": "file" if birth else None, **by_file}, True
    created = added or None
    out = {"created": created, "created_source": "git" if created else None}
    if status.strip():      # uncommitted changes: the file is newer than its last commit
        return {**out, **by_file}, True
    return {**out, "updated": last_iso, "updated_source": "git"}, True
