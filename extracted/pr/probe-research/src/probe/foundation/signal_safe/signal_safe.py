"""A signal handler runs on the main thread, between any two steps of what it interrupted. These keep a lock out of its
way: work moved to a thread no handler can interrupt, and marks and events changed in one C call. Stdlib only."""

from __future__ import annotations

import _imp
import _thread
import contextlib
import contextvars
import functools
import heapq
import logging
from queue import Empty, SimpleQueue
import sys
import threading
import time
from typing import Any, Callable, Generic, TypeVar

_Answer = TypeVar("_Answer")
_Value = TypeVar("_Value")

#: How long a caller a handler ends (Ctrl-C, `sys.exit`) waits for the section still running, so what it does next
#: finds that section done.
SETTLE_SECONDS = 1.0


#: What moved work may import, beside the standard library. A script being imported is not among them.
_IMPORTED_BY_WORK = frozenset({"probe", "httpx", "httpcore", "h11", "anyio", "certifi", "idna"})


class _Caller:
    """The thread that waits for moved work: it says what the work posts, until None (the work ended)."""

    __slots__ = ("posts", "is_waiting")

    def __init__(self) -> None:
        self.posts: SimpleQueue = SimpleQueue()
        self.is_waiting = True

    def say_until_over(self) -> None:
        while (say := self.posts.get()) is not None:
            say()
        self.is_waiting = False
        self.say_rest()

    def say_rest(self) -> None:
        """What a thread that outlives the work posted as the wait ended: said here, or by that thread, once."""
        while True:
            try:
                say = self.posts.get_nowait()
            except Empty:
                return
            if say is not None:
                say()

    def leave(self) -> None:
        """Gone at the end of the work, or after SETTLE_SECONDS; what is posted later is said where it happens."""
        self.is_waiting = False
        until = time.monotonic() + SETTLE_SECONDS
        with contextlib.suppress(Empty):
            while self.posts.get(timeout=max(0.0, until - time.monotonic())) is not None:
                pass


#: Who waits for the moved work this context runs: a pool's thread that carries the context finds it too.
_caller: contextvars.ContextVar[_Caller | None] = contextvars.ContextVar("probe_signal_safe_caller", default=None)


def run_uninterrupted(work: Callable[[], _Answer]) -> _Answer:
    """``work()``, where no signal handler can come in: on a thread of its own when called on the main thread, else
    right here. For work that holds a file lock, or a lock another thread takes: a handler that logs then waits for
    that thread, which goes on, and never for the frame it interrupted, which cannot. ``work`` must not need a lock
    its caller holds; what it warns, logs or prints, its caller says for it (`post_to_caller`)."""
    if threading.get_ident() != threading.main_thread().ident or _is_library_lock_held():
        return work()
    outcome: list[tuple[Any, BaseException | None]] = []
    context, caller = contextvars.copy_context(), _Caller()
    context.run(_caller.set, caller)

    def run() -> None:
        try:
            outcome.append((context.run(work), None))
        except BaseException as exc:  # noqa: BLE001 -- handed to the caller
            outcome.append((None, exc))
        finally:
            caller.posts.put(None)

    try:
        # Not `threading.Thread`: starting one takes a lock of `threading`'s that a handler may have interrupted.
        _thread.start_new_thread(run, ())
    except RuntimeError:  # the interpreter is exiting, or a thread limit
        return work()
    try:
        caller.say_until_over()
    except BaseException:
        caller.leave()
        raise
    answer, error = outcome.pop()
    if error is not None:
        raise error
    return answer


def _is_library_lock_held() -> bool:
    """Did a handler interrupt this thread inside `logging`'s or `threading`'s own lock, or an import moved work may
    need too? Another thread would wait for that for good; this one goes on."""
    for lock in (getattr(logging, "_lock", None), getattr(threading, "_active_limbo_lock", None)):
        is_owned = getattr(lock, "_is_owned", None)
        if is_owned is not None and is_owned():
            return True
    frame = sys._getframe(1)
    while frame is not None:
        code = frame.f_code
        if code.co_filename == "<frozen importlib._bootstrap>":
            if _imp.lock_held():  # looking for a module, whichever it is: every import waits
                return True
            if code.co_name == "_find_and_load":
                package = str(frame.f_locals.get("name")).partition(".")[0]
                if package in _IMPORTED_BY_WORK or package in sys.stdlib_module_names:
                    return True
        frame = frame.f_back
    return False


def post_to_caller(say: Callable[[], object]) -> bool:
    """In work `run_uninterrupted` moved: its caller, waiting for it, calls ``say`` now, and gets what it raises (a
    signal handler's exception may come out of it). Else False: say it here. A
    handler that interrupted a `print` or a `logging` call holds that stream's or handler's lock on the main thread, so
    a line written from any other thread would wait for it for good."""
    caller = _caller.get()
    if caller is None or not caller.is_waiting:
        return False
    caller.posts.put(say)
    if not caller.is_waiting:  # it left as we posted, and may not have looked again
        caller.say_rest()
    return True


