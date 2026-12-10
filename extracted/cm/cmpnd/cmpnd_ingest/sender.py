"""One sender thread per process, for every exporter in it.

The sender owns one OS thread, which runs one private asyncio event loop. Each
exporter (:class:`~cmpnd_ingest.exporter_http.BatchExporter`) is a lane: it keeps
its queues and its accounting, and the sender runs one task per lane that drains
the lane and sends its records with an async HTTP client. Posts go out
concurrently without a thread pool. A lane holds at most its
``max_export_workers`` posts in flight, every lane shares the process cap, and a
permit is held only for a request, so a lane that backs off delays no other.

The thread starts on the process's first recorded trace, never at import or at
configure. Everything here belongs to the process that built it (see
:mod:`cmpnd_ingest.process_local`): a forked child builds its own sender on its
first trace and never touches its parent's. When the thread cannot start, the
sender warns once with the cause, its lanes count what they shed as
``sender_unavailable``, and a later record tries again after a backoff.

The idea of a lane per key and a process-wide cap on posts comes from the wasm
worker's ``IngestLanes`` (``worker-wasm/src/ingest_lanes.rs``).
"""

from __future__ import annotations

import _queue
import asyncio
import atexit
import logging
import os
import sys
import threading
import time
import warnings
import weakref
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from . import network, process_local, queue_budget

if TYPE_CHECKING:
    from .exporter_http import BatchExporter

logger = logging.getLogger("cmpnd.exporter")

# Posts in flight across every lane of the process, after the OpenTelemetry
# Collector's exporter queue (num_consumers 10), as IngestLanes caps them.
PROCESS_POSTS = 10

# How long the exit flush may hold the interpreter, across every lane.
EXIT_FLUSH_SECONDS = 5.0

_FIRST_RETRY_SECONDS = 1.0
_LAST_RETRY_SECONDS = 60.0

# Threads that serialize and compress request bodies off the sender's loop. zlib
# releases the GIL while it compresses, so a large body costs the loop little and
# every other lane's sends go on. Four, as the thread pool each exporter used to own.
ENCODE_THREADS = min(4, os.cpu_count() or 1)


class SenderUnavailableWarning(UserWarning):
    """The background thread that sends traces could not start, so traces queue unsent."""


@dataclass(frozen=True)
class SenderHealth:
    """What :func:`health` reports about this process's sender."""

    pid: int
    running: bool
    start_failures: int
    last_start_error: str | None
    lanes: int
    queued: int
    exported: int
    dropped: int
    errored: int
    dropped_by_reason: dict[str, int] = field(default_factory=dict)
    queued_bytes: int = 0
    """Memory the lanes' queued records hold."""
    in_flight_bytes: int = 0
    """Memory the lanes' records hold while they are sent, retries included."""
    held_bytes: int = 0
    """What the process's queue budget holds: every unsent record of every lane, the
    ones on a lane no longer attached included."""
    queue_bytes_capacity: int = 0
    """The largest ``max_queue_bytes`` of the attached lanes, 0 with none."""


