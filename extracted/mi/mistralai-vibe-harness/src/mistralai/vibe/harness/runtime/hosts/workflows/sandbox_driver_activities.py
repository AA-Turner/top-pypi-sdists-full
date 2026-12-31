"""The built-in sandbox drivers' calls as Workflow activities, and the Workflow host's sandbox
execution."""

from datetime import timedelta

import mistralai.workflows as workflows
from pydantic import Field

from ...errors import ApplicationFailure
from ...sandbox import (
    BashkitSandboxDefinition,
    BuiltinSandboxDefinition,
    JsonObject,
    LocalDockerSandboxDefinition,
    LocalHostSandboxDefinition,
    SandboxDriver,
    SandboxExecuteResult,
    SandboxReadFileResult,
)
from ...sandbox.drivers import (
    BashkitCalls,
    BashkitCreateRequest,
    BashkitDeleteRequest,
    BashkitExecuteRequest,
    BashkitReadFileRequest,
    BashkitSandboxDriver,
    BashkitWriteFilesRequest,
    BashkitWriteFilesResult,
    LocalDockerCalls,
    LocalDockerCreateRequest,
    LocalDockerDeleteRequest,
    LocalDockerExecuteRequest,
    LocalDockerReadFileRequest,
    LocalDockerSandboxDriver,
    LocalDockerWriteFilesRequest,
    LocalDockerWriteFilesResult,
    LocalHostCalls,
    LocalHostCreateRequest,
    LocalHostCreateResult,
    LocalHostDeleteRequest,
    LocalHostExecuteRequest,
    LocalHostReadFileRequest,
    LocalHostSandboxDriver,
    LocalHostWriteFilesRequest,
    LocalHostWriteFilesResult,
    create_bashkit_workspace,
    create_local_docker,
    create_local_host_workspace,
    delete_bashkit,
    delete_local_docker,
    delete_local_host,
    read_bashkit_file,
    read_local_docker_file,
    read_local_host_file,
    run_bashkit_command,
    run_local_docker_command,
    run_local_host_command,
    write_bashkit_files,
    write_local_docker_files,
    write_local_host_files,
)
from .application_errors import activity_failure, uncarried
from .content_encryption import sealable_activity
from .heartbeat import ACTIVITY_HEARTBEAT_TIMEOUT, heartbeat_while_running, stop_when_cancelled
from .sandbox_activities import (
    SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    STICKY_SANDBOX_PICKUP_TIMEOUT,
    StickyWorkerSession,
    WorkflowSandboxCalls,
    reporting_file_not_found,
    require_sandbox_execute_timeout,
)
from .sandbox_partial_results_publisher import command_tool_result_target, open_partial_results
from .session_events import WorkflowToolResultTarget
from .sticky_activities import call_activity


class WorkflowSandboxExecution(WorkflowSandboxCalls):
    """A Workflow host's sandbox: the built-in drivers' calls run as activities on the worker that
    holds the sandbox.

    ``pickup_timeout`` is how long each of those calls waits for that worker to pick it up before
    the sandbox counts as lost: an operator setting, fixed for the host.
    """

    def __init__(self, *, pickup_timeout: timedelta = STICKY_SANDBOX_PICKUP_TIMEOUT) -> None:
        if pickup_timeout <= timedelta(0):
            raise ValueError(f"pickup_timeout must be positive, not {pickup_timeout}")
        self._pickup_timeout = pickup_timeout

    def builtin_driver(
        self, definition: BuiltinSandboxDefinition, restored_state: JsonObject | None
    ) -> SandboxDriver:
        pickup_timeout = self._pickup_timeout
        match definition:
            case LocalDockerSandboxDefinition():
                return LocalDockerSandboxDriver(
                    definition,
                    restored_state,
                    calls=LocalDockerActivities(pickup_timeout=pickup_timeout),
                )
            case LocalHostSandboxDefinition():
                return LocalHostSandboxDriver(
                    definition,
                    restored_state,
                    calls=LocalHostActivities(pickup_timeout=pickup_timeout),
                )
            case BashkitSandboxDefinition():
                return BashkitSandboxDriver(
                    definition,
                    restored_state,
                    calls=BashkitActivities(pickup_timeout=pickup_timeout),
                )


WORKFLOW_SANDBOX_EXECUTION = WorkflowSandboxExecution()


class LocalHostExecuteActivityRequest(LocalHostExecuteRequest):
    partial_results: WorkflowToolResultTarget | None = Field(
        default=None, exclude_if=lambda target: target is None
    )


