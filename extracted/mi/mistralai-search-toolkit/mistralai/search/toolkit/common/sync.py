import asyncio
from typing import (
    Any,
    AsyncGenerator,
    Awaitable,
    Generic,
    TypeVar,
    cast,
)

R = TypeVar("R")


class WorkerPool(Generic[R]):
    """
    A pool of workers that runs async tasks in parallel with a limited number of workers.
    Results are yielded as they complete, allowing for memory-efficient processing.
    """

    def __init__(self, size: int, timeout: float | None = None):
        """
        Args:
            size: Maximum number of concurrent workers
            timeout: Timeout in seconds for all jobs to complete (default: 100s)
        """
        self._size = size
        self._timeout = timeout
        self._jobs: list[Awaitable[Any]] = []

    def submit(self, job: Awaitable[R]) -> None:
        """Submit an async job (coroutine) to be executed by the pool."""
        self._jobs.append(job)

    async def collect(self) -> list[R]:
        """
        Execute all submitted jobs and collect their results.

        Returns:
            List of results from all successfully completed jobs.
            Raises the first encountered exception if any job fails.

        Raises:
            Exception: If any job raises an exception
        """
        if not self._jobs:
            return []

        semaphore = asyncio.Semaphore(self._size)

        async def _run_with_concurrency_limits(job: Awaitable[Any]) -> Any:
            async with semaphore:
                return await job

        tasks = [asyncio.create_task(_run_with_concurrency_limits(job)) for job in self._jobs]

        try:
            results = await asyncio.wait_for(
                asyncio.gather(*tasks),
                timeout=self._timeout,
            )
        except asyncio.TimeoutError as exc:
            if any(
                task.done() and not task.cancelled() and isinstance(task.exception(), asyncio.TimeoutError)
                for task in tasks
            ):
                for task in tasks:
                    if not task.done():
                        task.cancel()
                raise
            for task in tasks:
                if not task.done():
                    task.cancel()
            raise asyncio.TimeoutError(f"Pool timed out after {self._timeout} seconds") from exc
        except Exception:
            for task in tasks:
                if not task.done():
                    task.cancel()
            raise

        return cast(list[R], results)

    async def stream(
        self,
    ) -> AsyncGenerator[tuple[R | None, Exception | None], None]:
        """
        Execute all submitted jobs and streams their results as they complete.

        Yields:
            Tuple of (result, error) where:
            - On success: (result, None)
            - On error: (None, exception)

        Example:
            async def main():
                pool = WorkerPool(size=5)
                pool.submit(expensive_operation_1())
                pool.submit(expensive_operation_2())

                async for result, error in pool.run():
                    if error:
                        print(f"Error: {error}")
                    else:
                        print(f"Result: {result}")
        """
        if not self._jobs:
            return

        # Semaphore to limit concurrent workers
        semaphore = asyncio.Semaphore(self._size)

        async def _run_with_concurrency_limits(job: Awaitable[Any]) -> Any:
            async with semaphore:
                return await job

        # Create tasks with semaphore control
        tasks = [asyncio.create_task(_run_with_concurrency_limits(job)) for job in self._jobs]

        try:
            # Process tasks as they complete
            for coro in asyncio.as_completed(tasks, timeout=self._timeout):
                try:
                    result = await coro
                    yield (result, None)
                except Exception as e:
                    yield (None, e)
        except asyncio.TimeoutError:
            # Cancel any remaining tasks on timeout
            for task in tasks:
                if not task.done():
                    task.cancel()
            yield (
                None,
                asyncio.TimeoutError(f"Pool timed out after {self._timeout} seconds"),
            )
