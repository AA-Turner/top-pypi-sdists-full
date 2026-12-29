"""A workflow activation of 1 s or more logs one line that says whether its thread ran or waited: a TMPRL1101 stack
alone cannot say where the 2 s went."""

from __future__ import annotations

import asyncio
import contextlib
import gc
import resource
import sys
import threading
import time
import uuid
from collections.abc import AsyncIterator, Iterator, MutableMapping
from datetime import timedelta
from typing import Any

import pytest
from structlog.testing import capture_logs
from temporalio import workflow
from temporalio.bridge.proto.workflow_activation import WorkflowActivation
from temporalio.bridge.proto.workflow_completion import WorkflowActivationCompletion
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import UnsandboxedWorkflowRunner, Worker

from mistralai.workflows.core.worker_health import slow_activations

SLOW = 0.3
"""The tests' threshold, so a slow activation takes a fraction of a second, well under the 2 s deadlock deadline."""


@workflow.defn(sandboxed=False)
class Busy:
    """Its first activation runs on its own thread for `seconds`, as a long reopen or continue-as-new does."""

    @workflow.run
    async def run(self, seconds: float) -> None:
        until = time.thread_time() + seconds
        while time.thread_time() < until:
            pass


@workflow.defn(sandboxed=False)
class Waiting:
    """Its first activation takes `seconds` without running, as a thread starved by the GIL does."""

    @workflow.run
    async def run(self, seconds: float) -> None:
        time.sleep(seconds)


@workflow.defn(sandboxed=False)
class Quick:
    @workflow.run
    async def run(self, seconds: float) -> None:
        return None


def _run_on_this_thread(seconds: float) -> None:
    until = time.thread_time() + seconds
    while time.thread_time() < until:
        pass


@workflow.defn(sandboxed=False)
class CollectingYoung:
    """Its first activation fills the young generation, collects it on its own thread, then runs for `seconds`."""

    @workflow.run
    async def run(self, seconds: float) -> None:
        young = [[i] for i in range(300_000)]  # With automatic collections off, all of them stay in generation 0.
        gc.collect(0)
        del young
        _run_on_this_thread(seconds)


@workflow.defn(sandboxed=False)
class CollectingElsewhere:
    """Its first activation waits while another thread runs young and full collections, as the GC schedule's full
    collection on the event loop's thread does, then runs for `seconds`."""

    @workflow.run
    async def run(self, seconds: float) -> None:
        def collect() -> None:
            young = [[i] for i in range(100_000)]
            for _ in range(20):
                gc.collect(0)
            gc.collect(2)
            del young

        other = threading.Thread(target=collect)
        other.start()
        other.join()
        _run_on_this_thread(seconds)


