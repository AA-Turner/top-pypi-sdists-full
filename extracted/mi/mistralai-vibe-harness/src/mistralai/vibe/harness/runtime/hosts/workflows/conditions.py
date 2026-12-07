"""Deterministic condition waiting for Workflow-hosted Runtime adapters."""

import asyncio
from collections.abc import Callable
from typing import Protocol

import temporalio.workflow

from ...session.conditions import SessionConditionWaiter


class WorkflowConditionWaiter(SessionConditionWaiter, Protocol):
    """Wait until a replay-safe Workflow predicate becomes true."""


class TemporalWorkflowConditionWaiter(WorkflowConditionWaiter):
    """Use Temporal `wait_condition` inside Workflow execution."""

    def notify_changed(self) -> None:
        # Workflow task execution reevaluates registered predicates natively.
        return None

    async def wait_for_condition(
        self,
        condition: Callable[[], bool],
        *,
        timeout_seconds: float | None = None,
    ) -> bool:
        if not temporalio.workflow.in_workflow():
            raise RuntimeError("Workflow condition waits must run from Workflow code")
        try:
            await temporalio.workflow.wait_condition(condition, timeout=timeout_seconds)
        except TimeoutError:
            return False
        return condition()


class PollingWorkflowConditionWaiter(WorkflowConditionWaiter):
    """In-process waiter for Workflow adapter tests and local doubles."""

    def __init__(self, *, poll_seconds: float = 0.01) -> None:
        self._poll_seconds = poll_seconds

    def notify_changed(self) -> None:
        return None

    async def wait_for_condition(
        self,
        condition: Callable[[], bool],
        *,
        timeout_seconds: float | None = None,
    ) -> bool:
        loop = asyncio.get_running_loop()
        deadline = None if timeout_seconds is None else loop.time() + timeout_seconds
        while not condition():
            if deadline is not None and loop.time() >= deadline:
                return False
            await asyncio.sleep(self._poll_seconds)
        return True


__all__ = [
    "PollingWorkflowConditionWaiter",
    "TemporalWorkflowConditionWaiter",
    "WorkflowConditionWaiter",
]
