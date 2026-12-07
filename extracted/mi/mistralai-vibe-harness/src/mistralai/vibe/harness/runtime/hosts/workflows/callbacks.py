"""Signal-backed callback adapter for Workflow-hosted capabilities."""

from collections.abc import Callable
from typing import Literal, Never, Protocol

import temporalio.workflow

from ...capabilities import (
    AcceptedCallback,
    CapabilityCallbackClosedError,
    CapabilityCallbackOpenRequest,
    CapabilityCallbackPort,
    CapabilityCallbackRequest,
    CapabilityCallbackResult,
    CapabilityCallbackTimedOutError,
)
from .conditions import (
    PollingWorkflowConditionWaiter,
    TemporalWorkflowConditionWaiter,
    WorkflowConditionWaiter,
)

type WorkflowCallbackTerminalReason = Literal["withdrawn", "timed_out"]


class WorkflowCapabilityCallbackEventPort(Protocol):
    """Product bridge for durable callback state and lifecycle publication."""

    def get_callback_request(
        self,
        callback_id: str,
    ) -> CapabilityCallbackRequest | None: ...

    def list_callback_requests(self) -> tuple[CapabilityCallbackRequest, ...]: ...

    def get_callback_terminal_reason(
        self,
        callback_id: str,
    ) -> WorkflowCallbackTerminalReason | None: ...

    async def open_callback_request(
        self,
        request: CapabilityCallbackRequest,
    ) -> CapabilityCallbackRequest: ...

    async def publish_callback_ended(
        self,
        callback_id: str,
        *,
        reason: WorkflowCallbackTerminalReason,
    ) -> None: ...

    def retire_callbacks(self, callback_ids: frozenset[str]) -> None: ...


class WorkflowCapabilityCallbackSignalPort(Protocol):
    """Product bridge for non-consuming result checks and typed result receipt."""

    def has_callback_result(self, callback_id: str) -> bool: ...

    def receive_callback_result(
        self,
        request: CapabilityCallbackRequest,
    ) -> CapabilityCallbackResult | None: ...

    def retire_callbacks(self, callback_ids: frozenset[str]) -> None: ...