class Sender:
    """The process's sender: one thread, one event loop, one task per lane.

    The caller never waits for the thread. It starts the thread and returns, and the
    thread reports its own start: it publishes its loop, or records why it could not
    build one. The next caller that finds a failure warns once and backs off from the
    moment the thread failed.
    """

    def __init__(self) -> None:
        self.pid = os.getpid()
        self._lock = threading.Lock()
        self._lanes: weakref.WeakSet[BatchExporter] = weakref.WeakSet()
        # The lanes that hold records, queued or in flight, held strongly until a turn
        # finds them idle: a program that lets go of its exporter still gets its records
        # sent, and an idle lane nobody references goes.
        self._busy: set[BatchExporter] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread_ident: int | None = None
        # A thread was started and has not yet published its loop or its failure.
        self._starting = False
        self._permits: asyncio.Semaphore | None = None
        self.encoder = EncodePool(ENCODE_THREADS)
        self._start_failures = 0
        self._last_start_error: str | None = None
        self._next_start_at = 0.0
        self._warned = False
        # The warning for a failure the sender thread recorded, for the next caller to raise.
        self._unreported: str | None = None
        self._atexit_registered = False

    # -- the caller's side ---------------------------------------------------

    @property
    def running(self) -> bool:
        return self._loop is not None and self._loop.is_running()

    @property
    def serving(self) -> bool:
        """True once a thread is started and has not failed: its loop serves, or soon will."""
        return self._loop is not None or self._starting

    def attach(self, lane: BatchExporter) -> bool:
        """Serve ``lane`` from now on, starting the thread if none is serving. Never waits.

        True when a thread serves the lane or is starting to. False when the last start
        failed and its backoff has not passed, or this start failed at once.
        """
        # A lane attaching builds a client on the sender's thread, so its TLS context must
        # be current first, even while a thread serves. Nothing is prepared while a failed
        # start backs off: a failing import would cost every record the attempt again.
        backing_off = time.monotonic() < self._next_start_at
        prepared = _prepare_the_sender() if not backing_off else None
        with self._lock:
            if lane not in self._lanes:
                self._lanes.add(lane)
                # A new attachment, so a task an earlier one left waiting ends instead of
                # draining the lane beside this one.
                lane._serve_epoch += 1
                if self._loop is not None:
                    self._loop.call_soon_threadsafe(self._spawn, lane, lane._serve_epoch)
            if self.serving:
                return True
            unreported, self._unreported = self._unreported, None
            serving, failed_now = self._start_locked(prepared)
        for message in (unreported, failed_now):
            if message is not None:
                _warn_from_user_code(message)
        return serving

    def detach(self, lane: BatchExporter) -> None:
        with self._lock:
            self._busy.discard(lane)
            lane._held_by_sender = False
            if lane in self._lanes:
                self._lanes.discard(lane)
                lane._serve_epoch += 1

    def hold(self, lane: BatchExporter) -> None:
        """Keep ``lane`` alive while it holds records. Its enqueue calls this after its put."""
        with self._lock:
            self._busy.add(lane)
            lane._held_by_sender = True

    def release_if_idle(self, lane: BatchExporter) -> None:
        """Let go of ``lane`` once it holds no records, from its task after a turn.

        The flag clears before the check for records, and an enqueue reads the flag only
        after its put. An enqueue that still reads the flag set put its record before
        that check, which finds the record and sets the flag again. One that reads it
        clear calls :meth:`hold`, which waits for this lock.
        """
        with self._lock:
            lane._held_by_sender = False
            if lane._has_pending():
                lane._held_by_sender = True
                return
            self._busy.discard(lane)

    def wake(self, lane: BatchExporter) -> None:
        """Ask the lane's task to drain now, from any thread of this process."""
        loop = self._loop
        if loop is None:
            return
        try:
            loop.call_soon_threadsafe(lane._wake_task)
        except RuntimeError:  # the loop closed during interpreter shutdown
            pass

    def run(self, coro: Any, timeout: float | None) -> Any:
        """Run ``coro`` on the sender's loop and wait for it, from another thread."""
        loop = self._loop
        if loop is None:
            raise RuntimeError("the sender is not running")
        return asyncio.run_coroutine_threadsafe(coro, loop).result(timeout)

    # -- starting --------------------------------------------------------------

    def _start_locked(self, prepared: BaseException | None) -> tuple[bool, str | None]:
        """Start the thread unless the last failure's backoff runs. Returns whether it
        started, and the warning for a failure that happened here."""
        now = time.monotonic()
        if now < self._next_start_at or sys.is_finalizing():
            return False, None
        try:
            if prepared is not None:
                raise prepared
            self._starting = True
            self._thread_ident = _start_os_thread(self._main)
        except Exception as e:  # noqa: BLE001 — any failure to start is reported, never raised
            self._starting = False
            return False, self._failed_locked(e, now)
        # Registered with the first thread that starts, not when its loop runs: a
        # process that records once and returns reaches exit before the thread is up,
        # and a start that only succeeds on a retry needs the flush as much. The flush
        # waits for the loop under its own deadline.
        if not self._atexit_registered:
            self._atexit_registered = True
            _register_exit_flush(self.pid)
        return True, None

    def _failed_locked(self, error: BaseException, at: float) -> str | None:
        """Record a failed start at ``at``. Returns the warning to raise, the first time only."""
        self._start_failures += 1
        self._last_start_error = f"{type(error).__name__}: {error}"
        backoff = min(_LAST_RETRY_SECONDS, _FIRST_RETRY_SECONDS * 2 ** (self._start_failures - 1))
        self._next_start_at = at + backoff
        logger.debug("cmpnd's sender could not start: %s", self._last_start_error)
        if self._warned:
            return None
        self._warned = True
        return (
            f"cmpnd could not start its background thread to send traces ({self._last_start_error}). "
            "Traces queue in memory and are dropped once the queue fills; cmpnd tries again on a later trace."
        )

    # -- the sender thread -----------------------------------------------------

    def _main(self) -> None:
        try:
            loop = _new_event_loop()
            asyncio.set_event_loop(loop)
            permits = asyncio.Semaphore(PROCESS_POSTS)
        except BaseException as e:  # noqa: BLE001 — reported to the next caller, never raised here
            with self._lock:
                self._starting = False
                self._unreported = self._failed_locked(e, time.monotonic()) or self._unreported
            return
        with self._lock:
            self._permits = permits
            self._loop = loop
            self._starting = False
            self._start_failures = 0
            self._last_start_error = None
            self._spawn_registered(loop)
        try:
            loop.run_forever()
        finally:
            with self._lock:
                self._loop = None

    def _spawn_registered(self, loop: asyncio.AbstractEventLoop) -> None:
        """Serve every lane registered before the loop ran. A frame of its own, because
        a loop variable in ``_main`` would hold the last lane for as long as the loop
        runs, and the sender holds a lane only while it holds records."""
        for lane in list(self._lanes):
            loop.call_soon(self._spawn, lane, lane._serve_epoch)

    def _spawn(self, lane: BatchExporter, epoch: int) -> None:
        loop = self._loop
        if loop is None:
            return
        loop.create_task(_serve(self, weakref.ref(lane), epoch))

    @property
    def permits(self) -> asyncio.Semaphore:
        assert self._permits is not None
        return self._permits

    def lanes(self) -> list[BatchExporter]:
        with self._lock:
            return list(self._lanes)

    def health(self) -> SenderHealth:
        lanes = self.lanes()
        reasons: dict[str, int] = {}
        queued = exported = dropped = errored = queued_bytes = in_flight_bytes = capacity = 0
        for lane in lanes:
            lane_health = lane.health()
            queued += lane_health.queue_depth
            queued_bytes += lane_health.queued_bytes
            in_flight_bytes += lane_health.in_flight_bytes
            capacity = max(capacity, lane_health.queue_bytes_capacity)
            exported += lane_health.exported
            dropped += lane_health.dropped
            errored += lane_health.errored
            for reason, count in lane_health.dropped_by_reason.items():
                reasons[reason] = reasons.get(reason, 0) + count
        return SenderHealth(
            pid=self.pid,
            running=self.running,
            start_failures=self._start_failures,
            last_start_error=self._last_start_error,
            lanes=len(lanes),
            queued=queued,
            exported=exported,
            dropped=dropped,
            errored=errored,
            dropped_by_reason=reasons,
            queued_bytes=queued_bytes,
            in_flight_bytes=in_flight_bytes,
            held_bytes=queue_budget.current().held,
            queue_bytes_capacity=capacity,
        )


