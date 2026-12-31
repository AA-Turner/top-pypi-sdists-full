# SPDX-License-Identifier: Apache-2.0
"Measures individual autotuning candidate performance."

from __future__ import annotations

import logging
import math
import statistics

import torch

from tkv.kernels.turbo_attn_decode import mtp_reduce_nwarps_for_shape
from tkv.rel_bias import synthetic_rel_bias
from tkv.runtime._autotune_cache import (
    _DECODE_LOADER_TKV,
    _VARIANT_SPLITK,
    _VARIANT_SWA_SPLITK,
)
from tkv.runtime._autotune_ring import staged_ring_layer
from tkv.runtime.core_features import score_mod_kwargs

logger = logging.getLogger(__name__)


def _score_mods(wrapper, device, num_tokens: int) -> dict:
    """The wrapper's layer's soft-cap / ALiBi / relative-bias launcher kwargs; empty for a plain layer.

    The relative bias is the layer's build (it costs registers, so the sweep times it), but its
    factors belong to the caller's query tokens: the sweep launches ``num_tokens`` of its own, so
    it gets a bias of that many rows (same heads, rank, extent, dtype and device).

    The caller owns the result for the length of its timing call and drops it with it, never
    caches it. A sweep runs inside the engine's releasable forward arena, and a synthetic factor
    tensor that outlives it is a tenant that pins the arena's whole idle tail for the process's
    life: the engine refuses the boot that finds one. The table is the layer's own and is shared,
    never copied.
    """
    mods = score_mod_kwargs(wrapper._core, getattr(wrapper, "_impl", None), device)
    real = mods.get("rel_bias")
    if real is not None:
        mods["rel_bias"] = synthetic_rel_bias(real, int(num_tokens))
    return mods


def _is_bypass(wrapper) -> bool:
    """True when the decode path is the raw-bf16 bypass loader (no codec)."""
    return str(getattr(wrapper._core, "_decode_loader", _DECODE_LOADER_TKV)) != _DECODE_LOADER_TKV


# ── timing-harness constants ─────────────────────────────────────────────────

