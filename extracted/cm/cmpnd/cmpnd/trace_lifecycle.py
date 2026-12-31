"""A trace and its spans, one type per stage of their lives.

A trace moves through three stages, and which stage a value is in is its type:

* ``TraceDraft``: a trace being assembled. Its fields are what the trace states once,
  when it starts: its identity, its signature, its program and the runs it belongs to.
* ``StartedTrace``: what ``TraceDraft.start`` returns. It holds the trace's immutable
  started fact. A label change reports a metadata fact at once.
* ``CompletedTrace``: what ``StartedTrace.end`` returns. It holds the completion fact,
  every fact the trace reported and its closed spans.

A span moves through two:

* ``OpenSpan``: a span that is running. Its inputs, outputs, attributes, events and
  error change while it runs.
* ``ClosedSpan``: what ``OpenSpan.close`` returns, an immutable value. Only a closed
  span reaches a sink.

A sink (``cmpnd_ingest.protocols.TraceSink``) takes a ``TraceStart``, a ``ClosedSpan``
or a ``CompletedTrace``, so a trace cannot reach one without its started fact, nor end
without its completion. ``submit`` sends a completed trace to the SDK's exporter::

    from cmpnd.trace_lifecycle import TraceDraft, submit
    from cmpnd.models import SpanType

    trace = TraceDraft(signature_name="question -> answer").start()
    span = trace.open_span("Answer.forward", SpanType.MODULE)
    span.set_inputs({"question": "Why?"})
    span.set_outputs({"answer": "Because."})
    submit(trace.end([span.close()]))

The DSPy callback builds every trace it records through these same types.
"""

from __future__ import annotations

import dataclasses
import json
import threading
from collections.abc import Iterable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from cmpnd_ingest.json_value import JsonObject, JsonValue
from cmpnd_ingest.program_names import ProgramName
from cmpnd_ingest.protocols import TraceSink
from cmpnd_ingest.span_context import ExportContext, SpanContext
from cmpnd_ingest.trace_facts import (
    CompletionFact,
    LabelsChange,
    LabelValue,
    MetadataFact,
    StartedFact,
)
from cmpnd_ingest.trace_records import ClosedSpan, CompletedTrace, SpanContent, SpanDetail, TraceStart

from . import configuration
from . import labels as trace_labels
from .models import (
    _MAX_FIELD_JSON_SIZE,
    LMUsageObservationV1,
    SpanType,
    _safe_serialize,
    _strip_unstorable,
    bound_attributes,
    truncate_field,
)

