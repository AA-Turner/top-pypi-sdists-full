# @scry.entry
# id: code.plan-view~3bbcbba9
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:plan-status", "plan-status", "plan-view", "scope:substrate", "kind:code", "code"]
# summary: >
#   plan_view(plan): the one function that gives every surface a plan's
#   rows. It returns the layered rows of units, each with its state (from
#   plan_ledger.unit_detail, called once per unit), the label of a held
#   unit's reason, what it waits on (units, questions, outside units with
#   the outside plan's title and state), its waiters, its links, its open
#   dispute and, for an exported unit, the outside units that wait on it;
#   and the plan's state, counts, open alarm, open disputes and the diagram
#   with each state in brackets. status_lines(view) is the text of
#   `reflect plan status`; plan_list(root) and list_lines are `reflect plan
#   list`. A list entry also says when the plan last changed (updated_at:
#   its newest ledger event, else its document's last write) and which
#   open questions it waits on. Also: updated_at, plan recency, waiting on
#   a question, plan_view, plan status, plan list, status_lines,
#   state_label, blocked (disagreement), blocked (blocker changed), missing, typed links kind href label, waits on R4
#   of B (draft), waiting on failed R5, find_plans, Plans page data, P7.
# rationale: >
#   The CLI, --json, the Plans page and the in-document renderer must show
#   the same states, so none of them works a state out; they all read this
#   one view (design.plan-format-and-dispatch~ca6b5fd3, build unit P7).
# applies: changing what a plan status row shows, adding a field to the Plans page data, reading plan_view from a new surface
# seeded_questions:
#   - "Where do plan status rows come from?"
#   - "What does plan_view return?"
#   - "How is the label blocked (blocker changed: R4 of B) built?"
#   - "plan_view rows waits_on links disputes"
# @scry.entry.end
"""The status view of a plan (plan design section 8, build unit P7).

``plan_view`` reads the block, the ledger and the places a unit's message
or followup sits, through ``plan_ledger``. It names no state itself.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

from agent.lib import display_zone
from agent.lib import plan as P
from agent.lib import plan_draw as DR
from agent.lib import plan_figures as F
from agent.lib import plan_ledger as L
from agent.lib.dashboard_url import dashboard_url
from agent.lib.message_links import message_path

STATE_ORDER = ("draft", "unsent", "queued", "sent", "held", "ready",
               "running", "gate", "landed", "failed", "dropped")
# The order ``plan_ledger.locate`` decides a state in.
_PLACE_ORDER = ("running", "held", "ready", "queued")


def _ref_name(ref: str | None, resolver) -> str:
    """``R4 of <plan title>`` for a qualified id ``design.b~hash#R4``."""
    q = P.split_qualified(ref) if ref else None
    if q is None:
        return str(ref or "")
    return f"{q[1]} of {DR._outside_title(resolver, q[0])}"


def state_label(state: str, reason: str | None = None,
                reason_ref: str | None = None, resolver=None) -> str:
    """The words a view prints for a state: one word per state on every
    surface (question 982). ``ready`` prints ``queued`` and ``held`` prints
    ``blocked``, with the reason the state function gave: ``blocked
    (disagreement)``, ``blocked (blocker changed: R4 of <plan title>)``. A
    unit that was sent and whose message or followup is in none of the places
    the state function looks prints ``missing``."""
    if state == "sent":
        return "missing"
    if state == "ready":
        return "queued"
    if state != "held" or not reason:
        return "blocked" if state == "held" else state
    if reason == "blocker_changed":
        name = _ref_name(reason_ref, resolver)
        return f"blocked (blocker changed: {name})" if name \
            else "blocked (blocker changed)"
    return f"blocked ({reason.replace('_', ' ')})"


