"""Trace the recovery of an ASR or TTS provider connection that dropped mid-call.

One ``rasa.voice.reconnect_asr`` / ``rasa.voice.reconnect_tts`` span covers the
whole outage as the caller experiences it. Each attempt's
``rasa.voice.connect_asr`` / ``rasa.voice.connect_tts`` span nests under it and
is tagged with its attempt number and timeout; the waits between attempts are
``rasa.voice.reconnect.backoff`` events. The outcome and attempt count are set
as attributes when the span ends, so traces can be filtered by them.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Dict, Generator, Mapping, Optional

from opentelemetry import trace
from opentelemetry.trace import Span
from pydantic import BaseModel, ConfigDict

from rasa.tracing.voice.shared import semconv
from rasa.tracing.voice.spans import add_event_to_current_span, voice_stage_span


class ReconnectAttempt(BaseModel):
    """One reconnect attempt in progress."""

    number: int
    timeout_ms: int

    model_config = ConfigDict(frozen=True)

    def span_attributes(self) -> Dict[str, Any]:
        """Return the attributes that tag a ``connect`` span as this attempt."""
        return {
            semconv.VOICE_RECONNECT_ATTEMPT: self.number,
            semconv.VOICE_RECONNECT_ATTEMPT_TIMEOUT_MS: self.timeout_ms,
        }


_current_reconnect_attempt: ContextVar[Optional[ReconnectAttempt]] = ContextVar(
    "rasa_voice_reconnect_attempt", default=None
)


class ReconnectRecorder:
    """Record one connection recovery on its ``rasa.voice.reconnect_*`` span.

    ``reconnect_with_backoff`` reports each backoff, attempt and the outcome
    to it.
    """

    def __init__(self, span: Span) -> None:
        self._span = span

    @classmethod
    def detached(cls) -> "ReconnectRecorder":
        """Return a recorder that records nothing."""
        return cls(trace.INVALID_SPAN)

    def on_backoff(self, attempt: int, delay_seconds: float) -> None:
        """Mark the start of the wait before ``attempt``."""
        self._span.add_event(
            semconv.EVENT_RECONNECT_BACKOFF,
            {
                semconv.VOICE_RECONNECT_ATTEMPT: attempt,
                semconv.VOICE_RECONNECT_DELAY_MS: _to_ms(delay_seconds),
            },
        )

    @contextmanager
    def attempt(
        self, attempt: int, timeout_seconds: float
    ) -> Generator[None, None, None]:
        """Tag the ``connect`` span opened inside this block as ``attempt``."""
        token = _current_reconnect_attempt.set(
            ReconnectAttempt(number=attempt, timeout_ms=_to_ms(timeout_seconds))
        )
        try:
            yield
        finally:
            _current_reconnect_attempt.reset(token)

    def on_finished(self, outcome: str, attempts: int) -> None:
        """Record how the recovery ended.

        A failed recovery raises through the span, which marks it ``ERROR``.
        """
        self._span.set_attribute(semconv.VOICE_RECONNECT_OUTCOME, outcome)
        self._span.set_attribute(semconv.VOICE_RECONNECT_ATTEMPTS, attempts)


_current_reconnect_recorder: ContextVar[Optional[ReconnectRecorder]] = ContextVar(
    "rasa_voice_reconnect", default=None
)


@contextmanager
def reconnect_span(
    name: str,
    *,
    engine_attributes: Mapping[str, Any],
    max_attempts: int,
    cause: str,
    close_code: Optional[int] = None,
) -> Generator[ReconnectRecorder, None, None]:
    """Open the span for one connection recovery.

    Args:
        name: ``SPAN_NAME_RECONNECT_ASR`` or ``SPAN_NAME_RECONNECT_TTS``.
        engine_attributes: Safe-config provider attributes of the engine.
        max_attempts: Configured attempt limit.
        cause: Why the connection is being replaced (low-cardinality).
        close_code: WebSocket close code received with the drop, if any.

    Yields:
        The recorder to report attempts and the outcome to.
    """
    attributes: Dict[str, Any] = {
        **engine_attributes,
        semconv.VOICE_RECONNECT_CAUSE: cause,
        semconv.VOICE_RECONNECT_MAX_ATTEMPTS: max_attempts,
    }
    if close_code is not None:
        attributes[semconv.VOICE_RECONNECT_CLOSE_CODE] = close_code
    with voice_stage_span(name, attributes=attributes) as span:
        reconnect_recorder = ReconnectRecorder(span)
        token = _current_reconnect_recorder.set(reconnect_recorder)
        try:
            yield reconnect_recorder
        finally:
            _current_reconnect_recorder.reset(token)


def get_current_reconnect_recorder() -> ReconnectRecorder:
    """Return the recorder of the recovery in progress.

    Outside a ``reconnect_span``, returns a detached no-op recorder so callers
    can record unconditionally.
    """
    reconnect_recorder = _current_reconnect_recorder.get()
    if reconnect_recorder is not None:
        return reconnect_recorder
    return ReconnectRecorder.detached()


def get_current_reconnect_attempt() -> Optional[ReconnectAttempt]:
    """Return the reconnect attempt in progress, or None outside a recovery."""
    return _current_reconnect_attempt.get()


def record_asr_closed_by_provider(
    close_code: Optional[int], close_reason: Optional[str]
) -> None:
    """Mark on the current (call) span that the ASR provider ended the session."""
    attributes: Dict[str, Any] = {}
    if close_code is not None:
        attributes[semconv.VOICE_ASR_CLOSE_CODE] = close_code
    if close_reason:
        attributes[semconv.VOICE_ASR_CLOSE_REASON] = close_reason
    add_event_to_current_span(semconv.EVENT_ASR_CLOSED_BY_PROVIDER, attributes)


def _to_ms(seconds: float) -> int:
    return round(seconds * 1000)
