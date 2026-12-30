from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable, Iterator
from typing import Any

from bitfab.warn_once import warn_once

FIRST_WAIT_SECONDS = 1.0
LONGEST_WAIT_SECONDS = 10.0
GIVE_UP_SECONDS = 300.0


def _at_session_limit(error: BaseException) -> bool:
    return 429 in (
        getattr(error, "status_code", None),
        getattr(error, "status", None),
        getattr(getattr(error, "response", None), "status_code", None),
    )


def _waits() -> Iterator[float]:
    give_up_at = time.monotonic() + GIVE_UP_SECONDS
    wait = FIRST_WAIT_SECONDS
    while time.monotonic() < give_up_at:
        yield wait * random.uniform(0.75, 1.25)
        wait = min(wait * 2, LONGEST_WAIT_SECONDS)


def _next_wait(error: Exception, waits: Iterator[float]) -> float:
    if not _at_session_limit(error):
        raise error
    wait = next(waits, None)
    if wait is None:
        raise RuntimeError(
            "Browserbase had no free session for "
            f"{GIVE_UP_SECONDS / 60:g} minutes ({error}). Run fewer at once "
            "with --max-concurrency, or end sessions you no longer use."
        ) from error
    warn_once(
        "browserbase-session-limit",
        "your Browserbase account is at its limit of open sessions, so this "
        "scenario run is waiting for one to end. A lower --max-concurrency avoids "
        "the wait.",
    )
    return wait


def when_a_session_is_free(create: Callable[[], Any]) -> Any:
    waits = _waits()
    while True:
        try:
            return create()
        except Exception as error:
            wait = _next_wait(error, waits)
        time.sleep(wait)


async def when_a_session_is_free_async(create: Callable[[], Awaitable[Any]]) -> Any:
    waits = _waits()
    while True:
        try:
            return await create()
        except Exception as error:
            wait = _next_wait(error, waits)
        await asyncio.sleep(wait)
