"""The shared UI/API/CLI/agent read model for skill spend and retirement review."""
from __future__ import annotations

import asyncio
import json
from datetime import UTC, timedelta
from pathlib import Path

from agntspace.infra.timezone import now_local
from agntspace.skills.usage import read_usage, usage_sidecar_path


def _unused_inventory(loader, used_in_window: set[str]) -> dict:
    unused = []
    unknown = 0
    for skill in loader.skills.values():
        if skill.status != "active" or skill.execution == "engine":
            continue
        directory = (Path(loader.skills_dir) / skill.path).parent
        # Missing/corrupt counters are unknown, not evidence of non-use.
        try:
            raw = json.loads(usage_sidecar_path(directory).read_text(encoding="utf-8"))
            if (not isinstance(raw, dict) or raw.get("schema_version") != 1
                    or type(raw.get("use_count")) is not int or raw["use_count"] < 0):
                raise ValueError("usage not observed")
        except (OSError, ValueError):
            unknown += 1
            continue
        usage = read_usage(directory)
        if usage["use_count"] == 0 and not usage["last_used_at"] and skill.name not in used_in_window:
            unused.append({"name": skill.name, "title": skill.title or skill.name, "category": skill.category})
    return {"unused": sorted(unused, key=lambda row: row["name"]),
            "unused_total": len(unused), "usage_unknown_total": unknown}


async def skill_cost_report(state, *, days: int = 30) -> dict:
    days = max(1, min(days, 366))
    since = (now_local() - timedelta(days=days)).astimezone(UTC).isoformat()
    report = await state.cost_tracker.get_skill_costs(since)
    used = {name for row in report["items"] for name in row["skills"]}
    inventory = await asyncio.to_thread(_unused_inventory, state.skills, used)
    detector = getattr(state, "stale_skill_detector", None)
    retirement = await detector.inspect_candidates() if detector else None
    return {**report, **inventory, "days": days, "since": since, "retirement": retirement}