async def _sleep_until_due(ref: weakref.ref[BatchExporter], wake: asyncio.Event, interval: float) -> bool:
    """Wait for a wake, the flush interval, or a held start's deadline. False if the
    lane went away meanwhile.

    The task looks at the lane's held starts between waits rather than being woken
    for each, as a wake runs a turn and would send queued spans with every start.
    """
    deadline = time.monotonic() + interval
    while True:
        lane = ref()
        if lane is None:
            return False
        due_in = lane._next_start_check()
        has_held = bool(lane._held_starts)
        del lane
        if has_held and due_in <= 0:
            return True
        timeout = min(deadline - time.monotonic(), due_in)
        if timeout <= 0 and not has_held:
            return True
        try:
            await asyncio.wait_for(wake.wait(), max(0.0, timeout))
            return True
        except TimeoutError:
            if time.monotonic() >= deadline:
                return True


async def _serve(sender: Sender, ref: weakref.ref[BatchExporter], epoch: int) -> None:
    """One lane's task: drain on each wake or flush interval, until the lane goes away.

    It waits before its first turn as before every other, so a trace that finishes
    within the interval goes out in one request with its start, woken by the finished
    trace rather than the interval. A turn the moment
    the lane attached would send the start, the lane's first record, on its own.
    It holds the lane only through a weak reference between turns, so a lane nobody
    references any more ends its task rather than living on in it. The sender holds a
    lane strongly while it holds records (:meth:`Sender.hold`), so that happens only
    once the lane is idle. It also ends
    once the lane is detached or attached again (``epoch`` no longer the lane's), so
    a lane shut down and started again is never drained by two tasks.
    """
    first = True
    while True:
        lane = ref()
        if lane is None or lane._closed or lane._serve_epoch != epoch:
            return
        interval = max(0.01, float(lane._config.flush_interval_seconds))
        # A flush asked for before this task existed, as one is while the thread
        # starts, had no task to wake. Nor had a wake for a settled record or a full
        # batch: Sender.wake drops one that comes before the loop runs, and the lane
        # sends no other until a turn clears _wake_sent. The first turn serves both at once.
        turn_now = first and (lane._flush_requested_gen > lane._flush_completed_gen or lane._wake_sent)
        first = False
        try:
            wake: asyncio.Event | None = lane._task_wake()
        except Exception as e:  # noqa: BLE001 — building the lane's client failed; report it and try again
            lane._client_unavailable(e)
            wake = None
        del lane
        if wake is None:
            await asyncio.sleep(interval)
            continue
        if not turn_now and not await _sleep_until_due(ref, wake, interval):
            return
        wake.clear()
        lane = ref()
        if lane is None or lane._closed or lane._serve_epoch != epoch:
            return
        try:
            await lane._turn(sender.permits, epoch, sender.encoder.run)
        except Exception as e:  # noqa: BLE001 — a lane's failure must not end its task
            lane._note_loop_error(e)
        sender.release_if_idle(lane)
        del lane


