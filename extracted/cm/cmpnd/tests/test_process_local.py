"""Per-process locks: each lane owns its own, and nothing registers one per lane."""

from __future__ import annotations

import os
import threading

from cmpnd.configuration import Config
from cmpnd_ingest import process_local
from cmpnd_ingest.exporter_http import BatchExporter


def _lane() -> BatchExporter:
    return BatchExporter(Config(api_key="k", endpoint="http://test-backend"))


def _as_if_forked(lane: BatchExporter) -> None:
    lane._pid = os.getpid() - 1


def test_rebuilding_lanes_after_a_fork_adds_nothing_to_a_registry() -> None:
    """A process that builds lanes for ever must not keep a lock for each one."""
    lanes = [_lane() for _ in range(5)]
    for lane in lanes:
        _as_if_forked(lane)
        lane._own_process()
    before = len(process_local._locks)
    lanes = [_lane() for _ in range(50)]
    for lane in lanes:
        _as_if_forked(lane)
        lane._own_process()
    assert len(process_local._locks) == before


def test_a_lane_never_waits_on_a_lock_left_by_an_earlier_lane_at_its_address() -> None:
    """A lane built where a gone lane lived must not inherit that lane's lock. Here the
    gone lane left its rebuild lock held under the name its address gave it."""
    lane = _lane()
    _as_if_forked(lane)
    left_behind = process_local.lock(f"lane-{id(lane)}")
    left_behind.acquire()
    try:
        rebuild = threading.Thread(target=lane._own_process)
        rebuild.start()
        rebuild.join(2.0)
        assert not rebuild.is_alive(), "the lane waited on another lane's lock"
    finally:
        left_behind.release()
        rebuild.join()
    assert lane._pid == os.getpid()


def test_a_process_lock_builds_a_new_lock_in_a_forked_child() -> None:
    held = process_local.Lock()
    held._owned = (os.getpid() - 1, held._owned[1])
    held._owned[1].acquire()
    assert held.acquire(timeout=1.0), "the child waited on its parent's held lock"
    held.release()


def test_the_named_locks_hold_only_this_process() -> None:
    process_local._locks[(os.getpid() - 1, "inherited")] = threading.Lock()
    process_local._locks.pop((os.getpid(), "fresh"), None)
    process_local.lock("fresh")
    assert all(pid == os.getpid() for pid, _ in process_local._locks)
