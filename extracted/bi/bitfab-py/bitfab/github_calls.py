from __future__ import annotations

import base64
import contextlib
import datetime
import http.client
import json
import os
import re
import sys
import threading
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import requests
from requests.structures import CaseInsensitiveDict

from bitfab import patch_points, service_calls, transports, whole_objects
from bitfab.github_sandbox import (
    GITHUB_SANDBOX_NAME,
    READ_WHOLE_OBJECT,
    REF_READ_TIMEOUT_SECONDS,
    TOKEN_ENV,
    PullSource,
    answer_github_request,
    make_upstream,
    pull_target,
    read_pull_at_head,
    read_whole_pull,
    record_github_refs,
    recording_reader,
    state_from_snapshot,
)
from bitfab.integration_fixture import (
    extract_integration_fixtures,
    has_integration_fixture,
)
from bitfab.redaction import redact_fields
from bitfab.sandbox import SANDBOX_FIXTURE_PREFIX

PATCHED_MARKER = "_bitfab_github_patched"
INTEGRATION = "github"
GITHUB_API_HOSTS = frozenset({"api.github.com"})
GITHUB_UPLOAD_HOSTS = frozenset({"uploads.github.com"})
GITHUB_DOMAIN = "github.com"
MAX_RECORDED_BODY_BYTES = 1024 * 1024
RESULT_HEADERS = ("Content-Type", "Link")
SNAPSHOT_FIXTURE = f"{SANDBOX_FIXTURE_PREFIX}{GITHUB_SANDBOX_NAME}"
MAX_REMEMBERED_TRACES = 10_000
ANY_ACCEPT = "*/*"
PULL_HEAD = "pullHead"
WHOLE_PULL = "pull"
WHOLE_READ = "read"
ARCHIVE_PATH = re.compile(r"^/(?:tarball|zipball)(?:/|$)")
REPO_PREFIX = re.compile(r"^/repos/(?P<owner>[^/]+)/(?P<name>[^/]+)(?P<rest>/.*)?$")
REPO_ROUTES: tuple[tuple[str, str, str], ...] = (
    ("GET", r"", "github.repos.get"),
    ("GET", r"/contents(?:/.*)?", "github.contents.get"),
    ("PUT", r"/contents/.+", "github.contents.put"),
    ("DELETE", r"/contents/.+", "github.contents.delete"),
    ("GET", r"/readme(?:/.*)?", "github.readme.get"),
    ("GET", r"/git/trees/.+", "github.git.trees.get"),
    ("POST", r"/git/trees", "github.git.trees.create"),
    ("GET", r"/git/blobs/.+", "github.git.blobs.get"),
    ("POST", r"/git/blobs", "github.git.blobs.create"),
    ("GET", r"/git/commits/.+", "github.git.commits.get"),
    ("POST", r"/git/commits", "github.git.commits.create"),
    ("GET", r"/commits", "github.commits.list"),
    ("GET", r"/commits/.+?/statuses", "github.statuses.list"),
    ("GET", r"/commits/.+?/status", "github.status.get"),
    ("GET", r"/commits/.+?/check-runs", "github.checks.listForRef"),
    ("GET", r"/commits/.+", "github.commits.get"),
    ("GET", r"/compare/.+", "github.compare.get"),
    ("GET", r"/(?:tarball|zipball)(?:/.*)?", "github.archive.get"),
    ("GET", r"/branches", "github.branches.list"),
    ("GET", r"/branches/.+", "github.branches.get"),
    ("GET", r"/tags", "github.tags.list"),
    ("GET", r"/git/ref/.+", "github.git.refs.get"),
    ("GET", r"/git/(?:matching-refs|refs)(?:/.*)?", "github.git.refs.list"),
    ("POST", r"/git/refs", "github.git.refs.create"),
    ("PATCH", r"/git/refs/.+", "github.git.refs.update"),
    ("DELETE", r"/git/refs/.+", "github.git.refs.delete"),
    ("GET", r"/pulls", "github.pulls.list"),
    ("GET", r"/pulls/\d+(?:/.*)?", "github.pulls.get"),
    ("POST", r"/pulls", "github.pulls.create"),
    ("GET", r"/issues", "github.issues.list"),
    ("GET", r"/issues/\d+(?:/.*)?", "github.issues.get"),
    ("GET", r"/issues/comments/\d+", "github.issues.comments.get"),
    ("POST", r"/issues/\d+/comments", "github.issues.comments.create"),
    ("PATCH", r"/issues/comments/\d+", "github.issues.comments.update"),
    ("POST", r"/pulls/\d+/comments", "github.pulls.comments.create"),
    ("POST", r"/pulls/\d+/reviews", "github.pulls.reviews.create"),
    ("POST", r"/statuses/[0-9a-f]{40}", "github.statuses.create"),
    ("POST", r"/check-runs", "github.checks.create"),
    ("PATCH", r"/check-runs/\d+", "github.checks.update"),
    ("GET", r"/check-runs/\d+", "github.checks.get"),
)
TOP_ROUTES: tuple[tuple[str, str, str], ...] = (
    ("GET", r"/search/code", "github.search.code"),
    (
        "POST",
        r"/app/installations/[^/]+/access_tokens",
        "github.app.installation_token.create",
    ),
)
OTHER_OPERATION = "github.other"
SECRET_FIELDS = frozenset(
    {
        "token",
        "access_token",
        "client_secret",
        "webhook_secret",
        "pem",
        "encoded_jit_config",
        "secret",
    }
)

