"""Structural evaluation. A positive is a rejection. Rates condition on completed decisions."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from math import sqrt
from statistics import NormalDist
from typing import Any

_Z = NormalDist().inv_cdf(0.975)
_DECISIONS = {
    ("reject", "reject"): "tp",
    ("reject", "accept"): "fn",
    ("accept", "reject"): "fp",
    ("accept", "accept"): "tn",
}
_OTHER = ("error", "unsupported", "not-run")


def _rate(k: int, n: int) -> dict[str, float | int | None]:
    """Proportion with a two-sided Wilson 95% interval."""
    if not n:
        return {"numerator": k, "denominator": n, "rate": None, "lower": None, "upper": None}
    p = k / n
    center = k + _Z**2 / 2
    offset = _Z * sqrt(k * (1 - p) + _Z**2 / 4)
    return {
        "numerator": k,
        "denominator": n,
        "rate": p,
        "lower": (center - offset) / (n + _Z**2) if k else 0.0,
        "upper": (center + offset) / (n + _Z**2) if k < n else 1.0,
    }


def _stats(counts: Counter[str]) -> dict[str, Any]:
    tp, tn, fp, fn = (counts[key] for key in ("tp", "tn", "fp", "fn"))
    return {
        "total": counts.total(),
        "scored": tp + tn + fp + fn,
        **{key: counts[key] for key in (*_DECISIONS.values(), *_OTHER)},
        "precision": _rate(tp, tp + fp),
        "recall": _rate(tp, tp + fn),
        "fpr": _rate(fp, fp + tn),
    }


def summarise(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Count each case once. Keep development, test and challenge scores separate."""
    seen: set[str] = set()
    groups: dict[str, dict[str, Counter[str]]] = {}
    for row in rows:
        for key in ("id", "split", "family", "expected", "observed"):
            value = row.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"missing or invalid {key}")
        case, split, family = row["id"], row["split"], row["family"]
        if case in seen:
            raise ValueError(f"duplicate case id {case}")
        seen.add(case)
        if split not in ("development", "test", "challenge"):
            raise ValueError(f"{case} has invalid split {split}")
        expected, observed = row["expected"], row["observed"]
        if expected not in ("reject", "accept"):
            raise ValueError(f"{case} has invalid expected outcome {expected}")
        if observed not in ("reject", "accept", *_OTHER):
            raise ValueError(f"{case} has invalid observed outcome {observed}")
        outcome = _DECISIONS.get((expected, observed), observed)
        groups.setdefault(split, {}).setdefault(family, Counter())[outcome] += 1

    results = {}
    for split, families in sorted(groups.items()):
        total: Counter[str] = Counter()
        for counts in families.values():
            total.update(counts)
        results[split] = {
            "overall": _stats(total),
            "families": {key: _stats(counts) for key, counts in sorted(families.items())},
        }
    return results
