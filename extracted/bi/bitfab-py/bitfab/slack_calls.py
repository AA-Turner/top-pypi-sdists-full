from __future__ import annotations

import asyncio
import contextlib
import functools
import json
import sys
import threading
import time
from email.parser import BytesParser
from email.policy import HTTP
from typing import Any
from urllib.parse import parse_qsl, urlsplit

import requests
from requests.structures import CaseInsensitiveDict

from bitfab import patch_points, service_calls, transports, whole_objects
from bitfab.client_patching import PatchingFinder
from bitfab.patch_points import PatchPoint
from bitfab.sandbox import current_session
from bitfab.slack_sandbox import (
    DEFAULT_API_URL,
    FROM_TRACE_MODES,
    MAX_RATE_LIMIT_RETRIES,
    MAX_RATE_LIMIT_WAIT_SECONDS,
    READ_REAL_WRITE_FAKE,
    SLACK_INTEGRATION,
    SLACK_SANDBOX_NAME,
    SLACK_SPAN_PREFIX,
    WEBHOOK_METHOD,
    SlackCallAccess,
    SlackCallRefusedError,
    read_whole,
    reading_slack,
    touched_objects,
    urllib_transport,
)

SYNC_CLIENT_MODULE = "slack_sdk.web.base_client"
ASYNC_CLIENT_MODULE = "slack_sdk.web.async_base_client"
SYNC_WEBHOOK_MODULE = "slack_sdk.webhook.client"
ASYNC_WEBHOOK_MODULE = "slack_sdk.webhook.async_client"
PATCHED_MODULES = frozenset(
    {
        SYNC_CLIENT_MODULE,
        ASYNC_CLIENT_MODULE,
        SYNC_WEBHOOK_MODULE,
        ASYNC_WEBHOOK_MODULE,
    }
)
PATCHED_MARKER = "_bitfab_slack_patched"
API_PATH = "/api/"
UPLOAD_HOST = "files.slack.com"
UPLOAD_PATH = "/upload/"
HOOKS_HOST = "hooks.slack.com"
SECRET_KEYS = frozenset(
    {
        "access_token",
        "refresh_token",
        "token",
        "client_secret",
        "bot_access_token",
        "id_token",
    }
)
SECRET_HOLDERS = {
    "authed_user": SECRET_KEYS,
    "bot": SECRET_KEYS,
    "incoming_webhook": SECRET_KEYS | {"url"},
    "credentials": SECRET_KEYS | {"signing_secret", "verification_token"},
}
DOWNLOAD_HTTP_METHODS = frozenset({"GET", "HEAD"})

_lock = threading.Lock()


def _slack_sandbox() -> Any:
    session = current_session()
    return session.find_named(SLACK_SANDBOX_NAME) if session is not None else None


def slack_sandbox_on() -> bool:
    if _slack_sandbox() is not None:
        return True
    if service_calls.replaying_without_context():
        raise service_calls.held_back_without_context("A Slack call")
    return False


def _is_file_download(host: str | None, path: str, http_method: str) -> bool:
    return (
        host == UPLOAD_HOST
        and not path.startswith(UPLOAD_PATH)
        and http_method.upper() in DOWNLOAD_HTTP_METHODS
    )


def _download_passes(host: str | None, path: str, http_method: str) -> bool:
    if not _is_file_download(host, path, http_method):
        return False
    sandbox = _slack_sandbox()
    if sandbox is not None and sandbox.mode in FROM_TRACE_MODES:
        raise service_calls.refuse(
            SlackCallRefusedError(
                f"A download of {host}{path} was held back during replay: the "
                f"Slack sandbox runs in {sandbox.mode} mode, and the original trace "
                "recorded no file contents to answer it with. Replay with "
                f'sandboxes={{"slack": "{READ_REAL_WRITE_FAKE}"}} to download '
                "the real file."
            )
        )
    return True


