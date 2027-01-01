"""Send a user message to a running agent and read its reply.

The agent answers on the REST webhook with ``stream=true``: NDJSON lines, or a
JSON array from servers that do not stream. Both are read into one
:class:`BotReplyMetrics`, with the perceived latency measured at the client.
"""

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import aiohttp
import structlog

from rasa.builder.runtime.client import DeploymentClient
from rasa.builder.runtime.errors import RuntimeAuthError

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class BotReplyMetrics:
    """Bot reply text and perceived-latency timings from one REST stream.

    ``turn_latency_ms`` is stamped when the last ``text`` NDJSON line arrives,
    not when the HTTP stream closes, so post-reply server work (e.g. tracker
    save, ``discover_facts``) is excluded from perceived reply latency.
    """

    texts: List[str]
    ttft_ms: Optional[float]
    turn_latency_ms: Optional[float]


# JSON array from the classic REST webhook (no ``stream=true``).
_JSON_CONTENT_TYPES = frozenset({"application/json", "text/json"})


class _UnparseableStreamBody(Exception):
    """Raised when a ``stream=true`` body is neither NDJSON nor a JSON array."""


async def send_user_message(
    agent: DeploymentClient,
    conversation_id: str,
    text: str,
    *,
    metadata: Optional[Dict[str, Any]] = None,
    max_attempts: int = 1,
    retry_backoff_s: float = 0.0,
) -> BotReplyMetrics:
    """Send a user message over the REST SSE stream and return bot reply metrics.

    Prefers ``?stream=true`` so perceived latency (time to first bot text and
    full turn duration) can be measured at the simulated client.

    A classic JSON-array body on the stream request is parsed in place. An
    HTTP 200 whose body is neither NDJSON nor a JSON array fails this turn
    immediately: the webhook already processed the message, so retrying or
    posting again without ``stream`` would duplicate the turn. With
    ``max_attempts`` above 1, HTTP errors, connection failures, and timeouts
    retry the streaming request with linear backoff. A timeout may come after
    the agent processed the message, so such a retry can duplicate the turn;
    the runtime client itself retries only requests that never reached the
    agent.

    Args:
        agent: The running agent the message is sent to.
        conversation_id: Rasa conversation (sender) id.
        text: User message text.
        metadata: Optional webhook metadata.
        max_attempts: Total tries before giving up.
        retry_backoff_s: Seconds to wait before a retry, times the attempt
            number.

    Returns:
        ``BotReplyMetrics`` with assembled bot text and optional latency fields.

    Raises:
        RuntimeError: when the stream returns HTTP 200 with an unparseable
            body, or when all attempts failed. The last failure is its cause.
        RuntimeAuthError: on HTTP 401 or 403, without retrying.
    """
    last_exc: Optional[Exception] = None

    for attempt in range(1, max_attempts + 1):
        try:
            t0 = time.perf_counter()
            async with agent.open_message_stream(
                conversation_id, text, metadata
            ) as resp:
                try:
                    return await _read_preferred_bot_reply(resp, t0)
                except _UnparseableStreamBody as exc:
                    structlogger.error(
                        "rasa.simulation.send_message.unparseable_stream_body",
                        error=repr(exc),
                    )
                    raise RuntimeError(
                        "send_message received HTTP 200 with an unparseable "
                        f"stream body: {exc}"
                    ) from exc
        except (RuntimeError, RuntimeAuthError):
            raise
        except Exception as exc:
            last_exc = exc
            structlogger.warning(
                "rasa.simulation.send_message.failed",
                attempt=attempt,
                max_attempts=max_attempts,
                error=repr(exc),
            )

        if attempt < max_attempts:
            await asyncio.sleep(retry_backoff_s * attempt)

    structlogger.error(
        "rasa.simulation.send_message.exhausted",
        max_attempts=max_attempts,
        error=repr(last_exc),
    )
    raise RuntimeError(
        f"send_message failed after {max_attempts} attempts: {last_exc!r}"
    ) from last_exc


async def _read_preferred_bot_reply(
    resp: aiohttp.ClientResponse,
    t0: float,
) -> BotReplyMetrics:
    """Parse a ``stream=true`` response as NDJSON, or as a JSON array body."""
    if resp.content_type in _JSON_CONTENT_TYPES:
        return await _read_unary_bot_reply(resp, t0)
    return await _read_streaming_bot_reply(resp, t0)


async def _read_unary_bot_reply(
    resp: aiohttp.ClientResponse,
    t0: float,
) -> BotReplyMetrics:
    """Parse a classic REST JSON-array webhook body."""
    try:
        data = await resp.json(content_type=None)
    except (aiohttp.ContentTypeError, ValueError) as exc:
        raise _UnparseableStreamBody(repr(exc)) from exc
    texts = _texts_from_rest_payload(data)
    if texts is None:
        raise _UnparseableStreamBody("response JSON is not a list of messages")
    return BotReplyMetrics(
        texts=texts,
        ttft_ms=None,
        turn_latency_ms=(time.perf_counter() - t0) * 1000,
    )


