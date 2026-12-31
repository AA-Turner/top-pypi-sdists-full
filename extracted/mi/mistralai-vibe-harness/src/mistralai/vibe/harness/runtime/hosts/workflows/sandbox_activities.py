"""What a Workflow host adds to sandbox calls: activity limits, failures that cross Temporal, and
sticky workers."""

import contextlib
import random
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping
from datetime import timedelta

import mistralai.workflows as workflows
import temporalio.workflow
from temporalio.exceptions import ActivityError, ApplicationError

from ...logging import get_logger
from ...sandbox import (
    MAX_TRANSPORT_RESERVE_SECONDS,
    SANDBOX_ADAPTER_SLACK_SECONDS,
    SandboxFileNotFoundError,
    WorkflowSandboxLostError,
    request_file_name,
)
from ...session.configuration import BashMaxTimeoutRefusedError, DeclaredBashMaxTimeout
from ...tools.models import ToolExecutionFailed
from ...tools.sandbox import FilesystemToolName, SandboxToolRetryMode
from .activity_failures import build_sandbox_tool_failure, is_cancelled_by_workflow
from .application_errors import uncarried
from .sticky_activities import (
    bounding_sticky_pickup,
    call_activity,
    is_schedule_to_start_timeout,
)

logger = get_logger(__name__)

WORKFLOW_BASH_MAX_TIMEOUT_SECONDS = 1200
"""The longest bash maximum a Workflow host accepts: what its sandbox command activities
leave room for. It is the Workflow's own limit, separate from any sandbox's; raising it
raises ``SANDBOX_EXECUTE_ACTIVITY_TIMEOUT`` with it."""
# The longest command a host adapter runs in a Workflow: the longest bash maximum plus the
# largest reserve. A longer one is refused, never cut.
MAX_SANDBOX_EXECUTE_TIMEOUT_SECONDS = (
    WORKFLOW_BASH_MAX_TIMEOUT_SECONDS + MAX_TRANSPORT_RESERVE_SECONDS
)
SANDBOX_EXECUTE_ACTIVITY_MARGIN_SECONDS = 5
# The start-to-close timeout of every sandbox command activity. The helper's limit, then the
# adapter's limit, fire before it, so a slow command ends with our own error, not a Temporal
# timeout.
SANDBOX_EXECUTE_ACTIVITY_TIMEOUT = timedelta(
    seconds=MAX_SANDBOX_EXECUTE_TIMEOUT_SECONDS
    + SANDBOX_ADAPTER_SLACK_SECONDS
    + SANDBOX_EXECUTE_ACTIVITY_MARGIN_SECONDS
)
STICKY_SANDBOX_PICKUP_TIMEOUT = timedelta(seconds=120)
"""The default of how long a sandbox activity waits for the worker that holds the sandbox to pick it
up. A local, Local Docker or Bashkit sandbox lives on the worker that created it, so its activities
go to that worker's own queue; once that worker is gone, nothing ever picks them up. A live worker
picks up at once unless all its activity slots are busy. Such a worker keeps its sandbox when it is
the one that answers which worker is running; when another worker answers, the sandbox is replaced
though it still exists, so the bound is generous. The host passes its operator's value to
`WorkflowSandboxExecution`."""


def require_workflow_bash_max_timeout(declared: DeclaredBashMaxTimeout) -> None:
    """Refuse a declared bash maximum longer than a Workflow's sandbox activities allow.

    A Workflow host calls this when a Session opens, before it provisions anything; the
    sandbox refuses its own ceiling separately.
    """

    if declared.seconds > WORKFLOW_BASH_MAX_TIMEOUT_SECONDS:
        raise BashMaxTimeoutRefusedError(
            declared,
            ceiling_seconds=WORKFLOW_BASH_MAX_TIMEOUT_SECONDS,
            holder="a Workflow host",
            reason=(
                "its sandbox command activities time out after "
                f"{int(SANDBOX_EXECUTE_ACTIVITY_TIMEOUT.total_seconds())}s, "
                "reserves included"
            ),
        )


