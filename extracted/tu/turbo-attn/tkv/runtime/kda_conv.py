# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Indexed K=4 causal convolution for packed KDA prefill."""

from __future__ import annotations

import torch
import triton
import triton.language as tl
from triton.language.extra.cuda import libdevice

TOKEN_TILE = 32


@triton.jit
def _load_xtile(
    x_ptr,
    prior_ptr,
    t0,
    slot,
    idx_c,
    c_mask,
    pos,
    T_i,
    stride_x_t,
    stride_x_c,
    stride_prior_b,
    stride_prior_c,
    stride_prior_k,
    KERNEL_WIDTH: tl.constexpr,
    has_prior,
):
    """Load raw tokens or the preceding history, rounded at the activation dtype."""
    in_x = pos >= 0
    xptrs = x_ptr + (t0 + pos)[:, None] * stride_x_t + idx_c[None, :] * stride_x_c
    xv = tl.load(
        xptrs,
        mask=(pos >= 0)[:, None] & (pos < T_i)[:, None] & c_mask[None, :],
        other=0.0,
    )
    xv = xv.to(tl.float32)
    pc = pos + KERNEL_WIDTH  # pos<0 -> prior col (pos+K): pos=-1 -> col K-1
    pptrs = (
        prior_ptr
        + slot * stride_prior_b
        + idx_c[None, :] * stride_prior_c
        + pc[:, None] * stride_prior_k
    )
    pv = tl.load(
        pptrs,
        mask=(pos < 0)[:, None] & (pc >= 0)[:, None] & c_mask[None, :],
        other=0.0,
    ).to(tl.float32)
    pv = pv.to(x_ptr.dtype.element_ty).to(tl.float32) * has_prior
    return tl.where(in_x[:, None], xv, pv)