def downloads_from(host: str) -> bool:
    sandbox = _slack_sandbox()
    return (
        service_calls.normal_host(host) == UPLOAD_HOST
        and sandbox is not None
        and sandbox.mode not in FROM_TRACE_MODES
    )


def downloads(host: str, http_method: str, url: str) -> bool:
    return downloads_from(host) and _is_file_download(
        service_calls.normal_host(host), transports.request_path(url), http_method
    )


def _is_slack_host(host: str | None) -> bool:
    return host == "slack.com" or bool(host and host.endswith(".slack.com"))


def _host_of(host: str | None) -> str | None:
    return service_calls.normal_host(host) if service_calls.sandboxing() else host


def _bearer(headers: Any) -> str | None:
    header = str((headers or {}).get("Authorization") or "")
    scheme, _, value = header.partition(" ")
    return value.strip() if scheme.lower() == "bearer" and value.strip() else None


def run_slack_call(
    method: str, params: dict[str, Any], access: SlackCallAccess
) -> dict[str, Any]:
    session = current_session()
    client = getattr(session, "client", None)
    if client is None:
        raise service_calls.refuse(
            service_calls.ServiceCallHeldBackError(
                f"{method} was held back during replay: no Bitfab client is set up."
            )
        )
    given = {name: value for name, value in params.items() if value is not None}
    token = given.get("token") or access.token
    sent = _without_secrets(given)
    name = f"{SLACK_SPAN_PREFIX}{method}"
    call = service_calls.ServiceCall(
        integration=SLACK_INTEGRATION,
        method=name,
        params=sent,
        send=lambda: None,
        request=SlackCallAccess(token=token, api_url=access.api_url),
    )
    current = service_calls._current.set(call)
    try:
        return service_calls._traced_call(client, name)(**sent)
    finally:
        service_calls._current.reset(current)


def _parsed_body(body: Any) -> Any:
    if isinstance(body, (bytes, bytearray)):
        body = body.decode("utf-8", "replace")
    if isinstance(body, str):
        with contextlib.suppress(ValueError):
            return json.loads(body)
        return None
    return body if isinstance(body, dict) else None


def _without_secrets(value: Any) -> Any:
    if not isinstance(value, dict):
        return value
    kept = {name: item for name, item in value.items() if name not in SECRET_KEYS}
    for holder, secrets in SECRET_HOLDERS.items():
        if isinstance(kept.get(holder), dict):
            kept[holder] = {
                name: item for name, item in kept[holder].items() if name not in secrets
            }
    return kept


def whole_read_transport(
    url: str, token: str, params: dict[str, Any]
) -> tuple[int, float | None, Any]:
    return urllib_transport(url, token, params)


def _whole_reader(token: str, api_url: str | None) -> Any:
    base = api_url or DEFAULT_API_URL
    base = base if base.endswith("/") else f"{base}/"

    def read(method: str, params: dict[str, Any]) -> dict[str, Any]:
        attempt = 0
        while True:
            status, retry_after, body = whole_read_transport(
                f"{base}{method}", token, params
            )
            if status == 429 and attempt < MAX_RATE_LIMIT_RETRIES:
                attempt += 1
                time.sleep(min(retry_after or 1.0, MAX_RATE_LIMIT_WAIT_SECONDS))
                continue
            if isinstance(body, dict):
                return body
            return {"ok": False, "error": f"http_{status}"}

    return read


def _capture_whole(
    method: str, params: dict[str, Any], access: SlackCallAccess, answer: Any
) -> None:
    token = access.token or params.get("token")
    if not isinstance(token, str) or not token:
        return
    if not service_calls.records_part(
        SLACK_INTEGRATION, service_calls.WHOLE_OBJECTS, False
    ):
        return
    read = _whole_reader(token, access.api_url)
    for kind, object_id in touched_objects(method, params, answer):
        whole_objects.capture(
            SLACK_INTEGRATION,
            SLACK_SPAN_PREFIX,
            kind,
            object_id,
            lambda kind=kind, object_id=object_id: _without_secrets(
                read_whole(kind, object_id, read, time.time())
            ),
        )


