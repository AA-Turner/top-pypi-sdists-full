# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""First-party Mamba-2 SSD decode and multi-step verify scan kernels.

Dispatches to the vectorized CUDA kernels in ``_cuda_mamba2_decode.cu``
(compiled via :func:`tkv.kernels._jit_common.compile_kernel`) on CUDA,
with a numerically faithful pure-PyTorch fp32 reference on CPU.
"""

from __future__ import annotations

import os

import torch
import torch.nn.functional as F

from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home

ensure_cuda_home()

_DECODE_CU = os.path.join(os.path.dirname(__file__), "_cuda_mamba2_decode.cu")
_module_cache: dict[tuple, object] = {}

_CPP_HEADER = r"""
#include <torch/extension.h>
#include <c10/cuda/CUDAException.h>
#include <c10/cuda/CUDAGuard.h>
#include <c10/cuda/CUDAStream.h>
#include "_mamba2_decode_args.h"

namespace {
inline int _m2_scalar_tag(at::ScalarType t) {
    if (t == at::kFloat) return TKV_M2_TAG_F32;
    if (t == at::kHalf) return TKV_M2_TAG_F16;
    if (t == at::kBFloat16) return TKV_M2_TAG_BF16;
    TORCH_CHECK(false, "mamba2_ssd_decode supports float32, float16, bfloat16; got ", t);
}

void _run_mamba2_ssd_update(
    at::Tensor state, at::Tensor x, at::Tensor dt, at::Tensor A, at::Tensor B, at::Tensor C,
    c10::optional<at::Tensor> D, c10::optional<at::Tensor> z, c10::optional<at::Tensor> dt_bias,
    c10::optional<at::Tensor> state_batch_indices, bool dt_softplus, int64_t steps,
    bool round_state_between_steps, at::Tensor out) {
    const at::cuda::OptionalCUDAGuard guard(x.device());
    TORCH_CHECK(state.is_cuda() && x.is_cuda() && out.is_cuda(),
                "mamba2_ssd_decode requires CUDA tensors");
    TORCH_CHECK(state.dim() == 4, "state must be 4D (slab, nheads, headdim, dstate)");
    TORCH_CHECK(x.dim() == 3 && out.dim() == 3, "x and out must be 3D (B*T, nheads, headdim)");
    TORCH_CHECK(dt.dim() == 3, "dt must be 3D (B*T, nheads, headdim)");
    TORCH_CHECK(A.dim() == 3, "A must be 3D (nheads, headdim, dstate)");
    TORCH_CHECK(B.dim() == 3 && C.dim() == 3, "B and C must be 3D (B*T, ngroups, dstate)");
    TORCH_CHECK(steps >= 1, "steps must be >= 1");
    const int64_t total_tok = x.size(0);
    TORCH_CHECK(total_tok % steps == 0, "x.size(0) must be divisible by steps");
    const int batch = static_cast<int>(total_tok / steps);
    if (batch == 0) return;
    TORCH_CHECK(x.scalar_type() == B.scalar_type() && x.scalar_type() == C.scalar_type() &&
                    x.scalar_type() == out.scalar_type(),
                "x, B, C, and out must share the same dtype");
    if (z.has_value()) {
        TORCH_CHECK(z->scalar_type() == x.scalar_type(), "z must match x dtype");
    }
    TkvMamba2DecodeArgs a{};
    a.state = state.data_ptr();
    a.x = x.data_ptr();
    a.dt = dt.data_ptr();
    a.A = A.data_ptr();
    a.B = B.data_ptr();
    a.C = C.data_ptr();
    a.D = D.has_value() ? D->data_ptr() : nullptr;
    a.z = z.has_value() ? z->data_ptr() : nullptr;
    a.dt_bias = dt_bias.has_value() ? dt_bias->data_ptr() : nullptr;
    a.state_batch_indices =
        state_batch_indices.has_value() ? state_batch_indices->data_ptr() : nullptr;
    a.out = out.data_ptr();
    a.batch = batch;
    a.steps = static_cast<int>(steps);
    a.nheads = static_cast<int>(state.size(1));
    a.dim = static_cast<int>(state.size(2));
    a.dstate = static_cast<int>(state.size(3));
    a.ngroups = static_cast<int>(B.size(1));
    a.ss_b = state.stride(0); a.ss_h = state.stride(1); a.ss_m = state.stride(2); a.ss_n = state.stride(3);
    a.sx_t = x.stride(0); a.sx_h = x.stride(1); a.sx_m = x.stride(2);
    a.sdt_t = dt.stride(0); a.sdt_h = dt.stride(1); a.sdt_m = dt.stride(2);
    a.sA_h = A.stride(0); a.sA_m = A.stride(1); a.sA_n = A.stride(2);
    a.sB_t = B.stride(0); a.sB_g = B.stride(1); a.sB_n = B.stride(2);
    a.sC_t = C.stride(0); a.sC_g = C.stride(1); a.sC_n = C.stride(2);
    a.sD_h = D.has_value() ? D->stride(0) : 0; a.sD_m = D.has_value() ? D->stride(1) : 0;
    a.sz_t = z.has_value() ? z->stride(0) : 0; a.sz_h = z.has_value() ? z->stride(1) : 0; a.sz_m = z.has_value() ? z->stride(2) : 0;
    a.sdb_h = dt_bias.has_value() ? dt_bias->stride(0) : 0; a.sdb_m = dt_bias.has_value() ? dt_bias->stride(1) : 0;
    a.so_t = out.stride(0); a.so_h = out.stride(1); a.so_m = out.stride(2);
    a.state_tag = _m2_scalar_tag(state.scalar_type());
    a.in_tag = _m2_scalar_tag(x.scalar_type());
    a.dt_tag = _m2_scalar_tag(dt.scalar_type());
    a.A_tag = _m2_scalar_tag(A.scalar_type());
    a.D_tag = D.has_value() ? _m2_scalar_tag(D->scalar_type()) : TKV_M2_TAG_F32;
    a.dt_bias_tag = dt_bias.has_value() ? _m2_scalar_tag(dt_bias->scalar_type()) : TKV_M2_TAG_F32;
    a.idx_is_i64 = state_batch_indices.has_value() && state_batch_indices->scalar_type() == at::kLong;
    a.dt_softplus = dt_softplus;
    a.round_state_between_steps = round_state_between_steps;
    a.tie_hdim = (a.sA_m == 0 && a.sA_n == 0 && a.sdt_m == 0 && (!dt_bias.has_value() || a.sdb_m == 0));
    a.stream = at::cuda::getCurrentCUDAStream(x.device().index());
    const int err = tkv_mamba2_ssd_update_launch(&a);
    TORCH_CHECK(err != static_cast<int>(cudaErrorInvalidValue),
                "mamba2_ssd_decode unsupported (state, x) dtype pair: (",
                state.scalar_type(), ", ", x.scalar_type(), ")");
    C10_CUDA_CHECK(static_cast<cudaError_t>(err));
}
}  // namespace

