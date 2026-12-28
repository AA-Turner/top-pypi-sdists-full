"""Sync and async HTTP transports over `httpx2`, plus base classes for small REST clients.

Each request opens a fresh `httpx2` client by default so pooled connections are never pinned to a single event loop. Pass `client=` to reuse a persistent client that you manage and close (`aclose` / `close`). Connection errors (`httpx2.ConnectTimeout`, `httpx2.ConnectError`) retry up to `retries` times with exponential backoff (`0.5 * 2**i` seconds); HTTP error statuses are not retried and re-raise `httpx2.HTTPStatusError` with the response body appended to the message.

`request` follows redirects by default, drops explicit `Content-Type` headers on multipart (`files=`) uploads so `httpx2` can attach the boundary, and decodes responses by content type (`application/json` / `*+json` to parsed JSON, `text/*` / `application/x-ndjson` to `str`, empty bodies to `None`, everything else to `bytes`).

```{python}
import httpx2

mock = httpx2.MockTransport(lambda req: httpx2.Response(200, json={"ok": True, "path": req.url.path}))
cli = HttpCli("https://api.example.com", client=httpx2.Client(transport=mock))
assert cli.get("items/1") == {"ok": True, "path": "/items/1"}
```

`AsyncTransport.stream` yields parsed JSON objects from Server-Sent Events streams until `[DONE]` and raises `ProtocolError` on malformed or non-object JSON payloads. `SyncTransport.stream` raises `TypeError` (drive `AsyncTransport.stream` from sync code with `fastcore.aio.iter_sync`).
"""
# - order: 1
# - title: Transports and REST clients

from contextlib import aclosing, contextmanager, nullcontext
from functools import partial
from itertools import count
import asyncio, httpx2, json as jsonlib, time

from fastcore.aio import then
from fastcore.basics import store_attr
from fastcore.meta import delegates
from fastcore.net import norm_uds_url, split_uds_url, http_media_type
from httpx2 import EventSource
import fasttransport.errors  # chkstyle: ignore

__all__ = ['AsyncTransport', 'SyncTransport', 'HttpCli', 'AsyncHttpCli', 'ProtocolError']


def _no_retry(e):
    while e is not None:
        if isinstance(e, (FileNotFoundError, PermissionError)) or any(isinstance(a, (FileNotFoundError, PermissionError)) for a in e.args): return True
        e = e.__cause__
    return False


class AsyncTransport:
    "Loop-agnostic async HTTP transport over `httpx2` with retries, content decoding, and SSE streaming."
    def __init__(
        self, *,
        timeout:float=60.0,         # Request timeout in seconds when creating a fresh client
        client=None,                # Optional persistent `httpx2.AsyncClient` managed by caller
        base_headers:dict=None,     # Default headers merged into every request
        follow_redirects:bool=True, # Follow HTTP redirects when creating a fresh client
        verify:bool=True,           # Verify TLS certificates when creating a fresh client
        retries:int=2,              # Connection-error retry attempts with exponential backoff
    ):
        store_attr('timeout,client,follow_redirects,verify,retries', base_headers=base_headers or {})

    _ccls, _tcls = httpx2.AsyncClient, httpx2.AsyncHTTPTransport

    def _client(self, uds=None):
        if self.client:
            if uds: raise ValueError("UDS URLs cannot be used with a custom `client`")
            return nullcontext(self.client)
        return self._ccls(timeout=self.timeout, follow_redirects=self.follow_redirects, verify=self.verify, transport=self._tcls(uds=uds, verify=self.verify) if uds else None)

    def _request_headers(self, headers=None, *, files=None):
        h = httpx2.Headers(self.base_headers)
        h.update(headers)
        if files is not None: h.pop("content-type", None)
        return h

    @staticmethod
    def decode(resp):
        "Decode an HTTP response by content type to JSON data, text or bytes. Return `None` for an empty body."
        if not resp.content: return None
        ctype = http_media_type(resp)
        if ctype=="application/json" or ctype.endswith("+json"): return resp.json()
        if ctype.startswith("text/") or ctype=="application/x-ndjson": return resp.text
        return resp.content

    def _result(self, resp, raw):
        try: resp.raise_for_status()
        except httpx2.HTTPStatusError as e:
            e.args = (f"{e}\n{resp.text}",)
            raise
        return resp if raw else self.decode(resp)

    async def _send(self, method, url, uds, **kw):
        for i in count():
            try:
                async with self._client(uds) as client: return await client.request(method, url, **kw)
            except (httpx2.ConnectTimeout, httpx2.ConnectError) as e:
                if i >= self.retries or _no_retry(e): raise
                await asyncio.sleep(0.5 * 2**i)

    def _request(
        self,
        method:str,         # HTTP method (e.g. `'GET'`, `'POST'`)
        url:str,            # Target request URL
        *,
        headers:dict=None,  # Per-request headers overriding `base_headers`
        params:dict=None,   # Query string parameters
        json=None,          # JSON-serializable request body
        data=None,          # Form or raw request data
        files=None,         # Multipart files (drops any explicit `Content-Type` header)
        content=None,       # Raw bytes/str request body
        raw:bool=False,     # Return the `httpx2.Response` instead of decoding the body
    ): # Decoded JSON, `str`, `bytes`, `None`, or `httpx2.Response` when `raw=True`
        url, uds = split_uds_url(url)
        resp = self._send(method, url, uds, headers=self._request_headers(headers, files=files),
            params=params, json=json, data=data, files=files, content=content)
        return then(resp, partial(self._result, raw=raw))

    @delegates(_request)
    async def request(self, method:str, url:str, **kwargs):
        "Send an async HTTP request, retrying connection errors, and decode the response body."
        return await self._request(method, url, **kwargs)

    @delegates(_request, but=['raw','content'])
    async def stream(self, method:str, url:str, *, headers:dict=None, **kwargs): # Async iterator yielding parsed `dict` SSE payloads until `[DONE]`
        "Stream Server-Sent Events and yield each non-empty JSON object payload until `[DONE]`."
        url, uds = split_uds_url(url)
        headers = self._request_headers(headers, files=kwargs.get('files'))
        async with self._client(uds) as client, client.stream(method, url, headers=headers, **kwargs) as resp:
            if not resp.is_success:
                await resp.aread()
                self._result(resp, True)
            resp.headers.setdefault('content-type', 'text/event-stream')  # some backends omit it
            async with aclosing(aiter(EventSource(resp, max_event_size=None))) as events:
                async for event in events:
                    if not event.data: continue
                    if event.data == "[DONE]": return
                    try: raw = event.json()
                    except jsonlib.JSONDecodeError as e: raise ProtocolError(f"Invalid SSE JSON: {e}") from e
                    if not isinstance(raw, dict): raise ProtocolError(f"Expected SSE JSON object, got {type(raw).__name__}")
                    yield raw

    async def aclose(self) -> None:
        "Close the persistent `client` if one was supplied."
        if self.client: await self.client.aclose()


