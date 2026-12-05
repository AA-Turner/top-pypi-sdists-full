"Shared implementation for fitting calibration centroids from captured K/V activations."

from dataclasses import dataclass

import torch

from tkv.calibrate_online import (
    CENTROID_GRID,
    _lloyd_from_data,
    _lloyd_from_data_weighted,
    grid_boundaries,
    lloyd_presort,
    on_fp16_grid,
)
from tkv.codec import TkvCodec
from tkv.config import tkv_flags
from tkv.core import compute_codebook, padded_dim
from tkv.oscar import installed_table
from tkv.runtime.calibration import (
    SERVED_SOURCES,
    peer_scale_coverage,
    peer_scale_violations,
)

#: Narrowest ladder width seeded from its predecessor's codebook. Below it the
#: fit is 8 centroids or fewer, converges from its own quantiles well inside the
#: iteration cap, and has no predecessor whose split is a better start; it is
#: the wide end of the ladder, where a quantile seed runs out of iterations
#: before it converges, that the warm start exists for.
#: ``test_only_an_adjacent_predecessor_at_four_bits_or_more_seeds_a_fit`` and
#: ``test_the_warm_seed_beats_the_quantile_seed_at_eight_bits`` in
#: tests/test_lloyd_warmstart_seed.py pin both ends.
_WARMSTART_MIN_BITS = 4


def _lbg_split(centroids: list[float], n_target: int) -> list[float] | None:
    "Split a codebook to double its size, or return None if incompatible."
    c = torch.as_tensor(list(centroids), dtype=torch.float64)
    m = int(c.numel())
    if m == 0 or 2 * m != n_target:
        return None
    c, _ = c.sort()
    if m == 1:
        eps = torch.full((1,), max(abs(float(c[0])) * 0.25, 1e-6), dtype=torch.float64)
    else:
        gaps = c[1:] - c[:-1]
        left = torch.cat([gaps[:1], gaps])
        right = torch.cat([gaps, gaps[-1:]])
        eps = 0.25 * torch.minimum(left, right)
    eps = eps.clamp_min(1e-12)
    return torch.stack([c - eps, c + eps], dim=1).reshape(-1).to(torch.float32).tolist()


def _warmstart_seed(
    previous: tuple[int, list[float]] | None, bit_width: int, n_cent: int
) -> list[float] | None:
    "Return an LBG-split seed from the preceding bit-width fit, if eligible."
    if previous is None or bit_width < _WARMSTART_MIN_BITS or previous[0] != bit_width - 1:
        return None
    return _lbg_split(previous[1], n_cent)


@dataclass
class _LloydPool:
    "Pooled inputs for one layer and side, shared across bit-width fits."

    per_run: list[torch.Tensor]
    values: torch.Tensor
    weights: torch.Tensor | None
    presorted: torch.Tensor | None
    presum: torch.Tensor | None


# Re-exported so ``from ._centroid_fit import resolve_fit_device`` keeps
# working; the seam is where the code lives, not where it is imported from.
from tkv.calibration._fit_device import (  # noqa: E402
    _FitDevice,
    resolve_fit_device,
)
from tkv.calibration._scale_policy import (  # noqa: E402,F401
    build_per_channel_scales,
)
from tkv.calibration._score import quantize_mse  # noqa: E402,F401


def _pool_for_fit_on(
    per_run_data: list[torch.Tensor],
    per_run_weights: list[torch.Tensor] | None,
    fit_device: _FitDevice,
) -> "_LloydPool":
    "Pool fit inputs, retrying on CPU after a CUDA out-of-memory error."
    try:
        return _pool_for_fit(per_run_data, per_run_weights, fit_device.device)
    except torch.OutOfMemoryError:
        if fit_device.device.type != "cuda":
            raise
        torch.cuda.empty_cache()
        fit_device.downgrade(sum(int(t.numel()) for t in per_run_data))
        return _pool_for_fit(per_run_data, per_run_weights, fit_device.device)


