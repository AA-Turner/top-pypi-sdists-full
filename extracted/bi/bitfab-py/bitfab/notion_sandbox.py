from __future__ import annotations

import copy
import datetime
import json
import re
import uuid
from collections.abc import Callable
from typing import Any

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

NOTION_SANDBOX_NAME = "Notion"
NOTION_INTEGRATION = "notion"
NOTION_SPAN_PREFIX = "notion."
NOTION_HOST = "api.notion.com"
RECORDED = "recorded"
READ_WHOLE_OBJECT = "test-read-whole-object"
NOTION_MODES = (READ_WHOLE_OBJECT, RECORDED)
PAGE = "Page"
ID = r"(?P<id>[0-9a-fA-F-]{32,36})"
ROUTES: list[tuple[str, re.Pattern[str], str]] = [
    ("POST", re.compile(rf"^/v1/databases/{ID}/query$"), "databases.query"),
    ("POST", re.compile(rf"^/v1/data_sources/{ID}/query$"), "dataSources.query"),
    ("POST", re.compile(r"^/v1/search$"), "search"),
    ("GET", re.compile(rf"^/v1/pages/{ID}$"), "pages.retrieve"),
    ("PATCH", re.compile(rf"^/v1/pages/{ID}$"), "pages.update"),
    ("GET", re.compile(rf"^/v1/blocks/{ID}$"), "blocks.retrieve"),
    ("GET", re.compile(rf"^/v1/blocks/{ID}/children$"), "blocks.children.list"),
    ("PATCH", re.compile(rf"^/v1/blocks/{ID}/children$"), "blocks.children.append"),
    ("GET", re.compile(r"^/v1/comments$"), "comments.list"),
    ("POST", re.compile(r"^/v1/comments$"), "comments.create"),
    ("GET", re.compile(rf"^/v1/users/{ID}$"), "users.retrieve"),
]
QUERIES = frozenset({"databases.query", "dataSources.query", "search"})
WRITES = frozenset({"pages.update", "blocks.children.append", "comments.create"})
NOT_DESCENDED = frozenset({"child_page", "child_database"})
WHOLE_PAGE_SIZE = 100
MAX_WHOLE_BLOCKS = 5_000
DEFAULT_PAGE_SIZE = 100
STATE_KEYS = (
    "pages",
    "blocks",
    "blockPages",
    "comments",
    "users",
    "queries",
    "reads",
    "wholeObjects",
)


class NotionNotRecordedError(service_calls.ServiceCallHeldBackError):
    pass


class NotionModeError(ValueError):
    pass


def same_id(value: Any) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except ValueError:
        return str(value)


def _empty_state(mode: str = RECORDED) -> dict[str, Any]:
    return {
        "mode": mode,
        "pages": {},
        "blocks": {},
        "blockPages": {},
        "comments": {},
        "users": {},
        "queries": {},
        "reads": {},
        "wholeObjects": {},
        "bot": None,
        "readsFromTrace": [],
        "writes": [],
    }


def owns_notion(host: str | None, path: str) -> bool:
    return host == NOTION_HOST and path.startswith("/v1/")


def notion_host(host: str) -> bool:
    return host == NOTION_HOST


def held_back_by_notion(host: str, _path: str) -> bool:
    return host == NOTION_HOST


def local_path(path: str) -> str:
    return path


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
    return "read" if method == "GET" and path.startswith("/v1/") else None


def _target(call: RestCall) -> str | None:
    matched = _match(call.method, call.path)
    found = matched[1].get("id") if matched else None
    if found:
        return same_id(found)
    if call.operation == "comments.list" and call.query.get("block_id"):
        return same_id(call.query["block_id"])
    parent = call.body.get("parent") if isinstance(call.body, dict) else None
    if call.operation == "comments.create" and isinstance(parent, dict):
        return same_id(parent.get("page_id") or parent.get("block_id") or "")
    return None


def _read_key(call: RestCall) -> str:
    path = call.path
    matched = _match(call.method, path)
    if matched and matched[1].get("id"):
        path = path.replace(matched[1]["id"], same_id(matched[1]["id"]))
    query = dict(call.query)
    if query.get("block_id"):
        query["block_id"] = same_id(query["block_id"])
    return json.dumps(
        {"method": call.method, "path": path, "query": query, "body": call.body},
        sort_keys=True,
    )


