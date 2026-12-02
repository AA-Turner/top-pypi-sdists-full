# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Utilities for folding output rotations into attention output projection weights."

from __future__ import annotations

from typing import Any

import torch


def compute_fold_matrix(
    v_R_inv: torch.Tensor,
    v_per_channel_scale: torch.Tensor,
    *,
    head_size: int,
    device: torch.device,
    dtype: torch.dtype = torch.float32,
) -> torch.Tensor:
    "Return the canonical output-rotation fold matrix."
    D = int(head_size)
    v_R_inv = v_R_inv.to(device=device, dtype=torch.float32)
    v_s = v_per_channel_scale.to(device=device, dtype=torch.float32)
    if v_R_inv.shape != (D, D):
        raise ValueError(
            f"v_R_inv shape {tuple(v_R_inv.shape)} != "
            f"(head_size={D}, head_size={D}) — d_pad mismatch"
        )
    R_v = v_R_inv * v_s.unsqueeze(0)
    return R_v.T.contiguous().to(dtype)


def apply_fold_inplace(
    weight: torch.Tensor,
    R_v_T: torch.Tensor,
    *,
    num_heads: int,
    head_size: int,
) -> None:
    "Apply the same fold matrix to each head in place."
    H = int(num_heads)
    D = int(head_size)
    if weight.dim() != 2:
        raise ValueError(f"weight is {weight.dim()}D, expected 2D")
    if weight.shape[1] != H * D:
        raise ValueError(f"weight.shape[1]={weight.shape[1]} != num_heads*head_size={H * D}")
    W_f32 = weight.detach().to(torch.float32).clone()
    R_v_T_f32 = R_v_T.to(device=weight.device, dtype=torch.float32)
    for h in range(H):
        s, e = h * D, (h + 1) * D
        W_f32[:, s:e] = W_f32[:, s:e] @ R_v_T_f32
    with torch.no_grad():
        weight.copy_(W_f32.to(weight.dtype))


def compute_fold_matrix_per_head(
    oscar_R_v_fwd: torch.Tensor,
    v_per_channel_scale: torch.Tensor,
    *,
    num_heads: int,
    head_size: int,
    device: torch.device,
    dtype: torch.dtype = torch.float32,
) -> torch.Tensor:
    "Return per-head OSCAR output-rotation fold matrices."
    D = int(head_size)
    H = int(num_heads)
    R_v = oscar_R_v_fwd.to(device=device, dtype=torch.float32)
    if R_v.dim() != 3 or R_v.shape[1:] != (D, D):
        raise ValueError(
            f"oscar_R_v_fwd shape {tuple(R_v.shape)} != "
            f"(H_kv, head_size={D}, head_size={D}) — d_pad mismatch"
        )
    n_kv = R_v.shape[0]
    if n_kv <= 0 or H % n_kv != 0:
        raise ValueError(f"num_heads={H} not a multiple of oscar_R_v_fwd's H_kv={n_kv}")
    group = H // n_kv
    v_s = v_per_channel_scale.to(device=device, dtype=torch.float32)
    # Same construction as RotationState._build_oscar's self._oscar_out:
    # out_kv[h] = R_v[h].T, columns scaled by v_s (this IS what
    # rotate_output right-multiplies the attention output by).
    out_kv = R_v.transpose(-1, -2) * v_s.view(1, 1, -1)
    oscar_out = out_kv.repeat_interleave(group, dim=0)  # (H, D, D)
    # Fold matrix is the transpose of what rotate_output uses per head —
    # same relationship as compute_fold_matrix's R_v.T over the single
    # shared matrix.
    return oscar_out.transpose(-1, -2).contiguous().to(dtype)


