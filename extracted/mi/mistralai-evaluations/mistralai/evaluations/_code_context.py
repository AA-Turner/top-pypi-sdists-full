"""The code version and the machine a run ran on, captured for ``run_info``.

``run_info["git"]`` holds the git state of the current directory (commit, branch, dirty flag and,
with ``git="diff"``, the uncommitted changes); ``run_info["host_info"]`` holds the hostname, the
OS user and the command line with secret-looking option values masked. Both are studio-owned, next
to ``run_info["sdk"]``, never in the user's ``metadata``.

Everything is local: ``git`` subprocesses with a short timeout and no network, so it works the
same on-prem and air-gapped. No git binary, no repository, a timeout or any other failure leaves
the category out: capture never fails a run.
"""

from __future__ import annotations

import getpass
import os
import re
import shlex
import socket
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal, get_args
from urllib.parse import urlsplit, urlunsplit

from pydantic.types import JsonValue

from mistralai.evaluations import _internal_metadata as keys
from mistralai.evaluations._diff import MAX_DIFF_BYTES, prepare_diff

__all__ = [
    "CAPTURE_ENV",
    "CodeContext",
    "GitCapture",
    "capture_code_context",
    "resolve_host_info_capture",
    "resolve_git_capture",
]

GitCapture = Literal["off", "commit", "diff"]

# One environment variable turns every capture off (git and host info) when the arguments are
# not given: ``MISTRAL_EVALUATIONS_CAPTURE=off``. Any other value leaves the defaults.
CAPTURE_ENV = "MISTRAL_EVALUATIONS_CAPTURE"
DEFAULT_GIT_CAPTURE: GitCapture = "commit"
DEFAULT_HOST_INFO_CAPTURE = True

_GIT_TIMEOUT_S = 3.0
_OFF_VALUES = ("off", "0", "false", "no", "none")

# Files whose changes are never captured in a run's diff, whatever they contain (git pathspecs,
# matched from the repository's top at any depth, ignoring case). Untracked files are never read either.
SECRET_FILE_EXCLUDES = (
    ".env*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa*",
    "id_dsa*",
    "id_ecdsa*",
    "id_ed25519*",
    "*secret*",
    "*credential*",
    ".netrc",
    ".npmrc",
    ".pypirc",
)

# CI checks out a detached HEAD, or no repository at all: these give the branch and the commit.
_CI_BRANCH_VARS = ("GITHUB_HEAD_REF", "GITHUB_REF_NAME", "CI_COMMIT_REF_NAME", "BUILDKITE_BRANCH", "BRANCH_NAME")
_CI_COMMIT_VARS = ("GITHUB_SHA", "CI_COMMIT_SHA", "BUILDKITE_COMMIT", "GIT_COMMIT")

# A command-line option whose value is masked: `--api-key=x`, `--token x`, `PASSWORD=x`.
_SECRET_OPTION = re.compile(r"(key|token|secret|passw(or)?d|credential|auth)", re.IGNORECASE)
_MASK = "***"
# The user info of a URL anywhere in an argument: `postgres://user:pass@host` -> `postgres://***@host`.
# Up to the last `@` before the path, as in RFC 3986: a password may hold an `@`.
_URL_USER_INFO = re.compile(r"(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*://)[^/\s]+@")


@dataclass(frozen=True)
class CodeContext:
    """What a run records about its code and machine: each part is ``None`` when not captured."""

    git: dict[str, JsonValue] | None = None
    host_info: dict[str, JsonValue] | None = None

    def for_candidate(self, *, baseline: bool) -> CodeContext:
        """What one of ``optimize``'s candidate runs records: the uncommitted diff describes the
        baseline's code, so only the baseline keeps it (a candidate's change is its trial diff)."""
        return self if baseline else self.without_diff()

    def without_diff(self) -> CodeContext:
        """The same context without the uncommitted diff (``optimize`` keeps it on the baseline only)."""
        if self.git is None or "diff" not in self.git:
            return self
        git = {k: v for k, v in self.git.items() if k not in ("diff", "diff_truncated", "diff_omitted_files")}
        return CodeContext(git=git, host_info=self.host_info)


def _capture_turned_off() -> bool:
    return os.environ.get(CAPTURE_ENV, "").strip().lower() in _OFF_VALUES


def resolve_git_capture(git: GitCapture | None) -> GitCapture:
    """The argument wins, then ``MISTRAL_EVALUATIONS_CAPTURE=off``, then ``"commit"``."""
    if git is not None:
        if git not in get_args(GitCapture):
            msg = f"git must be one of 'off', 'commit' or 'diff', got {git!r}"
            raise ValueError(msg)
        return git
    if _capture_turned_off():
        return "off"
    return DEFAULT_GIT_CAPTURE


def resolve_host_info_capture(host_info: bool | None) -> bool:
    """The argument wins, then ``MISTRAL_EVALUATIONS_CAPTURE=off``, then on."""
    if host_info is not None:
        return host_info
    if _capture_turned_off():
        return False
    return DEFAULT_HOST_INFO_CAPTURE


def capture_code_context(
    *, git: GitCapture | None, host_info: bool | None, cwd: str | None = None, stacklevel: int = 2
) -> CodeContext:
    """Capture what ``git`` and ``host_info`` ask for (after the env var defaults).

    ``ValueError`` on an unknown ``git`` value; never raises otherwise. ``stacklevel`` points the
    diff truncation warning at the user's call: 1 is the line that calls this function."""
    git_mode = resolve_git_capture(git)
    return CodeContext(
        git=_capture_git(git_mode, cwd, stacklevel=stacklevel + 1),
        host_info=_capture_host_info() if resolve_host_info_capture(host_info) else None,
    )