def record_call(state: dict[str, Any], call: RestCall, output: Any) -> None:
    if call.operation in WRITES or not isinstance(output, dict):
        return
    if call.path == "/v1/users/me" and output.get("status") == 200:
        state["bot"] = copy.deepcopy(output.get("body"))
    found = state["queries"] if call.operation in QUERIES else state["reads"]
    found.setdefault(_read_key(call), copy.deepcopy(output))


def _store_whole(state: dict[str, Any], whole: Any, details: dict[str, Any]) -> None:
    if not isinstance(whole, dict) or not isinstance(whole.get("page"), dict):
        return
    page = whole["page"]
    page_id = same_id(page.get("id"))
    if is_whole(state, PAGE, page_id):
        return
    state["pages"][page_id] = copy.deepcopy(page)
    for parent, children in (whole.get("blocks") or {}).items():
        state["blocks"].setdefault(same_id(parent), copy.deepcopy(children))
        state["blockPages"][same_id(parent)] = page_id
        for child in children:
            state["blockPages"][same_id(child.get("id"))] = page_id
    state["comments"][page_id] = copy.deepcopy(whole.get("comments") or [])
    for user_id, user in (whole.get("users") or {}).items():
        state["users"].setdefault(same_id(user_id), copy.deepcopy(user))
    mark_whole(state, PAGE, page_id, details)


def record_whole(state: dict[str, Any], _kind: str, _page_id: str, whole: Any) -> None:
    _store_whole(state, whole, {"source": "trace"})


def _pages_listed(body: Any) -> list[str]:
    results = body.get("results") if isinstance(body, dict) else None
    return [
        same_id(found["id"])
        for found in results or []
        if isinstance(found, dict) and found.get("object") == "page" and found.get("id")
    ]


def touched_before(call: RestCall) -> list[tuple[str, str]]:
    target = _target(call)
    if call.operation in WRITES and target:
        return [(PAGE, target)]
    return []


def touched_after(call: RestCall, output: Any) -> list[tuple[str, str]]:
    if call.operation in WRITES or not isinstance(output, dict):
        return []
    if output.get("status") != 200:
        return []
    body = output.get("body")
    if call.operation in QUERIES:
        return [(PAGE, page_id) for page_id in _pages_listed(body)]
    if call.operation == "pages.retrieve":
        return [(PAGE, same_id((body or {}).get("id") or _target(call)))]
    if call.operation in ("blocks.children.list", "comments.list", "blocks.retrieve"):
        target = _target(call)
        return [(PAGE, target)] if target and _is_page_target(body, target) else []
    return []


def _is_page_target(body: Any, target: str) -> bool:
    results = body.get("results") if isinstance(body, dict) else None
    for found in results or []:
        parent = found.get("parent") if isinstance(found, dict) else None
        if isinstance(parent, dict) and same_id(parent.get("page_id")) == target:
            return True
    return isinstance(body, dict) and body.get("type") == "child_page"


def _every_page(path: str, query: dict[str, str]) -> WholeRead:
    results: list[Any] = []
    cursor: str | None = None
    while True:
        sent = {**query, "page_size": str(WHOLE_PAGE_SIZE)}
        if cursor:
            sent["start_cursor"] = cursor
        page = yield Fetch("GET", path, sent)
        body = page.get("body") if page.get("status") == 200 else None
        if not isinstance(body, dict):
            return results if results else None
        results.extend(body.get("results") or [])
        cursor = body.get("next_cursor")
        if not body.get("has_more") or not cursor:
            return results


def read_whole(_kind: str, page_id: str) -> WholeRead:
    page = yield Fetch("GET", f"/v1/pages/{page_id}")
    if page.get("status") != 200 or not isinstance(page.get("body"), dict):
        return None
    blocks: dict[str, list[Any]] = {}
    waiting = [page_id]
    count = 0
    while waiting and count < MAX_WHOLE_BLOCKS:
        parent = waiting.pop(0)
        children = yield from _every_page(f"/v1/blocks/{parent}/children", {})
        blocks[same_id(parent)] = children or []
        count += len(children or [])
        waiting.extend(
            child["id"]
            for child in children or []
            if child.get("has_children") and child.get("type") not in NOT_DESCENDED
        )
    comments = yield from _every_page("/v1/comments", {"block_id": page_id})
    users: dict[str, Any] = {}
    for user_id in _people_on(page["body"], comments or []):
        found = yield Fetch("GET", f"/v1/users/{user_id}")
        if found.get("status") == 200 and isinstance(found.get("body"), dict):
            users[user_id] = found["body"]
    return {
        "page": page["body"],
        "blocks": blocks,
        "comments": comments or [],
        "users": users,
    }


