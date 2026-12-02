from __future__ import annotations

from typing import Any

REDACTED = "[redacted]"


def redact_fields(value: Any, names: frozenset[str]) -> Any:
    if isinstance(value, dict):
        return {
            key: REDACTED
            if key in names and item is not None
            else redact_fields(item, names)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_fields(item, names) for item in value]
    return value
