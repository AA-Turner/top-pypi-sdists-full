# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Calibrate and serve smart-mix allocations."

from __future__ import annotations

import hashlib
import json
import math
import random
import subprocess
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from tkv.bundle.schema import served_layers, widths_available
from tkv.calibration.backend import (
    METRIC,
    REFERENCE,
    ScoringSpec,
    SpecScorer,
    _tkv_version,
)
from tkv.calibration.bit_allocation._racing import t_quantile
from tkv.calibration.bit_allocation._vs_uniform import (
    MIN_BLOCK,
    MIN_LOOKS,
    MIN_RELATIVE_GAIN,
    decide,
)
from tkv.runtime.smartmix import (
    ALLOCATIONS_KEY,
    ALPHABET,
    WIN,
    UnracedBudget,
    allocation_violations,
    budget_key,
    candidates,
    decisive,
    fingerprint,
    uniform_pairs,
)

#: The proxy the candidates are proposed from, recorded with the table.
#:
#: It is a RECONSTRUCTION error, so it prices a width by how far the decoded
#: vector lands from the original and says nothing of how much that moves the
#: attention output; the race, not this number, is what judges a mix. That
#: gap is why :data:`tkv.runtime.smartmix.CANDIDATE_FLOORS` proposes a floor-3
#: candidate beside the full-range optimum, and why each verdict names the
#: proxy that proposed its candidates (``proxy`` and ``proxy_definition``).
PROXY = {
    "name": "codec_roundtrip_sq_error",
    "version": 1,
    "definition": "mean over captured tokens of sum over (head, dim) of "
    "(roundtrip(x) - x)^2, tkv's served codec for the width in the store's basis",
}

#: The budgets the offline ladder calibrates when none are named.
DEFAULT_BUDGETS = tuple(3.0 + 0.25 * i for i in range(13))

#: Two-sided error of the race against uniform.
ALPHA = 0.05

#: Two-sided error of a replicate: stricter, because it is the second look at
#: a mix already selected for looking good on the first.
REPLICATE_ALPHA = 0.01

#: Error of eliminating a uniform pair as worse than the leader. A pair
#: wrongly eliminated makes the reference weaker than the best uniform, which
#: would let a mix win that does not beat it, so this is strict.
UNIFORM_ALPHA = 0.01

SIDES = ("k", "v")

Alloc = dict[str, tuple[int, int]]


# ── 1. capture ──────────────────────────────────────────────────────────────


def capture(backend, rows: Sequence[Sequence[int]]) -> dict[str, tuple[Any, Any]]:
    "Capture layer K and V activations from the backend."
    hook = getattr(backend, "capture_kv", None)
    if not callable(hook):
        raise TypeError(
            f"{type(backend).__name__} has no capture_kv hook, so the proxy has no "
            f"activations to price widths on; implement it, or pass captures made elsewhere"
        )
    return hook([list(r) for r in rows])


def rows_sha256(rows: Iterable[Sequence[int]]) -> str:
    """sha256 of the capture prompts' token ids, in order."""
    doc = [list(map(int, r)) for r in rows]
    return hashlib.sha256(json.dumps(doc, separators=(",", ":")).encode()).hexdigest()


# ── 2. proxy ────────────────────────────────────────────────────────────────


def require_alphabet(store: Mapping, basis: str) -> None:
    "Require every served slot to support all allocation widths."
    gaps = [
        f"layer {lid} {side}: {sorted(set(ALPHABET) - set(widths_available(store, basis, lid, side)))}"
        for lid in served_layers(store)
        for side in SIDES
        if set(ALPHABET) - set(widths_available(store, basis, lid, side))
    ]
    if gaps:
        raise ValueError(
            f"basis {basis!r} cannot serve every width in {list(ALPHABET)} (missing "
            + "; ".join(gaps[:8])
            + "). Fit the full ladder (python -m tkv.auto_calibrate) before smart-mix."
        )


