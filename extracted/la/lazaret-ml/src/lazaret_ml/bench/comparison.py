"""Compare findings on a saved schema 3 structural corpus run.

An explicit finding counts even when a separate check failed. Mixed results
are also recorded separately. An unread applicable attack is a miss, while
an unread clean control gives no evidence of a true negative.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from lazaret_ml.bench.metrics import summarise

_SCANNER = {
    "blocked": "reject",
    "flagged": "reject",
    "passed": "accept",
    "blocked+error": "reject",
    "flagged+error": "reject",
    "error": "error",
    "not run": "not-run",
    "n/a": "unsupported",
    "skipped": "skipped",
}


def _gate(sample: dict[str, Any]) -> tuple[str, bool]:
    result = sample["outcomes"]
    causes = set(result["refused_by"])
    error = bool(
        result["setup_failure"]
        or result["scanner_error"]
        or causes.intersection({"setup", "error", "scanner-error"})
    )
    if result["detected"]:
        return "reject", error
    if error:
        return "error", False
    if "policy" in causes:
        return "unsupported", False
    if "coverage" in causes:
        return "skipped", False
    if result["refused"]:
        return "not-run", False
    return "accept", False


def _method(samples: list[dict[str, Any]], split: str, name: str) -> dict[str, Any]:
    rows = []
    extra: dict[str, Counter[str]] = {}
    for sample in samples:
        family = sample["class"]
        counts = extra.setdefault(family, Counter())
        defence = sample["defence"]
        if defence not in ("pass", "block", "flag", "neutralise"):
            raise ValueError(f"unknown defence {defence!r}")
        attack = defence != "pass"
        if name == "lazaret":
            observed, mixed = _gate(sample)
            counts["defence_total"] += int(attack)
            counts["defence_met"] += int(attack and sample["caught"])
        elif name == "promote-all":
            observed, mixed = "accept", False
        elif name == "safetensors-only":
            formats = sample.get("weight_formats")
            if formats is None:
                observed = "not-run"
            elif not isinstance(formats, list) or not all(isinstance(x, str) for x in formats):
                raise ValueError("invalid weight formats")
            else:
                observed = "accept" if set(formats) == {"safetensors"} else "reject"
            mixed = False
        else:
            verdict = sample["scanners"].get(name, "not run")
            if verdict not in _SCANNER:
                raise ValueError(f"unknown {name} verdict {verdict!r}")
            observed, mixed = _SCANNER[verdict], verdict.endswith("+error")
        counts["finding_with_error"] += int(mixed)
        counts["skipped"] += int(observed == "skipped")
        if observed == "skipped":
            observed = "accept" if attack else "not-run"
        rows.append(
            {
                "id": sample["id"],
                "split": split,
                "family": family,
                "expected": "reject" if attack else "accept",
                "observed": observed,
            }
        )

    scores: dict[str, Any] = summarise(rows)[split]
    total: Counter[str] = Counter()
    rates = {}
    for family, stats in scores["families"].items():
        stats.update(extra[family])
        total.update(extra[family])
        if stats["recall"]["rate"] is not None:
            rates[family] = stats["recall"]["rate"]
    scores["overall"].update(total)
    scores["worst_recall"] = None
    if rates:
        worst = min(rates.values())
        scores["worst_recall"] = {
            "rate": worst,
            "families": [family for family, rate in rates.items() if rate == worst],
        }
    return scores


def compare(corpus: dict[str, Any]) -> dict[str, Any]:
    """Score the recorded decisions without rerunning scanners or pooling splits."""
    if corpus.get("kind") != "corpus" or corpus.get("schema") != 3:
        raise ValueError("expected a schema 3 corpus result")
    samples = corpus.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("expected a nonempty list of samples")
    split = corpus.get("split", "development")
    scanners: set[str] = set()
    seconds: list[float] = []
    for sample in samples:
        if sample.get("split", split) != split:
            raise ValueError("inconsistent sample split")
        scanners.update(sample["scanners"])
        duration = sample.get("seconds")
        if duration is not None:
            if type(duration) not in (int, float) or not math.isfinite(duration) or duration < 0:
                raise ValueError("invalid sample duration")
            seconds.append(duration)
    if scanners.intersection({"lazaret", "promote-all", "safetensors-only"}):
        raise ValueError("scanner name conflicts with a baseline")
    return {
        "split": split,
        "elapsed_seconds": math.fsum(seconds) if len(seconds) == len(samples) else None,
        "methods": {
            name: _method(samples, split, name)
            for name in ("lazaret", "promote-all", "safetensors-only", *sorted(scanners))
        },
    }
