"""Step progress on stderr while a command works on a run. The report still goes to stdout."""

from __future__ import annotations

import shutil
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import typer

from lazaret_ml import guidance, notes
from lazaret_ml.runs import Status, Step

STATUS_COLORS = {
    Status.RUNNING: typer.colors.CYAN,
    Status.PASSED: typer.colors.GREEN,
    Status.WARNING: typer.colors.YELLOW,
    Status.FAILED: typer.colors.RED,
    Status.SKIPPED: typer.colors.MAGENTA,
}
TICK = 1.0


class Progress:
    """Prints a line as each step starts and ends. On a terminal the running step is one
    line with its clock, the run's clock and what the step is doing; anywhere else (CI, a
    file) every line is final."""

    def __init__(self, total: int, *, shown: bool, live: bool | None = None) -> None:
        self.total = total
        self.shown = shown
        self.live = shown and (sys.stderr.isatty() if live is None else live)
        self.number = 0
        self.began = time.monotonic()
        self._note: notes.Note = ""
        self._screen = threading.Lock()  # held while writing the live line, or paused

    def elapsed(self) -> str:
        return guidance.duration(time.monotonic() - self.began)

    @contextmanager
    def step(self, name: str, result: Callable[[], Step]) -> Iterator[None]:
        if not self.shown:
            yield
            return
        self.number += 1
        label = f"[{self.number}/{self.total}] {name:<12}"
        start = time.monotonic()
        done = threading.Event()
        self._note = ""
        ticker = threading.Thread(target=self._tick, args=(label, start, done), daemon=True)
        if self.live:
            ticker.start()
        else:
            typer.echo(f"{label} started", err=True)
        finished = False
        try:
            with notes.listening(self._set_note):
                yield
            finished = True
        finally:
            done.set()
            if self.live:
                ticker.join()
                typer.echo("\r\x1b[K", nl=False, err=True)
            took = guidance.duration(time.monotonic() - start)
            typer.echo(f"{label} ", nl=False, err=True)
            if finished:
                step = result()
                color = STATUS_COLORS.get(step.status)
                typer.secho(f"{step.status.value:<8}", fg=color, nl=False, err=True)
                typer.echo(f" {took:<8} {_counts(step)}".rstrip(), err=True)
            else:
                typer.secho("stopped ", fg=typer.colors.RED, nl=False, err=True)
                typer.echo(f" {took}", err=True)

    @contextmanager
    def paused(self) -> Iterator[None]:
        """Keep the live line off the screen, to ask something in the middle of a step."""
        with self._screen:
            if self.live:
                typer.echo("\r\x1b[K", nl=False, err=True)
            yield

    def _set_note(self, text: notes.Note) -> None:
        self._note = text

    def _tick(self, label: str, start: float, done: threading.Event) -> None:
        while not done.is_set():
            if self._screen.acquire(timeout=TICK):
                try:
                    typer.echo(f"\r\x1b[K{self._line(label, start)}", nl=False, err=True)
                finally:
                    self._screen.release()
            done.wait(TICK)

    def _line(self, label: str, start: float) -> str:
        note = self._note if isinstance(self._note, str) else self._note()
        took = guidance.duration(time.monotonic() - start)
        line = f"{label} running  {took:<8} total {self.elapsed():<8} {note}".rstrip()
        # File names can be in it, and a line that wraps cannot be cleared.
        clean = "".join(c if c.isprintable() else "?" for c in line)
        return clean[: max(20, shutil.get_terminal_size().columns - 1)]


def _counts(step: Step) -> str:
    """How many checks a step ran, and how many did not pass."""
    if not step.checks:
        return ""
    count = len(step.checks)
    parts = [f"{count} check" + ("s" if count > 1 else "")]
    for status, word in ((Status.FAILED, "failed"), (Status.WARNING, "to review")):
        found = sum(check.status is status for check in step.checks)
        if found:
            parts.append(f"{found} {word}")
    return ", ".join(parts)
