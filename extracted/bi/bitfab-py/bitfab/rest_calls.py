from __future__ import annotations

import contextlib
import copy
import functools
import http.client
import json
import sys
import threading
from collections.abc import Awaitable, Callable, Generator
from dataclasses import dataclass, field
from typing import Any, NoReturn
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests
from requests.structures import CaseInsensitiveDict

from bitfab import service_calls, whole_objects
from bitfab.client_patching import PatchingFinder
from bitfab.recorded_states import update_recorded_state
from bitfab.sandbox import current_session, fail_replay_item

SESSIONS_MODULE = "requests.sessions"
HTTPX_MODULE = "httpx"
PATCHED_MODULES = frozenset({SESSIONS_MODULE, HTTPX_MODULE})
DROPPED_HEADERS = ("content-length", "content-type", "transfer-encoding")
REASONS = {200: "OK", 201: "Created", 204: "No Content", 404: "Not Found"}


@dataclass(frozen=True)
class RestCall:
    operation: str
    method: str
    path: str
    query: dict[str, str] = field(default_factory=dict)
    body: Any = None

    def params(self) -> dict[str, Any]:
        params: dict[str, Any] = {"method": self.method, "path": self.path}
        if self.query:
            params["query"] = dict(self.query)
        if self.body is not None:
            params["body"] = self.body
        return params


@dataclass(frozen=True)
class Fetch:
    method: str
    path: str
    query: dict[str, str] = field(default_factory=dict)
    body: Any = None


WholeRead = Generator[Fetch, dict[str, Any], Any]


@dataclass(frozen=True)
class RestService:
    integration: str
    sandbox_name: str
    span_prefix: str
    marker: str
    owns: Callable[[str | None, str], bool]
    route: Callable[[str, str], str | None]
    local_path: Callable[[str], str]
    touched_before: Callable[[RestCall], list[tuple[str, str]]]
    touched_after: Callable[[RestCall, Any], list[tuple[str, str]]]
    read_whole: Callable[[str, str], WholeRead]
    record_call: Callable[[dict[str, Any], RestCall, Any], None]
    record_whole: Callable[[dict[str, Any], str, str, Any], None]
    empty_state: Callable[[], dict[str, Any]]
    answered: str


class RestCallRefusedError(RuntimeError):
    pass


_lock = threading.Lock()
_services: dict[str, RestService] = {}


def span_name(service: RestService, operation: str) -> str:
    return f"{service.span_prefix}{operation}"


def parsed_json(body: Any) -> Any:
    if isinstance(body, (bytes, bytearray)):
        try:
            body = bytes(body).decode("utf-8")
        except UnicodeDecodeError:
            return None
    if not isinstance(body, str) or body == "":
        return None
    with contextlib.suppress(ValueError):
        return json.loads(body)
    return None


def answer_of(status: int, content: Any) -> dict[str, Any]:
    return {"status": status, "body": parsed_json(content)}


def call_of(service: RestService, method: str, url: str, body: Any) -> RestCall | None:
    parts = urlsplit(url)
    path = service.local_path(parts.path)
    operation = service.route(method.upper(), path)
    if operation is None:
        return None
    return RestCall(
        operation=operation,
        method=method.upper(),
        path=path,
        query=dict(parse_qsl(parts.query, keep_blank_values=True)),
        body=parsed_json(body),
    )


def call_from_params(service: RestService, params: dict[str, Any]) -> RestCall:
    method = str(params.get("method", "GET")).upper()
    path = str(params.get("path", ""))
    query = params.get("query") if isinstance(params.get("query"), dict) else {}
    return RestCall(
        operation=service.route(method, path) or "read",
        method=method,
        path=path,
        query={str(k): str(v) for k, v in query.items()},
        body=params.get("body"),
    )


def sandbox_on(service: RestService) -> bool:
    session = current_session()
    if session is not None and session.find_named(service.sandbox_name) is not None:
        return True
    if service_calls.lost_replay_context():
        raise service_calls.held_back_without_replay_context(
            f"A {service.sandbox_name} call"
        )
    return False


