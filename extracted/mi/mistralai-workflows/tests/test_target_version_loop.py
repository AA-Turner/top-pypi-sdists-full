"""The loop of `workflow.is_target_version_changed()`'s docstring example, on a server that reports a changed
target version to every run, also to the runs already on that version (VIB2-460)."""

import asyncio
from datetime import timedelta
from typing import Any

import pytest
import temporalio.workflow
from pydantic import BaseModel
from temporalio.workflow import ContinueAsNewVersioningBehavior

from mistralai.workflows import workflow
from mistralai.workflows.core.definition.workflow_definition import get_workflow_definition

from .test_continue_as_new_auto_upgrade import CaptureContinueAsNewInterceptor, captured_behaviors
from .utils import create_test_worker


class InboxState(BaseModel):
    inbox: list[str] = []


@workflow.define(name="test-target-version-loop", enforce_determinism=False)
class InboxWorkflow:
    def __init__(self) -> None:
        self.inbox: list[str] = []

    @workflow.signal()
    def receive(self, message: str) -> None:
        self.inbox.append(message)

    @workflow.entrypoint
    async def run(self, state: InboxState) -> str:
        self.inbox = state.inbox + self.inbox
        # The docstring's loop, ended once the inbox is empty so that the test can finish.
        started = workflow.now()
        handled_one = False

        def may_move() -> bool:
            old_enough = workflow.now() - started >= timedelta(hours=1)
            return (handled_one or old_enough) and workflow.is_target_version_changed()

        while True:
            await workflow.wait_condition(lambda: bool(self.inbox) or workflow.should_continue_as_new() or may_move())
            if workflow.should_continue_as_new() or may_move():
                workflow.continue_as_new(InboxState(inbox=self.inbox), auto_upgrade=True)
            message = self.inbox.pop(0)
            handled_one = True
            if not self.inbox:
                return message


async def _run(temporal_env: Any, inbox: list[str], *, later: str | None = None) -> str | None:
    """Run the workflow with `inbox`, then send it `later` two hours on, and return its result, or None if it has
    not returned within 10 s."""
    async with create_test_worker(
        temporal_env, workflows=[InboxWorkflow], interceptors=[CaptureContinueAsNewInterceptor()]
    ):
        workflow_def = get_workflow_definition(InboxWorkflow)
        assert workflow_def is not None
        handle = await temporal_env.client.start_workflow(
            workflow_def.name,
            InboxState(inbox=inbox).model_dump(),
            id="test-target-version-loop",
            task_queue="test-task-queue",
        )
        if later is not None:
            async with asyncio.timeout(10):
                while (await handle.describe()).history_length < 4:  # until the run's first workflow task is done
                    await asyncio.sleep(0.01)
            await temporal_env.sleep(timedelta(hours=2))
            await handle.signal("receive", {"message": later})
        try:
            result = await asyncio.wait_for(handle.result(), 10)
        except TimeoutError:
            return None
        return result["result"]


class TestTargetVersionLoop:
    @pytest.fixture(autouse=True)
    def target_version_always_changed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(temporalio.workflow.Info, "is_target_worker_deployment_version_changed", lambda self: True)
        captured_behaviors.clear()

    @pytest.mark.asyncio
    async def test_a_new_run_handles_its_message_instead_of_moving(self, temporal_env: Any) -> None:
        result = await _run(temporal_env, ["hello"])

        assert len(captured_behaviors) == 0, f"{len(captured_behaviors)} runs continued as new"
        assert result == "hello"

    @pytest.mark.asyncio
    async def test_a_run_moves_once_it_has_handled_a_message(self, temporal_env: Any) -> None:
        result = await _run(temporal_env, ["first", "second"])

        assert captured_behaviors == [ContinueAsNewVersioningBehavior.AUTO_UPGRADE]
        assert result == "second"

    @pytest.mark.asyncio
    async def test_a_run_an_hour_old_moves_before_handling_its_message(self, temporal_env: Any) -> None:
        result = await _run(temporal_env, [], later="late")

        assert captured_behaviors == [ContinueAsNewVersioningBehavior.AUTO_UPGRADE]
        assert result == "late"
