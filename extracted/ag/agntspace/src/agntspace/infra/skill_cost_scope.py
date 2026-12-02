"""Exclusive nested skill cost attribution, independent of causal/budget scope."""
from __future__ import annotations

import inspect
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import wraps
from threading import Lock


@dataclass
class _Frame:
    names: set[str] = field(default_factory=set)
    closed: bool = False
    lock: Lock = field(default_factory=Lock)


_frame: ContextVar[_Frame | None] = ContextVar("skill_cost_scope", default=None)


def activate_skill(name: str) -> None:
    """A body actually entered this turn's prompt (including a threaded tool)."""
    frame = _frame.get()
    if frame is not None and name:
        with frame.lock:
            if not frame.closed:
                frame.names.add(name)


def current_skill_costs() -> list[str]:
    frame = _frame.get()
    if frame is None:
        return []
    with frame.lock:
        return sorted(frame.names) if not frame.closed else []


@contextmanager
def skill_cost_scope(*names: str):
    """A nested skill replaces, rather than double-counts, its parent's scope."""
    frame = _Frame(names=set(filter(None, names)))
    token = _frame.set(frame)
    try:
        yield
    finally:
        with frame.lock:
            frame.closed = True
        _frame.reset(token)


def skill_cost_turn(fn):
    """Isolate concurrent turns and restore the consumer context at each yield."""
    if inspect.isasyncgenfunction(fn):
        @wraps(fn)
        async def stream(*args, **kwargs):
            frame = _Frame()
            iterator = fn(*args, **kwargs)
            try:
                while True:
                    token = _frame.set(frame)
                    try:
                        value = await anext(iterator)
                    except StopAsyncIteration:
                        break
                    finally:
                        _frame.reset(token)
                    yield value
            finally:
                token = _frame.set(frame)
                try:
                    await iterator.aclose()
                finally:
                    with frame.lock:
                        frame.closed = True
                    _frame.reset(token)
        return stream

    @wraps(fn)
    async def call(*args, **kwargs):
        with skill_cost_scope():
            return await fn(*args, **kwargs)
    return call


def skill_cost_dispatch(fn):
    @wraps(fn)
    async def call(*args, **kwargs):
        name = kwargs.get("skill_scope") or kwargs.get("skill")
        if not name:
            return await fn(*args, **kwargs)
        with skill_cost_scope(name):
            return await fn(*args, **kwargs)
    return call
