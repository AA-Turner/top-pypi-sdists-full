"""A service's `service.log` written by a thread of its own: a log line never waits on the file (G1f, audit 12-13).

The log is in the home. On a frozen NFS home an append waits for the server (the client asks the file's size
first), and the machine service's loop waited 92 s on one line and was stopped for it."""

from __future__ import annotations

import os
import queue
import threading
import time

#: Text waiting for the file, at most: past it a write is dropped and counted, said once the file takes text again.
MAX_QUEUED_CHARS = 2 * 1024 * 1024
#: What one queued write costs beyond its text (the queue entry): many tiny writes are bounded too.
ENTRY_CHARS = 64
#: At exit, the wait for queued text to reach the file, at most (a frozen home never holds an exit).
EXIT_DRAIN_S = 2.0


class LogWriter:
    """A text stream (`sys.stderr`, `sys.stdout`) whose `write` queues and returns at once; one daemon thread
    writes to `fd` in order. A forked child writes `fd` itself (no thread there). Light on purpose (the service's
    RSS budget): a C queue the thread blocks on, one lock for the room, a line written as it came."""

    def __init__(self, fd: int, max_chars: int = MAX_QUEUED_CHARS) -> None:
        self.fd = fd
        self.max_chars = max_chars
        self.encoding = "utf-8"
        self.errors = "backslashreplace"
        self._pid = os.getpid()
        self._queue: queue.SimpleQueue = queue.SimpleQueue()
        self._lock = threading.Lock()
        self._queued_chars = 0
        self._dropped = 0
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="log-writer", daemon=True)
        self._thread.start()

    def write(self, text: str) -> int:
        if not isinstance(text, str):  # as a text stream does: a bytes write never reaches (and ends) the thread
            raise TypeError(f"write() argument must be str, not {type(text).__name__}")
        if not text:
            return 0
        if os.getpid() != self._pid or self._thread is None:
            self._write_now(text)
            return len(text)
        cost = len(text) + ENTRY_CHARS
        with self._lock:
            if self._queued_chars + cost > self.max_chars:
                self._dropped += 1
                return len(text)
            self._queued_chars += cost
        self._queue.put(text)
        return len(text)

    def flush(self) -> None:
        """Never waits: the thread writes as soon as it can (`drain` waits, at exit)."""

    def drain(self, timeout: float) -> bool:
        """Wait until every line queued so far is in the file, `timeout` s at most: did it get there?"""
        if self._thread is None or not self._thread.is_alive():
            return self._queue.empty()
        reached = threading.Event()
        self._queue.put(reached)  # set by the thread once it got past every line before it
        return reached.wait(timeout)

    @property
    def closed(self) -> bool:
        return False

    def fileno(self) -> int:
        return self.fd

    def isatty(self) -> bool:
        return False

    def writable(self) -> bool:
        return True

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if isinstance(item, threading.Event):  # a drain got here: what had no room is said before it ends
                self._say_dropped()
                item.set()
                continue
            with self._lock:
                self._queued_chars -= len(item) + ENTRY_CHARS
            self._write_now(item)
            if self._queue.empty():  # caught up: what had no room is said once
                self._say_dropped()

    def _say_dropped(self) -> None:
        with self._lock:
            dropped, self._dropped = self._dropped, 0
        if dropped:
            stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            self._write_now(f"[{stamp}] probe-service[{os.getpid()}]: {dropped} log write(s) dropped: the log "
                            f"file took nothing for a while (a frozen home?)\n")

    def _write_now(self, text: str) -> None:
        data = text.encode(self.encoding, self.errors)
        try:
            while data:
                data = data[os.write(self.fd, data):]
        except OSError:
            pass  # as before: a log line the file refuses is lost, never raised into its caller


_writer: LogWriter | None = None


def start_log_writer(fd: int = 2) -> LogWriter:
    """Make this process's `sys.stdout` and `sys.stderr` one `LogWriter` on `fd` (a service, once its log is fd 1
    and 2). `faulthandler` and children still write `fd` directly."""
    import sys  # noqa: PLC0415

    global _writer
    _writer = LogWriter(fd)
    _writer.start()
    sys.stdout = sys.stderr = _writer
    return _writer


def drain_log(timeout: float = EXIT_DRAIN_S) -> bool:
    """Before an exit that skips Python's own (`os._exit`): what was logged reaches the file, `timeout` s at most."""
    return True if _writer is None else _writer.drain(timeout)
