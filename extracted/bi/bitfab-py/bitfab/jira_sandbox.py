from __future__ import annotations

import copy
import datetime
import json
import posixpath
import re
from collections.abc import Callable
from typing import Any
from urllib.parse import unquote

from bitfab import service_calls
from bitfab.mock_override import MockOverrideCtx, SpanNodeMeta
from bitfab.rest_calls import (
    Fetch,
    RestCall,
    RestService,
    WholeRead,
    call_from_params,
    install,
    refuse,
    register,
)
from bitfab.sandbox import Sandbox, SandboxStartCtx, sandbox_now
from bitfab.when_no_recording import (
    FAIL,
    checked_when_no_recording,
    fails_unrecorded,
    keep_mark,
    mark_start,
    no_recording_message,
    started_empty,
)
from bitfab.whole_objects import is_whole, mark_whole

JIRA_SANDBOX_NAME = "Jira"
JIRA_INTEGRATION = "jira"
JIRA_SPAN_PREFIX = "jira."
RECORDED = "recorded"
READ_WHOLE_OBJECT = "test-read-whole-object"
JIRA_MODES = (READ_WHOLE_OBJECT, RECORDED)
ISSUE = "Issue"
SITE_SUFFIX = ".atlassian.net"
GATEWAY_HOST = "api.atlassian.com"
GATEWAY_PREFIX = re.compile(r"^/ex/jira/[^/]+")
SITE_PATH = re.compile(
    r"^/(?:rest|secure|browse|projects|issues|plugins|servicedesk|jira|si|sr"
    r"|gateway/api/(?:ex/)?jira)(?:/|$)"
)
API = r"/rest/api/(?:2|3|latest)"
ROUTES: list[tuple[str, re.Pattern[str], str]] = [
    ("GET", re.compile(rf"^{API}/search(?:/jql)?$"), "search"),
    ("POST", re.compile(rf"^{API}/search(?:/jql)?$"), "search"),
    ("GET", re.compile(rf"^{API}/issue/(?P<issue>[^/]+)$"), "issue.get"),
    ("PUT", re.compile(rf"^{API}/issue/(?P<issue>[^/]+)$"), "issue.edit"),
    (
        "GET",
        re.compile(rf"^{API}/issue/(?P<issue>[^/]+)/comment$"),
        "issue.comment.list",
    ),
    (
        "POST",
        re.compile(rf"^{API}/issue/(?P<issue>[^/]+)/comment$"),
        "issue.comment.add",
    ),
    (
        "GET",
        re.compile(rf"^{API}/issue/(?P<issue>[^/]+)/comment/(?P<comment>[^/]+)$"),
        "issue.comment.get",
    ),
    (
        "PUT",
        re.compile(rf"^{API}/issue/(?P<issue>[^/]+)/comment/(?P<comment>[^/]+)$"),
        "issue.comment.update",
    ),
]
WRITES = frozenset({"issue.edit", "issue.comment.add", "issue.comment.update"})
WHOLE_PAGE_SIZE = 100
ALL_FIELDS = frozenset({"*all", "*navigable"})
STATE_KEYS = ("issues", "issueKeys", "comments", "searches", "reads", "wholeObjects")
API_VERSION = re.compile(r"^/rest/api/(2|3|latest)/")


class JiraNotRecordedError(service_calls.ServiceCallHeldBackError):
    pass


class JiraModeError(ValueError):
    pass


def _empty_state(mode: str = RECORDED) -> dict[str, Any]:
    return {
        "mode": mode,
        "issues": {},
        "issueKeys": {},
        "comments": {},
        "searches": {},
        "reads": {},
        "wholeObjects": {},
        "viewer": None,
        "readsFromTrace": [],
        "writes": [],
    }


def owns_jira(host: str | None, path: str) -> bool:
    if host is None:
        return False
    if host == GATEWAY_HOST:
        return GATEWAY_PREFIX.match(path) is not None
    return host.endswith(SITE_SUFFIX) and path.startswith("/rest/api/")


def jira_host(host: str) -> bool:
    return host == GATEWAY_HOST or host.endswith(SITE_SUFFIX)


def _decoded(path: str) -> str:
    text = path
    for _ in range(4):
        decoded = unquote(text)
        if decoded == text:
            break
        text = decoded
    return text.replace("\\", "/")


