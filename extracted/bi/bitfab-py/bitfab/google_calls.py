from __future__ import annotations

import contextlib
import datetime
import functools
import hashlib
import inspect
import json
import re
import sys
import threading
import weakref
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from bitfab import patch_points, service_calls, transports, whole_objects
from bitfab.client_patching import PatchingFinder
from bitfab.patch_points import PatchPoint
from bitfab.recorded_states import update_recorded_state

HTTP_MODULE = "googleapiclient.http"
CREDENTIALS_MODULE = "google.oauth2.credentials"
PATCHED_MARKER = "_bitfab_google_patched"
GOOGLE_API_DOMAIN = "googleapis.com"
SHARED_API_HOST = f"www.{GOOGLE_API_DOMAIN}"
ALLOWED_METHODS = {
    "HttpRequest": frozenset(
        {"execute", "add_response_callback", "to_json", "from_json", "null_postproc"}
    ),
    "BatchHttpRequest": frozenset({"execute", "add"}),
    "MediaIoBaseDownload": frozenset(),
}
HTTP_ERROR_KEY = "__bitfabHttpError"
REPLAY_TOKEN = "bitfab-replay-token"
SERVICES = {"gmail": ("gmail", "Gmail")}
EXECUTE_PARAMS = ("http", "num_retries")
EXECUTE_POINT = PatchPoint(HTTP_MODULE, "HttpRequest", "execute")
BATCH_EXECUTE_POINT = PatchPoint(HTTP_MODULE, "BatchHttpRequest", "execute")
HELD_SCOPE_PREFIXES = (
    "https://www.googleapis.com/auth/gmail.",
    "https://mail.google.com/",
)
IDENTITY_SCOPES = frozenset(
    {
        "openid",
        "email",
        "profile",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
    }
)
_PATH_PREFIX = re.compile(r"^/?(?:upload/)?(?P<service>[a-z0-9]+)/(?P<version>v[^/]+)/")
_SHARED_API_PATH = re.compile(r"^/(?:upload/|batch/)?(?P<service>[a-z0-9]+)/")
_TEMPLATE_PARAM = re.compile(r"\{\+?([A-Za-z0-9_]+)\}")

_lock = threading.Lock()
_methods: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
_replaced_tokens: list[tuple[weakref.ReferenceType[Any], Any, Any]] = []
CREDENTIAL_PARAM = "credential"
GMAIL_READ_REAL_WRITE_FAKE = "read-real-write-fake"
GMAIL_PROFILE_METHOD = "gmail.users.getProfile"
GMAIL_ACCOUNT_LOOKUP = "gmail-account"


def request_credentials(request: Any = None) -> Any:
    current = service_calls.current_call()
    chosen = request if request is not None else getattr(current, "request", None)
    http = getattr(chosen, "http", None)
    return getattr(http, "credentials", None)


def credential_fingerprint(credentials: Any) -> str | None:
    secret = getattr(credentials, "refresh_token", None) or getattr(
        credentials, "token", None
    )
    if not isinstance(secret, str) or not secret or secret == REPLAY_TOKEN:
        return None
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()[:16]


def _walk_methods(resource: dict[str, Any], into: dict[str, dict[str, Any]]) -> None:
    for method in (resource.get("methods") or {}).values():
        if isinstance(method, dict) and method.get("id"):
            into[method["id"]] = method
    for child in (resource.get("resources") or {}).values():
        if isinstance(child, dict):
            _walk_methods(child, into)


def _methods_for(service: str, version: str) -> dict[str, dict[str, Any]]:
    key = (service, version)
    if key in _methods:
        return _methods[key]
    found: dict[str, dict[str, Any]] = {}
    with contextlib.suppress(Exception):
        from_cache = sys.modules.get("googleapiclient.discovery_cache")
        if from_cache is None:
            __import__("googleapiclient.discovery_cache")
            from_cache = sys.modules["googleapiclient.discovery_cache"]
        document = from_cache.get_static_doc(service, version)
        if document:
            _walk_methods(json.loads(document), found)
    _methods[key] = found
    return found


