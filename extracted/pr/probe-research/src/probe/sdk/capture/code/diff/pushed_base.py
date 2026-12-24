"""PushedBase: the newest commit of this history that somebody else can fetch (agent feedback D60, D72).

At open it is what this machine already knows; the remote is asked later, off the run's thread."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from ...owndirs import CODE_PREFIX
from ..git_remote import _SHA_RE, _ls_remote_env, clean_remote
from ..remote_git import run_remote_git
from .repository import GitUnreadable, RepositoryReader

#: One request to the remote, and all of them for one repository.
REQUEST_TIMEOUT_SECONDS = 10.0
ASK_BUDGET_SECONDS = 30.0
#: Branches that held the base here and are looked at again on the remote; more of them prove nothing.
_MAX_HOLDERS = 5


class Pushed(Enum):
    """What is known of the base."""

    PUSHED = "pushed"  # the remote said so
    ASSUMED = "assumed"  # this machine's own record of the remote says so; the remote gave no answer
    UNSEEN = "unseen"  # nothing on this machine says it was ever pushed; the remote gave no answer
    UNREAD = "unread"  # git ran out of time before it said what this machine knows; the remote gave no answer
    NOT_PUSHED = "not_pushed"  # the remote holds none of this history, or there is no remote


@dataclass(frozen=True)
class PushedBase:
    """``commit`` is where the diff starts. A commit nobody else can fetch is still named: pushing it is the fix."""

    commit: str | None
    pushed: Pushed
    remote_name: str | None = None
    #: Fetchable as stored: no login in it.
    remote: str | None = None
    reason: str | None = None


    @property
    def is_open(self) -> bool:
        """Whether the remote's answer can still change this."""
        return self.pushed in (Pushed.ASSUMED, Pushed.UNSEEN, Pushed.UNREAD)


def find_known_base(
    reader: RepositoryReader, head: str | None, resolve: Callable[[str | None], str | None] = clean_remote
) -> PushedBase:
    """The base from the refs on this machine; no network. ``resolve`` makes a remote's URL one anybody can fetch. When
    git runs out of time it is ``head``, with the remote if that was read."""
    if not head:
        return PushedBase(None, Pushed.NOT_PUSHED, reason="no commit yet")
    first = remote = None
    try:
        names = reader.list_remotes()
        if not names:
            return PushedBase(head, Pushed.NOT_PUSHED, reason="the repository has no remote")
        first = names[0]
        remote = resolve(reader.read_remote_url(first))
        for name in names:
            refs = f"refs/remotes/{name}"
            if reader.read_text("for-each-ref", "--count=1", "--format=%(objectname)", refs):
                commit = _find_newest_shared(reader, head, reader.read_text("for-each-ref", "--format=%(objectname)", refs).split())
                if commit is not None:
                    return PushedBase(commit, Pushed.ASSUMED, name, remote if name == first else resolve(reader.read_remote_url(name)))
    except GitUnreadable as exc:
        if not exc.is_timeout:
            raise
        return PushedBase(head, Pushed.UNREAD, first, remote)
    return PushedBase(head, Pushed.UNSEEN, first, remote, "this machine has no record of a push")


def _find_newest_shared(reader: RepositoryReader, head: str, tips: list[str]) -> str | None:
    """The newest commit of ``head``'s history that ``tips`` also hold; None when they share none."""
    out = reader.run("rev-list", "--boundary", "--stdin", stdin=_build_range(head, tips))
    return _read_newest_shared(out.decode(), head)


def _build_range(head: str, tips: list[str]) -> bytes:
    """`head --not tips`, on stdin: a remote can have more branches than a command line holds."""
    return "\n".join([head, *(f"^{tip}" for tip in tips), ""]).encode()


def _read_newest_shared(listing: str, head: str) -> str | None:
    """git lists the commits only ``head`` has, then (`-`) those where the two histories meet, newest first."""
    lines = listing.split()
    return next((line[1:] for line in lines if line.startswith("-")), None) if lines else head


def ask_remote(reader: RepositoryReader, head: str, known: PushedBase) -> PushedBase:
    """``known`` corrected by the remote's answer; ``known`` itself when it gave none."""
    if known.remote_name is None or reader.is_fenced:
        return known
    return _RemoteQuestion(reader, head, known).ask()