def _files(plan: P.Plan, root: Path, reading: L.PlanReading
           ) -> dict[str, list[dict]]:
    """Each unit's unread messages and open followups, addenda included,
    from ``plan_ledger.unit_files``: the reader ``locate`` decides the
    state from, so a row and its state see the same files (the routing
    folders too). ``path`` is made relative to the project root."""
    out: dict[str, list[dict]] = {}
    for u in P.live_units(plan):
        if not u.track:
            continue
        rows = []
        for f in L.unit_files(plan.id, u.id, u.track, root, reading):
            try:
                rel = Path(f["path"]).relative_to(root).as_posix()
            except ValueError:
                rel = str(f["path"])
            rows.append({**f, "path": rel, "own": None})
        if rows:
            out[u.id] = rows
    return out


def _gives(f: dict) -> str:
    """The state a file's place gives its unit, as ``locate`` reads it."""
    if f["state"] == "active":
        return "running" if f["live"] else "ready"
    return f["state"]


def _where(files: list[dict]) -> tuple[dict | None, dict | None]:
    """The unit's open followup and its queued message. Of the unit's own
    files, the one whose place gives the unit's state comes first, in the
    order ``locate`` decides it (design P8, bullet of 15:31Z, point 3);
    an addendum's file is used only when it is all there is."""
    own = [f for f in files if not f["addendum"]] or files
    own = sorted(own, key=lambda f: _PLACE_ORDER.index(_gives(f)))
    return (next((f for f in own if f["state"] != "queued"), None),
            next((f for f in own if f["state"] == "queued"), None))


def _held_back(f: dict) -> bool:
    """A queued message that waits in ``inbox/.routing-hold/`` for an
    idle instance. No instance has it."""
    return f["state"] == "queued" \
        and Path(f["path"]).parent.name == ".routing-hold"


def _status_of(root: Path, track: str, instance: int | None,
               seen: dict) -> dict:
    """The holder's ``status.yaml``, read once per holder."""
    key = (track, instance)
    if key not in seen:
        home = root / "agent" / "runtime" / "tracks" / track
        if instance is not None:
            home = home / ".instances" / str(instance)
        try:
            d = yaml.safe_load((home / "status.yaml").read_text(
                encoding="utf-8", errors="replace"))
        except (OSError, yaml.YAMLError):
            d = None
        seen[key] = d if isinstance(d, dict) else {}
    return seen[key]


def _holder(f: dict | None, root: Path, seen: dict
            ) -> tuple[dict | None, dict | None]:
    """``(holder, wake link)`` of the file that decided a row's state.
    The holder is whose folder the file is in: track, instance, whether
    that holder's wake.lock names a live process, and the wake's focus
    while it is live (design 4.2, the third limit). The state never reads
    the focus. A live holder whose status names its wake gives a link to
    that wake's page; the row keeps it only while it is running. A
    message in the routing hold is in no instance's folder, so it has no
    holder."""
    if f is None or _held_back(f):
        return None, None
    live = bool(f["live"])
    st = _status_of(root, f["track"], f["instance"], seen) if live else {}
    focus = " ".join(str(st.get("focus") or "").split()) or None
    holder = {"track": f["track"], "instance": f["instance"], "live": live,
              "focus": focus}
    wake = str(st.get("wake_id") or "").strip()
    if not wake:
        return holder, None
    who = f["track"] + ("" if f["instance"] is None
                        else f" instance {f['instance']}")
    return holder, {"kind": "wake", "href": f"{dashboard_url()}/w/{f['track']}/{wake}",
                    "label": f"wake of {who}"}


