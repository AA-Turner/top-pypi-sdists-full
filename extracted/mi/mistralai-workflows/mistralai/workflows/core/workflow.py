import inspect
from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import WRAPPER_ASSIGNMENTS, wraps
from random import Random
from typing import TYPE_CHECKING, Any, Awaitable, Callable, Iterator, List, Literal, Type, TypeVar, overload
from uuid import UUID

import temporalio.workflow
from pydantic import BaseModel
from temporalio.workflow import ContinueAsNewVersioningBehavior, ParentClosePolicy

from mistralai.workflows.core._logger import get_logger

if TYPE_CHECKING:
    from mistralai.workflows.core.execution import workflow_execution

from mistralai.workflows.core._registration.search_key_ingestion import (
    SearchKeyBuilder,
    SearchKeyValue,
    discard_search_keys,
    ingest_search_keys,
    save_built_search_keys,
)
from mistralai.workflows.core._registration.search_keys import split_search_key_entries, validate_search_key_paths
from mistralai.workflows.core.config.config import (
    RESERVED_QUERY_NAMES,
    RESERVED_UPDATE_NAMES,
    get_workflow_decorator_config,
)
from mistralai.workflows.core.definition._workflow_preparation import (
    WorkflowDecoratorMetadata,
    build_temporal_definition_config,
    ensure_temporal_workflow_definition,
)
from mistralai.workflows.core.definition.validation._parameter_conversion import (
    convert_query_update_result_to_temporal_format,
    convert_result_to_temporal_format,
    resolve_handler_args,
    resolve_params_with_defaults,
    user_args_from_model,
)
from mistralai.workflows.core.definition.validation._schema_generator import (
    generate_pydantic_model_from_params,
    generate_pydantic_model_from_return_type,
)
from mistralai.workflows.core.definition.validation._validator import (
    get_function_signature_type_hints,
    raise_if_function_has_invalid_signature,
    validate_query_handler_signature,
    validate_signal_handler_signature,
    validate_update_handler_signature,
)
from mistralai.workflows.core.definition.workflow_definition import (
    _get_workflow_entrypoint_method,
    set_workflow_definition,
    set_workflow_entrypoint,
    set_workflow_search_key_info,
)
from mistralai.workflows.core.execution.workflow_execution import (  # noqa: F401 - used in static methods below
    _UNSET,
    _raise_if_outside_workflow,
    execute_workflow,
)
from mistralai.workflows.core.logging import extract_error_context
from mistralai.workflows.core.sandbox import log_if_sandbox_restriction_error
from mistralai.workflows.core.tracing.utils import (
    set_otel_trace_id_in_current_workflow_execution,
)
from mistralai.workflows.core.workflow_hooks import ENTRYPOINT_RETURNED_HOOK
from mistralai.workflows.exceptions import ErrorCode, WorkflowsException
from mistralai.workflows.models import (
    QueryDefinition,
    SignalDefinition,
    UpdateDefinition,
    WorkflowSpec,
)

logger = get_logger(__name__)

ClassType = TypeVar("ClassType", bound=Type)
T = TypeVar("T")

# Exclude __annotations__ and __annotate__ from @wraps to prevent Temporal from
# seeing the original function's signature. The wrapper replaces the user's
# multi-arg signature (e.g. `run(self, name: str)`) with a single-dict signature
# (`run(self, params: dict)`), and Temporal must see the wrapper's annotations.
# Python 3.14 (PEP 649) adds __annotate__ to WRAPPER_ASSIGNMENTS; if copied,
# it causes __annotations__ to be lazily recomputed from the original function,
# defeating the __annotations__ exclusion.
_WRAPS_ASSIGNED = tuple(a for a in WRAPPER_ASSIGNMENTS if a not in ("__annotations__", "__annotate__"))

_registered_workflows: List[Type] = []


def get_all_registered_workflows() -> List[Type]:
    """Return all workflow classes registered via @workflow.define."""
    return _registered_workflows.copy()


@dataclass
class _HandlerMetadata:
    """Metadata stored on handler wrappers for runtime parameter conversion."""

    input_model: Type[BaseModel]
    user_params_dict: dict[str, Type]
    original_func: Callable
    has_kwargs: bool = False
    is_internal: bool = False


