"""``reflect action-item`` — create, complete, list, show and migrate action items.

The logic lives in agent.cli.ops.action_item; this module prints it.
"""
from __future__ import annotations

import json
import sys

from .ops.action_item import NEED_TYPE_KEY, dispatch

_EXIT = {"argument": 2, "not_found": 4, "ambiguous": 5, "io_error": 6,
         "unknown_option": 2, "already_completed": 7, "option_clash": 2,
         "question_registry": 6, "send_failed": 6, "needs_required": 2}


def _print_human(action: str, r: dict) -> None:
    if action == "create":
        print(f"created {', '.join(r['items'])}"
              + (f", blocks {r['followup']}" if r.get("followup") else ""))
        for k, qn in (r.get("questions") or {}).items():
            opts = ", ".join(f"{o['key']}) {o['text']}" for o in r["options"][k])
            print(f"  {k} is question {qn}: {opts}")
        for k, count in (r.get("waiting") or {}).items():
            print(f"  joined the open request: {count} followup(s) wait on {k}; no message sent")
        if r.get("message_id"):
            print(f"  message {r['message_id']}")
        for w in r.get("warnings") or []:
            print(f"  warning: {w}", file=sys.stderr)
    elif action == "complete":
        tail = "; released the followup" if r.get("released") else ""
        print(f"{r['item']}: {r['outcome_kind']} {r['outcome']}"
              + (" (already recorded)" if r.get("already") else "") + tail)
        for w in r.get("warnings") or []:
            print(f"  warning: {w}", file=sys.stderr)
    elif action == "list":
        if not r["items"]:
            print("no open action items")
        for x in r["items"]:
            print(f"{x['id']:<9} {x['age']:>4}  {x[NEED_TYPE_KEY] or '':<9} "
                  f"{x['track'] or '-':<18} {x['followup'] or '-'}  due={x['due'] or '-'}\n"
                  f"          {x['need']}")
    elif action == "show":
        print(r["text"].rstrip("\n"))
    elif action == "migrate":
        for x in r["items"]:
            print(f"{x['id']:<9} {x['need_type']:<9} {x['said']}")
        counts = ", ".join(f"{k} {v}" for k, v in sorted(r["by_need_type"].items()))
        for w in r.get("waiters") or []:
            print(f"question {w['question']}: {w['followup']} waits on it")
        verb = "would move" if r["dry_run"] else "moved"
        print(f"{verb} {r['total']} item(s)" + (f": {counts}" if counts else ""))
        print(f"{'would record' if r['dry_run'] else 'recorded'} {len(r.get('waiters') or [])} "
              "waiter(s) for blocked followups")
        for w in r.get("warnings") or []:
            print(f"  warning: {w}", file=sys.stderr)
        fs = r.get("followup_state")
        if fs:
            print(f"\nfollowup: {r['followup']} is {fs['state']}"
                  + (f" at {fs['path']}" if fs.get("path") else ""))


def run(action: str, args, as_json: bool = False) -> None:
    mode_json = as_json or getattr(args, "output", "human") == "json"
    result = dispatch(action, {k: v for k, v in vars(args).items() if v is not None})
    if result.get("deprecated") and not mode_json:      # JSON carries the field
        print(result["deprecated"], file=sys.stderr)
    if mode_json:
        print(json.dumps(result, indent=2, default=str))
    elif result.get("ok"):
        _print_human(action, result)
    else:
        print(f"error: {result.get('message', result.get('error'))}", file=sys.stderr)
    sys.exit(0 if result.get("ok") else _EXIT.get(result.get("error"), 1))
