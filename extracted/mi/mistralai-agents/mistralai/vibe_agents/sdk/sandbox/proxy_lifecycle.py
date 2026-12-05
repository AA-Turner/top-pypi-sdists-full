"""Provider-neutral Sandbox Proxy lifecycle contracts."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable, Sequence
from typing import Literal, Protocol, TypeVar

# Also a cancelled activity, which a Temporal Workflow sees as an ActivityError, not an asyncio.CancelledError.
from temporalio.exceptions import is_cancelled_exception

from mistralai.vibe.harness.runtime.model import RuntimeModel
from mistralai.vibe.harness.runtime.sandbox import WorkflowSandboxCommandPreparationError

SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS = 5 * 60

_T = TypeVar("_T")


class SandboxProxyIdentity(RuntimeModel):
    """Legacy caller identity retained for in-flight proxy activities."""

    customer_id: str
    user_id: str
    workspace_id: str
    organization_id: str


class SandboxProxyEffects(Protocol):
    async def setup(self) -> int: ...

    async def renew(self) -> int: ...


class SandboxProxyLifecycleError(RuntimeError):
    def __init__(self, *, stage: Literal["initial_setup", "renewal"], message: str) -> None:
        self.stage = stage
        super().__init__(message)


class SandboxProxyInitialSetupError(SandboxProxyLifecycleError):
    def __init__(self) -> None:
        super().__init__(
            stage="initial_setup",
            message="Sandbox Proxy initial setup failed",
        )


class SandboxProxyRenewalError(SandboxProxyLifecycleError, WorkflowSandboxCommandPreparationError):
    """Renewing the proxy's credentials before a command failed: the command did not run.

    The sandbox and its proxy are still there, so the Workflow sandbox host fails only the
    operation that needed it. The next command renews again, unless the bootstrap service
    ``refused`` the credentials for good: asking again gets the same answer.
    """

    def __init__(self, *, refused: bool = False) -> None:
        super().__init__(
            stage="renewal",
            message="Sandbox Proxy refused the credentials" if refused else "Sandbox Proxy credential renewal failed",
        )
        self.retryable = not refused


class SandboxProxyLifecycle:
    """Coordinate proxy credentials for one sandbox."""

    def __init__(
        self,
        *,
        effects: Sequence[SandboxProxyEffects],
        delete: Callable[[], Awaitable[None]],
        now: Callable[[], int] | None = None,
        preserve_error: Callable[[BaseException], bool] | None = None,
        is_refusal: Callable[[BaseException], bool] | None = None,
    ) -> None:
        if not effects:
            raise ValueError("Sandbox Proxy lifecycle requires at least one integration")
        self._effects = tuple(effects)
        self._delete = delete
        self._now = now or (lambda: int(time.time()))
        self._preserve_error = preserve_error or (lambda _error: False)
        # A renewal the proxy refused for good: the command fails without telling the model to retry.
        self._is_refusal = is_refusal or (lambda _error: False)
        self._lock = asyncio.Lock()
        self._setup_complete = False
        self._expiration_times: list[int | None] = [None] * len(self._effects)

    def attach_existing_sandbox(self) -> None:
        self._expiration_times = [None] * len(self._effects)
        self._setup_complete = True

    async def initialize_new_sandbox(self) -> None:
        async with self._lock:
            if self._setup_complete:
                return
            try:
                for index, effects in enumerate(self._effects):
                    self._expiration_times[index] = await effects.setup()
            except BaseException as error:
                self._reset()
                await _best_effort_delete(self._delete)
                if isinstance(error, SandboxProxyLifecycleError) or self._preserve_error(error):
                    raise
                if is_cancelled_exception(error) or not isinstance(error, Exception):
                    raise
                raise SandboxProxyInitialSetupError() from None
            self._setup_complete = True

    async def before_execute(self) -> None:
        async with self._lock:
            if not self._setup_complete:
                raise SandboxProxyInitialSetupError()
            for index, effects in enumerate(self._effects):
                if not self._needs_renewal(self._expiration_times[index]):
                    continue
                try:
                    self._expiration_times[index] = await effects.renew()
                except BaseException as error:
                    if isinstance(error, SandboxProxyLifecycleError) or self._preserve_error(error):
                        raise
                    if is_cancelled_exception(error) or not isinstance(error, Exception):
                        raise
                    raise SandboxProxyRenewalError(refused=self._is_refusal(error)) from None

    async def execute(self, operation: Callable[[], Awaitable[_T]]) -> _T:
        await self.before_execute()
        return await operation()

    def _reset(self) -> None:
        self._setup_complete = False
        self._expiration_times = [None] * len(self._effects)

    def _needs_renewal(self, expires_at: int | None) -> bool:
        return expires_at is None or expires_at - self._now() <= SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS


async def _best_effort_delete(delete: Callable[[], Awaitable[None]]) -> None:
    try:
        await delete()
    except BaseException as error:
        if is_cancelled_exception(error) or not isinstance(error, Exception):
            raise
