"""Shared protocol responses, SSE conversion and bounded connection cleanup."""

from __future__ import annotations

import asyncio
import json
import logging
import math
from dataclasses import dataclass
from typing import AsyncGenerator

import httpx2
from openai.types.chat import ChatCompletion, ChatCompletionChunk
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from model_proxy import diagnostics
from model_proxy.errors import ERROR_BODY_LIMIT, ProxyError, embedded_error, error_from_bytes, stream_error_from_bytes
from model_proxy.types.errors import ErrorCode, ErrorSource
from model_proxy.telemetry import observe
from model_proxy.protocols import (
    anthropic_messages, messages_upstream, openai_chat, openai_responses, responses_upstream,
)
from model_proxy.protocols.sse import Decoder, IncompleteSSE, SSE_INTERRUPTION_ERRORS, encode
from model_proxy.protocols.usage import merge
from model_proxy.artifacts import BodyCapture
from model_proxy.scope import RequestRecord
from model_proxy.native import NativeStream, frames, observe_native
from model_proxy.types.config import HOP_HEADERS
from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.diagnostics import format_traceback, sanitize
from model_proxy.types.reports import ExceptionDiagnostic, ErrorReport


CLEANUP_TIMEOUT_SECONDS = 5.0
# Preserve the embedded logger identity when moving shared helpers out of proxy.py.
logger = logging.getLogger("model_proxy.proxy")

@dataclass
class _RetryableResponse(ProxyError):
    """An upstream failure before response delivery, not a codec or hook failure."""

    phase: str = "response"


def _log_upstream(record: RequestRecord, event: str, *, phase: str,
                  code: str = "none", retry: bool = False) -> None:
    # Only locally generated identifiers, enums and numeric facts; never raw errors or headers.
    logger.log(
        logging.WARNING if event in {"failed", "budget_exhausted"} else logging.INFO,
        "Upstream attempt %s: request_id=%s step=%s attempt=%s upstream_status=%s "
        "protocol=%s streaming=%s phase=%s code=%s retry=%s",
        event, record.report.request_id, record.report.step, record.report.upstream_attempts,
        record.report.upstream_status, record.report.protocol, record.report.streaming, phase, code, retry,
    )


class _ObserverError(ProxyError):
    """Observer failures must not cause another upstream generation."""


def _record_stream_error(record: RequestRecord, error: ProxyError, source: str, cause: Exception) -> None:
    if not record.report.upstream_complete and (
            isinstance(cause, SSE_INTERRUPTION_ERRORS) or error.source is ErrorSource.PROVIDER):
        record.update(sse_interrupted=True)
    record.captures.diagnostic["stop_reason"] = "delivery_started_no_replay"
    record.error(error, source, phase="sse")
    record.finish_attempt()
    if record.response_started:
        _log_upstream(record, "failed", phase="sse", code=error.code.value)


def _log_response_error(record: RequestRecord, error: Exception) -> None:
    if isinstance(error, httpx2.HTTPError):
        return
    # Exception messages and tracebacks may contain upstream content or credentials.
    logger.warning(
        "Unable to process upstream response: request_id=%s step=%s attempt=%s "
        "upstream_status=%s protocol=%s streaming=%s error_type=%s",
        record.report.request_id, record.report.step, record.report.upstream_attempts,
        record.report.upstream_status, record.report.protocol, record.report.streaming,
        type(error).__name__,
    )


def _response_payload(raw: bytes, record: RequestRecord, upstream_protocol: ModelEndpoint) -> dict:
    try:
        payload = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        _log_response_error(record, exc)
        raise _RetryableResponse(ErrorCode.BACKEND_ERROR, "Invalid upstream JSON response.",
                                 diagnostics=ExceptionDiagnostic(
                                     "model_proxy", "response.parse_json", type(exc).__name__,
                                     sanitize(str(exc), record.captures.diagnostic_secrets),
                                     sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                                 )) from exc
    try:
        json.dumps(payload, allow_nan=False)
        if not isinstance(payload, dict):
            raise ValueError("Invalid upstream payload.")
    except (ValueError, TypeError) as exc:
        _log_response_error(record, exc)
        raise ProxyError(ErrorCode.BACKEND_ERROR, "Invalid or unsupported upstream response.",
                         diagnostics=ExceptionDiagnostic(
                             "model_proxy", "response.validate_or_convert", type(exc).__name__,
                             sanitize(str(exc), record.captures.diagnostic_secrets),
                             sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                         )) from exc
    error = embedded_error(payload, native=record.endpoint == upstream_protocol)
    if error:
        error = error_from_bytes(502, raw)
        raise _RetryableResponse(error.code, error.message, error.status,
                                 upstream=error.upstream, source=error.source)
    if (record.endpoint != ModelEndpoint.MODELS and upstream_protocol == ModelEndpoint.CHAT_COMPLETIONS
            and openai_chat.empty_response(payload)):
        raise _RetryableResponse(ErrorCode.BACKEND_ERROR, "Empty upstream Chat response.")
    return payload


