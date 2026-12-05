import asyncio
import contextlib
from collections.abc import AsyncIterator, Callable
from datetime import timedelta
from typing import Any

import pytest
from pydantic import BaseModel
from structlog.testing import capture_logs
from temporalio.exceptions import ActivityError

from mistralai.workflows import ActivityCancellationType, activity, activity_heartbeat, workflow
from mistralai.workflows.core.execution.local_activity import run_activities_locally

from .utils import create_test_worker


class _CancelProbe:
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.cancel_seen = asyncio.Event()
        self.release = asyncio.Event()


_probe = _CancelProbe()


@pytest.fixture(autouse=True)
def probe() -> _CancelProbe:
    global _probe
    _probe = _CancelProbe()
    return _probe


async def _heartbeat_until(event: asyncio.Event) -> None:
    while not event.is_set():
        activity_heartbeat()
        await asyncio.sleep(0.1)


async def _hold_cancellation_until_released() -> None:
    _probe.started.set()
    try:
        await _heartbeat_until(asyncio.Event())
    except asyncio.CancelledError:
        _probe.cancel_seen.set()
        await _heartbeat_until(_probe.release)
        raise


# The heartbeat timeout sets how soon a remote activity learns of its cancellation.
@activity(heartbeat_timeout=timedelta(seconds=2))
async def default_cancellation() -> None:
    await _hold_cancellation_until_released()


@activity(
    heartbeat_timeout=timedelta(seconds=2),
    cancellation_type=ActivityCancellationType.WAIT_CANCELLATION_COMPLETED,
)
async def waited_cancellation() -> None:
    await _hold_cancellation_until_released()


class CancelParams(BaseModel):
    wait: bool
    local: bool


@workflow.define(name="cancels_activity_on_signal_workflow")
class CancelsActivityOnSignalWorkflow:
    def __init__(self) -> None:
        self.cancel_requested = False

    @workflow.signal()
    async def cancel_activity(self) -> None:
        self.cancel_requested = True

    @workflow.entrypoint
    async def run(self, params: CancelParams) -> None:
        run_activity = waited_cancellation if params.wait else default_cancellation
        with run_activities_locally() if params.local else contextlib.nullcontext():
            task = asyncio.ensure_future(run_activity())
            await workflow.wait_condition(lambda: self.cancel_requested)
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, ActivityError):
                await task


@contextlib.asynccontextmanager
async def _worker(temporal_env: Any, activity_fn: Callable) -> AsyncIterator[None]:
    async with create_test_worker(temporal_env, workflows=[CancelsActivityOnSignalWorkflow], activities=[activity_fn]):
        try:
            yield
        finally:
            # The worker shutdown waits for the held activity.
            _probe.release.set()


async def _start_and_cancel(temporal_env: Any, *, wait: bool, local: bool) -> Any:
    handle = await temporal_env.client.start_workflow(
        "cancels_activity_on_signal_workflow",
        CancelParams(wait=wait, local=local).model_dump(),
        id=f"cancel-wait-{wait}-local-{local}",
        task_queue="test-task-queue",
        # A running local activity holds the workflow task, so the signal waits for its heartbeat.
        task_timeout=timedelta(seconds=2),
    )
    await asyncio.wait_for(_probe.started.wait(), timeout=10)
    await handle.signal("cancel_activity")
    return handle


@pytest.mark.parametrize("local", [False, True], ids=["remote", "local"])
class TestActivityCancellationType:
    @pytest.mark.asyncio
    async def test_default_does_not_wait_for_the_activity(self, temporal_env: Any, local: bool) -> None:
        async with _worker(temporal_env, default_cancellation):
            handle = await _start_and_cancel(temporal_env, wait=False, local=local)

            # The activity holds its cancellation until released, so a result means no wait.
            await asyncio.wait_for(handle.result(), timeout=10)

    @pytest.mark.asyncio
    async def test_wait_cancellation_completed_waits_for_the_activity(
        self, temporal_env: Any, probe: _CancelProbe, local: bool
    ) -> None:
        async with _worker(temporal_env, waited_cancellation):
            handle = await _start_and_cancel(temporal_env, wait=True, local=local)
            await asyncio.wait_for(probe.cancel_seen.wait(), timeout=10)

            result = asyncio.ensure_future(handle.result())
            done, _ = await asyncio.wait({result}, timeout=1)
            assert not done, "the Workflow ended while its activity was still handling the cancellation"

            probe.release.set()
            await asyncio.wait_for(result, timeout=10)


# These return at once: the warning is logged when the Workflow calls the activity.
@activity(cancellation_type=ActivityCancellationType.WAIT_CANCELLATION_COMPLETED)
async def waited_cancellation_without_heartbeat() -> None:
    pass


@activity(
    heartbeat_timeout=timedelta(seconds=2),
    cancellation_type=ActivityCancellationType.WAIT_CANCELLATION_COMPLETED,
)
async def waited_cancellation_with_heartbeat() -> None:
    pass


@activity()
async def default_cancellation_without_heartbeat() -> None:
    pass


@workflow.define(name="runs_activities_to_completion_workflow")
class RunsActivitiesToCompletionWorkflow:
    @workflow.entrypoint
    async def run(self) -> None:
        await waited_cancellation_without_heartbeat()
        await waited_cancellation_with_heartbeat()
        await default_cancellation_without_heartbeat()


@pytest.mark.asyncio
async def test_waiting_for_cancellation_without_heartbeat_timeout_warns(temporal_env: Any) -> None:
    activities = [
        waited_cancellation_without_heartbeat,
        waited_cancellation_with_heartbeat,
        default_cancellation_without_heartbeat,
    ]
    with capture_logs() as logs:
        async with create_test_worker(
            temporal_env, workflows=[RunsActivitiesToCompletionWorkflow], activities=activities
        ):
            await temporal_env.client.execute_workflow(
                "runs_activities_to_completion_workflow",
                id="runs-activities-to-completion",
                task_queue="test-task-queue",
            )

    warned = {entry["activity_name"] for entry in logs if entry["log_level"] == "warning" and "activity_name" in entry}
    assert warned == {"waited_cancellation_without_heartbeat"}