class EncodePool:
    """A few real OS threads that run encoding jobs for the sender's loop.

    Started on the first job, through the original thread start like the sender's own
    thread. The jobs queue in a ``_queue.SimpleQueue``, which neither gevent nor
    eventlet patches, so a worker blocks on a real lock. At most two jobs per thread
    wait at once; a lane past that waits on the loop, holding nothing. When no thread
    can start, a job runs on the loop instead.
    """

    def __init__(self, size: int) -> None:
        self.size = max(1, size)
        self._jobs: _queue.SimpleQueue[tuple[asyncio.AbstractEventLoop, asyncio.Future[Any], Any, tuple[Any, ...]]]
        self._jobs = _queue.SimpleQueue()
        self._started = 0
        # The bound on waiting jobs, on the loop that last ran one. An asyncio semaphore
        # belongs to one loop, and a sender whose thread starts again runs a new one.
        self._waiting: tuple[asyncio.AbstractEventLoop, asyncio.Semaphore] | None = None
        # The workers' thread idents, for a test that checks what they import.
        self.idents: list[int] = []

    async def run(self, job: Any, *args: Any) -> Any:
        """``job(*args)`` on a worker thread, awaited on the calling loop."""
        if not self._start_workers():
            return job(*args)
        loop = asyncio.get_running_loop()
        if self._waiting is None or self._waiting[0] is not loop:
            self._waiting = (loop, asyncio.Semaphore(2 * self.size))
        async with self._waiting[1]:
            future = loop.create_future()
            self._jobs.put((loop, future, job, args))
            return await future

    def _start_workers(self) -> bool:
        """Start the workers not yet running. Only the sender's loop calls it, so it needs no lock."""
        while self._started < self.size:
            try:
                _start_os_thread(self._work)
            except Exception as e:  # noqa: BLE001 — fewer workers, or the loop encodes
                logger.debug("cmpnd could not start an encoding thread: %s", e)
                break
            self._started += 1
        return self._started > 0

    def _work(self) -> None:
        get_ident = _original("_thread", "get_ident") or threading.get_ident
        self.idents.append(get_ident())
        while True:
            self._run_one(*self._jobs.get())

    @staticmethod
    def _run_one(loop: asyncio.AbstractEventLoop, future: asyncio.Future[Any], job: Any, args: tuple[Any, ...]) -> None:
        """Run one job and hand back its result. A frame of its own, so an idle worker
        holds no finished job's records or body while it waits for the next."""
        try:
            result, error = job(*args), None
        except BaseException as e:  # noqa: BLE001 — handed to the awaiting task
            result, error = None, e
        try:
            loop.call_soon_threadsafe(_settle, future, result, error)
        except RuntimeError:  # the loop closed while the job ran
            pass