def _retry_delay(record: RequestRecord) -> float:
    delay = 0.5 * record.report.upstream_attempts
    if record.upstream is not None:
        try:
            requested = float(record.upstream.headers.get("retry-after", "0"))
        except ValueError:
            requested = 0
        if math.isfinite(requested):
            delay = max(delay, requested)
    return min(delay, 5.0)


def _filtered_headers(headers, allowed: set[str]) -> dict[str, str]:
    entries = list(headers.items())
    connection_fields = {name.strip().lower() for key, value in entries if key.lower() == "connection"
                         for name in value.split(",")}
    forwarded = allowed - HOP_HEADERS - connection_fields
    return {key.lower(): value for key, value in entries if key.lower() in forwarded}


def _validate_timeout(timeout: float) -> None:
    if not math.isfinite(timeout) or timeout < 0:
        raise ValueError("Timeout must be finite and nonnegative.")


class _DeferredCloseStream(httpx2.AsyncByteStream):
    """HTTPX may finish decoding before downstream send; the request owns close."""

    def __init__(self, stream: httpx2.AsyncByteStream, response_log: BodyCapture | None = None,
                 *, record=None) -> None:
        self.stream = stream
        self.response_log = response_log
        self.record = record

    async def __aiter__(self):
        complete = False
        try:
            async for chunk in self.stream:
                if self.record is not None:
                    diagnostics.observe_bytes(self.record, chunk)
                if self.response_log is not None:
                    self.response_log.append(chunk)
                yield chunk
            complete = True
        finally:
            if self.response_log is not None:
                self.response_log.finish(complete)

    async def aclose(self) -> None:
        pass


async def _with_disconnect(request: Request, operation, record: RequestRecord) -> None:
    pending = asyncio.create_task(operation)
    disconnected = asyncio.create_task(_disconnected(request))
    record.children.update((pending, disconnected))
    try:
        done, _ = await asyncio.wait({pending, disconnected}, return_when=asyncio.FIRST_COMPLETED)
        if pending in done:
            await pending
        else:
            record.update(outcome="disconnected")
            raise asyncio.CancelledError
    finally:
        for task in (pending, disconnected):
            if not task.done():
                task.cancel()
            elif task.done():
                _consume_exception(task)
                record.children.discard(task)


async def _disconnected(request: Request) -> None:
    while True:
        if (await request.receive())["type"] == "http.disconnect":
            return


async def _cleanup_record(record: RequestRecord) -> None:
    deadline = asyncio.get_running_loop().time() + CLEANUP_TIMEOUT_SECONDS
    errors = list(record.report.cleanup_errors)
    if record.children:
        try:
            await _wait_cleanup(record.children, deadline)
        except Exception as exc:
            errors.append(ErrorReport("cleanup", ErrorCode.CLEANUP_FAILED.value,
                                      "Request tasks did not cleanly exit.", ErrorCode.CLEANUP_FAILED.status,
                                      diagnostics=ExceptionDiagnostic(
                                          "model_proxy", "request.tasks_cleanup", type(exc).__name__,
                                          sanitize(str(exc), record.captures.diagnostic_secrets),
                                          sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                                      )))
    if record.stream is not None:
        closing = asyncio.create_task(record.stream.aclose())
        record.children.add(closing)
        try:
            await _wait_cleanup({closing}, deadline)
            if closing.cancelled():
                raise RuntimeError("Upstream cleanup was cancelled.")
        except Exception as exc:
            errors.append(ErrorReport("cleanup", ErrorCode.CLEANUP_FAILED.value,
                                      "Upstream connection cleanup failed.", ErrorCode.CLEANUP_FAILED.status,
                                      diagnostics=ExceptionDiagnostic(
                                          "model_proxy", "upstream.connection_cleanup", type(exc).__name__,
                                          sanitize(str(exc), record.captures.diagnostic_secrets),
                                          sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                                      )))
        if record.upstream is not None:
            await record.upstream.aclose()
    record.update(cleanup="failed" if errors else "complete", cleanup_errors=tuple(errors))


