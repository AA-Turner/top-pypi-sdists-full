"""Read-only historical replay. Never execute historical project code."""

from __future__ import annotations

import re
from datetime import datetime
from statistics import median

from agntspace.agent_runs.learning_agents import fingerprint
from agntspace.agent_runs.learning_insights import tokens
from agntspace.agent_runs.repeats import fold, job_base, match_recorded, signature


def samples(history: list[dict], count: int) -> list[dict]:
    seen = set()
    groups = {"failure": [], "success": []}
    for r in sorted(history, key=lambda x: x.get("created") or "", reverse=True):
        group = groups.get(r.get("conclusion"))
        key = (r.get("workflow_id") or r.get("name"), r.get("head_sha"))
        if (
            group is None
            or len(group) >= count
            or key in seen
            or r.get("local")
            or not key[1]
            or not r.get("jobs")
            or r.get("attempt") != 1
            or r.get("status") != "completed"
            or not r.get("created")
        ):
            continue
        group.append(r)
        seen.add(key)
    return [
        r
        for pair in zip(
            groups["failure"] + [None] * count, groups["success"] + [None] * count, strict=False
        )
        for r in pair
        if r
    ]


def minutes(run: dict) -> float | None:
    try:
        seconds = (
            datetime.fromisoformat(run["updated"]) - datetime.fromisoformat(run["started"])
        ).total_seconds()
    except (TypeError, KeyError, ValueError):
        return None
    return seconds / 60 if 0 < seconds < 86400 else None


def prepare(runs: list[dict], changes: dict, entries: list[dict]) -> tuple[list[dict], dict]:
    rows, diagnostics, durations = [], [], []
    for r in runs:
        sha = r["head_sha"]
        info = changes.get(sha) or {}
        paths = info.get("files") if info.get("complete") else None
        jobs = r["jobs"]
        failed = [j for j in jobs if j.get("conclusion") == "failure"]
        if failed:
            duration = minutes(r)
            if duration is not None:
                durations.append(duration)
        row = {
            "workflow": r.get("name"),
            "workflow_id": r.get("workflow_id"),
            "when": r["created"],
            "url": r.get("url"),
            "files": paths,
            "failed": bool(failed),
            "cases": {fingerprint(signature(r.get("name") or "", j)) for j in failed},
            "passed_jobs": {
                job_base(j.get("name")) for j in jobs if j.get("conclusion") == "success"
            },
        }
        rows.append(row)
        diagnostics.extend(
            {"error": j["error"], "first": r["created"], "recorded": None}
            for j in failed
            if j.get("error")
        )
    # Select from the rules that already existed that day. A newer duplicate must not
    # hide an older match or leak the answer back into the historical sample.
    for day in {d["first"][:10] for d in diagnostics}:
        earlier = [e for e in entries if e.get("rule") and e["date"] < day]
        match_recorded([d for d in diagnostics if d["first"][:10] == day], earlier)
    guards = []
    for entry in entries:
        found = re.fullmatch(
            r"([^\s:]+) requires ([^\s:]+)(?: \+ (?:pytest|ruff|architecture))?",
            entry.get("guard") or "",
        )
        if found and entry.get("rule"):
            guards.append({"trigger": found[1], "required": found[2], "date": entry["date"]})
    from agntspace.agent_runs.continuous import guard

    flags = [
        any(g["date"] < row["when"][:10] and guard(g, row["files"]) == "blocked" for g in guards)
        if row["files"] is not None
        else False
        for row in rows
    ]
    return rows, {
        "runs": len(rows),
        "failed": sum(r["failed"] for r in rows),
        "complete": sum(r["files"] is not None for r in rows),
        "diagnostics": len(diagnostics),
        "named": sum(
            bool(d["recorded"] and d["recorded"]["before_first"] and d["recorded"].get("rule"))
            for d in diagnostics
        ),
        "lessons": len(entries),
        "structured": len(guards),
        "flagged": sum(flag and row["failed"] for flag, row in zip(flags, rows, strict=True)),
        "false_alerts": sum(
            flag and not row["failed"] for flag, row in zip(flags, rows, strict=True)
        ),
        "median_minutes": round(median(durations), 2) if durations else None,
    }


def backtest(
    samples: list[dict], case: str, evidence: dict, rule: dict, *, fixtures: bool = False
) -> dict:
    from agntspace.agent_runs.continuous import guard

    result = dict(failures=0, caught=0, controls=0, false_alerts=0, unknown=0)
    examples, cases = [], []
    for row in samples:
        if rule.get("approved") and datetime.fromisoformat(row["when"]) >= datetime.fromisoformat(
            rule["approved"]
        ):
            continue
        if row["workflow"] != evidence.get("workflow") or row["workflow_id"] != evidence.get(
            "workflow_id"
        ):
            continue
        failed = case in row["cases"]
        if not failed and (
            row["failed"] or not row["passed_jobs"].intersection(evidence.get("job_names", []))
        ):
            continue
        if row["files"] is None:
            result["unknown"] += 1
            continue
        result["failures" if failed else "controls"] += 1
        blocked = guard(rule, row["files"]) == "blocked"
        if fixtures and failed == blocked and len(row["files"]) <= 20 and len(cases) < 4:
            cases.append((row["files"], not failed))
        if blocked:
            result["caught" if failed else "false_alerts"] += 1
            examples.append({"url": row["url"], "failure": failed})
    return {**result, "examples": examples[:6], **({"fixtures": cases} if fixtures else {})}


def correlations(repo: str, row: dict, peers: dict) -> list[dict]:
    diagnostic = fold(row.get("error") or "")
    words = tokens(diagnostic)
    if len(words) < 2:
        return []
    matches = []
    for name, cases in peers.items():
        for item in cases.values():
            if name == repo and row["id"] == item["id"]:
                continue
            other = fold(item.get("error") or "")
            terms = tokens(other)
            overlap = len(terms & words)
            if other == diagnostic or (overlap >= 4 and overlap / len(words | terms) >= 0.7):
                matches.append(
                    {
                        "repo": name,
                        "case": item["id"],
                        "basis": "Same diagnostic" if other == diagnostic else "Similar diagnostic",
                        "runs": item["runs"],
                    }
                )
    return matches[:10]


def economics(lessons: dict, stats: dict, config: dict) -> dict:
    versions = [v for lesson in lessons.values() for v in [*lesson.get("prior", []), lesson]]
    blocks = len({tree for version in versions for tree in version.get("blocked_trees", [])})
    effort = sum(v.get("maintenance", 0) for v in versions)
    seconds = sum(v.get("check_seconds", 0) for v in versions)
    probability = min(1.0, max(0.0, float(config.get("prevented_fraction", 0.25))))
    expected = blocks * probability
    minutes_per = float(config.get("investigation_minutes", 15))
    return {
        "blocks": blocks,
        "maintenance": effort,
        "check_minutes": round(seconds / 60, 2),
        "fraction": probability,
        "minutes_per": minutes_per,
        "estimated_minutes": round(expected * minutes_per, 1),
        "net_minutes": round(expected * minutes_per - effort, 1),
        "ci_minutes": round(expected * stats["median_minutes"], 1)
        if stats.get("median_minutes")
        else None,
    }
