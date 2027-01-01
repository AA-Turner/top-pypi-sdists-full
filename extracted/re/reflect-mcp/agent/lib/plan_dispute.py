# @scry.entry
# id: code.plan-dispute~a4eabb03
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:plan-dispute", "plan-dispute", "topic:plan-ledger", "plan-ledger", "scope:substrate", "kind:code", "code"]
# summary: >
#   A plan unit whose text and design disagree is stopped, sent to the
#   plan's owner and released by code: dispute (writes the Dispute section
#   into the unit's followup, holds it with held_reason disagreement,
#   sends the owner one request with both passages and appends
#   `disputed`), finish (the send and the ledger write, also run by the
#   sweep for a dispute that was cut off), escalate (records the
#   originator question the owner minted) and resolve (unit-revised,
#   design-revised, unit-stands, originator-answered; appends
#   `dispute_resolved` and calls release_ready). Also: reflect plan
#   dispute, plan escalate, plan resolve, self_resolve, dispute_open. The
#   pin a dispute cites is the unit's current message's, or a later
#   addendum's; the plan's owner may resolve and escalate a dispute it
#   raised on its own unit. Also: latest pin, routing folders,
#   would_differ, held_reason disagreement, dispute id R4.1, owner request.
# rationale: >
#   Under the first rule a track that found its unit text and the design
#   in disagreement chose a side, and nobody who could settle it heard
#   until the report. The originator asked that it "throw" instead
#   (design.plan-format-and-dispatch~ca6b5fd3 section 5.6; unit P19).
# applies: raising a dispute on a plan unit, resolving or escalating a dispute, finishing a dispute that was cut off, changing the owner request
# seeded_questions:
#   - "What does reflect plan dispute do?"
#   - "How is a disputed plan unit released?"
#   - "Why was plan resolve refused with self_resolve?"
#   - "plan dispute steps hold send disputed"
# @scry.entry.end
"""Disagreement between a unit's text and its design (plan design 5.6)."""
from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

from agent.lib.dashboard_url import dashboard_url
from agent.lib import plan as P
from agent.lib import plan_git as G
from agent.lib import plan_ledger as L
from agent.lib import plan_release as R
from agent.lib import plan_send as S

HELD_REASON = "disagreement"
LIMITS = {"unit_says": 600, "design_says": 600, "would_differ": 300}
WAYS = ("unit-revised", "design-revised", "unit-stands", "originator-answered")
EFFECTS = WAYS[:3]
REQUEST_KEY = "plan_dispute"          # frontmatter of the owner request
_ID_RE = re.compile(r"^id:\s*(\S+)\s*$", re.M)
_no = R._no


def _caller(track: str | None = None) -> str | None:
    t = track or os.environ.get("REFLECT_TRACK", "")
    return t if t and t != "main" else None


def _instance() -> int | None:
    v = (os.environ.get("REFLECT_INSTANCE") or "").strip()
    return int(v) if v.isdigit() else None


def _quote(text: str) -> str:
    return "\n".join(f"> {ln}".rstrip() for ln in str(text).splitlines())


def _owner(plan: P.Plan) -> str:
    return plan.owner or "architect"


def route(plan: P.Plan, root: Path) -> tuple[str, str, bool]:
    """``(owner, track the request goes to, owner is paused)``. A paused
    or missing owner sends the request to the originator (5.6.4)."""
    owner = _owner(plan)
    ok = P.load_tracks(root).get(owner) == "ok"
    return owner, owner if ok else "originator", not ok


# ── the Dispute section of a followup ───────────────────────────────────
def _section(rec: dict, plan: P.Plan, unit: str) -> str:
    data = yaml.safe_dump(rec, sort_keys=False, allow_unicode=True,
                          default_flow_style=False, width=70)
    who = rec["raised_by"]
    settles = (f"{who}, which owns the plan, or anyone else"
               if who == _owner(plan) else f"someone other than {who}")
    return (f"## Dispute {rec['dispute']}\n\n"
            f"Raised {rec['raised_at']} by {rec['raised_by']}: following the "
            "unit text would give a\ndifferent result from following the "
            "design. This unit is held and nothing\nmore is landed for it "
            f"until {settles} runs\n"
            f"`reflect plan resolve {plan.id} {unit} --as <way>`.\n\n"
            f"```yaml\n{data}```\n")