async def _plain_response(
    upstream: httpx2.Response,
    raw: bytes,
    upstream_protocol: ModelEndpoint,
    record: RequestRecord,
    observer,
    upstream_observer=None,
) -> Response:
    endpoint = record.endpoint
    payload = _response_payload(raw, record, upstream_protocol)
    try:
        if endpoint != ModelEndpoint.MODELS:
            observe(record, "response", payload, False)
            await _notify_upstream(upstream_observer, record, payload, False, upstream_protocol)
            if endpoint == upstream_protocol:
                observe_native(payload, record)
            elif upstream_protocol == ModelEndpoint.CHAT_COMPLETIONS:
                openai_chat.response_body(payload)
                record.observe(payload)
                if endpoint == ModelEndpoint.MESSAGES:
                    payload = anthropic_messages.response_body(payload)
                elif endpoint == ModelEndpoint.RESPONSES:
                    payload = openai_responses.response_body(payload, text=(record.responses.client or {}).get("text"))
            elif upstream_protocol == ModelEndpoint.MESSAGES:
                converted = messages_upstream.response_body(
                    payload, endpoint, responses_options=record.responses.client)
                record.observe_messages(payload)
                payload = converted
            else:
                converted = responses_upstream.response_body(payload, endpoint, replay=record.responses.replay)
                record.observe_responses(payload)
                payload = converted
            await observer(
                    record,
                    (ChatCompletion.model_construct(**payload)
                     if endpoint == ModelEndpoint.CHAT_COMPLETIONS else payload),
                    streaming=False, upstream_protocol=upstream_protocol,
                )
        record.complete_upstream()
    except (ValueError, UnicodeError, TypeError) as exc:
        _log_response_error(record, exc)
        raise ProxyError(ErrorCode.BACKEND_ERROR, "Invalid or unsupported upstream response.",
                         diagnostics=ExceptionDiagnostic(
                             "model_proxy", "response.validate_or_convert", type(exc).__name__,
                             sanitize(str(exc), record.captures.diagnostic_secrets),
                             sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                         )) from exc
    if endpoint == upstream_protocol:
        return Response(raw, status_code=upstream.status_code, media_type="application/json")
    if (endpoint in {ModelEndpoint.MESSAGES, ModelEndpoint.RESPONSES}
            or upstream_protocol != ModelEndpoint.CHAT_COMPLETIONS):
        return JSONResponse(payload, status_code=upstream.status_code)
    return Response(raw, status_code=upstream.status_code, media_type="application/json")


async def _error_body(upstream: httpx2.Response) -> bytes | None:
    body = bytearray()
    oversized = False
    async for chunk in upstream.aiter_bytes():
        if len(body) + len(chunk) > ERROR_BODY_LIMIT:
            oversized = True
            if not upstream.extensions.get('model_proxy_capture_all'):
                return None
        if not oversized:
            body.extend(chunk)
    return None if oversized else bytes(body)


async def _events(upstream: httpx2.Response, *, tail: openai_chat.Tail | None = None, record=None):
    decoder = Decoder()
    async for frame in frames(upstream, tail=tail, record=record):
        for event in decoder.feed(frame):
            yield event
    for event in decoder.feed(b"", final=True):
        yield event


async def _guard_stream(stream, record: RequestRecord) -> AsyncGenerator[bytes, None]:
    sequence = 0
    try:
        async for frame in stream:
            if record.endpoint == ModelEndpoint.RESPONSES:
                for event in Decoder().feed(frame, final=True):
                    if event.data:
                        try:
                            payload = json.loads(event.data)
                        except ValueError:
                            continue
                        if isinstance(payload, dict) and type(payload.get("sequence_number")) is int:
                            sequence = max(sequence, payload["sequence_number"])
            yield frame
    except (ProxyError, httpx2.HTTPError, ValueError, UnicodeError, TypeError, KeyError) as exc:
        source = "upstream"
        if isinstance(exc, ProxyError):
            error = exc
        elif isinstance(exc, httpx2.TimeoutException):
            error = ProxyError(ErrorCode.BACKEND_TIMEOUT, "Upstream stream timed out.",
                               diagnostics=ExceptionDiagnostic(
                                   "model_proxy", "upstream.read_stream", type(exc).__name__,
                                   sanitize(str(exc), record.captures.diagnostic_secrets),
                                   sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                               ))
            source = "transport"
        else:
            _log_response_error(record, exc)
            error = ProxyError(ErrorCode.BACKEND_ERROR, "Invalid or interrupted upstream stream.",
                               diagnostics=ExceptionDiagnostic(
                                   "model_proxy", "response.stream", type(exc).__name__,
                                   sanitize(str(exc), record.captures.diagnostic_secrets),
                                   sanitize(format_traceback(exc), record.captures.diagnostic_secrets),
                               ))
        record.captures.diagnostic["stop_reason"] = ("delivery_started_no_replay" if record.response_started
                                                     else "initial_stream_failure")
        error = diagnostics.decorate(error, record, "sse", exc if not isinstance(exc, ProxyError) else exc.__cause__)
        if not record.response_started:
            raise error from exc
        _record_stream_error(record, error, source, exc)
        if record.upstream is not None:
            error = error.redacted(record.upstream.request.headers.multi_items(),
                                   query=record.upstream.request.url.query)
        yield _stream_error(error, record.endpoint, sequence + 1)
    finally:
        await stream.aclose()


