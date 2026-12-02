# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Decompress paged TKV codec caches into bf16 K/V tensors."

from __future__ import annotations

import torch
import triton
import triton.language as tl

from tkv.core import is_exact_head, lane_dim

# ──────────────────────────────────────────────────────────────────────
# Triton kernel: ONE PROGRAM PER (page, kv_head). Each program walks
# all PAGE_SIZE tokens of that page in a tight Python-time-static loop,
# emitting two D-vectors (K, V) per token into the bf16 scratch.
#
# Why per-(page, head), not per-(page, token, head)?
#   * The codec cache is page-major: all PAGE_SIZE tokens of a (physical
#     page, head) live in one contiguous slab. A single program-id
#     resolves the physical page ONCE (one indirected int32 load) then
#     reuses it across all PAGE_SIZE tokens — savings: PAGE_SIZE - 1
#     redundant indices_ptr loads + the int divide we'd otherwise pay
#     to recover (page, token) from a flat program-id.
#   * Grid shrinks PAGE_SIZE× — fewer launch-overhead events, more work
#     per program for the warp scheduler to hide latency over.
#   * Each token's K/V vector still emits as a single STG.128/STG.64
#     burst when D ∈ {64, 128, 256, 512} bf16 lanes — coalesced.
# ──────────────────────────────────────────────────────────────────────


