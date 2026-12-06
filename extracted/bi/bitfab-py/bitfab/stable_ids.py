from __future__ import annotations

import hashlib
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

_stable_ids: ContextVar[dict[str, Any] | None] = ContextVar(
    "bitfab_stable_ids", default=None
)


def stable_uuid(*parts: str) -> str:
    digest = bytearray(hashlib.sha256("\x1f".join(parts).encode("utf-8")).digest()[:16])
    digest[6] = (digest[6] & 0x0F) | 0x80
    digest[8] = (digest[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(digest)))


@contextmanager
def stable_ids(trace_id: str) -> Iterator[None]:
    token = _stable_ids.set({"trace_id": trace_id, "next": 0})
    try:
        yield
    finally:
        _stable_ids.reset(token)


def stable_trace_id() -> str | None:
    state = _stable_ids.get()
    return state["trace_id"] if state is not None else None


def next_stable_span_id(trace_id: str) -> str | None:
    state = _stable_ids.get()
    if state is None or state["trace_id"] != trace_id:
        return None
    index = state["next"]
    state["next"] = index + 1
    return stable_uuid(trace_id, str(index))
