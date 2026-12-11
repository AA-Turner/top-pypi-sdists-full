import asyncio
from datetime import timedelta
from typing import Any

import pytest
from pydantic import BaseModel
from temporalio.exceptions import ActivityError, TimeoutError, TimeoutType

from mistralai.workflows import StickyWorkerSession, activity, run_sticky_worker_session, workflow

from .utils import create_test_worker

UNPOLLED_QUEUE = "session-that-never-came-up"


@activity(sticky_to_worker=True, schedule_to_start_timeout=timedelta(seconds=2))
async def bounded_step() -> str:
    return "ran"


@activity(sticky_to_worker=True)
async def unbounded_step() -> str:
    return "ran"


class StepParams(BaseModel):
    bounded: bool
    task_queue: str


class StepOutcome(BaseModel):
    outcome: str


@workflow.define(name="schedule_to_start_workflow")
class ScheduleToStartWorkflow:
    @workflow.entrypoint
    async def run(self, params: StepParams) -> StepOutcome:
        step = bounded_step if params.bounded else unbounded_step
        async with run_sticky_worker_session(StickyWorkerSession(task_queue=params.task_queue)):
            task = asyncio.ensure_future(step())
            done, _ = await asyncio.wait([task], timeout=10)
            if not done:
                task.cancel()
                return StepOutcome(outcome="still waiting")
            try:
                return StepOutcome(outcome=task.result())
            except ActivityError as error:
                # A failed assert here would fail the workflow task, which Temporal retries forever.
                if not isinstance(error.cause, TimeoutError):
                    return StepOutcome(outcome=f"unexpected {type(error.cause).__name__}")
                return StepOutcome(outcome=TimeoutType(error.cause.type).name)


async def _run(temporal_env: Any, *, bounded: bool, task_queue: str) -> str:
    async with create_test_worker(temporal_env, workflows=[ScheduleToStartWorkflow], activities=[bounded_step]):
        result = await temporal_env.client.execute_workflow(
            "schedule_to_start_workflow",
            StepParams(bounded=bounded, task_queue=task_queue),
            id=f"schedule-to-start-{bounded}-{task_queue}",
            task_queue="test-task-queue",
        )
        return StepOutcome.model_validate(result).outcome


class TestActivityScheduleToStartTimeout:
    @pytest.mark.asyncio
    async def test_fails_when_no_worker_polls_the_queue(self, temporal_env: Any) -> None:
        assert await _run(temporal_env, bounded=True, task_queue=UNPOLLED_QUEUE) == "SCHEDULE_TO_START"

    @pytest.mark.asyncio
    async def test_runs_when_a_worker_polls_the_queue(self, temporal_env: Any) -> None:
        assert await _run(temporal_env, bounded=True, task_queue="test-task-queue") == "ran"

    @pytest.mark.asyncio
    async def test_unset_waits_for_a_worker(self, temporal_env: Any) -> None:
        assert await _run(temporal_env, bounded=False, task_queue=UNPOLLED_QUEUE) == "still waiting"

    def test_is_reported_with_the_activity_params(self) -> None:
        params = getattr(bounded_step, "__wf_activity_params__")
        assert params["schedule_to_start_timeout_seconds"] == 2
        assert getattr(unbounded_step, "__wf_activity_params__")["schedule_to_start_timeout_seconds"] is None