def _segments(path: str) -> list[str]:
    return [segment.split(";", 1)[0] for segment in _decoded(path).split("/")]


def _normal_path(path: str) -> str:
    joined = re.sub("/+", "/", "/" + "/".join(_segments(path)))
    normal = posixpath.normpath(joined)
    return f"{normal}/" if joined.endswith("/") and normal != "/" else normal


def held_back_by_jira(host: str, path: str) -> bool:
    candidates = (path, _normal_path(path))
    if host == GATEWAY_HOST:
        return any(GATEWAY_PREFIX.match(candidate) for candidate in candidates)
    if not host.endswith(SITE_SUFFIX):
        return False
    return path == "" or any(SITE_PATH.match(candidate) for candidate in candidates)


def local_path(path: str) -> str:
    return GATEWAY_PREFIX.sub("", path, count=1)


def _match(method: str, path: str) -> tuple[str, dict[str, str]] | None:
    for wanted, pattern, operation in ROUTES:
        found = pattern.match(path)
        if wanted == method and found is not None:
            return operation, found.groupdict()
    return None


def route(method: str, path: str) -> str | None:
    matched = _match(method, path)
    if matched is not None:
        return matched[0]
    return "read" if method == "GET" and path.startswith("/rest/api/") else None


def api_version(path: str) -> str:
    found = API_VERSION.match(path)
    return "3" if found is not None and found.group(1) == "3" else "2"


def _parts(call: RestCall) -> dict[str, str]:
    matched = _match(call.method, call.path)
    return matched[1] if matched else {}


def _key_of(state: dict[str, Any], wanted: str) -> str:
    return state["issueKeys"].get(wanted, wanted.upper())


def _search_args(call: RestCall) -> dict[str, Any]:
    given = call.body if call.method == "POST" and isinstance(call.body, dict) else {}
    return {**call.query, **given}


def _read_key(call: RestCall) -> str:
    if call.operation == "search":
        return json.dumps(
            {"path": call.path, "args": _search_args(call)}, sort_keys=True
        )
    return json.dumps(
        {"path": call.path, "query": call.query, "body": call.body}, sort_keys=True
    )


def _remember_keys(state: dict[str, Any], issues: Any) -> None:
    for issue in issues if isinstance(issues, list) else []:
        if isinstance(issue, dict) and issue.get("id") and issue.get("key"):
            state["issueKeys"][str(issue["id"])] = str(issue["key"])


def record_call(state: dict[str, Any], call: RestCall, output: Any) -> None:
    if call.operation in WRITES or not isinstance(output, dict):
        return
    body = output.get("body")
    if call.operation == "search":
        _remember_keys(state, (body or {}).get("issues"))
        state["searches"].setdefault(_read_key(call), copy.deepcopy(output))
        return
    if call.operation == "issue.get" and isinstance(body, dict):
        _remember_keys(state, [body])
    if call.path.endswith("/myself") and output.get("status") == 200:
        state["viewer"] = copy.deepcopy(body)
    state["reads"].setdefault(_read_key(call), copy.deepcopy(output))


def _store_whole(state: dict[str, Any], whole: Any, details: dict[str, Any]) -> None:
    if not isinstance(whole, dict) or not isinstance(whole.get("issue"), dict):
        return
    issue = whole["issue"]
    key = str(issue.get("key") or "")
    if not key or is_whole(state, ISSUE, key):
        return
    _remember_keys(state, [issue])
    state["issues"][key] = copy.deepcopy(issue)
    state["comments"][key] = copy.deepcopy(whole.get("comments") or [])
    mark_whole(state, ISSUE, key, details)


def record_whole(state: dict[str, Any], _kind: str, touched: str, whole: Any) -> None:
    version = touched.split("/", 1)[0]
    _store_whole(state, whole, {"source": "trace", "api": version})


def _touched(call: RestCall, key: str) -> tuple[str, str]:
    return (ISSUE, f"{api_version(call.path)}/{key}")


def touched_before(call: RestCall) -> list[tuple[str, str]]:
    issue = _parts(call).get("issue")
    return [_touched(call, issue)] if call.operation in WRITES and issue else []


