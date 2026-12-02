"""Boot-time reconnect of saved integrations, with a time limit per service.

Startup reconnects every integration that has saved credentials, in
parallel. Each connect is a network call to someone else's server. Before
2026-11-23 the lifespan awaited all of them with no limit, so one mail
server that accepted the TCP connection and then never answered kept the
worker in startup for hours: its port never opened and no queued job ran.

``reconnect_all`` gives each connect its own deadline. A connect that
misses it is cancelled and reported as ``TimeoutError``, and startup goes
on. Reconnecting is best-effort; the user can reconnect from Settings.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping

# A structural safety net (Rule 12 allows these in code): long enough for a
# slow IMAP login, short enough that a stalled server costs one minute of
# startup instead of the whole day.
BOOT_RECONNECT_TIMEOUT_SECONDS = 60.0


async def reconnect_all(
    connects: Mapping[str, Callable[[], Awaitable[None]]],
    *,
    timeout_seconds: float = BOOT_RECONNECT_TIMEOUT_SECONDS,
) -> dict[str, BaseException | None]:
    """Run every connect in parallel, each bounded by ``timeout_seconds``.

    Returns ``{service: None}`` for a connect that finished, the exception
    it raised, or a ``TimeoutError`` naming the limit when it ran out of
    time. Never raises for a single service's failure.
    """

    async def _one(name: str, connect: Callable[[], Awaitable[None]]) -> None:
        try:
            await asyncio.wait_for(connect(), timeout=timeout_seconds)
        except TimeoutError as exc:
            raise TimeoutError(
                f"{name}: no answer within {timeout_seconds:g} s; startup went on without it"
            ) from exc

    names = list(connects)
    results = await asyncio.gather(
        *(_one(name, connects[name]) for name in names),
        return_exceptions=True,
    )
    return {
        name: (outcome if isinstance(outcome, BaseException) else None)
        for name, outcome in zip(names, results, strict=True)
    }