_lock = threading.Lock()


class GitHubCallRefusedError(service_calls.ServiceCallHeldBackError):
    pass


_snapshot_tried: set[str] = set()
_recorded_states: dict[str, dict[str, Any]] = {}


def operation_name(method: str, path: str) -> str:
    verb = method.upper()
    found = REPO_PREFIX.match(path)
    routes, rest = (
        (REPO_ROUTES, found.group("rest") or "") if found else (TOP_ROUTES, path)
    )
    rest = rest.rstrip("/") if rest != "/" else ""
    return next(
        (
            name
            for route_verb, pattern, name in routes
            if route_verb == verb and re.fullmatch(pattern, rest)
        ),
        OTHER_OPERATION,
    )


def repo_of(path: str) -> str | None:
    found = REPO_PREFIX.match(path)
    return f"{found.group('owner')}/{found.group('name')}" if found else None


def _body(request: Any) -> Any:
    body = getattr(request, "body", None)
    if body is None or body in (b"", ""):
        return None
    if isinstance(body, bytes):
        with contextlib.suppress(UnicodeDecodeError):
            body = body.decode("utf-8")
    if isinstance(body, str):
        with contextlib.suppress(ValueError):
            return json.loads(body)
    return None


def _accept(request: Any) -> dict[str, str]:
    accept = str((getattr(request, "headers", None) or {}).get("Accept") or "")
    wants_other = accept and "json" not in accept and accept != "*/*"
    return {"accept": accept} if wants_other else {}


def request_params(request: Any) -> dict[str, Any]:
    parsed = urlsplit(request.url)
    query = {
        name: values[0] if len(values) == 1 else values
        for name, values in parse_qs(parsed.query, keep_blank_values=True).items()
    }
    return {
        "method": str(request.method or "GET").upper(),
        "path": parsed.path or "/",
        "query": query,
        "body": _body(request),
        "repo": repo_of(parsed.path or "/"),
        **_accept(request),
    }


def request_token(request: Any) -> str | None:
    header = str((getattr(request, "headers", None) or {}).get("Authorization") or "")
    scheme, _, value = header.partition(" ")
    if scheme.lower() in ("token", "bearer") and value:
        return value.strip()
    if scheme.lower() == "basic" and value:
        with contextlib.suppress(ValueError, UnicodeDecodeError):
            _, _, password = base64.b64decode(value).decode("utf-8").partition(":")
            return password or None
    return None


def _result_headers(response: Any) -> dict[str, str]:
    return {
        name: response.headers[name]
        for name in RESULT_HEADERS
        if name in response.headers
    }


def _size(response: Any) -> int | None:
    with contextlib.suppress(TypeError, ValueError):
        return int(response.headers.get("Content-Length"))
    return None


def response_result(response: Any, streamed: bool) -> dict[str, Any]:
    status = int(response.status_code)
    headers = _result_headers(response)
    omitted = {"status": status, "headers": headers, "bodyOmitted": True}
    if streamed:
        return {**omitted, "size": _size(response)}
    content = response.content or b""
    is_json = "json" in str(response.headers.get("Content-Type") or "").lower()
    if not content:
        return {"status": status, "headers": headers, "json": None}
    if not is_json or len(content) > MAX_RECORDED_BODY_BYTES:
        return {**omitted, "size": len(content)}
    try:
        return {"status": status, "headers": headers, "json": json.loads(content)}
    except ValueError:
        return {**omitted, "size": len(content)}


def without_secrets(recorded: dict[str, Any]) -> dict[str, Any]:
    if recorded.get("json") is None:
        return recorded
    return {**recorded, "json": redact_fields(recorded["json"], SECRET_FIELDS)}


def _content(result: dict[str, Any]) -> bytes:
    if isinstance(result.get("file"), str):
        return Path(result["file"]).read_bytes()
    if result.get("json") is not None:
        return json.dumps(result["json"]).encode("utf-8")
    if isinstance(result.get("text"), str):
        return result["text"].encode("utf-8")
    return b""


