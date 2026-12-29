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
from mistralai.workflows.protocol.v1.workflow import validate_deployment_name

if TYPE_CHECKING:
    from typing import NoReturn

    from typing_extensions import deprecated

    class ChildWorkflowHandle(TemporalChildWorkflowHandle):
        """Typing-only subclass that hides Temporal-internal attributes."""

        @property
        @deprecated("temporal internal")
        def first_execution_run_id(self) -> NoReturn: ...


logger = get_logger(__name__)


def _extract_return_type(entrypoint_method: Any) -> Any:
    original_func = getattr(entrypoint_method, "__wrapped__", None)
    if original_func:
        _, return_type, _ = get_function_signature_type_hints(original_func, is_method=True)
        return return_type
    return None


def _coerce_result_for_type(return_value: Any, return_type: Any) -> Any:
    """Coerce a raw workflow result based on an expected return type.

    Handles two cases:
    - BaseModel return types are validated via model_validate
    - Primitive return types are extracted from the {"result": ...} Temporal wrapper
    """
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


def _coerce_workflow_result(return_value: Any, entrypoint_method: Any) -> Any:
    """Coerce a raw workflow result based on the entrypoint's return-type annotation."""
    return _coerce_result_for_type(return_value, _extract_return_type(entrypoint_method))


_HIDDEN_ATTRS = frozenset({"first_execution_run_id"})


def _patch_child_workflow_handle(
    handle: TemporalChildWorkflowHandle,
    return_type: Any,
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
        original_resolve(_coerce_result_for_type(unwrapped, return_type))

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


_UNSET: Any = object()


@overload
async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: Literal[True] = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
    *,
    deployment_name: str | None = ...,
    result_type: Any = ...,
) -> Any: ...


@overload
async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: Literal[False] = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
    *,
    deployment_name: str | None = ...,
    result_type: Any = ...,
) -> "ChildWorkflowHandle": ...


@overload
async def execute_workflow(
    workflow: Type,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: bool = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
    *,
    deployment_name: str | None = ...,
    result_type: Any = ...,
) -> Any: ...


@overload
async def execute_workflow(
    workflow: str,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: Literal[True] = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
    *,
    deployment_name: str | None = ...,
    result_type: Any,
) -> Any: ...


@overload
async def execute_workflow(
    workflow: str,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: Literal[False] = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
    *,
    deployment_name: str | None = ...,
    result_type: Any,
) -> "ChildWorkflowHandle": ...


@overload
async def execute_workflow(
    workflow: str,
    params: BaseModel,
    execution_timeout: timedelta | None = ...,
    execution_id: str | None = ...,
    wait: bool = ...,
    parent_close_policy: ParentClosePolicy | None = ...,
    *,
    deployment_name: str | None = ...,
    result_type: Any,
) -> Any: ...


async def execute_workflow(
    workflow: Type | str,
    params: BaseModel,
    execution_timeout: timedelta | None = None,
    execution_id: str | None = None,
    wait: bool = True,
    parent_close_policy: ParentClosePolicy | None = None,
    *,
    deployment_name: str | None = None,
    result_type: Any = _UNSET,
) -> Any:
    """Execute a workflow as a child workflow of the current workflow. Must be called from workflow code.

    Args:
        workflow (Type | str): The child workflow class (decorated with ``@workflow.define``) or its registered
            workflow name. Passing a name string avoids importing another deployment's workflow module (and its
            global ``@activity`` registrations) onto the parent worker, and requires ``result_type``.
        params (BaseModel): The parameters to pass to the child workflow. (must be a BaseModel)
        execution_timeout (timedelta | None, optional): The maximum time the child workflow can run.
                                                 Defaults to the workflow's declared execution_timeout
                                                 from @workflow.define (itself 1 hour if unset), or 1 hour
                                                 when ``workflow`` is passed as a name string (overriding any
                                                 longer timeout declared on the target unless passed explicitly).
        execution_id (str | None, optional): The child workflow id to use. If None, a random id will be generated.
        wait (bool, optional): If True (default), wait for the child workflow to complete and return the result.
                               If False, return a ChildWorkflowHandle immediately.
        parent_close_policy (ParentClosePolicy | None, optional): Policy for the child when the parent closes.
                             Defaults to TERMINATE when wait=True, ABANDON when wait=False.
        deployment_name (str | None, optional): Target deployment in the same namespace to run the child workflow on.
            Defaults to the parent workflow's deployment when None. Workers on the target deployment must share the
            same payload encryption key and offload storage configuration as the parent, or the child will not be able
            to decode its input.
        result_type (Any, optional): Expected return type used to coerce the child's result (Pydantic BaseModel
            validation or primitive unwrapping). Required when ``workflow`` is a name string (pass ``None`` if the
            child returns nothing); inferred from the entrypoint annotation when ``workflow`` is a class.

    Returns:
        Any: The return value of the child workflow (wait=True), or a ChildWorkflowHandle (wait=False).

    Raises:
        WorkflowsException: With code ``CHILD_WORKFLOW_OUTSIDE_WORKFLOW`` when called outside workflow code,
            including from inside an activity, or ``WORKFLOW_DEFINITION_ERROR`` for invalid workflow/deployment names
            or missing ``result_type`` with a string workflow name.
        ChildWorkflowSpendDeniedError: With wait=True, when Billing denied the child before any worker ran it.
            It is a ``ChildWorkflowError``, like the error of any other failed child.
    """
    label = workflow if isinstance(workflow, str) else workflow.__name__
    _raise_if_outside_workflow(f"execute_workflow() to start '{label}' as a child workflow")

    if isinstance(workflow, str):
        if not workflow:
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                status=HTTPStatus.BAD_REQUEST,
                message="workflow name must be a non-empty string",
            )
        if result_type is _UNSET:
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                status=HTTPStatus.BAD_REQUEST,
                message="result_type is required when starting a child workflow by name "
                "(pass result_type=None if the workflow returns nothing)",
            )
        workflow_name = workflow
        effective_timeout = execution_timeout if execution_timeout is not None else timedelta(hours=1)
        effective_return_type = result_type
    else:
        workflow_definition = get_workflow_definition(workflow)
        if not workflow_definition:
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                status=HTTPStatus.BAD_REQUEST,
                message=f"{workflow} class must be decorated with @workflow.define",
            )
        entrypoint_method = _get_workflow_entrypoint_method(workflow)
        if not entrypoint_method:
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                status=HTTPStatus.BAD_REQUEST,
                message=f"{workflow} class must have an entrypoint method decorated with @workflow.entrypoint",
            )
        workflow_name = workflow_definition.name
        effective_timeout = (
            execution_timeout if execution_timeout is not None else workflow_definition.execution_timeout
        )
        effective_return_type = _extract_return_type(entrypoint_method) if result_type is _UNSET else result_type

    if deployment_name is not None:
        try:
            validate_deployment_name(deployment_name)
        except ValueError as exc:
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                status=HTTPStatus.BAD_REQUEST,
                message=str(exc),
            ) from exc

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
            workflow_name,
            params.model_dump(),
            execution_timeout=effective_timeout,
            result_type=dict,
            id=execution_id,
            task_queue=deployment_name,
            parent_close_policy=parent_close_policy,
        )
    finally:
        if budget is not None:
            budget.release(charge)
    if not wait:
        _patch_child_workflow_handle(handle, effective_return_type)
        return handle

    try:
        return_value = await handle
    except ChildWorkflowError as error:
        explained = await explain_child_failure(error)
        if explained is error:
            raise
        raise explained from error.cause

    _, return_value = unwrap_contextual_result(return_value)

    return _coerce_result_for_type(return_value, effective_return_type)