def _pool_for_fit(
    per_run_data: list[torch.Tensor],
    per_run_weights: list[torch.Tensor] | None,
    device: torch.device,
) -> _LloydPool:
    """Pool one (layer, side)'s per-run streams onto the fit device."""
    # ONE conversion, not two. ``.to(device).to(float32)`` lands the captured
    # bf16 on the card and THEN allocates the fp32 beside it, so the peak is
    # 2 B + 4 B per element to end up holding 4. Fusing device+dtype into a
    # single ``to`` skips the bf16 device tensor entirely: same result, and the
    # transient stops being 1.5x the thing it produces. Measured on a 27B
    # capture: 576 MiB peak -> 384 MiB for one (layer, side) pool.
    values = torch.cat(per_run_data, dim=0).to(device=device, dtype=torch.float32).contiguous()
    weights = torch.cat(per_run_weights, dim=0).to(device) if per_run_weights else None
    # A weighted fit seeds off the weight CDF and has no plain per-run sums, so
    # it sorts inside Lloyd's and skips the prefix sum.
    presorted, presum = (None, None) if weights is not None else lloyd_presort(values)
    return _LloydPool(per_run_data, values, weights, presorted, presum)


def _extract_kv(past_kv) -> tuple[dict[int, torch.Tensor], dict[int, torch.Tensor]]:
    key_cache: dict[int, torch.Tensor] = {}
    value_cache: dict[int, torch.Tensor] = {}
    if hasattr(past_kv, "key_cache"):
        for i, k in enumerate(past_kv.key_cache):
            if k is not None and k.numel() > 0:
                key_cache[i] = k
        for i, v in enumerate(past_kv.value_cache):
            if v is not None and v.numel() > 0:
                value_cache[i] = v
    elif hasattr(past_kv, "layers"):
        for i, layer in enumerate(past_kv.layers):
            for attr in ("key_cache", "keys"):
                t = getattr(layer, attr, None)
                if t is not None and t.numel() > 0:
                    key_cache[i] = t
                    break
            for attr in ("value_cache", "values"):
                t = getattr(layer, attr, None)
                if t is not None and t.numel() > 0:
                    value_cache[i] = t
                    break
    else:
        for i, kv in enumerate(past_kv):
            if isinstance(kv, tuple | list) and len(kv) >= 2:
                key_cache[i] = kv[0]
                value_cache[i] = kv[1]
    return key_cache, value_cache


# --- Centroid-fit core (shared by run_calibration + captured-KV path) ------


