"""Pure-FASM compiled `requests` HTTP/HTTPS client backed by WinInet (Win64)."""

from __future__ import annotations

import json
from urllib.parse import ParseResult, urlencode, urlparse

from _pyfasmc_native import http_request

from . import exceptions as exceptions


def _parse_status_line(raw: str) -> tuple[int, str]:
    nl: int = raw.find("\n")
    if nl < 0:
        return -1, raw
    st_s: str = raw[:nl].strip()
    body: str = raw[nl + 1 :]
    neg: bool = False
    i: int = 0
    if len(st_s) > 0 and st_s[0] == "-":
        neg = True
        i = 1
    val: int = 0
    while i < len(st_s):
        d: int = "0123456789".find(st_s[i])
        if d < 0:
            return -1, body
        val = val * 10 + d
        i += 1
    return (-val if neg else val), body


def _reason_for_status(code: int) -> str:
    if code == 200:
        return "OK"
    if code == 201:
        return "Created"
    if code == 204:
        return "No Content"
    if code == 301:
        return "Moved Permanently"
    if code == 302:
        return "Found"
    if code == 304:
        return "Not Modified"
    if code == 400:
        return "Bad Request"
    if code == 401:
        return "Unauthorized"
    if code == 403:
        return "Forbidden"
    if code == 404:
        return "Not Found"
    if code == 429:
        return "Too Many Requests"
    if code == 500:
        return "Internal Server Error"
    if code == 502:
        return "Bad Gateway"
    if code == 503:
        return "Service Unavailable"
    return "HTTP " + str(code)


def _parse_host_port(netloc: str, scheme: str) -> tuple[str, int]:
    default_port: int = 443 if scheme.lower() == "https" else 80
    cp: int = netloc.find(":")
    if cp < 0:
        return netloc, default_port
    host: str = netloc[:cp]
    pstr: str = netloc[cp + 1 :]
    port: int = 0
    i: int = 0
    while i < len(pstr):
        d: int = "0123456789".find(pstr[i])
        if d < 0:
            return host, default_port
        port = port * 10 + d
        i += 1
    return host, port if port > 0 else default_port


def _format_headers(headers: dict[str, str]) -> str:
    lines: list[str] = []
    for k, v in headers.items():
        lines.append(k + ": " + v)
    if len(lines) == 0:
        return ""
    return "\r\n".join(lines) + "\r\n"


class Response:
    """HTTP response container matching common `requests.Response` attributes."""

    status_code: int
    reason: str
    text: str
    url: str
    headers: dict[str, str]
    ok: bool

    def __init__(self, status_code: int, text: str, url: str) -> None:
        self.status_code = status_code
        self.reason = _reason_for_status(status_code)
        self.text = text
        self.url = url
        self.headers = {}
        self.ok = 200 <= status_code < 400

    @property
    def content(self) -> bytes:
        return self.text.encode("utf-8")

    def json(self) -> json.JsonValue:  # type: ignore[name-defined]
        return json.loads(self.text)

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise OSError("HTTP " + str(self.status_code) + ": " + self.reason)


class Session:
    """Reusable HTTP/HTTPS session with persistent default headers."""

    headers: dict[str, str]

    def __init__(self) -> None:
        self.headers = {"User-Agent": "pyfasmc-requests/1.0"}

    def request(
        self,
        method: str,
        url: str,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        data: str = "",
        timeout: int = 15,
    ) -> Response:
        full_url: str = url
        if params is not None and len(params) > 0:
            qs: str = urlencode(params)
            sep: str = "&" if "?" in full_url else "?"
            full_url = full_url + sep + qs
        pu: ParseResult = urlparse(full_url)
        scheme: str = pu.scheme.lower() if len(pu.scheme) > 0 else "https"
        host, port = _parse_host_port(pu.netloc, scheme)
        if len(host) == 0:
            raise ValueError("Invalid URL host: " + full_url)
        path: str = pu.path if len(pu.path) > 0 else "/"
        if len(pu.query) > 0:
            path = path + "?" + pu.query
        merged: dict[str, str] = {}
        for hk, hv in self.headers.items():
            merged[hk] = hv
        if headers is not None:
            for hk2, hv2 in headers.items():
                merged[hk2] = hv2
        hdr_raw: str = _format_headers(merged)
        timeout_ms: int = timeout * 1000 if timeout > 0 else 15000
        raw: str = http_request(
            scheme, host, port, path, method.upper(), hdr_raw, data, timeout_ms
        )
        code, body = _parse_status_line(raw)
        if code == -2:
            raise OSError("Request timed out")
        if code < 0:
            raise OSError("Network error: " + body)
        return Response(code, body, full_url)

    def get(
        self,
        url: str,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = 15,
    ) -> Response:
        return self.request("GET", url, params, headers, "", timeout)

    def post(
        self,
        url: str,
        data: str = "",
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = 15,
    ) -> Response:
        return self.request("POST", url, params, headers, data, timeout)

    def put(
        self,
        url: str,
        data: str = "",
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = 15,
    ) -> Response:
        return self.request("PUT", url, params, headers, data, timeout)

    def delete(
        self,
        url: str,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int = 15,
    ) -> Response:
        return self.request("DELETE", url, params, headers, "", timeout)

    def close(self) -> None:
        return


def request(
    method: str,
    url: str,
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    data: str = "",
    timeout: int = 15,
) -> Response:
    sess: Session = Session()
    return sess.request(method, url, params, headers, data, timeout)


def get(
    url: str,
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 15,
) -> Response:
    sess: Session = Session()
    return sess.get(url, params, headers, timeout)


def post(
    url: str,
    data: str = "",
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 15,
) -> Response:
    sess: Session = Session()
    return sess.post(url, data, params, headers, timeout)


def put(
    url: str,
    data: str = "",
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 15,
) -> Response:
    sess: Session = Session()
    return sess.put(url, data, params, headers, timeout)


def delete(
    url: str,
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 15,
) -> Response:
    sess: Session = Session()
    return sess.delete(url, params, headers, timeout)
