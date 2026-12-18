"""start_on_own_thread: one blocking call on a daemon thread of its own, for the delivery service's loop. A call stuck
on a home that stopped answering (cluster smoke S6) holds only its thread: never a shared pool's, never the exit
(`asyncio.run` joins its default pool's threads), and at most MAX_OWN_THREADS are out at once."""

from __future__ import annotations

import asyncio
import contextlib
import threading
from collections.abc import Callable

#: Calls still running at most; past it a call is not started (its caller answers as for one past its time).
MAX_OWN_THREADS = 16
_slots = threading.BoundedSemaphore(MAX_OWN_THREADS)


def start_on_own_thread(function: Callable, *args, name: str) -> asyncio.Future | None:
    """`function(*args)` on a new daemon thread `name`: a future of the running loop with its value or exception;
    None when MAX_OWN_THREADS still run, or no thread would start."""
    if not _slots.acquire(blocking=False):
        return None
    loop = asyncio.get_running_loop()
    ended = loop.create_future()

    def send(set_end: Callable, value) -> None:
        with contextlib.suppress(RuntimeError):  # the loop closed first
            loop.call_soon_threadsafe(lambda: ended.done() or set_end(value))

    def run() -> None:
        try:
            value = function(*args)
        except BaseException as exc:  # noqa: BLE001 -- handed to the awaiting caller
            send(ended.set_exception, exc)
        else:
            send(ended.set_result, value)
        finally:
            _slots.release()

    try:
        threading.Thread(target=run, name=name, daemon=True).start()
    except RuntimeError:  # a thread limit, the interpreter exiting
        _slots.release()
        return None
    return ended


def read_late(future: asyncio.Future) -> None:
    """An answer nobody waits for: read, so it is never reported unread."""
    if not future.cancelled():
        future.exception()
