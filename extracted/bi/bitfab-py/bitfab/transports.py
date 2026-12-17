from __future__ import annotations

import contextlib
import functools
import http.client
import re
import sys
import threading
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from bitfab import patch_points, service_calls
from bitfab.client_patching import PatchingFinder
from bitfab.patch_points import PatchPoint

SESSIONS_MODULE = "requests.sessions"
HTTPX_MODULE = "httpx"
HTTPX2_MODULE = "httpx2"
AIOHTTP_MODULE = "aiohttp.client"
HTTP_CLIENT_MODULE = "http.client"
MODULE_HANDLERS: dict[str, tuple[str, ...]] = {
    SESSIONS_MODULE: ("requests_send",),
    HTTPX_MODULE: ("httpx_send", "httpx_async_send"),
    HTTPX2_MODULE: ("httpx_send", "httpx_async_send"),
    AIOHTTP_MODULE: ("aiohttp_request",),
}
PATCHED_MARKER = "_bitfab_transport_patched"
REQUESTS_SEND = PatchPoint(SESSIONS_MODULE, "Session", "send")
HTTPX_SEND = PatchPoint(HTTPX_MODULE, "Client", "send")
HTTPX_ASYNC_SEND = PatchPoint(HTTPX_MODULE, "AsyncClient", "send")
HTTPX2_SEND = PatchPoint(HTTPX2_MODULE, "Client", "send")
HTTPX2_ASYNC_SEND = PatchPoint(HTTPX2_MODULE, "AsyncClient", "send")
HOP_SEND = "_send_single_request"
HTTPX_HOPS = tuple(
    PatchPoint(module, owner, HOP_SEND)
    for module in (HTTPX_MODULE, HTTPX2_MODULE)
    for owner in ("Client", "AsyncClient")
)
HTTPX_SENDS = (
    HTTPX_SEND,
    HTTPX_ASYNC_SEND,
    HTTPX2_SEND,
    HTTPX2_ASYNC_SEND,
    *HTTPX_HOPS,
)
AIOHTTP_REQUEST = PatchPoint(AIOHTTP_MODULE, "ClientSession", "_request")
AIOHTTP_CONNECT = PatchPoint(AIOHTTP_MODULE, "BaseConnector", "connect")
AIOHTTP_POINTS = (AIOHTTP_REQUEST, AIOHTTP_CONNECT)
PUTREQUEST = PatchPoint(HTTP_CLIENT_MODULE, "HTTPConnection", "putrequest")
WATCHED_ELSEWHERE = (*HTTPX_SENDS, *AIOHTTP_POINTS)

RequestsSend = Callable[[Any, Any, Any, dict[str, Any]], Any]
HttpxSend = Callable[[Any, Any, Any, Any, tuple[Any, ...], dict[str, Any]], Any]
HttpxAsyncSend = Callable[
    [Any, Any, Any, Any, tuple[Any, ...], dict[str, Any]], Awaitable[Any]
]
PutRequest = Callable[[str, str, str], None]
Refuses = Callable[[str, str, str], None]


@dataclass(frozen=True)
class Route:
    service: str
    marker: str
    owns: Callable[[str], bool]
    requests_send: RequestsSend | None = None
    httpx_send: HttpxSend | None = None
    httpx_async_send: HttpxAsyncSend | None = None
    putrequest: PutRequest | None = None
    unreadable_url: Callable[[str], None] | None = None
    refuses: Refuses | None = None


HOST_NAME = re.compile(
    r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+\.?"
)

_lock = threading.Lock()
_lock_patching = threading.Lock()
_routes: dict[str, Route] = {}
_installed: set[str] = set()
_refusing: set[str] = set()


def register(route: Route) -> None:
    with _lock:
        _routes[route.service] = route


def _installed_routes() -> list[Route]:
    with _lock:
        return [route for name, route in _routes.items() if name in _installed]


def _refuses_on(route: Route, handler: str) -> bool:
    with _lock:
        refusing = route.service in _refusing
    return refusing and handler != "putrequest" and route.refuses is not None


def _watches(route: Route, handler: str) -> bool:
    return getattr(route, handler, None) is not None or _refuses_on(route, handler)


def _handles(route: Route, handlers: tuple[str, ...]) -> bool:
    return any(_watches(route, handler) for handler in handlers)


def _wants(route: Route, name: str, module: Any = None) -> bool:
    handlers = MODULE_HANDLERS.get(name)
    if handlers is None or not _handles(route, handlers):
        return False
    real_name = getattr(module, "__name__", name)
    if HTTPX2_MODULE not in (name, real_name):
        return True
    with _lock:
        return route.service in _refusing


def _module_wanted(name: str) -> bool:
    return any(_wants(route, name) for route in _installed_routes())


def _candidates(original: Any, only: Route | None) -> list[Route]:
    routes = [only] if only is not None else _installed_routes()
    return [
        route for route in routes if getattr(original, route.marker, False) is not True
    ]


def _owner(host: str, handler: str, original: Any, only: Route | None) -> Route | None:
    return next(
        (
            route
            for route in _candidates(original, only)
            if _watches(route, handler) and route.owns(host)
        ),
        None,
    )


