"""``reflect plan``: check, accept, dispatch and sweep a plan of units
(agent/lib/plan.py, plan_dispatch.py; design.plan-format-and-dispatch)."""
from __future__ import annotations

import json
import sys

from agent.lib import plan as P
from agent.lib import plan_dispatch as D


def _root():
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def _load_checked(design_id: str, quiet: tuple[str, ...] = ()):
    """``(plan, path, exit code)`` after the full check: the warnings and
    the hard errors are printed to standard error, and the plan is None
    when it cannot be read or fails the check. ``quiet`` names warning
    codes not to print."""
    root = _root()
    path = P.resolve_design(design_id, root)
    if path is None:
        print(f"no document with the marker id {design_id}", file=sys.stderr)
        return None, None, 2
    try:
        plan = P.parse_plan(path)
    except P.PlanParseError as exc:
        for e in exc.errors:
            print(e, file=sys.stderr)
        return None, path, 2
    errs, warns = P.check_plan_full(plan, tracks=P.load_tracks(root),
                                    questions=P.load_questions(root),
                                    resolver=P.make_resolver(root), root=root,
                                    question_states=P.load_question_states(
                                        root))
    for w in warns:
        if w.code not in quiet:
            print(f"warning: {w}", file=sys.stderr)
    if errs:
        for e in errs:
            print(e, file=sys.stderr)
        return None, path, 2
    return plan, path, 0


def cmd_plan_check(design_id: str) -> int:
    plan, _path, rc = _load_checked(design_id)
    if plan is None:
        return rc
    n = len(P.live_units(plan))
    print(f"ok: {plan.id}, {n} unit(s) in {len(P.layers(plan))} row(s)")
    return 0


def cmd_plan_draw(design_id: str, write: bool = False) -> int:
    """Print the layered diagram of the plan block (design section 9).
    ``write`` also replaces the diagram the document keeps between its
    plan-diagram marker lines."""
    from agent.lib import plan_draw as DR
    plan, path, rc = _load_checked(
        design_id, quiet=("diagram_stale",) if write else ())
    if plan is None:
        return rc
    lines = DR.draw_lines(plan, resolver=P.make_resolver(_root()))
    if write:
        new = DR.write_embedded(plan.text, lines)
        if new is None:
            print(f"{path}: {DR.describe_markers(plan.text)}. --write "
                  f"needs exactly one `{DR.OPEN}` line with one "
                  f"`{DR.CLOSE}` line after it, each on a line of its own "
                  "outside a fenced block, where the diagram goes. "
                  "Nothing written.", file=sys.stderr)
            return 2
    print("\n".join(lines))
    if write and new == plan.text:
        print("the diagram in the document is current; nothing written",
              file=sys.stderr)
    elif write:
        path.write_text(new, encoding="utf-8")
        print(f"wrote the diagram to {path}. Commit the document and run "
              f"`reflect plan dispatch {plan.id}` before the next send of "
              "a unit: a send is refused while the design differs from "
              "its pinned commit.", file=sys.stderr)
    return 0


def cmd_plan_send(design_id: str, accept: bool, dry_run: bool = False,
                  only: str | None = None) -> int:
    units = [u.strip() for u in only.split(",") if u.strip()] if only \
        else None
    fn = D.accept if accept else D.dispatch
    res = fn(design_id, root=_root(), dry_run=dry_run, only=units)
    for w in res.get("warnings", []):
        print(f"warning: {w}", file=sys.stderr)
    if not res["ok"]:
        print(res["message"], file=sys.stderr)
        for u in res.get("sent", []):
            print(f"  sent before the stop: {u}", file=sys.stderr)
        return 2
    if res.get("dry_run"):
        for w in res["would_send"]:
            pin = w.get("pin") or {}
            print(f"--- {w['unit']} -> {w['track']}: {w['subject']}")
            print(f"pin: {pin.get('design_commit')} "
                  f"{pin.get('design_path')}")
            for x in w.get("warnings", []):
                print(f"warning: {x}")
            print(w["body"])
        for u in res.get("addenda", []):
            print(f"--- {u}: an addendum for its changed edges")
        print(f"({len(res['would_send'])} unit(s); nothing sent)")
        return 0
    print(res["message"] + (": " + ", ".join(res["sent"])
                            if res["sent"] else ""))
    for u in res.get("addenda", []):
        print(f"  addendum: {u}")
    return 0


