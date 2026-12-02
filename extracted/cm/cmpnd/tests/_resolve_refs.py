"""A test-only resolver for the span-body reference envelopes.

serve resolves ``_same_as`` and ``_extends`` on read
(``serve/internal/platform/spanrefs``), and the golden vectors in
``docs/schemas/span-references/vectors.json`` pin the two sides to one shape.
The SDK tests need the same resolution to assert that what the SDK emitted still
names the full value, so this mirrors serve's rules at the size a test needs.
It is not shipped.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

VECTORS_PATH = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "span-references" / "vectors.json"

TRUNCATION_MARKERS = {
    "_truncated",
    "_type",
    "_size_bytes",
    "_size_chars",
    "_total_items",
    "_shown_items",
    "_total_keys",
    "_shown_keys",
    "_preview",
    "_ref_span_id",
}


def canonical(span_id: str) -> str:
    return span_id.replace("-", "").lower()


def load_vectors() -> list[dict[str, Any]]:
    return json.loads(VECTORS_PATH.read_text())["cases"]


def as_ref(value: Any) -> dict[str, Any] | None:
    if (
        isinstance(value, dict)
        and set(value) == {"span_id", "field", "path"}
        and isinstance(value["span_id"], str)
        and value["field"] in ("inputs", "outputs", "attributes")
        and isinstance(value["path"], list)
    ):
        return value
    return None


def is_same_as(value: Any) -> bool:
    return isinstance(value, dict) and set(value) == {"_same_as"} and as_ref(value["_same_as"]) is not None


def is_extends(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {"_extends", "_prefix_chars", "_suffix"}
        and as_ref(value["_extends"]) is not None
        and isinstance(value["_prefix_chars"], int)
    )


def is_truncation(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) <= TRUNCATION_MARKERS
        and value.get("_truncated") is True
        and "_type" in value
        and "_preview" in value
    )


def envelopes(value: Any, path: tuple[Any, ...] = ()) -> list[tuple[tuple[Any, ...], dict[str, Any]]]:
    """Every reference envelope in ``value`` with its path."""
    if is_same_as(value) or is_extends(value):
        return [(path, value)]
    out: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    if isinstance(value, dict):
        for k, v in value.items():
            out.extend(envelopes(v, (*path, k)))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            out.extend(envelopes(v, (*path, i)))
    return out


def walk(value: Any, path: list[Any]) -> Any:
    for step in path:
        if isinstance(step, str) and isinstance(value, dict) and step in value:
            value = value[step]
        elif isinstance(step, int) and isinstance(value, list) and 0 <= step < len(value):
            value = value[step]
        else:
            return None
    return value


class Resolver:
    """Resolves the envelopes in a trace's wire spans (``to_api_dict`` form)."""

    def __init__(self, spans: list[dict[str, Any]]) -> None:
        self._spans = {canonical(s["span_id"]): s for s in spans}
        self._memo: dict[tuple[str, str], Any] = {}
        self._busy: set[tuple[str, str]] = set()

    def field(self, span_id: str, field: str) -> Any:
        key = (canonical(span_id), field)
        if key in self._memo:
            return self._memo[key]
        if key in self._busy:
            return None
        span = self._spans.get(key[0])
        if span is None:
            return None
        self._busy.add(key)
        value = span.get(field)
        resolved = value if field == "attributes" else self.value(value)
        self._busy.discard(key)
        self._memo[key] = resolved
        return resolved

    def target(self, ref: dict[str, Any]) -> Any:
        return walk(self.field(ref["span_id"], ref["field"]), ref["path"])

    def value(self, value: Any) -> Any:
        if is_same_as(value):
            ref = value["_same_as"]
            t = self.target(ref)
            if t is None:
                return _band(ref, None)
            if is_truncation(t):
                return _band(ref, t["_preview"])
            return t
        if is_extends(value):
            ref = value["_extends"]
            suffix = self.value(value["_suffix"])
            base = self.target(ref)
            n = value["_prefix_chars"]
            if not isinstance(base, str) or n > len(base):
                return _band(ref, suffix)
            if isinstance(suffix, str):
                return base[:n] + suffix
            if is_truncation(suffix) and suffix["_type"] == "string":
                return {
                    "_truncated": True,
                    "_type": "string",
                    "_size_chars": n + suffix.get("_size_chars", 0),
                    "_preview": base[:n] + suffix["_preview"],
                }
            return _band(ref, suffix)
        if isinstance(value, dict):
            return {k: self.value(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.value(v) for v in value]
        return value


def _band(ref: dict[str, Any], preview: Any) -> dict[str, Any]:
    return {"_truncated": True, "_type": "reference", "_ref_span_id": ref["span_id"], "_preview": preview}


def resolved_spans(spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    r = Resolver(spans)
    return [
        {**s, "inputs": r.field(s["span_id"], "inputs"), "outputs": r.field(s["span_id"], "outputs")} for s in spans
    ]
