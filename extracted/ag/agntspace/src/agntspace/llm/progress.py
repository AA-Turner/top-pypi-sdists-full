"""LLM progress sink — what the provider is doing WHILE a caller is waiting.

A provider retry or fallback used to be a log line (``LLM stream_with_tools
attempt 1/3 failed (retryable): Request timed out … retrying in 1.0s``) and
nothing else. The chat turn that was waiting on that call learned nothing,
so the user stared at "Thinking…" — measured 2026-09-10 on a research
request routed to a reasoning-tier cloud model: a 180 s timeout, a retry
that came back empty, another 180 s timeout, another retry, a reply after
eleven minutes. Every step was logged; none of it reached the person
waiting. The sink is the provider's way of telling whoever is waiting.

**ContextVar-scoped.** ``Agent.chat_stream`` installs a sink for the
duration of its turn (it writes the event onto the turn's ``TurnRegistry``
row, which the UI polls every ~2.5 s); a background job installs none; and a
sink is never inherited by unrelated tasks, so a scheduler's retry cannot
write another conversation's note. The provider never awaits the sink and
swallows anything it raises — progress reporting must not be able to break
the call it reports on.

Events are plain dicts with a ``kind``::

    {"kind": "retry", "method": "stream_with_tools", "model": "...",
     "attempt": 2, "max_attempts": 3, "reason": "Request timed out — …",
     "waited_s": 180.2, "delay_s": 1.0}
    {"kind": "fallback", "method": "...", "model": "...", "fallback": "...",
     "reason": "..."}

The UI turns them into sentences (react-i18next); the server never composes
user-facing prose from them (Rule 11).
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from contextvars import ContextVar, Token
from typing import Any

log = logging.getLogger(__name__)

ProgressSink = Callable[[dict[str, Any]], None]

_LLM_PROGRESS_SINK: ContextVar[ProgressSink | None] = ContextVar(
    "agnt_llm_progress_sink", default=None
)


def set_llm_progress_sink(sink: ProgressSink | None) -> Token:
    """Install *sink* for the current context; returns the token for reset."""
    return _LLM_PROGRESS_SINK.set(sink)


def reset_llm_progress_sink(token: Token) -> None:
    """Undo ``set_llm_progress_sink``. Tolerates a reset from a different
    context (an async generator closed by its consumer) by clearing instead."""
    try:
        _LLM_PROGRESS_SINK.reset(token)
    except (ValueError, RuntimeError):
        # ValueError: reset from another context; RuntimeError: token already
        # used (a finally that ran twice). Either way the sink must be gone.
        _LLM_PROGRESS_SINK.set(None)


def current_llm_progress_sink() -> ProgressSink | None:
    return _LLM_PROGRESS_SINK.get()


def notify_llm_progress(event: dict[str, Any]) -> None:
    """Hand *event* to the installed sink, if any. Never raises."""
    sink = _LLM_PROGRESS_SINK.get()
    if sink is None:
        return
    try:
        sink(dict(event))
    except Exception:
        log.debug("llm progress sink raised — ignored", exc_info=True)
