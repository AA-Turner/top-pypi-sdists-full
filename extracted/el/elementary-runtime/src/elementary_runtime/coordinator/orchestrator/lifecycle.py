import asyncio
import time
from collections.abc import Coroutine
from typing import Any

from elementary_runtime.common.timeouts import TIMEOUT_ERRORS


class StopSignal:
    def __init__(self) -> None:
        self._event = asyncio.Event()
        self._error: BaseException | None = None

    @property
    def is_set(self) -> bool:
        return self._event.is_set()

    @property
    def error(self) -> BaseException | None:
        return self._error

    def request_stop(self) -> None:
        self._event.set()

    def fail(self, error: BaseException) -> None:
        if self._error is None:
            self._error = error
        self._event.set()

    async def wait(self) -> None:
        await self._event.wait()

    async def sleep(self, seconds: float) -> bool:
        """Return true when a stop was requested before the wait finished."""
        if self.is_set:
            return True
        if seconds <= 0:
            await asyncio.sleep(0)
            return self.is_set
        try:
            await asyncio.wait_for(self._event.wait(), timeout=seconds)
        except TIMEOUT_ERRORS:
            return False
        return True

    def raise_if_failed(self) -> None:
        if self._error is not None:
            raise self._error


class Deadline:
    def __init__(self, seconds: float) -> None:
        self._deadline = time.monotonic() + seconds

    def get_remaining(self) -> float:
        return max(self._deadline - time.monotonic(), 0.0)


class BackgroundJobs:
    def __init__(self, stop: StopSignal) -> None:
        self._stop = stop
        self._jobs: set[asyncio.Task[None]] = set()

    def spawn(self, coro: Coroutine[Any, Any, None]) -> asyncio.Task[None]:
        job = asyncio.create_task(coro)
        self._jobs.add(job)
        job.add_done_callback(self._on_done)
        return job

    async def wait_all(self, timeout: float) -> bool:
        if not self._jobs:
            return True
        _done, pending = await asyncio.wait(set(self._jobs), timeout=timeout)
        return not pending

    async def cancel_all(self) -> None:
        jobs = list(self._jobs)
        for job in jobs:
            job.cancel()
        if jobs:
            await asyncio.gather(*jobs, return_exceptions=True)

    def __len__(self) -> int:
        return len(self._jobs)

    def _on_done(self, job: asyncio.Task[None]) -> None:
        self._jobs.discard(job)
        if job.cancelled():
            return
        error = job.exception()
        if error is not None:
            self._stop.fail(error)
