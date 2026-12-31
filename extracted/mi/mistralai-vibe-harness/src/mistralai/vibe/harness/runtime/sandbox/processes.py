"""Workflow sandbox background-process adapter."""

import asyncio
from typing import cast

from pydantic import JsonValue

from ... import sandbox_helpers
from ...sandbox_helpers.processes.protocol import (
    BackgroundProcessOperation,
    process_dispose_timeout_seconds,
)
from ..errors import exception_chain
from ..process_transport import BackgroundProcessTransport
from ..processes import (
    BackgroundProcessOperationCancelledError,
    BackgroundProcessOperationError,
)
from ..sandbox_loss import (
    is_sandbox_lost_error,
    sandbox_lost_message,
)
from ..task_ownership import wait_for_owned_task
from .activity_errors import (
    application_error_type,
    is_activity_error,
    is_cancelled_exception,
)
from .port import (
    SANDBOX_PROVISIONING_FAILED,
    HelperInstallError,
    HelperRequestTransport,
    ReplacementAwareSandboxPort,
    SandboxCalls,
    SandboxExecuteRequest,
    SandboxExecuteResult,
    SandboxHelperError,
    SandboxTransportSettings,
    WorkflowSandboxCommandPreparationError,
    WorkflowSandboxUnavailableError,
    sandbox_command_preparation_failure_message,
    sandbox_provisioning_failure_message,
)
from .provisioning import SandboxProvisioningError


