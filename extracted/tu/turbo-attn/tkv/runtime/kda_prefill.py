# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
"""Inference-only chunk KDA with persistent state addressed by live request slot."""

import torch
import triton
import triton.language as tl
from fla.modules.l2norm import l2norm_fwd
from fla.ops.common.chunk_delta_h import (
    GATED_DELTA_RULE_FWD_H_NUM_WARPS,
    chunk_gated_delta_rule_fwd_kernel_h_blockdim64,
)
from fla.ops.gla.chunk import chunk_gla_fwd_o_gk
from fla.ops.kda.chunk_intra import chunk_kda_fwd_intra
from fla.ops.kda.gate import kda_gate_chunk_cumsum
from fla.ops.utils import prepare_chunk_indices, prepare_chunk_offsets
from fla.ops.utils.constant import RCP_LN2

from ._kda_chunk_emit import _emit_chunk_h
from ._kda_stable_reductions import stable_gate_cumsum, stable_qk_norm

# Inline FLA's actual Triton program beneath its heuristics/autotune wrappers.
# Each CTA owns one value tile of a single (sequence, head) throughout the
# chunk scan. Only its initial/final state pointers change.
_fla_state = chunk_gated_delta_rule_fwd_kernel_h_blockdim64.fn.fn


@triton.jit(do_not_specialize=["T"])
def _indexed_chunk_h(
    k,
    u,
    w,
    vn,
    gk,
    h,
    state,
    slots,
    cu,
    offsets,
    T,
    H: tl.constexpr,
    HV: tl.constexpr,
    K: tl.constexpr,
    V: tl.constexpr,
    BV: tl.constexpr,
    emit_chunk,
    emit_out,
    emit_rows,
    emit_stride,
    EMIT_LANES: tl.constexpr,
):
    seq = tl.program_id(1) // HV
    slot = tl.load(slots + seq).to(tl.int64)
    base = state + (slot - seq) * HV * V * K
    if EMIT_LANES:
        _emit_chunk_h(
            k,
            u,
            w,
            vn,
            gk,
            h,
            base,
            base,
            emit_chunk,
            emit_out,
            cu,
            offsets,
            emit_rows,
            emit_stride,
            H,
            HV,
            K,
            V,
            64,
            BV,
            EMIT_LANES,
        )
    else:
        _fla_state(
            k,
            u,
            w,
            vn,
            None,
            gk,
            h,
            base,
            base,
            cu,
            offsets,
            T,
            H,
            HV,
            K,
            V,
            64,
            BV,
            False,
            True,
            True,
            True,
            True,
            True,
            True,
        )


