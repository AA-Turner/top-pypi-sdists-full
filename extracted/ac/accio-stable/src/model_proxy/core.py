"""Business-independent model data plane, request ownership and gateway defaults."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import asdict, dataclass
from urllib.parse import urlsplit, parse_qsl
from typing import AsyncGenerator

import anyio
import httpx2
from starlette.requests import ClientDisconnect, Request, empty_receive
from starlette.responses import Response, StreamingResponse

from model_proxy import responses, diagnostics
from model_proxy.message_policy import apply_policy, validate_source
from model_proxy.telemetry import observe
from model_proxy.telemetry_run import RunExporter
from model_proxy.errors import ProxyError, embedded_error, error_from_bytes
from model_proxy.types.errors import ErrorCode
from model_proxy.protocols import (
    anthropic_messages, messages_upstream, openai_chat, openai_responses, responses_upstream,
)
from model_proxy.protocols.responses_reasoning import ReasoningHistory, ReasoningReplay
from model_proxy.responses import (
    _ObserverError, _RetryableResponse, _DeferredCloseStream, _chat_stream, _cleanup_record,
    _error_body, _filtered_headers, _log_upstream, _messages_stream, _plain_response, _responses_stream,
    _guard_stream, _native_stream, _retry_delay, _stream_error, _validate_timeout, _wait_cleanup, _with_disconnect,
)
from model_proxy.scope import RequestRecord, new_record
from model_proxy.native import heartbeat
from model_proxy.network import tcp_keepalive
from model_proxy.artifacts import ArtifactStore, CallArchive
from model_proxy.usage import AttemptUsage
from model_proxy.types.config import (
    PROTECTED_HEADERS, ModelProxyConfig, ModelProxyProviderConfig,
    _validate_responses_extensions,
)
from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.diagnostics import format_traceback, sanitize, secret_values
from model_proxy.types.reports import ExceptionDiagnostic, ErrorReport, UsageReport


_RESPONSE_HEADERS = {"x-request-id", "request-id", "retry-after"}
_CONTROL_ERRORS = {ErrorCode.GENERATION_PREEMPTED, ErrorCode.PARTIAL_ROLLOUT_STALENESS_EXCEEDED,
                   ErrorCode.TRAJECTORY_VERSION_CHANGED, ErrorCode.MAX_STEPS_EXCEEDED, ErrorCode.CONFLICT,
                   ErrorCode.CONTEXT_OVERFLOW}
logger = logging.getLogger(__name__)


def _permanent_upstream_error(record):
    status = record.report.upstream_status
    content_type = record.captures.diagnostic.get('upstream_content_type') or ''
    return status in {401, 403, 404, 413, 422} or (status == 400 and 'html' not in content_type)

def _authentication_headers(provider: ModelProxyProviderConfig) -> dict[str, str]:
    """Return the protocol-native authentication header, if configured."""

    if provider.api_key is None:
        return {}
    if provider.protocol is LLMCallProtocol.ANTHROPIC_MESSAGES:
        return {"x-api-key": provider.api_key}
    return {"authorization": f"Bearer {provider.api_key}"}


class _ModelResponse(Response):
    """Own the entire ASGI exchange, including ordinary response sends."""

    def __init__(self, proxy: BaseModelProxy, request: Request, endpoint: ModelEndpoint) -> None:
        super().__init__()
        self.proxy = proxy
        self.request = request
        self.endpoint = endpoint

    async def __call__(self, scope, receive, send) -> None:
        await self.proxy.serve(self.request, send, endpoint=self.endpoint)


@dataclass
class _Exchange:
    started_at: float
    record: RequestRecord | None = None
    model: str | None = None
    status: int | None = None
    started: bool = False
    send: object = None


_exchange_state: ContextVar[_Exchange] = ContextVar("gateway_exchange")

class BaseModelProxy:
    def __init__(
        self,
        config: ModelProxyConfig,
        client: httpx2.AsyncClient,
        artifacts: ArtifactStore | None = None,
    ) -> None:
        self.config = config
        self.artifacts = artifacts or (ArtifactStore(config.artifacts, config.session_id or config.instance_id,
                                                     config.metadata) if config.artifacts else None)
        if self.artifacts is not None and config.provider.message_policy.active:
            self.artifacts.checkpoint(message_policy=config.provider.message_policy.resolved())
        self.upstream_protocol = {
            LLMCallProtocol.ANTHROPIC_MESSAGES: ModelEndpoint.MESSAGES,
            LLMCallProtocol.OPENAI_RESPONSES: ModelEndpoint.RESPONSES,
        }.get(config.provider.protocol, ModelEndpoint.CHAT_COMPLETIONS)
        self.client = client
        self._reasoning_history = ReasoningHistory()
        self.tasks: set[asyncio.Task] = set()
        self.streams: set[httpx2.Response] = set()
        self.closed = False
        self._records: dict[str, RequestRecord] = {}
        self._closing: asyncio.Task | None = None
        self._cleanup_failed = False
        self.call_archive_failed = False
        self.telemetry: RunExporter | None = None

    async def close(self, timeout: float = responses.CLEANUP_TIMEOUT_SECONDS) -> None:
        _validate_timeout(timeout)
        deadline = asyncio.get_running_loop().time() + timeout
        if self._closing is None:
            self.closed = True
            self._closing = asyncio.create_task(self._shutdown(timeout))
        try:
            await asyncio.shield(self._closing)
        finally:
            if self.telemetry is not None:
                remaining = max(0, deadline - asyncio.get_running_loop().time())
                await self.telemetry.close(min(15, max(0, remaining - 0.5)) if self.artifacts else remaining)
            if self.artifacts is not None and not self.config.scoped:
                self.artifacts.release_turn(None)
                self.artifacts.close()
        if self.call_archive_failed:
            raise RuntimeError("Model call archive final persistence failed.")

    async def _shutdown(self, timeout: float) -> None:
        deadline = asyncio.get_running_loop().time() + timeout
        for record in self._records.values():
            if not record.cancel_requested:
                record.cancel_requested = True
                record.task.cancel()
        tasks = self.tasks | {child for record in self._records.values() for child in record.children}
        owned_tasks = {record.task for record in self._records.values()} | {
            child for record in self._records.values() for child in record.children}
        for task in tasks:
            if task not in owned_tasks:
                task.cancel()
        error = None
        if tasks:
            try:
                await _wait_cleanup(tasks, deadline)
            except Exception as exc:
                error = exc
        owned = {record.upstream for record in self._records.values()}
        closing = {asyncio.create_task(response.aclose()) for response in self.streams - owned
                   if not response.is_closed}
        closing.add(asyncio.create_task(self.client.aclose()))
        try:
            await _wait_cleanup(closing, deadline)
            if any(task.cancelled() for task in closing):
                raise RuntimeError("Model Proxy resource cleanup was cancelled.")
        except Exception as exc:
            error = error or exc
        else:
            self.streams.clear()
        if self._cleanup_failed:
            error = error or RuntimeError("Model Proxy request cleanup failed.")
        if error is not None:
            raise error

    def flush_logs_on_exit(self) -> None:
        """Persist buffered HTTP bytes without awaiting requests or closing sockets."""
        for record in tuple(self._records.values()):
            if record.captures.log is not None and not record.captures.log.finished:
                record.captures.log.data["exit_snapshot"] = True
                record.captures.log.finish(record.report)
                self.call_archive_failed |= not record.captures.log.saved
        if self.call_archive_failed:
            raise RuntimeError("Model call archive exit snapshot failed.")

    async def handle(self, request: Request, *, endpoint: ModelEndpoint = ModelEndpoint.CHAT_COMPLETIONS) -> Response:
        return _ModelResponse(self, request, endpoint)

    async def _serve_exchange(self, request: Request, send, *, endpoint: ModelEndpoint) -> None:
        try:
            record = self._admit(endpoint)
            _exchange_state.get().record = record
            record.captures.audit_event = self._write_audit
            record.captures.diagnostic_secrets.update(diagnostics.secrets_from(
                tuple(request.headers.items()),
                tuple(parse_qsl(request.scope.get("query_string", b"").decode("latin-1")))))
            diagnostics.emit(record, "request_started")
        except ProxyError as exc:
            if self.artifacts is not None:
                # Admission rejection has no Turn owner, but is still a diagnosable
                # HTTP exchange. Do not drain a rejected client's request body.
                record = new_record(None, endpoint, scope=None)
                _exchange_state.get().record = record
                record.error(exc, "admission")
                record.captures.audit_event = self._write_audit
                record.captures.log = self._new_archive(request, record)
                if record.captures.log is not None:
                    send = record.captures.log.wrap_send(send)
                if self.telemetry is not None:
                    self.telemetry.begin(record, request)
            await exc.response(endpoint)(request.scope, request.receive, send)
            return
        try:
            try:
                send = await self._prepare_exchange(request, record, send)
                _exchange_state.get().send = send
                body = None if endpoint == ModelEndpoint.MODELS else await self._body(request, endpoint, record)
                record.update(streaming=bool(body and body.get("stream")))
            except ProxyError as exc:
                exc = diagnostics.decorate(exc, record, "request", exc.__cause__)
                record.error(exc, "request")
                await _with_disconnect(request, self._send(exc.response(endpoint), send), record)
            else:
                await _with_disconnect(request, self._exchange(request, body, record, send), record)
            if record.report.outcome == "pending":
                record.update(outcome="succeeded")
        except ClientDisconnect:
            record.captures.diagnostic["stop_reason"] = "client_disconnected"
            record.update(outcome="disconnected")
        except asyncio.CancelledError:
            if record.report.outcome != "disconnected":
                record.captures.diagnostic["stop_reason"] = "cancelled"
                record.update(outcome="cancelled")
            raise
        except OSError:
            record.update(outcome="disconnected")
        except Exception as exc:
            record.error(ProxyError(ErrorCode.BACKEND_ERROR, "Model response delivery failed.",
                                   diagnostics=ExceptionDiagnostic(
                                       "model_proxy", "response.deliver", type(exc).__name__,
                                       sanitize(str(exc), record.captures.diagnostic_secrets),
                                       sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                                   )), "delivery")
            raise

    def _new_archive(self, request, record):
        try:
            archive = CallArchive(self.artifacts, request, record)
            archive.emit("request_context", upstream_protocol=self.config.provider.protocol.value)
            return archive
        except OSError as exc:
            self.artifacts.fail(exc)
            return None

    async def _prepare_exchange(self, request, record, send):
        record.captures.diagnostic_secrets.update(secret_values(self.config.provider, request.headers))
        if self.artifacts is not None:
            record.captures.usage = AttemptUsage(self.artifacts, record, self.config.provider.protocol)
            record.captures.log = self._new_archive(request, record)
        if record.captures.log is not None:
            send = record.captures.log.wrap_send(send)
            _exchange_state.get().send = send
            record.captures.log.emit('request_context', session_id=self.config.session_id,
                                     turn_id=record.scope.turn_id if record.scope else None,
                                     scope_id=record.scope.scope_id if record.scope else None)
            if isinstance(record.captures.log, CallArchive):
                await record.captures.log.capture_request(request)
            else:
                record.captures.log.record_request_body(await request.body())
        if self.telemetry is not None:
            self.telemetry.begin(record, request)
        return send

    async def _finish_request(self, record: RequestRecord) -> None:
        cleanup = asyncio.create_task(self._cleanup_request(record))
        # Keep cleanup independent of ASGI/AnyIO cancellation and repeated task.cancel().
        with anyio.CancelScope(shield=True):
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    continue
        cleanup.result()
        if record.report.cleanup == "failed":
            self._cleanup_failed = True
        if record.upstream is not None and record.report.cleanup == "complete":
            self.streams.discard(record.upstream)
        self.tasks.discard(record.task)
        record.exited = not any(not task.done() for task in record.children)
        if record.exited:
            self._records.pop(record.report.request_id, None)
        else:
            for child in record.children:
                child.add_done_callback(lambda _, item=record: self._child_finished(item))
        self._request_exited(record)

    async def _cleanup_request(self, record):
        await _cleanup_record(record)
        record.finish_attempt()
        observe(record, "finish")
        record.captures.telemetry = None
        archive = record.captures.log
        if archive is not None:
            await archive.finish_async(record.report)
            self.call_archive_failed |= not archive.saved
            record.captures.log = None

    def _request_exited(self, record):
        """Scoped callers add completion notifications after shared log persistence."""
        if self.artifacts is not None and record.scope is None:
            self.artifacts.release_turn(None)
            if self.telemetry is not None:
                task = asyncio.create_task(self.telemetry.finish_turn(record.report.request_id))
                self.telemetry.settlements.add(task)
                task.add_done_callback(self.telemetry.settlements.discard)

    def _child_finished(self, record: RequestRecord) -> None:
        if all(task.done() for task in record.children):
            self._records.pop(record.report.request_id, None)

    async def _exchange(self, request: Request, body: dict | None, record: RequestRecord,
                        send) -> None:
        endpoint = record.endpoint
        try:
            response = await self._forward(request, body, record)
        except ProxyError as exc:
            exc = diagnostics.decorate(exc, record, (exc.request_diagnostics or {}).get("phase", "response"),
                                       exc.__cause__ if exc.diagnostics is None else None)
            record.error(exc, "upstream", phase=exc.phase if isinstance(exc, _RetryableResponse) else "response")
            response = exc.response(
                endpoint,
                headers=record.upstream.request.headers.multi_items() if record.upstream is not None else (),
                query=record.upstream.request.url.query if record.upstream is not None else b"")
        except (httpx2.TimeoutException, TimeoutError) as exc:
            error = ProxyError(ErrorCode.BACKEND_TIMEOUT, "Upstream request timed out.",
                               diagnostics=ExceptionDiagnostic(
                                   "model_proxy", "upstream.request", type(exc).__name__,
                                   sanitize(str(exc), record.captures.diagnostic_secrets),
                                   sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                               ))
            if len(record.report.upstream_attempt_errors) < record.report.upstream_attempts:
                record.update(upstream_attempt_errors=(*record.report.upstream_attempt_errors,
                              ErrorReport("transport", error.code.value, error.message,
                                          record.report.upstream_status or error.http_status,
                                          "transport", error.diagnostics)))
            phase = "transport" if isinstance(exc, httpx2.TimeoutException) else "preparation"
            if phase == "preparation":
                _log_upstream(record, "budget_exhausted", phase=phase, code=error.code.value)
            record.captures.diagnostic["stop_reason"] = "time_budget_exhausted"
            error = diagnostics.decorate(error, record, phase, exc)
            record.error(error, "transport", phase=phase)
            response = error.response(endpoint)
        except httpx2.HTTPError as exc:
            error = ProxyError(ErrorCode.BACKEND_ERROR, "Upstream request failed.",
                               diagnostics=ExceptionDiagnostic(
                                   "model_proxy", "upstream.request", type(exc).__name__,
                                   sanitize(str(exc), record.captures.diagnostic_secrets),
                                   sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                               ))
            error = diagnostics.decorate(error, record, "transport", exc)
            record.error(error, "transport", phase="transport")
            response = error.response(endpoint)
        if record.report.outcome == "failed":
            record.finish_attempt()
        if record.upstream is not None:
            response.headers.update(_filtered_headers(record.upstream.headers, _RESPONSE_HEADERS))
        await self._send(response, send)

    @staticmethod
    async def _send(response: Response, send) -> None:
        if isinstance(response, StreamingResponse):
            # A single outer disconnect monitor owns receive throughout upstream and send.
            await response.stream_response(send)
        else:
            await response({"type": "http"}, empty_receive, send)

    async def _close_retry_upstream(self, record: RequestRecord) -> None:
        closing = asyncio.create_task(self._release_upstream(record))
        record.children.add(closing)
        try:
            await _wait_cleanup({closing}, asyncio.get_running_loop().time() + responses.CLEANUP_TIMEOUT_SECONDS)
            if closing.cancelled():
                raise RuntimeError("Upstream cleanup was cancelled.")
        except Exception as exc:
            diagnostic = ExceptionDiagnostic(
                "model_proxy", "upstream.retry_cleanup", type(exc).__name__,
                sanitize(str(exc), record.captures.diagnostic_secrets),
                sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
            )
            record.update(cleanup_errors=(*record.report.cleanup_errors, ErrorReport(
                "cleanup", ErrorCode.CLEANUP_FAILED.value, "Upstream retry cleanup failed.",
                ErrorCode.CLEANUP_FAILED.status, diagnostics=diagnostic)))
            raise ProxyError(ErrorCode.CLEANUP_FAILED, "Upstream retry cleanup failed.",
                             diagnostics=diagnostic) from exc
        finally:
            if closing.done():
                record.children.discard(closing)

    async def _release_upstream(self, record: RequestRecord) -> None:
        # Keep original ownership until close succeeds, including during cancellation.
        assert record.stream is not None and record.upstream is not None
        await record.stream.aclose()
        await record.upstream.aclose()
        self.streams.discard(record.upstream)
        record.stream = None
        record.upstream = None

    async def serve(self, request, send, *, endpoint):
        state = _Exchange(time.monotonic())
        token = _exchange_state.set(state)

        async def tracked_send(message):
            if message["type"] == "http.response.start":
                state.started = True
                state.status = message["status"]
                if state.record is not None:
                    state.record.response_started = True
                    message["headers"].append((b"x-model-proxy-request-id",
                                               state.record.report.request_id.encode("ascii")))
                    if state.record.captures.telemetry is not None:
                        assert self.telemetry is not None  # Captures belong to this instance's exporter.
                        trace_id, url = self.telemetry.trace_context(state.record)
                        message["headers"].extend([
                            (b"x-model-proxy-instance-id", self.config.instance_id.encode("ascii")),
                            (b"x-model-proxy-trace-id", trace_id.encode("ascii"))])
                        if url:
                            message["headers"].append((b"x-model-proxy-trace-url", url.encode("ascii")))
            await send(message)

        state.send = tracked_send
        try:
            async with asyncio.timeout(self.config.provider.total_timeout_seconds):
                await self._serve_exchange(request, tracked_send, endpoint=endpoint)
        except TimeoutError as exc:
            record = state.record
            secrets = record.captures.diagnostic_secrets if record is not None else secret_values(self.config.provider)
            error = ProxyError(ErrorCode.BACKEND_TIMEOUT, "Logical request total budget exhausted.",
                               diagnostics=ExceptionDiagnostic(
                                   "model_proxy", "request.total_timeout", type(exc).__name__,
                                   sanitize(str(exc), secrets), sanitize(format_traceback(exc), secrets)))
            if state.record is not None:
                state.record.captures.diagnostic["stop_reason"] = "total_budget_exhausted"
                error = diagnostics.decorate(error, state.record, "total")
                state.record.error(error, "timeout", phase="total")
            if state.started and (state.record is None or not state.record.report.streaming):
                # A committed JSON response cannot be replaced or completed with SSE bytes.
                raise
            # Error delivery must also finish when downstream backpressure persists.
            async with asyncio.timeout(responses.CLEANUP_TIMEOUT_SECONDS):
                if state.started:
                    await state.send({"type": "http.response.body", "body": _stream_error(error, endpoint),
                                "more_body": False})
                else:
                    await self._send(error.response(endpoint), state.send)
        finally:
            try:
                if state.record is not None:
                    await self._finish_request(state.record)
                self._audit(state)
            finally:
                _exchange_state.reset(token)

    def _admit(self, endpoint):
        if self.closed:
            raise ProxyError(ErrorCode.SERVICE_UNAVAILABLE, "Model Proxy is shutting down.")
        if endpoint == ModelEndpoint.MODELS and self.upstream_protocol == ModelEndpoint.MESSAGES:
            raise ProxyError(ErrorCode.REQUEST_ERROR,
                             "Models discovery is unsupported for the configured provider protocol.")
        record = self._new_record(endpoint)
        self.tasks.add(record.task)
        self._records[record.report.request_id] = record
        return record

    def _new_record(self, endpoint):
        return new_record(0, endpoint, scope=None)

    def _responses_route(self, request, record):
        headers = self._headers(request, record)
        names = (
            "x-session-id", "x-smg-routing-key", "x-backend-host", "x-backend-region", "x-backend-trajectoryid",
            "x-agent-id", "x-agent-role", "x-request-type", "authorization", "x-api-key", "cookie",
            "tenant", "empid", "x-model-version", "x-dressage-expected-version",
        )
        # Deployment overrides must not merge distinct incoming caller namespaces.
        return (tuple(headers.get_list(name) for name in names),
                tuple(request.headers.getlist(name) for name in names))

    def _responses_request(self, payload, request, record):
        endpoint = record.endpoint
        extra = self.config.provider.extra_body
        scoped_messages = endpoint == ModelEndpoint.MESSAGES and record.scope is not None
        _validate_responses_extensions(self.config.provider.protocol, extra, allow_store=scoped_messages)
        model = payload.get("model")
        if isinstance(model, str):
            if endpoint == ModelEndpoint.MESSAGES:
                scope_id = record.scope.scope_id if record.scope is not None and extra.get("store") is True else None
                record.responses.replay = self._reasoning_history.bind(model, scope_id=scope_id)
            elif endpoint == ModelEndpoint.CHAT_COMPLETIONS:
                route = self._responses_route(request, record)
                record.responses.replay = self._reasoning_history.bind_chat(model, route)
        return responses_upstream.request_body(payload, endpoint, replay=record.responses.replay)

    def _responses_options(self, payload, outgoing, request, record):
        replay = record.responses.replay
        if replay is None:
            return outgoing
        continuation = replay.continuation if isinstance(replay, ReasoningReplay) else None
        outgoing["store"] = continuation is not None
        outgoing["include"] = ["reasoning.encrypted_content"]
        if record.endpoint == ModelEndpoint.MESSAGES and (payload.get("thinking") or {}).get("type") == "disabled":
            outgoing["reasoning"] = {**(outgoing.get("reasoning") or {}), "effort": "none"}
        if continuation is None:
            return outgoing
        return continuation.prepare(replay, outgoing, self._responses_route(request, record))

    async def _body(
        self,
        request: Request,
        endpoint: ModelEndpoint,
        record: RequestRecord,
    ) -> dict:
        try:
            payload = await self._prepare_payload(request, record)
            validate_source(payload, endpoint, self.config.provider.message_policy)
            codec = {ModelEndpoint.MESSAGES: anthropic_messages,
                     ModelEndpoint.RESPONSES: openai_responses}.get(endpoint, openai_chat)
            if endpoint == self.upstream_protocol:
                if payload.get("stream") is not None and type(payload["stream"]) is not bool:
                    raise ValueError("stream must be a boolean or null.")
                outgoing = dict(payload)
            elif self.upstream_protocol == ModelEndpoint.RESPONSES:
                outgoing = self._responses_request(payload, request, record)
            elif self.upstream_protocol == ModelEndpoint.MESSAGES:
                outgoing = messages_upstream.request_body(payload, endpoint)
                if endpoint == ModelEndpoint.CHAT_COMPLETIONS and "stream_options" in payload:
                    record.responses.chat_include_usage = payload["stream_options"]["include_usage"]
            else:
                outgoing = codec.request_body(payload)
            await self._observe_request(record, payload)
            if endpoint == ModelEndpoint.RESPONSES and endpoint != self.upstream_protocol:
                record.responses.client = deepcopy({
                    "tools": payload.get("tools", []),
                    "tool_choice": payload.get("tool_choice", "auto"),
                    "parallel_tool_calls": payload.get("parallel_tool_calls", True),
                    **({"text": payload["text"]} if payload.get("text") else {}),
                })
            # Nested removals must not mutate the prepared inbound snapshot.
            if self.config.provider.message_policy.active and self.config.provider.drop_params:
                outgoing = deepcopy(outgoing)
            self._outgoing_options(outgoing)
            outgoing, record.input_transform = apply_policy(outgoing, self.config.provider.message_policy)
            outgoing = self._responses_options(payload, outgoing, request, record)
            if record.input_transform is not None and record.captures.log is not None:
                record.captures.log.emit("request_context", input_transform=record.input_transform)
            model = outgoing.get("model")
            _exchange_state.get().model = model if isinstance(model, str) else None
            return outgoing
        except (ValueError, UnicodeError, TypeError) as exc:
            raise ProxyError(ErrorCode.REQUEST_ERROR, "Invalid or unsupported model request.",
                             diagnostics=ExceptionDiagnostic(
                                 "model_proxy", "request.validate_or_convert", type(exc).__name__,
                                 sanitize(str(exc), record.captures.diagnostic_secrets),
                                 sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                             )) from exc

    def _outgoing_options(self, outgoing: dict) -> None:
        max_completion_tokens = self.config.provider.generation.max_completion_tokens
        if max_completion_tokens is not None and not any(
                key in outgoing for key in ("max_tokens", "max_completion_tokens", "max_output_tokens")):
            target = {ModelEndpoint.MESSAGES: "max_tokens", ModelEndpoint.RESPONSES: "max_output_tokens"}.get(
                self.upstream_protocol, "max_completion_tokens")
            outgoing[target] = max_completion_tokens
        # Explicit removals also apply to the default output budget.
        # Other deployment options retain their override precedence.
        for path in self.config.provider.drop_params:
            parts = path.split(".")
            target = outgoing
            for part in parts[:-1]:
                target = target.get(part) if isinstance(target, dict) else None
            if isinstance(target, dict):
                target.pop(parts[-1], None)
        outgoing.update(self.config.provider.extra_body)
        generation = asdict(self.config.provider.generation)
        generation.pop("max_completion_tokens")
        outgoing.update({key: value for key, value in generation.items() if value is not None})
        if self.upstream_protocol == ModelEndpoint.RESPONSES:
            effort = self.config.provider.generation.reasoning_effort
            if effort is not None:
                outgoing.pop("reasoning_effort", None)
                outgoing["reasoning"] = {**(outgoing.get("reasoning") or {}), "effort": effort}

    async def _prepare_payload(self, request, record):
        payload = await request.json()
        json.dumps(payload, allow_nan=False)
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object.")
        return payload

    async def _observe_request(self, record, payload):
        """Scoped callers can observe prepared requests through hooks."""
        if self.artifacts is not None and record.captures.log is not None:
            record.captures.log.prepared(payload)

    def _headers(self, request: Request, record: RequestRecord) -> httpx2.Headers:
        blocked = PROTECTED_HEADERS | {
            name.strip().lower() for value in request.headers.getlist("connection") for name in value.split(",")}
        # Preserve repeated wire headers until a higher-priority layer replaces
        # that name. HTTPX updates are case-insensitive and replace all repeats.
        headers = httpx2.Headers([(key, value) for key, value in request.headers.raw
                                 if key.decode("latin-1").lower() not in blocked])
        provider = self.config.provider
        headers.update({key.lower(): value for key, value in provider.headers.items()})
        headers.update(record.prepared_headers)
        if self.upstream_protocol == ModelEndpoint.MESSAGES:
            headers.setdefault("anthropic-version", "2023-06-01")
        headers.update(_authentication_headers(provider))
        # An explicit empty credential clears lower-priority client authentication.
        for name in ("authorization", "x-api-key"):
            if name in headers and not headers[name].strip():
                del headers[name]
        headers["accept-encoding"] = "identity"
        return headers

    async def _forward(self, request, body, record):
        # All attempts share one preparation budget through complete JSON or the
        # first substantive SSE event. Stream iteration then keeps its per-read
        # and total request deadlines; the scoped owner also owns Turn expiry.
        async with asyncio.timeout(self.config.provider.response_preparation_timeout_seconds):
            return await self._attempts(request, body, record)

    async def _attempts(self, request, body, record):
        attempts = 1 if record.endpoint == ModelEndpoint.MODELS else self.config.provider.attempts
        while True:
            try:
                return await self._forward_once(request, body, record)
            except (_RetryableResponse, httpx2.HTTPError) as exc:
                error = (exc if isinstance(exc, ProxyError) else ProxyError(
                    ErrorCode.BACKEND_TIMEOUT if isinstance(exc, httpx2.TimeoutException)
                    else ErrorCode.BACKEND_ERROR, "Upstream request failed.",
                    diagnostics=ExceptionDiagnostic(
                        "model_proxy", "upstream.attempt", type(exc).__name__,
                        sanitize(str(exc), record.captures.diagnostic_secrets),
                        sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                    )))
                phase = exc.phase if isinstance(exc, _RetryableResponse) else "transport"
                error = diagnostics.decorate(error, record, phase,
                                             exc if not isinstance(exc, ProxyError) else exc.__cause__)
                report = ErrorReport("upstream" if isinstance(exc, ProxyError) else "transport",
                                     error.code.value, error.message,
                                     record.report.upstream_status or error.http_status, phase, error.diagnostics)
                record.update(upstream_attempt_errors=(*record.report.upstream_attempt_errors, report))
                record.finish_attempt(report)
                observe(record, "finish_attempt", report)
                self._audit_attempt(record, report)
                permanent = _permanent_upstream_error(record)
                retry = (record.report.upstream_attempts < attempts
                         and error.code not in _CONTROL_ERRORS and not permanent)
                if record.captures.log is not None:
                    record.captures.log.attempt_failed(exc)
                _log_upstream(record, "failed", phase=phase, code=error.code.value, retry=retry)
                delay = _retry_delay(record) if retry else 0
                reason = "retry_scheduled" if retry else (
                    "control_error" if error.code in _CONTROL_ERRORS else
                    "permanent_upstream_error" if permanent else "attempt_limit")
                record.captures.diagnostic["stop_reason"] = reason
                diagnostics.emit(record, "retry_decision", retry=retry, reason=reason,
                                 delay_ms=round(delay * 1000), **diagnostics.snapshot(record))
                if not retry:
                    if isinstance(exc, ProxyError):
                        raise error from exc
                    raise
                if record.upstream is not None:
                    await self._close_retry_upstream(record)
                record.update(outcome="pending", errors=(), upstream_complete=False,
                              usage=UsageReport(), finish_reasons=())
                await asyncio.sleep(delay)

    async def _forward_once(self, request, body, record):
        method, url = self._upstream_request(record)
        outgoing = self.client.build_request(method, url,
                                             headers=self._headers(request, record), json=body,
                                             extensions={"trace": tcp_keepalive})
        record.captures.diagnostic_secrets.update(secret_values(outgoing.headers, str(outgoing.url)))
        record.update(upstream_attempts=record.report.upstream_attempts + 1,
                      upstream_status=None, upstream_request_id=None)
        record.captures.diagnostic_secrets.update(diagnostics.secrets_from(
            tuple(outgoing.headers.multi_items()), tuple(outgoing.url.params.multi_items())))
        diagnostics.begin_attempt(record)
        observe(record, "start_attempt", body, outgoing.headers.items())
        if record.endpoint != ModelEndpoint.MODELS:
            await self._observe_upstream_request(record, body)
        self._write_audit({"event": "attempt_started", "request_id": record.report.request_id,
                           "attempt": record.report.upstream_attempts})
        _log_upstream(record, "started", phase="transport")
        if record.captures.log is not None:
            record.captures.log.start_attempt(outgoing)
        upstream = await self.client.send(outgoing, stream=True, follow_redirects=False)
        assert isinstance(upstream.stream, httpx2.AsyncByteStream)  # AsyncClient owns this stream.
        upstream.extensions['model_proxy_capture_all'] = self.artifacts is not None
        record.upstream, record.stream = upstream, upstream.stream
        upstream.stream = _DeferredCloseStream(
            record.stream, record.captures.log.record_response(upstream) if record.captures.log is not None else None,
            record=record)
        self.streams.add(upstream)
        headers = _filtered_headers(upstream.headers, _RESPONSE_HEADERS)
        record.captures.diagnostic["headers_received_at"] = diagnostics.now()
        record.captures.diagnostic["upstream_content_type"] = upstream.headers.get("content-type")
        record.captures.diagnostic["upstream_content_length"] = upstream.headers.get("content-length")
        record.update(upstream_status=upstream.status_code,
                      upstream_request_id=headers.get("x-request-id") or headers.get("request-id"))
        _log_upstream(record, "received", phase="http")
        self._write_audit({"event": "attempt_response", "request_id": record.report.request_id,
                           "attempt": record.report.upstream_attempts, "status": upstream.status_code})
        if not 200 <= upstream.status_code < 300:
            raise await self._http_error(upstream, record)
        if record.report.streaming:
            return await self._stream_response(upstream, record)
        return await self._plain_response(upstream, record)

    def _upstream_request(self, record):
        if record.endpoint == ModelEndpoint.MODELS:
            suffix = "/responses" if self.upstream_protocol == ModelEndpoint.RESPONSES else "/chat/completions"
            url = urlsplit(self.config.provider.url)
            if not url.path.endswith(suffix):
                raise ProxyError(ErrorCode.REQUEST_ERROR, "Models discovery requires a standard upstream path.")
            return "GET", url._replace(path=url.path.removesuffix(suffix) + "/models").geturl()
        return "POST", self.config.provider.url

    async def _http_error(self, upstream, record):
        error = error_from_bytes(upstream.status_code, await _error_body(upstream))
        return _RetryableResponse(error.code, error.message, error.http_status, phase="http",
                                  upstream=error.upstream, source=error.source)

    async def _plain_response(self, upstream, record):
        return await _plain_response(upstream, await upstream.aread(), self.upstream_protocol,
                                     record, self._observe_response, self._observe_upstream_response)

    async def _stream_response(self, upstream, record):
        if upstream.headers.get("content-type", "").split(";")[0].strip() != "text/event-stream":
            raw = await _error_body(upstream)
            try:
                payload = json.loads(raw) if raw else None
            except (ValueError, UnicodeError):
                payload = None
            error = (embedded_error(payload, native=True) if isinstance(payload, dict) else None)
            if error is not None:
                error = error_from_bytes(502, raw)
            error = error or ProxyError(ErrorCode.BACKEND_ERROR, "Expected an upstream SSE response.")
            raise _RetryableResponse(error.code, error.message, error.http_status, phase="sse",
                                     upstream=error.upstream, source=error.source)
        stream = self._converted_stream(upstream, record)
        prefix = []
        size = 0
        try:
            async for frame in stream:
                prefix.append(frame)
                if not (heartbeat(frame) if record.endpoint == self.upstream_protocol else
                        frame.startswith(b":") or frame == b'event: ping\ndata: {"type": "ping"}\n\n'):
                    break
                size += len(frame)
                if size > 65536:
                    raise ValueError("Too many pre-delivery heartbeat bytes.")
            else:
                raise ValueError("No substantive upstream SSE event.")
        except _ObserverError:
            await stream.aclose()
            raise
        except (ProxyError, ValueError, UnicodeError, TypeError) as exc:
            await stream.aclose()
            error = exc if isinstance(exc, ProxyError) else ProxyError(
                ErrorCode.BACKEND_ERROR, "Invalid initial upstream SSE response.",
                diagnostics=ExceptionDiagnostic(
                    "model_proxy", "response.initial_sse", type(exc).__name__,
                    sanitize(str(exc), record.captures.diagnostic_secrets),
                    sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                ))
            raise _RetryableResponse(error.code, error.message, error.status,
                                     phase="sse", upstream=error.upstream, source=error.source,
                                     diagnostics=error.diagnostics) from exc
        return StreamingResponse(self._deliver_stream(prefix, stream, record), media_type="text/event-stream",
                                 status_code=upstream.status_code)

    def _converted_stream(self, upstream, record) -> AsyncGenerator[bytes, None]:
        if record.endpoint == self.upstream_protocol:
            return _guard_stream(_native_stream(upstream, record, self._observe_response,
                                                self._observe_upstream_response), record)
        handler = {ModelEndpoint.MESSAGES: _messages_stream,
                   ModelEndpoint.RESPONSES: _responses_stream}.get(self.upstream_protocol, _chat_stream)
        return _guard_stream(handler(upstream, record.endpoint, record, self._observe_response,
                                    self._observe_upstream_response), record)

    async def _observe_response(self, record, response, *, streaming, upstream_protocol):
        """Business observers belong to the scoped extension, not the data plane."""

    async def _observe_upstream_request(self, record, body):
        """Scoped collectors may observe the actual per-attempt model input."""

    async def _observe_upstream_response(self, record, response, *, streaming, upstream_protocol):
        """Observe model output before client protocol/display conversion."""

    async def _deliver_stream(self, prefix, stream, record):
        try:
            for frame in prefix:
                yield frame
            async for frame in stream:
                yield frame
        finally:
            await stream.aclose()

    def _write_audit(self, payload):
        if self.artifacts is not None:
            self.artifacts.event(payload["event"], **{k: v for k, v in payload.items() if k != "event"})

    def _audit_attempt(self, record, error):
        self._write_audit({"event": "attempt_failed", "request_id": record.report.request_id,
                           "attempt": record.report.upstream_attempts, "status": record.report.upstream_status,
                           "error": error.summary()})

    def _audit(self, state):
        if state.record is None:
            return
        report = state.record.report
        self._write_audit({"event": "request_complete", "request_id": report.request_id, "model": state.model,
                           "attempts": report.upstream_attempts, "status": state.status,
                           "retry_reasons": [error.summary() for error in report.upstream_attempt_errors],
                           "latency_ms": round((time.monotonic() - state.started_at) * 1000),
                           "usage": asdict(report.usage), "outcome": report.outcome, "cleanup": report.cleanup,
                           "error": [error.summary() for error in report.errors],
                           "diagnostics": diagnostics.snapshot(state.record)})
