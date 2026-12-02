"""Summaries of the calls ReAnchor fitted each decision output on.

ReAnchor records, for each decision output, the probabilities its predictor
answered on every training call, and fits the output's setting against them.
The run's report on Cmpnd charts those calls under the setting the output
started with and the one it ended with. The SDK bins them here and sends one
summary per output with its iteration, so the report reads the run's own rows
and no trace.

The bins, axes and decision rules match serve's report builder
(``serve/internal/platform/optdisplay/decision_settings.go``):

- a ``Noul`` bins P(True) on [0, 1] and decides True at or above its threshold
- a ``Score`` bins the mean level index on [0, levels - 1] and takes one level
  per cut the mean reaches
- a ``Choice`` picks the option whose probability times its weight is largest,
  with ties to the raw winner. For each option whose weight moved, it bins that
  option's probability as a share of the strongest other option's weighted
  probability, on a log scale
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

HISTOGRAM_BINS = 40

# A Choice option's share bins from a quarter of the strongest other option to
# four times it. The axis widens to keep a far cut and its neighbourhood in view.
SHARE_AXIS_MIN = 0.25
SHARE_AXIS_MAX = 4.0

NOUL, SCORE, CHOICE = "noul", "score", "choice"


def kind_and_labels(kind: type) -> tuple[str, list[str]] | None:
    """The decision kind's name and its labels in declared order, or None for another type."""
    from dspy.adapters.types.decision import (  # pyright: ignore[reportMissingTypeStubs]  # dspy ships no stub for it
        Choice,
        Noul,
        Score,
    )

    if issubclass(kind, Noul):
        return NOUL, ["False", "True"]
    criteria = kind.criteria()
    if issubclass(kind, Score):
        return SCORE, [_level_label(description) for description in criteria or []]
    if issubclass(kind, Choice):
        return CHOICE, [str(option) for option in criteria or []]
    return None


def _level_label(description: Any) -> str:
    """A Score level's label: its description, the first string value a dict or list description holds, or its repr."""
    if isinstance(description, str):
        return description
    values = list(description.values()) if isinstance(description, dict) else description
    if isinstance(values, list):
        for value in values:
            if isinstance(value, str):
                return value
    return repr(description)


def summarize(
    kind: str, labels: list[str], evidence: list[dict[str, Any]], start: dict[str, Any], fitted: dict[str, Any]
) -> dict[str, Any]:
    """One output's calls under its start and fitted settings, in the shape serve's report reads.

    ``evidence`` holds what ReAnchor recorded on each call: ``{"noul": p}`` for a Noul and
    ``{"probabilities": {...}}`` for a Score or a Choice. ``start`` and ``fitted`` are the
    output's full settings before and after calibration.
    """
    values: list[float] = []
    probs: list[dict[str, float]] = []
    for entry in evidence:
        if kind == NOUL:
            p = entry.get("noul")
            if isinstance(p, (int, float)):
                values.append(float(p))
        elif kind == SCORE:
            mean = _mean_level(entry.get("probabilities"))
            if mean is not None:
                values.append(mean)
        elif kind == CHOICE:
            raw = entry.get("probabilities")
            if isinstance(raw, dict) and raw:
                probs.append({str(k): float(v) for k, v in raw.items()})
    calls = len(probs) if kind == CHOICE else len(values)
    out: dict[str, Any] = {"kind": kind, "labels": list(labels), "calls": calls}

    def noul(i: int, setting: dict[str, Any]) -> str:
        threshold = setting.get("threshold")
        return "True" if threshold is not None and values[i] >= threshold else "False"

    def score(i: int, setting: dict[str, Any]) -> str:
        level = sum(1 for cut in setting.get("cuts") or [] if values[i] >= cut)
        return labels[min(level, len(labels) - 1)]

    def choice(i: int, setting: dict[str, Any]) -> str:
        return _weighted_choice(probs[i], labels, setting.get("weights") or {})

    decide: Callable[[int, dict[str, Any]], str]
    if kind == NOUL:
        out["axis_min"], out["axis_max"], decide = 0, 1, noul
    elif kind == SCORE and len(labels) >= 2:
        out["axis_min"], out["axis_max"], decide = 0, len(labels) - 1, score
    elif kind == CHOICE:
        out["axis_min"], out["axis_max"], decide = 0, 0, choice
    else:
        return out

    if kind != CHOICE:
        out["histogram"] = _histogram(values, out["axis_min"], out["axis_max"])

    starts = dict.fromkeys(labels, 0)
    fits = dict.fromkeys(labels, 0)
    moves: dict[tuple[str, str], int] = {}
    changed = 0
    for i in range(calls):
        before, after = decide(i, start), decide(i, fitted)
        if before in starts:
            starts[before] += 1
        if after in fits:
            fits[after] += 1
        if before != after:
            changed += 1
            moves[(before, after)] = moves.get((before, after), 0) + 1

    def order(label: str) -> int:
        return labels.index(label) if label in labels else len(labels)

    out["decisions"] = [{"label": label, "start": starts[label], "fitted": fits[label]} for label in labels]
    out["changed"] = changed
    out["transitions"] = [
        {"from": a, "to": b, "count": n}
        for (a, b), n in sorted(moves.items(), key=lambda m: (-m[1], order(m[0][0]), order(m[0][1])))
    ]
    if kind == CHOICE:
        out["options"] = _option_evidence(probs, labels, start, fitted)
    return out


