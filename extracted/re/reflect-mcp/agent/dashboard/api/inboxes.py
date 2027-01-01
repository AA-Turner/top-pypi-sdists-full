# @scry.entry
# id: code.dashboard-api-inboxes~802198a9
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:inbox", "inbox",
#        "topic:tracks", "tracks", "topic:api", "api", "U42",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/inboxes: the unread mail of many tracks in one list,
#   newest first, for the All-tracks Inbox facet. Reads the same folders
#   as a track's own Inbox tab (inbox/, inbox/.routing-n0/,
#   inbox/.routing-hold/, .instances/<n>/inbox/), so held mail shows, and
#   each row says which track it is for and where it waits. Filters:
#   q (words in the track, file name, subject or sender), track
#   (comma-separated; a name that is no track is ignored), range
#   (1h, 3h, 24h, 7d, 30d) or since and until on the message's time,
#   cursor (an offset) and limit. Answers conditional GET. Also: inboxes
#   API, all tracks inbox, waiting mail across tracks, held mail list,
#   list_inboxes, InboxesList.
# rationale: >
#   The originator could see Tracks, Wakes, Commitments, Reports and
#   Channels across tracks but not the mail waiting for them; a track's
#   page showed it only per track.
# applies: >
#   changing the Inbox facet of the All-tracks bar, adding a field to a
#   waiting-mail row, changing which folders count as waiting mail
# seeded_questions:
#   - "What does GET /api/v1/inboxes return?"
#   - "How do I list waiting mail for all tracks?"
#   - "inboxes api track filter range"
# @scry.entry.end
"""/api/v1/inboxes: unread mail across tracks."""
from __future__ import annotations

import functools
import time
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.api.lists import TrackCount, date_bounds_or_422, track_counts
from agent.dashboard.core import list_search as ls
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import tracks as core
from agent.dashboard.core.paths import PATHS
from agent.dashboard.core.reports import parse_when


class WaitingMail(BaseModel):
    track: str
    name: str
    subject: str
    sender: str
    at: str | None
    kind: str
    #: Where it waits: "inbox", "instance 0", "instance 2" or "held: no instance free".
    waits: str
    #: The message's own page: the track's message reader.
    href: str


class WaitingMailList(BaseModel):
    items: list[WaitingMail]
    next_cursor: str | None = None
    #: Messages the filters leave.
    total: int
    #: Messages waiting for all tracks, whatever the filters (the M of "N of M").
    all_total: int
    #: Every track the page can pick, and how many messages each has under the date filter.
    tracks: list[str]
    facets: list[TrackCount]


def _iso(when) -> str | None:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ") if when else None


# A search reads each message's header, and a mailbox holds thousands: the
# words are kept by path and mtime, so only the first search opens them all.
@functools.lru_cache(maxsize=20000)
def _header_words(path: str, mtime_ns: int) -> str:
    f = inst.message_fields(Path(path))
    return f"{f['subject']} {f['sender']}"


def _searched(p: Path) -> str:
    try:
        return _header_words(str(p), p.stat().st_mtime_ns)
    except OSError:
        return ""


def build_router(require_user, track_dirs: Callable[[], dict[str, Path]]) -> APIRouter:
    router = APIRouter()

    @router.get("/inboxes", response_model=WaitingMailList, operation_id="list_inboxes",
                responses={304: {"description": "Not modified"}})
    def list_inboxes(request: Request, track: str = "", cursor: str = "",
                     limit: int = Query(50, ge=1, le=200),
                     q: str = Query("", max_length=200),
                     range_: str = Query("", alias="range"), since: str = "", until: str = "",
                     _email: str = Depends(require_user)):
        """Unread mail of the tracks picked (all tracks without ``track``),
        newest first, held mail included. ``track`` is comma-separated.
        ``range`` (1h, 3h, 24h, 7d, 30d back from now) or ``since`` and
        ``until`` (ISO 8601, [since, until)) filter on the message's time.
        ``q``: words, each of which must appear in the track, the file name,
        the subject or the sender."""
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        bounds = date_bounds_or_422(range_, since, until)
        dirs = track_dirs()
        boxes = core.mailbox_dirs(PATHS.root)
        picked = track_selection(track, dirs)
        # A mailbox's mail is listed only when it is picked: the originator
        # keeps thousands of messages, and they are not mail waiting on a track.
        hidden = {n for n in boxes if n not in picked}
        dirs = {**dirs, **boxes}
        words = [w for w in q.lower().split() if w]
        folders = [(n, f) for n in sorted(dirs) for f, _label in core.waiting_mail_dirs(dirs[n])]

        def read() -> WaitingMailList:
            lo, hi = bounds()
            rows: list[tuple[str, Path, str]] = []
            for n in sorted(dirs):
                for p, label in core.waiting_mail(dirs[n]):
                    rows.append((n, p, label))
            # The file name starts with the send time; it orders and dates a row without opening it.
            def when(p: Path):
                w = parse_when(p.name[:20])
                return w.timestamp() if w else None
            all_total = sum(1 for r in rows if r[0] not in hidden)
            if words:
                def hay(r) -> str:
                    return f"{r[0]} {r[1].name} {_searched(r[1])}".lower()
                rows = [r for r in rows if all(w in hay(r) for w in words)]
            if lo is not None or hi is not None:
                rows = [r for r in rows if ls.in_range(when(r[1]), lo, hi)]
            by_track: dict[str, int] = {}
            for n, _p, _l in rows:
                by_track[n] = by_track.get(n, 0) + 1
            # The Track menu counts a hidden mailbox too, so it can be found.
            shown = [r for r in rows if (r[0] in picked if picked else r[0] not in hidden)]
            shown.sort(key=lambda r: (r[1].name, r[0]), reverse=True)
            items = []
            for n, p, label in shown[offset:offset + limit]:
                f = inst.message_fields(p)
                items.append(WaitingMail(track=n, name=p.name, subject=f["subject"], sender=f["sender"],
                                         at=_iso(f["at"]), kind=f["kind"], waits=label,
                                         href=f"/m/{p.name}" if n in boxes else f"/t/{n}/cm/{p.name}"))
            nxt = str(offset + limit) if offset + limit < len(shown) else None
            return WaitingMailList(items=items, next_cursor=nxt, total=len(shown),
                                   all_total=all_total,
                                   tracks=sorted(dirs), facets=track_counts(by_track))

        clock = str(int(time.time() // 60)) if range_ else ""
        etag = ["inboxes", track, str(offset), str(limit), " ".join(words), range_, clock, since, until,
                file_fingerprint([f for _n, f in folders])]
        return conditional_json(request, etag, read)

    return router