def record_slack_call(
    method: str,
    params: dict[str, Any],
    access: SlackCallAccess,
    send: Any,
) -> Any:
    sent = _without_secrets(
        {name: value for name, value in params.items() if value is not None}
    )
    answered: list[Any] = []

    def send_and_scrub() -> Any:
        answer = send()
        answered.append(answer)
        return _without_secrets(answer)

    result = service_calls.run(
        service_calls.ServiceCall(
            integration=SLACK_INTEGRATION,
            method=f"{SLACK_SPAN_PREFIX}{method}",
            params=sent,
            send=send_and_scrub,
            request=access,
        )
    )
    if answered:
        with contextlib.suppress(Exception):
            _capture_whole(method, params, access, answered[-1])
    return answered[-1] if answered else result


def _client_access(client: Any, args: dict[str, Any]) -> SlackCallAccess:
    return SlackCallAccess(
        token=_bearer(args.get("headers")) or getattr(client, "token", None),
        api_url=getattr(client, "base_url", None),
    )


def _method_of(url: str, base_url: str | None) -> str | None:
    address = url.split("?", 1)[0]
    if base_url and address.startswith(base_url):
        return address[len(base_url) :]
    return None


def _client_params(args: dict[str, Any]) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for name in ("params", "data", "json"):
        if isinstance(args.get(name), dict):
            params.update(args[name])
    return {
        name: value
        for name, value in params.items()
        if isinstance(value, (str, int, float, bool, list, dict))
    }


def _client_answer(
    client: Any, url: str, args: dict[str, Any]
) -> dict[str, Any] | None:
    method = _method_of(url, getattr(client, "base_url", None))
    if method is None:
        return None
    return run_slack_call(method, _client_params(args), _client_access(client, args))


def _recorded_sync_request(
    original: Any, client: Any, url: str, args: dict[str, Any]
) -> Any:
    method = _method_of(url, getattr(client, "base_url", None))
    if method is None:
        return original(client, url=url, args=args)
    held: list[Any] = []

    def send() -> Any:
        response = original(client, url=url, args=args)
        held.append(response)
        return _parsed_body(
            response.get("body") if isinstance(response, dict) else None
        )

    record_slack_call(method, _client_params(args), _client_access(client, args), send)
    return held[-1]


def _patched_sync_request(original: Any) -> Any:
    @functools.wraps(original)
    def perform(self: Any, *, url: str, args: dict[str, Any]) -> dict[str, Any]:
        if not slack_sandbox_on():
            if service_calls.replaying() or not service_calls.is_recorded(
                SLACK_INTEGRATION
            ):
                return original(self, url=url, args=args)
            return _recorded_sync_request(original, self, url, args)
        answer = _client_answer(self, url, args)
        return {
            "status": 200,
            "headers": {},
            "body": json.dumps(answer or {"ok": True}),
        }

    setattr(perform, PATCHED_MARKER, True)
    return perform


def _upload_host(kwargs: dict[str, Any]) -> str | None:
    return urlsplit(str(kwargs.get("url") or "")).hostname or UPLOAD_HOST


def _patched_sync_upload(original: Any, result_type: Any) -> Any:
    @functools.wraps(original)
    def upload(self: Any, **kwargs: Any) -> Any:
        if not slack_sandbox_on():
            return original(self, **kwargs)
        return result_type(status=200, body="OK")

    setattr(upload, PATCHED_MARKER, True)
    return upload