def read_dispute(path, did: str) -> dict | None:
    """The record `dispute` wrote into the followup for dispute ``did``."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(rf"^## Dispute {re.escape(did)}[ \t]*\n.*?^```yaml\n(.*?)^```",
                  text, re.M | re.S)
    if not m:
        return None
    try:
        rec = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None
    return rec if isinstance(rec, dict) and rec.get("dispute") == did else None


def _add_to_section(text: str, did: str, line: str) -> str:
    """``line`` as the last paragraph of the ``## Dispute <did>`` section."""
    m = re.search(rf"^## Dispute {re.escape(did)}[ \t]*\n", text, re.M)
    if not m:
        return text.rstrip("\n") + f"\n\n{line}\n"
    nxt = re.search(r"^## ", text[m.end():], re.M)
    cut = m.end() + nxt.start() if nxt else len(text)
    return text[:cut].rstrip("\n") + f"\n\n{line}\n" + \
        ("\n" + text[cut:] if cut < len(text) else "")


def _own(fs: list[dict]) -> list[dict]:
    return [f for f in fs if not f["addendum"]]


def _cut_off(fs: list[dict]) -> dict | None:
    """A followup that step 1 marked and no ``disputed`` event covers."""
    for f in _own(fs):
        if f["own"].get("held_reason") == HELD_REASON and f["own"].get("dispute"):
            return f
    return None


# ── step 1: hold ────────────────────────────────────────────────────────
def _hold(f: dict, rec: dict, plan: P.Plan, unit: str, to: str,
          root: Path) -> Path:
    """Write the section and the two frontmatter fields, then move the
    followup to blocked-on-trigger/. Returns its new path."""
    from agent.cli.ops import followup as fu
    path = Path(f["path"])
    text = path.read_text(encoding="utf-8", errors="replace")
    path.write_text(text.rstrip("\n") + "\n\n" + _section(rec, plan, unit),
                    encoding="utf-8")
    fu._write_frontmatter_field(path, "held_reason", HELD_REASON)
    fu._write_frontmatter_field(path, "dispute", rec["dispute"])
    return _block(f, rec, plan, unit, to, root)


def _block(f: dict, rec: dict, plan: P.Plan, unit: str, to: str,
           root: Path) -> Path:
    from agent.cli.ops import followup as fu
    path = Path(f["path"])
    needs = None
    if to == "originator":
        needs = [f"Settle dispute {rec['dispute']} of {plan.title} {unit}: "
                 f"the plan's owner ({rec['owner']}) is paused, so the "
                 "request with both passages is in your inbox."]
    res = fu.block_followup(path.name, track=f["track"],
                            instance=f["instance"], tracks_dir=R._td(root),
                            waiting_on=[to], needs=needs)
    if not res.get("ok"):
        raise RuntimeError(f"{res.get('error')}: {res.get('message')}")
    return path.parent / fu.BLOCKED_SUBDIR_NAME / path.name


# ── steps 2 and 3: send the owner request, append `disputed` ────────────
def _find_request(td: Path, to: str, key: str) -> str | None:
    """The id of a request already sent for this dispute, wherever the
    dispatcher or the receiving track has put it since."""
    for home, _lock in L._homes(td / to):
        subs = ["inbox", "inbox/.consumed", "followup",
                "followup/blocked-on-trigger", "followup/.completed"]
        if home == td / to:            # routing folders: the track's own inbox
            subs += [f"inbox/{r}{c}" for r in L.ROUTING_DIRS
                     for c in ("", "/.consumed")]
        for sub in subs:
            d = home / sub
            for p in sorted(d.glob("*.md")) if d.is_dir() else []:
                try:
                    head = p.read_text(encoding="utf-8", errors="replace")[:6000]
                except OSError:
                    continue
                if re.search(rf"^{REQUEST_KEY}:\s*['\"]?{re.escape(key)}['\"]?\s*$",
                             head, re.M):
                    ids = _ID_RE.findall(head)
                    if ids:
                        return ids[-1]
    return None