async def _chat_stream(
    upstream: httpx2.Response,
    endpoint: ModelEndpoint,
    record: RequestRecord,
    observer,
    upstream_observer=None,
) -> AsyncGenerator[bytes, None]:
    tracker = openai_chat.Stream()
    tail = openai_chat.Tail()
    converter = (anthropic_messages.Stream()
                 if endpoint == ModelEndpoint.MESSAGES else
                 openai_responses.Stream(text=(record.responses.client or {}).get("text")))
    async for event in _events(upstream, tail=tail, record=record):
        if event.event == "error":
            raise stream_error_from_bytes((event.data or "").encode())
        if event.event == "ping":
            continue
        if event.data is None:
            if event.comment:
                yield encode({"type": "ping"}, "ping") if endpoint == ModelEndpoint.MESSAGES else b": ping\n\n"
            continue
        if event.data == "[DONE]":
            break
        payload = json.loads(event.data)
        json.dumps(payload, allow_nan=False)
        if isinstance(payload, dict):
            if error := embedded_error(payload):
                raise error
            if payload.get("type") == "ping":
                continue
        payload = openai_chat.conversion_chunk(payload)
        observe(record, "response", payload, True)
        tracker.accept(payload)
        await _notify_upstream(upstream_observer, record, payload, True, ModelEndpoint.CHAT_COMPLETIONS)
        record.observe(payload)
        tail.observe(payload)
        for output in converter.accept(payload):
            await _notify_stream_output(output, endpoint, record, observer, ModelEndpoint.CHAT_COMPLETIONS)
            yield output
    tracker.finish()
    outputs = converter.finish()
    record.complete_upstream()
    for output in outputs:
        await _notify_stream_output(output, endpoint, record, observer, ModelEndpoint.CHAT_COMPLETIONS)
        yield output


async def _native_stream(upstream, record, observer, upstream_observer=None) -> AsyncGenerator[bytes, None]:
    tracker = NativeStream(record)
    tail = openai_chat.Tail() if record.endpoint == ModelEndpoint.CHAT_COMPLETIONS else None
    async for frame in frames(upstream, tail=tail, record=record):
        payload = tracker.accept(frame)
        if payload is not None:
            await _notify_upstream(upstream_observer, record, payload, True, record.endpoint)
            observe(record, "response", payload, True)
            if tail is not None:
                tail.observe(payload)
            response = (ChatCompletionChunk.model_construct(**payload)
                        if record.endpoint == ModelEndpoint.CHAT_COMPLETIONS else payload)
            try:
                await observer(record, response, streaming=True, upstream_protocol=record.endpoint)
            except ProxyError as exc:
                raise _ObserverError(exc.code, exc.message, exc.status, diagnostics=exc.diagnostics) from exc
        yield frame
        if tracker.complete:
            return
    if tail is not None and tail.complete:
        record.complete_upstream()
        return
    raise IncompleteSSE("Upstream stream ended without its terminal event.")


async def _notify_stream_output(output: bytes, endpoint: ModelEndpoint, record: RequestRecord,
                                observer, upstream_protocol: ModelEndpoint) -> None:
    decoder = Decoder()
    events = decoder.feed(output, final=True)
    for event in events:
        if event.data is None or event.data == "[DONE]" or event.event == "ping":
            continue
        payload = json.loads(event.data)
        if endpoint == ModelEndpoint.CHAT_COMPLETIONS:
            response = ChatCompletionChunk.model_construct(**payload)
        else:
            response = payload
        try:
            await observer(record, response, streaming=True, upstream_protocol=upstream_protocol)
        except ProxyError as exc:
            raise _ObserverError(exc.code, exc.message, exc.status, diagnostics=exc.diagnostics) from exc


async def _notify_upstream(observer, record, payload, streaming, protocol):
    if observer is not None:
        try:
            await observer(record, payload, streaming=streaming, upstream_protocol=protocol)
        except ProxyError as exc:
            raise _ObserverError(exc.code, exc.message, exc.status, diagnostics=exc.diagnostics) from exc


