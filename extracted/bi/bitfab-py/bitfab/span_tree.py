from __future__ import annotations

import json
import threading
import time
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

SPAN_SHAPE_FIELD = "spanShape"
SPAN_TREE_MAX_NAMES = 500
SPAN_TREE_MAX_NAME_LENGTH = 200
SPAN_TREE_MAX_PARENT_NAMES = 5
SPAN_TREE_MAX_PARAMETER_TYPES = 32
SPAN_TREE_MAX_TYPE_LENGTH = 100
SPAN_TREE_MAX_OPEN_TRACES = 10_000
SPAN_TREE_MAX_BYTES = 128 * 1024
SPAN_TREE_RESEND_SECONDS = 10 * 60.0
SPAN_TREE_MAX_FUNCTIONS = 1_000


def _json_byte_length(value: Any) -> int:
    return len(
        json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    )


def _fitting_node_indexes(ranked: list[tuple[int, dict[str, Any]]]) -> set[int]:
    kept: set[int] = set()
    size = 2
    for index, node in ranked:
        node_bytes = _json_byte_length(node) + (0 if not kept else 1)
        if size + node_bytes > SPAN_TREE_MAX_BYTES:
            continue
        size += node_bytes
        kept.add(index)
    return kept


def _shape_signature(tree: dict[str, Any]) -> str:
    return json.dumps(
        [
            [
                node["name"],
                node["parentNames"],
                node["parameterTypes"],
                node["outputType"],
            ]
            for node in tree["nodes"]
        ],
        separators=(",", ":"),
        ensure_ascii=False,
    )


@dataclass(frozen=True)
class RecordedSpan:
    """One span as the span tree sees it: its identity, place, and shape."""

    trace_id: str
    span_id: str
    name: str
    parent_id: str | None
    error: bool
    shape: dict[str, Any] | None


@dataclass
class _NameStats:
    calls: int = 0
    dropped: int = 0
    error_calls: int = 0
    parent_ids: dict[str, None] = field(default_factory=dict)
    has_root_call: bool = False
    shape: dict[str, Any] | None = None


@dataclass
class _TraceSpans:
    name_by_id: dict[str, str] = field(default_factory=dict)
    stats_by_name: dict[str, _NameStats] = field(default_factory=dict)


def _truncated_type(name: str) -> str:
    return name[:SPAN_TREE_MAX_TYPE_LENGTH]