def measure_proxy(
    store: dict,
    basis: str,
    captures: Mapping[str, tuple[Any, Any]],
    *,
    capture_meta: Mapping[str, Any],
    device: str = "cuda",
    chunk: int = 256,
) -> dict:
    "Measure proxy costs for each served slot and width from captured activations."
    import torch

    from tkv.bundle.parse import ServedCalibration
    from tkv.bundle.schema import layer_head_dim
    from tkv.calibration.mixed_drift_codec import _CodecManagerMixed
    from tkv.oscar import installed_table
    from tkv.runtime.calibration_store import install_basis

    require_alphabet(store, basis)
    missing = [lid for lid in served_layers(store) if str(lid) not in captures]
    if missing:
        raise ValueError(f"the capture has no activations for served layers {missing}")
    install_basis(store, basis)
    served = ServedCalibration(store=store, basis=basis)
    h = int(store["model"]["num_kv_heads"])
    managers: dict[int, Any] = {}
    costs: dict[str, dict[str, dict[str, float]]] = {}
    with torch.inference_mode():
        for lid in served_layers(store):
            d = layer_head_dim(store, lid)
            if d not in managers:
                managers[d] = _CodecManagerMixed(
                    served=served,
                    oscar_table=installed_table(),
                    layer_modules={},
                    head_dim=d,
                    num_kv_heads=h,
                    device=device,
                )
            mgr = managers[d]
            costs[lid] = {}
            for side, x in zip(SIDES, captures[str(lid)], strict=True):
                x = x.to(device=device, dtype=torch.float32).reshape(-1, h, d)
                row: dict[str, float] = {}
                for w in ALPHABET:
                    codec = mgr._get_side_codec(lid, side.upper(), int(w))
                    err = 0.0
                    for s in range(0, x.shape[0], chunk):
                        part = x[s : s + chunk].contiguous()
                        rt = codec.roundtrip(part).float().reshape(part.shape)
                        err += float(((rt - part) ** 2).sum())
                    row[str(w)] = err / x.shape[0]
                costs[lid][side] = row
    return {**PROXY, "capture": dict(capture_meta), "costs": costs}


# ── 4. the race ─────────────────────────────────────────────────────────────


def _name(pair: Sequence[int]) -> str:
    return f"k{pair[0]}v{pair[1]}"


def _mean(xs: Sequence[float]) -> float:
    return math.fsum(xs) / len(xs)


def best_uniform(
    scorer: SpecScorer,
    layers: Sequence[str],
    pairs: Sequence[tuple[int, int]],
    *,
    alpha: float = UNIFORM_ALPHA,
    seed: int = 0,
    log: Callable[[str], None] = print,
) -> tuple[tuple[int, int], dict]:
    "Select the best-scoring uniform pair among the candidates."
    uni = {p: {lid: tuple(p) for lid in layers} for p in pairs}
    if len(pairs) == 1:
        return tuple(pairs[0]), {"pairs": [_name(pairs[0])], "eliminated": {}, "n_used": 0}
    order = [p.idx for p in scorer.spec.prompts]
    random.Random(seed).shuffle(order)
    n = len(order)
    block = min(n, max(MIN_BLOCK, math.ceil(n / MIN_LOOKS)))
    blocks = [order[i : i + block] for i in range(0, n, block)]
    alive = list(pairs)
    seen: list[int] = []
    scores: dict[tuple, dict[int, float]] = {p: {} for p in pairs}
    eliminated: dict[str, int] = {}
    for ids in blocks:
        seen += ids
        for p in alive:
            scores[p].update(scorer.per_prompt(uni[p], ids))
        if len(seen) < 2:
            continue
        leader = min(alive, key=lambda p: (_mean([scores[p][i] for i in seen]), p))
        a = alpha / (2 * len(blocks) * max(1, len(pairs) - 1))
        q = t_quantile(1.0 - a, len(seen) - 1)
        for p in [x for x in alive if x != leader]:
            d = [scores[p][i] - scores[leader][i] for i in seen]
            m = _mean(d)
            sd = math.sqrt(math.fsum((x - m) ** 2 for x in d) / (len(d) - 1))
            if sd > 0 and m - q * sd / math.sqrt(len(d)) > 0:
                alive.remove(p)
                eliminated[_name(p)] = len(seen)
        if len(alive) == 1:
            break
    best = min(alive, key=lambda p: (_mean([scores[p][i] for i in seen]), p))
    means = {_name(p): _mean([scores[p][i] for i in seen]) for p in alive}
    log(
        f"[allocations] best uniform {_name(best)} of {[_name(p) for p in pairs]} "
        f"on {len(seen)} prompts (eliminated {eliminated or 'none'})"
    )
    return tuple(best), {
        "pairs": [_name(p) for p in pairs],
        "eliminated": eliminated,
        "means": means,
        "n_used": len(seen),
    }