_DEFAULT_TILE_TOKENS = 4  # cold-start default for static / table-miss
# Floor only; the count used is derived from the window DURATION below.
_AUTOTUNE_TIMING_ITERS = 5
# Ranked on the MEDIAN of this many windows; a first window already
# ``_AUTOTUNE_PRUNE_RATIO`` above best-so-far is pruned — UNLESS it lands in
# the borderline band below ``_AUTOTUNE_PRUNE_CONFIRM_RATIO``, see there.
_AUTOTUNE_TIMING_REPEATS = 3
_AUTOTUNE_PRUNE_RATIO = 1.2
# A single window is a noisy basis to permanently rank a candidate out on: at
# these kernels' scale one window's own jitter can swing the mean by a margin
# comparable to ``_AUTOTUNE_PRUNE_RATIO`` itself. A candidate whose first window lands PAST
# this ratio (measured against ``prune_ms``, i.e. effectively >= best_t *
# _AUTOTUNE_PRUNE_RATIO * _AUTOTUNE_PRUNE_CONFIRM_RATIO) is a decisive loser
# and is cut on that one sample — confirming it would just spend a window
# restating the obvious. A candidate landing BETWEEN the two ratios is
# borderline and earns one confirming second window, judged on the pair's
# median rather than one draw of the noise floor. Only borderline candidates
# pay the extra window, so the bulk of the ladder (the clear losers) costs
# exactly one window each, same as every other candidate that clears
# ``_AUTOTUNE_PRUNE_RATIO`` decisively.
_AUTOTUNE_PRUNE_CONFIRM_RATIO = 1.5
# Windows are sized in DURATION, not iterations: mean(N) = T + C/N, so the
# bias is C/WINDOW_DURATION, and C is not common-mode across a cell's
# candidates — a pinned count ranks the cheapest cells on setup cost.
_AUTOTUNE_SHORTLIST_WINDOW_MS = 8.0
_AUTOTUNE_CONFIRM_WINDOW_MS = 120.0
_AUTOTUNE_TIMING_ITERS_MAX = 4096
# Probe-first early-out; fires only where setup cost is negligible.
_AUTOTUNE_PROBE_MIN_MS = 1.0
# Within this ratio of the shortlist winner: re-timed. Outside: separated.
_AUTOTUNE_CONFIRM_RATIO = 1.05
# Per-cell confirmation budget; the floor holds the differential under the
# smallest margin even when a tied field holds most of the ladder. Scaled
# alongside _AUTOTUNE_CONFIRM_REPEATS so the per-window duration target
# (and therefore each window's own bias/precision) does not shrink just
# because there are more of them to fit in the same budget.
_AUTOTUNE_CONFIRM_BUDGET_MS = 10000.0
_AUTOTUNE_CONFIRM_MIN_WINDOW_MS = 40.0
# Repeats feed directly into the standard error the RESOLVE gate tests
# against (sem = sigma / sqrt(repeats)): more of them is what lets a real
# but small gap clear the bar instead of reading as noise. It has to be large
# enough that the sem the gate divides by is not itself dominated by the
# window-to-window spread — with too few repeats a cell resolves on a margin
# smaller than its own sigma, and which config wins then changes from boot to
# boot. ``_resolve_cell`` prints each confirmed cell's margin beside its
# measured sigma, which is where that comparison is read.
_AUTOTUNE_CONFIRM_REPEATS = 9
# Above this many confirmed contenders the leader is an ORDER STATISTIC, not
# a winner; such a cell takes the deterministic default, which is at least
# reproducible across boots. This guard is INDEPENDENT of and layered with
# _AUTOTUNE_RESOLVE_Z below — a small field can still be noise-tied, and a
# large field can still have a genuinely-separated leader; neither test
# substitutes for the other; both are applied in ``_resolve_cell``.
_AUTOTUNE_MAX_RESOLVABLE_FIELD = 5
# A winner is RESOLVED only when its gap to the runner-up clears this many
# STANDARD ERRORS of the pooled confirm-round mean (sem = sigma/sqrt(reps),
# pooled = sqrt(sem0^2 + sem1^2)) — a real two-sample significance test, not
# a raw-percentage margin. Three standard errors is a deliberately
# conservative bar, and the asymmetry justifies its cost: a wrongly HELD cell
# only forgoes whatever edge the leader really had, while a wrongly RESOLVED
# cell commits an entire boot — every replay of the captured graph — to a
# split count that can be far off the cell's optimum. Below this bar the cell
# is HELD on a deterministic pick instead of guessing.
_AUTOTUNE_RESOLVE_Z = 3.0

# Served decode streams every layer's cache from DRAM inside one captured
# graph, so a candidate must be timed the same way or a small cell ranks
# candidates on L2 hits and host launch rate instead of on the kernel:
#
#   * L2-cold: successive calls read DISJOINT page ranges of the scratch,
#     together this many times the device L2, so no call finds its
#     predecessor's bytes resident. Capped by the scratch and by
#     ``_AUTOTUNE_ROTATE_MAX``; a call that alone exceeds the L2 needs none.
#   * launch-free: a call whose eager time is below
#     ``_AUTOTUNE_GRAPH_BELOW_MS`` is replayed from a CUDA graph of
#     back-to-back calls lasting about ``_AUTOTUNE_GRAPH_TARGET_MS``, as
#     serving replays it; eager, such a call measures how fast the host
#     launches.
_AUTOTUNE_L2_COLD_FACTOR = 2
_AUTOTUNE_ROTATE_MAX = 64
_AUTOTUNE_GRAPH_BELOW_MS = 0.25
_AUTOTUNE_GRAPH_TARGET_MS = 1.0
_AUTOTUNE_GRAPH_MAX_CALLS = 256


def _rotation_count(bytes_per_call: int, spare_ranges: int, l2_bytes: int) -> int:
    "Returns the number of page ranges to cycle for cold-L2 timing."
    if bytes_per_call <= 0 or l2_bytes <= 0:
        return 1
    want = math.ceil(_AUTOTUNE_L2_COLD_FACTOR * l2_bytes / bytes_per_call)
    return max(1, min(want, spare_ranges, _AUTOTUNE_ROTATE_MAX))


