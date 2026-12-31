"""RemoteCommit: one commit fetched from the address somebody named, to read its file list (agent feedback D67, D76).

git runs in an empty folder of ours: no repository's config or hooks, no question to the person, a time limit."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum

from probe.generated.units import BYTES_PER_GIB, BYTES_PER_KIB

from .....generated.code_state import is_safe_repo_path
from ...owndirs import CODE_PREFIX
from ..diff.pushed_base import _REPOSITORY_VARIABLES
from ..git_remote import build_fetch_env, get_fetchable_remote
from ..remote_git import open_remote_git
from .git_details import GitDetails

#: All of one commit's requests to its remote; the comparisons made with its answer have a limit of their own.
FETCH_BUDGET_SECONDS = 90.0
_LOCAL_SECONDS = 30.0
#: What one commit may take on this disk: a host that ignores the filters below sends whole histories.
MAX_FETCH_BYTES = BYTES_PER_GIB
#: What git and its helpers may hold in memory, and what one command may print.
MAX_MEMORY_BYTES = BYTES_PER_GIB
_LOOK_SECONDS = 0.25
#: The only contents read are `.gitignore` files and Git LFS pointers. The commit comes with files of a pointer's size;
#: a larger `.gitignore` is asked for by name, or comes along where a host gives out branches only.
_MAX_LFS_POINTER_BYTES = BYTES_PER_KIB
_MAX_IGNORE_FILE_BYTES = 64 * BYTES_PER_KIB
_LFS_POINTER = re.compile(rb"^oid sha256:[0-9a-f]{64}\nsize (\d+)$", re.M)
#: Branches and tags that hold the commit, looked at for the one it is nearest to.
_MAX_HOLDERS = 20
_SETTINGS = (
    "core.hooksPath=/dev/null", "core.fsmonitor=false", "core.askPass=", "gc.auto=0", "maintenance.auto=false",
    "core.excludesFile=/dev/null", "fetch.recurseSubmodules=false", "fetch.negotiationAlgorithm=noop",
)  # fmt: skip
_FETCH = ("fetch", "--quiet", "--no-tags", "--no-write-fetch-head")
NO_ACCESS = "could not read this repository, check the address"
TOO_SLOW = "the repository did not answer in time"
TOO_LARGE = "the repository sent too much to check here"
NO_COMMIT_SENT = "the repository did not send the commit"
NOT_THERE = "the repository does not have this commit"
NO_FOLDER = "this commit has no such folder, check --path"


class Answer(Enum):
    FOUND = "found"
    MISSING = "missing"  # the remote answered and does not have the commit
    NO_FOLDER = "no_folder"  # it has the commit, with no file in the named folder
    NO_ACCESS = "no_access"  # from here, the address is not a repository git can read
    NONE = "none"  # no time, no room, or no git


@dataclass(frozen=True)
class CommitFile:
    """One file of the commit; a link to another repository's commit (a submodule) has ``is_submodule``."""

    oid: str
    is_submodule: bool = False


class NoAnswer(Exception):
    """The remote, or git here, gave none; the message says why."""


class _NoAccess(NoAnswer):
    """The remote cannot be read from here."""


