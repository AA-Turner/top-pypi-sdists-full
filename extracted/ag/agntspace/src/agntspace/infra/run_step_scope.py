"""Which workflow run step the current work belongs to (WFL1-02).

Set around a stored run's step, read by ``CostTracker.record`` so every cost
row names ``<run>/<step>/<turn>.<attempt>``. A context variable, like the
correlation id: concurrent runs never see each other's label.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_run_step: ContextVar[str] = ContextVar("workflow_run_step", default="")


def current_run_step() -> str:
    return _run_step.get()


def run_step_label(run_id: str, step_id: str, turn: int, attempt: int) -> str:
    return f"{run_id}/{step_id}/{turn}.{attempt}"


@contextmanager
def run_step_scope(label: str) -> Iterator[None]:
    token = _run_step.set(label)
    try:
        yield
    finally:
        _run_step.reset(token)
