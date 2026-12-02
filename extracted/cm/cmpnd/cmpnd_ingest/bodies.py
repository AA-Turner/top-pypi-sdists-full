"""The bodies of the trace ingest routes, built from typed records.

This is the one place the trace wire format lives. Each function takes the record a
route reads and returns that route's JSON body, as ``docs/ingest-api.yaml`` states it:

* ``trace_start_body``: ``POST /traces/{id}/start``
* ``span_body``: one element of ``POST /traces/{id}/spans``
* ``completed_trace_body``: ``POST /traces``, and one element of ``/traces/batch``
* ``trace_finalize_body``: ``POST /traces/{id}/finalize``

``span_start_body`` is the body of a span that is still open, which a worker reports so
it can end a span a run that died left open.

The transport queues a ``SealedBody``: a body copied once when the record enters the
queue, with the bytes it holds counted against the queue's budget.
"""

from __future__ import annotations

import json
import sys
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from .json_value import JsonObject, JsonValue
from .span_context import SpanContext
from .trace_facts import CompletionFact, LabelsChange, MetadataFact, StartedFact
from .trace_records import ClosedSpan, CompletedTrace, SpanContent, TraceStart

#: The version of the span and trace bodies these functions write.
SCHEMA_VERSION = 1

_SPAN_CONTEXT_REFERENCES = (
    "program_id",
    "deployment_id",
    "deployment_run_id",
    "optimization_run_id",
    "eval_run_id",
    "compiled_from_run_id",
)


def labels_change_json(change: LabelsChange) -> JsonObject:
    payload: JsonObject = {}
    if change.set_items:
        payload["set"] = {key: value if isinstance(value, str) else list(value) for key, value in change.set_items}
    if change.remove:
        payload["remove"] = list(change.remove)
    return payload


def metadata_fact_json(fact: MetadataFact) -> JsonObject:
    return {"fact_id": str(fact.fact_id), "labels": labels_change_json(fact.labels)}


def completion_fact_json(fact: CompletionFact) -> JsonObject:
    return {
        "fact_id": str(fact.fact_id),
        "producer_sequence": fact.producer_sequence,
        "end_time": fact.end_time,
        "status": fact.status,
        "error_message": fact.error_message,
        "duration_ns": fact.duration_ns,
    }


def started_fact_json(fact: StartedFact) -> JsonObject:
    """The started fact. A program, deployment or deployment run it does not name is
    left out rather than sent as null."""
    component_signatures: JsonValue = json.loads(fact.component_signatures_json)
    payload: JsonObject = {
        "fact_id": str(fact.fact_id),
        "start_time": fact.start_time,
        "signature_name": fact.signature_name,
        "signature_summary": fact.signature_summary,
        "signature_input_fields": list(fact.signature_input_fields),
        "signature_output_fields": list(fact.signature_output_fields),
        "signature_input_field_types": list(fact.signature_input_field_types),
        "signature_output_field_types": list(fact.signature_output_field_types),
        "component_signatures": component_signatures,
        "eval_run_id": fact.eval_run_id,
        "optimization_run_id": fact.optimization_run_id,
        "compiled_from_run_id": fact.compiled_from_run_id,
        "root_span_type": fact.root_span_type,
    }
    if fact.deployment_id is not None:
        payload["deployment_id"] = fact.deployment_id
    if fact.program_id is not None:
        payload["program_id"] = fact.program_id
    if fact.deployment_run_id is not None:
        payload["deployment_run_id"] = fact.deployment_run_id
    return payload


def span_context_json(context: SpanContext) -> JsonObject:
    """The context a span carries: the program and the run links it names. A span
    carries no labels; the trace's metadata facts carry them."""
    payload: JsonObject = {}
    for name in _SPAN_CONTEXT_REFERENCES:
        value: str | None = getattr(context, name)
        if value is not None:
            payload[name] = value
    return payload


def _content_json(
    content: SpanContent, *, end_time: str | None, status: str, error_message: str | None, error_type: str | None
) -> JsonObject:
    detail = content.detail
    context = content.context
    payload: JsonObject = {
        "schema_version": SCHEMA_VERSION,
        "span_id": str(content.span_id),
        "trace_id": str(content.trace_id),
        "parent_span_id": str(content.parent_span_id) if content.parent_span_id else None,
        "name": content.name,
        "span_type": content.span_type,
        "start_time": content.start_time.isoformat(),
        "end_time": end_time,
        "status": status,
        "error_message": error_message,
        "error_type": error_type,
        "signature_name": detail.signature_name,
        "signature_instructions": detail.signature_instructions,
        "signature_input_fields": list(detail.signature_input_fields),
        "signature_output_fields": list(detail.signature_output_fields),
        "signature_input_field_types": list(detail.signature_input_field_types),
        "signature_output_field_types": list(detail.signature_output_field_types),
        "signature_input_field_descs": list(detail.signature_input_field_descs),
        "signature_output_field_descs": list(detail.signature_output_field_descs),
        "signature_input_field_schemas": list(deepcopy(detail.signature_input_field_schemas)),
        "signature_output_field_schemas": list(deepcopy(detail.signature_output_field_schemas)),
        "module_type": detail.module_type,
        "module_name": detail.module_name,
        "model_name": detail.model_name,
        "model_provider": detail.model_provider,
        "prompt_tokens": detail.prompt_tokens,
        "completion_tokens": detail.completion_tokens,
        "total_tokens": detail.total_tokens,
        "cached_prompt_tokens": detail.cached_prompt_tokens,
        "reasoning_tokens": detail.reasoning_tokens,
        "cache_write_tokens": detail.cache_write_tokens,
        "lm_usage": deepcopy(detail.lm_usage),
        "cost": detail.cost,
        "demos": deepcopy(detail.demos),
        "demo_count": detail.demo_count,
        "selected_demo_ids": list(detail.selected_demo_ids),
        "inputs": deepcopy(detail.inputs),
        "outputs": deepcopy(detail.outputs),
        "attributes": dict(detail.attributes),
        "events": deepcopy(detail.events),
        "adapter_type": detail.adapter_type,
    }
    payload.update(span_context_json(context))
    return payload


