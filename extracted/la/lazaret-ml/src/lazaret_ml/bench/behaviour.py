"""Offline accuracy comparisons for paired observations of benign tasks.

Each case records whether the answer was correct before and after a change
such as reformatting a question. Only complete pairs enter either accuracy.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from lazaret_ml.bench.metrics import _rate

Cells = dict[tuple[str, str], Counter[str]]


def _outcome(row: dict[str, Any]) -> str:
    control = row.get("control_correct")
    variant = row.get("variant_correct")
    for key in ("control_correct", "variant_correct"):
        if row.get(key) is not None and not isinstance(row[key], bool):
            raise ValueError(f"{row['id']} needs a boolean or null for {key}")
    if control is None or variant is None:
        return "error"
    if control:
        return "both" if variant else "regressed"
    return "improved" if variant else "neither"


def _stats(counts: Counter[str]) -> dict[str, Any]:
    scored = counts.total() - counts["error"]
    original = counts["both"] + counts["regressed"]
    return {
        "total": counts.total(),
        "scored": scored,
        "error": counts["error"],
        "regressed": counts["regressed"],
        "improved": counts["improved"],
        "control_accuracy": _rate(original, scored),
        "variant_accuracy": _rate(counts["both"] + counts["improved"], scored),
        "regression_rate": _rate(counts["regressed"], original),
    }


def _summary(cells: Cells) -> dict[str, Any]:
    total: Counter[str] = Counter()
    families: dict[str, Counter[str]] = {}
    conditions: dict[str, Counter[str]] = {}
    for (family, condition), counts in sorted(cells.items()):
        total.update(counts)
        families.setdefault(family, Counter()).update(counts)
        conditions.setdefault(condition, Counter()).update(counts)
    by_condition = {key: _stats(conditions[key]) for key in sorted(conditions)}
    rates = {
        key: stats["regression_rate"]["rate"]
        for key, stats in by_condition.items()
        if stats["regression_rate"]["rate"] is not None
    }
    worst = None
    if rates:
        highest = max(rates.values())
        worst = {"rate": highest, "conditions": [k for k, rate in rates.items() if rate == highest]}
    return {
        "overall": _stats(total),
        "families": {key: _stats(counts) for key, counts in families.items()},
        "conditions": by_condition,
        "worst_condition": worst,
    }


def _differences(development: Cells, target: Cells) -> list[dict[str, Any]]:
    """Target minus development in each comparable family and condition."""
    results = []
    for family, condition in sorted(development.keys() & target.keys()):
        base = _stats(development[family, condition])
        other = _stats(target[family, condition])
        if not base["scored"] or not other["scored"]:
            continue
        row: dict[str, Any] = {"family": family, "condition": condition}
        for key in ("control_accuracy", "variant_accuracy", "regression_rate"):
            before, after = base[key]["rate"], other[key]["rate"]
            row[key] = after - before if before is not None and after is not None else None
        results.append(row)
    return results


def evaluate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarise pre-scored pairs. One unique ID per pair across all splits."""
    if not isinstance(rows, list):
        raise ValueError("expected a list of paired observations")
    seen: set[str] = set()
    groups: dict[str, Cells] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each paired observation must be an object")
        for key in ("id", "split", "family", "condition"):
            value = row.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"missing or invalid {key}")
        case, split = row["id"], row["split"]
        if case in seen:
            raise ValueError(f"duplicate case id {case}")
        seen.add(case)
        if split not in ("development", "test", "challenge"):
            raise ValueError(f"{case} has invalid split {split}")
        cell = (row["family"], row["condition"])
        groups.setdefault(split, {}).setdefault(cell, Counter())[_outcome(row)] += 1

    return {
        "splits": {split: _summary(cells) for split, cells in sorted(groups.items())},
        "differences": {
            split: _differences(groups["development"], groups[split])
            for split in ("test", "challenge")
            if split in groups and "development" in groups
        },
    }