def cmd_plan_addendum(design_id: str, unit: str, text: str,
                      subject: str | None) -> int:
    res = D.addendum(design_id, unit, text, subject=subject, root=_root())
    if not res["ok"]:
        print(res["message"], file=sys.stderr)
        return 2
    print(f"{res['message']}, in reply to {res['in_reply_to']}; "
          f"unit_hash {res['unit_hash']}, design commit "
          f"{str(res['design_commit'])[:7]}")
    return 0


def cmd_plan_retry(design_id: str, unit: str, note: str | None = None
                   ) -> int:
    """Send a failed unit again as a fresh directive (design 12)."""
    res = D.retry(design_id, unit, note=note, root=_root())
    if not res["ok"]:
        print(res["message"], file=sys.stderr)
        return 2
    print(f"{res['message']}: message {res['msg_id']}, retry_of "
          f"{res['retry_of']} (failed at {res['failed_at']})")
    return 0


def cmd_plan_sweep() -> int:
    out = D.sweep(root=_root())
    print(json.dumps(out))
    return 0


def _print_release(res: dict) -> None:
    for r in res.get("released", []):
        print(f"  released: {r['unit']} of {r['plan_title']} ({r['plan']})")
    for h in res.get("held", []):
        word = "still held" if h.get("held_followup", True) else "not ready"
        print(f"  {word}: {h['unit']} of {h['plan_title']}: "
              + "; ".join(h["reasons"]))


def cmd_plan_question(design_id: str) -> int:
    """Mint the accept question of a plan (agent/lib/plan_question.py)."""
    from agent.lib import plan_question as PQ
    res = PQ.question(design_id, root=_root())
    if not res["ok"]:
        print(res["message"], file=sys.stderr)
        return 2
    again = " (already open)" if res.get("existing") else ""
    print(f"question {res['n']}{again}")
    for o in res["options"]:
        print(f"  {o['key']:<3}{o['label']}")
    print(f"Post it with: reflect question show {res['n']} --format block")
    return 0


def cmd_plan_land(design_id: str, unit: str, commit: str | None = None
                  ) -> int:
    """Append `landed` for a gate or a hand-landed unit and release what
    waited on it (agent/lib/plan_release.py)."""
    from agent.lib import plan_release as R
    res = R.land_unit(design_id, unit, _root(), commit=commit)
    if not res["ok"]:
        print(f"{res['error']}: {res['message']}", file=sys.stderr)
        return 2
    if not res["wrote"]:
        print(res["message"])
        return 0
    print(f"landed: {unit} of {design_id}")
    _print_release(res)
    return 0


def cmd_plan_drop(design_id: str, unit: str) -> int:
    """Record a unit the block marks `dropped:`."""
    from agent.lib import plan_release as R
    res = R.drop_unit(design_id, unit, _root())
    if not res["ok"]:
        print(f"{res['error']}: {res['message']}", file=sys.stderr)
        return 2
    if not res["wrote"]:
        print(res["message"])
        return 0
    print(f"dropped: {unit} of {design_id}")
    for c in res["closed"]:
        print(f"  closed held followup: {c}")
    if res["told"]:
        print(f"  told {res['told']}: the unit had started")
    if res.get("message"):
        print(f"  warning: {res['message']}", file=sys.stderr)
    _print_release(res)
    return 0


def cmd_plan_fail(design_id: str, unit: str, reason: str) -> int:
    """Record a lost unit as failed (unit P29). Exit codes as `plan land`."""
    from agent.cli.ops import plan as O
    res = O.fail(design_id, unit, reason, _root())
    if not res["ok"]:
        return _refused(res)
    if res["wrote"]:
        print(f"{res['unit']} of {res['plan']} is recorded as failed")
        print("  still waiting on it: "
              + (", ".join(res["waiters"]) or "nothing"))
    else:
        print(res["message"])
    print(f"Send it again with `reflect plan retry {res['plan']} "
          f"{res['unit']}`.")
    return 0


def cmd_plan_status(design_id: str, as_json: bool = False) -> int:
    """Print the plan's state, the diagram with each unit's state in
    brackets, one row per unit and the open alarm (design section 8).
    The text and the JSON are the same ``plan_view`` result."""
    from agent.cli.ops import plan as O
    from agent.lib import plan_view as V
    res = O.status(design_id, _root())
    for w in res.get("warnings", []):
        print(f"warning: {w}", file=sys.stderr)
    if not res["ok"]:
        for e in res["errors"]:
            print(e, file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(res["plan_view"], indent=2))
    else:
        print("\n".join(V.status_lines(res["plan_view"])))
    return 0