def fit_centroids_from_captured_kv(
    captured_k: dict[int, list[torch.Tensor]] | dict[int, torch.Tensor],
    captured_v: dict[int, list[torch.Tensor]] | dict[int, torch.Tensor],
    *,
    kv_layers: list[tuple[int, str]],
    num_kv_heads: int,
    model_name: str,
    bit_widths: list[int],
    diagnostics: bool = False,
    weighted: bool = False,
    captured_wk: dict[int, list[torch.Tensor]] | None = None,
    captured_wv: dict[int, list[torch.Tensor]] | None = None,
    captured_q_sqsum: dict[int, torch.Tensor] | None = None,
    corpora: list[str] | None = None,
    num_runs: int | None = None,
    tokens_per_run: int | None = None,
    model_path: str | None = None,
) -> dict:
    "Fit per-layer K/V centroids from captured activations and return a calibration store. K-side scaling requires per-layer Q sum-of-squares profiles."

    def _as_run_list(d: dict[int, object], idx: int) -> list[torch.Tensor]:
        val = d.get(idx)
        if val is None:
            return []
        if isinstance(val, torch.Tensor):
            return [val]
        return list(val)

    captured_wk = captured_wk or {}
    captured_wv = captured_wv or {}

    # --- Per-layer raw padded activations + per-channel sum-of-squares -----
    # Raw vectors (not pre-rotated units): per-channel scaling does not
    # commute with L2 normalization. Padded to D_PAD, pre-rotation.
    per_layer_k_raw: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_v_raw: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_wk_raw: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_wv_raw: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_dim: dict[int, int] = {}

    per_layer_k_sqsum: dict[int, torch.Tensor] = {}
    per_layer_v_sqsum: dict[int, torch.Tensor] = {}
    per_layer_k_count: dict[int, int] = {}
    per_layer_v_count: dict[int, int] = {}

    codec_by_dim: dict[int, TkvCodec] = {}

    def _codec_for_dim(d: int) -> TkvCodec:
        if d not in codec_by_dim:
            # Use bit_width=4 as a stable default for the codec's rotation
            # matrices (K's WHT doesn't depend on bit width). Multi-bits
            # mode reuses this codec for rotation and just varies the
            # quantizer's centroid count. Gaussian-baseline codebooks are
            # NOT cached here — they depend on bit width, so every consumer
            # calls compute_codebook (which caches on (bit_width, dim)).
            codec_by_dim[d] = TkvCodec(head_dim=d, bit_width=4, seed=42, device="cpu")
        return codec_by_dim[d]

    for layer_idx, _ in kv_layers:
        k_runs = _as_run_list(captured_k, layer_idx)
        if not k_runs:
            continue
        v_runs = _as_run_list(captured_v, layer_idx)
        wk_runs = _as_run_list(captured_wk, layer_idx)
        wv_runs = _as_run_list(captured_wv, layer_idx)
        for run_i, k in enumerate(k_runs):
            # k shape: (S, H_kv, D) — half or fp32. (squeeze/permute/cpu was
            # done by the caller per the captured-KV contract.)
            S = k.shape[0]
            D = k.shape[-1]
            per_layer_dim.setdefault(layer_idx, D)
            _ = _codec_for_dim(D)  # prime rotation-matrix cache
            pd = padded_dim(D)
            xk = k
            if pd != D:
                xk = torch.nn.functional.pad(xk, (0, pd - D))
            # Per-channel sum-of-squares over (tokens x heads), in fp32 (the
            # half->fp32 upcast is exact).
            xk_f = xk.float()
            sq = (xk_f * xk_f).sum(dim=(0, 1))  # (pd,)
            del xk_f
            cnt = int(xk.shape[0] * xk.shape[1])
            if layer_idx in per_layer_k_sqsum:
                per_layer_k_sqsum[layer_idx] += sq
            else:
                per_layer_k_sqsum[layer_idx] = sq.clone()
            per_layer_k_count[layer_idx] = per_layer_k_count.get(layer_idx, 0) + cnt
            per_layer_k_raw[layer_idx].append(xk.reshape(-1, pd).contiguous())

            # Fisher weights (K-side): per-(position, head), shape (S, H_kv).
            if run_i < len(wk_runs):
                fisher_k = wk_runs[run_i]
                assert fisher_k.shape[0] == S, f"fisher_k S={fisher_k.shape[0]} vs key S={S}"
                per_layer_wk_raw[layer_idx].append(fisher_k.contiguous())

            if run_i < len(v_runs) and v_runs[run_i] is not None:
                v = v_runs[run_i]
                xv = v
                if pd != D:
                    xv = torch.nn.functional.pad(xv, (0, pd - D))
                xv_f = xv.float()
                sq_v = (xv_f * xv_f).sum(dim=(0, 1))
                del xv_f
                cnt_v = int(xv.shape[0] * xv.shape[1])
                if layer_idx in per_layer_v_sqsum:
                    per_layer_v_sqsum[layer_idx] += sq_v
                else:
                    per_layer_v_sqsum[layer_idx] = sq_v.clone()
                per_layer_v_count[layer_idx] = per_layer_v_count.get(layer_idx, 0) + cnt_v
                per_layer_v_raw[layer_idx].append(xv.reshape(-1, pd).contiguous())

                # V-side Fisher (mirrors K-side above).
                if run_i < len(wv_runs):
                    fisher_v = wv_runs[run_i]
                    assert fisher_v.shape[0] == S, f"fisher_v S={fisher_v.shape[0]} vs key S={S}"
                    per_layer_wv_raw[layer_idx].append(fisher_v.contiguous())

    return _fit_centroids_core(
        per_layer_k_raw=per_layer_k_raw,
        per_layer_v_raw=per_layer_v_raw,
        per_layer_wk_raw=per_layer_wk_raw,
        per_layer_wv_raw=per_layer_wv_raw,
        per_layer_dim=per_layer_dim,
        per_layer_k_sqsum=per_layer_k_sqsum,
        per_layer_v_sqsum=per_layer_v_sqsum,
        per_layer_q_sqsum=captured_q_sqsum,
        per_layer_k_count=per_layer_k_count,
        per_layer_v_count=per_layer_v_count,
        codec_for_dim=_codec_for_dim,
        kv_layers=kv_layers,
        num_kv_heads=num_kv_heads,
        model_name=model_name,
        model_path=model_path,
        bit_widths=list(bit_widths),
        diagnostics=diagnostics,
        weighted=weighted,
        corpora=corpora,
        num_runs=num_runs,
        tokens_per_run=tokens_per_run,
    )