class LocalHostActivities(LocalHostCalls):
    """A local host sandbox's calls, run as activities on the worker that holds the sandbox."""

    def __init__(self, *, pickup_timeout: timedelta = STICKY_SANDBOX_PICKUP_TIMEOUT) -> None:
        self._worker = StickyWorkerSession(pickup_timeout=pickup_timeout)

    @property
    def execution_id(self) -> str | None:
        return workflows.get_execution_id()

    async def create(self, request: LocalHostCreateRequest) -> LocalHostCreateResult:
        async with self._worker.running():
            return await uncarried(call_activity(_local_host_create, request))

    async def execute(
        self, request: LocalHostExecuteRequest, *, at_most_once: bool
    ) -> SandboxExecuteResult:
        activity_request = LocalHostExecuteActivityRequest.model_validate(
            {
                **request.model_dump(),
                "timeout_seconds": require_sandbox_execute_timeout(request.timeout_seconds),
                "partial_results": command_tool_result_target(),
            }
        )
        execute = _local_host_execute_once if at_most_once else _local_host_execute
        async with self._worker.running():
            return await execute(activity_request)

    async def read_file(self, request: LocalHostReadFileRequest) -> SandboxReadFileResult:
        async with self._worker.running():
            return await _local_host_read_file(request)

    async def write_files(self, request: LocalHostWriteFilesRequest) -> LocalHostWriteFilesResult:
        async with self._worker.running():
            return await _local_host_write_files(request)

    async def delete(self, request: LocalHostDeleteRequest) -> None:
        await self._worker.delete(
            _local_host_delete, request, left_behind={"host_workspace": request.host_workspace}
        )


@workflows.activity(name="vibe_harness_local_host_create", sticky_to_worker=True)
async def _local_host_create(request: LocalHostCreateRequest) -> LocalHostCreateResult:
    try:
        return await create_local_host_workspace(request)
    except ApplicationFailure as failure:
        if (raised := activity_failure(failure)) is None:
            raise
        raise raised  # noqa: B904


@sealable_activity(
    name="vibe_harness_local_host_execute",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    sticky_to_worker=True,
)
async def _local_host_execute(
    request: LocalHostExecuteActivityRequest,
) -> SandboxExecuteResult:
    return await _run_local_host_execute(request)


@sealable_activity(
    name="vibe_harness_local_host_execute_once",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
    sticky_to_worker=True,
)
async def _local_host_execute_once(
    request: LocalHostExecuteActivityRequest,
) -> SandboxExecuteResult:
    return await _run_local_host_execute(request)


async def _run_local_host_execute(
    request: LocalHostExecuteActivityRequest,
) -> SandboxExecuteResult:
    async with (
        heartbeat_while_running(),
        stop_when_cancelled(),
        # The local host does not redact its final output either.
        open_partial_results(request.partial_results, redact=lambda text: text) as partial_results,
    ):
        return await run_local_host_command(request, partial_results)


@sealable_activity(name="vibe_harness_local_host_read_file", sticky_to_worker=True)
async def _local_host_read_file(request: LocalHostReadFileRequest) -> SandboxReadFileResult:
    with reporting_file_not_found():
        return await read_local_host_file(request)


@workflows.activity(name="vibe_harness_local_host_delete", sticky_to_worker=True)
async def _local_host_delete(request: LocalHostDeleteRequest) -> None:
    try:
        await delete_local_host(request)
    except ApplicationFailure as failure:
        if (raised := activity_failure(failure)) is None:
            raise
        raise raised  # noqa: B904


@sealable_activity(name="vibe_harness_local_host_write_files", sticky_to_worker=True)
async def _local_host_write_files(request: LocalHostWriteFilesRequest) -> LocalHostWriteFilesResult:
    return await write_local_host_files(request)


class LocalDockerActivities(LocalDockerCalls):
    """A Local Docker sandbox's calls, run as activities on the worker that holds the sandbox."""

    def __init__(self, *, pickup_timeout: timedelta = STICKY_SANDBOX_PICKUP_TIMEOUT) -> None:
        self._worker = StickyWorkerSession(pickup_timeout=pickup_timeout)

    @property
    def execution_id(self) -> str | None:
        return workflows.get_execution_id()

    async def create(self, request: LocalDockerCreateRequest) -> None:
        async with self._worker.running():
            await call_activity(_local_docker_create, request)

    async def execute(
        self, request: LocalDockerExecuteRequest, *, at_most_once: bool
    ) -> SandboxExecuteResult:
        request = request.model_copy(
            update={"timeout_seconds": require_sandbox_execute_timeout(request.timeout_seconds)}
        )
        execute = _local_docker_execute_once if at_most_once else _local_docker_execute
        async with self._worker.running():
            return await execute(request)

    async def read_file(self, request: LocalDockerReadFileRequest) -> SandboxReadFileResult:
        async with self._worker.running():
            return await _local_docker_read_file(request)

    async def write_files(
        self, request: LocalDockerWriteFilesRequest
    ) -> LocalDockerWriteFilesResult:
        async with self._worker.running():
            return await _local_docker_write_files(request)

    async def delete(self, request: LocalDockerDeleteRequest) -> None:
        await self._worker.delete(
            _local_docker_delete,
            request,
            left_behind={
                "container_name": request.container_name,
                "host_workspace": request.host_workspace,
            },
        )


@workflows.activity(name="vibe_harness_local_docker_create", sticky_to_worker=True)
async def _local_docker_create(request: LocalDockerCreateRequest) -> None:
    await create_local_docker(request)