def _request_body(plan: P.Plan, unit: str, rec: dict, paused: bool) -> str:
    pid, did, who = plan.id, rec["dispute"], rec["raised_by"]
    out = [f"# {plan.title} {unit}: the unit text and the design differ "
           f"(dispute {did})", "",
           f"{who} stopped work on unit {unit} of the plan \"{plan.title}\" "
           f"(`{pid}`), because following the unit text would give a "
           "different deliverable, interface or behavior from following the "
           "design. The unit is held, and nothing more is landed for it "
           "until this dispute is resolved."]
    if paused:
        out += ["", f"This request goes to the plan's owner, `{rec['owner']}`. "
                "That track is paused or does not exist, so it comes to the "
                "originator instead. It is a message, not a question: nobody "
                "with the design's context has written one."]
    out += ["", "## The unit text says", "", _quote(rec["unit_says"]), "",
            "## The design says", "", _quote(rec["design_says"])]
    if rec.get("source"):
        out += ["", f"Where: {rec['source']}"]
    out += ["", "## How the result would differ", "", rec["would_differ"]]
    if rec.get("partial"):
        out += ["", "## Work already done and not landed", "",
                str(rec.get("note") or "")]
    if rec.get("originator_owned"):
        out += ["", "## The track's hint: this may be the originator's to "
                "decide", "", str(rec["originator_owned"])]
    out += ["", "## The design, as sent and now", ""]
    if rec.get("pin") and rec.get("pin_path"):
        url = G.pinned_url(dashboard_url(), {"design_commit": rec["pin"],
                                    "design_path": rec["pin_path"]})
        out.append(f"- As the unit was sent: [design at commit "
                   f"{rec['pin'][:7]}]({url})")
    now = (f"commit {rec['current_pin'][:7]}" if rec.get("current_pin")
           else "it has changes that are not committed")
    out.append(f"- Now: [{plan.title}]({dashboard_url()}/scry/{pid}) ({now})")
    r = f"reflect plan resolve {pid} {unit} --as"
    may = (f"{who} owns the plan and raised the dispute on its own unit, so "
           "it may resolve it." if who == rec["owner"]
           else f"{who} raised the dispute and cannot resolve it.")
    out += ["", "## Four ways to resolve it", "",
            f"Run one of these. {may}", "",
            "1. You edited the unit's section. Commit the design, run "
            f"`reflect plan dispatch {pid}`, then:", "",
            f"       {r} unit-revised", "",
            "2. You edited the design or a reference, and the unit text "
            "stands. Commit, dispatch, then:", "",
            f"       {r} design-revised --note \"<what changed>\"", "",
            "3. The unit text is right, and the design passage is out of "
            "date or is not a contradiction:", "",
            f"       {r} unit-stands --note \"<why>\"", "",
            "4. It is the originator's to decide (design 5.6.4). Mint the "
            "question, record it, and resolve after the answer:", "",
            f"       reflect plan escalate {pid} {unit} --question N",
            f"       {r} originator-answered --question N --effect "
            "unit-revised|design-revised|unit-stands", "",
            f"A dispute with no reply and no escalation "
            f"{L.DISPUTE_STALL_MINUTES} minutes after it was raised is "
            "reported to the originator."]
    return "\n".join(out) + "\n"


def _send_request(td: Path, plan: P.Plan, unit: str, rec: dict, to: str,
                  paused: bool) -> str:
    """Send the one request of a dispute; returns its message id."""
    from agent.cli.ops.track import send_to_track
    did = rec["dispute"]
    res = send_to_track(
        to, _request_body(plan, unit, rec, paused), tracks_dir=td,
        sender=rec["raised_by"], kind="request",
        subject=f"{plan.title} {unit}: dispute {did}, the unit text and the "
                "design differ"[:120],
        summary=(f"{rec['raised_by']} stopped unit {unit} of {plan.title}: "
                 f"{rec['would_differ']}")[:480],
        extra_frontmatter={REQUEST_KEY: f"{plan.id}#{did}"})
    if not res.get("ok"):
        raise RuntimeError("; ".join(
            f"{v['code']}: {v['message']}"
            for v in (res.get("violations") or [])) or str(res.get("message")))
    mid = res.get("msg_id") or res.get("id")
    if not mid and res.get("inbox_path"):
        ids = _ID_RE.findall(Path(res["inbox_path"]).read_text(
            encoding="utf-8", errors="replace")[:6000])
        mid = ids[0] if ids else None
    return str(mid or "")


