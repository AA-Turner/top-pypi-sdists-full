import asyncio
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

from elementary_runtime.coordinator.errors import CoordinatorError
from elementary_runtime.execution.worker.task_worker import TaskWorker
from elementary_runtime.protocol.tasks.registry import Task, TaskResult


class WorkerPool:
    def __init__(self, workers: Sequence[TaskWorker]) -> None:
        if not workers:
            raise CoordinatorError("worker pool requires at least one worker")
        self._size = len(workers)
        self._executor = ThreadPoolExecutor(
            max_workers=self._size, thread_name_prefix="runtime-worker"
        )
        self._idle_workers: asyncio.Queue[TaskWorker] = asyncio.Queue()
        for worker in workers:
            self._idle_workers.put_nowait(worker)
        self._has_idle_worker = asyncio.Event()
        self._has_idle_worker.set()

    @property
    def size(self) -> int:
        return self._size

    @property
    def idle_count(self) -> int:
        return self._idle_workers.qsize()

    def try_lease(self) -> "WorkerLease | None":
        try:
            worker = self._idle_workers.get_nowait()
        except asyncio.QueueEmpty:
            return None
        if self._idle_workers.empty():
            self._has_idle_worker.clear()
        return WorkerLease(self, worker)

    async def wait_for_idle_worker(self) -> None:
        while self._idle_workers.empty():
            self._has_idle_worker.clear()
            if not self._idle_workers.empty():
                return
            await self._has_idle_worker.wait()

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    async def _run_worker(self, worker: TaskWorker, task: Task) -> TaskResult:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, worker.run, task)

    def _return_worker(self, worker: TaskWorker) -> None:
        self._idle_workers.put_nowait(worker)
        self._has_idle_worker.set()


class WorkerLease:
    def __init__(self, pool: WorkerPool, worker: TaskWorker) -> None:
        self._pool = pool
        self._worker = worker
        self._released = False

    async def run(self, task: Task) -> TaskResult:
        if self._released:
            raise CoordinatorError("worker lease has been released")
        return await self._pool._run_worker(self._worker, task)

    def release(self) -> None:
        if self._released:
            return
        self._released = True
        self._pool._return_worker(self._worker)