@sealable_activity(
    name="vibe_harness_local_docker_execute",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    sticky_to_worker=True,
)
async def _local_docker_execute(request: LocalDockerExecuteRequest) -> SandboxExecuteResult:
    async with heartbeat_while_running(), stop_when_cancelled():
        return await run_local_docker_command(request)


@sealable_activity(
    name="vibe_harness_local_docker_execute_once",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
    sticky_to_worker=True,
)
async def _local_docker_execute_once(
    request: LocalDockerExecuteRequest,
) -> SandboxExecuteResult:
    async with heartbeat_while_running(), stop_when_cancelled():
        return await run_local_docker_command(request)


@sealable_activity(name="vibe_harness_local_docker_read_file", sticky_to_worker=True)
async def _local_docker_read_file(
    request: LocalDockerReadFileRequest,
) -> SandboxReadFileResult:
    with reporting_file_not_found():
        return await read_local_docker_file(request)


@sealable_activity(name="vibe_harness_local_docker_write_files", sticky_to_worker=True)
async def _local_docker_write_files(
    request: LocalDockerWriteFilesRequest,
) -> LocalDockerWriteFilesResult:
    return await write_local_docker_files(request)


@workflows.activity(name="vibe_harness_local_docker_delete", sticky_to_worker=True)
async def _local_docker_delete(request: LocalDockerDeleteRequest) -> None:
    await delete_local_docker(request)


class BashkitActivities(BashkitCalls):
    """A Bashkit sandbox's calls, run as activities on the worker that holds the sandbox."""

    def __init__(self, *, pickup_timeout: timedelta = STICKY_SANDBOX_PICKUP_TIMEOUT) -> None:
        self._worker = StickyWorkerSession(pickup_timeout=pickup_timeout)

    async def create(self, request: BashkitCreateRequest) -> None:
        async with self._worker.running():
            await uncarried(call_activity(_bashkit_create, request))

    async def execute(
        self, request: BashkitExecuteRequest, *, at_most_once: bool
    ) -> SandboxExecuteResult:
        request = request.model_copy(
            update={"timeout_seconds": require_sandbox_execute_timeout(request.timeout_seconds)}
        )
        execute = _bashkit_execute_once if at_most_once else _bashkit_execute
        async with self._worker.running():
            return await execute(request)

    async def read_file(self, request: BashkitReadFileRequest) -> SandboxReadFileResult:
        async with self._worker.running():
            return await _bashkit_read_file(request)

    async def write_files(self, request: BashkitWriteFilesRequest) -> BashkitWriteFilesResult:
        async with self._worker.running():
            return await _bashkit_write_files(request)

    async def delete(self, request: BashkitDeleteRequest) -> None:
        await self._worker.delete(
            _bashkit_delete, request, left_behind={"host_workspace": request.host_workspace}
        )


@workflows.activity(name="vibe_harness_bashkit_create", sticky_to_worker=True)
async def _bashkit_create(request: BashkitCreateRequest) -> None:
    try:
        await create_bashkit_workspace(request)
    except ApplicationFailure as failure:
        if (raised := activity_failure(failure)) is None:
            raise
        raise raised  # noqa: B904


@sealable_activity(
    name="vibe_harness_bashkit_execute",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    sticky_to_worker=True,
)
async def _bashkit_execute(request: BashkitExecuteRequest) -> SandboxExecuteResult:
    async with heartbeat_while_running(), stop_when_cancelled():
        return await run_bashkit_command(request)


@sealable_activity(
    name="vibe_harness_bashkit_execute_once",
    start_to_close_timeout=SANDBOX_EXECUTE_ACTIVITY_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
    sticky_to_worker=True,
)
async def _bashkit_execute_once(request: BashkitExecuteRequest) -> SandboxExecuteResult:
    async with heartbeat_while_running(), stop_when_cancelled():
        return await run_bashkit_command(request)


@sealable_activity(name="vibe_harness_bashkit_read_file", sticky_to_worker=True)
async def _bashkit_read_file(request: BashkitReadFileRequest) -> SandboxReadFileResult:
    with reporting_file_not_found():
        return await read_bashkit_file(request)


@sealable_activity(name="vibe_harness_bashkit_write_files", sticky_to_worker=True)
async def _bashkit_write_files(request: BashkitWriteFilesRequest) -> BashkitWriteFilesResult:
    return await write_bashkit_files(request)


@workflows.activity(name="vibe_harness_bashkit_delete", sticky_to_worker=True)
async def _bashkit_delete(request: BashkitDeleteRequest) -> None:
    try:
        await delete_bashkit(request)
    except ApplicationFailure as failure:
        if (raised := activity_failure(failure)) is None:
            raise
        raise raised  # noqa: B904


__all__ = [
    "WORKFLOW_SANDBOX_EXECUTION",
    "BashkitActivities",
    "LocalDockerActivities",
    "LocalHostActivities",
    "LocalHostExecuteActivityRequest",
    "WorkflowSandboxExecution",
]
