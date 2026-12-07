"""In-process callback state for local Harness Runtime hosts."""

import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from ...capabilities.callbacks import (
    AcceptedCallback,
    CapabilityCallbackClosedError,
    CapabilityCallbackOpenRequest,
    CapabilityCallbackPort,
    CapabilityCallbackRequest,
    CapabilityCallbackResult,
    CapabilityCallbackTimedOutError,
)


@dataclass(slots=True)
class _CallbackState:
    request: CapabilityCallbackRequest
    terminal_signal: asyncio.Event = field(default_factory=asyncio.Event)
    result: CapabilityCallbackResult | None = None
    terminal_reason: Literal["withdrawn", "timed_out"] | None = None


class InMemoryCapabilityCallbackPort(CapabilityCallbackPort):
    """Open callbacks for a colocated client and retain them across Runtime reloads."""

    def __init__(
        self,
        *,
        time_unix_ms: Callable[[], int] | None = None,
    ) -> None:
        self._time_unix_ms = time_unix_ms or _system_time_unix_ms
        self._states: dict[str, _CallbackState] = {}
        self._opened_requests: list[CapabilityCallbackRequest] = []
        self._requests: asyncio.Queue[CapabilityCallbackRequest] = asyncio.Queue()

    @property
    def opened_requests(self) -> list[CapabilityCallbackRequest]:
        return list(self._opened_requests)

    async def open(
        self,
        request: CapabilityCallbackOpenRequest,
        *,
        timeout_ms: int,
    ) -> CapabilityCallbackRequest:
        existing = self._states.get(request.callback_id)
        if existing is not None:
            return existing.request
        opened = CapabilityCallbackRequest(
            callback_id=request.callback_id,
            invocation=request.invocation,
            deadline_unix_ms=self._time_unix_ms() + timeout_ms,
        )
        state = _CallbackState(request=opened)
        self._states[request.callback_id] = state
        self._opened_requests.append(opened)
        self._requests.put_nowait(opened)
        return opened

    async def receive(self) -> CapabilityCallbackRequest:
        """Wait for the next callback opened for the colocated client."""

        return await self._requests.get()

    async def wait_for_result(
        self,
        callback_id: str,
        *,
        deadline_unix_ms: int,
    ) -> CapabilityCallbackResult:
        state = self._states.get(callback_id)
        if state is None:
            raise CapabilityCallbackClosedError(callback_id)
        while True:
            if state.result is not None:
                return state.result
            if state.terminal_reason == "timed_out":
                raise CapabilityCallbackTimedOutError(callback_id)
            if state.terminal_reason == "withdrawn":
                raise CapabilityCallbackClosedError(callback_id)
            remaining_seconds = (deadline_unix_ms - self._time_unix_ms()) / 1000
            if remaining_seconds <= 0:
                _expire(state)
                continue
            try:
                async with asyncio.timeout(remaining_seconds):
                    await state.terminal_signal.wait()
            except TimeoutError:
                _expire(state)

    async def resolve(self, result: CapabilityCallbackResult) -> None:
        state = self._states.get(result.callback_id)
        if state is None:
            raise ValueError(f"unknown capability callback {result.callback_id!r}")
        if state.terminal_reason is not None or state.result is not None:
            return
        if self._time_unix_ms() >= state.request.deadline_unix_ms:
            _expire(state)
            return
        state.result = result
        state.terminal_signal.set()

    async def close(self, callback_id: str) -> None:
        state = self._states.get(callback_id)
        if state is None or state.terminal_reason is not None or state.result is not None:
            return
        state.terminal_reason = "withdrawn"
        state.terminal_signal.set()

    def get_request(self, callback_id: str) -> CapabilityCallbackRequest | None:
        state = self._states.get(callback_id)
        return state.request if state is not None else None

    def is_open(self, callback_id: str) -> bool:
        state = self._states.get(callback_id)
        return state is not None and state.terminal_reason is None and state.result is None

    def is_resolved(self, callback_id: str) -> bool:
        state = self._states.get(callback_id)
        return state is not None and state.result is not None

    def is_closed(self, callback_id: str) -> bool:
        state = self._states.get(callback_id)
        return state is not None and state.terminal_reason is not None

    def accepted_results(self, turn_id: str) -> list[AcceptedCallback]:
        return [
            AcceptedCallback(state.request, state.result)
            for state in self._states.values()
            if state.result is not None and state.request.invocation.turn_id == turn_id
        ]

    def retain_turns(self, turn_ids: frozenset[str]) -> None:
        self._states = {
            callback_id: state
            for callback_id, state in self._states.items()
            if state.request.invocation.turn_id in turn_ids
        }
        self._opened_requests = [
            request for request in self._opened_requests if request.invocation.turn_id in turn_ids
        ]
        queued = []
        while not self._requests.empty():
            request = self._requests.get_nowait()
            self._requests.task_done()
            if request.invocation.turn_id in turn_ids:
                queued.append(request)
        for request in queued:
            self._requests.put_nowait(request)


def _system_time_unix_ms() -> int:
    return int(time.time() * 1000)


def _expire(state: _CallbackState) -> None:
    if state.result is not None or state.terminal_reason is not None:
        return
    state.terminal_reason = "timed_out"
    state.terminal_signal.set()


__all__ = ["InMemoryCapabilityCallbackPort"]
