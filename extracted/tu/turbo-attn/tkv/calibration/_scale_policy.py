# SPDX-License-Identifier: Apache-2.0
"Per-channel scale construction for centroid fitting."

from __future__ import annotations

import torch

from tkv.core import padded_dim
from tkv.errors import TkvCalibrationError


def _scale_from_sqsum(sqsum: torch.Tensor, count: int, dim: int, pd: int) -> torch.Tensor:
    "Compute normalized per-channel scales from pooled squared values."
    std = (sqsum / max(count, 1)).clamp_min(1e-12).sqrt()
    std[dim:] = 0.0
    valid = std[:dim]
    s = torch.ones(pd, dtype=torch.float32)
    s[:dim] = (valid / valid.mean().clamp_min(1e-12)).clamp_min(1e-6)
    return s


def _pairwise_uniform(s: torch.Tensor, dim: int) -> torch.Tensor:
    "Make adjacent K-channel scales equal for RoPE compatibility."
    pair_end = (dim // 2) * 2
    gm = (s[:pair_end:2] * s[1:pair_end:2]).clamp_min(1e-12).sqrt()
    s[:pair_end:2] = gm
    s[1:pair_end:2] = gm
    return s


class MissingQProfileError(TkvCalibrationError, ValueError):
    "Raised when K scale fitting lacks Q's channel profile."


def build_per_channel_scales(
    *,
    kv_layers: list[tuple[int, str]],
    per_layer_dim: dict[int, int],
    per_layer_k_sqsum: dict[int, torch.Tensor],
    per_layer_v_sqsum: dict[int, torch.Tensor],
    per_layer_k_count: dict[int, int],
    per_layer_v_count: dict[int, int],
    per_layer_q_sqsum: dict[int, torch.Tensor] | None,
) -> tuple[dict[int, torch.Tensor], dict[int, torch.Tensor], dict[int, dict[str, float]]]:
    "Build per-layer K and V scales and record shrink exponents."
    from tkv.codec import derive_shrink_exponent, shrink_per_channel_scales

    q_sqsum = per_layer_q_sqsum or {}
    missing = sorted(i for i, _ in kv_layers if i in per_layer_k_sqsum and i not in q_sqsum)
    if missing:
        raise MissingQProfileError(
            f"K layer(s) {missing} have no Q channel profile. The K-side scale "
            "exponent is derived from Q's per-channel sum of squares (post-RoPE, "
            "taken where K is), so these K scales cannot be fit. Re-capture with Q: "
            "`python -m tkv.auto_calibrate` collects it; a `layer_NN.pt` capture "
            "for refit_from_capture must carry a `q_sqsum` (head_dim,) or a raw "
            "`q` entry per layer."
        )

    k_scales: dict[int, torch.Tensor] = {}
    v_scales: dict[int, torch.Tensor] = {}
    exponents: dict[int, dict[str, float]] = {}

    def shrink(s: torch.Tensor, layer_idx: int, side: str, dim: int) -> torch.Tensor:
        own = per_layer_k_sqsum if side == "k" else per_layer_v_sqsum
        other = q_sqsum[layer_idx] if side == "k" else None
        p = derive_shrink_exponent(own[layer_idx], other, dim)
        exponents.setdefault(layer_idx, {})[side] = p
        return shrink_per_channel_scales(s, p)

    for layer_idx, _ in kv_layers:
        if layer_idx not in per_layer_k_sqsum:
            continue
        dim = per_layer_dim[layer_idx]
        pd = padded_dim(dim)
        s_k = _scale_from_sqsum(
            per_layer_k_sqsum[layer_idx], per_layer_k_count.get(layer_idx, 1), dim, pd
        )
        s_k = _pairwise_uniform(s_k, dim)
        k_scales[layer_idx] = shrink(s_k, layer_idx, "k", dim)

        if layer_idx in per_layer_v_sqsum:
            s_v = _scale_from_sqsum(
                per_layer_v_sqsum[layer_idx], per_layer_v_count.get(layer_idx, 1), dim, pd
            )
            v_scales[layer_idx] = shrink(s_v, layer_idx, "v", dim)

    return k_scales, v_scales, exponents
