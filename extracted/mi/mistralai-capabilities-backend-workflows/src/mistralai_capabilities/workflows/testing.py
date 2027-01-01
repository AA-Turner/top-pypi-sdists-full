"""Run a workflow awaited outside a worker in process, as ``mistralai-workflows`` 3 did.

SDK 4 refuses a workflow's entrypoint, and ``execute_workflow``, called outside workflow code
(``child_workflow_outside_workflow``). A test that drives a run in process, its activities over
in-memory seams, gets v3's behaviour back from ``run_workflows_inline``. Loaded as a pytest plugin
(``-p mistralai_capabilities.workflows.testing``, as ``worker:test`` does), this module applies it to
every test; the ``testing`` capability's root conftest applies it under the same fixture name.
"""

import sys
from typing import Any

import pytest
import temporalio.workflow
from mistralai.workflows.core import workflow as sdk_workflow
from mistralai.workflows.core.execution import workflow_execution
from mistralai.workflows.exceptions import ErrorCode, WorkflowsException

__all__ = ["run_workflows_inline"]


def run_workflows_inline(monkeypatch: pytest.MonkeyPatch) -> None:
    """Lift the entrypoint guard, and run ``execute_workflow`` outside a workflow in place.

    The child's entrypoint runs with the same arguments and result as v3. A fire-and-forget child
    (``wait=False``) outside a workflow still raises, as it did in v3: it has no handle to return.
    Inside a workflow (a test worker), it starts a real child. A test that wants SDK 4's own
    behaviour runs the workflow on ``mistralai.workflows.testing.create_test_worker``.
    """
    start_child = workflow_execution.execute_workflow

    async def execute_workflow(workflow: Any, params: Any = None, *args: Any, **options: Any) -> Any:
        if temporalio.workflow.in_workflow() or not options.get("wait", True):
            return await start_child(workflow, params, *args, **options)
        entrypoint = workflow_execution._get_workflow_entrypoint_method(workflow)
        if entrypoint is None:
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                message=f"{workflow} class must have an entrypoint method decorated with @workflow.entrypoint",
            )
        result = await entrypoint(workflow(), params.model_dump())
        return workflow_execution._coerce_workflow_result(result, entrypoint)

    monkeypatch.setattr(sdk_workflow, "_raise_if_outside_workflow", lambda _call: None)
    # Every module that bound the SDK's function, `mistralai.workflows` itself included.
    for module in list(sys.modules.values()):
        try:
            bound = getattr(module, "execute_workflow", None)
        except Exception:  # a module's own __getattr__ may raise anything
            continue
        if bound is start_child:
            monkeypatch.setattr(module, "execute_workflow", execute_workflow)


@pytest.fixture(autouse=True)
def _workflows_run_inline_outside_a_worker(monkeypatch: pytest.MonkeyPatch) -> None:
    run_workflows_inline(monkeypatch)
