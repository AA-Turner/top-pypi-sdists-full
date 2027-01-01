# @scry.entry
# id: code.dashboard-api-track-models~4be2a620
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:tracks",
#        "tracks", "topic:react-migration", "react-migration"]
# summary: >
#   Response models of the track endpoints in api/tracks.py and the
#   functions that fill them from the core read model: TrackItem (with
#   its state pill, exit reason and running summaries), Stats, TrackDetail
#   and its tabs, WakeItem, Instance, MessageItem, TrackFollowupItem,
#   TrackReportItem, WakeMd, ConsumedMessage, and the selection models
#   SelectionInstance and SelectionInstanceList (tracks-view U3: an
#   instance card that names its track, paged with total), SelectionTab
#   and SelectionTabs (the merged Tracks view's 14-tab row, tracks-view
#   U1), and SelectionMessage and SelectionMessageList (tracks-view U2:
#   a consumed message that names its track, paged with total). Also:
#   track api models, pydantic track item, exit why json, instance card
#   json, selection instance, instances for a selection, tracks tabs
#   models, selection tab blocked, selection message, consumed for a
#   selection.
# rationale: >
#   Kept apart from the routes so neither file passes the size limit and
#   so Now (P4) and Wakes (P5) can reuse the item models.
# applies: >
#   adding a field to a track, wake or instance in the API, reusing the
#   track item on the Now page, reusing the wake item on the Wakes page
# seeded_questions:
#   - "Where are the track API response models?"
#   - "track_item wake_item instance models"
#   - "SelectionInstance SelectionInstanceList models"
#   - "SelectionMessage SelectionMessageList models"
# @scry.entry.end
"""Models for /api/v1/tracks and the functions that fill them."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from pydantic import BaseModel

from agent.dashboard.api.reports import ReportHeader, _header as header, _iso as iso
from agent.dashboard.core import reports as core_reports
from agent.dashboard.core import track_instances as inst
from agent.dashboard.core import tracks as core
from agent.dashboard.core import wakes as core_wakes

__all__ = ["header", "iso"]


class StatePill(BaseModel):
    label: str
    tone: str


class ExitWhy(BaseModel):
    """Why the last wake ended badly (or was stopped on purpose)."""
    label: str            # "why" | "stopped"
    reason: str
    at: str | None        # absent for "stale running"
    wake_href: str | None  # only when that wake's transcript exists


class RunningSummary(BaseModel):
    instance: str          # "" for instance 0, else "n<N>"
    text: str
    at: str | None


class RunningFocus(BaseModel):
    instance: str          # "n<N>", instance 0 is "n0"
    wake: str              # the running wake's id
    text: str              # the focus; "" when source is "none"
    source: str            # focus | summary (first sentence of the latest summary) | none


class TrackItem(BaseModel):
    name: str
    mode: str              # auto | paused | never wakes
    state: str
    group: str             # active | paused | never
    pill: StatePill
    live: str | None       # a running wake id, for "watch live"
    live_count: int
    inbox: int
    open: int
    blocked: int
    headsup: int
    queued: int
    last_wake: str | None
    summary: str
    focus: str
    blocked_on: str
    dormant: str
    needs_attention: bool
    exit: ExitWhy | None
    summaries: list[RunningSummary]
    focuses: list[RunningFocus]


class TrackList(BaseModel):
    items: list[TrackItem]
    next_cursor: str | None = None
    counts: dict[str, int]
    #: Names the track filter offers that hold mail but are no track.
    mailboxes: list[str] = []


class TrackStats(BaseModel):
    track: str
    wakes: int
    empty: int
    gate: dict[str, int]


class Stats(BaseModel):
    window: str
    items: list[TrackStats]
    next_cursor: str | None = None
    spend_usd: float = 0.0  # cost of the wakes started in the window (Now's spend tile, unit P4)


class TabInfo(BaseModel):
    id: str
    label: str
    # null: the count is not known (Threads, when the ledger cannot be read).
    count: int | None


class TrackDetail(BaseModel):
    track: TrackItem
    wakes_24h: int
    empty_24h: int
    tabs: list[TabInfo]


class SelectionTab(BaseModel):
    """One tab of the merged Tracks view's row (tracks-view U1, design
    tracks-unified-view 2.1). ``blocked`` is set only on Commitments:
    the blocked share of ``count`` (count = open + blocked)."""
    id: str
    label: str
    # null: the count is not known (Threads, when the ledger cannot be read).
    count: int | None
    blocked: int | None = None


class SelectionTabs(BaseModel):
    tabs: list[SelectionTab]


class WakeCost(BaseModel):
    usd: float | None
    turns: int | None
    seconds: int | None


class WakeReportRef(BaseModel):
    name: str
    title: str


class WakeItem(BaseModel):
    wake: str
    track: str
    at: str | None
    instance: int | None
    running: bool
    recorded: bool
    cost: WakeCost | None
    break_reason: str | None
    focus: str | None
    #: A finished wake with no focus: the title of the message that started it.
    started_by_title: str | None = None
    #: A running wake whose planning round gave up: it started without a plan.
    no_plan: bool = False
    reports: list[WakeReportRef]
    #: The Wakes list only: the start of the wake's first report at the
    #: list's preview size; None when off or when the wake has no report.
    preview_html: str | None = None
    #: The Wakes list only: [before, hit, after] around a search word
    #: found only in the wake's report.
    excerpt: list[str] | None = None


class WakeList(BaseModel):
    items: list[WakeItem]
    next_cursor: str | None = None
    total: int


class InstanceSummary(BaseModel):
    label: str
    text: str
    at: str | None


class InstanceDirective(BaseModel):
    title: str
    href: str | None


class InstanceFollowup(BaseModel):
    name: str
    title: str
    state: str
    href: str


class InstanceRouting(BaseModel):
    at: str | None
    reason: str
    subject: str


class Instance(BaseModel):
    n: int
    label: str
    running: bool
    wake: str | None
    wake_href: str | None
    focus: str | None
    last_focus: str | None
    started_at: str | None
    turns: int | None
    cost_usd: float | None
    blocked_on: str | None
    ended_at: str | None
    last_cost: WakeCost | None
    summary: InstanceSummary | None
    directives: list[InstanceDirective]
    followups: list[InstanceFollowup]
    routing: InstanceRouting | None


class InstanceList(BaseModel):
    items: list[Instance]
    next_cursor: str | None = None


class SelectionInstance(Instance):
    """An instance card that names its track (tracks-view U3)."""
    track: str


class SelectionInstanceList(BaseModel):
    items: list[SelectionInstance]
    next_cursor: str | None = None
    total: int
    #: The filter in use: the selected tracks joined by commas; None for none.
    track: str | None = None


class QueueMessage(BaseModel):
    """An unread message in an instance's inbox: read at its next wake."""
    name: str
    subject: str
    sender: str | None = None
    kind: str | None = None
    at: str | None = None
    href: str
    #: The message's `id:` front-matter field (a UUID); None without one.
    id: str | None = None


