# @scry.entry
# id: code.dashboard-api-inbox~b199eaf6
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:inbox", "inbox", "topic:read-state", "read-state",
#        "topic:react-migration", "react-migration",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The /api/v1 inbox routes (React migration unit P2, design 5.6 rows 9
#   to 12; spec.reflect-dashboard-inbox FR1 to FR4). GET /inbox lists the
#   originator inbox, newest first, with cursor (an offset) and limit, and
#   returns {items, next_cursor, total, unread, preview}; each item has
#   the file name, subject, sender, kind, summary, time, this user's
#   unread flag and, when the inbox_preview cookie is not off,
#   preview_html. The list takes a filter (from, kind, blocked, range,
#   since, until, q) run by core/inbox_filter.py on headers kept in
#   memory; then total counts the messages that pass, inbox_total and
#   unread count the whole inbox, an item whose search hit is only in
#   its text carries excerpt, and facets=1 adds the count beside each
#   option. GET /inbox/{name} returns one message (inbox folder,
#   then .consumed, then .read) with the header card fields and body_html;
#   it carries no read flag, so marking it read does not change it.
#   Since 2026-12-28 it also returns questions (up to five registry
#   question cards the body poses or names, api/inbox_questions.py) and
#   more_questions (the remaining numbers, drawn as links); the ETag
#   includes the registry log, so an answer invalidates a held 304.
#   GET never writes: POST /inbox/{name}/read marks one message read for
#   the signed-in user and POST /inbox/mark-all-read marks every message
#   in the folder; both return the unread count. POST /inbox/mark-read
#   takes the list's filter parameters and marks read exactly the
#   messages that filter selects now (refused with no filter); it
#   returns marked and unread. PUT /prefs/inbox-preview
#   sets the inbox_preview cookie (off, sm, md, lg; one year), the same
#   cookie the legacy page reads. POST /inbox/{name}/reply sends the
#   originator's reply to the sending track, marked typed_reply:
#   dashboard (not for the check user). Also: reply route,
#   typed_reply, inbox api, message api, mark read
#   api, mark all read api, mark these read, mark filtered read api,
#   inbox preview pref, unread count api,
#   list_inbox, get_message.
# rationale: >
#   The React Inbox page, the message reader and the shell's unread badge
#   read and write only through these routes; the read model is
#   core/inbox.py, shared with the legacy pages.
# applies: >
#   adding a field to an inbox row, changing how a message is marked
#   read, debugging the unread badge, reading the inbox from another
#   React page (Now), changing the preview sizes
# seeded_questions:
#   - "What does GET /api/v1/inbox return?"
#   - "How does the React dashboard mark an inbox message read?"
#   - "Where is the inbox_preview cookie set by the API?"
#   - "inbox api unread count mark-all-read"
# @scry.entry.end
# @scry.bind p2 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 9 to 12
"""/api/v1/inbox: the originator inbox, one message, and its read state."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, Field

from agent.dashboard.api import inbox_questions
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint
from agent.dashboard.api.questions import QuestionBlockData
from agent.dashboard.api.reports import ReportHeader, _header, _iso
from agent.dashboard.core import inbox as core
from agent.dashboard.core import inbox_filter as flt
from agent.dashboard.core import inbox_thread as thread
from agent.lib.inbox_protocol import read_kind
from agent.dashboard.core import reports as docs
from agent.dashboard.core.paths import PATHS
from agent.lib import message_index
from agent.lib.blocked_notice import TIES_PATH

PreviewSize = Literal["off", "sm", "md", "lg"]
PREVIEW_COOKIE = "inbox_preview"
PREVIEW_MAX_AGE = 365 * 24 * 3600


class InboxItem(BaseModel):
    name: str
    subject: str
    sender: str | None
    kind: str | None
    summary: str | None
    at: str | None
    unread: bool
    preview_html: str | None
    #: [before, hit, after]: the words around a search hit that is only
    #: in the message's text. None when there is no search, or the
    #: subject and summary hold every search word.
    excerpt: list[str] | None = None
    #: The message's `id:` front-matter field (a UUID); None without one.
    id: str | None = None


class SenderCount(BaseModel):
    name: str
    #: Messages from this track that would show with it picked.
    count: int
    #: Messages from this track in the whole inbox.
    total: int


class KindCount(BaseModel):
    name: str
    count: int


class InboxFacets(BaseModel):
    """The count beside each filter option, each with every other part
    of the filter applied."""
    senders: list[SenderCount]
    kinds: list[KindCount]
    blocked: int
    #: Blocked messages that need the originator (a part of ``blocked``).
    blocked_on_you: int = 0


class InboxList(BaseModel):
    items: list[InboxItem]
    next_cursor: str | None = None
    #: Messages in the list: those that pass the filter, or all of them.
    total: int
    #: Unread messages in the whole inbox, whatever the filter.
    unread: int
    preview: PreviewSize
    #: Messages in the whole inbox, whatever the filter.
    inbox_total: int = 0
    facets: InboxFacets | None = None
    #: Messages this user has archived (hidden from the list, kept on disk).
    archived_total: int = 0


class Message(BaseModel):
    name: str
    subject: str
    sender: str | None
    kind: str | None
    summary: str | None
    at: str | None
    header: ReportHeader | None
    body_html: str
    #: The message's `id:` front-matter field (a UUID); None without one.
    id: str | None = None
    #: Registry questions this message poses or names, as the question
    #: card takes them (rendered Markdown included); at most five.
    questions: list[QuestionBlockData] = Field(default_factory=list)
    #: Numbers of further detected questions, drawn as links only.
    more_questions: list[int] = Field(default_factory=list)


class MessagePlace(BaseModel):
    """Where the message with one `id:` is shown."""
    #: A path on this dashboard: /t/{track}/cm/{name}, or /m/{name}.
    href: str


class ConversationEntry(BaseModel):
    """One message of a conversation: the opened message or a reply."""
    #: The file name; opens at /inbox/{name} when the message is in the originator inbox.
    name: str
    #: True for the message the view was opened on.
    current: bool
    #: True when GET /inbox/{name} serves this entry (it is in the originator inbox).
    openable: bool
    id: str | None
    in_reply_to: str | None
    #: How it is tied to the message it answers: root, id, file or subject.
    link: Literal["root", "id", "file", "subject"]
    subject: str
    sender: str | None
    to: str | None
    kind: str | None
    at: str | None
    #: Where the file is: the folder it was sent to, or consumed once read.
    where: Literal["inbox", "consumed"]
    body_html: str


class Conversation(BaseModel):
    #: The whole conversation in time order, the opened message included.
    entries: list[ConversationEntry]


class ReadState(BaseModel):
    unread: int


class ArchiveState(BaseModel):
    #: Unread messages in the inbox, archived ones left out.
    unread: int
    #: Messages this user has archived.
    archived: int


class MarkedRead(BaseModel):
    #: Messages the filter selected, all of them now read for this user.
    marked: int
    #: Unread messages in the whole inbox after the change.
    unread: int


class InboxPreview(BaseModel):
    value: PreviewSize


class ReplyIn(BaseModel):
    """A reply to an open message (voice spec FR40, unit R7)."""
    text: str = Field(min_length=1, max_length=50_000)
    #: A finished drop to attach (the + button's upload), or None.
    drop: int | None = Field(default=None, ge=1)


class ReplySent(BaseModel):
    #: The track the reply was delivered to.
    to: str
    #: The reply's own `id:` (a UUID).
    id: str | None
    #: The `id:` of the message it answers; None when that message has none.
    in_reply_to: str | None


def may_reply(email: str) -> bool:
    """Whether a signed-in user may reply as the originator: the same
    'inbox' group the email reply path admits (agent/lib/users.py)."""
    from agent.lib import users as _users
    try:
        allowed = _users.inbox_emails(users_file=PATHS.secrets / "users.yaml")
    except Exception:  # an unreadable users.yaml admits no one
        return False
    return email.strip().lower() in allowed


def _drop_files(n: int) -> list[str]:
    """The files of drop ``n``, as paths a track can read; [] when it has none."""
    d = PATHS.drops / f"{n:04d}"
    if not d.is_dir():
        return []
    return [str(f) for f in sorted(d.iterdir()) if f.is_file() and not f.name.startswith(".")]


def _utc(when) -> str | None:
    return _iso(when.astimezone(docs.dt.timezone.utc)) if when else None


def _names(s: str) -> frozenset[str]:
    return frozenset(x.strip() for x in s.split(",") if x.strip())


def _filter_maker(q: str, sender: str, kind: str, blocked: bool, range_: str,
                  since: str, until: str, blocked_on: str = "") -> Callable[[], flt.InboxFilter]:
    """Check the filter's query parameters and return a function that
    builds the filter. A relative range is counted back from the time
    the function is called, so each call reads the clock again."""
    if range_ and range_ not in flt.RANGES:
        raise ApiError(422, "invalid_request", "range: one of " + ", ".join(flt.RANGES))
    if range_ and (since or until):
        raise ApiError(422, "invalid_request", "range: not together with since or until")
    bounds = {}
    for key, raw in (("since", since), ("until", until)):
        if raw:
            when = docs.parse_when(raw.replace(".000Z", "Z"))
            if when is None:
                raise ApiError(422, "invalid_request", f"{key}: not an ISO 8601 instant")
            bounds[key] = when.timestamp()
    words = flt.query_words(q)

    def the_filter() -> flt.InboxFilter:
        lo = bounds.get("since")
        if range_:
            lo = docs.dt.datetime.now(docs.dt.timezone.utc).timestamp() - flt.RANGES[range_]
        return flt.InboxFilter(senders=_names(sender), kinds=frozenset(map(read_kind, _names(kind))),
                               blocked=blocked, on_you=blocked_on == "you", since=lo,
                               until=bounds.get("until"), words=words)

    return the_filter


def list_inputs() -> list[str]:
    """What the unfiltered GET /inbox depends on; also the "inbox" change topic."""
    return [file_fingerprint([core.inbox_dir(PATHS.root), PATHS.read_receipts, PATHS.archived_receipts])]


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    def _unread(email: str) -> int:
        return core.unread_count(core.inbox_dir(PATHS.root), core.read_set(PATHS.read_receipts, email),
                                 core.archived_set(PATHS.archived_receipts, email))

    def _archived(email: str) -> int:
        have = {p.name for p in core.messages(core.inbox_dir(PATHS.root))}
        return len(core.archived_set(PATHS.archived_receipts, email) & have)

    @router.get("/inbox", response_model=InboxList, operation_id="list_inbox",
                responses={304: {"description": "Not modified"}})
    def list_inbox(request: Request, cursor: str = "", limit: int = Query(core.PAGE_SIZE, ge=1, le=200),
                   q: str = Query("", max_length=200),
                   sender: str = Query("", alias="from", max_length=2000),
                   kind: str = Query("", max_length=200),
                   blocked: bool = False,
                   blocked_on: str = Query("", pattern="^(you)?$"),
                   range_: str = Query("", alias="range"),
                   since: str = "", until: str = "",
                   facets: bool = False,
                   archived: bool = False,
                   email: str = Depends(require_user)):
        """The originator inbox, newest first; read state is the unread flag, not the order.

        Filters (all optional, combined with "and"): ``from`` and
        ``kind`` are comma-separated lists, and a message passes when
        it matches any entry; ``blocked`` keeps messages whose subject
        starts with "Blocked"; ``blocked_on=you`` keeps the Blocked
        messages that need the originator to do or decide something
        (with or without ``blocked``); ``range`` is 1h, 3h, 24h, 7d or 30d back
        from now; ``since`` and ``until`` are ISO 8601 instants, the
        range being [since, until); ``q`` is words, each of which must
        start some word of the subject, summary or text. ``facets``
        adds the count beside each option. The list leaves out the
        messages this user archived, and the counts do too; with
        ``archived`` it lists only those (newest first, the same filter).
        """
        d = core.inbox_dir(PATHS.root)
        receipts = PATHS.read_receipts
        size = core.normal_preview(request.cookies.get(PREVIEW_COOKIE))
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        the_filter = _filter_maker(q, sender, kind, blocked, range_, since, until, blocked_on)
        names = _names
        words = flt.query_words(q)

        filtering = the_filter().active
        shelf = PATHS.archived_receipts

        def read_filtered() -> InboxList:
            f = the_filter()
            seen = core.read_set(receipts, email)
            hidden = core.archived_set(shelf, email)
            every = flt.CACHE.headers(d)
            shelved = [h for h in every if h.name in hidden]
            headers = shelved if archived else [h for h in every if h.name not in hidden]
            res = flt.run(d, headers, f)
            # Newest first, read or not (FR1): marking read only clears the dot.
            rows = res.rows
            items = []
            for h in rows[offset:offset + limit]:
                hit = flt.excerpt(d, h, f.words) if f.words else None
                snippet = ""
                if size != "off" and not hit:
                    snippet = core.preview_text(core.summarise(d / h.name)["body"], size)
                items.append(InboxItem(name=h.name, subject=h.subject, sender=h.sender, kind=h.kind,
                                       summary=h.summary, at=_utc(h.when), unread=h.name not in seen,
                                       preview_html=render_md(snippet) if snippet else None,
                                       excerpt=hit, id=h.id))
            nxt = str(offset + limit) if offset + limit < len(rows) else None
            counts = None
            if facets:
                counts = InboxFacets(
                    senders=[SenderCount(name=n, count=res.by_sender.get(n, 0), total=t)
                             for n, t in sorted(res.sender_totals.items(), key=lambda kv: (-kv[1], kv[0]))],
                    kinds=[KindCount(name=k, count=c)
                           for k, c in sorted(res.by_kind.items(), key=lambda kv: (-kv[1], kv[0]))],
                    blocked=res.blocked, blocked_on_you=res.blocked_on_you)
            return InboxList(items=items, next_cursor=nxt, total=len(rows),
                             unread=sum(1 for h in every if h.name not in seen and h.name not in hidden),
                             preview=size, inbox_total=len(headers), facets=counts,
                             archived_total=len(shelved))

        if filtering or facets or archived:
            # A relative range moves with the clock: one answer a minute.
            clock = str(int(docs.dt.datetime.now().timestamp() // 60)) if range_ else ""
            parts = ["inbox-filter", email, str(offset), str(limit), size, " ".join(words),
                     ",".join(sorted(names(sender))), ",".join(sorted(names(kind))), str(blocked), blocked_on,
                     range_, clock, since, until, str(facets), str(archived),
                     file_fingerprint([d, receipts, shelf, PATHS.root / TIES_PATH])]
            return conditional_json(request, parts, read_filtered)

        def read() -> InboxList:
            seen = core.read_set(receipts, email)
            hidden = core.archived_set(shelf, email)
            every = core.ordered(core.messages(d), seen)
            paths = [p for p in every if p.name not in hidden]
            items = []
            for p in paths[offset:offset + limit]:
                row = core.summarise(p)
                snippet = core.preview_text(row["body"], size)
                items.append(InboxItem(name=row["name"], subject=row["subject"], sender=row["sender"],
                                       kind=row["kind"], summary=row["summary"], at=_utc(row["when"]),
                                       unread=p.name not in seen,
                                       preview_html=render_md(snippet) if snippet else None,
                                       id=row["id"]))
            nxt = str(offset + limit) if offset + limit < len(paths) else None
            return InboxList(items=items, next_cursor=nxt, total=len(paths),
                             unread=sum(1 for p in paths if p.name not in seen), preview=size,
                             inbox_total=len(paths), archived_total=len(every) - len(paths))

        parts = ["inbox", email, str(offset), str(limit), size, *list_inputs()]
        return conditional_json(request, parts, read)

    @router.post("/inbox/mark-all-read", response_model=ReadState, operation_id="mark_all_read")
    def mark_all_read(email: str = Depends(require_user)):
        names = [p.name for p in core.messages(core.inbox_dir(PATHS.root))]
        if names:
            core.mark_read(PATHS.read_receipts, email, names)
        return ReadState(unread=_unread(email))

    @router.post("/inbox/mark-read", response_model=MarkedRead, operation_id="mark_filtered_read")
    def mark_filtered_read(q: str = Query("", max_length=200),
                           sender: str = Query("", alias="from", max_length=2000),
                           kind: str = Query("", max_length=200),
                           blocked: bool = False,
                           blocked_on: str = Query("", pattern="^(you)?$"),
                           range_: str = Query("", alias="range"),
                           since: str = "", until: str = "",
                           email: str = Depends(require_user)):
        """Mark read, for the signed-in user, every message the filter
        selects: the filter of GET /inbox, read again on the server now,
        not a list of names the page has loaded. Without a filter the
        request is refused; POST /inbox/mark-all-read covers the whole
        folder. Read state only: no message is moved or consumed.
        """
        f = _filter_maker(q, sender, kind, blocked, range_, since, until, blocked_on)()
        if not f.active:
            raise ApiError(422, "invalid_request",
                           "no filter: use POST /inbox/mark-all-read for the whole inbox")
        d = core.inbox_dir(PATHS.root)
        hidden = core.archived_set(PATHS.archived_receipts, email)
        rows = flt.run(d, [h for h in flt.CACHE.headers(d) if h.name not in hidden], f).rows
        if rows:
            core.mark_read(PATHS.read_receipts, email, [h.name for h in rows])
        return MarkedRead(marked=len(rows), unread=_unread(email))

    @router.get("/msg/{msg_id}", response_model=MessagePlace, operation_id="get_message_place",
                responses={404: {"description": "No message has this id"}})
    def get_message_place(msg_id: str, _email: str = Depends(require_user)):
        # The React page of a /msg/<id> link followed inside the app.
        href = message_index.href(PATHS.root / "agent" / "runtime" / "tracks", msg_id)
        if href is None:
            raise ApiError(404, "not_found", "No message has this ID.")
        return MessagePlace(href=href)

    @router.get("/inbox/{name}", response_model=Message, operation_id="get_message",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such message"}})
    def get_message(request: Request, name: str, _email: str = Depends(require_user)):
        p = core.find_message(core.inbox_dir(PATHS.root), name)
        if p is None:
            raise ApiError(404, "not_found", "No such message.")

        def read() -> Message:
            hdr, body = docs.split_report(p.read_text(errors="replace"))
            cards, more = inbox_questions.message_questions(body, render_md)
            return Message(name=name, subject=str(hdr.get("subject") or name),
                           sender=core._text(hdr.get("from")), kind=read_kind(hdr.get("kind")) or None,
                           summary=core._text(hdr.get("summary")),
                           at=_utc(docs.parse_when(hdr.get("at"))),
                           header=_header(hdr, p.stem), body_html=render_md(body),
                           id=docs.message_id(hdr), questions=cards, more_questions=more)

        # The registry's fingerprint too: an answer changes the cards
        # without touching the message file.
        parts = ["message", name, str(p), file_fingerprint([p]),
                 inbox_questions.registry_fingerprint()]
        return conditional_json(request, parts, read)

    @router.get("/inbox/{name}/conversation", response_model=Conversation,
                operation_id="get_conversation",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such message"}})
    def get_conversation(request: Request, name: str, _email: str = Depends(require_user)):
        """The opened message and every reply to it, in time order.

        Replies are found by ``in_reply_to`` (a message id, or a file name),
        in the originator inbox and in the inboxes of the tracks the
        conversation touches, consumed folders and instance inboxes
        included, so a reply a track has already consumed still shows.
        A message with nothing linked to it answers one entry.
        """
        found = thread.conversation(PATHS.root, name)
        if found is None:
            raise ApiError(404, "not_found", "No such message.")
        paths = [e["head"].path for e in found]

        def read() -> Conversation:
            out = []
            for e in thread.conversation(PATHS.root, name) or []:
                h = e["head"]
                try:
                    _, body = docs.split_report(h.path.read_text(errors="replace"))
                except OSError:
                    continue
                when = docs.parse_when(h.at)
                out.append(ConversationEntry(
                    name=h.name, current=e["current"], link=e["link"],
                    openable=core.find_message(core.inbox_dir(PATHS.root), h.name) == h.path,
                    id=h.id or None, in_reply_to=h.in_reply_to or h.in_reply_to_file or None,
                    subject=h.subject or h.name, sender=h.sender or None, to=h.to or None,
                    kind=h.kind or None, at=_utc(when),
                    where="consumed" if h.path.parent.name.startswith(".") else "inbox",
                    body_html=render_md(body)))
            return Conversation(entries=out)

        parts = ["conversation", name, *[str(p) for p in paths], file_fingerprint(paths)]
        return conditional_json(request, parts, read)

    @router.post("/inbox/{name}/reply", response_model=ReplySent, operation_id="reply_to_message",
                 responses={403: {"description": "Not the originator"},
                            404: {"description": "No such message"}})
    def reply_to_message(name: str, body: ReplyIn, email: str = Depends(require_user)):
        """Reply to an inbox message, as the originator.

        The reply goes to the track that sent the message, as an inbox
        message from the originator whose ``in_reply_to`` is the opened
        message's ``id:``. It is written by the same send as ``reflect
        track send`` (agent/cli/ops/track.py, send_to_track), so the
        inbox protocol's validator and the secret guard run before
        anything is written. The message carries ``typed_reply:
        dashboard``, which marks it as typed by the originator, except
        when the check user of a live check sends it. Only users in the
        'inbox' group, the group the email reply path admits, may send. A ``drop`` adds the
        attachment frontmatter and note the email path writes.
        """
        from agent.cli.ops.track import send_to_track
        from agent.dashboard.check_login import is_check_user
        from agent.lib.inbox_reply import attached_drop_note, reply_subject
        from agent.runtime import inbox_answers
        if not may_reply(email):
            raise ApiError(403, "forbidden", "Only the originator can reply.")
        p = core.find_message(core.inbox_dir(PATHS.root), name)
        if p is None:
            raise ApiError(404, "not_found", "No such message.")
        hdr, _ = docs.split_report(p.read_text(errors="replace"))
        track = core._text(hdr.get("from"))
        if not track or track == "originator":
            raise ApiError(422, "invalid_request", "This message has no track to reply to.")
        text = body.text.strip()
        if not text:
            raise ApiError(422, "invalid_request", "text: the reply is empty")
        extra = None
        if body.drop is not None:
            files = _drop_files(body.drop)
            if not files:
                raise ApiError(422, "invalid_request", f"drop: drop {body.drop} has no files")
            extra = {"attachments_drop": body.drop}
            text += attached_drop_note(body.drop, files, "files")
        from agent.lib.inbox_protocol import is_uuid_v4
        # An old message's id may not be a UUID v4, which the validator refuses.
        parent = docs.message_id(hdr)
        parent = parent if parent and is_uuid_v4(parent) else None
        if parent is None:
            # No UUID to point at: name the file, so the reply still shows under it.
            extra = {**(extra or {}), "in_reply_to_file": name}
        res = send_to_track(track, text, tracks_dir=PATHS.tracks, sender="originator", kind="report",
                            subject=reply_subject(str(hdr.get("subject") or "")),
                            in_reply_to=parent, extra_frontmatter=extra,
                            # A wake's live check is not the originator typing.
                            typed_reply=None if is_check_user(email) else "dashboard")
        if not res.get("ok"):
            # Name the field and the rule, not the number of violations: the
            # originator reads this and has to know what to change.
            why = "; ".join(str(v["message"]) for v in res.get("violations") or [])
            raise ApiError(422, "invalid_request",
                           f"{why}. No file written." if why
                           else str(res.get("message") or "Send refused."))
        sent_id = None
        if res.get("inbox_path"):
            # The reply pass reads it for answers to open questions; the
            # request does not wait for it.
            inbox_answers.start_reply(PATHS.root, res["inbox_path"])
            got, _ = docs.split_report(Path(res["inbox_path"]).read_text(errors="replace"))
            sent_id = docs.message_id(got)
        return ReplySent(to=track, id=sent_id, in_reply_to=parent)

    @router.post("/inbox/{name}/read", response_model=ReadState, operation_id="mark_message_read",
                 responses={404: {"description": "No such message"}})
    def mark_message_read(name: str, email: str = Depends(require_user)):
        if core.find_message(core.inbox_dir(PATHS.root), name) is None:
            raise ApiError(404, "not_found", "No such message.")
        if name not in core.read_set(PATHS.read_receipts, email):
            core.mark_read(PATHS.read_receipts, email, [name])
        return ReadState(unread=_unread(email))

    @router.post("/inbox/{name}/archive", response_model=ArchiveState, operation_id="archive_message",
                 responses={404: {"description": "No such message"}})
    def archive_message(name: str, email: str = Depends(require_user)):
        """Hide a message from this user's inbox list and unread counts.

        Archiving an unread message also marks it read. Display state
        only: the message file is not moved, written or renamed, and the
        tracks read their inboxes as before.
        """
        if core.find_message(core.inbox_dir(PATHS.root), name) is None:
            raise ApiError(404, "not_found", "No such message.")
        if name not in core.read_set(PATHS.read_receipts, email):
            core.mark_read(PATHS.read_receipts, email, [name])
        core.archive(PATHS.archived_receipts, email, [name])
        return ArchiveState(unread=_unread(email), archived=_archived(email))

    @router.post("/inbox/{name}/unarchive", response_model=ArchiveState, operation_id="unarchive_message",
                 responses={404: {"description": "No such message"}})
    def unarchive_message(name: str, email: str = Depends(require_user)):
        """Return an archived message to this user's inbox list."""
        if core.find_message(core.inbox_dir(PATHS.root), name) is None:
            raise ApiError(404, "not_found", "No such message.")
        core.unarchive(PATHS.archived_receipts, email, [name])
        return ArchiveState(unread=_unread(email), archived=_archived(email))

    @router.put("/prefs/inbox-preview", response_model=InboxPreview, operation_id="set_inbox_preview")
    def set_inbox_preview(body: InboxPreview, response: Response, _email: str = Depends(require_user)):
        response.set_cookie(PREVIEW_COOKIE, body.value, max_age=PREVIEW_MAX_AGE,
                            httponly=False, samesite="lax")
        return body

    return router