class WorkflowCapabilityCallbackPort(CapabilityCallbackPort):
    """Open callbacks once, wait on Workflow signals, and close idempotently."""

    def __init__(
        self,
        *,
        event_port: WorkflowCapabilityCallbackEventPort,
        signal_port: WorkflowCapabilityCallbackSignalPort,
        condition_waiter: WorkflowConditionWaiter | None = None,
        time_unix_ms: Callable[[], int] | None = None,
    ) -> None:
        self._event_port = event_port
        self._signal_port = signal_port
        self._condition_waiter = condition_waiter or TemporalWorkflowConditionWaiter()
        self._time_unix_ms = time_unix_ms or _workflow_time_unix_ms
        self._requests: dict[str, CapabilityCallbackRequest] = {}
        self._opened_callback_ids: set[str] = set()
        self._results: dict[str, CapabilityCallbackResult] = {}
        # Callbacks this port ended, including ones a restored port never reopened.
        self._ended_callback_ids: set[str] = set()

    async def open(
        self,
        request: CapabilityCallbackOpenRequest,
        *,
        timeout_ms: int,
    ) -> CapabilityCallbackRequest:
        retained = self._requests.get(request.callback_id)
        if retained is None:
            retained = CapabilityCallbackRequest(
                callback_id=request.callback_id,
                invocation=request.invocation,
                deadline_unix_ms=self._time_unix_ms() + timeout_ms,
            )
            # Ownership must survive cancellation inside publication.
            self._requests[request.callback_id] = retained
        if request.callback_id in self._opened_callback_ids:
            return retained
        opened = await self._event_port.open_callback_request(retained)
        self._requests[request.callback_id] = opened
        self._opened_callback_ids.add(request.callback_id)
        return opened

    async def wait_for_result(
        self,
        callback_id: str,
        *,
        deadline_unix_ms: int,
    ) -> CapabilityCallbackResult:
        request = self.get_request(callback_id)
        if request is None:
            raise CapabilityCallbackClosedError(callback_id)
        while True:
            result = self._result_or_raise_if_ended(request)
            if result is not None:
                return result
            remaining_seconds = (deadline_unix_ms - self._time_unix_ms()) / 1000
            if remaining_seconds <= 0:
                await self._raise_timed_out(callback_id)
            signaled = await self._condition_waiter.wait_for_condition(
                lambda: self._has_terminal_signal(callback_id),
                timeout_seconds=remaining_seconds,
            )
            if not signaled:
                result = self._result_or_raise_if_ended(request)
                if result is not None:
                    return result
                await self._raise_timed_out(callback_id)

    async def close(self, callback_id: str) -> None:
        # Skip only closes this port completed. A stored terminal reason can precede a
        # failed publication, which must stay retryable; the port keeps the first reason.
        if callback_id in self._results or callback_id in self._ended_callback_ids:
            return
        await self._event_port.publish_callback_ended(callback_id, reason="withdrawn")
        self._ended_callback_ids.add(callback_id)

    def get_request(self, callback_id: str) -> CapabilityCallbackRequest | None:
        request = self._requests.get(callback_id)

        if request is not None:
            return request
        return self._event_port.get_callback_request(callback_id)

    def accepted_results(self, turn_id: str) -> list[AcceptedCallback]:
        return [
            AcceptedCallback(request, result)
            for request in self._known_requests().values()
            if request.invocation.turn_id == turn_id
            and (result := self._accepted_result(request)) is not None
        ]

    def retain_turns(self, turn_ids: frozenset[str]) -> None:
        known = self._known_requests()
        # A restored port can abandon a callback without reopening it first.
        retired = frozenset(
            callback_id
            for callback_id, request in known.items()
            if request.invocation.turn_id not in turn_ids
        ) | (self._ended_callback_ids - self._requests.keys())
        self._event_port.retire_callbacks(retired)
        self._signal_port.retire_callbacks(retired)
        for callback_id in retired:
            self._requests.pop(callback_id, None)
            self._results.pop(callback_id, None)
        self._opened_callback_ids.intersection_update(self._requests)
        self._ended_callback_ids.intersection_update(self._requests)

    def _known_requests(self) -> dict[str, CapabilityCallbackRequest]:
        # A Host can rebuild this port, e.g. once per Turn, over durable callbacks it never opened.
        known = {
            request.callback_id: request for request in self._event_port.list_callback_requests()
        }
        known.update(self._requests)
        return known

    def _accepted_result(
        self,
        request: CapabilityCallbackRequest,
    ) -> CapabilityCallbackResult | None:
        existing = self._results.get(request.callback_id)
        if existing is not None:
            return existing
        accepted = self._signal_port.receive_callback_result(request)
        if accepted is None:
            return None
        if accepted.callback_id != request.callback_id:
            raise RuntimeError(
                f"callback signal returned {accepted.callback_id!r}, "
                f"expected {request.callback_id!r}"
            )
        self._results[request.callback_id] = accepted
        return accepted

    def _result_or_raise_if_ended(
        self,
        request: CapabilityCallbackRequest,
    ) -> CapabilityCallbackResult | None:
        result = self._accepted_result(request)
        if result is not None:
            return result
        terminal_reason = self._event_port.get_callback_terminal_reason(request.callback_id)
        if terminal_reason == "timed_out":
            raise CapabilityCallbackTimedOutError(request.callback_id)
        if terminal_reason == "withdrawn":
            raise CapabilityCallbackClosedError(request.callback_id)
        return None

    def _has_terminal_signal(self, callback_id: str) -> bool:
        return (
            callback_id in self._results
            or self._event_port.get_callback_terminal_reason(callback_id) is not None
            or self._signal_port.has_callback_result(callback_id)
        )

    async def _raise_timed_out(self, callback_id: str) -> Never:
        await self._event_port.publish_callback_ended(callback_id, reason="timed_out")
        self._ended_callback_ids.add(callback_id)
        raise CapabilityCallbackTimedOutError(callback_id)


def _workflow_time_unix_ms() -> int:
    if not temporalio.workflow.in_workflow():
        raise RuntimeError("Workflow callback time must be read from Workflow code")
    return int(temporalio.workflow.now().timestamp() * 1000)


__all__ = [
    "PollingWorkflowConditionWaiter",
    "TemporalWorkflowConditionWaiter",
    "WorkflowConditionWaiter",
    "WorkflowCapabilityCallbackEventPort",
    "WorkflowCapabilityCallbackPort",
    "WorkflowCapabilityCallbackSignalPort",
    "WorkflowCallbackTerminalReason",
]
