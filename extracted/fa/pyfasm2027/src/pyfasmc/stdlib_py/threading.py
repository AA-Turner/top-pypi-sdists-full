"""Pure-FASM compiled `threading` facade (single-threaded cooperative Lock/Thread)."""

from __future__ import annotations


class Lock:
    """Single-threaded lock facade matching `threading.Lock` API."""

    _locked: bool

    def __init__(self) -> None:
        self._locked = False

    def acquire(self, blocking: bool = True) -> bool:
        _b: bool = blocking
        if self._locked:
            return False
        self._locked = True
        return True

    def release(self) -> None:
        self._locked = False

    def locked(self) -> bool:
        return self._locked

    def __enter__(self) -> Lock:
        self.acquire()
        return self

    def __exit__(self) -> None:
        self.release()


class Thread:
    """Single-threaded `threading.Thread` lifecycle facade (no OS threads spawned)."""

    name: str
    daemon: bool
    _alive: bool

    def __init__(self, name: str = "Thread", daemon: bool = False) -> None:
        self.name = name
        self.daemon = daemon
        self._alive = False

    def start(self) -> None:
        self._alive = True
        self.run()
        self._alive = False

    def run(self) -> None:
        return

    def join(self, timeout: float = 0.0) -> None:
        _t: float = timeout
        self._alive = False

    def is_alive(self) -> bool:
        return self._alive


class RLock(Lock):
    """Single-threaded reentrant lock matching `threading.RLock` API."""

    _depth: int

    def __init__(self) -> None:
        super().__init__()
        self._depth = 0

    def acquire(self, blocking: bool = True) -> bool:
        _b: bool = blocking
        self._locked = True
        self._depth += 1
        return True

    def release(self) -> None:
        if self._depth > 0:
            self._depth -= 1
        if self._depth == 0:
            self._locked = False


class Event:
    """Single-threaded event flag matching `threading.Event` API."""

    _flag: bool

    def __init__(self) -> None:
        self._flag = False

    def set(self) -> None:
        self._flag = True

    def clear(self) -> None:
        self._flag = False

    def is_set(self) -> bool:
        return self._flag

    def wait(self, timeout: float = -1.0) -> bool:
        _t: float = timeout
        return self._flag


class Timer(Thread):
    """Single-threaded lifecycle facade matching `threading.Timer` API."""

    interval: float
    cancelled: bool

    def __init__(self, interval: float = 0.0) -> None:
        super().__init__("Timer", True)
        self.interval = interval
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True
        self._alive = False