def refuse(error: Exception) -> NoReturn:
    fail_replay_item(error)
    raise error


def _refused(service: RestService, where: str) -> NoReturn:
    refuse(
        RestCallRefusedError(
            f"A request to {where} was held back during replay so it never reaches "
            f"{service.sandbox_name}: the {service.sandbox_name} sandbox is on, and "
            f"it answers {service.answered} only."
        )
    )


def _should_record(service: RestService) -> bool:
    return not service_calls.replaying() and service_calls.is_recorded(
        service.integration
    )


def run_in_sandbox(service: RestService, call: RestCall) -> dict[str, Any]:
    session = current_session()
    client = getattr(session, "client", None)
    name = span_name(service, call.operation)
    if client is None:
        raise service_calls.ServiceCallHeldBackError(
            f"{name} was held back during replay: no Bitfab client is set up."
        )
    params = call.params()
    current = service_calls._current.set(
        service_calls.ServiceCall(
            integration=service.integration,
            method=name,
            params=params,
            send=lambda: None,
        )
    )
    try:
        answer = service_calls._traced_call(client, name)(**params)
    finally:
        service_calls._current.reset(current)
    if not isinstance(answer, dict) or not isinstance(answer.get("status"), int):
        raise service_calls.ServiceCallHeldBackError(
            f"{name} was held back during replay: the {service.sandbox_name} "
            "sandbox gave no answer for it."
        )
    return answer


def _save(service: RestService, change: Callable[[dict[str, Any]], None]) -> None:
    client = service_calls.recording_client(service.integration)
    trace_id = whole_objects.current_trace_id()
    if client is None or trace_id is None:
        return
    update_recorded_state(
        trace_id,
        service.sandbox_name,
        service.empty_state,
        change,
        copy.deepcopy,
        lambda state, version: client.http_client.send_sandbox_store_write(
            trace_id, service.sandbox_name, state, version
        ),
    )


def _save_whole(service: RestService, kind: str, object_id: str, whole: Any) -> None:
    if whole is not None:
        _save(
            service,
            lambda state: service.record_whole(state, kind, object_id, whole),
        )


def run_reads(reads: WholeRead, send: Callable[[Fetch], dict[str, Any]]) -> Any:
    try:
        fetch = next(reads)
        while True:
            fetch = reads.send(send(fetch))
    except StopIteration as done:
        return done.value


async def run_reads_async(
    reads: WholeRead, send: Callable[[Fetch], Awaitable[dict[str, Any]]]
) -> Any:
    try:
        fetch = next(reads)
        while True:
            fetch = reads.send(await send(fetch))
    except StopIteration as done:
        return done.value


def _records_whole(service: RestService) -> bool:
    return service_calls.records_part(
        service.integration, service_calls.WHOLE_OBJECTS, True
    )


def _capture(
    service: RestService,
    touched: list[tuple[str, str]],
    send: Callable[[Fetch], dict[str, Any]],
) -> None:
    if not _records_whole(service):
        return
    for kind, object_id in touched:
        _save_whole(
            service,
            kind,
            object_id,
            whole_objects.capture(
                service.integration,
                service.span_prefix,
                kind,
                object_id,
                lambda kind=kind, object_id=object_id: run_reads(
                    service.read_whole(kind, object_id), send
                ),
            ),
        )


async def _capture_async(
    service: RestService,
    touched: list[tuple[str, str]],
    send: Callable[[Fetch], Awaitable[dict[str, Any]]],
) -> None:
    if not _records_whole(service):
        return
    for kind, object_id in touched:
        if not whole_objects.claim(kind, object_id):
            continue
        with contextlib.suppress(Exception):
            whole = await run_reads_async(service.read_whole(kind, object_id), send)
            _save_whole(
                service,
                kind,
                object_id,
                whole_objects.record(
                    service.integration,
                    service.span_prefix,
                    kind,
                    object_id,
                    lambda whole=whole: whole,
                ),
            )


