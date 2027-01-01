"""What a step is doing right now, for the person watching. A step says it with :func:`note`;
the command that runs the step decides whether to show it. Never part of a run's state."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

# Text, or a function that returns the text as of now (bytes downloaded so far, say).
Note = str | Callable[[], str]

_sink: ContextVar[Callable[[Note], None] | None] = ContextVar("notes", default=None)


def note(text: Note) -> None:
    sink = _sink.get()
    if sink is not None:
        sink(text)


@contextmanager
def listening(sink: Callable[[Note], None]) -> Iterator[None]:
    token = _sink.set(sink)
    try:
        yield
    finally:
        _sink.reset(token)


@contextmanager
def also(sink: Callable[[Note], None]) -> Iterator[None]:
    """Listen as well as whoever listens already."""
    outer = _sink.get()

    def both(text: Note) -> None:
        sink(text)
        if outer is not None:
            outer(text)

    with listening(both):
        yield
