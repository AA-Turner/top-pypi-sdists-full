"""Which workflow activations are in flight, and one log line for each that takes `SLOW_ACTIVATION_SECONDS` or more.

Temporal fails a workflow task whose activation runs past 2 s (TMPRL1101, the deadlock detector) and reports only the
stack where the time ran out, which cannot tell an activation that worked from one that waited. The line can:

- `wall_ms` counts from the moment the activation is handed to its thread pool, when Temporal's 2 s start;
- `queued_ms` is the part of it before its thread started running it: a free thread, then the GIL;
- `cpu_ms` is the time the activation's own thread ran (`time.thread_time`);
- `waited_ms` (`wall_ms` minus `cpu_ms`) is the time it was not on a CPU: queued, waiting for the GIL or the
  container's CPU limit, or blocked (I/O, a sleep);
- `gc_ms` is the part of `cpu_ms` spent in garbage collections on that thread, with their count
  (`gc_young_collections`, `gc_full_collections`). A collection on another thread holds the GIL: it shows in
  `waited_ms`;
- `minor_faults` and `major_faults` are the page faults of that thread (Linux only, None elsewhere).

It names the activation's jobs and the commands it returned (their kinds only, never a payload), with the history's
length and size, so a slow replay shows as one.

The worker hands each activation to the workflow task executor it gives temporalio (`ActivationExecutor`), on the
event loop, right before temporalio starts the activation's 2 s deadline. An activation is in flight from that handoff
until its thread is done with it, whether it runs or still waits for a thread or the GIL.
"""

from __future__ import annotations

import gc
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from temporalio.bridge.proto.workflow_activation import WorkflowActivation
from temporalio.bridge.proto.workflow_completion import WorkflowActivationCompletion

from mistralai.workflows.core._logger import get_logger

try:
    import resource
except ImportError:  # Windows
    resource = None  # type: ignore[assignment]

logger = get_logger(__name__)

SLOW_ACTIVATION_SECONDS = 1.0
"""Half of Temporal's 2 s deadlock deadline: the tasks that come close to it, not only the ones that cross it."""

SLOW_COLLECTION_SECONDS = 0.5
"""A garbage collection this long holds the GIL for a quarter of the deadlock deadline: every workflow thread waits."""

_RUSAGE_THREAD: int | None = getattr(resource, "RUSAGE_THREAD", None) if resource is not None else None

_collection_clock = time.thread_time_ns
"""The thread's CPU time, as `cpu_ms`'s, so `gc_ms` is a part of `cpu_ms`. A wall clock would count in `gc_ms` the
time the thread was throttled or waited for the GIL, which `waited_ms` already holds."""


@dataclass(frozen=True)
class Activations:
    """What the workflow threads of this process are doing. All zero, and `observed` False, until the worker hands
    activations to an `ActivationExecutor`."""

    observed: bool
    running: int
    """Activations in flight now: handed off to their thread pool, and not done yet."""
    idle_seconds: float
    """Since the last activation ended (or since the first `ActivationExecutor` was made); 0 while one is in flight."""


_observed = [False]
_logs_slow = [False]
_in_flight: set[Future[Any]] = set()
_last_ended = [time.monotonic()]
_state_lock = threading.Lock()


def activations() -> Activations:
    """Counts the handed-off activations whose futures are not done, not a counter their threads decrement: Temporal's
    deadlock interruption raises inside the thread at any point, and could skip a decrement."""
    with _state_lock:
        done = {future for future in _in_flight if future.done()}
        if done:
            _in_flight.difference_update(done)
            _last_ended[0] = time.monotonic()
        running = len(_in_flight)
        idle = 0.0 if running else time.monotonic() - _last_ended[0]
        return Activations(observed=_observed[0], running=running, idle_seconds=idle)


def _ended(future: Future[Any]) -> None:
    with _state_lock:
        _in_flight.discard(future)
        _last_ended[0] = time.monotonic()


