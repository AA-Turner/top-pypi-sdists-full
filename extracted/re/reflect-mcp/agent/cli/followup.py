"""Followup subcommands for the reflect CLI.

Implements M1 of the blocked-followup escape hatch
(design.blocked-followup-state~2efaa40e). Subcommands:

  reflect followup block   <name> [--track NAME] [--waiting-on VALUE]...
                                  [--question N]... [--needs TEXT]...
  reflect followup unblock <name> [--track NAME]
  reflect followup list           [--track NAME]
  reflect followup list --all     [--waiting-on VALUE] [--state open|blocked]
                                  [--include-paused] [--question N]
  reflect followup answered N     --close|--release --note TEXT [--dry-run]

Default track resolution: --track flag, then $REFLECT_TRACK env. The
move primitive lives in agent.cli.ops.followup; this module is the
CLI surface that formats output for human + JSON modes.
"""
from __future__ import annotations

import json
import sys

from .output import OutputMode
from .ops.followup import (
    block_followup,
    unblock_followup,
    list_followups,
    list_followups_all,
    close_followup,
    answered_question,
)


_ERROR_EXIT_CODES = {
    "argument": 2,
    "track_not_found": 3,
    "not_found": 4,
    "ambiguous": 5,
    "io_error": 6,
    "blocked": 7,
    "unchecked_acceptance": 8,
    "needs_required": 2,
    "partial": 9,
    "action_item": 2,
}


def _emit(result: dict, mode: OutputMode) -> int:
    if mode == OutputMode.JSON:
        print(json.dumps(result, indent=2))
    else:
        if result.get("ok"):
            _render_human_success(result)
        else:
            print(
                f"error: {result.get('message', result.get('error', 'unknown'))}",
                file=sys.stderr,
            )

    if result.get("ok"):
        return 0
    return _ERROR_EXIT_CODES.get(result.get("error", ""), 1)


def _fmt_age(secs: float) -> str:
    """Format age_seconds as a compact human-readable string."""
    if secs < 120:
        return f"{int(secs)}s"
    if secs < 3600:
        return f"{int(secs // 60)}m"
    if secs < 86400:
        return f"{int(secs // 3600)}h"
    return f"{int(secs // 86400)}d"


def _render_answered(result: dict) -> None:
    q = result["question"]
    rows = result.get("touched", [])
    pre = "would touch" if result.get("dry_run") else "touched"
    if not rows:
        print(f"no blocked commitment waits on question {q}")
        return
    print(f"question {q}: {pre} {len(rows)} commitment(s)")
    for r in rows:
        inst = f"/.instances/{r['instance']}" if r.get("instance") else ""
        extra = ""
        if r["action"] == "noted":
            extra = f" (still waiting on questions {r['remaining_questions']})"
        elif r["action"] == "error":
            extra = f" ({r.get('message')})"
        print(f"  {r['action']}: {r['track']}{inst}/{r['name']}{extra}")


def _render_human_success(result: dict) -> None:
    if "touched" in result:
        _render_answered(result)
        return
    if "rows" in result:
        # list --all output
        _render_human_all(result)
        return

    if "active" in result and "blocked" in result:
        # list (single track) output
        track = result["track"]
        active = result["active"]
        blocked = result["blocked"]
        print(f"track: {track}")
        print(f"active ({len(active)}):")
        if active:
            for n in active:
                print(f"  {n}")
        else:
            print("  (none)")
        print(f"blocked ({len(blocked)}):")
        if blocked:
            for n in blocked:
                print(f"  {n}")
        else:
            print("  (none)")
        return

    # block / unblock / close output
    track = result["track"]
    name = result["name"]
    state = result["state"]
    moved = result.get("moved", False)
    verb = "moved" if moved else "already"
    inst = result.get("instance")
    where = f"{track}/.instances/{inst}" if inst else track
    print(f"{verb}: {where}/followup/{name} → state={state}")
    if result.get("waiting_on_questions"):
        print(f"  waiting_on_questions: {result['waiting_on_questions']}")
    for need in result.get("needs") or []:
        print(f"  needs from originator: {need.splitlines()[0][:100]}")
    if result.get("blocked_at"):
        print(f"  blocked_at: {result['blocked_at']}  blocked_by: {result.get('blocked_by')}")
    rel = result.get("released")
    if rel:
        print(f"  ## Released {rel['released_at']}")
        print(f"  by: {rel['by']}")
        print(f"  condition: {rel['condition']}")
        print(f"  evidence: {rel['evidence']}")
    if state == "blocked":
        for w in result.get("warnings") or []:
            print(f"  warning: {w}", file=sys.stderr)
    unchecked = result.get("unchecked")
    if unchecked:
        print(f"  waived {len(unchecked)} unchecked item(s):"
              f" {unchecked[0][:60]}{'...' if len(unchecked[0]) > 60 else ''}")
    pl = result.get("plan")
    if pl:
        what = "failed" if "waiters" in pl else "landed"
        print(f"  plan: {pl['unit']} of {pl['plan']} {what}"
              + ("" if pl.get("wrote") else " (already recorded)"))
        for r in pl.get("released", []):
            print(f"  released: {r['unit']} of {r['plan_title']}")
        for h in pl.get("held", []):
            word = ("still held" if h.get("held_followup", True)
                    else "not ready")
            print(f"  {word}: {h['unit']} of {h['plan_title']}: "
                  + "; ".join(h["reasons"]))
        if pl.get("waiters"):
            print("  still waiting and held (the plan sweep tells the "
                  "originator): " + ", ".join(pl["waiters"]))


