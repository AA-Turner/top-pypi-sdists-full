# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compare a candidate allocation with a uniform allocation on held-out prompts."

from __future__ import annotations

import math
import random
from collections.abc import Callable
from typing import Any

from tkv.calibration.bit_allocation._racing import block_size, t_quantile

Alloc = dict[str, tuple[int, int]]

#: The minimum worthwhile gain of the mix over the best uniform, as a fraction
#: of the uniform's held-out divergence. A mix is served to buy fidelity at
#: equal bytes; its per-layer widths come from a model fitted on other
#: prompts, and a gain smaller than this does not pay for serving that model's
#: choice over the plain uniform. The decision is powered to resolve this
#: effect and no smaller, so a mix that has not shown it by the cap falls back
#: to uniform. Recorded with every decision.
MIN_RELATIVE_GAIN = 0.05


def _scores(backend, alloc: Alloc, ids: list[int] | None) -> dict[int, float]:
    "Return prompt-indexed divergence scores for the allocation."
    per_prompt = getattr(backend, "per_prompt", None)
    if callable(per_prompt):
        return per_prompt(alloc, ids)
    return {i: float(c[0]) for i, c in enumerate(backend.measure_components(alloc))}


def _rounding(backend, alloc: Alloc, ids: list[int] | None) -> dict[int, float]:
    "Return prompt-indexed rounding bounds for allocation scores."
    fn = getattr(backend, "per_prompt_rounding", None)
    if not callable(fn):
        raise TypeError(
            f"{type(backend).__name__} reports no per_prompt_rounding: the race against "
            f"uniform cannot tell a rounding-level difference from a real one without it"
        )
    return fn(alloc, ids)


def _signed(mix: float, uni: float, bound: float) -> float:
    """``mix - uni``, or exactly zero where it is within ``bound`` (the two
    scores' rounding bounds summed) plus the rounding of the subtraction."""
    from tkv.calibration._rounding import U

    d = mix - uni
    return 0.0 if abs(d) <= bound + U * abs(d) else d


def _mean(xs: list[float]) -> float:
    return math.fsum(xs) / len(xs)


def _sd(xs: list[float]) -> float:
    m = _mean(xs)
    return math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1))


#: Fewest looks a race takes at the data. The bound is Bonferroni-spent over
#: the looks, so more looks cost a little width per look; fewer let a clear
#: win or loss run far past the prompt where it was already decided.
MIN_LOOKS = 5

#: Fewest prompts a look adds. Each look spends part of alpha, so a look on a
#: handful of prompts buys a much wider bound than it saves in scoring.
MIN_BLOCK = 8


def _order(backend, mix: Alloc, seed: int) -> list[int]:
    "Return prompt IDs in a seeded order for the race."
    spec = getattr(backend, "spec", None)
    ids = [p.idx for p in spec.prompts] if spec is not None else sorted(_scores(backend, mix, None))
    random.Random(seed).shuffle(ids)
    return ids


def decide(
    backend,
    mix: Alloc,
    uniform: Alloc,
    *,
    alpha: float,
    min_relative_gain: float = MIN_RELATIVE_GAIN,
    seed: int = 0,
    futility: bool = False,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    "Compare uniform and mixed allocations, returning the race decision record."
    if not 0 < alpha < 1:
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    order = _order(backend, mix, seed)
    n = len(order)
    if n < 2:
        raise RuntimeError("the mix-vs-uniform decision needs at least two held-out prompts")
    timed = getattr(backend, "calls", None)
    cost = block_size(timed, n) if isinstance(timed, list) else None
    if cost is None and callable(getattr(backend, "per_prompt", None)):
        # Time one single-prompt score (kept: the race scores it first).
        backend.per_prompt(mix, [order[0]])
        cost = block_size(backend.calls, n)
    block = math.ceil(n / MIN_LOOKS)
    if cost:
        block = min(block, cost["block"])
    block = min(n, max(block, MIN_BLOCK))
    blocks = [order[i : i + block] for i in range(0, n, block)]
    alpha_look = alpha / (2 * len(blocks))
    q_plan = t_quantile(1.0 - alpha_look, n - 1)
    d: list[float] = []
    raw: list[float] = []
    uni: list[float] = []
    cap: int | None = None
    decision, lo, hi = "cap", None, None
    for look, ids in enumerate(blocks):
        mix_pp, mix_err = _scores(backend, mix, list(ids)), _rounding(backend, mix, list(ids))
        got, got_err = _scores(backend, uniform, list(ids)), _rounding(backend, uniform, list(ids))
        uni.extend(float(got[i]) for i in ids)
        raw.extend(float(mix_pp[i]) - float(got[i]) for i in ids)
        d.extend(
            _signed(float(mix_pp[i]), float(got[i]), float(mix_err[i]) + float(got_err[i]))
            for i in ids
        )
        m = len(d)
        if m < 2:
            continue
        sd = _sd(d)
        if not sd > 0:
            # No spread, no bound (module doc): score on.
            cap, lo, hi = n, None, None
            continue
        q = t_quantile(1.0 - alpha_look, m - 1)
        # Re-planned on every block from the variance measured so far, at the
        # quantile the bound would take on the whole basket.
        effect = min_relative_gain * _mean(uni)
        cap = n if not effect > 0 else min(n, max(m, math.ceil((q_plan * sd / effect) ** 2)))
        half = q * sd / math.sqrt(m)
        lo, hi = _mean(d) - half, _mean(d) + half
        if hi < 0:
            decision = "win"
            break
        if lo > 0:
            decision = "loss"
            break
        if futility and look >= 1 and _mean(d) >= 0:
            decision = "dissolved"
            break
        if m >= cap:
            break
    effect = min_relative_gain * _mean(uni)
    rec = {
        "uniform": list(next(iter(uniform.values()))),
        "vs_uniform_measured": _mean(raw),
        "vs_uniform_bound": None if lo is None else [lo, hi],
        "uniform_mean": _mean(uni),
        "effect": effect,
        "n_sign_free": sum(1 for x in d if x == 0.0),
        "decision": decision,
        "beats_uniform": decision == "win",
        "decisive": decision == "win" and hi is not None and hi < -effect,
        "n_used": len(d),
        "n_basket": n,
        "n_cap": cap,
        "block": block,
        "alpha": float(alpha),
        "min_relative_gain": float(min_relative_gain),
    }
    log(
        f"[vs uniform] K{rec['uniform'][0]}V{rec['uniform'][1]}: mix-uniform "
        f"{rec['vs_uniform_measured']:+.6f} on {len(d)}/{n} prompts (block {block}, cap "
        f"{cap}): {decision}{' (decisive)' if rec['decisive'] else ''}"
    )
    return rec