def apply_fold_inplace_per_head(
    weight: torch.Tensor,
    R_v_T_stack: torch.Tensor,
    *,
    num_heads: int,
    head_size: int,
) -> None:
    "Apply a distinct fold matrix to each head in place."
    H = int(num_heads)
    D = int(head_size)
    if weight.dim() != 2:
        raise ValueError(f"weight is {weight.dim()}D, expected 2D")
    if weight.shape[1] != H * D:
        raise ValueError(f"weight.shape[1]={weight.shape[1]} != num_heads*head_size={H * D}")
    if R_v_T_stack.shape != (H, D, D):
        raise ValueError(
            f"R_v_T_stack shape {tuple(R_v_T_stack.shape)} != (num_heads={H}, D={D}, D={D})"
        )
    W_f32 = weight.detach().to(torch.float32).clone()
    R_v_T_f32 = R_v_T_stack.to(device=weight.device, dtype=torch.float32)
    for h in range(H):
        s, e = h * D, (h + 1) * D
        W_f32[:, s:e] = W_f32[:, s:e] @ R_v_T_f32[h]
    with torch.no_grad():
        weight.copy_(W_f32.to(weight.dtype))


def fold_o_proj_weight(
    o_proj: Any,
    *,
    ops: Any,
    num_heads: int,
    head_size: int,
    gated: bool,
    name: str = "",
) -> tuple[bool, str, str]:
    "Fold one layer's output projection weight in place; return success, status, and message."
    prefix = f"{name}: " if name else ""

    if getattr(o_proj, "_tkv_o_proj_folded", False):
        return True, "folded", f"{prefix}already folded (latch)"

    if gated:
        return (
            False,
            "gated",
            f"{prefix}attn_output_gate=True (sigmoid gate breaks fold algebra)",
        )

    if not hasattr(o_proj, "weight"):
        quant_attrs = sorted(
            n
            for n in ("weight_packed", "qweight", "weight_g_idx", "weight_scale")
            if hasattr(o_proj, n)
        )
        return (
            False,
            "quant",
            (
                f"{prefix}quantized weight (no .weight attr; found {quant_attrs}) — "
                "fold N/A, runtime rotate_output remains active"
            ),
        )

    v_s = getattr(ops, "v_per_channel_scale", None)
    if v_s is None:
        return False, "skip", f"{prefix}ops missing v_per_channel_scale"

    W_o = o_proj.weight
    H = int(num_heads)
    D = int(head_size)
    if H <= 0:
        return False, "skip", f"{prefix}num_heads missing/zero"

    oscar_R_v = getattr(ops, "oscar_R_v_fwd", None)
    if oscar_R_v is not None:
        # EXPERIMENTAL OSCAR rotation: per-(layer, kv_head) V rotation, so
        # the fold needs a per-Q-head matrix stack instead of one shared
        # (D, D) matrix. Same algebra as the canonical path below, applied
        # per head — see compute_fold_matrix_per_head's docstring, which
        # reproduces RotationState._build_oscar's self._oscar_out exactly.
        try:
            R_v_T_stack = compute_fold_matrix_per_head(
                oscar_R_v, v_s, num_heads=H, head_size=D, device=W_o.device
            )
            apply_fold_inplace_per_head(W_o, R_v_T_stack, num_heads=H, head_size=D)
        except ValueError as e:
            return False, "skip", f"{prefix}{e}"

        o_proj._tkv_o_proj_folded = True
        return True, "folded", f"{prefix}folded (OSCAR per-head, H={H}, D={D})"

    v_R_inv = getattr(ops, "v_R_inv", None)
    if v_R_inv is None:
        return False, "skip", f"{prefix}ops missing v_R_inv"
    try:
        R_v_T = compute_fold_matrix(v_R_inv, v_s, head_size=D, device=W_o.device)
        apply_fold_inplace(W_o, R_v_T, num_heads=H, head_size=D)
    except ValueError as e:
        return False, "skip", f"{prefix}{e}"

    o_proj._tkv_o_proj_folded = True
    return True, "folded", f"{prefix}folded (H={H}, D={D})"
