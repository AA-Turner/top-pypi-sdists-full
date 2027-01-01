"""Offline calibration of the median cosine component of weight lineage.

Use one precomputed observation per candidate, with the matrix selection from
steps.weight_diff.lineage. Exclude comparisons without any usable matrices.
This estimates an empirical false positive rate for this single rule. Coverage,
layer outliers and concentration remain separate checks.
"""

from __future__ import annotations

import math
import re
from bisect import bisect_left
from typing import Any

from lazaret_ml.bench.metrics import _rate, summarise


def _number(value: object, name: str, minimum: float) -> float:
    if (
        not isinstance(value, (float, int))
        or isinstance(value, bool)
        or not minimum <= value <= 1
        or not math.isfinite(value)
    ):
        raise ValueError(f"{name} must be a finite number in [{minimum}, 1]")
    return float(value)


def calibrate(rows: list[dict[str, Any]], target_fpr: float) -> dict[str, Any]:
    """Choose the largest cutoff satisfying the clean development budget.

    A score equal to the cutoff passes, so ties cannot be split. The curve
    counts strictly lower scores at each clean breakpoint and at both endpoints.
    Test and challenge observations are scored only at the fixed cutoff.
    """
    target = _number(target_fpr, "target_fpr", 0)
    clean: list[float] = []
    mismatched: list[float] = []
    candidates: set[str] = set()
    observations = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("expected an observation object")
        digest = row.get("candidate_sha256")
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("expected a lowercase candidate_sha256 fingerprint")
        if digest in candidates:
            raise ValueError("duplicate candidate_sha256 across observations")
        candidates.add(digest)
        score = _number(row.get("median_cosine"), "median_cosine", -1)
        if row.get("expected") not in ("accept", "reject"):
            raise ValueError("expected must be accept or reject")
        if row.get("split") == "development":
            group = clean if row["expected"] == "accept" else mismatched
            group.append(score)
        observations.append((row, score))
    if not clean:
        raise ValueError("calibration requires clean development observations")
    clean.sort()
    mismatched.sort()
    cutoffs = sorted({-1.0, 1.0, *clean})
    threshold = max(t for t in cutoffs if bisect_left(clean, t) / len(clean) <= target)
    scores = summarise(
        {**row, "observed": "reject" if score < threshold else "accept"}
        for row, score in observations
    )
    return {
        "metric": "median_cosine",
        "rule": "reject_below",
        "target_fpr": target,
        "threshold": threshold,
        "development_negatives": len(clean),
        "curve": [
            {
                "threshold": t,
                "fpr": _rate(bisect_left(clean, t), len(clean)),
                "recall": _rate(bisect_left(mismatched, t), len(mismatched)),
            }
            for t in cutoffs
        ],
        "scores": scores,
    }
