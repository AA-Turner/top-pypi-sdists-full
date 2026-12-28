# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Sparse MQA attention kernels (head_dim=256, NoPE, BF16 and 528-byte FP8 KV).

Supports Mistral 5 Nano / NemoChonk DSA sparse MQA:
- ``write_sparse_mqa_fp8_rows``: quantize ``K`` and ``V`` (``[tokens, 256]``)
  into 528-byte rows ``[K e4m3 (256) | V e4m3 (256) | 4 fp32 power-of-two scales]``
  (one scale per 128 elements).
- ``sparse_mqa_fp8_fwd``: split-K Triton sparse MQA over 528-byte FP8 rows.
- ``sparse_mqa_bf16_fwd``: split-K Triton sparse MQA over BF16 ``[K | V]`` rows.
- ``sparse_mqa_fp8_gather_bf16``: dequantize selected FP8 rows into a BF16
  ``[K | V]`` workspace for query-heavy prefills.

Every entry point also provides an exact PyTorch fallback on CPU so unit tests
and host reference checks share one API.
"""

from __future__ import annotations

import functools
import math
import os

import torch

from tkv.kernels.persistent_pool import persistent_pool

try:
    import triton
    import triton.language as tl

    _HAS_TRITON = True
except ImportError:  # pragma: no cover - CPU-only environments without triton
    triton = None  # type: ignore[assignment]
    tl = None  # type: ignore[assignment]
    _HAS_TRITON = False

FP8_SPARSE_MQA_ROW_BYTES = 528
_HEAD_DIM = 256
_GROUP_SIZE = 128
_LOG2E = 1.4426950408889634
_LOGE2 = 0.6931471805599453


def _power_of_two_ceil_f32(x: torch.Tensor) -> torch.Tensor:
    bits = x.to(torch.float32).view(torch.int32)
    return ((bits + 0x7FFFFF) & 0x7F800000).view(torch.float32)


if _HAS_TRITON:

    @triton.jit
    def _write_fp8_rows_kernel(
        key_ptr,
        value_ptr,
        key_stride,
        value_stride,
        cache_ptr,
        block_stride,
        slot_mapping_ptr,
        block_size,
        amax_floor,
        HEAD_SIZE: tl.constexpr,
        GROUP: tl.constexpr,
        ROW_BYTES: tl.constexpr,
    ):
        token = tl.program_id(0).to(tl.int64)
        slot = tl.load(slot_mapping_ptr + token).to(tl.int64)
        if slot < 0:
            return
        row = cache_ptr + (slot // block_size) * block_stride + (slot % block_size) * ROW_BYTES
        scales = (row + 2 * HEAD_SIZE).to(tl.pointer_type(tl.float32))
        cols = tl.arange(0, GROUP)
        for part in tl.static_range(2):
            src = (
                (key_ptr + token * key_stride) if part == 0 else (value_ptr + token * value_stride)
            )
            for group in tl.static_range(HEAD_SIZE // GROUP):
                x = tl.load(src + group * GROUP + cols).to(tl.float32)
                amax = tl.maximum(tl.max(tl.abs(x), axis=0), amax_floor.to(tl.float32))
                scale = amax / 448.0
                scale = ((scale.to(tl.uint32, bitcast=True) + 0x7FFFFF) & 0x7F800000).to(
                    tl.float32, bitcast=True
                )
                quant_scale = tl.where(scale == 0.0, 0.0, 1.0 / scale)
                quant = tl.clamp(x * quant_scale, -448.0, 448.0).to(tl.float8e4nv)
                tl.store(
                    row + part * HEAD_SIZE + group * GROUP + cols,
                    quant.to(tl.uint8, bitcast=True),
                )
                tl.store(scales + part * (HEAD_SIZE // GROUP) + group, scale)

    @triton.jit
    def _sparse_mqa_fp8_gather_kernel(
        kv_ptr,
        out_ptr,
        stride_kv_tok,
        stride_out_tok,
        num_rows,
        HEAD_DIM: tl.constexpr,
        GROUP: tl.constexpr,
    ):
        row = tl.program_id(0).to(tl.int64)
        if row >= num_rows:
            return
        src = kv_ptr + row * stride_kv_tok
        dst = out_ptr + row * stride_out_tok
        scales = (src + 2 * HEAD_DIM).to(tl.pointer_type(tl.float32))
        cols = tl.arange(0, GROUP)
        for part in tl.static_range(2):
            for group in tl.static_range(HEAD_DIM // GROUP):
                q = tl.load(src + part * HEAD_DIM + group * GROUP + cols).to(
                    tl.float8e4nv, bitcast=True
                )
                s = tl.load(scales + part * (HEAD_DIM // GROUP) + group)
                val = (q.to(tl.float32) * s).to(out_ptr.dtype.element_ty)
                tl.store(dst + part * HEAD_DIM + group * GROUP + cols, val)

    @triton.jit
    def _sparse_mqa_fp8_splitk_kernel(
        q_ptr,
        kv_ptr,
        indices_ptr,
        topk_len_ptr,
        partial_o_ptr,
        partial_lse_ptr,
        stride_q_tok,
        stride_q_head,
        stride_kv_tok,
        stride_idx_tok,
        stride_po_tok,
        stride_po_split,
        stride_po_head,
        stride_plse_tok,
        stride_plse_split,
        sm_scale_log2,
        num_heads,
        topk,
        num_kv_rows,
        num_splits,
        HAS_TOPK_LEN: tl.constexpr,
        BLOCK_H: tl.constexpr,
        BLOCK_N: tl.constexpr,
        HEAD_DIM: tl.constexpr,
        GROUP: tl.constexpr,
    ):
        tok = tl.program_id(0).to(tl.int64)
        split_id = tl.program_id(1).to(tl.int64)
        head_blk = tl.program_id(2).to(tl.int64)

        h_offs = head_blk * BLOCK_H + tl.arange(0, BLOCK_H)
        mask_h = h_offs < num_heads
        d_lo = tl.arange(0, GROUP)
        d_hi = GROUP + tl.arange(0, GROUP)

        q_base = q_ptr + tok * stride_q_tok + h_offs[:, None] * stride_q_head
        q0 = tl.load(q_base + d_lo[None, :], mask=mask_h[:, None], other=0.0).to(tl.bfloat16)
        q1 = tl.load(q_base + d_hi[None, :], mask=mask_h[:, None], other=0.0).to(tl.bfloat16)

        row_topk = tl.load(topk_len_ptr + tok).to(tl.int64) if HAS_TOPK_LEN else topk
        row_topk = tl.minimum(row_topk, topk)
        chunk = tl.cdiv(row_topk, num_splits)
        start = split_id * chunk
        end = tl.minimum(start + chunk, row_topk)

        e_max = tl.full([BLOCK_H], -float("inf"), dtype=tl.float32)
        e_sum = tl.zeros([BLOCK_H], dtype=tl.float32)
        acc0 = tl.zeros([BLOCK_H, GROUP], dtype=tl.float32)
        acc1 = tl.zeros([BLOCK_H, GROUP], dtype=tl.float32)

        idx_base = indices_ptr + tok * stride_idx_tok
        for pos in range(start, end, BLOCK_N):
            n_offs = pos + tl.arange(0, BLOCK_N)
            in_bounds = n_offs < end
            kv_idx = tl.load(idx_base + n_offs, mask=in_bounds, other=-1).to(tl.int64)
            mask_kv = in_bounds & (kv_idx >= 0) & (kv_idx < num_kv_rows)
            safe_idx = tl.where(mask_kv, kv_idx, 0)

            row_ptrs = kv_ptr + safe_idx[:, None] * stride_kv_tok
            scale_ptrs = (kv_ptr + safe_idx * stride_kv_tok + 2 * HEAD_DIM).to(
                tl.pointer_type(tl.float32)
            )

            sk0 = tl.load(scale_ptrs + 0, mask=mask_kv, other=0.0)
            sk1 = tl.load(scale_ptrs + 1, mask=mask_kv, other=0.0)
            sv0 = tl.load(scale_ptrs + 2, mask=mask_kv, other=0.0)
            sv1 = tl.load(scale_ptrs + 3, mask=mask_kv, other=0.0)

            k0_q = tl.load(row_ptrs + d_lo[None, :], mask=mask_kv[:, None], other=0).to(
                tl.float8e4nv, bitcast=True
            )
            k1_q = tl.load(row_ptrs + d_hi[None, :], mask=mask_kv[:, None], other=0).to(
                tl.float8e4nv, bitcast=True
            )
            k0 = (k0_q.to(tl.float32) * sk0[:, None]).to(tl.bfloat16)
            k1 = (k1_q.to(tl.float32) * sk1[:, None]).to(tl.bfloat16)

            qk = tl.dot(q0, tl.trans(k0)) + tl.dot(q1, tl.trans(k1))
            qk = qk * sm_scale_log2
            qk = tl.where(mask_h[:, None] & mask_kv[None, :], qk, -float("inf"))

            tile_max = tl.max(qk, axis=1)
            n_e_max = tl.maximum(tile_max, e_max)
            safe_max = tl.where(n_e_max == -float("inf"), 0.0, n_e_max)
            re_scale = tl.exp2(e_max - safe_max)
            p = tl.where(mask_h[:, None] & mask_kv[None, :], tl.exp2(qk - safe_max[:, None]), 0.0)
            e_sum = e_sum * re_scale + tl.sum(p, axis=1)
            acc0 = acc0 * re_scale[:, None]
            acc1 = acc1 * re_scale[:, None]

            v0_q = tl.load(row_ptrs + HEAD_DIM + d_lo[None, :], mask=mask_kv[:, None], other=0).to(
                tl.float8e4nv, bitcast=True
            )
            v1_q = tl.load(row_ptrs + HEAD_DIM + d_hi[None, :], mask=mask_kv[:, None], other=0).to(
                tl.float8e4nv, bitcast=True
            )
            v0 = (v0_q.to(tl.float32) * sv0[:, None]).to(tl.bfloat16)
            v1 = (v1_q.to(tl.float32) * sv1[:, None]).to(tl.bfloat16)

            p_bf16 = p.to(tl.bfloat16)
            acc0 = tl.dot(p_bf16, v0, acc0)
            acc1 = tl.dot(p_bf16, v1, acc1)
            e_max = n_e_max

        inv_sum = tl.where(e_sum > 0.0, 1.0 / e_sum, 0.0)
        o0 = acc0 * inv_sum[:, None]
        o1 = acc1 * inv_sum[:, None]
        lse = tl.where(e_sum > 0.0, (e_max + tl.log2(e_sum)) * 0.6931471805599453, -float("inf"))

        po_base = (
            partial_o_ptr
            + tok * stride_po_tok
            + split_id * stride_po_split
            + h_offs[:, None] * stride_po_head
        )
        tl.store(po_base + d_lo[None, :], o0, mask=mask_h[:, None])
        tl.store(po_base + d_hi[None, :], o1, mask=mask_h[:, None])
        tl.store(
            partial_lse_ptr + tok * stride_plse_tok + split_id * stride_plse_split + h_offs,
            lse,
            mask=mask_h,
        )

    @triton.jit
    def _sparse_mqa_bf16_splitk_kernel(
        q_ptr,
        kv_ptr,
        indices_ptr,
        topk_len_ptr,
        partial_o_ptr,
        partial_lse_ptr,
        stride_q_tok,
        stride_q_head,
        stride_kv_tok,
        stride_idx_tok,
        stride_po_tok,
        stride_po_split,
        stride_po_head,
        stride_plse_tok,
        stride_plse_split,
        sm_scale_log2,
        num_heads,
        topk,
        num_kv_rows,
        num_splits,
        HAS_TOPK_LEN: tl.constexpr,
        BLOCK_H: tl.constexpr,
        BLOCK_N: tl.constexpr,
        HEAD_DIM: tl.constexpr,
        GROUP: tl.constexpr,
    ):
        tok = tl.program_id(0).to(tl.int64)
        split_id = tl.program_id(1).to(tl.int64)
        head_blk = tl.program_id(2).to(tl.int64)

        h_offs = head_blk * BLOCK_H + tl.arange(0, BLOCK_H)
        mask_h = h_offs < num_heads
        d_lo = tl.arange(0, GROUP)
        d_hi = GROUP + tl.arange(0, GROUP)

        q_base = q_ptr + tok * stride_q_tok + h_offs[:, None] * stride_q_head
        q0 = tl.load(q_base + d_lo[None, :], mask=mask_h[:, None], other=0.0).to(tl.bfloat16)
        q1 = tl.load(q_base + d_hi[None, :], mask=mask_h[:, None], other=0.0).to(tl.bfloat16)

        row_topk = tl.load(topk_len_ptr + tok).to(tl.int64) if HAS_TOPK_LEN else topk
        row_topk = tl.minimum(row_topk, topk)
        chunk = tl.cdiv(row_topk, num_splits)
        start = split_id * chunk
        end = tl.minimum(start + chunk, row_topk)

        e_max = tl.full([BLOCK_H], -float("inf"), dtype=tl.float32)
        e_sum = tl.zeros([BLOCK_H], dtype=tl.float32)
        acc0 = tl.zeros([BLOCK_H, GROUP], dtype=tl.float32)
        acc1 = tl.zeros([BLOCK_H, GROUP], dtype=tl.float32)

        idx_base = indices_ptr + tok * stride_idx_tok
        for pos in range(start, end, BLOCK_N):
            n_offs = pos + tl.arange(0, BLOCK_N)
            in_bounds = n_offs < end
            kv_idx = tl.load(idx_base + n_offs, mask=in_bounds, other=-1).to(tl.int64)
            mask_kv = in_bounds & (kv_idx >= 0) & (kv_idx < num_kv_rows)
            safe_idx = tl.where(mask_kv, kv_idx, 0)

            row_ptrs = kv_ptr + safe_idx[:, None] * stride_kv_tok
            k0 = tl.load(row_ptrs + d_lo[None, :], mask=mask_kv[:, None], other=0.0).to(tl.bfloat16)
            k1 = tl.load(row_ptrs + d_hi[None, :], mask=mask_kv[:, None], other=0.0).to(tl.bfloat16)

            qk = tl.dot(q0, tl.trans(k0)) + tl.dot(q1, tl.trans(k1))
            qk = qk * sm_scale_log2
            qk = tl.where(mask_h[:, None] & mask_kv[None, :], qk, -float("inf"))

            tile_max = tl.max(qk, axis=1)
            n_e_max = tl.maximum(tile_max, e_max)
            safe_max = tl.where(n_e_max == -float("inf"), 0.0, n_e_max)
            re_scale = tl.exp2(e_max - safe_max)
            p = tl.where(mask_h[:, None] & mask_kv[None, :], tl.exp2(qk - safe_max[:, None]), 0.0)
            e_sum = e_sum * re_scale + tl.sum(p, axis=1)
            acc0 = acc0 * re_scale[:, None]
            acc1 = acc1 * re_scale[:, None]

            v0 = tl.load(row_ptrs + HEAD_DIM + d_lo[None, :], mask=mask_kv[:, None], other=0.0).to(
                tl.bfloat16
            )
            v1 = tl.load(row_ptrs + HEAD_DIM + d_hi[None, :], mask=mask_kv[:, None], other=0.0).to(
                tl.bfloat16
            )

            p_bf16 = p.to(tl.bfloat16)
            acc0 = tl.dot(p_bf16, v0, acc0)
            acc1 = tl.dot(p_bf16, v1, acc1)
            e_max = n_e_max

        inv_sum = tl.where(e_sum > 0.0, 1.0 / e_sum, 0.0)
        o0 = acc0 * inv_sum[:, None]
        o1 = acc1 * inv_sum[:, None]
        lse = tl.where(e_sum > 0.0, (e_max + tl.log2(e_sum)) * 0.6931471805599453, -float("inf"))

        po_base = (
            partial_o_ptr
            + tok * stride_po_tok
            + split_id * stride_po_split
            + h_offs[:, None] * stride_po_head
        )
        tl.store(po_base + d_lo[None, :], o0, mask=mask_h[:, None])
        tl.store(po_base + d_hi[None, :], o1, mask=mask_h[:, None])
        tl.store(
            partial_lse_ptr + tok * stride_plse_tok + split_id * stride_plse_split + h_offs,
            lse,
            mask=mask_h,
        )

    @triton.jit
    def _sparse_mqa_merge_splits_kernel(
        partial_o_ptr,
        partial_lse_ptr,
        out_ptr,
        lse_out_ptr,
        stride_po_tok,
        stride_po_split,
        stride_po_head,
        stride_plse_tok,
        stride_plse_split,
        stride_o_tok,
        stride_o_head,
        stride_lse_tok,
        num_splits,
        HEAD_DIM: tl.constexpr,
        WRITE_LSE: tl.constexpr,
    ):
        tok = tl.program_id(0).to(tl.int64)
        head = tl.program_id(1).to(tl.int64)
        d_offs = tl.arange(0, HEAD_DIM)

        max_lse = -float("inf")
        for s in range(num_splits):
            lse = tl.load(partial_lse_ptr + tok * stride_plse_tok + s * stride_plse_split + head)
            max_lse = tl.maximum(max_lse, lse)

        safe_max = tl.where(max_lse == -float("inf"), 0.0, max_lse)
        sum_exp = 0.0
        acc = tl.zeros([HEAD_DIM], dtype=tl.float32)
        for s in range(num_splits):
            lse = tl.load(partial_lse_ptr + tok * stride_plse_tok + s * stride_plse_split + head)
            w = tl.where(lse == -float("inf"), 0.0, tl.exp(lse - safe_max))
            po = tl.load(
                partial_o_ptr
                + tok * stride_po_tok
                + s * stride_po_split
                + head * stride_po_head
                + d_offs
            )
            acc += w * po
            sum_exp += w

        inv = tl.where(sum_exp > 0.0, 1.0 / sum_exp, 0.0)
        tl.store(
            out_ptr + tok * stride_o_tok + head * stride_o_head + d_offs,
            (acc * inv).to(out_ptr.dtype.element_ty),
        )
        if WRITE_LSE:
            final_lse = tl.where(sum_exp > 0.0, max_lse + tl.log(sum_exp), float("inf"))
            tl.store(lse_out_ptr + tok * stride_lse_tok + head, final_lse)


def _supports_triton_fp8(device: torch.device) -> bool:
    if not (_HAS_TRITON and device.type == "cuda"):
        return False
    major, minor = torch.cuda.get_device_capability(device)
    return (major, minor) >= (8, 9)


def _choose_splits(num_tokens: int, topk: int, device: torch.device) -> int:
    if topk <= 128 or num_tokens >= 128:
        return 1
    sm_count = torch.cuda.get_device_properties(device).multi_processor_count
    target = max(1, sm_count // max(1, num_tokens))
    for cand in (16, 8, 4, 2, 1):
        if cand <= target and topk >= cand * 128:
            return cand
    return 1


def write_sparse_mqa_fp8_rows(
    key: torch.Tensor,
    value: torch.Tensor,
    cache: torch.Tensor,
    slot_mapping: torch.Tensor,
    *,
    scale_floor: float = 0.0,
) -> None:
    """Quantize ``key`` and ``value`` (``[tokens, 256]``) into 528-byte FP8 rows."""
    if not (math.isfinite(scale_floor) and scale_floor >= 0.0):
        raise ValueError(f"scale_floor must be finite and non-negative, got {scale_floor!r}")
    if cache.dtype != torch.uint8 or cache.shape[-1] != FP8_SPARSE_MQA_ROW_BYTES:
        raise ValueError(
            f"Expected uint8 cache with last dim {FP8_SPARSE_MQA_ROW_BYTES}, got {cache.dtype} {tuple(cache.shape)}"
        )
    key = key.reshape(-1, _HEAD_DIM).contiguous()
    value = value.reshape(-1, _HEAD_DIM).contiguous()
    num_tokens = int(slot_mapping.shape[0])
    if num_tokens == 0:
        return
    if _supports_triton_fp8(cache.device):
        if cache.ndim == 2:
            cache_3d = cache.unsqueeze(0)
        else:
            cache_3d = cache
        _write_fp8_rows_kernel[(num_tokens,)](
            key,
            value,
            key.stride(0),
            value.stride(0),
            cache_3d,
            cache_3d.stride(0),
            slot_mapping,
            cache_3d.shape[1],
            448.0 * float(scale_floor),
            HEAD_SIZE=_HEAD_DIM,
            GROUP=_GROUP_SIZE,
            ROW_BYTES=FP8_SPARSE_MQA_ROW_BYTES,
            num_warps=1,
        )
        return
    # Sync-free vectorized PyTorch path (CPU and SM86 where Triton lacks fp8e4nv; CUDA-graph-safe)
    flat_cache = cache.reshape(-1, FP8_SPARSE_MQA_ROW_BYTES)
    if key.shape[0] == 0:
        return
    valid = slot_mapping >= 0
    safe_slots = slot_mapping.clamp(min=0).long()
    kv = torch.cat([key, value], dim=-1).float().reshape(-1, 4, _GROUP_SIZE)
    amax = kv.abs().amax(dim=-1, keepdim=True).clamp_min(448.0 * float(scale_floor))
    scale = _power_of_two_ceil_f32(amax / 448.0)
    qscale = torch.where(scale == 0.0, torch.zeros_like(scale), 1.0 / scale)
    q = (
        (kv * qscale)
        .clamp(-448.0, 448.0)
        .to(torch.float8_e4m3fn)
        .view(torch.uint8)
        .reshape(-1, 2 * _HEAD_DIM)
    )
    s_bytes = scale.squeeze(-1).contiguous().view(torch.uint8)
    rows_out = torch.cat([q, s_bytes], dim=-1)
    existing = flat_cache.index_select(0, safe_slots)
    merged = torch.where(valid.unsqueeze(-1), rows_out, existing)
    flat_cache.index_copy_(0, safe_slots, merged)


def sparse_mqa_fp8_gather_bf16(
    kv_cache: torch.Tensor,
    *,
    num_rows: int | None = None,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    """Dequantize 528-byte FP8 rows into BF16 ``[num_rows, 512]`` (``[K | V]``)."""
    flat = kv_cache.reshape(-1, FP8_SPARSE_MQA_ROW_BYTES)
    n = flat.shape[0] if num_rows is None else int(num_rows)
    if out is None:
        out = torch.empty((n, 2 * _HEAD_DIM), dtype=torch.bfloat16, device=kv_cache.device)
    if n == 0:
        return out
    if _supports_triton_fp8(flat.device):
        _sparse_mqa_fp8_gather_kernel[(n,)](
            flat,
            out,
            flat.stride(0),
            out.stride(0),
            n,
            HEAD_DIM=_HEAD_DIM,
            GROUP=_GROUP_SIZE,
            num_warps=2,
        )
        return out
    src = flat[:n]
    q_kv = src[:, : 2 * _HEAD_DIM].view(torch.float8_e4m3fn).float().reshape(n, 4, _GROUP_SIZE)
    scales = src[:, 2 * _HEAD_DIM :].contiguous().view(torch.float32).unsqueeze(-1)
    out.copy_((q_kv * scales).reshape(n, 2 * _HEAD_DIM).to(torch.bfloat16))
    return out


def _sparse_mqa_ref(
    q: torch.Tensor,
    kv_bf16: torch.Tensor,
    indices: torch.Tensor,
    sm_scale: float,
    topk_length: torch.Tensor | None = None,
    return_lse: bool = False,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    num_tokens, num_heads, head_dim = q.shape
    assert head_dim == _HEAD_DIM
    num_kv = kv_bf16.shape[0]
    out = torch.zeros_like(q)
    lse_out = torch.full(
        (num_tokens, num_heads), float("inf"), dtype=torch.float32, device=q.device
    )
    for t in range(num_tokens):
        row_k = int(topk_length[t].item()) if topk_length is not None else indices.shape[1]
        idx = indices[t, :row_k]
        valid = (idx >= 0) & (idx < num_kv)
        idx = idx[valid].long()
        if idx.numel() == 0:
            continue
        kv_sel = kv_bf16.index_select(0, idx)
        k = kv_sel[:, :_HEAD_DIM].float()
        v = kv_sel[:, _HEAD_DIM:].float()
        scores = torch.matmul(q[t].float(), k.transpose(0, 1)) * sm_scale
        lse = torch.logsumexp(scores, dim=-1)
        probs = torch.softmax(scores, dim=-1)
        out[t] = torch.matmul(probs, v).to(q.dtype)
        lse_out[t] = lse
    return (out, lse_out) if return_lse else out


def sparse_mqa_fp8_fwd(
    q: torch.Tensor,
    kv_cache: torch.Tensor,
    indices: torch.Tensor,
    sm_scale: float,
    *,
    topk_length: torch.Tensor | None = None,
    num_kv_splits: int | None = None,
    return_lse: bool = False,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    """Sparse MQA forward over 528-byte FP8 ``[K | V | 4*scale]`` rows."""
    num_tokens, num_heads, head_dim = q.shape
    assert head_dim == _HEAD_DIM, f"Expected head_dim={_HEAD_DIM}, got {head_dim}"
    flat_kv = kv_cache.reshape(-1, FP8_SPARSE_MQA_ROW_BYTES)
    topk = int(indices.shape[1])
    if num_tokens == 0:
        out = torch.empty_like(q)
        if return_lse:
            return out, torch.empty((0, num_heads), dtype=torch.float32, device=q.device)
        return out
    if not _supports_triton_fp8(q.device):
        kv_bf16 = sparse_mqa_fp8_gather_bf16(flat_kv)
        return sparse_mqa_bf16_fwd(
            q,
            kv_bf16,
            indices,
            sm_scale,
            topk_length=topk_length,
            num_kv_splits=num_kv_splits,
            return_lse=return_lse,
        )

    splits = num_kv_splits or _choose_splits(num_tokens, topk, q.device)
    block_h = 16 if num_heads <= 16 else (32 if num_heads <= 32 else 64)
    head_blocks = triton.cdiv(num_heads, block_h)
    partial_o = torch.empty(
        (num_tokens, splits, num_heads, _HEAD_DIM), dtype=torch.float32, device=q.device
    )
    partial_lse = torch.empty((num_tokens, splits, num_heads), dtype=torch.float32, device=q.device)
    _sparse_mqa_fp8_splitk_kernel[(num_tokens, splits, head_blocks)](
        q,
        flat_kv,
        indices,
        topk_length if topk_length is not None else indices,
        partial_o,
        partial_lse,
        q.stride(0),
        q.stride(1),
        flat_kv.stride(0),
        indices.stride(0),
        partial_o.stride(0),
        partial_o.stride(1),
        partial_o.stride(2),
        partial_lse.stride(0),
        partial_lse.stride(1),
        sm_scale * _LOG2E,
        num_heads,
        topk,
        flat_kv.shape[0],
        splits,
        HAS_TOPK_LEN=topk_length is not None,
        BLOCK_H=block_h,
        BLOCK_N=64,
        HEAD_DIM=_HEAD_DIM,
        GROUP=_GROUP_SIZE,
        num_warps=4,
    )
    out = torch.empty_like(q)
    lse_out = torch.empty((num_tokens, num_heads), dtype=torch.float32, device=q.device)
    _sparse_mqa_merge_splits_kernel[(num_tokens, num_heads)](
        partial_o,
        partial_lse,
        out,
        lse_out,
        partial_o.stride(0),
        partial_o.stride(1),
        partial_o.stride(2),
        partial_lse.stride(0),
        partial_lse.stride(1),
        out.stride(0),
        out.stride(1),
        lse_out.stride(0),
        splits,
        HEAD_DIM=_HEAD_DIM,
        WRITE_LSE=return_lse,
        num_warps=4,
    )
    return (out, lse_out) if return_lse else out


def sparse_mqa_bf16_fwd(
    q: torch.Tensor,
    kv_cache: torch.Tensor,
    indices: torch.Tensor,
    sm_scale: float,
    *,
    topk_length: torch.Tensor | None = None,
    num_kv_splits: int | None = None,
    return_lse: bool = False,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    """Sparse MQA forward over BF16 ``[K (256) | V (256)]`` rows."""
    num_tokens, num_heads, head_dim = q.shape
    assert head_dim == _HEAD_DIM, f"Expected head_dim={_HEAD_DIM}, got {head_dim}"
    flat_kv = kv_cache.reshape(-1, 2 * _HEAD_DIM)
    topk = int(indices.shape[1])
    if num_tokens == 0:
        out = torch.empty_like(q)
        if return_lse:
            return out, torch.empty((0, num_heads), dtype=torch.float32, device=q.device)
        return out
    if not (q.is_cuda and _HAS_TRITON):
        return _sparse_mqa_ref(q, flat_kv, indices, sm_scale, topk_length, return_lse)

    splits = num_kv_splits or _choose_splits(num_tokens, topk, q.device)
    block_h = 16 if num_heads <= 16 else (32 if num_heads <= 32 else 64)
    head_blocks = triton.cdiv(num_heads, block_h)
    partial_o = torch.empty(
        (num_tokens, splits, num_heads, _HEAD_DIM), dtype=torch.float32, device=q.device
    )
    partial_lse = torch.empty((num_tokens, splits, num_heads), dtype=torch.float32, device=q.device)
    _sparse_mqa_bf16_splitk_kernel[(num_tokens, splits, head_blocks)](
        q,
        flat_kv,
        indices,
        topk_length if topk_length is not None else indices,
        partial_o,
        partial_lse,
        q.stride(0),
        q.stride(1),
        flat_kv.stride(0),
        indices.stride(0),
        partial_o.stride(0),
        partial_o.stride(1),
        partial_o.stride(2),
        partial_lse.stride(0),
        partial_lse.stride(1),
        sm_scale * _LOG2E,
        num_heads,
        topk,
        flat_kv.shape[0],
        splits,
        HAS_TOPK_LEN=topk_length is not None,
        BLOCK_H=block_h,
        BLOCK_N=64,
        HEAD_DIM=_HEAD_DIM,
        GROUP=_GROUP_SIZE,
        num_warps=4,
    )
    out = torch.empty_like(q)
    lse_out = torch.empty((num_tokens, num_heads), dtype=torch.float32, device=q.device)
    _sparse_mqa_merge_splits_kernel[(num_tokens, num_heads)](
        partial_o,
        partial_lse,
        out,
        lse_out,
        partial_o.stride(0),
        partial_o.stride(1),
        partial_o.stride(2),
        partial_lse.stride(0),
        partial_lse.stride(1),
        out.stride(0),
        out.stride(1),
        lse_out.stride(0),
        splits,
        HEAD_DIM=_HEAD_DIM,
        WRITE_LSE=return_lse,
        num_warps=4,
    )
    return (out, lse_out) if return_lse else out


# ---------------------------------------------------------------------------
# Calibrated k4v4 (WHT-rotated 4-bit Lloyd-Max) Sparse MQA KV cache
# ---------------------------------------------------------------------------
# Row layout: 264 bytes per token (2x smaller than FP8, 4x smaller than BF16):
#   bytes [0..128):   256 x 4-bit K codes (2 nibbles/byte: low=even, high=odd)
#   bytes [128..256): 256 x 4-bit V codes (2 nibbles/byte: low=even, high=odd)
#   bytes [256..260): fp32 K norm (rms = ||K_rot||_2 / sqrt(256))
#   bytes [260..264): fp32 V norm (rms = ||V_rot||_2 / sqrt(256))

K4V4_SPARSE_MQA_ROW_BYTES = _HEAD_DIM + 8  # 128 + 128 + 4 + 4 = 264 bytes

# Standard N(0, 1) 16-level Lloyd-Max centroids (fallback when no calibration file is loaded).
DEFAULT_GAUSSIAN_4BIT_CENTROIDS: tuple[float, ...] = (
    -2.73259,
    -2.06902,
    -1.61805,
    -1.25622,
    -0.94234,
    -0.65676,
    -0.38805,
    -0.12840,
    0.12840,
    0.38805,
    0.65676,
    0.94234,
    1.25622,
    1.61805,
    2.06902,
    2.73259,
)

_WHT256_CACHE: dict[tuple[torch.device, torch.dtype], torch.Tensor] = {}


def _wht256_matrix(device: torch.device, dtype: torch.dtype) -> torch.Tensor:
    key = (device, dtype)
    mat = _WHT256_CACHE.get(key)
    if mat is None:
        h = torch.tensor([[1.0, 1.0], [1.0, -1.0]], dtype=torch.float32)
        for _ in range(7):  # 2^8 = 256
            h = torch.kron(h, torch.tensor([[1.0, 1.0], [1.0, -1.0]], dtype=torch.float32))
        with persistent_pool():
            mat = (h * (1.0 / 16.0)).to(device=device, dtype=dtype).contiguous()
        _WHT256_CACHE[key] = mat
    return mat


def wht_256(x: torch.Tensor) -> torch.Tensor:
    """Apply normalized 256x256 orthogonal Walsh-Hadamard transform along the last dim."""
    h = _wht256_matrix(x.device, x.dtype)
    return torch.matmul(x, h)


def warm_wht256(device: torch.device) -> None:
    """Pre-build cached WHT-256 matrices before CUDA graph capture."""
    for dt in (torch.bfloat16, torch.float16, torch.float32):
        _wht256_matrix(device, dt)


@torch.no_grad()
def fit_lloyd_max_4bit(
    samples: torch.Tensor,
    *,
    num_iters: int = 25,
    max_samples: int = 2_000_000,
) -> torch.Tensor:
    """Fit 16 sorted Lloyd-Max centroids on unit-RMS WHT-rotated coordinates (``[N, 256]``)."""
    x = samples.float().reshape(-1, _HEAD_DIM)
    rms = x.pow(2).mean(dim=-1, keepdim=True).sqrt().clamp_min(1e-6)
    u = (x / rms).reshape(-1)
    if u.numel() > max_samples:
        step = max(1, u.numel() // max_samples)
        u = u[::step][:max_samples]
    c = torch.tensor(DEFAULT_GAUSSIAN_4BIT_CENTROIDS, dtype=torch.float32, device=u.device)
    for _ in range(num_iters):
        mids = 0.5 * (c[:-1] + c[1:])
        idx = torch.bucketize(u, mids)
        counts = torch.bincount(idx, minlength=16).float()
        sums = torch.zeros(16, dtype=torch.float32, device=u.device)
        sums.scatter_add_(0, idx, u)
        non_empty = counts > 0
        c = torch.where(non_empty, sums / counts.clamp_min(1.0), c)
    return c.sort().values


if _HAS_TRITON:

    @triton.jit
    def _sparse_mqa_k4v4_splitk_kernel(
        q_ptr,  # [T, H, 256] (WHT-rotated Q, bf16/fp16)
        kv_ptr,  # [num_slots, 264] uint8
        k_cb_ptr,  # [16] fp32 K centroids
        v_cb_ptr,  # [16] fp32 V centroids
        idx_ptr,  # [T, topk] int32
        topk_len_ptr,  # [T] int32
        out_part_ptr,  # [T, splits, H, 256] fp32
        lse_part_ptr,  # [T, splits, H] fp32
        q_s0,
        q_s1,
        kv_s0,
        idx_s0,
        op_s0,
        op_s1,
        op_s2,
        lp_s0,
        lp_s1,
        sm_scale_log2,
        num_heads,
        topk,
        num_kv_rows,
        num_splits,
        HAS_TOPK_LEN: tl.constexpr,
        BLOCK_H: tl.constexpr,
        BLOCK_N: tl.constexpr,
        HEAD_DIM: tl.constexpr,
    ):
        pid_t = tl.program_id(0)
        pid_s = tl.program_id(1)
        pid_hb = tl.program_id(2)

        row_topk = tl.load(topk_len_ptr + pid_t) if HAS_TOPK_LEN else topk
        per_split = tl.cdiv(row_topk, num_splits)
        split_start = pid_s * per_split
        split_end = tl.minimum(split_start + per_split, row_topk)

        offs_h = pid_hb * BLOCK_H + tl.arange(0, BLOCK_H)
        h_mask = offs_h < num_heads
        offs_pair = tl.arange(0, HEAD_DIM // 2)  # 0..127 (each byte holds 2 nibbles)
        offs_even = offs_pair * 2
        offs_odd = offs_pair * 2 + 1

        q_base = q_ptr + pid_t * q_s0 + offs_h[:, None] * q_s1
        q_e = tl.load(q_base + offs_even[None, :], mask=h_mask[:, None], other=0.0).to(tl.bfloat16)
        q_o = tl.load(q_base + offs_odd[None, :], mask=h_mask[:, None], other=0.0).to(tl.bfloat16)

        m_i = tl.full([BLOCK_H], float("-inf"), dtype=tl.float32)
        l_i = tl.zeros([BLOCK_H], dtype=tl.float32)
        acc_e = tl.zeros([BLOCK_H, HEAD_DIM // 2], dtype=tl.float32)
        acc_o = tl.zeros([BLOCK_H, HEAD_DIM // 2], dtype=tl.float32)

        n_offs = tl.arange(0, BLOCK_N)
        for n_start in range(split_start, split_end, BLOCK_N):
            cur_n = n_start + n_offs
            n_mask = cur_n < split_end
            slots = tl.load(idx_ptr + pid_t * idx_s0 + cur_n, mask=n_mask, other=-1)
            valid = n_mask & (slots >= 0) & (slots < num_kv_rows)
            safe_slots = tl.where(valid, slots, 0).to(tl.int64)
            row_ptrs = kv_ptr + safe_slots[:, None] * kv_s0

            # Unpack 4-bit K codes & lookup centroids
            k_bytes = tl.load(row_ptrs + offs_pair[None, :], mask=valid[:, None], other=0)
            k_lo = (k_bytes & 0x0F).to(tl.int32)
            k_hi = ((k_bytes >> 4) & 0x0F).to(tl.int32)
            k_scale = tl.load(
                (kv_ptr + safe_slots * kv_s0 + HEAD_DIM).to(tl.pointer_type(tl.float32)),
                mask=valid,
                other=0.0,
            )
            ke = (tl.load(k_cb_ptr + k_lo) * k_scale[:, None]).to(tl.bfloat16)
            ko = (tl.load(k_cb_ptr + k_hi) * k_scale[:, None]).to(tl.bfloat16)

            # QK^T via BF16 Tensor Cores with FP32 accumulation
            qk = tl.dot(q_e, tl.trans(ke)) + tl.dot(q_o, tl.trans(ko))
            qk = tl.where(valid[None, :], qk * sm_scale_log2, float("-inf"))

            row_max = tl.max(qk, axis=1)
            m_new = tl.maximum(m_i, row_max)
            alpha = tl.where(m_i == float("-inf"), 0.0, tl.math.exp2(m_i - m_new))
            p = tl.where(valid[None, :], tl.math.exp2(qk - m_new[:, None]), 0.0)
            l_i = l_i * alpha + tl.sum(p, axis=1)
            acc_e = acc_e * alpha[:, None]
            acc_o = acc_o * alpha[:, None]

            # Unpack 4-bit V codes & lookup centroids
            v_bytes = tl.load(
                row_ptrs + (HEAD_DIM // 2) + offs_pair[None, :], mask=valid[:, None], other=0
            )
            v_lo = (v_bytes & 0x0F).to(tl.int32)
            v_hi = ((v_bytes >> 4) & 0x0F).to(tl.int32)
            v_scale = tl.load(
                (kv_ptr + safe_slots * kv_s0 + HEAD_DIM + 4).to(tl.pointer_type(tl.float32)),
                mask=valid,
                other=0.0,
            )
            ve = (tl.load(v_cb_ptr + v_lo) * v_scale[:, None]).to(tl.bfloat16)
            vo = (tl.load(v_cb_ptr + v_hi) * v_scale[:, None]).to(tl.bfloat16)

            p_bf16 = p.to(tl.bfloat16)
            acc_e += tl.dot(p_bf16, ve)
            acc_o += tl.dot(p_bf16, vo)
            m_i = m_new

        inv_l = tl.where(l_i > 0.0, 1.0 / l_i, 0.0)
        lse = tl.where(l_i > 0.0, m_i + tl.math.log2(l_i), float("-inf"))
        op_base = out_part_ptr + pid_t * op_s0 + pid_s * op_s1 + offs_h[:, None] * op_s2
        tl.store(op_base + offs_even[None, :], acc_e * inv_l[:, None], mask=h_mask[:, None])
        tl.store(op_base + offs_odd[None, :], acc_o * inv_l[:, None], mask=h_mask[:, None])
        tl.store(
            lse_part_ptr + pid_t * lp_s0 + pid_s * lp_s1 + offs_h,
            lse,
            mask=h_mask,
        )


def write_sparse_mqa_k4v4_rows(
    key: torch.Tensor,
    value: torch.Tensor,
    cache: torch.Tensor,
    slot_mapping: torch.Tensor,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
) -> None:
    """WHT-rotate and quantize ``key``/``value`` ``[T, 256]`` into 264-byte calibrated k4v4 rows (sync-free)."""
    flat_cache = cache.reshape(-1, K4V4_SPARSE_MQA_ROW_BYTES)
    if key.shape[0] == 0:
        return
    valid = slot_mapping >= 0
    safe_slots = slot_mapping.clamp(min=0).long()

    k_rot = wht_256(key.float())
    v_rot = wht_256(value.float())
    k_rms = k_rot.pow(2).mean(dim=-1, keepdim=True).sqrt().clamp_min(1e-6)
    v_rms = v_rot.pow(2).mean(dim=-1, keepdim=True).sqrt().clamp_min(1e-6)

    k_mids = 0.5 * (k_centroids[:-1] + k_centroids[1:])
    v_mids = 0.5 * (v_centroids[:-1] + v_centroids[1:])
    k_idx = torch.bucketize(k_rot / k_rms, k_mids).to(torch.uint8)
    v_idx = torch.bucketize(v_rot / v_rms, v_mids).to(torch.uint8)

    k_packed = (k_idx[:, 0::2] & 0x0F) | ((k_idx[:, 1::2] & 0x0F) << 4)
    v_packed = (v_idx[:, 0::2] & 0x0F) | ((v_idx[:, 1::2] & 0x0F) << 4)
    scales_bytes = torch.cat([k_rms, v_rms], dim=-1).contiguous().view(torch.uint8)
    rows_out = torch.cat([k_packed, v_packed, scales_bytes], dim=-1)

    existing = flat_cache.index_select(0, safe_slots)
    merged = torch.where(valid.unsqueeze(-1), rows_out, existing)
    flat_cache.index_copy_(0, safe_slots, merged)


_SPARSE_MQA_K4V4_CU = os.path.join(os.path.dirname(__file__), "_cuda_sparse_mqa_k4v4.cu")
_sparse_mqa_k4v4_module_cache: dict[tuple, object] = {}

_SPARSE_MQA_K4V4_CPP_HEADER = r"""
#include <torch/extension.h>
#include <c10/cuda/CUDAException.h>
#include <c10/cuda/CUDAStream.h>
#include "_sparse_mqa_k4v4_args.h"

