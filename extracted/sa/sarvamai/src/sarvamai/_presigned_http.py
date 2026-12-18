"""httpx clients for presigned storage URLs (hand-written; listed in .fernignore).

Batch job helpers upload inputs to, and download outputs from, presigned storage
URLs. Those requests must not carry the API key or the API base URL, so they do
not go through the SDK's request layer. They should still use the httpx client
passed to ``SarvamAI(httpx_client=...)`` / ``AsyncSarvamAI(httpx_client=...)``
(or the one the SDK built by default), so that its TLS verification, proxies and
transport apply to storage traffic too. That client belongs to the SDK client and
is left open.
"""

import contextlib
import typing

import httpx


def _configured_httpx_client(sdk_client: typing.Any) -> typing.Any:
    # Every resource client holds a raw client, which holds the client wrapper.
    client_wrapper = getattr(getattr(sdk_client, "_raw_client", None), "_client_wrapper", None)
    return getattr(getattr(client_wrapper, "httpx_client", None), "httpx_client", None)


@contextlib.contextmanager
def storage_client(sdk_client: typing.Any) -> typing.Iterator[httpx.Client]:
    """Yield the sync httpx client configured on the SDK, or a fresh one closed on exit."""
    configured = _configured_httpx_client(sdk_client)
    if isinstance(configured, httpx.Client):
        yield configured
        return
    with httpx.Client() as fresh:
        yield fresh


@contextlib.asynccontextmanager
async def async_storage_client(sdk_client: typing.Any) -> typing.AsyncIterator[httpx.AsyncClient]:
    """Yield the async httpx client configured on the SDK, or a fresh one closed on exit."""
    configured = _configured_httpx_client(sdk_client)
    if isinstance(configured, httpx.AsyncClient):
        yield configured
        return
    async with httpx.AsyncClient() as fresh:
        yield fresh