class RemoteCommit:
    """Fetches on first use and keeps the answer: many runs of one commit ask once. Close it."""

    def __init__(self, details: GitDetails) -> None:
        self.details = details
        #: `keep_remote_commits` closes it, not the snapshot that used it.
        self.is_kept = False
        self.answer: Answer | None = None
        self.reason: str | None = None
        self._home: str | None = None
        #: While the remote is asked; None: each git command has `_LOCAL_SECONDS`.
        self._deadline: float | None = None
        self._files: dict[str, CommitFile] = {}
        self.tree_id = ""

    def fetch(self) -> Answer:
        if self.answer is None:
            try:
                with self._set_deadline(FETCH_BUDGET_SECONDS):
                    self.answer = self._fetch()
            except (NoAnswer, OSError) as exc:
                self.answer = Answer.NO_ACCESS if isinstance(exc, _NoAccess) else Answer.NONE
                self.reason = str(exc) if isinstance(exc, NoAnswer) else type(exc).__name__
            if self.answer is not Answer.FOUND:
                self.close()  # nothing is compared: free what was fetched
        return self.answer

    def list_files(self) -> dict[str, CommitFile]:
        """The files under the details' folder, by their path from it."""
        return self._files

    def find_ignored(self, paths: Sequence[str]) -> set[str]:
        """Which of ``paths`` (from the details' folder) the commit's own `.gitignore` files leave out of git."""
        if not paths:
            return set()
        folder = os.path.join(self._home or "", "ignore")
        os.makedirs(folder, exist_ok=True)
        self._write_ignore_files(folder)
        prefix = self._prefix
        stdin = b"".join(os.fsencode(prefix + path) + b"\0" for path in paths)
        out = self._run(["-c", "core.bare=false", f"--work-tree={folder}", "check-ignore", "--no-index", "-z", "--stdin"],
                        stdin=stdin, cwd=folder, ok=(0, 1))  # fmt: skip
        return {os.fsdecode(path)[len(prefix) :] for path in out.split(b"\0") if path}

    def read_lfs_sizes(self, paths: Iterable[str]) -> dict[str, int]:
        """The real size of each of ``paths`` that the commit holds as a Git LFS pointer."""
        wanted = {path: self._files[path].oid for path in paths if path in self._files}
        blobs = self._read_small_blobs(wanted.values(), _MAX_LFS_POINTER_BYTES)
        found = {path: _LFS_POINTER.search(blobs.get(oid, b"")) for path, oid in wanted.items()}
        return {path: int(match.group(1)) for path, match in found.items() if match is not None}

    def close(self) -> None:
        if self._home is not None:
            shutil.rmtree(self._home, ignore_errors=True)
            self._home = None

    @property
    def _prefix(self) -> str:
        return f"{self.details.path}/" if self.details.path else ""

    @contextmanager
    def _set_deadline(self, seconds: float) -> Iterator[None]:
        self._deadline = time.monotonic() + seconds
        try:
            yield
        finally:
            self._deadline = None

    def _fetch(self) -> Answer:
        repo, commit = get_fetchable_remote(self.details.repo), self.details.commit
        if repo is None:
            raise _NoAccess(NO_ACCESS)
        self._start_repository()
        if self._ask(["ls-remote", "--quiet", "--", repo, "HEAD"]) is None:
            raise _NoAccess(NO_ACCESS)
        small_files = f"--filter=blob:limit={_MAX_LFS_POINTER_BYTES + 1}"
        if self._ask([*_FETCH, small_files, "--depth=1", "--", repo, commit]) is None:
            self._fetch_by_branch()
        if not self._is_there():
            self.reason = NOT_THERE
            return Answer.MISSING
        self.tree_id = self._run(["rev-parse", "--verify", "-q", f"{commit}^{{tree}}"]).decode().strip()
        return self._read_files()

    def _start_repository(self) -> None:
        """An empty repository of ours, in place of any earlier one."""
        self.close()
        self._home = tempfile.mkdtemp(prefix=CODE_PREFIX)
        kind = ["--object-format=sha256"] if len(self.details.commit) == 64 else []
        self._run(["init", "-q", "--bare", "--template=", *kind, self._git_dir], is_in_ours=False)

    def _fetch_by_branch(self) -> None:
        """The commit is not there, or this host gives out branches and tags only. Every branch's list of commits, with
        no files, says where it is; then that one branch, no deeper than the commit."""
        repo = self.details.repo
        refs = ["+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*"]
        if self._ask([*_FETCH, "--filter=tree:0", "--", repo, *refs]) is None:
            raise NoAnswer(NO_COMMIT_SENT)
        if not self._is_there():
            return
        n_above, ref = min(self._count_above_commit())
        self._start_repository()
        small_files = f"--filter=blob:limit={_MAX_IGNORE_FILE_BYTES + 1}"
        if self._ask([*_FETCH, small_files, f"--depth={n_above + 1}", "--", repo, f"+{ref}:{ref}"]) is None:
            raise NoAnswer(NO_COMMIT_SENT)

    def _count_above_commit(self) -> list[tuple[int, str]]:
        """`(commits above the named one, ref)` of the branches and tags that hold it."""
        found = self._run(["for-each-ref", f"--count={_MAX_HOLDERS}", f"--contains={self.details.commit}", "--format=%(refname)"])
        refs = [os.fsdecode(line) for line in found.splitlines()]
        return [(int(self._run(["rev-list", "--count", ref, f"^{self.details.commit}", "--"])), ref) for ref in refs]

    def _is_there(self) -> bool:
        return (self._ask(["cat-file", "-t", self.details.commit]) or b"").strip() == b"commit"

    def _read_files(self) -> Answer:
        for entry in self._run(["ls-tree", "-r", "-z", "--full-tree", self.tree_id]).split(b"\0"):
            fields, _, path = entry.partition(b"\t")
            name = os.fsdecode(path)
            if name.startswith(self._prefix) and name:
                _, kind, oid = fields.decode().split()
                self._files[name[len(self._prefix) :]] = CommitFile(oid, is_submodule=kind == "commit")
        if not self._files:
            self.reason = NO_FOLDER if self.details.path else "this commit is empty"
            return Answer.NO_FOLDER
        return Answer.FOUND

    def _write_ignore_files(self, folder: str) -> None:
        listing = self._run(["ls-tree", "-r", "-z", "--full-tree", self.tree_id]).split(b"\0")
        entries = [(fields.split(), os.fsdecode(path)) for fields, _, path in (entry.partition(b"\t") for entry in listing)]
        found = {path: fields[2].decode() for fields, path in entries
                 if is_safe_repo_path(path) and os.path.basename(path) == ".gitignore" and fields[0] != b"120000"}  # fmt: skip
        self._fetch_missing(found.values())
        blobs = self._read_small_blobs(found.values(), _MAX_IGNORE_FILE_BYTES)
        for path, oid in found.items():
            if oid in blobs:
                full = os.path.join(folder, path)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "wb") as fh:
                    fh.write(blobs[oid])

    def _list_left_there(self) -> set[str]:
        """The commit's files whose contents were not fetched; git fails on being asked for one."""
        listing = self._run(["rev-list", "--objects", "--no-walk", "--missing=print", self.details.commit]).splitlines()
        return {line[1:].decode() for line in listing if line.startswith(b"?")}

    def _fetch_missing(self, oids: Iterable[str]) -> None:
        missing = sorted(self._list_left_there().intersection(oids))
        if missing:
            with self._set_deadline(_LOCAL_SECONDS):
                if self._ask([*_FETCH, "--", self.details.repo, *missing]) is None:
                    raise NoAnswer("the repository did not send its .gitignore files")

    def _read_small_blobs(self, oids: Iterable[str], max_bytes: int) -> dict[str, bytes]:
        """Each blob of at most ``max_bytes`` that was fetched."""
        left_there = self._list_left_there()
        wanted = [oid for oid in dict.fromkeys(oids) if oid not in left_there]
        sizes = self._run(["cat-file", "--batch-check"], stdin=_join_lines(wanted)).splitlines() if wanted else []
        small = [line.split()[0].decode() for line in sizes if line.split()[1:2] == [b"blob"] and int(line.split()[2]) <= max_bytes]
        out, found, at = self._run(["cat-file", "--batch"], stdin=_join_lines(small)) if small else b"", {}, 0
        for oid in small:
            end = out.index(b"\n", at)
            size = int(out[at:end].split()[2])
            found[oid] = out[end + 1 : end + 1 + size]
            at = end + size + 2
        return found

    @property
    def _git_dir(self) -> str:
        return os.path.join(self._home or "", "git")

    def _ask(self, args: list[str]) -> bytes | None:
        """git's output; None when it refused. `NoAnswer` once the time is up."""
        try:
            return self._run(args)
        except _GitFailed:
            return None

    def _run(
        self, args: list[str], *, stdin: bytes = b"", cwd: str | None = None, ok: Sequence[int] = (0,), is_in_ours: bool = True
    ) -> bytes:  # fmt: skip
        flags = [part for value in _SETTINGS for part in ("-c", value)]
        where = [f"--git-dir={self._git_dir}"] if is_in_ours else []
        deadline = self._deadline if self._deadline is not None else time.monotonic() + _LOCAL_SECONDS
        if time.monotonic() >= deadline:
            raise NoAnswer(TOO_SLOW)
        try:
            with open_remote_git([*where, *flags, *args], cwd=cwd or self._home, env=_build_env()) as process:
                out = self._wait(process, stdin, deadline)
        except (FileNotFoundError, PermissionError):
            raise NoAnswer("git is not installed here") from None
        if process.returncode not in ok:
            # git's own words are never kept: with a rewritten address they can hold a token.
            raise _GitFailed(NO_COMMIT_SENT)
        return out

    def _wait(self, process: subprocess.Popen, stdin: bytes, deadline: float) -> bytes:
        """The process's output, unless it takes more than its time, `MAX_FETCH_BYTES` or `MAX_MEMORY_BYTES`."""
        given: bytes | None = stdin
        while True:
            seconds_left = deadline - time.monotonic()
            try:
                return process.communicate(given, timeout=min(seconds_left, _LOOK_SECONDS))[0]
            except subprocess.TimeoutExpired as late:
                given, n_printed = None, len(late.output or b"")  # the first call took the input
            if time.monotonic() >= deadline:
                raise NoAnswer(TOO_SLOW)
            is_too_large = max(n_printed, _measure_memory(process.pid)) > MAX_MEMORY_BYTES
            if is_too_large or _measure_folder(self._home or "") > MAX_FETCH_BYTES:
                raise NoAnswer(TOO_LARGE)


