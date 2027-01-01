# @scry.entry
# id: code.dashboard-api-questions~2c4401ad
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:question-registry", "question-registry", "questions-page",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/questions and /api/v1/questions/{n}, the data of the
#   dashboard's Questions page. The list reads the question registry
#   (agent/lib/questions.py) and filters by state (open, answered, closed,
#   all), text, date posed, track that posed, and kind of poser (tracks,
#   asks, sessions). One question adds its lettered block, its history
#   (posed, answered, delivered, replaced) and links to the ask, track,
#   wake and directives. A request (an action item) also carries
#   waiting_html, the followups waiting on it (action_request_lines).
#   Question, context and option labels are rendered
#   from Markdown. It records no answer: the page's card posts to
#   /voice/asks/question-answer. Also: questions api, list_questions,
#   get_question, question registry browser, superseded by, posed by.
# rationale: >
#   The registry was readable only from the shell and from one ask's page,
#   so the originator could not browse it.
# applies: >
#   changing the Questions page's data, adding a field to a question row,
#   adding a kind of item to the registry that the page must show
# seeded_questions:
#   - "What does GET /api/v1/questions return?"
#   - "How does the Questions page filter the registry?"
#   - "questions api history links"
# @scry.entry.end
"""/api/v1/questions: the question registry, list and one question.

A new kind of registry item (design.action-items-into-question-registry)
needs: a ``kind`` other than "question" from :func:`_kind`, its own state
words in :func:`_status`, and its own answer controls on the page. The
filters, paging, history and links here do not depend on the kind.
"""
from __future__ import annotations

import datetime as _dt
import html
import os
import re
from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Query, Request
from markdown_it import MarkdownIt
from pydantic import BaseModel

from agent.cli.ops import action_request_lines
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.api.lists import TrackCount, date_bounds_or_422, track_counts
from agent.dashboard.core import list_search as ls
from agent.dashboard.core.paths import PATHS
from agent.dashboard.question_html import context_html
from agent.lib import question_delivery as QD
from agent.lib import questions as Q

QuestionState = Literal["open", "answered", "closed"]
STATES = ("open", "answered", "closed", "all")
BY = {"tracks": "track", "asks": "ask", "sessions": "session"}

# Links are off: a row is itself a link, and an option is a button.
_INLINE = MarkdownIt("commonmark", {"html": False}).disable(["link", "autolink", "image"])


class QuestionPoser(BaseModel):
    #: track, ask, session or import.
    kind: str
    label: str
    href: str | None = None


class QuestionOption(BaseModel):
    key: str
    label: str
    label_html: str
    recommended: bool


class QuestionAnswer(BaseModel):
    keys: list[str]
    #: The options picked, as they were worded.
    picked: list[QuestionOption]
    text: str | None
    at: str | None
    via: str | None


class QuestionItem(BaseModel):
    n: int
    #: What the row is. Only "question" today.
    kind: str
    state: QuestionState
    #: "Open", "Answered", "Withdrawn", "Superseded by 12", "Pruned", "Moot".
    status: str
    q: str
    q_html: str
    posed_at: str
    poser: QuestionPoser
    recommended: QuestionOption | None
    answer: QuestionAnswer | None
    #: What a request to do something needs (test, key, drop, reminder);
    #: "" on a question the person answers.
    need_type: str = ""


class QuestionCounts(BaseModel):
    open: int
    answered: int
    closed: int
    all: int


class QuestionList(BaseModel):
    items: list[QuestionItem]
    next_cursor: str | None = None
    total: int
    #: The whole registry by state, whatever the filters.
    counts: QuestionCounts
    #: Tracks that have posed a question.
    tracks: list[str]
    #: Per track, the questions that would show with it picked.
    facets: list[TrackCount]


class QuestionPicked(BaseModel):
    keys: list[str]
    text: str | None
    at: str | None
    via: str | None


class QuestionDelivery(BaseModel):
    state: Literal["delivered", "undelivered"]
    phase: str | None = None
    text: str


class QuestionReplaced(BaseModel):
    by: int | None
    #: Kept for the card widget; this page links by number.
    ask: str = ""
    q: str