void tq_sparse_mqa_k4v4_int8_fwd(torch::Tensor q, torch::Tensor kv_cache,
                                 torch::Tensor k_centroids, torch::Tensor v_centroids,
                                 torch::Tensor indices, c10::optional<torch::Tensor> topk_length,
                                 torch::Tensor out, c10::optional<torch::Tensor> lse_out,
                                 double sm_scale, int64_t num_splits) {
    constexpr int kHeadDim = 256;
    constexpr int kRowBytes = 264;
    constexpr float kLog2E = 1.4426950408889634f;
    TORCH_CHECK(q.is_cuda() && kv_cache.is_cuda() && k_centroids.is_cuda() && v_centroids.is_cuda()
                    && indices.is_cuda() && out.is_cuda(),
                "tq_sparse_mqa_k4v4_int8_fwd: all tensors must be CUDA");
    TORCH_CHECK(q.dim() == 3 && q.size(2) == kHeadDim && q.stride(2) == 1,
                "q must be (T, H, 256), contiguous in last dim");
    TORCH_CHECK(q.scalar_type() == at::kBFloat16 || q.scalar_type() == at::kHalf,
                "q must be bfloat16 or float16");
    TORCH_CHECK(kv_cache.dim() == 2 && kv_cache.size(1) == kRowBytes && kv_cache.stride(1) == 1
                    && kv_cache.scalar_type() == at::kByte,
                "kv_cache must be uint8 (num_kv_rows, 264)");
    TORCH_CHECK(k_centroids.numel() == 16 && v_centroids.numel() == 16
                    && k_centroids.scalar_type() == at::kFloat
                    && v_centroids.scalar_type() == at::kFloat && k_centroids.is_contiguous()
                    && v_centroids.is_contiguous(),
                "centroids must be contiguous float32 (16,)");
    TORCH_CHECK(indices.dim() == 2 && indices.scalar_type() == at::kInt && indices.stride(1) == 1,
                "indices must be int32 (T, topk), contiguous in topk");

    const int64_t T = q.size(0);
    const int64_t H = q.size(1);
    const int64_t topk = indices.size(1);
    if (T == 0 || H == 0) return;

    SparseMqaK4V4Args a{};
    a.q = q.data_ptr();
    a.kv = kv_cache.data_ptr<uint8_t>();
    a.k_cb = k_centroids.data_ptr<float>();
    a.v_cb = v_centroids.data_ptr<float>();
    a.indices = indices.data_ptr<int32_t>();
    if (topk_length.has_value() && topk_length->defined()) {
        TORCH_CHECK(topk_length->is_cuda() && topk_length->scalar_type() == at::kInt
                        && topk_length->is_contiguous() && topk_length->size(0) >= T,
                    "topk_length must be contiguous CUDA int32 (T,)");
        a.topk_len = topk_length->data_ptr<int32_t>();
    }
    a.out = out.data_ptr();
    a.q_s0 = q.stride(0);
    a.q_s1 = q.stride(1);
    a.kv_s0 = kv_cache.stride(0);
    a.idx_s0 = indices.stride(0);
    a.sm_scale_log2 = static_cast<float>(sm_scale * static_cast<double>(kLog2E));
    a.num_heads = static_cast<int>(H);
    a.topk = static_cast<int>(topk);
    a.num_kv_rows = static_cast<int>(kv_cache.size(0));
    a.num_splits = static_cast<int>(num_splits);

    if (num_splits <= 1) {
        TORCH_CHECK(out.dim() == 3 && out.sizes() == q.sizes() && out.stride(2) == 1
                        && out.scalar_type() == q.scalar_type(),
                    "out must match q shape and dtype when num_splits == 1");
        a.o_s0 = out.stride(0);
        a.o_s1 = out.stride(1);
        if (lse_out.has_value() && lse_out->defined()) {
            TORCH_CHECK(lse_out->is_cuda() && lse_out->scalar_type() == at::kFloat
                            && lse_out->dim() == 2 && lse_out->size(0) == T
                            && lse_out->size(1) == H && lse_out->stride(1) == 1,
                        "lse_out must be CUDA float32 (T, H)");
            a.lse_out = lse_out->data_ptr<float>();
            a.lse_s0 = lse_out->stride(0);
            a.write_lse = 1;
        }
    } else {
        TORCH_CHECK(out.dim() == 4 && out.scalar_type() == at::kFloat && out.stride(3) == 1
                        && out.size(0) == T && out.size(1) == num_splits && out.size(2) == H
                        && out.size(3) == kHeadDim,
                    "partial out must be float32 (T, splits, H, 256)");
        TORCH_CHECK(lse_out.has_value() && lse_out->defined() && lse_out->is_cuda()
                        && lse_out->scalar_type() == at::kFloat && lse_out->dim() == 3
                        && lse_out->size(0) == T && lse_out->size(1) == num_splits
                        && lse_out->size(2) == H && lse_out->stride(2) == 1,
                    "partial lse_out must be float32 (T, splits, H)");
        a.o_s0 = out.stride(0);
        a.o_s1 = out.stride(1);
        a.o_s2 = out.stride(2);
        a.lse_out = lse_out->data_ptr<float>();
        a.lse_s0 = lse_out->stride(0);
        a.lse_s1 = lse_out->stride(1);
        a.write_lse = 1;
    }
    const int err = tkv_sparse_mqa_k4v4_launch(
        &a, static_cast<int>(T), q.scalar_type() == at::kBFloat16 ? 1 : 0,
        c10::cuda::getCurrentCUDAStream());
    C10_CUDA_CHECK(static_cast<cudaError_t>(err));
}
""".strip()


@functools.cache
def _sparse_mqa_k4v4_digest() -> str:
    with open(_SPARSE_MQA_K4V4_CU, encoding="utf-8") as fh:
        source = fh.read()
    from tkv.kernels import _jit_publish as publish

    return publish.content_key(
        generation="",
        sources={"module.cu": source},
        cflags=[],
        src_dirs=[os.path.dirname(_SPARSE_MQA_K4V4_CU)],
    )[:12]


def _get_sparse_mqa_k4v4_int8_module():
    from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home

    ensure_cuda_home()
    return compile_kernel(
        cu_path=_SPARSE_MQA_K4V4_CU,
        cpp_header=_SPARSE_MQA_K4V4_CPP_HEADER,
        exported_functions=["tq_sparse_mqa_k4v4_int8_fwd"],
        cache_name=f"tkv_sparse_mqa_k4v4_int8_c{_sparse_mqa_k4v4_digest()}",
        defines={},
        cache_dict=_sparse_mqa_k4v4_module_cache,
        key=("k4v4_int8",),
        kernel_label="sparse MQA k4v4 INT8 m16n8k32 kernel",
        params_repr="D=256",
    )


def _try_sparse_mqa_k4v4_int8_module(device: torch.device):
    if device.type != "cuda":
        return None
    if torch.cuda.get_device_capability(device) < (8, 0):
        return None
    try:
        return _get_sparse_mqa_k4v4_int8_module()
    except Exception:
        # Respect TKV_NO_JIT=1 (or missing nvcc) by falling back to Triton.
        return None


def sparse_mqa_k4v4_fwd(
    q: torch.Tensor,
    kv_cache: torch.Tensor,
    indices: torch.Tensor,
    sm_scale: float,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    *,
    topk_length: torch.Tensor | None = None,
    num_kv_splits: int | None = None,
    return_lse: bool = False,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    """Sparse MQA forward directly over 264-byte calibrated k4v4 rows (SM80+, sync-free)."""
    num_tokens, num_heads, head_dim = q.shape
    assert head_dim == _HEAD_DIM, f"Expected head_dim={_HEAD_DIM}, got {head_dim}"
    flat_kv = kv_cache.reshape(-1, K4V4_SPARSE_MQA_ROW_BYTES)
    topk = int(indices.shape[1])
    if num_tokens == 0:
        out = torch.empty_like(q)
        if return_lse:
            return out, torch.empty((0, num_heads), dtype=torch.float32, device=q.device)
        return out

    # Native CUDA INT8 m16n8k32 fast path for prefill (T >= 16) with fused WHT-256.
    if (
        q.is_cuda
        and num_tokens >= 16
        and q.dtype in (torch.bfloat16, torch.float16)
        and (mod := _try_sparse_mqa_k4v4_int8_module(q.device)) is not None
    ):
        q_c = q if q.stride(2) == 1 else q.contiguous()
        kv_c = flat_kv if flat_kv.stride(1) == 1 else flat_kv.contiguous()
        idx_c = (
            indices
            if (indices.dtype == torch.int32 and indices.stride(1) == 1)
            else indices.to(torch.int32).contiguous()
        )
        k_cb_c = k_centroids.to(torch.float32).contiguous()
        v_cb_c = v_centroids.to(torch.float32).contiguous()
        tl_c = topk_length.to(torch.int32).contiguous() if topk_length is not None else None
        splits = num_kv_splits or _choose_splits(num_tokens, topk, q.device)
        if splits <= 1:
            out = torch.empty_like(q_c)
            lse_out = (
                torch.empty((num_tokens, num_heads), dtype=torch.float32, device=q.device)
                if return_lse
                else None
            )
            mod.tq_sparse_mqa_k4v4_int8_fwd(
                q_c, kv_c, k_cb_c, v_cb_c, idx_c, tl_c, out, lse_out, float(sm_scale), 1
            )
            return (out, lse_out) if return_lse else out
        partial_o = torch.empty(
            (num_tokens, splits, num_heads, _HEAD_DIM), dtype=torch.float32, device=q.device
        )
        partial_lse = torch.empty(
            (num_tokens, splits, num_heads), dtype=torch.float32, device=q.device
        )
        mod.tq_sparse_mqa_k4v4_int8_fwd(
            q_c, kv_c, k_cb_c, v_cb_c, idx_c, tl_c, partial_o, partial_lse, float(sm_scale), splits
        )
        out_rot = torch.empty_like(q_c)
        lse_out = torch.empty((num_tokens, num_heads), dtype=torch.float32, device=q.device)
        _sparse_mqa_merge_splits_kernel[(num_tokens, num_heads)](
            partial_o,
            partial_lse,
            out_rot,
            lse_out,
            partial_o.stride(0),
            partial_o.stride(1),
            partial_o.stride(2),
            partial_lse.stride(0),
            partial_lse.stride(1),
            out_rot.stride(0),
            out_rot.stride(1),
            lse_out.stride(0),
            splits,
            HEAD_DIM=_HEAD_DIM,
            WRITE_LSE=return_lse,
            num_warps=4,
        )
        out = wht_256(out_rot)
        return (out, lse_out) if return_lse else out

    q_rot = wht_256(q).contiguous()
    if not (q.is_cuda and _HAS_TRITON):
        # Reference CPU fallback
        n = flat_kv.shape[0]
        kb = flat_kv[:, : _HEAD_DIM // 2]
        vb = flat_kv[:, _HEAD_DIM // 2 : _HEAD_DIM]
        scales = flat_kv[:, _HEAD_DIM:].contiguous().view(torch.float32)
        k_idx = torch.stack([kb & 0x0F, (kb >> 4) & 0x0F], dim=-1).reshape(n, _HEAD_DIM).long()
        v_idx = torch.stack([vb & 0x0F, (vb >> 4) & 0x0F], dim=-1).reshape(n, _HEAD_DIM).long()
        k_dec = k_centroids[k_idx] * scales[:, 0:1]
        v_dec = v_centroids[v_idx] * scales[:, 1:2]
        kv_bf16 = torch.cat([k_dec, v_dec], dim=-1).to(q.dtype)
        res = _sparse_mqa_ref(q_rot, kv_bf16, indices, sm_scale, topk_length, return_lse)
        if return_lse:
            o_rot, lse = res  # type: ignore[misc]
            return wht_256(o_rot), lse
        return wht_256(res)  # type: ignore[arg-type]

    splits = num_kv_splits or _choose_splits(num_tokens, topk, q.device)
    block_h = 16 if num_heads <= 16 else (32 if num_heads <= 32 else 64)
    head_blocks = triton.cdiv(num_heads, block_h)
    if splits == 1 and not return_lse:
        out_rot = torch.empty_like(q)
        lse_dummy = torch.empty((num_tokens, 1, num_heads), dtype=torch.float32, device=q.device)
        _sparse_mqa_k4v4_splitk_kernel[(num_tokens, 1, head_blocks)](
            q_rot,
            flat_kv,
            k_centroids,
            v_centroids,
            indices,
            topk_length if topk_length is not None else indices,
            out_rot,
            lse_dummy,
            q_rot.stride(0),
            q_rot.stride(1),
            flat_kv.stride(0),
            indices.stride(0),
            out_rot.stride(0),
            0,
            out_rot.stride(1),
            lse_dummy.stride(0),
            lse_dummy.stride(1),
            sm_scale * _LOG2E,
            num_heads,
            topk,
            flat_kv.shape[0],
            1,
            HAS_TOPK_LEN=topk_length is not None,
            BLOCK_H=block_h,
            BLOCK_N=32,
            HEAD_DIM=_HEAD_DIM,
            num_warps=4,
            num_stages=1,
        )
        return wht_256(out_rot)

    partial_o = torch.empty(
        (num_tokens, splits, num_heads, _HEAD_DIM), dtype=torch.float32, device=q.device
    )
    partial_lse = torch.empty((num_tokens, splits, num_heads), dtype=torch.float32, device=q.device)
    _sparse_mqa_k4v4_splitk_kernel[(num_tokens, splits, head_blocks)](
        q_rot,
        flat_kv,
        k_centroids,
        v_centroids,
        indices,
        topk_length if topk_length is not None else indices,
        partial_o,
        partial_lse,
        q_rot.stride(0),
        q_rot.stride(1),
        flat_kv.stride(0),
        indices.stride(0),
        partial_o.stride(0),
        partial_o.stride(1),
        partial_o.stride(2),
        partial_lse.stride(0),
        partial_lse.stride(1),
        sm_scale * _LOG2E,
        num_heads,
        topk,
        flat_kv.shape[0],
        splits,
        HAS_TOPK_LEN=topk_length is not None,
        BLOCK_H=block_h,
        BLOCK_N=32,
        HEAD_DIM=_HEAD_DIM,
        num_warps=4,
        num_stages=1,
    )
    out_rot = torch.empty_like(q)
    lse_out = torch.empty((num_tokens, num_heads), dtype=torch.float32, device=q.device)
    _sparse_mqa_merge_splits_kernel[(num_tokens, num_heads)](
        partial_o,
        partial_lse,
        out_rot,
        lse_out,
        partial_o.stride(0),
        partial_o.stride(1),
        partial_o.stride(2),
        partial_lse.stride(0),
        partial_lse.stride(1),
        out_rot.stride(0),
        out_rot.stride(1),
        lse_out.stride(0),
        splits,
        HEAD_DIM=_HEAD_DIM,
        WRITE_LSE=return_lse,
        num_warps=4,
    )
    out = wht_256(out_rot)
    return (out, lse_out) if return_lse else out


__all__ = [
    "DEFAULT_GAUSSIAN_4BIT_CENTROIDS",
    "FP8_SPARSE_MQA_ROW_BYTES",
    "K4V4_SPARSE_MQA_ROW_BYTES",
    "fit_lloyd_max_4bit",
    "sparse_mqa_bf16_fwd",
    "sparse_mqa_fp8_fwd",
    "sparse_mqa_fp8_gather_bf16",
    "sparse_mqa_k4v4_fwd",
    "warm_wht256",
    "wht_256",
    "write_sparse_mqa_fp8_rows",
    "write_sparse_mqa_k4v4_rows",
]