def _host(raw: Any) -> str:
    return service_calls.normal_host(raw) if isinstance(raw, str) else ""


def _refuse_unreadable(url: Any, original: Any, only: Route | None) -> None:
    if not service_calls.sandboxing():
        return
    for route in _candidates(original, only):
        if route.unreadable_url is not None:
            route.unreadable_url(str(url or ""))


def _refuse_if_watched(route: Route, host: str, path: str, method: str) -> None:
    if route.refuses is not None and _refuses_on(route, "refuses"):
        route.refuses(host, path, method.upper())


def wrap_requests_send(original: Any, only: Route | None = None) -> Any:
    def deliver(self: Any, request: Any, **kwargs: Any) -> Any:
        try:
            host = _host(urlsplit(request.url).hostname)
        except Exception:
            _refuse_unreadable(getattr(request, "url", None), original, only)
            raise
        route = _owner(host, "requests_send", original, only)
        if route is None:
            return original(self, request, **kwargs)
        if route.requests_send is None:
            _refuse_if_watched(
                route, host, urlsplit(request.url).path, str(request.method or "GET")
            )
            return original(self, request, **kwargs)
        return route.requests_send(original, self, request, kwargs)

    @functools.wraps(original)
    def send(self: Any, request: Any, **kwargs: Any) -> Any:
        with service_calls.sending_own_call():
            return deliver(self, request, **kwargs)

    _mark_wrapper(send, only)
    return send


def wrap_httpx_send(original: Any, module: Any, only: Route | None = None) -> Any:
    @functools.wraps(original)
    def send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        host = _host(request.url.host)
        route = _owner(host, "httpx_send", original, only)
        if route is None:
            return original(self, request, *args, **kwargs)
        if route.httpx_send is None:
            _refuse_if_watched(route, host, request.url.path, request.method)
            return original(self, request, *args, **kwargs)
        return route.httpx_send(module, original, self, request, args, kwargs)

    _mark_wrapper(send, only)
    return send


def _hop_route(request: Any, handler: str, original: Any) -> Route | None:
    if not service_calls.sandboxing():
        return None
    route = _owner(_host(request.url.host), handler, original, None)
    if route is None or not service_calls.sandbox_on(route.service):
        return None
    return route


def _load_hop_body(module: Any, request: Any) -> None:
    byte_stream = getattr(module, "ByteStream", None)
    if byte_stream is not None and isinstance(request.stream, byte_stream):
        request.read()