class QueueFollowup(BaseModel):
    name: str
    title: str
    since: str | None = None
    filed_by_wake: bool
    filed_later: bool = False      # filed after the wake ended, so by a later one
    waiting_on: list[str]
    href: str


class InstanceQueue(BaseModel):
    """One instance's unread mail (the wake view's Queue tab, request
    d6171f69) and its open and blocked followups (the earlier wakes' part
    of the Commitments tab). count is the unread mail only (question 1080)."""
    track: str
    instance: int
    wake: str | None = None
    wake_running: bool
    count: int
    arrived: list[QueueMessage]
    open: list[QueueFollowup]
    blocked: list[QueueFollowup]
    followups_href: str
    latest_wake: str | None = None       # the instance's most recent wake (question 122)
    latest_wake_href: str | None = None


def _queue_followups(t: str, rows: list[dict]) -> list[QueueFollowup]:
    return [QueueFollowup(name=r["name"], title=r["title"], since=_utc(r["since"]),
                          filed_by_wake=r["filed_by_wake"], filed_later=r["filed_later"],
                          waiting_on=r["waiting_on"],
                          href=f"/f/{t}/{r['name']}") for r in rows]


def instance_queue(q: dict) -> InstanceQueue:
    t = q["track"]
    return InstanceQueue(
        track=t, instance=q["instance"], wake=q["wake"], wake_running=q["wake_running"], count=q["count"],
        arrived=[QueueMessage(name=r["name"], subject=r["subject"], sender=r["sender"], kind=r["kind"],
                              at=_utc(r["at"]), href=f"/t/{t}/cm/{r['name']}", id=r.get("id"))
                 for r in q["arrived"]],
        open=_queue_followups(t, q["open"]), blocked=_queue_followups(t, q["blocked"]),
        followups_href=f"/followups?t={t}", latest_wake=q["latest_wake"],
        latest_wake_href=f"/w/{t}/{q['latest_wake']}" if q["latest_wake"] else None)