def _links(uid: str, files: list[dict], events: list[dict],
           wake: dict | None = None) -> list[dict]:
    """A typed list of ``{kind, href, label}``: ``message`` (a queued
    message), ``followup``, ``wake`` (the wake of a running row) and
    ``commit`` (from the ``landed`` event). Both files change folder while
    the unit is worked, so ``message`` and ``followup`` link the pages
    that find them by name, never the path they have now. The dashboard
    has no page for a commit, so that link's href is None and its label is
    the hash."""
    fu, msg = _where(files)
    out = []
    if msg:
        name = msg["path"].rsplit("/", 1)[-1]
        out.append({"kind": "message", "label": name,
                    "href": dashboard_url() + message_path(msg["track"], name)})
    if fu:
        name = fu["path"].rsplit("/", 1)[-1]
        out.append({"kind": "followup", "label": name,
                    "href": f"{dashboard_url()}/f/{fu['track']}/{name}"})
    if wake:
        out.append(wake)
    commit = None
    for e in events:
        if e.get("unit") == uid and e.get("event") == "landed":
            commit = e.get("commit") or commit
    if commit:
        out.append({"kind": "commit", "href": None, "label": str(commit)})
    return out


def _question_link(n: int) -> str:
    """Every question is a request on the Action Items page."""
    return f"{dashboard_url()}/action-items?question={n}"


def _waits_on(plan: P.Plan, uid: str, details: dict, disputes: dict,
              qstates, resolver) -> list[dict]:
    u = plan.unit(uid)
    out: list[dict] = []
    for b in P.blockers(plan, uid):
        st = details[b]["state"]
        disputed = b in disputes
        out.append({"kind": "unit", "unit": b, "state": st,
                    "disputed": disputed,
                    "label": f"{b} ({'disputed' if disputed else st})"})
    for n in sorted(set(u.blocked_by_question)):
        st = (qstates or {}).get(int(n)) if qstates is not None else None
        out.append({"kind": "question", "question": int(n), "state": st,
                    "link": _question_link(int(n)),
                    "label": f"question {n}"
                    + (" (answered)" if st == "answered" else "")})
    for o in details[uid].get("outside") or []:
        title = o.get("plan_title") or o["plan"]
        unit_title = None
        try:
            ou = resolver(o["plan"]).unit(o["unit"])
            unit_title = ou.title if ou else None
        except P.PlanLookupError:
            pass
        shown = "landed" if o.get("landed") else o.get("plan_state")
        out.append({"kind": "outside", "ref": o["ref"], "plan": o["plan"],
                    "plan_title": title, "plan_state": o.get("plan_state"),
                    "unit": o["unit"], "unit_title": unit_title,
                    "unit_state": o.get("unit_state"),
                    "landed": bool(o.get("landed")),
                    "link": f"{dashboard_url()}/plans/{o['plan']}",
                    "label": f"{o['unit']} of {title} ({shown})"})
    return out


def _outside(rows: list[list[dict]], resolver, root: Path,
             reading: L.PlanReading) -> list[dict]:
    """Each outside blocker of the plan once, in the order the rows name
    it, with the units of this plan that wait on it and, when the outside
    unit itself waits on a unit of a third plan that has not landed, the
    titles of those plans (design section 8: the strip above the first
    row)."""
    out: dict[str, dict] = {}
    for layer in rows:
        for r in layer:
            for w in r["waits_on"]:
                if w["kind"] != "outside":
                    continue
                o = out.get(w["ref"])
                if o is None:
                    o = out[w["ref"]] = {
                        k: w[k] for k in (
                            "ref", "plan", "plan_title", "plan_state",
                            "unit", "unit_title", "unit_state", "landed",
                            "link", "label")}
                    o["waiters"] = []
                    o["waiting_on"] = _third(w, resolver, root, reading)
                o["waiters"].append(r["id"])
    return list(out.values())


def _third(w: dict, resolver, root: Path,
           reading: L.PlanReading) -> list[str]:
    """Titles of the plans an outside blocker itself waits on."""
    if w["landed"]:
        return []
    try:
        oplan = resolver(w["plan"])
        refs = P.outside_blockers(oplan, w["unit"])
    except (P.PlanLookupError, L.LedgerError, ValueError):
        return []
    names: list[str] = []
    for doc, ouid in refs:
        e = L._outside_entry(f"{doc}#{ouid}", doc, ouid, resolver, root,
                             reading)
        name = e["plan_title"] or doc
        if not e["landed"] and name not in names:
            names.append(name)
    return names


