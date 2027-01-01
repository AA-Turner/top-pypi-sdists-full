# @scry.entry
# id: code.dashboard-api-tracks~162376e5
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:tracks",
#        "tracks", "topic:react-migration", "react-migration",
#        "scope:reflect-mcp", "reflect-mcp", "stats-24h", "instances"]
# summary: >
#   The track endpoints of /api/v1 (React migration unit P3, design 5.6
#   rows 15 to 17; spec.reflect-dashboard-tracks FR1 to FR5).
#   GET /tracks lists every track with its group (active, paused, never),
#   state pill, counts, last wake, focus, the reason its last wake ended
#   badly (exit) and running progress summaries. GET /stats?window=24h
#   gives wakes, empty wakes and gate decisions per track, and spend_usd,
#   the cost of the wakes started in the window (added by unit P4). GET
#   /tracks/{track} gives one track, its 24 hour counts and its tab list
#   with badge counts (Wakes: the wakes running now); its children
#   are /wakes, /instances, /inbox, /consumed (paged, 30),
#   /followups?state=open|blocked, /reports, /wake-md, /plugins
#   (agent plugins U5), /config (what the track is set to do,
#   tracks-view U4) and /consumed/{name} (the consumed-message
#   reader, shaped like a report). GET /tracks/tabs?track=a,b gives
#   the merged Tracks view's 14-tab row with counts summed over the
#   selection (tracks-view U1, design.tracks-unified-view~9c2567fa
#   2.1; no track means all tracks). GET /tracks/wake-files and
#   /tracks/plugin-sets give one row per selected track for the merged
#   view's wake.md and Plugins lists (tracks-view U16). The Includes count is the include
#   row count for the selection (tracks-view U18, through
#   agent/lib/includes.py). Every route is a conditional GET.
#   Models and helpers are in api/track_models.py. The Asks badge counts the
#   selection's needs-you asks (U22) and Action Items its open items (U23).
#   Both badges' inputs (job store, ask-updates and question registry logs;
#   item files and deferrals) join the route's ETag parts, so a changed
#   badge never hides behind a 304; the counts cache up to 30 s on
#   unchanged inputs (_badge_cache, U22 addendum 616c07e8).
#   Also: tracks tabs asks count, action-items badge, badge ETag parts,
#   304 stale badge, 30 s badge cache, U22, U23, tracks api, track detail api,
#   stats api, instance cards json, consumed messages api, wake.md api,
#   why unhealthy json, exit reason, Now page data (P4), wakes data (P5).
# rationale: >
#   The React Tracks pages read only through these endpoints; Now (P4)
#   composes /tracks and /stats and adds no read model.
# applies: >
#   adding a field to a track in the API, adding a track detail tab,
#   building the Now page, debugging a 404 from /api/v1/tracks/{track}
# seeded_questions:
#   - "What does GET /api/v1/tracks return?"
#   - "Which endpoint gives the 24 hour wake counts?"
#   - "How does the React track page get its tabs and counts?"
#   - "What does GET /api/v1/tracks/tabs return?"
#   - "tracks tabs selection counts U1"
#   - "Why does the Asks tab badge not hide behind a 304?"
#   - "tracks tabs badge etag parts 30 s cache"
#   - "api tracks consumed cursor instances"
#   - "Which endpoint lists every track's wake.md or plugins?"
#   - "Which endpoint gives a track's model, memory cap and schedules?"
# @scry.entry.end
# @scry.bind p3 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 15 to 17
"""/api/v1/tracks, /api/v1/stats and a track's children."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from fastapi import APIRouter, Depends, Query, Request

from agent.dashboard.api import action_items as action_items_api
from agent.dashboard.api import includes as includes_api
from agent.dashboard.api import track_models as M
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.core import includes as core_includes
from agent.dashboard.core import consumed_wakes
from agent.dashboard.core import followups as core_followups
from agent.dashboard.core import item_links as core_item_links
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import instance_queue as core_queue
from agent.dashboard.core import threads as core_threads
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import track_plugins as core_plugins
from agent.dashboard.core import track_settings as core_settings
from agent.dashboard.core import wake_context as core_wake_context
from agent.dashboard.core import tracks as core
from agent.dashboard.core import wakes as core_wakes
from agent.dashboard.core.paths import PATHS
from agent.lib import agent_plugins

_NM = {304: {"description": "Not modified"}}
_NF = {**_NM, 404: {"description": "No such track"}}

# tracks-view U22 addendum 616c07e8: the Asks and Action Items badge
# counts may be cached up to 30 s to bound the enrich cost (the
# directive scan's 20 s cache is the precedent). The key holds the
# badge inputs' fingerprints, so a changed input recomputes at once;
# the fingerprints also join the route's ETag parts, so a changed
# badge never hides behind a 304. One entry, like the directive cache.
_BADGE_CACHE_S = 30
_badge_cache: dict = {"key": None, "at": 0.0, "asks": 0, "items": 0}


def _model() -> core.Tracks:
    return core.Tracks(PATHS.root)


def _track(model: core.Tracks, name: str) -> dict:
    t = model.info(name)
    if t is None:
        raise ApiError(404, "not_found", "No such track.")
    return t


def _wakes_fp(model: core.Tracks, name: str) -> str:
    paths = [r / name for r in model.wake_roots] + [r.parent / "wakes.tsv" for r in model.wake_roots]
    return file_fingerprint(paths)


def list_inputs(model: core.Tracks) -> list[str]:
    """What GET /tracks depends on; also the "tracks" change topic."""
    return core.fingerprint(model.root, dirs=model.dirs)


def _rows_selection(model: core.Tracks, track: str, q: str) -> tuple[list[str], list[str]]:
    """(the selected tracks, the tracks that get a row): one per selected
    track, all for none, in name order, cut by the name filter ``q``."""
    picked = track_selection(track, model.dirs)
    needle = q.strip().lower()
    return picked, [n for n in sorted(picked or model.dirs) if n in model.dirs and needle in n.lower()]


def _row_head(model: core.Tracks, name: str) -> dict | None:
    t = model.info(name)
    if t is None:
        return None
    label, tone = core.state_pill(t)
    return {"track": name, "state": str(t["state"]), "pill": M.StatePill(label=label, tone=tone)}


def _state_parts(model: core.Tracks, names: list[str]) -> list[str]:
    return [p for n in names for p in core.fingerprint(model.root, n, dirs=model.dirs)]


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/tracks", response_model=M.TrackList, operation_id="list_tracks", responses=_NM)
    def list_tracks(request: Request, _email: str = Depends(require_user)):
        model = _model()

        def read() -> M.TrackList:
            groups = core.group_tracks(model.all())
            items = [M.track_item(model, t) for key in ("active", "paused", "never") for t in groups[key]]
            return M.TrackList(items=items, counts={k: len(v) for k, v in groups.items()},
                               mailboxes=boxes)
        boxes = sorted(core.mailbox_dirs(model.root))
        return conditional_json(request, ["tracks", *list_inputs(model), *boxes], read)

    @router.get("/stats", response_model=M.Stats, operation_id="get_stats", responses=_NM)
    def get_stats(request: Request, window: str = "24h", _email: str = Depends(require_user)):
        if window != "24h":
            raise ApiError(422, "invalid_request", "window: only 24h is kept")
        model = _model()

        def read() -> M.Stats:
            return M.stats(core.stats_24h(model.root, model.dirs), sorted(model.dirs),
                           core.spend_24h(model.wake_roots))
        wake_dirs = [r / n for r in model.wake_roots for n in sorted(model.dirs)]
        tsvs = [r.parent / "wakes.tsv" for r in model.wake_roots]   # a wake's cost lands when it ends
        parts = ["stats", window, str(int(time.time() // 300)), file_fingerprint([*wake_dirs, *tsvs])]
        return conditional_json(request, parts, read)

    @router.get("/tracks/tabs", response_model=M.SelectionTabs, operation_id="list_tracks_tabs",
                responses=_NM)
    def list_tracks_tabs(request: Request, track: str = "", _email: str = Depends(require_user)):
        """The merged Tracks view's tab row (tracks-view U1, design
        tracks-unified-view~9c2567fa 2.1): all 14 tabs, in one fixed
        order, on every selection. ``track`` names one track or several
        separated by commas; no track means all tracks. Counts sum over
        the selection. Includes counts the include rows of the selection
        (U18); Asks counts the selection's asks that need the originator
        (U22) and Action Items its open items (U23). Registered before
        /tracks/{track} so "tabs" is not read as a track name."""
        model = _model()
        picked = track_selection(track, model.dirs)
        names = picked or sorted(model.dirs)
        names = [n for n in names if n in model.dirs]   # a mailbox has no folder here
        dirs = {n: model.dirs[n] for n in names}
        # Before the ETag check, only what the parts need: the running ids,
        # not the whole model of every track.
        live = {n: len(model.live_ids(dirs[n])) for n in names}
        # A picked mailbox has mail and nothing else: only the Inbox counts it.
        boxes = core.mailbox_dirs(model.root)
        box_folders = [f for n, d in boxes.items() if n in picked for f, _l in core.waiting_mail_dirs(d)]
        try:
            snap = core_threads.snapshot(model.dirs)
        except core_threads.LedgerUnavailable:
            snap = None
        fu_found, fu_parts = core_followups.entries(dirs)
        # U22 addendum: the badge inputs' fingerprints are ETag parts.
        from agent.dashboard import voice_page  # noqa: PLC0415
        asks_fp = file_fingerprint(voice_page.asks_badge_paths())
        ai_parts = action_items_api.badge_etag_parts()

        def read() -> M.SelectionTabs:
            infos = {n: model.info(n) for n in names}
            wakes = sum(t["live_count"] for t in infos.values() if t)
            # The cards GET /api/v1/instances draws: instance 0 too, and
            # none for a track that never woke.
            instances = sum(len(inst.track_instance_numbers(dirs[n])) for n in names
                            if infos[n] and infos[n]["last_wake"] is not None)
            threads = (None if snap is None else
                       sum(1 for r in snap.rows if r["track"] in dirs and r["state"] != "done"))
            inbox = sum(t["inbox"] for t in infos.values() if t)
            inbox += sum(len(core.waiting_mail(d)) for n, d in boxes.items() if n in picked)
            consumed = sum(inst.consumed_count(dirs[n]) for n in names)
            fu_open = sum(1 for e in fu_found if e["state"] == "open")
            fu_blocked = sum(1 for e in fu_found if e["state"] == "blocked")
            reports = sum(core.report_counts(model.root, names).values())
            # U18: the Includes count is the number of include rows for
            # the selection, through the same reader the prompt uses.
            includes_n = len(core_includes.rows(model.root, model.dirs, picked))
            # U22/U23: the Asks badge is the selection's asks that need the
            # originator; the Action Items badge is its open items. The
            # counts are cached up to 30 s on unchanged inputs (the key
            # holds the inputs' fingerprints); a changed input recomputes
            # at once, and the 300 s bucket below bounds time-only drift.
            key = (tuple(picked), asks_fp, *ai_parts)
            now = time.time()
            if _badge_cache["key"] == key and now - _badge_cache["at"] < _BADGE_CACHE_S:
                asks_n, action_items_n = _badge_cache["asks"], _badge_cache["items"]
            else:
                asks_n = voice_page.asks_needs_you_count(picked)
                action_items_n = action_items_api.open_count(picked)
                _badge_cache.update(key=key, at=now, asks=asks_n, items=action_items_n)
            return M.SelectionTabs(tabs=[
                # The first tab's label is Tracks on every selection
                # (question 790, answer ze); its id stays details.
                M.SelectionTab(id="details", label="Tracks", count=0),
                M.SelectionTab(id="wakes", label="Wakes", count=wakes),
                M.SelectionTab(id="instances", label="Instances", count=instances),
                M.SelectionTab(id="threads", label="Threads", count=threads),
                M.SelectionTab(id="inbox", label="Inbox", count=inbox),
                M.SelectionTab(id="consumed", label="Consumed", count=consumed),
                # Commitments: count is open + blocked; blocked is the
                # blocked share (design section 3).
                M.SelectionTab(id="followups", label="Commitments", count=fu_open + fu_blocked,
                               blocked=fu_blocked),
                M.SelectionTab(id="reports", label="Reports", count=reports),
                M.SelectionTab(id="channels", label="Channels", count=0),
                M.SelectionTab(id="asks", label="Asks", count=asks_n),
                M.SelectionTab(id="action-items", label="Action Items", count=action_items_n),
                M.SelectionTab(id="wake.md", label="wake.md", count=0),
                M.SelectionTab(id="plugins", label="Plugins", count=0),
                M.SelectionTab(id="includes", label="Includes", count=includes_n),
            ])

        parts = ["tracks-tabs", track,
                 *(p for n in names for p in core.fingerprint(model.root, n, dirs=model.dirs)),
                 *(f"running:{live[n]}" for n in names),
                 *(str(inst.consumed_fingerprint(dirs[n])) for n in names),
                 *(snap.parts if snap is not None else ["no-ledger"]),
                 *fu_parts, file_fingerprint([dirs[n] / "reports" for n in names]),
                 *includes_api.etag_parts(model.root, model.dirs, sorted(model.dirs)),
                 asks_fp, *ai_parts, file_fingerprint(box_folders),
                 str(int(time.time() // 300))]
        return conditional_json(request, parts, read)

    @router.get("/tracks/wake-files", response_model=M.WakeFileList,
                operation_id="list_wake_files", responses=_NM)
    def list_wake_files(request: Request, track: str = "", q: str = "",
                        _email: str = Depends(require_user)):
        """The merged view's wake.md list (tracks-view U16): one row per
        selected track. A row's reader is /tracks/{track}/wake-md."""
        model = _model()
        picked, names = _rows_selection(model, track, q)

        def read() -> M.WakeFileList:
            items = []
            for n in names:
                head = _row_head(model, n)
                if head is not None:
                    items.append(M.WakeFileRow(**head, **core_settings.wake_file(model.dirs[n])))
            return M.WakeFileList(items=items, total=len(items), track=",".join(picked) or None)

        parts = ["wake-files", ",".join(picked), ",".join(names), *_state_parts(model, names),
                 file_fingerprint([model.dirs[n] / "wake.md" for n in names])]
        return conditional_json(request, parts, read)

    @router.get("/tracks/plugin-sets", response_model=M.PluginSetList,
                operation_id="list_plugin_sets", responses=_NM)
    def list_plugin_sets(request: Request, track: str = "", q: str = "",
                         _email: str = Depends(require_user)):
        """The merged view's Plugins list (tracks-view U16): one row per
        selected track. A row's reader is /tracks/{track}/plugins."""
        model = _model()
        picked, names = _rows_selection(model, track, q)

        def read() -> M.PluginSetList:
            granted = core_plugins.granted_names(model.root, names)
            items = []
            for n in names:
                head = _row_head(model, n)
                if head is not None:
                    items.append(M.PluginSetRow(**head, count=len(granted[n]), names=granted[n]))
            return M.PluginSetList(items=items, total=len(items), track=",".join(picked) or None)

        parts = ["plugin-sets", ",".join(picked), ",".join(names), *_state_parts(model, names),
                 file_fingerprint(agent_plugins.plugin_files(model.root))]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}", response_model=M.TrackDetail, operation_id="get_track", responses=_NF)
    def get_track(request: Request, track: str, _email: str = Depends(require_user)):
        model = _model()
        t = _track(model, track)
        d = t["dir"]

        # The track's open threads (design 7.11.7); None when the ledger
        # cannot be read. The count itself is an ETag part, not the
        # database stamp: the scry database is written many times a minute.
        open_threads = core_threads.open_count(model.dirs, track)
        # The three commitment tabs count the track's folder and every
        # .instances/<n>/ one; the folders' own times are the ETag part.
        fu_found, fu_parts = core_followups.entries({track: d})

        def read() -> M.TrackDetail:
            st = core.stats_24h(model.root, {track: d})
            nums = inst.track_instance_numbers(d)
            fu = {state: sum(1 for e in fu_found if e["state"] == state) for state in core_followups.STATES}
            # Details is first and is the tab the page opens on (originator,
            # 2026-12-24, question 762): what the track's card held. No count.
            tabs = [M.TabInfo(id="details", label="Details", count=0)]
            # Running wakes now, across instance 0 and every .instances/<n>:
            # the same live set as the track card's "running xN" pill.
            tabs.append(M.TabInfo(id="wakes", label="Wakes", count=t["live_count"]))
            if len(nums) > 1:
                tabs.append(M.TabInfo(id="instances", label="Instances", count=len(nums) - 1))
            tabs += [
                M.TabInfo(id="threads", label="Threads", count=open_threads),
                M.TabInfo(id="inbox", label="Inbox", count=t["inbox"]),
                M.TabInfo(id="consumed", label="Consumed", count=inst.consumed_count(d)),
                M.TabInfo(id="followups", label="Commitments", count=fu["open"]),
                M.TabInfo(id="blocked", label="Blocked", count=fu["blocked"]),
                M.TabInfo(id="completed", label="Done", count=fu["done"]),
                M.TabInfo(id="reports", label="Reports", count=len(core.track_reports(model.root, track))),
                # The track's live board (design 7.11.5, unit NV3). No count.
                M.TabInfo(id="channel", label="Channel", count=0),
                M.TabInfo(id="wake.md", label="wake.md", count=0),
                # Agent plugins U5: what the track's wakes are granted. No count.
                M.TabInfo(id="plugins", label="Plugins", count=0),
            ]
            return M.TrackDetail(track=M.track_item(model, t), wakes_24h=st["wakes"].get(track, 0),
                                 empty_24h=st["empty"].get(track, 0), tabs=tabs)
        parts = ["track", *core.fingerprint(model.root, track), _wakes_fp(model, track),
                 str(inst.consumed_fingerprint(d)), str(int(time.time() // 300)),
                 file_fingerprint([d / "reports"]), f"threads:{open_threads}",
                 f"running:{t['live_count']}", *fu_parts]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/config", response_model=M.TrackConfig,
                operation_id="get_track_config", responses=_NF)
    def get_track_config(request: Request, track: str, _email: str = Depends(require_user)):
        """What the track is set to do (tracks-view U4): config.yaml, its
        schedule folder, the last model pick and the wake.md purpose line."""
        model = _model()
        d = _track(model, track)["dir"]
        # The minute bucket: a one-time wake's date passes with no file change.
        parts = ["track-config", track, file_fingerprint(core_settings.input_paths(d)),
                 str(int(time.time() // 300))]
        return conditional_json(request, parts, lambda: M.TrackConfig(**core_settings.settings(d)))

    @router.get("/tracks/{track}/wakes", response_model=M.WakeList, operation_id="list_track_wakes",
                responses=_NF)
    def list_track_wakes(request: Request, track: str, limit: int = Query(20, ge=1, le=100),
                         _email: str = Depends(require_user)):
        model = _model()
        _track(model, track)

        def read() -> M.WakeList:
            rows, total = core_wakes.wake_rows(model, track, limit)
            return M.WakeList(items=[M.wake_item(r) for r in rows], total=total)
        parts = ["track-wakes", str(limit), *core.fingerprint(model.root, track), _wakes_fp(model, track)]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/instances", response_model=M.InstanceList,
                operation_id="list_track_instances", responses=_NF)
    def list_track_instances(request: Request, track: str, _email: str = Depends(require_user)):
        model = _model()
        d = _track(model, track)["dir"]
        nums = inst.track_instance_numbers(d)

        def read() -> M.InstanceList:
            routing = inst.read_routing_log(d)
            meta = core.wake_meta(model.wake_roots)
            cards = [inst.instance_card(track, d, n, routing, wake_roots=model.wake_roots,
                                        wake_path_fn=model.wake_path, meta=meta) for n in nums]
            return M.InstanceList(items=[M.instance(track, c) for c in cards])
        live = [inst.instance_dir(d, n) / leaf for n in nums
                for leaf in ("turn-budget.json", "progress-summary.json", "followup/.completed")]
        parts = ["track-instances", *core.fingerprint(model.root, track), _wakes_fp(model, track),
                 file_fingerprint([*live, d / ".instances" / ".routing-log.jsonl"])]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/instances/{n}/queue", response_model=M.InstanceQueue,
                operation_id="get_instance_queue",
                responses={**_NM, 404: {"description": "No such track or instance"}})
    def get_instance_queue(request: Request, track: str, n: int, wake: str = "",
                           _email: str = Depends(require_user)):
        model = _model()
        _track(model, track)
        wake_ = wake if wake and core_reports.NAME_RE.match(wake) else None
        q = core_queue.instance_queue(model, track, n, wake_)
        if q is None:
            raise ApiError(404, "not_found", "No such instance.")
        # The listing of the three folders changes the answer; the minute
        # step covers the end of a running wake's window moving on.
        parts = ["instance-queue", track, str(n), wake_ or "", str(q["wake_running"]), q["latest_wake"] or "",
                 file_fingerprint(core_queue.fingerprint_paths(model, track, n)), str(int(time.time() // 60))]
        return conditional_json(request, parts, lambda: M.instance_queue(q))

    @router.get("/tracks/{track}/inbox", response_model=M.MessageList, operation_id="list_track_inbox",
                responses=_NF)
    def list_track_inbox(request: Request, track: str, _email: str = Depends(require_user)):
        d = _track(_model(), track)["dir"]

        def read() -> M.MessageList:
            rows = core.waiting_mail(d)
            return M.MessageList(items=[M.message(inst.message_fields(p), f"/t/{track}/cm/{p.name}", label)
                                        for p, label in rows], total=len(rows))
        folders = [f for f, _label in core.waiting_mail_dirs(d)]
        return conditional_json(request, ["track-inbox", track, file_fingerprint(folders)], read)

    @router.get("/tracks/{track}/consumed", response_model=M.MessageList,
                operation_id="list_track_consumed", responses=_NF)
    def list_track_consumed(request: Request, track: str, cursor: str = "",
                            limit: int = Query(30, ge=1, le=200), _email: str = Depends(require_user)):
        d = _track(_model(), track)["dir"]
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")

        def read() -> M.MessageList:
            rows = inst.track_consumed_messages(d)
            items = [M.message(inst.message_fields(p), f"/t/{track}/cm/{p.name}", label or None)
                     for p, label, _key in rows[offset:offset + limit]]
            nxt = str(offset + limit) if offset + limit < len(rows) else None
            return M.MessageList(items=items, next_cursor=nxt, total=len(rows))
        parts = ["track-consumed", track, str(offset), str(limit), str(inst.consumed_fingerprint(d))]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/followups", response_model=M.TrackFollowupList,
                operation_id="list_track_followups", responses=_NF)
    def list_track_followups(request: Request, track: str, state: str = "open", cursor: str = "",
                             limit: int = Query(30, ge=1, le=200), _email: str = Depends(require_user)):
        """The track's followups of one state (open, blocked or done): the
        track's own folder and every .instances/<n>/ one. Open and blocked
        run oldest first, done newest first; each row names its instance."""
        d = _track(_model(), track)["dir"]
        state_ = state if state in core_followups.STATES else "open"
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")
        found, parts = core_followups.entries({track: d})
        mine = [e for e in found if e["state"] == state_]

        def read() -> M.TrackFollowupList:
            rows = sorted((core_followups.light(e) for e in mine), key=core_followups.sort_key,
                          reverse=state_ == "done")
            page = [core_followups.full(r) for r in rows[offset:offset + limit]]
            nxt = str(offset + limit) if offset + limit < len(rows) else None
            return M.TrackFollowupList(items=[M.followup(track, r) for r in page], next_cursor=nxt,
                                       total=len(rows))
        etag = ["track-followups", track, state_, str(offset), str(limit), *parts, *core_followups.file_parts(mine)]
        return conditional_json(request, etag, read)

    @router.get("/tracks/{track}/reports", response_model=M.TrackReportList,
                operation_id="list_track_reports", responses=_NF)
    def list_track_reports(request: Request, track: str, _email: str = Depends(require_user)):
        model = _model()
        _track(model, track)

        def read() -> M.TrackReportList:
            return M.TrackReportList(items=[M.report(e) for e in core.track_reports(model.root, track)])
        return conditional_json(request, ["track-reports", track, *core_reports.fingerprint(model.root)], read)

    @router.get("/tracks/{track}/wake-md", response_model=M.WakeMd, operation_id="get_track_wake_md",
                responses=_NF)
    def get_track_wake_md(request: Request, track: str, _email: str = Depends(require_user)):
        p = _track(_model(), track)["dir"] / "wake.md"

        def read() -> M.WakeMd:
            if not p.is_file():
                return M.WakeMd(body_html=None)
            _hdr, body = core_reports.split_report(p.read_text(errors="replace"))
            return M.WakeMd(body_html=render_md(body))
        return conditional_json(request, ["track-wake-md", track, str(p), file_fingerprint([p])], read)

    @router.get("/tracks/{track}/plugins", response_model=M.TrackPlugins,
                operation_id="get_track_plugins", responses=_NF)
    def get_track_plugins(request: Request, track: str, _email: str = Depends(require_user)):
        """Plugins and skills the track's wakes are granted (agent plugins U5).

        Granted items only: a plugin that gives the track nothing, and a
        grant that does not select it, are left out here, on the server.
        Never fetches a plugin repo (select runs with make_trees=False)."""
        model = _model()
        _track(model, track)

        def read() -> M.TrackPlugins:
            return M.track_plugins(core_plugins.granted(track, model.root, model.wake_roots))
        parts = ["track-plugins", track, *core_plugins.fingerprint(model.root, model.wake_roots, track)]
        return conditional_json(request, parts, read)

    @router.get("/tracks/{track}/consumed/{name}", response_model=M.ConsumedMessage,
                operation_id="get_track_consumed_message",
                responses={**_NM, 404: {"description": "No such message"}})
    def get_track_consumed_message(request: Request, track: str, name: str,
                                   _email: str = Depends(require_user)):
        p = M.find_consumed(_model(), track, name)
        if p is None:
            raise ApiError(404, "not_found", "No such message.")

        model = _model()
        root = PATHS.root
        try:
            snap = core_threads.snapshot(model.dirs)
        except core_threads.LedgerUnavailable:
            snap = None

        def report_route(path: str) -> str | None:
            n = Path(path).name
            return f"/r/{n}" if core_reports.find_report(root, n) is not None else None

        def live_ids(t: str) -> list[str]:
            d = model.dirs.get(t)
            return model.live_ids(d) if d is not None else []

        made, made_parts = core_followups.for_message(track, model.dirs[track], name)

        def read() -> M.ConsumedMessage:
            hdr, body = core_reports.split_report(p.read_text(errors="replace"))
            found = consumed_wakes.lookup(
                snap, track, name, live_ids=live_ids,
                wake_route=lambda t, w: f"/w/{t}/{w}" if model.wake_path(t, w) is not None else None,
                report_route=report_route, events_dir=root / "agent" / "runtime" / "events")
            return M.ConsumedMessage(name=name, track=track, at=M.iso(core_reports.report_time(name)),
                                     header=M.header(hdr, p.stem), body_html=render_md(body),
                                     id=core_reports.message_id(hdr), thread_id=found["thread_id"],
                                     thread_title=found["thread_title"],
                                     wakes=[M.ConsumedWake(**w) for w in found["wakes"]],
                                     commitments=[M.ConsumedCommitment(
                                         name=e["name"], state=e["state"],
                                         href=f"/f/{track}/{e['name']}") for e in made])
        # The wakes come from the ledger, the running wakes and the event log: the ETag holds
        # the ledger's parts and the live wake ids so a change reaches the 10 s poll.
        parts = ["consumed-message", track, str(p), file_fingerprint([p]), *made_parts,
                 *(snap.parts if snap is not None else ["no-ledger"]), *live_ids(track),
                 *core_reports.fingerprint(root), str(int(time.time() // 60))]
        return conditional_json(request, parts, read)

    @router.get("/item-links", response_model=M.ItemLinks, operation_id="get_item_links",
                responses={**_NM, 404: {"description": "No such item"}})
    def get_item_links(request: Request, kind: str = Query(..., pattern="^(message|followup|wake|report)$"),
                       name: str = Query(..., min_length=1, max_length=300),
                       track: str = Query("", max_length=200), _email: str = Depends(require_user)):
        """The threads and wakes an inbox message, commitment, wake or report belongs to.

        A report's track is read from the file's folder, so ``track`` may be left out."""
        model = _model()
        root = PATHS.root
        if kind == "report":
            p = core_reports.find_report(root, name)
            if p is None:
                raise ApiError(404, "not_found", "No such report.")
            parts = p.parts
            track = parts[parts.index("tracks") + 1] if "tracks" in parts else track
        elif not track or model.info(track) is None:
            raise ApiError(404, "not_found", "No such track.")
        try:
            snap = core_threads.snapshot(model.dirs)
        except core_threads.LedgerUnavailable:
            snap = None

        def report_route(path: str) -> str | None:
            n = Path(path).name
            return f"/r/{n}" if core_reports.find_report(root, n) is not None else None

        def live_ids(t: str) -> list[str]:
            d = model.dirs.get(t)
            return model.live_ids(d) if d is not None else []

        def focus_of(t: str, w: str) -> str | None:
            c = core_wake_context.wake_context(model, t, w)
            return (c or {}).get("focus")

        def read() -> M.ItemLinks:
            found = core_item_links.lookup(
                snap, kind, track, name, live_ids=live_ids,
                wake_route=lambda t, w: f"/w/{t}/{w}" if model.wake_path(t, w) is not None else None,
                report_route=report_route, events_dir=root / "agent" / "runtime" / "events",
                focus_of=focus_of)
            return M.ItemLinks(track=track, threads=[M.ItemThread(**t) for t in found["threads"]],
                               wakes=[M.ItemWake(**w) for w in found["wakes"]])
        parts = ["item-links", kind, track, name, *(snap.parts if snap is not None else ["no-ledger"]),
                 *live_ids(track), *core_reports.fingerprint(root), str(int(time.time() // 60))]
        return conditional_json(request, parts, read)

    return router
