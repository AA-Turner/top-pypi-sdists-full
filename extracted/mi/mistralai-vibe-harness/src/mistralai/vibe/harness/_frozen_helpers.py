"""Early stdlib-only dispatcher for helper subprocesses spawned by frozen hosts."""

import json
import os
import sys
from collections.abc import Sequence
from typing import NoReturn

_PROCESS_SERVER_MARKER = "--mistral-harness-process-server"
_POSIX_PTY_BOOTSTRAP_MARKER = "--mistral-harness-posix-pty-bootstrap"
_POSIX_PIPES_BOOTSTRAP_MARKER = "--mistral-harness-posix-pipes-bootstrap"
_POSIX_PTY_EXEC_MARKER = "--mistral-harness-posix-pty-exec"
_POSIX_PIPES_EXEC_MARKER = "--mistral-harness-posix-pipes-exec"


def _reset_signal_state(env_overrides: Sequence[str] = ()) -> None:
    # A Python parent leaves SIGPIPE and SIGXFSZ ignored and its signal mask
    # inherited, and the exec'd program keeps both. The bootstrap interpreter can
    # also add or coerce locale variables at startup (LC_CTYPE on Linux,
    # __CF_USER_TEXT_ENCODING on macOS), and starts with loader variables
    # (LD_LIBRARY_PATH, DYLD_*) the child may not get; env_overrides carries
    # each one's wanted value (NAME=VALUE) or its absence (NAME), so the exec'd
    # program gets exactly the environment the caller asked for.
    import signal

    if hasattr(signal, "pthread_sigmask"):
        signal.pthread_sigmask(signal.SIG_SETMASK, [])
    for name in ("SIGPIPE", "SIGXFSZ"):
        if sig := getattr(signal, name, None):
            signal.signal(sig, signal.SIG_DFL)
    for entry in env_overrides:
        name, sep, value = entry.partition("=")
        if sep:
            os.environ[name] = value
        else:
            os.environ.pop(name, None)


def _run_pty_child_bootstrap(argv: Sequence[str]) -> int:
    if os.name == "nt" or len(argv) < 2:
        return 2
    shell, command, *env_overrides = argv
    _exec_on_terminal(shell, [shell, "-c", command], env_overrides)


def _run_pipes_child_bootstrap(argv: Sequence[str]) -> int:
    if os.name == "nt" or len(argv) < 2:
        return 2
    shell, command, *env_overrides = argv
    _reset_signal_state(env_overrides)
    os.execve(shell, [shell, "-c", command], os.environ)


def _run_pty_child_exec(argv: Sequence[str]) -> int:
    if os.name == "nt" or len(argv) < 2:
        return 2
    program, program_argv, *env_overrides = argv
    _exec_on_terminal(program, json.loads(program_argv), env_overrides)


def _run_pipes_child_exec(argv: Sequence[str]) -> int:
    if os.name == "nt" or len(argv) < 2:
        return 2
    program, program_argv, *env_overrides = argv
    _reset_signal_state(env_overrides)
    os.execve(program, json.loads(program_argv), os.environ)


def _exec_on_terminal(program: str, argv: list[str], env_overrides: Sequence[str]) -> NoReturn:
    import fcntl
    import signal
    import termios

    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    _reset_signal_state(env_overrides)
    os.execve(program, argv, os.environ)


def dispatch_frozen_helper(argv: Sequence[str] | None = None) -> int | None:
    """Dispatch a harness helper subprocess from ``argv``, or return ``None`` for the host."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return None
    if args[0] == _POSIX_PTY_BOOTSTRAP_MARKER:
        return _run_pty_child_bootstrap(args[1:])
    if args[0] == _POSIX_PIPES_BOOTSTRAP_MARKER:
        return _run_pipes_child_bootstrap(args[1:])
    if args[0] == _POSIX_PTY_EXEC_MARKER:
        return _run_pty_child_exec(args[1:])
    if args[0] == _POSIX_PIPES_EXEC_MARKER:
        return _run_pipes_child_exec(args[1:])
    if args[0] == _PROCESS_SERVER_MARKER:
        from .sandbox_helpers.processes import server

        return server.main(args)
    return None