class _RemoteQuestion:
    """One repository's question to its remote, asked from a git folder of ours so nothing lands in theirs."""

    def __init__(self, reader: RepositoryReader, head: str, known: PushedBase) -> None:
        self.reader, self.head, self.known = reader, head, known
        self.name = known.remote_name or ""
        self.deadline = time.monotonic() + ASK_BUDGET_SECONDS

    def ask(self) -> PushedBase:
        listed = self._list_tips()
        if listed is None:
            return self.known
        if not listed:
            return self._build_missing("the remote is empty")
        held = list(self.reader.read_sizes(listed.values()))
        shared = _find_newest_shared(self.reader, self.head, held) if held else None
        if shared == self.head:
            return self._build(shared)
        # Tips this machine never fetched: a teammate pushed on top, or the history was rewritten.
        holders = self._list_holders()
        has_answered, newer = self._find_parting(listed, holders, held)
        shared = newer if has_answered else shared
        for commit in self._list_unproven(shared, is_rewritten=has_answered and 0 < len(holders) <= _MAX_HOLDERS):
            if self._has_commit(commit):
                return self._build(commit)
        if shared is not None:
            return self._build(shared)
        return self._build_missing("the remote has no commit of this history") if has_answered else self.known

    def _build(self, commit: str) -> PushedBase:
        return PushedBase(commit, Pushed.PUSHED, self.name, self.known.remote)

    def _build_missing(self, reason: str | None) -> PushedBase:
        return PushedBase(self.head, Pushed.NOT_PUSHED, self.name, self.known.remote, reason)

    def _list_holders(self) -> list[str]:
        """The remote's branches that held the known base when this machine last looked."""
        prefix = f"refs/remotes/{self.name}/"
        known = self.known.commit or self.head
        refs = self.reader.read_text("for-each-ref", "--format=%(refname)", f"--contains={known}", prefix).splitlines()
        return [ref.removeprefix(prefix) for ref in refs if ref != f"{prefix}HEAD"]

    def _list_unproven(self, shared: str | None, *, is_rewritten: bool) -> list[str]:
        """Commits newer than ``shared`` worth asking for by name: they may be on a branch not looked at. One whose
        every branch was looked at and has dropped it is not: a host still gives it for a while, then deletes it."""
        known = self.known.commit
        newer = [commit for commit in dict.fromkeys((self.head, known)) if commit and commit != shared]
        if shared is not None:
            newer = [commit for commit in newer if self.reader.run("rev-list", "-1", commit, f"^{shared}").strip()]
        return [commit for commit in newer if not (is_rewritten and commit == known)]

    def _list_tips(self) -> dict[str, str] | None:
        """`ref -> commit` as the remote lists them; None when it did not answer."""
        with tempfile.TemporaryDirectory(prefix=CODE_PREFIX) as folder:
            out = self._run_git(folder, ["ls-remote", "--heads", "--tags", self.name])
        if out is None:
            return None
        found = {}
        for line in out.splitlines():
            oid, _, ref = line.partition("\t")
            if _SHA_RE.fullmatch(oid) and ref:
                found[ref.removesuffix("^{}")] = oid  # a tag's `^{}` line comes last: the commit it names
        return found

    def _has_commit(self, commit: str) -> bool:
        """Does the remote give this very commit? Asked into an empty folder: one that could see the repository's
        objects would answer from them."""
        with tempfile.TemporaryDirectory(prefix=CODE_PREFIX) as folder:
            fetch = ["fetch", "--quiet", "--no-tags", "--depth=1", "--filter=tree:0", self.name, commit]
            return self._run_git(folder, fetch) is not None

    def _find_parting(self, listed: dict[str, str], holders: list[str], held: list[str]) -> tuple[bool, str | None]:
        """The newest commit of this history on the remote's branches, their tips fetched, commits only, into our own
        folder and compared there. `(the remote answered, the commit)`."""
        branch = self.reader.read_text("symbolic-ref", "--short", "-q", "HEAD")
        wanted = [*holders[:_MAX_HOLDERS], *filter(None, [branch, "main", "master"])]
        tips = list(dict.fromkeys(listed[f"refs/heads/{name}"] for name in wanted if f"refs/heads/{name}" in listed))
        tips = tips or list(listed.values())[:1]
        with tempfile.TemporaryDirectory(prefix=CODE_PREFIX) as folder:
            fetch = ["fetch", "--quiet", "--no-tags", "--filter=tree:0", f"--negotiation-tip={self.head}", self.name]
            objects = {"GIT_ALTERNATE_OBJECT_DIRECTORIES": self.reader.object_folders}
            shallow = os.path.join(self.reader.paths.common_dir, "shallow")
            if self._run_git(folder, [*fetch, *tips], env=objects, shallow=shallow) is None:
                return False, None
            listing = self._run_git(folder, ["rev-list", "--boundary", "--stdin"], env=objects,
                                    stdin=_build_range(self.head, [*tips, *held]))  # fmt: skip
        return listing is not None, _read_newest_shared(listing, self.head) if listing is not None else None

    def _run_git(
        self, folder: str, args: list[str], *, env: dict[str, str] | None = None, stdin: bytes = b"", shallow: str = ""
    ) -> str | None:
        """git on a repository of ours in ``folder``, with the person's own settings for reaching the remote (its URL,
        proxy, login helper); None when it failed or gave no answer in time."""
        seconds_left = min(REQUEST_TIMEOUT_SECONDS, self.deadline - time.monotonic())
        if seconds_left <= 0:
            return None
        own = {key: value for key, value in _ls_remote_env().items() if key not in _REPOSITORY_VARIABLES}
        own |= {"GIT_NO_LAZY_FETCH": "1", **(env or {})}
        git_dir = os.path.join(folder, "git")
        config = os.path.join(self.reader.paths.common_dir, "config")
        settings = [f"include.path={config}", "core.hooksPath=/dev/null", "gc.auto=0", "maintenance.auto=false",
                    "core.fsmonitor=false", "core.bare=true"]  # fmt: skip
        flags = [part for value in settings for part in ("-c", value)]
        root = self.reader.paths.root  # a remote may be a path relative to the repository
        try:
            subprocess.run(["git", "init", "-q", "--bare", "--template=", git_dir], cwd=folder, env=own,
                           capture_output=True, check=True, timeout=REQUEST_TIMEOUT_SECONDS)  # fmt: skip
            if os.path.isfile(shallow):  # where a shallow clone's history stops: past it git finds no commit
                shutil.copyfile(shallow, os.path.join(git_dir, "shallow"))
            out = run_remote_git([f"--git-dir={git_dir}", *flags, *args], cwd=root, env=own, stdin=stdin, timeout=seconds_left)
        except (OSError, subprocess.SubprocessError):
            return None
        return out.decode("utf-8", "replace") if out is not None else None


#: Variables naming a repository: with one of these set, git would work in the person's instead of ours.
_REPOSITORY_VARIABLES = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR", "GIT_NAMESPACE", "GIT_PREFIX",
})  # fmt: skip