def _people_on(page: dict[str, Any], comments: list[Any]) -> list[str]:
    found: list[str] = []
    holders = [page, *(c for c in comments if isinstance(c, dict))]
    for holder in holders:
        for field in ("created_by", "last_edited_by"):
            person = holder.get(field)
            user_id = person.get("id") if isinstance(person, dict) else None
            if user_id and same_id(user_id) not in found:
                found.append(same_id(user_id))
    return found


def _listed(
    results: list[Any], call: RestCall, size: int = DEFAULT_PAGE_SIZE
) -> dict[str, Any]:
    start = 0
    cursor = call.query.get("start_cursor")
    if cursor:
        ids = [same_id(found.get("id")) for found in results]
        start = ids.index(same_id(cursor)) if same_id(cursor) in ids else len(ids)
    wanted = int(call.query.get("page_size") or size)
    shown = results[start : start + wanted]
    rest = results[start + wanted :]
    return {
        "object": "list",
        "results": copy.deepcopy(shown),
        "next_cursor": rest[0].get("id") if rest else None,
        "has_more": bool(rest),
        "type": "block" if "/blocks/" in call.path else "comment",
        **({"block": {}} if "/blocks/" in call.path else {"comment": {}}),
    }


def _refreshed_query(state: dict[str, Any], recorded: dict[str, Any]) -> Any:
    answer = copy.deepcopy(recorded)
    body = answer.get("body")
    results = body.get("results") if isinstance(body, dict) else None
    for index, found in enumerate(results or []):
        page_id = same_id(found.get("id")) if isinstance(found, dict) else ""
        if is_whole(state, PAGE, page_id):
            results[index] = copy.deepcopy(state["pages"][page_id])
    return answer


def _block_of(state: dict[str, Any], block_id: str) -> dict[str, Any] | None:
    for children in state["blocks"].values():
        for block in children:
            if same_id(block.get("id")) == block_id:
                return block
    return None


def _from_whole(state: dict[str, Any], call: RestCall) -> dict[str, Any] | None:
    if call.operation in QUERIES:
        recorded = state["queries"].get(_read_key(call))
        return None if recorded is None else _refreshed_query(state, recorded)
    target = _target(call)
    if target is None:
        return None
    if call.operation == "pages.retrieve" and is_whole(state, PAGE, target):
        return {"status": 200, "body": copy.deepcopy(state["pages"][target])}
    if call.operation == "blocks.children.list" and target in state["blocks"]:
        return {"status": 200, "body": _listed(state["blocks"][target], call)}
    if call.operation == "blocks.retrieve":
        block = _block_of(state, target)
        return None if block is None else {"status": 200, "body": copy.deepcopy(block)}
    if call.operation == "comments.list" and is_whole(state, PAGE, target):
        return {"status": 200, "body": _listed(state["comments"][target], call)}
    if call.operation == "users.retrieve" and target in state["users"]:
        return {"status": 200, "body": copy.deepcopy(state["users"][target])}
    return None


def _notion_error(status: int, code: str, message: str) -> dict[str, Any]:
    return {
        "status": status,
        "body": {"object": "error", "status": status, "code": code, "message": message},
    }


def _not_in_store(call: RestCall) -> dict[str, Any]:
    return _notion_error(
        404,
        "object_not_found",
        f"Could not find what {call.method} {call.path} asks for: the Notion sandbox "
        f'store holds no copy of it, and in mode="{READ_WHOLE_OBJECT}" a scenario run never '
        "reads from Notion.",
    )


def _not_recorded(call: RestCall) -> NotionNotRecordedError:
    return NotionNotRecordedError(
        f"The Notion sandbox answers reads from what the original trace recorded, "
        f"and the recording has nothing for {call.method} {call.path}, so it failed "
        f'the call instead of sending it to Notion. In mode="{READ_WHOLE_OBJECT}" it '
        "answers anything the recording has nothing for with Notion's "
        "object_not_found, also without reaching Notion. Record Notion calls on the "
        'original run with Bitfab(integrations={"notion": True}) or '
        "BITFAB_ENABLED_INTEGRATIONS=notion, or seed Notion's state for the trace in "
        "a sandbox store."
    )


def _answer_when_empty(call: RestCall) -> dict[str, Any]:
    if call.operation in QUERIES:
        return {
            "status": 200,
            "body": {
                "object": "list",
                "results": [],
                "next_cursor": None,
                "has_more": False,
            },
        }
    return _notion_error(
        404,
        "object_not_found",
        f"Could not find what {call.method} {call.path} asks for: the original "
        "trace has no Notion recording, and this run starts from an empty "
        "one.",
    )