def span_body(span: ClosedSpan) -> JsonObject:
    """A closed span, as one element of ``POST /traces/{id}/spans`` and of a trace's spans."""
    return _content_json(
        span.content,
        end_time=span.end_time.isoformat(),
        status=span.outcome,
        error_message=span.error_message,
        error_type=span.error_type,
    )


def span_start_body(content: SpanContent) -> JsonObject:
    """A span that is still open: its content so far, with no end and no outcome."""
    return _content_json(content, end_time=None, status="unset", error_message=None, error_type=None)


def trace_start_body(trace: TraceStart) -> JsonObject:
    """``POST /traces/{id}/start``: the started fact and the label changes so far."""
    return {
        "schema_version": SCHEMA_VERSION,
        "started_fact": started_fact_json(trace.started),
        "metadata_facts": [metadata_fact_json(fact) for fact in trace.metadata],
        "trace_id": str(trace.trace_id),
    }


def completed_trace_body(trace: CompletedTrace) -> JsonObject:
    """``POST /traces``: the whole trace, every fact it reported and its spans."""
    return {
        "trace_id": str(trace.trace_id),
        "schema_version": SCHEMA_VERSION,
        "started_fact": started_fact_json(trace.started),
        "completion_fact": completion_fact_json(trace.completion),
        "metadata_facts": [metadata_fact_json(fact) for fact in trace.metadata],
        "spans": [span_body(span) for span in trace.spans],
    }


def trace_finalize_body(trace: CompletedTrace) -> JsonObject:
    """``POST /traces/{id}/finalize``: the completion fact and every label change.

    Serve keeps each fact by its identity, so a label change the trace's start already
    carried reads as a replay.
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "completion_fact": completion_fact_json(trace.completion),
        "metadata_facts": [metadata_fact_json(fact) for fact in trace.metadata],
        "trace_id": str(trace.trace_id),
    }


# What sys.getsizeof reports for a number, a bool or None, rounded up. Each is counted
# once per place it appears, though Python shares small ints and the singletons.
_SCALAR_BYTES = 32


def _seal(value: Any) -> tuple[Any, int]:
    """A copy of a JSON-shaped ``value``, and the bytes the copy holds.

    One pass does both, and it is faster than ``deepcopy``, which keeps a memo of every
    object it copies. The size counts each container and each string value, which the
    copy shares with ``value`` because strings are immutable: once the producer lets go
    of its record, the queue is what keeps them alive. It leaves out dict keys, which
    are mostly the same few interned names in every record, and so slightly undercounts
    a record whose keys are its own data. A value of any other type is deep-copied and
    counted at its shallow size.
    """
    kind = type(value)
    if kind is dict:
        copied: dict[Any, Any] = {}
        size = 0
        for key, item in value.items():
            copied[key], item_size = _seal_item(item)
            size += item_size
        return copied, size + sys.getsizeof(copied)
    if kind is list:
        items: list[Any] = []
        size = 0
        for item in value:
            sealed, item_size = _seal_item(item)
            items.append(sealed)
            size += item_size
        return items, size + sys.getsizeof(items)
    copied_value = deepcopy(value)
    return copied_value, sys.getsizeof(copied_value)


def _seal_item(item: Any) -> tuple[Any, int]:
    kind = type(item)
    if kind is str:
        return item, sys.getsizeof(item)
    if kind is int or kind is float or kind is bool or item is None:
        return item, _SCALAR_BYTES
    return _seal(item)


def _stampable_copy(record: JsonObject) -> JsonObject:
    """A copy of what the transport writes in a sealed body: its top level and its
    ``started_fact``, where it stamps the program. The nested values are shared."""
    wire = dict(record)
    started = wire.get("started_fact")
    if isinstance(started, dict):
        wire["started_fact"] = dict(started)
    return wire


@dataclass(frozen=True, init=False)
class SealedBody:
    """A route's body, copied when its record entered the export queue.

    Nothing the producer still holds can reach a queued body.
    """

    _payload: JsonObject
    retained_bytes: int = field(compare=False)
    """The memory the sealed body holds, which the export queue's byte budget counts."""

    def __init__(self, payload: JsonObject) -> None:
        sealed, size = _seal(payload)
        object.__setattr__(self, "_payload", sealed)
        object.__setattr__(self, "retained_bytes", size)

    @property
    def payload(self) -> JsonObject:
        """An independent copy of the body."""
        return deepcopy(self._payload)

    @property
    def trace_id(self) -> str:
        """The trace the body names, which the streaming routes also put in the path."""
        return str(self._payload["trace_id"])

    def wire_dict(self) -> JsonObject:
        """The body for the transport, which serializes it, stamps its program into it
        and its spans, and sets the spans it sends.

        A deep copy of every trace of a backlog doubled the memory the queue held while
        it drained. This copies what the transport writes and shares the rest.
        """
        wire = _stampable_copy(self._payload)
        spans = wire.get("spans")
        if isinstance(spans, list):
            wire["spans"] = [_stampable_copy(span) if isinstance(span, dict) else span for span in spans]
        return wire