def _path_params(template: str, path: str) -> dict[str, str]:
    pattern = (
        "^/?"
        + _TEMPLATE_PARAM.sub(
            lambda match: (
                f"(?P<{match.group(1)}>.+)"
                if template[match.start() + 1] == "+"
                else f"(?P<{match.group(1)}>[^/]+)"
            ),
            re.escape(template)
            .replace(r"\{", "{")
            .replace(r"\}", "}")
            .replace(r"\+", "+"),
        )
        + "$"
    )
    matched = re.match(pattern, path.removeprefix("/upload"))
    if matched is None:
        return {}
    return {name: unquote(value) for name, value in matched.groupdict().items()}


def _body(request: Any) -> Any:
    body = getattr(request, "body", None)
    if body is None or body == "":
        return None
    if isinstance(body, bytes):
        with contextlib.suppress(UnicodeDecodeError):
            body = body.decode("utf-8")
    if isinstance(body, str):
        with contextlib.suppress(ValueError):
            return json.loads(body)
    return body


def request_params(request: Any) -> tuple[str, str, dict[str, Any]] | None:
    method_id = getattr(request, "methodId", None)
    uri = getattr(request, "uri", None)
    if not isinstance(method_id, str) or not isinstance(uri, str):
        return None
    prefix = method_id.split(".", 1)[0]
    if prefix not in SERVICES:
        return None
    parsed = urlparse(uri)
    found = _PATH_PREFIX.match(parsed.path)
    method = (
        _methods_for(found.group("service"), found.group("version")).get(method_id)
        if found
        else None
    ) or {}
    declared = method.get("parameters") or {}
    params: dict[str, Any] = dict(_path_params(method.get("path") or "", parsed.path))
    for name, values in parse_qs(parsed.query).items():
        if name in {"alt", "prettyPrint"}:
            continue
        repeated = (declared.get(name) or {}).get("repeated", False)
        params[name] = values if repeated else values[-1]
    body = _body(request)
    if body is not None:
        params["body"] = body
    return method_id, prefix, params


class SandboxedCallRefusedError(service_calls.ServiceCallHeldBackError):
    pass


def might_reach_sandboxed_service(request: Any) -> bool:
    method_id = getattr(request, "methodId", None)
    if isinstance(method_id, str) and method_id.split(".", 1)[0] in SERVICES:
        return True
    uri = getattr(request, "uri", None)
    if not isinstance(uri, str):
        return True
    parsed = urlparse(uri)
    host = (parsed.hostname or "").lower().rstrip(".")
    if any(host.startswith(f"{prefix}.") for prefix in SERVICES):
        return True
    if host != GOOGLE_API_DOMAIN and not host.endswith(f".{GOOGLE_API_DOMAIN}"):
        return False
    found = _PATH_PREFIX.match(parsed.path)
    if found is None:
        return host == SHARED_API_HOST
    return found.group("service") in SERVICES


def refused(what: str) -> SandboxedCallRefusedError:
    labels = ", ".join(label for _, label in SERVICES.values())
    return service_calls.refuse(
        SandboxedCallRefusedError(
            f"{what} was refused during a scenario run so nothing reaches the real "
            f"{labels} account. The {labels} sandbox only answers "
            "HttpRequest.execute() and BatchHttpRequest.execute() for the API "
            "methods it knows, and refuses every other way googleapiclient could "
            "send a request, and Gmail calls made with requests, httpx or "
            "aiohttp. Make the call with .execute() on a request built from the "
            "service object."
        )
    )


def sandbox_on() -> bool:
    return any(service_calls.sandbox_on(label) for _, label in SERVICES.values())


def refuse_if_sandboxed(requests: Any, what: str) -> None:
    if not service_calls.sandboxing() or not sandbox_on():
        return
    if any(might_reach_sandboxed_service(request) for request in requests):
        raise refused(what)


