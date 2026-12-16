"""A job's touch of Probe's folders in the home, kept off its thread and bounded once an SDK client set the runner
(`sdk.delivery.sink.run_on_home`): a home that stopped answering never holds a job (cluster smoke S6). Stdlib only."""

from __future__ import annotations

from typing import Any, Callable

#: `sdk.delivery.sink.run_on_home`, set when the SDK's delivery loads; none in a process without it (the CLI, a
#: service), where a look runs on its caller's thread as it always did.
_runner: list[Callable[..., Any]] = []


def set_home_look_runner(runner: Callable[..., Any]) -> None:
    """Every later `run_home_look` goes through ``runner`` (``runner(look, default, folder, bound=...)``)."""
    _runner[:] = [runner]


def run_home_look(look: Callable[[], Any], default: Any, folder: object, *, bound: float = 0.0) -> Any:
    """``look()`` through the runner (its answer, or ``default`` when the home did not answer), else on this thread."""
    if not _runner:
        return look()
    return _runner[0](look, default, folder, bound=bound)
