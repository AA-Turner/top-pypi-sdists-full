"""Run git against a remote from a background thread: no prompt, and no git left behind when this process ends."""

from __future__ import annotations

import atexit
import contextlib
import os
import signal
import subprocess
import threading
from collections.abc import Iterator

#: A process killed outright cannot stop its git: a remote that sends nothing then ends it within about this long.
_SILENCE_SECONDS = 15
_NO_PROMPT_AND_NO_HANG = (
    "credential.interactive=false", "http.lowSpeedLimit=1", f"http.lowSpeedTime={_SILENCE_SECONDS}",
)  # fmt: skip

_running: set[subprocess.Popen] = set()
_lock = threading.Lock()
_is_exit_registered = False


def run_remote_git(args: list[str], *, cwd: str, env: dict[str, str], stdin: bytes, timeout: float) -> bytes | None:
    """The command's output, or None when it failed. `subprocess.TimeoutExpired` past ``timeout``."""
    with open_remote_git(args, cwd=cwd, env=env) as process:
        out, _ = process.communicate(stdin, timeout=timeout)
        return out if process.returncode == 0 else None


@contextlib.contextmanager
def open_remote_git(args: list[str], *, cwd: str | None, env: dict[str, str]) -> Iterator[subprocess.Popen]:
    """git, stopped with its helpers when the block ends or this process does."""
    settings = [part for value in _NO_PROMPT_AND_NO_HANG for part in ("-c", value)]
    # A session of its own: no terminal a program could ask on, and its helpers (ssh, git-remote-https) end with it.
    process = subprocess.Popen(
        ["git", *settings, *args], cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, start_new_session=True,
    )  # fmt: skip
    _remember(process)
    try:
        yield process
    finally:
        if process.poll() is None:
            _stop(process)
            process.wait()
        with _lock:
            _running.discard(process)


def _remember(process: subprocess.Popen) -> None:
    global _is_exit_registered
    with _lock:
        _running.add(process)
        if not _is_exit_registered:
            atexit.register(_stop_all)
            _is_exit_registered = True


def _stop_all() -> None:
    for process in list(_running):
        _stop(process)


def _stop(process: subprocess.Popen) -> None:
    with contextlib.suppress(OSError):
        if hasattr(os, "killpg"):
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()


def _forget_in_child() -> None:
    """A forked child has no thread asking, and the parent's git is not its to stop."""
    global _lock
    _running.clear()
    _lock = threading.Lock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_forget_in_child)