def _graph_calls(eager_ms: float, rotation: int) -> int:
    "Returns the call count for a timed graph replay, or zero for eager timing."
    if eager_ms <= 0.0 or eager_ms >= _AUTOTUNE_GRAPH_BELOW_MS:
        return 0
    calls = max(rotation, math.ceil(_AUTOTUNE_GRAPH_TARGET_MS / eager_ms))
    calls = rotation * math.ceil(calls / rotation)
    return min(calls, max(rotation, _AUTOTUNE_GRAPH_MAX_CALLS))


def _l2_bytes(device) -> int:
    try:
        return int(getattr(torch.cuda.get_device_properties(device), "L2_cache_size", 0) or 0)
    except Exception:
        return 0


# Substrings marking an UNRECOVERABLE CUDA fault: the context is poisoned and
# every later CUDA call fails misleadingly. These abort the sweep LOUDLY.
_CUDA_FATAL_MARKERS = (
    "illegal memory access",
    "an illegal instruction",
    "device-side assert",
    "misaligned address",
    "unspecified launch failure",
    "uncorrectable ecc",
)


def _is_unrecoverable_cuda_error(exc: BaseException) -> bool:
    "Returns whether an exception is an unrecoverable CUDA error."
    if not isinstance(exc, RuntimeError):
        return False
    msg = str(exc).lower()
    return any(marker in msg for marker in _CUDA_FATAL_MARKERS)


def _centroids_dev(wrapper) -> tuple[torch.Tensor, torch.Tensor]:
    "Returns centroids on the device where the kernel reads them."
    ops = wrapper._core._ops
    k = getattr(wrapper, "_k_centroids_dev", None)
    v = getattr(wrapper, "_v_centroids_dev", None)
    return (ops.k_centroids if k is None else k, ops.v_centroids if v is None else v)


def _resolve_fuse_q_rot(wrapper) -> tuple[bool, torch.Tensor | None]:
    "Returns the runtime's query-rotation fusion flag and prescale."
    fuse_qr = bool(getattr(wrapper._core, "_fuse_q_rot", False))
    if not fuse_qr:
        return False, None
    rs = getattr(wrapper._core, "_rotation_state", None)
    if rs is None or not hasattr(rs, "q_prescale"):
        return False, None
    try:
        return True, rs.q_prescale()
    except Exception:
        return False, None


def _resolve_oscar(wrapper, dtype: torch.dtype) -> tuple[torch.Tensor | None, torch.Tensor | None]:
    """Return the OSCAR matrices used by the serving kernel."""
    core = wrapper._core
    if not bool(getattr(core, "_fuse_oscar", False)):
        return None, None
    rs = getattr(core, "_rotation_state", None)
    if rs is None:
        return None, None
    q_matrix = rs.oscar_q_matrix(dtype)
    out_matrix = None if core._o_proj_folded else rs.oscar_output_matrix(dtype)
    return q_matrix, out_matrix


def _prune_verdict(rep_means: list[float], prune_ms: float) -> bool:
    "Returns whether observed window means justify pruning a candidate."
    if len(rep_means) == 1:
        return rep_means[0] > prune_ms * _AUTOTUNE_PRUNE_CONFIRM_RATIO
    return statistics.median(rep_means) > prune_ms


