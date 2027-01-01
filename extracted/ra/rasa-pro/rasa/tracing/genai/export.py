"""Per-sink span export: content filtering, batching and the OTLP/HTTP builder.

Engine and voice spans carry content attributes in-process, on the span and
on its events (``rasa.tracing.shared.semconv.CONTENT_ATTRIBUTES``), whenever
some attached span processor wants them
(:func:`rasa.tracing.provider.content_capture_wanted`). Whether content
leaves the process is decided per sink: each exporting sink wraps its
exporter in :class:`ContentFilteringSpanExporter`, which strips content (and
optionally drops spans the sink does not take, or adds sink-specific
attributes) on the way out. Without content, exception messages and stack
traces are stripped as well, and an ``ERROR`` status keeps only the failure
class as its description. The original spans are never mutated, because
every span processor on the provider shares the same span objects.

A sink that drops some spans never receives them, so a span whose parent is
such a span is exported under its nearest ancestor the sink does export, or
as a root when there is none. The trace id is kept, so the spans of one trace
still share it there. A sink can also sample whole traces by trace id
(``sample_rate``), independently of every other sink.

The engine sinks take the engine spans plus the voice call's root span
(:func:`is_engine_sink_span`), so the turns of a voice call arrive under a
real root. Langfuse is an OTLP/HTTP sink built by
:func:`attach_otlp_http_sink`; Studio publishes through the event broker
(:mod:`rasa.tracing.genai.broker_export`). Both share the ``SINK_*`` batch
settings.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import (
    Any,
    Callable,
    Dict,
    Mapping,
    Optional,
    Sequence,
)

import structlog
from opentelemetry.context import Context
from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
    OTLPSpanExporter as OTLPHttpSpanExporter,
)
from opentelemetry.sdk.trace import Event, ReadableSpan, Span, TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    SpanExporter,
    SpanExportResult,
)
from opentelemetry.trace import SpanContext, Status, StatusCode

from rasa.tracing.genai import semconv
from rasa.tracing.provider import register_content_preference
from rasa.tracing.shared.semconv import (
    CONTENT_ATTRIBUTES,
    ERROR_TYPE,
    EXCEPTION_CONTENT_ATTRIBUTES,
    EXCEPTION_EVENT_NAME,
    EXCEPTION_TYPE,
)
from rasa.tracing.voice.shared import semconv as voice_semconv

structlogger = structlog.get_logger()

# Batch settings shared by the engine sinks (Studio, Langfuse).
# Small batches keep a single request bounded even when every span carries a
# full prompt; a batch of the SDK default 512 such spans runs to many megabytes.
SINK_MAX_EXPORT_BATCH_SIZE = 32
SINK_SCHEDULE_DELAY_MILLIS = 1000
# Caps the memory held while the sink is unreachable: with full prompts on
# every span, the SDK default of 2048 buffered spans can reach hundreds of MB.
SINK_MAX_QUEUE_SIZE = 512
# The SDK batch processor stores but does not enforce its export timeout
# (open-telemetry/opentelemetry-python#4555), so the value is also passed to
# the exporter, whose request timeout is what bounds an export.
SINK_EXPORT_TIMEOUT_MILLIS = 10000

# Upper bound on the started-but-not-yet-exported spans a scoped sink tracks.
# Spans the batch queue drops never reach the exporter and would otherwise
# stay tracked forever; past the bound the oldest entries are forgotten, and a
# child of a forgotten parent keeps its parent id.
MAX_TRACKED_UNEXPORTED_SPANS = 65536

# Trace ids are 128 bits; like the SDK's ``TraceIdRatioBased`` sampler, the
# sampling decision uses the lower 64 bits.
_TRACE_ID_LOWER_MASK = (1 << 64) - 1

# Exception messages and stack traces quote whatever the failing code put in
# them, prompts and tool payloads included, so they are filtered like content.
_FILTERED_ATTRIBUTES = CONTENT_ATTRIBUTES | EXCEPTION_CONTENT_ATTRIBUTES

AttributeMapper = Callable[[ReadableSpan, Mapping[str, Any]], Mapping[str, Any]]
"""Returns attributes to add to an exported span, given its filtered attributes."""

SpanFilter = Callable[[ReadableSpan], bool]
"""Decides whether a sink exports a span; called when the span starts and ends."""


def is_engine_sink_span(span: ReadableSpan) -> bool:
    """Return whether an engine sink (Studio, Langfuse) exports *span*.

    Engine sinks take every span of instrumentation scope ``rasa.genai`` plus
    the voice call's root span (``rasa.voice.call`` of scope ``rasa.voice``), so a
    voice call's ``rasa.turn`` spans keep their parent there. No other voice
    span, CALM method span or third-party span is exported.

    Args:
        span: A started or ended span.

    Returns:
        ``True`` when the span is exported.
    """
    scope = span.instrumentation_scope
    if scope is None:
        return False
    return scope.name == semconv.TRACER_NAME or is_voice_call_span(span)


def is_voice_call_span(span: ReadableSpan) -> bool:
    """Return whether *span* is the root ``rasa.voice.call`` span of a voice call."""
    scope = span.instrumentation_scope
    return (
        scope is not None
        and scope.name == voice_semconv.TRACER_NAME
        and span.name == voice_semconv.SPAN_NAME_VOICE_CALL
    )


class ContentFilteringSpanExporter(SpanExporter):
    """Span exporter wrapper that decides what one sink may see.

    Args:
        inner: The exporter that sends spans to the sink.
        keep_content: Whether content attributes are forwarded. When ``False``
            each span carrying content, on the span or on any of its events,
            is rebuilt without it; exception events lose ``exception.message``
            and ``exception.stacktrace`` (keeping ``exception.type``), and an
            ``ERROR`` status description is replaced by the failure class
            (``error.type``, else the recorded exception type).
        span_filter: Decides which spans are forwarded; the others are
            dropped. ``None`` forwards every span. A forwarded span whose
            parent is a dropped span is re-parented to its nearest exported
            ancestor (or exported as a root); this needs
            :meth:`record_started` to see every span start, which
            :func:`attach_batch_sink` wires up.
        sample_rate: Fraction of traces this sink exports, decided per trace
            id so a trace is kept or dropped whole. ``1.0`` exports every
            trace.
        attribute_mapper: Computes sink-specific attributes added to each
            exported span. It receives the attributes after content
            filtering, so it cannot reintroduce filtered content.
    """

    def __init__(
        self,
        inner: SpanExporter,
        *,
        keep_content: bool,
        span_filter: Optional[SpanFilter] = None,
        sample_rate: float = 1.0,
        attribute_mapper: Optional[AttributeMapper] = None,
    ) -> None:
        if not 0.0 <= sample_rate <= 1.0:
            raise ValueError("sample_rate must be between 0 and 1.")
        self.inner = inner
        self.keep_content = keep_content
        self.span_filter = span_filter
        self.sample_rate = sample_rate
        self.attribute_mapper = attribute_mapper
        # Started spans this sink drops, mapped to their parent's span id, so a
        # forwarded descendant can be re-parented past them. Written from the
        # application threads, read by the export thread; bounded by
        # ``MAX_TRACKED_UNEXPORTED_SPANS`` (oldest forgotten first).
        self._unexported_span_ids: "OrderedDict[int, Optional[int]]" = OrderedDict()
        # Started voice call spans, for :meth:`parent_is_voice_call`.
        self._voice_call_span_ids: "OrderedDict[int, None]" = OrderedDict()
        self._unexported_span_ids_lock = threading.Lock()

    def record_started(self, span: ReadableSpan) -> None:
        """Remember a started span this sink drops, with its parent, for re-parenting.

        A parent ends after its children, so it is not yet exported when they
        are; the sink decides whether it drops it when it starts.

        Voice call spans are remembered too, for :meth:`parent_is_voice_call`.

        Args:
            span: A span that just started.
        """
        span_context = span.get_span_context()
        if span_context is None:
            return
        if is_voice_call_span(span):
            self._track(self._voice_call_span_ids, span_context.span_id, None)
        if self._is_exported(span):
            return
        parent_id = span.parent.span_id if span.parent is not None else None
        self._track(self._unexported_span_ids, span_context.span_id, parent_id)

    def parent_is_voice_call(self, span: ReadableSpan) -> bool:
        """Return whether *span* is exported under a voice call span seen starting.

        The exported parent is the nearest ancestor this sink exports (see
        :meth:`_exported_parent`), so a voice span between the call and
        *span* does not hide the call. A voice call span ends after the spans
        it contains, so it is still tracked when they are exported.
        """
        parent = self._exported_parent(span)
        if parent is None:
            return False
        with self._unexported_span_ids_lock:
            return parent.span_id in self._voice_call_span_ids

    def _track(
        self,
        span_ids: "OrderedDict[int, Any]",
        span_id: int,
        value: Optional[int],
    ) -> None:
        """Remember *span_id* in *span_ids*, dropping the oldest beyond the bound."""
        with self._unexported_span_ids_lock:
            span_ids[span_id] = value
            if len(span_ids) > MAX_TRACKED_UNEXPORTED_SPANS:
                span_ids.popitem(last=False)

    def wants_content(self) -> bool:
        """Return whether this sink currently forwards content attributes."""
        return self.keep_content

    def is_exported(self, span: ReadableSpan) -> bool:
        """Return whether this sink exports *span* (filter and trace sampling)."""
        return self._is_exported(span)

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        """Filter *spans* and hand the rest to the inner exporter."""
        filtered = [
            self._exported_span(span) for span in spans if self._is_exported(span)
        ]
        # Nothing survived the filter, so there is nothing to send: skipping
        # the inner exporter avoids an empty request to the sink. With
        # ``_SinkBatchSpanProcessor`` filtering before queueing, this branch is
        # reached only when the exporter is driven directly.
        if not filtered:
            return SpanExportResult.SUCCESS
        return self.inner.export(filtered)

    def shutdown(self) -> None:
        """Shut down the inner exporter."""
        self.inner.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Flush the inner exporter."""
        return self.inner.force_flush(timeout_millis)

    def _is_exported(self, span: ReadableSpan) -> bool:
        if self.span_filter is not None and not self.span_filter(span):
            return False
        return self._is_sampled(span)

    def _is_sampled(self, span: ReadableSpan) -> bool:
        """Decide per trace id, like the SDK's ``TraceIdRatioBased`` sampler."""
        if self.sample_rate >= 1.0:
            return True
        span_context = span.get_span_context()
        if span_context is None:
            return False
        return (span_context.trace_id & _TRACE_ID_LOWER_MASK) < self._sampled_bound()

    def _sampled_bound(self) -> int:
        return round(self.sample_rate * (_TRACE_ID_LOWER_MASK + 1))

    def _exported_span(self, span: ReadableSpan) -> ReadableSpan:
        # ReadableSpan builds a new attributes mapping and events tuple on every
        # access, so both are read once for the identity checks below.
        attributes: Mapping[str, Any] = span.attributes or {}
        original_events = span.events
        kept = self._kept_attributes(attributes)
        events = self._kept_events(original_events)
        status = self._kept_status(span.status, attributes, original_events)
        added = self.attribute_mapper(span, kept) if self.attribute_mapper else {}
        parent = self._exported_parent(span)
        if (
            kept is attributes
            and events is original_events
            and status is span.status
            and not added
            and parent is span.parent
        ):
            return span
        return _copy_span(
            span,
            attributes={**kept, **added},
            events=events,
            status=status,
            parent=parent,
        )

    def _exported_parent(self, span: ReadableSpan) -> Optional[SpanContext]:
        """Return the nearest ancestor of *span* this sink exports, or ``None``.

        Walks up through dropped ancestors recorded by :meth:`record_started`.
        A dropped root (or a chain that runs out of tracked ancestors) makes
        the span a root; an ancestor the sink never saw start is kept as is.
        """
        parent = span.parent
        if parent is None:
            return parent
        with self._unexported_span_ids_lock:
            ancestor_id: Optional[int] = parent.span_id
            while ancestor_id is not None and ancestor_id in self._unexported_span_ids:
                ancestor_id = self._unexported_span_ids[ancestor_id]
        if ancestor_id is None:
            return None
        if ancestor_id == parent.span_id:
            return parent
        return SpanContext(
            trace_id=parent.trace_id,
            span_id=ancestor_id,
            is_remote=parent.is_remote,
            trace_flags=parent.trace_flags,
            trace_state=parent.trace_state,
        )

    def _kept_attributes(self, attributes: Mapping[str, Any]) -> Mapping[str, Any]:
        return attributes if self.keep_content else _without_content(attributes)

    def _kept_status(
        self,
        status: Status,
        attributes: Mapping[str, Any],
        events: Sequence[Event],
    ) -> Status:
        if self.keep_content:
            return status
        return _status_without_content(status, attributes, events)

    def _kept_events(self, events: Sequence[Event]) -> Sequence[Event]:
        return events if self.keep_content else _events_without_content(events)