def _recorded(
    service: RestService, call: RestCall, send: Callable[[], dict[str, Any]]
) -> dict[str, Any]:
    output = service_calls.run(
        service_calls.ServiceCall(
            integration=service.integration,
            method=span_name(service, call.operation),
            params=call.params(),
            send=send,
        )
    )
    _save(service, lambda state: service.record_call(state, call, output))
    return output


def fetch_url(url: str, service: RestService, fetch: Fetch) -> str:
    parts = urlsplit(url)
    prefix = parts.path[: len(parts.path) - len(service.local_path(parts.path))]
    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            f"{prefix}{fetch.path}",
            urlencode(fetch.query),
            "",
        )
    )


def _requests_response(answer: dict[str, Any], request: Any) -> requests.Response:
    status = int(answer["status"])
    response = requests.Response()
    response.status_code = status
    body = answer.get("body")
    response.headers = CaseInsensitiveDict(
        {"Content-Type": "application/json; charset=utf-8"} if body is not None else {}
    )
    response._content = b"" if body is None else json.dumps(body).encode("utf-8")
    response._content_consumed = True
    response.url = request.url
    response.request = request
    response.encoding = "utf-8"
    response.reason = REASONS.get(status, "")
    return response


def _patched_send(service: RestService, original: Any) -> Any:
    @functools.wraps(original)
    def send(self: Any, request: Any, **kwargs: Any) -> Any:
        parsed = urlsplit(request.url)
        if not service.owns(parsed.hostname, parsed.path):
            return original(self, request, **kwargs)
        call = call_of(service, request.method or "GET", request.url, request.body)
        if sandbox_on(service):
            if call is None:
                _refused(service, f"{request.method} {parsed.hostname}{parsed.path}")
            return _requests_response(run_in_sandbox(service, call), request)
        if call is None or not _should_record(service):
            return original(self, request, **kwargs)
        held: list[Any] = []

        def send_real() -> dict[str, Any]:
            response = original(self, request, **kwargs)
            held.append(response)
            return answer_of(response.status_code, response.content)

        def send_fetch(fetch: Fetch) -> dict[str, Any]:
            whole = request.copy()
            for name in list(whole.headers):
                if name.lower() in DROPPED_HEADERS:
                    del whole.headers[name]
            whole.method = fetch.method
            whole.url = fetch_url(request.url, service, fetch)
            whole.prepare_body(data=None, files=None, json=fetch.body)
            response = original(self, whole, **{**kwargs, "stream": False})
            return answer_of(response.status_code, response.content)

        _capture(service, service.touched_before(call), send_fetch)
        output = _recorded(service, call, send_real)
        _capture(service, service.touched_after(call, output), send_fetch)
        return held[-1]

    setattr(send, service.marker, True)
    return send


def _httpx_body(request: Any) -> Any:
    with contextlib.suppress(Exception):
        return request.content
    return None


def _httpx_response(module: Any, answer: dict[str, Any], request: Any) -> Any:
    body = answer.get("body")
    if body is None:
        return module.Response(int(answer["status"]), request=request)
    return module.Response(int(answer["status"]), json=body, request=request)


def _httpx_fetch(client: Any, request: Any, service: RestService, fetch: Fetch) -> Any:
    headers = {
        name: value
        for name, value in request.headers.items()
        if name.lower() not in DROPPED_HEADERS
    }
    url = fetch_url(str(request.url), service, fetch)
    if fetch.body is None:
        return client.build_request(fetch.method, url, headers=headers)
    return client.build_request(fetch.method, url, headers=headers, json=fetch.body)


