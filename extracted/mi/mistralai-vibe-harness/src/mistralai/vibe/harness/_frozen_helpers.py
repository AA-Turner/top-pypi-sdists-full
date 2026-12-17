"""Early stdlib-only dispatcher for helper subprocesses spawned by frozen hosts."""

import os
import sys
from collections.abc import Sequence

_PROCESS_SERVER_MARKER = "--mistral-harness-process-server"
_POSIX_PTY_BOOTSTRAP_MARKER = "--mistral-harness-posix-pty-bootstrap"


def _run_pty_child_bootstrap(argv: Sequence[str]) -> int:
    if os.name == "nt" or len(argv) != 2:
        return 2
    import fcntl
    import signal
    import termios

    shell, command = argv
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    os.execve(shell, [shell, "-c", command], os.environ)


def dispatch_frozen_helper(argv: Sequence[str] | None = None) -> int | None:
    """Dispatch a harness helper subprocess from ``argv``, or return ``None`` for the host."""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return None
    if args[0] == _POSIX_PTY_BOOTSTRAP_MARKER:
        return _run_pty_child_bootstrap(args[1:])
    if args[0] == _PROCESS_SERVER_MARKER:
        from .sandbox_helpers.processes import server

        return server.main(args)
    return None