class QuestionBlockData(BaseModel):
    """The shape the ask page's question card takes, plus rendered text."""

    n: int
    state: str
    q: str
    q_html: str
    context: str
    context_html: str
    options: list[QuestionOption]
    answered: QuestionPicked | None
    delivery: QuestionDelivery | None
    superseded: QuestionReplaced | None
    #: What waits on a request, rendered Markdown; "" on a plain question.
    waiting_html: str = ""


class QuestionLink(BaseModel):
    label: str
    href: str


class QuestionEvent(BaseModel):
    at: str
    text: str
    href: str | None = None


class QuestionRoutingFork(BaseModel):
    """One answer routing fork of the question: the ask reflect started by
    itself to deliver the answer."""

    ask_id: str
    #: The ask's page.
    href: str
    #: running, done, error, cancelled, timeout or turn_limit.
    status: str
    started_at: str
    finished_at: str
    #: What the fork said when it ended; "" while it runs.
    result_html: str
    #: The directives it sent.
    sent: list[QuestionLink]
    #: The no-action note, when it recorded one instead of sending.
    note: str | None = None


class QuestionDetail(BaseModel):
    kind: str
    status: str
    posed_at: str
    poser: QuestionPoser
    question: QuestionBlockData
    history: list[QuestionEvent]
    links: list[QuestionLink]
    routing: list[QuestionRoutingFork] = []
    need_type: str = ""


def _ask_files() -> list[Path]:
    """The job store and the ask ledger, where the routing forks are."""
    from agent.dashboard import voice_ledger, voice_page  # noqa: PLC0415
    return [voice_page._jobs_file(), voice_ledger.ledger_file()]


def _routing(v: dict, render_md: Callable[[str], str]) -> list[QuestionRoutingFork]:
    from agent.dashboard import answer_routing_asks, voice_ledger, voice_page  # noqa: PLC0415
    forks = answer_routing_asks.forks_for(
        v["n"], voice_page.jobs_snapshot(routing=True).values(), voice_ledger.read_rows())
    steps = [s for a in v.get("answers") or [] for s in a.get("delivered") or []]
    by_track = {str(s.get("to")): _message_href(s) for s in steps if _message_href(s)}
    note = next((_plain(str(s.get("text") or "")) for s in reversed(steps)
                 if s.get("id") == "note" and s.get("text")), None)
    out = []
    for f in forks:
        sent = []
        for d in f["directives"]:
            track = str(d.get("track") or "")
            href = f"/msg/{d['message_id']}" if d.get("message_id") else by_track.get(track)
            if href:
                sent.append(QuestionLink(label=f"Directive to {track}", href=href))
        out.append(QuestionRoutingFork(
            ask_id=f["ask_id"], href=f"/asks?f=routing&ask={f['ask_id']}", status=f["status"],
            started_at=f["started_at"], finished_at=f["finished_at"],
            result_html=render_md(f["result"]) if f["result"] else "", sent=sent))
    # The note is the answer's, so it stands under the newest fork that sent nothing.
    if note:
        for row in reversed(out):
            if not row.sent and row.status == "done":
                row.note = note
                break
    return out


def _root():
    return os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or PATHS.root


def _inline(text: str) -> str:
    return _INLINE.renderInline(text or "")


def _plain(text: str) -> str:
    """The words of a line of Markdown, for a place that shows plain text."""
    return html.unescape(re.sub(r"<[^>]+>", "", _inline(text)))


def _kind(v: dict) -> str:
    return "question"


def _state(v: dict) -> str:
    return "closed" if v["state"] == "withdrawn" else v["state"]


def _replaced_by(v: dict) -> int | None:
    return (v.get("closed") or {}).get("superseded_by")


def _status(v: dict) -> str:
    if v["state"] != "withdrawn":
        return v["state"].capitalize()
    by = _replaced_by(v)
    if by is not None:
        return f"Superseded by {by}"
    return str(v.get("reason") or "withdrawn").capitalize()


def _by_kind(v: dict) -> str:
    return str((v.get("by") or {}).get("kind") or "session")