def _unanswered(state: dict[str, Any], call: RestCall, mode: str) -> dict[str, Any]:
    if fails_unrecorded(state):
        refuse(
            NotionNotRecordedError(
                no_recording_message(
                    NOTION_SANDBOX_NAME,
                    NOTION_INTEGRATION,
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
    return (
        moment.astimezone(datetime.timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def _new_id(state: dict[str, Any], what: str) -> str:
    return str(
        uuid.uuid5(uuid.NAMESPACE_URL, f"bitfab-sandbox/{len(state['writes'])}/{what}")
    )


def _author(state: dict[str, Any]) -> dict[str, Any]:
    bot = state.get("bot") if isinstance(state.get("bot"), dict) else {}
    return {"object": "user", "id": bot.get("id") or "bitfab-sandbox"}


def _filled_text(rich_text: Any) -> list[Any]:
    filled = []
    for part in rich_text if isinstance(rich_text, list) else []:
        part = copy.deepcopy(part)
        if isinstance(part, dict):
            text = (part.get("text") or {}).get("content", "")
            part.setdefault("type", "text")
            part.setdefault("plain_text", text)
            part.setdefault("annotations", {})
            part.setdefault("href", None)
        filled.append(part)
    return filled


def _page_holding(state: dict[str, Any], target: str) -> str | None:
    if is_whole(state, PAGE, target):
        return target
    if target in state["blockPages"]:
        return state["blockPages"][target]
    for page_id, comments in state["comments"].items():
        if any(same_id(c.get("discussion_id")) == target for c in comments):
            return page_id
    return None


def _write(state: dict[str, Any], call: RestCall, mode: str) -> dict[str, Any]:
    body = call.body if isinstance(call.body, dict) else {}
    target = _target(call) or same_id(body.get("discussion_id") or "")
    holder = _page_holding(state, target) if target else None
    if holder is None:
        return _unanswered(state, call, mode)
    state["writes"].append(
        {
            "operation": call.operation,
            "path": call.path,
            "body": copy.deepcopy(call.body),
        }
    )
    now = _now()
    if call.operation == "comments.create":
        comment = {
            "object": "comment",
            "id": _new_id(state, "comment"),
            "parent": {"type": "page_id", "page_id": holder},
            "discussion_id": body.get("discussion_id") or _new_id(state, "discussion"),
            "created_time": now,
            "last_edited_time": now,
            "created_by": _author(state),
            "rich_text": _filled_text(body.get("rich_text")),
        }
        state["comments"].setdefault(holder, []).append(comment)
        return {"status": 200, "body": copy.deepcopy(comment)}
    if call.operation == "blocks.children.append":
        made = []
        for given in body.get("children") or []:
            kind = next((k for k in given if k not in ("object", "type")), "paragraph")
            content = copy.deepcopy(given.get(kind) or {})
            if "rich_text" in content:
                content["rich_text"] = _filled_text(content["rich_text"])
            made.append(
                {
                    "object": "block",
                    "id": _new_id(state, f"block/{len(made)}"),
                    "parent": {"type": "block_id", "block_id": target},
                    "created_time": now,
                    "last_edited_time": now,
                    "created_by": _author(state),
                    "has_children": False,
                    "archived": False,
                    "in_trash": False,
                    "type": kind,
                    kind: content,
                }
            )
        state["blocks"].setdefault(target, []).extend(made)
        for block in made:
            state["blockPages"][block["id"]] = holder
        return {
            "status": 200,
            "body": {
                "object": "list",
                "results": copy.deepcopy(made),
                "next_cursor": None,
                "has_more": False,
            },
        }
    page = state["pages"][holder]
    for name, value in (body.get("properties") or {}).items():
        existing = page.setdefault("properties", {}).get(name) or {}
        kind = existing.get("type") or next(iter(value), None)
        given = (
            copy.deepcopy(value.get(kind, value)) if isinstance(value, dict) else value
        )
        if kind in ("title", "rich_text"):
            given = _filled_text(given)
        page["properties"][name] = {**existing, "type": kind, kind: given}
    for flag in ("archived", "in_trash", "icon", "cover"):
        if flag in body:
            page[flag] = copy.deepcopy(body[flag])
    page["last_edited_time"] = now
    return {"status": 200, "body": copy.deepcopy(page)}


def answer_notion_call(
    state: dict[str, Any], params: dict[str, Any], mode: str = READ_WHOLE_OBJECT
) -> dict[str, Any]:
    call = call_from_params(NOTION_SERVICE, params)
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


def _seed_blocks(parent: str, given: Any, blocks: dict[str, list[Any]]) -> None:
    children = []
    for block in given if isinstance(given, list) else []:
        if not isinstance(block, dict) or not block.get("id"):
            continue
        block = dict(block)
        nested = block.pop("children", None)
        block.setdefault("has_children", bool(nested))
        children.append(block)
        if nested:
            _seed_blocks(same_id(block["id"]), nested, blocks)
    blocks[parent] = children


def _seeded(state: dict[str, Any], given: dict[str, Any]) -> None:
    for page in given.get("pages") or []:
        if not isinstance(page, dict) or not page.get("id"):
            continue
        page = dict(page)
        page_id = same_id(page["id"])
        blocks: dict[str, list[Any]] = {}
        _seed_blocks(page_id, page.pop("blocks", []), blocks)
        comments = page.pop("comments", [])
        _store_whole(
            state,
            {"page": page, "blocks": blocks, "comments": comments},
            {"source": "seed"},
        )


def _loaded_state(value: Any, mode: str) -> dict[str, Any]:
    given = value if isinstance(value, dict) else {}
    stored = given.get("mode") or mode
    if stored not in NOTION_MODES:
        raise NotionModeError(
            f'The state saved for Notion is from mode="{stored}", which the Notion '
            f"sandbox does not have. Its modes are "
            f"{', '.join(repr(m) for m in NOTION_MODES)}. Seed Notion's state for the "
            "trace again."
        )
    state = _empty_state(mode)
    for key in STATE_KEYS:
        if isinstance(given.get(key), dict):
            state[key] = copy.deepcopy(given[key])
    if isinstance(given.get("bot"), dict):
        state["bot"] = copy.deepcopy(given["bot"])
    _seeded(state, given)
    return state


def is_notion_call(node: SpanNodeMeta) -> bool:
    call = service_calls.current_call()
    return (
        call is not None
        and call.integration == NOTION_INTEGRATION
        and node.trace_function_key.startswith(NOTION_SPAN_PREFIX)
    )


def is_notion_write(call: MockOverrideCtx) -> bool:
    return call.node.trace_function_key.removeprefix(NOTION_SPAN_PREFIX) in WRITES


def notion_accessed_object(call: MockOverrideCtx) -> str | None:
    found = call_from_params(NOTION_SERVICE, dict(call.kwargs))
    target = _target(found)
    return f"{found.operation}/{target}" if target else found.operation


def build_notion_sandbox(
    start: Callable[[SandboxStartCtx], Any] | None = None,
    mode: str = READ_WHOLE_OBJECT,
    when_no_recording: str = FAIL,
) -> Sandbox:
    when = checked_when_no_recording(NOTION_SANDBOX_NAME, when_no_recording)

    def handle(state: dict[str, Any], call: MockOverrideCtx) -> dict[str, Any]:
        return answer_notion_call(state, dict(call.kwargs), mode)

    return Sandbox(
        name=NOTION_SANDBOX_NAME,
        match=is_notion_call,
        handle=handle,
        start=(
            (lambda ctx: mark_start(_empty_state(mode), ctx, when))
            if start is None
            else lambda ctx: _loaded_state(start(ctx), mode)
        ),
        integration=NOTION_INTEGRATION,
        mode=mode,
        load=lambda _ctx, value: keep_mark(_loaded_state(value, mode), value, when),
        is_write=is_notion_write,
        accessed_object=notion_accessed_object,
    )


NOTION_SERVICE = RestService(
    integration=NOTION_INTEGRATION,
    sandbox_name=NOTION_SANDBOX_NAME,
    span_prefix=NOTION_SPAN_PREFIX,
    marker="_bitfab_notion_patched",
    owns=owns_notion,
    hosts=notion_host,
    claims=held_back_by_notion,
    route=route,
    local_path=local_path,
    touched_before=touched_before,
    touched_after=touched_after,
    read_whole=read_whole,
    record_call=record_call,
    record_whole=record_whole,
    empty_state=_empty_state,
    answered=(
        f"GET requests to {NOTION_HOST}/v1, database, data source and search queries, "
        "updating a page, appending blocks, and adding a comment, made with requests or httpx"
    ),
)


register(NOTION_SERVICE)


def install_notion_interception() -> None:
    install(NOTION_SERVICE)
