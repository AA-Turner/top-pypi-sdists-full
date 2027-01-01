"""Capture model requests and responses for Turn-scoped segment construction."""

from __future__ import annotations

import asyncio
import json
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any, Literal, Optional


from model_proxy.types.llmcall import (
    LLMCallContext,
    LLMCallRequest,
    LLMCallResponse,
)

from agent_server.types import llmcall


_ATTRIBUTION_HEADERS = frozenset({
    llmcall.REQUEST_TYPE_HEADER, llmcall.AGENT_ROLE_HEADER, llmcall.AGENT_ID_HEADER,
    llmcall.PARENT_AGENT_ID_HEADER, llmcall.AGENT_TYPE_HEADER,
    llmcall.COMPACTION_TRIGGER_HEADER, llmcall.CONTEXT_COMPACTED_HEADER,
})


def _response_payload(response: LLMCallResponse) -> dict[str, Any]:
    if not isinstance(response, dict):
        return response.model_dump(mode="json", exclude_unset=True)
    return dict(response)


@dataclass
class LLMCallTrajectory:
    """Own one request and the response events observed for it."""

    context: LLMCallContext
    request_messages: LLMCallRequest
    response_messages: list[LLMCallResponse] = field(default_factory=list)
    status: Literal["request_recorded", "response_observed"] = "request_recorded"
    request_seq: int = 0
    response_seq: int = 0

    @classmethod
    def from_request(
        cls, context: LLMCallContext, request: LLMCallRequest,
    ) -> "LLMCallTrajectory":
        """Take an isolated copy of the hook's request and context."""

        return cls(
            context=deepcopy(context),
            request_messages=deepcopy(request),
        )

    def append_response(
        self, context: LLMCallContext, response_snapshot: LLMCallResponse,
    ) -> None:
        """Associate an already-isolated response with this request."""

        if self.context != context:
            raise RuntimeError(
                f"LLM-call context changed for request_id: {context.request_id}"
            )
        self.response_messages.append(response_snapshot)
        self.status = "response_observed"


class TrajectoryStorage:
    """Collect observed calls; upstream attempts remain separate generation events."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._capture_seq = 0
        self._request_order: list[tuple[str, int]] = []
        self._calls: dict[tuple[str, int], LLMCallTrajectory] = {}

    async def record_request(
        self,
        context: LLMCallContext,
        request: LLMCallRequest,
    ) -> None:
        """Record the request before its response events."""

        request_id = (context.request_id, context.attempt)
        call = LLMCallTrajectory.from_request(context, request)
        async with self._lock:
            if request_id in self._calls:
                raise RuntimeError(
                    f"Duplicate LLM-call request_id in trajectory: {request_id}"
                )
            self._capture_seq += 1
            call.request_seq = self._capture_seq
            self._request_order.append(request_id)
            self._calls[request_id] = call

    async def record_response(
        self,
        context: LLMCallContext,
        response: LLMCallResponse,
    ) -> None:
        """Append a response or streaming event to its request."""

        request_id = (context.request_id, context.attempt)
        response_snapshot = deepcopy(response)
        async with self._lock:
            call = self._calls.get(request_id)
            if call is None:
                raise RuntimeError(
                    f"LLM-call response has no recorded request: {request_id}"
                )
            self._capture_seq += 1
            # Usage-only frames are accounting facts, not a new generation endpoint.
            raw = _response_payload(response_snapshot)
            if (raw.get("choices") or raw.get("content") or raw.get("output")
                    or raw.get("type") in {"message_stop", "content_block_stop", "response.completed",
                                           "response.incomplete", "response.output_item.done"}):
                call.response_seq = self._capture_seq
            call.append_response(context, response_snapshot)

    def write_pending_turn(self, path, turn_id):
        from dataclasses import asdict
        from model_proxy.artifacts import atomic_text
        rows = [{"context": asdict(call.context), "request": call.request_messages,
                 "responses": [_response_payload(item) for item in call.response_messages],
                 "request_seq": call.request_seq, "response_seq": call.response_seq}
                for call in self._calls.values() if call.context.turn_id == turn_id]
        atomic_text(path, "".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows))

    async def snapshot(
        self,
        *,
        turn_id: Optional[str] = None,
    ) -> tuple[LLMCallTrajectory, ...]:
        """Return an isolated snapshot, optionally limited to one Turn."""

        async with self._lock:
            return deepcopy(tuple(
                self._calls[request_id]
                for request_id in self._request_order
                if turn_id is None
                or self._calls[request_id].context.turn_id == turn_id
            ))

    async def request_attributions(self, turn_id: str) -> dict[str, dict[str, str]]:
        """Project only declared request attribution before Turn storage release."""
        async with self._lock:
            return {
                call.context.request_id: {
                    name.removeprefix("x-").replace("-", "_"): value
                    for name, value in call.context.request_headers.items()
                    if name in _ATTRIBUTION_HEADERS
                }
                for call in self._calls.values()
                if call.context.turn_id == turn_id
            }


    async def release_turn(self, turn_id: str) -> None:
        """Release archived calls after the owner has drained this Turn's Proxy scope."""
        async with self._lock:
            for request_id in self._request_order:
                if self._calls[request_id].context.turn_id == turn_id:
                    del self._calls[request_id]
            self._request_order = [
                request_id for request_id in self._request_order if request_id in self._calls
            ]
