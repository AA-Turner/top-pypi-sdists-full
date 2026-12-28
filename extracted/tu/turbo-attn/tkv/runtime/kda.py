# SPDX-License-Identifier: Apache-2.0
"""Single-token Kimi Delta Attention on an indexed recurrent-state pool."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import torch


def indexed_decode(
    *,
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    g: torch.Tensor,
    beta: torch.Tensor,
    state: torch.Tensor,
    slots: torch.Tensor,
    A_log: torch.Tensor,
    dt_bias: torch.Tensor,
    lower_bound: float | None,
    use_qk_l2norm_in_kernel: bool,
) -> torch.Tensor:
    """Update distinct live slots in place. State layout is [slot, head, value, key]."""
    from fla.ops.kda.fused_recurrent import fused_recurrent_kda_fwd

    if q.shape[1] != 1 or slots.shape != (q.shape[0],):
        raise ValueError("indexed KDA decode requires one token and one live slot per sequence")
    # FLA's low-level kernel indexes these inputs as packed rows. The decoder
    # splits [Q | K | V] from one conv, so multi-sequence views can have gaps.
    # Every output element is written for T=1; the default zero fill is redundant.
    output, _ = fused_recurrent_kda_fwd(
        q=q.contiguous(),
        k=k.contiguous(),
        v=v.contiguous(),
        g=g.contiguous(),
        beta=beta.contiguous(),
        initial_state=state,
        out=v.new_empty(v.shape),
        ssm_state_indices=slots,
        inplace_final_state=True,
        output_final_state=True,
        state_v_first=True,
        use_qk_l2norm_in_kernel=use_qk_l2norm_in_kernel,
        use_gate_in_kernel=True,
        A_log=A_log,
        dt_bias=dt_bias,
        lower_bound=lower_bound,
    )
    return output


def indexed_decode_logits(
    *, q, k, v, g, beta, state, slots, A_log, dt_bias, lower_bound, use_qk_l2norm_in_kernel
):
    """Single-token KDA with 128-wide heads and incoming scalar beta logits."""
    import torch

    from tkv.libtkv import get_kda_mod, load_capi

    capi, kmod = load_capi(), get_kda_mod()
    if (
        capi is not None
        and kmod is not None
        and q.is_cuda
        and q.dtype == torch.bfloat16
        and v.dtype == torch.bfloat16
        and state.dtype == torch.float32
        and q.shape[1] == 1
        and q.shape[-1] == 128
        and v.shape[-1] == 128
    ):

        def _plane(t):
            return t if t.stride(-1) == 1 and t.stride(-2) == t.shape[-1] else t.contiguous()

        qc, kc, vc, gc = (_plane(t) for t in (q, k, v, g))
        out = torch.empty_like(vc)
        batch, _, h, dk = qc.shape
        hv, dv = vc.shape[-2:]
        if batch:
            capi.kda_decode_logits_bf16(
                kmod,
                qc,
                kc,
                vc,
                gc,
                beta,
                A_log.contiguous(),
                dt_bias.contiguous(),
                state,
                slots,
                out,
                batch,
                h,
                hv,
                dk,
                dv,
                qc.stride(0),
                kc.stride(0),
                vc.stride(0),
                gc.stride(0),
                beta.stride(0),
                beta.stride(2),
                slots.stride(0),
                state.stride(0),
                1 if lower_bound is not None else 0,
                float(lower_bound or 0.0),
                1 if use_qk_l2norm_in_kernel else 0,
                1 if slots.dtype == torch.int64 else 0,
                torch.cuda.current_stream(qc.device).cuda_stream,
            )
        return out

    from ._kda_decode_logits import decode

    return decode(
        q, k, v, g, beta, state, slots, A_log, dt_bias, lower_bound, use_qk_l2norm_in_kernel
    )


def select_indexed_decode_logits(*, key_dim: int, value_dim: int):
    """Return the exact raw-beta decode implementation for a supported per-head geometry."""
    if key_dim == value_dim == 128:
        return indexed_decode_logits
    return None


def linear_chain(*args, **kwargs):
    """KDA candidate outputs from a live base, or an indexed accepted-prefix commit."""
    from ._kda_decode_logits import linear_chain as launch

    return launch(*args, **kwargs)


def linear_chain_replay_save(
    q, k, v, g, beta, state, slots, A_log, dt_bias, lower_bound, replay_kvba
):
    """Score candidates and save raw inputs for accepted-prefix replay at their live slots."""
    return linear_chain(
        q, k, v, g, beta, state, slots, A_log, dt_bias, lower_bound, replay_kvba=replay_kvba
    )


def linear_chain_replay_fold(
    q, k, v, g, beta, state, slots, A_log, dt_bias, lower_bound, replay_kvba, fold
):
    """Commit each live slot's pending prefix and score the next chain from that state."""
    return linear_chain(
        q,
        k,
        v,
        g,
        beta,
        state,
        slots,
        A_log,
        dt_bias,
        lower_bound,
        replay_kvba=replay_kvba,
        fold=fold,
    )
