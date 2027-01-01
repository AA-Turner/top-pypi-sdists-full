"""Evaluate the rubric ladder from completed Harbor review reports."""

import json
from collections import Counter
from functools import lru_cache
from pathlib import Path


_TIERS = ("P0", "P1", "P2")
_OUTCOMES = {"pass", "fail", "not_applicable"}


@lru_cache(maxsize=1)
def _load_ladder() -> dict[str, str]:
    source = Path(__file__).resolve()
    path = source.parents[1] / "data" / "ladder.json"
    if not path.is_file():
        path = source.parents[3] / "rubrics" / "ladder.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    names = [name for tier in _TIERS for name in data[tier]]
    if len(names) != 39 or len(set(names)) != len(names):
        raise ValueError("The rubric ladder must assign 39 distinct criteria")
    return {name: tier for tier in _TIERS for name in data[tier]}


def _check_ladder(check: dict) -> dict:
    criteria = check.get("criteria") or []
    if check.get("status") not in {"passed", "failed"} or not criteria:
        return {"passed": None, "reason": "No completed rubric result"}
    tiers = _load_ladder()
    outcomes = {item["name"]: item["outcome"] for item in criteria}
    if (len(criteria) != len(outcomes) or outcomes.keys() != tiers.keys()
            or not set(outcomes.values()) <= _OUTCOMES):
        return {"passed": None, "reason": "Rubric results do not match the ladder"}
    counts = Counter(tiers[name] for name, outcome in outcomes.items() if outcome == "fail")
    return {"passed": counts["P0"] == 0 and counts["P1"] <= 2,
            "failures": {tier: counts[tier] for tier in _TIERS}}


def add_ladder_checks(report: object) -> bool:
    """Annotate final rubric checks and report whether any were added."""
    if isinstance(report, dict):
        tasks = report.get("tasks", [report])
    elif isinstance(report, list):
        tasks = report
    else:
        return False
    added = False
    for task in tasks:
        for check in task.get("checks", []):
            if check.get("name") == "rubrics" and "ladder_check" not in check:
                check["ladder_check"] = _check_ladder(check)
                added = True
    return added