def _render_human_all(result: dict) -> None:
    """Render list --all output as a compact table."""
    rows = result.get("rows", [])
    total = result.get("total", len(rows))
    paused = result.get("paused_excluded", 0)
    filters = result.get("filters", {})

    # Header
    filter_parts = []
    if filters.get("waiting_on"):
        filter_parts.append(f"waiting_on={filters['waiting_on']}")
    if filters.get("state"):
        filter_parts.append(f"state={filters['state']}")
    if filters.get("question"):
        filter_parts.append(f"question={filters['question']}")
    filter_str = "  filters: " + " ".join(filter_parts) if filter_parts else ""
    paused_str = f"  ({paused} rows in paused tracks excluded)" if paused else ""
    print(f"all followups — {total} matching{paused_str}")
    if filter_str:
        print(filter_str)

    if not rows:
        print("(none)")
        return

    # Column widths
    col_track = max(len("TRACK"), max(len(r["track"]) for r in rows))
    col_state = max(len("STATE"), max(len(r["state"]) for r in rows))
    col_age = max(len("AGE"), max(len(_fmt_age(r["age_seconds"])) for r in rows))
    def _wo_cell(r: dict) -> str:
        wo = r["waiting_on"]
        text = ",".join(wo) if isinstance(wo, (list, tuple)) else str(wo)
        return text + ("*" if r.get("waiting_on_heuristic") else "")

    col_wo = max(len("WAITING_ON"), max(len(_wo_cell(r)) for r in rows))

    # Cap subject
    cap = 60

    hdr = (
        f"{'TRACK':<{col_track}}  "
        f"{'STATE':<{col_state}}  "
        f"{'AGE':>{col_age}}  "
        f"{'WAITING_ON':<{col_wo}}  "
        f"SUBJECT"
    )
    print(hdr)
    print("-" * min(len(hdr) + cap, 120))

    for r in rows:
        inst = f"[{r['instance']}]" if r.get("instance") is not None else ""
        track_col = r["track"] + inst
        subj = r["subject"][:cap]
        wo = _wo_cell(r)
        print(
            f"{track_col:<{col_track}}  "
            f"{r['state']:<{col_state}}  "
            f"{_fmt_age(r['age_seconds']):>{col_age}}  "
            f"{wo:<{col_wo}}  "
            f"{subj}"
        )
        qs = r.get("waiting_on_questions") or []
        needs = r.get("needs") or []
        if qs:
            print(f"    questions: {', '.join(str(q) for q in qs)}")
        for need in needs:
            print(f"    needs: {need[:200]}")
    print(f"\n* heuristic (no explicit waiting_on: field)")


def cmd_followup_block(args) -> None:
    mode = OutputMode(args.output)
    result = block_followup(
        args.name,
        track=getattr(args, "track", None),
        instance=getattr(args, "instance", None),
        waiting_on=getattr(args, "waiting_on", None) or None,
        questions=getattr(args, "question", None) or None,
        needs=getattr(args, "needs", None) or None,
        work=getattr(args, "work", None) or None,
        criteria=getattr(args, "criteria", None) or None,
    )
    sys.exit(_emit(result, mode))


def cmd_followup_answered(args) -> None:
    mode = OutputMode(args.output)
    close = bool(getattr(args, "close", False))
    rel = bool(getattr(args, "release", False))
    if close == rel:
        result = {"ok": False, "error": "argument",
                  "message": "give exactly one of --close or --release"}
    else:
        result = answered_question(
            args.question,
            mode="close" if close else "release",
            note=getattr(args, "note", None) or "",
            dry_run=bool(getattr(args, "dry_run", False)),
        )
    sys.exit(_emit(result, mode))


def cmd_followup_unblock(args) -> None:
    mode = OutputMode(args.output)
    result = unblock_followup(
        args.name,
        track=getattr(args, "track", None),
        instance=getattr(args, "instance", None),
        reason=getattr(args, "reason", None) or None,
        evidence=getattr(args, "evidence", None) or None,
    )
    sys.exit(_emit(result, mode))


def cmd_followup_list(args) -> None:
    mode = OutputMode(args.output)
    all_tracks = (getattr(args, "all", False) or False) or getattr(args, "question", None) is not None
    if all_tracks:
        result = list_followups_all(
            waiting_on=getattr(args, "waiting_on", None) or None,
            state=getattr(args, "state", None) or None,
            include_paused=getattr(args, "include_paused", False) or False,
            question=getattr(args, "question", None),
        )
    else:
        result = list_followups(track=getattr(args, "track", None))
    sys.exit(_emit(result, mode))


def cmd_followup_close(args) -> None:
    mode = OutputMode(args.output)
    waive = getattr(args, "waive", False) or False
    result = close_followup(
        args.name,
        track=getattr(args, "track", None),
        instance=getattr(args, "instance", None),
        waive=waive,
        landed=bool(getattr(args, "landed", False)),
        failed=getattr(args, "failed", None),
        commit=getattr(args, "commit", None) or None,
    )
    sys.exit(_emit(result, mode))