def _time_rotated(
    _call_one,
    items: list,
    n_iter: int,
    *,
    repeats: int = _AUTOTUNE_TIMING_REPEATS,
    prune_ms: float | None = None,
    window_ms: float = _AUTOTUNE_SHORTLIST_WINDOW_MS,
    spread_out: list[float] | None = None,
) -> float:
    """Times ``_call_one(item)`` cycled over ``items`` (one per L2-cold page
    range) and returns the median window duration in milliseconds: graph-
    replayed when a call is short, a one-window prune against ``prune_ms``,
    windows sized by duration. Shared by every decode family's sweep."""
    rotation = len(items)
    # Warm (and JIT) on one range, then touch every range once.
    for it in (items[0], *items):
        _call_one(it)
    torch.cuda.synchronize()
    e_start = torch.cuda.Event(enable_timing=True)
    e_end = torch.cuda.Event(enable_timing=True)
    e_start.record()
    for it in items:
        _call_one(it)
    e_end.record()
    torch.cuda.synchronize()
    calls = _graph_calls(e_start.elapsed_time(e_end) / rotation, rotation)
    graph = None
    if calls:
        try:
            graph = torch.cuda.CUDAGraph()
            with torch.cuda.graph(graph):
                for i in range(calls):
                    _call_one(items[i % rotation])
            graph.replay()
            torch.cuda.synchronize()
        except Exception as e:
            logger.debug("autotune: graph timing unavailable, timing eagerly: %s", e)
            graph = None
    if graph is not None:
        scale = calls

        def _call():
            graph.replay()
    else:
        scale = 1
        nxt = [0]

        def _call():
            _call_one(items[nxt[0] % rotation])
            nxt[0] += 1

    if prune_ms is not None:
        # One timed iteration ranks out a clear loser, only where setup cost
        # cannot flip the verdict.
        p_start = torch.cuda.Event(enable_timing=True)
        p_end = torch.cuda.Event(enable_timing=True)
        p_start.record()
        _call()
        p_end.record()
        torch.cuda.synchronize()
        probe_ms = p_start.elapsed_time(p_end)
        if probe_ms / scale > prune_ms and probe_ms >= _AUTOTUNE_PROBE_MIN_MS:
            return probe_ms / scale
    # Size by DURATION, not count; the floor-count calibration biases t_call
    # high, so n_eff stays conservative.
    cal_start = torch.cuda.Event(enable_timing=True)
    cal_end = torch.cuda.Event(enable_timing=True)
    cal_start.record()
    for _ in range(n_iter):
        _call()
    cal_end.record()
    torch.cuda.synchronize()
    cal_mean = cal_start.elapsed_time(cal_end) / n_iter
    n_eff = n_iter
    if cal_mean > 0.0:
        n_eff = min(_AUTOTUNE_TIMING_ITERS_MAX, max(n_iter, math.ceil(window_ms / cal_mean)))
    rep_means: list[float] = [cal_mean / scale] if n_eff == n_iter else []
    while len(rep_means) < max(1, repeats):
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        for _ in range(n_eff):
            _call()
        end.record()
        torch.cuda.synchronize()
        rep_means.append(start.elapsed_time(end) / n_eff / scale)
        if prune_ms is not None and _prune_verdict(rep_means, prune_ms):
            break
    if spread_out is not None:
        spread_out.extend(rep_means)
    return statistics.median(rep_means)


