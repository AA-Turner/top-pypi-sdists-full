from __future__ import annotations

from typing import Any

import pytest
from temporalio.client import Client
from temporalio.converter import DataConverter, PayloadConverter
from temporalio.testing import WorkflowEnvironment

from mistralai.workflows.core.definition.workflow_definition import get_workflow_definition
from mistralai.workflows.core.temporal.context_handler_interceptor import ContextHandlerInterceptor
from mistralai.workflows.core.tracing.utils import CUSTOM_TRACING_ATTRIBUTES
from mistralai.workflows.models import PayloadMetadataKeys

from .encrypted_worker import FULL, worker_encoding
from .fixtures_continue_as_new import MemoContinueAsNewWorkflow, MemoParams
from .utils import create_test_worker, initial_arg

_TRACING = {"team": "workflows"}


def _abraxas_start_memo() -> dict[str, Any]:
    """The start memo abraxas writes: tracing attributes flagged to skip the worker codec."""
    tracing = PayloadConverter.default.to_payload(_TRACING)
    tracing.metadata[PayloadMetadataKeys.IS_UNENCODED_MEMO] = bytes(True)
    return {CUSTOM_TRACING_ATTRIBUTES: tracing, "other": "start"}


class TestContinueAsNewMemo:
    @pytest.mark.parametrize(
        ("params", "expected"),
        [
            pytest.param(
                MemoParams(memo={"state": [1, 2]}),
                {CUSTOM_TRACING_ATTRIBUTES: _TRACING, "other": "start", "state": [1, 2]},
                id="memo_adds_to_start_memo",
            ),
            pytest.param(
                MemoParams(memo={"state": [1, 2]}, via_temporalio=True),
                {CUSTOM_TRACING_ATTRIBUTES: _TRACING, "other": "start", "state": [1, 2]},
                id="temporalio_memo_adds_to_start_memo",
            ),
            pytest.param(
                MemoParams(memo={"other": "caller"}),
                {CUSTOM_TRACING_ATTRIBUTES: _TRACING, "other": "caller"},
                id="caller_overrides_start_entry",
            ),
            pytest.param(
                MemoParams(memo={"state": 1}, upsert={"upserted": 1, "other": None}),
                {CUSTOM_TRACING_ATTRIBUTES: _TRACING, "other": "start", "state": 1},
                id="upserts_are_not_carried",
            ),
        ],
    )
    @pytest.mark.asyncio
    async def test_memo_merges_over_the_start_memo_and_keeps_it_readable_without_the_key(
        self, params: MemoParams, expected: dict[str, Any]
    ) -> None:
        with worker_encoding(FULL) as encoding:
            async with (
                await WorkflowEnvironment.start_time_skipping(data_converter=encoding.data_converter) as env,
                create_test_worker(
                    env, workflows=[MemoContinueAsNewWorkflow], interceptors=[ContextHandlerInterceptor()]
                ),
            ):
                handle = await env.client.start_workflow(
                    get_workflow_definition(MemoContinueAsNewWorkflow).name,
                    initial_arg(params.model_dump()),
                    id="test-continue-as-new-memo",
                    task_queue="test-task-queue",
                    memo=_abraxas_start_memo(),
                )
                result = await handle.result()
                keyless = Client(**{**env.client.config(), "data_converter": DataConverter.default})
                description = await keyless.get_workflow_handle(handle.id).describe()

        assert result.payload["result"] == expected
        assert await description.memo_value(CUSTOM_TRACING_ATTRIBUTES) == _TRACING
