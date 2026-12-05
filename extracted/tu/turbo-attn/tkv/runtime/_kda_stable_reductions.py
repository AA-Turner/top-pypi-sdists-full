# SPDX-License-Identifier: Apache-2.0
"""Fixed FLA reduction orders for Ling's 128-channel query, key and decay gates."""

import torch
import triton
import triton.language as tl
from fla.modules.l2norm import l2norm_fwd_kernel
from fla.ops.kda.gate import kda_gate_chunk_cumsum_vector_kernel
from fla.ops.utils.constant import RCP_LN2

# Use FLA's original Triton program, beneath its heuristics and autotuner.
# Different warp layouts implement different FP32 prefix sum trees.
_gate = kda_gate_chunk_cumsum_vector_kernel.fn.fn
_norm = l2norm_fwd_kernel.fn


@triton.jit(do_not_specialize=["T"])
def _norm_pair(q, k, out, rstd, T, NB: tl.constexpr):
    side = tl.program_id(1)
    x = tl.where(side == 0, q, k)
    row_offset = side.to(tl.int64) * T
    _norm(x, out + row_offset * 128, rstd + row_offset, 1e-6, T, 128, 128, NB, 16)


def stable_qk_norm(q, k):
    # A second grid axis lets both independent FP32 reductions share one launch.
    rows = q.numel() // 128
    output = torch.empty((2, *q.shape), device=q.device, dtype=q.dtype)
    rstd = torch.empty((2, rows), device=q.device, dtype=torch.float32)
    _norm_pair[(triton.cdiv(rows, 16), 2)](
        q, k, output, rstd, rows, triton.cdiv(rows, 2048 * 32), num_warps=2, num_stages=3
    )
    return output.unbind(0)


def stable_gate_cumsum(g, A_log, dt_bias, cu_seqlens, chunk_indices, lower_bound):
    batch, tokens, heads, channels = g.shape
    if batch != 1 or channels != 128 or g.dtype != torch.float16 or lower_bound is None:
        raise ValueError(
            "stable KDA gate scan requires packed FP16, 128 channels and a lower bound"
        )
    gate = g.contiguous()
    out = torch.empty_like(gate, dtype=torch.float32)
    _gate[(8, len(chunk_indices), heads)](
        s=gate,
        A_log=A_log.contiguous(),
        dt_bias=dt_bias.contiguous() if dt_bias is not None else None,
        o=out,
        scale=RCP_LN2,
        cu_seqlens=cu_seqlens.contiguous(),
        chunk_indices=chunk_indices.contiguous(),
        lower_bound=lower_bound,
        T=tokens,
        H=heads,
        S=channels,
        BT=64,
        BS=16,
        REVERSE=False,
        HAS_BIAS=dt_bias is not None,
        HAS_SCALE=True,
        IS_VARLEN=True,
        USE_LOWER_BOUND=True,
        num_warps=2,
        num_stages=3,
    )
    return out
