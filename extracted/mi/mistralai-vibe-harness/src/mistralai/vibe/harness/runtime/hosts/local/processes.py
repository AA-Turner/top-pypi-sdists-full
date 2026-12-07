"""Local background-process adapter."""

import asyncio
from pathlib import Path

from ....sandbox_helpers import processes as process_helpers
from ....sandbox_helpers.processes.protocol import BackgroundProcessOperation
from ...process_transport import BackgroundProcessTransport
from ...processes import (
    BackgroundProcessOperationError,
)
from ...task_ownership import wait_for_owned_task

LOCAL_PROCESS_WAIT_SLICE_MS = 250
_MUTATING_OPERATIONS = frozenset(
    {"process_start", "process_write", "process_stop", "process_dispose"}
)


class LocalBackgroundProcessTransport(BackgroundProcessTransport):
    def __init__(self, state_root: str | Path | None = None) -> None:
        self._state_root = str(state_root) if state_root is not None else None
        self._mutation_lock = asyncio.Lock()

    async def execute(
        self,
        operation: BackgroundProcessOperation,
        request: dict[str, object],
    ) -> object:
        payload = dict(request)
        if self._state_root is not None:
            payload["state_root"] = self._state_root
        try:
            if operation in _MUTATING_OPERATIONS:
                async with self._mutation_lock:
                    return await self._execute_worker(operation, payload)
            return await self._execute_worker(operation, payload)
        except OSError as error:
            raise BackgroundProcessOperationError(
                "process_transport_error",
                str(error),
                retryable=True,
            ) from error

    @staticmethod
    async def _execute_worker(
        operation: BackgroundProcessOperation,
        payload: dict[str, object],
    ) -> object:
        worker = asyncio.create_task(asyncio.to_thread(process_helpers.execute, operation, payload))
        result, cancellation = await wait_for_owned_task(
            worker,
            failure_note="Local process operation also failed",
        )
        if cancellation is not None:
            raise cancellation
        return result


__all__ = ["LOCAL_PROCESS_WAIT_SLICE_MS", "LocalBackgroundProcessTransport"]
