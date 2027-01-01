"""Observe native protocols without filtering fields or rewriting SSE frames."""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import aclosing
from dataclasses import dataclass
from time import monotonic

import httpx2

from model_proxy import diagnostics
from model_proxy.errors import embedded_error, stream_error_from_bytes
from model_proxy.protocols.openai_chat import Tail, incomplete_usage_frame
from model_proxy.protocols.sse import Decoder, FrameDecoder
from model_proxy.scope import RequestRecord
from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.reports import UsageReport
from model_proxy.usage import messages_input_tokens


_STREAM_YIELD_INTERVAL = 0.005


async def frames(upstream, *, tail: Tail | None = None, record=None):
    """Preserve framing, comments, IDs and extensions across transport chunks."""
    decoder = FrameDecoder()
    yield_deadline = monotonic() + _STREAM_YIELD_INTERVAL
    async with aclosing(upstream.aiter_bytes()) as chunks:
        while True:
            try:
                timeout = max(0, tail.deadline - monotonic()) if tail and tail.deadline is not None else None
                async with asyncio.timeout(timeout):
                    chunk = await anext(chunks)
            except StopAsyncIteration:
                break
            except (httpx2.TransportError, TimeoutError):
                if not tail or not tail.complete or (
                    decoder.pending and not incomplete_usage_frame(decoder.pending)
                ):
                    raise
                logging.getLogger("model_proxy.proxy").warning("Recovered completed Chat SSE transport tail.")
                return
            for frame in decoder.feed(chunk):
                if record is not None:
                    diagnostics.observe_frame(record, frame)
                yield frame
                if monotonic() >= yield_deadline:
                    # Buffered reads and frame delivery can both finish without scheduling another task.
                    await asyncio.sleep(0)
                    yield_deadline = monotonic() + _STREAM_YIELD_INTERVAL
    if tail and tail.complete and decoder.pending and incomplete_usage_frame(decoder.pending):
        logging.getLogger("model_proxy.proxy").warning("Recovered incomplete Chat SSE usage tail.")
        return
    for frame in decoder.feed(b"", final=True):
        if record is not None:
            diagnostics.observe_frame(record, frame)
        yield frame


def _event(frame):
    events = Decoder().feed(frame, final=True)
    return events[0] if events else None


def heartbeat(frame: bytes) -> bool:
    parsed = _event(frame)
    if parsed is None or parsed.data is None or parsed.event == "ping":
        return True
    try:
        payload = json.loads(parsed.data)
    except ValueError:
        return False
    return isinstance(payload, dict) and payload.get("type") == "ping"


def observe_native(payload: dict, record: RequestRecord) -> None:
    """Optional statistics never validate a native response or invent token counts."""
    usage = payload.get("usage")
    previous = record.report.usage
    if isinstance(usage, dict):
        if record.endpoint == ModelEndpoint.MESSAGES:
            usage = {**usage, "input_tokens": messages_input_tokens(usage)}
        counts = [usage.get("prompt_tokens", usage.get("input_tokens")),
                  usage.get("completion_tokens", usage.get("output_tokens")), usage.get("total_tokens")]
        prompt, completion, total = [value if type(value) is int and value >= 0 else fallback
                                    for value, fallback in zip(counts, (previous.prompt_tokens,
                                                                       previous.completion_tokens,
                                                                       previous.total_tokens))]
        if (record.endpoint != ModelEndpoint.CHAT_COMPLETIONS and counts[2] is None
                and prompt is not None and completion is not None):
            total = prompt + completion
        record.update(usage=UsageReport(prompt, completion, total, previous.complete))
    reasons = dict(record.report.finish_reasons)
    choices = payload.get("choices")
    for choice in choices if isinstance(choices, list) else []:
        if (isinstance(choice, dict) and type(choice.get("index")) is int
                and isinstance(choice.get("finish_reason"), str) and choice["finish_reason"]):
            reasons[choice["index"]] = choice["finish_reason"]
    reason = payload.get("stop_reason") or payload.get("status")
    if isinstance(reason, str) and reason:
        reasons[0] = reason
    record.update(finish_reasons=tuple(sorted(reasons.items())))


@dataclass
class NativeStream:
    record: RequestRecord
    complete: bool = False

    def accept(self, frame: bytes) -> dict | None:
        parsed = _event(frame)
        if parsed is None or parsed.data is None or parsed.event == "ping":
            return None
        if parsed.event == "error":
            raise stream_error_from_bytes(parsed.data.encode())
        if parsed.data == "[DONE]" and self.record.endpoint == ModelEndpoint.CHAT_COMPLETIONS:
            self._finish()
            return None
        payload = _payload(parsed)
        if payload is None:
            return None
        kind = payload.get("type") or parsed.event
        if kind == "response.failed":
            raise stream_error_from_bytes(json.dumps(payload).encode())
        error = embedded_error(payload, native=True)
        if error:
            raise error
        observe_native(payload, self.record)
        if isinstance(payload.get("delta"), dict):
            observe_native(payload["delta"], self.record)
        for name in ("message", "response"):
            if isinstance(payload.get(name), dict):
                observe_native(payload[name], self.record)
        if ((self.record.endpoint == ModelEndpoint.MESSAGES and kind == "message_stop")
                or (self.record.endpoint == ModelEndpoint.RESPONSES
                    and kind in ("response.completed", "response.incomplete"))):
            self._finish()
        return None if kind == "ping" or parsed.event == "ping" else payload

    def _finish(self):
        self.complete = True
        self.record.complete_upstream()


def _payload(parsed):
    # Unknown named events are opaque extensions, regardless of whether their data
    # happens to be valid JSON. Only model events participate in validation/control.
    opaque = parsed.event and parsed.event not in {
        "message_start", "message_delta", "message_stop", "content_block_start", "content_block_delta",
        "content_block_stop", "response.created", "response.queued", "response.in_progress",
        "response.completed", "response.incomplete", "response.failed", "response.output_item.added",
        "response.output_item.done", "response.content_part.added", "response.content_part.done",
        "response.output_text.delta", "response.output_text.done", "response.refusal.delta", "response.refusal.done",
        "response.function_call_arguments.delta", "response.function_call_arguments.done",
        "response.reasoning_summary_part.added", "response.reasoning_summary_part.done",
        "response.reasoning_summary_text.delta", "response.reasoning_summary_text.done",
        "response.reasoning_text.delta", "response.reasoning_text.done",
    }
    try:
        payload = json.loads(parsed.data)
    except ValueError:
        if opaque:
            return None
        raise
    if opaque:
        # Opaque data needs no schema, but explicit control errors keep their contract.
        error = embedded_error(payload, native=True) if isinstance(payload, dict) else None
        if error:
            raise error
        return None
    json.dumps(payload, allow_nan=False)
    if not isinstance(payload, dict):
        raise ValueError("SSE model data must be an object.")
    return payload
