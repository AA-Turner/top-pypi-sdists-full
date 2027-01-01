# @scry.entry
# id: code.cli-record~63bed7f8
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:record-commit", "record-commit",
#        "topic:git", "git", "reflect-record"]
# summary: >
#   CLI handlers for `reflect record commit` (run one round of the record
#   commit step; --dry-run prints what it would do and changes nothing)
#   and `reflect record status` (what the next round would commit, and
#   every file it would leave out with the reason). Thin wrappers over
#   agent/runtime/record_commit.py. Also: cmd_record_commit,
#   cmd_record_status, reflect record, record commit by hand, first
#   round, dry run.
# rationale: >
#   The first round of the record commit step is run by hand, and a
#   failed round is looked into by hand; both need a command.
# applies: >
#   running a record commit round by hand, checking why a record file is
#   left out of git, changing the output of reflect record status
# seeded_questions:
#   - "How do I run the record commit step by hand?"
#   - "reflect record status output"
#   - "reflect record commit --dry-run"
# implements:
#   - "design.record-commit~c3d6a066"
# @scry.entry.end
"""`reflect record commit` and `reflect record status`."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _root(root: str | None) -> Path:
    if root:
        return Path(root)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def _plan_json(plan) -> dict:
    return {
        **plan.counts(),
        "guard": plan.guard,
        "has_work": plan.has_work,
        "commit_paths": [
            {"path": i.path, "class": i.cls, "state": i.state}
            for i in plan.commit],
        "left_out_paths": [
            {"path": p, "class": c, "reason": r, "detail": d}
            for p, c, r, d in plan.left_out],
        "skipped_paths": [
            {"path": p, "class": c, "why": w} for p, c, w in plan.skipped],
    }


def cmd_record_status(*, root: str | None = None, paths: bool = False,
                      as_json: bool = False) -> int:
    from agent.runtime import record_commit as rc
    try:
        plan = rc.scan(_root(root))
    except RuntimeError as exc:
        print(f"reflect record: {exc}", file=sys.stderr)
        return 1
    if as_json:
        print(json.dumps(_plan_json(plan), indent=2, sort_keys=True))
    else:
        print(rc.format_plan(plan, paths=paths))
    return 0


def cmd_record_commit(*, root: str | None = None, dry_run: bool = False,
                      paths: bool = False, as_json: bool = False) -> int:
    from agent.runtime import record_commit as rc
    if dry_run:
        if not as_json:
            print("Dry run: nothing is staged, committed or logged.\n")
        return cmd_record_status(root=root, paths=paths, as_json=as_json)
    rec = rc.run_round(_root(root), trigger="cli")
    if as_json:
        print(json.dumps(rec, indent=2, sort_keys=True))
    else:
        print(rc.describe(rec))
        left = rec.get("left_out") or {}
        if any(left.values()):
            print("Left out, by reason: " + ", ".join(
                f"{r} {left.get(r, 0)}" for r in rc.LEFT_OUT_REASONS)
                + ". `reflect record status` names the files.")
    outcome = rec.get("outcome")
    if outcome == "failed":
        return 1
    if outcome == "locked":
        return 3
    return 0