class MessageItem(BaseModel):
    name: str
    subject: str
    sender: str
    at: str | None
    kind: str
    href: str
    instance: str | None
    #: The message's `id:` front-matter field (a UUID); None without one.
    id: str | None = None


class MessageList(BaseModel):
    items: list[MessageItem]
    next_cursor: str | None = None
    total: int


class SelectionMessage(MessageItem):
    """A consumed message that names its track (tracks-view U2)."""
    track: str


class SelectionMessageList(BaseModel):
    items: list[SelectionMessage]
    next_cursor: str | None = None
    total: int


class TrackFollowupItem(BaseModel):
    name: str
    subject: str
    state: str
    at: str | None
    href: str
    #: "n2" for a file under .instances/2/; None for the track's own folder.
    instance: str | None = None


class TrackFollowupList(BaseModel):
    items: list[TrackFollowupItem]
    next_cursor: str | None = None
    total: int = 0


class TrackReportItem(BaseModel):
    name: str
    title: str
    at: str | None
    #: The id of the report's @scry.entry marker; None without one.
    scry_id: str | None = None


class TrackReportList(BaseModel):
    items: list[TrackReportItem]
    next_cursor: str | None = None


class WakeMd(BaseModel):
    body_html: str | None


class ConsumedWake(BaseModel):
    """One wake that ran, or is running, for a consumed message."""
    id: str
    instance: int | None
    start_time: str | None
    end_time: str | None
    is_running: bool
    #: The wake's page (/w/<track>/<wake>); None when its transcript is gone.
    route: str | None = None
    #: The page of the report the wake's ledger entry lists; None without one.
    report_link: str | None = None


class ItemWake(ConsumedWake):
    """A wake of an item's thread, with the focus it set (None when it set none)."""
    focus: str | None = None


class ItemThread(BaseModel):
    id: str
    title: str


class ItemLinks(BaseModel):
    """The threads (page /th/<id>) and wakes an item page links to, for its path breadcrumb."""
    track: str
    threads: list[ItemThread] = []
    wakes: list[ItemWake] = []


class ConsumedCommitment(BaseModel):
    """A commitment made from a consumed message."""
    name: str
    #: open, blocked or done.
    state: str
    #: The commitment's page (/f/<track>/<name>).
    href: str


class ConsumedMessage(BaseModel):
    name: str
    track: str
    at: str | None
    header: ReportHeader | None
    body_html: str
    #: The message's `id:` front-matter field (a UUID); None without one.
    id: str | None = None
    #: The thread the ledger links the message to (page /th/<id>); None when it has none.
    thread_id: str | None = None
    thread_title: str | None = None
    #: The wakes that handled the message, newest first, a running one on top. Empty
    #: when neither the thread nor the message's inbox.consumed event names one.
    wakes: list[ConsumedWake] = []
    #: The commitments made from the message; empty while it waits, and for a message that made none.
    commitments: list[ConsumedCommitment] = []


class TrackOneTimeWake(BaseModel):
    """An enabled schedule that names one date."""
    id: str
    at: str


