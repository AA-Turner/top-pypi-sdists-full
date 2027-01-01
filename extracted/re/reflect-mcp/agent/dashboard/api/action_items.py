# @scry.entry
# id: code.dashboard-api-action-items~1b971fba
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:action-items", "action-items", "scope:reflect-mcp",
#        "reflect-mcp", "unit-2c", "blocked-work"]
# summary: >
#   GET /api/v1/action-items: every request of the question registry (the
#   action items and the open questions) and the item files closed before
#   the move, read through agent.cli.ops.action_requests.page_rows and
#   action_item.file_details. Returns {source, items, counts, updated}.
#   Each row has ref, item, question_number, kind, posed_by, waiters,
#   waits, verbs, number, title (its need),
#   state (open, or done for a completed or withdrawn one), need_type,
#   track, followup, created_at, filed, closed, due, outcome, options
#   (key, text, recommended) and rendered waiting_on_html, where_html and
#   body_html. Open track items come first, then reminders by due date,
#   then done ones. Login required (401 otherwise). Conditional GET on
#   the item files' and registry log's mtimes and sizes. ?track=a,b
#   (tracks-view U23) keeps only requests a picked track waits on;
#   open_count is the tab badge and badge_etag_parts its ETag inputs for
#   the tabs route. Also: action items track filter, U23,
#   open_count, badge_etag_parts, badge ETag inputs, action items api,
#   action-items endpoint, list_action_items, ActionItemList, waiting on
#   originator api, need_type, reminder, item:<n>.
# rationale: >
#   One small function behind the Action Items page. It replaced the
#   parser of agent/action-items.md, the hand-kept list the originator
#   retired on 2026-12-16, so there is one list of what waits on them.
# applies: >
#   adding a field to an action item, changing how the page orders
#   items, debugging an empty Action Items page
# seeded_questions:
#   - "What does POST /api/v1/action-items/{number}/answer take?"
#   - "What does GET /api/v1/action-items return?"
#   - "Where do the Action Items page's items come from?"
#   - "What does the answer route take, item:<n> or a question number?"
#   - "action items api options need_type reminder"
# @scry.entry.end
# @scry.bind a1 design.originator-action-items~b9cc349b
# @scry.bind a2 design.blocked-work-build-plan~cfc36705#8.4
"""/api/v1/action-items: what waits on the originator, and the answers
the card's buttons record (POST .../{number}/answer)."""
from __future__ import annotations

import functools
import re
from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from agent.cli.ops import action_answer, action_request_lines, action_requests
from agent.cli.ops import action_item as items_ops
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.core import threads
from agent.dashboard.core import tracks as core
from agent.dashboard.core.paths import PATHS

SOURCE = "agent/questions.jsonl"


class ActionItemOption(BaseModel):
    key: str
    text: str
    recommended: bool


class ActionItemWaiter(BaseModel):
    track: str
    #: The followup that waits, as "<track>/<file name>".
    followup: str
    #: "finished", "stopped" or "" (not recorded).
    work: str = ""
    #: What this waiter will check when it is released.
    criteria: str = ""
    #: The ask its directive came from, or "".
    ask_id: str = ""
    #: It still waits: the request is open and the followup has not left.
    waiting: bool = True


class ActionItemVerb(BaseModel):
    """One of the fixed verbs of a request to do something."""
    key: str
    text: str
    #: done, drop, defer, verified or failed.
    action: str


