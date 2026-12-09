import inspect
from datetime import timedelta
from http import HTTPStatus
from types import NoneType
from typing import TYPE_CHECKING, Any, Literal, Type, overload

import temporalio.workflow
from pydantic import BaseModel
from temporalio.exceptions import ChildWorkflowError
from temporalio.workflow import ChildWorkflowHandle as TemporalChildWorkflowHandle
from temporalio.workflow import ParentClosePolicy

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.definition.validation._validator import get_function_signature_type_hints
from mistralai.workflows.core.definition.workflow_definition import (
    _get_workflow_entrypoint_method,
    get_workflow_definition,
)
from mistralai.workflows.core.execution.child_spend_denial import explain_child_failure
from mistralai.workflows.core.execution.child_start_budget import charge_for, child_start_budget_var
from mistralai.workflows.core.utils.contextvars import unwrap_contextual_result
from mistralai.workflows.exceptions import ErrorCode, WorkflowsException

if TYPE_CHECKING:
    from typing import NoReturn

    from typing_extensions import deprecated

    class ChildWorkflowHandle(TemporalChildWorkflowHandle):
        """Typing-only subclass that hides Temporal-internal attributes."""

        @property
        @deprecated("temporal internal")
        def first_execution_run_id(self) -> NoReturn: ...


logger = get_logger(__name__)


def _coerce_workflow_result(return_value: Any, entrypoint_method: Any) -> Any:
    """Coerce a raw workflow result based on the entrypoint's return-type annotation.

    Handles two cases:
    - BaseModel return types are validated via model_validate
    - Primitive return types are extracted from the {"result": ...} Temporal wrapper
    """
    original_func = getattr(entrypoint_method, "__wrapped__", None)
    if original_func:
        _, return_type, _ = get_function_signature_type_hints(original_func, is_method=True)
    else:
        return_type = None

    if return_type and return_type != NoneType:
        try:
            is_base_model = inspect.isclass(return_type) and issubclass(return_type, BaseModel)
        except TypeError:
            is_base_model = False

        if is_base_model:
            return return_type.model_validate(return_value)
        elif isinstance(return_value, dict) and "result" in return_value:
            return return_value["result"]

    return return_value


_HIDDEN_ATTRS = frozenset({"first_execution_run_id"})


def _patch_child_workflow_handle(
    handle: TemporalChildWorkflowHandle,
    entrypoint_method: Any,
) -> None:
    """Patch a Temporal ChildWorkflowHandle in-place:

    1. Monkey-patch ``_resolve_success`` so that ``await handle`` returns the
       same unwrapped + coerced value as the ``wait=True`` path.
    2. Monkey-patch ``__getattribute__`` to hide Temporal-internal attributes
       (e.g. ``first_execution_run_id``) from consumers.

    NOTE: Relies on Temporal's private ``_resolve_success`` method.
    """
    original_resolve = handle._resolve_success  # type: ignore[attr-defined]

    def _coercing_resolve(result: Any) -> None:
        _, unwrapped = unwrap_contextual_result(result)
        original_resolve(_coerce_workflow_result(unwrapped, entrypoint_method))

    handle._resolve_success = _coercing_resolve  # type: ignore[attr-defined]

    original_getattribute = type(handle).__getattribute__

    def _guarded_getattribute(self: Any, name: str) -> Any:
        if name in _HIDDEN_ATTRS:
            raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")
        return original_getattribute(self, name)

    handle.__class__ = type(
        handle.__class__.__name__,
        (handle.__class__,),
        {"__getattribute__": _guarded_getattribute},
    )


def get_execution_id() -> str | None:
    if temporalio.workflow.in_workflow():
        return temporalio.workflow.info().workflow_id
    else:
        return None


def _raise_if_outside_workflow(function_name: str) -> None:
    if not temporalio.workflow.in_workflow():
        # A caller's mistake, not a server failure: 400 keeps it out of 5xx alerting and retries.
        raise WorkflowsException(
            code=ErrorCode.CHILD_WORKFLOW_OUTSIDE_WORKFLOW,
            status=HTTPStatus.BAD_REQUEST,
            message=f"{function_name} can only be called from workflow code: SDK v4 removed running workflows "
            'directly (see "Migrating from v3 to v4" in the SDK migration guide).',
        )