async def _messages_stream(upstream: httpx2.Response, endpoint: ModelEndpoint,
                           record: RequestRecord, observer, upstream_observer=None) -> AsyncGenerator[bytes, None]:
    tracker = messages_upstream.Stream(responses_options=record.responses.client,
                                       chat_include_usage=record.responses.chat_include_usage)
    async for event in _events(upstream, record=record):
        payload = _messages_event(event)
        if payload is None:
            continue
        observe(record, "response", payload, True)
        kind, parsed = tracker.accept(event.event, payload)
        await _notify_upstream(upstream_observer, record, payload, True, ModelEndpoint.MESSAGES)
        if kind == "message_delta":
            initial = (tracker.message or {}).get("usage") or {}
            usage = merge(initial, payload.get("usage") or {})
            record.observe_messages({"usage": usage, "stop_reason": tracker.reason})
        if kind == "message_stop":
            tracker.complete()
        encoded_outputs = [
            encode(output, output["type"] if isinstance(output, dict) and endpoint != ModelEndpoint.CHAT_COMPLETIONS
                   else None)
            for output in tracker.output(kind, parsed, endpoint)
        ]
        for encoded in encoded_outputs:
            await _notify_stream_output(encoded, endpoint, record, observer, ModelEndpoint.MESSAGES)
        if kind == "message_stop":
            record.complete_upstream()
        for encoded in encoded_outputs:
            yield encoded
        if kind == "message_stop":
            if endpoint == ModelEndpoint.CHAT_COMPLETIONS:
                yield encode("[DONE]")
            return
    raise IncompleteSSE("Upstream Messages stream is incomplete.")


async def _responses_stream(upstream: httpx2.Response, endpoint: ModelEndpoint,
                            record: RequestRecord, observer, upstream_observer=None) -> AsyncGenerator[bytes, None]:
    tracker = responses_upstream.Stream(endpoint, replay=record.responses.replay)
    async for event in _events(upstream, record=record):
        payload = _messages_event(event)
        if payload is None:
            continue
        if payload.get("type") == "response.failed":
            raise stream_error_from_bytes(json.dumps(payload).encode())
        observe(record, "response", payload, True)
        outputs = tracker.accept(event.event, payload)
        await _notify_upstream(upstream_observer, record, payload, True, ModelEndpoint.RESPONSES)
        if tracker.stopped:
            assert tracker.response is not None  # Terminal validation stores the final response.
            record.observe_responses(tracker.response)
        encoded_outputs = [encode(output, output["type"] if endpoint != ModelEndpoint.CHAT_COMPLETIONS else None)
                           for output in outputs]
        for encoded in encoded_outputs:
            await _notify_stream_output(encoded, endpoint, record, observer, ModelEndpoint.RESPONSES)
        if tracker.stopped:
            record.complete_upstream()
        for encoded in encoded_outputs:
            yield encoded
        if tracker.stopped:
            if endpoint == ModelEndpoint.CHAT_COMPLETIONS:
                yield encode("[DONE]")
            return
    raise IncompleteSSE("Upstream Responses stream is incomplete.")


def _messages_event(event) -> dict | None:
    if event.event == "error":
        raise stream_error_from_bytes((event.data or "").encode())
    if event.data is None:
        return None
    payload = json.loads(event.data)
    json.dumps(payload, allow_nan=False)
    if not isinstance(payload, dict):
        raise ValueError("Invalid Messages stream event.")
    if (error := embedded_error(payload)):
        raise error
    return payload


def _stream_error(error: ProxyError, endpoint: ModelEndpoint, sequence_number: int = 1) -> bytes:
    payload = error.payload(endpoint)
    if endpoint == ModelEndpoint.RESPONSES:
        payload = {**payload["error"], "type": "error", "sequence_number": sequence_number}
    event = "error" if endpoint in {ModelEndpoint.MESSAGES, ModelEndpoint.RESPONSES} else None
    return encode(payload, event)


async def _wait_cleanup(tasks: set[asyncio.Task], deadline: float) -> None:
    done, pending = await asyncio.wait(tasks, timeout=max(0, deadline - asyncio.get_running_loop().time()))
    for task in pending:
        task.cancel()
        task.add_done_callback(_consume_exception)
    errors = [error for task in done if not task.cancelled() if (error := task.exception()) is not None]
    if errors:
        raise errors[0]
    if pending:
        raise RuntimeError("Model Proxy request cleanup timed out.")


def _consume_exception(task: asyncio.Task) -> None:
    if not task.cancelled():
        task.exception()
