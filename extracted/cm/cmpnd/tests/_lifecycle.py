"""Build traces and spans for tests through the lifecycle the callback uses.

Every helper goes through ``cmpnd.trace_lifecycle``: a ``TraceDraft`` starts, spans
open on the started trace and close, and the trace ends. A test asserts on the records
those stages return, or on the bodies ``cmpnd_ingest.bodies`` builds from them.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

from cmpnd import labels as trace_labels
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import OpenSpan, StartedTrace, TraceDraft
from cmpnd_ingest.bodies import (
    completed_trace_body,
    span_body,
    trace_finalize_body,
    trace_start_body,
)
from cmpnd_ingest.span_context import ExportContext, SpanContext
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace, TraceStart

T0 = datetime(2026, 11, 10, 12, 0, 0, tzinfo=timezone.utc)


def started_trace(*, at: datetime = T0, **fields: Any) -> StartedTrace:
    """A trace drafted with ``fields`` and started ``at``."""
    return TraceDraft(**fields).start(at=at)


def open_span(
    trace: StartedTrace | None = None,
    name: str = "Predict.forward",
    span_type: SpanType = SpanType.PREDICT,
    *,
    parent: OpenSpan | None = None,
    at: datetime = T0,
    **fields: Any,
) -> OpenSpan:
    """A span of ``trace`` (a fresh trace when None) with ``fields`` captured."""
    span = (trace or started_trace()).open_span(name, span_type, parent=parent, at=at)
    for key, value in fields.items():
        setattr(span, key, value)
    return span


def lone_span(
    name: str = "span",
    span_type: SpanType = SpanType.UNKNOWN,
    *,
    trace_id: UUID | None = None,
    parent_span_id: UUID | None = None,
    at: datetime = T0,
    context: SpanContext | None = None,
    **fields: Any,
) -> OpenSpan:
    """A span of no started trace, as a span outside any trace opens."""
    span = OpenSpan(
        span_id=uuid4(),
        trace_id=trace_id or uuid4(),
        name=name,
        context=context or SpanContext(),
        export_context=ExportContext(resolved=True),
        span_type=span_type,
        parent_span_id=parent_span_id,
        start_time=at,
    )
    for key, value in fields.items():
        setattr(span, key, value)
    return span


def closed_span(
    trace: StartedTrace | None = None,
    name: str = "Predict.forward",
    span_type: SpanType = SpanType.PREDICT,
    *,
    parent: OpenSpan | None = None,
    duration: timedelta = timedelta(seconds=1),
    error: BaseException | None = None,
    **fields: Any,
) -> ClosedSpan:
    """A span of ``trace`` that ran for ``duration`` and closed."""
    span = open_span(trace, name, span_type, parent=parent, **fields)
    return span.close(at=span.start_time + duration, error=error)


def completed_trace(
    span_names: Iterable[str] = ("Predict.forward",),
    *,
    streaming: bool = False,
    error: BaseException | str | None = None,
    duration: timedelta = timedelta(seconds=3),
    **fields: Any,
) -> CompletedTrace:
    """A trace that closed one span per name and ended."""
    trace = started_trace(streaming=streaming, **fields)
    spans = [closed_span(trace, name) for name in span_names]
    return trace.end(spans, at=trace.start_time + duration, error=error)


def start_of(trace: CompletedTrace) -> TraceStart:
    """The start record of ``trace``, whose labels did not change after it started."""
    return TraceStart(trace.trace_id, trace.started, trace.metadata, trace.export_context)


def closed_lone_span(trace_id: UUID | None = None, name: str = "predict") -> ClosedSpan:
    """A closed span of the trace ``trace_id``, which the test never started."""
    return lone_span(name, SpanType.PREDICT, trace_id=trace_id).close(at=T0)


def module_class(trace: CompletedTrace | TraceStart | StartedTrace) -> str | None:
    """The root module class a trace reported, as its ``dspy.module_class`` label."""
    value = trace.labels.get(trace_labels.MODULE_CLASS)
    return value if isinstance(value, str) else None


def label(trace: CompletedTrace | TraceStart | StartedTrace, key: str) -> str | tuple[str, ...] | None:
    return trace.labels.get(key)


def projects(trace: CompletedTrace | TraceStart | StartedTrace) -> tuple[str, ...]:
    """The projects a trace reported, as its ``project`` label."""
    value = trace.labels.get(trace_labels.PROJECT)
    if value is None:
        return ()
    return (value,) if isinstance(value, str) else tuple(value)


def generated_name(trace: CompletedTrace | TraceStart | StartedTrace) -> str | None:
    """The program name the SDK generated for a trace, when it generated one."""
    name = trace.export_context.program_name
    return name.name if name is not None and name.generated else None


__all__ = [
    "T0",
    "closed_lone_span",
    "closed_span",
    "completed_trace",
    "completed_trace_body",
    "generated_name",
    "label",
    "lone_span",
    "module_class",
    "open_span",
    "projects",
    "span_body",
    "start_of",
    "started_trace",
    "trace_finalize_body",
    "trace_start_body",
]