def response_from_result(result: Any, request: Any) -> requests.Response:
    if not isinstance(result, dict) or not isinstance(result.get("status"), int):
        raise TypeError(
            "A GitHub call answered during a scenario run must return "
            '{"status": int, "headers": {...}, "json": ...}; got '
            f"{type(result).__name__}."
        )
    response = requests.Response()
    response.status_code = result["status"]
    response.headers = CaseInsensitiveDict(result.get("headers") or {})
    if result.get("json") is not None and "Content-Type" not in response.headers:
        response.headers["Content-Type"] = "application/json; charset=utf-8"
    response._content = _content(result)
    response._content_consumed = True
    response.url = request.url
    response.request = request
    response.encoding = "utf-8"
    response.reason = http.client.responses.get(result["status"], "")
    response.elapsed = datetime.timedelta(0)
    return response


def _recording_client_present() -> bool:
    return any(
        service_calls._records(client, INTEGRATION)
        for client in service_calls._alive_clients()
    )


def _should_capture(repo: str | None) -> bool:
    if repo is None or service_calls.holds_back(INTEGRATION):
        return False
    client = sys.modules.get("bitfab.client")
    if (
        client is None
        or not client._get_span_stack()
        or not _recording_client_present()
    ):
        return False
    root = client._trace_root_span_context()
    if root is None or has_integration_fixture(root, SNAPSHOT_FIXTURE):
        return False
    trace_id = str(root.get("traceId"))
    with _lock:
        if trace_id in _snapshot_tried:
            return False
        if len(_snapshot_tried) >= MAX_REMEMBERED_TRACES:
            _snapshot_tried.clear()
        _snapshot_tried.add(trace_id)
    return True


def capture_snapshot(repo: str | None, request: Any) -> None:
    with contextlib.suppress(Exception):
        if _should_capture(repo) and repo is not None:
            record_github_refs(
                [repo], token=request_token(request), _timeout=REF_READ_TIMEOUT_SECONDS
            )


def _read_whole_pull_for(params: dict[str, Any], request: Any) -> Any:
    repo = params.get("repo")
    found = REPO_PREFIX.match(str(params.get("path") or ""))
    if params.get("method") != "GET" or not isinstance(repo, str) or found is None:
        return None
    target = pull_target(
        found.group("rest") or "", request.headers.get("Accept") or ANY_ACCEPT
    )
    if target is None:
        return None
    source = PullSource(
        upstream=make_upstream(
            request_token(request) or os.environ.get(TOKEN_ENV), None, None
        ),
        name=repo,
        base=f"/repos/{repo}",
    )
    number, sha, _ = target
    if number is None:
        if not whole_objects.claim(PULL_HEAD, f"{repo}@{sha}"):
            return None
        number = read_pull_at_head(source, sha or "")
        if number is None:
            return None
    if not whole_objects.claim(WHOLE_PULL, f"{repo}#{number}"):
        return None
    return repo, number, read_whole_pull(source, number)


def _save_recorded(root: dict[str, Any], change: Any) -> None:
    trace_id = str(root.get("traceId"))
    with _lock:
        if (
            trace_id not in _recorded_states
            and len(_recorded_states) >= MAX_REMEMBERED_TRACES
        ):
            _recorded_states.clear()
        state = _recorded_states.setdefault(
            trace_id, {"wholePulls": {}, "readAnswers": {}}
        )
        change(state)
        snapshot = (extract_integration_fixtures(root) or {}).get(SNAPSHOT_FIXTURE)
        saved = {**(snapshot if isinstance(snapshot, dict) else {}), **state}
    service_calls.save_recorded_sandbox_state(
        INTEGRATION, GITHUB_SANDBOX_NAME, trace_id, json.loads(json.dumps(saved))
    )


def _recorded_pulls(root: dict[str, Any]) -> dict[str, Any]:
    with _lock:
        held = _recorded_states.get(str(root.get("traceId"))) or {}
        return json.loads(json.dumps(held.get("wholePulls") or {}))


