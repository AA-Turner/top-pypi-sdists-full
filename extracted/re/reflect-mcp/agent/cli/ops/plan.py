# @scry.entry
# id: code.cli-ops-plan~aa6dc825
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:plan", "plan", "topic:mcp", "mcp", "topic:cli-ops", "cli-ops", "plan-status", "scope:substrate", "kind:code", "code"]
# summary: >
#   The plan operations as functions that return JSON-ready results, for
#   the MCP tool `plan` and for `reflect plan status` and `reflect plan
#   list`: status (the plan_view of a checked plan), list, check, accept,
#   dispatch, land, draw and retry, and dispatch(action, args), the MCP
#   entry.
#   Each calls the function the CLI command calls (plan.check_plan_full,
#   plan_dispatch.accept, dispatch and retry, plan_release.land_unit,
#   plan_draw.draw_lines, plan_view.plan_view, plan_dispute.dispute,
#   escalate and resolve). Also: MCP plan tool, plan action=retry,
#   plan action=status, plan action=list, load_checked, ops plan dispatch,
#   {ok, plan_view}, P7.
# rationale: >
#   The MCP tool and the CLI must not drift apart, so both go through one
#   set of functions (design.plan-format-and-dispatch~ca6b5fd3, unit P7).
# applies: adding an action to the MCP plan tool, changing what plan status returns over MCP
# seeded_questions:
#   - "Where is the MCP plan tool implemented?"
#   - "What does plan action=status return?"
#   - "ops plan dispatch actions"
# @scry.entry.end
"""``plan`` operations that return results instead of printing."""
from __future__ import annotations

import json
from pathlib import Path

from agent.lib import plan as P

ACTIONS = ("status", "list", "check", "accept", "dispatch", "land", "draw",
           "dispute", "escalate", "resolve", "retry", "question", "fail",
           "export", "revise-export", "ack")


def _root(root=None) -> Path:
    if root is not None:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def _safe(x):
    """JSON-ready: paths and issues become their text."""
    return json.loads(json.dumps(x, default=str))


def load_checked(design_id: str, root=None, drawing: bool = False) -> dict:
    """The plan of ``design_id`` after the full check: ``{ok, plan, path,
    errors, warnings}`` with the plan None when it cannot be read or a
    hard error stands. ``warnings`` holds the issues, ``errors`` text.
    ``drawing``: for a page, which a paused owner track does not stop
    (``plan.drawing_errors``)."""
    root = _root(root)
    path = P.resolve_design(design_id, root)
    if path is None:
        return {"ok": False, "plan": None, "path": None, "warnings": [],
                "errors": [f"no document with the marker id {design_id}"]}
    try:
        plan = P.parse_plan(path)
    except P.PlanParseError as exc:
        return {"ok": False, "plan": None, "path": path, "warnings": [],
                "errors": [str(e) for e in exc.errors]}
    errs, warns = P.check_plan_full(
        plan, tracks=P.load_tracks(root), questions=P.load_questions(root),
        resolver=P.make_resolver(root), root=root,
        question_states=P.load_question_states(root))
    if drawing:
        errs = P.drawing_errors(errs)
    return {"ok": not errs, "plan": None if errs else plan, "path": path,
            "errors": [str(e) for e in errs], "warnings": list(warns)}


def _refused(res: dict) -> dict:
    return {"ok": False, "error": "plan_invalid", "errors": res["errors"],
            "warnings": [str(w) for w in res["warnings"]]}


def status(design_id: str, root=None) -> dict:
    """``{ok, plan_view, warnings}``, or ``{ok: false, errors}``."""
    from agent.lib import plan_view as V
    root = _root(root)
    res = load_checked(design_id, root)
    if res["plan"] is None:
        return _refused(res)
    view = V.plan_view(res["plan"], root=root,
                       resolver=P.make_resolver(root))
    return {"ok": True, "plan_view": _safe(view),
            "warnings": [str(w) for w in res["warnings"]]}


def list_plans(root=None) -> dict:
    from agent.lib import plan_view as V
    return {"ok": True, "plans": _safe(V.plan_list(_root(root)))}


def check(design_id: str, root=None) -> dict:
    res = load_checked(design_id, root)
    if res["plan"] is None:
        return _refused(res)
    plan = res["plan"]
    return {"ok": True, "plan": plan.id, "units": len(P.live_units(plan)),
            "rows": len(P.layers(plan)),
            "warnings": [str(w) for w in res["warnings"]]}


def send(design_id: str, accept: bool, root=None, dry_run: bool = False,
         only=None) -> dict:
    """`plan accept` (``accept`` true) or `plan dispatch`."""
    from agent.lib import plan_dispatch as D
    if isinstance(only, str):
        only = [u.strip() for u in only.split(",") if u.strip()]
    fn = D.accept if accept else D.dispatch
    return _safe(fn(design_id, root=_root(root), dry_run=dry_run,
                    only=only or None))


def land(design_id: str, unit: str, root=None, commit: str | None = None
         ) -> dict:
    from agent.lib import plan_release as R
    return _safe(R.land_unit(design_id, unit, _root(root), commit=commit))


