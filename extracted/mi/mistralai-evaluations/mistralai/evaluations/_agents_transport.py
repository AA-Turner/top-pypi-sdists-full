"""The transport the evaluation lends to the Agents API client.

The Agents SDK runs on ``httpx`` and declares it, so this module is only imported to reach it.
"""

import ssl
import weakref
from typing import Any

import httpx

# Headers httpx2 sets on every client, which httpx sets its own way: httpx2 may accept an encoding (zstd)
# that httpx can't decode.
_HTTPX2_DEFAULT_HEADERS = frozenset({"accept", "accept-encoding", "connection"})

# The httpx client lent to the Agents SDK in place of each httpx2 client, built once per client.
_HTTPX_TWINS: weakref.WeakKeyDictionary[Any, httpx.AsyncClient] = weakref.WeakKeyDictionary()


class _Borrowed(httpx.AsyncBaseTransport):
    """The evaluation client's transport, lent to the Agents API client: closing that client must not
    close the transport the evaluation keeps using."""

    def __init__(self, transport: httpx.AsyncBaseTransport) -> None:
        self._transport = transport

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return await self._transport.handle_async_request(request)

    async def aclose(self) -> None:
        return None


def borrowed_transport(http_client: Any, url: str) -> _Borrowed | None:
    """The transport ``http_client`` uses for ``url``: its proxy for that URL when it has one (proxies are
    mounted per URL pattern, not on the default transport), with its TLS settings."""
    if not isinstance(http_client, httpx.AsyncClient):
        # No client, or the httpx2 one of mistralai 3: the Agents API client runs on httpx and
        # can't use an httpx2 transport, so it falls back to its own.
        return None
    return _Borrowed(http_client._transport_for_url(httpx.URL(url)))


def agents_http_client(http_client: Any) -> httpx.AsyncClient:
    """``http_client`` as the ``httpx`` client the Agents SDK takes.

    The httpx2 client of mistralai 3 is not one: the Agents SDK gets an httpx client with its request hooks
    (they set the credentials of each request and only touch its headers), the headers set on it and its timeout. Its
    transports are httpx2's, which httpx can't use: that client keeps its TLS settings (an SSL context, so
    its CA bundle and client certificate) and reads its proxy from the environment when the client does (trust_env).
    """
    if isinstance(http_client, httpx.AsyncClient):
        return http_client
    twin = _HTTPX_TWINS.get(http_client)
    if twin is None:
        timeout = http_client.timeout
        twin = httpx.AsyncClient(
            headers=[(name, value) for name, value in http_client.headers.multi_items() if _set_by_caller(name, value)],
            timeout=httpx.Timeout(connect=timeout.connect, read=timeout.read, write=timeout.write, pool=timeout.pool),
            follow_redirects=http_client.follow_redirects,
            event_hooks={"request": list(http_client.event_hooks["request"])},
            # The CA bundle and client certificate (mTLS) the client was given, when it holds them as an
            # SSL context. A proxy or CA set in the environment applies when the client reads it (trust_env).
            verify=_ssl_context(http_client) or True,
            trust_env=http_client.trust_env,
        )
        _HTTPX_TWINS[http_client] = twin
    return twin


def _set_by_caller(name: str, value: str) -> bool:
    if name.lower() == "user-agent":
        return not value.startswith("python-httpx2/")
    return name.lower() not in _HTTPX2_DEFAULT_HEADERS


def _ssl_context(http_client: Any) -> ssl.SSLContext | None:
    """The SSL context of the client's default transport, when it has one (not a custom transport)."""
    context = getattr(getattr(getattr(http_client, "_transport", None), "_pool", None), "_ssl_context", None)
    return context if isinstance(context, ssl.SSLContext) else None