def _track_of(v: dict) -> str:
    by = v.get("by") or {}
    return str(by.get("track") or "") if by.get("kind") == "track" else ""


def _poser(v: dict) -> QuestionPoser:
    by = v.get("by") or {}
    kind = _by_kind(v)
    if kind == "track" and by.get("track"):
        t = str(by["track"])
        return QuestionPoser(kind=kind, label=t, href=f"/t/{t}")
    if kind == "ask" and by.get("ask_id"):
        a = str(by["ask_id"])
        return QuestionPoser(kind=kind, label=f"ask {a}", href=f"/asks?ask={a}")
    return QuestionPoser(kind=kind, label="imported" if kind == "import" else "a session")


def _option(v: dict, o: dict) -> QuestionOption:
    return QuestionOption(key=o["key"], label=o["label"], label_html=_inline(o["label"]),
                          recommended=o["key"] == v.get("rec"))


def _last_answer(v: dict) -> dict | None:
    return (v.get("answers") or [None])[-1]


def _picked(v: dict, keys: list[str]) -> list[QuestionOption]:
    return [_option(v, o) for o in v.get("options") or [] if o["key"] in keys]


def _item(v: dict) -> QuestionItem:
    rec = next((o for o in v.get("options") or [] if o["key"] == v.get("rec")), None)
    ans = _last_answer(v)
    answer = None
    if ans and v["state"] == "answered":
        keys = ans.get("keys") or []
        answer = QuestionAnswer(keys=keys, picked=_picked(v, keys), text=ans.get("text"),
                                at=ans.get("ts"), via=ans.get("via"))
    return QuestionItem(n=v["n"], kind=_kind(v), state=_state(v), status=_status(v),
                        q=v.get("q") or "", q_html=_inline(v.get("q") or ""),
                        posed_at=v.get("ts") or "", poser=_poser(v),
                        recommended=_option(v, rec) if rec else None, answer=answer,
                        need_type=(v.get("need_type") or "") if v.get("kind") == "do" else "")


def _ts(iso: str) -> float | None:
    try:
        return _dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _haystack(v: dict) -> str:
    parts = [str(v["n"]), v.get("q") or "", v.get("context") or ""]
    parts += [o.get("label") or "" for o in v.get("options") or []]
    parts += [str(a.get("text") or "") for a in v.get("answers") or []]
    return " ".join(parts).lower()


def _all(root) -> list[dict]:
    try:
        return Q.list_questions("all", root=root)["questions"]
    except Q.QuestionError as exc:
        raise ApiError(503, "unavailable", f"The question registry could not be read: {exc}")


def waiting_html(v: dict, render_md) -> str:
    """The card's waiter list, from the followups the registry holds now."""
    said = action_request_lines.card_markdown(Path(_root()) / "agent" / "runtime" / "tracks", v)
    return render_md(said) if said else ""


def _block(v: dict, by_n: dict[int, dict], render_md) -> QuestionBlockData:
    ans = _last_answer(v)
    delivery = None
    if ans:
        d = v.get("delivery") or {}
        text = QD.person_text(d)
        if text:
            delivery = QuestionDelivery(state=d["state"], phase=d.get("phase"), text=text)
    replaced = None
    if v["state"] == "withdrawn" and (_replaced_by(v) is not None or v.get("reason") == "superseded"):
        new = _replaced_by(v)
        replaced = QuestionReplaced(by=new, q=(by_n.get(new) or {}).get("q") or "")
    context = v.get("context") or ""
    return QuestionBlockData(
        n=v["n"], state=v["state"], q=v.get("q") or "", q_html=_inline(v.get("q") or ""),
        context=context, context_html=context_html(context, render_md),
        options=[_option(v, o) for o in v.get("options") or []],
        answered=QuestionPicked(keys=ans.get("keys") or [], text=ans.get("text"),
                                at=ans.get("ts"), via=ans.get("via")) if ans else None,
        delivery=delivery, superseded=replaced, waiting_html=waiting_html(v, render_md))