class TrackModelPick(BaseModel):
    """The newest wake model pick of any instance (wake-model-picks.jsonl)."""
    chosen: str | None
    ran_on: str | None
    configured: str | None
    at: str | None
    instance: int | None


class TrackConfig(BaseModel):
    """What the track is set to do (tracks-view U4). A value the track
    does not set is None."""
    #: ``model`` and ``model_ladder.floor`` as config.yaml writes them.
    model: str | None
    ladder_floor: str | None
    max_instances: int | None
    memory_cap: str | None
    #: The number of files in the track's schedule folder.
    scheduled_checks: int
    one_time_wake: TrackOneTimeWake | None
    last_pick: TrackModelPick | None
    #: The first sentence of wake.md (the wake.md list shows the same line).
    purpose: str | None


class WakeFileRow(BaseModel):
    """One track of the merged view's wake.md list (tracks-view U16)."""
    track: str
    state: str
    pill: StatePill
    #: The first sentence of wake.md; None when it has no prose or is missing.
    purpose: str | None
    #: Bytes and last change of wake.md; None when the track has none.
    size: int | None
    modified: str | None
    missing: bool


class WakeFileList(BaseModel):
    items: list[WakeFileRow]
    total: int
    #: The filter in use: the selected tracks joined by commas; None for none.
    track: str | None = None


class PluginSetRow(BaseModel):
    """One track of the merged view's Plugins list (tracks-view U16)."""
    track: str
    state: str
    pill: StatePill
    count: int
    names: list[str]


class PluginSetList(BaseModel):
    items: list[PluginSetRow]
    total: int
    track: str | None = None


def _utc(d: dt.datetime | None) -> str | None:
    return iso(d.astimezone(dt.timezone.utc)) if d else None


def _epoch(ts) -> str | None:
    return iso(dt.datetime.fromtimestamp(ts, dt.timezone.utc)) if ts else None


def track_item(model: core.Tracks, t: dict) -> TrackItem:
    name = t["name"]
    label, tone = core.state_pill(t)
    reason = core.exit_reason(t)
    why = None
    if reason:
        stale = t["state"] == "stale running"
        wake = str(t.get("exit_wake") or "")
        seen = bool(wake) and not stale and model.wake_path(name, wake) is not None
        why = ExitWhy(label="stopped" if t["state"] == "stopped" else "why", reason=reason,
                      at=None if stale else _utc(core_reports.parse_when(t.get("exit_at"))),
                      wake_href=f"/w/{name}/{wake}" if seen else None)
    live_ids = model.live_ids(t["dir"]) if t["live"] else []
    return TrackItem(
        name=name, mode=t["mode"], state=str(t["state"]), group=core.group_of(t),
        pill=StatePill(label=label, tone=tone), live=t["live"], live_count=t["live_count"],
        inbox=t["inbox"], open=t["open"], blocked=t["blocked"], headsup=t["headsup"],
        queued=core.queued_work(t), last_wake=_epoch(t["last_wake"]),
        summary=str(t["summary"]), focus=str(t["focus"]), blocked_on=str(t["blocked_on"]),
        dormant=core.dormant_reason(t), needs_attention=core.needs_attention(t), exit=why,
        summaries=[RunningSummary(instance=i, text=s, at=_utc(at))
                   for i, s, at in core.progress_summaries(t["dir"], live_ids)],
        focuses=[RunningFocus(instance=f"n{n}", wake=w, text=text, source=src)
                 for n, w, text, src in core.running_focuses(t["dir"], live_ids)])


def stats(st: dict, names: list[str], spend_usd: float = 0.0) -> Stats:
    gate: dict[str, dict[str, int]] = {}
    for (name, decision), n in st["gate"].items():
        gate.setdefault(name, {})[str(decision)] = n
    return Stats(window="24h", spend_usd=round(spend_usd, 2), items=[
        TrackStats(track=n, wakes=st["wakes"].get(n, 0), empty=st["empty"].get(n, 0), gate=gate.get(n, {}))
        for n in names])