def http_error(request: Any, error: dict[str, Any]) -> Exception:
    from_errors = sys.modules.get("googleapiclient.errors")
    httplib2 = sys.modules.get("httplib2")
    status = int(error.get("code") or 500)
    content = json.dumps({"error": error}).encode("utf-8")
    if from_errors is None or httplib2 is None:
        return RuntimeError(f"Google API error {status}: {error.get('message')}")
    response = httplib2.Response({"status": status})
    response.reason = error.get("status") or ""
    return from_errors.HttpError(response, content, uri=getattr(request, "uri", None))


def _address(value: Any) -> str | None:
    return value if isinstance(value, str) and "@" in value else None


def _account_address(
    request: Any, method_id: str, params: dict[str, Any], result: Any
) -> str | None:
    found = _address(params.get("userId"))
    if found is None and method_id == GMAIL_PROFILE_METHOD and isinstance(result, dict):
        found = _address(result.get("emailAddress"))
    if found is None:
        found = _address(getattr(request_credentials(request), "account", None))
    return found


def _add_account(holder: dict[str, Any], address: str, credential: str | None) -> None:
    boxes = holder["state"]["mailboxes"]
    existing = next(
        (b for b in boxes if b["emailAddress"].lower() == address.lower()), None
    )
    if existing is None:
        boxes.append({"emailAddress": address, "credential": credential})
    elif existing.get("credential") is None:
        existing["credential"] = credential


def _save_account(
    request: Any, method_id: str, params: dict[str, Any], result: Any
) -> None:
    with contextlib.suppress(Exception):
        if not service_calls.records_part("gmail", service_calls.ACCOUNTS, False):
            return
        client = service_calls.recording_client("gmail")
        trace_id = whole_objects.current_trace_id()
        address = _account_address(request, method_id, params, result)
        if client is None or trace_id is None or address is None:
            return
        credential = params.get(CREDENTIAL_PARAM)
        if not whole_objects.claim(
            GMAIL_ACCOUNT_LOOKUP, f"{address.lower()}:{credential}"
        ):
            return
        sandbox = SERVICES["gmail"][1]
        update_recorded_state(
            trace_id,
            sandbox,
            lambda: {
                "state": {
                    "mode": GMAIL_READ_REAL_WRITE_FAKE,
                    "mailboxes": [],
                }
            },
            lambda holder: _add_account(holder, address, credential),
            lambda holder: json.loads(json.dumps(holder["state"])),
            lambda state, version: client.http_client.send_sandbox_store_write(
                trace_id, sandbox, state, version
            ),
        )


def _run_request(
    request: Any, method_id: str, prefix: str, params: dict[str, Any], send: Any
) -> Any:
    fingerprint = credential_fingerprint(request_credentials(request))
    if fingerprint is not None:
        params[CREDENTIAL_PARAM] = fingerprint
    result = None
    try:
        result = service_calls.run(
            service_calls.ServiceCall(
                integration=SERVICES[prefix][0],
                method=method_id,
                params=params,
                send=send,
                request=request,
            )
        )
    finally:
        _save_account(request, method_id, params, result)
    if isinstance(result, dict) and isinstance(result.get(HTTP_ERROR_KEY), dict):
        raise http_error(request, result[HTTP_ERROR_KEY])
    return result


def _parsed(request: Any) -> tuple[str, str, dict[str, Any]] | None:
    with contextlib.suppress(Exception):
        return request_params(request)
    return None


def _patched_execute(original: Any) -> Any:
    @functools.wraps(original)
    def execute(self: Any, *args: Any, **kwargs: Any) -> Any:
        parsed = _parsed(self)
        if parsed is None or len(args) > len(EXECUTE_PARAMS):
            refuse_if_sandboxed([self], "HttpRequest.execute()")
            return original(self, *args, **kwargs)
        kwargs = {**dict(zip(EXECUTE_PARAMS, args)), **kwargs}
        return _run_request(self, *parsed, lambda: original(self, **kwargs))

    setattr(execute, PATCHED_MARKER, True)
    return execute