def _time_decode_call(
    wrapper,
    kv_cache,
    batch: int,
    splits: int,
    seq_len: int,
    n_iter: int,
    kind: str = _VARIANT_SPLITK,
    tile_tokens: int = _DEFAULT_TILE_TOKENS,
    min_blocks_per_sm: int | None = None,
    hpw: int | None = None,
    repeats: int = _AUTOTUNE_TIMING_REPEATS,
    prune_ms: float | None = None,
    window_ms: float = _AUTOTUNE_SHORTLIST_WINDOW_MS,
    spread_out: list[float] | None = None,
) -> float:
    "Times a decode candidate and returns the median window duration in milliseconds."
    H = wrapper._core._num_kv_heads
    BS = kv_cache.shape[1]
    pages_per_seq = (seq_len + BS - 1) // BS
    if batch * pages_per_seq > kv_cache.shape[0]:
        raise RuntimeError(
            f"autotune: batch={batch} × pages_per_seq={pages_per_seq} "
            f"exceeds total pages {kv_cache.shape[0]}"
        )
    device = kv_cache.device
    # The arm's own I/O element type. A bypass wrapper declares it, because
    # its slab holds the model's own bytes and the kernel is compiled for one
    # of bf16 / fp16; timing the other one would rank tiles on a kernel the
    # deployment never launches — and the wrapper would refuse this q anyway.
    # A codec core has no such attribute and no such axis: it reconstructs
    # through fp32 centroids and its I/O is bf16 by construction.
    dtype = getattr(wrapper._core, "_elem_dtype", torch.bfloat16)
    q = torch.randn(
        batch, wrapper._core._num_heads, wrapper._core._d_pad, dtype=dtype, device=device
    ).mul_(0.1)
    seq_lens = torch.full((batch,), seq_len, dtype=torch.int32, device=device)
    call_pages = batch * pages_per_seq
    rotation = _rotation_count(
        call_pages * BS * int(kv_cache.shape[2]) * kv_cache.element_size(),
        int(kv_cache.shape[0]) // call_pages,
        _l2_bytes(device),
    )
    metas = []
    for r in range(rotation):
        block_table = torch.arange(
            r * call_pages, (r + 1) * call_pages, dtype=torch.int32, device=device
        ).view(batch, pages_per_seq)
        indptr = torch.zeros(batch + 1, dtype=torch.int32, device=device)
        indices = torch.zeros(call_pages, dtype=torch.int32, device=device)
        lpl = torch.zeros(batch, dtype=torch.int32, device=device)
        wrapper._pgmeta_fn(seq_lens, block_table, indptr, indices, lpl, batch, BS)
        metas.append((indptr, indices, lpl, block_table))
    out = torch.empty(
        batch, wrapper._core._num_heads, wrapper._core._d_pad, dtype=dtype, device=device
    )
    sw = int(wrapper._core._sliding_window) if wrapper._core._sliding_window else 0
    k_po = k_no = v_po = v_no = k_pd = v_pd = 0
    k_cent = v_cent = None
    if not _is_bypass(wrapper):
        k_po, k_no, v_po, v_no, k_pd, v_pd = wrapper._core.layout_offsets
        k_cent, v_cent = _centroids_dev(wrapper)

    fuse_qr, prescale_t = _resolve_fuse_q_rot(wrapper)
    oscar_q, oscar_out = _resolve_oscar(wrapper, dtype)

    # Mirror the runtime fuse_q_rot so the verdict matches production.
    fuse_qr_eff = fuse_qr
    prescale_eff = prescale_t if fuse_qr_eff else None

    # Built once per rotation, reused across warmup + timing, as production does.
    def _make_loader(indptr, indices, lpl, block_table):
        splitk_loader = None
        if kind in (_VARIANT_SPLITK, _VARIANT_SWA_SPLITK) and _is_bypass(wrapper):
            # Raw arm: no centroids/packed layout — the loader strides K and V
            # out of the fused slab, same kernel and dispatch as production.
            from tkv.kernels.loaders import BypassDecodeLoader

            splitk_loader = BypassDecodeLoader.from_raw_kv(
                elem_dtype=dtype,
                kv_cache=kv_cache.view(torch.uint8),
                paged_kv_indptr=indptr,
                paged_kv_indices=indices,
                paged_kv_last_page_len=lpl,
                page_size=BS,
                num_kv_heads=H,
                k_off=0,
                v_off=H * int(wrapper._core._head_size) * 2,
            )
        elif kind in (_VARIANT_SPLITK, _VARIANT_SWA_SPLITK):
            from tkv.kernels.loaders import TkvDecodeLoader

            splitk_loader = TkvDecodeLoader.from_compressed(
                kv_cache=kv_cache,
                k_centroids=k_cent,
                v_centroids=v_cent,
                paged_kv_indptr=indptr,
                paged_kv_indices=indices,
                paged_kv_last_page_len=lpl,
                page_size=BS,
                num_kv_heads=H,
                k_packed_off=k_po,
                k_norm_off=k_no,
                v_packed_off=v_po,
                v_norm_off=v_no,
                k_packed_dim=k_pd,
                v_packed_dim=v_pd,
                k_bw=wrapper._core._k_bw,
                v_bw=wrapper._core._v_bw,
                # Same family the wrapper serves with; timing the scalar kernel
                # for a vq2 deployment tunes splits/tile/min-blocks on a kernel
                # that never runs. The scalar default covers the bypass and
                # tuning wrappers that carry no vq axis, and cannot silently
                # mistune a real vq2 wrapper: its centroids ARE the group-2
                # table, which check_codebook_family rejects on a scalar side.
                vq_mode_k=bool(getattr(wrapper, "_vq_mode_k", False)),
                vq_mode_v=bool(getattr(wrapper, "_vq_mode_v", False)),
                # A ring core serves the ring build; time that build, not the
                # ring-free one (tkv.runtime._autotune_ring). Each rotation's
                # ring holds its own table's slots.
                ring=staged_ring_layer(wrapper._core, block_table, seq_len, BS),
            )
        return splitk_loader

    loaders = [_make_loader(*m) for m in metas]
    # The served decode walks the step's length-balanced work list
    # (tkv.runtime.decode_plan): built once per step, so it is built here
    # once per range, outside the timed calls, and the timed calls are the
    # served kernel alone (no reduce launch follows a planned walk).
    plans: list = [None] * len(loaders)
    if (
        kind == _VARIANT_SPLITK
        and not sw
        and not _is_bypass(wrapper)
        and batch * max(1, int(splits)) < 32768
    ):
        from tkv.runtime.decode_plan import balance_enabled, build_plan

        if balance_enabled(batch):
            plans = [build_plan(m[0], m[2], batch, BS, max(1, int(splits))) for m in metas]
    plan_of = {id(ld): pl for ld, pl in zip(loaders, plans, strict=True)}

    # The layer's soft-cap / ALiBi build: the sweep times the kernel the layer serves.
    score_mods = _score_mods(wrapper, device, batch)

    def _call_one(splitk_loader):
        if kind == _VARIANT_SWA_SPLITK:
            wrapper._swa_splitk_fn(
                q,
                loader=splitk_loader,
                sliding_window=sw,
                num_splits=splits,
                out=out,
                fuse_q_rot=fuse_qr_eff,
                q_prescale=prescale_eff,
                oscar_q=oscar_q,
                oscar_out=oscar_out,
                tile_tokens=int(tile_tokens),
                min_blocks_per_sm=min_blocks_per_sm,
                hpw=hpw,
                max_seq_len=seq_len,
                **score_mods,
            )
        else:  # _VARIANT_SPLITK
            wrapper._splitk_fn(
                q,
                loader=splitk_loader,
                num_splits=splits,
                out=out,
                sliding_window=sw,
                fuse_q_rot=fuse_qr_eff,
                q_prescale=prescale_eff,
                oscar_q=oscar_q,
                oscar_out=oscar_out,
                tile_tokens=int(tile_tokens),
                min_blocks_per_sm=min_blocks_per_sm,
                hpw=hpw,
                **score_mods,
                **(
                    {"plan": plan_of[id(splitk_loader)]}
                    if plan_of[id(splitk_loader)] is not None
                    else {}
                ),
            )

    return _time_rotated(
        _call_one,
        loaders,
        n_iter,
        repeats=repeats,
        prune_ms=prune_ms,
        window_ms=window_ms,
        spread_out=spread_out,
    )


