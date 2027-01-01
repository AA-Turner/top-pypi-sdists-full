# @scry.entry
# id: code.dashboard-api-instances-selection~cf9ac53a
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:instances", "instances", "topic:tracks-view", "tracks-view",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/instances (tracks-view U3, design
#   design.tracks-unified-view~9c2567fa sections 2.4 and 9 U3): the
#   instance cards of a selection of tracks (?track=a,b; none is all
#   tracks), grouped by track in track-name order whatever order the
#   selection names them, running instances first within each track
#   then instance number ascending (order pinned by addendum cc581bb3). A track that
#   has never woken returns no card; a track that runs one instance
#   returns its one card in the same shape as a track with several.
#   q narrows the cards to those whose track name or focus (the live
#   focus, or the last wake's for an idle card) contains it,
#   case-insensitive, before paging. Cursor/limit paging (30 a page,
#   limit at most 200) with next_cursor and total; conditional GET on
#   the instance state files and a 60 s clock step. Also: instances
#   selection api, list_instances, instance cards for a selection,
#   q track name focus, one instance card, never woken no card.
# rationale: >
#   The merged Tracks view's Instances tab (U8) reads this one endpoint
#   for every selection instead of one call per track.
# applies: >
#   building the merged Instances tab, changing the instance card list,
#   adding q search to an instances read, debugging a missing instance
#   card on the Tracks view
# seeded_questions:
#   - "What does GET /api/v1/instances return?"
#   - "How are instance cards ordered for a selection?"
#   - "instances selection q search endpoint"
#   - "Why does a never-woken track return no instance card?"
# @scry.entry.end
# @scry.bind u3 design.tracks-unified-view~9c2567fa#U3 instances for a selection
"""/api/v1/instances: instance cards for a selection of tracks."""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Query, Request

from agent.dashboard.api import track_models as M
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import tracks as core
from agent.dashboard.core.paths import PATHS

_NM = {304: {"description": "Not modified"}}


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/instances", response_model=M.SelectionInstanceList,
                operation_id="list_instances", responses=_NM)
    def list_instances(request: Request, track: str = "", q: str = "", cursor: str = "",
                       limit: int = Query(30, ge=1, le=200),
                       _email: str = Depends(require_user)):
        model = core.Tracks(PATHS.root)
        picked = track_selection(track, sorted(model.dirs))
        # Groups are in track-name order, whatever order the selection
        # names them (U3 addendum cc581bb3, 2026-12-28).
        names = sorted(picked) if picked else sorted(model.dirs)
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        needle = q.strip().lower()

        # Only tracks that have woken (or are waking now) have cards;
        # last_wake is None for a track that never woke (2.4).
        live: list[tuple[str, dict, list[int]]] = []
        fp_paths = []
        for name in names:
            t = model.info(name)
            if t is None or t["last_wake"] is None:
                continue
            nums = inst.track_instance_numbers(t["dir"])
            live.append((name, t, nums))
            for n in nums:
                sd = inst.instance_dir(t["dir"], n)
                fp_paths += [sd / leaf for leaf in
                             ("status.yaml", "wake.lock", "turn-budget.json", "progress-summary.json")]
            fp_paths.append(t["dir"] / ".instances" / ".routing-log.jsonl")

        def read() -> M.SelectionInstanceList:
            meta = core.wake_meta(model.wake_roots)
            cards: list[M.SelectionInstance] = []
            for name, t, nums in live:
                routing = inst.read_routing_log(t["dir"])
                raw = [inst.instance_card(name, t["dir"], n, routing,
                                          wake_roots=model.wake_roots,
                                          wake_path_fn=model.wake_path, meta=meta)
                       for n in nums]
                raw.sort(key=lambda c: (not c["running"], c["n"]))
                for c in raw:
                    if needle and needle not in name.lower() \
                            and needle not in (c["focus"] or "").lower() \
                            and needle not in (c["last_focus"] or "").lower():
                        continue
                    cards.append(M.selection_instance(name, c))
            nxt = str(offset + limit) if offset + limit < len(cards) else None
            return M.SelectionInstanceList(items=cards[offset:offset + limit],
                                           next_cursor=nxt, total=len(cards),
                                           track=",".join(picked) or None)

        parts = ["instances-selection", ",".join(names), needle, str(offset), str(limit),
                 str(int(time.time() // 60)), file_fingerprint(fp_paths)]
        return conditional_json(request, parts, read)

    return router