def _patched_async_request(original: Any) -> Any:
    @functools.wraps(original)
    async def request(
        self: Any, *, http_verb: str, api_url: str, req_args: dict[str, Any]
    ) -> dict[str, Any]:
        if not slack_sandbox_on():
            response = await original(
                self, http_verb=http_verb, api_url=api_url, req_args=req_args
            )
            method = _method_of(api_url, getattr(self, "base_url", None))
            if (
                method is not None
                and not service_calls.replaying()
                and service_calls.is_recorded(SLACK_INTEGRATION)
            ):
                answered = response.get("data") if isinstance(response, dict) else None
                record_slack_call(
                    method,
                    _client_params(req_args),
                    _client_access(self, req_args),
                    lambda: answered,
                )
            return response
        answer = await asyncio.to_thread(_client_answer, self, api_url, req_args)
        return {"data": answer or {"ok": True}, "headers": {}, "status_code": 200}

    setattr(request, PATCHED_MARKER, True)
    return request


def _patched_async_upload(original: Any, result_type: Any) -> Any:
    @functools.wraps(original)
    async def upload(self: Any, **kwargs: Any) -> Any:
        if not slack_sandbox_on():
            return await original(self, **kwargs)
        return result_type(status=200, body="OK")

    setattr(upload, PATCHED_MARKER, True)
    return upload


def _patch_method(module: str, owner: str, cls: Any, name: str, wrap: Any) -> None:
    patch_points.patch_attribute(
        PatchPoint(module, owner, name), cls, PATCHED_MARKER, wrap
    )


def _request_params(request: Any) -> dict[str, Any]:
    params: dict[str, Any] = dict(
        parse_qsl(urlsplit(request.url).query, keep_blank_values=True)
    )
    body = getattr(request, "body", None)
    content_type = str((request.headers or {}).get("Content-Type") or "")
    if "multipart/form-data" in content_type.lower():
        if isinstance(body, str):
            body = body.encode("utf-8")
        if isinstance(body, bytes):
            params.update(_multipart_fields(body, content_type))
        return params
    if isinstance(body, bytes):
        with contextlib.suppress(UnicodeDecodeError):
            body = body.decode("utf-8")
    if not isinstance(body, str) or body == "":
        return params
    content_type = content_type.lower()
    if "json" in content_type:
        with contextlib.suppress(ValueError):
            parsed = json.loads(body)
            if isinstance(parsed, dict):
                params.update(parsed)
        return params
    params.update(parse_qsl(body, keep_blank_values=True))
    return params


def _multipart_fields(body: bytes, content_type: str) -> dict[str, str]:
    message = BytesParser(policy=HTTP).parsebytes(
        f"Content-Type: {content_type}\r\n\r\n".encode() + body
    )
    if not message.is_multipart():
        return {}
    fields: dict[str, str] = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not isinstance(name, str) or part.get_filename() is not None:
            continue
        content = part.get_payload(decode=True)
        if isinstance(content, bytes):
            fields[name] = _decoded_text(content, part.get_content_charset())
    return fields


def _decoded_text(content: bytes, charset: str | None) -> str:
    try:
        return content.decode(charset or "utf-8", "replace")
    except LookupError:
        return content.decode("utf-8", "replace")


def _requests_response(answer: dict[str, Any], request: Any) -> requests.Response:
    return _plain_response(
        json.dumps(answer), "application/json; charset=utf-8", request
    )


def _plain_response(content: str, content_type: str, request: Any) -> requests.Response:
    response = requests.Response()
    response.status_code = 200
    response.headers = CaseInsensitiveDict({"Content-Type": content_type})
    response._content = content.encode("utf-8")
    response._content_consumed = True
    response.url = request.url
    response.request = request
    response.encoding = "utf-8"
    response.reason = "OK"
    return response