class SandboxProcessTransport(BackgroundProcessTransport):
    def __init__(
        self,
        sandbox: ReplacementAwareSandboxPort,
        settings: SandboxTransportSettings | None = None,
        *,
        calls: SandboxCalls,
    ) -> None:
        self._sandbox = sandbox
        self._settings = settings or SandboxTransportSettings()
        self._requests = HelperRequestTransport(sandbox, calls=calls)
        # Starts still running, an abandoned one included, whose process may run in the sandbox
        # they are creating.
        self._starts_in_flight = 0

    async def execute(
        self,
        operation: BackgroundProcessOperation,
        request: dict[str, object],
    ) -> object:
        payload = cast(dict[str, JsonValue], request)
        helper_payload = payload
        if operation == "process_start" and payload.get("direct") is True:
            helper_payload = {key: value for key, value in payload.items() if key != "direct"}
            helper_payload["command_environment"] = "direct"
        wait_ms = request.get("wait_ms", 0)
        timeout_seconds = None
        if (
            operation in {"process_output", "process_wait"}
            and isinstance(wait_ms, int)
            and wait_ms > 0
        ):
            timeout_seconds = (wait_ms + 999) // 1000 + self._settings.transport_reserve_seconds
        elif operation == "process_dispose":
            timeout_seconds = (
                process_dispose_timeout_seconds(cast(int, request["limit"]))
                + self._settings.transport_reserve_seconds
            )
        if operation != "process_start" and self._sandbox.replacement_pending:
            # Processes died with the lost sandbox; only a new start may provision its replacement.
            raise BackgroundProcessOperationError(
                "sandbox_lost",
                _sandbox_lost_message(operation, replaces_on_loss=True),
            )
        if (
            operation != "process_start"
            and not self._sandbox.is_ready
            and (operation == "process_dispose" or self._starts_in_flight == 0)
        ):
            # A sandbox created on first use runs no process before a start; only a start may
            # create it. A poll waits for a running start's sandbox, as its process runs there.
            # Disposal never waits: closing deletes that sandbox and its processes anyway.
            raise BackgroundProcessOperationError(
                "sandbox_unavailable",
                "No sandbox exists yet, so no background process runs.",
            )
        workspace = self._sandbox.workspace
        if workspace is None:
            raise WorkflowSandboxUnavailableError("No sandbox is configured")
        # A large request is staged in the sandbox before the block runs, and the helper is
        # installed before its run: a failure before the run means the operation never ran.
        ran = False
        try:
            async with self._requests.command(operation, helper_payload, cwd=workspace) as command:
                ran = True
                sandbox_request = SandboxExecuteRequest(
                    command=command,
                    operation_name=operation.replace("_", ".", 1),
                    arguments=payload,
                    cwd=workspace,
                    timeout_seconds=timeout_seconds,
                    retry_mode="retry_safe",
                )
                try:
                    if operation == "process_start":
                        result = await self._execute_owned_start(sandbox_request)
                    else:
                        result = await self._requests.execute(sandbox_request)
                except HelperInstallError as error:
                    ran = False
                    # The install's own error keeps its cause: on an activity error, Temporal's
                    # cause says whether the install was cancelled or the sandbox unavailable.
                    raise error.cause from error.cause.__cause__
        except SandboxProvisioningError as error:
            # The operation never ran, so no process started and none is orphaned.
            raise BackgroundProcessOperationError(
                SANDBOX_PROVISIONING_FAILED,
                sandbox_provisioning_failure_message(error),
                retryable=error.retryable,
                details={"stage": error.stage},
            ) from error
        except WorkflowSandboxCommandPreparationError as error:
            # Raised before the command started: no process started.
            raise BackgroundProcessOperationError(
                "tool_execution_unavailable",
                sandbox_command_preparation_failure_message(error),
                retryable=error.retryable,
            ) from error
        except SandboxHelperError as error:
            # Staging the request or installing the helper could not start the sandbox's
            # interpreter: nothing ran, and every operation would fail the same way.
            raise BackgroundProcessOperationError(
                "tool_execution_unavailable",
                f"{error}. Trying again is unlikely to help.",
                retryable=False,
            ) from error
        except Exception as error:
            if is_sandbox_lost_error(error):
                raise BackgroundProcessOperationError(
                    "sandbox_lost",
                    _sandbox_lost_message(
                        operation,
                        # The message follows ownership, not the instantaneous state:
                        # a root replaces at the next operation, a borrowed child never does.
                        replaces_on_loss=self._sandbox.replaces_on_loss,
                    ),
                ) from error
            if _is_sandbox_unavailable(error):
                raise BackgroundProcessOperationError(
                    "sandbox_unavailable",
                    str(error),
                ) from error
            if is_cancelled_exception(error):
                raise BackgroundProcessOperationCancelledError(
                    f"{operation} activity was cancelled"
                ) from error
            if not is_activity_error(error):
                # Not the sandbox failing to carry the operation: a bug here fails loudly.
                raise
            if not ran:
                # Staging the request or installing the helper failed: the operation never ran,
                # so a retry is safe.
                raise BackgroundProcessOperationError(
                    "tool_execution_unavailable",
                    f"The sandbox could not prepare this operation ({error}), so it did not run. "
                    "It is safe to retry.",
                    retryable=True,
                ) from error
            raise BackgroundProcessOperationError(
                "process_transport_error",
                str(error),
                retryable=True,
            ) from error
        if result.exit_code != 0:
            stderr = result.stderr[: sandbox_helpers.MAX_PROCESS_OUTPUT_BYTES]
            raise BackgroundProcessOperationError(
                "process_transport_error",
                f"process helper failed with exit code {result.exit_code}: "
                f"{stderr or '<empty stderr>'}",
                retryable=True,
            )
        return result.stdout

    async def _execute_owned_start(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult:
        execution = asyncio.create_task(self._execute_start(request))
        result, cancellation = await wait_for_owned_task(
            execution,
            failure_note="Workflow process start also failed",
        )
        if cancellation is not None:
            raise cancellation
        return result

    async def _execute_start(
        self,
        request: SandboxExecuteRequest,
    ) -> SandboxExecuteResult:
        self._starts_in_flight += 1
        try:
            return await self._requests.execute(request)
        finally:
            self._starts_in_flight -= 1


def _sandbox_lost_message(
    operation: BackgroundProcessOperation,
    *,
    replaces_on_loss: bool,
) -> str:
    instruction = None
    if operation != "process_start":
        instruction = "Start a new process to create a new workspace and rerun its setup."
    return sandbox_lost_message(
        replaces_on_loss=replaces_on_loss,
        replacement_instruction=instruction,
    )


def _is_sandbox_unavailable(error: BaseException) -> bool:
    return any(
        isinstance(cause, WorkflowSandboxUnavailableError)
        or application_error_type(cause) == WorkflowSandboxUnavailableError.__name__
        for cause in exception_chain(error)
    )


__all__ = ["SandboxProcessTransport"]
