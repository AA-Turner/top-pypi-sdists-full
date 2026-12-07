"""Bind authored Workflow activities to the portable capability interface."""

from collections.abc import Awaitable, Callable
from typing import Protocol, runtime_checkable

import temporalio.workflow
from temporalio.exceptions import ActivityError

from ...capabilities.callables import (
    CapabilityCallableAdapter,
)
from ...capabilities.models import CapabilityInvocation, ProvidedToolInvocation
from .activity_failures import build_provided_tool_failure
from .session_events import WorkflowToolResultTarget


class WorkflowActivityInvoker(Protocol):
    """Schedule a registered Workflow activity and return its decoded result."""

    async def invoke(
        self,
        activity: Callable[..., Awaitable[object]],
        *activity_args: object,
        **activity_kwargs: object,
    ) -> object: ...


class WorkflowCapabilityActivityInvoker(WorkflowActivityInvoker, Protocol):
    """Schedule authored Tools while retaining their Runtime invocation metadata."""

    async def invoke_provided_tool(
        self,
        activity: Callable[..., Awaitable[object]],
        invocation: ProvidedToolInvocation,
    ) -> object: ...


@runtime_checkable
class WorkflowToolResultActivityInvoker(WorkflowCapabilityActivityInvoker, Protocol):
    """An invoker whose tool activity publishes the call's partial results.

    Implementing this method opts in: `WorkflowActivityCallableAdapter` asks the Host for a
    `WorkflowToolResultTarget` only for such an invoker, so an invoker that only implements
    `invoke_provided_tool` keeps its calls as they were.
    """

    async def invoke_provided_tool_with_result_target(
        self,
        activity: Callable[..., Awaitable[object]],
        invocation: ProvidedToolInvocation,
        result_target: WorkflowToolResultTarget,
    ) -> object:
        """Schedule the tool's activity with the target where it publishes partial results."""
        ...


class WorkflowActivityScheduler(WorkflowCapabilityActivityInvoker):
    """Schedule a decorated activity symbol through the Workflow runtime."""

    async def invoke_provided_tool(
        self,
        activity: Callable[..., Awaitable[object]],
        invocation: ProvidedToolInvocation,
    ) -> object:
        return await self.invoke(activity, **invocation.arguments)

    async def invoke(
        self,
        activity: Callable[..., Awaitable[object]],
        *activity_args: object,
        **activity_kwargs: object,
    ) -> object:
        if not temporalio.workflow.in_workflow():
            raise RuntimeError("Workflow activities must be scheduled from Workflow code")
        return await activity(*activity_args, **activity_kwargs)


class InProcessWorkflowActivityInvoker(WorkflowCapabilityActivityInvoker):
    """Test-only invoker for fake Workflow runtimes that record activity identity."""

    async def invoke_provided_tool(
        self,
        activity: Callable[..., Awaitable[object]],
        invocation: ProvidedToolInvocation,
    ) -> object:
        return await self.invoke(activity, **invocation.arguments)

    async def invoke(
        self,
        activity: Callable[..., Awaitable[object]],
        *activity_args: object,
        **activity_kwargs: object,
    ) -> object:
        return await activity(*activity_args, **activity_kwargs)


class WorkflowActivityCallableAdapter(CapabilityCallableAdapter):
    """Schedule Tools with authored arguments and Hooks with typed invocations."""

    def __init__(
        self,
        activity: Callable[..., Awaitable[object]],
        *,
        invoker: WorkflowCapabilityActivityInvoker | None = None,
        result_target: Callable[[str], WorkflowToolResultTarget | None] | None = None,
    ) -> None:
        self._activity = activity
        self._invoker = invoker or WorkflowActivityScheduler()
        self._result_target = result_target

    async def call(
        self,
        invocation: CapabilityInvocation,
    ) -> object:
        if isinstance(invocation, ProvidedToolInvocation):
            try:
                return await self._invoke_provided_tool(invocation)
            except ActivityError as error:
                return build_provided_tool_failure(error, invocation=invocation)
        return await self._invoker.invoke(
            self._activity,
            invocation,
        )

    async def _invoke_provided_tool(self, invocation: ProvidedToolInvocation) -> object:
        # Only an invoker that opted in gets a target: another one keeps its call as it was.
        invoker = self._invoker
        if self._result_target is not None and isinstance(
            invoker, WorkflowToolResultActivityInvoker
        ):
            target = self._result_target(invocation.action_id)
            if target is not None:
                return await invoker.invoke_provided_tool_with_result_target(
                    self._activity, invocation, target
                )
        return await invoker.invoke_provided_tool(self._activity, invocation)


__all__ = [
    "InProcessWorkflowActivityInvoker",
    "WorkflowActivityCallableAdapter",
    "WorkflowActivityInvoker",
    "WorkflowActivityScheduler",
    "WorkflowCapabilityActivityInvoker",
    "WorkflowToolResultActivityInvoker",
]
