"""Calls made with flyte's sign-in run on flyte's own event loop.

flyte's remote calls (``Artifact.get.aio``, ``Run.wait.aio``, ...) are
``syncify``-ed: whichever loop awaits them, they run on flyte's background
loop. Its sign-in is built for that one loop: the authenticator that the
interceptors of ``session_config.connect_kwargs()`` share holds an
``asyncio.Lock`` around a credential refresh. A Connect client built from
those arguments and awaited on the caller's loop puts the same lock on a
second loop, and a refresh that two loops wait for fails with
``... is bound to a different event loop``.

So a client that carries flyte's interceptors is called on flyte's loop, and
its caller may be on any loop, or none: a remote object (``Sandbox``,
``Queue``, ...) writes its calls as ``@syncify`` methods, and awaits the
client inside them with :func:`call` (or :func:`stream`).

A sandbox session's own API, reached through the data proxy, does not carry
flyte's interceptors (``flyteplugins.union.sandbox._signin``): it is called on
its caller's loop, and only a refresh of its credentials goes to flyte's.
"""

from __future__ import annotations

import asyncio
from typing import AsyncIterator, Awaitable, TypeVar

from connectrpc.code import Code
from connectrpc.errors import ConnectError

T = TypeVar("T")


def cancelled(e: BaseException) -> bool:
    """Whether ``e`` is a call's own cancellation, which Connect reports as an
    error (``CANCELED``, caused by the ``CancelledError``)."""
    return isinstance(e, ConnectError) and e.code == Code.CANCELED and isinstance(e.__cause__, asyncio.CancelledError)


async def call(awaitable: Awaitable[T]) -> T:
    """``await awaitable``, a cancelled call ending cancelled. On flyte's loop
    the caller that stopped waiting is not there to take Connect's error for
    it, which would be logged as an exception nobody retrieved."""
    try:
        return await awaitable
    except ConnectError as e:
        if cancelled(e):
            raise asyncio.CancelledError from e
        raise


async def stream(items: AsyncIterator[T]) -> AsyncIterator[T]:
    """``items``, as :func:`call` is for one answer."""
    try:
        async for item in items:
            yield item
    except ConnectError as e:
        if cancelled(e):
            raise asyncio.CancelledError from e
        raise
