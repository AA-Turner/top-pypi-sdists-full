# @scry.entry
# id: code.plan-send-time-check~22a50edd
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:plan", "plan", "topic:send-time-check", "send-time-check", "topic:dependent-directives", "dependent-directives", "scope:substrate", "kind:code", "code"]
# summary: >
#   The send-time check for a directive that declares `plan:` and `unit:`
#   in its frontmatter: hard errors (plan_unit_pair, plan_invalid,
#   unit_unknown, unit_not_sendable, wrong_track, plan_not_accepted,
#   unit_already_sent, neighbor_unsent, position_missing,
#   design_not_pinned), warnings (undeclared_unit, promised_later,
#   stale_text, ref_unresolved, ref_superseded, question_withdrawn), and
#   the code-written Plan position block: the pinned design link, the
#   fixed sentence on a unit/design disagreement, every blocker and
#   waiter. Also: plan send check, neighbor_unsent, Plan position block,
#   closure rule, Entry 0028 enforcement, directive declares plan and
#   unit, design_commit, unit_hash, fixed sentence 5.6, References block.
# rationale: >
#   Rules keyed on a declared plan cannot misfire, so they are errors;
#   ids guessed from free text only warn (plan design section 7).
# applies: sending a directive that belongs to a plan, changing a plan send rule
# seeded_questions:
#   - "Why was my directive refused with neighbor_unsent?"
#   - "What is the Plan position block?"
# @scry.entry.end
"""Send-time check for plan directives (plan design section 5.3, 5.5, 7)."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from agent.lib.dashboard_url import dashboard_url
from agent.lib import plan as P
from agent.lib import plan_git as G
from agent.lib import plan_ledger as L
from agent.lib import plan_refs as R

POSITION_HEAD = "## Plan position (written by reflect plan, do not edit)"
PROMISE_RE = re.compile(
    r"(will be sent later|send (?:the )?(?:rest|others|remaining|next)"
    r"(?: units?)? later|one at a time|one by one|as each lands|"
    r"after each (?:one )?lands|i(?:'ll| will) send (?:the )?(?:rest|next|"
    r"later))", re.I)
DESIGN_ID_RE = re.compile(r"\b[a-z][a-z0-9-]*\.[a-z0-9][a-z0-9-]*~[0-9a-f]{8}\b")
REFS_HEAD = R.REFS_HEAD
SEND_WARNINGS = ("ref_unresolved", "ref_superseded", "question_withdrawn")

# The fixed sentence of design 5.6.1. It is code, not unit text, so no
# author can leave it out or reword it; `position_missing` looks for its
# opening. The command it names is `reflect plan dispute`
# (agent/lib/plan_dispute.py), written with the directive's own plan and
# unit so the track can run it as printed.
FIXED_OPENING = ("The unit text above is what you deliver; the design and "
                 "the references are background.")
_FIXED_STOP = ("If following the unit text would give a different "
               "deliverable, interface or behavior from following the "
               "design or a reference, stop. Do not choose one and carry "
               "on, and land nothing more for this unit.")
_FIXED_RUN = ("Run `reflect plan dispute {plan} {unit} --unit-says "
              "\"<quote>\" --design-says \"<quote>\" --would-differ "
              "\"<one sentence>\"`: it holds this unit and sends the plan's "
              "owner both passages.")
_FIXED_CLOSE = ("A typo, or a detail that only one of them has, is not a "
                "disagreement: use the detail, say so in your report and "
                "carry on.")


def fixed_sentence(plan: P.Plan, unit: str = "<unit>") -> str:
    return " ".join([FIXED_OPENING, _FIXED_STOP,
                     _FIXED_RUN.format(plan=plan.id, unit=unit),
                     _FIXED_CLOSE])


@dataclass
class Check:
    violations: list[dict] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    body: str = ""
    frontmatter: dict = field(default_factory=dict)
    plan: P.Plan | None = None
    unit: str | None = None
    pin: dict | None = None


def _v(code: str, message: str, field_: str | None = None) -> dict:
    return {"code": code, "field": field_, "message": message}


def declared(extra: dict | None) -> bool:
    return bool(extra) and ("plan" in extra or "unit" in extra)


def unit_hash(plan: P.Plan, uid: str) -> str:
    """Hash of everything copied into the unit's directive: its section
    and every ``shared`` section (design 4.1, 5.6.7). Refs are not part
    of it."""
    text = P.section_text(plan, uid) + "\n\x1e\n" + P.shared_text(plan)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _section_only_hash(plan: P.Plan, uid: str) -> str:
    """The hash units were sent with before shared sections counted
    (reflect-mcp 0.10.891 to 0.10.902). A ledger line that holds it is
    not stale while the section is unchanged."""
    return hashlib.sha1(P.section_text(plan, uid).encode("utf-8")
                        ).hexdigest()[:12]


def _recorded_hash(plan_id: str, uid: str, root) -> str | None:
    last = None
    for e in L.events_for(plan_id, uid, root):
        if e.get("event") in ("sent", "addendum") and e.get("unit_hash"):
            last = e["unit_hash"]
    return last


def _link(plan: P.Plan) -> str:
    return f"{dashboard_url()}/scry/{plan.id}"


def closing_text(waiters: list[str], outside: list[str] | None = None
                 ) -> str:
    """What the unit's track does when it finishes. Until unit P5 builds
    `reflect followup close --landed/--failed`, it says what Entry 0028
    asks; P5 replaces this text with the commands. ``outside`` names
    waiting units of other plans."""
    if outside:
        waiters = list(waiters) + list(outside)
    if waiters:
        return ("When you finish, close this followup and unblock the "
                f"followup of each waiting unit ({', '.join(waiters)}) "
                "whose other blockers have landed. If you cannot deliver "
                "this unit, say so in your report to the originator and "
                "name the units still waiting.")
    return ("When you finish, close this followup. If you cannot deliver "
            "this unit, say so in your report to the originator.")


def _outside_blocker_lines(plan: P.Plan, uid: str, root) -> list[str]:
    """One line per blocker that is a unit of another plan (design 5.3)."""
    out = []
    res = P.make_resolver(root) if root is not None else None
    for doc, ouid in P.outside_blockers(plan, uid):
        try:
            other = res(doc) if res else None
        except P.PlanLookupError:
            other = None
        if other is None or other.unit(ouid) is None:
            out.append(f"- {ouid} of plan {doc} (a plan that could not be "
                       "read).")
            continue
        ou = other.unit(ouid)
        rec = L.export_records(L.read_events(other.id, root)).get(ouid)
        delivers = rec["delivers"] if rec else ou.delivers_text()
        state = ("accepted" if L.is_accepted(other.id, root)
                 else "a draft, not yet accepted")
        out.append(f'- {ouid} of plan "{other.title}" '
                   f"({_link(other)}), a unit of another plan: delivers "
                   f"{delivers}. That plan is {state}.")
    return out


def _outside_waiters(plan: P.Plan, uid: str, root) -> list[tuple]:
    """``(other plan, [its units])`` for each plan whose units name this
    unit. Only an exported unit can be named from outside."""
    u = plan.unit(uid)
    if root is None or u is None or not u.exported:
        return []
    return P.dependents(plan.id, uid, root)


def outside_hashes(plan: P.Plan, uid: str, root) -> dict[str, str]:
    """``{"design.x~hash#R4": hash of that unit's delivers text}``, kept
    in the ``sent`` event so a later change of the text is found. The text
    is the one in the other plan's export record (design 12.1)."""
    out: dict[str, str] = {}
    res = P.make_resolver(root)
    for doc, ouid in P.outside_blockers(plan, uid):
        try:
            other = res(doc)
        except P.PlanLookupError:
            continue
        ou = other.unit(ouid)
        rec = L.export_records(L.read_events(other.id, root)).get(ouid)
        if rec is not None:
            out[f"{doc}#{ouid}"] = rec["delivers_hash"]
        elif ou is not None:
            out[f"{doc}#{ouid}"] = L.delivers_hash(ou.delivers_text())
    return out


def _opening(plan: P.Plan, uid: str, pin: dict | None) -> str:
    """Which unit this is, the design as it was sent from (the pin) and
    the current design, then the fixed sentence of 5.6."""
    if not pin:
        return (f'This is unit {uid} of "{plan.title}" (design: '
                f"{_link(plan)}). {fixed_sentence(plan, uid)}")
    short = str(pin["design_commit"])[:7]
    return (f'This is unit {uid} of "{plan.title}", sent from the design '
            f"as it was in commit {short} ([the design at {short}]"
            f"({G.pinned_url(dashboard_url(), pin)}); [the current design]"
            f"({_link(plan)})). {fixed_sentence(plan, uid)}")


def build_position(plan: P.Plan, uid: str, root=None,
                   pin: dict | None = None) -> str:
    """The code-written block naming every blocker and waiter of a unit,
    those in other plans too when ``root`` is given. ``pin`` is the
    commit and path the unit is sent from (design 4.1)."""
    u = plan.unit(uid)
    out = [POSITION_HEAD, "", _opening(plan, uid, pin), ""]
    bl = P.blockers(plan, uid)
    qs = list(u.blocked_by_question)
    outs = _outside_blocker_lines(plan, uid, root)
    if bl or qs or outs:
        out.append("Blocked by:")
        for b in bl:
            bu = plan.unit(b)
            who = f" ({bu.track})" if bu.track else " (a gate)"
            out.append(f"- {b}{who}: delivers {bu.delivers_text()}.")
        out.extend(outs)
        for q in qs:
            out.append(f"- the originator's answer to question {q}.")
        out += ["", "Check whether each blocker is built. If any has not "
                "landed, mark this unit blocked and start no part of it; "
                "the track that lands the blocker unblocks you.", ""]
    else:
        out += ["Blocked by: nothing. Start now.", ""]
    la = [x for x in u.lands_after if plan.unit(x) and not
          plan.unit(x).dropped]
    if la:
        out += ["Lands after: " + ", ".join(la) + " (a land order, not a "
                "block).", ""]
    ws = P.waiters(plan, uid)
    ows = _outside_waiters(plan, uid, root)
    if ws or ows:
        out.append("Waiting on this unit:")
        for w in ws:
            wu = plan.unit(w)
            who = f" ({wu.track})" if wu.track else " (a gate)"
            out.append(f"- {w}{who}: {wu.title.rstrip('.')}.")
        for other, ids in ows:
            for wid in ids:
                wu = other.unit(wid)
                who = f" ({wu.track})" if wu.track else " (a gate)"
                out.append(f'- {wid} of plan "{other.title}"{who}: '
                           f"{wu.title.rstrip('.')}. (A unit of another "
                           "plan that names this one.)")
        out.append("")
    else:
        out += ["Waiting on this unit: nothing.", ""]
    out += [closing_text(ws, [f'{wid} of plan "{o.title}"'
                              for o, ids in ows for wid in ids]), ""]
    return "\n".join(out)


def _strip_position(body: str) -> str:
    """The body without the code-written blocks (References, position)."""
    cuts = [i for i in (body.find(REFS_HEAD), body.find(POSITION_HEAD))
            if i >= 0]
    return body[:min(cuts)].rstrip("\n") + "\n" if cuts else body


def _unit_warnings(warns, plan: P.Plan, uid: str) -> list[dict]:
    """The ref and question warnings of `plan check` that concern this
    unit's directive: the header's and the unit's refs, the shared
    sections and the unit's section (design 7.2)."""
    mine = ("ref header ", "the shared sections ", f"ref {uid} ",
            f"{uid}'s section ", f"{uid} ref ")
    hdr = tuple(f"ref {r} " for r in plan.refs)
    return [_v(w.code, w.message, "body") for w in warns
            if w.code in SEND_WARNINGS
            and w.message.startswith(mine + hdr)]


def _root_of(td: Path) -> Path:
    return Path(td).parents[2]


def check_send(td: Path, to: str, extra: dict, body: str,
               batch: Iterable[str] | None = None,
               assume_accepted: bool = False,
               pin: dict | None = None) -> Check:
    """Run the hard errors and warnings of design 7 on a declared message.
    ``batch`` is the set of unit ids sent in the same dispatch. ``pin`` is
    the pin `plan accept` or `plan dispatch` found and is about to write;
    without it the pin is read from the ledger."""
    root = _root_of(td)
    res = Check(body=body)
    pid, uid = extra.get("plan"), extra.get("unit")
    if not pid or not uid:
        res.violations.append(_v(
            "plan_unit_pair", "a plan directive declares both plan: and "
            "unit:; one is missing", "plan" if not pid else "unit"))
        return res
    path = P.resolve_design(str(pid), root)
    if path is None:
        res.violations.append(_v("plan_invalid", f"no document with the "
                                 f"marker id {pid} was found", "plan"))
        return res
    try:
        plan = P.parse_plan(path)
    except P.PlanParseError as exc:
        res.violations.append(_v("plan_invalid", f"{pid}: {exc}", "plan"))
        return res
    errs, plan_warns = P.check_plan_full(
        plan, tracks=P.load_tracks(root), questions=P.load_questions(root),
        resolver=P.make_resolver(root), root=root,
        question_states=P.load_question_states(root))
    if errs:
        res.violations.append(_v("plan_invalid", f"{pid} fails reflect plan "
                                 "check: " + "; ".join(map(str, errs)),
                                 "plan"))
        return res
    res.plan, res.unit = plan, str(uid)
    u = plan.unit(str(uid))
    if u is None:
        res.violations.append(_v("unit_unknown", f"{uid} is not a unit of "
                                 f"{pid}", "unit"))
        return res
    if u.dropped or u.is_gate:
        res.violations.append(_v(
            "unit_not_sendable", f"{uid} is "
            + ("dropped" if u.dropped else "a gate")
            + " and has no directive", "unit"))
        return res
    if to != u.track:
        res.violations.append(_v("wrong_track", f"{uid} belongs to track "
                                 f"{u.track}, not {to}", "to"))
    if not assume_accepted and not L.is_accepted(plan.id, root):
        res.violations.append(_v(
            "plan_not_accepted", f"{pid} has no accepted event; "
            "`reflect plan accept` records the originator's go-ahead and "
            "sends the whole plan", "plan"))
    sent = L.sent_units(plan.id, root)
    reopened = _reopened(plan.id, str(uid), root)
    if str(uid) in sent and not reopened and not extra.get("addendum"):
        res.violations.append(_v(
            "unit_already_sent", f"{uid} already has a sent record; an "
            "addendum is the only further send, until the unit fails "
            "(then `reflect plan retry` sends it again)", "unit"))
    here = set(batch or []) | {str(uid)}
    missing = [n for n in P.neighbors(plan, str(uid))
               if n not in sent and n not in here]
    if missing:
        res.violations.append(_v(
            "neighbor_unsent",
            f"{uid} names units with no directive: {', '.join(missing)}. A "
            "plan is sent whole; run `reflect plan dispatch "
            f"{plan.id}` instead of sending {uid} alone", "unit"))
    pin = pin or L.plan_pin(plan, root)
    if not pin:
        res.violations.append(_v(
            "design_not_pinned", f"{pid} has no design_commit on its latest "
            "accepted or revised event, so a directive cannot say which "
            "version of the design it was sent from; commit the design and "
            f"run `reflect plan dispatch {plan.id}`", "plan"))
    elif not G.pin_matches(root, pin):
        res.violations.append(_v(
            "design_not_pinned", f"the design file of {pid} differs from "
            f"its copy in commit {str(pin['design_commit'])[:7]}, the "
            "version the plan was accepted or last revised at; commit the "
            f"design and run `reflect plan dispatch {plan.id}`", "plan"))
        pin = None
    pos = build_position(plan, str(uid), root, pin=pin)
    if pin and (f"?rev={pin['design_commit']}" not in pos
                or G.pinned_url(dashboard_url(), pin) not in pos):
        res.violations.append(_v(
            "position_missing", "the Plan position block has no pinned "
            "design link (a link with ?rev= and the plan's design_commit)",
            "body"))
    if FIXED_OPENING not in pos:
        res.violations.append(_v(
            "position_missing", "the Plan position block lacks the fixed "
            "sentence of design 5.6 on a unit/design disagreement", "body"))
    for n in (P.blockers(plan, str(uid)) + P.waiters(plan, str(uid))
              + [q for _, q in P.outside_blockers(plan, str(uid))]
              + [w for _, ids in _outside_waiters(plan, str(uid), root)
                 for w in ids]):
        if not re.search(r"\b" + re.escape(n) + r"\b", pos):
            res.violations.append(_v("position_missing", f"the Plan "
                                     f"position block does not name {n}",
                                     "body"))
    if res.violations:
        return res
    cur = unit_hash(plan, str(uid))
    given = extra.get("unit_hash")
    recorded = _recorded_hash(plan.id, str(uid), root)
    known = {cur, _section_only_hash(plan, str(uid))}
    if given and given != cur:
        res.warnings.append(_v("stale_text", f"the text of {uid} changed "
                               "since this message was built", "unit_hash"))
    elif recorded and recorded not in known:
        res.warnings.append(_v(
            "stale_text", f"the section of {uid}, or a shared section "
            "copied into its directive, changed since the unit was sent",
            "unit_hash"))
    res.warnings.extend(_unit_warnings(plan_warns, plan, str(uid)))
    if PROMISE_RE.search(body):
        res.warnings.append(_v("promised_later", "the body says units will "
                               "be sent later; a plan is sent whole by "
                               "`reflect plan dispatch`", "body"))
    res.frontmatter = {
        "plan": plan.id, "unit": u.id, "unit_hash": given or cur,
        "blocked_by": P.blockers(plan, u.id),
        "unblocks": P.waiters(plan, u.id),
        "lands_after": list(u.lands_after),
        "design_commit": pin["design_commit"],
    }
    if not extra.get("addendum"):
        # A send after a failure is a retry (design 12): the message and
        # its `sent` event name the unit's earlier message. `plan retry`
        # passes the id; a declared send made by hand gets it here, so it
        # is not read as the second copy of a double send.
        retry_of = extra.get("retry_of") or (
            _retry_target(plan.id, str(uid), root) if reopened else None)
        if retry_of:
            res.frontmatter["retry_of"] = str(retry_of)
    elif extra.get("revision"):
        # The addendum `plan revise-export` sends: its ledger line names the
        # revision, so a second run does not send it again.
        res.frontmatter["revision"] = str(extra["revision"])
    res.pin = dict(pin)
    refs = R.build_references(plan, u.id, root, dashboard_url())
    res.body = (_strip_position(body).rstrip("\n") + "\n\n"
                + (refs + "\n" if refs else "") + pos)
    return res


def _reopened(plan_id: str, uid: str, root) -> bool:
    """A retry may send a unit again after its last event was ``failed``."""
    last = [e["event"] for e in L.events_for(plan_id, uid, root)
            if e["event"] in ("sent", "failed", "landed")]
    return bool(last) and last[-1] == "failed"


def _retry_target(plan_id: str, uid: str, root) -> str | None:
    """The id of the message a send made now would be a retry of: the
    unit's current message."""
    cur = L.current_message(plan_id, uid, root)
    return (cur or {}).get("msg_id") or None


def undeclared_warning(td: Path, body: str) -> dict | None:
    """A message with no declaration that links a plan's design id and
    names one of its unit ids (design 7.2). A warning only."""
    root = _root_of(td)
    for did in list(dict.fromkeys(DESIGN_ID_RE.findall(body)))[:5]:
        if not L.ledger_path(did, root).is_file():
            continue
        path = P.resolve_design(did, root)
        if path is None:
            continue
        try:
            plan = P.parse_plan(path)
        except P.PlanParseError:
            continue
        named = [u.id for u in plan.units
                 if re.search(r"\b" + re.escape(u.id) + r"\b", body)]
        if named:
            return _v("undeclared_unit", f"the message links plan {did} and "
                      f"names {', '.join(named)} but declares no plan: and "
                      "unit:; a plan's units are sent by `reflect plan "
                      "dispatch`", "body")
    return None


def record_sent(td: Path, plan: P.Plan, unit: str, msg_id: str, track: str,
                frontmatter: dict, addendum: bool = False,
                pin: dict | None = None) -> None:
    """Append ``sent`` (or ``addendum``) with the edges the message carried,
    so a later revision can tell which edges changed, and with the pin the
    unit was built from, so the unit keeps its commit after a revision.
    A ``sent`` written while the unit's last event of sent, landed and
    failed is ``failed`` is a retry and holds ``retry_of``: the caller's,
    or else the id of the unit's current message."""
    pin = pin or {}
    retry_of = None
    if not addendum:
        retry_of = frontmatter.get("retry_of") or (
            _retry_target(plan.id, unit, _root_of(td))
            if _reopened(plan.id, unit, _root_of(td)) else None)
    event = {
        "event": "addendum" if addendum else "sent", "unit": unit,
        "msg_id": msg_id, "track": track,
        "unit_hash": frontmatter.get("unit_hash"),
        "design_commit": pin.get("design_commit")
        or frontmatter.get("design_commit"),
        "design_path": pin.get("design_path"),
        "blocked_by": frontmatter.get("blocked_by", []),
        "unblocks": frontmatter.get("unblocks", []),
        "outside": outside_hashes(plan, unit, _root_of(td))}
    if retry_of:
        event["retry_of"] = retry_of
    if addendum and frontmatter.get("revision"):
        event["revision"] = frontmatter["revision"]
    L.append_event(plan.id, event, root=_root_of(td))
