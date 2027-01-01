"""Opt-in request for provider token usage on streamed completions.

Providers only report usage for a streamed completion when the request sets
``stream_options={"include_usage": True}``. Streaming callers that need the
usage (the Mantle engine records it on its ``chat`` spans) opt in for the
duration of a call with :func:`request_stream_usage`; other callers keep the
default, where usage is only requested while hidden sim/eval token collection
is enabled.

A ``ContextVar`` carries the request instead of a completion kwarg because
some clients serve ``acompletion_stream`` from a non-streaming completion,
where providers reject ``stream_options``.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator

_stream_usage_requested: ContextVar[bool] = ContextVar(
    "rasa_stream_usage_requested", default=False
)


@contextmanager
def request_stream_usage() -> Iterator[None]:
    """Request provider usage for streamed completions started in the block."""
    reset_token = _stream_usage_requested.set(True)
    try:
        yield
    finally:
        _stream_usage_requested.reset(reset_token)


def is_stream_usage_requested() -> bool:
    """Return whether the current context requested streamed usage."""
    return _stream_usage_requested.get()