def _oscar_rot(u: torch.Tensor, R: torch.Tensor, num_heads: int) -> torch.Tensor:
    "Apply a shared or per-head rotation matrix to a pooled tensor."
    if R.dim() == 2:
        return torch.matmul(u, R)
    return torch.einsum("nhd,hde->nhe", u.view(-1, num_heads, u.shape[-1]), R).reshape(u.shape)


def _fit_centroids_core(
    *,
    per_layer_k_raw: dict[int, list[torch.Tensor]],
    per_layer_v_raw: dict[int, list[torch.Tensor]],
    per_layer_wk_raw: dict[int, list[torch.Tensor]],
    per_layer_wv_raw: dict[int, list[torch.Tensor]],
    per_layer_dim: dict[int, int],
    per_layer_k_sqsum: dict[int, torch.Tensor],
    per_layer_v_sqsum: dict[int, torch.Tensor],
    per_layer_q_sqsum: dict[int, torch.Tensor] | None,
    per_layer_k_count: dict[int, int],
    per_layer_v_count: dict[int, int],
    codec_for_dim,
    kv_layers: list[tuple[int, str]],
    num_kv_heads: int,
    model_name: str,
    model_path: str | None,
    bit_widths: list[int],
    diagnostics: bool,
    weighted: bool,
    corpora: list[str] | None,
    num_runs: int | None,
    tokens_per_run: int | None,
) -> dict:
    "Fit centroids from prepared per-layer data and return the calibration store."
    _codec_for_dim = codec_for_dim

    # --- Per-channel scales ---
    # The basis the centroids get fitted in, and the one part of this fit a
    # bundle carries into serving verbatim. See tkv/calibration/_scale_policy.py.
    per_layer_k_scale, per_layer_v_scale, derived_exponents = build_per_channel_scales(
        kv_layers=kv_layers,
        per_layer_dim=per_layer_dim,
        per_layer_k_sqsum=per_layer_k_sqsum,
        per_layer_v_sqsum=per_layer_v_sqsum,
        per_layer_k_count=per_layer_k_count,
        per_layer_v_count=per_layer_v_count,
        per_layer_q_sqsum=per_layer_q_sqsum,
    )

    # Materialise scaled+rotated per-scalar streams that downstream Lloyd's
    # expects. Scaling BEFORE norm+rotate so centroids fit the distribution
    # the kernel sees at decode time (compress stores x/s_c, decompress
    # folds s_c back into R_inv).
    per_layer_k: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_v: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_wk: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    per_layer_wv: dict[int, list[torch.Tensor]] = {i: [] for i, _ in kv_layers}
    for layer_idx, _ in kv_layers:
        if not per_layer_k_raw.get(layer_idx):
            continue
        D = per_layer_dim[layer_idx]
        pd = padded_dim(D)
        codec = _codec_for_dim(D)
        # An installed OSCAR table (``--rotation``) swaps the shipped Hadamard
        # for a per-(layer, head) data-driven rotation. Nothing else in the fit
        # changes, so the rotation is the only variable under test. NOTE the
        # bit-reversal permutation folded into that rotation is provably INERT
        # for this scalar codec (an elementwise quantizer with a shared
        # codebook commutes with a coordinate permutation, and both norm modes
        # are permutation-invariant) -- scalar therefore tests U . H.
        _osc = installed_table()
        _Rk = codec.k_R_fwd
        _Rv = codec.v_R_fwd
        if _osc is not None:
            if _osc.has(layer_idx, "k"):
                _Rk = _osc.r_fwd(layer_idx, "k", "cpu")
            if _osc.has(layer_idx, "v"):
                _Rv = _osc.r_fwd(layer_idx, "v", "cpu")
        s_k = per_layer_k_scale.get(layer_idx)
        s_v = per_layer_v_scale.get(layer_idx)
        inv_sk = (1.0 / s_k) if s_k is not None else None
        inv_sv = (1.0 / s_v) if s_v is not None else None
        for run_idx, xk_flat in enumerate(per_layer_k_raw[layer_idx]):
            # Upcast the stored half pool to fp32 (exact) for the arithmetic.
            xk_pd = xk_flat.float()  # (N, pd)
            if inv_sk is not None:
                xk_pd = xk_pd * inv_sk.view(1, pd)
            kn = xk_pd.norm(dim=-1, keepdim=True).clamp_min(1e-10)
            k_rot = _oscar_rot(xk_pd / kn, _Rk, num_kv_heads).reshape(-1)
            per_layer_k[layer_idx].append(k_rot)
            # Per-scalar weights: Fisher K-side (if weighted mode).
            w_k = None
            if per_layer_wk_raw.get(layer_idx) and run_idx < len(per_layer_wk_raw[layer_idx]):
                wp = per_layer_wk_raw[layer_idx][run_idx]  # (S, H_kv) Fisher-K
                # Broadcast per-(position,head) to (S, H_kv, pd) → (-1,)
                w_k = wp.unsqueeze(-1).expand(wp.shape[0], wp.shape[1], pd).reshape(-1).contiguous()
                assert w_k.numel() == k_rot.numel()
            if w_k is not None:
                per_layer_wk[layer_idx].append(w_k)
        if per_layer_v_raw.get(layer_idx):
            for run_idx, xv_flat in enumerate(per_layer_v_raw[layer_idx]):
                xv_pd = xv_flat.float()  # exact half->fp32 (see K-side note)
                if inv_sv is not None:
                    xv_pd = xv_pd * inv_sv.view(1, pd)
                vn = xv_pd.norm(dim=-1, keepdim=True).clamp_min(1e-10)
                v_rot = _oscar_rot(xv_pd / vn, _Rv, num_kv_heads).reshape(-1)
                per_layer_v[layer_idx].append(v_rot)
                # Per-scalar weights: Fisher V-side (if weighted mode).
                w_v = None
                if per_layer_wv_raw.get(layer_idx) and run_idx < len(per_layer_wv_raw[layer_idx]):
                    wp = per_layer_wv_raw[layer_idx][run_idx]  # (S, H_kv) Fisher-V
                    w_v = (
                        wp.unsqueeze(-1)
                        .expand(wp.shape[0], wp.shape[1], pd)
                        .reshape(-1)
                        .contiguous()
                    )
                if w_v is not None:
                    per_layer_wv[layer_idx].append(w_v)

    # --- Calibrate per layer ---
    warmstart = tkv_flags().lloyd_warmstart
    print()
    seed_note = (
        f"warm-started from width b-1 at {_WARMSTART_MIN_BITS} bits and up"
        if warmstart
        else "quantile-seeded per width"
    )
    print(f"Fitting Lloyd's at bits {bit_widths} for K and V, {seed_note}.")
    print(
        f"{'Layer':>5} | {'type':>18} | {'D':>4} | {'KV':>2} | {'bits':>4} | "
        f"{'Gauss MSE':>10} | {'Pool MSE':>10} | {'Improv%':>8} | {'centroid σ':>10}"
    )
    print("-" * 110)
    fit_meta = {
        "variant": "weighted" if weighted else "lloyd",
        "corpora": corpora,
        "num_runs": num_runs,
        "tokens_per_run": tokens_per_run,
        "bit_widths": list(bit_widths),
        "lloyd_seed": "warmstart" if warmstart else "quantile",
        "centroid_grid": CENTROID_GRID,
    }
    layer_blocks: dict[str, dict] = {}

    # Lloyd's runs on whatever device the data is on. Push to GPU whenever
    # CUDA is available — the sort, the prefix sum and the MSE scoring passes
    # over the pooled stream are all far faster there than on single-thread
    # CPU. This
    # is purely the *fitting* device for Lloyd-Max; it is independent of where
    # the model weights live (under device_map="auto", args.device is "cpu" but
    # a GPU is present and should still host the Lloyd reductions). Centroids
    # come back as Python lists so downstream device handling is unaffected.
    # The device is not assumed: at high pooled token counts a per-side pool
    # (fp32 values + fp32 sort + fp64 prefix sum) is hundreds of MiB, and an
    # IN-PROCESS fit runs against a serving engine that has already locked the
    # card. ``resolve_fit_device`` sizes the widest pool against the free
    # reading and picks once; ``_pool_for_fit_on`` catches an OOM and finishes
    # on CPU. TKV_LLOYD_DEVICE overrides both — an operator's explicit choice
    # is obeyed, not second-guessed.
    _ld_env = tkv_flags().lloyd_device
    _requested = (
        torch.device(_ld_env)
        if _ld_env
        else (torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu"))
    )
    # An explicit TKV_LLOYD_DEVICE is an operator's decision and is obeyed;
    # otherwise the device is the one the pools actually fit on.
    _fit = _FitDevice(
        _requested if _ld_env else resolve_fit_device(_requested, per_layer_k, per_layer_v)
    )

    def _aslist(x):
        return x.tolist() if hasattr(x, "tolist") else list(x)

    def _calibrate_kind(
        pool: _LloydPool,
        gauss_cent,
        gauss_bound,
        n_cent: int,
        init_centroids: list[float] | None = None,
    ):
        pooled = pool.values
        if pool.weights is not None:
            pool_cc, pool_cb = _lloyd_from_data_weighted(
                pooled, pool.weights, n_cent, init_centroids=init_centroids
            )
        else:
            pool_cc, pool_cb = _lloyd_from_data(
                pooled,
                n_cent,
                presorted=pool.presorted,
                presum=pool.presum,
                init_centroids=init_centroids,
            )
        # FOUNDATION (ALWAYS computed — this is validation + codec selection,
        # NOT a skippable diagnostic). Evaluate BOTH the empirical-Lloyd and
        # the analytic-Gaussian centroids on the REAL pooled data and serve
        # whichever reconstructs better. Empirical Lloyd can fit badly at low
        # bit-widths and lose to the Gaussian baseline outright; serving the
        # better-of-two guarantees the served codec is never worse than that
        # baseline. Validation is never gated behind an efficiency flag: with
        # the comparison skipped, a codec that lost is served anyway and
        # nothing reports it.
        # The analytic codebook competes on the grid the fit is on, so the
        # served table is on it whichever one wins.
        gauss_cent = on_fp16_grid(_aslist(gauss_cent))
        gauss_bound = grid_boundaries(gauss_cent)
        gm = quantize_mse(pooled, gauss_cent, gauss_bound)
        cm = quantize_mse(pooled, pool_cc, pool_cb)
        imp = (1.0 - cm / gm) * 100 if gm > 0 else 0.0

        forced = tkv_flags().centroid_source
        if forced not in ("auto", *SERVED_SOURCES):
            raise ValueError(
                f"Unknown TKV_CENTROID_SOURCE={forced!r}. "
                f"Valid values: 'auto', {', '.join(repr(s) for s in SERVED_SOURCES)}."
            )
        pick_gauss = gm < cm if forced == "auto" else forced == "analytic"
        if pick_gauss:
            served_cc, served_cb = _aslist(gauss_cent), _aslist(gauss_bound)
            served_mse, served_src = gm, "analytic"
        else:
            served_cc, served_cb = pool_cc, pool_cb
            served_mse, served_src = cm, "fit"

        # DIAGNOSTICS-ONLY: per-run Lloyd fits exist solely to report the
        # cross-run centroid std (a calibration-stability metric). The served
        # centroids are the pooled fit. When --diagnostics is off, skip the
        # per-run Lloyd entirely and emit empty lists / zero std.
        per_run_centroids: list[list[float]] = []
        per_run_mse: list[float] = []
        if diagnostics:
            for r in pool.per_run:
                cc, cb = _lloyd_from_data(r.to(_fit.device), n_cent)
                per_run_centroids.append(cc)
                per_run_mse.append(quantize_mse(r, cc, cb))

        # std across runs at each centroid index (centroids are sorted by Lloyd's seeding)
        if len(per_run_centroids) > 1:
            stack = torch.tensor(per_run_centroids)
            cstd = stack.std(dim=0).tolist()
        else:
            cstd = [0.0] * n_cent
        max_std = max(cstd) if cstd else 0.0

        return {
            "centroids": served_cc,
            "boundaries": served_cb,
            # The empirical fit itself, whichever codebook won the better-of-two
            # above: the next ladder width warm-starts off the Lloyd chain, so
            # its seed must not depend on the served-codec pick.
            "fit_centroids": pool_cc,
            "served_source": served_src,
            "source_forced": forced != "auto",
            "served_mse": served_mse,
            "gauss_mse": gm,
            "calib_mse": cm,
            "improvement_pct": round(imp, 2),
            "centroid_std": cstd,
            "max_centroid_std": max_std,
            "per_run_centroids": per_run_centroids,
            "per_run_mse": per_run_mse,
        }

    for layer_idx, layer_type in kv_layers:
        if not per_layer_k.get(layer_idx):
            print(f"  Layer {layer_idx} ({layer_type}) not in cache, skipping")
            continue

        D = per_layer_dim[layer_idx]

        layer_cent = {}
        # Weights dict is populated whenever --weighted wrote into it;
        # passing a non-empty list switches Lloyd's to weighted.
        wk = per_layer_wk.get(layer_idx) or None
        wv = per_layer_wv.get(layer_idx) or None
        k_pool = _pool_for_fit_on(per_layer_k[layer_idx], wk, _fit)
        v_pool = (
            _pool_for_fit_on(per_layer_v[layer_idx], wv, _fit)
            if per_layer_v.get(layer_idx)
            else None
        )
        # WARM START: each side's last (width, fitted centroids), so the
        # next width up starts from that codebook LBG-split to double size
        # instead of its own quantiles. Per (layer, side) — a side's chain
        # never crosses layers.
        warm_k: tuple[int, list[float]] | None = None
        warm_v: tuple[int, list[float]] | None = None
        for bw in bit_widths:
            n_c = 1 << bw
            bw_gc, bw_gb = compute_codebook(bw, D)
            # K side at this bit width
            kres = _calibrate_kind(
                k_pool,
                bw_gc,
                bw_gb,
                n_cent=n_c,
                init_centroids=_warmstart_seed(warm_k, bw, n_c) if warmstart else None,
            )
            warm_k = (bw, kres["fit_centroids"])
            layer_cent[f"k_bits_{bw}"] = {
                "centroids": kres["centroids"],
                "boundaries": kres["boundaries"],
                "served_source": kres["served_source"],
                "source_forced": kres["source_forced"],
                "served_mse": kres["served_mse"],
                "gauss_mse": kres["gauss_mse"],
                "calib_mse": kres["calib_mse"],
                "improvement_pct": kres["improvement_pct"],
            }
            print(
                f"{layer_idx:>5} | {layer_type:>18} | {D:>4} | {'K':>2} | "
                f"{bw:>4} | {kres['gauss_mse']:>10.6f} | "
                f"{kres['calib_mse']:>10.6f} | "
                f"{kres['improvement_pct']:>7.2f}% | "
                f"{kres['max_centroid_std']:>10.6f}"
            )
            # V side at this bit width (if V data captured)
            if v_pool is not None:
                vres = _calibrate_kind(
                    v_pool,
                    bw_gc,
                    bw_gb,
                    n_cent=n_c,
                    init_centroids=_warmstart_seed(warm_v, bw, n_c) if warmstart else None,
                )
                warm_v = (bw, vres["fit_centroids"])
                layer_cent[f"v_bits_{bw}"] = {
                    "centroids": vres["centroids"],
                    "boundaries": vres["boundaries"],
                    "served_source": vres["served_source"],
                    "source_forced": vres["source_forced"],
                    "served_mse": vres["served_mse"],
                    "gauss_mse": vres["gauss_mse"],
                    "calib_mse": vres["calib_mse"],
                    "improvement_pct": vres["improvement_pct"],
                }
                print(
                    f"{layer_idx:>5} | {layer_type:>18} | {D:>4} | {'V':>2} | "
                    f"{bw:>4} | {vres['gauss_mse']:>10.6f} | "
                    f"{vres['calib_mse']:>10.6f} | "
                    f"{vres['improvement_pct']:>7.2f}% | "
                    f"{vres['max_centroid_std']:>10.6f}"
                )
        layer_blocks[str(layer_idx)] = {
            "layer_type": layer_type,
            "head_dim": D,
            "padded_dim": padded_dim(D),
            **layer_cent,
        }
        # Free this layer's materialised streams + any GPU Lloyd
        # temporaries before moving on, so fragmentation doesn't build
        # up across the layers of a deep stack.
        per_layer_k[layer_idx] = []
        per_layer_v[layer_idx] = []
        k_pool = v_pool = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    # Emit per-channel pre-scales (required on every entry). Keys are
    # layer-id strings; values are padded_dim-length lists (fp32).
    k_scales_out: dict[str, list[float]] = {}
    v_scales_out: dict[str, list[float]] = {}
    for layer_idx in per_layer_k_scale:
        k_scales_out[str(layer_idx)] = per_layer_k_scale[layer_idx].tolist()
    for layer_idx in per_layer_v_scale:
        v_scales_out[str(layer_idx)] = per_layer_v_scale[layer_idx].tolist()
    dim_counts: dict[int, int] = {}
    for v in layer_blocks.values():
        dim_counts[v["head_dim"]] = dim_counts.get(v["head_dim"], 0) + 1
    if len(dim_counts) > 1:
        print()
        print("Per-dim summary (hetero model):")
        for d, cnt in sorted(dim_counts.items()):
            print(f"  head_dim={d}: {cnt} layers")
    if derived_exponents:
        # Provenance for the basis the centroids were fit in; the scales are
        # served verbatim, so nothing reads this back at load.
        fit_meta["pcs_shrink_exponents"] = {
            str(layer_idx): sides for layer_idx, sides in sorted(derived_exponents.items())
        }
    store = _store_for_fit(
        model={
            "path": model_path or model_name,
            "num_kv_heads": num_kv_heads,
            "head_dim": max(dim_counts, key=dim_counts.get) if dim_counts else None,
            "full_attention_layers": [i for (i, t) in kv_layers if t == "full_attention"],
            "sliding_attention_layers": [i for (i, t) in kv_layers if t == "sliding_attention"],
        },
        layers=layer_blocks,
        per_channel_scales={"k": k_scales_out, "v": v_scales_out},
        fit_meta=fit_meta,
    )
    # Fail loud on per-cell codebook scale outliers before the store can
    # propagate to later stages (peer groups are (side, width, head_dim)-scoped).
    unaudited = [c for c in peer_scale_coverage(store) if c.startswith("UNAUDITED")]
    if unaudited:
        print(
            "[centroid-fit] peer-scale guard could not judge every peer group — an "
            "empty violation list below does NOT mean these were checked:\n  "
            + "\n  ".join(unaudited)
        )
    violations = peer_scale_violations(store)
    if violations:
        raise RuntimeError(
            f"[centroid-fit] peer-scale guard: {len(violations)} fitted codebook cell(s) "
            "are scale outliers vs their same-(side, width) peers:\n  " + "\n  ".join(violations)
        )
    return store


def _store_for_fit(*, model: dict, layers: dict, per_channel_scales: dict, fit_meta: dict) -> dict:
    "Build a calibration store for the fitted centroids and rotation basis."
    from tkv.bundle.fingerprint import stamp_model_block
    from tkv.runtime.calibration_store import (
        HADAMARD_BASIS,
        empty_store,
        encode_basis,
        put_basis,
        put_calibration,
    )

    # THE moment the fit knows what it fitted on: this run read the checkpoint
    # at ``path``, so the store it produces can say so. Nothing later may
    # derive the stamp from the recorded path -- see
    # :mod:`tkv.bundle.fingerprint`. A path that is not a readable
    # checkpoint directory (a bare HF id, a capture-only refit) leaves the
    # store unstamped, which downstream reads as "not recorded".
    model = dict(model)
    stamp_model_block(model, str(model.get("path") or ""))

    store = empty_store(model)
    basis = HADAMARD_BASIS
    table = installed_table()
    if table is not None:
        basis, entry = encode_basis(table.pre, provenance=dict(table.meta))
        put_basis(store, basis, entry)
    key = put_calibration(
        store,
        basis=basis,
        quantizer="lloyd",
        layers=layers,
        per_channel_scales=per_channel_scales,
    )
    store["calibrations"][key]["calibration"] = fit_meta
    return store
