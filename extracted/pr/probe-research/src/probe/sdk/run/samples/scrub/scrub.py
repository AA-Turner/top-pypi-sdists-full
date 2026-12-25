"""Scrub sample content and tool arguments while preserving their structure."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any


def scrub_content(content: Mapping, scrub) -> dict:
    """Leave invalid fields for the wire validator to report."""
    return {name: [_scrub_content(item, scrub) for item in items] if isinstance(items, list) else items
            for name, items in content.items()}


def _scrub_content(item: Any, scrub) -> Any:
    """Scrub inline data without changing the kind or the lookup key of a file."""
    if not isinstance(item, Mapping):
        return item
    return {key: _scrub_leaves(value, scrub) if key in ("text", "value") else value for key, value in item.items()}


def scrub_arguments(text: str, scrub) -> str:
    """Tool-call arguments scrubbed by value, never by key (D6): JSON text has each string leaf and each key's own text
    scrubbed and is re-serialized only when one changed (else the bytes as sent); text that is not JSON is scrubbed
    whole. Scrubbing the JSON text itself would redact a harmless value under a key named `password`. Objects are
    parsed as their pairs, so a key that repeats is scrubbed in every copy (a dict keeps only the last, and the
    scrubber's own JSON pass reads it that way too)."""
    try:
        parsed = json.loads(text, object_pairs_hook=_Pairs)
    except (ValueError, TypeError, RecursionError):
        return scrub(text)
    if not isinstance(parsed, list):
        return scrub(text)
    scrubbed = _scrub_leaves(parsed, scrub)
    return text if scrubbed == parsed else _to_json_text(scrubbed)


class _Pairs(list):
    """A JSON object as its (key, value) pairs in order, a repeated key kept each time."""


def _scrub_object(value: Mapping, scrub) -> dict:
    """Keep every JSON entry when distinct keys redact to the same name. Reserve original names first."""
    result = {}
    counts = {}
    for key, item in value.items():
        name = scrub(key) if isinstance(key, str) else key
        candidate = name
        while candidate in result or (candidate != key and candidate in value):
            counts[name] = counts.get(name, 1) + 1
            candidate = f"{name} ({counts[name]})"
        result[candidate] = _scrub_leaves(item, scrub)
    return result


def _scrub_leaves(value: Any, scrub) -> Any:
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, Mapping):
        return _scrub_object(value, scrub)
    if isinstance(value, _Pairs):
        return _Pairs((scrub(key), _scrub_leaves(item, scrub)) for key, item in value)
    if isinstance(value, list):
        return [_scrub_leaves(item, scrub) for item in value]
    return value


def _to_json_text(value: Any) -> str:
    """`json.dumps` (its separators) that writes `_Pairs` as an object with every pair, repeats included."""
    if isinstance(value, _Pairs):
        return "{" + ", ".join(f"{json.dumps(key, ensure_ascii=False)}: {_to_json_text(item)}"
                               for key, item in value) + "}"  # fmt: skip
    if isinstance(value, list):
        return "[" + ", ".join(_to_json_text(item) for item in value) + "]"
    return json.dumps(value, ensure_ascii=False)
