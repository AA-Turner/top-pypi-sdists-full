from __future__ import annotations

from typing import Any

import pytest
from temporalio.client import WorkflowFailureError
from temporalio.exceptions import ApplicationError
from temporalio.testing import WorkflowEnvironment

from mistralai.workflows.core.config.config import PayloadEncryptionConfig
from mistralai.workflows.core.temporal.context_handler_interceptor import ContextHandlerInterceptor

from .encrypted_worker import FULL, worker_encoding
from .fixtures_workflow_hooks import (
    ENCRYPTED_SECRET,
    SECRET,
    CarriedStateWorkflow,
    CarryParams,
    EntrypointReturnedHookWorkflow,
    HookParams,
)
from .test_full_encryption import PARTIAL
from .utils import create_test_worker, initial_arg


class TestEntrypointReturnedHook:
    """The hook runs once the entrypoint returns, not when it raises or continues as new."""

    @pytest.mark.parametrize(
        ("mode", "failure"),
        [
            pytest.param("return", "hook ran", id="runs_after_return"),
            pytest.param("raise", "body failed", id="skipped_on_exception"),
            pytest.param("continue_as_new", "body failed", id="skipped_on_continue_as_new"),
        ],
    )
    @pytest.mark.asyncio
    async def test_hook(self, temporal_env: Any, mode: str, failure: str) -> None:
        async with create_test_worker(temporal_env, workflows=[EntrypointReturnedHookWorkflow]):
            with pytest.raises(WorkflowFailureError) as exc_info:
                await temporal_env.client.execute_workflow(
                    "test-entrypoint-returned-hook",
                    HookParams(mode=mode).model_dump(),  # type: ignore[arg-type]
                    id=f"test-entrypoint-returned-hook-{mode}",
                    task_queue="test-task-queue",
                )

        assert isinstance(exc_info.value.cause, ApplicationError)
        assert exc_info.value.cause.message == failure


class TestCarriedState:
    """Every continue-as-new carries the instance's state into the next run's input, through the worker's codec."""

    @pytest.mark.parametrize("via_temporalio", [False, True], ids=["sdk", "temporalio"])
    @pytest.mark.parametrize("encryption", [FULL, PARTIAL], ids=["full", "partial"])
    @pytest.mark.asyncio
    async def test_next_run_restores_the_carried_state(
        self, via_temporalio: bool, encryption: PayloadEncryptionConfig, request: pytest.FixtureRequest
    ) -> None:
        params = CarryParams(via_temporalio=via_temporalio, secret=ENCRYPTED_SECRET)
        workflow_id = f"test-carried-state-{request.node.callspec.id}"
        with worker_encoding(encryption) as encoding:
            async with (
                await WorkflowEnvironment.start_time_skipping(data_converter=encoding.data_converter) as env,
                create_test_worker(env, workflows=[CarriedStateWorkflow], interceptors=[ContextHandlerInterceptor()]),
            ):
                result = await env.client.execute_workflow(
                    "test-carried-state", initial_arg(params.model_dump()), id=workflow_id, task_queue="test-task-queue"
                )
                continued_run = await env.client.get_workflow_handle(workflow_id).fetch_history()

        result = result.payload["result"]
        assert result["restored"] == {
            "from": result["continued_run_id"],
            "secret": ENCRYPTED_SECRET,
        }
        # Both the input's and the carried state's encrypted fields stay encrypted in the continued run's input.
        assert not any(SECRET.encode() in event.SerializeToString() for event in continued_run.events)
