"""Pure-FASM compiled `fastapi` HTTP/1.1 REST framework over Winsock2 / POSIX TCP syscalls."""

from __future__ import annotations

import json

from _pyfasmc_native import bytes_from_list, tcp_accept, tcp_close, tcp_listen, tcp_recv, tcp_send

from . import status as status
from .responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response


def Depends(dependency: str = "") -> str:
    """Marker for compiler-recognized `Depends(...)` route parameters."""
    return dependency


_DEP_ERR: list[str] = ["0", ""]


def _set_dep_error(code: int, detail: str) -> None:
    _DEP_ERR[0] = str(code)
    _DEP_ERR[1] = detail


def _clear_dep_error() -> None:
    _DEP_ERR[0] = "0"
    _DEP_ERR[1] = ""


def _has_dep_error() -> bool:
    return _DEP_ERR[0] != "0"


def _dep_error_response() -> JSONResponse:
    return JSONResponse(
        '{"detail": ' + _json_escape(_DEP_ERR[1]) + "}",
        _parse_int_str(_DEP_ERR[0], 401),
    )

_HEX: str = "0123456789abcdefABCDEF"


def _hex_val(ch: str) -> int:
    idx: int = _HEX.find(ch)
    if idx < 0:
        return -1
    if idx >= 16:
        return idx - 6
    return idx


def _hex_byte(b: int) -> int:
    if 48 <= b <= 57:
        return b - 48
    if 65 <= b <= 70:
        return b - 55
    if 97 <= b <= 102:
        return b - 87
    return -1


def _url_decode(raw: str) -> str:
    data: bytes = raw.encode("utf-8")
    n: int = len(data)
    buf: list[int] = []
    i: int = 0
    while i < n:
        b: int = data[i]
        if b == 43:  # '+'
            buf.append(32)
            i += 1
        elif b == 37 and i + 2 < n:  # '%'
            hi: int = _hex_byte(data[i + 1])
            lo: int = _hex_byte(data[i + 2])
            if hi >= 0 and lo >= 0:
                buf.append((hi << 4) | lo)
                i += 3
            else:
                buf.append(b)
                i += 1
        else:
            buf.append(b)
            i += 1
    return bytes_from_list(buf).decode("utf-8", "replace")


def _status_reason(code: int) -> str:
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
    if code == 307:
        return "Temporary Redirect"
    if code == 400:
        return "Bad Request"
    if code == 401:
        return "Unauthorized"
    if code == 403:
        return "Forbidden"
    if code == 404:
        return "Not Found"
    if code == 405:
        return "Method Not Allowed"
    if code == 422:
        return "Unprocessable Entity"
    if code == 500:
        return "Internal Server Error"
    return "OK"


def _parse_query(qs: str) -> dict[str, str]:
    out: dict[str, str] = {}
    if len(qs) == 0:
        return out
    parts: list[str] = qs.split("&")
    for p in parts:
        if len(p) == 0:
            continue
        eq: int = p.find("=")
        if eq >= 0:
            out[_url_decode(p[:eq])] = _url_decode(p[eq + 1 :])
        else:
            out[_url_decode(p)] = ""
    return out


def _parse_int_str(raw: str, default: int = 0) -> int:
    s: str = raw.strip()
    if len(s) == 0:
        return default
    neg: bool = False
    i: int = 0
    if s[0] == "-":
        neg = True
        i = 1
    val: int = 0
    while i < len(s):
        ch: str = s[i]
        d: int = "0123456789".find(ch)
        if d < 0:
            return default
        val = val * 10 + d
        i += 1
    return -val if neg else val


def _json_escape(s: str) -> str:
    return json.dumps_str(s)  # type: ignore[attr-defined,no-any-return]


def _match_route(pattern: str, path: str, params_out: dict[str, str]) -> bool:
    if pattern == path:
        return True
    p_segs: list[str] = pattern.split("/")
    a_segs: list[str] = path.split("/")
    if len(p_segs) != len(a_segs):
        return False
    i: int = 0
    while i < len(p_segs):
        ps: str = p_segs[i]
        asg: str = a_segs[i]
        if len(ps) >= 2 and ps[0] == "{" and ps[len(ps) - 1] == "}":
            pname: str = ps[1 : len(ps) - 1]
            params_out[pname] = _url_decode(asg)
        elif ps != asg:
            return False
        i += 1
    return True


def _format_http_response(resp: Response) -> str:
    head: str = (
        "HTTP/1.1 "
        + str(resp.status_code)
        + " "
        + _status_reason(resp.status_code)
        + "\r\nContent-Type: "
        + resp.media_type
        + "\r\nContent-Length: "
        + str(len(resp.content.encode("utf-8")))
        + "\r\nConnection: close\r\nAccess-Control-Allow-Origin: *\r\n"
    )
    if len(resp.location) > 0:
        head = head + "Location: " + resp.location + "\r\n"
    for hk, hv in resp.headers.items():
        head = head + hk + ": " + hv + "\r\n"
    for ck in resp.set_cookies:
        head = head + "Set-Cookie: " + ck + "\r\n"
    return head + "\r\n" + resp.content


