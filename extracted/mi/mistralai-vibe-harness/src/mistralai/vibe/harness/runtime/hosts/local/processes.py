"""Local background-process adapter."""

import asyncio
import math
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from ....sandbox_helpers import processes as process_helpers
from ....sandbox_helpers.path_policy import native_path_spelling
from ....sandbox_helpers.processes import client as process_client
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
        base_env: Callable[[], Mapping[str, str] | None] | None = None,
    ) -> None:
        self._state_root = str(state_root) if state_root is not None else None
        self._policy = DEFAULT_LOCAL_PROCESS_SERVER_POLICY if policy is None else policy
        self._default_cwd = _normalize_default_cwd(default_cwd)
        self._base_env = base_env
        self._mutation_lock = asyncio.Lock()

    async def execute(
        self,
        operation: BackgroundProcessOperation,
        request: dict[str, object],
    ) -> object:
        payload = dict(request)
        if operation == "process_start" and payload.pop("direct", False):
            payload["command_environment"] = "direct"
        if self._state_root is not None:
            payload["state_root"] = self._state_root
        if operation == "process_start" and self._default_cwd is not None:
            payload["cwd"] = _resolve_start_cwd(self._default_cwd, payload.get("cwd", ""))
        if operation != "process_dispose":
            # The server is this process's child: it stops the processes when this process
            # ends without disposing them, as a crash or a kill does.
            payload["exit_with_parent"] = True
            if self._policy.idle_timeout_seconds is not None:
                payload["idle_timeout_seconds"] = self._policy.idle_timeout_seconds
        if (
            self._base_env is not None
            and operation == "process_start"
            and payload.get("env_base", "inherit") == "inherit"
            and "base_env" not in payload
        ):
            try:
                env = await asyncio.to_thread(_read_base_env, self._base_env)
            except OSError as error:
                raise BackgroundProcessOperationError(
                    "tool_execution_unavailable",
                    str(error),
                    retryable=False,
                ) from error
            if env is not None:
                payload["base_env"] = env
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
        cancel_startup = threading.Event()

        def execute_with_startup_cancellation() -> object:
            with process_client.cancel_startup_on(cancel_startup):
                return process_helpers.execute(operation, payload)

        worker = asyncio.create_task(asyncio.to_thread(execute_with_startup_cancellation))
        result, cancellation = await wait_for_owned_task(
            worker,
            failure_note="Local process operation also failed",
            on_cancel=cancel_startup.set,
        )
        if cancellation is not None:
            raise cancellation
        return result


def _read_base_env(provider: Callable[[], Mapping[str, str] | None]) -> dict[object, object] | None:
    if (raw := provider()) is None:
        return None
    sanitized: dict[object, object] = {}
    for key, value in raw.items():
        if isinstance(key, str) and isinstance(value, str):
            if key.startswith("="):
                continue
            try:
                key.encode("utf-8")
                value.encode("utf-8")
            except UnicodeEncodeError:
                continue
        sanitized[key] = value
    return sanitized


__all__ = [
    "DEFAULT_LOCAL_PROCESS_SERVER_POLICY",
    "LOCAL_PROCESS_WAIT_SLICE_MS",
    "LocalBackgroundProcessTransport",
    "LocalProcessServerPolicy",
]
