# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Triton kernels for compressing and decompressing Turbo Attention data."

from __future__ import annotations

import torch
import triton
import triton.language as tl

from tkv.core import lane_dim, packed_dim, padded_dim

# ── Compress kernel ──────────────────────────────────────────────────────────


@triton.jit
def _compress_kernel(
    X_ptr,
    R_ptr,
    Boundaries_ptr,
    Packed_ptr,
    Norms_ptr,
    Scratch_ptr,
    Centroids_ptr,
    Scale_inv_ptr,
    stride_x,
    stride_p,
    M,
    HEAD_DIM: tl.constexpr,
    D_PAD: tl.constexpr,
    D_STORE: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    PACKED_DIM_PAD: tl.constexpr,
    EPB: tl.constexpr,
    BLOCK_K: tl.constexpr,
    BIT_WIDTH: tl.constexpr,
    NUM_BOUNDARIES: tl.constexpr,
    BYTE_ALIGNED: tl.constexpr,
    NORM_CORRECT: tl.constexpr,
    HAS_SCALE: tl.constexpr,
):
    pid = tl.program_id(0)
    if pid >= M:
        return

    d_idx = tl.arange(0, D_PAD)
    d_mask = d_idx < HEAD_DIM
    x_base = pid * stride_x

    x = tl.load(X_ptr + x_base + d_idx, mask=d_mask, other=0.0).to(tl.float32)
    # Per-channel pre-scale: x <- x * (1/s_c). Must happen BEFORE the
    # data-dependent L2-norm reduce; can't be folded into R.
    if HAS_SCALE:
        scale_inv = tl.load(Scale_inv_ptr + d_idx, mask=d_mask, other=1.0).to(tl.float32)
        x = x * scale_inv
    norm = tl.sqrt(tl.sum(x * x) + 1e-20)

    y = tl.zeros([D_PAD], dtype=tl.float32)
    inv_norm = 1.0 / norm
    for k in tl.static_range(D_PAD // BLOCK_K):
        k_start = k * BLOCK_K
        k_idx = k_start + tl.arange(0, BLOCK_K)
        x_tile = tl.load(X_ptr + x_base + k_idx, mask=k_idx < HEAD_DIM, other=0.0).to(tl.float32)
        if HAS_SCALE:
            s_tile = tl.load(Scale_inv_ptr + k_idx, mask=k_idx < HEAD_DIM, other=1.0).to(tl.float32)
            x_tile = x_tile * s_tile
        x_tile = x_tile * inv_norm
        R_tile = tl.load(
            R_ptr + k_idx[:, None] * D_STORE + d_idx[None, :],
            mask=(k_idx[:, None] < D_STORE) & (d_idx[None, :] < D_STORE),
            other=0.0,
        )
        y += tl.sum(x_tile[:, None] * R_tile, axis=0)

    store_mask = d_idx < D_STORE
    bucket = tl.zeros([D_PAD], dtype=tl.int32)
    for b in tl.static_range(NUM_BOUNDARIES):
        boundary = tl.load(Boundaries_ptr + b)
        bucket += (y > boundary).to(tl.int32)
    # Lanes past the stored width hold no element; their zero codes end the
    # row's last word.
    bucket = tl.where(store_mask, bucket, 0)

    # Compress-side norm correction: pre-scale `norm` by 1/||centroids[bucket]||
    # so every dequant kernel can use a single multiply by the stored norm —
    # no kernel-side L2 reduce needed. See codec.py::TkvCodec._compress.
    if NORM_CORRECT:
        cent = tl.load(Centroids_ptr + bucket).to(tl.float32)
        cent = tl.where(store_mask, cent, 0.0)
        cent_ssq = tl.sum(cent * cent)
        norm = norm * tl.rsqrt(cent_ssq + 1e-20)

    if BYTE_ALIGNED:
        # Byte-aligned packing: EPB elements per byte via reshape + sum.
        shift = (d_idx % EPB) * BIT_WIDTH
        contrib = (bucket & ((1 << BIT_WIDTH) - 1)) << shift
        contrib_nd = tl.reshape(contrib, [D_PAD // EPB, EPB])
        packed = tl.sum(contrib_nd, axis=1).to(tl.uint8)
        byte_idx = tl.arange(0, D_PAD // EPB)
        tl.store(Packed_ptr + pid * stride_p + byte_idx, packed, mask=byte_idx < PACKED_DIM)
    else:
        # Bitstream packing via scratch buffer for non-byte-aligned widths.
        scratch_base = pid * D_PAD
        tl.store(Scratch_ptr + scratch_base + d_idx, bucket.to(tl.uint8))
        tl.debug_barrier()

        out_idx = tl.arange(0, PACKED_DIM_PAD)
        packed_val = tl.zeros([PACKED_DIM_PAD], dtype=tl.int32)
        for bit_in_byte in tl.static_range(8):
            global_bit = out_idx * 8 + bit_in_byte
            elem_idx = global_bit // BIT_WIDTH
            bit_in_elem = global_bit % BIT_WIDTH
            elem_val = tl.load(
                Scratch_ptr + scratch_base + elem_idx,
                mask=(elem_idx < D_PAD) & (out_idx < PACKED_DIM),
                other=0,
            ).to(tl.int32)
            packed_val |= ((elem_val >> bit_in_elem) & 1) << bit_in_byte

        tl.store(
            Packed_ptr + pid * stride_p + out_idx,
            packed_val.to(tl.uint8),
            mask=out_idx < PACKED_DIM,
        )

    tl.store(Norms_ptr + pid, norm)


def triton_compress(
    x: torch.Tensor,
    R_fwd: torch.Tensor,
    boundaries: torch.Tensor,
    bit_width: int,
    head_dim: int,
    out_packed: torch.Tensor | None = None,
    out_norms: torch.Tensor | None = None,
    centroids: torch.Tensor | None = None,
    norm_correct: bool = False,
    per_channel_scale_inv: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    "Compresses tensors with Triton, optionally writing into provided output buffers."
    orig_shape = x.shape[:-1]
    x_flat = x.reshape(-1, head_dim).contiguous()
    M = x_flat.shape[0]
    pd = lane_dim(head_dim)
    pkd = packed_dim(bit_width, head_dim)
    block_k = min(32, pd)
    byte_aligned = 8 % bit_width == 0
    epb = 8 // bit_width if byte_aligned else 1
    pkd_pad = 1 << (pkd - 1).bit_length() if pkd > 0 else 1

    packed = (
        out_packed
        if out_packed is not None
        else torch.empty(M, pkd, dtype=torch.uint8, device=x.device)
    )
    norms = (
        out_norms if out_norms is not None else torch.empty(M, dtype=torch.float32, device=x.device)
    )

    # Scratch buffer only needed for bitstream packing.
    if not byte_aligned:
        scratch = torch.empty(M, pd, dtype=torch.uint8, device=x.device)
    else:
        scratch = packed  # unused, just needs a valid pointer

    # Centroid buffer is only read when NORM_CORRECT is True; provide a
    # valid pointer either way so Triton's address checker stays happy.
    cent_buf = centroids if (norm_correct and centroids is not None) else boundaries
    # Scale buffer mirrored the same way.
    has_scale = per_channel_scale_inv is not None
    scale_buf = per_channel_scale_inv.to(x.device).contiguous().float() if has_scale else boundaries
    _compress_kernel[(M,)](
        x_flat,
        R_fwd,
        boundaries,
        packed,
        norms,
        scratch,
        cent_buf,
        scale_buf,
        x_flat.stride(0),
        packed.stride(0),
        M,
        HEAD_DIM=head_dim,
        D_PAD=pd,
        D_STORE=padded_dim(head_dim),
        PACKED_DIM=pkd,
        PACKED_DIM_PAD=pkd_pad,
        EPB=epb,
        BLOCK_K=block_k,
        BIT_WIDTH=bit_width,
        NUM_BOUNDARIES=boundaries.shape[0],
        BYTE_ALIGNED=byte_aligned,
        NORM_CORRECT=bool(norm_correct and centroids is not None),
        HAS_SCALE=has_scale,
    )
    return packed.reshape(*orig_shape, pkd), norms.reshape(*orig_shape)


# ── Unpack helper (shared logic) ────────────────────────────────────────────
# Inlined in each kernel via constexpr branching, not a separate function,
# because Triton JIT doesn't support returning tensors from helper functions
# in all contexts.  The two paths are:
#
#   Byte-aligned:  byte_pos = idx // EPB
#                  raw = load(byte_pos)
#                  indices = (raw >> ((idx % EPB) * BIT_WIDTH)) & MASK
#
#   Bitstream:     bit_start = idx * BIT_WIDTH
#                  b0, b1 = load two bytes spanning the element
#                  indices = ((b0 >> off) | (b1 << (8 - off))) & MASK


# ── Full decompress kernel (with R_inv) ─────────────────────────────────────


@triton.jit
def _decompress_kernel(
    Packed_ptr,
    Norms_ptr,
    Centroids_ptr,
    R_inv_ptr,
    Out_ptr,
    stride_p,
    stride_o,
    M,
    HEAD_DIM: tl.constexpr,
    D_PAD: tl.constexpr,
    D_STORE: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    BLOCK_K: tl.constexpr,
    BIT_WIDTH: tl.constexpr,
    NUM_CENTROIDS: tl.constexpr,
    BYTE_ALIGNED: tl.constexpr,
    EPB: tl.constexpr,
):
    pid = tl.program_id(0)
    if pid >= M:
        return

    d_idx = tl.arange(0, D_PAD)
    packed_base = pid * stride_p
    x = tl.zeros([D_PAD], dtype=tl.float32)
    MASK: tl.constexpr = (1 << BIT_WIDTH) - 1

    for tile in tl.static_range(D_PAD // BLOCK_K):
        k_start = tile * BLOCK_K
        k_idx = k_start + tl.arange(0, BLOCK_K)

        k_in = k_idx < D_STORE
        if BYTE_ALIGNED:
            byte_pos = k_idx // EPB
            raw = tl.load(Packed_ptr + packed_base + byte_pos, mask=k_in, other=0).to(tl.int32)
            shift = (k_idx % EPB) * BIT_WIDTH
            tile_indices = (raw >> shift) & MASK
        else:
            bit_start = k_idx * BIT_WIDTH
            byte0_pos = bit_start // 8
            bit0_off = bit_start % 8
            b0 = tl.load(Packed_ptr + packed_base + byte0_pos, mask=k_in, other=0).to(tl.int32)
            byte1_pos = byte0_pos + 1
            b1 = tl.load(
                Packed_ptr + packed_base + byte1_pos, mask=k_in & (byte1_pos < PACKED_DIM), other=0
            ).to(tl.int32)
            combined = (b0 >> bit0_off) | (b1 << (8 - bit0_off))
            tile_indices = combined & MASK

        v_tile = tl.where(k_in, tl.load(Centroids_ptr + tile_indices), 0.0)
        R_tile = tl.load(
            R_inv_ptr + k_idx[:, None] * D_STORE + d_idx[None, :],
            mask=k_in[:, None] & (d_idx[None, :] < D_STORE),
            other=0.0,
        )
        x += tl.sum(v_tile[:, None] * R_tile, axis=0)

    norm = tl.load(Norms_ptr + pid)
    x = x * norm
    out_mask = d_idx < HEAD_DIM
    tl.store(Out_ptr + pid * stride_o + d_idx, x.to(Out_ptr.dtype.element_ty), mask=out_mask)


def triton_decompress(
    packed: torch.Tensor,
    norms: torch.Tensor,
    R_inv: torch.Tensor,
    centroids: torch.Tensor,
    bit_width: int,
    head_dim: int,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    """Full decompress via Triton (with R_inv rotation)."""
    orig_shape = packed.shape[:-1]
    pkd = packed_dim(bit_width, head_dim)
    packed_flat = packed.reshape(-1, pkd).contiguous()
    norms_flat = norms.reshape(-1)
    M = packed_flat.shape[0]
    pd = lane_dim(head_dim)
    block_k = min(32, pd)
    byte_aligned = 8 % bit_width == 0
    epb = 8 // bit_width if byte_aligned else 1

    if out is None:
        out = torch.empty(M, head_dim, dtype=torch.bfloat16, device=packed.device)
    else:
        out = out[:M].reshape(M, head_dim)

    _decompress_kernel[(M,)](
        packed_flat,
        norms_flat,
        centroids,
        R_inv,
        out,
        packed_flat.stride(0),
        out.stride(0),
        M,
        HEAD_DIM=head_dim,
        D_PAD=pd,
        D_STORE=padded_dim(head_dim),
        PACKED_DIM=pkd,
        BLOCK_K=block_k,
        BIT_WIDTH=bit_width,
        NUM_CENTROIDS=centroids.shape[0],
        BYTE_ALIGNED=byte_aligned,
        EPB=epb,
    )
    return out.reshape(*orig_shape, head_dim)


# ── Raw decompress kernel (no rotation, O(D)) ───────────────────────────────


@triton.jit
def _decompress_raw_kernel(
    Packed_ptr,
    Norms_ptr,
    Centroids_ptr,
    Out_ptr,
    stride_p,
    stride_o,
    M,
    D_PAD: tl.constexpr,
    D_STORE: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    BIT_WIDTH: tl.constexpr,
    NUM_CENTROIDS: tl.constexpr,
    BYTE_ALIGNED: tl.constexpr,
    EPB: tl.constexpr,
):
    pid = tl.program_id(0)
    if pid >= M:
        return

    d_idx = tl.arange(0, D_PAD)
    d_in = d_idx < D_STORE
    packed_base = pid * stride_p
    MASK: tl.constexpr = (1 << BIT_WIDTH) - 1

    if BYTE_ALIGNED:
        byte_pos = d_idx // EPB
        raw = tl.load(Packed_ptr + packed_base + byte_pos, mask=d_in, other=0).to(tl.int32)
        shift = (d_idx % EPB) * BIT_WIDTH
        indices = (raw >> shift) & MASK
    else:
        bit_start = d_idx * BIT_WIDTH
        byte0_pos = bit_start // 8
        bit0_off = bit_start % 8
        b0 = tl.load(Packed_ptr + packed_base + byte0_pos, mask=d_in, other=0).to(tl.int32)
        byte1_pos = byte0_pos + 1
        b1 = tl.load(
            Packed_ptr + packed_base + byte1_pos, mask=d_in & (byte1_pos < PACKED_DIM), other=0
        ).to(tl.int32)
        combined = (b0 >> bit0_off) | (b1 << (8 - bit0_off))
        indices = combined & MASK

    x = tl.load(Centroids_ptr + indices)
    norm = tl.load(Norms_ptr + pid)
    x = x * norm
    tl.store(Out_ptr + pid * stride_o + d_idx, x.to(Out_ptr.dtype.element_ty), mask=d_in)


# ── Fused K+V raw decompress (single kernel launch) ────────────────────────


@triton.jit
def _decompress_raw_kv_kernel(
    K_packed_ptr,
    K_norms_ptr,
    K_centroids_ptr,
    K_out_ptr,
    V_packed_ptr,
    V_norms_ptr,
    V_centroids_ptr,
    V_out_ptr,
    stride_kp,
    stride_ko,
    stride_vp,
    stride_vo,
    M,
    D_PAD: tl.constexpr,
    D_STORE: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
    K_NUM_CENTROIDS: tl.constexpr,
    V_NUM_CENTROIDS: tl.constexpr,
    K_EPB: tl.constexpr,
    V_EPB: tl.constexpr,
):
    "Decompresses K and V vectors in one kernel."
    pid = tl.program_id(0)
    if pid >= M * 2:
        return
    is_v = pid >= M
    vec_idx = pid - M if is_v else pid
    d_idx = tl.arange(0, D_PAD)
    d_in = d_idx < D_STORE

    if is_v:
        byte_pos = d_idx // V_EPB
        raw = tl.load(V_packed_ptr + vec_idx * stride_vp + byte_pos, mask=d_in, other=0).to(
            tl.int32
        )
        shift = (d_idx % V_EPB) * V_BW
        V_MASK: tl.constexpr = (1 << V_BW) - 1
        indices = (raw >> shift) & V_MASK
        x = tl.load(V_centroids_ptr + indices)
        norm = tl.load(V_norms_ptr + vec_idx)
        x = x * norm
        tl.store(
            V_out_ptr + vec_idx * stride_vo + d_idx, x.to(V_out_ptr.dtype.element_ty), mask=d_in
        )
    else:
        byte_pos = d_idx // K_EPB
        raw = tl.load(K_packed_ptr + vec_idx * stride_kp + byte_pos, mask=d_in, other=0).to(
            tl.int32
        )
        shift = (d_idx % K_EPB) * K_BW
        K_MASK: tl.constexpr = (1 << K_BW) - 1
        indices = (raw >> shift) & K_MASK
        x = tl.load(K_centroids_ptr + indices)
        norm = tl.load(K_norms_ptr + vec_idx)
        x = x * norm
        tl.store(
            K_out_ptr + vec_idx * stride_ko + d_idx, x.to(K_out_ptr.dtype.element_ty), mask=d_in
        )


def triton_decompress_raw_kv(
    k_packed: torch.Tensor,
    k_norms: torch.Tensor,
    k_centroids: torch.Tensor,
    v_packed: torch.Tensor,
    v_norms: torch.Tensor,
    v_centroids: torch.Tensor,
    k_bw: int,
    v_bw: int,
    head_dim: int,
    k_out: torch.Tensor | None = None,
    v_out: torch.Tensor | None = None,
) -> tuple:
    "Decompresses K and V using Triton; supports byte-aligned bit widths only."
    if k_bw not in (2, 4, 8) or v_bw not in (2, 4, 8):
        raise ValueError(
            f"triton_decompress_raw_kv only handles byte-aligned widths "
            f"{{2, 4, 8}} (got k_bw={k_bw}, v_bw={v_bw}). Use two "
            f"separate triton_decompress_raw calls for odd widths."
        )
    k_pkd = packed_dim(k_bw, head_dim)
    v_pkd = packed_dim(v_bw, head_dim)
    kp = k_packed.reshape(-1, k_pkd).contiguous()
    vp = v_packed.reshape(-1, v_pkd).contiguous()
    kn = k_norms.reshape(-1)
    vn = v_norms.reshape(-1)
    M = kp.shape[0]
    pd = padded_dim(head_dim)
    k_epb = 8 // k_bw
    v_epb = 8 // v_bw

    if k_out is None:
        k_out = torch.empty(M, pd, dtype=torch.bfloat16, device=kp.device)
    else:
        k_out = k_out[:M].reshape(M, pd)
    if v_out is None:
        v_out = torch.empty(M, pd, dtype=torch.bfloat16, device=vp.device)
    else:
        v_out = v_out[:M].reshape(M, pd)

    _decompress_raw_kv_kernel[(M * 2,)](
        kp,
        kn,
        k_centroids,
        k_out,
        vp,
        vn,
        v_centroids,
        v_out,
        kp.stride(0),
        k_out.stride(0),
        vp.stride(0),
        v_out.stride(0),
        M,
        D_PAD=lane_dim(head_dim),
        D_STORE=pd,
        K_PACKED_DIM=k_pkd,
        V_PACKED_DIM=v_pkd,
        K_BW=k_bw,
        V_BW=v_bw,
        K_NUM_CENTROIDS=k_centroids.shape[0],
        V_NUM_CENTROIDS=v_centroids.shape[0],
        K_EPB=k_epb,
        V_EPB=v_epb,
    )
    orig_shape = k_packed.shape[:-1]
    return k_out.reshape(*orig_shape, pd), v_out.reshape(*orig_shape, pd)


def triton_decompress_raw(
    packed: torch.Tensor,
    norms: torch.Tensor,
    centroids: torch.Tensor,
    bit_width: int,
    head_dim: int,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    """Raw decompress via Triton (no rotation). Output is D_PAD dimensional."""
    orig_shape = packed.shape[:-1]
    pkd = packed_dim(bit_width, head_dim)
    packed_flat = packed.reshape(-1, pkd).contiguous()
    norms_flat = norms.reshape(-1)
    M = packed_flat.shape[0]
    pd = padded_dim(head_dim)
    byte_aligned = 8 % bit_width == 0
    epb = 8 // bit_width if byte_aligned else 1

    if out is None:
        out = torch.empty(M, pd, dtype=torch.bfloat16, device=packed.device)
    else:
        out = out[:M].reshape(M, pd)

    _decompress_raw_kernel[(M,)](
        packed_flat,
        norms_flat,
        centroids,
        out,
        packed_flat.stride(0),
        out.stride(0),
        M,
        D_PAD=lane_dim(head_dim),
        D_STORE=pd,
        PACKED_DIM=pkd,
        BIT_WIDTH=bit_width,
        NUM_CENTROIDS=centroids.shape[0],
        BYTE_ALIGNED=byte_aligned,
        EPB=epb,
    )
    return out.reshape(*orig_shape, pd)