class ActionItemOut(BaseModel):
    #: The item number of a moved item, else the registry number.
    number: int | None
    #: What the originator has to do, one line.
    title: str
    #: "open", or "done" for a completed or withdrawn item.
    state: str
    #: pick, test, key, drop, go-ahead, info or reminder; "" on a question.
    need_type: str
    track: str
    #: The followup this item blocks, as "<track>/<file name>"; empty for a reminder.
    followup: str
    #: When the item was filed (UTC, to the second) and its date.
    created_at: str
    filed: str
    closed: str
    due: str
    outcome: str
    options: list[ActionItemOption]
    #: What the item waits on, rendered Markdown.
    waiting_on_html: str
    #: Where to act (links, the question), rendered Markdown.
    where_html: str
    #: The item's whole text, rendered Markdown.
    body_html: str
    #: "finished", "stopped" or "" (not recorded).
    work: str = ""
    #: When an open item that is deferred now shows again; "" otherwise.
    deferred_until: str = ""
    #: letter, text, verified, failed, dropped or withdrawn on a done item.
    outcome_kind: str = ""
    #: The option letters picked, and the words typed with the answer.
    picked: list[str] = []
    note: str = ""
    #: This server records answers: the card draws its buttons only then.
    answerable: bool = True
    #: What the answer route takes: "item:<n>" or "question:<n>".
    ref: str = ""
    #: "decide" (the person says something) or "do" (they do something).
    kind: str = ""
    #: The item number of a moved item or an item file, else null.
    item: int | None = None
    #: The registry number, else null (an item closed before the move).
    question_number: int | None = None
    #: A track, "ask <id>", "a session", "you" for an own to-do, or "".
    posed_by: str = ""
    waiters: list[ActionItemWaiter] = []
    #: "stopped", "finished", "nothing" or "own".
    waits: str = ""
    #: A do-request's Done, Drop, Defer, Verified or Didn't work.
    verbs: list[ActionItemVerb] = []
    #: Closed before action items moved into the question registry.
    from_file: bool = False


class ActionItemCounts(BaseModel):
    #: Open and not deferred.
    open: int
    done: int
    deferred: int = 0


class ActionItemAnswerIn(BaseModel):
    action: Literal["option", "text", "verified", "failed", "done", "drop", "defer", "undefer"]
    #: The option letter, for "option".
    key: str = ""
    #: What was typed in the card's box.
    text: str = ""
    #: When a deferred item shows again (ISO 8601 with an offset).
    until: str = ""


class ActionItemAnswerOut(BaseModel):
    number: int
    released: bool = False
    #: The commitment was closed by this answer.
    closed: bool = False
    deferred_until: str = ""
    warnings: list[str] = []


class ActionItemList(BaseModel):
    source: str
    items: list[ActionItemOut]
    counts: ActionItemCounts
    updated: str | None = None


def _tracks() -> Path:
    return PATHS.tracks


def _rel(path: str | None) -> str:
    if not path:
        return ""
    try:
        return Path(path).resolve().relative_to(PATHS.root.resolve()).as_posix()
    except ValueError:
        return ""


def _threads_by_stem() -> dict[tuple[str, str], str]:
    """(track, message stem) -> thread id, to trace a waiter to its thread."""
    try:
        snap = threads.snapshot(core.Tracks(PATHS.root).dirs)
    except Exception:  # noqa: BLE001 - a card without a thread link still draws
        return {}
    return {(str(led["extras"].get("owning_track") or ""), m["stem"]): tid
            for tid, led in snap.ledger.items() for m in threads.messages_of(led["extras"])}


def _waiting_on(d: dict) -> str:
    """The card's "Waiting on": one line per followup that has not left."""
    if d[items_ops.NEED_TYPE_KEY] == "reminder":
        return "Nothing waits on this. It is a reminder" + (f", due {d['due']}." if d["due"] else ".")
    # The row already located its first followup: do not walk for it twice.
    own = (d.get("followup") or "").removeprefix("fu:")
    known = {own: d["followup_state"]} if own and d.get("followup_state") else None
    found = action_request_lines.rows(_tracks(), d.get("waiters") or [], known)
    if not found:
        return action_request_lines.heading(found, d["state"] != "completed")
    return action_request_lines.markdown(found, _threads_by_stem())


def _where(d: dict) -> str:
    lines = [f"- [{u}]({u})" if u.startswith(("http://", "https://", "/")) else f"- {u}"
             for u in d["links"]]
    if d.get("question") and d.get("item") is not None:
        lines.append(f"- Question {d['question']}: answer with the option letter.")
    return "\n".join(lines)


def _day(stamp: str | None) -> str:
    return (stamp or "")[:10]