@triton.jit
def _fused_decompress_kv_kernel(
    cache_ptr,  # uint8 (num_pages_phys, page_size, total_bytes)
    out_ptr,  # bf16  (n_pages_total, page_size, 2, H_kv, D)
    indices_ptr,  # int32 (n_pages_total,)
    k_cent_ptr,  # fp32  (1<<K_BW,)
    v_cent_ptr,  # fp32  (1<<V_BW,)
    page_stride,  # bytes per physical page in cache
    token_stride,  # bytes per token's code row (= total_bytes for row slots)
    norm_token_stride,  # bytes per token's norms (page-tail: the tail's share)
    out_page_stride,  # elements per page in out
    out_token_stride,  # elements per token in out
    out_kv_stride,  # elements per K/V slice in out (= H_kv * D)
    out_head_stride,  # elements per head in out (= D)
    n_pages_total,  # total logical pages (= indices.numel())
    K_PACKED_OFF: tl.constexpr,
    K_NORM_OFF: tl.constexpr,
    V_PACKED_OFF: tl.constexpr,
    V_NORM_OFF: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    H_KV: tl.constexpr,
    D: tl.constexpr,
    D_LANES: tl.constexpr,
    PAGE_SIZE: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
):
    page_local = tl.program_id(0)
    pid_h = tl.program_id(1)

    if page_local >= n_pages_total:
        return

    # Resolve physical page index ONCE — reused across every token in
    # this page. Saves PAGE_SIZE - 1 indirected i32 loads vs the
    # per-token-program layout.
    physical_page = tl.load(indices_ptr + page_local).to(tl.int64)
    page_byte_base = physical_page * page_stride

    out_page_base = page_local * out_page_stride + pid_h * out_head_stride

    # An exact head (tkv.core.EXACT_HEAD_DIMS) tiles at its lane width and
    # reads and writes its D stored lanes.
    d = tl.arange(0, D_LANES)
    d_in = d < D

    # Per-token unrolled walk. Triton's static-range loop fully unrolls
    # at compile time when PAGE_SIZE is a constexpr — the compiler sees
    # PAGE_SIZE × (1 norm load + 1 packed load + 1 centroid gather +
    # 1 store) per K and V, and can interleave the per-token K-V loads
    # to hide the gather latency.
    #
    # Norm load: a single 16-bit load (uint16 → bf16-bitcast → fp32) per
    # K and per V — the fused_compress_store layout writes the per-(token,
    # head) L2 norm as a contiguous bf16 at K_NORM_OFF / V_NORM_OFF
    # (always 2-byte-aligned by the layout's pad-to-16 rule).
    for t in tl.static_range(PAGE_SIZE):
        token_base = page_byte_base + t * token_stride

        # ── K dequant ──
        k_pkd_base = token_base + K_PACKED_OFF + pid_h * K_PACKED_DIM
        k_norm_addr = page_byte_base + t * norm_token_stride + K_NORM_OFF + pid_h * 2

        k_norm_ptr = (cache_ptr + k_norm_addr).to(tl.pointer_type(tl.uint16, 1))
        k_norm_bits = tl.load(k_norm_ptr).to(tl.uint32)
        k_norm = (k_norm_bits << 16).to(tl.uint32, bitcast=True).to(tl.float32, bitcast=True)

        if K_BW == 4:
            # Pairs of nibbles per byte: low nibble = even d, high = odd d.
            byte_idx = d // 2
            nib_shift = (d & 1) * 4
            bytes_k = tl.load(cache_ptr + k_pkd_base + byte_idx, mask=d_in, other=0).to(tl.int32)
            k_idx = (bytes_k >> nib_shift) & 0xF
        elif K_BW == 2:
            byte_idx = d // 4
            shift = (d & 3) * 2
            bytes_k = tl.load(cache_ptr + k_pkd_base + byte_idx, mask=d_in, other=0).to(tl.int32)
            k_idx = (bytes_k >> shift) & 0x3
        else:  # K_BW == 8
            k_idx = tl.load(cache_ptr + k_pkd_base + d, mask=d_in, other=0).to(tl.int32)

        k_cent = tl.load(k_cent_ptr + k_idx).to(tl.float32)
        k_val = (k_cent * k_norm).to(tl.bfloat16)

        # ── V dequant ──
        v_pkd_base = token_base + V_PACKED_OFF + pid_h * V_PACKED_DIM
        v_norm_addr = page_byte_base + t * norm_token_stride + V_NORM_OFF + pid_h * 2

        v_norm_ptr = (cache_ptr + v_norm_addr).to(tl.pointer_type(tl.uint16, 1))
        v_norm_bits = tl.load(v_norm_ptr).to(tl.uint32)
        v_norm = (v_norm_bits << 16).to(tl.uint32, bitcast=True).to(tl.float32, bitcast=True)

        if V_BW == 4:
            byte_idx = d // 2
            nib_shift = (d & 1) * 4
            bytes_v = tl.load(cache_ptr + v_pkd_base + byte_idx, mask=d_in, other=0).to(tl.int32)
            v_idx = (bytes_v >> nib_shift) & 0xF
        elif V_BW == 2:
            byte_idx = d // 4
            shift = (d & 3) * 2
            bytes_v = tl.load(cache_ptr + v_pkd_base + byte_idx, mask=d_in, other=0).to(tl.int32)
            v_idx = (bytes_v >> shift) & 0x3
        else:  # V_BW == 8
            v_idx = tl.load(cache_ptr + v_pkd_base + d, mask=d_in, other=0).to(tl.int32)

        v_cent = tl.load(v_cent_ptr + v_idx).to(tl.float32)
        v_val = (v_cent * v_norm).to(tl.bfloat16)

        # ── Stores: out[page_local, t, 0|1, h, :] = vec ──
        out_token_base = out_page_base + t * out_token_stride
        tl.store(out_ptr + out_token_base + d, k_val, mask=d_in)
        tl.store(out_ptr + out_token_base + out_kv_stride + d, v_val, mask=d_in)


# ──────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────


