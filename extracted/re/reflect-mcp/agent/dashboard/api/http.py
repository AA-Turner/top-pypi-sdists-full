# @scry.entry
# id: code.dashboard-api-http~6fbae1d5
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:react-migration", "react-migration", "topic:etag", "etag",
#        "topic:auth", "auth", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Shared plumbing for the dashboard's /api/v1 routes (React migration
#   unit M1, design sections 5.1 to 5.4): the error shape
#   {"error": {"code", "message"}} and ApiError, the exception handlers
#   that apply it only under /api/v1, require_user (401 without a valid
#   rds cookie, never a redirect), the Origin check on unsafe methods
#   (403 when Origin is missing or its host is not the request Host), the
#   conditional-GET helper (weak ETag hashed from the body; the cheap
#   fingerprint says whether it might have changed; a bounded per-user
#   body cache, one build per key at a time), file_fingerprint (defined in
#   agent/lib/file_fingerprint.py, imported here for the routers), and the
#   X-Reflect-Build header read from ui_dist/manifest.json ("none" until
#   a bundle is built). Also: api error shape, ApiError, require_user,
#   check_origin, Origin header check, CSRF second check, conditional GET,
#   ETag 304, If-None-Match, weak ETag, body hash ETag, body cache,
#   body_cache, stale for 30 s, build id header, X-Reflect-Build,
#   boot id header, X-Reflect-Boot, dashboard restarted,
#   Cache-Control private no-cache, api/v1 never redirects.
# rationale: >
#   Every later /api/v1 unit (P1 to P13) builds on these rules; keeping
#   them in one module means each endpoint only supplies its fingerprint
#   and its read.
# applies: >
#   adding an /api/v1 endpoint, returning an error from the dashboard API,
#   adding ETag support to a dashboard read, debugging a 401 or 403 from
#   /api/v1, checking the build id the dashboard reports
# seeded_questions:
#   - "What is the dashboard API error shape?"
#   - "How does /api/v1 answer If-None-Match with 304?"
#   - "Why is an /api/v1 body up to 30 seconds old?"
#   - "Why does a PUT to /api/v1 return 403?"
#   - "X-Reflect-Build header source"
#   - "require_user dashboard api 401"
# @scry.entry.end
# @scry.bind m1 design.reflect-dashboard-react-migration~5ce94ef1 sections 5.1, 5.2, 5.3, 5.4
# @scry.bind impl~9d9ce767 design.dashboard-update-path~52dd6bad section 4.1
"""Errors, auth, Origin check, conditional GET and build id for /api/v1."""
from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from collections import OrderedDict
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import urlsplit

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import (
    http_exception_handler as _default_http_handler,
    request_validation_exception_handler as _default_validation_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from agent.dashboard.core.tracks import MAILBOXES
from agent.lib import display_zone
from agent.lib.file_fingerprint import file_fingerprint  # noqa: F401 - routers import it here

PREFIX = "/api/v1"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
BUILD_HEADER = "X-Reflect-Build"
BOOT_HEADER = "X-Reflect-Boot"
# One id per server process: a tab that sees another one knows the dashboard
# restarted (design 5.4).
BOOT_ID = uuid.uuid4().hex[:12]
CACHE_CONTROL = "private, no-cache"
UI_DIST = Path(__file__).resolve().parents[1] / "ui_dist"


def is_api_path(path: str) -> bool:
    return path == PREFIX or path.startswith(PREFIX + "/")


# An existing JSON endpoint that keeps its legacy path (design 5.1: the
# voice endpoints, the three upload calls under /files/) carries this tag
# and a response model, so it appears in the schema beside /api/v1. It is
# not under /api/v1's auth dependency, Origin check or error shape.
KEPT_PATH_TAG = "kept-path"


def in_schema(route) -> bool:
    """True for a route the committed OpenAPI document describes."""
    return is_api_path(getattr(route, "path", "")) or KEPT_PATH_TAG in (getattr(route, "tags", None) or [])


# ── error shape ──────────────────────────────────────────────────────────

class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class ApiError(Exception):
    """Raise inside an /api/v1 route to answer with the error shape."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}},
                        status_code=status, headers={"Cache-Control": "no-store"})


_STATUS_CODES = {400: "bad_request", 401: "unauthorized", 403: "forbidden",
                 404: "not_found", 405: "method_not_allowed", 409: "conflict",
                 422: "invalid_request"}


async def _api_error_handler(request: Request, exc: ApiError):
    return error_response(exc.status, exc.code, exc.message)


async def _http_handler(request: Request, exc: StarletteHTTPException):
    if not is_api_path(request.url.path):
        return await _default_http_handler(request, exc)
    code = _STATUS_CODES.get(exc.status_code, "error")
    return error_response(exc.status_code, code, str(exc.detail))


async def _validation_handler(request: Request, exc: RequestValidationError):
    if not is_api_path(request.url.path):
        return await _default_validation_handler(request, exc)
    parts = []
    for e in exc.errors():
        loc = ".".join(str(x) for x in e.get("loc", ()) if x != "body")
        parts.append(f"{loc}: {e.get('msg', 'invalid')}" if loc else str(e.get("msg", "invalid")))
    return error_response(422, "invalid_request", "; ".join(parts) or "invalid request")


def install_error_handlers(app) -> None:
    """Error shape under /api/v1; FastAPI's defaults everywhere else."""
    app.add_exception_handler(ApiError, _api_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_handler)
    app.add_exception_handler(RequestValidationError, _validation_handler)


# ── auth and Origin ──────────────────────────────────────────────────────

def make_require_user(email_fn: Callable[[Request], str | None]):
    """Dependency: the signed-in email, or 401 with the error shape.

    ``email_fn`` is the dashboard's ``_session_email`` (``"local"`` in
    --no-login mode). Never redirects.
    """
    def require_user(request: Request) -> str:
        email = email_fn(request)
        if not email:
            raise ApiError(401, "unauthorized", "Sign in required.")
        return email
    return require_user


def check_origin(request: Request) -> None:
    """Dependency: unsafe methods need an Origin whose host is the Host."""
    if request.method not in UNSAFE_METHODS:
        return
    origin = request.headers.get("origin", "")
    host = request.headers.get("host", "").strip().lower()
    try:
        o_host = urlsplit(origin).netloc.lower() if origin else ""
    except ValueError:
        o_host = ""
    if not o_host or not host or o_host != host:
        raise ApiError(403, "bad_origin", "Origin does not match this host.")


# ── build id ─────────────────────────────────────────────────────────────

_build_cache: dict[str, Any] = {"key": None, "build": "none"}


def build_id(dist: Path | None = None) -> str:
    """The UI bundle's build id from ui_dist/manifest.json, else "none".

    Reread when the manifest's mtime changes, so a swapped bundle shows
    up without a restart.
    """
    manifest = (dist or UI_DIST) / "manifest.json"
    try:
        st = manifest.stat()
        key = (str(manifest), st.st_mtime_ns, st.st_size)
    except OSError:
        return "none"
    if _build_cache["key"] == key:
        return _build_cache["build"]
    try:
        build = str(json.loads(manifest.read_text()).get("build") or "none")
    except (OSError, ValueError, AttributeError):
        build = "none"
    _build_cache.update(key=key, build=build)
    return build


def box_id_headers() -> dict[str, str]:
    """The bundle's build id and this process's boot id, as response headers."""
    return {BUILD_HEADER: build_id(), BOOT_HEADER: BOOT_ID}


class ApiHeadersMiddleware:
    """Adds X-Reflect-Build, X-Reflect-Boot and a default Cache-Control, under /api/v1."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or not is_api_path(scope.get("path", "")):
            await self.app(scope, receive, send)
            return

        async def _send(message):
            if message.get("type") == "http.response.start":
                headers = list(message.get("headers", []))
                names = {k.lower() for k, _ in headers}
                headers.extend((k.lower().encode(), v.encode())
                               for k, v in box_id_headers().items())
                if b"cache-control" not in names:
                    headers.append((b"cache-control", CACHE_CONTROL.encode()))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, _send)


# ── conditional GET ──────────────────────────────────────────────────────

def track_selection(raw: str, known: Iterable[str]) -> list[str]:
    """The tracks a ``track`` query value names: one name, or several
    separated by commas. A name that is not in ``known`` is dropped, and
    so is a second mention of a name; the order given is kept. An empty
    list means no filter.

    A mailbox (originator) is always a name, though it is no track: the
    inboxes list shows its mail and every list with nothing of its own
    answers empty. Dropped, a filter to it showed every track."""
    have = set(known) | set(MAILBOXES)   # a mailbox (originator) is a name too
    out: list[str] = []
    for part in raw.split(","):
        name = part.strip()
        if name and name in have and name not in out:
            out.append(name)
    return out


def make_etag(parts: Iterable[str]) -> str:
    h = hashlib.sha256("\x1f".join((build_id(), *parts)).encode()).hexdigest()[:20]
    return f'W/"{h}"'


def _strip_weak(tag: str) -> str:
    tag = tag.strip()
    return tag[2:] if tag[:2].upper() == "W/" else tag


def etag_matches(if_none_match: str, etag: str) -> bool:
    """Weak comparison (RFC 9110 13.1.2) against an If-None-Match list."""
    if not if_none_match:
        return False
    if if_none_match.strip() == "*":
        return True
    want = _strip_weak(etag)
    return any(_strip_weak(t) == want for t in if_none_match.split(","))


# The body cache (design.dashboard-update-path~52dd6bad section 4.1).
BODY_CACHE_ENTRIES = 64
BODY_CACHE_BYTES = 32 * 1024 * 1024
# A client without the current ETag gets the cached bytes for this long.
BODY_FRESH_SECONDS = 30.0


class _BodyCache:
    """The last body built per request key, least recently used out.

    A value is ``(parts hash, ETag, body bytes, built at)``.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: OrderedDict[tuple, tuple[str, str, bytes, float]] = OrderedDict()
        self._size = 0
        self._building: dict[tuple, list] = {}  # key -> [lock, users]

    def get(self, key: tuple) -> tuple[str, str, bytes, float] | None:
        with self._lock:
            entry = self._entries.get(key)
            if entry is not None:
                self._entries.move_to_end(key)
            return entry

    def put(self, key: tuple, entry: tuple[str, str, bytes, float]) -> None:
        with self._lock:
            old = self._entries.pop(key, None)
            if old is not None:
                self._size -= len(old[2])
            if len(entry[2]) > BODY_CACHE_BYTES:
                return
            self._entries[key] = entry
            self._size += len(entry[2])
            while len(self._entries) > BODY_CACHE_ENTRIES or self._size > BODY_CACHE_BYTES:
                _, out = self._entries.popitem(last=False)
                self._size -= len(out[2])

    @contextmanager
    def building(self, key: tuple):
        """One build per key at a time."""
        with self._lock:
            slot = self._building.setdefault(key, [threading.Lock(), 0])
            slot[1] += 1
        try:
            with slot[0]:
                yield
        finally:
            with self._lock:
                slot[1] -= 1
                if not slot[1]:
                    self._building.pop(key, None)

    def usage(self) -> tuple[int, int]:
        """(entries, bytes) held."""
        with self._lock:
            return len(self._entries), self._size

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._size = 0


body_cache = _BodyCache()


def _cache_key(request: Request) -> tuple:
    """Path, query and who asks: one user's body is never another's."""
    who = "\x1f".join((request.headers.get("cookie", ""),
                       request.headers.get("authorization", "")))
    return (request.url.path, request.url.query,
            hashlib.sha256(who.encode()).hexdigest())


def _body_etag(body: bytes) -> str:
    h = hashlib.sha256(build_id().encode() + b"\x1f" + body).hexdigest()[:20]
    return f'W/"{h}"'


def conditional_json(request: Request, parts: Iterable[str],
                     read: Callable[[], Any]) -> Response:
    """Answer a GET with an ETag of the body; 304 if the client has it.

    ``parts`` is the cheap fingerprint of everything the response depends
    on (file mtimes, the user): it says whether the body might have
    changed. ``read`` does the real work. It is not called while the parts
    are the cached ones and the client holds the cached ETag, or the cached
    body is under 30 s old. No response field may hold the time of the
    read, or the ETag moves on every build.
    """
    # Server text and buckets are written in the reader's zone, so a
    # change of zone is a change of body.
    parts_hash = make_etag([*parts, display_zone.zone()])
    key = _cache_key(request)
    wanted = request.headers.get("if-none-match", "")

    def answer(etag: str, body: bytes) -> Response:
        headers = {"ETag": etag, "Cache-Control": CACHE_CONTROL}
        if etag_matches(wanted, etag):
            return Response(status_code=304, headers=headers)
        return Response(body, headers=headers, media_type="application/json")

    def cached() -> Response | None:
        entry = body_cache.get(key)
        if entry is None or entry[0] != parts_hash:
            return None
        _, etag, body, built = entry
        if etag_matches(wanted, etag) or time.monotonic() - built < BODY_FRESH_SECONDS:
            return answer(etag, body)
        return None

    hit = cached()
    if hit is not None:
        return hit
    with body_cache.building(key):
        hit = cached()  # built while this request waited
        if hit is not None:
            return hit
        data = read()
        if isinstance(data, BaseModel):
            data = data.model_dump(mode="json")
        body = JSONResponse(jsonable_encoder(data)).body
        etag = _body_etag(body)
        body_cache.put(key, (parts_hash, etag, body, time.monotonic()))
    return answer(etag, body)