def fail(design_id: str, unit: str, reason: str, root=None) -> dict:
    """`plan fail`: record a lost unit as failed, so `retry` can send it
    again. Sends nothing and releases nothing."""
    from agent.lib import plan_release as R
    return _safe(R.fail_lost_unit(design_id, unit, reason, _root(root)))


def exports(action: str, design_id: str, unit: str, reason: str = "",
            root=None) -> dict:
    """`plan export`, `plan revise-export` and `plan ack` (unit P16)."""
    from agent.lib import plan_exports as E
    if action == "export":
        return _safe(E.export_unit(design_id, unit, _root(root)))
    if action == "ack":
        return _safe(E.ack(design_id, unit, _root(root)))
    return _safe(E.revise_export(design_id, unit, reason, _root(root)))


def retry(design_id: str, unit: str, root=None, note: str | None = None
          ) -> dict:
    """`plan retry`: send a failed unit again as a fresh directive."""
    from agent.lib import plan_dispatch as D
    return _safe(D.retry(design_id, unit, note=note, root=_root(root)))


def draw(design_id: str, root=None) -> dict:
    """The diagram of section 9 as lines. Read-only: writing it into the
    document is `reflect plan draw --write`."""
    from agent.lib import plan_draw as DR
    root = _root(root)
    res = load_checked(design_id, root)
    if res["plan"] is None:
        return _refused(res)
    lines = DR.draw_lines(res["plan"], resolver=P.make_resolver(root))
    return {"ok": True, "plan": res["plan"].id, "lines": lines,
            "text": "\n".join(lines),
            "warnings": [str(w) for w in res["warnings"]]}


def dispute(design_id: str, unit: str, args: dict, root=None) -> dict:
    """`plan dispute`: hold the caller's unit and send the plan's owner
    both passages (agent/lib/plan_dispute.py, design section 5.6)."""
    from agent.lib import plan_dispute as X
    return _safe(X.dispute(
        design_id, unit, unit_says=args.get("unit_says"),
        design_says=args.get("design_says"),
        would_differ=args.get("would_differ"),
        source=args.get("source") or None, partial=bool(args.get("partial")),
        note=args.get("note") or None,
        originator_owned=args.get("originator_owned") or None,
        root=_root(root)))


def escalate(design_id: str, unit: str, question, root=None) -> dict:
    """`plan escalate`: record the question the owner minted."""
    from agent.lib import plan_dispute as X
    try:
        n = int(question)
    except (TypeError, ValueError):
        return {"ok": False, "error": "argument",
                "message": "question (a number) is required for "
                           "action=escalate"}
    return _safe(X.escalate(design_id, unit, n, root=_root(root)))


def resolve(design_id: str, unit: str, args: dict, root=None) -> dict:
    """`plan resolve`: close the unit's open dispute and release it."""
    from agent.lib import plan_dispute as X
    way = str(args.get("way") or "").strip()
    if not way:
        return {"ok": False, "error": "argument",
                "message": "way is required for action=resolve"}
    question = args.get("question")
    if question is not None:
        try:
            question = int(question)
        except (TypeError, ValueError):
            return {"ok": False, "error": "argument",
                    "message": "question must be a number"}
    return _safe(X.resolve(
        design_id, unit, way, note=args.get("note") or None,
        question=question, effect=args.get("effect") or None,
        ref_changed=bool(args.get("ref_changed")), root=_root(root),
        dry_run=bool(args.get("dry_run"))))


_UNIT_ACTIONS = ("land", "dispute", "escalate", "resolve", "retry", "fail",
                 "export", "revise-export", "ack")


def accept_question(design_id: str, root=None) -> dict:
    """`plan question`: mint the accept question of a plan."""
    from agent.lib import plan_question as PQ
    return _safe(PQ.question(design_id, root=_root(root)))


def dispatch(action: str, args: dict) -> dict:
    """The MCP tool ``plan``: one action per call."""
    if action not in ACTIONS:
        return {"ok": False, "error": "argument",
                "message": f"unknown action: {action}; one of "
                + ", ".join(ACTIONS)}
    if action == "list":
        return list_plans()
    design_id = str(args.get("design_id") or "").strip()
    if not design_id:
        return {"ok": False, "error": "argument",
                "message": f"design_id is required for action={action}"}
    if action == "status":
        return status(design_id)
    if action == "check":
        return check(design_id)
    if action == "draw":
        return draw(design_id)
    if action == "question":
        return accept_question(design_id)
    if action in _UNIT_ACTIONS:
        unit = str(args.get("unit") or "").strip()
        if not unit:
            return {"ok": False, "error": "argument",
                    "message": f"unit is required for action={action}"}
        if action == "land":
            return land(design_id, unit, commit=args.get("commit") or None)
        if action == "dispute":
            return dispute(design_id, unit, args)
        if action == "escalate":
            return escalate(design_id, unit, args.get("question"))
        if action == "retry":
            return retry(design_id, unit, note=args.get("note") or None)
        if action == "fail":
            return fail(design_id, unit, str(args.get("reason") or ""))
        if action in ("export", "revise-export", "ack"):
            return exports(action, design_id, unit,
                           str(args.get("reason") or ""))
        return resolve(design_id, unit, args)
    return send(design_id, accept=(action == "accept"),
                dry_run=bool(args.get("dry_run")), only=args.get("only"))
