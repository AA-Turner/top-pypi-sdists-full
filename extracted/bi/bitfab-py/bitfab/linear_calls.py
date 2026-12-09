from __future__ import annotations

import contextlib
import copy
import functools
import json
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import requests
from requests.structures import CaseInsensitiveDict

from bitfab import patch_points, service_calls, transports, whole_objects
from bitfab.linear_sandbox import (
    ISSUE,
    LINEAR_INTEGRATION,
    LINEAR_SANDBOX_NAME,
    LINEAR_SPAN_PREFIX,
    LinearCallRefusedError,
    LinearRecording,
    issue_ids_created,
    issue_ids_read,
    issue_ids_written,
    operation_span_name,
    record_call,
    record_whole_issue,
)
from bitfab.linear_whole import run_reads, run_reads_async, whole_issue_reads
from bitfab.recorded_states import update_recorded_state
from bitfab.redaction import redact_fields
from bitfab.sandbox import current_session

PATCHED_MARKER = "_bitfab_linear_patched"
LINEAR_API_HOST = "api.linear.app"
LINEAR_DOMAIN = "linear.app"
GRAPHQL_PATH = "/graphql"
REQUEST_KEYS = ("query", "variables", "operationName")
SECRET_FIELDS = frozenset({"secret"})


def _is_linear_host(host: str | None) -> bool:
    return host == LINEAR_API_HOST


def _is_linear_domain(host: str) -> bool:
    return host == LINEAR_DOMAIN or host.endswith(f".{LINEAR_DOMAIN}")


def _answers_during_replay(raw_host: str | None, path: str) -> bool:
    host = service_calls.normal_host(raw_host)
    if not _is_linear_domain(host):
        return False
    if service_calls.replaying_without_context():
        raise service_calls.held_back_without_context(f"A request to {host}{path}")
    if not service_calls.sandbox_on(LINEAR_SANDBOX_NAME):
        return False
    if not _is_linear_host(host) or path.rstrip("/") != GRAPHQL_PATH:
        raise _refused(f"{host}{path}")
    return True


def _parsed_json(body: Any) -> Any:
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


def graphql_params(url: str, body: Any) -> dict[str, Any]:
    parsed = _parsed_json(body)
    if not isinstance(parsed, dict):
        parsed = dict(parse_qsl(urlsplit(url).query))
        if isinstance(parsed.get("variables"), str):
            parsed["variables"] = _parsed_json(parsed["variables"])
    return {
        key: redact_fields(parsed[key], SECRET_FIELDS)
        for key in REQUEST_KEYS
        if parsed.get(key) is not None
    }


def _refused(where: str) -> LinearCallRefusedError:
    return service_calls.refuse(
        LinearCallRefusedError(
            f"A request to {where} was held back during replay so it never "
            "reaches Linear: the Linear sandbox is on, and it answers GraphQL "
            f"requests to {LINEAR_API_HOST}{GRAPHQL_PATH} made with requests or "
            "httpx only, and refuses the rest."
        )
    )


def run_linear_call(params: dict[str, Any]) -> Any:
    session = current_session()
    client = getattr(session, "client", None)
    name = operation_span_name(params)
    if client is None:
        raise service_calls.refuse(
            service_calls.ServiceCallHeldBackError(
                f"{name} was held back during replay: no Bitfab client is set up."
            )
        )
    call = service_calls.ServiceCall(
        integration=LINEAR_INTEGRATION,
        method=name,
        params=params,
        send=lambda: None,
    )
    current = service_calls._current.set(call)
    try:
        return service_calls._traced_call(client, name)(**params)
    finally:
        service_calls._current.reset(current)


def _save_to_store(change: Callable[[LinearRecording], None]) -> None:
    client = service_calls.recording_client(LINEAR_INTEGRATION)
    trace_id = whole_objects.current_trace_id()
    if client is None or trace_id is None:
        return
    update_recorded_state(
        trace_id,
        LINEAR_SANDBOX_NAME,
        LinearRecording,
        change,
        lambda recording: copy.deepcopy(recording.state),
        lambda state, version: client.http_client.send_sandbox_store_write(
            trace_id, LINEAR_SANDBOX_NAME, state, version
        ),
    )


