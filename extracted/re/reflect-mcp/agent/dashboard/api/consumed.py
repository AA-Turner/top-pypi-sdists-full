# @scry.entry
# id: code.dashboard-api-consumed-selection~8781c96c
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:consumed", "consumed", "topic:tracks-view", "tracks-view",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/consumed (tracks-view U2, design
#   design.tracks-unified-view~9c2567fa section 9 U2 and Backend): the
#   consumed inbox messages of a selection of tracks (?track=a,b; none
#   is all tracks), merged newest first by the message's at time (or
#   file-name prefix), each row naming its track and instance. q narrows
#   the rows to messages whose sender, subject or message text contains
#   it, case-insensitive, before paging; the body is read only when q is
#   present. Cursor/limit paging (30 a page, limit at most 200) with
#   items, total (rows after q, before paging) and next_cursor (null on
#   the last page); a selection with no consumed messages answers an
#   empty page with total 0. Conditional GET on the consumed folders'
#   mtimes. Also: consumed selection api, list_consumed, consumed
#   messages for a selection, q sender subject message text, consumed
#   merge newest first, SelectionMessage.
# rationale: >
#   The merged Tracks view's Consumed tab (U8) reads this one endpoint
#   for every selection instead of one call per track.
# applies: >
#   building the merged Consumed tab, changing the consumed message
#   list, adding q search to a consumed read, debugging a missing
#   consumed row on the Tracks view
# seeded_questions:
#   - "What does GET /api/v1/consumed return?"
#   - "How are consumed messages ordered for a selection?"
#   - "consumed selection q search endpoint"
#   - "Why does an empty selection return total 0?"
# @scry.entry.end
# @scry.bind u2 design.tracks-unified-view~9c2567fa#U2 consumed for a selection
"""/api/v1/consumed: consumed messages for a selection of tracks."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from agent.dashboard.api import track_models as M
from agent.dashboard.api.http import ApiError, conditional_json, track_selection
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import tracks as core
from agent.dashboard.core.paths import PATHS
from agent.dashboard.core.reports import split_frontmatter

_NM = {304: {"description": "Not modified"}}


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/consumed", response_model=M.SelectionMessageList,
                operation_id="list_consumed", responses=_NM)
    def list_consumed(request: Request, track: str = "", q: str = "", cursor: str = "",
                      limit: int = Query(30, ge=1, le=200),
                      _email: str = Depends(require_user)):
        """Consumed messages of the tracks picked (all tracks without
        ``track``), newest first, each row naming its track. ``track`` is
        comma-separated; a name that is no track is dropped. ``q``
        narrows by sender, subject or message text, case-insensitive,
        before paging. ``cursor`` is an offset (empty for the first
        page); the answer carries ``total`` after q and ``next_cursor``
        (null on the last page)."""
        model = core.Tracks(PATHS.root)
        picked = track_selection(track, sorted(model.dirs))
        # A mailbox (originator) is picked but has no track folder: no rows.
        names = sorted(n for n in picked if n in model.dirs) if picked else sorted(model.dirs)
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        needle = q.strip().lower()

        def read() -> M.SelectionMessageList:
            rows: list[tuple[str, str, float, object]] = []
            for name in names:
                d = model.dirs[name]
                for p, label, key in inst.track_consumed_messages(d):
                    rows.append((name, label, key, p))
            # Newest first; track and file name break ties so a page
            # boundary is stable.
            rows.sort(key=lambda r: (r[2], r[0], r[3].name), reverse=True)
            if needle:
                kept = []
                for name, label, key, p in rows:
                    f = inst.message_fields(p)
                    if needle in f["sender"].lower() or needle in f["subject"].lower():
                        kept.append((name, label, key, p))
                        continue
                    try:
                        _fm, body = split_frontmatter(p.read_text(errors="replace"))
                    except OSError:
                        body = ""
                    if needle in body.lower():
                        kept.append((name, label, key, p))
                rows = kept
            items = []
            for name, label, _key, p in rows[offset:offset + limit]:
                items.append(M.selection_message(
                    name, inst.message_fields(p), f"/t/{name}/cm/{p.name}", label or None))
            nxt = str(offset + limit) if offset + limit < len(rows) else None
            return M.SelectionMessageList(items=items, next_cursor=nxt, total=len(rows))

        fp = [str(part) for name in names for part in inst.consumed_fingerprint(model.dirs[name])]
        parts = ["consumed-selection", ",".join(names), needle, str(offset), str(limit), *fp]
        return conditional_json(request, parts, read)

    return router
