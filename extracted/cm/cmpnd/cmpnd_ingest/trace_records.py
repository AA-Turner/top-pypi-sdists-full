"""The records the transport sends: closed spans, trace starts and completed traces.

Each record is an immutable value that holds exactly what one ingest route reads, so
which route a record can take is its type:

* ``ClosedSpan`` goes to ``POST /traces/{id}/spans``, and rides a completed trace's body.
* ``TraceStart`` goes to ``POST /traces/{id}/start``. It carries the trace's started
  fact and the label changes reported so far.
* ``CompletedTrace`` goes whole to ``POST /traces`` (or ``/traces/batch``), or, when its
  spans already streamed, to ``POST /traces/{id}/finalize``. It carries the started fact,
  the completion fact, every label change and the trace's closed spans.

A record holds no serializer. ``bodies`` builds each route's body from these types, and
``docs/ingest-api.yaml`` states the bodies. A producer other than the SDK builds these
records and hands them to a ``TraceSink`` (``protocols``).

The values a span captured from user code, such as its inputs and outputs, are
``JsonValue``: JSON the producer already bounded and made storable when the span closed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from .json_value import JsonObject, JsonValue
from .span_context import ExportContext, SpanContext
from .trace_facts import CompletionFact, LabelValue, MetadataFact, Outcome, StartedFact


@dataclass(frozen=True)
class SpanDetail:
    """What a span captured while it ran, bounded and serialized for the wire.

    Every field is optional, as a span of each type captures only some of them: a
    module span its signature, an LM call its model and token counts, an adapter span
    its adapter. ``inputs``, ``outputs``, ``demos`` and ``events`` hold JSON that may be a
    truncation envelope where the captured value ran past its byte budget.
    """

    signature_name: str | None = None
    signature_instructions: str | None = None
    signature_input_fields: tuple[str, ...] = ()
    signature_output_fields: tuple[str, ...] = ()
    signature_input_field_types: tuple[str, ...] = ()
    signature_output_field_types: tuple[str, ...] = ()
    signature_input_field_descs: tuple[str, ...] = ()
    signature_output_field_descs: tuple[str, ...] = ()
    # Each field's JSON Schema, which carries the definitions it references under `$defs`.
    signature_input_field_schemas: tuple[JsonObject, ...] = ()
    signature_output_field_schemas: tuple[JsonObject, ...] = ()
    module_type: str | None = None
    module_name: str | None = None
    model_name: str | None = None
    model_provider: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    # Provider-side prompt-cache reads, a subset of prompt_tokens.
    cached_prompt_tokens: int = 0
    # None when the provider reported nothing about them, which differs from zero.
    reasoning_tokens: int | None = None
    cache_write_tokens: int | None = None
    # The LM call's provider-usage observation (version 1), on an LM call span only.
    lm_usage: JsonObject | None = None
    # A dollar figure only a producer that knows a price sets. Serve prices usage itself.
    cost: float = 0.0
    demos: JsonValue = None
    demo_count: int = 0
    selected_demo_ids: tuple[str, ...] = ()
    inputs: JsonValue = None
    outputs: JsonValue = None
    # String values only: serve decodes the attributes as a map of strings.
    attributes: Mapping[str, str] = field(default_factory=dict[str, str])
    events: JsonValue = None
    adapter_type: str | None = None


@dataclass(frozen=True)
class SpanContent:
    """A span's identity, its start and what it captured, as of one moment.

    An open span's content is what a worker reports when the span starts, so it can end
    a span a run that died left open. A ``ClosedSpan`` holds its content at close.
    """

    span_id: UUID
    trace_id: UUID
    parent_span_id: UUID | None
    name: str
    span_type: str
    start_time: datetime
    detail: SpanDetail
    context: SpanContext
    # The program decision the span shares with its trace. Never on the wire itself:
    # the transport writes the program id it settles on into the body.
    export_context: ExportContext = field(compare=False, repr=False)


@dataclass(frozen=True)
class ClosedSpan:
    """A span that ended: its content at close, its end and its outcome."""

    content: SpanContent
    end_time: datetime
    outcome: Outcome
    error_message: str | None = None
    error_type: str | None = None

    def __post_init__(self) -> None:
        if self.outcome == "ok" and (self.error_message is not None or self.error_type is not None):
            raise ValueError("a span that ended ok carries no error")

    @property
    def span_id(self) -> UUID:
        return self.content.span_id

    @property
    def trace_id(self) -> UUID:
        return self.content.trace_id

    @property
    def parent_span_id(self) -> UUID | None:
        return self.content.parent_span_id

    @property
    def name(self) -> str:
        return self.content.name

    @property
    def span_type(self) -> str:
        return self.content.span_type

    @property
    def start_time(self) -> datetime:
        return self.content.start_time

    @property
    def detail(self) -> SpanDetail:
        return self.content.detail

    @property
    def export_context(self) -> ExportContext:
        return self.content.export_context


def fold_labels(metadata: tuple[MetadataFact, ...]) -> dict[str, LabelValue]:
    """The labels a trace's metadata facts leave it with, applied in order."""
    labels: dict[str, LabelValue] = {}
    for fact in metadata:
        for key in fact.labels.remove:
            labels.pop(key, None)
        labels.update(fact.labels.set_items)
    return labels


@dataclass(frozen=True)
class TraceStart:
    """A trace that started: its started fact and the label changes reported so far."""

    trace_id: UUID
    started: StartedFact
    metadata: tuple[MetadataFact, ...]
    # One program decision shared by the trace and every one of its spans.
    export_context: ExportContext = field(compare=False, repr=False)

    @property
    def labels(self) -> dict[str, LabelValue]:
        """The labels the trace reported by its start: its metadata facts applied in order."""
        return fold_labels(self.metadata)


@dataclass(frozen=True)
class CompletedTrace:
    """A trace that ended, with every fact it reported and the spans it closed.

    ``streaming`` says how its spans travel. A streaming trace sent each span as it
    closed, so it ends with a finalize that carries no span. Any other trace goes whole,
    its spans in its body. ``spans`` holds the trace's closed spans either way, which is
    what the trace's token and cost totals sum.
    """

    trace_id: UUID
    started: StartedFact
    completion: CompletionFact
    metadata: tuple[MetadataFact, ...]
    spans: tuple[ClosedSpan, ...]
    streaming: bool
    export_context: ExportContext = field(compare=False, repr=False)

    @property
    def start_time(self) -> datetime | None:
        return datetime.fromisoformat(self.started.start_time) if self.started.start_time else None

    @property
    def end_time(self) -> datetime:
        return datetime.fromisoformat(self.completion.end_time)

    @property
    def failed(self) -> bool:
        return self.completion.status == "error"

    @property
    def labels(self) -> dict[str, LabelValue]:
        """The labels the trace reported: its metadata facts applied in order."""
        return fold_labels(self.metadata)

    @property
    def total_tokens(self) -> int:
        return sum(span.detail.total_tokens for span in self.spans)

    @property
    def prompt_tokens(self) -> int:
        return sum(span.detail.prompt_tokens for span in self.spans)

    @property
    def completion_tokens(self) -> int:
        return sum(span.detail.completion_tokens for span in self.spans)

    @property
    def total_cost(self) -> float:
        return sum(span.detail.cost for span in self.spans)

    @property
    def adapter_type(self) -> str | None:
        """The adapter the trace's first adapter span names, which eval runs report."""
        return next((span.detail.adapter_type for span in self.spans if span.detail.adapter_type), None)
