# @scry.entry
# id: code.cli-hypermock~640dc917
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:hypermock", "hypermock", "topic:cli", "cli", "topic:mocks", "mocks"]
# summary: >
#   The `reflect hypermock "<request>"` command, the one way every caller
#   (track, control session, Reflect chat, Overseer) makes a quick Opus 5.6 mock.
#   Options: --product, --size widget|page, --page, --caller, --detach, --json.
#   Also: hypermock command, reflect hypermock usage, quick mock from the shell.
# rationale: >
#   One command keeps the theme order, size rule and saving in one place.
# applies: running or changing reflect hypermock
# seeded_questions:
#   - "How do I make a hypermock?"
#   - "reflect hypermock options"
# @scry.entry.end
"""`reflect hypermock`."""
from __future__ import annotations

import json
import sys
from typing import Optional


def _public(job: dict) -> dict:
    from agent.lib.dashboard_url import dashboard_url
    keep = ("id", "status", "model", "size", "caller", "theme", "theme_product", "theme_how", "seconds",
            "over_target", "cost_usd", "error", "note", "path", "scry_path", "preview_path", "inbox")
    out = {k: job[k] for k in keep if job.get(k) is not None}
    out["link"] = dashboard_url() + job["scry_path"]
    return out


def cmd_hypermock(*, request: str, product: Optional[str] = None, size: Optional[str] = None,
                  page: Optional[str] = None, caller: Optional[str] = None, detach: bool = False,
                  as_json: bool = False) -> int:
    from agent.lib import hypermock as hm
    from agent.lib.root import resolve_project_root
    if size not in (None, "widget", "page"):
        print("--size is widget or page", file=sys.stderr)
        return 2
    if caller not in (None, *hm.CALLERS):
        print(f"--caller is one of {', '.join(hm.CALLERS)}", file=sys.stderr)
        return 2
    root = resolve_project_root()
    try:
        job = hm.start(root, request, product=product, size=size, page=page, caller=caller)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if detach:
        hm.spawn(root, job["id"])
    else:
        job = hm.generate(root, job["id"])
    out = _public(job)
    if as_json:
        print(json.dumps(out))
    else:
        print(out["theme"])
        if job["status"] == "making":
            print(f"Making a {job['size']} mock now: {out['link']}")
        elif job["status"] == "done":
            over = f" (over the {hm.TARGET_S} s target)" if job.get("over_target") else ""
            print(f"Made a {job['size']} mock in {job['seconds']} s{over}: {out['link']}")
        if job.get("error"):
            print(f"Not made: {job['error']}", file=sys.stderr)
        if job.get("note"):
            print(job["note"])
        if job.get("caller") != "track" and job["size"] == "widget":
            print("It also shows in the Overseer chat.")
        if job.get("inbox"):
            print(f"Inbox item: {job['inbox']}")
    return 1 if job["status"] == "error" else 0