def _texts_from_rest_payload(data: Any) -> Optional[List[str]]:
    """Return bot texts from a REST JSON array, or ``None`` if the shape is wrong."""
    if not isinstance(data, list):
        return None
    return [msg["text"] for msg in data if isinstance(msg, dict) and msg.get("text")]


async def _read_streaming_bot_reply(
    resp: aiohttp.ClientResponse,
    t0: float,
) -> BotReplyMetrics:
    """Parse NDJSON lines from a REST SSE response and record latency timings.

    All ``text`` payloads in the stream are concatenated into a single bot
    reply for the turn. Multi-message turns are not split on the client;
    see tracker ``BotUttered`` events when per-utterance fidelity is needed.

    ``turn_latency_ms`` is updated on every ``text`` event so multi-message
    turns measure time until the final bot text, excluding work after the
    last visible reply when the stream stays open until ``handle_message``
    completes.

    A JSON-array body (classic non-stream webhook) is accepted from the same
    response. Any other unparseable body raises ``_UnparseableStreamBody``.

    Concatenated ``texts`` are only a prompt/fallback view of the stream.
    Evaluation overlays tracker ``BotUttered`` events onto ``turn.bot`` so
    the judge sees utterance boundaries.
    """
    reply = _NdjsonReplyReader(t0)
    raw = b""

    async for chunk in resp.content.iter_any():
        raw += chunk
        if not reply.failed:
            reply.feed(chunk)

    reply.flush()
    if reply.failed:
        return _metrics_from_buffered_rest_body(raw, t0)
    return reply.metrics()


_NDJSON_SKIP = object()
_NDJSON_FAIL = object()


class _NdjsonReplyReader:
    """Accumulates NDJSON stream events into one bot reply with timings.

    Once a line fails to parse the reader stops consuming: the caller falls
    back to parsing the fully buffered body as a classic REST JSON array.
    """

    def __init__(self, t0: float) -> None:
        self.failed = False
        self._t0 = t0
        self._buffer = b""
        self._text_parts: List[str] = []
        self._ttft_ms: Optional[float] = None
        self._turn_latency_ms: Optional[float] = None

    def feed(self, chunk: bytes) -> None:
        """Consume every complete NDJSON line available in ``chunk``."""
        self._buffer += chunk
        while b"\n" in self._buffer:
            line, self._buffer = self._buffer.split(b"\n", 1)
            if not self._consume(line):
                return

    def flush(self) -> None:
        """Consume a final object that arrived without a trailing newline."""
        if self.failed or not self._buffer.strip():
            return
        self._consume(self._buffer)
        self._buffer = b""

    def metrics(self) -> BotReplyMetrics:
        """Return the assembled reply, defaulting latency to the read duration."""
        turn_latency_ms = self._turn_latency_ms
        if turn_latency_ms is None:
            turn_latency_ms = (time.perf_counter() - self._t0) * 1000
        assembled = "".join(self._text_parts)
        return BotReplyMetrics(
            texts=[assembled] if assembled else [],
            ttft_ms=self._ttft_ms,
            turn_latency_ms=turn_latency_ms,
        )

    def _consume(self, line: bytes) -> bool:
        """Parse one line; return ``False`` once the stream is unparseable."""
        parsed = _parse_ndjson_line(line)
        if parsed is _NDJSON_FAIL:
            self.failed = True
            return False
        if parsed is not _NDJSON_SKIP:
            self._record(parsed.get("text"))
        return True

    def _record(self, event_text: Optional[str]) -> None:
        if not event_text:
            return
        now_ms = (time.perf_counter() - self._t0) * 1000
        if self._ttft_ms is None:
            self._ttft_ms = now_ms
        self._turn_latency_ms = now_ms
        self._text_parts.append(event_text)


def _parse_ndjson_line(line: bytes) -> Any:
    """Decode one NDJSON line into a dict, or a skip/fail sentinel."""
    try:
        line_str = line.decode().strip()
    except UnicodeDecodeError:
        return _NDJSON_FAIL
    if not line_str:
        return _NDJSON_SKIP
    try:
        event = json.loads(line_str)
    except json.JSONDecodeError:
        return _NDJSON_FAIL
    if isinstance(event, list):
        return _NDJSON_FAIL
    if not isinstance(event, dict):
        return _NDJSON_FAIL
    return event


def _metrics_from_buffered_rest_body(raw: bytes, t0: float) -> BotReplyMetrics:
    """Parse a fully buffered body as a REST JSON array, or raise."""
    try:
        data = json.loads(raw.decode())
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise _UnparseableStreamBody(repr(exc)) from exc
    texts = _texts_from_rest_payload(data)
    if texts is None:
        raise _UnparseableStreamBody("response JSON is not a list of messages")
    return BotReplyMetrics(
        texts=texts,
        ttft_ms=None,
        turn_latency_ms=(time.perf_counter() - t0) * 1000,
    )