# What the sender's first sends would otherwise import on its own thread: httpx
# imports its connection pool, and the pool its I/O backend, on first use.
_SENDER_IMPORTS = (
    "httpcore",
    "h11",
    "sniffio",
    "anyio",
    "anyio._backends._asyncio",
    "httpcore._backends.anyio",
    "httpcore._backends.auto",
)


_prepared = False


def _prepare_the_sender() -> BaseException | None:
    """Ready the sender for a lane. Returns the failure, if any.

    Imports what the sender needs once per process tree. Checks the TLS context every
    time, because a context built once can go stale: a gevent worker patches ``ssl``
    after its master built it, and new settings need a new one. A current context
    costs a comparison. Runs on the caller's thread before it takes the sender's lock,
    so a caller that imports never holds up another that records.
    """
    global _prepared
    try:
        if _prepared:
            network.ssl_context(network.settings())
            return None
        _import_what_the_sender_needs()
    except Exception as e:  # noqa: BLE001 — reported as a failed start
        return e
    _prepared = True
    return None


def _ours(filename: str) -> bool:
    """True for a file of cmpnd's own packages, which a warning should point past."""
    return any(filename.startswith(folder) for folder in _our_folders())


def _our_folders() -> tuple[str, ...]:
    folders = [os.path.dirname(__file__) + os.sep]
    sdk = sys.modules.get("cmpnd")
    sdk_file = getattr(sdk, "__file__", None)
    if sdk_file:
        folders.append(os.path.dirname(sdk_file) + os.sep)
    return tuple(folders)


def _warn_from_user_code(message: str) -> None:
    """Raise a SenderUnavailableWarning that points at the first caller outside cmpnd.

    Never raises: a warnings filter set to "error" must not fail the caller's record.
    """
    level = 1
    frame = sys._getframe(0)
    while frame is not None and _ours(frame.f_code.co_filename):
        frame = frame.f_back
        level += 1
    try:
        warnings.warn(message, SenderUnavailableWarning, stacklevel=level)
    except Exception:  # noqa: BLE001 — logged instead
        logger.warning("%s", message)


def _import_what_the_sender_needs() -> None:
    """Import, on the caller's thread, every module the sender thread would import later.

    A thread that is importing a module holds that module's import lock. A process
    that forks at that moment, as a preloading server forks its workers, leaves
    the lock held for ever in the child, whose own first send then waits on it.
    So the sender thread must import nothing. The caller is the main thread
    of a server that forks from it, which cannot be importing at the fork. It
    imports what a client imports and builds the TLS context every client shares, so
    the sender thread never holds OpenSSL's locks loading certificates when the
    process forks either. The user agent and the client-floor
    check read the installed versions, which imports the package-metadata readers,
    and the check keeps its answer, so the sender's first response reads none.
    """
    import importlib

    from . import client_floor, user_agent

    network.prepare_clients()
    user_agent.user_agent()
    client_floor._installed_version()
    for name in _SENDER_IMPORTS:
        try:
            importlib.import_module(name)
        except ImportError:  # a newer httpx stack laid out differently; it imports on demand
            pass


def _new_event_loop() -> asyncio.AbstractEventLoop:
    """The sender's loop: it resolves host names on an OS thread of its own.

    asyncio resolves names on its default thread pool, which the interpreter shuts
    down before ``atexit`` handlers run, so the exit flush could not open a new
    connection by name. Under gevent or eventlet that pool's threads are greenlets
    of a hub nothing in the sender's thread runs, and a patched ``select`` would park
    the sender there too, so a patched process also gets a selector built on the
    original ``select``.
    """
    selector_class = _unpatched_selector_class()
    return _SenderLoop(selector_class() if selector_class is not None else None)


class _SenderLoop(asyncio.SelectorEventLoop):
    """A selector loop that resolves names with the original ``getaddrinfo`` on an OS thread."""

    def __del__(self) -> None:
        # A constructor that failed at its self-pipe, as with no file descriptor free,
        # leaves a loop with no _ssock, and asyncio's destructor would print an
        # AttributeError for each start attempt. Such a loop holds nothing to close.
        if not hasattr(self, "_ssock"):
            return
        super().__del__()

    async def getaddrinfo(
        self, host: Any, port: Any, *, family: int = 0, type: int = 0, proto: int = 0, flags: int = 0
    ) -> Any:
        import socket

        resolve = _original("socket", "getaddrinfo") or socket.getaddrinfo
        future = self.create_future()

        def answer(result: Any, error: BaseException | None) -> None:
            try:
                self.call_soon_threadsafe(_settle, future, result, error)
            except RuntimeError:  # the loop closed while the lookup ran
                pass

        def work() -> None:
            try:
                result = resolve(host, port, family, type, proto, flags)
            except BaseException as e:  # noqa: BLE001 — handed to the awaiting task
                answer(None, e)
            else:
                answer(result, None)

        _start_os_thread(work)
        return await future


