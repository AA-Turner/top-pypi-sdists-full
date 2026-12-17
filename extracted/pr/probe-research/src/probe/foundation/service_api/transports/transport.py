"""The one interface every way of reaching the Probe service implements: `Transport.connect(timeout) -> Channel`, `Channel.call`.

Two transports (service-only plan Q1 = A): the socket, and the drop folder for a fenced caller whose
sandbox refuses the socket. `transports.connect` picks one once (`transports.py`).
"""

from __future__ import annotations

import contextlib
from contextvars import ContextVar
import errno
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator, Sequence

from ..service_api import AnswerTimeout

#: `socket()` or `connect()` failing with one of these means a sandbox refused the socket.
FENCED_ERRNOS = frozenset({errno.EPERM, errno.EACCES})
#: What a fenced caller is told when its call needs its terminal (fds): the drop folder carries none.
INTERACTIVE_NEEDS_TERMINAL = "interactive commands need an unfenced terminal"


#: When (monotonic) this thread's wait for the service's answer ends however much progress the answer shows (progress
#: events, a growing body file restart only the silence's wait): its caller's deadline (`set_answer_deadline`), or None.
_answer_deadline: ContextVar[float | None] = ContextVar("probe_service_answer_deadline", default=None)


class DeadlinePassed(AnswerTimeout):
    """The caller's deadline (`set_answer_deadline`) passed before the answer came: never a silent service."""


@contextlib.contextmanager
def set_answer_deadline(deadline: float | None) -> Iterator[None]:
    """Every wait for an answer in this block (this thread) ends by `deadline` (monotonic), whatever its progress."""
    token = _answer_deadline.set(deadline)
    try:
        yield
    finally:
        _answer_deadline.reset(token)


def get_answer_deadline() -> float | None:
    """`set_answer_deadline`'s deadline in force here, or None."""
    return _answer_deadline.get()


@contextlib.contextmanager
def hold_by_deadline(lock) -> Iterator[bool]:
    """Hold `lock`, waiting for it at most until `set_answer_deadline`'s deadline (with none, as long as it takes):
    True once held, False when the deadline came first (it is not held then)."""
    deadline = _answer_deadline.get()
    is_held = lock.acquire(timeout=-1 if deadline is None else max(0.0, deadline - time.monotonic()))
    try:
        yield is_held
    finally:
        if is_held:
            lock.release()


class FencedError(PermissionError):
    """The socket is closed to this process (a sandbox refused it): the drop folder reaches the service."""


class FdsUnsupportedError(Exception):
    """A call passed file descriptors over a transport that carries none (the drop folder)."""


class Channel(ABC):
    """One conversation with the service: `call` sends a request and returns its result."""

    #: The service's `service.hello` answer, once one came ({} before).
    hello: dict

    @abstractmethod
    def call(self, method: str, parameters: dict | None = None, fds: Sequence[int] = ()) -> dict:
        """The method's result; `ServiceError` for an error answer, OSError when none came."""

    @abstractmethod
    def close(self) -> None: ...

    def __enter__(self) -> Channel:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class Transport(ABC):
    """A way to reach this machine's service."""

    @abstractmethod
    def connect(self, timeout: float, *, client: str, client_version: str) -> Channel:
        """A channel, or OSError (`FencedError` when a sandbox refused it)."""
