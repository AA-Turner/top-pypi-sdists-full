"""Studio span sink: engine spans published through the event broker.

Studio receives telemetry over the transport the conversation events use.
Today that is the event broker from ``integrations.yml``, so each exported span
is published as one OTLP/JSON message
(:func:`rasa.tracing.genai.otlp_json.span_to_otlp_json`) through
:meth:`rasa.api.brokers.v1.EventBroker.publish_span`, keyed by the span's
conversation id. Brokers without telemetry support ignore it.
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Optional, Sequence

import structlog
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SpanExporter,
    SpanExportResult,
)

from rasa.tracing.genai.export import (
    SINK_EXPORT_TIMEOUT_MILLIS,
    SINK_MAX_EXPORT_BATCH_SIZE,
    SINK_MAX_QUEUE_SIZE,
    SINK_SCHEDULE_DELAY_MILLIS,
    ContentFilteringSpanExporter,
    attach_batch_sink,
    is_engine_sink_span,
)
from rasa.tracing.genai.otlp_json import span_to_otlp_json
from rasa.tracing.shared.semconv import RASA_CONVERSATION_ID

if TYPE_CHECKING:
    from rasa.api.brokers.v1.base import EventBroker

structlogger = structlog.get_logger()


# Upper bound for one flush of the broker's queued spans, so a flush or a
# shutdown never hangs on an unreachable broker.
_MAX_FLUSH_SECONDS = 5.0


class BrokerSpanExporter(SpanExporter):
    """Publishes each span as one OTLP/JSON message through an event broker.

    A span without ``rasa.conversation.id`` cannot be routed next to its
    conversation's events; it is skipped and counted in
    :attr:`unroutable_span_count`.

    Args:
        broker: The event broker the conversation events are published to;
            ``None`` drops every span (the sink is detached).
    """

    def __init__(self, broker: Optional["EventBroker"]) -> None:
        self.broker = broker
        self._unroutable_span_count = 0
        self._failed_publish_count = 0
        self._count_lock = threading.Lock()
        self._detached_export_logged = False
        self._flushed_since_export = False

    @property
    def unroutable_span_count(self) -> int:
        """Number of spans skipped because they carry no conversation id."""
        return self._unroutable_span_count

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        """Publish every routable span of *spans* through the broker.

        Delivery is best effort: the broker reports its own delivery
        failures, and a span that fails to publish is logged (the first
        failure per exporter as a warning, later ones at debug level) and
        dropped without affecting the rest of the batch, so the batch always counts
        as exported. A detached exporter (no broker) drops the batch and
        reports a failure, logged once at debug level.
        """
        broker = self.broker
        if broker is None:
            self._log_detached_export(len(spans))
            return SpanExportResult.FAILURE
        self._flushed_since_export = False
        for span in spans:
            conversation_id = _conversation_id(span)
            if conversation_id is None:
                self._count_unroutable(span)
                continue
            self._publish(broker, span, conversation_id)
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        """Flush the spans the broker still queues, for at most 5 seconds.

        Skipped when the exporter is detached or nothing was exported since
        the last :meth:`force_flush`, so a sink flushed before its broker
        closes does not wait on the broker again. The broker itself is
        closed with the agent that owns it.
        """
        if self.broker is None or self._flushed_since_export:
            return
        self.force_flush(int(_MAX_FLUSH_SECONDS * 1000))

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Wait for the broker to deliver the published spans, at most 5 seconds.

        Returns:
            Whether every published span was delivered in time.
        """
        broker = self.broker
        if broker is None:
            return True
        timeout_seconds = min(timeout_millis / 1000, _MAX_FLUSH_SECONDS)
        self._flushed_since_export = True
        try:
            return broker.flush_telemetry(timeout_seconds)
        except Exception as error:
            structlogger.warning(
                "tracing.studio_sink.flush_failed",
                broker=type(broker).__name__,
                error=str(error),
            )
            return False

    def _publish(
        self, broker: "EventBroker", span: ReadableSpan, conversation_id: str
    ) -> None:
        """Publish *span*, logging a failure: the first one as a warning."""
        try:
            broker.publish_span(span_to_otlp_json(span), conversation_id)
        except Exception as error:
            # The export thread must keep running whatever a broker raises.
            self._failed_publish_count += 1
            log = (
                structlogger.warning
                if self._failed_publish_count == 1
                else structlogger.debug
            )
            log(
                "tracing.studio_sink.publish_failed",
                span_name=span.name,
                broker=type(broker).__name__,
                error=str(error),
                failed_publish_count=self._failed_publish_count,
            )

    def _log_detached_export(self, span_count: int) -> None:
        if self._detached_export_logged:
            return
        self._detached_export_logged = True
        structlogger.debug(
            "tracing.studio_sink.detached",
            event_info="The Studio sink has no event broker; spans are dropped.",
            span_count=span_count,
        )

    def _count_unroutable(self, span: ReadableSpan) -> None:
        with self._count_lock:
            self._unroutable_span_count += 1
        structlogger.debug(
            "tracing.studio_sink.span_without_conversation_id",
            span_name=span.name,
            unroutable_span_count=self._unroutable_span_count,
        )


def _conversation_id(span: ReadableSpan) -> Optional[str]:
    value = (span.attributes or {}).get(RASA_CONVERSATION_ID)
    return value if isinstance(value, str) and value else None


def attach_broker_span_sink(
    provider: TracerProvider, broker: "EventBroker", *, keep_content: bool
) -> BatchSpanProcessor:
    """Attach the Studio sink that publishes spans through *broker*.

    The sink takes the engine spans plus the voice call root span
    (:func:`is_engine_sink_span`) and forwards content according to
    *keep_content*. It uses the shared sink batch settings: up to 512 queued
    spans, the oldest dropped when the queue is full.

    Args:
        provider: The process-owned tracer provider.
        broker: The event broker that publishes the spans.
        keep_content: Whether content attributes are exported.

    Returns:
        The attached processor. Its exporter is a
        :class:`ContentFilteringSpanExporter` wrapping a
        :class:`BrokerSpanExporter`.
    """
    exporter = ContentFilteringSpanExporter(
        BrokerSpanExporter(broker),
        keep_content=keep_content,
        span_filter=is_engine_sink_span,
    )
    processor = attach_batch_sink(
        provider,
        exporter,
        max_queue_size=SINK_MAX_QUEUE_SIZE,
        schedule_delay_millis=SINK_SCHEDULE_DELAY_MILLIS,
        max_export_batch_size=SINK_MAX_EXPORT_BATCH_SIZE,
        export_timeout_millis=SINK_EXPORT_TIMEOUT_MILLIS,
    )
    structlogger.info(
        "tracing.studio_sink.attached",
        broker=type(broker).__name__,
        capture_content=keep_content,
        event_info="Engine spans are published to Studio through the event broker.",
    )
    return processor
