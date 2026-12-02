"""PTY session lifecycle (2026-07-15).

One session = one shell = one WebSocket. This module owns spawn / read / write /
resize / kill / reap and nothing else: no transport, no contract, no policy. The
handler in ``api/websocket/terminal.py`` owns those, so that the security gates
live at the boundary where a client actually appears rather than being buried
under an abstraction that could be called from somewhere else.

**Never orphan a shell.** A PTY child does not die when its socket does; it is
re-parented and keeps running, invisible, holding its cwd and any file handles
open until the machine reboots. Every exit path here therefore goes through
:meth:`TerminalSession.close`, and the handler wraps its loop in ``finally``.
This is the single most important property in the file — a leaked ``cmd.exe`` per
dropped WebSocket is a resource leak the user can neither see nor clean up.

**Two backends, one shape.** ``winpty.PtyProcess`` (Windows ConPTY, MIT) and
``ptyprocess.PtyProcess`` (POSIX) expose the same surface — ``spawn``, ``read``,
``write``, ``setwinsize``, ``isalive``, ``terminate``, ``kill`` — so the platform
split is one import and nothing else. Both are imported lazily: this module must
import cleanly on a machine that has neither, because the cross-platform CI smoke
list imports every ``sys.platform``-branching module on all three OSes (Coding
Rule 3), and a hard import would fail the matrix rather than the feature.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import sys
from typing import Any

log = logging.getLogger(__name__)

__all__ = [
    "MAX_CONCURRENT_SESSIONS",
    "TerminalSession",
    "TerminalSessionLimit",
    "TerminalUnavailable",
    "active_session_count",
    "default_shell",
]

_IS_WINDOWS = sys.platform == "win32"

# Hard ceiling on live shells. Each is a real OS process holding a PTY, and the
# dock can open panels without much ceremony — a bounded resource needs a bound.
# Chosen to be generous for a human (nobody drives eight shells at once) and
# still finite for a loop that opens sockets.
MAX_CONCURRENT_SESSIONS = 8

# Bytes read from the PTY per pump iteration. Large enough that `cat bigfile`
# doesn't spin, small enough that one read can't pin the loop.
_READ_CHUNK = 8192

_active: set[TerminalSession] = set()


class TerminalUnavailable(RuntimeError):
    """The platform PTY backend is missing or a shell could not be found."""


class TerminalSessionLimit(RuntimeError):
    """MAX_CONCURRENT_SESSIONS live sessions already exist."""


def active_session_count() -> int:
    """Live sessions right now — the number the cap is enforced against."""
    return len(_active)


def default_shell() -> list[str]:
    """The user's shell as an argv list.

    Honours ``$SHELL`` / ``%COMSPEC%`` because the user's own shell is the one
    they expect; falls back to a resolved absolute path rather than a bare name
    so the spawn does not depend on the child's PATH lookup. `shutil.which` is
    used rather than ``shell=True`` — the latter is a shell-injection surface and
    is banned in this codebase's cross-platform recipes.
    """
    if _IS_WINDOWS:
        comspec = os.environ.get("COMSPEC")
        if comspec and os.path.exists(comspec):
            return [comspec]
        found = shutil.which("cmd.exe") or shutil.which("cmd")
        if found:
            return [found]
        raise TerminalUnavailable("No shell found (COMSPEC unset and cmd.exe not on PATH)")
    shell = os.environ.get("SHELL")
    if shell and os.path.exists(shell):
        return [shell]
    for candidate in ("bash", "sh"):
        found = shutil.which(candidate)
        if found:
            return [found]
    raise TerminalUnavailable("No shell found ($SHELL unset and neither bash nor sh on PATH)")


def _spawn_backend(argv: list[str], cwd: str | None, rows: int, cols: int) -> Any:
    """Start the PTY child on whichever backend this platform has.

    Imported here, not at module scope: see the module docstring — this file must
    import on a machine with neither backend installed.
    """
    if _IS_WINDOWS:
        try:
            from winpty import PtyProcess  # type: ignore[import-not-found]
        except Exception as exc:  # pragma: no cover - depends on the install
            raise TerminalUnavailable(
                "pywinpty is not installed — the terminal needs it for ConPTY on Windows. "
                "Install it with: pip install pywinpty"
            ) from exc
    else:
        try:
            from ptyprocess import PtyProcess  # type: ignore[import-not-found]
        except Exception as exc:  # pragma: no cover - depends on the install
            raise TerminalUnavailable(
                "ptyprocess is not installed — the terminal needs it for a PTY on this platform. "
                "Install it with: pip install ptyprocess"
            ) from exc

    # `dimensions` is (rows, cols) on BOTH backends — the opposite order to the
    # (cols, rows) that xterm's fit addon reports. Getting this backwards makes
    # a terminal that wraps at the wrong column and looks like a rendering bug.
    return PtyProcess.spawn(argv, cwd=cwd, dimensions=(rows, cols))


class TerminalSession:
    """One shell behind a PTY.

    Not thread-safe and not meant to be: exactly one handler owns one session.
    """

    def __init__(self, *, cwd: str | None = None, rows: int = 24, cols: int = 80) -> None:
        if len(_active) >= MAX_CONCURRENT_SESSIONS:
            raise TerminalSessionLimit(
                f"Too many terminals open ({len(_active)}/{MAX_CONCURRENT_SESSIONS}). "
                f"Close one and try again."
            )
        self._argv = default_shell()
        self._proc: Any = _spawn_backend(self._argv, cwd, rows, cols)
        self._closed = False
        _active.add(self)
        log.info(
            "terminal session started: argv=%s cwd=%s (%d/%d live)",
            self._argv, cwd, len(_active), MAX_CONCURRENT_SESSIONS,
        )

    @property
    def shell(self) -> str:
        """The shell that was spawned — for the activity event and the UI."""
        return self._argv[0]

    def is_alive(self) -> bool:
        if self._closed:
            return False
        try:
            return bool(self._proc.isalive())
        except Exception:
            return False

    async def read(self) -> bytes:
        """One chunk of shell output, or b"" at EOF.

        The backends' `read` is BLOCKING, so it runs in a worker thread — on the
        event loop it would freeze every other request in this process for as
        long as the shell stayed quiet (see memory: sync-write-on-loop-wedge).
        """
        if self._closed:
            return b""
        try:
            data = await asyncio.to_thread(self._proc.read, _READ_CHUNK)
        except EOFError:
            return b""
        except Exception as exc:
            # A closed/killed PTY raises platform-specific errors, not one type.
            # They all mean the same thing here: nothing more is coming.
            log.debug("terminal read ended: %r", exc)
            return b""
        if isinstance(data, str):
            # winpty decodes to str; the wire protocol is text, and the handler
            # wants one type. Encode back rather than branch at every call site.
            return data.encode("utf-8", "replace")
        return data or b""

    async def write(self, data: str) -> None:
        """Send keystrokes to the shell."""
        if self._closed or not data:
            return
        try:
            await asyncio.to_thread(self._proc.write, data)
        except Exception as exc:
            log.debug("terminal write failed (shell likely gone): %r", exc)

    async def resize(self, rows: int, cols: int) -> None:
        """Tell the shell its new window size.

        Without this the child keeps its spawn-time dimensions and wraps at the
        wrong column the moment the dock card is resized — which reads as a
        rendering bug rather than a missing ioctl.
        """
        if self._closed:
            return
        rows = max(1, min(int(rows), 1000))
        cols = max(1, min(int(cols), 1000))
        try:
            await asyncio.to_thread(self._proc.setwinsize, rows, cols)
        except Exception as exc:
            log.debug("terminal resize failed: %r", exc)

    def close(self) -> None:
        """Kill the shell and reap it. Idempotent; never raises.

        Idempotent and non-raising on purpose: this is called from a ``finally``
        on the disconnect path, and a close that throws there would skip the
        bookkeeping below and leak the session slot as well as the process.
        """
        if self._closed:
            return
        self._closed = True
        _active.discard(self)
        try:
            if self._proc.isalive():
                # Ask, then insist. terminate() sends the polite signal; a shell
                # sitting in a raw-mode read may ignore it, and a shell that
                # survives its socket is exactly the orphan this file exists to
                # prevent — so force=True follows.
                self._proc.terminate(force=True)
        except Exception as exc:
            log.debug("terminal terminate failed: %r", exc)
        try:
            # Reap. Without this the child lingers as a zombie on POSIX, holding
            # a slot in the process table until this process itself exits.
            self._proc.wait()
        except Exception:
            pass
        log.info("terminal session closed (%d live)", len(_active))