def require_sandbox_execute_timeout(timeout_seconds: int) -> int:
    """Return ``timeout_seconds``, or refuse it when a Workflow activity cannot run it.

    In a Workflow, a command longer than ``MAX_SANDBOX_EXECUTE_TIMEOUT_SECONDS`` would
    outlive its activity, so it is refused, never cut. Outside one there is no activity
    limit. Core already rejects a bash call above the declared maximum, and
    ``require_workflow_bash_max_timeout`` keeps that maximum within this limit.
    """

    if timeout_seconds > MAX_SANDBOX_EXECUTE_TIMEOUT_SECONDS and (
        workflows.get_execution_id() is not None
    ):
        raise ValueError(
            f"A sandbox command timeout of {timeout_seconds}s exceeds the "
            f"{MAX_SANDBOX_EXECUTE_TIMEOUT_SECONDS}s a Workflow sandbox activity runs a command"
        )
    return timeout_seconds


_FILE_NOT_FOUND_ERROR_TYPE = "FileNotFoundError"


def sandbox_file_not_found(path: str) -> ApplicationError:
    """Build the activity error for a missing sandbox file: a retry cannot make it appear."""

    return ApplicationError(
        f"No such file in the sandbox: {path}",
        type=_FILE_NOT_FOUND_ERROR_TYPE,
        non_retryable=True,
    )


@contextlib.contextmanager
def reporting_file_not_found() -> Iterator[None]:
    """Turn a missing sandbox file into the activity error that keeps it non-retryable."""

    try:
        yield
    except SandboxFileNotFoundError as error:
        raise sandbox_file_not_found(str(error.filename)) from None


class WorkflowSandboxCalls:
    """Sandbox calls in a Workflow: deterministic request names, and failed activities read as
    tool failures."""

    def request_file_name(self) -> str:
        # Workflow code must draw from the workflow's deterministic random source.
        rng = (
            temporalio.workflow.random()
            if temporalio.workflow.in_workflow()
            else random.SystemRandom()
        )
        return request_file_name(rng)

    def tool_failure(
        self,
        error: Exception,
        *,
        tool: FilesystemToolName,
        retry_mode: SandboxToolRetryMode,
        replaces_on_loss: bool,
    ) -> ToolExecutionFailed | None:
        if not isinstance(error, ActivityError):
            return None
        return build_sandbox_tool_failure(
            error, tool=tool, retry_mode=retry_mode, replaces_on_loss=replaces_on_loss
        )


WORKFLOW_SANDBOX_CALLS = WorkflowSandboxCalls()