@triton.jit(do_not_specialize=["T_total"])
def _indexed_causal_conv_kernel(
    x_ptr,
    w_ptr,
    prior_ptr,
    cu_ptr,
    seq_of_chunk_ptr,
    coff_of_chunk_ptr,
    out_ptr,
    C,
    stride_x_t: tl.int64,
    stride_x_c: tl.constexpr,
    stride_w_c: tl.constexpr,
    stride_w_k: tl.constexpr,
    stride_prior_b: tl.int64,
    stride_prior_c: tl.constexpr,
    stride_prior_k: tl.constexpr,
    BLOCK_M: tl.constexpr,
    BLOCK_N: tl.constexpr,
    PREP_HEADS: tl.constexpr,
    T_total,
    slots=None,
    has_initial=None,
    slot_stride: tl.constexpr = 1,
    initial_stride: tl.constexpr = 1,
    ROWS: tl.constexpr = 0,
    ROWS_PAD: tl.constexpr = 0,
    raw_beta=None,
    beta_out=None,
    beta_heads: tl.constexpr = 0,
    beta_row_stride: tl.constexpr = 0,
    beta_head_stride: tl.constexpr = 0,
    emit_table=None,
    emit_conv=None,
    emit_rows: tl.constexpr = 0,
    emit_lanes: tl.constexpr = 0,
    emit_stride: tl.constexpr = 0,
):
    KERNEL_WIDTH: tl.constexpr = 4
    pid_chunk = tl.program_id(0)
    idx_c = tl.program_id(1) * BLOCK_N + tl.arange(0, BLOCK_N)
    c_mask = idx_c < C

    if seq_of_chunk_ptr is not None:
        row = tl.load(seq_of_chunk_ptr + pid_chunk).to(tl.int64)
        chunk_off = tl.load(coff_of_chunk_ptr + pid_chunk).to(tl.int64)
    elif ROWS == 1:
        row = 0
        chunk_off = pid_chunk
    else:
        rows = tl.arange(0, ROWS_PAD)
        lo = tl.load(cu_ptr + rows, mask=rows < ROWS, other=0)
        hi = tl.load(cu_ptr + rows + 1, mask=rows < ROWS, other=0)
        counts = tl.where(rows < ROWS, tl.maximum(1, tl.cdiv(hi - lo, BLOCK_M)), 0)
        end = tl.cumsum(counts)
        chosen = (pid_chunk >= end - counts) & (pid_chunk < end)
        row = tl.sum(tl.where(chosen, rows, 0)).to(tl.int64)
        chunk_off = tl.where(
            pid_chunk < tl.sum(counts),
            pid_chunk - tl.sum(tl.where(chosen, end - counts, 0)),
            tl.num_programs(0),
        )
    slot = tl.load(slots + row * slot_stride).to(tl.int64)
    has_prior = tl.load(has_initial + row * initial_stride).to(tl.float32)
    t0 = tl.load(cu_ptr + row).to(tl.int64)
    t1 = tl.load(cu_ptr + row + 1).to(tl.int64)
    T_i = t1 - t0
    tok_start = chunk_off * BLOCK_M

    # token positions handled by this tile (within-seq)
    offs_m = tok_start + tl.arange(0, BLOCK_M)  # (BLOCK_M,)
    m_mask = offs_m < T_i

    if beta_heads:
        # Distribute beta across channel tiles. One program owns each (token,
        # head), including the short last tile, without a separate launch.
        pid_c = tl.program_id(1)
        for head in range(pid_c, beta_heads, tl.num_programs(1)):
            token_row = t0 + offs_m
            beta = tl.load(
                raw_beta + token_row * beta_row_stride + head * beta_head_stride,
                mask=m_mask,
                other=0,
            ).to(tl.float32)
            # Match ATen's float sigmoid including rounding on half/bfloat inputs.
            prob = tl.div_rn(1.0, 1.0 + libdevice.exp(-beta))
            tl.store(beta_out + token_row * beta_heads + head, prob, mask=m_mask)

    acc = tl.full((BLOCK_M, BLOCK_N), 0.0, tl.float32)
    for tap in tl.static_range(KERNEL_WIDTH):
        values = _load_xtile(
            x_ptr,
            prior_ptr,
            t0,
            slot,
            idx_c,
            c_mask,
            offs_m + tap - (KERNEL_WIDTH - 1),
            T_i,
            stride_x_t,
            stride_x_c,
            stride_prior_b,
            stride_prior_c,
            stride_prior_k,
            KERNEL_WIDTH,
            has_prior,
        )
        weight = tl.load(w_ptr + idx_c * stride_w_c + tap * stride_w_k, mask=c_mask, other=0.0).to(
            tl.float32
        )
        if tap == 0:
            acc = weight[None, :] * values
        else:
            acc = acc + weight[None, :] * values
    acc = acc * (1.0 / (1.0 + tl.exp(-acc)))
    values = acc.to(out_ptr.dtype.element_ty)
    token = (t0 + offs_m)[:, None]
    # Write contiguous Q, K and V planes for the chunk attention kernels.
    head = tl.program_id(1)
    key_width: tl.constexpr = PREP_HEADS * BLOCK_N
    if head < 2 * PREP_HEADS:
        plane = (head // PREP_HEADS) * T_total.to(tl.int64) * key_width
        dest = plane + token * key_width + idx_c[None, :] % key_width
    else:
        value_width = C - 2 * key_width
        dest = (
            2 * T_total.to(tl.int64) * key_width
            + token * value_width
            + idx_c[None, :]
            - 2 * key_width
        )
    optrs = out_ptr + dest
    tl.store(optrs, values, mask=m_mask[:, None] & c_mask[None, :])

    if chunk_off == 0:
        # This CTA owns both old history and its final update. Stage an
        # aligned boundary before overwriting history, even at row entry.
        for lane in tl.static_range(emit_lanes):
            ordinal = tl.load(emit_table + lane * 2 * emit_rows + row)
            if ordinal >= 0:
                e = tl.load(emit_table + (lane * 2 + 1) * emit_rows + row).to(tl.int64)
                offset = ordinal.to(tl.int64) * 64
                for tap in tl.static_range(KERNEL_WIDTH):
                    if offset == 0:
                        y = (
                            tl.load(
                                prior_ptr
                                + slot * stride_prior_b
                                + idx_c * stride_prior_c
                                + tap * stride_prior_k,
                                mask=c_mask,
                                other=0,
                            )
                            .to(x_ptr.dtype.element_ty)
                            .to(tl.float32)
                            * has_prior
                        )
                    else:
                        y = tl.load(
                            x_ptr
                            + (t0 + offset - KERNEL_WIDTH + tap) * stride_x_t
                            + idx_c * stride_x_c,
                            mask=c_mask & (offset <= T_i),
                            other=0,
                        ).to(tl.float32)
                    tl.store(
                        emit_conv + e * emit_stride + idx_c * KERNEL_WIDTH + tap, y, mask=c_mask
                    )
        for k in tl.static_range(KERNEL_WIDTH):
            pf = T_i - KERNEL_WIDTH + k
            ffrom_x = pf >= 0
            fxv = tl.load(
                x_ptr + (t0 + pf) * stride_x_t + idx_c * stride_x_c,
                mask=c_mask & (pf >= 0),
                other=0.0,
            )
            # Short rows retain older history in the leading columns.
            fpc = pf + KERNEL_WIDTH
            fpv = tl.load(
                prior_ptr + slot * stride_prior_b + idx_c * stride_prior_c + fpc * stride_prior_k,
                mask=c_mask & (pf < 0),
                other=0.0,
            )
            fpv = fpv.to(x_ptr.dtype.element_ty).to(tl.float32) * has_prior
            fv = tl.where(ffrom_x, fxv, fpv)
            tl.store(
                prior_ptr + slot * stride_prior_b + idx_c * stride_prior_c + k * stride_prior_k,
                fv.to(prior_ptr.dtype.element_ty),
                mask=c_mask,
            )


def indexed_conv(
    x,
    state,
    w,
    cu,
    slots,
    has_initial,
    key_width,
    raw_beta=None,
    beta_out=None,
    conv_emit=None,
    *,
    chunk_map=None,
):
    """Return flat contiguous Q/K/V planes and update distinct K=4 history slots.

    cu contains packed sequence boundaries. slots maps each row to its history;
    has_initial masks stale history on new rows. raw_beta and beta_out enable
    FP32 sigmoid in the convolution launch. conv_emit is a caller-owned
    (table, destination) pair, with 64-token boundary ordinals and emit slots
    in int32 table[lane, 0:2, row]. Negative ordinals disable that lane.
    chunk_map optionally reuses the (sequence, tile, grid size) mapping for
    TOKEN_TILE-token tiles across layers. All indices must be in bounds.
    """
    t, channels = x.shape
    b = slots.numel()
    if (
        b < 1
        or slots.ndim != 1
        or slots.dtype not in (torch.int32, torch.int64)
        or slots.device != x.device
        or has_initial.shape != slots.shape
        or has_initial.device != x.device
        or cu.shape != (b + 1,)
        or cu.dtype not in (torch.int32, torch.int64)
        or cu.device != x.device
        or not cu.is_contiguous()
        or key_width <= 0
        or key_width % 128
        or channels <= 2 * key_width
        or state.ndim != 3
        or state.shape[1:] != (channels, 4)
        or state.device != x.device
        or w.shape != (channels, 4)
        or w.device != x.device
    ):
        raise ValueError(
            "KDA convolution requires aligned Q/K planes, packed rows and four history taps"
        )
    if (raw_beta is None) != (beta_out is None) or (
        raw_beta is not None
        and (
            raw_beta.ndim != 2
            or raw_beta.shape[0] != t
            or raw_beta.device != x.device
            or beta_out.shape != raw_beta.shape
            or beta_out.device != x.device
            or beta_out.dtype != torch.float32
            or not beta_out.is_contiguous()
        )
    ):
        raise ValueError("KDA beta requires matching [tokens, heads] and contiguous FP32 output")
    if conv_emit is not None:
        table, dest = conv_emit
        if (
            table.ndim != 3
            or table.shape[0] not in (1, 2)
            or table.shape[1] != 2
            or table.shape[2] < b
            or not table.is_contiguous()
            or table.dtype != torch.int32
            or dest.ndim != 3
            or dest.shape[0] < 1
            or dest.shape[1:] != (channels, 4)
            or dest.stride()[1:] != (4, 1)
            or dest.stride(0) < 4 * channels
            or table.device != x.device
            or dest.device != x.device
            or dest.dtype != state.dtype
        ):
            raise ValueError("KDA boundary table and history destination do not match the launch")
    out = x.new_empty(t * channels)
    if chunk_map is None:
        seq_map, coff_map = None, None
        chunks = max(1, triton.cdiv(t, TOKEN_TILE)) if b == 1 else triton.cdiv(t, TOKEN_TILE) + b
    else:
        seq_map, coff_map, chunks = chunk_map
    _indexed_causal_conv_kernel[(chunks, triton.cdiv(channels, 128))](
        x,
        w,
        state,
        cu,
        seq_map,
        coff_map,
        out,
        channels,
        *x.stride(),
        *w.stride(),
        *state.stride(),
        BLOCK_M=TOKEN_TILE,
        BLOCK_N=128,
        PREP_HEADS=key_width // 128,
        T_total=t,
        slots=slots,
        has_initial=has_initial,
        slot_stride=slots.stride(0),
        initial_stride=has_initial.stride(0),
        ROWS=0 if seq_map is not None else b,
        ROWS_PAD=0 if seq_map is not None else triton.next_power_of_2(b),
        raw_beta=raw_beta,
        beta_out=beta_out,
        beta_heads=0 if raw_beta is None else raw_beta.shape[1],
        beta_row_stride=0 if raw_beta is None else raw_beta.stride(0),
        beta_head_stride=0 if raw_beta is None else raw_beta.stride(1),
        emit_table=None if conv_emit is None else conv_emit[0],
        emit_conv=None if conv_emit is None else conv_emit[1],
        emit_rows=0 if conv_emit is None else conv_emit[0].shape[2],
        emit_lanes=0 if conv_emit is None else conv_emit[0].shape[0],
        emit_stride=0 if conv_emit is None else conv_emit[1].stride(0),
        num_warps=4,
        num_stages=2,
    )
    return out