def _save_call(params: dict[str, Any], output: Any) -> None:
    _save_to_store(lambda recording: record_call(recording, params, output))


def _save_whole_issue(issue_id: str, output: Any) -> None:
    if output is not None:
        _save_to_store(
            lambda recording: record_whole_issue(recording, issue_id, output)
        )


def _records_whole_issues() -> bool:
    return service_calls.records_part(
        LINEAR_INTEGRATION, service_calls.WHOLE_OBJECTS, True
    )


def _capture_whole_issues(ids: list[str], fetch: Any) -> None:
    if not _records_whole_issues():
        return
    for issue_id in ids:
        _save_whole_issue(
            issue_id,
            whole_objects.capture(
                LINEAR_INTEGRATION,
                LINEAR_SPAN_PREFIX,
                ISSUE,
                issue_id,
                functools.partial(fetch, issue_id),
            ),
        )


def _skip_created(params: dict[str, Any], output: Any) -> None:
    for issue_id in issue_ids_created(params, output):
        whole_objects.claim(ISSUE, issue_id)


def record_linear_call(params: dict[str, Any], send: Any, fetch_whole: Any) -> Any:
    _capture_whole_issues(issue_ids_written(params), fetch_whole)
    output = service_calls.run(
        service_calls.ServiceCall(
            integration=LINEAR_INTEGRATION,
            method=operation_span_name(params),
            params=params,
            send=lambda: redact_fields(send(), SECRET_FIELDS),
        )
    )
    _save_call(params, output)
    _skip_created(params, output)
    _capture_whole_issues(issue_ids_read(params, output), fetch_whole)
    return output


def _should_record() -> bool:
    return not service_calls.replaying() and service_calls.is_recorded(
        LINEAR_INTEGRATION
    )


def _requests_response(answer: Any, request: Any) -> requests.Response:
    response = requests.Response()
    response.status_code = 200
    response.headers = CaseInsensitiveDict(
        {"Content-Type": "application/json; charset=utf-8"}
    )
    response._content = json.dumps(answer).encode("utf-8")
    response._content_consumed = True
    response.url = request.url
    response.request = request
    response.encoding = "utf-8"
    response.reason = "OK"
    return response


def _requests_send(
    original: Any, session: Any, request: Any, kwargs: dict[str, Any]
) -> Any:
    parsed = urlsplit(request.url)
    if service_calls.sandboxing():
        if not _answers_during_replay(parsed.hostname, parsed.path):
            return original(session, request, **kwargs)
        answer = run_linear_call(graphql_params(request.url, request.body))
        return _requests_response(answer, request)
    if not _is_linear_host(parsed.hostname):
        return original(session, request, **kwargs)
    if parsed.path.rstrip("/") != GRAPHQL_PATH or not _should_record():
        return original(session, request, **kwargs)
    held: list[Any] = []

    def send_to_linear() -> Any:
        response = original(session, request, **kwargs)
        held.append(response)
        return _parsed_json(response.content)

    def send_whole(body: dict[str, Any]) -> Any:
        whole = request.copy()
        whole.prepare_body(data=None, files=None, json=body)
        return _parsed_json(original(session, whole, **kwargs).content)

    def fetch_whole(issue_id: str) -> Any:
        return run_reads(whole_issue_reads(issue_id), send_whole)

    record_linear_call(
        graphql_params(request.url, request.body), send_to_linear, fetch_whole
    )
    return held[-1]


def _httpx_body(request: Any) -> Any:
    with contextlib.suppress(Exception):
        return request.content
    return None


def _httpx_response(module: Any, answer: Any, request: Any) -> Any:
    return module.Response(200, json=answer, request=request)


def _whole_httpx_request(client: Any, request: Any, body: dict[str, Any]) -> Any:
    headers = {
        name: value
        for name, value in request.headers.items()
        if name.lower() not in ("content-length", "content-type")
    }
    return client.build_request("POST", request.url, headers=headers, json=body)