void tkv_mamba2_ssd_decode(
    torch::Tensor state, torch::Tensor x, torch::Tensor dt, torch::Tensor A,
    torch::Tensor B, torch::Tensor C, c10::optional<torch::Tensor> D,
    c10::optional<torch::Tensor> z, c10::optional<torch::Tensor> dt_bias,
    c10::optional<torch::Tensor> state_batch_indices, bool dt_softplus, torch::Tensor out) {
    _run_mamba2_ssd_update(
        std::move(state), std::move(x), std::move(dt), std::move(A), std::move(B), std::move(C),
        std::move(D), std::move(z), std::move(dt_bias), std::move(state_batch_indices),
        dt_softplus, 1, false, std::move(out));
}

void tkv_mamba2_ssd_verify_scan(
    torch::Tensor state, torch::Tensor x, torch::Tensor dt, torch::Tensor A,
    torch::Tensor B, torch::Tensor C, c10::optional<torch::Tensor> D,
    c10::optional<torch::Tensor> z, c10::optional<torch::Tensor> dt_bias,
    c10::optional<torch::Tensor> state_batch_indices, bool dt_softplus,
    int64_t steps, bool round_state_between_steps, torch::Tensor out) {
    _run_mamba2_ssd_update(
        std::move(state), std::move(x), std::move(dt), std::move(A), std::move(B), std::move(C),
        std::move(D), std::move(z), std::move(dt_bias), std::move(state_batch_indices),
        dt_softplus, steps, round_state_between_steps, std::move(out));
}
""".strip()


def decode_cache_name() -> str:
    """On-disk module name for the Mamba-2 SSD decode CUDA extension."""
    return "tkv_mamba2_ssd_decode_v1"


def _get_cuda_module():
    """Compile or return the cached Mamba-2 SSD decode CUDA extension."""
    return compile_kernel(
        cu_path=_DECODE_CU,
        cpp_header=_CPP_HEADER,
        exported_functions=["tkv_mamba2_ssd_decode", "tkv_mamba2_ssd_verify_scan"],
        cache_name=decode_cache_name(),
        defines={},
        cache_dict=_module_cache,
        key=("mamba2_ssd_decode",),
        kernel_label="Mamba-2 SSD decode kernel",
        params_repr="default",
    )


def has_cuda_decode() -> bool:
    """Return True iff CUDA is available and the Mamba-2 decode extension loads."""
    if not torch.cuda.is_available():
        return False
    try:
        mod = _get_cuda_module()
        return hasattr(mod, "tkv_mamba2_ssd_decode")
    except Exception:
        return False


def _normalize_update_inputs(
    state: torch.Tensor,
    x: torch.Tensor,
    dt: torch.Tensor,
    A: torch.Tensor,
    B: torch.Tensor,
    C: torch.Tensor,
    D: torch.Tensor | None,
    z: torch.Tensor | None,
    dt_bias: torch.Tensor | None,
) -> tuple[
    bool,
    torch.Tensor,
    torch.Tensor,
    torch.Tensor,
    torch.Tensor,
    torch.Tensor,
    torch.Tensor,
    torch.Tensor | None,
    torch.Tensor | None,
    torch.Tensor | None,
]:
    """Normalize 2D/3D single-head and compact-broadcast inputs to canonical multi-head shapes."""
    has_heads = state.dim() > 3
    if state.dim() == 3:
        state = state.unsqueeze(1)
    if x.dim() == 2:
        x = x.unsqueeze(1)
    _, nheads, dim, dstate = state.shape
    total_tok = x.shape[0]
    if dt.dim() == 2:
        if has_heads and dt.shape == (total_tok, nheads):
            dt = dt.unsqueeze(-1).expand(total_tok, nheads, dim)
        else:
            dt = dt.unsqueeze(1)
    if A.dim() == 1:
        A = A[:, None, None].expand(nheads, dim, dstate)
    elif A.dim() == 2:
        A = A.unsqueeze(0)
    if B.dim() == 2:
        B = B.unsqueeze(1)
    if C.dim() == 2:
        C = C.unsqueeze(1)
    if D is not None and D.dim() == 1:
        if has_heads and D.shape == (nheads,):
            D = D[:, None].expand(nheads, dim)
        else:
            D = D.unsqueeze(0)
    if z is not None and z.dim() == 2:
        z = z.unsqueeze(1)
    if dt_bias is not None and dt_bias.dim() == 1:
        if has_heads and dt_bias.shape == (nheads,):
            dt_bias = dt_bias[:, None].expand(nheads, dim)
        else:
            dt_bias = dt_bias.unsqueeze(0)
    return has_heads, state, x, dt, A, B, C, D, z, dt_bias


def _mamba2_ssd_update_ref(
    state: torch.Tensor,
    x: torch.Tensor,
    dt: torch.Tensor,
    A: torch.Tensor,
    B: torch.Tensor,
    C: torch.Tensor,
    D: torch.Tensor | None,
    z: torch.Tensor | None,
    dt_bias: torch.Tensor | None,
    state_batch_indices: torch.Tensor | None,
    dt_softplus: bool,
    steps: int,
    round_state_between_steps: bool,
) -> torch.Tensor:
    """Pure-PyTorch fp32 reference for single-step decode and multi-step verify scan."""
    _, nheads, dim, dstate = state.shape
    total_tok = x.shape[0]
    batch = total_tok // steps
    ngroups = B.shape[1]
    ratio = nheads // ngroups

    out = torch.empty_like(x)
    A_f = A.float()
    D_f = D.float() if D is not None else None
    dt_bias_f = dt_bias.float() if dt_bias is not None else None

    for b in range(batch):
        sb = b if state_batch_indices is None else int(state_batch_indices[b].item())
        tok0 = b * steps
        if sb < 0:
            out[tok0 : tok0 + steps].zero_()
            continue
        s = state[sb].float()  # (H, P, N)
        for t in range(steps):
            tok = tok0 + t
            x_t = x[tok].float()  # (H, P)
            dt_t = dt[tok].float()  # (H, P)
            if dt_bias_f is not None:
                dt_t = dt_t + dt_bias_f
            if dt_softplus:
                dt_t = torch.where(dt_t <= 20.0, F.softplus(dt_t), dt_t)
            dA = torch.exp(A_f * dt_t.unsqueeze(-1))  # (H, P, N)
            B_t = B[tok].float().repeat_interleave(ratio, dim=0)  # (H, N)
            C_t = C[tok].float().repeat_interleave(ratio, dim=0)  # (H, N)
            dB = dt_t.unsqueeze(-1) * B_t.unsqueeze(1)  # (H, P, N)
            s = s * dA + dB * x_t.unsqueeze(-1)
            y_t = (s * C_t.unsqueeze(1)).sum(dim=-1)  # (H, P)
            if D_f is not None:
                y_t = y_t + x_t * D_f
            if z is not None:
                z_t = z[tok].float()
                y_t = y_t * (z_t * torch.sigmoid(z_t))
            out[tok] = y_t.to(x.dtype)
            if round_state_between_steps:
                s = s.to(state.dtype).float()
        state[sb].copy_(s.to(state.dtype))
    return out


def mamba2_ssd_decode(
    state: torch.Tensor,
    x: torch.Tensor,
    dt: torch.Tensor,
    A: torch.Tensor,
    B: torch.Tensor,
    C: torch.Tensor,
    *,
    D: torch.Tensor | None = None,
    z: torch.Tensor | None = None,
    dt_bias: torch.Tensor | None = None,
    dt_softplus: bool = False,
    state_batch_indices: torch.Tensor | None = None,
) -> torch.Tensor:
    """First-party vectorized Mamba-2 SSD decode step (in-place state update).

    Supports both full-rank ``(B, H, P)`` / ``(H, P, N)`` operands (matching
    ``selective_state_update``) and compact per-head ``(B, H)`` / ``(H,)``
    operands via zero-copy stride-0 broadcasts. CUDAGraph-safe.
    """
    has_heads, state_4d, x_3d, dt_3d, A_3d, B_3d, C_3d, D_2d, z_3d, dt_bias_2d = (
        _normalize_update_inputs(state, x, dt, A, B, C, D, z, dt_bias)
    )
    _, nheads, dim, dstate = state_4d.shape
    batch = x_3d.shape[0]
    ngroups = B_3d.shape[1]
    if x_3d.shape != (batch, nheads, dim):
        raise ValueError(f"Expected x shape {(batch, nheads, dim)}, got {tuple(x_3d.shape)}")
    if dt_3d.shape != x_3d.shape:
        raise ValueError(f"Expected dt shape {tuple(x_3d.shape)}, got {tuple(dt_3d.shape)}")
    if A_3d.shape != (nheads, dim, dstate):
        raise ValueError(f"Expected A shape {(nheads, dim, dstate)}, got {tuple(A_3d.shape)}")
    if nheads % ngroups != 0:
        raise ValueError(f"nheads={nheads} must be divisible by ngroups={ngroups}")
    if B_3d.shape != (batch, ngroups, dstate) or C_3d.shape != (batch, ngroups, dstate):
        raise ValueError(
            f"Expected B, C shape {(batch, ngroups, dstate)}, got {tuple(B_3d.shape)}, {tuple(C_3d.shape)}"
        )
    if state_batch_indices is not None and state_batch_indices.shape != (batch,):
        raise ValueError(
            f"Expected state_batch_indices shape {(batch,)}, got {tuple(state_batch_indices.shape)}"
        )

    if state_4d.is_cuda:
        mod = _get_cuda_module()
        out = torch.empty_like(x_3d)
        mod.tkv_mamba2_ssd_decode(
            state_4d,
            x_3d,
            dt_3d,
            A_3d,
            B_3d,
            C_3d,
            D_2d,
            z_3d,
            dt_bias_2d,
            state_batch_indices,
            bool(dt_softplus),
            out,
        )
    else:
        out = _mamba2_ssd_update_ref(
            state_4d,
            x_3d,
            dt_3d,
            A_3d,
            B_3d,
            C_3d,
            D_2d,
            z_3d,
            dt_bias_2d,
            state_batch_indices,
            bool(dt_softplus),
            steps=1,
            round_state_between_steps=False,
        )
    return out if has_heads else out.squeeze(1)


def mamba2_ssd_verify_scan(
    state: torch.Tensor,
    x: torch.Tensor,
    dt: torch.Tensor,
    A: torch.Tensor,
    B: torch.Tensor,
    C: torch.Tensor,
    *,
    steps: int,
    D: torch.Tensor | None = None,
    z: torch.Tensor | None = None,
    dt_bias: torch.Tensor | None = None,
    dt_softplus: bool = True,
    state_batch_indices: torch.Tensor | None = None,
    round_state_between_steps: bool = True,
) -> torch.Tensor:
    """Fused multi-step (T = 1..8) Mamba-2 SSD verify scan for speculative decoding.

    Holds ``state`` in registers across all ``steps`` draft positions per batch
    row and writes the final state once, avoiding ``(T - 1)`` full state slab
    round-trips. ``x``, ``dt``, ``B``, ``C`` have leading dim ``B * steps``.
    """
    if steps < 1:
        raise ValueError(f"steps must be >= 1, got {steps}")
    has_heads, state_4d, x_3d, dt_3d, A_3d, B_3d, C_3d, D_2d, z_3d, dt_bias_2d = (
        _normalize_update_inputs(state, x, dt, A, B, C, D, z, dt_bias)
    )
    if x_3d.shape[0] % steps != 0:
        raise ValueError(f"x.shape[0]={x_3d.shape[0]} not divisible by steps={steps}")

    if state_4d.is_cuda:
        mod = _get_cuda_module()
        out = torch.empty_like(x_3d)
        mod.tkv_mamba2_ssd_verify_scan(
            state_4d,
            x_3d,
            dt_3d,
            A_3d,
            B_3d,
            C_3d,
            D_2d,
            z_3d,
            dt_bias_2d,
            state_batch_indices,
            bool(dt_softplus),
            int(steps),
            bool(round_state_between_steps),
            out,
        )
    else:
        out = _mamba2_ssd_update_ref(
            state_4d,
            x_3d,
            dt_3d,
            A_3d,
            B_3d,
            C_3d,
            D_2d,
            z_3d,
            dt_bias_2d,
            state_batch_indices,
            bool(dt_softplus),
            steps=int(steps),
            round_state_between_steps=bool(round_state_between_steps),
        )
    return out if has_heads else out.squeeze(1)


def selective_state_update(
    state: torch.Tensor,
    x: torch.Tensor,
    dt: torch.Tensor,
    A: torch.Tensor,
    B: torch.Tensor,
    C: torch.Tensor,
    D: torch.Tensor | None = None,
    z: torch.Tensor | None = None,
    dt_bias: torch.Tensor | None = None,
    dt_softplus: bool = False,
    state_batch_indices: torch.Tensor | None = None,
) -> torch.Tensor:
    """Drop-in first-party replacement for ``mamba_ssm``'s ``selective_state_update``."""
    return mamba2_ssd_decode(
        state,
        x,
        dt,
        A,
        B,
        C,
        D=D,
        z=z,
        dt_bias=dt_bias,
        dt_softplus=dt_softplus,
        state_batch_indices=state_batch_indices,
    )


__all__ = [
    "decode_cache_name",
    "has_cuda_decode",
    "mamba2_ssd_decode",
    "mamba2_ssd_verify_scan",
    "selective_state_update",
]
