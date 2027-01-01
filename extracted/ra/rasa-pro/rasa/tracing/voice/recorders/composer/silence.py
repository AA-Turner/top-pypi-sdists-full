"""Observability for one triggered silence timeout."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Iterator, Optional

from opentelemetry.trace import Span

from rasa.tracing.voice.metrics import (
    InteractionOutcome,
    record_silence_timeout_metric,
)
from rasa.tracing.voice.shared import semconv
from rasa.tracing.voice.spans import voice_stage_span

if TYPE_CHECKING:
    from rasa.core.voice.silence import SilenceTimeoutSource


class SilenceDecisionRecorder:
    """Record one triggered timeout as span events and a timeout metric.

    Records detection when the span opens and acceptance after the timeout
    event is enqueued. Span writes are skipped when the wrapped span is
    non-recording (tracing disabled).
    """

    def __init__(self, span: Span) -> None:
        self.span = span

    def record_accepted(
        self,
        *,
        timeout_s: Optional[float] = None,
        waited_s: Optional[float] = None,
        timeout_source: Optional["SilenceTimeoutSource"] = None,
    ) -> None:
        """Record that the silence timeout was published as a turn event.

        Args:
            timeout_s: Configured silence timeout in seconds. This is
                configuration metadata, not a measured duration.
            waited_s: Seconds from arming the watcher to the timeout firing.
                This is measured, unlike ``timeout_s``.
            timeout_source: Where the timeout came from: the step being
                answered, or where the call's timeout was configured (channel,
                agent, or default).
        """
        record_silence_timeout_metric(
            outcome=InteractionOutcome.ACCEPTED, timeout_s=timeout_s
        )
        if not self.span.is_recording():
            return
        if timeout_s is not None:
            self.span.set_attribute(semconv.VOICE_SILENCE_TIMEOUT_S, timeout_s)
        if waited_s is not None:
            self.span.set_attribute(semconv.VOICE_SILENCE_WAITED_S, waited_s)
        if timeout_source is not None:
            self.span.set_attribute(
                semconv.VOICE_SILENCE_TIMEOUT_SOURCE, timeout_source.value
            )
        self.span.add_event(semconv.EVENT_SILENCE_ACCEPTED)


@contextmanager
def handle_silence_span() -> Iterator[SilenceDecisionRecorder]:
    """Open a `rasa.voice.handle_silence` span around one elapsed silence timeout.

    The span covers decision processing after the timer fires.

    Yields:
        The decision recorder. Span writes are no-ops without tracing; metrics
        remain active when configured.
    """
    with voice_stage_span(semconv.SPAN_NAME_HANDLE_SILENCE) as span:
        if span.is_recording():
            span.add_event(semconv.EVENT_SILENCE_DETECTED)
        yield SilenceDecisionRecorder(span)