@overload
async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: Literal[True] = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
) -> Any: ...


@overload
async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: Literal[False] = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
) -> "ChildWorkflowHandle": ...


@overload
async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: bool = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
) -> Any: ...


async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = None,
    execution_id: str | None = None,
    wait: bool = True,
    parent_close_policy: ParentClosePolicy | None = None,
) -> Any:
    """Execute a workflow as a child workflow of the current workflow. Must be called from workflow code.

    Args:
        workflow (Type): The child workflow class to execute. (must be decorated with @define)
        params (BaseModel): The parameters to pass to the child workflow. (must be a BaseModel)
        execution_timeout (timedelta | None, optional): The maximum time the child workflow can run.
                                                 Defaults to the workflow's declared execution_timeout
                                                 from @workflow.define (itself 1 hour if unset).
        execution_id (str | None, optional): The child workflow id to use. If None, a random id will be generated.
        wait (bool, optional): If True (default), wait for the child workflow to complete and return the result.
                               If False, return a ChildWorkflowHandle immediately.
        parent_close_policy (ParentClosePolicy | None, optional): Policy for the child when the parent closes.
                             Defaults to TERMINATE when wait=True, ABANDON when wait=False.

    Returns:
        Any: The return value of the child workflow (wait=True), or a ChildWorkflowHandle (wait=False).

    Raises:
        WorkflowsException: With code ``CHILD_WORKFLOW_OUTSIDE_WORKFLOW`` when called outside workflow code,
            including from inside an activity.
        ChildWorkflowSpendDeniedError: With wait=True, when Billing denied the child before any worker ran it.
            It is a ``ChildWorkflowError``, like the error of any other failed child.
    """
    _raise_if_outside_workflow(f"execute_workflow() to start '{workflow.__name__}' as a child workflow")

    workflow_definition = get_workflow_definition(workflow)
    if not workflow_definition:
        raise WorkflowsException(
            code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
            message=f"{workflow} class must be decorated with @workflow.define",
        )

    if execution_timeout is None:
        execution_timeout = workflow_definition.execution_timeout

    entrypoint_method = _get_workflow_entrypoint_method(workflow)
    if not entrypoint_method:
        raise WorkflowsException(
            code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
            message=f"{workflow} class must have an entrypoint method decorated with @workflow.entrypoint",
        )

    if parent_close_policy is None:
        parent_close_policy = ParentClosePolicy.TERMINATE if wait else ParentClosePolicy.ABANDON

    # Ensure old and new child workflow batching strategies are used consistently:
    # - workflows started under the old (ungated) code replay through
    #   the old path and still match their history (all starts in one task)
    # - new runs split large payloads in chunks (and ONLY run that new path)
    # See https://ruby.temporal.io/Temporalio/Workflow.html#patched-class_method
    if temporalio.workflow.patched("child-start-cumulative-budget"):
        # Charge the pre-codec serialized size so safety does not depend on worker codec
        # configuration. A single oversized input consumes the full budget and runs alone.
        charge = charge_for(len(params.model_dump_json().encode()))
        budget = child_start_budget_var.get()
        if budget is not None:
            await budget.acquire(charge)
    else:
        charge = 0
        budget = None
    try:
        handle = await temporalio.workflow.start_child_workflow(
            workflow_definition.name,
            params.model_dump(),
            execution_timeout=execution_timeout,
            result_type=dict,
            id=execution_id,
            parent_close_policy=parent_close_policy,
        )
    finally:
        if budget is not None:
            budget.release(charge)
    if not wait:
        _patch_child_workflow_handle(handle, entrypoint_method)
        return handle

    try:
        return_value = await handle
    except ChildWorkflowError as error:
        explained = await explain_child_failure(error)
        if explained is error:
            raise
        raise explained from error.cause

    _, return_value = unwrap_contextual_result(return_value)

    return _coerce_workflow_result(return_value, entrypoint_method)
