"""What every wrap Probe puts on a verl class shares (`live.py`, `tool_loop/`): the mark that stops a second install
from wrapping again, the fail-open guard (one `HookGuard`: warned once per call, counted on `run.losses`), the
bounded wait for a worker's join, and the import watch's install hook."""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from collections.abc import Callable
from typing import Any

from probe.sdk.run.losses import LossKind

from .._rl_owner import HookGuard

logger = logging.getLogger(__name__)

#: Every wrap's fail-open guard in this process (N3): a failure warns once per call and is counted, never DEBUG only.
GUARD = HookGuard("verl")

#: Marks a method Probe wrapped, so a second install never wraps it again.
WRAP_MARK = "__probe_verl__"


def is_wrapped(method: Any) -> bool:
    return bool(getattr(method, WRAP_MARK, False))


def set_wrapped(cls: type, name: str, wrapped: Any) -> None:
    """``wrapped`` marked and set on ``cls`` as ``name``."""
    setattr(wrapped, WRAP_MARK, True)
    setattr(cls, name, wrapped)


def guard(call: Callable[..., Any], *args: Any) -> Any:
    """``call(*args)``, or None when it raises: fail open, verl runs on unrecorded (`GUARD` warns and counts)."""
    return GUARD.call(_get_name(call), call, *args)


async def guard_async(call: Callable[..., Any], *args: Any) -> Any:
    """``await call(*args)``, or None when it raises."""
    return await GUARD.call_async(_get_name(call), call, *args)


def bind_guard(run: Any) -> None:
    """This process's run (a session's, or a worker's join): `GUARD`'s failures, earlier ones too, count on it."""
    GUARD.bind(run)


async def wait_for_join(started: concurrent.futures.Future, seconds: float, *, unrecorded: str) -> Any:
    """A worker's join (``started``, run on its own thread) within ``seconds``, never blocking the event loop; None
    past it (N2). What then runs unrecorded is counted (``unrecorded``: what was left out) on the run's losses once
    the join lands, so a slow join is never silent."""
    if started.done():
        return started.result()
    try:
        return await asyncio.wait_for(asyncio.shield(asyncio.wrap_future(started)), seconds)
    except asyncio.TimeoutError:
        GUARD.losses.add(LossKind.SAMPLE_FIELDS, 1, unrecorded)
        return None


def bind_joined(joined: Any) -> None:
    """A worker's join landed (``joined``: its run, or an object holding it as `run`): the counts wait on it."""
    run = getattr(joined, "run", joined)
    if run is not None:
        bind_guard(run)


def make_install(class_name: str, wrap: Callable[[type], bool]) -> Callable[[Any], None]:
    """The import watch's hook: ``wrap`` the module's ``class_name`` once the module has run."""

    def install(module: Any) -> None:
        cls = getattr(module, class_name, None)
        if isinstance(cls, type):
            wrap(cls)

    return install


def _get_name(call: Any) -> str:
    return str(getattr(call, "__qualname__", None) or getattr(call, "__name__", None) or type(call).__name__)
