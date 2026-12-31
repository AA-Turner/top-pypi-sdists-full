# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Paged-cache adapters for Turbo prefill kernels."

from contextlib import contextmanager

import torch

from tkv.kernels.cuda.prefill.cute_prefill_split import cute_paged_splits
from tkv.kernels.cuda.prefill.verify_splits import (
    MTP_PREFILL_SPLITS_MAX,
    mtp_verify_closed_form_splits,
    prefill_tile_n,
)
from tkv.kernels.cuda_compress_store import layout_of_cache, slot_section
from tkv.kernels.loaders import TkvLoader
from tkv.rel_bias import RelBias
from tkv.runtime.attend.prefill_wave_alignment import (  # re-exported: callers import it here
    wave_aligned_prefill_chunk as wave_aligned_prefill_chunk,
)
from tkv.runtime.layout import NORM_BYTES


def _turbo_prefill_entry():
    "Import and return the CuTeDSL prefill entry point."
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill

    return turbo_prefill


def mtp_verify_num_splits(
    *,
    num_seqs: int,
    block_m: int,
    gqa_ratio: int,
    num_kv_heads: int,
    tile_m: int,
    device,
    head_dim: int = 0,
    sliding_window: int = 0,
    shape=None,
) -> int:
    "Choose the KV split count for an MTP verification launch."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

    flag = int(launch_flags().mtp_prefill_split)
    if flag == 0:
        return 1
    if flag > 0:
        return max(1, min(int(flag), MTP_PREFILL_SPLITS_MAX))
    if shape is not None and int(sliding_window) <= 0:
        from tkv.runtime.attend.verify_split_table import (
            emit_verify_pick,
            lookup_verify_splits,
        )

        hit = lookup_verify_splits(shape, int(num_seqs))
        if hit is not None:
            splits, detail = hit
            splits = max(1, min(int(splits), MTP_PREFILL_SPLITS_MAX))
            emit_verify_pick(shape, int(num_seqs), "table", splits, detail)
            return splits
    splits, base_ctas, target = mtp_verify_closed_form_splits(
        num_seqs=num_seqs,
        block_m=block_m,
        gqa_ratio=gqa_ratio,
        num_kv_heads=num_kv_heads,
        tile_m=tile_m,
        device=device,
        head_dim=head_dim,
        sliding_window=sliding_window,
    )
    if shape is not None:
        from tkv.runtime.attend.verify_split_table import emit_verify_pick

        emit_verify_pick(
            shape,
            int(num_seqs),
            "closed-form",
            splits,
            f"base_ctas={base_ctas} target_ctas={target} window={int(sliding_window)}",
        )
    return splits


# ──────────────────────────────────────────────────────────────────────
# Compatibility shim: the route this used to pin is now the only route.
#
# ``turbo_prefill_from_paged_cache_varlen`` once had a B==1 short-circuit onto
# the padded dense-gather adapter, which sized its work off a HOST ``S_kv``
# (``torch.arange(S_kv)`` plus the kernel K-loop trip count). Under
# stream capture that baked the capturing step's ``S_kv`` into the graph, so
# replay over-read to that extent every step — a hang on a high-K MTP-verify
# decode whose live seq_len varies. arbi-serve's ``capture_decode`` therefore
# wrapped its warmup + capture region in :func:`force_varlen_paged` to hold
# the whole region on the device-bounded varlen kernel.
#
# The short-circuit is gone (see the banner in
# ``turbo_prefill_from_paged_cache_varlen``), so there is nothing left to pin
# and the hazard it guarded cannot recur. The context manager is retained as
# an inert no-op ONLY so that call site keeps importing; it can be deleted
# here once arbi-serve drops it. It is deliberately not reimplemented as a
# route switch — a lever with one position is a lie about the code.


@contextmanager
def force_varlen_paged():
    """Provide an inert context manager for the varlen paged route."""
    yield


# ──────────────────────────────────────────────────────────────────────
# Paged-cache adapter — extracts packed bytes from the
# (num_blocks, block_size, total_bytes) layout and feeds turbo_prefill.
# ──────────────────────────────────────────────────────────────────────