def touched_after(call: RestCall, output: Any) -> list[tuple[str, str]]:
    if call.operation in WRITES or not isinstance(output, dict):
        return []
    if output.get("status") != 200:
        return []
    body = output.get("body")
    if call.operation == "search" and isinstance(body, dict):
        return [
            _touched(call, str(issue["key"]))
            for issue in body.get("issues") or []
            if isinstance(issue, dict) and issue.get("key")
        ]
    issue = _parts(call).get("issue")
    if issue and isinstance(body, dict) and call.operation == "issue.get":
        return [_touched(call, str(body.get("key") or issue))]
    return [_touched(call, issue)] if issue else []


def read_whole(_kind: str, touched: str) -> WholeRead:
    version, key = touched.split("/", 1)
    issue = yield Fetch("GET", f"/rest/api/{version}/issue/{key}", {"fields": "*all"})
    if issue.get("status") != 200 or not isinstance(issue.get("body"), dict):
        return None
    found = issue["body"]
    comments: list[Any] = []
    while True:
        page = yield Fetch(
            "GET",
            f"/rest/api/{version}/issue/{found['key']}/comment",
            {"startAt": str(len(comments)), "maxResults": str(WHOLE_PAGE_SIZE)},
        )
        body = page.get("body") if page.get("status") == 200 else None
        listed = body.get("comments") if isinstance(body, dict) else None
        if not listed:
            break
        comments.extend(listed)
        if len(comments) >= int(body.get("total") or 0):
            break
    return {"issue": found, "comments": comments}


def _wanted_fields(given: str | None) -> tuple[set[str] | None, set[str]]:
    if not given:
        return None, set()
    names = {name.strip() for name in given.split(",") if name.strip()}
    left_out = {name[1:] for name in names if name.startswith("-")}
    kept = {name for name in names if not name.startswith("-")}
    if not kept or kept & ALL_FIELDS:
        return None, left_out
    return kept, left_out


def _projected(issue: dict[str, Any], given: str | None) -> dict[str, Any]:
    kept, left_out = _wanted_fields(given)
    fields = issue.get("fields") or {}
    shown = {
        name: copy.deepcopy(value)
        for name, value in fields.items()
        if (kept is None or name in kept) and name not in left_out
    }
    return {**copy.deepcopy(issue), "fields": shown}


def _refreshed_search(state: dict[str, Any], recorded: dict[str, Any]) -> Any:
    answer = copy.deepcopy(recorded)
    body = answer.get("body")
    for issue in body.get("issues") or [] if isinstance(body, dict) else []:
        key = str(issue.get("key") or "")
        if not is_whole(state, ISSUE, key):
            continue
        whole = state["issues"][key].get("fields") or {}
        fields = issue.get("fields")
        if isinstance(fields, dict):
            for name in fields:
                if name in whole:
                    fields[name] = copy.deepcopy(whole[name])
    return answer


def _comment_page(state: dict[str, Any], key: str, call: RestCall) -> dict[str, Any]:
    comments = list(state["comments"].get(key) or [])
    if call.query.get("orderBy", "").startswith("-"):
        comments.reverse()
    start = int(call.query.get("startAt") or 0)
    size = int(call.query.get("maxResults") or len(comments) or 1)
    shown = comments[start : start + size]
    return {
        "startAt": start,
        "maxResults": size,
        "total": len(comments),
        "comments": copy.deepcopy(shown),
    }


def _from_whole(state: dict[str, Any], call: RestCall) -> dict[str, Any] | None:
    if call.operation == "search":
        recorded = state["searches"].get(_read_key(call))
        return None if recorded is None else _refreshed_search(state, recorded)
    parts = _parts(call)
    key = _key_of(state, parts.get("issue", ""))
    if not parts.get("issue") or not _holds(state, key, call):
        return None
    if call.operation == "issue.get":
        return {
            "status": 200,
            "body": _projected(state["issues"][key], call.query.get("fields")),
        }
    if call.operation == "issue.comment.list":
        return {"status": 200, "body": _comment_page(state, key, call)}
    if call.operation == "issue.comment.get":
        for comment in state["comments"].get(key) or []:
            if str(comment.get("id")) == parts.get("comment"):
                return {"status": 200, "body": copy.deepcopy(comment)}
        return _jira_error(404, "Can not find a comment for the id.")
    return None


def _holds(state: dict[str, Any], key: str, call: RestCall) -> bool:
    if not is_whole(state, ISSUE, key):
        return False
    details = state["wholeObjects"][ISSUE][key]
    return details.get("api") in (None, api_version(call.path))


