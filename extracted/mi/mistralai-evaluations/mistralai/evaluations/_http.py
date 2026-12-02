"""The HTTP classes of both libraries a Mistral client can run on.

mistralai 2.x builds its HTTP clients on ``httpx``, mistralai 3.x on ``httpx2``: a fork with the
same API but its own classes, so an ``httpx2`` error never matches an ``httpx`` exception class.
The SDK supports both, so every type and every error check below covers both libraries.

Neither library is a dependency of the SDK: the installed mistralai brings its own, and errors can
only come from an installed library.
"""

from __future__ import annotations

import contextlib
import importlib
from types import ModuleType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import httpx
    import httpx2

# Lazy aliases: the libraries are only looked up by type checkers.
type AsyncClient = httpx.AsyncClient | httpx2.AsyncClient
type Response = httpx.Response | httpx2.Response


def _installed(*names: str) -> list[ModuleType]:
    libraries = []
    for name in names:
        with contextlib.suppress(ImportError):
            libraries.append(importlib.import_module(name))
    return libraries


_LIBRARIES = _installed("httpx", "httpx2")


def _classes(*names: str) -> tuple[Any, ...]:
    return tuple(getattr(library, name) for name in names for library in _LIBRARIES)


# Timeouts and connection failures, which a request that is safe to re-send retries.
RETRYABLE_ERRORS: tuple[type[Exception], ...] = _classes("TimeoutException", "NetworkError")
# The request failed in transit: it may or may not have reached the server.
TRANSPORT_ERRORS: tuple[type[Exception], ...] = _classes("TransportError")
# Typed as httpx's class, whose API httpx2's shares: mypy rejects a union in an `except` tuple.
HTTP_STATUS_ERRORS: tuple[type[httpx.HTTPStatusError], ...] = _classes("HTTPStatusError")
HTTP_ERRORS: tuple[type[Exception], ...] = _classes("HTTPError")


def new_async_client() -> AsyncClient:
    """A default client, for an API built without the Mistral client's: from httpx when installed,
    else from httpx2."""
    client: AsyncClient = _LIBRARIES[0].AsyncClient()
    return client