class HTTPException:
    """Raised or returned to emit a specific HTTP status code + JSON detail body."""

    status_code: int
    detail: str

    def __init__(self, status_code: int = 400, detail: str = "Error") -> None:
        self.status_code = status_code
        self.detail = detail

    def to_response(self) -> JSONResponse:
        return JSONResponse('{"detail": ' + _json_escape(self.detail) + "}", self.status_code)


class _CIHeaders:
    """Case-insensitive HTTP header mapping matching Starlette/FastAPI `Request.headers`."""

    _data: dict[str, str]

    def __init__(self, raw: dict[str, str]) -> None:
        self._data = {}
        for k, v in raw.items():
            self._data[k.lower()] = v

    def get(self, key: str, default: str = "") -> str:
        return self._data.get(key.lower(), default)

    def __getitem__(self, key: str) -> str:
        return self._data[key.lower()]

    def __contains__(self, key: str) -> bool:
        return key.lower() in self._data

    def items(self) -> list[tuple[str, str]]:
        return list(self._data.items())


class Request:
    method: str
    path: str
    raw_path: str
    query_string: str
    query_params: dict[str, str]
    headers: _CIHeaders
    cookies: dict[str, str]
    path_params: dict[str, str]
    body: str

    def __init__(
        self,
        method: str,
        raw_path: str,
        headers: dict[str, str],
        body: str,
    ) -> None:
        self.method = method.upper()
        self.raw_path = raw_path
        qpos: int = raw_path.find("?")
        if qpos >= 0:
            self.path = raw_path[:qpos]
            self.query_string = raw_path[qpos + 1 :]
        else:
            self.path = raw_path
            self.query_string = ""
        self.query_params = _parse_query(self.query_string)
        self.headers = _CIHeaders(headers)
        self.cookies = {}
        ck_hdr: str = self.headers.get("cookie", "")
        if len(ck_hdr) > 0:
            for pair in ck_hdr.split(";"):
                eq_c: int = pair.find("=")
                if eq_c > 0:
                    ck_k: str = pair[:eq_c].strip()
                    ck_v: str = pair[eq_c + 1 :].strip()
                    if len(ck_k) > 0:
                        self.cookies[ck_k] = ck_v
        self.path_params = {}
        self.body = body

    def json(self) -> json.JsonValue:  # type: ignore[name-defined]
        return json.loads(self.body)

    def path_str(self, key: str, default: str = "") -> str:
        return self.path_params.get(key, default)

    def path_int(self, key: str, default: int = 0) -> int:
        return _parse_int_str(self.path_params.get(key, ""), default)

    def query_str(self, key: str, default: str = "") -> str:
        return self.query_params.get(key, default)

    def query_int(self, key: str, default: int = 0) -> int:
        return _parse_int_str(self.query_params.get(key, ""), default)


def parse_http_request(raw: str) -> Request:
    sep: int = raw.find("\r\n\r\n")
    hdr_sep_len: int = 4
    if sep < 0:
        sep = raw.find("\n\n")
        hdr_sep_len = 2
    if sep >= 0:
        head: str = raw[:sep]
        body: str = raw[sep + hdr_sep_len :]
    else:
        head = raw
        body = ""
    lines: list[str] = head.replace("\r\n", "\n").split("\n")
    method: str = "GET"
    target: str = "/"
    if len(lines) > 0:
        req_parts: list[str] = lines[0].split(" ")
        if len(req_parts) >= 2:
            method = req_parts[0].strip().upper()
            target = req_parts[1].strip()
    headers: dict[str, str] = {}
    i: int = 1
    while i < len(lines):
        ln: str = lines[i]
        cpos: int = ln.find(":")
        if cpos > 0:
            hk: str = ln[:cpos].strip().lower()
            hv: str = ln[cpos + 1 :].strip()
            headers[hk] = hv
        i += 1
    return Request(method, target, headers, body)


class _RouteEntry:
    method: str
    pattern: str
    handler_id: int

    def __init__(self, method: str, pattern: str, handler_id: int) -> None:
        self.method = method.upper()
        self.pattern = pattern
        self.handler_id = handler_id