def _words(d: dict, kind: str, outcome: str) -> str:
    """What the originator typed: beside a letter it is the outcome note;
    with Verified, Didn't work or Drop it is the outcome itself."""
    if kind in items_ops.BUTTON_KINDS:
        return "" if outcome == kind else outcome
    return str(d.get("outcome_note") or "")


def _out(d: dict, render_md: Callable[[str], str]) -> ActionItemOut:
    done = d["state"] == "completed"
    fu = (d.get("followup") or "").removeprefix("fu:")
    waiting, where = _waiting_on(d), _where(d)
    rec = d.get("recommended")
    outcome = d.get("outcome") or ""
    kind = (d.get("outcome_kind") or "") if done else ""
    until = d.get("deferred_until")
    return ActionItemOut(
        number=d["number"], title=d["need"] or "", state="done" if done else "open",
        need_type=d[items_ops.NEED_TYPE_KEY] or "", track=d["track"] or "",
        followup=fu, created_at=d["created_at"], filed=_day(d["created_at"]),
        closed=_day(d.get("completed_at")), due=d["due"] or "", outcome=str(outcome),
        options=[ActionItemOption(key=str(o["key"]), text=str(o["text"]),
                                  recommended=str(o["key"]) == rec) for o in d["options"]],
        waiting_on_html=render_md(waiting) if waiting else "",
        where_html=render_md(where) if where else "",
        body_html=render_md(d["body"]) if d["body"] and d["body"] != d["need"] else "",
        work=d.get("work") or "",
        deferred_until=until if not done and action_answer.is_deferred(until) else "",
        outcome_kind=kind,
        picked=str(outcome).split(",") if kind == "letter" else [],
        note=_words(d, kind, str(outcome)),
        ref=d["ref"], kind=d["kind"], item=d["item"],
        question_number=d["question_number"], posed_by=d["posed_by"],
        waiters=[ActionItemWaiter(**w) for w in d["waiters"]], waits=d["waits"],
        verbs=[ActionItemVerb(**v) for v in d["verbs"]], from_file=d.get("from_file", False))


def _file_row(d: dict) -> dict:
    """An item file, with the fields a registry row has."""
    fu = d.get("followup")
    waiters = action_requests.waiters_of(
        {"state": "open" if d["state"] == "open" else "answered"},
        {"followup": fu, "work": d.get(items_ops.WORK_KEY)} if fu else None)
    ntype = d[items_ops.NEED_TYPE_KEY]
    waits = action_requests.waits_of({"state": "answered", "need_type": ntype}, waiters)
    qn = str(d.get("question") or "")
    return {**d, "ref": d["id"], "item": d["number"], "from_file": True,
            "kind": "decide" if ntype in ("pick", "go-ahead", "info") else "do",
            "question_number": int(qn) if qn.isdigit() else None, "verbs": [],
            "waiters": waiters, "waits": waits,
            "posed_by": "you" if waits == "own" else d.get("track") or ""}


def _rows(wanted: set[str] | None = None) -> list[dict]:
    """The registry's records and the item files closed before the move."""
    td = _tracks()
    files = [_file_row(d) for d in items_ops.file_details(tracks_dir=td)
             if wanted is None or (d.get("followup") or "").removeprefix("fu:") in wanted]
    return files + action_requests.page_rows(td, wanted)


def _in(d: dict, picked: set[str]) -> bool:
    return any(w["track"] in picked for w in d["waiters"])


def read_action_items(render_md: Callable[[str], str],
                      picked: list[str] | None = None) -> ActionItemList:
    """Every request of the question registry and the item files closed
    before the move, open first, then reminders, then done. ``picked``
    (tracks-view U23) keeps those one of whose waiters is on a picked
    track, so a request no track waits on shows only when ``picked`` is
    empty. Closed requests stay in the answer; the page's done toggle is
    client-side (design 12.6)."""
    rows = _rows()
    if picked:
        rows = [r for r in rows if _in(r, set(picked))]
    rows.sort(key=items_ops._order)
    out = [_out(d, render_md) for d in rows]
    n_open = sum(1 for i in out if i.state == "open" and not i.deferred_until)
    n_later = sum(1 for i in out if i.deferred_until)
    stamp = max((d["created_at"] for d in rows), default=None)
    return ActionItemList(source=SOURCE, items=out,
                          counts=ActionItemCounts(open=n_open, deferred=n_later,
                                                  done=len(out) - n_open - n_later),
                          updated=stamp)