def _jira_error(status: int, message: str) -> dict[str, Any]:
    return {"status": status, "body": {"errorMessages": [message], "errors": {}}}


def _not_in_store(call: RestCall) -> dict[str, Any]:
    return _jira_error(
        404,
        f"{call.method} {call.path} found nothing: the Jira sandbox store holds no "
        f'copy of it, and in mode="{READ_WHOLE_OBJECT}" a scenario run never reads from '
        "Jira.",
    )


def _not_recorded(call: RestCall) -> JiraNotRecordedError:
    return JiraNotRecordedError(
        f"The Jira sandbox answers reads from what the original trace recorded, and "
        f"the recording has nothing for {call.method} {call.path}, so it failed the "
        f'call instead of sending it to Jira. In mode="{READ_WHOLE_OBJECT}" it '
        "answers anything the recording has nothing for with Jira's 404, also "
        "without reaching Jira. Record Jira calls on the original run with "
        'Bitfab(integrations={"jira": True}) or BITFAB_ENABLED_INTEGRATIONS=jira, '
        "or seed Jira's state for the trace in a sandbox store."
    )


def _answer_when_empty(call: RestCall) -> dict[str, Any]:
    if call.operation == "search":
        return {
            "status": 200,
            "body": {
                "startAt": 0,
                "maxResults": WHOLE_PAGE_SIZE,
                "total": 0,
                "isLast": True,
                "issues": [],
            },
        }
    return _jira_error(
        404,
        f"{call.method} {call.path} found nothing: the original trace has no "
        "Jira recording, and this run starts from an empty one.",
    )


def _unanswered(state: dict[str, Any], call: RestCall, mode: str) -> dict[str, Any]:
    if fails_unrecorded(state):
        refuse(
            JiraNotRecordedError(
                no_recording_message(
                    JIRA_SANDBOX_NAME,
                    JIRA_INTEGRATION,
                    mode,
                    f"{call.method} {call.path}",
                )
            )
        )
    if started_empty(state):
        return _answer_when_empty(call)
    if mode == RECORDED:
        refuse(_not_recorded(call))
    return _not_in_store(call)


def _now() -> str:
    moment = sandbox_now() or datetime.datetime.now(datetime.timezone.utc)
    return moment.astimezone(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S.000+0000"
    )


def _next_comment_id(state: dict[str, Any]) -> str:
    return str(990_000_000 + len(state["writes"]))


def _write(state: dict[str, Any], call: RestCall, mode: str) -> dict[str, Any]:
    parts = _parts(call)
    key = _key_of(state, parts.get("issue", ""))
    if not _holds(state, key, call):
        return _unanswered(state, call, mode)
    state["writes"].append(
        {
            "operation": call.operation,
            "path": call.path,
            "body": copy.deepcopy(call.body),
        }
    )
    body = call.body if isinstance(call.body, dict) else {}
    now = _now()
    issue = state["issues"][key]
    if call.operation == "issue.comment.add":
        comment = {
            "id": _next_comment_id(state),
            "author": copy.deepcopy(state.get("viewer")),
            "body": copy.deepcopy(body.get("body")),
            "created": now,
            "updated": now,
        }
        if comment["author"] is None:
            del comment["author"]
        state["comments"].setdefault(key, []).append(comment)
        issue.setdefault("fields", {})["updated"] = now
        return {"status": 201, "body": copy.deepcopy(comment)}
    if call.operation == "issue.comment.update":
        for comment in state["comments"].get(key) or []:
            if str(comment.get("id")) == parts.get("comment"):
                comment["body"] = copy.deepcopy(body.get("body"))
                comment["updated"] = now
                return {"status": 200, "body": copy.deepcopy(comment)}
        return _jira_error(404, "Can not find a comment for the id.")
    fields = issue.setdefault("fields", {})
    for name, value in (body.get("fields") or {}).items():
        fields[name] = copy.deepcopy(value)
    for name, changes in (body.get("update") or {}).items():
        for change in changes if isinstance(changes, list) else []:
            for verb, value in change.items():
                if verb == "set":
                    fields[name] = copy.deepcopy(value)
                elif verb == "add" and isinstance(fields.get(name), list):
                    fields[name].append(copy.deepcopy(value))
                elif verb == "remove" and isinstance(fields.get(name), list):
                    fields[name] = [item for item in fields[name] if item != value]
    fields["updated"] = now
    return {"status": 204, "body": None}


