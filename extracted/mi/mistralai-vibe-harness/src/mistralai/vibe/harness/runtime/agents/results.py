"""Post-Turn delivery through the ordinary Session procedures, separate from execution."""

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from contextlib import suppress
from dataclasses import dataclass
from uuid import UUID

from ..backoff import capped_backoff_seconds
from ..logging import get_logger
from ..session.commands import SessionCommandRejected
from .control_plane import (
    SendAgentResultRequest,
    SendCommandRequest,
    SessionControlPlane,
    SessionControlPlaneError,
)
from .logs import log_agent_result_delivered, log_agent_result_undeliverable, rejection_code
from .models import AgentResultDeliveryOutcome, DeliveredAgentResult, UndeliverableAgentResult

logger = get_logger(__name__)


class AgentResultDelivery:
    """Drain committed notifications in source order without holding up another Turn.

    The Host procedure owns retries. Closing cancels its current invocation;
    the unsettled identity remains in the Runtime snapshot for the next Host.
    """

    def __init__(
        self,
        control_plane: SessionControlPlane,
        *,
        next_request: Callable[[], SendAgentResultRequest | None],
        settle: Callable[[str, AgentResultDeliveryOutcome], Awaitable[None]],
    ) -> None:
        self._control_plane = control_plane
        self._next_request = next_request
        self._settle = settle
        self._task: asyncio.Task[None] | None = None

    def schedule(self) -> None:
        if (self._task is None or self._task.done()) and self._next_request() is not None:
            self._task = asyncio.create_task(self._drain(), name="agent-result-delivery")

    async def close(self) -> None:
        task = self._task
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            self._task = None

    async def _drain(self) -> None:
        while (request := self._next_request()) is not None:
            outcome: AgentResultDeliveryOutcome
            try:
                result = await self._control_plane.send_command(request)
            except SessionControlPlaneError as error:
                outcome = UndeliverableAgentResult(reason="host_delivery_failed")
                with suppress(Exception):  # Diagnostics cannot block delivery settlement.
                    _log_undeliverable(
                        request,
                        outcome,
                        code=error.code,
                        parent_gone=error.session_loss is not None,
                    )
            except Exception as error:
                # This boundary owns a best-effort notification, not the completed Turn.
                with suppress(Exception):  # Diagnostics cannot block delivery settlement.
                    logger.exception(
                        "agent_result_delivery_failed",
                        source_session_id=str(request.sender_session_id),
                        source_turn_id=request.source_turn_id,
                        recipient_session_id=str(request.recipient_session_id),
                        operation_id=str(request.command_id),
                        error_type=type(error).__name__,
                    )
                outcome = UndeliverableAgentResult(reason="host_delivery_failed")
            else:
                # The Host answered: its answer settles the result, whatever logging it does.
                if isinstance(result, SessionCommandRejected):
                    outcome = UndeliverableAgentResult(reason="admission_rejected")
                    with suppress(Exception):  # Diagnostics cannot block delivery settlement.
                        _log_undeliverable(request, outcome, code=rejection_code(result.rejection))
                else:
                    outcome = DeliveredAgentResult()
                    log_agent_result_delivered(
                        source_turn_id=request.source_turn_id,
                        recipient_session_id=request.recipient_session_id,
                        operation_id=request.command_id,
                    )
            await self._settle(request.source_turn_id, outcome)


def _log_undeliverable(
    request: SendAgentResultRequest,
    outcome: UndeliverableAgentResult,
    *,
    code: str | None,
    parent_gone: bool = False,
) -> None:
    log_agent_result_undeliverable(
        reason=outcome.reason,
        code=code,
        source_turn_id=request.source_turn_id,
        recipient_session_id=request.recipient_session_id,
        operation_id=request.command_id,
        parent_gone=parent_gone,
    )


