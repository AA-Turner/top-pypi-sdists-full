# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Pure-Triton fused rotation, quantization, and paged KV store.

Writes the exact same ``PageLayout`` / ``LayerSlot`` byte format as
:func:`tkv.kernels.cuda_compress_store.fused_compress_store` (both row slots
and page-tail slots, ``k_bit_width`` / ``v_bit_width`` in ``[2, 8]``, bf16
norms, Hadamard rotation, optional per-channel pre-scale, optional K norm
correction, optional rotated K/V side outputs), with zero CUDA/``nvcc``
dependency so it runs identically on AMD ROCm, Intel XPU, and NVIDIA GPUs.
"""

from __future__ import annotations

from typing import Any

import torch
import triton
import triton.language as tl

from tkv.core import build_rotation_matrix, generate_wht_signs, lane_dim, packed_dim, padded_dim
from tkv.kernels.persistent_pool import persistent_pool

# Cached normalized Sylvester Hadamard rotation matrices per (d_store, device).
_ROT_CACHE: dict[tuple[int, str], torch.Tensor] = {}


def _get_rot_matrix(head_dim: int, device: torch.device) -> torch.Tensor:
    d_store = padded_dim(head_dim)
    key = (d_store, str(device))
    mat = _ROT_CACHE.get(key)
    if mat is None:
        s1, s2 = generate_wht_signs(head_dim)
        with persistent_pool():
            mat = build_rotation_matrix(s1.to(device), s2.to(device)).to(torch.float32).contiguous()
        _ROT_CACHE[key] = mat
    return mat


@triton.jit
def _store_s8_ring_row(
    y_rot,
    d,
    d_in,
    ring_q_ptr,
    ring_s_ptr,
    ring_q_base,
    ring_s_idx,
):
    """Symmetric per-head int8 quantization of a rotated vector into the s8 ring."""
    r_vec = tl.where(d_in, y_rot.to(tl.bfloat16).to(tl.float32), 0.0)
    amax = tl.max(tl.abs(r_vec), axis=0)
    inv = tl.where(amax > 0.0, 127.0 / amax, 0.0)
    q_f = r_vec * inv
    q_r = tl.where(q_f >= 0.0, q_f + 0.5, q_f - 0.5)
    q_i8 = tl.minimum(tl.maximum(q_r, -127.0), 127.0).to(tl.int8)
    tl.store(ring_q_ptr + ring_q_base + d, q_i8, mask=d_in)
    tl.store(ring_s_ptr + ring_s_idx, amax * (1.0 / 127.0))


@triton.jit
def _triton_compress_side_byte_aligned(
    x_ptr,
    r_ptr,
    bounds_ptr,
    cents_ptr,
    scale_inv_ptr,
    cache_ptr,
    rot_out_ptr,
    ring_q_ptr,
    ring_s_ptr,
    packed_addr,
    norm_addr,
    rot_out_base,
    ring_row,
    ring_q_base,
    ring_s_idx,
    HEAD_DIM: tl.constexpr,
    D_STORE: tl.constexpr,
    D_LANES: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    BIT_WIDTH: tl.constexpr,
    NUM_BOUNDARIES: tl.constexpr,
    NORM_CORRECT: tl.constexpr,
    HAS_SCALE: tl.constexpr,
    WRITE_ROT: tl.constexpr,
    WRITE_RING: tl.constexpr,
    BLOCK_K: tl.constexpr,
):
    """Rotate, quantize, and byte-aligned pack (2/4/8-bit) one (token, kv_head) vector."""
    d = tl.arange(0, D_LANES)
    d_in = d < HEAD_DIM
    store_in = d < D_STORE

    x = tl.load(x_ptr + d, mask=d_in, other=0.0).to(tl.float32)
    if HAS_SCALE:
        s_inv = tl.load(scale_inv_ptr + d, mask=d_in, other=1.0).to(tl.float32)
        x = x * s_inv
    norm = tl.sqrt(tl.sum(x * x) + 1e-20)
    inv_norm = 1.0 / norm

    # Compute y_rot = (x * inv_norm) @ R (R is symmetric orthogonal Hadamard).
    y = tl.zeros([D_LANES], dtype=tl.float32)
    for k_blk in tl.static_range(D_LANES // BLOCK_K):
        k_offs = k_blk * BLOCK_K + tl.arange(0, BLOCK_K)
        k_in = k_offs < HEAD_DIM
        xk = tl.load(x_ptr + k_offs, mask=k_in, other=0.0).to(tl.float32)
        if HAS_SCALE:
            sk = tl.load(scale_inv_ptr + k_offs, mask=k_in, other=1.0).to(tl.float32)
            xk = xk * sk
        xk = xk * inv_norm
        r_tile = tl.load(
            r_ptr + k_offs[:, None] * D_STORE + d[None, :],
            mask=(k_offs[:, None] < D_STORE) & store_in[None, :],
            other=0.0,
        )
        y += tl.sum(xk[:, None] * r_tile, axis=0)

    if WRITE_ROT:
        tl.store(rot_out_ptr + rot_out_base + d, (y * norm).to(tl.bfloat16), mask=d_in)
    if WRITE_RING:
        if ring_row >= 0:
            _store_s8_ring_row(y * norm, d, d_in, ring_q_ptr, ring_s_ptr, ring_q_base, ring_s_idx)

    bucket = tl.zeros([D_LANES], dtype=tl.int32)
    for b in tl.static_range(NUM_BOUNDARIES):
        bnd = tl.load(bounds_ptr + b)
        bucket += (y > bnd).to(tl.int32)
    bucket = tl.where(store_in, bucket, 0)

    if NORM_CORRECT:
        cent = tl.load(cents_ptr + bucket).to(tl.float32)
        cent = tl.where(store_in, cent, 0.0)
        norm = norm * tl.rsqrt(tl.sum(cent * cent) + 1e-20)

    # Store bf16 norm (2 bytes, little-endian uint8 — portable across CUDA, ROCm/HIP, XPU).
    norm_bf16 = norm.to(tl.bfloat16)
    norm_u16 = norm_bf16.to(tl.uint16, bitcast=True).to(tl.int32)
    tl.store(cache_ptr + norm_addr, (norm_u16 & 0xFF).to(tl.uint8))
    tl.store(cache_ptr + norm_addr + 1, ((norm_u16 >> 8) & 0xFF).to(tl.uint8))

    # Pack codes into cache_ptr + packed_addr.
    if BIT_WIDTH == 8:
        tl.store(cache_ptr + packed_addr + d, bucket.to(tl.uint8), mask=d < PACKED_DIM)
    elif BIT_WIDTH == 4:
        shift = (d & 1) * 4
        contrib = (bucket & 0xF) << shift
        packed = tl.sum(tl.reshape(contrib, [D_LANES // 2, 2]), axis=1).to(tl.uint8)
        b_idx = tl.arange(0, D_LANES // 2)
        tl.store(cache_ptr + packed_addr + b_idx, packed, mask=b_idx < PACKED_DIM)
    else:  # BIT_WIDTH == 2
        shift = (d & 3) * 2
        contrib = (bucket & 0x3) << shift
        packed = tl.sum(tl.reshape(contrib, [D_LANES // 4, 4]), axis=1).to(tl.uint8)
        b_idx = tl.arange(0, D_LANES // 4)
        tl.store(cache_ptr + packed_addr + b_idx, packed, mask=b_idx < PACKED_DIM)


@triton.jit
def _triton_compress_side_vq2(
    x_ptr,
    r_ptr,
    vq_cents_ptr,
    scale_inv_ptr,
    cache_ptr,
    rot_out_ptr,
    ring_q_ptr,
    ring_s_ptr,
    packed_addr,
    norm_addr,
    rot_out_base,
    ring_row,
    ring_q_base,
    ring_s_idx,
    HEAD_DIM: tl.constexpr,
    D_STORE: tl.constexpr,
    D_LANES: tl.constexpr,
    PACKED_DIM: tl.constexpr,
    BIT_WIDTH: tl.constexpr,
    VQ_NCENT: tl.constexpr,
    NORM_CORRECT: tl.constexpr,
    HAS_SCALE: tl.constexpr,
    WRITE_ROT: tl.constexpr,
    WRITE_RING: tl.constexpr,
    BLOCK_K: tl.constexpr,
):
    """Fused rotate + Group-2 VQ nearest-centroid + pack (bw=2 or bw=4) in one Triton pass."""
    d = tl.arange(0, D_LANES)
    d_in = d < HEAD_DIM
    store_in = d < D_STORE

    x = tl.load(x_ptr + d, mask=d_in, other=0.0).to(tl.float32)
    if HAS_SCALE:
        s_inv = tl.load(scale_inv_ptr + d, mask=d_in, other=1.0).to(tl.float32)
        x = x * s_inv
    norm = tl.sqrt(tl.sum(x * x) + 1e-20)
    inv_norm = 1.0 / norm

    y = tl.zeros([D_LANES], dtype=tl.float32)
    for k_blk in tl.static_range(D_LANES // BLOCK_K):
        k_offs = k_blk * BLOCK_K + tl.arange(0, BLOCK_K)
        k_in = k_offs < HEAD_DIM
        xk = tl.load(x_ptr + k_offs, mask=k_in, other=0.0).to(tl.float32)
        if HAS_SCALE:
            sk = tl.load(scale_inv_ptr + k_offs, mask=k_in, other=1.0).to(tl.float32)
            xk = xk * sk
        xk = xk * inv_norm
        r_tile = tl.load(
            r_ptr + k_offs[:, None] * D_STORE + d[None, :],
            mask=(k_offs[:, None] < D_STORE) & store_in[None, :],
            other=0.0,
        )
        y += tl.sum(xk[:, None] * r_tile, axis=0)

    if WRITE_ROT:
        tl.store(rot_out_ptr + rot_out_base + d, (y * norm).to(tl.bfloat16), mask=d_in)
    if WRITE_RING:
        if ring_row >= 0:
            _store_s8_ring_row(y * norm, d, d_in, ring_q_ptr, ring_s_ptr, ring_q_base, ring_s_idx)

    N_PAIRS: tl.constexpr = D_LANES // 2
    p_idx = tl.arange(0, N_PAIRS)
    p_in = p_idx < (D_STORE // 2)
    yx, yy = tl.split(tl.reshape(y, [N_PAIRS, 2]))

    # Vectorized chunked nearest-centroid search: 64-wide chunks for 4-bit VQ2 (256 centroids,
    # D <= 128) -> only 4 loop iterations, 32-wide for D >= 256 to stay well under 64 KiB LDS.
    BLOCK_C: tl.constexpr = (
        64 if (VQ_NCENT >= 64 and N_PAIRS <= 64) else (32 if VQ_NCENT >= 32 else 16)
    )
    pair_xy = tl.arange(0, 2)
    best_dist = tl.full([N_PAIRS], float("inf"), dtype=tl.float32)
    best_idx = tl.zeros([N_PAIRS], dtype=tl.int32)
    for c_base in range(0, VQ_NCENT, BLOCK_C):
        c_offs = c_base + tl.arange(0, BLOCK_C)
        c_xy = tl.load(vq_cents_ptr + c_offs[:, None] * 2 + pair_xy[None, :]).to(tl.float32)
        cx, cy = tl.split(c_xy)
        dx = yx[:, None] - cx[None, :]
        dy = yy[:, None] - cy[None, :]
        dist = dx * dx + dy * dy
        tile_min, tile_arg = tl.min(dist, axis=1, return_indices=True)
        better = tile_min < best_dist
        best_dist = tl.where(better, tile_min, best_dist)
        best_idx = tl.where(better, c_base + tile_arg.to(tl.int32), best_idx)

    best_idx = tl.where(p_in, best_idx, 0)

    if NORM_CORRECT:
        sel_x = tl.load(vq_cents_ptr + best_idx * 2).to(tl.float32)
        sel_y = tl.load(vq_cents_ptr + best_idx * 2 + 1).to(tl.float32)
        ssq = tl.sum(tl.where(p_in, sel_x * sel_x + sel_y * sel_y, 0.0))
        norm = norm * tl.rsqrt(ssq + 1e-20)

    # Portable little-endian uint8 bf16 norm store (CUDA, ROCm/HIP, XPU).
    norm_u16 = norm.to(tl.bfloat16).to(tl.uint16, bitcast=True).to(tl.int32)
    tl.store(cache_ptr + norm_addr, (norm_u16 & 0xFF).to(tl.uint8))
    tl.store(cache_ptr + norm_addr + 1, ((norm_u16 >> 8) & 0xFF).to(tl.uint8))

    if BIT_WIDTH == 4:
        tl.store(cache_ptr + packed_addr + p_idx, best_idx.to(tl.uint8), mask=p_idx < PACKED_DIM)
    else:  # BIT_WIDTH == 2 (4 bits/pair -> 2 pairs/byte)
        shift = (p_idx & 1) * 4
        contrib = (best_idx & 0xF) << shift
        packed = tl.sum(tl.reshape(contrib, [N_PAIRS // 2, 2]), axis=1).to(tl.uint8)
        b_idx = tl.arange(0, N_PAIRS // 2)
        tl.store(cache_ptr + packed_addr + b_idx, packed, mask=b_idx < PACKED_DIM)


@triton.jit
def _triton_compress_store_kernel(
    k_ptr,
    v_ptr,
    kv_cache_ptr,
    slot_mapping_ptr,
    r_ptr,
    k_bounds_ptr,
    v_bounds_ptr,
    k_cents_ptr,
    v_cents_ptr,
    k_scale_inv_ptr,
    v_scale_inv_ptr,
    k_rot_out_ptr,
    v_rot_out_ptr,
    ring_q_ptr,
    ring_s_ptr,
    ring_dst_ptr,
    stride_k_tok,
    stride_k_h,
    stride_v_tok,
    stride_v_h,
    stride_krot_tok,
    stride_krot_h,
    stride_vrot_tok,
    stride_vrot_h,
    stride_rq_side,
    stride_rq_row,
    stride_rq_h,
    stride_rs_side,
    stride_rs_row,
    stride_rs_h,
    page_stride,
    token_stride,
    norm_token_stride,
    num_tokens,
    PAGE_SIZE: tl.constexpr,
    H_KV: tl.constexpr,
    HEAD_DIM: tl.constexpr,
    D_STORE: tl.constexpr,
    D_LANES: tl.constexpr,
    K_PACKED_OFF: tl.constexpr,
    K_NORM_OFF: tl.constexpr,
    V_PACKED_OFF: tl.constexpr,
    V_NORM_OFF: tl.constexpr,
    K_PACKED_DIM: tl.constexpr,
    V_PACKED_DIM: tl.constexpr,
    K_BW: tl.constexpr,
    V_BW: tl.constexpr,
    K_NUM_BOUNDS: tl.constexpr,
    V_NUM_BOUNDS: tl.constexpr,
    VQ_MODE_K: tl.constexpr,
    VQ_MODE_V: tl.constexpr,
    VQ_NCENT_K: tl.constexpr,
    VQ_NCENT_V: tl.constexpr,
    K_NORM_CORRECT: tl.constexpr,
    HAS_K_SCALE: tl.constexpr,
    HAS_V_SCALE: tl.constexpr,
    WRITE_K_ROT: tl.constexpr,
    WRITE_V_ROT: tl.constexpr,
    WRITE_RING: tl.constexpr,
    BLOCK_K: tl.constexpr,
):
    """Fused rotate + quantize + scatter K and V for one (token, kv_head)."""
    tok = tl.program_id(0)
    kv_h = tl.program_id(1)
    if tok >= num_tokens:
        return

    slot = tl.load(slot_mapping_ptr + tok).to(tl.int64)
    if slot < 0:
        return

    page_id = slot // PAGE_SIZE
    tok_in_page = slot % PAGE_SIZE
    page_base = page_id * page_stride
    code_base = page_base + tok_in_page * token_stride
    norm_base = page_base + tok_in_page * norm_token_stride

    ring_row = tl.load(ring_dst_ptr + tok).to(tl.int64) if WRITE_RING else -1
    rk_q_base = ring_row * stride_rq_row + kv_h * stride_rq_h
    rv_q_base = stride_rq_side + rk_q_base
    rk_s_idx = ring_row * stride_rs_row + kv_h * stride_rs_h
    rv_s_idx = stride_rs_side + rk_s_idx

    if VQ_MODE_K:
        _triton_compress_side_vq2(
            k_ptr + tok * stride_k_tok + kv_h * stride_k_h,
            r_ptr,
            k_cents_ptr,
            k_scale_inv_ptr,
            kv_cache_ptr,
            k_rot_out_ptr,
            ring_q_ptr,
            ring_s_ptr,
            code_base + K_PACKED_OFF + kv_h * K_PACKED_DIM,
            norm_base + K_NORM_OFF + kv_h * 2,
            tok * stride_krot_tok + kv_h * stride_krot_h,
            ring_row,
            rk_q_base,
            rk_s_idx,
            HEAD_DIM=HEAD_DIM,
            D_STORE=D_STORE,
            D_LANES=D_LANES,
            PACKED_DIM=K_PACKED_DIM,
            BIT_WIDTH=K_BW,
            VQ_NCENT=VQ_NCENT_K,
            NORM_CORRECT=K_NORM_CORRECT,
            HAS_SCALE=HAS_K_SCALE,
            WRITE_ROT=WRITE_K_ROT,
            WRITE_RING=WRITE_RING,
            BLOCK_K=BLOCK_K,
        )
    else:
        _triton_compress_side_byte_aligned(
            k_ptr + tok * stride_k_tok + kv_h * stride_k_h,
            r_ptr,
            k_bounds_ptr,
            k_cents_ptr,
            k_scale_inv_ptr,
            kv_cache_ptr,
            k_rot_out_ptr,
            ring_q_ptr,
            ring_s_ptr,
            code_base + K_PACKED_OFF + kv_h * K_PACKED_DIM,
            norm_base + K_NORM_OFF + kv_h * 2,
            tok * stride_krot_tok + kv_h * stride_krot_h,
            ring_row,
            rk_q_base,
            rk_s_idx,
            HEAD_DIM=HEAD_DIM,
            D_STORE=D_STORE,
            D_LANES=D_LANES,
            PACKED_DIM=K_PACKED_DIM,
            BIT_WIDTH=K_BW,
            NUM_BOUNDARIES=K_NUM_BOUNDS,
            NORM_CORRECT=K_NORM_CORRECT,
            HAS_SCALE=HAS_K_SCALE,
            WRITE_ROT=WRITE_K_ROT,
            WRITE_RING=WRITE_RING,
            BLOCK_K=BLOCK_K,
        )
    if VQ_MODE_V:
        _triton_compress_side_vq2(
            v_ptr + tok * stride_v_tok + kv_h * stride_v_h,
            r_ptr,
            v_cents_ptr,
            v_scale_inv_ptr,
            kv_cache_ptr,
            v_rot_out_ptr,
            ring_q_ptr,
            ring_s_ptr,
            code_base + V_PACKED_OFF + kv_h * V_PACKED_DIM,
            norm_base + V_NORM_OFF + kv_h * 2,
            tok * stride_vrot_tok + kv_h * stride_vrot_h,
            ring_row,
            rv_q_base,
            rv_s_idx,
            HEAD_DIM=HEAD_DIM,
            D_STORE=D_STORE,
            D_LANES=D_LANES,
            PACKED_DIM=V_PACKED_DIM,
            BIT_WIDTH=V_BW,
            VQ_NCENT=VQ_NCENT_V,
            NORM_CORRECT=False,
            HAS_SCALE=HAS_V_SCALE,
            WRITE_ROT=WRITE_V_ROT,
            WRITE_RING=WRITE_RING,
            BLOCK_K=BLOCK_K,
        )
    else:
        _triton_compress_side_byte_aligned(
            v_ptr + tok * stride_v_tok + kv_h * stride_v_h,
            r_ptr,
            v_bounds_ptr,
            v_cents_ptr,
            v_scale_inv_ptr,
            kv_cache_ptr,
            v_rot_out_ptr,
            ring_q_ptr,
            ring_s_ptr,
            code_base + V_PACKED_OFF + kv_h * V_PACKED_DIM,
            norm_base + V_NORM_OFF + kv_h * 2,
            tok * stride_vrot_tok + kv_h * stride_vrot_h,
            ring_row,
            rv_q_base,
            rv_s_idx,
            HEAD_DIM=HEAD_DIM,
            D_STORE=D_STORE,
            D_LANES=D_LANES,
            PACKED_DIM=V_PACKED_DIM,
            BIT_WIDTH=V_BW,
            NUM_BOUNDARIES=V_NUM_BOUNDS,
            NORM_CORRECT=False,
            HAS_SCALE=HAS_V_SCALE,
            WRITE_ROT=WRITE_V_ROT,
            WRITE_RING=WRITE_RING,
            BLOCK_K=BLOCK_K,
        )


def _compress_side_general_pytorch(
    x: torch.Tensor,
    r_mat: torch.Tensor,
    bounds: torch.Tensor,
    cents: torch.Tensor | None,
    scale_inv: torch.Tensor | None,
    bw: int,
    head_dim: int,
    d_store: int,
    norm_correct: bool,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Portable PyTorch fallback for non-byte-aligned bit widths (3, 5, 6, 7)."""
    xf = x.float()
    if scale_inv is not None:
        xf = xf * scale_inv[:head_dim]
    if d_store > head_dim:
        xf = torch.nn.functional.pad(xf, (0, d_store - head_dim))
    norm = torch.sqrt((xf * xf).sum(dim=-1, keepdim=True) + 1e-20)
    y = (xf / norm) @ r_mat
    y_rot = y * norm
    bucket = torch.bucketize(y, bounds).to(torch.int32)
    norm_1d = norm.squeeze(-1)
    if norm_correct and cents is not None:
        c = cents[bucket]
        norm_1d = norm_1d * torch.rsqrt((c * c).sum(dim=-1) + 1e-20)
    # Bit-pack (N, H, d_store) -> (N, H, packed_dim) uint8.
    pd = packed_dim(bw, head_dim)
    n, h, _ = bucket.shape
    bits_total = pd * 8
    bit_pos = torch.arange(bits_total, device=x.device, dtype=torch.int64)
    elem_idx = (bit_pos // bw).clamp(max=d_store - 1)
    bit_in_elem = (bit_pos % bw).to(torch.int32)
    valid = (bit_pos // bw) < d_store
    gathered = torch.gather(bucket, -1, elem_idx.view(1, 1, -1).expand(n, h, -1))
    bits = ((gathered >> bit_in_elem) & 1) * valid.to(torch.int32)
    weights = (1 << torch.arange(8, device=x.device, dtype=torch.int32)).view(1, 1, 1, 8)
    packed = (bits.view(n, h, pd, 8) * weights).sum(dim=-1).to(torch.uint8)
    return packed, norm_1d.to(torch.bfloat16), y_rot[:, :, :head_dim].to(torch.bfloat16)


def _compress_side_vq2_pytorch(
    x: torch.Tensor,
    r_mat: torch.Tensor,
    vq_centroids: torch.Tensor,
    scale_inv: torch.Tensor | None,
    bw: int,
    head_dim: int,
    d_store: int,
    norm_correct: bool,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Portable Group-2 VQ compress: 2D codebook nearest-neighbor over adjacent rotated pairs."""
    xf = x.float()
    if scale_inv is not None:
        xf = xf * scale_inv[:head_dim]
    if d_store > head_dim:
        xf = torch.nn.functional.pad(xf, (0, d_store - head_dim))
    norm = torch.sqrt((xf * xf).sum(dim=-1, keepdim=True) + 1e-20)
    y = (xf / norm) @ r_mat
    y_rot = y * norm

    n, h, _ = y.shape
    n_pairs = d_store // 2
    pairs = y.view(n, h, n_pairs, 2)  # (N, H, D/2, 2)
    cb = vq_centroids.float().view(-1, 2)  # (C, 2), C = 4**bw
    cb_norm2 = (cb * cb).sum(dim=-1)  # (C,)
    # argmin_c ||p - c||^2 = argmin_c (|c|^2 - 2 p·c)
    scores = cb_norm2.view(1, 1, 1, -1) - 2.0 * torch.matmul(pairs, cb.t())
    pair_codes = scores.argmin(dim=-1).to(torch.int32)  # (N, H, D/2)

    norm_1d = norm.squeeze(-1)
    if norm_correct:
        sel = cb[pair_codes]  # (N, H, D/2, 2)
        norm_1d = norm_1d * torch.rsqrt((sel * sel).sum(dim=(-2, -1)) + 1e-20)

    # Bit-pack pair_codes at pair_bw = 2 * bw bits per pair into packed_dim bytes.
    pair_bw = 2 * bw
    pd = packed_dim(bw, head_dim)
    bits_total = pd * 8
    bit_pos = torch.arange(bits_total, device=x.device, dtype=torch.int64)
    p_idx = (bit_pos // pair_bw).clamp(max=n_pairs - 1)
    bit_in_p = (bit_pos % pair_bw).to(torch.int32)
    valid = (bit_pos // pair_bw) < n_pairs
    gathered = torch.gather(pair_codes, -1, p_idx.view(1, 1, -1).expand(n, h, -1))
    bits = ((gathered >> bit_in_p) & 1) * valid.to(torch.int32)
    weights = (1 << torch.arange(8, device=x.device, dtype=torch.int32)).view(1, 1, 1, 8)
    packed = (bits.view(n, h, pd, 8) * weights).sum(dim=-1).to(torch.uint8)
    return packed, norm_1d.to(torch.bfloat16), y_rot[:, :, :head_dim].to(torch.bfloat16)


def triton_compress_store(
    key: torch.Tensor,
    value: torch.Tensor,
    kv_cache: torch.Tensor,
    slot_mapping: torch.Tensor,
    k_boundaries: torch.Tensor,
    v_boundaries: torch.Tensor,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    num_kv_heads: int,
    k_centroids: torch.Tensor | None = None,
    v_centroids: torch.Tensor | None = None,
    k_norm_correction: bool = False,
    k_scale_inv: torch.Tensor | None = None,
    v_scale_inv: torch.Tensor | None = None,
    warps_per_block: int = 1,
    k_rot_out: torch.Tensor | None = None,
    v_rot_out: torch.Tensor | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    vq_k_centroids: torch.Tensor | None = None,
    vq_v_centroids: torch.Tensor | None = None,
    ring_q: torch.Tensor | None = None,
    ring_s: torch.Tensor | None = None,
    ring_dst: torch.Tensor | None = None,
    pre: Any = None,
) -> None:
    """Pure-Triton drop-in replacement for :func:`fused_compress_store`."""
    del warps_per_block, pre

    num_tokens = int(key.shape[0])
    if num_tokens <= 0:
        return

    write_ring = ring_q is not None and ring_s is not None and ring_dst is not None

    from tkv.kernels.cuda_compress_store import fused_cs_layout

    page_size = int(kv_cache.shape[1])
    total_bytes = int(kv_cache.shape[2])
    k_pd = packed_dim(k_bit_width, head_dim)
    v_pd = packed_dim(v_bit_width, head_dim)
    lay = fused_cs_layout(num_kv_heads, k_pd, v_pd, page_size=page_size)
    raw_norm_stride = int(lay.get("norm_stride", 0))
    code_stride = total_bytes - raw_norm_stride
    norm_stride = raw_norm_stride or total_bytes
    page_stride = page_size * total_bytes

    d_store = padded_dim(head_dim)
    d_lanes = lane_dim(head_dim)
    r_mat = _get_rot_matrix(head_dim, key.device)

    # Fast fused Triton kernel for byte-aligned scalar {2, 4, 8} and VQ2 {2, 4} (any per-side mix).
    k_triton_ok = (k_bit_width in (2, 4)) if vq_mode_k else (k_bit_width in (2, 4, 8))
    v_triton_ok = (v_bit_width in (2, 4)) if vq_mode_v else (v_bit_width in (2, 4, 8))
    if k_triton_ok and v_triton_ok:
        if key.stride(-1) != 1:
            key = key.contiguous()
        if value.stride(-1) != 1:
            value = value.contiguous()

        has_k_scale = k_scale_inv is not None
        has_v_scale = v_scale_inv is not None
        write_k_rot = k_rot_out is not None
        write_v_rot = v_rot_out is not None
        k_cents_arg = (
            vq_k_centroids
            if vq_mode_k and vq_k_centroids is not None
            else (k_centroids if k_centroids is not None else k_boundaries)
        )
        v_cents_arg = (
            vq_v_centroids
            if vq_mode_v and vq_v_centroids is not None
            else (v_centroids if v_centroids is not None else v_boundaries)
        )
        k_scale_arg = k_scale_inv if has_k_scale else k_boundaries
        v_scale_arg = v_scale_inv if has_v_scale else v_boundaries
        k_rot_arg = k_rot_out if write_k_rot else key
        v_rot_arg = v_rot_out if write_v_rot else value
        rq_arg = ring_q if write_ring else kv_cache
        rs_arg = ring_s if write_ring else k_boundaries
        rd_arg = ring_dst if write_ring else slot_mapping
        rq_s0 = ring_q.stride(0) if write_ring else 0
        rq_s1 = ring_q.stride(1) if write_ring else 0
        rq_s2 = ring_q.stride(2) if write_ring else 0
        rs_s0 = ring_s.stride(0) if write_ring else 0
        rs_s1 = ring_s.stride(1) if write_ring else 0
        rs_s2 = ring_s.stride(2) if write_ring else 0

        block_k = min(32, d_lanes)
        grid = (num_tokens, num_kv_heads)
        _triton_compress_store_kernel[grid](
            key,
            value,
            kv_cache,
            slot_mapping,
            r_mat,
            k_boundaries,
            v_boundaries,
            k_cents_arg,
            v_cents_arg,
            k_scale_arg,
            v_scale_arg,
            k_rot_arg,
            v_rot_arg,
            rq_arg,
            rs_arg,
            rd_arg,
            key.stride(0),
            key.stride(1),
            value.stride(0),
            value.stride(1),
            k_rot_arg.stride(0),
            k_rot_arg.stride(1),
            v_rot_arg.stride(0),
            v_rot_arg.stride(1),
            rq_s0,
            rq_s1,
            rq_s2,
            rs_s0,
            rs_s1,
            rs_s2,
            page_stride,
            code_stride,
            norm_stride,
            num_tokens,
            PAGE_SIZE=page_size,
            H_KV=num_kv_heads,
            HEAD_DIM=head_dim,
            D_STORE=d_store,
            D_LANES=d_lanes,
            K_PACKED_OFF=int(lay["k_packed_off"]),
            K_NORM_OFF=int(lay["k_norm_off"]),
            V_PACKED_OFF=int(lay["v_packed_off"]),
            V_NORM_OFF=int(lay["v_norm_off"]),
            K_PACKED_DIM=k_pd,
            V_PACKED_DIM=v_pd,
            K_BW=int(k_bit_width),
            V_BW=int(v_bit_width),
            K_NUM_BOUNDS=int(k_boundaries.numel()),
            V_NUM_BOUNDS=int(v_boundaries.numel()),
            VQ_MODE_K=bool(vq_mode_k),
            VQ_MODE_V=bool(vq_mode_v),
            VQ_NCENT_K=int(4**k_bit_width) if vq_mode_k else 16,
            VQ_NCENT_V=int(4**v_bit_width) if vq_mode_v else 16,
            K_NORM_CORRECT=bool(k_norm_correction),
            HAS_K_SCALE=has_k_scale,
            HAS_V_SCALE=has_v_scale,
            WRITE_K_ROT=write_k_rot,
            WRITE_V_ROT=write_v_rot,
            WRITE_RING=write_ring,
            BLOCK_K=block_k,
            num_warps=4,
        )
        return

    # General / Group-2 VQ path (non-byte-aligned scalar 3/5/6/7-bit or VQ2).
    valid_mask = slot_mapping >= 0
    if not bool(valid_mask.any().item()):
        return
    valid_idx = torch.nonzero(valid_mask, as_tuple=False).squeeze(-1)
    slots = slot_mapping[valid_idx].to(torch.int64)
    pages = slots // page_size
    toks = slots % page_size

    if vq_mode_k:
        assert vq_k_centroids is not None, "vq_mode_k=True requires vq_k_centroids"
        k_pkd, k_norm, k_rot = _compress_side_vq2_pytorch(
            key[valid_idx],
            r_mat,
            vq_k_centroids,
            k_scale_inv,
            k_bit_width,
            head_dim,
            d_store,
            k_norm_correction,
        )
    else:
        k_pkd, k_norm, k_rot = _compress_side_general_pytorch(
            key[valid_idx],
            r_mat,
            k_boundaries,
            k_centroids,
            k_scale_inv,
            k_bit_width,
            head_dim,
            d_store,
            k_norm_correction,
        )

    if vq_mode_v:
        assert vq_v_centroids is not None, "vq_mode_v=True requires vq_v_centroids"
        v_pkd, v_norm, v_rot = _compress_side_vq2_pytorch(
            value[valid_idx],
            r_mat,
            vq_v_centroids,
            v_scale_inv,
            v_bit_width,
            head_dim,
            d_store,
            False,
        )
    else:
        v_pkd, v_norm, v_rot = _compress_side_general_pytorch(
            value[valid_idx],
            r_mat,
            v_boundaries,
            v_centroids,
            v_scale_inv,
            v_bit_width,
            head_dim,
            d_store,
            False,
        )
    if k_rot_out is not None:
        k_rot_out[valid_idx] = k_rot
    if v_rot_out is not None:
        v_rot_out[valid_idx] = v_rot
    if write_ring:
        assert ring_q is not None and ring_s is not None and ring_dst is not None
        r_dst = ring_dst[valid_idx]
        keep = r_dst >= 0
        if bool(keep.any().item()):
            rows = r_dst[keep].long()
            for side, rot_t in ((0, k_rot[keep].float()), (1, v_rot[keep].float())):
                amax = rot_t.abs().amax(dim=-1)
                inv = torch.where(amax > 0.0, 127.0 / amax.clamp(min=1e-30), torch.zeros_like(amax))
                ring_q[side, rows] = (
                    torch.round(rot_t * inv.unsqueeze(-1)).clamp(-127, 127).to(torch.int8)
                )
                ring_s[side, rows] = amax * (1.0 / 127.0)

    flat_cache = kv_cache.view(-1)
    k_p_base = pages * page_stride + toks * code_stride + int(lay["k_packed_off"])
    v_p_base = pages * page_stride + toks * code_stride + int(lay["v_packed_off"])
    k_n_base = pages * page_stride + toks * norm_stride + int(lay["k_norm_off"])
    v_n_base = pages * page_stride + toks * norm_stride + int(lay["v_norm_off"])

    k_flat = k_pkd.reshape(valid_idx.numel(), num_kv_heads * k_pd)
    v_flat = v_pkd.reshape(valid_idx.numel(), num_kv_heads * v_pd)
    flat_cache[k_p_base[:, None] + torch.arange(k_flat.shape[1], device=key.device)] = k_flat
    flat_cache[v_p_base[:, None] + torch.arange(v_flat.shape[1], device=key.device)] = v_flat

    k_n_bytes = k_norm.contiguous().view(torch.uint8).reshape(valid_idx.numel(), num_kv_heads * 2)
    v_n_bytes = v_norm.contiguous().view(torch.uint8).reshape(valid_idx.numel(), num_kv_heads * 2)
    flat_cache[k_n_base[:, None] + torch.arange(num_kv_heads * 2, device=key.device)] = k_n_bytes
    flat_cache[v_n_base[:, None] + torch.arange(num_kv_heads * 2, device=key.device)] = v_n_bytes