def cmd_plan_list(as_json: bool = False) -> int:
    """List every plan with its state and counts."""
    from agent.cli.ops import plan as O
    from agent.lib import plan_view as V
    plans = O.list_plans(_root())["plans"]
    if as_json:
        print(json.dumps(plans, indent=2))
    else:
        print("\n".join(V.list_lines(plans)))
    return 0


def _refused(res: dict) -> int:
    print(f"{res['error']}: {res['message']}", file=sys.stderr)
    return 2


def cmd_plan_export(design_id: str, unit: str) -> int:
    """Write the export record of a unit (agent/lib/plan_exports.py)."""
    from agent.lib import plan_exports as E
    res = E.export_unit(design_id, unit, _root())
    if not res["ok"]:
        return _refused(res)
    print(f"{res['message']}: {res['delivers']}")
    return 0


def cmd_plan_revise_export(design_id: str, unit: str, reason: str) -> int:
    from agent.lib import plan_exports as E
    res = E.revise_export(design_id, unit, reason, _root())
    if not res["ok"]:
        return _refused(res)
    print(res["message"])
    for e in res["errors"]:
        print(f"warning: {e}", file=sys.stderr)
    return 0


def cmd_plan_ack(design_id: str, unit: str) -> int:
    from agent.lib import plan_exports as E
    res = E.ack(design_id, unit, _root())
    if not res["ok"]:
        return _refused(res)
    print(f"acknowledged: {res['outside']} for {unit} of {res['plan']}")
    if res["released"]:
        print(f"  released: {unit}")
    elif res["reasons"]:
        print(f"  not released: {unit}: " + "; ".join(res["reasons"]))
    return 0


def cmd_plan_dispute(design_id: str, unit: str, unit_says: str | None,
                     design_says: str | None, would_differ: str | None,
                     source: str | None = None, partial: bool = False,
                     note: str | None = None,
                     originator_owned: str | None = None) -> int:
    """Hold the caller's unit on a disagreement and send the plan's owner
    both passages (agent/lib/plan_dispute.py)."""
    from agent.lib import plan_dispute as X
    res = X.dispute(design_id, unit, unit_says=unit_says,
                    design_says=design_says, would_differ=would_differ,
                    source=source, partial=partial, note=note,
                    originator_owned=originator_owned, root=_root())
    if not res["ok"]:
        return _refused(res)
    to = res["owner"] if res["sent_to"] == res["owner"] else (
        f"the originator, because the owner ({res['owner']}) is paused")
    print(f"dispute {res['dispute']}: {unit} of {design_id} is held; both "
          f"passages were sent to {to}")
    print("  Land nothing more for this unit. It is released by `reflect "
          "plan resolve`, which the owner runs.")
    return 0


def cmd_plan_escalate(design_id: str, unit: str, question: int) -> int:
    """Record the originator question the owner minted for a dispute."""
    from agent.lib import plan_dispute as X
    res = X.escalate(design_id, unit, question, root=_root())
    if not res["ok"]:
        return _refused(res)
    print(f"dispute {res['dispute']} of {unit}: waiting on the originator, "
          f"question {res['question']}")
    return 0


def cmd_plan_resolve(design_id: str, unit: str, way: str,
                     note: str | None = None, question: int | None = None,
                     effect: str | None = None, ref_changed: bool = False,
                     dry_run: bool = False) -> int:
    """Close a unit's open dispute and release the unit."""
    from agent.lib import plan_dispute as X
    res = X.resolve(design_id, unit, way, note=note, question=question,
                    effect=effect, ref_changed=ref_changed, root=_root(),
                    dry_run=dry_run)
    if not res["ok"]:
        return _refused(res)
    for w in res["warnings"]:
        print(f"warning: {w}", file=sys.stderr)
    if res.get("dry_run"):
        print(f"dry run: dispute {res['dispute']} of {unit} would be "
              f"resolved as {way}"
              + (", with an addendum to the unit's track"
                 if res["would_send_addendum"] else "")
              + "; nothing was written")
        return 0
    print(f"dispute {res['dispute']} of {unit} resolved as {way}"
          + (f"; addendum {res['addendum']} sent" if res["addendum"] else ""))
    if res["released"]:
        print(f"  released: {unit}")
    else:
        print(f"  not released: {unit}: "
              + ("; ".join(res["reasons"]) or "it has no held followup"))
    return 0
