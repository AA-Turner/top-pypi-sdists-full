"""Text a machine sends."""

from __future__ import annotations

from pydantic import AfterValidator


def _check_no_nul(value: str) -> str:
    # Postgres TEXT and JSONB cannot hold NUL: one would fail the whole report's write, not just this field.
    if "\x00" in value:
        raise ValueError("NUL is not allowed")
    return value


NoNul = AfterValidator(_check_no_nul)