class ActivationExecutor(ThreadPoolExecutor):
    """temporalio's workflow task executor (`Worker(workflow_task_executor=...)`), that counts each activation in
    flight from its handoff and times it for the slow-activation line. temporalio submits on the event loop, so a
    coroutine on that loop that reads `activations()` and then runs without awaiting sees every activation whose
    deadline has started."""

    def __init__(self, max_workers: int) -> None:
        super().__init__(max_workers=max_workers, thread_name_prefix="temporal_workflow_")
        with _state_lock:
            if not _observed[0]:
                _last_ended[0] = time.monotonic()
            _observed[0] = True

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future[Any]:
        future = super().submit(_activate, fn, time.perf_counter(), *args, **kwargs)
        with _state_lock:
            _in_flight.add(future)
        future.add_done_callback(_ended)
        return future


class _Collections:
    __slots__ = ("full", "nanoseconds", "started", "young")

    def __init__(self) -> None:
        self.nanoseconds = 0
        self.young = 0
        self.full = 0
        self.started = -1


_collections_by_thread: dict[int, _Collections] = {}
"""The activations running now, by the id of their thread. A workflow thread runs one activation at a time, and the
dict's operations are atomic under the GIL, so it needs no lock."""


def _charge_collection(phase: str, info: dict[str, int]) -> None:
    """A `gc.callbacks` entry: charges a collection to the activation running on its thread, if any. Python calls it
    inside whatever code allocated, so it must never raise."""
    if not _collections_by_thread:
        return
    try:
        collections = _collections_by_thread.get(threading.get_ident())
        if collections is None:
            return
        if phase == "start":
            collections.started = _collection_clock()
            return
        if phase != "stop":
            return
        started, collections.started = collections.started, -1
        if info["generation"] == 2:
            collections.full += 1
        else:
            collections.young += 1
        if started >= 0:
            collections.nanoseconds += _collection_clock() - started
    except Exception:
        pass


def _thread_usage() -> Any:
    """This thread's resource usage, or None without a per-thread count (macOS, Windows) or if it can't be read."""
    if resource is None or _RUSAGE_THREAD is None:
        return None
    try:
        return resource.getrusage(_RUSAGE_THREAD)
    except Exception:
        return None


def observe_activations(*, log_slow: bool) -> None:
    """Charge garbage collections to the activations of `ActivationExecutor`s, and with `log_slow`, log those that take
    `SLOW_ACTIVATION_SECONDS` or more and the garbage collections that take `SLOW_COLLECTION_SECONDS` or more.
    Process-wide: a second call registers nothing again, and turns the lines on if it asks for them."""
    if log_slow:
        _logs_slow[0] = True
        if _time_collection not in gc.callbacks:
            gc.callbacks.append(_time_collection)
    if _charge_collection not in gc.callbacks:
        gc.callbacks.append(_charge_collection)


def _activate(fn: Callable[..., Any], handed_off: float, /, *args: Any, **kwargs: Any) -> Any:
    """Runs on the pool's thread: `fn` is temporalio's `_RunningWorkflow.activate`, bound to the workflow."""
    act = args[0] if args else None
    if not isinstance(act, WorkflowActivation):
        return fn(*args, **kwargs)
    started = time.perf_counter()
    cpu_started = time.thread_time()
    usage_started = _thread_usage()
    thread = threading.get_ident()
    collections = _collections_by_thread[thread] = _Collections()
    completion: WorkflowActivationCompletion | None = None
    try:
        completion = fn(*args, **kwargs)
        return completion
    finally:
        # First, so the collections of the code below (the log line's) aren't charged to the activation.
        _collections_by_thread.pop(thread, None)
        # Also when the deadlock detector interrupted it: no completion then.
        ended = time.perf_counter()
        if _logs_slow[0] and ended - handed_off >= SLOW_ACTIVATION_SECONDS:
            _log_slow_activation(
                getattr(fn, "__self__", None),
                act,
                completion,
                wall=ended - handed_off,
                queued=started - handed_off,
                cpu=time.thread_time() - cpu_started,
                collections=collections,
                usage_started=usage_started,
            )


