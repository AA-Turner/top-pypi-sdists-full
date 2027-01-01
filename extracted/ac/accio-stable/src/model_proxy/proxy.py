"""Scope, step limits, trusted identity and hooks over the shared model data plane."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from dataclasses import replace

import httpx2
from starlette.requests import Request

from model_proxy.core import BaseModelProxy
from model_proxy.responses import CLEANUP_TIMEOUT_SECONDS
from model_proxy.errors import ProxyError
from model_proxy.types.errors import ErrorCode
from model_proxy.hooks import ModelProxyHooks
from model_proxy.responses import _filtered_headers, _validate_timeout
from model_proxy.scope import RequestRecord, ScopeError, TurnRequestScope, new_record
from model_proxy.types.config import ModelProxyConfig
from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.llmcall import LLMCallContext, RETRY_OF_HEADER
from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.types.reports import TurnScopeReport


_IDENTITY_FIELDS = {"session_id", "instance_id", "turn_id", "version", "expected_version", "model_version"}
_HOOK_REQUEST_HEADERS = {
    "x-claude-code-session-id",
    "x-claude-code-agent-id",
    "x-claude-code-parent-agent-id",
}


def _llmcall_context(record: RequestRecord, *, streaming: bool, upstream_protocol: str) -> LLMCallContext:
    scope = record.scope
    assert scope is not None
    return LLMCallContext(
        session_id=scope.session_id,
        turn_id=scope.turn_id,
        scope_id=scope.scope_id,
        request_id=record.report.request_id,
        step=record.report.step,
        protocol=LLMCallProtocol(record.report.protocol),
        streaming=streaming,
        upstream_protocol=upstream_protocol,
        request_headers=dict(record.hook_headers),
        preceding_interrupted_request_id=record.captures.preceding_interrupted_request_id,
    )


class ModelProxy(BaseModelProxy):
    """Stable enhancement: business scope, trusted identity and Harness hooks."""

    def __init__(self, config: ModelProxyConfig, client: httpx2.AsyncClient,
                 hooks: ModelProxyHooks | None = None, artifacts=None) -> None:
        super().__init__(config, client, artifacts)
        self.hooks = hooks or ModelProxyHooks()
        self._scope: TurnRequestScope | None = None

    async def close(self, timeout: float = CLEANUP_TIMEOUT_SECONDS) -> None:
        _validate_timeout(timeout)
        if self._scope is not None:
            self._scope.admission_open = False
        await super().close(timeout)

    async def _prepare_exchange(self, request, record, send):
        observable = self.hooks.request_headers | {RETRY_OF_HEADER}
        declared = {name for name in observable if len(request.headers.getlist(name)) == 1}
        allowed = (_HOOK_REQUEST_HEADERS - self.hooks.request_headers) | declared
        record.hook_headers = _filtered_headers(request.headers, allowed)
        return await super()._prepare_exchange(request, record, send)

    def _request_exited(self, record):
        super()._request_exited(record)
        if record.scope is not None:
            record.scope.changed.set()
            for child in record.children:
                child.add_done_callback(lambda _, item=record: self._scope_child_finished(item))

    @staticmethod
    def _scope_child_finished(record):
        record.exited = all(task.done() for task in record.children)
        record.scope.changed.set()

    async def _observe_response(self, record, response, *, streaming, upstream_protocol):
        await self.hooks.notify_response(_llmcall_context(
            record, streaming=streaming, upstream_protocol=upstream_protocol.value), response)

    def _upstream_context(self, record, streaming):
        return replace(_llmcall_context(record, streaming=streaming,
                       upstream_protocol=self.upstream_protocol.value),
                       protocol=self.config.provider.protocol, attempt=record.report.upstream_attempts,
                       input_transform=deepcopy(record.input_transform))

    async def _observe_upstream_request(self, record, body):
        await self.hooks.notify_request(self._upstream_context(record, bool(body.get("stream"))),
                                        body, upstream=True)

    async def _observe_upstream_response(self, record, response, *, streaming, upstream_protocol):
        await self.hooks.notify_response(self._upstream_context(record, streaming), response, upstream=True)

    async def open_scope(self, turn_id: str) -> str:
        if self.closed or self._scope is not None:
            raise ScopeError("Cannot open a request scope.")
        if not isinstance(turn_id, str) or not turn_id or any(char in turn_id for char in "\r\n"):
            raise ScopeError("turn_id must be a nonempty header-safe string.")
        try:
            turn_id.encode("ascii")
        except UnicodeError as exc:
            raise ScopeError("turn_id must be ASCII.") from exc
        self._scope = TurnRequestScope(self.config.session_id, turn_id)
        return self._scope.scope_id

    def _get_scope(self, scope_id: str, *, closed: bool = False) -> TurnRequestScope:
        scope = self._scope
        if scope is None or scope.scope_id != scope_id:
            raise ScopeError("Unknown or released request scope.")
        if closed and scope.admission_open:
            raise ScopeError("Close admission before this operation.")
        return scope

    async def close_admission(self, scope_id: str) -> None:
        self._get_scope(scope_id).admission_open = False

    async def cancel_requests(self, scope_id: str) -> None:
        scope = self._get_scope(scope_id, closed=True)
        for record in scope.requests:
            if not record.exited and not record.cancel_requested:
                record.cancel_requested = True
                record.task.cancel()

    async def snapshot(self, scope_id: str) -> TurnScopeReport:
        return self._get_scope(scope_id).snapshot()

    async def drain(self, scope_id: str, timeout: float) -> TurnScopeReport:
        _validate_timeout(timeout)
        scope = self._get_scope(scope_id, closed=True)
        deadline = asyncio.get_running_loop().time() + timeout
        while scope.snapshot().inflight:
            scope.changed.clear()
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                break
            try:
                await asyncio.wait_for(scope.changed.wait(), remaining)
            except asyncio.TimeoutError:
                break
        return scope.snapshot()

    async def finish_scope(self, scope_id: str) -> TurnScopeReport:
        report = self._get_scope(scope_id, closed=True).snapshot()
        if not report.drained:
            raise ScopeError("Request scope has not safely drained.")
        self._scope = None
        return report

    def _new_record(self, endpoint):
        if endpoint == ModelEndpoint.MODELS:
            return new_record(0, endpoint, scope=None)
        if self._scope is None:
            raise ProxyError(ErrorCode.CONFLICT, "No active model request scope.")
        return self._scope.admit(self.config.provider.max_steps, endpoint,
                                 defer_step=self.hooks.defers_step)

    def _headers(self, request: Request, record: RequestRecord) -> httpx2.Headers:
        headers = super()._headers(request, record)
        headers.pop(RETRY_OF_HEADER, None)
        session_id = (
            record.scope.session_id
            if record.scope is not None
            else self.config.session_id
        )
        # External schedulers own upstream identity and routing. Scope identity
        # remains internal; only supply defaults when no explicit header exists.
        headers.setdefault("x-session-id", session_id)
        headers.setdefault("x-smg-routing-key", headers["x-session-id"])
        if record.scope is not None:
            headers.setdefault("x-turn-id", record.scope.turn_id)
        return headers

    async def _prepare_payload(self, request: Request, record: RequestRecord) -> dict:
        try:
            payload = await super()._prepare_payload(request, record)
        except (ValueError, UnicodeError, TypeError):
            if record.report.step is None:
                assert record.scope is not None  # Deferred steps only exist inside a Turn scope.
                record.scope.assign_step(record, self.config.provider.max_steps)
            raise
        payload = {key: value for key, value in payload.items() if key not in _IDENTITY_FIELDS}
        always_counts = self.hooks.has_request_preparation and not self.hooks.defers_step
        if record.scope is None or (record.report.step is not None and not always_counts):
            return payload
        prepared = self.hooks.prepare_request(
            _llmcall_context(record, streaming=bool(payload.get("stream")),
                             upstream_protocol=self.upstream_protocol.value), payload)
        if record.report.step is None:
            if prepared.count_step:
                record.scope.assign_step(record, self.config.provider.max_steps)
            else:
                record.update(step=0)
        elif not prepared.count_step:
            raise ProxyError(ErrorCode.BACKEND_ERROR, "Request preparation cannot skip an admitted step.")
        record.prepared_headers = prepared.headers
        record.hook_headers = {**record.hook_headers, **prepared.headers}
        return dict(prepared.request)

    async def _observe_request(self, record, payload):
        await super()._observe_request(record, payload)
        await self.hooks.notify_request(
            _llmcall_context(record, streaming=bool(payload.get("stream")),
                             upstream_protocol=self.upstream_protocol.value), payload)