def wrap_httpx_hop(original: Any, module: Any) -> Any:
    def send_real(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        with service_calls.sending_own_call():
            return original(self, request, *args, **kwargs)

    @functools.wraps(original)
    def send_hop(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        route = _hop_route(request, "httpx_send", original)
        if route is None:
            return send_real(self, request, *args, **kwargs)
        if route.httpx_send is None:
            _refuse_if_watched(
                route, _host(request.url.host), request.url.path, request.method
            )
            return send_real(self, request, *args, **kwargs)
        _load_hop_body(module, request)
        return route.httpx_send(module, send_real, self, request, args, kwargs)

    _mark_wrapper(send_hop, None)
    return send_hop


def wrap_httpx_async_hop(original: Any, module: Any) -> Any:
    async def send_real(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        with service_calls.sending_own_call():
            return await original(self, request, *args, **kwargs)

    @functools.wraps(original)
    async def send_hop(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        route = _hop_route(request, "httpx_async_send", original)
        if route is None:
            return await send_real(self, request, *args, **kwargs)
        if route.httpx_async_send is None:
            _refuse_if_watched(
                route, _host(request.url.host), request.url.path, request.method
            )
            return await send_real(self, request, *args, **kwargs)
        _load_hop_body(module, request)
        return await route.httpx_async_send(
            module, send_real, self, request, args, kwargs
        )

    _mark_wrapper(send_hop, None)
    return send_hop


def wrap_httpx_async_send(original: Any, module: Any, only: Route | None = None) -> Any:
    @functools.wraps(original)
    async def send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        host = _host(request.url.host)
        route = _owner(host, "httpx_async_send", original, only)
        if route is None:
            return await original(self, request, *args, **kwargs)
        if route.httpx_async_send is None:
            _refuse_if_watched(route, host, request.url.path, request.method)
            return await original(self, request, *args, **kwargs)
        return await route.httpx_async_send(
            module, original, self, request, args, kwargs
        )

    _mark_wrapper(send, only)
    return send


def _refuse_named_hosts(
    url: Any, method: str, original: Any, only: Route | None
) -> None:
    try:
        text = str(url).lower()
    except Exception:
        return
    for raw in HOST_NAME.findall(text):
        host = _host(raw)
        route = _owner(host, "aiohttp_request", original, only)
        if route is not None:
            _refuse_if_watched(route, host, "", method)


def _aiohttp_target(session: Any, str_or_url: Any) -> tuple[str, str]:
    build = getattr(session, "_build_url", None)
    url = build(str_or_url) if callable(build) else str_or_url
    parsed = urlsplit(str(url))
    return _host(parsed.hostname), parsed.path


def wrap_aiohttp_request(original: Any, only: Route | None = None) -> Any:
    @functools.wraps(original)
    async def request(
        self: Any, method: str, str_or_url: Any, *args: Any, **kwargs: Any
    ) -> Any:
        try:
            host, path = _aiohttp_target(self, str_or_url)
        except Exception:
            _refuse_unreadable(str_or_url, original, only)
            _refuse_named_hosts(str_or_url, str(method), original, only)
            raise
        route = _owner(host, "aiohttp_request", original, only)
        if route is None:
            return await original(self, method, str_or_url, *args, **kwargs)
        _refuse_if_watched(route, host, path, str(method))
        return await original(self, method, str_or_url, *args, **kwargs)

    _mark_wrapper(request, only)
    return request


def wrap_aiohttp_connect(original: Any) -> Any:
    @functools.wraps(original)
    async def connect(self: Any, req: Any, *args: Any, **kwargs: Any) -> Any:
        host = _host(req.url.host)
        route = _owner(host, "aiohttp_request", original, None)
        if route is None:
            return await original(self, req, *args, **kwargs)
        _refuse_if_watched(route, host, req.url.path, str(req.method))
        with service_calls.connecting_to(host):
            return await original(self, req, *args, **kwargs)

    _mark_wrapper(connect, None)
    return connect


def request_path(url: str) -> str:
    if "://" in url:
        return urlsplit(url).path
    return url.split("?", 1)[0].split("#", 1)[0]


def _putrequest_host(connection: Any, url: str) -> str:
    if isinstance(url, str) and "://" in url:
        with contextlib.suppress(ValueError):
            return _host(urlsplit(url).hostname)
    return _host(
        getattr(connection, "_tunnel_host", None) or getattr(connection, "host", None)
    )


def wrap_putrequest(original: Any, only: Route | None = None) -> Any:
    @functools.wraps(original)
    def putrequest(self: Any, method: str, url: str, *args: Any, **kwargs: Any) -> Any:
        host = _putrequest_host(self, url)
        route = _owner(host, "putrequest", original, only)
        if route is not None and route.putrequest is not None:
            route.putrequest(host, method, url)
        return original(self, method, url, *args, **kwargs)

    _mark_wrapper(putrequest, only)
    return putrequest


def _mark_wrapper(wrapper: Any, only: Route | None) -> None:
    setattr(wrapper, PATCHED_MARKER if only is None else only.marker, True)


def _patch_httpx(name: str, module: Any) -> None:
    send, async_send = (
        (HTTPX_SEND, HTTPX_ASYNC_SEND)
        if name == HTTPX_MODULE
        else (HTTPX2_SEND, HTTPX2_ASYNC_SEND)
    )
    patch_points.patch_attribute(
        send,
        getattr(module, "Client", None),
        PATCHED_MARKER,
        lambda original: wrap_httpx_send(original, module),
    )
    patch_points.patch_attribute(
        async_send,
        getattr(module, "AsyncClient", None),
        PATCHED_MARKER,
        lambda original: wrap_httpx_async_send(original, module),
    )
    for owner, wrap in (
        ("Client", wrap_httpx_hop),
        ("AsyncClient", wrap_httpx_async_hop),
    ):
        patch_points.patch_attribute(
            PatchPoint(name, owner, HOP_SEND),
            getattr(module, owner, None),
            PATCHED_MARKER,
            lambda original, wrap=wrap: wrap(original, module),
        )


def patch_transport(name: str, module: Any) -> None:
    with _lock_patching:
        if name == SESSIONS_MODULE:
            patch_points.patch_attribute(
                REQUESTS_SEND,
                getattr(module, "Session", None),
                PATCHED_MARKER,
                wrap_requests_send,
            )
        elif name in (HTTPX_MODULE, HTTPX2_MODULE):
            _patch_httpx(name, module)
        elif name == AIOHTTP_MODULE:
            patch_points.patch_attribute(
                AIOHTTP_REQUEST,
                getattr(module, "ClientSession", None),
                PATCHED_MARKER,
                wrap_aiohttp_request,
            )
            patch_points.patch_attribute(
                AIOHTTP_CONNECT,
                getattr(module, "BaseConnector", None),
                PATCHED_MARKER,
                wrap_aiohttp_connect,
            )


def patch_module(module: Any) -> None:
    patch_transport(getattr(module, "__name__", ""), module)


_finder = PatchingFinder(_module_wanted, patch_module)


def install_refusals(service: str) -> None:
    with _lock:
        if service not in _routes:
            return
        _refusing.add(service)
    install(service)


def install(service: str) -> None:
    with _lock:
        route = _routes[service]
        _installed.add(service)
    _finder.install()
    if route.putrequest is not None:
        with _lock_patching:
            patch_points.patch_attribute(
                PUTREQUEST, http.client.HTTPConnection, PATCHED_MARKER, wrap_putrequest
            )
    for name in MODULE_HANDLERS:
        module = sys.modules.get(name)
        if module is not None and _wants(route, name, module):
            with contextlib.suppress(Exception):
                patch_transport(name, module)