def _dependents(plan: P.Plan, uid: str, root: Path,
                reading: L.PlanReading) -> list[dict]:
    return [{"plan": other.id, "plan_title": other.title,
             "plan_state": L.plan_state(other, root,
                                        reading=reading.of(other)),
             "units": ids,
             "link": f"{dashboard_url()}/plans/{other.id}"}
            for other, ids in P.dependents(plan.id, uid, root)]


def _row_text(u: P.Unit, state: str, waits: list[dict], waiters: list[str],
              failed_reason: str | None) -> str:
    if state == "failed":
        text = failed_reason or "(no reason recorded)"
        if waiters:
            text += f"   -> {', '.join(waiters)} waiting on failed {u.id}"
        return text
    if state == "held" and waits:
        failed = [w["unit"] for w in waits
                  if w["kind"] == "unit" and w["state"] == "failed"]
        rest = [w["label"] for w in waits
                if not (w["kind"] == "unit" and w["state"] == "failed")]
        parts = [f"waiting on failed {b}" for b in failed]
        if rest:
            parts.append("waits on " + ", ".join(rest))
        return "; ".join(parts)
    return u.title


def _dispute(ev: dict, escalated: dict) -> dict:
    did = str(ev.get("dispute") or ev.get("unit"))
    return {"unit": ev.get("unit"), "dispute": did,
            "unit_says": ev.get("unit_says"),
            "design_says": ev.get("design_says"),
            "would_differ": ev.get("would_differ"),
            "owner": ev.get("owner"), "at": ev.get("at"),
            "age_minutes": int(ev.get("age_minutes") or 0),
            "question": escalated.get((ev.get("unit"), did))}


def _named_units(events: list[dict]) -> set[str]:
    """Every unit the ledger knows: one with an event of its own, or one a
    ``sent`` event names as a blocker or a waiter."""
    named = {e["unit"] for e in events if e.get("unit")}
    for e in events:
        if e.get("event") == "sent":
            named.update(e.get("blocked_by") or [])
            named.update(e.get("unblocks") or [])
    return named