def _capture_git(mode: GitCapture, cwd: str | None, *, stacklevel: int) -> dict[str, JsonValue] | None:
    if mode == "off":
        return None
    head = _git(["log", "-1", "--format=%H%x00%s%x00%cI%x00%an%x00%ae", "HEAD"], cwd)
    if head is None:
        return _ci_git_info()
    commit, message, commit_time, author_name, author_email = (head.split("\x00") + [""] * 5)[:5]
    # ``None`` when git status fails (lock, timeout): the tree state is unknown, not clean.
    status = _git(["status", "--porcelain=v1", "--untracked-files=no"], cwd, strip=False)
    changed_files = None if status is None else sum(1 for line in status.splitlines() if line)
    info: dict[str, JsonValue] = {
        keys.GIT_SOURCE: "repository",
        keys.GIT_COMMIT: commit,
        keys.GIT_BRANCH: _git(["symbolic-ref", "--short", "-q", "HEAD"], cwd) or _ci_value(_CI_BRANCH_VARS),
        keys.GIT_TAG: _git(["describe", "--tags", "--exact-match", "HEAD"], cwd),
        keys.GIT_DIRTY: None if changed_files is None else changed_files > 0,
        keys.GIT_CHANGED_FILES: changed_files,
        keys.GIT_REMOTE_URL: _strip_credentials(_git(["config", "--get", "remote.origin.url"], cwd)),
        keys.GIT_COMMIT_MESSAGE: message or None,
        keys.GIT_COMMIT_TIME: commit_time or None,
        keys.GIT_AUTHOR_NAME: author_name or None,
        keys.GIT_AUTHOR_EMAIL: author_email or None,
    }
    if mode == "diff" and changed_files:
        info.update(_uncommitted_diff(cwd, stacklevel=stacklevel + 1))
    return info


def _uncommitted_diff(cwd: str | None, *, stacklevel: int) -> dict[str, JsonValue]:
    """``git diff HEAD`` of tracked files, secret-named files left out, capped like a trial diff."""
    excludes = [f":(top,exclude,icase,glob)**/{pattern}" for pattern in SECRET_FILE_EXCLUDES]
    raw = _git(
        ["diff", "HEAD", "--no-color", "--no-ext-diff", "--no-renames", "--", ":(top)", *excludes], cwd, strip=False
    )
    if not raw:
        return {}
    prepared = prepare_diff(
        raw.replace("\x00", ""),
        subject="The uncommitted diff of this run",
        max_bytes=MAX_DIFF_BYTES,
        stacklevel=stacklevel + 1,
    )
    if prepared is None:
        return {}
    metadata: dict[str, JsonValue] = {}
    for name, value in prepared.metadata().items():
        metadata[name] = list(value) if isinstance(value, list) else value
    return metadata


def _ci_git_info() -> dict[str, JsonValue] | None:
    """No repository (a Docker image, an installed package): the commit CI says it built, if any."""
    commit = _ci_value(_CI_COMMIT_VARS)
    if commit is None:
        return None
    return {keys.GIT_SOURCE: "ci", keys.GIT_COMMIT: commit, keys.GIT_BRANCH: _ci_value(_CI_BRANCH_VARS)}


def _ci_value(names: Sequence[str]) -> str | None:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None


def _git(args: list[str], cwd: str | None, *, strip: bool = True) -> str | None:
    """``git <args>``'s output, or ``None`` when git is missing, fails or takes too long."""
    try:
        out = subprocess.run(
            ["git", "-c", "core.quotepath=off", *args],
            cwd=cwd,
            capture_output=True,
            timeout=_GIT_TIMEOUT_S,
            check=False,
            # Never prompt (credential helpers, pagers) or take locks in a headless evaluation.
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_PAGER": "cat", "GIT_OPTIONAL_LOCKS": "0"},
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    text = out.stdout.decode("utf-8", errors="replace")
    if not strip:
        return text
    return text.strip() or None


def _strip_credentials(url: str | None) -> str | None:
    """Drop the user info (name and password) of a URL remote; scp-style ``git@host:x`` is kept."""
    if not url:
        return None
    if "://" not in url:
        return url
    try:
        parts = urlsplit(url)
    except ValueError:  # malformed (e.g. an unclosed IPv6 bracket): drop it rather than fail the run
        return None
    host = parts.hostname or ""
    try:
        port = parts.port
    except ValueError:
        port = None
    netloc = f"{host}:{port}" if port else host
    return urlunsplit((parts.scheme, netloc, parts.path, "", ""))


def _capture_host_info() -> dict[str, JsonValue]:
    return {
        keys.HOST_INFO_HOSTNAME: _safe(socket.gethostname),
        keys.HOST_INFO_USER: _safe(getpass.getuser),
        keys.HOST_INFO_COMMAND: _masked_command(sys.argv),
    }


def _safe(read: Callable[[], object]) -> str | None:
    try:
        value = read()
    except Exception:
        return None
    return str(value) if value else None


def _masked_command(argv: Sequence[str]) -> str | None:
    """The command line, with the values of secret-looking options and the user info of URLs
    (``scheme://user:pass@host``) replaced by ``***``."""
    if not argv:
        return None
    masked: list[str] = []
    mask_next = False
    for arg in argv:
        if mask_next:
            # Even when it starts with a dash: a secret may, and over-masking a flag is harmless.
            masked.append(_MASK)
            mask_next = False
            continue
        mask_next = False
        name, sep, _value = arg.partition("=")
        if sep and _SECRET_OPTION.search(name):
            masked.append(f"{name}={_MASK}")
            continue
        if arg.startswith("-") and _SECRET_OPTION.search(arg):
            mask_next = True
        masked.append(_URL_USER_INFO.sub(rf"\g<scheme>{_MASK}@", arg))
    return shlex.join(masked)
