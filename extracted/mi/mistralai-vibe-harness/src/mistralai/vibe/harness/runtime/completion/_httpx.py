"""The HTTP client libraries, under one name each for every completion module.

mistralai 3.x builds its client on httpx2, a fork of httpx with the same API. httpx2 is
optional: without it, `httpx2` points at httpx, so a check on both libraries' classes
repeats httpx's. `client_http` is the library the installed mistralai sends with: httpx
on 2.x, httpx2 on 3.x.
"""

from typing import TYPE_CHECKING

from mistralai.client import httpclient as _sdk_httpclient

if TYPE_CHECKING:
    import httpx2
else:
    try:
        import httpx2
    except ImportError:
        import httpx as httpx2

client_http = _sdk_httpclient.httpx  # pyright: ignore[reportPrivateImportUsage]

__all__ = ["client_http", "httpx2"]
