"""Deterministic hostile-fixture backend for coordinator tests."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence

from agntspace.agent_execution.models import (
    ExecutionEvent,
    ExecutionRequest,
    ExecutionResult,
    ExecutionStatus,
    RuntimeCapabilities,
)


class FakeAgentExecutionBackend:
    def __init__(
        self,
        *,
        capabilities: RuntimeCapabilities,
        script: Sequence[ExecutionEvent] = (),
        result: ExecutionResult | None = None,
        lose_transport_after: int | None = None,
    ) -> None:
        self._capabilities = capabilities
        self._script = tuple(script)
        self._result = result
        self._lose_transport_after = lose_transport_after
        self._requests: dict[str, ExecutionRequest] = {}
        self._interrupted: set[str] = set()
        self._approval_decisions: dict[tuple[str, str], bool] = {}
        self._closed_count = 0

    @property
    def backend_id(self) -> str:
        return self._capabilities.backend

    async def capabilities(self) -> RuntimeCapabilities:
        return self._capabilities

    async def start(self, request: ExecutionRequest) -> str:
        prior = self._requests.get(request.idempotency_key)
        if prior is not None:
            return prior.attempt_id
        self._requests[request.idempotency_key] = request
        return request.attempt_id

    async def events(
        self,
        attempt_id: str,
        *,
        after_sequence: int = 0,
    ) -> AsyncIterator[ExecutionEvent]:
        emitted = 0
        for event in self._script:
            if event.attempt_id != attempt_id or event.sequence <= after_sequence:
                continue
            if attempt_id in self._interrupted:
                return
            if self._lose_transport_after is not None and emitted >= self._lose_transport_after:
                raise ConnectionError("synthetic_transport_loss")
            emitted += 1
            yield event

    async def approve(self, attempt_id: str, approval_id: str, *, approved: bool) -> bool:
        key = (attempt_id, approval_id)
        if key in self._approval_decisions:
            return self._approval_decisions[key] == approved
        self._approval_decisions[key] = approved
        return True

    async def interrupt(self, attempt_id: str) -> bool:
        if attempt_id in self._interrupted:
            return False
        self._interrupted.add(attempt_id)
        return True

    async def resume(self, request: ExecutionRequest, checkpoint_ref: str) -> bool:
        if not self._capabilities.resume or not checkpoint_ref:
            return False
        self._requests[request.idempotency_key] = request
        self._interrupted.discard(request.attempt_id)
        return True

    async def result(self, attempt_id: str) -> ExecutionResult | None:
        if attempt_id in self._interrupted and self._result is not None:
            return ExecutionResult(
                execution_id=self._result.execution_id,
                attempt_id=attempt_id,
                status=ExecutionStatus.INTERRUPTED,
                provenance=self._result.provenance,
                reason_code="interrupted_by_owner",
            )
        if self._result is not None and self._result.attempt_id == attempt_id:
            return self._result
        return None

    async def close(self) -> None:
        self._closed_count += 1