def race_budget(
    store: Mapping,
    basis: str,
    bpe: float,
    cands: Sequence[Mapping[str, Sequence[int]]],
    pairs: Sequence[tuple[int, int]],
    *,
    race: SpecScorer,
    replicate: SpecScorer,
    alpha: float = ALPHA,
    replicate_alpha: float = REPLICATE_ALPHA,
    min_relative_gain: float = MIN_RELATIVE_GAIN,
    log: Callable[[str], None] = print,
) -> tuple[str, dict]:
    "Race candidate allocations against uniform pairs and return the verdict."
    layers = served_layers(store)
    cands = [{str(lid): tuple(kv) for lid, kv in c.items()} for c in cands]
    pairs = [tuple(p) for p in pairs]
    key = fingerprint(cands, pairs)
    t0 = time.perf_counter()
    best, uni_rec = best_uniform(race, layers, pairs, log=log)
    uni: Alloc = {lid: best for lid in layers}
    t_uni = time.perf_counter() - t0
    records: list[dict[str, Any]] = [
        {"allocation": {lid: list(kv) for lid, kv in c.items()}, "race": None, "replicate": None}
        for c in cands
    ]
    chosen = None
    for i, c in enumerate(cands):
        rec = records[i]
        if c == uni:
            rec["race"] = {"decision": "is uniform"}
            continue
        rec["race"] = decide(
            race, c, uni, alpha=alpha, min_relative_gain=min_relative_gain, log=log
        )
        if rec["race"]["decision"] != WIN:
            continue
        if decisive(rec["race"]):
            chosen = i
            break
        rec["replicate"] = decide(
            replicate,
            c,
            uni,
            alpha=replicate_alpha,
            min_relative_gain=min_relative_gain,
            futility=True,
            log=log,
        )
        if rec["replicate"]["decision"] == WIN:
            chosen = i
            break
    served = uni if chosen is None else cands[chosen]
    log(
        f"[allocations] {bpe:g} bpe: "
        + (
            f"uniform {_name(best)}"
            if chosen is None
            else f"candidate {chosen} (mix - uniform "
            f"{records[chosen]['race']['vs_uniform_measured']:+.6f}"
            + (
                ", decisive)"
                if records[chosen]["replicate"] is None
                else f", replicated {records[chosen]['replicate']['vs_uniform_measured']:+.6f})"
            )
        )
    )
    return key, {
        "bpe": [float(bpe)],
        "candidates": records,
        "uniform_pairs": [list(p) for p in pairs],
        "uniform": list(best),
        "uniform_selection": uni_rec,
        "chosen": chosen,
        "allocation": {lid: list(served[lid]) for lid in layers},
        "is_uniform": len(set(served.values())) == 1,
        "proxy": {k: PROXY[k] for k in ("name", "version")},
        # Optional, informational: which error produced the candidates raced.
        "proxy_definition": PROXY["definition"],
        "objective": f"{METRIC}; reference: {REFERENCE}",
        "alpha": float(alpha),
        "replicate_alpha": float(replicate_alpha),
        "min_relative_gain": float(min_relative_gain),
        "race_spec_sha256": race.spec.prompt_set_sha256,
        "replicate_spec_sha256": replicate.spec.prompt_set_sha256,
        "n_race_prompts": len(race.spec.prompts),
        "n_replicate_prompts": len(replicate.spec.prompts),
        "engine": getattr(race.backend, "name", type(race.backend).__name__),
        "tkv": _tkv_version(),
        "seconds": {"uniform": round(t_uni, 2), "total": round(time.perf_counter() - t0, 2)},
    }


# ── shared plumbing ─────────────────────────────────────────────────────────