def _answers_for_read(
    params: dict[str, Any], request: Any, root: dict[str, Any]
) -> dict[str, Any] | None:
    found = REPO_PREFIX.match(str(params.get("path") or ""))
    if params.get("method") != "GET" or found is None:
        return None
    if ARCHIVE_PATH.match(found.group("rest") or ""):
        return None
    query = json.dumps(params.get("query") or {}, sort_keys=True)
    key = f"{params.get('accept') or ANY_ACCEPT} {params['path']} {query}"
    if not whole_objects.claim(WHOLE_READ, key):
        return None
    snapshot = (extract_integration_fixtures(root) or {}).get(SNAPSHOT_FIXTURE)
    state = state_from_snapshot(
        {
            **(snapshot if isinstance(snapshot, dict) else {}),
            "wholePulls": _recorded_pulls(root),
        }
    )
    answers: dict[str, Any] = {}
    upstream = make_upstream(
        request_token(request) or os.environ.get(TOKEN_ENV), None, None, True
    )
    reading = replace(
        upstream, reader=recording_reader(upstream.reader, answers), cached=False
    )
    answer_github_request(state, reading, params)
    return answers


def save_whole_reads(params: dict[str, Any], request: Any) -> None:
    with contextlib.suppress(Exception):
        client = sys.modules.get("bitfab.client")
        root = client._trace_root_span_context() if client is not None else None
        if root is None or not service_calls.records_part(
            INTEGRATION,
            service_calls.WHOLE_OBJECTS,
            service_calls.recording_mode(INTEGRATION) == READ_WHOLE_OBJECT,
        ):
            return
        read = _read_whole_pull_for(params, request)
        if read is not None:
            repo, number, pull = read
            _save_recorded(
                root,
                lambda state: (
                    state["wholePulls"].setdefault(repo, {}).update({number: pull})
                ),
            )
        answers = _answers_for_read(params, request, root)
        if answers:
            _save_recorded(root, lambda state: state["readAnswers"].update(answers))


def _refused(what: str) -> GitHubCallRefusedError:
    return service_calls.refuse(
        GitHubCallRefusedError(
            f"{what} was refused during a scenario run so it never reaches GitHub: the "
            "GitHub sandbox is on, and it answers calls to "
            f"{', '.join(sorted(GITHUB_API_HOSTS))} made with requests only, "
            "refusing GitHub calls made with httpx or aiohttp."
        )
    )


def _refuse_unreadable(url: str) -> None:
    if GITHUB_DOMAIN in url.lower() and service_calls.sandbox_on(GITHUB_SANDBOX_NAME):
        raise _refused(f"A request to {url}")


def _refuse_elsewhere(host: str, path: str, method: str) -> None:
    if (
        service_calls.sandboxing()
        and host in GITHUB_API_HOSTS | GITHUB_UPLOAD_HOSTS
        and service_calls.sandbox_on(GITHUB_SANDBOX_NAME)
    ):
        raise _refused(f"{method} {host}{path}")


def _goes_to_github_api(request: Any) -> bool:
    if not service_calls.sandboxing():
        host = None
        with contextlib.suppress(Exception):
            host = urlsplit(request.url).hostname
        return host in GITHUB_API_HOSTS
    host = service_calls.normal_host(urlsplit(request.url).hostname)
    if host in GITHUB_UPLOAD_HOSTS and service_calls.sandbox_on(GITHUB_SANDBOX_NAME):
        raise _refused(f"{request.method} {host}{urlsplit(request.url).path}")
    return host in GITHUB_API_HOSTS


def _send(original: Any, session: Any, request: Any, kwargs: dict[str, Any]) -> Any:
    if not _goes_to_github_api(request) or not service_calls.is_recorded(INTEGRATION):
        return original(session, request, **kwargs)
    params = request_params(request)
    capture_snapshot(params["repo"], request)
    save_whole_reads(params, request)
    held: list[Any] = []

    def send_to_github() -> dict[str, Any]:
        response = original(session, request, **kwargs)
        held.append(response)
        return without_secrets(response_result(response, bool(kwargs.get("stream"))))

    result = service_calls.run(
        service_calls.ServiceCall(
            integration=INTEGRATION,
            method=operation_name(params["method"], params["path"]),
            params={**params, "body": redact_fields(params["body"], SECRET_FIELDS)},
            send=send_to_github,
            request=request,
        )
    )
    if held:
        return held[-1]
    return response_from_result(result, request)


def _is_github_domain(host: str) -> bool:
    return host == GITHUB_DOMAIN or host.endswith(f".{GITHUB_DOMAIN}")


ROUTE = transports.Route(
    service=GITHUB_SANDBOX_NAME,
    marker=PATCHED_MARKER,
    owns=_is_github_domain,
    requests_send=_send,
    unreadable_url=_refuse_unreadable,
    refuses=_refuse_elsewhere,
)
transports.register(ROUTE)
patch_points.expect(
    GITHUB_SANDBOX_NAME, [transports.REQUESTS_SEND, *transports.WATCHED_ELSEWHERE]
)


def _patched_send(original: Any) -> Any:
    return transports.wrap_requests_send(original, ROUTE)


def install() -> None:
    transports.install(GITHUB_SANDBOX_NAME)
