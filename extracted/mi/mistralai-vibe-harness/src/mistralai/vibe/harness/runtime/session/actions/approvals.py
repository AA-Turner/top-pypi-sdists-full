"""Execute committed approval Actions through durable callbacks."""

from collections.abc import Callable
from datetime import timedelta
from typing import assert_never

from ....core import protocol as core_protocol
from ...capabilities.callbacks import (
    ApprovalCallbackInvocation,
    ApprovalDecision,
    ApprovalDenial,
    CallbackTool,
    CapabilityCallbackPort,
    CapabilityCallbackRequest,
    CapabilityCallbackTimedOutError,
    DescribedCallbackOpenRequest,
)
from ...genai import ToolApprovalResolution
from ..state import PendingAction, PendingHostAction
from .executor import ActionExecutor, ActionLiveOutputPublisher
from .models import ActionExecutionResult

type ApprovalToolDescriber = Callable[[str, int], CallbackTool]
"""Describe a tool by its stable id, from the capability revision the approval pinned."""


class ApprovalActionExecutor(ActionExecutor):
    """Execute approval Actions and delegate other committed work."""

    def __init__(
        self,
        *,
        delegate: ActionExecutor,
        callback_port: CapabilityCallbackPort | None,
        callback_timeout: timedelta,
        has_session_grant: Callable[[str], bool],
        describe_tool: ApprovalToolDescriber,
    ) -> None:
        self._delegate = delegate
        self._callback_port = callback_port
        self._callback_timeout_ms = int(callback_timeout.total_seconds() * 1000)
        self._has_session_grant = has_session_grant
        self._describe_tool = describe_tool

    async def execute(
        self,
        pending: PendingAction,
        live_output: ActionLiveOutputPublisher,
    ) -> ActionExecutionResult:
        if not (
            isinstance(pending, PendingHostAction)
            and isinstance(pending.action, core_protocol.ApprovalAction)
        ):
            return await self._delegate.execute(pending, live_output)

        action = pending.action
        callback_port = self._callback_port
        existing_request = (
            callback_port.get_request(action.action_id) if callback_port is not None else None
        )

        # An existing request must take precedence, even if a Session grant appears later.
        if callback_port is not None and existing_request is not None:
            return await self._wait_for_approval_result(
                callback_port,
                action,
                existing_request,
            )

        if self._has_session_grant(action.grant_key):
            return _build_approval_completed_result(
                action.action_id,
                outcome="approve",
                approval="auto_approved",
            )

        if callback_port is None:
            raise RuntimeError(
                f"approval callback port is not configured for action {action.action_id!r}"
            )

        request = await callback_port.open(
            self._build_open_request(action, pending.capability_revision),
            timeout_ms=self._callback_timeout_ms,
        )
        return await self._wait_for_approval_result(callback_port, action, request)

    def _build_open_request(
        self, action: core_protocol.ApprovalAction, capability_revision: int
    ) -> DescribedCallbackOpenRequest:
        return DescribedCallbackOpenRequest(
            callback_id=action.action_id,
            invocation=ApprovalCallbackInvocation.from_action(action),
            tool=self._describe_tool(action.tool_id, capability_revision),
        )

    async def _wait_for_approval_result(
        self,
        callback_port: CapabilityCallbackPort,
        action: core_protocol.ApprovalAction,
        request: CapabilityCallbackRequest,
    ) -> ActionExecutionResult:
        _validate_approval_callback_request(action, request)

        try:
            response = await callback_port.wait_for_result(
                action.action_id,
                deadline_unix_ms=request.deadline_unix_ms,
            )
        except CapabilityCallbackTimedOutError:
            return ActionExecutionResult(
                action_id=action.action_id,
                command=core_protocol.ApprovalFailedEvent(
                    action_id=action.action_id,
                    reason="timeout",
                ),
                approval="timed_out",
            )
        if response.callback_id != action.action_id:
            raise ValueError(
                f"Callback {action.action_id!r} returned result for {response.callback_id!r}"
            )
        if not isinstance(response.result, ApprovalDecision | ApprovalDenial):
            raise TypeError(f"Unsupported approval callback result: {response.result!r}")
        return _build_approval_execution_result(action, response.result)

    async def abandon(self, pending: PendingAction) -> None:
        if isinstance(pending, PendingHostAction) and isinstance(
            pending.action, core_protocol.ApprovalAction
        ):
            if self._callback_port is not None:
                await self._callback_port.close(pending.action.action_id)
            return
        await self._delegate.abandon(pending)


def _validate_approval_callback_request(
    action: core_protocol.ApprovalAction,
    request: CapabilityCallbackRequest,
) -> None:
    if request.callback_id != action.action_id:
        raise ValueError(f"Callback {action.action_id!r} opened for {request.callback_id!r}")
    if request.invocation != ApprovalCallbackInvocation.from_action(action):
        raise ValueError(f"Callback {action.action_id!r} does not match Approval Action")


def _build_approval_execution_result(
    action: core_protocol.ApprovalAction,
    decision: ApprovalDecision | ApprovalDenial,
) -> ActionExecutionResult:
    match decision:
        case ApprovalDecision.ALLOW_SESSION:
            return _build_approval_completed_result(
                action.action_id,
                outcome="approve",
                approval="allowed_session",
                session_grant_key=action.grant_key,
            )
        case ApprovalDecision.ALLOW_ONCE:
            return _build_approval_completed_result(
                action.action_id, outcome="approve", approval="allowed_once"
            )
        case ApprovalDecision.DENY:
            return _build_approval_completed_result(
                action.action_id, outcome="reject", approval="denied"
            )
        case ApprovalDenial(reason=reason):
            return _build_approval_completed_result(
                action.action_id, outcome="reject", approval="denied", reason=reason
            )
        case _ as unreachable:
            assert_never(unreachable)


def _build_approval_completed_result(
    action_id: str,
    *,
    outcome: core_protocol.ApprovalOutcome,
    approval: ToolApprovalResolution,
    session_grant_key: str | None = None,
    reason: str | None = None,
) -> ActionExecutionResult:
    return ActionExecutionResult(
        action_id=action_id,
        command=core_protocol.ApprovalCompletedEvent(
            action_id=action_id,
            outcome=outcome,
            reason=reason,
        ),
        session_grant_key=session_grant_key,
        approval=approval,
    )


__all__ = ["ApprovalActionExecutor"]