@workflow.defn(sandboxed=False)
class Touching:
    """Its first activation writes to 64 MB of fresh memory, a page fault for each page, then runs for `seconds`."""

    @workflow.run
    async def run(self, seconds: float) -> None:
        memory = bytearray(64 * 1024 * 1024)
        memory[::4096] = b"\x01" * (len(memory) // 4096)
        del memory
        _run_on_this_thread(seconds)


@pytest.fixture
async def env() -> AsyncIterator[WorkflowEnvironment]:
    async with await WorkflowEnvironment.start_time_skipping(
        test_server_startup_timeout=timedelta(seconds=60)
    ) as environment:
        yield environment


@pytest.fixture(autouse=True)
def logging_slow_activations(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    # Restored after each test: the GC callbacks are process-wide. The interpreter calls its own `gc.callbacks` list,
    # so the fixture takes its callbacks out of it after.
    monkeypatch.setattr(slow_activations, "SLOW_ACTIVATION_SECONDS", SLOW)
    monkeypatch.setattr(slow_activations, "_logs_slow", [False])
    callbacks = (slow_activations._charge_collection, slow_activations._time_collection)
    registered = [callback for callback in callbacks if callback in gc.callbacks]
    slow_activations.observe_activations(log_slow=True)
    yield
    for callback in callbacks:
        if callback not in registered and callback in gc.callbacks:
            gc.callbacks.remove(callback)


@pytest.fixture
def only_explicit_collections() -> Iterator[None]:
    """Python's automatic collections off: they would land on any thread at any time, so only the collections a test
    runs itself happen."""
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if was_enabled:
            gc.enable()


@contextlib.asynccontextmanager
async def worker(env: WorkflowEnvironment, queue: str, workflow_class: type) -> AsyncIterator[None]:
    """A real worker that hands its activations to an `ActivationExecutor`, as the SDK's does with either setting on."""
    executor = slow_activations.ActivationExecutor(max_workers=4)
    try:
        async with Worker(
            env.client,
            task_queue=queue,
            workflows=[workflow_class],
            workflow_runner=UnsandboxedWorkflowRunner(),
            workflow_task_executor=executor,
        ):
            yield
    finally:
        executor.shutdown(wait=False)


async def run(env: WorkflowEnvironment, workflow_class: type, seconds: float) -> list[MutableMapping[str, Any]]:
    """Run one workflow on a real worker, and the slow-activation lines of the workflow task attempt that completed it.
    On a loaded machine an activation can outlast temporalio's 2 s deadlock deadline: the server then retries the
    workflow task, each attempt logs its own line, and each retry's history is longer."""
    queue = f"slow-{uuid.uuid4()}"
    with capture_logs() as logs:
        async with worker(env, queue, workflow_class):
            await env.client.execute_workflow(
                workflow_class.run,  # type: ignore[attr-defined]
                seconds,
                id=f"slow-{uuid.uuid4()}",
                task_queue=queue,
            )
    lines = [log for log in logs if log["event"] == "Slow workflow activation"]
    last_attempt = max((line["history_length"] for line in lines), default=0)
    return [line for line in lines if line["history_length"] == last_attempt]


async def test_a_slow_activation_that_ran_says_so(env: WorkflowEnvironment) -> None:
    """
    *Prepare*: A workflow whose first activation runs on its thread for 0.5 s.
    *Do*: Run it on a real worker.
    *Assert*: One line: its jobs and commands by kind, and a CPU time close to its wall time.
    """
    # Do
    (line,) = await run(env, Busy, 0.5)

    # Assert
    assert line["workflow_type"] == "Busy"
    assert line["jobs"] == ["initialize_workflow"]
    assert line["commands"] == ["complete_workflow_execution"]
    assert line["outcome"] == "completed"
    assert line["replaying"] is False
    assert line["cpu_ms"] >= 450
    assert line["waited_ms"] < line["wall_ms"] / 2
    assert {"run_id", "workflow_id", "history_length", "history_size_bytes"} <= line.keys()


async def test_a_slow_activation_that_waited_says_so(env: WorkflowEnvironment) -> None:
    """
    *Prepare*: A workflow whose first activation takes 0.5 s without running.
    *Do*: Run it on a real worker.
    *Assert*: One line, whose time is waited, not CPU.
    """
    # Do
    (line,) = await run(env, Waiting, 0.5)

    # Assert
    assert line["workflow_type"] == "Waiting"
    assert line["cpu_ms"] < 100
    assert line["waited_ms"] >= 450
    assert line["queued_ms"] < line["waited_ms"]


async def test_a_quick_activation_logs_nothing(env: WorkflowEnvironment) -> None:
    assert await run(env, Quick, 0) == []


async def test_without_the_lines_activations_are_still_counted(
    env: WorkflowEnvironment, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    *Prepare*: The lines off, as the GC schedule alone asks.
    *Do*: Run a workflow whose activation is slow.
    *Assert*: No line, and the activation was counted.
    """
    monkeypatch.setattr(slow_activations, "_logs_slow", [False])
    # As if an executor already existed: the process's first one restarts the idle clock, after `started`.
    monkeypatch.setattr(slow_activations, "_observed", [True])
    started = time.monotonic()

    assert await run(env, Busy, 0.4) == []
    assert slow_activations.activations().idle_seconds < time.monotonic() - started


def test_logging_twice_registers_once() -> None:
    slow_activations.observe_activations(log_slow=True)

    assert gc.callbacks.count(slow_activations._charge_collection) == 1


def test_the_line_never_carries_a_payload() -> None:
    """The fields are kinds, counts and times: no field holds a job's or a command's content."""
    act = WorkflowActivation(run_id="run-1", is_replaying=True, history_length=7, history_size_bytes=4096)
    signal = act.jobs.add().signal_workflow
    signal.signal_name = "secret-signal"
    signal.input.add().data = b"user text"
    completion = WorkflowActivationCompletion(run_id="run-1")
    completion.successful.commands.add().continue_as_new_workflow_execution.arguments.add().data = b"carried state"

    fields = slow_activations.slow_activation_fields(
        workflow_id="wf",
        workflow_type="T",
        act=act,
        completion=completion,
        wall_seconds=1.5,
        queued_seconds=0.125,
        cpu_seconds=0.25,
        gc_seconds=0.0404,
        gc_young_collections=12,
        gc_full_collections=0,
        minor_faults=3000,
        major_faults=1,
    )

    assert fields == {
        "workflow_id": "wf",
        "workflow_type": "T",
        "run_id": "run-1",
        "jobs": ["signal_workflow"],
        "commands": ["continue_as_new_workflow_execution"],
        "outcome": "completed",
        "replaying": True,
        "history_length": 7,
        "history_size_bytes": 4096,
        "wall_ms": 1500,
        "queued_ms": 125,
        "cpu_ms": 250,
        "waited_ms": 1250,
        "gc_ms": 40,
        "gc_young_collections": 12,
        "gc_full_collections": 0,
        "minor_faults": 3000,
        "major_faults": 1,
    }
    assert "secret" not in repr(fields) and "user text" not in repr(fields)


def test_a_slow_garbage_collection_logs_one_line(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    *Prepare*: The slow-collection threshold at 0, so any collection counts.
    *Do*: Run a full collection.
    *Assert*: One line, with its generation and duration; installing twice registers one callback.
    """
    # Prepare
    monkeypatch.setattr(slow_activations, "SLOW_COLLECTION_SECONDS", 0.0)
    # The interpreter calls its own `gc.callbacks` list, so the test adds to it, and takes its callback out after.
    was_registered = slow_activations._time_collection in gc.callbacks
    slow_activations.observe_activations(log_slow=True)
    slow_activations.observe_activations(log_slow=True)
    try:
        # Do
        with capture_logs() as logs:
            gc.collect(2)

        # Assert
        (line,) = [log for log in logs if log["event"] == "Slow garbage collection"]
        assert line["generation"] == 2
        assert line["duration_ms"] >= 0
        assert gc.callbacks.count(slow_activations._time_collection) == 1
    finally:
        if not was_registered:
            gc.callbacks.remove(slow_activations._time_collection)


async def test_the_activations_in_flight_are_counted(env: WorkflowEnvironment) -> None:
    """
    *Prepare*: A worker running a workflow whose first activation runs 0.6 s on its thread.
    *Do*: Look at the snapshot while it runs, and once it ended.
    *Assert*: One activation in flight while it runs; none after, and the time since it ended grows: what the GC
        schedule (`gc_schedule`) reads before it runs a full collection.
    """
    # Prepare
    queue = f"count-{uuid.uuid4()}"
    seen_running: list[int] = []
    async with worker(env, queue, Busy):
        handle = await env.client.start_workflow(Busy.run, 0.6, id=f"count-{uuid.uuid4()}", task_queue=queue)

        # Do
        while not seen_running:
            if (now := slow_activations.activations()).running:
                seen_running.append(now.running)
            await asyncio.sleep(0.01)
        await handle.result()
    # Once the worker stopped: right after the workflow completes, temporalio evicts it from its cache with one more
    # activation on the same executor, which can still be in flight when `handle.result()` returns.
    after = slow_activations.activations()
    await asyncio.sleep(0.05)
    later = slow_activations.activations()

    # Assert
    assert after.observed
    assert seen_running == [1]
    assert after.running == 0
    assert later.idle_seconds > after.idle_seconds


async def test_a_failing_log_never_fails_the_activation(
    env: WorkflowEnvironment, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    *Prepare*: A logging pipeline that raises.
    *Do*: Run a workflow whose activation is slow, so the wrapper logs it.
    *Assert*: The workflow completes: the telemetry's error never replaces the activation's result.
    """

    def broken(*_: object, **__: object) -> None:
        raise RuntimeError("the log pipeline is down")

    monkeypatch.setattr(slow_activations.logger, "warning", broken)
    assert await run(env, Busy, 0.4) == []


async def test_a_young_collection_on_the_activations_thread_is_charged_to_it(
    env: WorkflowEnvironment, only_explicit_collections: None
) -> None:
    """
    *Prepare*: Automatic collections off; a workflow whose first activation collects a full young generation (300k
        objects) on its own thread.
    *Do*: Run it on a real worker.
    *Assert*: The line counts that one young collection and its time, a part of the thread's CPU time, and no full
        collection.
    """
    # Do
    (line,) = await run(env, CollectingYoung, 0.4)

    # Assert
    assert line["gc_young_collections"] == 1
    assert line["gc_full_collections"] == 0
    assert 1 <= line["gc_ms"] <= line["cpu_ms"]


async def test_collections_on_another_thread_are_not_charged_to_the_activation(
    env: WorkflowEnvironment, only_explicit_collections: None
) -> None:
    """
    *Prepare*: Automatic collections off; a workflow whose first activation waits while another thread runs 20 young
        collections and a full one.
    *Do*: Run it on a real worker.
    *Assert*: Those collections ran, and the line counts none of them: only the activation's own thread is charged.
    """
    # Prepare
    full_before = gc.get_stats()[2]["collections"]

    # Do
    (line,) = await run(env, CollectingElsewhere, 0.4)

    # Assert
    assert gc.get_stats()[2]["collections"] > full_before
    assert line["gc_young_collections"] == 0
    assert line["gc_full_collections"] == 0
    assert line["gc_ms"] == 0


async def test_a_slow_activation_counts_its_page_faults(
    env: WorkflowEnvironment, monkeypatch: pytest.MonkeyPatch
) -> None:
    """
    *Prepare*: A workflow whose first activation writes to 64 MB of fresh memory. On Linux, the thread's own count;
        elsewhere (macOS has no `RUSAGE_THREAD`) the process's stands in, so the same code runs.
    *Do*: Run it on a real worker.
    *Assert*: Both fault counts are ints, and the minor faults count the fresh pages.
    """
    # Prepare
    if sys.platform == "linux":
        assert slow_activations._RUSAGE_THREAD == resource.RUSAGE_THREAD
    else:
        monkeypatch.setattr(slow_activations, "_RUSAGE_THREAD", resource.RUSAGE_SELF)

    # Do
    (line,) = await run(env, Touching, 0.4)

    # Assert
    assert type(line["minor_faults"]) is int and line["minor_faults"] > 0
    assert type(line["major_faults"]) is int and line["major_faults"] >= 0


@pytest.mark.parametrize("missing", ["_RUSAGE_THREAD", "resource"])
async def test_the_page_faults_are_none_without_a_per_thread_count(
    env: WorkflowEnvironment, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    """
    *Prepare*: A platform without `resource.RUSAGE_THREAD`, as macOS, or without `resource`, as Windows.
    *Do*: Run a slow activation.
    *Assert*: Its line, with both fault counts None.
    """
    # Prepare
    monkeypatch.setattr(slow_activations, missing, None)

    # Do
    (line,) = await run(env, Busy, 0.4)

    # Assert
    assert line["minor_faults"] is None
    assert line["major_faults"] is None


def test_charging_a_collection_never_raises(monkeypatch: pytest.MonkeyPatch, only_explicit_collections: None) -> None:
    """
    *Prepare*: Every activation logged; an activation that calls the GC callback with what CPython never passes, then
        runs a real young collection with a clock that raises; a hook that records what a GC callback raises.
    *Do*: Run that activation through an `ActivationExecutor`, and call the callback with no activation running.
    *Assert*: Nothing raised, the activation's completion came back, and its line still counts the collection.
    """
    # Prepare
    monkeypatch.setattr(slow_activations, "SLOW_ACTIVATION_SECONDS", 0.0)
    raised: list[object] = []
    monkeypatch.setattr(sys, "unraisablehook", raised.append)
    malformed: list[tuple[Any, Any]] = [("stop", {}), ("start", None), ("stop", None), ("?", {}), ("stop", {"x": 1})]

    def broken_clock() -> int:
        raise OSError("no clock")

    def activate(act: WorkflowActivation) -> WorkflowActivationCompletion:
        for phase, info in malformed:
            slow_activations._charge_collection(phase, info)
        monkeypatch.setattr(slow_activations, "_collection_clock", broken_clock)
        gc.collect(0)
        return WorkflowActivationCompletion(run_id=act.run_id)

    slow_activations.observe_activations(log_slow=True)
    executor = slow_activations.ActivationExecutor(max_workers=1)

    # Do
    with capture_logs() as logs:
        completion = executor.submit(activate, WorkflowActivation(run_id="run-1")).result()
    executor.shutdown()
    for phase, info in malformed:
        slow_activations._charge_collection(phase, info)

    # Assert
    assert completion.run_id == "run-1"
    assert raised == []
    (line,) = [log for log in logs if log["event"] == "Slow workflow activation"]
    assert line["gc_young_collections"] == 1


class _Interrupted(BaseException):
    """As temporalio's `_InterruptDeadlockError`, that its deadlock detector raises inside the workflow's thread."""


class TestActivationsInFlight:
    """An activation counts from its handoff to the pool, when Temporal's 2 s deadline starts, until its thread is done
    with it: the GC schedule must never see a quiet process while one waits to start."""

    def test_an_activation_waiting_for_its_thread_is_in_flight(self) -> None:
        """
        *Prepare*: A pool of one thread, busy with an activation that waits on an event.
        *Do*: Hand off a second activation, then let the first end.
        *Assert*: Both are in flight before the second's thread starts it; none once both are done.
        """
        # Prepare
        before = slow_activations.activations().running
        executor = slow_activations.ActivationExecutor(max_workers=1)
        release = threading.Event()
        started: list[str] = []

        def activate(act: WorkflowActivation) -> WorkflowActivationCompletion:
            started.append(act.run_id)
            release.wait(5)
            return WorkflowActivationCompletion(run_id=act.run_id)

        first = executor.submit(activate, WorkflowActivation(run_id="first"))

        # Do
        second = executor.submit(activate, WorkflowActivation(run_id="second"))
        waiting = slow_activations.activations()
        release.set()
        first.result()
        second.result()
        executor.shutdown()

        # Assert
        assert waiting.running == before + 2
        assert started == ["first", "second"]
        assert slow_activations.activations().running == before

    def test_an_interrupted_activation_is_not_in_flight_anymore(self) -> None:
        """
        *Prepare*: An activation that the deadlock detector interrupts: an exception raised in its thread.
        *Do*: Run it.
        *Assert*: It is not in flight after: no count its thread had to take back, so none stays behind.
        """
        before = slow_activations.activations().running
        executor = slow_activations.ActivationExecutor(max_workers=1)

        def activate(act: WorkflowActivation) -> WorkflowActivationCompletion:
            raise _Interrupted

        future = executor.submit(activate, WorkflowActivation(run_id="run-1"))
        with pytest.raises(_Interrupted):
            future.result()
        executor.shutdown()

        assert slow_activations.activations().running == before

    def test_the_line_counts_the_time_before_the_thread_started(self) -> None:
        """
        *Prepare*: A pool of one thread, busy for 0.4 s.
        *Do*: Hand off a quick activation behind it.
        *Assert*: Its line counts the wait for the thread in `queued_ms` and `wall_ms`, from the handoff.
        """
        # Prepare
        executor = slow_activations.ActivationExecutor(max_workers=1)

        def busy(act: WorkflowActivation) -> WorkflowActivationCompletion:
            time.sleep(0.4)
            return WorkflowActivationCompletion(run_id=act.run_id)

        def quick(act: WorkflowActivation) -> WorkflowActivationCompletion:
            return WorkflowActivationCompletion(run_id=act.run_id)

        # Do
        with capture_logs() as logs:
            executor.submit(busy, WorkflowActivation(run_id="busy"))
            executor.submit(quick, WorkflowActivation(run_id="quick")).result()
        executor.shutdown()

        # Assert
        (line,) = [log for log in logs if log["event"] == "Slow workflow activation" and log["run_id"] == "quick"]
        assert line["queued_ms"] >= 350
        assert line["wall_ms"] >= line["queued_ms"]
        assert line["cpu_ms"] < 100