class SyncTransport(AsyncTransport):
    "Synchronous twin of `AsyncTransport` over `httpx2.Client` (SSE `stream` raises `TypeError`)."
    _ccls, _tcls = httpx2.Client, httpx2.HTTPTransport

    def _send(self, method, url, uds, **kw):
        for i in count():
            try:
                with self._client(uds) as client: return client.request(method, url, **kw)
            except (httpx2.ConnectTimeout, httpx2.ConnectError) as e:
                if i >= self.retries or _no_retry(e): raise
                time.sleep(0.5 * 2**i)

    @delegates(AsyncTransport.request)
    def request(self, method:str, url:str, **kwargs):
        "Send a synchronous HTTP request, retrying connection errors, and decode the response body."
        return self._request(method, url, **kwargs)

    def stream(self, *args, **kwargs):
        "Raise `TypeError`; SSE streaming requires `AsyncTransport` (or `fastcore.aio.iter_sync`)."
        raise TypeError("SSE streaming needs `AsyncTransport`; drive it from sync code with `fastcore.aio.iter_sync`")

    def close(self) -> None:
        "Close the persistent `client` if one was supplied."
        if self.client: self.client.close()


class HttpCli:
    "Small synchronous REST client over `SyncTransport` with verb attributes `get`, `post`, `put`, `patch`, and `delete`."
    tcls = SyncTransport
    _verbs = ('get', 'post', 'put', 'patch', 'delete')

    @delegates(SyncTransport)
    def __init__(
        self,
        base_url:str,   # Base API URL (trailing `/` is stripped)
        transport=None, # Optional pre-configured transport instance
        **kwargs,       # Forwarded to `tcls` when `transport` is omitted
    ):
        self.base_url = norm_uds_url(base_url).rstrip('/')
        self.transport = transport or self.tcls(**kwargs)

    def url(self, path): return f"{self.base_url}/{str(path).lstrip('/')}" if path else self.base_url
    def _req(self, method, path='', **kw): return self.transport.request(method, self.url(path), **kw)

    def body(
        self,
        method:str,           # HTTP method
        path:str='',          # Path appended to `base_url`
        /,
        params:dict=None,     # Query string parameters
        json:dict=None,       # JSON request body
        useparams_:bool=False,# Merge extra kwargs into `params` instead of `json`
        **kw,                 # Payload fields merged into `params` or `json`
    ): # Decoded response body from `transport.request`
        "Send a request relative to `base_url`, merging extra kwargs into `params` when `useparams_` else `json`."
        if useparams_: params = {**(params or {}), **kw}
        else: json = {**(json or {}), **kw}
        return self._req(method, path, params=params, json=json or None)

    def __getattr__(self, name):
        if name not in self._verbs: raise AttributeError(name)
        return partial(self.body, name.upper(), useparams_=name in ('get', 'delete'))

    def __dir__(self): return [*super().__dir__(), *self._verbs]


@contextmanager
def _api_errors():
    try: yield
    except (httpx2.HTTPStatusError, httpx2.RequestError) as e: raise e.api_error() from e


class AsyncHttpCli(HttpCli):
    "Async twin of `HttpCli` over `AsyncTransport`; verb attributes return awaitables."
    tcls = AsyncTransport

    @delegates(AsyncTransport.stream)
    async def request(self, method:str, path:str='', *, stream:bool=False, **kwargs):
        "Request a path under `base_url`; return a decoded body or an SSE iterator. HTTP failures raise `APIError`."
        url = self.url(path)
        if not stream:
            with _api_errors(): return await self.transport.request(method, url, **kwargs)
        async def events():
            with _api_errors():
                async for event in self.transport.stream(method, url, **kwargs): yield event
        return events()


class ProtocolError(Exception):
    "Raised when an SSE stream payload is not valid JSON or not a JSON object."