_kept: dict[GitDetails, RemoteCommit] | None = None


@contextmanager
def keep_remote_commits() -> Iterator[None]:
    """Inside, snapshots of one commit share its fetch: a sweep of 100 runs asks the repository once."""
    global _kept
    _kept, before = {}, _kept
    try:
        yield
    finally:
        for remote in _kept.values():
            remote.close()
        _kept = before


def open_remote_commit(details: GitDetails) -> RemoteCommit:
    if _kept is None:
        return RemoteCommit(details)
    remote = _kept.setdefault(details, RemoteCommit(details))
    remote.is_kept = True
    return remote


class _GitFailed(NoAnswer):
    """git ran and refused."""


def _build_env() -> dict[str, str]:
    """`build_fetch_env`, and nothing that points git at another folder."""
    env = {key: value for key, value in build_fetch_env().items() if key not in _REPOSITORY_VARIABLES}
    return env | {"GIT_NO_LAZY_FETCH": "1", "GIT_LITERAL_PATHSPECS": "0"}


def _measure_folder(folder: str) -> int:
    size = 0
    for root, _, names in os.walk(folder):
        for name in names:
            try:
                size += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                continue  # git moved or deleted it
    return size


def _measure_memory(pid: int) -> int:
    """The memory of git and of what it started."""
    import psutil

    size = 0
    try:
        git = psutil.Process(pid)
        for process in [git, *git.children(recursive=True)]:
            size += process.memory_info().rss
    except psutil.Error:  # one of them just ended
        pass
    return size


def _join_lines(values: Sequence[str]) -> bytes:
    return "".join(f"{value}\n" for value in values).encode()