def _cost(c: dict | None) -> WakeCost | None:
    return WakeCost(**c) if c else None


def wake_item(r: dict) -> WakeItem:
    return WakeItem(wake=r["wake"], track=r["track"], at=_utc(r["at"]), instance=r["instance"],
                    running=r["running"], recorded=r["recorded"], cost=_cost(r["cost"]),
                    break_reason=r["break_reason"], focus=r["focus"],
                    started_by_title=r.get("started_by_title"),
                    no_plan=r.get("no_plan", False),
                    reports=[WakeReportRef(**x) for x in r["reports"]])


def instance(track: str, c: dict) -> Instance:
    s, rt = c["summary"], c["routing"]
    return Instance(
        n=c["n"], label=c["label"], running=c["running"], wake=c["wake"],
        wake_href=f"/w/{track}/{c['wake']}" if c["wake"] else None,
        focus=c["focus"], last_focus=c["last_focus"], started_at=_utc(c["started_at"]),
        turns=c["turns"], cost_usd=c["cost_usd"], blocked_on=c["blocked_on"],
        ended_at=_utc(c["ended_at"]), last_cost=_cost(core_wakes.cost_of(c["last_cost"])),
        summary=InstanceSummary(label=s["label"], text=s["text"], at=_utc(s["at"])) if s else None,
        directives=[InstanceDirective(title=x["title"],
                                      href=f"/t/{track}/cm/{x['name']}" if x["name"] else None)
                    for x in c["directives"]],
        followups=[InstanceFollowup(name=x["name"], title=x["title"], state=x["state"],
                                    href=f"/f/{track}/{x['name']}") for x in c["followups"]],
        routing=InstanceRouting(at=_utc(rt["at"]), reason=rt["reason"], subject=rt["subject"]) if rt else None)


def selection_instance(track: str, c: dict) -> SelectionInstance:
    """The instance card with its track name (tracks-view U3)."""
    return SelectionInstance(track=track, **instance(track, c).model_dump())


def selection_message(track: str, f: dict, href: str,
                      instance_label: str | None = None) -> SelectionMessage:
    """The consumed-message card with its track name (tracks-view U2)."""
    return SelectionMessage(track=track, **message(f, href, instance_label).model_dump())


def message(f: dict, href: str, instance_label: str | None = None) -> MessageItem:
    return MessageItem(name=f["name"], subject=f["subject"], sender=f["sender"], at=_utc(f["at"]),
                       kind=f["kind"], href=href, instance=instance_label, id=f.get("id"))


def followup(track: str, r: dict) -> TrackFollowupItem:
    """A row of core.followups.full(): the file, its state and its instance."""
    n = r["instance"]
    return TrackFollowupItem(name=r["name"], subject=r["subj"], state=r["state"], at=_utc(r["when"]),
                             href=f"/f/{track}/{r['name']}", instance=f"n{n}" if n else None)


def report(e: dict) -> TrackReportItem:
    return TrackReportItem(name=e["name"],
                           title=core_reports.display_title(e["path"], e.get("track") or "") or e["name"],
                           at=iso(core_reports.report_time(e["name"])),
                           scry_id=core_reports.scry_id(e["path"]))


def find_consumed(model: core.Tracks, track: str, name: str) -> Path | None:
    """The consumed message file, or None: bad names, not .md, unknown
    track, not in any of the track's consumed folders, or outside the root.
    A message still unread in an instance's inbox/, in inbox/.routing-n0/ or
    in inbox/.routing-hold/ is found too, after the consumed folders: the Queue tab and a wake's Sent list link to it
    before the recipient's next wake reads it. Reading it moves nothing."""
    if not (core_reports.NAME_RE.match(track) and core_reports.NAME_RE.match(name)) or not name.endswith(".md"):
        return None
    d = model.dirs.get(track)
    if d is None:
        return None
    waiting = [folder for folder, _label in core.waiting_mail_dirs(d)]
    for n in inst.track_instance_numbers(d):
        for cdir in [*inst.instance_consumed_dirs(d, n), inst.instance_dir(d, n) / "inbox"]:
            p = cdir / name
            if p.is_file():
                try:
                    p.resolve().relative_to(model.root.resolve())
                except ValueError:
                    return None
                return p
    for cdir in waiting:
        p = cdir / name
        if p.is_file():
            try:
                p.resolve().relative_to(model.root.resolve())
            except ValueError:
                return None
            return p
    return None