def _send_batch(original: Any, batch: Any, http: Any) -> dict[str, tuple[Any, Any]]:
    outcomes: dict[str, tuple[Any, Any]] = {}
    callbacks, callback = batch._callbacks, batch._callback

    def capture(request_id: str, response: Any, exception: Any) -> None:
        outcomes[request_id] = (response, exception)

    batch._callbacks = {request_id: capture for request_id in batch._order}
    batch._callback = None
    try:
        original(batch, http)
    finally:
        batch._callbacks, batch._callback = callbacks, callback
    return outcomes


def _sent(outcome: tuple[Any, Any]) -> Any:
    response, exception = outcome
    if exception is not None:
        raise exception
    return response


def _never_sent(method_id: str) -> Any:
    def send() -> Any:
        raise service_calls.refuse(
            service_calls.ServiceCallHeldBackError(
                f"{method_id} was held back: it was part of a batched request "
                "during a scenario run, and batched Gmail calls never reach Google."
            )
        )

    return send


def _answer(request: Any, http: Any, outcome: tuple[Any, Any] | None) -> Any:
    parsed = _parsed(request)
    if parsed is None:
        return request.execute(http=http) if outcome is None else _sent(outcome)
    send = _never_sent(parsed[0]) if outcome is None else lambda: _sent(outcome)
    return _run_request(request, *parsed, send)


def _patched_batch_execute(original: Any) -> Any:
    @functools.wraps(original)
    def execute(self: Any, http: Any = None) -> Any:
        requests = getattr(self, "_requests", None) or {}
        if not any(_parsed(request) is not None for request in requests.values()):
            refuse_if_sandboxed(requests.values(), "BatchHttpRequest.execute()")
            return original(self, http)
        if http is None:
            http = next((r.http for r in requests.values() if r is not None), None)
        outcomes = (
            {}
            if service_calls.holds_back("gmail")
            else _send_batch(original, self, http)
        )
        http_error_type = getattr(
            sys.modules.get("googleapiclient.errors"), "HttpError", ()
        )
        for request_id in list(self._order):
            response, exception = None, None
            try:
                response = _answer(requests[request_id], http, outcomes.get(request_id))
            except http_error_type as error:
                exception = error
            for callback in (self._callbacks.get(request_id), self._callback):
                if callback is not None:
                    callback(request_id, response, exception)
        return None

    setattr(execute, PATCHED_MARKER, True)
    return execute


def _requests_of(owner: str, instance: Any) -> list[Any]:
    if owner == "BatchHttpRequest":
        return list((getattr(instance, "_requests", None) or {}).values())
    if owner == "MediaIoBaseDownload":
        return [getattr(instance, "_request", None)]
    return [instance]


def _refusing(owner: str, name: str, original: Any) -> Any:
    @functools.wraps(original)
    def method(self: Any, *args: Any, **kwargs: Any) -> Any:
        if service_calls.sandboxing():
            refuse_if_sandboxed(_requests_of(owner, self), f"{owner}.{name}()")
        return original(self, *args, **kwargs)

    setattr(method, PATCHED_MARKER, True)
    return method


def _refusing_unbound(owner: str, name: str, original: Any) -> Any:
    @functools.wraps(original)
    def method(*args: Any, **kwargs: Any) -> Any:
        if service_calls.sandboxing() and sandbox_on():
            raise refused(f"{owner}.{name}()")
        return original(*args, **kwargs)

    setattr(method, PATCHED_MARKER, True)
    return method


def refuse_unknown_methods(cls: Any) -> None:
    owner = cls.__name__
    allowed = ALLOWED_METHODS.get(owner, frozenset())
    for name in dir(cls):
        if name.startswith("_") or name in allowed:
            continue
        raw = inspect.getattr_static(cls, name)
        if isinstance(raw, (staticmethod, classmethod)):
            inner = raw.__func__
            if not getattr(inner, PATCHED_MARKER, False):
                setattr(cls, name, type(raw)(_refusing_unbound(owner, name, inner)))
        elif inspect.isfunction(raw) and not getattr(raw, PATCHED_MARKER, False):
            setattr(cls, name, _refusing(owner, name, raw))


