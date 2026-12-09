from __future__ import annotations

import contextlib
import copy
import json
from collections.abc import Awaitable, Callable, Generator
from dataclasses import dataclass, field
from typing import Any, NoReturn, cast
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests
from requests.structures import CaseInsensitiveDict

from bitfab import patch_points, service_calls, transports, whole_objects
from bitfab.recorded_states import update_recorded_state
from bitfab.sandbox import current_session, fail_replay_item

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
    hosts: Callable[[str], bool]
    claims: Callable[[str, str], bool]
    route: Callable[[str, str], str | None]
    local_path: Callable[[str], str]
    touched_before: Callable[[RestCall], list[tuple[str, str]]]
    touched_after: Callable[[RestCall, Any], list[tuple[str, str]]]
    read_whole: Callable[[str, str], WholeRead]
    record_call: Callable[[dict[str, Any], RestCall, Any], None]
    record_whole: Callable[[dict[str, Any], str, str, Any], None]
    empty_state: Callable[[], dict[str, Any]]
    answered: str


class RestCallRefusedError(service_calls.ServiceCallHeldBackError):
    pass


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
    if not service_calls.sandbox_on(service.sandbox_name):
        return False
    if service_calls.replaying_without_context():
        raise service_calls.held_back_without_context(f"A {service.sandbox_name} call")
    return True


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
        refuse(
            service_calls.ServiceCallHeldBackError(
                f"{name} was held back during replay: no Bitfab client is set up."
            )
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
        refuse(
            service_calls.ServiceCallHeldBackError(
                f"{name} was held back during replay: the {service.sandbox_name} "
                "sandbox gave no answer for it."
            )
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


def _owned(service: RestService, url: str) -> bool:
    parsed = urlsplit(url)
    return service.owns(parsed.hostname, parsed.path)


def _in_sandbox(service: RestService, method: str, url: str) -> bool:
    parsed = urlsplit(url)
    host = service_calls.normal_host(parsed.hostname)
    if not service.claims(host, parsed.path) or not sandbox_on(service):
        return False
    if call_of(service, method, url, None) is None or not service.owns(
        host, parsed.path
    ):
        _refused(service, f"{method.upper()} {host}{parsed.path}")
    return True


def _requests_send(service: RestService) -> transports.RequestsSend:
    def send(original: Any, session: Any, request: Any, kwargs: dict[str, Any]) -> Any:
        method = request.method or "GET"
        if _in_sandbox(service, method, request.url):
            call = call_of(service, method, request.url, request.body)
            return _requests_response(
                run_in_sandbox(service, cast(RestCall, call)), request
            )
        if not _owned(service, request.url) or not _should_record(service):
            return original(session, request, **kwargs)
        call = call_of(service, method, request.url, request.body)
        if call is None:
            return original(session, request, **kwargs)
        held: list[Any] = []

        def send_real() -> dict[str, Any]:
            response = original(session, request, **kwargs)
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
            response = original(session, whole, **{**kwargs, "stream": False})
            return answer_of(response.status_code, response.content)

        _capture(service, service.touched_before(call), send_fetch)
        output = _recorded(service, call, send_real)
        _capture(service, service.touched_after(call, output), send_fetch)
        return held[-1]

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


def _httpx_send(service: RestService) -> transports.HttpxSend:
    def send(
        module: Any,
        original: Any,
        client: Any,
        request: Any,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> Any:
        url = str(request.url)
        if _in_sandbox(service, request.method, url):
            call = call_of(service, request.method, url, _httpx_body(request))
            return _httpx_response(
                module, run_in_sandbox(service, cast(RestCall, call)), request
            )
        if not _owned(service, url) or not _should_record(service):
            return original(client, request, *args, **kwargs)
        call = call_of(service, request.method, url, _httpx_body(request))
        if call is None:
            return original(client, request, *args, **kwargs)
        held: list[Any] = []

        def send_real() -> dict[str, Any]:
            response = original(client, request, *args, **kwargs)
            response.read()
            held.append(response)
            return answer_of(response.status_code, response.content)

        def send_fetch(fetch: Fetch) -> dict[str, Any]:
            response = original(client, _httpx_fetch(client, request, service, fetch))
            response.read()
            return answer_of(response.status_code, response.content)

        _capture(service, service.touched_before(call), send_fetch)
        output = _recorded(service, call, send_real)
        _capture(service, service.touched_after(call, output), send_fetch)
        return held[-1]

    return send


def _httpx_async_send(service: RestService) -> transports.HttpxAsyncSend:
    async def send(
        module: Any,
        original: Any,
        client: Any,
        request: Any,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> Any:
        url = str(request.url)
        if _in_sandbox(service, request.method, url):
            call = call_of(service, request.method, url, _httpx_body(request))
            return _httpx_response(
                module, run_in_sandbox(service, cast(RestCall, call)), request
            )
        if not _owned(service, url) or not _should_record(service):
            return await original(client, request, *args, **kwargs)
        call = call_of(service, request.method, url, _httpx_body(request))
        if call is None:
            return await original(client, request, *args, **kwargs)

        async def send_fetch(fetch: Fetch) -> dict[str, Any]:
            response = await original(
                client, _httpx_fetch(client, request, service, fetch)
            )
            await response.aread()
            return answer_of(response.status_code, response.content)

        await _capture_async(service, service.touched_before(call), send_fetch)
        response = await original(client, request, *args, **kwargs)
        await response.aread()
        output = _recorded(
            service, call, lambda: answer_of(response.status_code, response.content)
        )
        await _capture_async(service, service.touched_after(call, output), send_fetch)
        return response

    return send


def _refuses(service: RestService) -> transports.Refuses:
    def refuses(host: str, path: str, method: str) -> None:
        if service.claims(host, path) and sandbox_on(service):
            _refused(service, f"{method} {host}{path}")

    return refuses


def _putrequest(service: RestService) -> transports.PutRequest:
    def putrequest(host: str, method: str, url: str) -> None:
        path = transports.request_path(url)
        if service.claims(host, path) and sandbox_on(service):
            _refused(service, f"{method} {host}{path}")

    return putrequest


def register(service: RestService) -> None:
    transports.register(
        transports.Route(
            service=service.sandbox_name,
            marker=service.marker,
            owns=service.hosts,
            requests_send=_requests_send(service),
            httpx_send=_httpx_send(service),
            httpx_async_send=_httpx_async_send(service),
            putrequest=_putrequest(service),
            refuses=_refuses(service),
        )
    )
    patch_points.expect(
        service.sandbox_name,
        [
            transports.REQUESTS_SEND,
            *transports.HTTPX_SENDS,
            transports.PUTREQUEST,
            transports.AIOHTTP_REQUEST,
        ],
    )


def install(service: RestService) -> None:
    transports.install(service.sandbox_name)