class StickyWorkerSession:
    """Run a sandbox's activities on the worker that holds it: its state lives in that worker.

    When that worker does not pick an activity up within the pickup timeout, the call asks which
    worker is running. When that worker names the same queue, the sandbox's worker is only busy and
    the call waits again. Otherwise the sandbox is lost: the call raises
    ``WorkflowSandboxLostError``, and the next one goes to the worker that answered. When no
    worker can say which one runs, the call did not run either, and fails the same way.
    """

    def __init__(self, *, pickup_timeout: timedelta = STICKY_SANDBOX_PICKUP_TIMEOUT) -> None:
        if pickup_timeout <= timedelta(0):
            raise ValueError(f"pickup_timeout must be positive, not {pickup_timeout}")
        self._pickup_timeout = pickup_timeout
        self._session: workflows.StickyWorkerSession | None = None

    @contextlib.asynccontextmanager
    async def running(self) -> AsyncIterator[None]:
        if workflows.get_execution_id() is None:
            yield
            return
        if self._session is None:
            self._session = await self._running_worker(task_queue=None)
        session = self._session
        try:
            async with workflows.run_sticky_worker_session(session):
                # Activities the drivers call through ``call_activity`` get this bound.
                with bounding_sticky_pickup(self._pickup_timeout, owner_alive=self._owner_alive):
                    yield
        except ActivityError as error:
            if not is_schedule_to_start_timeout(error):
                raise
            # A parallel call may already have moved to a live worker's queue.
            if self._session is session:
                self._session = None
            logger.warning(
                "sandbox_worker_lost",
                execution_id=workflows.get_execution_id(),
                task_queue=session.task_queue,
                pickup_timeout_seconds=self._pickup_timeout.total_seconds(),
            )
            raise WorkflowSandboxLostError(
                f"No worker picked up the sandbox call on {session.task_queue} within "
                f"{self._pickup_timeout.total_seconds():g}s, so it did not run: the "
                "worker that held the sandbox is gone or too busy, and the sandbox is treated as "
                "lost",
                before_start=True,
            ) from error

    async def _running_worker(self, *, task_queue: str | None) -> workflows.StickyWorkerSession:
        """Ask which worker runs; ``task_queue``, the queue the sandbox was on if any, is logged.

        Raises ``WorkflowSandboxLostError`` when no worker could say: the call that needed the
        answer did not run. A stop or an interrupt cancels the check too: that cancel is the
        call's outcome and is raised as it is, since the sandbox's worker may well be running.
        """

        try:
            return await workflows.get_sticky_worker_session()
        except ActivityError as error:
            if is_cancelled_by_workflow(error):
                raise
            logger.warning(
                "sandbox_owner_check_failed",
                execution_id=workflows.get_execution_id(),
                task_queue=task_queue,
                exc_info=True,
            )
            raise WorkflowSandboxLostError(
                f"No worker could say which one runs, so the sandbox call did not run: {error}",
                before_start=True,
            ) from error

    async def _owner_alive(self, task_queue: str) -> bool:
        # A worker process names its sticky queue afresh when it starts: when the worker that
        # answers names this queue, the sandbox's own worker is running and only too busy.
        try:
            answered = await self._running_worker(task_queue=task_queue)
        except WorkflowSandboxLostError:
            return False
        if answered.task_queue == task_queue:
            logger.info(
                "sandbox_worker_busy",
                execution_id=workflows.get_execution_id(),
                task_queue=task_queue,
                pickup_timeout_seconds=self._pickup_timeout.total_seconds(),
            )
            return True
        # Another worker answered: the next call sets the sandbox up again there, unless a
        # parallel call already moved to a running worker.
        if self._session is not None and self._session.task_queue == task_queue:
            self._session = answered
        return False

    async def delete[R](
        self,
        activity: Callable[[R], Awaitable[None]],
        request: R,
        *,
        left_behind: Mapping[str, str],
    ) -> None:
        """Run ``activity``, the sandbox's delete, and once more on a live worker when the worker
        that held the sandbox is gone.

        A worker restarted on the same machine still finds the sandbox there and removes it. One
        that no live worker reaches is left behind rather than keeping the Session from ending:
        ``left_behind`` names what stays (a container, a folder), for the log an operator reads.
        """

        try:
            async with self.running():
                await uncarried(call_activity(activity, request))
        except WorkflowSandboxLostError:
            # running() forgot the dead worker's queue, so this asks a live worker for its own.
            try:
                async with self.running():
                    await uncarried(call_activity(activity, request))
            except WorkflowSandboxLostError:
                logger.warning(
                    "sandbox_delete_skipped_worker_lost",
                    execution_id=workflows.get_execution_id(),
                    activity=getattr(activity, "__name__", None),
                    **left_behind,
                )


__all__ = [
    "MAX_SANDBOX_EXECUTE_TIMEOUT_SECONDS",
    "SANDBOX_EXECUTE_ACTIVITY_MARGIN_SECONDS",
    "SANDBOX_EXECUTE_ACTIVITY_TIMEOUT",
    "STICKY_SANDBOX_PICKUP_TIMEOUT",
    "WORKFLOW_BASH_MAX_TIMEOUT_SECONDS",
    "WORKFLOW_SANDBOX_CALLS",
    "StickyWorkerSession",
    "WorkflowSandboxCalls",
    "reporting_file_not_found",
    "require_sandbox_execute_timeout",
    "require_workflow_bash_max_timeout",
    "sandbox_file_not_found",
]
