"""Pure-FASM compiled `urllib.request` module backed by `requests` (WinInet on Win64)."""

from __future__ import annotations

from pathlib import Path

import requests


class Request:
    """HTTP request descriptor matching common `urllib.request.Request` API."""

    full_url: str
    headers: dict[str, str]
    data: str
    method: str

    def __init__(
        self,
        url: str,
        data: str = "",
        headers: dict[str, str] | None = None,
        method: str = "GET",
    ) -> None:
        self.full_url = url
        self.data = data
        self.headers = {}
        if headers is not None:
            for k, v in headers.items():
                self.headers[k] = v
        if len(method) > 0:
            self.method = method
        elif len(data) > 0:
            self.method = "POST"
        else:
            self.method = "GET"

    def get_full_url(self) -> str:
        return self.full_url

    def get_method(self) -> str:
        return self.method

    def add_header(self, key: str, val: str) -> None:
        self.headers[key] = val


class URLResponse:
    """Context-managed HTTP response wrapper returned by `urllib.request.urlopen`."""

    status: int
    url: str
    _body: bytes
    _pos: int
    _closed: bool

    def __init__(self, status: int, body: bytes, url: str) -> None:
        self.status = status
        self._body = body
        self._pos = 0
        self.url = url
        self._closed = False

    def read(self, size: int = -1) -> bytes:
        n: int = len(self._body)
        if self._pos >= n:
            return b""
        if size < 0 or self._pos + size >= n:
            rest: bytes = self._body[self._pos :]
            self._pos = n
            return rest
        chunk: bytes = self._body[self._pos : self._pos + size]
        self._pos = self._pos + size
        return chunk

    def getcode(self) -> int:
        return self.status

    def geturl(self) -> str:
        return self.url

    def close(self) -> None:
        self._closed = True

    def __enter__(self) -> URLResponse:
        return self

    def __exit__(self) -> None:
        self.close()


def urlopen(req: Request, timeout: int = 15) -> URLResponse:
    """Send an HTTP/HTTPS request via pure-FASM `requests` backend."""
    resp = requests.request(
        req.method, req.full_url, None, req.headers, req.data, timeout
    )
    body_b: bytes = resp.text.encode("utf-8")
    return URLResponse(resp.status_code, body_b, resp.url)


def urlopen_url(url: str, timeout: int = 15) -> URLResponse:
    """Convenience helper to open a URL string directly."""
    return urlopen(Request(url), timeout)


def urlretrieve(url: str, filename: str) -> tuple[str, dict[str, str]]:
    """Download `url` to local file `filename` via pure-FASM `urlopen`."""
    resp: URLResponse = urlopen_url(url)
    Path(filename).write_bytes(resp.read())
    empty_hdrs: dict[str, str] = {}
    return filename, empty_hdrs


class ProxyHandler:
    """Proxy configuration holder matching common `urllib.request.ProxyHandler` API."""

    proxies: dict[str, str]

    def __init__(self, proxies: dict[str, str] | None = None) -> None:
        self.proxies = {}
        if proxies is not None:
            for k, v in proxies.items():
                self.proxies[k] = v


class HTTPSHandler:
    """TLS handler placeholder matching common `urllib.request.HTTPSHandler` API."""

    _context: str

    def __init__(self, context: str = "") -> None:
        self._context = context


class OpenerDirector:
    """Minimal opener wrapper delegating `open()` to pure-FASM `urlopen`."""

    _proxy: ProxyHandler | None
    _https: HTTPSHandler | None

    def __init__(
        self, proxy: ProxyHandler | None = None, https: HTTPSHandler | None = None
    ) -> None:
        self._proxy = proxy
        self._https = https

    def open(self, req: Request, timeout: int = 15) -> URLResponse:
        return urlopen(req, timeout)


def build_opener(
    handler: ProxyHandler | None = None, https: HTTPSHandler | None = None
) -> OpenerDirector:
    """Return an `OpenerDirector` backed by pure-FASM `urlopen`."""
    return OpenerDirector(handler, https)