def _settle(future: asyncio.Future[Any], result: Any, error: BaseException | None) -> None:
    if future.done():
        return
    if error is not None:
        future.set_exception(error)
    else:
        future.set_result(result)


def _unpatched_selector_class() -> Any:
    """``selectors.DefaultSelector`` over the original ``select``, or None when nothing patched it.

    eventlet hands out unpatched copies of a module. gevent keeps the original
    functions but not a module, and the stdlib selector classes call ``select``
    through their module's global, so this runs a private copy of ``selectors``
    whose ``import select`` finds the originals.
    """
    eventlet_patcher = sys.modules.get("eventlet.patcher")
    if eventlet_patcher is not None and eventlet_patcher.is_monkey_patched("select"):
        return eventlet_patcher.original("selectors").DefaultSelector
    gevent_monkey = sys.modules.get("gevent.monkey")
    if gevent_monkey is None or not (
        gevent_monkey.is_module_patched("select") or gevent_monkey.is_module_patched("selectors")
    ):
        return None
    import builtins
    import importlib.util
    import select
    import types

    originals = types.ModuleType("select")
    originals.__dict__.update(vars(select))
    for name in ("select", "poll", "epoll", "kqueue", "kevent", "devpoll"):
        try:
            setattr(originals, name, gevent_monkey.get_original("select", name))
        except AttributeError:  # this platform has no such call
            pass
    spec = importlib.util.find_spec("selectors")
    if spec is None or spec.origin is None:
        return None
    with open(spec.origin, encoding="utf-8") as handle:
        source = handle.read()
    real_import = builtins.__import__

    def import_original_select(name: str, *args: Any, **kwargs: Any) -> Any:
        return originals if name == "select" else real_import(name, *args, **kwargs)

    namespace: dict[str, Any] = {
        "__name__": "cmpnd_ingest._selectors",
        "__builtins__": {**vars(builtins), "__import__": import_original_select},
    }
    exec(compile(source, spec.origin, "exec"), namespace)  # noqa: S102 — the stdlib's own source
    return namespace["DefaultSelector"]


def _start_os_thread(target: Any) -> int:
    """Start a real OS thread, through the original ``_thread`` when gevent or eventlet patched it."""
    start = _original("_thread", "start_new_thread")
    if start is None:
        import _thread

        start = _thread.start_new_thread
    return start(target, ())


def _original(module: str, name: str) -> Any:
    """``module.name`` as it was before gevent or eventlet patched it, or None if neither did.

    gevent names a patched module as it is imported (``_thread``); eventlet names
    some without the underscore (``thread``).
    """
    gevent_monkey = sys.modules.get("gevent.monkey")
    if gevent_monkey is not None and gevent_monkey.is_module_patched(module):
        return gevent_monkey.get_original(module, name)
    eventlet_patcher = sys.modules.get("eventlet.patcher")
    if eventlet_patcher is not None and eventlet_patcher.is_monkey_patched(module.lstrip("_")):
        return getattr(eventlet_patcher.original(module), name)
    return None


# -- the process's sender ------------------------------------------------------

_sender: Sender | None = None


def current() -> Sender:
    """This process's sender, built on first use. A forked child builds its own."""
    global _sender
    found = _sender
    if found is not None and found.pid == os.getpid():
        return found
    with process_local.lock("sender"):
        found = _sender
        if found is not None and found.pid == os.getpid():
            return found
        process_local.keep(found)
        _sender = Sender()
        return _sender


def existing() -> Sender | None:
    """This process's sender if it built one, without building it."""
    found = _sender
    return found if found is not None and found.pid == os.getpid() else None


def flush(timeout: float = EXIT_FLUSH_SECONDS) -> bool:
    """Send everything every lane of this process has queued, within one deadline.

    True when the server accepted every record every lane held, in time. Call it before a serverless handler
    returns, because the platform may freeze the process right after.
    """
    sender = existing()
    if sender is None:
        return True
    deadline = time.monotonic() + timeout
    # Every lane is asked first, so they drain side by side and a slow lane does not
    # spend the deadline the others need.
    requests = [(lane, lane._request_flush()) for lane in sender.lanes()]
    drained = True
    for lane, target in requests:
        if target is None or not lane._await_flush(target, deadline):
            drained = False
    return drained