def _requests_send(
    original: Any, session: Any, request: Any, kwargs: dict[str, Any]
) -> Any:
    if reading_slack.get():
        return original(session, request, **kwargs)
    parsed = urlsplit(request.url)
    host = _host_of(parsed.hostname)
    if not _is_slack_host(host):
        return original(session, request, **kwargs)
    if not parsed.path.startswith(API_PATH):
        http_method = str(request.method or "GET")
        if not slack_sandbox_on() or _download_passes(host, parsed.path, http_method):
            return original(session, request, **kwargs)
        return _outside_api_answer(request, host)
    access = SlackCallAccess(
        token=_bearer(request.headers),
        api_url=f"{parsed.scheme}://{parsed.netloc}{API_PATH}",
    )
    method = parsed.path[len(API_PATH) :]
    if not slack_sandbox_on():
        if service_calls.replaying() or not service_calls.is_recorded(
            SLACK_INTEGRATION
        ):
            return original(session, request, **kwargs)
        held: list[Any] = []

        def send_to_slack() -> Any:
            response = original(session, request, **kwargs)
            held.append(response)
            return _parsed_body(response.content)

        record_slack_call(method, _request_params(request), access, send_to_slack)
        return held[-1]
    answer = run_slack_call(method, _request_params(request), access)
    return _requests_response(answer, request)


def _outside_api_answer(request: Any, host: str | None) -> requests.Response:
    body, content_type = _outside_api(
        host, urlsplit(request.url).path, lambda: _request_params(request)
    )
    return _plain_response(body, content_type, request)


def _outside_api(host: str | None, path: str, params: Any) -> tuple[str, str]:
    if host == UPLOAD_HOST and path.startswith(UPLOAD_PATH):
        return "OK", "text/plain; charset=utf-8"
    if host == HOOKS_HOST:
        hook = path.strip("/").split("/", 1)[0]
        run_slack_call(
            WEBHOOK_METHOD,
            {**params(), "hook": hook},
            SlackCallAccess(),
        )
        return "ok", "text/html"
    raise service_calls.refuse(
        SlackCallRefusedError(
            f"A request to {host}{path} was held back during "
            "replay so it never reaches Slack: the Slack sandbox is on, and it "
            "answers Slack's Web API, incoming webhooks, response_url posts, and "
            "its own file upload addresses only."
        )
    )


def _webhook_answer(url: str, body: Any) -> tuple[str, str]:
    parsed = urlsplit(url)
    return _outside_api(
        service_calls.normal_host(parsed.hostname),
        parsed.path,
        lambda: dict(body) if isinstance(body, dict) else {},
    )


def _patched_webhook(original: Any, response_type: Any) -> Any:
    @functools.wraps(original)
    def perform(self: Any, *, body: Any, headers: Any) -> Any:
        url = str(getattr(self, "url", "") or "")
        if not _is_slack_host(_host_of(urlsplit(url).hostname)) or not (
            slack_sandbox_on()
        ):
            return original(self, body=body, headers=headers)
        answer, content_type = _webhook_answer(url, body)
        return response_type(
            url=url,
            status_code=200,
            body=answer,
            headers={"Content-Type": content_type},
        )

    setattr(perform, PATCHED_MARKER, True)
    return perform


def _patched_async_webhook(original: Any, response_type: Any) -> Any:
    @functools.wraps(original)
    async def perform(self: Any, *, body: Any, headers: Any) -> Any:
        url = str(getattr(self, "url", "") or "")
        if not _is_slack_host(_host_of(urlsplit(url).hostname)) or not (
            slack_sandbox_on()
        ):
            return await original(self, body=body, headers=headers)
        answer, content_type = await asyncio.to_thread(_webhook_answer, url, body)
        return response_type(
            url=url,
            status_code=200,
            body=answer,
            headers={"Content-Type": content_type},
        )

    setattr(perform, PATCHED_MARKER, True)
    return perform


def _refuse_elsewhere(host: str, path: str, method: str) -> None:
    if (
        service_calls.sandboxing()
        and _is_slack_host(host)
        and not reading_slack.get()
        and slack_sandbox_on()
        and not _download_passes(host, path, method)
    ):
        raise service_calls.refuse(
            SlackCallRefusedError(
                f"{host}{path} was held back during replay so it never reaches "
                "Slack: the Slack sandbox is on, and this call was made by a Slack "
                "client the SDK does not answer for. It answers slack_sdk's "
                "WebClient, AsyncWebClient and webhook clients, and requests, and "
                "refuses Slack calls made any other way."
            )
        )