def get_caller_setup() -> Callable[[], object]:
    """A thread pool's ``initializer``: its threads, started without this context, post to the same caller."""
    return functools.partial(_caller.set, _caller.get())


class _HandleOnCaller:
    """A logger's `handle`, its filters and handlers, on the thread that waits for the work that logged."""

    def __init__(self, handle: Callable[[logging.LogRecord], None]) -> None:
        self.handle = handle

    def __call__(self, record: logging.LogRecord) -> None:
        if not post_to_caller(functools.partial(self.handle, record)):
            self.handle(record)


def log_on_caller(*names: str) -> None:
    """The loggers ``names`` pass on what moved work logs on the thread that waits for it: a filter or handler of the
    user's may take any lock."""
    for logger in map(logging.getLogger, names):
        if not isinstance(logger.handle, _HandleOnCaller):
            logger.handle = _HandleOnCaller(logger.handle)  # type: ignore[method-assign]


def keep_handlers_out(function: Callable[..., _Answer]) -> Callable[..., _Answer]:
    """``function``, each call of it by `run_uninterrupted`."""

    @functools.wraps(function)
    def call(*args: Any, **kwargs: Any) -> _Answer:
        return run_uninterrupted(functools.partial(function, *args, **kwargs))

    return call


class HighMark(Generic[_Value]):
    """The highest value so far, with no lock: one C call raises it, so what a thread or a signal handler raised it to
    in between is never lost nor put back."""

    __slots__ = ("_top",)

    def __init__(self, start: _Value) -> None:
        self._top = [start]

    def get(self) -> _Value:
        return self._top[0]

    def raise_to(self, value: _Value) -> _Value:
        """At least ``value`` from here on. Returns the mark it replaced, or ``value`` when that is no higher."""
        return heapq.heappushpop(self._top, value)

    def take_next(self, get_next: Callable[[_Value], _Value]) -> _Value:
        """Move it to ``get_next(mark)``, which is higher, and return that: a value no other call gets. When another
        call moved it meanwhile, this one goes past that one and may leave a value unused."""
        while True:
            seen = self._top[0]
            value = get_next(seen)
            if heapq.heappushpop(self._top, value) == seen:  # it was still what we saw, and is ours now
                return value


class Tally:
    """A sum with no lock to add to it: one C call per count, folded now and then so it stays short."""

    __slots__ = ("_counts", "_folding")
    _FOLD_AT = 1000

    def __init__(self) -> None:
        self._counts = [0]
        self._folding = threading.Lock()

    def get(self) -> int:
        return sum(self._counts)

    def add(self, count: int) -> None:
        self._counts.append(count)
        if len(self._counts) > self._FOLD_AT and self._folding.acquire(blocking=False):  # else another is folding
            try:
                size = len(self._counts)  # asked here: only a fold makes the list shorter
                self._counts[:size] = [sum(self._counts[:size])]  # what is added meanwhile sits past `size`
            finally:
                self._folding.release()


try:
    threading.Lock().release()
except RuntimeError as released:
    #: What Python says of a lock released twice.
    _RELEASED_ALREADY = str(released)


class _Gate:
    """One wait for an event: shut until the event is set, then open for good. The gate after it, once cleared, is one
    whoever clears first puts there."""

    __slots__ = ("is_open", "latch", "after")

    def __init__(self) -> None:
        self.is_open = False
        self.latch = threading.Lock()  # a hand-over, never a shared lock: held until it opens
        self.latch.acquire()
        self.after: dict[str, _Gate] = {}

    def open(self) -> None:
        self.is_open = True
        try:
            self.latch.release()
        except RuntimeError as exc:
            if str(exc) != _RELEASED_ALREADY:  # else open already; this one a signal handler raised here
                raise


class SignalSafeEvent:
    """`threading.Event` for an event the main thread sets: `set` and `clear` wait for nothing, so a handler that comes
    in between, or a thread, never waits on them. `clear` puts a new gate after the open one: a waiter of that one still
    wakes, and a `set` that came in the middle counts as before the clear."""

    __slots__ = ("_gate",)

    def __init__(self) -> None:
        self._gate = _Gate()  # one near the last: a slow `clear` may put an earlier one back

    def _get_last_gate(self) -> _Gate:
        gate = self._gate
        while (after := gate.after.get("gate")) is not None:
            gate = after
        return gate

    def is_set(self) -> bool:
        return self._get_last_gate().is_open

    def set(self) -> None:
        self._get_last_gate().open()

    def clear(self) -> None:
        gate = self._get_last_gate()
        if gate.is_open:
            gate.open()  # a `set` an exception cut short woke nobody
            self._gate = gate.after.setdefault("gate", _Gate())

    def wait(self, timeout: float | None = None) -> bool:
        """Until it is set, at most ``timeout`` seconds; whether it is. It stays set."""
        gate = self._get_last_gate()
        if not gate.is_open and gate.latch.acquire(timeout=-1 if timeout is None else max(0.0, timeout)):
            gate.open()  # for the next waiter
        return gate.is_open