def _time_mtp_call(
    wrapper,
    kv_cache,
    batch: int,
    splits: int,
    seq_len: int,
    mtp_block_m: int,
    n_iter: int,
    tile_tokens: int | None = None,
) -> float:
    "Times an MTP candidate and returns its duration in milliseconds."
    H = int(wrapper._core._num_kv_heads)
    BS = kv_cache.shape[1]
    pages_per_seq = (seq_len + BS - 1) // BS
    if batch * pages_per_seq > kv_cache.shape[0]:
        raise RuntimeError(
            f"mtp-autotune: batch={batch} × pages_per_seq={pages_per_seq} "
            f"exceeds total pages {kv_cache.shape[0]}"
        )
    device = kv_cache.device
    dtype = torch.bfloat16
    # MTP q shape: (num_seqs, block_m, num_qo_heads, D)
    q = torch.randn(
        batch,
        mtp_block_m,
        wrapper._core._num_heads,
        wrapper._core._d_pad,
        dtype=dtype,
        device=device,
    ).mul_(0.1)
    seq_lens = torch.full((batch,), seq_len, dtype=torch.int32, device=device)
    block_table = torch.arange(batch * pages_per_seq, dtype=torch.int32, device=device).view(
        batch, pages_per_seq
    )
    indptr = torch.zeros(batch + 1, dtype=torch.int32, device=device)
    indices = torch.zeros(batch * pages_per_seq, dtype=torch.int32, device=device)
    lpl = torch.zeros(batch, dtype=torch.int32, device=device)
    wrapper._pgmeta_fn(seq_lens, block_table, indptr, indices, lpl, batch, BS)
    out = torch.empty(
        batch,
        mtp_block_m,
        wrapper._core._num_heads,
        wrapper._core._d_pad,
        dtype=dtype,
        device=device,
    )
    sw = int(wrapper._core._sliding_window) if wrapper._core._sliding_window else 0
    k_po, k_no, v_po, v_no, k_pd, v_pd = wrapper._core.layout_offsets

    k_cent, v_cent = _centroids_dev(wrapper)

    fuse_qr, prescale_t = _resolve_fuse_q_rot(wrapper)
    oscar_q, oscar_out = _resolve_oscar(wrapper, dtype)

    # Resolved, never defaulted: phase-2 cost scales with the partial count.
    reduce_nwarps = mtp_reduce_nwarps_for_shape(
        batch, mtp_block_m, int(wrapper._core._num_heads), int(wrapper._num_sms)
    )

    # Built once and reused across warmup + timing, as production does.
    mtp_splitk_loader = None
    if splits > 0:
        from tkv.kernels.loaders import TkvDecodeLoader

        mtp_splitk_loader = TkvDecodeLoader.from_compressed(
            kv_cache=kv_cache,
            k_centroids=k_cent,
            v_centroids=v_cent,
            paged_kv_indptr=indptr,
            paged_kv_indices=indices,
            paged_kv_last_page_len=lpl,
            page_size=BS,
            num_kv_heads=H,
            k_packed_off=k_po,
            k_norm_off=k_no,
            v_packed_off=v_po,
            v_norm_off=v_no,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_bw=wrapper._core._k_bw,
            v_bw=wrapper._core._v_bw,
            vq_mode_k=bool(getattr(wrapper, "_vq_mode_k", False)),
            vq_mode_v=bool(getattr(wrapper, "_vq_mode_v", False)),
            ring=staged_ring_layer(wrapper._core, block_table, seq_len, BS),
        )

    score_mods = _score_mods(wrapper, device, batch * mtp_block_m)

    def _call():
        if splits > 0:
            wrapper._mtp_splitk_fn(
                q,
                loader=mtp_splitk_loader,
                num_splits=splits,
                tile_tokens=tile_tokens,
                reduce_nwarps=reduce_nwarps,
                out=out,
                sliding_window=sw,
                fuse_q_rot=fuse_qr,
                q_prescale=prescale_t,
                oscar_q=oscar_q,
                oscar_out=oscar_out,
                **score_mods,
            )
        else:
            wrapper._mtp_fn(
                q,
                k_cent,
                v_cent,
                indptr,
                indices,
                lpl,
                k_bit_width=wrapper._core._k_bw,
                v_bit_width=wrapper._core._v_bw,
                page_size=BS,
                num_kv_heads=H,
                kv_cache=kv_cache,
                k_packed_off=k_po,
                k_norm_off=k_no,
                v_packed_off=v_po,
                v_norm_off=v_no,
                k_packed_dim=k_pd,
                v_packed_dim=v_pd,
                out=out,
                sliding_window=sw,
                fuse_q_rot=fuse_qr,
                q_prescale=prescale_t,
                **score_mods,
            )

    for _ in range(2):
        _call()
    torch.cuda.synchronize()
    start = torch.cuda.Event(enable_timing=True)
    end = torch.cuda.Event(enable_timing=True)
    start.record()
    for _ in range(n_iter):
        _call()
    end.record()
    torch.cuda.synchronize()
    return start.elapsed_time(end) / n_iter
