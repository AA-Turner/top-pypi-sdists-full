"""Reads against a remote API run side by side, a few at a time."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from typing import TypeVar

WORKERS = 8

T = TypeVar("T")
R = TypeVar("R")
S = TypeVar("S")


def each(read: Callable[[T], R], items: Iterable[T]) -> list[R]:
    """`read` applied to every item, at most `WORKERS` at a time, in the order of `items`, each under the caller's context variables."""
    items = list(items)

    if len(items) < 2:
        return [read(i) for i in items]

    contexts = [copy_context() for _ in items]

    with ThreadPoolExecutor(max_workers=min(WORKERS, len(items))) as pool:
        return list(pool.map(lambda c, i: c.run(read, i), contexts, items))


def both(first: Callable[[], R], second: Callable[[], S]) -> tuple[R, S]:
    """What two reads answer, run side by side under the caller's context variables."""
    context = copy_context()

    with ThreadPoolExecutor(max_workers=1) as pool:
        other = pool.submit(context.run, second)
        found = first()

        return found, other.result()
