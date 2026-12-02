"""This terminal, wired to a command running on a terminal in a sandbox.

``flyte connect sandbox`` gives you a shell in the sandbox as if it ran in this
window: what you type goes to its stdin as it is typed (this terminal in raw
mode, so Ctrl-C, arrows and tab completion reach the shell, not this process),
what it prints is written here as it comes, and resizing the window resizes
its terminal. Ctrl-] detaches: the shell runs on in the sandbox, and the next
connect finds it again.

The file descriptors are arguments, not ``sys.stdin``/``sys.stdout``, so a test
drives the loop over a ``pty.openpty()`` pair exactly as a user's terminal would.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import signal
from typing import Any, Iterator, Optional, Tuple

#: Ctrl-]: what detaches, as telnet and ``docker attach`` have it. Typed in
#: raw mode it is this one byte.
DETACH_KEY = b"\x1d"

#: How long, after a detach, the keys typed before it may take to reach the
#: shell, before they are given up on.
FLUSH_SECONDS = 2.0


def terminal_size(fd: int) -> Tuple[int, int]:
    """``fd``'s terminal's (rows, columns); 24 by 80 for one that isn't a terminal."""
    try:
        size = os.get_terminal_size(fd)
        return max(size.lines, 1), max(size.columns, 1)
    except OSError:
        return 24, 80


@contextlib.contextmanager
def raw_mode(fd: int) -> Iterator[None]:
    """Puts terminal ``fd`` in raw mode for the block, and puts it back as it
    was however the block ends: every key is passed on as typed, with no echo
    and no signals of this terminal's own. Nothing for an ``fd`` that isn't a
    terminal."""
    if not os.isatty(fd):
        yield
        return
    import termios
    import tty

    saved = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        try:
            n = os.write(fd, view)
        except BlockingIOError:
            continue
        view = view[n:]


async def run_terminal(
    proc: Any,
    *,
    stdin_fd: int,
    stdout_fd: int,
    size_fd: Optional[int] = None,
    detach_key: bytes = DETACH_KEY,
) -> str:
    """Wires ``proc`` (a :class:`~flyteplugins.union.sandbox.Process` started
    on a terminal) to this terminal until it exits or is detached from:
    ``"exited"`` or ``"detached"``.

    Keys read from ``stdin_fd`` are written to its stdin in the order typed;
    its output is written to ``stdout_fd``; a change of ``size_fd``'s window
    size (SIGWINCH) resizes its terminal. ``detach_key`` read from
    ``stdin_fd``, the end of ``stdin_fd``, SIGHUP and SIGTERM all detach,
    after what was typed before them is sent: the command is never signalled
    here, so it runs on in the sandbox.
    """
    loop = asyncio.get_running_loop()
    size_fd = stdin_fd if size_fd is None else size_fd
    keys: asyncio.Queue[bytes] = asyncio.Queue()
    detached = asyncio.Event()
    signals: list[int] = []

    def readable() -> None:
        try:
            data = os.read(stdin_fd, 4096)
        except (BlockingIOError, InterruptedError):
            return
        except OSError:
            data = b""
        if not data:
            loop.remove_reader(stdin_fd)
            detached.set()
            return
        at = data.find(detach_key)
        if at >= 0:
            if at:
                keys.put_nowait(data[:at])
            loop.remove_reader(stdin_fd)
            detached.set()
            return
        keys.put_nowait(data)

    async def send() -> None:
        while True:
            data = await keys.get()
            try:
                await proc.stdin.write(data)
            except asyncio.CancelledError:
                raise
            except Exception:
                # Its input is closed (it is exiting): what it prints says
                # the rest, and its exit ends the loop.
                pass
            finally:
                keys.task_done()

    async def show() -> None:
        async for chunk in proc.stdout.chunks():
            _write_all(stdout_fd, chunk)

    def resized() -> None:
        rows, cols = terminal_size(size_fd)
        task = asyncio.ensure_future(proc.resize(rows, cols))
        task.add_done_callback(lambda t: t.cancelled() or t.exception())

    loop.add_reader(stdin_fd, readable)
    wanted = (("SIGWINCH", resized), ("SIGHUP", detached.set), ("SIGTERM", detached.set))
    for sig, handler in ((getattr(signal, name, None), handler) for name, handler in wanted):
        if sig is None:
            continue  # no such signal on this platform
        try:
            loop.add_signal_handler(sig, handler)
            signals.append(sig)
        except (NotImplementedError, RuntimeError, ValueError):
            pass  # not the main thread, or no such signal here: not followed
    sender = asyncio.ensure_future(send())
    output = asyncio.ensure_future(show())
    waiting = asyncio.ensure_future(detached.wait())
    try:
        await asyncio.wait({output, waiting}, return_when=asyncio.FIRST_COMPLETED)
        if output.done():
            output.result()  # a stream that failed raises here
            return "exited"
        # Detached: what was typed before it is sent, if it can be soon.
        with contextlib.suppress(asyncio.TimeoutError, Exception):
            await asyncio.wait_for(keys.join(), FLUSH_SECONDS)
        return "detached"
    finally:
        with contextlib.suppress(Exception):
            loop.remove_reader(stdin_fd)
        for sig in signals:
            with contextlib.suppress(Exception):
                loop.remove_signal_handler(sig)
        for task in (sender, output, waiting):
            task.cancel()
        await asyncio.gather(sender, output, waiting, return_exceptions=True)