def strip_content(span: ReadableSpan) -> ReadableSpan:
    """Return *span* without content, as a sink with content off exports it.

    Applies the same rules as :class:`ContentFilteringSpanExporter` with
    ``keep_content=False``: content attributes are removed from the span and
    its events, exception events keep only their type, and an ``ERROR``
    status description names only the failure class. *span* itself is never
    modified.

    Args:
        span: An ended span.

    Returns:
        *span* when it carries no content, else a copy without it.
    """
    attributes: Mapping[str, Any] = span.attributes or {}
    original_events = span.events
    kept = _without_content(attributes)
    events = _events_without_content(original_events)
    status = _status_without_content(span.status, attributes, original_events)
    if kept is attributes and events is original_events and status is span.status:
        return span
    return _copy_span(
        span, attributes=dict(kept), events=events, status=status, parent=span.parent
    )


def _without_content(attributes: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return *attributes*, or a copy without content and exception text."""
    if _FILTERED_ATTRIBUTES.isdisjoint(attributes):
        return attributes
    return {
        key: value
        for key, value in attributes.items()
        if key not in _FILTERED_ATTRIBUTES
    }


def _status_without_content(
    status: Status,
    attributes: Mapping[str, Any],
    events: Sequence[Event],
) -> Status:
    """Return *status*, or a copy whose description names only the failure class.

    Status descriptions are free text (``"ValueError: <message>"``, the
    ``str`` of a voice error) and can quote content.
    """
    if status.status_code is not StatusCode.ERROR or not status.description:
        return status
    failure_class = attributes.get(ERROR_TYPE) or _recorded_exception_type(events)
    if status.description == failure_class:
        return status
    return Status(StatusCode.ERROR, str(failure_class) if failure_class else None)


def _events_without_content(events: Sequence[Event]) -> Sequence[Event]:
    """Return *events*, or copies without content when any event has some."""
    if all(_FILTERED_ATTRIBUTES.isdisjoint(event.attributes or {}) for event in events):
        return events
    return tuple(
        Event(
            name=event.name,
            attributes=dict(_without_content(event.attributes or {})),
            timestamp=event.timestamp,
        )
        for event in events
    )


def _recorded_exception_type(events: Sequence[Event]) -> Optional[str]:
    """Return ``exception.type`` of the last exception event, if any."""
    for event in reversed(events):
        if event.name == EXCEPTION_EVENT_NAME:
            exception_type = (event.attributes or {}).get(EXCEPTION_TYPE)
            if exception_type:
                return str(exception_type)
    return None


class _SinkBatchSpanProcessor(BatchSpanProcessor):
    """Batch processor that filters before queueing and reports span starts.

    Spans the exporter would drop never enter the bounded export queue, so a
    slow or unreachable sink evicts only spans it would have exported, and
    the filter runs on the application thread instead of the export thread.
    """

    def __init__(
        self,
        exporter: ContentFilteringSpanExporter,
        *,
        max_queue_size: Optional[int] = None,
        schedule_delay_millis: Optional[float] = None,
        max_export_batch_size: Optional[int] = None,
        export_timeout_millis: Optional[float] = None,
    ) -> None:
        super().__init__(
            exporter,
            max_queue_size=max_queue_size,
            schedule_delay_millis=schedule_delay_millis,
            max_export_batch_size=max_export_batch_size,
            export_timeout_millis=export_timeout_millis,
        )
        self._filtering_exporter = exporter

    def on_start(self, span: Span, parent_context: Optional[Context] = None) -> None:
        """Let the exporter track the scope of the started span."""
        self._filtering_exporter.record_started(span)

    def on_end(self, span: ReadableSpan) -> None:
        """Queue the ended span only when the exporter will export it."""
        if self._filtering_exporter.is_exported(span):
            super().on_end(span)


def _copy_span(
    span: ReadableSpan,
    *,
    attributes: Dict[str, Any],
    events: Sequence[Event],
    status: Status,
    parent: Optional[SpanContext],
) -> ReadableSpan:
    """Return a new ``ReadableSpan`` equal to *span* except the given fields."""
    return ReadableSpan(
        name=span.name,
        context=span.context,
        parent=parent,
        resource=span.resource,
        attributes=attributes,
        events=events,
        links=span.links,
        kind=span.kind,
        status=status,
        start_time=span.start_time,
        end_time=span.end_time,
        instrumentation_scope=span.instrumentation_scope,
    )


def attach_batch_sink(
    provider: TracerProvider,
    exporter: SpanExporter,
    *,
    max_queue_size: Optional[int] = None,
    schedule_delay_millis: Optional[float] = None,
    max_export_batch_size: Optional[int] = None,
    export_timeout_millis: Optional[float] = None,
) -> BatchSpanProcessor:
    """Attach *exporter* to *provider* behind a batch span processor.

    Unset batch settings fall back to the SDK defaults (and their
    ``OTEL_BSP_*`` environment variables). A
    :class:`ContentFilteringSpanExporter` also sees every span start, so it
    can drop parents from scopes it does not export, and its ``keep_content``
    is registered as the processor's content preference
    (:func:`rasa.tracing.provider.register_content_preference`).

    Args:
        provider: The provider to attach to.
        exporter: The sink's exporter.
        max_queue_size: Spans buffered for export; when full, the oldest
            buffered span is dropped for each new one.
        schedule_delay_millis: Delay between two consecutive exports.
        max_export_batch_size: Maximum number of spans per export request.
        export_timeout_millis: Time allowed for one export.

    Returns:
        The attached processor.
    """
    processor: BatchSpanProcessor
    if isinstance(exporter, ContentFilteringSpanExporter):
        processor = _SinkBatchSpanProcessor(
            exporter,
            max_queue_size=max_queue_size,
            schedule_delay_millis=schedule_delay_millis,
            max_export_batch_size=max_export_batch_size,
            export_timeout_millis=export_timeout_millis,
        )
        register_content_preference(processor, exporter.wants_content)
    else:
        processor = BatchSpanProcessor(
            exporter,
            max_queue_size=max_queue_size,
            schedule_delay_millis=schedule_delay_millis,
            max_export_batch_size=max_export_batch_size,
            export_timeout_millis=export_timeout_millis,
        )
    provider.add_span_processor(processor)
    return processor


def attach_otlp_http_sink(
    provider: TracerProvider,
    *,
    endpoint: str,
    headers: Mapping[str, str],
    keep_content: bool,
    span_filter: Optional[SpanFilter],
    sample_rate: float = 1.0,
    attribute_mapper: Optional[AttributeMapper] = None,
    sink_name: str,
    log_host: Optional[str],
) -> BatchSpanProcessor:
    """Attach an OTLP/HTTP span sink to *provider* with the shared batch settings.

    The OTLP/HTTP (protobuf) exporter is wrapped in a
    :class:`ContentFilteringSpanExporter` and attached behind a batch
    processor with at most ``SINK_MAX_EXPORT_BATCH_SIZE`` spans per request
    and ``SINK_MAX_QUEUE_SIZE`` queued spans. Export is best effort: a failed
    batch is logged by the SDK and dropped, with no retries beyond the
    exporter's own; when the sink is unreachable and the queue is full, the
    oldest spans are dropped, which bounds the memory an outage can take.

    Args:
        provider: The process-owned tracer provider.
        endpoint: The OTLP/HTTP traces endpoint.
        headers: Request headers, e.g. ``Authorization``.
        keep_content: Whether content attributes are exported.
        span_filter: Decides which spans the sink exports; ``None`` exports
            every span.
        sample_rate: Fraction of traces exported, decided per trace id.
        attribute_mapper: Computes sink-specific attributes per span.
        sink_name: Short sink name used in the log event
            (``tracing.<sink_name>_sink.attached``).
        log_host: Host name logged for the sink (never the full URL).

    Returns:
        The attached processor.
    """
    exporter = ContentFilteringSpanExporter(
        OTLPHttpSpanExporter(
            endpoint=endpoint,
            headers=dict(headers),
            timeout=SINK_EXPORT_TIMEOUT_MILLIS / 1000,
        ),
        keep_content=keep_content,
        span_filter=span_filter,
        sample_rate=sample_rate,
        attribute_mapper=attribute_mapper,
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
        f"tracing.{sink_name}_sink.attached",
        host=log_host,
        capture_content=keep_content,
        sample_rate=sample_rate,
        event_info=f"Engine spans are exported to the {sink_name} sink.",
    )
    return processor