def indexed_prefill(
    *,
    q,
    k,
    v,
    g,
    beta,
    state,
    slots,
    cu_seqlens,
    A_log,
    dt_bias,
    lower_bound,
    safe_gate,
    use_qk_l2norm_in_kernel,
    boundary_state=None,
    state_emit=None,
    stable_reductions=False,
):
    """Run the FLA varlen chunk forward with a contiguous [slot, HV, V, K] state slab.

    Slots must be distinct and valid. Prefill, continuing prefill and later
    decode use exactly the same state bytes. Optional boundary_state is the
    pair (int32 [lane, chunk_or_slot, row] table,
    FP32 [emit_slot, head, value, key] output). The runtime owns the
    table's valid chunk and destination indices. stable_reductions fixes the Q/K
    normalization and FP32 decay prefix-sum trees for packed FP16 gates with 128 channels and a lower bound.
    """
    b, t, heads, key_dim = q.shape
    vh, vd = v.shape[2:]
    if (
        b != 1
        or not state.is_contiguous()
        or state.shape[1:] != (vh, vd, key_dim)
        or slots.ndim != 1
        or slots.dtype not in (torch.int32, torch.int64)
        or slots.device != state.device
        or state.dtype != torch.float32
        or slots.numel() != cu_seqlens.numel() - 1
    ):
        raise ValueError(
            "indexed KDA prefill requires packed tokens and a matching FP32 state slab"
        )
    if state_emit is not None:
        # Accept the old callback triple without executing external kernel code.
        if boundary_state is not None or len(state_emit) not in (2, 3):
            raise ValueError("state_emit and boundary_state must name a single emit table")
        boundary_state = state_emit[-2:]
    if boundary_state is not None and len(boundary_state) != 2:
        raise ValueError("boundary_state expects (table, destination)")
    table, dest = boundary_state if boundary_state is not None else (None, None)
    if boundary_state is not None and (
        table.ndim != 3
        or table.shape[0] not in (1, 2)
        or table.shape[1] != 2
        or table.shape[2] < slots.numel()
        or table.dtype != torch.int32
        or table.device != state.device
        or not table.is_contiguous()
        or dest.ndim != 4
        or dest.shape[0] < 1
        or dest.shape[1:] != state.shape[1:]
        or dest.dtype != torch.float32
        or dest.device != state.device
        or dest.stride()[1:] != (vd * key_dim, key_dim, 1)
        or dest.stride(0) < vh * vd * key_dim
    ):
        raise ValueError("KDA requires a slotted emit table and a matching FP32 destination")
    q, k, v = q.contiguous(), k.contiguous(), v.contiguous()
    if stable_reductions and (
        q.dtype != torch.float16 or k.dtype != torch.float16 or key_dim != 128 or k.shape != q.shape
    ):
        raise ValueError("stable KDA reductions require FP16 queries and keys with 128 channels")

    # Fast native CUDA varlen KDA prefill via standalone libtkv.so (zero Triton, CUDA-graph safe).
    # Native warp-per-row recurrent scan beats FLA/Triton 1.25x-3.36x for avg seq len <= 384
    # (and can be forced for all lengths via TKV_KDA_PREFILL_NATIVE=1).
    from tkv.config import tkv_flags
    from tkv.libtkv import get_kda_mod, load_capi

    capi, kmod = load_capi(), get_kda_mod()
    batch_seqs = int(slots.numel())
    force_native = tkv_flags().kda_prefill_native
    avg_len = (t // batch_seqs) if batch_seqs > 0 else 0
    if (
        capi is not None
        and kmod is not None
        and q.is_cuda
        and (force_native or avg_len <= 384)
        and key_dim == 128
        and vd == 128
        and vh % heads == 0
        and q.dtype in (torch.bfloat16, torch.float16)
        and k.dtype == q.dtype
        and v.dtype == q.dtype
        and g.dtype == q.dtype
        and beta.dtype in (torch.float32, torch.bfloat16, torch.float16)
    ):
        gc = g.contiguous()
        bc = beta.contiguous()
        out = torch.empty_like(v)
        if batch_seqs > 0:
            io_dtype = 0 if q.dtype == torch.bfloat16 else 1
            beta_dtype = (
                0 if bc.dtype == torch.float32 else (1 if bc.dtype == torch.bfloat16 else 2)
            )
            capi.kda_varlen_prefill(
                kmod,
                q,
                k,
                v,
                gc,
                bc,
                A_log.contiguous(),
                dt_bias.contiguous() if dt_bias is not None else None,
                state,
                slots.contiguous(),
                cu_seqlens.contiguous(),
                out,
                table,
                dest,
                batch_seqs,
                heads,
                vh,
                key_dim,
                vd,
                state.stride(0),
                0 if table is None else table.shape[2],
                0 if dest is None else dest.stride(0),
                0 if table is None else table.shape[0],
                1 if lower_bound is not None else 0,
                float(lower_bound or 0.0),
                1 if use_qk_l2norm_in_kernel else 0,
                io_dtype,
                beta_dtype,
                1 if slots.dtype == torch.int64 else 0,
                1 if cu_seqlens.dtype == torch.int64 else 0,
                torch.cuda.current_stream(q.device).cuda_stream,
            )
        return out

    if use_qk_l2norm_in_kernel:
        if stable_reductions:
            q, k = stable_qk_norm(q, k)
        else:
            q = l2norm_fwd(q)[0]
            k = l2norm_fwd(k)[0]
    indices = prepare_chunk_indices(cu_seqlens, 64)
    offsets = prepare_chunk_offsets(cu_seqlens, 64)
    if stable_reductions:
        gates = stable_gate_cumsum(g, A_log, dt_bias, cu_seqlens, indices, lower_bound)
    else:
        gates = kda_gate_chunk_cumsum(
            g=g.contiguous(),
            A_log=A_log,
            dt_bias=dt_bias,
            scale=RCP_LN2,
            chunk_size=64,
            cu_seqlens=cu_seqlens,
            chunk_indices=indices,
            lower_bound=lower_bound,
        )
    scale = key_dim**-0.5
    w, u, _, kg, aqk, _ = chunk_kda_fwd_intra(
        q=q,
        k=k,
        v=v,
        gk=gates,
        beta=beta.contiguous(),
        scale=scale,
        cu_seqlens=cu_seqlens,
        chunk_size=64,
        chunk_indices=indices,
        safe_gate=safe_gate,
        disable_recompute=False,
    )
    h = k.new_empty(b, len(indices), vh, vd, key_dim)
    vn = torch.empty_like(u)
    _indexed_chunk_h[(triton.cdiv(vd, 32), slots.numel() * vh)](
        kg,
        u,
        w,
        vn,
        gates,
        h,
        state,
        slots.contiguous(),
        cu_seqlens,
        offsets,
        t,
        heads,
        vh,
        key_dim,
        vd,
        32,
        table,
        dest,
        0 if table is None else table.shape[2],
        0 if dest is None else dest.stride(0),
        0 if table is None else table.shape[0],
        # FLA restricts Blackwell to two warps for this recurrent tl.dot.
        num_warps=max(GATED_DELTA_RULE_FWD_H_NUM_WARPS),
        num_stages=2,
    )
    return chunk_gla_fwd_o_gk(
        q=q,
        v=vn,
        g=gates,
        A=aqk,
        h=h,
        scale=scale,
        cu_seqlens=cu_seqlens,
        chunk_size=64,
        chunk_indices=indices,
        state_v_first=True,
    )