def finish(plan: P.Plan, unit: str, path, root=None) -> dict:
    """Steps 2 and 3 of `plan dispute` for a followup that step 1 holds:
    send the owner the request unless one was sent, then append
    ``disputed``. `plan dispute` and the sweep both call this, so the two
    cannot differ."""
    root = R._root(root)
    did = str(R.followup_meta(path)["own"].get("dispute") or "")
    rec = read_dispute(path, did) if did else None
    if rec is None:
        return _no("no_dispute_section", f"{path} has no `## Dispute {did}` "
                   "section to finish from")
    if any(e.get("event") == "disputed" and e.get("unit") == unit
           and e.get("dispute") == did for e in L.read_events(plan.id, root)):
        return {"ok": True, "wrote": False, "dispute": did}
    owner, to, paused = route(plan, root)
    key = f"{plan.id}#{did}"
    try:
        msg_id = _find_request(R._td(root), to, key) or _send_request(
            R._td(root), plan, unit, rec, to, paused)
    except RuntimeError as exc:
        return _no("send_failed", f"the request for dispute {did} was not "
                   f"sent ({exc}); the unit stays held and the sweep retries",
                   dispute=did)
    L.append_event(plan.id, {
        "event": "disputed", "unit": unit, "dispute": did,
        "unit_says": rec.get("unit_says"), "design_says": rec.get("design_says"),
        "would_differ": rec.get("would_differ"), "source": rec.get("source"),
        "pin": rec.get("pin"), "current_pin": rec.get("current_pin"),
        "partial": bool(rec.get("partial")), "note": rec.get("note"),
        "originator_owned": rec.get("originator_owned"), "owner": owner,
        "sent_to": to, "raised_by": rec.get("raised_by"), "msg_id": msg_id},
        root=root)
    return {"ok": True, "wrote": True, "dispute": did, "owner": owner,
            "sent_to": to, "msg_id": msg_id, "followup": str(path)}


# ── reflect plan dispute ────────────────────────────────────────────────
def _check_texts(texts: dict, partial: bool, note) -> dict | None:
    for k in ("unit_says", "design_says"):
        if not (texts[k] or "").strip():
            return _no("text_required", f"--{k.replace('_', '-')} is "
                       "required: quote the passage")
    if not (texts["would_differ"] or "").strip():
        return _no("would_differ_required", "--would-differ is required: one "
                   "sentence on how the deliverable, interface or behavior "
                   "differs under each reading. If you cannot write it, you "
                   "have found a difference in wording, not a disagreement: "
                   "use the detail, say so in your report and carry on")
    for k, limit in LIMITS.items():
        if len(texts[k].strip()) > limit:
            return _no("text_too_long", f"--{k.replace('_', '-')} is "
                       f"{len(texts[k].strip())} characters; at most {limit}")
    if partial and not (note or "").strip():
        return _no("partial_needs_note", "--partial needs --note: the branch "
                   "or worktree, what is done and what is not landed")
    return None


def _latest_pin(plan: P.Plan, unit: str, events: list[dict]) -> dict:
    """The event whose pin a dispute cites (design 5.6.3): the latest
    with a ``design_commit`` among the ``sent`` event of the unit's current
    message and the ``addendum`` events recorded after it; ``{}`` when
    none has one."""
    cur = L.current_message(plan, unit, events=events)
    if cur is None:
        return {}
    at = next(i for i, e in enumerate(events) if e is cur)
    later = [e for e in events[at + 1:]
             if e.get("event") == "addendum" and e.get("unit") == unit]
    return next((e for e in reversed([cur, *later])
                 if e.get("design_commit")), {})