class FastAPI:
    """Pure-FASM HTTP/1.1 REST application with routing, OpenAPI JSON, and Swagger HTML."""

    title: str
    version: str
    description: str
    routes: list[_RouteEntry]
    last_error_code: int
    last_error_detail: str

    def __init__(
        self,
        title: str = "FastAPI",
        version: str = "0.1.0",
        description: str = "",
    ) -> None:
        self.title = title
        self.version = version
        self.description = description
        self.routes = []
        self.last_error_code = 0
        self.last_error_detail = ""

    def add_route(self, method: str, path: str, handler_id: int) -> None:
        self.routes.append(_RouteEntry(method, path, handler_id))

    def add_middleware(self, mw: int = 0) -> None:
        _m: int = mw
        return

    def _dispatch_route(self, handler_id: int, req: Request) -> Response:
        _h: int = handler_id
        _r: Request = req
        return JSONResponse('{"detail": "Not Found"}', 404)

    def _build_openapi_json(self) -> str:
        paths_parts: list[str] = []
        for rt in self.routes:
            m_low: str = rt.method.lower()
            entry: str = (
                _json_escape(rt.pattern)
                + ': {'
                + _json_escape(m_low)
                + ': {"responses": {"200": {"description": "Successful Response"}}}}'
            )
            paths_parts.append(entry)
        return (
            '{"openapi": "3.1.0", "info": {"title": '
            + _json_escape(self.title)
            + ', "version": '
            + _json_escape(self.version)
            + ', "description": '
            + _json_escape(self.description)
            + '}, "paths": {'
            + ", ".join(paths_parts)
            + "}}"
        )

    def _build_docs_html(self) -> str:
        rows: list[str] = []
        for rt in self.routes:
            rows.append(
                "<li><b>" + rt.method + "</b> <code>" + rt.pattern + "</code></li>"
            )
        return (
            "<!doctype html><html><head><meta charset='utf-8'><title>"
            + self.title
            + " - Docs</title></head><body><h1>"
            + self.title
            + " v"
            + self.version
            + "</h1><p>"
            + self.description
            + "</p><ul>"
            + "".join(rows)
            + "</ul><p><a href='/openapi.json'>/openapi.json</a></p></body></html>"
        )

    def handle_request_obj(self, req: Request) -> Response:
        if req.method == "OPTIONS":
            return PlainTextResponse("", 204)
        if req.method == "GET" and req.path == "/openapi.json":
            return JSONResponse(self._build_openapi_json(), 200)
        if req.method == "GET" and req.path == "/docs":
            return HTMLResponse(self._build_docs_html(), 200)
        path_matched: bool = False
        for rt in self.routes:
            cand_params: dict[str, str] = {}
            if _match_route(rt.pattern, req.path, cand_params):
                path_matched = True
                if rt.method == req.method:
                    req.path_params = cand_params
                    self.last_error_code = 0
                    self.last_error_detail = ""
                    return self._dispatch_route(rt.handler_id, req)
        if path_matched:
            return JSONResponse('{"detail": "Method Not Allowed"}', 405)
        return JSONResponse('{"detail": "Not Found"}', 404)

    def handle_raw(self, raw_http: str) -> str:
        req: Request = parse_http_request(raw_http)
        resp: Response = self.handle_request_obj(req)
        return _format_http_response(resp)

    def serve(self, host: str = "127.0.0.1", port: int = 8000, max_requests: int = 0) -> None:
        srv_fd: int = tcp_listen(host, port)
        if srv_fd < 0:
            raise OSError("Failed to bind TCP socket")
        served: int = 0
        while True:
            if max_requests > 0 and served >= max_requests:
                break
            cli_fd: int = tcp_accept(srv_fd)
            if cli_fd < 0:
                continue
            raw: str = tcp_recv(cli_fd, 65536)
            if len(raw) > 0:
                # If Content-Length promises more body bytes, read them once.
                req: Request = parse_http_request(raw)
                cl_s: str = req.headers.get("content-length", "0")
                cl_n: int = _parse_int_str(cl_s, 0)
                if cl_n > len(req.body):
                    more: str = tcp_recv(cli_fd, cl_n - len(req.body) + 16)
                    raw = raw + more
                    req = parse_http_request(raw)
                resp: Response = self.handle_request_obj(req)
                http_out: str = _format_http_response(resp)
                tcp_send(cli_fd, http_out)
                served += 1
            tcp_close(cli_fd)
        tcp_close(srv_fd)


class TestResponse:
    status_code: int
    text: str
    media_type: str
    location: str

    def __init__(self, resp: Response) -> None:
        self.status_code = resp.status_code
        self.text = resp.content
        self.media_type = resp.media_type
        self.location = resp.location

    def json(self) -> json.JsonValue:  # type: ignore[name-defined]
        return json.loads(self.text)


class TestClient:
    """In-process FastAPI test client compiled directly into pure FASM."""

    app: FastAPI

    def __init__(self, app: FastAPI) -> None:
        self.app = app

    def request(self, method: str, path: str, body: str = "") -> TestResponse:
        hdrs: dict[str, str] = {"content-type": "application/json"} if len(body) > 0 else {}
        req: Request = Request(method, path, hdrs, body)
        return TestResponse(self.app.handle_request_obj(req))

    def get(self, path: str) -> TestResponse:
        return self.request("GET", path, "")

    def post(self, path: str, body: str = "") -> TestResponse:
        return self.request("POST", path, body)

    def put(self, path: str, body: str = "") -> TestResponse:
        return self.request("PUT", path, body)

    def delete(self, path: str) -> TestResponse:
        return self.request("DELETE", path, "")


def _unused_exports_anchor() -> tuple[int, int, int, int]:
    _a: JSONResponse = JSONResponse("{}")
    _b: PlainTextResponse = PlainTextResponse("")
    _c: HTMLResponse = HTMLResponse("")
    _d: RedirectResponse = RedirectResponse("/")
    return _a.status_code, _b.status_code, _c.status_code, _d.status_code
