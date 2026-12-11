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

#: Legacy v1 proxy (raw K/V L2 roundtrip MSE), kept for 2-tuple ``(K, V)`` captures
#: that do not supply queries ``Q``.
PROXY_V1 = {
    "name": "codec_roundtrip_sq_error",
    "version": 1,
    "definition": "mean over captured tokens of sum over (head, dim) of "
    "(roundtrip(x) - x)^2, tkv's served codec for the width in the store's basis",
}

#: The default proxy candidates are proposed from, recorded with the table.
#:
#: Zero-backward attention-output perturbation ``||Attn(Q, K_hat, V) - Attn(Q, K, V)||^2``
#: (and ``V_hat`` for V), evaluated strictly outside the active recent ring ``ring_len``.
#: Unlike raw K/V MSE, this weights K and V on the same output-norm scale and avoids
#: inverting V sensitivity across layers.
PROXY = {
    "name": "attn_out_sq_error",
    "version": 2,
    "definition": "mean over sampled query positions strictly outside ring_len of "
    "||Attn(Q, K_hat, V) - Attn(Q, K, V)||^2 (and V_hat for V), tkv's served codec "
    "for the width in the store's basis",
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


def capture(backend, rows: Sequence[Sequence[int]]) -> dict[str, tuple[Any, ...]]:
    "Capture layer (Q, K, V) or (K, V) activations from the backend."
    qkv_hook = getattr(backend, "capture_qkv", None)
    if callable(qkv_hook):
        return qkv_hook([list(r) for r in rows])
    hook = getattr(backend, "capture_kv", None)
    if not callable(hook):
        raise TypeError(
            f"{type(backend).__name__} has no capture_qkv/capture_kv hook, so the proxy has no "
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


def _attn_out_layer_costs(
    q: Any,
    k: Any,
    v: Any,
    *,
    mgr: Any,
    lid: str,
    ring_len: int,
    query_stride: int,
    scale: float | None,
    chunk: int,
) -> dict[str, dict[str, float]]:
    """Zero-backward attention-output perturbation ``||Attn(Q, K_hat, V) - Attn(Q, K, V)||^2``
    (and ``V_hat`` for V), evaluated strictly outside ``ring_len``."""
    import torch
    import torch.nn.functional as F

    total_len = int(k.shape[0])
    h_q = int(q.shape[1])
    h_kv = int(k.shape[1])
    d = int(k.shape[2])
    if h_q % h_kv != 0:
        raise ValueError(f"layer {lid}: query heads {h_q} not divisible by kv heads {h_kv}")
    gqa = h_q // h_kv
    attn_scale = float(scale) if scale is not None else 1.0 / math.sqrt(d)

    start_q = min(ring_len, max(0, total_len - 1)) if ring_len > 0 else 0
    stride = max(1, int(query_stride))
    q_positions = list(range(start_q, total_len, stride))
    if not q_positions:
        q_positions = [total_len - 1]

    device = k.device
    q_sub = q[q_positions]  # [Q, H_q, D]
    k_exp = k.repeat_interleave(gqa, dim=1)  # [T, H_q, D]
    v_exp = v.repeat_interleave(gqa, dim=1)  # [T, H_q, D]

    q_pos_t = torch.tensor(q_positions, device=device).unsqueeze(1)  # [Q, 1]
    kv_pos_t = torch.arange(total_len, device=device).unsqueeze(0)  # [1, T]
    causal_mask = kv_pos_t <= q_pos_t  # [Q, T]
    if ring_len > 0:
        # Strictly outside the active recent ring of width ring_len
        quant_mask = (kv_pos_t < (q_pos_t - ring_len + 1)) & causal_mask
    else:
        quant_mask = causal_mask

    logits_ref = torch.einsum("qhd,thd->hqt", q_sub, k_exp) * attn_scale
    logits_ref = logits_ref.masked_fill(~causal_mask.unsqueeze(0), float("-inf"))
    probs_ref = F.softmax(logits_ref, dim=-1)  # [H_q, Q, T]
    out_ref = torch.einsum("hqt,thd->qhd", probs_ref, v_exp)  # [Q, H_q, D]
    p_quant = probs_ref * quant_mask.unsqueeze(0)

    out_costs: dict[str, dict[str, float]] = {}
    for side, x_src in (("k", k), ("v", v)):
        row: dict[str, float] = {}
        for w in ALPHABET:
            codec = mgr._get_side_codec(lid, side.upper(), int(w))
            x_rt = torch.empty_like(x_src)
            for s in range(0, total_len, chunk):
                part = x_src[s : s + chunk].contiguous()
                x_rt[s : s + chunk] = codec.roundtrip(part).float().reshape(part.shape)
            if side == "k":
                k_rt_exp = x_rt.repeat_interleave(gqa, dim=1)
                logits_rt = torch.einsum("qhd,thd->hqt", q_sub, k_rt_exp) * attn_scale
                logits_hyb = torch.where(quant_mask.unsqueeze(0), logits_rt, logits_ref)
                logits_hyb = logits_hyb.masked_fill(~causal_mask.unsqueeze(0), float("-inf"))
                probs_hyb = F.softmax(logits_hyb, dim=-1)
                out_hyb = torch.einsum("hqt,thd->qhd", probs_hyb, v_exp)
            else:
                v_rt_exp = x_rt.repeat_interleave(gqa, dim=1)
                out_hyb = out_ref + torch.einsum("hqt,thd->qhd", p_quant, v_rt_exp - v_exp)
            d_out = (out_hyb - out_ref).reshape(len(q_positions), -1)
            row[str(w)] = float(d_out.pow(2).sum(dim=-1).mean().item())
        out_costs[side] = row
    return out_costs


def measure_proxy(
    store: dict,
    basis: str,
    captures: Mapping[str, tuple[Any, ...]],
    *,
    capture_meta: Mapping[str, Any],
    device: str = "cuda",
    chunk: int = 256,
    ring_len: int = 0,
    query_stride: int = 16,
    scale: float | None = None,
) -> dict:
    """Measure proxy costs for each served slot and width from captured activations.

    When ``captures[lid]`` is a 3-tuple ``(Q, K, V)``, computes the v2 zero-backward
    attention-output perturbation ``||Attn(Q, K_hat, V) - Attn(Q, K, V)||^2`` strictly
    outside ``ring_len`` (matching the active recent-ring width; pass ``ring_len=0``
    when the ring is disabled). When ``captures[lid]`` is a legacy 2-tuple ``(K, V)``,
    falls back to the v1 codec round-trip L2 MSE proxy.
    """
    import torch

    from tkv.bundle.parse import ServedCalibration
    from tkv.bundle.schema import layer_head_dim
    from tkv.calibration.mixed_drift_codec import _CodecManagerMixed
    from tkv.oscar import installed_table
    from tkv.runtime.calibration_store import install_basis

    if int(ring_len) < 0:
        raise ValueError(f"ring_len must be >= 0, got {ring_len}")
    require_alphabet(store, basis)
    served_lids = served_layers(store)
    missing = [lid for lid in served_lids if str(lid) not in captures]
    if missing:
        raise ValueError(f"the capture has no activations for served layers {missing}")
    sample_tuple = captures[str(served_lids[0])]
    has_q = len(sample_tuple) == 3
    if not all(len(captures[str(lid)]) == (3 if has_q else 2) for lid in served_lids):
        raise ValueError("captures must consistently provide either (Q, K, V) or (K, V) per layer")

    install_basis(store, basis)
    served = ServedCalibration(store=store, basis=basis)
    h = int(store["model"]["num_kv_heads"])
    managers: dict[int, Any] = {}
    costs: dict[str, dict[str, dict[str, float]]] = {}
    with torch.inference_mode():
        for lid in served_lids:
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
            if has_q:
                q_raw, k_raw, v_raw = captures[str(lid)]
                k_t = k_raw.to(device=device, dtype=torch.float32).reshape(-1, h, d)
                v_t = v_raw.to(device=device, dtype=torch.float32).reshape(-1, h, d)
                t_len = int(k_t.shape[0])
                q_t = q_raw.to(device=device, dtype=torch.float32).reshape(t_len, -1, d)
                costs[lid] = _attn_out_layer_costs(
                    q_t,
                    k_t,
                    v_t,
                    mgr=mgr,
                    lid=lid,
                    ring_len=int(ring_len),
                    query_stride=int(query_stride),
                    scale=scale,
                    chunk=chunk,
                )
            else:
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
    meta = dict(capture_meta)
    if has_q:
        meta["ring_len"] = int(ring_len)
        meta["query_stride"] = int(query_stride)
        return {**PROXY, "capture": meta, "costs": costs}
    return {**PROXY_V1, "capture": meta, "costs": costs}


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
    captures: Mapping[str, tuple[Any, ...]] | None = None,
    score_cache: str | None = None,
    device: str = "cuda",
    ring_len: int = 0,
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
            proxy = measure_proxy(
                store, basis, captures, capture_meta=meta, device=device, ring_len=ring_len
            )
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
    captures: Mapping[str, tuple[Any, ...]] | None = None,
    budgets: Sequence[float] = DEFAULT_BUDGETS,
    alpha: float = ALPHA,
    min_relative_gain: float = MIN_RELATIVE_GAIN,
    device: str = "cuda",
    ring_len: int = 0,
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
        proxy = measure_proxy(
            store, basis, captures, capture_meta=meta, device=device, ring_len=ring_len
        )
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
    "PROXY_V1",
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