def plan_view(plan: P.Plan, root=None, resolver=None,
              now: datetime | None = None,
              block_view: bool = False) -> dict:
    """Everything a surface shows of a plan. Raises ValueError when the
    block has a cycle: check the plan first. ``block_view`` is the view of
    one block quoted somewhere (design 8.1), which may list units the
    ledger of its plan has never heard of: those are ``draft``."""
    root_p = L._root(root)
    resolver = resolver or P.make_resolver(root_p)
    now = now or datetime.now(tz=timezone.utc)
    # One reading of the ledger and the track folders for the whole view.
    reading = L.read_plan(plan, root)
    events = reading.events
    # The state function, once per unit.
    details = {u.id: L.unit_detail(plan, u.id, root, resolver, reading)
               for u in plan.units}
    if block_view and any(e.get("event") == "accepted" for e in events):
        named = _named_units(events)
        for uid, d in details.items():
            if uid not in named and d["state"] in ("unsent", "gate"):
                details[uid] = {**d, "state": "draft", "reason": None}
    escalated = {(e.get("unit"), str(e.get("dispute"))): e.get("question")
                 for e in events if e.get("event") == "dispute_escalated"}
    disputes = {d["unit"]: _dispute(d, escalated)
                for d in L.open_disputes(plan, root, now, reading)}
    qstates = P.load_question_states(root_p)
    tracks = P.load_tracks(root_p)
    files = _files(plan, root_p, reading)
    statuses: dict = {}
    plan_state = L.plan_state(plan, root, now, reading)
    figures, totals = F.of_plan(plan, root_p, reading, details,
                                plan_state, now, resolver, qstates)

    def row(u: P.Unit) -> dict:
        d = details[u.id]
        state, reason = d["state"], d.get("reason")
        waits = [] if u.dropped else _waits_on(
            plan, u.id, details, disputes, qstates, resolver)
        deps = _dependents(plan, u.id, root_p, reading) \
            if u.exported else []
        waiters = [] if u.dropped else P.waiters(plan, u.id)
        shown = waiters + [f"{w} of {x['plan_title']}" for x in deps
                           for w in x["units"]]
        failed_reason = None
        for e in events:
            if e.get("unit") == u.id and e.get("event") == "failed":
                failed_reason = e.get("reason")
        fu, msg = _where(files.get(u.id, []))
        # The file that decided the state: a followup outranks a message.
        holder, wake = _holder(fu or msg, root_p, statuses)
        if state != "running":
            wake = None     # a live holder is working something else
        return {
            "id": u.id, "title": u.title, "track": u.track, "gate": u.gate,
            "state": state, "reason": reason,
            "reason_ref": d.get("reason_ref"),
            "label": state_label(state, reason, d.get("reason_ref"),
                                 resolver),
            "waits_on": waits, "lands_after": list(u.lands_after),
            "waiters": waiters, "exported": bool(u.exported),
            "dependents": deps, "failed_reason": failed_reason,
            "dropped_reason": u.dropped, "dispute": disputes.get(u.id),
            "links": _links(u.id, files.get(u.id, []), events, wake),
            "followup_path": fu["path"] if fu else None,
            "instance": (fu or msg or {}).get("instance"),
            "holder": holder,
            # A warning while the owner is paused and has work left here.
            "paused_track": u.track if tracks.get(u.track) == "paused"
            and state != "landed" and not u.dropped else None,
            **figures[u.id],
            "text": u.dropped if u.dropped else _row_text(
                u, state, waits, shown, failed_reason),
        }

    rows = [[row(plan.unit(uid)) for uid in layer]
            for layer in P.layers(plan) if layer]
    labels = {r["id"]: [r["label"]] for layer in rows for r in layer}
    # After the diagram's labels, which stay the bare state.
    for layer in rows:
        for r in layer:
            if r["state"] == "landed" and r["reopened"]:
                r["label"] = F.reopened_label(r["reopened"])
    alarm = L.open_alarm(plan, root, reading)
    return {
        "plan": plan.id, "title": plan.title, "owner": plan.owner,
        "state": plan_state,
        "counts": dict(Counter(d["state"] for d in details.values())),
        "total": len(plan.units),
        "alarm": dict(alarm) if alarm else None,
        "disputes": [disputes[k] for k in sorted(disputes, key=P._idkey)],
        "dispute_count": len(disputes),
        **totals,
        "rows": rows,
        "outside": _outside(rows, resolver, root_p, reading),
        "dropped": [row(u) for u in plan.units if u.dropped],
        "diagram": DR.draw_lines(plan, resolver, notes=labels,
                                 row0_text=DR.ROW0_WAITING),
        "link": f"{dashboard_url()}/plans/{plan.id}",
        "design_link": f"{dashboard_url()}/scry/{plan.id}",
    }


def counts_text(counts: dict, total: int) -> str:
    known = [s for s in STATE_ORDER if counts.get(s)]
    other = sorted(s for s in counts if s not in STATE_ORDER and counts[s])
    words: dict[str, int] = {}
    for s in known + other:
        word = state_label(s)
        words[word] = words.get(word, 0) + counts[s]
    parts = [f"{n} {word}" for word, n in words.items()]
    return f"{total} unit(s)" + (": " + ", ".join(parts) if parts else "")