def open_count(picked: list[str] | None = None) -> int:
    """The Action Items tab badge (tracks-view U23): the open, non-deferred
    requests of the selection (all tracks when ``picked`` is empty).
    Matches the page's counts.open."""
    sel = set(picked) if picked else None
    waiting = action_requests.open_tracks(_tracks())
    waiting += [{str(h.get("track") or "")} for _p, h, _d in
                items_ops._scan(_tracks(), completed=False)]
    return sum(1 for tracks in waiting if sel is None or tracks & sel)


def badge_etag_parts() -> list[str]:
    """The Action Items badge's ETag inputs (tracks-view U22 addendum
    616c07e8): the item files' and the registry log's fingerprint and the
    requests deferred right now, the same parts the /action-items route
    uses. They join the tabs route's parts so a completed or new request
    cannot hide behind a 304."""
    return [file_fingerprint(items_ops.etag_paths(_tracks())), *deferred_now()]


def items_for_refs(refs: set[str], render_md: Callable[[str], str]) -> list[ActionItemOut]:
    """The requests that block one of these followups ("<track>/<name>"),
    oldest first; a withdrawn one is left out. The thread page's boxes."""
    rows = [d for d in _rows(refs) if d.get("outcome_kind") != "withdrawn"]
    rows.sort(key=lambda d: (d["created_at"], d["number"] or 0))
    return [_out(d, render_md) for d in rows]


def deferred_now() -> list[str]:
    """The open requests hidden right now: an ETag part, so one shows again
    when its time passes with no file changed."""
    return items_ops.deferred_ids(_tracks())


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()
    # The list holds hundreds of rows and is polled: a text is rendered once.
    render_md = functools.lru_cache(maxsize=8192)(render_md)

    @router.get("/action-items", response_model=ActionItemList, operation_id="list_action_items",
                responses={304: {"description": "Not modified"}})
    def list_action_items(request: Request, track: str = "",
                          _email: str = Depends(require_user)):
        picked = track_selection(track, sorted(core.Tracks(PATHS.root).dirs))
        return conditional_json(request, ["action-items", ",".join(picked), *badge_etag_parts()],
                                lambda: read_action_items(render_md, picked))

    @router.post("/action-items/{number}/answer", response_model=ActionItemAnswerOut,
                 operation_id="answer_action_item",
                 responses={400: {"description": "Refused"}, 404: {"description": "No such item"},
                            409: {"description": "Already closed"}})
    def answer_action_item(number: str, body: ActionItemAnswerIn,
                           _email: str = Depends(require_user)):
        # "item:<n>", "question:<n>", or a bare number: the item of that
        # number, else the registry record.
        m = re.fullmatch(r"(?:(item|question):)?(\d{1,9})", number)
        if not m:
            raise ApiError(404, "not_found", f"no action item {number}")

        def press(kind: str) -> dict:
            return action_answer.answer_item(
                f"{kind}:{m[2]}", body.action, key=body.key, text=body.text, until=body.until,
                tracks_dir=_tracks(), questions_root=PATHS.root)

        r = press(m[1] or "item")
        if not m[1] and r.get("error") == "not_found":
            r = press("question")
        if not r.get("ok"):
            code = r.get("error") or "refused"
            status = {"not_found": 404, "already_completed": 409}.get(code, 400)
            raise ApiError(status, code, r.get("message") or "Could not record the answer.")
        return ActionItemAnswerOut(
            number=int(m[2]), released=bool(r.get("released")), closed=bool(r.get("closed")),
            deferred_until=r.get("deferred_until") or "", warnings=r.get("warnings") or [])

    return router
