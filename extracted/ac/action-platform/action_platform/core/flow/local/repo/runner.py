"""How a git command runs: the injectable runner, and the base every command group builds on."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Any, Protocol

from action_platform.core.exception import GitTimeout, OutOfProcesses
from action_platform.core.flow.local.git import git_env
from action_platform.core.process import resolve, run_bounded

EXHAUSTED = ("cannot fork", "unable to create thread")
WAITS = (1.0, 3.0, 9.0)
REMOTE = frozenset({"clone", "fetch", "pull", "push", "ls-remote"})
REMOTE_TIMEOUT = 600.0
VALUED = frozenset(
    {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
)


class GitRunner(Protocol):
    """Runs one git command in a directory and answers the finished process without raising."""

    def __call__(
        self, args: list[str], cwd: Path | None = None
    ) -> subprocess.CompletedProcess: ...


def subprocess_git(
    args: list[str], cwd: Path | None = None, timeout: float | None = None
) -> subprocess.CompletedProcess:
    """Run git, again after each of `WAITS` while the machine has no process left for it; `OutOfProcesses` when it never had."""
    reason = ""

    for wait in (0.0, *WAITS):
        time.sleep(wait)

        try:
            result = _git(args, cwd, timeout)
        except BlockingIOError as e:
            reason = str(e)
            continue

        reason = _exhausted(result)

        if not reason:
            return result

    raise OutOfProcesses(args[0], reason)


def _exhausted(result: subprocess.CompletedProcess) -> str:
    """The line of a failed command that says it found no process or thread to run in; empty when none does."""
    if result.returncode == 0:
        return ""

    return next(
        (
            line.strip()
            for line in (result.stderr or "").splitlines()
            if any(mark in line for mark in EXHAUSTED)
        ),
        "",
    )


def subcommand(args: list[str]) -> str:
    """The git command of `args`, past the global options before it."""
    words = iter(args)

    for word in words:
        if word in VALUED:
            next(words, None)
        elif not word.startswith("-"):
            return word

    return ""


def remote_limit(args: list[str]) -> float | None:
    """The time limit of a command that talks to a remote; None for a local one."""
    return REMOTE_TIMEOUT if subcommand(args) in REMOTE else None


def _git(
    args: list[str], cwd: Path | None, timeout: float | None
) -> subprocess.CompletedProcess:
    limit = remote_limit(args) if timeout is None else timeout

    argv = resolve(["git", *args])
    options: dict[str, Any] = {
        "cwd": cwd,
        "encoding": "utf-8",
        "errors": "replace",
        "env": {**git_env(), "LC_ALL": "C"},
    }

    if limit is None:
        return subprocess.run(argv, capture_output=True, **options)

    try:
        return run_bounded(argv, limit, **options)
    except subprocess.TimeoutExpired as e:
        if timeout is not None:
            raise

        raise GitTimeout(subcommand(args), e.timeout) from e


def checked(
    result: subprocess.CompletedProcess, args: list[str]
) -> subprocess.CompletedProcess:
    if result.returncode != 0:
        raise subprocess.CalledProcessError(
            result.returncode, ["git", *args], result.stdout, result.stderr
        )

    return result


class GitCommands:
    """A directory and the runner that executes git in it."""

    path: Path
    runner: GitRunner

    def run(self, args: list[str]) -> str:
        return checked(self.attempt(args), args).stdout.strip()

    def attempt(self, args: list[str]) -> subprocess.CompletedProcess:
        """Run without raising; the caller reads returncode/stderr."""
        return self.runner(args, self.path)

    def lookup(
        self,
        args: list[str],
        codes: tuple[int, ...] = (),
        markers: tuple[str, ...] = (),
    ) -> str | None:
        """Stdout of a command whose failure can mean "not there": None when git exits with one of `codes` or says one of `markers`; any other failure raises."""
        result = self.attempt(args)

        if result.returncode == 0:
            return result.stdout.strip()

        if result.returncode in codes or any(m in result.stderr for m in markers):
            return None

        return checked(result, args).stdout.strip()