def _check_putrequest(host: str, method: str, url: str) -> None:
    _refuse_elsewhere(host, transports.request_path(url), method)


def patch_module(module: Any) -> None:
    name = getattr(module, "__name__", "")
    with _lock:
        if name == SYNC_CLIENT_MODULE:
            cls = getattr(module, "BaseClient", None)
            result_type = getattr(module, "FileUploadV2Result", None)
            _patch_method(
                name,
                "BaseClient",
                cls,
                "_perform_urllib_http_request",
                _patched_sync_request,
            )
            _patch_method(
                name,
                "BaseClient",
                cls,
                "_upload_file",
                lambda o: _patched_sync_upload(o, result_type),
            )
        elif name == ASYNC_CLIENT_MODULE:
            cls = getattr(module, "AsyncBaseClient", None)
            result_type = getattr(module, "FileUploadV2Result", None)
            _patch_method(
                name, "AsyncBaseClient", cls, "_request", _patched_async_request
            )
            _patch_method(
                name,
                "AsyncBaseClient",
                cls,
                "_upload_file",
                lambda o: _patched_async_upload(o, result_type),
            )
        elif name == SYNC_WEBHOOK_MODULE:
            response_type = getattr(module, "WebhookResponse", None)
            _patch_method(
                name,
                "WebhookClient",
                getattr(module, "WebhookClient", None),
                "_perform_http_request",
                lambda o: _patched_webhook(o, response_type),
            )
        elif name == ASYNC_WEBHOOK_MODULE:
            response_type = getattr(module, "WebhookResponse", None)
            _patch_method(
                name,
                "AsyncWebhookClient",
                getattr(module, "AsyncWebhookClient", None),
                "_perform_http_request",
                lambda o: _patched_async_webhook(o, response_type),
            )


_finder = PatchingFinder(lambda name: name in PATCHED_MODULES, patch_module)
patch_points.expect(
    SLACK_SANDBOX_NAME,
    [
        PatchPoint(SYNC_CLIENT_MODULE, "BaseClient", "_perform_urllib_http_request"),
        PatchPoint(
            SYNC_CLIENT_MODULE,
            "BaseClient",
            "_upload_file",
            needed_by=PatchPoint(
                "slack_sdk.web.client", "WebClient", "files_upload_v2"
            ),
        ),
        PatchPoint(ASYNC_CLIENT_MODULE, "AsyncBaseClient", "_request"),
        PatchPoint(
            ASYNC_CLIENT_MODULE,
            "AsyncBaseClient",
            "_upload_file",
            needed_by=PatchPoint(
                "slack_sdk.web.async_client", "AsyncWebClient", "files_upload_v2"
            ),
        ),
        PatchPoint(SYNC_WEBHOOK_MODULE, "WebhookClient", "_perform_http_request"),
        PatchPoint(ASYNC_WEBHOOK_MODULE, "AsyncWebhookClient", "_perform_http_request"),
        transports.REQUESTS_SEND,
        transports.PUTREQUEST,
        *transports.WATCHED_ELSEWHERE,
    ],
)
transports.register(
    transports.Route(
        service=SLACK_SANDBOX_NAME,
        marker=PATCHED_MARKER,
        owns=_is_slack_host,
        requests_send=_requests_send,
        putrequest=_check_putrequest,
        refuses=_refuse_elsewhere,
    )
)


def install() -> None:
    transports.install(SLACK_SANDBOX_NAME)
    _finder.install()
    for name in PATCHED_MODULES:
        module = sys.modules.get(name)
        if module is not None:
            with contextlib.suppress(Exception):
                patch_module(module)
