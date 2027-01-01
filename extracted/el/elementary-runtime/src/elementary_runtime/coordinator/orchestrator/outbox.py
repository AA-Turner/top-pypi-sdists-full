import asyncio
from collections.abc import Iterable
from itertools import islice

from elementary_runtime.common.timeouts import TIMEOUT_ERRORS
from elementary_runtime.protocol.tasks.registry import TaskResult


class ResultOutbox:
    def __init__(self) -> None:
        self._pending: dict[str, TaskResult] = {}
        self._ready = asyncio.Event()

    def __len__(self) -> int:
        return len(self._pending)

    def put(self, result: TaskResult) -> None:
        self._pending[result.task_id] = result
        self._ready.set()

    def peek_batch(self, limit: int) -> list[TaskResult]:
        return list(islice(self._pending.values(), limit))

    def remove(self, task_ids: Iterable[str]) -> None:
        for task_id in task_ids:
            self._pending.pop(task_id, None)
        self._ready.set()

    async def wait_for_results(self) -> None:
        if self._pending:
            return
        self._ready.clear()
        if self._pending:
            return
        await self._ready.wait()

    async def wait_until_empty(self, timeout: float) -> bool:
        try:
            await asyncio.wait_for(self._wait_until_empty(), timeout)
        except TIMEOUT_ERRORS:
            return False
        return True

    async def _wait_until_empty(self) -> None:
        while self._pending:
            self._ready.clear()
            if not self._pending:
                return
            await self._ready.wait()