def _patched_httpx_send(service: RestService, original: Any, module: Any) -> Any:
    @functools.wraps(original)
    def send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        url = str(request.url)
        parsed = urlsplit(url)
        if not service.owns(parsed.hostname, parsed.path):
            return original(self, request, *args, **kwargs)
        call = call_of(service, request.method, url, _httpx_body(request))
        if sandbox_on(service):
            if call is None:
                _refused(service, f"{request.method} {parsed.hostname}{parsed.path}")
            return _httpx_response(module, run_in_sandbox(service, call), request)
        if call is None or not _should_record(service):
            return original(self, request, *args, **kwargs)
        held: list[Any] = []

        def send_real() -> dict[str, Any]:
            response = original(self, request, *args, **kwargs)
            response.read()
            held.append(response)
            return answer_of(response.status_code, response.content)

        def send_fetch(fetch: Fetch) -> dict[str, Any]:
            response = original(self, _httpx_fetch(self, request, service, fetch))
            response.read()
            return answer_of(response.status_code, response.content)

        _capture(service, service.touched_before(call), send_fetch)
        output = _recorded(service, call, send_real)
        _capture(service, service.touched_after(call, output), send_fetch)
        return held[-1]

    setattr(send, service.marker, True)
    return send


def _patched_httpx_async_send(service: RestService, original: Any, module: Any) -> Any:
    @functools.wraps(original)
    async def send(self: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
        url = str(request.url)
        parsed = urlsplit(url)
        if not service.owns(parsed.hostname, parsed.path):
            return await original(self, request, *args, **kwargs)
        call = call_of(service, request.method, url, _httpx_body(request))
        if sandbox_on(service):
            if call is None:
                _refused(service, f"{request.method} {parsed.hostname}{parsed.path}")
            return _httpx_response(module, run_in_sandbox(service, call), request)
        if call is None or not _should_record(service):
            return await original(self, request, *args, **kwargs)

        async def send_fetch(fetch: Fetch) -> dict[str, Any]:
            response = await original(self, _httpx_fetch(self, request, service, fetch))
            await response.aread()
            return answer_of(response.status_code, response.content)

        await _capture_async(service, service.touched_before(call), send_fetch)
        response = await original(self, request, *args, **kwargs)
        await response.aread()
        output = _recorded(
            service, call, lambda: answer_of(response.status_code, response.content)
        )
        await _capture_async(service, service.touched_after(call, output), send_fetch)
        return response

    setattr(send, service.marker, True)
    return send


def _patched_putrequest(service: RestService, original: Any) -> Any:
    @functools.wraps(original)
    def putrequest(self: Any, method: str, url: str, *args: Any, **kwargs: Any) -> Any:
        host = getattr(self, "host", None)
        path = urlsplit(url).path or url
        if service.owns(host, path) and sandbox_on(service):
            _refused(service, f"{method} {host}{path}")
        return original(self, method, url, *args, **kwargs)

    setattr(putrequest, service.marker, True)
    return putrequest


def _patch_method(service: RestService, cls: Any, name: str, wrap: Any) -> None:
    original = getattr(cls, name, None)
    if original is not None and not getattr(original, service.marker, False):
        setattr(cls, name, wrap(original))


def _patch_module(service: RestService, module: Any) -> None:
    name = getattr(module, "__name__", "")
    with _lock:
        if name == SESSIONS_MODULE:
            _patch_method(
                service,
                getattr(module, "Session", None),
                "send",
                lambda original: _patched_send(service, original),
            )
        elif name == HTTPX_MODULE:
            _patch_method(
                service,
                getattr(module, "Client", None),
                "send",
                lambda original: _patched_httpx_send(service, original, module),
            )
            _patch_method(
                service,
                getattr(module, "AsyncClient", None),
                "send",
                lambda original: _patched_httpx_async_send(service, original, module),
            )


def install(service: RestService) -> None:
    with _lock:
        if service.integration in _services:
            return
        _services[service.integration] = service
        _patch_method(
            service,
            http.client.HTTPConnection,
            "putrequest",
            lambda original: _patched_putrequest(service, original),
        )
    PatchingFinder(
        lambda name: name in PATCHED_MODULES,
        lambda module: _patch_module(service, module),
    ).install()
    for name in PATCHED_MODULES:
        module = sys.modules.get(name)
        if module is not None:
            with contextlib.suppress(Exception):
                _patch_module(service, module)