def health() -> SenderHealth:
    """This process's sender: whether it runs, why it last failed to start, and its lanes' counts."""
    found = existing()
    if found is None:
        return SenderHealth(
            pid=os.getpid(),
            running=False,
            start_failures=0,
            last_start_error=None,
            lanes=0,
            queued=0,
            exported=0,
            dropped=0,
            errored=0,
            held_bytes=queue_budget.current().held,
        )
    return found.health()


def threads_available() -> bool:
    return network.can_start_threads()


def _register_exit_flush(pid: int) -> None:
    """Run the exit flush from both of the interpreter's exit hooks.

    ``atexit`` handlers run when the main interpreter exits. A ``multiprocessing``
    child before Python 3.13 never runs them: it leaves through ``os._exit`` right
    after ``threading._shutdown``, which runs only the threading module's own exit
    hooks. Those also run first at a normal exit, so a normal exit flushes from the
    threading hook and the ``atexit`` one finds nothing left to send.
    """
    try:
        threading._register_atexit(_flush_at_exit, pid, False)  # pyright: ignore[reportAttributeAccessIssue]
    except Exception:  # noqa: BLE001 — threading is already shutting down, or has no such hook
        pass
    atexit.register(_flush_at_exit, pid, True)


# The seconds the exit flushes have spent so far, and the process that spent them.
_exit_spent: tuple[int, float] | None = None


def _flush_at_exit(pid: int, atexit_hook: bool = True) -> None:
    """The exit flush. A forked child inherits the parent's registration, which is not its own.

    Both exit hooks call it, and they share ``EXIT_FLUSH_SECONDS`` of flushing: each
    waits at most for what the flushes before it did not spend. Time between the two
    is not counted. threading's hook runs before the interpreter joins non-daemon
    threads, and the ``atexit`` one after they finish, so a thread that records past
    the first flush still gets the rest of the budget. The second finds every lane
    empty and returns at once otherwise.

    Once the deadline is spent, the last hook to run has each lane say what it still
    holds: queued records, which are never sent, and batches still sending. The
    sender keeps sending while the interpreter joins non-daemon threads, so the
    threading hook leaves that report to the ``atexit`` one, unless no ``atexit``
    hook will run (``_atexit_hooks_skipped``). Each lane then logs its drop summary,
    which logs at most once per window while the process runs, so the drops since
    its last line are reported. A lane with nothing new to report logs nothing, so
    the second hook repeats no line.
    """
    if pid != os.getpid():
        return
    sender = existing()
    if sender is None:
        return
    if any(lane._has_pending() for lane in sender.lanes()):
        _spend_exit_flush(pid)
    out_of_time = _exit_spent is not None and _exit_spent[0] == pid and _exit_spent[1] >= EXIT_FLUSH_SECONDS
    last_hook = atexit_hook or _atexit_hooks_skipped()
    for lane in sender.lanes():
        try:
            if out_of_time and last_hook:
                lane.report_unsent_at_exit(EXIT_FLUSH_SECONDS)
            lane.log_drop_summary()
            lane._log_recoveries()
        except Exception:  # noqa: BLE001 — best effort at exit
            pass


def _atexit_hooks_skipped() -> bool:
    """Whether this process exits without running ``atexit`` hooks, as a
    ``multiprocessing`` child before Python 3.13 does (``_register_exit_flush``)."""
    multiprocessing = sys.modules.get("multiprocessing")
    in_child = multiprocessing is not None and multiprocessing.parent_process() is not None
    return in_child and sys.version_info < (3, 13)


def _spend_exit_flush(pid: int) -> None:
    """Flush for what is left of ``EXIT_FLUSH_SECONDS``, and count the time spent."""
    global _exit_spent
    spent = _exit_spent[1] if _exit_spent is not None and _exit_spent[0] == pid else 0.0
    remaining = EXIT_FLUSH_SECONDS - spent
    if remaining <= 0:
        return
    started = time.monotonic()
    try:
        flush(remaining)
    except Exception:  # noqa: BLE001 — best effort at exit
        pass
    finally:
        _exit_spent = (pid, spent + time.monotonic() - started)