def _alarm_text(alarm: dict) -> str:
    cause = alarm.get("cause") or "unsent or failed units"
    bits = [f"alarm ({cause.replace('_', ' ')}) since "
            f"{display_zone.stamp(alarm['at']) if display_zone.zone() else alarm.get('at')}"]
    if alarm.get("units"):
        bits.append("units " + ", ".join(map(str, alarm["units"])))
    if alarm.get("disputes"):
        bits.append("disputes " + ", ".join(map(str, alarm["disputes"])))
    if alarm.get("error"):
        bits.append(str(alarm["error"]))
    return ": ".join([bits[0], "; ".join(bits[1:])]) if bits[1:] else bits[0]


def _fig(value: dict | None) -> str:
    """The words of a figure, or a dash where there is none."""
    return value["text"] if value else "-"


def status_lines(view: dict) -> list[str]:
    """The text of ``reflect plan status``, from a ``plan_view`` result."""
    out = [f"{view['title']} ({view['plan']})",
           f"state: {view['state']}   "
           + counts_text(view["counts"], view["total"])]
    out.append("estimate " + _fig(view["estimate"]) + "   ETA "
               + _fig(view["eta"]) + "   actual cost "
               + _fig(view["actual_cost"]))
    if view["dispute_count"]:
        out.append(f"open disputes: {view['dispute_count']}")
    if view["alarm"]:
        out.append(_alarm_text(view["alarm"]))
    out += [""] + list(view["diagram"]) + [""]
    units = [r for layer in view["rows"] for r in layer] + view["dropped"]
    w_id = max((len(r["id"]) for r in units), default=2)
    w_st = max((len(r["label"]) for r in units), default=5)
    w_tr = max((len(r["track"] or "-") for r in units), default=1)
    for r in units:
        # A gate has no track: its text stands where a track would be.
        who = r["track"] or r["gate"] or "-"
        figs = [_fig(r[k]) for k in ("estimate", "eta", "actual_cost")]
        fig = "-" if set(figs) == {"-"} else " | ".join(
            f"{n} {v}" for n, v in zip(("est", "eta", "actual"), figs))
        out.append(f"{r['id']:<{w_id}}  {r['label']:<{w_st}}  "
                   f"{who:<{w_tr}}  {fig}  {r['text']}".rstrip())
        d = r["dispute"]
        if d:
            head = (f"    dispute {d['dispute']}, open "
                    f"{d['age_minutes']} min")
            if d.get("owner"):
                head += f", owner {d['owner']}"
            if d.get("question"):
                head += f", question {d['question']}"
            out += [head, f"      unit says: {d['unit_says']}",
                    f"      design says: {d['design_says']}",
                    f"      would differ: {d['would_differ']}"]
    return out


# ── every plan ──────────────────────────────────────────────────────────
def find_plans(root=None) -> list[str]:
    """The ids of every plan: each ledger in ``agent/runtime/state/plans``
    and each marked document that holds a ``plan`` fence, so a draft plan
    with no ledger is found. One query of scry's file table names the
    documents; a walk of ``agent/`` (91,446 Markdown files on 2026-12-24)
    runs only when there is no index."""
    root_p = L._root(root)
    ids: set[str] = set()
    led = root_p / "agent" / "runtime" / "state" / "plans"
    if led.is_dir():
        ids |= {f.name[:-len(".jsonl")] for f in led.glob("*.jsonl")}
    paths: list[Path] | None = None
    db = P._scry_db(root_p)
    if db is not None:
        try:
            import sqlite3
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            try:
                rows = con.execute(
                    "SELECT path FROM scry__file WHERE path LIKE '%.md' AND "
                    "instr(body, char(10) || '```plan' || char(10)) > 0"
                ).fetchall()
            finally:
                con.close()
            paths = [root_p / r[0] for r in rows]
        except Exception:  # noqa: BLE001 - fall back to the walk
            paths = None
    if paths is None:
        base = root_p / "agent"
        paths = list(base.rglob("*.md")) if base.is_dir() else []
    for f in paths:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if "```plan" not in text or not P.find_blocks(text):
            continue
        # Listed only when the block parses and its `plan:` is the
        # document's own marker id: a test file or a copied block that
        # still names another design is not a plan.
        try:
            plan = P.parse_plan_text(text, f)
        except P.PlanParseError:
            continue
        if plan.doc_id and plan.id == plan.doc_id:
            ids.add(plan.id)
    return sorted(ids)


