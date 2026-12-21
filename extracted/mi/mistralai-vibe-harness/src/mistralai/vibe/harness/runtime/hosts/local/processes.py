"""Local background-process adapter."""

import asyncio
import math
from dataclasses import dataclass
from pathlib import Path

from ....sandbox_helpers import processes as process_helpers
from ....sandbox_helpers.path_policy import native_path_spelling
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


def _normalize_default_cwd(default_cwd: str | Path | None) -> Path | None:
    if default_cwd is None:
        return None
    path = Path(native_path_spelling(str(default_cwd)))
    if not path.is_absolute():
        raise ValueError(f"default_cwd must be an absolute path: {default_cwd}")
    return path


def _resolve_start_cwd(default_cwd: Path, raw_cwd: object) -> object:
    if raw_cwd == "":
        return str(default_cwd)
    if not isinstance(raw_cwd, str):
        return raw_cwd
    joined = default_cwd / native_path_spelling(raw_cwd)
    if not joined.is_absolute():
        raise BackgroundProcessOperationError(
            "invalid_request",
            f"cwd cannot be resolved against default_cwd: {raw_cwd}",
        )
    return str(joined)


@dataclass(frozen=True, slots=True)
class LocalProcessServerPolicy:
    """Operator-owned lifecycle policy for local background process servers."""

    idle_timeout_seconds: float | None = 60.0

    def __post_init__(self) -> None:
        timeout = self.idle_timeout_seconds
        if timeout is not None and (
            isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0
        ):
            raise ValueError("idle_timeout_seconds must be positive and finite")


DEFAULT_LOCAL_PROCESS_SERVER_POLICY = LocalProcessServerPolicy()


class LocalBackgroundProcessTransport(BackgroundProcessTransport):
    def __init__(
        self,
        state_root: str | Path | None = None,
        *,
        policy: LocalProcessServerPolicy | None = None,
        default_cwd: str | Path | None = None,
    ) -> None:
        self._state_root = str(state_root) if state_root is not None else None
        self._policy = DEFAULT_LOCAL_PROCESS_SERVER_POLICY if policy is None else policy
        self._default_cwd = _normalize_default_cwd(default_cwd)
        self._mutation_lock = asyncio.Lock()

    async def execute(
        self,
        operation: BackgroundProcessOperation,
        request: dict[str, object],
    ) -> object:
        payload = dict(request)
        if self._state_root is not None:
            payload["state_root"] = self._state_root
        if operation == "process_start" and self._default_cwd is not None:
            payload["cwd"] = _resolve_start_cwd(self._default_cwd, payload.get("cwd", ""))
        if operation != "process_dispose" and self._policy.idle_timeout_seconds is not None:
            payload["idle_timeout_seconds"] = self._policy.idle_timeout_seconds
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


__all__ = [
    "DEFAULT_LOCAL_PROCESS_SERVER_POLICY",
    "LOCAL_PROCESS_WAIT_SLICE_MS",
    "LocalBackgroundProcessTransport",
    "LocalProcessServerPolicy",
]