def turbo_prefill_from_paged_cache(
    q: torch.Tensor,  # (num_q_tokens, H_q, D) bf16
    kv_cache: torch.Tensor,  # (NB, BS, total_bytes) uint8 — paged layout
    kv_slot_mapping: torch.Tensor,  # (S_kv,) int — flat slot indices for ALL KV tokens
    num_q_tokens: int,  # number of Q tokens (chunk size)
    S_kv: int,  # total KV sequence length
    num_kv_heads: int,
    head_dim: int,
    k_packed_dim: int,  # bytes per token per head for K
    v_packed_dim: int,  # bytes per token per head for V
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    k_bit_width: int = None,
    v_bit_width: int = None,
    causal: bool = True,
    softmax_scale: float | None = None,
    window_size_left: int | None = None,
    window_size_right: int | None = None,
    # Optional precomputed offsets (kept for caller convenience; see
    # the varlen wrapper for the typed dict shape).
    prefill_offsets: dict | None = None,
    # Cold-tier softmax-LSE emit, forwarded to turbo_prefill.
    # Shape (num_q_tokens, H_q) fp32 contiguous.
    lse_out: torch.Tensor | None = None,
    # Per-head learnable-sink bias forwarded to turbo_prefill.
    learnable_sink: torch.Tensor | None = None,
    rel_bias: RelBias | None = None,
    # Logit soft-cap (0 = none) and per-head ALiBi slopes (fp32 ``[H_q]``),
    # forwarded to turbo_prefill.
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    # Fresh-diagonal hybrid (all four together, or none) — see the varlen
    # wrapper for the contract. On this padded B==1 adapter the gathered
    # flat tensors span the FULL sequence; the hybrid loader reads only
    # rows < cached_len from them and the fresh buffer for the rest.
    fresh_key: torch.Tensor | None = None,
    fresh_value: torch.Tensor | None = None,
    fresh_cached_len: torch.Tensor | None = None,
    fresh_off: torch.Tensor | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
) -> torch.Tensor:
    "Run Turbo prefill using compressed bytes from a paged cache."
    assert q.dim() == 3, f"expected (N, H_q, D) q, got {q.shape}"
    assert q.shape[0] == num_q_tokens
    _, H_q, D = q.shape
    assert D == head_dim
    assert H_q % num_kv_heads == 0
    H_kv = num_kv_heads
    NB, BS, total_bytes = kv_cache.shape
    # Validate packed dims (bit-width-dependent, not TQ4-only)
    # packed_dim = (head_dim * bw + 7) // 8; we don't know bw here, so just check alignment
    assert k_packed_dim % 4 == 0, f"k_packed_dim={k_packed_dim} must be 4-byte aligned"
    assert v_packed_dim % 4 == 0, f"v_packed_dim={v_packed_dim} must be 4-byte aligned"

    # Section offsets via fused_cs_layout (layout_of_cache: row or page-tail
    # slots) — the SAME function the compress-store WRITE kernel bakes its
    # offsets from. MUST NOT reimplement the padding independently: a prior
    # version padded each norm section as a flat function of H_kv alone and
    # silently read the wrong bytes once the write side's padding moved.
    _layout = layout_of_cache(kv_cache, H_kv, k_packed_dim, v_packed_dim)
    k_norm_off = _layout["k_norm_off"]
    v_packed_off = _layout["v_packed_off"]  # 16-byte aligned
    v_norm_off = _layout["v_norm_off"]
    ns = _layout["norm_stride"]
    # End of this layer's bytes is _layout["total_bytes"]; the cache
    # slot may be padded for a larger head_dim (Gemma4 dual 256/512).

    # Gather KV from the paged cache.
    #
    # INVARIANT: do NOT memoize the gathered tuple keyed on `is`/weakref
    # of kv_slot_mapping. In multi-seq batched prefill the adapter loops
    # over num_seqs re-issuing fresh slot_mapping tensors; the PyTorch
    # allocator can recycle the same Python id across sequences, causing
    # spurious cache hits where seq N reads seq N-1's gathered K/V (PPL
    # inflates at batch_size>1, lossless at batch_size=1). A single
    # index_select is cheap (~50µs for 4K tokens, <2% of the prefill kernel
    # itself) — gather fresh every call.
    slot_idx = kv_slot_mapping[:S_kv].to(torch.int64)
    page_idx, entry_idx = slot_idx // BS, slot_idx % BS

    def rows(off, nbytes, norm=False):
        return slot_section(kv_cache, off, nbytes, ns, norm)[page_idx, entry_idx]

    k_packed = rows(0, H_kv * k_packed_dim).reshape(S_kv, H_kv, k_packed_dim).contiguous()
    k_norms = (
        rows(k_norm_off, H_kv * NORM_BYTES, True)
        .contiguous()
        .view(torch.bfloat16)
        .reshape(S_kv, H_kv)
        .contiguous()
    )
    v_packed = (
        rows(v_packed_off, H_kv * v_packed_dim).reshape(S_kv, H_kv, v_packed_dim).contiguous()
    )
    v_norms = (
        rows(v_norm_off, H_kv * NORM_BYTES, True)
        .contiguous()
        .view(torch.bfloat16)
        .reshape(S_kv, H_kv)
        .contiguous()
    )

    k_packed_4d = k_packed.unsqueeze(0)
    v_packed_4d = v_packed.unsqueeze(0)
    k_norms_3d = k_norms.unsqueeze(0)
    v_norms_3d = v_norms.unsqueeze(0)
    q_4d = q.unsqueeze(0)

    # Infer bit widths from packed_dim if not provided:
    # packed_dim = (head_dim * bw) / 8 → bw = packed_dim * 8 / head_dim
    if k_bit_width is None:
        k_bit_width = k_packed_dim * 8 // head_dim
    if v_bit_width is None:
        v_bit_width = v_packed_dim * 8 // head_dim

    tile_n = prefill_tile_n(head_dim)
    _num_stages = 1

    # turbo_prefill expects (B=1, S_q, H_q) for padded LSE. Adapt
    # the caller's (num_q_tokens, H_q) view via a 3D scratch buffer and
    # copy the B=0 slice back at the end.
    if lse_out is not None:
        _lse_3d_scratch = torch.empty(
            (1,) + tuple(lse_out.shape), dtype=lse_out.dtype, device=lse_out.device
        )
    else:
        _lse_3d_scratch = None

    if fresh_key is not None:
        from tkv.kernels.loaders import HybridLoader

        assert fresh_value is not None and fresh_cached_len is not None and fresh_off is not None
        loader = HybridLoader.from_compressed_with_fresh(
            k_packed=k_packed_4d,
            v_packed=v_packed_4d,
            k_norms=k_norms_3d,
            v_norms=v_norms_3d,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
            fresh_k=fresh_key.unsqueeze(0),
            fresh_v=fresh_value.unsqueeze(0),
            cached_len=fresh_cached_len,
            fresh_off=fresh_off,
            k_bw=k_bit_width,
            v_bw=v_bit_width,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
    else:
        loader = TkvLoader.from_compressed(
            k_packed=k_packed_4d,
            v_packed=v_packed_4d,
            k_norms=k_norms_3d,
            v_norms=v_norms_3d,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
            k_bw=k_bit_width,
            v_bw=v_bit_width,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
    out_4d = _turbo_prefill_entry()(
        q_4d,
        loader=loader,
        causal=causal,
        softmax_scale=softmax_scale,
        tile_n=tile_n,
        num_stages=_num_stages,
        window_size_left=window_size_left,
        window_size_right=window_size_right,
        lse_out=_lse_3d_scratch,
        learnable_sink=learnable_sink,  # tkv sinks
        rel_bias=rel_bias,
        softcap=softcap,
        alibi_slopes=alibi_slopes,
    )
    if lse_out is not None:
        lse_out.copy_(_lse_3d_scratch.squeeze(0))
    return out_4d.squeeze(0)


# ──────────────────────────────────────────────────────────────────────
# Varlen entry point: single kernel launch for all sequences in a batch.
# Builds the flat (total_k,) kv_slot_mapping vectorized from
# (seq_lens, block_table) on device, then dispatches through the varlen
# code path of turbo_prefill.
# ──────────────────────────────────────────────────────────────────────


#: The verify sweep's seam: ``(set, value)`` forcing the turbo_attn_int8 route
#: on or off for the calls inside :func:`force_turbo_attn_int8`, ahead of the
#: flag.
_TURBO_ATTN_INT8_FORCED: tuple[bool, bool] = (False, False)


@contextmanager
def force_turbo_attn_int8(value: bool):
    "Temporarily force or disable the turbo_attn_int8 prefill route."
    global _TURBO_ATTN_INT8_FORCED
    saved = _TURBO_ATTN_INT8_FORCED
    _TURBO_ATTN_INT8_FORCED = (True, bool(value))
    try:
        yield
    finally:
        _TURBO_ATTN_INT8_FORCED = saved


#: The bf16-query kernel over stored keys, for the calls inside :func:`force_bf16_stored`.
_BF16_STORED = False


@contextmanager
def force_bf16_stored():
    "Serve paged codec prefills with the bf16-query kernel, ahead of the other routes."
    global _BF16_STORED
    saved, _BF16_STORED = _BF16_STORED, True
    try:
        yield
    finally:
        _BF16_STORED = saved


#: ``TKV_PREFILL_ROUTE_RECEIPT`` tally: (route, k bits, v bits, composite) -> calls.
_ROUTE_RECEIPT: dict[tuple[str, int, int, bool], int] = {}


def _dump_route_receipt() -> None:
    import json

    rows = [
        {"route": r, "k_bits": k, "v_bits": v, "composite": c, "calls": n}
        for (r, k, v, c), n in sorted(_ROUTE_RECEIPT.items())
    ]
    print("[tkv route-receipt] " + json.dumps(rows), flush=True)


def _record_route(route: str, k_bits: int, v_bits: int, kv_cache: torch.Tensor) -> None:
    "Record a prefill route call when route receipts are enabled."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

    if not launch_flags().prefill_route_receipt:
        return
    composite = kv_cache.dim() == 3 and kv_cache.stride(1) != kv_cache.size(2)
    key = (route, int(k_bits), int(v_bits), bool(composite))
    if not _ROUTE_RECEIPT:
        import atexit

        atexit.register(_dump_route_receipt)
    if key not in _ROUTE_RECEIPT:
        # Named on first call as well as tallied at exit: a process that hangs
        # in shutdown never runs atexit, and the receipt is the proof.
        print(f"[tkv route-receipt+] {list(key)}", flush=True)
    _ROUTE_RECEIPT[key] = _ROUTE_RECEIPT.get(key, 0) + 1


def _turbo_attn_int8_requested() -> bool:
    "Return whether turbo_attn_int8 is requested, honoring any forced setting."
    forced, value = _TURBO_ATTN_INT8_FORCED
    if forced:
        return value
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import launch_flags

    return bool(launch_flags().prefill_int8)


def longest_walk(table_keys: int, fresh_rows: int, longest: int | None) -> int:
    """Host-known bound on the longest KV walk: it picks the build, clips the split-KV grid and sizes
    the pre-decode scratch.

    The fresh rows follow the cached prefix and need not be in any page of the block table, so they
    widen what the table holds. ``longest`` is the exact length where the caller knows it."""
    keys = int(table_keys) + int(fresh_rows)
    return min(keys, int(longest)) if longest else keys


def turbo_prefill_from_paged_cache_varlen(
    q: torch.Tensor,  # (total_q, H_q, D) bf16 — all Q tokens stacked
    kv_cache: torch.Tensor,  # (NB, BS, total_bytes) uint8
    seq_lens: torch.Tensor,  # (B,) int32 — KV length per seq
    block_table: torch.Tensor,  # (B, max_pages) int32
    cu_seqlens_q: torch.Tensor,  # (B+1,) int32 — Q offset per seq
    num_kv_heads: int,
    head_dim: int,
    k_packed_dim: int,
    v_packed_dim: int,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    k_bit_width: int = None,
    v_bit_width: int = None,
    causal: bool = True,
    softmax_scale: float | None = None,
    window_size_left: int | None = None,
    window_size_right: int | None = None,
    # Optional precomputed per-layer byte offsets (caller-side cache).
    prefill_offsets: dict | None = None,
    # Optional pre-built reinterpret views of the paged cache, reused
    # across every forward step to avoid per-call reshape cost. Shapes:
    #   k_packed_paged: (NB, BS, H_kv, k_pd/4) int32
    #   v_packed_paged: (NB, BS, H_kv, v_pd/4) int32
    #   k_norms_paged:  (NB, BS, H_kv)         bfloat16
    #   v_norms_paged:  (NB, BS, H_kv)         bfloat16
    k_packed_paged: torch.Tensor | None = None,
    v_packed_paged: torch.Tensor | None = None,
    k_norms_paged: torch.Tensor | None = None,
    v_norms_paged: torch.Tensor | None = None,
    # Optional per-step derived tensors (one set per forward, reused
    # across layers): skip the inline cumsum/pad/cast when provided.
    cu_seqlens_k_i32: torch.Tensor | None = None,
    block_table_i32: torch.Tensor | None = None,
    # Host-known KV maximum (the step's longest sequence): bounds both routes' splits.
    s_kv_py: int | None = None,
    # Host-known fewest query rows of any sequence (``_tq_min_query_len``): a
    # batch takes the int8 pre-decoded build only when every sequence is a
    # prefill chunk (``turbo_attn_int8.batch_takes_predec``). None = unknown.
    min_q_py: int | None = None,
    # Host-known query length of every sequence (``_tq_query_lens``): a mixed
    # step at a requantized width runs its prompt chunks pre-decoded and its
    # decode rows in-loop (``int8_served.mixed_runs``). None = one launch.
    q_lens_py: tuple[int, ...] | None = None,
    # ...and every sequence's KV length (``_tq_seq_lens``): a chunk is cut out
    # only over a cached prefix it can pre-decode. None = one launch.
    kv_lens_py: tuple[int, ...] | None = None,
    # ``decode_rows(s0, s1, r0, r1) -> bool``: attends sequences [s0, s1) of a
    # mixed step that are single-token rows (out rows [r0, r1)) on the decode
    # kernel; the int8 route cuts them out of its launch
    # (``int8_served.decode_runs``). None = they stay in the prefill launch.
    decode_rows=None,
    # Cold-tier LSE emit. Shape (total_q, H_q) fp32 contiguous.
    lse_out: torch.Tensor | None = None,
    # Per-head learnable-sink bias forwarded to the underlying call.
    learnable_sink: torch.Tensor | None = None,
    rel_bias: RelBias | None = None,
    # Logit soft-cap (0 = none) and per-head ALiBi slopes (fp32 ``[H_q]``),
    # forwarded to whichever prefill kernel serves the launch.
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    # Split-KV fan-out for decode-shaped (MTP verify) launches. 1 =
    # today's single-CTA-per-row grid. See ``mtp_verify_num_splits``.
    num_splits: int = 1,
    # For a verify being recorded into a CUDA graph, the most keys a sequence of
    # any replay may hold (more than the table's width: the width). None where
    # the launch runs once, for ``s_kv_py`` keys.
    replay_keys: int | None = None,
    # Ancestors-only mask over the trailing ``seqlen_q`` keys, turning a
    # chain verify block into a TREE one. ``(M, M)`` int32; None = chain.
    ancestor_mask: torch.Tensor | None = None,
    # Fresh-diagonal hybrid prefill (all four set together, or none):
    # per-seq KV positions [0, cached_len) dequantize from the paged
    # cache; [cached_len, seq_len) read the fresh codec-rotated bf16
    # current chunk in ONE launch (no LSE merge). fresh_key/fresh_value
    # are (total_q, H_kv, D) — the varlen current-chunk stack, same row
    # order as q; fresh_cached_len / fresh_off are (B,) int32
    # (fresh_off[b] = cu_seqlens_q[b] - cached_len[b]).
    fresh_key: torch.Tensor | None = None,
    fresh_value: torch.Tensor | None = None,
    fresh_cached_len: torch.Tensor | None = None,
    fresh_off: torch.Tensor | None = None,
    # Group-2 VQ codec: ``k_centroids``/``v_centroids`` are the flat
    # (256*2,) VQ codebook, not the (2**bw,) scalar Lloyd table --
    # threaded into the loader so the compiled kernel's dequant path
    # (and its own cache-key slot) matches. See tkv.runtime.attend.turbo_prefill_attend.
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    # The layer's s8 recent ring (``tkv.kernels.loaders.ring.RingLayer``):
    # the int8 route reads a sequence's ring-held codec keys from it, as the
    # SIMT decode and verify kernels do. The CuTeDSL route has no ring read.
    ring=None,
    out: torch.Tensor | None = None,  # (total_q, H_q, D) rows either route writes in place
    # Per-token KV block selections (tkv.kernels.cuda.prefill.block_sparse.BlockSparseKV):
    # the int8 route's block-sparse walk, which has no CuTeDSL twin.
    block_sparse=None,
    num_stages: int = 1,  # CuTeDSL route: the packed-code ring depth (TurboAttnCute.codec_ring)
    tile_n: int | None = None,  # CuTeDSL route: keys per block; None is prefill_tile_n(head_dim)
) -> torch.Tensor:
    "Run batched variable-length Turbo prefill from a paged cache. The query must be rotated and callers should pass softmax_scale=1.0."
    assert q.dim() == 3, f"expected (total_q, H_q, D) q, got {tuple(q.shape)}"
    total_q, H_q, D = q.shape
    assert D == head_dim
    assert H_q % num_kv_heads == 0
    H_kv = num_kv_heads
    NB, BS, total_bytes = kv_cache.shape
    device = q.device
    assert k_packed_dim % 4 == 0
    assert v_packed_dim % 4 == 0
    assert seq_lens.dim() == 1
    B = int(seq_lens.shape[0])
    assert block_table.dim() == 2 and block_table.shape[0] == B
    assert cu_seqlens_q.dim() == 1 and int(cu_seqlens_q.shape[0]) == B + 1

    # The ancestor mask indexes block-local node ids, so its extent IS the
    # verify block width. A mask sized for a different width would mask the
    # WRONG keys — finite, plausible, and wrong — so check it here, where
    # the width is a shape and needs no device sync. Verify chunks are
    # uniform-width by construction, hence the exact division.
    if ancestor_mask is not None:
        if total_q % B != 0:
            raise ValueError(
                f"ancestor_mask (tree verify) needs a uniform per-sequence query "
                f"width, but total_q={total_q} is not divisible by B={B}."
            )
        block_m = total_q // B
        if int(ancestor_mask.shape[-1]) != block_m:
            raise ValueError(
                f"ancestor_mask is {tuple(ancestor_mask.shape)} but the verify block "
                f"is {block_m} wide (total_q={total_q}, B={B}); the mask's extent must "
                f"equal the block width or it masks the wrong keys."
            )

    _hybrid = fresh_key is not None
    if _hybrid:
        assert fresh_value is not None and fresh_cached_len is not None and fresh_off is not None, (
            "hybrid fresh-diagonal requires fresh_key + fresh_value + fresh_cached_len + fresh_off"
        )

    # ONE ROUTE. Every prefill -- single sequence or batched -- takes the
    # varlen zero-copy paged path below.
    #
    # There used to be a ``B == 1`` short-circuit here onto the padded
    # dense-gather adapter (``turbo_prefill_from_paged_cache``), justified by a
    # measurement at S_kv=8192-32768 where that adapter is genuinely faster.
    # A later ``S_kv <= total_q`` gather bound -- added because the gather
    # re-packed the WHOLE context on every continuation chunk -- put that
    # entire regime out of the branch's own reach: the bound admits only a
    # symmetric fresh chunk, and ``total_q`` is capped by max_batched_tokens
    # (2048 by default). Re-measured on the domain the bound actually leaves
    # reachable -- RTX 4090, clocks locked and verified held at 2550MHz, k4v4,
    # WHOLE-ADAPTER wall time (the padded route's cost is mostly its host-side
    # staging), 30-40 interleaved reps, both arms passing ``s_kv_py`` so
    # neither pays a ``.item()`` sync the other does not. Ratio is
    # varlen/padded, so below 1.00 means varlen is faster:
    #
    #   S_kv    D256 Hq24/Hkv4   D256 Hq12/Hkv2   D128 Hq32/Hkv8   null(A/A)
    #     66        0.874            0.869            0.875        1.019-1.022
    #    256        0.873              --               --         1.018
    #   1024        0.883            0.864            0.874        1.005-1.021
    #   2048        0.977            0.868            0.993        1.003
    #   ---- default max_batched_tokens ceiling; below here is unreachable ----
    #   4096        1.031            0.930            1.083        1.001-1.002
    #   8192        1.054            0.996            1.107        1.000-1.002
    #
    # So across the WHOLE domain a default deployment can reach, the varlen
    # route is faster on every geometry -- 13% at the prompt sizes that
    # dominate, 0.7-13% even at the ceiling. The padded adapter's win survives
    # only ABOVE that ceiling, i.e. only if max_batched_tokens is raised past
    # 2048. (An earlier version of this note quoted a bigger margin; that
    # measurement did not pass ``s_kv_py`` on the padded arm, so it was
    # charging that arm a device sync production never pays.)
    #
    # It also could not carry ``ancestor_mask`` (tree verify), had to be
    # skipped under stream capture (its host-baked K extent replays as a
    # catastrophic over-read -- a hang), and could not serve split-KV. Two
    # kernels for one mathematical result, the slower one on the reachable
    # side, is not a trade worth keeping.
    #
    # Reachability, measured rather than argued: with counters compiled into
    # this file on a live TP1 server (Qwen3.8-27B-exl3, 20 short prompts,
    # prefix cache off), the padded arm resolved ZERO times. A fresh short
    # prompt never reaches this loader at all -- ``TKVCore.should_bypass``
    # sends it to ``turbo_attn_cute_bypass`` -- and every continuation chunk of an 8.5k
    # prompt had S_kv > total_q, so all 68 took varlen. The only padded
    # dispatches anywhere were boot-warmup probes, which prewarm no longer
    # issues.
    #
    # The two routes were bit-identical when this was removed, over
    # {D128, D256} x {66, 512, 2048} -- verified against a live negative
    # control (halving tile_n DOES move the bits) so the identity is a
    # measurement and not an artefact of a blind comparator. That identity is
    # now pinned by tests/test_b1_padded_varlen_route_identity.py: it is what
    # makes greedy output independent of how many requests share a step, since
    # the first decode token comes from prefill.
    #
    # ``turbo_prefill_from_paged_cache`` itself is retained -- kernel-level
    # tests and benchmarks drive the dense adapter directly.

    # ── Paged TQ loader ──
    # Skip index_select materialization: pass zero-copy views of the
    # raw paged cache + block_table; the _tq_load override does the
    # page-table lookup on the fly.
    #
    # Offsets via fused_cs_layout — see the banner above the other call
    # site in this file for why this must not reimplement the padding.
    _layout = layout_of_cache(kv_cache, H_kv, k_packed_dim, v_packed_dim)
    k_norm_off = _layout["k_norm_off"]
    v_packed_off = _layout["v_packed_off"]
    v_norm_off = _layout["v_norm_off"]
    ns = _layout["norm_stride"]

    # Zero-copy strided reinterpret views of the paged cache bytes.
    # kv_cache is (NB, BS, total_bytes) uint8; slicing the last dim
    # preserves outer strides, so each view shares storage and only the
    # data touched via on-the-fly page lookup is read from HBM.
    #
    # ALIGNMENT INVARIANT: CuTeDSL ``to_cute_tensor(packed,
    # assumed_align=16)`` demands a 16-byte-aligned data_ptr.
    # ``k_packed`` starts at offset 0 and ``v_packed`` at ``v_packed_off``,
    # which fused_cs_layout puts on a 32-byte sector boundary for every
    # shape. Norms use assumed_align=2 (bf16 always satisfies that).
    #
    # If the caller pre-built these views (engine integrations cache
    # them on TKVCore.cache_views), skip the per-call reshape/view chain.
    if k_packed_paged is None:
        k_packed_paged = (
            slot_section(kv_cache, 0, H_kv * k_packed_dim, ns, False)
            .reshape(NB, BS, H_kv, k_packed_dim)
            .view(torch.int32)
        )
    if k_norms_paged is None:
        k_norms_paged = (
            slot_section(kv_cache, k_norm_off, H_kv * NORM_BYTES, ns, True)
            .view(torch.bfloat16)
            .reshape(NB, BS, H_kv)
        )
    if v_packed_paged is None:
        v_packed_paged = (
            slot_section(kv_cache, v_packed_off, H_kv * v_packed_dim, ns, False)
            .reshape(NB, BS, H_kv, v_packed_dim)
            .view(torch.int32)
        )
    if v_norms_paged is None:
        v_norms_paged = (
            slot_section(kv_cache, v_norm_off, H_kv * NORM_BYTES, ns, True)
            .view(torch.bfloat16)
            .reshape(NB, BS, H_kv)
        )

    if k_bit_width is None:
        k_bit_width = k_packed_dim * 8 // head_dim
    if v_bit_width is None:
        v_bit_width = v_packed_dim * 8 // head_dim

    tile_n = prefill_tile_n(head_dim) if tile_n is None else int(tile_n)
    _num_stages = int(num_stages)

    # When the caller (the engine-side metadata builder — vLLM's
    # ``TkvMetadataBuilder.build`` or SGLang's ``init_forward_metadata``)
    # computes these once per forward and passes them in, skip the
    # cumsum/pad/cast here — the same tensor is reused across every
    # layer in the model.
    if cu_seqlens_k_i32 is None:
        # One scan into the int32 tail and a one-element fill: no widen, pad or narrow.
        cu_seqlens_k_i32 = torch.empty(B + 1, device=device, dtype=torch.int32)
        cu_seqlens_k_i32[:1].zero_()
        torch.cumsum(seq_lens.to(device=device), 0, dtype=torch.int32, out=cu_seqlens_k_i32[1:])
    # Guard the cu_seqlens_q cast: only allocate if the input isn't already
    # on-device int32. Under CUDAGraph capture a blind .to() even when the
    # tensor is already the right dtype+device can allocate and invalidate
    # the capture stream.
    if cu_seqlens_q.dtype == torch.int32 and cu_seqlens_q.device == device:
        cu_seqlens_q_i32 = cu_seqlens_q
    else:
        cu_seqlens_q_i32 = cu_seqlens_q.to(device=device, dtype=torch.int32)
    if block_table_i32 is None:
        block_table_i32 = block_table.to(torch.int32)

    if _BF16_STORED:
        from tkv.runtime.attend.bf16_stored_route import attend_stored

        _record_route("bf16_stored", k_bit_width, v_bit_width, kv_cache)
        return attend_stored(
            q, k_packed_paged, v_packed_paged, k_norms_paged, v_norms_paged, block_table_i32, cu_seqlens_q_i32,
            cu_seqlens_k_i32, k_centroids=k_centroids, v_centroids=v_centroids, k_bits=k_bit_width,
            v_bits=v_bit_width, vq_mode_k=vq_mode_k, vq_mode_v=vq_mode_v,
            q_lens=None if q_lens_py is None else tuple(q_lens_py), kv_lens=None if kv_lens_py is None else tuple(kv_lens_py),
            fresh=(fresh_key, fresh_value, fresh_cached_len, fresh_off), block_sparse=block_sparse,
            num_splits=num_splits, softmax_scale=softmax_scale, causal=causal, window_size_left=window_size_left,
            window_size_right=window_size_right, softcap=softcap, alibi_slopes=alibi_slopes, rel_bias=rel_bias,
            attn_sink=learnable_sink, ancestor_mask=ancestor_mask, out=out, lse_out=lse_out,
        )  # fmt: skip
    if _turbo_attn_int8_requested():
        from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
            report_fallback,
            turbo_attn_int8_unsupported_reason,
        )

        _why = turbo_attn_int8_unsupported_reason(
            head_dim=head_dim,
            kv_cache=kv_cache,
            k_packed_dim=k_packed_dim,
            v_packed_dim=v_packed_dim,
            k_bit_width=k_bit_width,
            v_bit_width=v_bit_width,
            causal=causal,
            window_size_left=window_size_left,
            window_size_right=window_size_right,
            learnable_sink=learnable_sink,
            rel_bias=rel_bias,
            ancestor_mask=ancestor_mask,
            num_splits=num_splits,
            hybrid=_hybrid,
            q_dtype=q.dtype,
            lse_out=lse_out,
            device=device,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
        if _why is None:
            _table_keys = int(block_table_i32.shape[1]) * BS
            _k_pick = longest_walk(_table_keys, total_q if _hybrid else 0, s_kv_py)
            # The step's own length still picks the build and the split of a
            # recorded verify; its grid and scratch cover every replay.
            _k_bound = (
                _k_pick if replay_keys is None else min(_table_keys, max(int(replay_keys), _k_pick))
            )
            # A caller that asked for a split (the MTP verify) keeps it and its
            # build; a prefill launch is widened by the auto-split, and a mixed
            # step with a long enough chunk runs as runs of its sequences
            # (int8_served.mixed_runs). Every choice reads host values only.
            from tkv.kernels.cuda.prefill.int8_served import served_int8_launch

            if (
                num_splits > 1
                and block_table_i32.shape[0] == 1
                and q.shape[0] in (8, 16)
                and H_kv == 2
                and k_bit_width == v_bit_width == 4
                and vq_mode_k
                and vq_mode_v
                and causal
                and fresh_key is None
                and fresh_value is None
                and ancestor_mask is None
                and block_sparse is None
                and learnable_sink is None
                and rel_bias is None
                and alibi_slopes is None
                and not softcap
                and lse_out is None
                and window_size_left in (None, -1)
                and window_size_right in (None, -1, 0)
            ):
                from tkv.runtime.attend.compact_select import measured

                compact = measured(
                    q,
                    kv_cache,
                    block_table_i32,
                    cu_seqlens_k_i32,
                    stock=num_splits,
                    ring=ring,
                    out=out,
                    kc=k_centroids,
                    vc=v_centroids,
                    scale=head_dim**-0.5 if softmax_scale is None else softmax_scale,
                )
                if compact is not None:
                    _record_route("compact_verify", k_bit_width, v_bit_width, kv_cache)
                    return compact
            _record_route("turbo_attn_int8", k_bit_width, v_bit_width, kv_cache)
            return served_int8_launch(
                q,
                kv_cache,
                block_table_i32,
                cu_seqlens_q_i32,
                cu_seqlens_k_i32,
                k_bound=_k_bound,
                k_pick=_k_pick,
                num_splits=num_splits,
                q_lens=q_lens_py,
                kv_lens=kv_lens_py,
                decode_rows=decode_rows,
                min_q=min_q_py,
                num_kv_heads=H_kv,
                layout=_layout,
                k_centroids=k_centroids,
                v_centroids=v_centroids,
                vq_mode_k=vq_mode_k,
                vq_mode_v=vq_mode_v,
                softmax_scale=softmax_scale,
                k_bit_width=k_bit_width,
                v_bit_width=v_bit_width,
                head_dim=head_dim,
                lse_out=lse_out,
                fresh_key=fresh_key,
                fresh_value=fresh_value,
                fresh_cached_len=fresh_cached_len,
                fresh_off=fresh_off,
                causal=causal,
                window_size_left=window_size_left,
                window_size_right=window_size_right,
                learnable_sink=learnable_sink,
                softcap=softcap,
                alibi_slopes=alibi_slopes,
                rel_bias=rel_bias,
                ancestor_mask=ancestor_mask,
                ring=ring,
                out=out,
                block_sparse=block_sparse,
            )
        report_fallback(_why)
    if block_sparse is not None:
        raise RuntimeError(
            "block-sparse prefill runs only on the int8 route, which this launch did not take "
            "(TKV_PREFILL_INT8 off, or turbo_attn_int8_unsupported_reason named a cause above)"
        )
    if window_size_right is not None and int(window_size_right) < -1:
        raise RuntimeError("only the int8 prefill counts a window from the first row of a step")
    _record_route("cutedsl", k_bit_width, v_bit_width, kv_cache)
    _decline = _hybrid or window_size_left is not None or window_size_right is not None
    if num_splits == 1:  # an under-filled grid splits its KV walk (cute_prefill_split)
        num_splits = cute_paged_splits(
            q, block_table_i32, BS, s_kv_py, H_kv, learnable_sink, lse_out, ancestor_mask, _decline
        )
    q_4d = q.unsqueeze(0)
    _total_q_actual = q.shape[0]
    if _hybrid:
        from tkv.kernels.loaders import HybridLoader

        loader = HybridLoader.from_compressed_with_fresh(
            # (NB, BS, H_kv, pd/4) — NOT unsqueezed; the paged loader
            # indexes [page_idx, within, head, word] via page_table.
            k_packed=k_packed_paged,
            v_packed=v_packed_paged,
            k_norms=k_norms_paged,
            v_norms=v_norms_paged,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
            fresh_k=fresh_key.unsqueeze(0),
            fresh_v=fresh_value.unsqueeze(0),
            cached_len=fresh_cached_len,
            fresh_off=fresh_off,
            k_bw=k_bit_width,
            v_bw=v_bit_width,
            is_paged=True,
            paged_block_size=BS,
            page_table=block_table_i32,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
    else:
        loader = TkvLoader.from_compressed(
            # (NB, BS, H_kv, pd/4) — NOT unsqueezed; the TKV paged loader
            # indexes [page_idx, within, head, word] via page_table.
            k_packed=k_packed_paged,
            v_packed=v_packed_paged,
            k_norms=k_norms_paged,
            v_norms=v_norms_paged,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
            k_bw=k_bit_width,
            v_bw=v_bit_width,
            is_paged=True,
            paged_block_size=BS,
            page_table=block_table_i32,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
    out_4d = _turbo_prefill_entry()(
        q_4d,
        loader=loader,
        causal=causal,
        softmax_scale=softmax_scale,
        tile_n=tile_n,
        num_stages=_num_stages,
        window_size_left=window_size_left,
        window_size_right=window_size_right,
        cu_seqlens_q=cu_seqlens_q_i32,
        cu_seqlens_k=cu_seqlens_k_i32,
        lse_out=lse_out,
        learnable_sink=learnable_sink,
        rel_bias=rel_bias,
        softcap=softcap,
        alibi_slopes=alibi_slopes,
        num_splits=num_splits,
        ancestor_mask=ancestor_mask,
        # The KV maximum, when the caller knows it, lets the hybrid int8
        # crossover bound the longest cached prefix without a sync.
        max_seqlen_k=(int(s_kv_py) if s_kv_py is not None else None),
        out=out,
    )
    return out_4d.squeeze(0)[:_total_q_actual]


# Aliases for existing callers. The canonical names are engine-neutral
# (``_from_paged_cache``); the paged byte layout is identical on every
# backend.
cute_prefill_from_vllm_cache = turbo_prefill_from_paged_cache
cute_prefill_from_vllm_cache_varlen = turbo_prefill_from_paged_cache_varlen