def fused_decompress_kv(
    codec_cache: torch.Tensor,
    paged_kv_indptr: torch.Tensor,
    paged_kv_indices: torch.Tensor,
    paged_kv_last_page_len: torch.Tensor,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    layout: dict,
    H_kv: int,
    D: int,
    page_size: int,
    k_bw: int,
    v_bw: int,
    *,
    out_kv: torch.Tensor | None = None,
) -> torch.Tensor:
    "Decompress a paged codec cache into bf16 K/V scratch with shape `(num_pages, page_size, 2, H_kv, D)`."
    if k_bw not in (2, 4, 8) or v_bw not in (2, 4, 8):
        # The fused decompress kernel only has the byte-aligned unpack
        # branches today; bitstream packing (BW=3/5/6/7) requires a
        # straddle-aware load path that isn't implemented here. The
        # codec's standalone Python decompress handles all widths in
        # [2, 8] — use ``triton_decompress_raw`` instead, or build the
        # bitstream variant of this kernel (TODO).
        raise ValueError(
            f"k_bw / v_bw must be in {{2, 4, 8}} for fused_decompress_kv "
            f"(got k_bw={k_bw}, v_bw={v_bw}). Odd widths use the "
            f"bitstream packing which this kernel does not implement; "
            f"route through triton_decompress_raw for those widths."
        )
    if D & (D - 1) != 0 and not is_exact_head(D):
        raise ValueError(f"D must be a power of 2 or an exact head dim (got {D})")

    n_pages_total = paged_kv_indices.numel()

    if out_kv is None:
        out_kv = torch.empty(
            (n_pages_total, page_size, 2, H_kv, D),
            dtype=torch.bfloat16,
            device=codec_cache.device,
        )
    else:
        if out_kv.shape != (n_pages_total, page_size, 2, H_kv, D):
            raise ValueError(
                f"out_kv shape {tuple(out_kv.shape)} != expected "
                f"{(n_pages_total, page_size, 2, H_kv, D)}"
            )
        if out_kv.dtype != torch.bfloat16:
            raise ValueError(f"out_kv dtype must be bf16 (got {out_kv.dtype})")

    # Cache strides in BYTES (uint8 cache, last dim is total_bytes).
    cache_flat = codec_cache.reshape(-1, codec_cache.shape[-1])
    page_stride = codec_cache.stride(0)
    # Page-tail slots: code rows at the token stride less the norm tail's
    # share, norms at that share from the page base.
    norm_stride = int(layout.get("norm_stride", 0))
    token_stride = codec_cache.stride(1) - norm_stride
    norm_token_stride = norm_stride or codec_cache.stride(1)

    # Out strides in ELEMENTS (bf16 scratch).
    out_page_stride = out_kv.stride(0)
    out_token_stride = out_kv.stride(1)
    out_kv_stride = out_kv.stride(2)
    out_head_stride = out_kv.stride(3)

    # Grid: (n_pages_total, H_kv) — one program per (logical page, head).
    grid = (n_pages_total, H_kv)

    # num_warps by head dim: 2 for D <= 128 (a second warp hides
    # scoreboard latency), else 1 (register pressure at D >= 256 makes
    # the second warp a net loss).
    nw = 2 if D <= 128 else 1

    _fused_decompress_kv_kernel[grid](
        cache_flat,
        out_kv,
        paged_kv_indices,
        k_centroids,
        v_centroids,
        page_stride,
        token_stride,
        norm_token_stride,
        out_page_stride,
        out_token_stride,
        out_kv_stride,
        out_head_stride,
        n_pages_total,
        K_PACKED_OFF=int(layout["k_packed_off"]),
        K_NORM_OFF=int(layout["k_norm_off"]),
        V_PACKED_OFF=int(layout["v_packed_off"]),
        V_NORM_OFF=int(layout["v_norm_off"]),
        K_PACKED_DIM=int(layout["k_packed_bytes"] // H_kv),
        V_PACKED_DIM=int(layout["v_packed_bytes"] // H_kv),
        H_KV=int(H_kv),
        D=int(D),
        D_LANES=lane_dim(int(D)),
        PAGE_SIZE=int(page_size),
        K_BW=int(k_bw),
        V_BW=int(v_bw),
        num_warps=nw,
        # num_stages=3: the software pipeline hides the bf16-norm load /
        # centroid-gather latency across the next token's body.
        num_stages=3,
    )

    return out_kv
