# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Race candidates against an incumbent, eliminating confidently worse candidates early."

from __future__ import annotations

import math
import random
from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

#: A block to score: (candidate key, the prompt ids of the block).
BlockRequest = tuple[Hashable, list[int]]


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the regularised incomplete beta (modified Lentz)."""
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        for num in (
            m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
            -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1)),
        ):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(ln) * _betacf(a, b, x) / a
    return 1.0 - math.exp(ln) * _betacf(b, a, 1.0 - x) / b


def t_cdf(t: float, df: int) -> float:
    """Student-t CDF, through the regularised incomplete beta."""
    tail = 0.5 * _betainc(df / 2.0, 0.5, df / (df + t * t))
    return 1.0 - tail if t > 0 else tail


def t_quantile(p: float, df: int) -> float:
    "Compute a Student-t quantile by inverting its CDF."
    if not 0.0 < p < 1.0:
        raise ValueError(f"p must be in (0, 1), got {p}")
    lo, hi = -1.0, 1.0
    while t_cdf(lo, df) > p:
        lo *= 2.0
    while t_cdf(hi, df) < p:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-12 * max(1.0, abs(mid)):
            break
    return 0.5 * (lo + hi)


def block_size(calls: Sequence[tuple[int, float]], n_prompts: int) -> dict[str, Any] | None:
    "Estimate a suitable block size from timed scores; return None when timings cannot separate overhead and per-prompt cost."
    pts = [(float(n), float(s)) for n, s in calls if n > 0]
    if len({n for n, _ in pts}) < 2:
        return None
    mn = sum(n for n, _ in pts) / len(pts)
    ms = sum(s for _, s in pts) / len(pts)
    sxx = sum((n - mn) ** 2 for n, _ in pts)
    per_prompt = sum((n - mn) * (s - ms) for n, s in pts) / sxx
    overhead = ms - per_prompt * mn
    if per_prompt <= 0:
        b = n_prompts  # prompts cost nothing measurable: one call is cheapest
    elif overhead <= 0:
        b = 2
    else:
        b = round(math.sqrt(2.0 * n_prompts * overhead / per_prompt))
    return {
        "block": int(min(max(b, 2), n_prompts)),
        "overhead_s": overhead,
        "per_prompt_s": per_prompt,
        "timed_calls": len(pts),
    }


def prompt_covariate(predicted: float, sensitivity: Mapping[int, float]) -> dict[int, float]:
    "Distribute a predicted candidate change across prompts using their sensitivities."
    m = math.fsum(sensitivity.values()) / len(sensitivity)
    if not m > 0:
        return {i: float(predicted) for i in sensitivity}
    return {i: float(predicted) * float(s) / m for i, s in sensitivity.items()}


def _mean(xs: Sequence[float]) -> float:
    return math.fsum(xs) / len(xs)


def _var(xs: Sequence[float]) -> float:
    m = _mean(xs)
    return math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def _theta(d: Sequence[float], x: Sequence[float]) -> float | None:
    """OLS slope of ``d`` on ``x``; ``None`` when ``x`` has no spread."""
    if len(x) < 3:
        return None
    mx, md = _mean(x), _mean(d)
    sxx = math.fsum((a - mx) ** 2 for a in x)
    if not sxx > 0:
        return None
    return math.fsum((a - mx) * (b - md) for a, b in zip(x, d, strict=True)) / sxx


def cuped_block(
    d: Sequence[float],
    x: Sequence[float],
    *,
    mu: float,
    theta: float,
) -> list[float]:
    "Adjust paired changes using a centered covariate."
    return [a - theta * (b - mu) for a, b in zip(d, x, strict=True)]


@dataclass
class Lane:
    """One candidate's race: its scored prompts and the running estimate."""

    key: Hashable
    covariate: Mapping[int, float] | None
    d: list[float] = field(default_factory=list)
    x: list[float] = field(default_factory=list)
    z: list[float] = field(default_factory=list)
    ids: list[int] = field(default_factory=list)
    thetas: list[float] = field(default_factory=list)
    eliminated_at: int | None = None
    lcb: float | None = None

    def add(self, ids: Sequence[int], d: Sequence[float], unscored: Sequence[int]) -> None:
        "Add a block of paired changes to the candidate's race state."
        d = [float(v) for v in d]
        if self.covariate is None:
            z = d
        else:
            x = [float(self.covariate[i]) for i in ids]
            fitted = _theta(self.d, self.x)
            theta = 1.0 if fitted is None else fitted
            mu = _mean([float(self.covariate[i]) for i in unscored])
            z = cuped_block(d, x, mu=mu, theta=theta)
            self.x.extend(x)
            self.thetas.append(theta)
        self.d.extend(d)
        self.z.extend(z)
        self.ids.extend(int(i) for i in ids)

    def record(self) -> dict[str, Any]:
        n = len(self.d)
        out: dict[str, Any] = {
            "prompts_scored": n,
            "eliminated": self.eliminated_at is not None,
            "mean_change": _mean(self.d) if n else None,
            "adjusted_mean_change": _mean(self.z) if n else None,
            "lcb": self.lcb,
        }
        if self.covariate is not None and n >= 2 and _var(self.d) > 0:
            out["variance_reduction"] = 1.0 - _var(self.z) / _var(self.d)
            out["theta"] = self.thetas
        return out


def race(
    keys: Sequence[Hashable],
    *,
    incumbent: Mapping[int, float],
    score: Callable[[list[BlockRequest]], list[Mapping[int, float]]],
    block: int,
    alpha: float,
    covariates: Mapping[Hashable, Mapping[int, float]] | None = None,
    seed: int = 0,
) -> dict[str, Any]:
    "Compare candidates against an incumbent using block scoring and early elimination."
    if not 0 < alpha < 1:
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    order = sorted(incumbent)
    random.Random(seed).shuffle(order)
    n = len(order)
    block = int(min(max(block, 2), n)) if n >= 2 else n
    blocks = [order[i : i + block] for i in range(0, n, block)]
    looks = max(len(blocks) - 1, 0)
    alpha_look = alpha / max(len(keys), 1) / max(looks, 1)
    lanes = [Lane(k, None if covariates is None else covariates[k]) for k in keys]
    for bi, ids in enumerate(blocks):
        live = [ln for ln in lanes if ln.eliminated_at is None]
        if not live:
            break
        results = score([(ln.key, list(ids)) for ln in live])
        for ln, got in zip(live, results, strict=True):
            ln.add(ids, [float(got[i]) - float(incumbent[i]) for i in ids], order[len(ln.ids) :])
            m = len(ln.z)
            if m >= 2 and bi < looks:
                se = math.sqrt(_var(ln.z) / m)
                ln.lcb = _mean(ln.z) - t_quantile(1.0 - alpha_look, m - 1) * se
                if ln.lcb > 0:
                    ln.eliminated_at = m
    scored = sum(len(ln.d) for ln in lanes)
    return {
        "candidates": {ln.key: ln.record() for ln in lanes},
        "settings": {
            "bound": "one-sided Student-t, Bonferroni over candidates and looks",
            "alpha": float(alpha),
            "alpha_per_look": alpha_look,
            "block": block,
            "looks": looks,
            "order_seed": seed,
            "cuped": covariates is not None,
        },
        "prompts_scored": scored,
        "prompts_full": n * len(keys),
    }