def dispute(plan_id: str, unit: str, *, unit_says: str | None,
            design_says: str | None, would_differ: str | None,
            source: str | None = None, partial: bool = False,
            note: str | None = None, originator_owned: str | None = None,
            root=None, track: str | None = None) -> dict:
    """``reflect plan dispute``: hold the caller's unit on a disagreement
    and send the plan's owner both passages (design 5.6.3)."""
    root = R._root(root)
    texts = {"unit_says": unit_says, "design_says": design_says,
             "would_differ": would_differ}
    bad = _check_texts(texts, partial, note)
    if bad:
        return bad
    opened = R._open(plan_id, unit, root)
    if isinstance(opened, dict):
        return opened
    plan, u, events = opened
    if u.dropped or u.is_gate:
        return _no("no_open_followup", f"{unit} is "
                   + ("dropped" if u.dropped else "a gate")
                   + " and has no followup to hold")
    fs = R.unit_followups(plan.id, unit, u.track, root)
    open_ = L._open_dispute(events, unit)
    cut = _cut_off(fs)
    if open_ or cut:
        did = (open_ or {}).get("dispute") or cut["own"]["dispute"]
        return _no("dispute_open", f"{unit} already has the open dispute "
                   f"{did}; a unit has one dispute at a time. Add detail by "
                   f"posting on the live board of the plan's owner "
                   f"({plan.owner or 'architect'})", dispute=did)
    caller = _caller(track)
    active = [f for f in _own(fs) if f["state"] == "active"]
    if caller != u.track or not active:
        return _no("no_open_followup", f"{caller or 'the caller'} holds no "
                   f"open followup for unit {unit} of {plan.id}; only the "
                   f"track working the unit ({u.track}) can dispute it, and "
                   "only while its followup is open")
    mine = [f for f in active if f["instance"] == _instance()]
    f = (mine or active)[0]
    owner, to, _paused = route(plan, root)
    pinned = _latest_pin(plan, unit, events)
    try:
        current = G.find_pin(root, plan.path)["design_commit"]
    except G.PinError:
        current = None
    n = sum(1 for e in events if e.get("event") == "disputed"
            and e.get("unit") == unit) + 1
    rec = {"dispute": f"{unit}.{n}", "raised_at": R.now_stamp(),
           "raised_by": caller, "owner": owner,
           "unit_says": unit_says.strip(), "design_says": design_says.strip(),
           "would_differ": would_differ.strip(),
           "source": (source or "").strip() or None, "partial": bool(partial),
           "note": (note or "").strip() or None,
           "originator_owned": (originator_owned or "").strip() or None,
           "pin": pinned.get("design_commit"),
           "pin_path": pinned.get("design_path"), "current_pin": current}
    try:
        held = _hold(f, rec, plan, unit, to, root)                 # step 1
    except (OSError, RuntimeError) as exc:
        return _no("hold_failed", f"the followup could not be held: {exc}")
    res = finish(plan, unit, held, root)                      # steps 2 and 3
    if not res.get("ok"):
        return res
    return {**res, "unit": unit, "plan": plan.id}


def sweep_unfinished(plan: P.Plan, root=None) -> list[str]:
    """The sweep's half of a dispute (5.4 step 6): finish steps 2 and 3
    for each followup that step 1 marked and the ledger does not know.
    Returns the ``<plan>#<dispute>`` of each dispute it recorded. A
    followup held by hand has no ``held_reason`` and is left alone."""
    root = R._root(root)
    done: list[str] = []
    events = L.read_events(plan.id, root)
    for u in plan.units:
        if u.dropped or u.is_gate:
            continue
        f = _cut_off([x for x in R.unit_followups(plan.id, u.id, u.track, root)
                      if x["state"] != "queued"])
        if f is None:
            continue
        did = str(f["own"]["dispute"])
        if any(e.get("event") == "disputed" and e.get("unit") == u.id
               and e.get("dispute") == did for e in events):
            continue
        path = Path(f["path"])
        if f["state"] == "active":                 # cut off before the move
            rec = read_dispute(path, did)
            if rec is None:
                continue
            path = _block(f, rec, plan, u.id, route(plan, root)[1], root)
        res = finish(plan, u.id, path, root)
        if res.get("ok") and res.get("wrote"):
            done.append(f"{plan.id}#{did}")
    return done


# ── reflect plan escalate ───────────────────────────────────────────────
def _held(plan: P.Plan, unit: str, root: Path) -> list[dict]:
    """The unit's own followups that a dispute writes to: the held one,
    and an active one if somebody unblocked it by hand meanwhile."""
    u = plan.unit(unit)
    return [f for f in _own(R.unit_followups(plan.id, unit, u.track, root))
            if f["state"] in ("held", "active")]