def _message_href(step: dict) -> str | None:
    to, msg = step.get("to"), step.get("msg")
    return f"/t/{to}/cm/{msg}" if step.get("ok") and to and msg else None


def _step_event(step: dict) -> tuple[str, str | None] | None:
    """(words, href) for one delivery step, or None when it says nothing."""
    sid = str(step.get("id") or "")
    name, _, track = sid.partition(":")
    failed = "" if step.get("ok") else " (failed)"
    if name == "directive":
        return f"Directive sent to {track}{failed}", _message_href(step)
    if name == "decision":
        return f"Decision sent to {track}{failed}", _message_href(step)
    if name == "fork":
        href = f"/asks?ask={step['ask']}" if step.get("ask") else None
        return "reflect took the answer to deliver it", href
    if name == "followups":
        n = len(step.get("touched") or [])
        if not n:
            return None
        return f"{n} waiting commitment{'' if n == 1 else 's'} released or closed", None
    if name == "note":
        return _plain(str(step.get("text") or "Noted")), None
    return f"{sid}{failed}", None


def _who(by: dict) -> str:
    if by.get("kind") == "track" and by.get("track"):
        return str(by["track"])
    if by.get("kind") == "ask" and by.get("ask_id"):
        return f"ask {by['ask_id']}"
    return ""


def _history(v: dict, hist: list[dict]) -> list[QuestionEvent]:
    labels = {o["key"]: o["label"] for o in v.get("options") or []}
    out: list[QuestionEvent] = []
    for h in hist:
        ev, at = h.get("ev"), h.get("ts") or ""
        if ev == "posed":
            out.append(QuestionEvent(at=at, text=f"Posed by {_poser(v).label}", href=_poser(v).href))
        elif ev == "answered":
            said = [f"{k}: {labels[k]}" if k in labels else k for k in h.get("keys") or []]
            if h.get("text"):
                said.append(str(h["text"]))
            out.append(QuestionEvent(at=at, text=_plain("Answered " + "; ".join(said))))
        elif ev == "withdrawn":
            why = f": {h['why']}" if h.get("why") else ""
            out.append(QuestionEvent(at=at, text=_plain(f"Closed as {h.get('reason') or 'withdrawn'}{why}")))
        elif ev == "reopened":
            out.append(QuestionEvent(at=at, text="Reopened"))
        elif ev == "watched":
            out.append(QuestionEvent(at=at, text=f"{h.get('track')} asked to be told the answer"))
    # Delivery steps of the newest answer; each is one line with its link.
    ans = _last_answer(v) or {}
    done_at = {sid: h.get("ts") or "" for h in hist if h.get("ev") == "delivered"
               for sid, _ok in h.get("steps") or []}
    for step in ans.get("delivered") or []:
        words = _step_event(step)
        if words:
            out.append(QuestionEvent(at=done_at.get(step.get("id")) or ans.get("ts") or "",
                                     text=words[0], href=words[1]))
    return sorted(out, key=lambda e: e.at)


def _links(v: dict, replaces: list[int]) -> list[QuestionLink]:
    by = v.get("by") or {}
    out: list[QuestionLink] = []
    poser = _poser(v)
    if poser.href:
        word = "Posed by the ask" if poser.kind == "ask" else f"Track {poser.label}"
        out.append(QuestionLink(label=word, href=poser.href))
    if poser.kind == "track" and by.get("wake"):
        out.append(QuestionLink(label="The wake that posed it",
                                href=f"/w/{by.get('track')}/{by['wake']}"))
    for step in (_last_answer(v) or {}).get("delivered") or []:
        href = _message_href(step)
        if href:
            out.append(QuestionLink(label=f"Message to {step['to']}", href=href))
        elif str(step.get("id")) == "fork" and step.get("ask"):
            out.append(QuestionLink(label="The ask that delivered the answer",
                                    href=f"/asks?ask={step['ask']}"))
    new = _replaced_by(v)
    if new is not None:
        out.append(QuestionLink(label=f"Replaced by question {new}", href=f"/questions/{new}"))
    for old in replaces:
        out.append(QuestionLink(label=f"Replaces question {old}", href=f"/questions/{old}"))
    return out


