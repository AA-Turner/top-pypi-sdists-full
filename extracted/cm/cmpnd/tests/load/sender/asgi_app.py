"""A raw ASGI app that runs the program per request, in a thread as a sync DSPy call
should, and flushes in its lifespan shutdown when ``HARNESS_LIFESPAN_FLUSH=1``.

Its batch and scenario labels come from ``HARNESS_BATCH`` and ``HARNESS_SCENARIO``.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Awaitable, Callable
from typing import Any

import cmpnd
from tests.load.sender import program

BATCH = os.environ["HARNESS_BATCH"]
SCENARIO = os.environ["HARNESS_SCENARIO"]
FLUSH = os.environ.get("HARNESS_LIFESPAN_FLUSH") == "1"
sdk = program.client(BATCH, SCENARIO)
triage = program.build()


async def app(
    scope: dict[str, Any],
    receive: Callable[[], Awaitable[dict[str, Any]]],
    send: Callable[[dict[str, Any]], Awaitable[None]],
) -> None:
    if scope["type"] == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                if FLUSH:
                    cmpnd.flush(5.0)
                await send({"type": "lifespan.shutdown.complete"})
                return
    request = scope.get("query_string", b"").decode()
    out = await asyncio.to_thread(sdk.run_program, triage, ticket=f"{SCENARIO} {request}: I was charged twice")
    body = f"{os.getpid()} {out.reply}\n".encode()
    headers = [(b"content-length", str(len(body)).encode())]
    await send({"type": "http.response.start", "status": 200, "headers": headers})
    await send({"type": "http.response.body", "body": body})