def _httpx_send(
    module: Any,
    original: Any,
    client: Any,
    request: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> Any:
    url = request.url
    if service_calls.sandboxing():
        if not _answers_during_replay(url.host, url.path):
            return original(client, request, *args, **kwargs)
        answer = run_linear_call(graphql_params(str(url), _httpx_body(request)))
        return _httpx_response(module, answer, request)
    if not _is_linear_host(url.host):
        return original(client, request, *args, **kwargs)
    if url.path.rstrip("/") != GRAPHQL_PATH or not _should_record():
        return original(client, request, *args, **kwargs)
    held: list[Any] = []

    def send_to_linear() -> Any:
        response = original(client, request, *args, **kwargs)
        response.read()
        held.append(response)
        return _parsed_json(response.content)

    def send_whole(body: dict[str, Any]) -> Any:
        response = original(client, _whole_httpx_request(client, request, body))
        response.read()
        return _parsed_json(response.content)

    def fetch_whole(issue_id: str) -> Any:
        return run_reads(whole_issue_reads(issue_id), send_whole)

    record_linear_call(
        graphql_params(str(url), _httpx_body(request)), send_to_linear, fetch_whole
    )
    return held[-1]


async def _capture_whole_issues_async(ids: list[str], fetch: Any) -> None:
    if not _records_whole_issues():
        return
    for issue_id in ids:
        if not whole_objects.claim(ISSUE, issue_id):
            continue
        with contextlib.suppress(Exception):
            answer = await fetch(issue_id)
            _save_whole_issue(
                issue_id,
                whole_objects.record(
                    LINEAR_INTEGRATION,
                    LINEAR_SPAN_PREFIX,
                    ISSUE,
                    issue_id,
                    lambda answer=answer: answer,
                ),
            )


async def _httpx_async_send(
    module: Any,
    original: Any,
    client: Any,
    request: Any,
    args: tuple[Any, ...],
    kwargs: dict[str, Any],
) -> Any:
    url = request.url
    if service_calls.sandboxing():
        if not _answers_during_replay(url.host, url.path):
            return await original(client, request, *args, **kwargs)
        answer = run_linear_call(graphql_params(str(url), _httpx_body(request)))
        return _httpx_response(module, answer, request)
    if not _is_linear_host(url.host):
        return await original(client, request, *args, **kwargs)
    if url.path.rstrip("/") != GRAPHQL_PATH or not _should_record():
        return await original(client, request, *args, **kwargs)

    async def send_whole(body: dict[str, Any]) -> Any:
        response = await original(client, _whole_httpx_request(client, request, body))
        await response.aread()
        return _parsed_json(response.content)

    async def fetch_whole(issue_id: str) -> Any:
        return await run_reads_async(whole_issue_reads(issue_id), send_whole)

    params = graphql_params(str(url), _httpx_body(request))
    await _capture_whole_issues_async(issue_ids_written(params), fetch_whole)
    response = await original(client, request, *args, **kwargs)
    await response.aread()
    output = service_calls.run(
        service_calls.ServiceCall(
            integration=LINEAR_INTEGRATION,
            method=operation_span_name(params),
            params=params,
            send=lambda: redact_fields(_parsed_json(response.content), SECRET_FIELDS),
        )
    )
    _save_call(params, output)
    _skip_created(params, output)
    await _capture_whole_issues_async(issue_ids_read(params, output), fetch_whole)
    return response


def _refuse_elsewhere(host: str, path: str, method: str) -> None:
    if service_calls.sandboxing() and _answers_during_replay(host, path):
        raise _refused(f"{host}{path}")


def _check_putrequest(host: str, method: str, url: str) -> None:
    if (
        service_calls.sandboxing()
        and _is_linear_domain(host)
        and service_calls.sandbox_on(LINEAR_SANDBOX_NAME)
    ):
        raise _refused(f"{host}{transports.request_path(url)}")


transports.register(
    transports.Route(
        service=LINEAR_SANDBOX_NAME,
        marker=PATCHED_MARKER,
        owns=_is_linear_domain,
        requests_send=_requests_send,
        httpx_send=_httpx_send,
        httpx_async_send=_httpx_async_send,
        putrequest=_check_putrequest,
        refuses=_refuse_elsewhere,
    )
)
patch_points.expect(
    LINEAR_SANDBOX_NAME,
    [
        transports.REQUESTS_SEND,
        *transports.HTTPX_SENDS,
        transports.PUTREQUEST,
        transports.AIOHTTP_REQUEST,
    ],
)


def install() -> None:
    transports.install(LINEAR_SANDBOX_NAME)