def list_inputs(root=None) -> list[str]:
    """What GET /questions depends on; also the "questions" change topic."""
    return [file_fingerprint([Q.log_path(root or PATHS.root)])]


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/questions", response_model=QuestionList, operation_id="list_questions",
                responses={304: {"description": "Not modified"}})
    def list_questions(request: Request, state: str = "open", track: str = "", by: str = "",
                       cursor: str = "", limit: int = Query(30, ge=1, le=200),
                       q: str = Query("", max_length=200),
                       range_: str = Query("", alias="range"),
                       since: str = "", until: str = "",
                       _email: str = Depends(require_user)):
        """Questions of one state, newest first. Filters (combined with
        "and"): ``track`` (the tracks that posed, comma-separated), ``by``
        (tracks, asks or sessions), ``q`` (words, each of which must start a
        word of the number, question, context, option labels or answer) and
        the time posed: ``range`` or ``since`` and ``until``."""
        root = _root()
        state_ = state if state in STATES else "open"
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        bounds = date_bounds_or_422(range_, since, until)
        search = ls.Search(q)

        def read() -> QuestionList:
            views = _all(root)
            names = sorted({t for t in map(_track_of, views) if t})
            # A track that has posed nothing is still a filter: it matches nothing.
            tracks_dir = Path(root) / "agent" / "runtime" / "tracks"
            dirs = [d.name for d in tracks_dir.iterdir() if d.is_dir()] if tracks_dir.is_dir() else []
            picked = track_selection(track, [*names, *dirs])
            lo, hi = bounds()
            counts = {"open": 0, "answered": 0, "closed": 0, "all": len(views)}
            by_track: dict[str, int] = {}
            shown = []
            for v in views:
                s = _state(v)
                counts[s] += 1
                if state_ not in ("all", s):
                    continue
                if by in BY and _by_kind(v) != BY[by]:
                    continue
                if not ls.in_range(_ts(v.get("ts") or ""), lo, hi):
                    continue
                if search and not search.matches(_haystack(v), None):
                    continue
                t = _track_of(v)
                if t:
                    by_track[t] = by_track.get(t, 0) + 1
                if picked and t not in picked:
                    continue
                shown.append(v)
            nxt = str(offset + limit) if offset + limit < len(shown) else None
            return QuestionList(items=[_item(v) for v in shown[offset:offset + limit]],
                                next_cursor=nxt, total=len(shown), counts=QuestionCounts(**counts),
                                tracks=names, facets=track_counts(by_track))

        # A relative range moves with the clock: one answer a minute.
        clock = str(int(_dt.datetime.now().timestamp() // 60)) if range_ else ""
        parts = ["questions", state_, track, by, str(offset), str(limit), " ".join(search.words),
                 range_, clock, since, until, *list_inputs(root)]
        return conditional_json(request, parts, read)

    @router.get("/questions/{n}", response_model=QuestionDetail, operation_id="get_question",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such question"}})
    def get_question(request: Request, n: int, _email: str = Depends(require_user)):
        root = _root()

        def read() -> QuestionDetail:
            got = Q.show(n, root=root) if n > 0 else {"found": False}
            if not got.get("found"):
                raise ApiError(404, "not_found", f"There is no question {n}.")
            v = got["question"]
            by_n = {o["n"]: o for o in _all(root)}
            # A replacement is recorded on either side: the new question's
            # ``supersedes``, or the old one's ``superseded_by``.
            replaces = sorted({*(v.get("supersedes") or []),
                               *(o for o, w in by_n.items() if _replaced_by(w) == n)})
            return QuestionDetail(kind=_kind(v), status=_status(v), posed_at=v.get("ts") or "",
                                  poser=_poser(v), question=_block(v, by_n, render_md),
                                  history=_history(v, got.get("history") or []), links=_links(v, replaces),
                                  routing=_routing(v, render_md),
                                  need_type=(v.get("need_type") or "") if v.get("kind") == "do" else "")

        return conditional_json(
            request, ["question", str(n), list_inputs(root)[0], file_fingerprint(_ask_files())], read)

    return router
