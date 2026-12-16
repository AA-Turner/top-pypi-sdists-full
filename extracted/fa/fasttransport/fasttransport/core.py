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

from contextlib import nullcontext
from functools import partial
import asyncio, httpx2, json as jsonlib, time

from fastcore.basics import store_attr
from fastcore.meta import delegates
from fastcore.net import norm_uds_url, split_uds_url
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

    def _headers(self, headers=None): return {**self.base_headers, **(headers or {})}

    def _request_headers(self, headers=None, *, files=None):
        h = self._headers(headers)
        if files is not None:
            for k in list(h):
                if k.lower() == "content-type": h.pop(k, None)
        return h

    @staticmethod
    def _decode(resp):
        if not resp.content: return None
        ctype = (resp.headers.get("content-type") or "").lower()
        if "application/json" in ctype or ctype.endswith("+json"): return resp.json()
        if ctype.startswith("text/") or "application/x-ndjson" in ctype: return resp.text
        return resp.content

    def _result(self, resp, raw):
        try: resp.raise_for_status()
        except httpx2.HTTPStatusError as e:
            e.args = (f"{e}\n{resp.text}",)
            raise
        return resp if raw else self._decode(resp)

    async def _send(self, method, url, **kw):
        url, uds = split_uds_url(url)
        async with self._client(uds) as client: return await client.request(method, url, **kw)

    async def _attempt(self, method, url, **kw):
        for i in range(self.retries):
            try: return await self._send(method, url, **kw)
            except (httpx2.ConnectTimeout, httpx2.ConnectError) as e:
                if _no_retry(e): raise
                await asyncio.sleep(0.5 * 2**i)
        return await self._send(method, url, **kw)

    async def request(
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
        "Send an async HTTP request, retrying connection errors, and decode the response body."
        resp = await self._attempt(method, url, headers=self._request_headers(headers, files=files),
            params=params, json=json, data=data, files=files, content=content)
        return self._result(resp, raw)

    async def stream(
        self,
        method:str,        # HTTP method (usually `'POST'` or `'GET'`)
        url:str,           # Target SSE endpoint URL
        *,
        headers:dict=None, # Per-request headers overriding `base_headers`
        params:dict=None,  # Query string parameters
        json=None,         # JSON-serializable request body
        data=None,         # Form or raw request data
        files=None,        # Multipart files
    ): # Async iterator yielding parsed `dict` SSE payloads until `[DONE]`
        "Stream Server-Sent Events and yield each non-empty JSON object payload until `[DONE]`."
        url, uds = split_uds_url(url)
        async with self._client(uds) as client:
            async with client.stream(method, url, headers=self._request_headers(headers, files=files),
                params=params, json=json, data=data, files=files) as resp:
                try: resp.raise_for_status()
                except httpx2.HTTPStatusError as e:
                    try: await resp.aread()
                    except Exception: pass
                    e.args = (f"{e}\n{resp.text}",)
                    raise
                if 'content-type' not in resp.headers: resp.headers['content-type'] = 'text/event-stream'  # some backends omit it
                events = aiter(EventSource(resp, max_event_size=None))
                try:
                    async for event in events:
                        if not event.data: continue
                        if event.data == "[DONE]": return
                        try: raw = jsonlib.loads(event.data)
                        except jsonlib.JSONDecodeError as e: raise ProtocolError(f"Invalid SSE JSON: {e}") from e
                        if isinstance(raw, dict): yield raw
                        else: raise ProtocolError(f"Expected SSE JSON object, got {type(raw).__name__}")
                finally: await events.aclose()

    async def aclose(self) -> None:
        "Close the persistent `client` if one was supplied."
        if self.client: await self.client.aclose()


class SyncTransport(AsyncTransport):
    "Synchronous twin of `AsyncTransport` over `httpx2.Client` (SSE `stream` raises `TypeError`)."
    _ccls, _tcls = httpx2.Client, httpx2.HTTPTransport

    def _send(self, method, url, **kw):
        url, uds = split_uds_url(url)
        with self._client(uds) as client: return client.request(method, url, **kw)

    def _attempt(self, method, url, **kw):
        for i in range(self.retries):
            try: return self._send(method, url, **kw)
            except (httpx2.ConnectTimeout, httpx2.ConnectError) as e:
                if _no_retry(e): raise
                time.sleep(0.5 * 2**i)
        return self._send(method, url, **kw)

    def request(
        self,
        method:str,         # HTTP method (e.g. `'GET'`, `'POST'`)
        url:str,            # Target request URL
        *,
        headers:dict=None,  # Per-request headers overriding `base_headers`
        params:dict=None,   # Query string parameters
        json=None,          # JSON-serializable request body
        data=None,          # Form or raw request data
        files=None,         # Multipart files
        content=None,       # Raw bytes/str request body
        raw:bool=False,     # Return the `httpx2.Response` instead of decoding the body
    ): # Decoded JSON, `str`, `bytes`, `None`, or `httpx2.Response` when `raw=True`
        "Send a synchronous HTTP request, retrying connection errors, and decode the response body."
        resp = self._attempt(method, url, headers=self._request_headers(headers, files=files),
            params=params, json=json, data=data, files=files, content=content)
        return self._result(resp, raw)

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

    def _url(self, path): return f"{self.base_url}/{str(path).lstrip('/')}" if path else self.base_url
    def _req(self, method, path='', **kw): return self.transport.request(method, self._url(path), **kw)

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


class AsyncHttpCli(HttpCli):
    "Async twin of `HttpCli` over `AsyncTransport`; verb attributes return awaitables."
    tcls = AsyncTransport
    async def _req(self, method, path='', **kw): return await self.transport.request(method, self._url(path), **kw)


class ProtocolError(Exception):
    "Raised when an SSE stream payload is not valid JSON or not a JSON object."
