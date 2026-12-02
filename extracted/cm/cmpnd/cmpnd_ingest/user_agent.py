"""The ``User-Agent`` every client the SDK builds sends, so the server can count releases.

The value names the installed ``cmpnd`` release first, then the runtime it runs on:

    cmpnd/0.85.2 python/3.12.13 httpx/0.28.1 dspy/3.4.1

A library that is not installed is left out. A release that cannot be read becomes
``unknown`` rather than failing a request.
"""

from __future__ import annotations

import functools
import importlib.metadata
import platform

# Runtime libraries whose version shapes what a client sends.
_LIBRARIES = ("httpx", "dspy")


def _version(distribution: str) -> str | None:
    """The installed version, or None when it is not installed or cannot be read.

    Any failure to read metadata counts as absent, because a broken install's
    metadata must not stop a client from being built.
    """
    try:
        return importlib.metadata.version(distribution)
    except Exception:
        return None


@functools.cache
def user_agent() -> str:
    """The ``User-Agent`` header value for this process."""
    products = [f"cmpnd/{_version('cmpnd') or 'unknown'}", f"python/{platform.python_version()}"]
    products += [f"{name}/{version}" for name in _LIBRARIES if (version := _version(name)) is not None]
    return " ".join(products)


def headers() -> dict[str, str]:
    """The headers that identify this client, to merge into a client's own."""
    return {"User-Agent": user_agent()}