def only_held_scopes(credentials: Any) -> bool:
    scopes = getattr(credentials, "granted_scopes", None) or getattr(
        credentials, "scopes", None
    )
    if not scopes:
        return False
    if isinstance(scopes, str):
        scopes = scopes.split()
    api_scopes = [s for s in scopes if s not in IDENTITY_SCOPES]
    return bool(api_scopes) and all(
        s.startswith(HELD_SCOPE_PREFIXES) for s in api_scopes
    )


def _use_replay_token(credentials: Any) -> None:
    with _lock:
        if credentials.token != REPLAY_TOKEN:
            _replaced_tokens.append(
                (weakref.ref(credentials), credentials.token, credentials.expiry)
            )
        credentials.token = REPLAY_TOKEN
        credentials.expiry = datetime.datetime.utcnow() + datetime.timedelta(hours=1)


def restore_replaced_tokens() -> None:
    with _lock:
        if service_calls.replay_item_is_running():
            return
        while _replaced_tokens:
            reference, token, expiry = _replaced_tokens.pop()
            credentials = reference()
            if credentials is not None and credentials.token == REPLAY_TOKEN:
                credentials.token = token
                credentials.expiry = expiry


def _patched_refresh(original: Any) -> Any:
    @functools.wraps(original)
    def refresh(self: Any, request: Any) -> Any:
        if not service_calls.held_back_in_context("gmail") or not only_held_scopes(
            self
        ):
            return original(self, request)
        _use_replay_token(self)
        return None

    setattr(refresh, PATCHED_MARKER, True)
    return refresh


def patch_module(module: Any) -> None:
    with _lock:
        if getattr(module, "__name__", "") == HTTP_MODULE:
            patch_points.patch_attribute(
                EXECUTE_POINT,
                getattr(module, "HttpRequest", None),
                PATCHED_MARKER,
                _patched_execute,
            )
            patch_points.patch_attribute(
                BATCH_EXECUTE_POINT,
                getattr(module, "BatchHttpRequest", None),
                PATCHED_MARKER,
                _patched_batch_execute,
            )
            for owner in ALLOWED_METHODS:
                found = getattr(module, owner, None)
                if isinstance(found, type):
                    refuse_unknown_methods(found)
        if getattr(module, "__name__", "") == CREDENTIALS_MODULE:
            cls = getattr(module, "Credentials", None)
            refresh = getattr(cls, "refresh", None)
            if (
                cls is not None
                and refresh
                and not getattr(refresh, PATCHED_MARKER, False)
            ):
                cls.refresh = _patched_refresh(refresh)


_finder = PatchingFinder(
    lambda name: name in {HTTP_MODULE, CREDENTIALS_MODULE}, patch_module
)


def _owns_host(host: str) -> bool:
    return host == SHARED_API_HOST or any(
        host.startswith(f"{prefix}.") and host.endswith(f".{GOOGLE_API_DOMAIN}")
        for prefix in SERVICES
    )


def _reaches_sandboxed_service(host: str, path: str) -> bool:
    if host != SHARED_API_HOST:
        return _owns_host(host)
    found = _SHARED_API_PATH.match(path)
    return found is not None and found.group("service") in SERVICES


def _refuse_elsewhere(host: str, path: str, method: str) -> None:
    if (
        service_calls.sandboxing()
        and _reaches_sandboxed_service(host, path)
        and sandbox_on()
    ):
        raise refused(f"{method} {host}{path}")


for _, label in SERVICES.values():
    patch_points.expect(
        label,
        [
            EXECUTE_POINT,
            BATCH_EXECUTE_POINT,
            transports.REQUESTS_SEND,
            *transports.WATCHED_ELSEWHERE,
        ],
    )
    transports.register(
        transports.Route(
            service=label,
            marker=PATCHED_MARKER,
            owns=_owns_host,
            refuses=_refuse_elsewhere,
        )
    )


def install() -> None:
    _finder.install()
    for name in (HTTP_MODULE, CREDENTIALS_MODULE):
        module = sys.modules.get(name)
        if module is not None:
            with contextlib.suppress(Exception):
                patch_module(module)
