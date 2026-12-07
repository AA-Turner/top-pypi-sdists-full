"""The optional httpx2 client library, under one name for every completion module.

mistralai 3.x builds its client on httpx2, a fork of httpx with the same API. httpx2 is
optional: without it, `httpx2` points at httpx, so a check on both libraries' classes
repeats httpx's.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx2
else:
    try:
        import httpx2
    except ImportError:
        import httpx as httpx2

__all__ = ["httpx2"]