class ChildHoldDelivery:
    """Tell each child, through the ordinary Session procedures, that a stop holds it.

    Under `SubagentPolicy.hold_after_stop`. The children still to tell stay in the Runtime
    snapshot until each is settled, so the next Host resumes the delivery. A child that answers,
    whatever it answers, has the hold. A failure that may pass, such as a lost connection or a
    Session between two Workflow runs, is sent again with a bounded backoff. A child whose
    Session no longer runs, as a dormant one, needs no hold: it runs no Turn until its parent
    writes to it, which would lift the hold. A refusal, or a failure that outlasts the
    attempts, leaves the child as it is, with a warning. Closing cancels the sends.
    """

    def __init__(
        self,
        control_plane: SessionControlPlane,
        *,
        pending_requests: Callable[[], Sequence[SendCommandRequest]],
        settle: Callable[[SendCommandRequest], Awaitable[None]],
    ) -> None:
        self._control_plane = control_plane
        self._pending_requests = pending_requests
        self._settle = settle
        self._task: asyncio.Task[None] | None = None
        # By command id, until the hold is settled: each hold is sent by one task, whose send
        # the drain and a parent's input to that child both wait on.
        self._sending: dict[UUID, _HoldDelivery] = {}

    def schedule(self) -> None:
        if (self._task is None or self._task.done()) and self._next_request() is not None:
            self._task = asyncio.create_task(self._drain(), name="child-hold-delivery")

    async def deliver_before_input(self, recipient_session_id: UUID) -> None:
        """Settle the hold still to send to this child before its parent's input to it leaves.

        The input lifts the hold, so a hold that reached the child after it would hold the
        child again, against its parent's word. Sending it first, rather than dropping it,
        still holds the child's own children. This waits for the send only: the caller may
        hold the parent's input lock, as a stop's cleanup does, and settling takes it.
        """

        sent: set[UUID] = set()
        while (
            request := next(
                (
                    request
                    for request in self._pending_requests()
                    if request.recipient_session_id == recipient_session_id
                    and request.command_id not in sent
                ),
                None,
            )
        ) is not None:
            await self._send(request)
            sent.add(request.command_id)

    async def close(self) -> None:
        tasks = [
            task
            for task in (self._task, *(delivery.task for delivery in self._sending.values()))
            if task is not None
        ]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._task = None
        self._sending.clear()

    def _next_request(self) -> SendCommandRequest | None:
        return next(
            (
                request
                for request in self._pending_requests()
                if request.command_id not in self._sending
            ),
            None,
        )

    async def _drain(self) -> None:
        while (request := self._next_request()) is not None:
            await self._send(request)

    async def _send(self, request: SendCommandRequest) -> None:
        """Wait until the hold has reached the child, or its sends have given up."""

        delivery = self._sending.get(request.command_id)
        if delivery is None:
            sent = asyncio.get_running_loop().create_future()
            task = asyncio.create_task(self._deliver(request, sent), name="child-hold")
            delivery = _HoldDelivery(task=task, sent=sent)
            self._sending[request.command_id] = delivery
            task.add_done_callback(
                lambda done, command_id=request.command_id: self._forget(command_id, done)
            )
        # A caller that stops waiting leaves the hold to reach the child.
        await asyncio.shield(delivery.sent)

    def _forget(self, command_id: UUID, task: asyncio.Task[None]) -> None:
        delivery = self._sending.get(command_id)
        if delivery is not None and delivery.task is task:
            del self._sending[command_id]
            # A delivery cancelled before its send ended cancels the callers waiting on it.
            delivery.sent.cancel()

    async def _deliver(self, request: SendCommandRequest, sent: asyncio.Future[None]) -> None:
        await self._send_until_answered(request)
        sent.set_result(None)
        await self._settle(request)

    async def _send_until_answered(self, request: SendCommandRequest) -> None:
        attempt = 0
        while True:
            attempt += 1
            try:
                await self._control_plane.send_command(request)
                break
            except SessionControlPlaneError as error:
                if error.session_loss is not None:
                    _log_child_hold(logger.info, "child_hold_skipped", request, error.code)
                    break
                if not error.retryable:
                    _log_child_hold(logger.warning, "child_hold_refused", request, error.code)
                    break
                failure = error.code
            except Exception as error:  # noqa: BLE001 - an unknown failure may pass; retried.
                failure = type(error).__name__
            if attempt >= CHILD_HOLD_MAX_ATTEMPTS:
                _log_child_hold(
                    logger.warning, "child_hold_delivery_failed", request, failure, attempt
                )
                break
            await asyncio.sleep(capped_backoff_seconds(attempt))


@dataclass(slots=True)
class _HoldDelivery:
    """One hold's delivery: `sent` resolves once its send ends, and `task` settles it after."""

    task: asyncio.Task[None]
    sent: asyncio.Future[None]


CHILD_HOLD_MAX_ATTEMPTS = 6


def _log_child_hold(
    emit: Callable[..., object],
    event: str,
    request: SendCommandRequest,
    error: str,
    attempts: int | None = None,
) -> None:
    with suppress(Exception):  # Diagnostics cannot block the next child.
        emit(
            event,
            source_session_id=str(request.sender_session_id),
            recipient_session_id=str(request.recipient_session_id),
            operation_id=str(request.command_id),
            error=error,
            attempts=attempts,
        )