def answer_jira_call(
    state: dict[str, Any], params: dict[str, Any], mode: str = READ_WHOLE_OBJECT
) -> dict[str, Any]:
    call = call_from_params(JIRA_SERVICE, params)
    if call.operation in WRITES:
        return _write(state, call, mode)
    found = _from_whole(state, call)
    if found is None:
        found = state["reads"].get(_read_key(call))
    state["readsFromTrace"].append(
        {"operation": call.operation, "path": call.path, "found": found is not None}
    )
    if found is not None:
        return copy.deepcopy(found)
    return _unanswered(state, call, mode)


def _seeded(state: dict[str, Any], given: dict[str, Any]) -> None:
    for issue in given.get("issues") or []:
        if not isinstance(issue, dict) or not issue.get("key"):
            continue
        whole = dict(issue)
        comments = whole.pop("comments", [])
        _store_whole(state, {"issue": whole, "comments": comments}, {"source": "seed"})


def _loaded_state(value: Any, mode: str) -> dict[str, Any]:
    given = value if isinstance(value, dict) else {}
    stored = given.get("mode") or mode
    if stored not in JIRA_MODES:
        raise JiraModeError(
            f'The state saved for Jira is from mode="{stored}", which the Jira '
            f"sandbox does not have. Its modes are "
            f"{', '.join(repr(m) for m in JIRA_MODES)}. Seed Jira's state for the "
            "trace again."
        )
    state = _empty_state(mode)
    for key in STATE_KEYS:
        if isinstance(given.get(key), dict):
            state[key] = copy.deepcopy(given[key])
    if isinstance(given.get("viewer"), dict):
        state["viewer"] = copy.deepcopy(given["viewer"])
    _seeded(state, given)
    return state


def is_jira_call(node: SpanNodeMeta) -> bool:
    call = service_calls.current_call()
    return (
        call is not None
        and call.integration == JIRA_INTEGRATION
        and node.trace_function_key.startswith(JIRA_SPAN_PREFIX)
    )


def is_jira_write(call: MockOverrideCtx) -> bool:
    return call.node.trace_function_key.removeprefix(JIRA_SPAN_PREFIX) in WRITES


def jira_accessed_object(call: MockOverrideCtx) -> str | None:
    found = call_from_params(JIRA_SERVICE, dict(call.kwargs))
    issue = _parts(found).get("issue")
    return f"issue/{issue}" if issue else found.operation


def build_jira_sandbox(
    start: Callable[[SandboxStartCtx], Any] | None = None,
    mode: str = READ_WHOLE_OBJECT,
    when_no_recording: str = FAIL,
) -> Sandbox:
    when = checked_when_no_recording(JIRA_SANDBOX_NAME, when_no_recording)

    def handle(state: dict[str, Any], call: MockOverrideCtx) -> dict[str, Any]:
        return answer_jira_call(state, dict(call.kwargs), mode)

    return Sandbox(
        name=JIRA_SANDBOX_NAME,
        match=is_jira_call,
        handle=handle,
        start=(
            (lambda ctx: mark_start(_empty_state(mode), ctx, when))
            if start is None
            else lambda ctx: _loaded_state(start(ctx), mode)
        ),
        integration=JIRA_INTEGRATION,
        mode=mode,
        load=lambda _ctx, value: keep_mark(_loaded_state(value, mode), value, when),
        is_write=is_jira_write,
        accessed_object=jira_accessed_object,
    )


JIRA_SERVICE = RestService(
    integration=JIRA_INTEGRATION,
    sandbox_name=JIRA_SANDBOX_NAME,
    span_prefix=JIRA_SPAN_PREFIX,
    marker="_bitfab_jira_patched",
    owns=owns_jira,
    hosts=jira_host,
    claims=held_back_by_jira,
    route=route,
    local_path=local_path,
    touched_before=touched_before,
    touched_after=touched_after,
    read_whole=read_whole,
    record_call=record_call,
    record_whole=record_whole,
    empty_state=_empty_state,
    answered=(
        "GET requests to Jira's REST API on *.atlassian.net or api.atlassian.com/ex/jira, "
        "plus editing an issue and adding or editing a comment, made with requests or httpx"
    ),
)


register(JIRA_SERVICE)


def install_jira_interception() -> None:
    install(JIRA_SERVICE)