def value_type_name(value: Any) -> str:
    """The type name the span tree records for one argument or result."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, (list, tuple)):
        return "array"
    if isinstance(value, dict):
        return "object"
    name = getattr(type(value), "__name__", None)
    return _truncated_type(name) if isinstance(name, str) and name else "object"


def span_shape_of(
    args: Sequence[Any], kwargs: Mapping[str, Any], result: Any
) -> dict[str, Any]:
    """The argument and result types of one call. A result of None records no
    output type."""
    inputs = [*args, *kwargs.values()]
    return {
        "parameterTypes": [
            value_type_name(value) for value in inputs[:SPAN_TREE_MAX_PARAMETER_TYPES]
        ],
        "outputType": None if result is None else value_type_name(result),
    }


def _parent_names_of(stats: _NameStats, name_by_id: dict[str, str]) -> list[str]:
    names: dict[str, None] = {}
    for parent_id in stats.parent_ids:
        name = name_by_id.get(parent_id)
        if name is not None and len(name) <= SPAN_TREE_MAX_NAME_LENGTH:
            names[name] = None
        if len(names) >= SPAN_TREE_MAX_PARENT_NAMES:
            break
    return list(names)


class SpanTreeRecorder:
    """Collects the spans of each open trace until its completion takes them."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._traces: OrderedDict[str, _TraceSpans] = OrderedDict()
        self._last_sent_by_function: OrderedDict[str, tuple[float, str]] = OrderedDict()

    def _spans_of(self, trace_id: str) -> _TraceSpans:
        spans = self._traces.get(trace_id)
        if spans is None:
            spans = _TraceSpans()
            self._traces[trace_id] = spans
            if len(self._traces) > SPAN_TREE_MAX_OPEN_TRACES:
                self._traces.popitem(last=False)
        return spans

    def record(self, span: RecordedSpan) -> None:
        """Count one span, once per span id."""
        with self._lock:
            spans = self._spans_of(span.trace_id)
            if span.span_id in spans.name_by_id:
                return
            spans.name_by_id[span.span_id] = span.name
            stats = spans.stats_by_name.get(span.name)
            if stats is None:
                stats = _NameStats()
                spans.stats_by_name[span.name] = stats
            stats.calls += 1
            if span.error:
                stats.error_calls += 1
            if span.parent_id is None:
                stats.has_root_call = True
            else:
                stats.parent_ids[span.parent_id] = None
            if stats.shape is None:
                stats.shape = span.shape

    def drop(self, trace_id: str, span_id: str) -> None:
        """Mark one recorded span as not sent."""
        with self._lock:
            spans = self._traces.get(trace_id)
            if spans is None:
                return
            name = spans.name_by_id.get(span_id)
            if name is None:
                return
            stats = spans.stats_by_name.get(name)
            if stats is not None and stats.dropped < stats.calls:
                stats.dropped += 1

    def forget(self, trace_id: str) -> None:
        """Stop tracking a trace without building its tree."""
        with self._lock:
            self._traces.pop(trace_id, None)

    def take_to_send(
        self, trace_id: str, trace_function_key: str, now: float | None = None
    ) -> dict[str, Any] | None:
        """Build and stop tracking the tree of a trace, or None when no span of
        it was dropped, or when the same shape was sent for this function within
        the resend interval."""
        tree = self.take(trace_id)
        if tree is None or not any(
            node["sentCalls"] < node["calls"] for node in tree["nodes"]
        ):
            return None
        sent_at = time.monotonic() if now is None else now
        signature = _shape_signature(tree)
        with self._lock:
            last = self._last_sent_by_function.get(trace_function_key)
            if (
                last is not None
                and last[1] == signature
                and sent_at - last[0] < SPAN_TREE_RESEND_SECONDS
            ):
                return None
            self._last_sent_by_function.pop(trace_function_key, None)
            self._last_sent_by_function[trace_function_key] = (sent_at, signature)
            if len(self._last_sent_by_function) > SPAN_TREE_MAX_FUNCTIONS:
                self._last_sent_by_function.popitem(last=False)
        return tree

    def take(self, trace_id: str) -> dict[str, Any] | None:
        """Build and stop tracking the tree of a trace, or None when no span
        of it was recorded."""
        with self._lock:
            spans = self._traces.pop(trace_id, None)
        if spans is None:
            return None
        nodes: list[dict[str, Any]] = []
        omitted_name_count = 0
        for name, stats in spans.stats_by_name.items():
            if len(name) > SPAN_TREE_MAX_NAME_LENGTH:
                omitted_name_count += 1
                continue
            shape = stats.shape or {}
            nodes.append(
                {
                    "name": name,
                    "parentNames": _parent_names_of(stats, spans.name_by_id),
                    "calls": stats.calls,
                    "sentCalls": stats.calls - stats.dropped,
                    "errorCalls": stats.error_calls,
                    "parameterTypes": list(shape.get("parameterTypes") or []),
                    "outputType": shape.get("outputType"),
                }
            )
        ranked = sorted(
            enumerate(nodes), key=lambda entry: (-entry[1]["calls"], entry[0])
        )[:SPAN_TREE_MAX_NAMES]
        fitting = _fitting_node_indexes(ranked)
        kept = [node for index, node in enumerate(nodes) if index in fitting]
        return {
            "spanCount": len(spans.name_by_id),
            "omittedNameCount": omitted_name_count + len(nodes) - len(kept),
            "nodes": kept,
        }


def _is_span_shape(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("parameterTypes"), list)
        and (value.get("outputType") is None or isinstance(value["outputType"], str))
    )


def recorded_span_of(
    payload: dict[str, Any], trace_id: str, span_id: str
) -> RecordedSpan | None:
    """Read what the span tree needs from a span payload, or None when the
    span has no name."""
    raw_span = payload.get("rawSpan")
    raw_span = raw_span if isinstance(raw_span, dict) else None
    span_data = raw_span.get("span_data") if raw_span is not None else None
    span_data = span_data if isinstance(span_data, dict) else None
    name = span_data.get("name") if span_data is not None else None
    if not isinstance(name, str) or not name:
        return None
    parent_id = raw_span.get("parent_id") if raw_span is not None else None
    shape = payload.get(SPAN_SHAPE_FIELD)
    return RecordedSpan(
        trace_id=trace_id,
        span_id=span_id,
        name=name,
        parent_id=parent_id if isinstance(parent_id, str) else None,
        error=span_data is not None and span_data.get("error") is not None,
        shape=shape if _is_span_shape(shape) else None,
    )