def _mean_level(raw: Any) -> float | None:
    """A Score call's mean level index, as ReAnchor's cuts compare it."""
    if not isinstance(raw, dict) or not raw:
        return None
    total = math.fsum(float(p) for p in raw.values())
    if total <= 0:
        return None
    return math.fsum(int(level) * float(p) for level, p in raw.items()) / total


def _weight(setting: dict[str, Any], option: str) -> float:
    return float((setting.get("weights") or {}).get(option, 1.0))


def _weighted_choice(probs: dict[str, float], labels: list[str], weights: dict[str, Any]) -> str:
    """The option with the largest weighted probability. A tie goes to the raw winner, then to declared order."""
    raw = ""
    for label in labels:
        if label in probs and (raw == "" or probs[label] > probs[raw]):
            raw = label
    best, best_score = "", -math.inf
    for label in labels:
        if label not in probs:
            continue
        score = probs[label] * float(weights.get(label, 1.0))
        if score > best_score or (score == best_score and label == raw):
            best, best_score = label, score
    return best


def _option_evidence(
    probs: list[dict[str, float]], labels: list[str], start: dict[str, Any], fitted: dict[str, Any]
) -> list[dict[str, Any]]:
    """For each option whose weight moved, its share of the strongest other option at the fitted weights.

    The option wins a call when its share is at least 1/weight. A call whose share falls
    outside the axis counts as left off.
    """
    out = []
    for option in labels:
        ws, wf = _weight(start, option), _weight(fitted, option)
        if ws == wf:
            continue
        others = [label for label in labels if label != option]
        axis_min = min(SHARE_AXIS_MIN, min(1 / ws, 1 / wf) / 2)
        axis_max = max(SHARE_AXIS_MAX, max(1 / ws, 1 / wf) * 2)
        shares, left_off = [], 0
        for call in probs:
            if option not in call:
                continue
            p = call[option]
            lead = max((call.get(other, 0.0) * _weight(fitted, other) for other in others), default=0.0)
            if lead <= 0 or p <= 0:
                left_off += 1
                continue
            share = p / lead
            if share < axis_min or share >= axis_max:
                left_off += 1
                continue
            shares.append(math.log10(share))
        bins = _histogram(shares, math.log10(axis_min), math.log10(axis_max))
        for b in bins:
            b["lo"], b["hi"] = 10 ** b["lo"], 10 ** b["hi"]
        out.append(
            {
                "option": option,
                "others": others,
                "start_weight": ws,
                "fitted_weight": wf,
                "axis_min": axis_min,
                "axis_max": axis_max,
                "histogram": bins,
                "left_off": left_off,
            }
        )
    return out


def _histogram(values: list[float], lo: float, hi: float) -> list[dict[str, Any]]:
    width = (hi - lo) / HISTOGRAM_BINS
    bins = [{"lo": lo + i * width, "hi": lo + (i + 1) * width, "count": 0} for i in range(HISTOGRAM_BINS)]
    for v in values:
        i = int((v - lo) / width)
        bins[max(0, min(i, HISTOGRAM_BINS - 1))]["count"] += 1
    return bins
