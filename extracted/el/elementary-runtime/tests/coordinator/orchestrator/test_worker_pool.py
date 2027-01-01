import asyncio

import pytest

from elementary_runtime.coordinator.errors import CoordinatorError
from elementary_runtime.coordinator.orchestrator.worker_pool import WorkerPool
from elementary_runtime.protocol.tasks.run_sql import RunSqlResult

from ._support import RecordingWorker, run_sql_task


def test_pool_requires_a_worker() -> None:
    with pytest.raises(CoordinatorError):
        WorkerPool([])


async def test_lease_runs_a_task_and_release_returns_the_worker() -> None:
    pool = WorkerPool([RecordingWorker(), RecordingWorker()])
    assert pool.idle_count == 2
    first = pool.try_lease()
    second = pool.try_lease()
    assert first is not None
    assert second is not None
    assert pool.try_lease() is None
    result = await first.run(run_sql_task())
    assert isinstance(result, RunSqlResult)
    assert pool.idle_count == 0
    first.release()
    first.release()
    assert pool.idle_count == 1
    second.release()
    pool.shutdown()


async def test_wait_for_idle_worker_wakes_when_a_lease_is_released() -> None:
    worker = RecordingWorker()
    worker.release.clear()
    pool = WorkerPool([worker])
    lease = pool.try_lease()
    assert lease is not None
    running = asyncio.create_task(lease.run(run_sql_task()))
    await asyncio.sleep(0)
    waiting = asyncio.create_task(pool.wait_for_idle_worker())
    await asyncio.sleep(0)
    assert not waiting.done()
    worker.release.set()
    await running
    assert not waiting.done()
    lease.release()
    await waiting
    pool.shutdown()


async def test_released_lease_cannot_run() -> None:
    pool = WorkerPool([RecordingWorker()])
    lease = pool.try_lease()
    assert lease is not None
    lease.release()
    with pytest.raises(CoordinatorError):
        await lease.run(run_sql_task())
    pool.shutdown()