def _raiser(d: dict) -> str:
    return str(d.get("raised_by") or d.get("by") or "")


def _barred(plan: P.Plan, actor: str, d: dict) -> bool:
    """Whether ``actor`` may not settle dispute ``d``: it raised it and is
    not the plan's owner (design 5.6.6, "The owner's own unit")."""
    return actor == _raiser(d) and actor != _owner(plan)


def escalate(plan_id: str, unit: str, question: int, root=None) -> dict:
    """``reflect plan escalate``: the owner records the question it put to
    the originator. Stops the 60-minute alarm for this dispute."""
    root = R._root(root)
    opened = R._open(plan_id, unit, root)
    if isinstance(opened, dict):
        return opened
    plan, _u, events = opened
    d = L._open_dispute(events, unit)
    if d is None:
        return _no("no_open_dispute", f"{unit} of {plan.id} has no open "
                   "dispute to escalate")
    did = str(d.get("dispute"))
    if _barred(plan, L._actor(), d):
        return _no("self_escalate", f"{_raiser(d)} raised dispute {did}; "
                   "the plan's owner escalates it, never the track that "
                   "raised it (design 5.6.4)")
    states = P.load_question_states(root)
    if states is None or int(question) not in states:
        return _no("unknown_question", f"question {question} is not in the "
                   "question registry; mint it with `reflect question mint`")
    L.append_event(plan.id, {"event": "dispute_escalated", "unit": unit,
                             "dispute": did, "question": int(question)},
                   root=root)
    line = (f"Escalated {R.now_stamp()} by {L._actor()}: waiting on the "
            f"originator, question {int(question)}.")
    for f in _held(plan, unit, root):
        p = Path(f["path"])
        p.write_text(_add_to_section(p.read_text(encoding="utf-8",
                                                 errors="replace"), did, line),
                     encoding="utf-8")
    return {"ok": True, "plan": plan.id, "unit": unit, "dispute": did,
            "question": int(question)}


# ── reflect plan resolve ────────────────────────────────────────────────
def _hash_when_disputed(events: list[dict], unit: str, d: dict) -> str | None:
    last = None
    for e in events:
        if e is d:
            break
        if e.get("unit") == unit and e.get("event") in ("sent", "addendum") \
                and e.get("unit_hash"):
            last = e["unit_hash"]
    return last


def _resolved_section(d: dict, way: str, actor: str, note, question,
                      effect) -> str:
    how = f"`{way}`"
    if question:
        how += f" (question {question}, effect `{effect}`)"
    out = [f"## Dispute resolved {d.get('dispute')}", "",
           f"Resolved {R.now_stamp()} by {actor} as {how}."]
    if note:
        out += ["", f"Note: {note}"]
    out += ["", "The unit text said:", "", _quote(d.get("unit_says") or ""),
            "", "The design said:", "", _quote(d.get("design_says") or "")]
    return "\n".join(out) + "\n"