class workflow:
    @staticmethod
    def define(
        name: str,
        *,
        is_technical: bool = False,
        enforce_determinism: bool | None = None,
        execution_timeout: timedelta = timedelta(hours=1),
        on_behalf_of: bool = False,
        search_keys: Sequence[str | SearchKeyBuilder] | None = None,
    ) -> Callable[[ClassType], ClassType]:
        """Decorator to define a workflow class.

        This decorator registers a class as a Mistral workflow. The class must have exactly one method
        decorated with @workflow.entrypoint to serve as the workflow's main execution logic.

        Args:
            name: The workflow name used for identification and execution. Required.
            search_keys: Optional dot paths into the entrypoint input whose values are extracted at
                runtime and stored as searchable execution metadata. Paths are rooted at the
                input model (e.g. "id", "customer.name") and multi-parameter entrypoints root at the
                parameter name (e.g. "payload.id"). Only direct attribute access is supported and paths
                are validated at import/startup. At most 20 keys may be declared, and each extracted
                value is truncated to 8192 characters. WARNING: the extracted values are stored
                UNENCRYPTED to be searchable! Do not declare search keys over sensitive fields.

                An entry may also be a key builder: a function returning a mapping of search key
                to value, persisted before the entrypoint body runs. It receives the validated
                input, the same object dot paths are rooted at: the input model itself for a
                single model parameter, a root model for a bare union of models, otherwise a
                model whose fields are the parameter names.
                It runs inside the workflow, so it must be deterministic and must not mutate its
                input, which the entrypoint receives too. Adding one to a
                deployed workflow breaks the replay of its running executions. Its keys count
                toward the 20-key limit. Unlike a dot path, whose failures are logged and
                skipped, a builder that raises, sets a key another entry already sets, or whose
                keys are not persisted fails the execution.

        Returns:
            A decorator function that transforms the class into a Mistral workflow.

        Raises:
            WorkflowsException: If name is not provided or if the class is not valid.

        Example:
            @workflow.define(name="my_workflow")
            class MyWorkflow:
                @workflow.entrypoint
                async def run(self, input: str) -> str:
                    return f"Processed: {input}"
        """

        def decorator(cls_type: ClassType) -> ClassType:
            decorator_config = get_workflow_decorator_config()
            actual_name = name
            if decorator_config.workflow_name_prefix:
                actual_name = f"{decorator_config.workflow_name_prefix}{actual_name}"

            if not inspect.isclass(cls_type):
                raise WorkflowsException(
                    code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                    message=f"@workflow.define only supports classes, got {type(cls_type)}",
                )

            original_run_method = _get_workflow_entrypoint_method(cls_type)

            if not original_run_method:
                raise WorkflowsException(
                    code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                    message=(
                        f"Workflow class {cls_type} must have an entrypoint method. "
                        f"Use @workflow.entrypoint on one method in the class {cls_type}"
                    ),
                )

            user_method_name = original_run_method.__name__
            user_params_dict, return_type, _ = get_function_signature_type_hints(original_run_method, is_method=True)

            input_model = generate_pydantic_model_from_params(
                original_run_method.__name__, user_params_dict, func=original_run_method
            )
            output_model = generate_pydantic_model_from_return_type(original_run_method.__name__, return_type)

            search_key_entries = split_search_key_entries(search_keys or (), workflow_name=actual_name)
            if search_key_entries.paths:
                validate_search_key_paths(input_model, search_key_entries.paths, workflow_name=actual_name)

            @wraps(original_run_method, assigned=_WRAPS_ASSIGNED)
            async def run(self: Any, params: dict | None = None) -> Any:
                _raise_if_outside_workflow(f"{cls_type.__name__}.{user_method_name}()")

                try:
                    set_otel_trace_id_in_current_workflow_execution()
                except Exception as exc:
                    logger.warning(
                        "Failed to set otel trace id in current workflow execution",
                        **extract_error_context(exc),
                    )

                validated_params = resolve_params_with_defaults(params, tuple(user_params_dict), input_model)
                actual_args = user_args_from_model(validated_params, user_params_dict)

                if search_key_entries.builders:
                    await save_built_search_keys(
                        search_key_entries.builders, validated_params, search_key_entries.paths
                    )

                try:
                    result = await original_run_method(self, *actual_args)
                except Exception as e:
                    log_if_sandbox_restriction_error(e, context="execution")
                    raise

                on_returned = getattr(self, ENTRYPOINT_RETURNED_HOOK, None)
                if on_returned is not None:
                    on_returned()

                return convert_result_to_temporal_format(result, output_model)

            run.__qualname__ = f"{cls_type.__name__}.{user_method_name}"

            wrapped_run = temporalio.workflow.run(run)

            setattr(cls_type, user_method_name, wrapped_run)

            collected_signals: List[SignalDefinition] = []
            collected_queries: List[QueryDefinition] = []
            collected_updates: List[UpdateDefinition] = []

            for _, method_obj in inspect.getmembers(cls_type, predicate=inspect.isfunction):
                if hasattr(method_obj, "__wf_signal_def"):
                    collected_signals.append(getattr(method_obj, "__wf_signal_def"))
                elif hasattr(method_obj, "__wf_query_def"):
                    collected_queries.append(getattr(method_obj, "__wf_query_def"))
                elif hasattr(method_obj, "__wf_update_def"):
                    collected_updates.append(getattr(method_obj, "__wf_update_def"))

            # Sort for deterministic order to ensure consistent schema generation across runs
            collected_signals.sort(key=lambda s: s.name)
            collected_queries.sort(key=lambda q: q.name)
            collected_updates.sort(key=lambda u: u.name)

            actual_enforce_determinism = (
                enforce_determinism if enforce_determinism is not None else decorator_config.default_enforce_determinism
            )

            # Collect plugin metadata from the class
            plugin_metadata = getattr(cls_type, "__plugin_metadata__", None) or None

            workflow_definition_obj = WorkflowSpec(
                name=actual_name,
                input_schema=input_model.model_json_schema(),
                output_schema=output_model.model_json_schema() if output_model is not None else None,
                is_technical=is_technical,
                on_behalf_of=on_behalf_of,
                signals=collected_signals,
                queries=collected_queries,
                updates=collected_updates,
                enforce_determinism=actual_enforce_determinism,
                execution_timeout=execution_timeout,
                plugin_metadata=plugin_metadata,
            )
            setattr(
                cls_type,
                "__workflows_decorator_metadata",
                WorkflowDecoratorMetadata(name=name, enforce_determinism=enforce_determinism),
            )
            set_workflow_definition(cls_type, workflow_definition_obj)
            set_workflow_search_key_info(cls_type, search_key_entries.paths, tuple(user_params_dict), input_model)

            if temporalio.workflow.unsafe.in_sandbox():
                ensure_temporal_workflow_definition(
                    cls_type,
                    build_temporal_definition_config(
                        actual_name,
                        actual_enforce_determinism,
                        decorator_config.versioning,
                    ),
                )
            else:
                _registered_workflows.append(cls_type)

            return cls_type

        return decorator

    @staticmethod
    def entrypoint(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        """Decorator to mark the workflow entrypoint method.

        Marks a method as the main execution entry point for a workflow. Every workflow class
        must have exactly one method decorated with @workflow.entrypoint. This method will be
        called when the workflow is executed on a worker. Calling the decorated workflow's
        entrypoint directly outside workflow code raises WorkflowsException. Use create_test_worker
        to execute workflows in tests.

        The entrypoint method must be async and can accept parameters (as individual typed arguments)
        and return a value. All parameters and return types should be JSON-serializable or Pydantic models.

        Args:
            func: The async method to mark as the workflow entrypoint.

        Returns:
            The decorated method.

        Raises:
            WorkflowsException: If the method signature is invalid.

        Example:
            @workflow.entrypoint
            async def run(self, user_id: str, count: int) -> dict:
                # Workflow logic here
                return {"result": "success"}
        """
        raise_if_function_has_invalid_signature(func, is_method=True)

        set_workflow_entrypoint(func)
        return func

    @staticmethod
    def signal(
        name: str | None = None,
        description: str | None = None,
    ) -> Callable[[Callable], Callable]:
        """Decorator for workflow signal handlers.

        Signals allow external systems to send data into a running workflow asynchronously.
        Signal handlers do not return values - they update workflow state or trigger actions.
        Multiple signals can be sent to a workflow while it's executing.

        Args:
            name: The signal name. If not provided, uses the method name.
            description: Optional description of what the signal does.

        Returns:
            A decorator function for the signal handler method.

        Example:
            @workflow.signal(name="approve")
            async def handle_approval(self, approved_by: str) -> None:
                self.approved = True
                self.approver = approved_by
        """

        def decorator(func: Callable) -> Callable:
            validate_signal_handler_signature(func, is_method=True)

            actual_signal_name = name or func.__name__
            user_params_dict, _, has_kwargs = get_function_signature_type_hints(func, is_method=True)
            input_model = generate_pydantic_model_from_params(
                func.__name__, user_params_dict, func=func, allow_extra=has_kwargs
            )

            meta = _HandlerMetadata(
                input_model=input_model,
                user_params_dict=user_params_dict,
                original_func=func,
                has_kwargs=has_kwargs,
            )

            @wraps(func, assigned=_WRAPS_ASSIGNED)
            async def async_wrapper(self: Any, params: dict | None = None) -> None:
                handler_meta: _HandlerMetadata = getattr(async_wrapper, "__wf_handler_meta")
                actual_args, extra_kwargs = resolve_handler_args(
                    params, handler_meta.user_params_dict, handler_meta.input_model, handler_meta.has_kwargs
                )

                if inspect.iscoroutinefunction(handler_meta.original_func):
                    await handler_meta.original_func(self, *actual_args, **extra_kwargs)
                else:
                    handler_meta.original_func(self, *actual_args, **extra_kwargs)

            @wraps(func, assigned=_WRAPS_ASSIGNED)
            def sync_wrapper(self: Any, params: dict | None = None) -> None:
                handler_meta: _HandlerMetadata = getattr(sync_wrapper, "__wf_handler_meta")
                actual_args, extra_kwargs = resolve_handler_args(
                    params, handler_meta.user_params_dict, handler_meta.input_model, handler_meta.has_kwargs
                )
                handler_meta.original_func(self, *actual_args, **extra_kwargs)

            wrapper = async_wrapper if inspect.iscoroutinefunction(func) else sync_wrapper

            signal_def = SignalDefinition(
                name=actual_signal_name,
                description=description,
                input_schema=input_model.model_json_schema(),
            )
            setattr(wrapper, "__wf_handler_meta", meta)
            setattr(wrapper, "__wf_signal_def", signal_def)

            return temporalio.workflow.signal(name=actual_signal_name)(wrapper)

        return decorator

    @staticmethod
    def query(
        name: str | None = None,
        description: str | None = None,
        _internal: bool = False,
    ) -> Callable[[Callable], Callable]:
        """Decorator for workflow query handlers.

        Queries allow external systems to read the current state of a running workflow synchronously.
        Query handlers must not modify workflow state - they are read-only operations.
        They return values immediately based on the current workflow state.

        Args:
            name: The query name. If not provided, uses the method name.
            description: Optional description of what the query returns.
            _internal: Internal flag for framework-reserved handlers.

        Returns:
            A decorator function for the query handler method.

        Example:
            @workflow.query(name="get_status")
            def get_current_status(self) -> str:
                return self.current_status
        """

        def decorator(func: Callable) -> Callable:
            validate_query_handler_signature(func, is_method=True)

            actual_query_name = name or func.__name__

            if not _internal and actual_query_name in RESERVED_QUERY_NAMES:
                raise ValueError(
                    f"Query name '{actual_query_name}' is reserved by the framework. "
                    f"Reserved query names: {', '.join(sorted(RESERVED_QUERY_NAMES))}"
                )

            user_params_dict, return_type, has_kwargs = get_function_signature_type_hints(func, is_method=True)
            input_model = generate_pydantic_model_from_params(
                func.__name__, user_params_dict, func=func, allow_extra=has_kwargs
            )
            output_model = generate_pydantic_model_from_return_type(func.__name__, return_type)

            meta = _HandlerMetadata(
                input_model=input_model,
                user_params_dict=user_params_dict,
                original_func=func,
                has_kwargs=has_kwargs,
                is_internal=_internal,
            )

            @wraps(func, assigned=_WRAPS_ASSIGNED)
            def wrapper(self: Any, params: dict | None = None) -> Any:
                handler_meta: _HandlerMetadata = getattr(wrapper, "__wf_handler_meta")
                actual_args, extra_kwargs = resolve_handler_args(
                    params, handler_meta.user_params_dict, handler_meta.input_model, handler_meta.has_kwargs
                )

                result = handler_meta.original_func(self, *actual_args, **extra_kwargs)
                return convert_query_update_result_to_temporal_format(result, output_model)

            query_def = QueryDefinition(
                name=actual_query_name,
                description=description,
                input_schema=input_model.model_json_schema(),
                output_schema=output_model.model_json_schema() if output_model else None,
            )
            setattr(wrapper, "__wf_handler_meta", meta)
            setattr(wrapper, "__wf_query_def", query_def)

            return temporalio.workflow.query(name=actual_query_name)(wrapper)

        return decorator

    @staticmethod
    def update(
        name: str | None = None,
        description: str | None = None,
        _internal: bool = False,
    ) -> Callable[[Callable], Callable]:
        """Decorator for workflow update handlers.

        Updates are similar to signals but they return a value and can be waited on.
        Unlike signals (fire-and-forget), updates provide synchronous feedback to the caller.
        They can modify workflow state and return the result of that modification.

        Args:
            name: The update name. If not provided, uses the method name.
            description: Optional description of what the update does.
            _internal: Internal flag for framework-reserved handlers.

        Returns:
            A decorator function for the update handler method.

        Example:
            @workflow.update(name="set_priority")
            async def update_priority(self, new_priority: int) -> dict:
                old = self.priority
                self.priority = new_priority
                return {"old": old, "new": new_priority}
        """

        def decorator(func: Callable) -> Callable:
            validate_update_handler_signature(func, is_method=True)

            actual_update_name = name or func.__name__

            if not _internal and actual_update_name in RESERVED_UPDATE_NAMES:
                raise ValueError(
                    f"Update name '{actual_update_name}' is reserved by the framework. "
                    f"Reserved update names: {', '.join(sorted(RESERVED_UPDATE_NAMES))}"
                )

            user_params_dict, return_type, has_kwargs = get_function_signature_type_hints(func, is_method=True)
            input_model = generate_pydantic_model_from_params(
                func.__name__, user_params_dict, func=func, allow_extra=has_kwargs
            )
            output_model = generate_pydantic_model_from_return_type(func.__name__, return_type)

            meta = _HandlerMetadata(
                input_model=input_model,
                user_params_dict=user_params_dict,
                original_func=func,
                has_kwargs=has_kwargs,
                is_internal=_internal,
            )

            @wraps(func, assigned=_WRAPS_ASSIGNED)
            async def async_wrapper(self: Any, params: dict | None = None) -> Any:
                handler_meta: _HandlerMetadata = getattr(async_wrapper, "__wf_handler_meta")
                actual_args, extra_kwargs = resolve_handler_args(
                    params, handler_meta.user_params_dict, handler_meta.input_model, handler_meta.has_kwargs
                )

                result = await handler_meta.original_func(self, *actual_args, **extra_kwargs)
                return convert_query_update_result_to_temporal_format(result, output_model)

            @wraps(func, assigned=_WRAPS_ASSIGNED)
            def sync_wrapper(self: Any, params: dict | None = None) -> Any:
                handler_meta: _HandlerMetadata = getattr(sync_wrapper, "__wf_handler_meta")
                actual_args, extra_kwargs = resolve_handler_args(
                    params, handler_meta.user_params_dict, handler_meta.input_model, handler_meta.has_kwargs
                )

                result = handler_meta.original_func(self, *actual_args, **extra_kwargs)
                return convert_query_update_result_to_temporal_format(result, output_model)

            wrapper = async_wrapper if inspect.iscoroutinefunction(func) else sync_wrapper

            update_def = UpdateDefinition(
                name=actual_update_name,
                description=description,
                input_schema=input_model.model_json_schema(),
                output_schema=output_model.model_json_schema() if output_model else None,
            )
            setattr(wrapper, "__wf_handler_meta", meta)
            setattr(wrapper, "__wf_update_def", update_def)

            return temporalio.workflow.update(name=actual_update_name)(wrapper)

        return decorator

    @staticmethod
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

    @staticmethod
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
    ) -> "workflow_execution.ChildWorkflowHandle": ...

    @staticmethod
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

    @staticmethod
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

    @staticmethod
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
    ) -> "workflow_execution.ChildWorkflowHandle": ...

    @staticmethod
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

    @staticmethod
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
            workflow: The workflow class (decorated with ``@workflow.define``) or its registered
                workflow name. Passing a name string avoids importing another deployment's workflow
                module (and its global ``@activity`` registrations) onto the parent worker, and
                requires ``result_type``.
            params: The parameters to pass to the workflow (must be a BaseModel).
            execution_timeout: The maximum time the workflow can run. Defaults to the workflow's
                declared execution_timeout from @workflow.define (itself 1 hour if unset), or 1 hour
                when ``workflow`` is passed as a name string (overriding any longer timeout declared
                on the target unless passed explicitly).
            execution_id: Optional workflow ID. If None, a random ID will be generated.
            wait: If True (default), wait for the child to complete and return the result.
                  If False, return a ChildWorkflowHandle immediately.
            parent_close_policy: Policy for the child when the parent closes.
                                 Defaults to TERMINATE when wait=True, ABANDON when wait=False.
            deployment_name: Optional target deployment in the same namespace to run the child
                workflow on. Defaults to the parent workflow's deployment when None. Workers on the
                target deployment must share the same payload encryption key and offload storage
                configuration as the parent, or the child will not be able to decode its input.
            result_type: Expected return type used to coerce the child's result (Pydantic
                BaseModel validation or primitive unwrapping). Required when ``workflow`` is a name
                string (pass ``None`` if the child returns nothing); inferred from the entrypoint
                annotation when ``workflow`` is a class.

        Returns:
            The return value of the workflow's entrypoint method (wait=True),
            or a ChildWorkflowHandle (wait=False).

        Raises:
            WorkflowsException: If called outside workflow code, if the workflow or deployment name
                is invalid, or if ``result_type`` is omitted when ``workflow`` is a name string.

        Example:
            result = await workflow.execute_workflow(
                workflow=DataProcessingWorkflow,
                params=ProcessingParams(data_id="123"),
                execution_timeout=timedelta(minutes=30),
            )

            # Target another deployment in the same namespace:
            result = await workflow.execute_workflow(
                workflow="heavy-processing",
                params=ProcessingParams(data_id="123"),
                deployment_name="gpu-worker-pool",
                result_type=ProcessingOutput,
            )

            # Non-blocking:
            handle = await workflow.execute_workflow(
                workflow=BackgroundWorkflow,
                params=BackgroundParams(data_id="456"),
                wait=False,
            )
        """
        return await execute_workflow(
            workflow=workflow,
            params=params,
            execution_timeout=execution_timeout,
            execution_id=execution_id,
            wait=wait,
            parent_close_policy=parent_close_policy,
            deployment_name=deployment_name,
            result_type=result_type,
        )

    @staticmethod
    def now() -> datetime:
        """Return the current workflow time.

        This is a pass-through to `temporalio.workflow.now()` so SDK users can
        rely on `mistralai.workflows.workflow` without importing Temporal.
        """
        return temporalio.workflow.now()

    @staticmethod
    def uuid4() -> UUID:
        """Return a deterministic UUID for the current workflow execution.

        This is a pass-through to `temporalio.workflow.uuid4()` so SDK users can
        rely on `mistralai.workflows.workflow` without importing Temporal. It is not
        cryptographically safe: never use it as a secret or token.
        """
        return temporalio.workflow.uuid4()

    @staticmethod
    def uuid7() -> UUID:
        """Return a deterministic, time-ordered UUID for the current workflow execution.

        UUIDs made in the same workflow task share their timestamp and are not ordered among
        themselves. This is a pass-through to `temporalio.workflow.uuid7()` so SDK users can
        rely on `mistralai.workflows.workflow` without importing Temporal. They are not
        cryptographically safe: never use them as secrets or tokens.
        """
        return temporalio.workflow.uuid7()

    @staticmethod
    def random() -> Random:
        """Return Temporal's deterministic random generator for the workflow.

        This is a pass-through to `temporalio.workflow.random()` so SDK users can
        rely on `mistralai.workflows.workflow` without importing Temporal.
        """
        return temporalio.workflow.random()

    @staticmethod
    async def sleep(duration: timedelta | float, *, summary: str | None = None) -> None:
        """Pause workflow execution for a fixed duration.

        This is a durable timer: the workflow yields and resumes after the given
        duration elapses, without consuming resources while waiting. This is a
        pass-through to `temporalio.workflow.sleep()` so SDK users can rely on
        `mistralai.workflows.workflow` without importing Temporal.

        Args:
            duration: How long to sleep, as seconds (float) or a timedelta.
            summary: Optional simple string identifying the timer that may be visible
                in Temporal UI/CLI. Best treated as a timer ID.

        Example:
            # Wait an hour before polling again
            await workflow.sleep(timedelta(hours=1))
        """
        await temporalio.workflow.sleep(duration, summary=summary)

    @staticmethod
    async def wait_condition(
        predicate: Callable[[], bool],
        timeout: timedelta | float | None = None,
        timeout_summary: str | None = None,
    ) -> None:
        """Pauses workflow execution until the given predicate function returns true.

        The predicate is re-evaluated whenever a new event (signal, activity completion, etc.)
        occurs for the workflow. This is an efficient, non-blocking wait that doesn't consume
        resources while waiting. This is a pass-through to temporalio.workflow.wait_condition.

        Args:
            predicate: Non-async callback that accepts no parameters and returns a boolean.
                It will be called repeatedly until it returns True.
            timeout: Optional timeout in seconds (or timedelta) before raising asyncio.TimeoutError.
            timeout_summary: Optional simple string identifying the timer that may be visible
                in Temporal UI/CLI. Best treated as a timer ID.

        Raises:
            asyncio.TimeoutError: If the timeout is reached before predicate returns True.

        Example:
            # Wait for approval signal
            await workflow.wait_condition(
                lambda: self.is_approved,
                timeout=timedelta(hours=24),
                timeout_summary="approval_wait"
            )
        """
        logger.debug("mistralai.workflows.workflow.wait_condition called")

        await temporalio.workflow.wait_condition(predicate, timeout=timeout, timeout_summary=timeout_summary)

    @staticmethod
    async def wait_for_handlers() -> None:
        """Wait until every running signal and update handler has finished.

        Call this before continue_as_new() or before returning from the entrypoint:
        handlers still running when the run ends are abandoned, so their work is lost and
        update callers receive an error. Build the continue-as-new parameters after this
        call, since the handlers may still modify the workflow's state.

        Raises:
            WorkflowsException: If called outside workflow context

        Example:
            if workflow.should_continue_as_new():
                await workflow.wait_for_handlers()
                workflow.continue_as_new(AgentState(history=self.history, inbox=self.inbox))
        """
        if not temporalio.workflow.in_workflow():
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                message="wait_for_handlers can only be called from within a workflow",
            )

        await temporalio.workflow.wait_condition(temporalio.workflow.all_handlers_finished)

    @staticmethod
    def continue_as_new(
        params: BaseModel, *, auto_upgrade: bool = False, memo: Mapping[str, Any] | None = None
    ) -> None:
        """Continue workflow execution with fresh history.

        Stops the current workflow and starts a new execution with the same workflow ID
        but a new run ID and empty event history. Use this to prevent history from growing
        too large in long-running or iterative workflows.

        With worker versioning, the new run stays pinned to this run's worker version. With
        ``auto_upgrade=True``, it starts on the version new executions are routed to, typically
        the deployment's current version, and is pinned there. ``params`` is then read by that
        version's code, so its model must stay compatible in both directions (a rollback moves
        runs back to a previous version the same way).

        If the workflow has signal or update handlers, await wait_for_handlers() first.

        Args:
            params: Parameters for the new execution (must be BaseModel)
            auto_upgrade: Start the new run on the version new executions are routed to instead
                of this run's version. No effect without worker versioning.
            memo: Entries added to the memo the run started with, read in the new run with
                `temporalio.workflow.memo_value`. They override start entries of the same key.
                Without it, the new run keeps the start memo only. The worker's context
                interceptor does the merge: tests using `create_test_worker` pass
                `ContextHandlerInterceptor()` to get it.

        Raises:
            WorkflowsException: If called outside workflow context

        Example:
            @workflow.define(name="paginated-processor")
            class PaginatedProcessor:
                @workflow.entrypoint
                async def run(self, params: ProcessorParams):
                    # Process current batch
                    await process_batch(params.page)

                    # Check if we should continue
                    if workflow.should_continue_as_new():
                        next_params = ProcessorParams(page=params.page + 1)
                        workflow.continue_as_new(next_params)

                    # Continue with next page
                    ...
        """
        if not temporalio.workflow.in_workflow():
            raise WorkflowsException(
                code=ErrorCode.WORKFLOW_DEFINITION_ERROR,
                message="continue_as_new can only be called from within a workflow",
            )

        initial_versioning_behavior = ContinueAsNewVersioningBehavior.AUTO_UPGRADE if auto_upgrade else None
        temporalio.workflow.continue_as_new(
            params.model_dump(),
            initial_versioning_behavior=initial_versioning_behavior,
            memo=memo,
        )

    @staticmethod
    def should_continue_as_new() -> bool:
        """Check if Temporal suggests continuing as new due to history size.

        Returns True when the workflow's event history is approaching size limits.
        Use this to decide when to call continue_as_new() in long-running workflows.

        Returns:
            bool: True if continue-as-new is suggested, False otherwise

        Example:
            while has_more_work():
                await process_batch()

                if workflow.should_continue_as_new():
                    workflow.continue_as_new(get_next_state())
                    return  # Never reached, but good practice
        """
        if not temporalio.workflow.in_workflow():
            return False
        return temporalio.workflow.info().is_continue_as_new_suggested()

    @staticmethod
    def is_target_version_changed() -> bool:
        """Check if new executions are now routed to a different worker version than this run's.

        With worker versioning, a run stays pinned to the version it started on. This returns
        True once the deployment routes new executions elsewhere: a newer version was promoted,
        or a previous one after a rollback. Continue as new with ``auto_upgrade=True`` to move
        to that version. Call it only where the previous unit of work is complete, since the
        new run starts from the entrypoint. Always False without worker versioning.

        The value refreshes when the workflow runs a workflow task, so an idle workflow sees
        the change on its next signal, update, timer or activity result.

        Some Temporal servers also return True to a run already on the target version. A run
        that continues as new whenever this returns True then continues as new forever, one
        run per workflow task, and never handles its inbox. So move only once the run has
        finished a unit of work or is old enough, as below.

        Returns:
            bool: True if the target worker version changed, False otherwise

        Example:
            started = workflow.now()
            handled_one = False

            def may_move() -> bool:
                old_enough = workflow.now() - started >= timedelta(hours=1)
                return (handled_one or old_enough) and workflow.is_target_version_changed()

            while True:
                await workflow.wait_condition(lambda: self.inbox or workflow.should_continue_as_new() or may_move())
                if workflow.should_continue_as_new() or may_move():
                    workflow.continue_as_new(AgentState(inbox=self.inbox), auto_upgrade=True)
                await handle(self.inbox.pop(0))
                handled_one = True
        """
        if not temporalio.workflow.in_workflow():
            return False
        return temporalio.workflow.info().is_target_worker_deployment_version_changed()

    @staticmethod
    async def add_search_keys(search_keys: Mapping[str, SearchKeyValue]) -> None:
        """Attach searchable key/value metadata to the running execution.

        Use this for values that are only known mid-run and so cannot be declared as
        `search_keys` on @workflow.define, which extracts from the input. Callable from
        a workflow body or from inside an activity. Awaiting it means the values have been
        persisted; a server that cannot store them never fails the execution — transient
        failures are retried then logged at warning, and permanent rejections are logged
        at error. Bugs are a separate matter and do raise — see Raises below.

        Keys already set on this execution are updated. At most 20 keys may be sent per
        call, and an execution holds at most 20 keys in total; new keys beyond that are
        dropped. Keys over 256 characters are dropped and values over 8192 characters
        are truncated. WARNING: values are stored UNENCRYPTED to be searchable! Do not
        pass sensitive data.

        Args:
            search_keys: Mapping of search key to value. Values are coerced to strings
                (enums use their value, dates and datetimes use ISO 8601); a None value
                is stored as null, marking the key as present but unset.

        Raises:
            ApplicationError: If a key is empty, contains ':', starts with the SDK-reserved
                `internal.` prefix, or if more than 20 keys are passed in one call, and if
                the upsert itself hits an unexpected error such as a TypeError. Raised
                non-retryable, so it fails the execution outright rather than wedging it on
                infinite task retry. Both are code bugs that fail identically on every run,
                so prefer literals over keys built from data.

        Example:
            customer = await fetch_customer(payload.id)
            await workflow.add_search_keys({"customer.tier": customer.tier})
        """
        await ingest_search_keys(search_keys)

    @staticmethod
    async def delete_search_keys(keys: Sequence[str]) -> None:
        """Remove searchable key/value metadata from the running execution.

        Frees the slots the keys held, so an execution that tracks something transient is
        not stuck at its 20-key budget. Idempotent: keys the execution does not hold are
        ignored. Callable from a workflow body or from inside an activity, and awaiting it
        means the keys are gone. Failures degrade exactly like `add_search_keys`: transient
        ones are retried then logged at warning, permanent rejections are logged at error,
        and neither fails the execution.

        Args:
            keys: Search keys to remove, as a list or tuple. At most 20 per call.

        Raises:
            ApplicationError: If `keys` is not a list or tuple, if a key is empty, contains
                ':', starts with the SDK-reserved `internal.` prefix, or if more than 20 keys
                are passed in one call, and if the delete itself hits an unexpected error such
                as a TypeError. Raised non-retryable, so it fails the execution outright rather
                than wedging it on infinite task retry.

        Example:
            await workflow.delete_search_keys(["customer.tier"])
        """
        await discard_search_keys(keys)

    class unsafe:
        # re-export imports_passed_through
        @staticmethod
        @contextmanager
        def imports_passed_through() -> Iterator[None]:
            with temporalio.workflow.unsafe.imports_passed_through():
                yield None

        # re-export sandbox_unrestricted
        @staticmethod
        @contextmanager
        def skip_determinism_enforcement() -> Iterator[None]:
            with temporalio.workflow.unsafe.sandbox_unrestricted():
                yield None