def moved_inbox_href(root: Path, path: str) -> str | None:
    """The page of the message a missing inbox path named, or None.

    ``path`` is a project path as the Files page takes it. Only the shape
    agent/runtime/tracks/<track>/inbox/<file>.md (or an instance's inbox)
    is read, only when no file is at that path any more, and only when
    ``find_consumed`` finds the message: routing moved it to a hold, an
    instance's inbox or a consumed folder (originator bug 1cb5f1f8,
    2026-12-24). Every other path is None, so it stays "Not found". The
    track model is built only for a path of that shape.
    """
    from agent.lib import message_links  # noqa: PLC0415

    hit = message_links.inbox_file(path or "")
    if hit is None:
        return None
    track, name = hit
    if (root / path.strip("/")).exists():
        return None
    if find_consumed(core.Tracks(root), track, name) is None:
        return None
    return message_links.message_path(track, name)


# ── Plugins tab (agent plugins U5) ───────────────────────────────────

class PluginGrant(BaseModel):
    #: The grant's position in the plugin file, from 1.
    grant: int
    #: The skills this grant gives, bare names (for example ``brainstorm``).
    skills: list[str]
    #: Why it selects the track, for example ``include "*-worker"``.
    reason: str


class TrackPlugin(BaseModel):
    name: str
    version: str | None
    ref: str | None
    #: Project-root path of the plugin file, ``agent/plugins/<name>.yaml``.
    file: str
    file_name: str
    #: The id of the file's @scry.entry marker; None without one.
    scry_id: str | None
    #: In-app route: ``/scry/<id>``, or ``/fs/agent/plugins/<file>``.
    href: str
    #: Only the grants that select this track.
    grants: list[PluginGrant]
    #: The briefing line when the last wake skipped this plugin.
    problem: str | None = None
    #: The ref in the last wake's record, when it differs from ``ref``.
    last_ref: str | None = None


class PluginsLastWake(BaseModel):
    wake_id: str
    at: str | None
    #: Plugins the wake loaded.
    loaded: list[str]


class TrackPlugins(BaseModel):
    #: The track's newest plugins.json; None when it has none.
    last_wake: PluginsLastWake | None
    #: Plugins that grant this track at least one skill; nothing else.
    plugins: list[TrackPlugin]


def track_plugins(data: dict) -> TrackPlugins:
    lw = data.get("last_wake")
    return TrackPlugins(
        last_wake=PluginsLastWake(wake_id=lw["wake_id"], at=_utc(lw["at"]), loaded=lw["loaded"])
        if lw else None,
        plugins=[TrackPlugin(**{**p, "grants": [PluginGrant(**g) for g in p["grants"]]})
                 for p in data.get("plugins", [])],
    )


class IncludeRow(BaseModel):
    """One include file of the merged Tracks view (tracks-view U18,
    design tracks-unified-view 2.6). ``all``: applies to every track
    that has wakes; ``selected``: the selected tracks it applies to;
    ``reason``: the matcher's reason for one selected track, or the
    skip reason, or why no track gets it."""
    name: str
    heading: str | None = None
    include: list[str] = []
    exclude: list[str] = []
    all: bool = False
    applies_count: int = 0
    tracks_count: int = 0
    selected: list[str] = []
    reason: str | None = None
    skipped: str | None = None


class IncludeList(BaseModel):
    items: list[IncludeRow]
    total: int


class IncludeDetail(IncludeRow):
    #: Every track that has wakes this include applies to.
    tracks: list[str] = []
    #: The text the loader puts in the prompt (body without frontmatter).
    text: str = ""
    body_html: str | None = None
    #: The file's dashboard page: by its scry id, else by path.
    href: str = ""
