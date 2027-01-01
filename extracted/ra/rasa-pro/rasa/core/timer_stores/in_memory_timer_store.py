"""CALM compatibility wrapper for the v1 in-memory timer store."""

from __future__ import annotations

from rasa.api.timers.v1.in_memory import (
    InMemorySessionTimerStore as V1InMemorySessionTimerStore,
)
from rasa.core.timer_stores.timer_store import SessionTimerStore


class InMemorySessionTimerStore(V1InMemorySessionTimerStore, SessionTimerStore):
    """Compatibility import for the v1 in-memory timer store."""