__all__ = [
    "ClosedSpan",
    "CompletedTrace",
    "OpenSpan",
    "StartedTrace",
    "TraceDraft",
    "TraceStart",
    "submit",
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _storable_context(context: SpanContext) -> SpanContext:
    """``context`` with every string serve could not store scrubbed."""
    strip = _strip_unstorable

    def opt(value: str | None) -> str | None:
        return None if value is None else strip(value)

    return SpanContext(
        program_id=opt(context.program_id),
        deployment_id=opt(context.deployment_id),
        deployment_run_id=opt(context.deployment_run_id),
        optimization_run_id=opt(context.optimization_run_id),
        eval_run_id=opt(context.eval_run_id),
        compiled_from_run_id=opt(context.compiled_from_run_id),
    )


@dataclass(eq=False)
class OpenSpan:
    """A span that is running.

    Its identity (``span_id``, ``trace_id``, ``parent_span_id``, ``name``, ``span_type``,
    ``start_time``), its ``context`` and its ``export_context`` are fixed when it opens. Only the
    callback that opens a trace at a bare LM call may still name its program, before any record
    holds them.
    What it captures changes while it runs. ``close`` ends it and returns the immutable
    ``ClosedSpan`` a sink takes. A span closes once.
    """

    span_id: UUID
    trace_id: UUID
    name: str
    context: SpanContext
    export_context: ExportContext
    span_type: SpanType = SpanType.UNKNOWN
    parent_span_id: UUID | None = None
    start_time: datetime = field(default_factory=_now)

    # The error the span ended with, once ``set_error`` recorded one.
    error_message: str | None = None
    error_type: str | None = None

    # DSPy-specific: signature info
    signature_name: str | None = None
    signature_instructions: str | None = None
    signature_input_fields: list[str] = field(default_factory=list[str])
    signature_output_fields: list[str] = field(default_factory=list[str])
    signature_input_field_types: list[str] = field(default_factory=list[str])
    signature_output_field_types: list[str] = field(default_factory=list[str])
    signature_input_field_descs: list[str] = field(default_factory=list[str])
    signature_output_field_descs: list[str] = field(default_factory=list[str])
    # Each field's type as DSPy spells it (above) and its JSON Schema, which carries
    # the definitions it references under `$defs` (`cmpnd.field_types`).
    signature_input_field_schemas: list[JsonObject] = field(default_factory=list[JsonObject])
    signature_output_field_schemas: list[JsonObject] = field(default_factory=list[JsonObject])

    # DSPy-specific: module info
    module_type: str | None = None
    module_name: str | None = None

    # DSPy-specific: LM call info
    model_name: str | None = None
    model_provider: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    # Provider-side prompt-cache reads, always a subset of prompt_tokens.
    cached_prompt_tokens: int = 0
    # Reasoning tokens billed inside completion_tokens, and prompt tokens written into
    # the provider's prompt cache. None when the provider reported nothing about them:
    # a call that said nothing and a call that reported none are different facts.
    reasoning_tokens: int | None = None
    cache_write_tokens: int | None = None
    lm_usage: LMUsageObservationV1 | None = None
    # Left unset by the SDK: serve prices usage from a dated rate catalog.
    cost: float = 0.0

    # DSPy-specific: demo info
    demo_count: int = 0
    demos: list[Any] = field(default_factory=list[Any])
    selected_demo_ids: list[str] = field(default_factory=list[str])

    # Captured values, serialized and bounded when the span closes.
    inputs: dict[str, Any] | None = field(default_factory=dict[str, Any])
    outputs: dict[str, Any] | None = field(default_factory=dict[str, Any])
    attributes: dict[str, str] = field(default_factory=dict[str, str])
    events: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    # The REPL conversation of an RLM span.
    repl_history: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    # The adapter an adapter span ran, such as "ChatAdapter".
    adapter_type: str | None = None

    # The byte budgets the span's captured values are bounded by: inputs by the input
    # limit, and outputs, attributes, events and demos by the output limit. None falls
    # back to the process configuration, then to 64 KiB.
    max_input_size: int | None = None
    max_output_size: int | None = None

    # Whether the span joined a trace whose start the SDK sends. A span with no trace
    # to join clears it, and a child that takes such a span as its parent inherits it,
    # so neither is reported. Never on the wire.
    in_started_trace: bool = field(default=True, repr=False)
    _closed: ClosedSpan | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        if self.span_type == SpanType.LM_CALL and self.lm_usage is None:
            self.lm_usage = LMUsageObservationV1()

    def set_inputs(self, inputs: dict[str, Any]) -> None:
        """Set the span's inputs."""
        self.inputs = inputs

    def set_outputs(self, outputs: Any) -> None:
        """Set the span's outputs. A value that is not a dict is kept under ``result``."""
        if isinstance(outputs, dict):
            self.outputs = outputs
        else:
            self.outputs = {"result": outputs}

    def set_attribute(self, key: str, value: object) -> None:
        """Set a span attribute, kept as a string."""
        self.attributes[key] = str(value)

    def set_error(self, exception: BaseException) -> None:
        """Record the error the span ends with.

        Accepts any ``BaseException``: DSPy's ``@with_callbacks`` catches
        ``BaseException`` and hands it to an end hook, so an interpreter cell that
        raised a non-``Exception`` still errors its span.
        """
        self.error_message = str(exception)
        self.error_type = exception.__class__.__name__

    def add_event(self, name: str, attributes: Mapping[str, Any] | None = None) -> None:
        """Add an event, stamped now."""
        self.events.append({"timestamp": _now().isoformat(), "name": name, "attributes": dict(attributes or {})})

    @property
    def closed(self) -> bool:
        """Whether ``close`` already ended the span."""
        return self._closed is not None

    def _limits(self) -> tuple[int, int]:
        """The (input, output) byte budgets for this span's captured values."""
        config = configuration.get_config()
        max_in = self.max_input_size or (config.max_input_size if config else None) or _MAX_FIELD_JSON_SIZE
        max_out = self.max_output_size or (config.max_output_size if config else None) or _MAX_FIELD_JSON_SIZE
        return max_in, max_out

    def _lm_usage_json(self, observed_at: datetime) -> JsonObject | None:
        usage = self.lm_usage
        if usage is None:
            return None
        if usage.observed_at is None:
            usage = dataclasses.replace(usage, observed_at=observed_at)
        return usage.to_api_dict()

    def _content(self, observed_at: datetime) -> SpanContent:
        max_in, max_out = self._limits()
        # Attribute values are strings on the wire, so an oversized one is cut with a
        # marker. ``repl_history`` is truncated structurally first, because the
        # notebook parses it as a JSON list of turns.
        attributes: dict[str, str] = _safe_serialize(bound_attributes(self.attributes, self.repl_history, max_out))
        demos: JsonValue = truncate_field(_safe_serialize(self.demos), max_out)
        detail = SpanDetail(
            signature_name=self.signature_name,
            signature_instructions=self.signature_instructions,
            signature_input_fields=tuple(self.signature_input_fields),
            signature_output_fields=tuple(self.signature_output_fields),
            signature_input_field_types=tuple(self.signature_input_field_types),
            signature_output_field_types=tuple(self.signature_output_field_types),
            signature_input_field_descs=tuple(self.signature_input_field_descs),
            signature_output_field_descs=tuple(self.signature_output_field_descs),
            signature_input_field_schemas=tuple(deepcopy(self.signature_input_field_schemas)),
            signature_output_field_schemas=tuple(deepcopy(self.signature_output_field_schemas)),
            module_type=self.module_type,
            module_name=self.module_name,
            model_name=self.model_name,
            model_provider=self.model_provider,
            prompt_tokens=self.prompt_tokens,
            completion_tokens=self.completion_tokens,
            total_tokens=self.total_tokens,
            cached_prompt_tokens=self.cached_prompt_tokens,
            reasoning_tokens=self.reasoning_tokens,
            cache_write_tokens=self.cache_write_tokens,
            lm_usage=self._lm_usage_json(observed_at),
            cost=self.cost,
            demos=demos,
            demo_count=self.demo_count if self.demo_count else len(self.demos),
            selected_demo_ids=tuple(self.selected_demo_ids),
            inputs=truncate_field(_safe_serialize(self.inputs), max_in),
            outputs=truncate_field(_safe_serialize(self.outputs), max_out),
            attributes=attributes,
            events=truncate_field(_safe_serialize(self.events), max_out),
            adapter_type=self.adapter_type,
        )
        return SpanContent(
            span_id=self.span_id,
            trace_id=self.trace_id,
            parent_span_id=self.parent_span_id,
            name=self.name,
            span_type=self.span_type.value,
            start_time=self.start_time,
            detail=detail,
            context=_storable_context(self.context),
            export_context=self.export_context,
        )

    def content(self) -> SpanContent:
        """What the span captured so far, bounded and serialized as it would close now."""
        return self._content(self.start_time)

    def close(self, at: datetime | None = None, error: BaseException | None = None) -> ClosedSpan:
        """End the span ``at`` (now by default) and return its immutable record.

        ``error``, or an error ``set_error`` recorded, makes the span end in error.
        Closing a span twice is a programming error and raises ``RuntimeError``.
        """
        if self._closed is not None:
            raise RuntimeError(f"span {self.span_id} is already closed")
        if error is not None:
            self.set_error(error)
        end = at or _now()
        failed = self.error_message is not None or self.error_type is not None
        closed = ClosedSpan(
            content=self._content(end),
            end_time=end,
            outcome="error" if failed else "ok",
            error_message=_strip_unstorable(self.error_message) if self.error_message is not None else None,
            error_type=self.error_type,
        )
        self._closed = closed
        return closed


def _started_fact(draft: TraceDraft, at: datetime) -> StartedFact:
    """The started fact ``draft`` states, starting ``at``."""
    # Serve forwards the components verbatim into a jsonb column, so a code point it
    # cannot store would lose the whole list. Scrubbed at the source, the only place
    # that can.
    components: JsonValue = _safe_serialize(draft.component_signatures)
    return StartedFact(
        start_time=at.isoformat(),
        signature_name=draft.signature_name,
        signature_summary=draft.signature_summary,
        signature_input_fields=tuple(draft.signature_input_fields),
        signature_output_fields=tuple(draft.signature_output_fields),
        signature_input_field_types=tuple(draft.signature_input_field_types),
        signature_output_field_types=tuple(draft.signature_output_field_types),
        component_signatures_json=json.dumps(components),
        deployment_id=draft.deployment_id,
        eval_run_id=draft.eval_run_id,
        optimization_run_id=draft.optimization_run_id,
        compiled_from_run_id=draft.compiled_from_run_id,
        root_span_type=draft.root_span_type,
        program_id=draft.program_id,
        deployment_run_id=draft.deployment_run_id,
    )


@dataclass
class TraceDraft:
    """A trace being assembled: what it states once, when it starts.

    The project tags, labels and program id default to the process configuration's,
    read when the draft is made. ``start`` returns the ``StartedTrace``. A draft
    starts once.
    """

    trace_id: UUID = field(default_factory=uuid4)

    # The root DSPy module's class, which the trace reports as a label.
    module_class: str | None = None

    # The signature that identifies the program by its inputs and outputs.
    signature_name: str | None = None
    signature_summary: str | None = None  # "input1, input2 -> output1, output2"
    signature_input_fields: list[str] = field(default_factory=list[str])
    signature_output_fields: list[str] = field(default_factory=list[str])
    signature_input_field_types: list[str] = field(default_factory=list[str])
    signature_output_field_types: list[str] = field(default_factory=list[str])
    # The signature of each predictor of a module with several, for grouped display.
    component_signatures: list[JsonObject] = field(default_factory=list[JsonObject])

    # The server-issued program id the trace declares (`p_…`). None declares none.
    program_id: str | None = field(default_factory=configuration._current_program_id)
    # The program name the trace declares, which the exporter resolves to a program id.
    declared_name: str | None = None
    # The name the SDK generated for the trace's program, when it declares neither an
    # id nor a name. The exporter resolves it as it resolves a declared name.
    generated_name: str | None = None

    deployment_id: str | None = None
    deployment_run_id: str | None = None
    # The optimization run that produced the program the trace runs.
    compiled_from_run_id: str | None = None
    eval_run_id: str | None = None
    optimization_run_id: str | None = None

    # The root module's span type (e.g. "rlm"), so serve classifies the trace at start.
    root_span_type: str | None = None
    # True streams each span as it closes and ends with a finalize. False sends the
    # trace whole when it ends.
    streaming: bool = False

    tags: dict[str, str] = field(default_factory=dict[str, str])
    metadata: dict[str, str] = field(default_factory=dict[str, str])
    project_tags: list[str] | None = field(default_factory=configuration._current_project_tags)
    # The trace's own labels: the configured ones, then a run's. The trace adds the
    # labels the SDK derives on top (`StartedTrace.label_map`).
    labels: dict[str, LabelValue] = field(default_factory=configuration._current_labels)
    # The optimization phase, one of `cmpnd.labels.OPTIMIZATION_PHASES`, or None.
    optimization_phase: str | None = None

    # The program decision to share with a span that opened the trace, as an LM call
    # outside any trace does. None derives one from the program id and names above.
    export_context: ExportContext | None = None

    _started: bool = field(default=False, init=False, repr=False)

    def start(self, at: datetime | None = None) -> StartedTrace:
        """Start the trace ``at`` (now by default).

        The trace reports its started fact and its first labels. Starting a draft
        twice is a programming error and raises ``RuntimeError``.
        """
        if self._started:
            raise RuntimeError(f"trace {self.trace_id} already started")
        self._started = True
        start_time = at or _now()
        export_context = self.export_context
        if export_context is None:
            name = (
                ProgramName(self.declared_name)
                if self.declared_name
                else (ProgramName(self.generated_name, generated=True) if self.generated_name else None)
            )
            export_context = ExportContext(name, self.program_id, self.program_id is not None or name is None)
        return StartedTrace(self, start_time, _started_fact(self, start_time), export_context)


class StartedTrace:
    """A trace that started: its started fact, its labels and the facts it reported.

    Made by ``TraceDraft.start``. ``change_labels`` reports a metadata fact for each
    change at once. ``end`` returns the ``CompletedTrace``. A trace ends
    once.
    """

    def __init__(self, draft: TraceDraft, start_time: datetime, started: StartedFact, export: ExportContext) -> None:
        self._trace_id = draft.trace_id
        self._start_time = start_time
        self._started = started
        self._export_context = export
        self._streaming = draft.streaming
        self._module_class = draft.module_class
        self._optimization_phase = draft.optimization_phase
        self._project_tags: tuple[str, ...] = tuple(draft.project_tags or ())
        self._tags: tuple[tuple[str, str], ...] = tuple(draft.tags.items())
        self._metadata: tuple[tuple[str, str], ...] = tuple(draft.metadata.items())
        self._labels: dict[str, LabelValue] = dict(draft.labels)
        self._reported_labels: dict[str, LabelValue] = {}
        self._facts: list[MetadataFact] = []
        self._ended = False
        self._lock = threading.Lock()
        self._report_labels()

    @property
    def trace_id(self) -> UUID:
        return self._trace_id

    @property
    def start_time(self) -> datetime:
        return self._start_time

    @property
    def started(self) -> StartedFact:
        """The started fact the trace reported."""
        return self._started

    @property
    def export_context(self) -> ExportContext:
        """One program decision shared by the trace and every one of its spans."""
        return self._export_context

    @property
    def streaming(self) -> bool:
        """Whether each span streams as it closes, and the trace ends with a finalize."""
        return self._streaming

    @property
    def program_id(self) -> str | None:
        return self._started.program_id

    @property
    def eval_run_id(self) -> str | None:
        return self._started.eval_run_id

    @property
    def optimization_run_id(self) -> str | None:
        return self._started.optimization_run_id

    @property
    def metadata_facts(self) -> tuple[MetadataFact, ...]:
        """The label changes reported so far, in order."""
        with self._lock:
            return tuple(self._facts)

    @property
    def labels(self) -> dict[str, LabelValue]:
        """The labels the trace reported so far: its metadata facts applied in order."""
        with self._lock:
            return dict(self._reported_labels)

    def span_context(self) -> SpanContext:
        """The context a span of this trace carries."""
        started = self._started
        return SpanContext(
            program_id=started.program_id,
            deployment_id=started.deployment_id,
            deployment_run_id=started.deployment_run_id,
            optimization_run_id=started.optimization_run_id,
            eval_run_id=started.eval_run_id,
            compiled_from_run_id=started.compiled_from_run_id,
        )

    def start_record(self) -> TraceStart:
        """The record ``POST /traces/{id}/start`` takes: the started fact and the label
        changes reported so far."""
        return TraceStart(self._trace_id, self._started, self.metadata_facts, self._export_context)

    def open_span(
        self,
        name: str,
        span_type: SpanType = SpanType.UNKNOWN,
        *,
        parent: OpenSpan | None = None,
        at: datetime | None = None,
    ) -> OpenSpan:
        """Open a span of this trace, under ``parent`` or at its root."""
        with self._lock:
            self._require_active()
            if parent is not None and parent.trace_id != self._trace_id:
                raise ValueError(f"span {parent.span_id} is not a span of trace {self._trace_id}")
            return OpenSpan(
                span_id=uuid4(),
                trace_id=self._trace_id,
                name=name,
                context=self.span_context(),
                export_context=self._export_context,
                span_type=span_type,
                parent_span_id=parent.span_id if parent is not None else None,
                start_time=at or _now(),
            )

    def _entered_api(self) -> None:
        """Record a nested API call on the frontend's existing trace."""
        with self._lock:
            if self._labels.get("cmpnd.execution") == "frontend":
                self._labels["cmpnd.execution"] = ("frontend", "api")
                self._report_labels_locked()

    def change_labels(
        self,
        *,
        set: Mapping[str, str | Sequence[str]] | None = None,  # noqa: A002 -- names the wire section
        remove: Iterable[str] = (),
    ) -> None:
        """Set labels, each to a string or a list of strings, remove others, and report
        the change as one metadata fact.

        Raises ``ValueError`` for a key user code cannot set or remove, such as one in a
        reserved namespace, and for a value past the label caps. A change that changes
        nothing reports nothing.
        """
        normalized = trace_labels.validate(set or {})
        removed = [trace_labels.check_key(key) for key in remove]
        with self._lock:
            self._require_active()
            for key in removed:
                self._labels.pop(key, None)
            self._labels.update(normalized)
            self._report_labels_locked()

    def label_map(self) -> dict[str, LabelValue]:
        """The labels this trace reports now, within the label caps.

        The label map is all serve receives of the trace's tags, metadata, projects,
        class and phase. User keys come from the metadata, then the tags over them,
        then the labels over both. The SDK's own keys go on top: the module class, the
        projects (unless the labels name a `project` the caps keep), the optimization
        phase and the DSPy and SDK releases. A metadata or tag key in a reserved
        namespace, or one past a cap, is dropped with a warning once per process,
        unless the labels set the same key; the legacy phase tag
        ``optimization_phase`` is the SDK's own and never becomes a user key.
        """
        with self._lock:
            return self._label_map_locked()

    def _label_map_locked(self) -> dict[str, LabelValue]:
        out: dict[str, LabelValue] = {}
        sources: set[str] = set()
        refused: list[str] = []
        for legacy in (self._metadata, self._tags):
            for raw_key, raw_value in legacy:
                key = _strip_unstorable(raw_key)
                if not isinstance(raw_value, str) or key == trace_labels.LEGACY_PHASE_TAG:  # pyright: ignore[reportUnnecessaryIsInstance] -- user maps, untyped callers
                    continue
                if trace_labels.is_reserved(key):
                    refused.append(key)
                    continue
                out[key] = _strip_unstorable(raw_value)
                sources.add(key)
        user_keys: set[str] = set()
        unusable: list[str] = []
        for key, value in self._labels.items():
            # A configured or run label that is not a string or a list of strings is
            # left out rather than raised in the callback.
            if not isinstance(key, str):  # pyright: ignore[reportUnnecessaryIsInstance] -- untyped callers
                continue
            stored_key = _strip_unstorable(key)
            user_keys.add(stored_key)
            if isinstance(value, str):
                out[stored_key] = _strip_unstorable(value)
            elif isinstance(value, (list, tuple)) and all(  # pyright: ignore[reportUnnecessaryIsInstance] -- as above
                isinstance(v, str)  # pyright: ignore[reportUnnecessaryIsInstance] -- as above
                for v in value
            ):
                out[stored_key] = tuple(_strip_unstorable(v) for v in value)
            else:
                unusable.append(stored_key)
        refused = [key for key in refused if key not in user_keys]
        # An explicit `project` label the caps would drop does not stand in for the
        # projects: it is dropped here, with its warning, and the projects stand.
        labelled = trace_labels.PROJECT in user_keys
        project = out.get(trace_labels.PROJECT) if labelled else None
        if self._project_tags and project is not None and trace_labels.value_problem(trace_labels.PROJECT, project):
            unusable.append(trace_labels.PROJECT)
        user_keys.update(sources, refused)
        trace_labels.report_dropped([*unusable, *refused], user_keys=user_keys)
        if self._project_tags and (not labelled or trace_labels.PROJECT in unusable):
            out[trace_labels.PROJECT] = self._project_tags
            user_keys.add(trace_labels.PROJECT)
        if self._module_class:
            out[trace_labels.MODULE_CLASS] = _strip_unstorable(self._module_class)
        if self._optimization_phase is not None:
            out[trace_labels.OPTIMIZATION_PHASE] = self._optimization_phase
        for key, version in (
            (trace_labels.DSPY_VERSION, trace_labels.dspy_version()),
            (trace_labels.SDK_VERSION, trace_labels.sdk_version()),
        ):
            if version is not None:
                out[key] = version
        return trace_labels.admit(out, user_keys=user_keys)

    def _report_labels(self) -> None:
        with self._lock:
            self._report_labels_locked()

    def _report_labels_locked(self) -> None:
        """Report the label changes since the previous report, removals included.

        A change that removes and sets more keys than serve's per-fact cap goes out as
        several facts, in order. A trace's first labels are always one fact.
        """
        labels = self._label_map_locked()
        changes = LabelsChange.sections_between(self._reported_labels, labels)
        self._facts.extend(MetadataFact(labels=change) for change in changes)
        self._reported_labels = labels

    def _require_active(self) -> None:
        if self._ended:
            raise RuntimeError(f"trace {self._trace_id} already ended")

    def end(
        self,
        spans: Iterable[ClosedSpan] = (),
        *,
        at: datetime | None = None,
        error: BaseException | str | None = None,
    ) -> CompletedTrace:
        """End the trace ``at`` (now by default) with its closed ``spans``.

        ``error``, an exception or its message, ends the trace in error. Ending a trace
        twice is a programming error and raises ``RuntimeError``, and a span of another
        trace raises ``ValueError``.
        """
        closed = tuple(spans)
        for span in closed:
            if span.trace_id != self._trace_id:
                raise ValueError(f"span {span.span_id} is not a span of trace {self._trace_id}")
        end_time = at or _now()
        duration = end_time - self._start_time
        with self._lock:
            self._require_active()
            self._ended = True
            facts = tuple(self._facts)
        completion = CompletionFact(
            producer_sequence=1,
            end_time=end_time.isoformat(),
            status="error" if error is not None else "ok",
            error_message=_strip_unstorable(str(error)) if error is not None else "",
            duration_ns=(duration.days * 86400 + duration.seconds) * 1_000_000_000 + duration.microseconds * 1000,
        )
        return CompletedTrace(
            trace_id=self._trace_id,
            started=self._started,
            completion=completion,
            metadata=facts,
            spans=closed,
            streaming=self._streaming,
            export_context=self._export_context,
        )


def submit(trace: CompletedTrace, sink: TraceSink | None = None) -> None:
    """Send a completed trace to ``sink``, by default the SDK's process exporter.

    A streaming trace ends with a finalize, as its spans already went to the sink. Any
    other trace goes whole. Without a configured SDK and no ``sink``, nothing is sent.
    """
    if sink is None:
        from . import exporter

        sink = exporter.ensure_exporter_started()
    if sink is None:
        return
    if trace.streaming:
        sink.export_trace_finalize(trace)
    else:
        sink.export_trace(trace)