def _log_slow_activation(
    running: Any,
    act: WorkflowActivation,
    completion: WorkflowActivationCompletion | None,
    *,
    wall: float,
    queued: float,
    cpu: float,
    collections: _Collections,
    usage_started: Any,
) -> None:
    """Never raises: it runs in a `finally` on temporalio's activation path, where an error would replace the
    activation's own result or its deadlock interruption."""
    try:
        minor_faults: int | None = None
        major_faults: int | None = None
        usage = _thread_usage() if usage_started is not None else None
        if usage is not None and usage_started is not None:
            minor_faults = usage.ru_minflt - usage_started.ru_minflt
            major_faults = usage.ru_majflt - usage_started.ru_majflt
        logger.warning(
            "Slow workflow activation",
            **slow_activation_fields(
                workflow_id=getattr(running, "workflow_id", None),
                workflow_type=_workflow_type(running),
                act=act,
                completion=completion,
                wall_seconds=wall,
                queued_seconds=queued,
                cpu_seconds=cpu,
                gc_seconds=collections.nanoseconds / 1e9,
                gc_young_collections=collections.young,
                gc_full_collections=collections.full,
                minor_faults=minor_faults,
                major_faults=major_faults,
            ),
        )
    except Exception:
        pass


def slow_activation_fields(
    *,
    workflow_id: str | None,
    workflow_type: str | None,
    act: WorkflowActivation,
    completion: WorkflowActivationCompletion | None,
    wall_seconds: float,
    queued_seconds: float,
    cpu_seconds: float,
    gc_seconds: float,
    gc_young_collections: int,
    gc_full_collections: int,
    minor_faults: int | None,
    major_faults: int | None,
) -> dict[str, object]:
    """Kinds, counts, sizes and times only, never a payload."""
    commands: list[str] = []
    outcome = "interrupted"  # The deadlock detector stopped it: no completion came back.
    if completion is not None:
        outcome = "failed" if completion.HasField("failed") else "completed"
        if completion.HasField("successful"):
            commands = [command.WhichOneof("variant") or "?" for command in completion.successful.commands]
    return {
        "workflow_id": workflow_id,
        "workflow_type": workflow_type,
        "run_id": act.run_id,
        "jobs": [job.WhichOneof("variant") or "?" for job in act.jobs],
        "commands": commands,
        "outcome": outcome,
        "replaying": act.is_replaying,
        "history_length": act.history_length,
        "history_size_bytes": act.history_size_bytes,
        "wall_ms": round(wall_seconds * 1000),
        "queued_ms": round(queued_seconds * 1000),
        "cpu_ms": round(cpu_seconds * 1000),
        "waited_ms": round(max(0.0, wall_seconds - cpu_seconds) * 1000),
        "gc_ms": round(gc_seconds * 1000),
        "gc_young_collections": gc_young_collections,
        "gc_full_collections": gc_full_collections,
        "minor_faults": minor_faults,
        "major_faults": major_faults,
    }


def _workflow_type(running: Any) -> str | None:
    try:
        return str(running.get_info().workflow_type)
    except Exception:
        return None


_collection_started: list[float] = []
"""When the running collection started: collections don't overlap (each holds the GIL), so one slot is enough."""


def _time_collection(phase: str, info: dict[str, int]) -> None:
    if phase == "start":
        _collection_started[:] = [time.perf_counter()]
        return
    if not _collection_started:
        return
    took = time.perf_counter() - _collection_started.pop()
    if took < SLOW_COLLECTION_SECONDS:
        return
    try:
        logger.warning(
            "Slow garbage collection",
            generation=info.get("generation"),
            collected=info.get("collected"),
            uncollectable=info.get("uncollectable"),
            duration_ms=round(took * 1000),
            thread=threading.current_thread().name,
        )
    except Exception:
        pass
