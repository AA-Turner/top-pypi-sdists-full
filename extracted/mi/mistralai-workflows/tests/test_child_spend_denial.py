import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
import pytest_asyncio
import temporalio.workflow
from pydantic import BaseModel
from temporalio.client import Client, WorkflowFailureError
from temporalio.exceptions import ApplicationError, ChildWorkflowError
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Replayer
from temporalio.worker.workflow_sandbox import SandboxedWorkflowRunner

from mistralai.workflows import prepare_workflows, workflow
from mistralai.workflows.core.definition.workflow_definition import get_workflow_definition
from mistralai.workflows.core.execution.child_spend_denial import SPEND_CHECK_DENIAL_MEMO
from mistralai.workflows.core.sandbox import get_sandbox_restrictions
from mistralai.workflows.exceptions import ChildWorkflowSpendDeniedError
from mistralai.workflows.testing.test_worker import _test_worker_config

from .utils import create_test_worker

_TASK_QUEUE = "test-task-queue"


@pytest_asyncio.fixture
async def temporal_env() -> AsyncIterator[WorkflowEnvironment]:
    # A real server: the time-skipping test server does not report a terminated child to its parent.
    async with await WorkflowEnvironment.start_local() as env:
        yield env


class ChildParams(BaseModel):
    billing_reason: str | None = None
    fail: bool = False


class ChildOutcome(BaseModel):
    error_type: str
    message: str
    billing_reason: str | None
    is_child_workflow_error: bool


@workflow.define(name="test-spend-check-child")
class StoppedChild:
    """Stands in for a child the spend check denied: it carries the denial memo and waits to be terminated."""

    @workflow.entrypoint
    async def run(self, params: ChildParams) -> None:
        if params.fail:
            raise ApplicationError("child failed", non_retryable=True)
        if params.billing_reason is not None:
            temporalio.workflow.upsert_memo({SPEND_CHECK_DENIAL_MEMO: params.billing_reason})
        await temporalio.workflow.wait_condition(lambda: False)


@workflow.define(name="test-spend-check-parent-catching")
class CatchingParent:
    @workflow.entrypoint
    async def run(self, params: ChildParams) -> ChildOutcome:
        try:
            await workflow.execute_workflow(StoppedChild, params=params, execution_id="spend-check-child")
        except ChildWorkflowError as error:
            return ChildOutcome(
                error_type=type(error).__name__,
                message=str(error),
                billing_reason=getattr(error, "billing_reason", None),
                is_child_workflow_error=isinstance(error, ChildWorkflowError),
            )
        raise AssertionError("the child should have failed")


@workflow.define(name="test-spend-check-parent-failing")
class FailingParent:
    @workflow.entrypoint
    async def run(self, params: ChildParams) -> None:
        await workflow.execute_workflow(StoppedChild, params=params, execution_id="spend-check-child")


async def _terminate_child_once_running(client: Client, *, with_memo: bool) -> None:
    child = client.get_workflow_handle("spend-check-child")
    for _ in range(200):
        try:
            description = await child.describe()
        except Exception:
            description = None
        if description is not None and (
            not with_memo or SPEND_CHECK_DENIAL_MEMO in description.raw_description.workflow_execution_info.memo.fields
        ):
            await child.terminate(reason="billing:wallet_depleted")
            return
        await asyncio.sleep(0.05)
    raise AssertionError("the child never started")


async def _run_parent(temporal_env: Any, parent: type, params: ChildParams, *, terminate: bool, with_memo: bool) -> Any:
    async with create_test_worker(temporal_env, workflows=[parent, StoppedChild], activities=[]):
        handle = await temporal_env.client.start_workflow(
            _name_of(parent),
            params.model_dump(),
            id=f"spend-check-parent-{parent.__name__}",
            task_queue=_TASK_QUEUE,
        )
        if terminate:
            await _terminate_child_once_running(temporal_env.client, with_memo=with_memo)
        return await handle.result()


def _name_of(workflow_class: type) -> str:
    definition = get_workflow_definition(workflow_class)
    assert definition is not None
    return definition.name


class TestChildSpendDenial:
    @pytest.mark.asyncio
    async def test_child_billing_denied_raises_a_spend_denial(self, temporal_env: Any) -> None:
        outcome = await _run_parent(
            temporal_env, CatchingParent, ChildParams(billing_reason="wallet_depleted"), terminate=True, with_memo=True
        )

        assert outcome["error_type"] == "ChildWorkflowSpendDeniedError"
        assert outcome["billing_reason"] == "wallet_depleted"
        assert outcome["is_child_workflow_error"] is True
        assert "Billing denied child workflow 'test-spend-check-child' (spend-check-child)" in outcome["message"]
        assert "wallet_depleted" in outcome["message"]

    @pytest.mark.asyncio
    async def test_history_with_the_lookup_replays(self, temporal_env: Any) -> None:
        await _run_parent(
            temporal_env, CatchingParent, ChildParams(billing_reason="wallet_depleted"), terminate=True, with_memo=True
        )
        history = await temporal_env.client.get_workflow_handle("spend-check-parent-CatchingParent").fetch_history()

        with prepare_workflows([CatchingParent, StoppedChild], config=_test_worker_config(_TASK_QUEUE)) as prepared:
            runner = SandboxedWorkflowRunner(restrictions=get_sandbox_restrictions())
            await Replayer(workflows=prepared, workflow_runner=runner).replay_workflow(history)

    @pytest.mark.asyncio
    async def test_child_terminated_otherwise_keeps_its_error(self, temporal_env: Any) -> None:
        outcome = await _run_parent(temporal_env, CatchingParent, ChildParams(), terminate=True, with_memo=False)

        assert outcome["error_type"] == "ChildWorkflowError"
        assert outcome["billing_reason"] is None

    @pytest.mark.asyncio
    async def test_child_failing_keeps_its_error(self, temporal_env: Any) -> None:
        outcome = await _run_parent(
            temporal_env, CatchingParent, ChildParams(fail=True), terminate=False, with_memo=False
        )

        assert outcome["error_type"] == "ChildWorkflowError"
        assert outcome["billing_reason"] is None

    @pytest.mark.asyncio
    async def test_parent_not_handling_it_fails_with_the_denial(self, temporal_env: Any) -> None:
        with pytest.raises(WorkflowFailureError) as caught:
            await _run_parent(
                temporal_env,
                FailingParent,
                ChildParams(billing_reason="wallet_depleted"),
                terminate=True,
                with_memo=True,
            )

        assert isinstance(caught.value.cause, ChildWorkflowError)
        assert "Billing denied child workflow" in str(caught.value.cause)


def test_spend_denial_error_keeps_the_child_error_fields() -> None:
    child_error = ChildWorkflowError(
        "Child Workflow execution terminated",
        namespace="ns",
        workflow_id="child",
        run_id="run-1",
        workflow_type="child-type",
        initiated_event_id=5,
        started_event_id=6,
        retry_state=None,
    )

    denial = ChildWorkflowSpendDeniedError(child_error, "payment_failure")

    assert (denial.namespace, denial.workflow_id, denial.run_id, denial.workflow_type) == (
        "ns",
        "child",
        "run-1",
        "child-type",
    )
    assert (denial.initiated_event_id, denial.started_event_id) == (5, 6)
    assert denial.billing_reason == "payment_failure"
