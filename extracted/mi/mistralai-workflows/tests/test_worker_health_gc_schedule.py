"""The worker runs its full garbage collections itself, between activations, never inside one."""

from __future__ import annotations

import asyncio
import gc
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import structlog.testing

from mistralai.workflows.core.worker_health import gc_schedule
from mistralai.workflows.core.worker_health.slow_activations import Activations

_incremental_collector = gc_schedule._incremental_collector

incremental_gc = pytest.mark.skipif(
    _incremental_collector(), reason="Python's own thresholds: this Python's collector is incremental"
)


@pytest.fixture(autouse=True)
def generational_gc(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gc_schedule, "_incremental_collector", lambda: False)


@dataclass
class World:
    """Fake time, activations, generation counts and collections for one schedule."""

    now: float = 0.0
    running: int = 0
    last_ended: float = 0.0
    young_collections: int = 0
    """Gen-1 collections since the last full one: `gc.get_count()[2]`."""
    observed: bool = True
    collections: list[float] = field(default_factory=list)
    """When each full collection ran."""
    running_at_collection: list[int] = field(default_factory=list)
    fail_collection: bool = False
    live: int = 1000
    """Allocated blocks a full collection keeps."""
    garbage: int = 0
    """Allocated blocks a full collection frees: cyclic garbage that outlived the young generations."""
    garbage_per_second: float = 0.0
    """Cyclic garbage the work leaves behind, from the last full collection on."""
    blocks_reads: int = 0
    memory_current: int | None = None
    """The container's memory in use, as its cgroup counts it: None, no cgroup memory files (a local worker)."""
    memory_max: int = 100
    memory_after_collect: int | None = None
    """What the container's memory falls to after a collection: None, it stays where it is (memory the allocator
    keeps)."""

    def memory(self) -> tuple[int, int] | None:
        return None if self.memory_current is None else (self.memory_current, self.memory_max)

    def blocks(self) -> int:
        self.blocks_reads += 1
        since = self.now - (self.collections[-1] if self.collections else 0.0)
        return self.live + self.garbage + int(self.garbage_per_second * since)

    def activations(self) -> Activations:
        idle = 0.0 if self.running else self.now - self.last_ended
        return Activations(observed=self.observed, running=self.running, idle_seconds=idle)

    def clock(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.now += seconds
        await asyncio.sleep(0)

    def counts(self) -> tuple[int, int, int]:
        return (0, 0, self.young_collections)

    def collect(self) -> int:
        if self.fail_collection:
            raise RuntimeError("collection failed")
        self.collections.append(self.now)
        self.running_at_collection.append(self.running)
        self.young_collections = 0
        self.garbage = 0
        if self.memory_after_collect is not None:
            self.memory_current = self.memory_after_collect
        return 7

    def schedule(self) -> asyncio.Task[None]:
        return asyncio.create_task(
            gc_schedule.keep_full_collections_out_of_activations(
                activations=self.activations,
                sleep=self.sleep,
                clock=self.clock,
                counts=self.counts,
                collect=self.collect,
                blocks=self.blocks,
                memory=self.memory,
            )
        )


async def until(world: World, seconds: float) -> None:
    """Let the schedule run until fake time passes `seconds`."""
    while world.now < seconds:
        await asyncio.sleep(0)


@pytest.fixture(autouse=True)
def restore_thresholds() -> object:
    before = gc.get_threshold()
    yield
    gc.set_threshold(*before)


@incremental_gc
async def test_pythons_automatic_full_collections_are_off_while_it_runs_and_back_once_it_is_cancelled() -> None:
    """
    *Prepare*: Python's thresholds as they are.
    *Do*: Start the schedule, then cancel it.
    *Assert*: While it runs, Python runs no full collection of its own (the young generations stay automatic);
        once cancelled, Python's thresholds are back.
    """
    before = gc.get_threshold()
    world = World()

    task = world.schedule()
    await until(world, 1)
    during = gc.get_threshold()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert during[:2] == before[:2]
    assert during[2] >= 1_000_000
    assert gc.get_threshold() == before


async def test_a_schedule_that_fails_gives_pythons_full_collections_back_at_once() -> None:
    """
    *Prepare*: A due full collection that raises.
    *Do*: Let the schedule run into it.
    *Assert*: The schedule ends without raising, and Python's own thresholds are back at once: a dead schedule must
        never leave the process with no full collection at all.
    """
    before = gc.get_threshold()
    world = World(young_collections=10, now=100.0, fail_collection=True)

    await asyncio.wait_for(world.schedule(), timeout=5)

    assert gc.get_threshold() == before


async def test_a_due_full_collection_waits_for_no_activation_in_flight() -> None:
    """
    *Prepare*: A full collection due (10 young collections since the last full one) while an activation runs.
    *Do*: The activation runs 5 s more, then ends.
    *Assert*: Nothing collects while it runs; the collection comes once it ended and the worker stayed quiet for
        `QUIET_SECONDS`, with no activation in flight.
    """
    world = World(young_collections=10, now=100.0, running=1)

    task = world.schedule()
    await until(world, 105)
    collected_while_running = list(world.collections)
    world.running, world.last_ended = 0, world.now
    await until(world, 106)
    task.cancel()

    assert collected_while_running == []
    assert len(world.collections) == 1
    assert world.collections[0] >= 105 + gc_schedule.QUIET_SECONDS
    assert world.running_at_collection == [0]


async def test_no_full_collection_comes_before_python_would_run_one() -> None:
    """
    *Prepare*: A quiet worker with fewer young collections than Python's own trigger for a full one.
    *Do*: Let an hour pass.
    *Assert*: No full collection: an idle pod pays nothing.
    """
    world = World(young_collections=gc_schedule.GEN2_DUE_COUNT - 1)

    task = world.schedule()
    await until(world, 3600)
    task.cancel()

    assert world.collections == []


async def test_two_full_collections_are_at_least_the_minimum_interval_apart() -> None:
    """
    *Prepare*: A worker that allocates fast: a full collection is due again by count right after each one, and its
        cyclic garbage grows a tenth of the heap a second.
    *Do*: Let 10 minutes pass, quiet.
    *Assert*: The collections are `MIN_INTERVAL_SECONDS` apart at least.
    """
    world = World(young_collections=10, garbage_per_second=100)
    real_collect = world.collect

    def collect_and_stay_due() -> int:
        collected = real_collect()
        world.young_collections = 10
        return collected

    world.collect = collect_and_stay_due  # type: ignore[method-assign]
    task = world.schedule()
    await until(world, 600)
    task.cancel()

    gaps = [later - earlier for earlier, later in zip(world.collections, world.collections[1:], strict=False)]
    assert len(world.collections) >= 2
    assert min(gaps) >= gc_schedule.MIN_INTERVAL_SECONDS


async def test_a_full_collection_is_forced_after_waiting_too_long_for_a_quiet_moment() -> None:
    """
    *Prepare*: A due full collection, and a worker that never has 0 activations in flight.
    *Do*: Let time pass.
    *Assert*: The collection runs anyway once it waited `FORCE_AFTER_SECONDS`: memory stays bounded.
    """
    world = World(young_collections=10, now=100.0, running=1)

    task = world.schedule()
    await until(world, 100 + gc_schedule.FORCE_AFTER_SECONDS + 1)
    task.cancel()

    assert len(world.collections) == 1
    assert world.collections[0] >= 100 + gc_schedule.FORCE_AFTER_SECONDS
    assert world.running_at_collection == [1]


async def test_after_a_full_collection_the_next_waits_until_the_heap_grew_by_a_quarter() -> None:
    """
    *Prepare*: A worker whose young collections keep a full collection due by count, as a busy worker's do.
    *Do*: Let its first full collection run, then keep the heap flat for 10 minutes, then let cyclic garbage reach
        20% of what the first collection kept, then 30%.
    *Assert*: No second collection while the heap is flat or grew by 20%: on a big, steady heap Python waits for its
        long-lived objects to grow by a quarter, so a collection every minute would only pause the worker for nothing.
        The second one comes once the heap grew by a quarter.
    """
    world = World(young_collections=10)
    real_collect = world.collect

    def collect_and_stay_due() -> int:
        collected = real_collect()
        world.young_collections = 10
        return collected

    world.collect = collect_and_stay_due  # type: ignore[method-assign]
    task = world.schedule()
    await until(world, 600)
    after_flat = list(world.collections)
    world.garbage = world.live // 5
    await until(world, 700)
    after_a_fifth = list(world.collections)
    world.garbage = world.live * 3 // 10
    await until(world, 710)
    task.cancel()

    assert len(after_flat) == 1
    assert after_a_fifth == after_flat
    assert len(world.collections) == 2
    assert world.collections[1] >= 700


async def test_a_full_collection_due_by_count_runs_after_the_longest_interval_even_without_growth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    *Prepare*: A worker whose young collections keep a full collection due by count, and whose allocated blocks stay
        flat: reference counting frees as much as the work allocates, which could hide cyclic garbage building up.
    *Do*: Let an hour pass, quiet.
    *Assert*: Full collections still come, `MAX_INTERVAL_SECONDS` apart, so such garbage stays bounded.
    """
    monkeypatch.setattr(gc_schedule, "POLL_SECONDS", 1.0)  # an hour of fake time in fewer steps
    world = World(young_collections=10)
    real_collect = world.collect

    def collect_and_stay_due() -> int:
        collected = real_collect()
        world.young_collections = 10
        return collected

    world.collect = collect_and_stay_due  # type: ignore[method-assign]
    task = world.schedule()
    await until(world, 3600)
    task.cancel()

    gaps = [later - earlier for earlier, later in zip(world.collections, world.collections[1:], strict=False)]
    assert len(world.collections) == int(3600 // gc_schedule.MAX_INTERVAL_SECONDS)
    assert min(gaps) >= gc_schedule.MAX_INTERVAL_SECONDS


async def test_the_heap_is_measured_at_most_once_a_second() -> None:
    """
    *Prepare*: A worker with a full collection due by count but a flat heap: the schedule keeps checking its growth.
    *Do*: Let a minute pass.
    *Assert*: The allocated blocks are read about once a second, not at every poll: on a 3 GB heap one read walks
        every memory pool (~1 ms).
    """
    world = World(young_collections=10)
    real_collect = world.collect

    def collect_and_stay_due() -> int:
        collected = real_collect()
        world.young_collections = 10
        return collected

    world.collect = collect_and_stay_due  # type: ignore[method-assign]
    task = world.schedule()
    await until(world, 61)
    reads_before = world.blocks_reads
    await until(world, 121)
    task.cancel()

    assert world.blocks_reads - reads_before <= 62


async def test_a_first_collection_waiting_for_a_quiet_moment_does_not_read_the_heap_at_each_poll() -> None:
    """
    *Prepare*: A worker with its first full collection due by count, and an activation always in flight.
    *Do*: Let a minute pass, before the forced collection.
    *Assert*: The heap is read about once a second at most: a busy pod waits up to 5 minutes for a
        quiet moment, and each read takes ~1 ms on a 3 GB heap.
    """
    world = World(young_collections=10, now=100.0, running=1)

    task = world.schedule()
    await until(world, 160)
    task.cancel()

    assert world.collections == []
    assert world.blocks_reads <= 62


async def test_pressure_below_force_ratio_waits_for_a_quiet_moment_between_activations() -> None:
    """
    *Prepare*: A pod at 90% of its memory limit (above `PRESSURE_RATIO`, below `PRESSURE_FORCE_RATIO`), with no young
        collections and an activation in flight.
    *Do*: Keep the activation running past `PRESSURE_FORCE_AFTER_SECONDS`, then let it finish.
    *Assert*: Nothing is forced mid-activation; once the activation ends and the quiet window passes, the pressure
        collection runs between activations without waiting for count or growth.
    """
    world = World(now=100.0, running=1, memory_current=90, memory_max=100)

    task = world.schedule()
    await until(world, 100 + gc_schedule.PRESSURE_FORCE_AFTER_SECONDS + 10)
    collected_while_running = list(world.collections)
    world.running, world.last_ended = 0, world.now
    await until(world, world.now + gc_schedule.QUIET_SECONDS + 1)
    task.cancel()

    assert collected_while_running == []
    assert len(world.collections) == 1
    assert world.running_at_collection == [0]


async def test_pressure_below_force_ratio_forces_only_after_force_after_seconds() -> None:
    """
    *Prepare*: A pod at 94% of its memory limit (just below `PRESSURE_FORCE_RATIO`), with no young collections and an
        activation always in flight.
    *Do*: Let time pass past `PRESSURE_FORCE_AFTER_SECONDS`, then past `FORCE_AFTER_SECONDS`.
    *Assert*: The collection is not forced at `PRESSURE_FORCE_AFTER_SECONDS`; it falls back to forcing only after
        `FORCE_AFTER_SECONDS` so memory stays bounded without deadlocking busy activations early.
    """
    world = World(now=100.0, running=1, memory_current=94, memory_max=100)

    task = world.schedule()
    await until(world, 100 + gc_schedule.PRESSURE_FORCE_AFTER_SECONDS + 10)
    after_short_window = list(world.collections)
    await until(world, 100 + gc_schedule.FORCE_AFTER_SECONDS + 1)
    task.cancel()

    assert after_short_window == []
    assert len(world.collections) == 1
    assert world.collections[0] >= 100 + gc_schedule.FORCE_AFTER_SECONDS
    assert world.running_at_collection == [1]


async def test_pressure_at_or_above_force_ratio_forces_mid_activation_soon() -> None:
    """
    *Prepare*: A pod at 95% of its memory limit (`PRESSURE_FORCE_RATIO`), with no young collections and an activation
        always in flight.
    *Do*: Let 15 seconds pass.
    *Assert*: A full collection runs anyway, forced after `PRESSURE_FORCE_AFTER_SECONDS`: near the OOM line, a pause
        inside an activation is better than an OOM kill of every cached run.
    """
    world = World(now=100.0, running=1, memory_current=95, memory_max=100)

    task = world.schedule()
    await until(world, 115)
    task.cancel()

    assert len(world.collections) == 1
    assert 100 + gc_schedule.PRESSURE_FORCE_AFTER_SECONDS <= world.collections[0] < 112
    assert world.running_at_collection == [1]


async def test_pressure_climbing_to_force_ratio_while_waiting_forces_immediately() -> None:
    """
    *Prepare*: A pod at 90% of its memory limit waiting for a quiet moment with an activation in flight.
    *Do*: After waiting past `PRESSURE_FORCE_AFTER_SECONDS`, its memory climbs to 95% (`PRESSURE_FORCE_RATIO`).
    *Assert*: Once the next cgroup read sees 95%, the schedule forces the collection without waiting another
        `FORCE_AFTER_SECONDS`.
    """
    world = World(now=100.0, running=1, memory_current=90, memory_max=100)

    task = world.schedule()
    await until(world, 120)
    before_climb = list(world.collections)
    world.memory_current = 95
    await until(world, 123)
    task.cancel()

    assert before_climb == []
    assert len(world.collections) == 1
    assert 120 <= world.collections[0] <= 122
    assert world.running_at_collection == [1]


async def test_pressure_that_stays_collects_at_most_every_pressure_interval() -> None:
    """
    *Prepare*: A quiet pod whose live data alone stays at 90% of its memory limit: collections free nothing.
    *Do*: Let 7 minutes pass.
    *Assert*: Collections come `PRESSURE_MIN_INTERVAL_SECONDS` apart at least, never back to back: collecting what is
        alive would only freeze the worker.
    """
    world = World(memory_current=90, memory_max=100)

    task = world.schedule()
    await until(world, 420)
    task.cancel()

    gaps = [later - earlier for earlier, later in zip(world.collections, world.collections[1:], strict=False)]
    assert len(world.collections) >= 2
    assert min(gaps) >= gc_schedule.PRESSURE_MIN_INTERVAL_SECONDS


async def test_pressure_that_collections_cannot_relieve_backs_off_to_the_longest_spacing() -> None:
    """
    *Prepare*: A quiet pod at 90% of its memory limit that no collection or trim lowers: memory the allocator kept
        after earlier frees, which a collection can't give back.
    *Do*: Let an hour pass.
    *Assert*: After the first collection that didn't relieve the pod, the next waits `PRESSURE_BACKOFF_SECONDS`, then
        doubles up to `PRESSURE_MAX_INTERVAL_SECONDS` and stays there: 7 collections in the hour, not 60 to 120.
    """
    world = World(memory_current=90, memory_max=100)

    task = world.schedule()
    await until(world, 3600)
    task.cancel()

    gaps = [round(later - earlier) for earlier, later in zip(world.collections, world.collections[1:], strict=False)]
    assert gaps[0] == gc_schedule.PRESSURE_BACKOFF_SECONDS
    assert set(gaps[1:]) == {gc_schedule.PRESSURE_MAX_INTERVAL_SECONDS}
    assert len(world.collections) == 7


async def test_pressure_a_collection_relieves_keeps_the_short_spacing() -> None:
    """
    *Prepare*: A quiet pod at 90% of its memory limit whose collections bring it back to 80%, and whose work takes it
        back to 90% right after.
    *Do*: Let 5 minutes pass.
    *Assert*: The collections stay `PRESSURE_MIN_INTERVAL_SECONDS` apart: each one did relieve the pod, so the next
        pressure is new garbage, not memory a collection can't free.
    """
    world = World(memory_max=100)

    def memory() -> tuple[int, int]:
        # 80% for a few seconds after each collection, then the work fills it again.
        just_collected = bool(world.collections) and world.now - world.collections[-1] < 5
        return (80 if just_collected else 90, world.memory_max)

    world.memory = memory  # type: ignore[method-assign]
    task = world.schedule()
    await until(world, 300)
    task.cancel()

    gaps = [later - earlier for earlier, later in zip(world.collections, world.collections[1:], strict=False)]
    assert len(gaps) >= 8
    assert max(gaps) < 2 * gc_schedule.PRESSURE_MIN_INTERVAL_SECONDS


async def test_the_backoff_resets_once_the_pods_memory_falls_under_the_line() -> None:
    """
    *Prepare*: A quiet pod stuck at 90% of its limit, backed off to the longest spacing.
    *Do*: Its memory falls to 80% long enough to be read, then climbs back to 90% and stays there.
    *Assert*: The spacing starts over: the second collection after the climb comes `PRESSURE_BACKOFF_SECONDS` after
        the first, not `PRESSURE_MAX_INTERVAL_SECONDS`.
    """
    world = World(memory_current=90, memory_max=100)
    task = world.schedule()
    await until(world, 3600)
    backed_off = len(world.collections)
    world.memory_current = 80
    await until(world, 3600 + gc_schedule.PRESSURE_MAX_INTERVAL_SECONDS + 5)
    world.memory_current = 90
    await until(world, world.now + gc_schedule.PRESSURE_BACKOFF_SECONDS + 30)
    task.cancel()

    first, second = world.collections[backed_off : backed_off + 2]
    assert round(second - first) == gc_schedule.PRESSURE_BACKOFF_SECONDS


async def test_a_pressure_collection_that_relieved_nothing_says_so_in_its_log_line() -> None:
    """
    *Prepare*: A quiet pod at 90% of its memory limit: once whose collection brings it to 80%, once whose memory
        stays at 90%.
    *Do*: Let the first pressure collection run in each.
    *Assert*: The one that relieved the pod logs `reason=pressure`; the one that didn't logs `reason=pressure_backoff`
        with the spacing it backs off to, so prod's lines tell the two apart.
    """
    reasons = []
    for after in (80, None):
        world = World(memory_current=90, memory_max=100, memory_after_collect=after)
        with structlog.testing.capture_logs() as logs:
            task = world.schedule()
            await until(world, 5)
            task.cancel()
        line = next(entry for entry in logs if entry["event"] == "Full garbage collection")
        reasons.append((line["reason"], line["next_pressure_interval_s"]))

    assert reasons == [
        ("pressure", gc_schedule.PRESSURE_MIN_INTERVAL_SECONDS),
        ("pressure_backoff", gc_schedule.PRESSURE_BACKOFF_SECONDS),
    ]


async def test_a_pressure_collections_log_line_has_the_pods_memory_before_and_after_it() -> None:
    """
    *Prepare*: A quiet pod at 90% of its memory limit whose collection brings it to 80%.
    *Do*: Let the first pressure collection run.
    *Assert*: Its line logs the reading that made it due as `memory_bytes`, and the one after it as
        `memory_after_bytes`: the line says how much the collection moved.
    """
    world = World(memory_current=90, memory_max=100, memory_after_collect=80)
    with structlog.testing.capture_logs() as logs:
        task = world.schedule()
        await until(world, 5)
        task.cancel()
    line = next(entry for entry in logs if entry["event"] == "Full garbage collection")

    assert (line["memory_bytes"], line["memory_after_bytes"]) == (90, 80)


async def test_a_failed_memory_read_after_a_pressure_collection_keeps_the_spacing() -> None:
    """
    *Prepare*: A quiet pod at 90% of its memory limit whose cgroup read fails right after each collection (a transient
        `OSError`, which `cgroup_memory` reads as None).
    *Do*: Let 2 minutes pass.
    *Assert*: The collections stay `PRESSURE_MIN_INTERVAL_SECONDS` apart and log `reason=pressure`: a read that failed
        says nothing about the collection, so it neither backs off nor logs `pressure_backoff`.
    """
    world = World(memory_max=100)

    def memory() -> tuple[int, int] | None:
        # The read right after a collection, at the same instant, fails; the rest see 90%.
        return None if world.collections and world.now == world.collections[-1] else (90, world.memory_max)

    world.memory = memory  # type: ignore[method-assign]
    with structlog.testing.capture_logs() as logs:
        task = world.schedule()
        await until(world, 120)
        task.cancel()

    gaps = [later - earlier for earlier, later in zip(world.collections, world.collections[1:], strict=False)]
    reasons = {entry["reason"] for entry in logs if entry["event"] == "Full garbage collection"}
    assert len(gaps) >= 2
    assert max(gaps) < 2 * gc_schedule.PRESSURE_MIN_INTERVAL_SECONDS
    assert reasons == {"pressure"}


async def test_below_the_pressure_threshold_the_rules_stay_pythons() -> None:
    """
    *Prepare*: A quiet pod at 80% of its memory limit, with no young collections.
    *Do*: Let 10 minutes pass.
    *Assert*: No full collection: below `PRESSURE_RATIO` only Python's rules decide.
    """
    world = World(memory_current=80, memory_max=100)

    task = world.schedule()
    await until(world, 600)
    task.cancel()

    assert world.collections == []


def test_the_pods_memory_is_read_from_its_cgroup(tmp_path: Path) -> None:
    """
    *Prepare*: cgroup v2 memory files with a limit, without one (`max`), and none.
    *Do*: Read them.
    *Assert*: In use and limit with a limit; None otherwise, so the pressure rule stays off.
    """
    limited = tmp_path / "limited"
    limited.mkdir()
    (limited / "memory.current").write_text("4831838208\n")
    (limited / "memory.max").write_text("6442450944\n")
    unlimited = tmp_path / "unlimited"
    unlimited.mkdir()
    (unlimited / "memory.current").write_text("123\n")
    (unlimited / "memory.max").write_text("max\n")

    assert gc_schedule.cgroup_memory(limited) == (4831838208, 6442450944)
    assert gc_schedule.cgroup_memory(unlimited) is None
    assert gc_schedule.cgroup_memory(tmp_path / "missing") is None


async def test_off_when_activations_are_not_observed() -> None:
    """
    *Prepare*: No worker hands its activations to an `ActivationExecutor`: the schedule can't know what runs.
    *Do*: Start the schedule.
    *Assert*: It returns at once, and Python's thresholds are untouched: Python runs its full collections as before.
    """
    before = gc.get_threshold()
    world = World(observed=False, young_collections=10)

    await asyncio.wait_for(world.schedule(), timeout=5)

    assert gc.get_threshold() == before
    assert world.collections == []


async def test_off_with_an_incremental_collector(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    *Prepare*: A Python whose collector is incremental (the first 3.14 releases): it has no full-collection threshold
        to turn off.
    *Do*: Start the schedule with a full collection due.
    *Assert*: It returns at once, collecting nothing and leaving Python's thresholds as they are.
    """
    monkeypatch.setattr(gc_schedule, "_incremental_collector", lambda: True)
    before = gc.get_threshold()
    world = World(young_collections=10, now=100.0)

    await asyncio.wait_for(world.schedule(), timeout=5)

    assert gc.get_threshold() == before
    assert world.collections == []


@pytest.mark.parametrize(
    ("version", "thresholds", "incremental"),
    [
        ((3, 12, 12), (700, 10, 10), False),
        ((3, 14, 3), (2000, 10, 0), True),
        ((3, 14, 8), (2000, 10, 10), False),
    ],
    ids=["3.12", "3.14-incremental", "3.14-generational"],
)
def test_the_collector_is_read_from_the_running_python(
    version: tuple[int, int, int], thresholds: tuple[int, int, int], incremental: bool
) -> None:
    """
    *Prepare*: The thresholds Python 3.12, an early 3.14 (incremental) and a later 3.14 (generations again) report.
    *Do*: Ask whether the collector is incremental.
    *Assert*: Only the 3.14 without a full-collection threshold is: a later 3.14 runs the schedule.
    """
    assert _incremental_collector(version, thresholds) is incremental


@incremental_gc
async def test_a_second_schedule_in_the_process_takes_over_when_the_first_ends() -> None:
    """
    *Prepare*: A schedule running, as with two workers in one process.
    *Do*: Start a second one with a full collection due, cancel the first, then the second.
    *Assert*: The second collects nothing while the first runs; once the first ends, it takes over, Python's
        automatic full collections staying off; once it ends too, Python's own thresholds are back.
    """
    before = gc.get_threshold()
    first, second = World(), World(young_collections=10, now=100.0)
    first_task = first.schedule()
    await until(first, 1)

    second_task = second.schedule()
    await until(second, 101)
    collected_while_waiting = list(second.collections)
    first_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first_task
    await until(second, 102)
    during = gc.get_threshold()
    second_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await second_task

    assert collected_while_waiting == []
    assert len(second.collections) == 1
    assert during[2] == gc_schedule._NO_AUTOMATIC_FULL_COLLECTION
    assert gc.get_threshold() == before