def _tree_sha() -> str:
    """The turbo-attn commit this ran on, or the package version when it is
    not a git checkout (an installed wheel)."""
    here = Path(__file__).resolve().parent
    try:
        out = subprocess.run(
            ["git", "-C", str(here), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        return out.stdout.strip()
    except Exception:
        return f"turbo-attn {_tkv_version()}"


def check_disjoint(**sets: Iterable[Sequence[int]]) -> None:
    "Require the supplied prompt sets to be disjoint."
    names = list(sets)
    got = {n: {tuple(x) for x in s} for n, s in sets.items()}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            shared = got[a] & got[b]
            if shared:
                raise ValueError(f"the {a} and {b} prompts share {len(shared)} prompt(s)")


class _Timed:
    """A backend whose switches and scores are timed by what they served:
    the reference, a uniform, or a mix. Everything else passes through."""

    def __init__(self, backend):
        self._b = backend
        self.name = getattr(backend, "name", type(backend).__name__)
        self.seconds = {"switch": 0.0, "reference": 0.0, "uniform": 0.0, "mix": 0.0}
        self._kind = "reference"

    def __getattr__(self, attr):
        return getattr(self._b, attr)

    def apply(self, allocation) -> None:
        t0 = time.perf_counter()
        self._b.apply(allocation)
        self.seconds["switch"] += time.perf_counter() - t0
        if allocation is None:
            self._kind = "reference"
        else:
            self._kind = "uniform" if len({(k, v) for _, k, v in allocation.layers}) == 1 else "mix"

    def score(self, spec):
        t0 = time.perf_counter()
        try:
            return self._b.score(spec)
        finally:
            self.seconds[self._kind] += time.perf_counter() - t0


# ── the live path: one budget ───────────────────────────────────────────────


def serve_budget(
    backend,
    store: dict,
    path: str,
    basis: str,
    bpe: float,
    *,
    race_spec: ScoringSpec,
    replicate_spec: ScoringSpec,
    capture_rows: Sequence[Sequence[int]] | None = None,
    captures: Mapping[str, tuple[Any, Any]] | None = None,
    score_cache: str | None = None,
    device: str = "cuda",
    log: Callable[[str], None] = print,
) -> tuple[Any, dict]:
    "Calibrate or retrieve a budget allocation for a live engine."
    from tkv.runtime.smartmix import record_local_proxy, record_local_verdict, solve_allocation

    t0 = time.perf_counter()
    report: dict[str, Any] = {"bpe": float(bpe), "hit": True, "seconds": {}}
    try:
        return solve_allocation(store, bpe, basis=basis, path=path), report
    except UnracedBudget as miss:
        report["hit"] = False
        if miss.needs_proxy:
            t1 = time.perf_counter()
            if captures is None:
                if not capture_rows:
                    raise
                captures = capture(backend, capture_rows)
                meta = {
                    "n_prompts": len(capture_rows),
                    "tokens": sum(len(r) for r in capture_rows),
                    "prompt_set_sha256": rows_sha256(capture_rows),
                }
            else:
                any_k = next(iter(captures.values()))[0]
                meta = {"tokens": int(any_k.shape[0]), "source": "the boot's own capture"}
            report["seconds"]["capture"] = round(time.perf_counter() - t1, 2)
            t1 = time.perf_counter()
            proxy = measure_proxy(store, basis, captures, capture_meta=meta, device=device)
            record_local_proxy(store, path, basis, proxy)
            report["seconds"]["proxy"] = round(time.perf_counter() - t1, 2)
            cands = [c for c, _ in candidates(store, basis, bpe, path=path)]
            pairs = uniform_pairs(store, bpe)
        else:
            cands, pairs = miss.candidates, miss.uniform_pairs
    try:
        return solve_allocation(store, bpe, basis=basis, path=path), report
    except UnracedBudget:
        pass
    check_disjoint(
        capture=list(capture_rows or []),
        race=[p.prompt_ids for p in race_spec.prompts],
        replicate=[p.prompt_ids for p in replicate_spec.prompts],
    )
    timed = _Timed(backend)
    race = SpecScorer(timed, race_spec, cache_dir=score_cache)
    replicate = SpecScorer(timed, replicate_spec, cache_dir=score_cache)
    key, verdict = race_budget(
        store, basis, bpe, cands, pairs, race=race, replicate=replicate, log=log
    )
    record_local_verdict(store, path, basis, key, verdict)
    report["seconds"].update({k: round(v, 2) for k, v in timed.seconds.items()})
    report["verdict"] = key
    report["seconds"]["total"] = round(time.perf_counter() - t0, 2)
    log(f"[allocations] {bpe:g} bpe calibrated live: {report['seconds']}")
    return solve_allocation(store, bpe, basis=basis, path=path), report


# ── the offline ladder ──────────────────────────────────────────────────────


def calibrate_allocations(
    backend,
    store: dict,
    basis: str,
    *,
    race_spec: ScoringSpec,
    replicate_spec: ScoringSpec,
    capture_rows: Sequence[Sequence[int]] | None = None,
    captures: Mapping[str, tuple[Any, Any]] | None = None,
    budgets: Sequence[float] = DEFAULT_BUDGETS,
    alpha: float = ALPHA,
    min_relative_gain: float = MIN_RELATIVE_GAIN,
    device: str = "cuda",
    score_cache: str | None = None,
    provenance_extra: Mapping[str, Any] | None = None,
    log: Callable[[str], None] = print,
) -> dict:
    "Build and validate an allocation table for the specified basis and budgets."
    check_disjoint(
        capture=list(capture_rows or []),
        race=[p.prompt_ids for p in race_spec.prompts],
        replicate=[p.prompt_ids for p in replicate_spec.prompts],
    )
    old = (store.get(ALLOCATIONS_KEY) or {}).get(basis) or {}
    proxy = old.get("proxy")
    if proxy is None:
        if captures is None:
            if not capture_rows:
                raise ValueError("the store has no proxy table: give capture_rows= or captures=")
            captures = capture(backend, capture_rows)
            meta = {
                "n_prompts": len(capture_rows),
                "tokens": sum(len(r) for r in capture_rows),
                "prompt_set_sha256": rows_sha256(capture_rows),
            }
        else:
            any_k = next(iter(captures.values()))[0]
            meta = {"tokens": int(any_k.shape[0]), "source": "supplied by the caller"}
        meta.update(dict((provenance_extra or {}).get("capture") or {}))
        proxy = measure_proxy(store, basis, captures, capture_meta=meta, device=device)
        log(f"[allocations] proxy measured over {len(proxy['costs'])} layers")
    table = {
        "proxy": proxy,
        "verdicts": dict(old.get("verdicts") or {}),
        "provenance": {
            "engine": getattr(backend, "name", type(backend).__name__),
            "tkv": {"version": _tkv_version(), "tree_sha": _tree_sha()},
            **{k: v for k, v in (provenance_extra or {}).items() if k != "capture"},
        },
    }
    trial = {**store, ALLOCATIONS_KEY: {**(store.get(ALLOCATIONS_KEY) or {}), basis: table}}
    race = SpecScorer(backend, race_spec, cache_dir=score_cache)
    replicate = SpecScorer(backend, replicate_spec, cache_dir=score_cache)
    for bpe in sorted(float(b) for b in budgets):
        cands = [c for c, _ in candidates(trial, basis, bpe)]
        pairs = uniform_pairs(trial, bpe)
        if not cands or not pairs:
            log(f"[allocations] {bpe:g} bpe: nothing over widths 2-8 fits, not calibrated")
            continue
        key = fingerprint(cands, pairs)
        if key in table["verdicts"]:
            v = table["verdicts"][key]
            v["bpe"] = sorted({*v.get("bpe", []), float(bpe)})
            log(f"[allocations] {bpe:g} bpe: same candidates as {budget_key(v['bpe'][0])}, reused")
            continue
        key, verdict = race_budget(
            trial,
            basis,
            bpe,
            cands,
            pairs,
            race=race,
            replicate=replicate,
            alpha=alpha,
            min_relative_gain=min_relative_gain,
            log=log,
        )
        table["verdicts"][key] = verdict
    problems = allocation_violations(trial, basis)
    if problems:
        raise RuntimeError(
            "the calibrated allocation table does not validate:\n  " + "\n  ".join(problems[:20])
        )
    return table


__all__ = [
    "ALPHA",
    "DEFAULT_BUDGETS",
    "PROXY",
    "REPLICATE_ALPHA",
    "UNIFORM_ALPHA",
    "best_uniform",
    "calibrate_allocations",
    "capture",
    "check_disjoint",
    "measure_proxy",
    "race_budget",
    "require_alphabet",
    "rows_sha256",
    "serve_budget",
]
