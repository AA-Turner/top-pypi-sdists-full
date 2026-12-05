"""Fit a shared VQ2 codebook and identify layers that need overrides."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import torch

from tkv.calibrate_online import CENTROID_GRID, fp16_grid
from tkv.calibration._centroid_fit import _extract_kv
from tkv.calibration._corpus import build_corpus_tokens
from tkv.calibration.calibrate_centroids import get_kv_cache_layers
from tkv.codec import TkvCodec
from tkv.core import check_vq2_bit_width, vq2_num_centroids

# --- Threshold -------------------------------------------------------------
#
# The line must sit strictly inside the gap between the worst non-outlier
# layer and the mildest genuine outlier. Set it too high and the reference
# search in `pick_reference_and_overrides` dodges a real outlier by picking
# whichever reference happens to score that layer just under the line, and the
# bundle ships a measurably worse codebook silently; set it too low and it
# merely costs an extra per-layer override entry, which is the cheap
# direction. `test_tight_margin_outlier_needs_threshold_inside_the_real_gap`
# in tests/test_vq2_universal.py pins the window.
DEFAULT_OUTLIER_THRESHOLD_PCT = 5.5

DEFAULT_N_CENTROIDS = 256
DEFAULT_GROUP = 2
DEFAULT_TRAIN_FRAC = 0.8
DEFAULT_KMEANS_ITERS = 60
DEFAULT_SEED = 0
#: Subsample cap for the k-means TRAIN fit (not the split itself, which still
#: sees the full row set): Lloyd on a few hundred thousand real pairs
#: converges to the same 2-D codebook as fitting on millions, at a fraction of
#: the per-iteration cost.
DEFAULT_FIT_SAMPLE_CAP = 400_000
#: Subsample cap for held-out MSE evaluation (both own-test and cross-layer).
#: The sample only has to resolve a 2-D MSE finely enough that the
#: universal-vs-override decision, taken at a multi-percent degradation
#: threshold, is not sampling noise -- far short of scoring every held-out
#: pair.
DEFAULT_EVAL_SAMPLE_CAP = 100_000


def log(*a):
    print(*a, flush=True)


# --- Capture ----------------------------------------------------------------


def capture_kv_activations(
    model_path: str,
    kv_layers: list[tuple[int, str]],
    *,
    corpora: list[str] = ("c4",),
    num_runs: int = 3,
    num_tokens: int = 4096,
    device: str = "cuda",
) -> dict[int, dict[str, torch.Tensor]]:
    "Capture and return per-layer key and value activations."
    from transformers import AutoModelForCausalLM, AutoTokenizer

    dev = torch.device(device if torch.cuda.is_available() else "cpu")
    tok = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_path, dtype=torch.bfloat16, trust_remote_code=True
    )
    model.eval().to(dev)
    input_device = next(model.get_input_embeddings().parameters()).device
    max_pos = getattr(model.config, "max_position_embeddings", 8192)

    captured_k: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    captured_v: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    for run_idx in range(num_runs):
        ids = build_corpus_tokens(
            tok, corpora=list(corpora), n_tokens_total=num_tokens, seed=run_idx
        )
        ids = ids.to(input_device)
        if ids.shape[1] > max_pos:
            ids = ids[:, :max_pos]
        log(f"capture run {run_idx + 1}/{num_runs}: {ids.shape[1]} real tokens")
        with torch.inference_mode():
            out = model(ids, use_cache=True)
        key_cache, value_cache = _extract_kv(out.past_key_values)
        for layer_idx, _ in kv_layers:
            if layer_idx not in key_cache:
                continue
            k = key_cache[layer_idx].detach().float().squeeze(0).permute(1, 0, 2).contiguous().cpu()
            v = (
                value_cache[layer_idx]
                .detach()
                .float()
                .squeeze(0)
                .permute(1, 0, 2)
                .contiguous()
                .cpu()
            )
            captured_k[layer_idx].append(k.reshape(-1, k.shape[-1]))
            captured_v[layer_idx].append(v.reshape(-1, v.shape[-1]))
        del out, key_cache, value_cache
        if dev.type == "cuda":
            torch.cuda.empty_cache()
    del model
    if dev.type == "cuda":
        torch.cuda.empty_cache()

    out_acts: dict[int, dict[str, torch.Tensor]] = {}
    for layer_idx, _ in kv_layers:
        if not captured_k[layer_idx]:
            raise RuntimeError(
                f"vq2_universal: capture produced nothing for layer {layer_idx}. "
                f"Check get_kv_cache_layers() topology against the model's real "
                f"past_key_values indexing (same failure mode "
                f"calibrate_centroids._refuse_incomplete_capture guards against)."
            )
        out_acts[layer_idx] = {
            "k": torch.cat(captured_k[layer_idx], dim=0),
            "v": torch.cat(captured_v[layer_idx], dim=0),
        }
    return out_acts


def load_captured_activations(
    capture_dir: str | Path, kv_layers: list[tuple[int, str]]
) -> dict[int, dict[str, torch.Tensor]]:
    "Load per-layer key and value activations from disk."
    capture_dir = Path(capture_dir)
    out_acts: dict[int, dict[str, torch.Tensor]] = {}
    for layer_idx, _ in kv_layers:
        p = capture_dir / f"layer_{layer_idx:02d}.pt"
        if not p.exists():
            raise FileNotFoundError(
                f"vq2_universal: no capture file for KV-bearing layer {layer_idx} "
                f"at {p}. This model's real full_attention/KV layer list is "
                f"{[i for i, _ in kv_layers]} -- a capture directory must carry "
                f"every one of them."
            )
        d = torch.load(p, map_location="cpu")
        out_acts[layer_idx] = {"k": d["k"].float(), "v": d["v"].float()}
    return out_acts


# --- Scale/rotate/pair representation --------------------------------------


@dataclass
class RotatedRep:
    "Per-layer rotated representation with row structure preserved."

    U: torch.Tensor  # (N, pd) unit-L2-normalized, WHT-rotated
    Rot: torch.Tensor  # (N, pd) == U * n2 (pre-normalization magnitude)
    n2: torch.Tensor  # (N, 1)
    pd: int
    group: int

    def pairs(self, U: torch.Tensor | None = None) -> torch.Tensor:
        u = U if U is not None else self.U
        return u.reshape(-1, self.pd // self.group, self.group).reshape(-1, self.group)


def rotate_and_pair(
    x_raw: torch.Tensor,
    per_channel_scale: torch.Tensor,
    R_fwd: torch.Tensor,
    *,
    group: int = DEFAULT_GROUP,
    num_heads: int | None = None,
) -> RotatedRep:
    "Scale, normalize, rotate, and pair activation rows."
    xf = x_raw.float() * (1.0 / per_channel_scale).view(1, -1)
    n2 = xf.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    u = xf / n2
    if R_fwd.dim() == 3:
        # EXPERIMENTAL OSCAR: one rotation per KV head. Capture flattens
        # (tokens, heads) row-major, so row i belongs to head i % num_heads
        # and a (-1, H, pd) view recovers head identity exactly.
        if num_heads is None:
            raise ValueError("per-head R_fwd requires num_heads")
        U = torch.einsum("nhd,hde->nhe", u.view(-1, num_heads, u.shape[-1]), R_fwd).reshape(u.shape)
    else:
        U = torch.matmul(u, R_fwd)  # already unit-norm as a whole row
    Rot = U * n2
    return RotatedRep(U=U, Rot=Rot, n2=n2, pd=U.shape[1], group=group)


def row_train_test_split(
    rep: RotatedRep, train_frac: float, seed: int
) -> tuple[RotatedRep, RotatedRep]:
    "Split a rotated representation into train and test rows."
    n = rep.U.shape[0]
    g = torch.Generator().manual_seed(seed)
    perm = torch.randperm(n, generator=g)
    ntr = int(n * train_frac)
    tr_idx, te_idx = perm[:ntr], perm[ntr:]
    train = RotatedRep(
        U=rep.U[tr_idx], Rot=rep.Rot[tr_idx], n2=rep.n2[tr_idx], pd=rep.pd, group=rep.group
    )
    test = RotatedRep(
        U=rep.U[te_idx], Rot=rep.Rot[te_idx], n2=rep.n2[te_idx], pd=rep.pd, group=rep.group
    )
    return train, test


def subsample_rep(rep: RotatedRep, cap: int, seed: int) -> RotatedRep:
    "Subsample a rotated representation to at most the specified number of rows."
    n = rep.U.shape[0]
    if n <= cap:
        return rep
    g = torch.Generator().manual_seed(seed)
    idx = torch.randperm(n, generator=g)[:cap]
    return RotatedRep(U=rep.U[idx], Rot=rep.Rot[idx], n2=rep.n2[idx], pd=rep.pd, group=rep.group)


# --- k-means (group-2 vector quantization) ---------------------------------


def _nearest_centroid_sqdist(xb: torch.Tensor, centroids: torch.Tensor) -> torch.Tensor:
    "Assign points to the nearest centroid using squared L2 distance."
    c_sqnorm = (centroids * centroids).sum(1)
    d2 = c_sqnorm.unsqueeze(0) - 2.0 * (xb @ centroids.T)
    return d2.argmin(dim=1)


#: Compiled once per distinct (N, K) shape and reused for every Lloyd
#: iteration and every (layer, side) that fits the same bit width -- the
#: E-step's per-iteration cost is dominated by materializing and re-reading
#: the (N, K) distance matrix, not by its arithmetic (tiny at G=2), so fusing
#: the combine-and-argmin into one kernel removes that extra read+write pass.
_nearest_centroid_compiled = torch.compile(_nearest_centroid_sqdist, dynamic=False)


def _assign_nearest(xb: torch.Tensor, centroids: torch.Tensor) -> torch.Tensor:
    "Assign points to their nearest centroids."
    if xb.is_cuda:
        try:
            return _nearest_centroid_compiled(xb, centroids)
        except Exception:
            pass
    return _nearest_centroid_sqdist(xb, centroids)


def kmeans_fit(
    pairs: torch.Tensor,
    k: int = DEFAULT_N_CENTROIDS,
    iters: int = DEFAULT_KMEANS_ITERS,
    seed: int = 0,
    device: torch.device | None = None,
    grid: str | None = CENTROID_GRID,
) -> torch.Tensor:
    """Standard vector k-means (Lloyd) on (N, G) data with kmeans++ init and
    dead-centroid reseeding from the farthest current points.

    With ``grid="fp16"`` (the default) the converged codebook is projected onto
    fp16 values and k-means continues on that grid, each M-step's means rounded
    to fp16, until it is a fixed point (or ``iters`` steps). The decode stages a
    vq2 codebook as fp16 pairs, so a codebook on the grid is served exactly
    rather than rounded at load; compress and decode then agree on every entry.
    """
    if grid not in (None, "fp16"):
        raise ValueError(f"grid must be None or 'fp16', got {grid!r}")
    device = device or (torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu"))
    x = pairs.to(device=device, dtype=torch.float32)
    n = x.shape[0]
    g = torch.Generator(device="cpu").manual_seed(seed)

    pool_n = min(n, 20000)
    pool_idx = torch.randperm(n, generator=g)[:pool_n]
    pool = x[pool_idx.to(device)]
    centroids = torch.empty((k, x.shape[1]), device=device, dtype=torch.float32)
    first = torch.randint(0, pool.shape[0], (1,), generator=g).item()
    centroids[0] = pool[first]
    d2 = ((pool - centroids[0]) ** 2).sum(-1)
    for i in range(1, k):
        probs = (d2 / d2.sum().clamp_min(1e-30)).cpu()
        idx = torch.multinomial(probs, 1, generator=g).item()
        centroids[i] = pool[idx]
        newd2 = ((pool - centroids[i]) ** 2).sum(-1)
        d2 = torch.minimum(d2, newd2)

    chunk = 2_000_000

    def kmeans_step(centroids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        sums = torch.zeros((k, x.shape[1]), device=device, dtype=torch.float64)
        counts = torch.zeros(k, device=device, dtype=torch.float64)
        for start in range(0, n, chunk):
            xb = x[start : start + chunk]
            assign = _assign_nearest(xb, centroids)
            sums.index_add_(0, assign, xb.double())
            counts.index_add_(
                0, assign, torch.ones(xb.shape[0], device=device, dtype=torch.float64)
            )
        empty = counts == 0
        new_centroids = torch.where(
            empty.unsqueeze(-1), centroids.double(), sums / counts.clamp_min(1).unsqueeze(-1)
        ).float()
        return new_centroids, empty

    for _it in range(iters):
        new_centroids, empty = kmeans_step(centroids)
        shift = (new_centroids - centroids).abs().max().item()
        centroids = new_centroids
        if empty.any():
            xb = x[:chunk]
            c_sqnorm = (centroids * centroids).sum(1)
            dist = (c_sqnorm.unsqueeze(0) - 2.0 * (xb @ centroids.T)).min(dim=1).values
            n_dead = int(empty.sum().item())
            worst = torch.topk(dist, min(n_dead, xb.shape[0])).indices
            centroids[empty] = xb[worst[:n_dead]]
        if shift < 1e-7:
            break
    if grid == "fp16":
        centroids = fp16_grid(centroids)
        for _it in range(iters):
            new_centroids = fp16_grid(kmeans_step(centroids)[0])
            if torch.equal(new_centroids, centroids):
                break
            centroids = new_centroids
    return centroids.cpu()


def mse_with_codebook(
    rep_test: RotatedRep, centroids: torch.Tensor, *, norm_correct: bool
) -> float:
    "Compute held-out reconstruction MSE using a codebook."
    device = centroids.device if centroids.is_cuda else torch.device("cpu")
    U = rep_test.U.to(device)
    pairs = rep_test.pairs(U)
    C = centroids.to(device=device, dtype=torch.float32)
    cn = (C * C).sum(1)
    chunk = 2_000_000
    idx = torch.empty(pairs.shape[0], dtype=torch.long, device=device)
    for start in range(0, pairs.shape[0], chunk):
        p = pairs[start : start + chunk]
        d = cn.unsqueeze(0) - 2.0 * (p @ C.T)
        idx[start : start + chunk] = d.argmin(dim=1)
    rec = C[idx].reshape(-1, rep_test.pd)
    if norm_correct:
        rec = rec / rec.norm(dim=-1, keepdim=True).clamp_min(1e-10)
    rec = rec * rep_test.n2.to(device)
    err = rec - rep_test.Rot.to(device)
    return float((err**2).mean())


# --- Per-model cross-layer matrix -------------------------------------------


@dataclass
class LayerFit:
    own_centroids: torch.Tensor
    own_test_mse: float


def fit_all_layers(
    activations: dict[int, dict[str, torch.Tensor]],
    kv_layers: list[tuple[int, str]],
    per_channel_scales: dict[str, dict[str, list[float]]],
    head_dim: int,
    *,
    group: int = DEFAULT_GROUP,
    train_frac: float = DEFAULT_TRAIN_FRAC,
    n_centroids: int = DEFAULT_N_CENTROIDS,
    kmeans_iters: int = DEFAULT_KMEANS_ITERS,
    seed: int = DEFAULT_SEED,
    device: torch.device | None = None,
    fit_sample_cap: int = DEFAULT_FIT_SAMPLE_CAP,
    eval_sample_cap: int = DEFAULT_EVAL_SAMPLE_CAP,
) -> tuple[dict[str, dict[int, LayerFit]], dict[str, dict[int, RotatedRep]]]:
    "Fit each layer's key and value codebooks and return held-out representations."
    fits: dict[str, dict[int, LayerFit]] = {"k": {}, "v": {}}
    test_reps: dict[str, dict[int, RotatedRep]] = {"k": {}, "v": {}}
    codec_cache: dict[int, TkvCodec] = {}

    def _codec(bw_for_R: int) -> TkvCodec:
        if bw_for_R not in codec_cache:
            codec_cache[bw_for_R] = TkvCodec(
                head_dim=head_dim, bit_width=bw_for_R, seed=42, device="cpu"
            )
        return codec_cache[bw_for_R]

    # The basis being fit in: the store's basis, installed by the caller
    # (tkv.runtime.calibration_store.install_basis). Nothing else in the fit
    # changes -- same k-means, same splits, same caps -- so the rotation is the
    # only variable between bases.
    from tkv.oscar import installed_table

    _oscar = installed_table()
    if _oscar is not None:
        log(f"EXPERIMENTAL: fitting against OSCAR rotation ({_oscar.meta.get('source')})")

    for side in ("k", "v"):
        nc = side == "k"
        R_default = getattr(_codec(4), f"{side}_R_fwd").float()
        for layer_idx, _ in kv_layers:
            x_raw = activations[layer_idx][side]
            s_c = torch.tensor(per_channel_scales[side][str(layer_idx)], dtype=torch.float32)
            R_fwd, n_h = R_default, None
            if _oscar is not None and _oscar.has(layer_idx, side):
                R_fwd = _oscar.r_fwd(layer_idx, side, "cpu")
                n_h = R_fwd.shape[0]
            rep = rotate_and_pair(x_raw, s_c, R_fwd, group=group, num_heads=n_h)
            lseed = seed + layer_idx + (0 if side == "k" else 10_000)
            # fit_sample_cap/eval_sample_cap are PAIR-count budgets -- convert
            # to a row cap via pairs-per-row so a 256-head_dim model doesn't
            # silently get 2x the intended pairs.
            pairs_per_row = max(1, rep.pd // group)
            row_fit_cap = max(n_centroids, fit_sample_cap // pairs_per_row)
            row_eval_cap = max(1, eval_sample_cap // pairs_per_row)
            train, test = row_train_test_split(rep, train_frac, lseed)
            train = subsample_rep(train, row_fit_cap, lseed + 1)
            test_eval = subsample_rep(test, row_eval_cap, lseed + 2)
            cents = kmeans_fit(
                train.pairs(), k=n_centroids, iters=kmeans_iters, seed=lseed, device=device
            )
            own_mse = mse_with_codebook(test_eval, cents, norm_correct=nc)
            fits[side][layer_idx] = LayerFit(own_centroids=cents, own_test_mse=own_mse)
            test_reps[side][layer_idx] = test_eval
            log(f"{side} layer {layer_idx:>3}: own held-out MSE = {own_mse:.6e}")
    return fits, test_reps


def cross_layer_matrix(
    fits: dict[int, LayerFit],
    test_reps: dict[int, RotatedRep],
    kv_layers: list[tuple[int, str]],
    *,
    norm_correct: bool,
) -> dict[int, dict[int, float]]:
    "Compute cross-layer held-out MSEs for applying each layer's codebook."
    layer_ids = [i for i, _ in kv_layers]
    cross: dict[int, dict[int, float]] = {a: {} for a in layer_ids}
    for a in layer_ids:
        cents_a = fits[a].own_centroids
        for b in layer_ids:
            if b == a:
                continue
            cross[a][b] = mse_with_codebook(test_reps[b], cents_a, norm_correct=norm_correct)
    return cross


# --- Universal-vs-override decision -----------------------------------------


@dataclass
class SideDecision:
    reference_layer: int
    overrides: list[int]
    evidence: list[dict]  # one row per (layer), with own_mse/universal_mse/degradation_pct/decision


def pick_reference_and_overrides(
    own_mse: dict[int, float],
    cross_mse: dict[int, dict[int, float]],
    layers: list[int],
    *,
    threshold_pct: float = DEFAULT_OUTLIER_THRESHOLD_PCT,
) -> SideDecision:
    "Choose a reference layer and identify layers needing codebook overrides."
    if len(layers) < 2:
        return SideDecision(reference_layer=layers[0], overrides=[], evidence=[])

    median_idx = statistics.median_low(layers)
    best: tuple | None = None
    best_ref = None
    for ref in layers:
        degr = {
            b: (cross_mse[ref][b] - own_mse[b]) / own_mse[b] * 100.0 for b in layers if b != ref
        }
        overrides = sorted(b for b, d in degr.items() if d > threshold_pct)
        residual_max = max((d for b, d in degr.items() if b not in overrides), default=0.0)
        key = (len(overrides), residual_max, abs(ref - median_idx))
        if best is None or key < best:
            best = key
            best_ref = ref
    ref = best_ref
    degr = {b: (cross_mse[ref][b] - own_mse[b]) / own_mse[b] * 100.0 for b in layers if b != ref}
    overrides = sorted(b for b, d in degr.items() if d > threshold_pct)

    evidence = []
    for layer in layers:
        if layer == ref:
            evidence.append(
                dict(
                    layer=layer,
                    own_mse=own_mse[layer],
                    universal_mse=own_mse[layer],
                    degradation_pct=0.0,
                    decision="reference",
                )
            )
            continue
        d = degr[layer]
        evidence.append(
            dict(
                layer=layer,
                own_mse=own_mse[layer],
                universal_mse=cross_mse[ref][layer],
                degradation_pct=d,
                decision="override" if layer in overrides else "universal",
            )
        )
    evidence.sort(key=lambda r: r["layer"])
    return SideDecision(reference_layer=ref, overrides=overrides, evidence=evidence)


def analyze_model(
    fits: dict[str, dict[int, LayerFit]],
    cross: dict[str, dict[int, dict[int, float]]],
    kv_layers: list[tuple[int, str]],
    *,
    threshold_pct: float = DEFAULT_OUTLIER_THRESHOLD_PCT,
) -> dict[str, SideDecision]:
    layer_ids = [i for i, _ in kv_layers]
    out = {}
    for side in ("k", "v"):
        own_mse = {i: fits[side][i].own_test_mse for i in layer_ids}
        out[side] = pick_reference_and_overrides(
            own_mse, cross[side], layer_ids, threshold_pct=threshold_pct
        )
    return out


# --- Legacy-probe adapter (for validating against already-computed data) ---


def analyze_from_precomputed_matrix(
    own_mse: dict[str, dict[int, float]],
    cross_mse: dict[str, dict[str, dict[int, dict[int, float]]]],
    layers: list[int],
    *,
    threshold_pct: float = DEFAULT_OUTLIER_THRESHOLD_PCT,
) -> dict[str, SideDecision]:
    "Analyze precomputed cross-layer MSE data to select references and overrides."
    out = {}
    for side in ("k", "v"):
        out[side] = pick_reference_and_overrides(
            own_mse[side], cross_mse[side], layers, threshold_pct=threshold_pct
        )
    return out


def load_legacy_08b_probe(
    path: str | Path,
) -> tuple[dict[str, dict[int, float]], dict[str, dict[int, dict[int, float]]], list[int]]:
    "Parse legacy probe JSON into own and cross-layer MSE data."
    d = json.loads(Path(path).read_text())
    layers = sorted(int(k) for k in d["layers"].keys())
    own_mse = {"k": {}, "v": {}}
    cross_mse = {"k": {a: {} for a in layers}, "v": {a: {} for a in layers}}
    for a in layers:
        la = d["layers"][str(a)]
        own_mse["k"][a] = la["k_own_test_mse"]
        own_mse["v"][a] = la["v_own_test_mse"]
        for b_str, v in la["cross_k_mse"].items():
            cross_mse["k"][a][int(b_str)] = v
        for b_str, v in la["cross_v_mse"].items():
            cross_mse["v"][a][int(b_str)] = v
    return own_mse, cross_mse, layers


# --- Store writer -----------------------------------------------------------


def vq2_cell_stats(decision: SideDecision, fits: dict[int, LayerFit], layer_idx: int) -> dict:
    "Return error statistics for the codebook served by a layer."
    own = fits[layer_idx].own_test_mse
    if layer_idx == decision.reference_layer or layer_idx in decision.overrides:
        return {"mse": own, "own_mse": own, "source": "own"}
    stats = {"own_mse": own, "source": "universal"}
    row = next((r for r in decision.evidence if r["layer"] == layer_idx), None)
    if row is not None:
        stats["mse"] = row["universal_mse"]
    return stats


def add_vq2_to_store(
    store_path: str | Path,
    basis: str,
    decisions: dict[str, SideDecision],
    fits: dict[str, dict[int, LayerFit]],
    kv_layers: list[tuple[int, str]],
    k_bit_width: int,
    v_bit_width: int,
    *,
    threshold_pct: float = DEFAULT_OUTLIER_THRESHOLD_PCT,
    source_note: str = "",
) -> dict:
    "Write fitted VQ2 codebooks and statistics to a calibration store."
    from tkv.runtime.calibration_store import calibration_key, put_calibration, update_store

    def mutate(store: dict) -> None:
        cals = store.get("calibrations") or {}
        src = cals.get(calibration_key(basis, "lloyd"))
        if src is None:
            raise ValueError(
                f"{store_path} has no {basis}/lloyd entry to build the vq2 entry on; fit "
                f"the scalar centroids first (python -m tkv.auto_calibrate)."
            )
        layers: dict[str, dict] = {}
        for side, bw in (("k", k_bit_width), ("v", v_bit_width)):
            decision = decisions[side]
            ref = fits[side][decision.reference_layer].own_centroids
            for layer_idx, _ in kv_layers:
                lid = str(layer_idx)
                base_cell = (src["layers"].get(lid) or {}).get(f"{side}_bits_{bw}")
                if base_cell is None:
                    raise ValueError(f"{basis}/lloyd has no {side}_bits_{bw} cell for layer {lid}")
                book = (
                    fits[side][layer_idx].own_centroids
                    if layer_idx in decision.overrides or layer_idx == decision.reference_layer
                    else ref
                )
                cell = dict(base_cell)
                cell["vq2_centroids"] = book.reshape(-1).tolist()
                # Optional: absent from stores filed before it existed, and no
                # reader requires it. The scalar stats copied above describe the
                # scalar codebook, not this one.
                cell["vq2_stats"] = vq2_cell_stats(decision, fits[side], layer_idx)
                block = layers.setdefault(lid, {"head_dim": src["layers"][lid].get("head_dim")})
                block[f"{side}_bits_{bw}"] = cell
        draft = _vq2_draft_heads(src, layers, k_bit_width, v_bit_width)
        key = put_calibration(
            store,
            basis=basis,
            quantizer="vq2",
            layers=layers,
            per_channel_scales=src["per_channel_scales"],
            draft_head_layers=draft,
            provenance={
                "source": source_note or "tkv.calibration.vq2_universal",
                "centroid_grid": CENTROID_GRID,
                "widths": {"k": k_bit_width, "v": v_bit_width},
                "threshold_pct": threshold_pct,
                "k": {
                    "reference_layer": decisions["k"].reference_layer,
                    "overrides": decisions["k"].overrides,
                },
                "v": {
                    "reference_layer": decisions["v"].reference_layer,
                    "overrides": decisions["v"].overrides,
                },
            },
        )
        if (store.get("allocations") or {}).pop(basis, None) is not None:
            print(
                f"[vq2_universal] dropped allocations[{basis!r}]: they were raced "
                f"before {key} existed. Recalibrate them (--smartmix).",
                flush=True,
            )

    return update_store(str(store_path), {}, mutate)


def _vq2_draft_heads(src_entry: dict, layers: dict, k_bw: int, v_bw: int) -> list | None:
    "Build draft-head specifications with their alias layers' VQ2 codebooks."
    import copy as _copy

    specs = _copy.deepcopy(src_entry.get("draft_head_layers"))
    for spec in specs or []:
        inline = spec.get("centroids") or {}
        alias = layers.get(str(spec.get("alias_to_layer"))) or {}
        for side, bw in (("k", k_bw), ("v", v_bw)):
            dst, book = inline.get(f"{side}_bits_{bw}"), alias.get(f"{side}_bits_{bw}")
            if dst is not None and book is not None:
                dst["vq2_centroids"] = list(book["vq2_centroids"])
    return specs


# --- CLI ---------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--model",
        required=True,
        help="HF model path (for config/topology and, if --capture-dir is not given, a real capture)",
    )
    p.add_argument(
        "--store",
        required=True,
        help="The model's calibration store: per_channel_scales and scalar cells are "
        "read from its <basis>/lloyd entry, and the vq2 entry is written back into it",
    )
    p.add_argument(
        "--basis",
        default=None,
        help="Basis to fit in (default: the store's only basis)",
    )
    p.add_argument(
        "--capture-dir",
        default=None,
        help="Directory of layer_{idx:02d}.pt {'k','v'} raw captures to reuse instead of driving a fresh capture",
    )
    p.add_argument("--out-report", required=True)
    p.add_argument("--write", action="store_true", help="file the fitted vq2 entry into --store")
    p.add_argument("--threshold-pct", type=float, default=DEFAULT_OUTLIER_THRESHOLD_PCT)
    p.add_argument("--k-bit-width", type=int, default=4)
    p.add_argument("--v-bit-width", type=int, default=4)
    p.add_argument("--corpora", default="c4")
    p.add_argument("--num-runs", type=int, default=3)
    p.add_argument("--num-tokens", type=int, default=4096)
    p.add_argument("--device", default="cuda")
    p.add_argument("--n-centroids", type=int, default=DEFAULT_N_CENTROIDS)
    p.add_argument("--kmeans-iters", type=int, default=DEFAULT_KMEANS_ITERS)
    p.add_argument("--train-frac", type=float, default=DEFAULT_TRAIN_FRAC)
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--fit-sample-cap", type=int, default=DEFAULT_FIT_SAMPLE_CAP)
    p.add_argument("--eval-sample-cap", type=int, default=DEFAULT_EVAL_SAMPLE_CAP)
    args = p.parse_args(argv)

    # A served vq2 side indexes its codebook with a 2*bw-bit pair field, so the
    # fit must produce exactly 4**bw codewords for the width it is stamped
    # against. Checked here, before hours of capture and Lloyd, rather than at
    # load time on the serving box.
    for _side, _bw in (("k", args.k_bit_width), ("v", args.v_bit_width)):
        check_vq2_bit_width(True, _bw, _side)
        _want = vq2_num_centroids(_bw)
        if args.n_centroids != _want:
            raise SystemExit(
                f"--n-centroids {args.n_centroids} cannot be served at "
                f"--{_side}-bit-width {_bw}: a {_bw}-bit vq2 side needs exactly "
                f"{_want} centroids (4**{_bw})."
            )

    from transformers import AutoConfig

    t0 = time.time()
    config = AutoConfig.from_pretrained(args.model, trust_remote_code=True)
    kv_layers = get_kv_cache_layers(config)
    text_cfg = config.to_dict().get("text_config", config.to_dict())
    head_dim = text_cfg.get("head_dim") or (
        text_cfg["hidden_size"] // text_cfg["num_attention_heads"]
    )
    log(f"model={args.model} KV-bearing layers={[i for i, _ in kv_layers]} head_dim={head_dim}")

    from tkv.bundle.schema import bases as _bases
    from tkv.runtime.calibration_store import calibration_key, install_basis, load_store

    store = load_store(args.store)
    have = _bases(store)
    basis = args.basis or (have[0] if len(have) == 1 else None)
    if basis not in have:
        raise SystemExit(f"--basis: {args.store} has bases {have}; name one")
    install_basis(store, basis)
    pcs = store["calibrations"][calibration_key(basis, "lloyd")]["per_channel_scales"]

    if args.capture_dir:
        activations = load_captured_activations(args.capture_dir, kv_layers)
    else:
        activations = capture_kv_activations(
            args.model,
            kv_layers,
            corpora=args.corpora.split(","),
            num_runs=args.num_runs,
            num_tokens=args.num_tokens,
            device=args.device,
        )

    fit_device = (
        torch.device(args.device)
        if (args.device and torch.cuda.is_available())
        else torch.device("cpu")
    )
    fits, test_reps = fit_all_layers(
        activations,
        kv_layers,
        pcs,
        head_dim,
        n_centroids=args.n_centroids,
        kmeans_iters=args.kmeans_iters,
        train_frac=args.train_frac,
        seed=args.seed,
        fit_sample_cap=args.fit_sample_cap,
        eval_sample_cap=args.eval_sample_cap,
        device=fit_device,
    )
    cross = {
        side: cross_layer_matrix(fits[side], test_reps[side], kv_layers, norm_correct=(side == "k"))
        for side in ("k", "v")
    }
    decisions = analyze_model(fits, cross, kv_layers, threshold_pct=args.threshold_pct)

    report = {
        "model": args.model,
        "kv_layers": [i for i, _ in kv_layers],
        "head_dim": head_dim,
        "threshold_pct": args.threshold_pct,
        "elapsed_s": time.time() - t0,
        "k": {
            "reference_layer": decisions["k"].reference_layer,
            "overrides": decisions["k"].overrides,
            "evidence": decisions["k"].evidence,
        },
        "v": {
            "reference_layer": decisions["v"].reference_layer,
            "overrides": decisions["v"].overrides,
            "evidence": decisions["v"].evidence,
        },
    }
    Path(args.out_report).write_text(json.dumps(report, indent=2))
    log(f"wrote report {args.out_report}")
    for side in ("k", "v"):
        d = decisions[side]
        log(f"{side.upper()}: reference=layer {d.reference_layer}  overrides={d.overrides}")

    if args.write:
        add_vq2_to_store(
            args.store,
            basis,
            decisions,
            fits,
            kv_layers,
            args.k_bit_width,
            args.v_bit_width,
            threshold_pct=args.threshold_pct,
            source_note=f"tkv.calibration.vq2_universal --model {args.model}",
        )
        log(f"filed {basis}/vq2 at k{args.k_bit_width}v{args.v_bit_width} into {args.store}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
