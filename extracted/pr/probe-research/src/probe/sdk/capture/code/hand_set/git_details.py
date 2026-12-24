"""GitDetails: the repository, commit and folder somebody named for a run's code (agent feedback D66, D76).

The text reaches `git fetch`, so only a full commit and a plain https, ssh or `host:path` address pass."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass

from .....foundation.safe_warn import safe_warn
from .....generated.code_state import clean_repo_path, has_misplaced_login
from ..code import SnapshotError
from ..git_remote import get_fetchable_remote

REPO_ENV, COMMIT_ENV, PATH_ENV = "PROBE_GIT_REPO", "PROBE_GIT_COMMIT", "PROBE_GIT_PATH"
_MAX_REPO_CHARS = 2048
_COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_SHORT_COMMIT = re.compile(r"[0-9a-f]{4,63}")
#: What follows the `:` in `user:token@host`, a login whose repository was forgotten; `has_misplaced_login` needs one.
_TOKEN_AND_HOST = re.compile(r"[^/]*@[^/]*|.*@[^/@]+\.[A-Za-z]{2,}")


@dataclass(frozen=True)
class GitDetails:
    """``repo`` has no login in it; ``path`` is the folder of the repository the run's files are, `""` its root."""

    repo: str
    commit: str
    path: str = ""

    @classmethod
    def parse(cls, repo: str | None, commit: str | None, path: str | None = None) -> GitDetails:
        """Checked and cleaned. `SnapshotError` on anything else, never with the address in it: it may hold a login."""
        if not repo or not commit:
            raise SnapshotError("give both the repository and the commit: --repo URL --commit SHA")
        return cls(_parse_repo(repo.strip()), _parse_commit(commit.strip()), _parse_path(path))


@dataclass(frozen=True)
class NamedCode:
    """What a caller said of a run's code: ``git``, a repository on this machine its folder is a copy of (``commit``:
    the one to compare with, else the newest pushed), or ``details``, a commit somewhere else."""

    git: str | None = None
    commit: str | None = None
    details: GitDetails | None = None

    @classmethod
    def parse(
        cls, *, git: str | None = None, repo: str | None = None, commit: str | None = None, path: str | None = None
    ) -> NamedCode | None:
        """None when nothing was said."""
        if git is not None:
            if repo or path:
                raise SnapshotError("give --git FOLDER (a repository on this machine) or --repo URL, not both")
            return cls(git=git, commit=_parse_commit(commit.strip()) if commit else None)
        if repo or commit or path:
            return cls(details=GitDetails.parse(repo, commit, path))
        return None


#: What the `probe.init(repo=, commit=, path=)` running now said: the run it opens keeps it, and no other run has it.
init_code: ContextVar[NamedCode | None] = ContextVar("probe_init_code", default=None)


def load_env_details(env: Mapping[str, str] = os.environ) -> GitDetails | None:
    """What the machine or its image says (`PROBE_GIT_REPO`, `PROBE_GIT_COMMIT`, `PROBE_GIT_PATH`); None when nothing.
    A wrong value is said and ignored: it never stops a run."""
    repo, commit = env.get(REPO_ENV), env.get(COMMIT_ENV)
    if not repo and not commit:
        return None
    try:
        return GitDetails.parse(repo, commit, env.get(PATH_ENV))
    except SnapshotError as exc:
        safe_warn.warn(f"probe: {REPO_ENV} and {COMMIT_ENV} were not used: {exc}")
        return None


def _parse_repo(repo: str) -> str:
    if "\\" in repo or repo.startswith(("/", ".", "~", "file:")) or re.match(r"[A-Za-z]:", repo):
        raise SnapshotError("a repository on this machine is named with --git FOLDER, not --repo")
    if has_misplaced_login(repo):
        raise SnapshotError("remove the password from the repository's address: ssh://git@host/owner/repo")
    cleaned = (get_fetchable_remote(repo.partition("#")[0]) or "").rstrip("/")
    user, _, path = cleaned.partition(":")
    is_login = "@" not in user and "://" not in cleaned and _TOKEN_AND_HOST.fullmatch(path) is not None
    if cleaned and len(cleaned) <= _MAX_REPO_CHARS and not is_login:
        return cleaned
    raise SnapshotError("the repository must be an https:// or ssh:// address, or git@host:owner/repo")


def _parse_commit(commit: str) -> str:
    commit = commit.lower()
    if _COMMIT.fullmatch(commit):
        return commit
    if _SHORT_COMMIT.fullmatch(commit):
        raise SnapshotError(f"the commit must be its full 40 characters: `git rev-parse {commit}` prints them")
    raise SnapshotError("the commit must be a full commit id (40 characters), not a branch or tag")


def _parse_path(path: str | None) -> str:
    if not path or path.strip("./") == "" and ".." not in path:
        return ""
    cleaned = clean_repo_path(path)
    if cleaned is None:
        raise SnapshotError("the folder must be a path inside the repository, such as training/rl")
    return cleaned