def resolve(plan_id: str, unit: str, way: str, *, note: str | None = None,
            question: int | None = None, effect: str | None = None,
            ref_changed: bool = False, root=None, sender: str | None = None,
            dry_run: bool = False) -> dict:
    """``reflect plan resolve``: close the unit's open dispute one of four
    ways and release the unit (design 5.6.6). An addendum is sent before
    anything is written, so a refused send records nothing."""
    from agent.cli.ops import followup as fu
    from agent.lib import plan_dispatch as D
    root = R._root(root)
    note = (note or "").strip() or None
    if way not in WAYS:
        return _no("unknown_way", f"--as {way!r} is not one of "
                   + ", ".join(WAYS))
    opened = R._open(plan_id, unit, root)
    if isinstance(opened, dict):
        return opened
    plan, _u, events = opened
    d = L._open_dispute(events, unit)
    if d is None:
        return _no("no_open_dispute", f"{unit} of {plan.id} has no open "
                   "dispute")
    did, actor = str(d.get("dispute")), L._actor()
    if _barred(plan, actor, d):
        return _no("self_resolve", f"{actor} raised dispute {did} and cannot "
                   "resolve it; the plan's owner or the originator does")
    act = way
    if way == "originator-answered":
        if question is None:
            return _no("question_required", "--as originator-answered needs "
                       "--question N, the question the originator answered")
        if effect not in EFFECTS:
            return _no("effect_required", "--as originator-answered needs "
                       "--effect, one of " + ", ".join(EFFECTS))
        state = (P.load_question_states(root) or {}).get(int(question))
        if state != "answered":
            return _no("question_not_answered", f"question {question} is "
                       f"{state or 'not in the registry'}, not answered")
        act = effect
    if act == "unit-stands" and not note:
        return _no("note_required", "unit-stands needs --note: why the unit "
                   "text is right")
    warnings: list[str] = []
    text = subject = None
    if act in ("unit-revised", "design-revised"):
        try:
            pin = G.find_pin(root, plan.path)
        except G.PinError as exc:
            return _no("design_not_committed", f"{exc}. Commit the design, "
                       f"run `reflect plan dispatch {plan.id}`, then run "
                       "this again; nothing was written")
        body = P.section_text(plan, unit)
    if act == "unit-revised":
        was = _hash_when_disputed(events, unit, d)
        if was in (S.unit_hash(plan, unit), S._section_only_hash(plan, unit)):
            return _no("unit_unchanged", f"the text of {unit} is the text "
                       f"that was disputed (unit_hash {was}); edit the "
                       "unit's section, or resolve another way")
        subject = f"dispute {did} resolved, unit text revised"
        text = (f"Dispute {did} is resolved: the unit's text was revised. "
                "The text below is the unit's text now and replaces the text "
                "you were sent." + (f" Note from {actor}: {note}" if note
                                    else "") + f"\n\n{body}")
    elif act == "design-revised":
        if pin["design_commit"] == (d.get("current_pin") or d.get("pin")) \
                and not ref_changed:
            warnings.append("the design is at the commit it had when the "
                            "dispute was raised; pass --ref-changed if a "
                            "reference changed instead")
        subject = f"dispute {did} resolved, design revised"
        text = (f"Dispute {did} is resolved: the design was revised and the "
                "unit's text stands as it is. The design link in the block "
                "below is pinned to the revised commit."
                + (f" What changed: {note}" if note else "")
                + f"\n\nThe unit's text, unchanged:\n\n{body}")
    if dry_run:
        return {"ok": True, "dry_run": True, "plan": plan.id, "unit": unit,
                "dispute": did, "as": way, "would_send_addendum": bool(text),
                "released": False, "reasons": [], "warnings": warnings}
    addendum_id = None
    if text:
        sent = D.addendum(plan.id, unit, text, subject=subject, root=root,
                          sender=sender or actor)
        if not sent.get("ok"):
            msg, code = str(sent.get("message")), sent.get("code")
            if "design_not_pinned" in msg:
                code = "design_not_pinned"
                msg += (f". Run `reflect plan dispatch {plan.id}` first, "
                        "then this command again")
            return _no(code or "addendum_refused",
                       f"{msg}; nothing was written and {unit} stays held")
        addendum_id = sent.get("msg_id")
    under = lambda s: s.replace("-", "_") if s else None      # noqa: E731
    L.append_event(plan.id, {
        "event": "dispute_resolved", "unit": unit, "dispute": did,
        "as": under(way), "question": int(question) if question else None,
        "effect": under(effect) if way == "originator-answered" else None,
        "note": note}, root=root)
    section = _resolved_section(d, way, actor, note, question, effect)
    for f in _held(plan, unit, root):
        p = Path(f["path"])
        t = p.read_text(encoding="utf-8", errors="replace")
        t, _ = fu._drop_frontmatter_keys(t, fu.PLAN_HOLD_FIELDS)
        t, _n = fu._tick_human_items(t, None, f"dispute {did} resolved "
                                     f"{R.now_stamp()}")
        p.write_text(t.rstrip("\n") + "\n\n" + section, encoding="utf-8")
    rel = R.release_ready(plan, unit, root,
                          reason=f"dispute {did} resolved ({way})")
    return {"ok": True, "plan": plan.id, "unit": unit, "dispute": did,
            "as": way, "addendum": addendum_id, "released": rel["released"],
            "reasons": rel["reasons"], "paths": rel["paths"],
            "warnings": warnings}