def _open_questions(root_p: Path) -> list[dict]:
    """The registry's open questions, or none when it cannot be read."""
    try:
        from agent.lib import questions as Q
        wt = (root_p / ".git").is_file()
        return Q.list_questions("open", root=None if wt else root_p)[
            "questions"]
    except Exception:  # noqa: BLE001 - the list is drawn without the flag
        return []


def _asks_about(pid: str, q: dict) -> bool:
    return any(r.get("kind") == "plan" and r.get("id") == pid
               for r in q.get("refs") or [])


def _last_activity(path: Path | None, events: list[dict]) -> str | None:
    """The time of a plan's newest ledger event. A plan with no ledger has
    only its document, so it is the time that was last written."""
    newest = max((str(e.get("at") or "") for e in events), default="")
    if newest or path is None:
        return newest or None
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None
    return datetime.fromtimestamp(mtime, timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def plan_list(root=None, now: datetime | None = None) -> list[dict]:
    """One entry per plan with its state and counts. A plan whose document
    cannot be found or read is listed as ``unreadable`` with the error."""
    root_p = L._root(root)
    asked = _open_questions(root_p)
    open_ns = {int(q["n"]) for q in asked}
    out = []
    for pid in find_plans(root_p):
        entry = {"plan": pid, "title": None, "state": "unreadable",
                 "counts": {}, "total": 0, "alarm": False, "disputes": 0,
                 "tracks": [], "updated_at": None,
                 "questions": sorted(int(q["n"]) for q in asked
                                     if _asks_about(pid, q)),
                 "path": None, "error": None,
                 "link": f"{dashboard_url()}/plans/{pid}"}
        path = P.resolve_design(pid, root_p)
        if path is None:
            entry["error"] = f"no document with the marker id {pid}"
        else:
            entry["path"] = path.relative_to(root_p).as_posix()
            entry["updated_at"] = _last_activity(path, [])
            try:
                plan = P.parse_plan(path)
                reading = L.read_plan(plan, root_p)
                states = L.unit_states(plan, root_p, reading)
                waited = {n for u in plan.units
                          if states.get(u.id) not in ("landed", "dropped")
                          for n in u.blocked_by_question if n in open_ns}
                entry.update(
                    updated_at=_last_activity(path, reading.events),
                    questions=sorted(waited | set(entry["questions"])),
                    title=plan.title, total=len(plan.units),
                    counts=dict(Counter(states.values())),
                    tracks=sorted({u.track for u in plan.units if u.track}),
                    state=L.plan_state(plan, root_p, now, reading),
                    alarm=L.open_alarm(plan, root_p, reading) is not None,
                    disputes=len(L.open_disputes(plan, root_p, now,
                                                 reading)))
            except (P.PlanParseError, L.LedgerError, ValueError) as exc:
                entry["error"] = str(exc)
        out.append(entry)
    return out


def list_lines(plans: list[dict]) -> list[str]:
    """The text of ``reflect plan list``."""
    if not plans:
        return ["no plans"]
    w_st = max(len(p["state"]) for p in plans)
    w_ti = max(len(p["title"] or "-") for p in plans)
    w_id = max(len(p["plan"]) for p in plans)
    out = []
    for p in plans:
        tail = p["error"] if p["error"] else counts_text(p["counts"],
                                                         p["total"])
        if p["alarm"]:
            tail += "; alarm open"
        if p["disputes"]:
            tail += f"; {p['disputes']} open dispute(s)"
        out.append(f"{p['state']:<{w_st}}  {(p['title'] or '-'):<{w_ti}}  "
                   f"{p['plan']:<{w_id}}  {tail}")
    return out
