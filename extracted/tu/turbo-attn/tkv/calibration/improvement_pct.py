# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compute and package calibration improvement metrics for refit centroids."

from __future__ import annotations

import torch

from tkv.calibration.calibrate_centroids import quantize_mse
from tkv.core import compute_codebook


def compute_improvement_pct(
    values: torch.Tensor,
    centroids: list[float],
    boundaries: list[float],
    *,
    bit_width: int,
    head_dim: int,
    gauss_centroids: list[float] | None = None,
    gauss_boundaries: list[float] | None = None,
) -> tuple[float, float, float]:
    "Return baseline and refit MSEs and their percentage improvement."
    if values.numel() == 0:
        raise ValueError(
            "compute_improvement_pct: empty `values` — refusing to write "
            "a 0.0 placeholder. Pass the calibration stream the Lloyd "
            "refit was trained on."
        )
    if centroids is None or boundaries is None:
        raise ValueError(
            "compute_improvement_pct: centroids/boundaries are None — "
            "Lloyd refit returned a null fit. Re-run the refit or skip "
            "this layer rather than recording a zero-improvement bundle."
        )
    n_cent = 1 << bit_width
    if len(centroids) != n_cent:
        raise ValueError(
            f"compute_improvement_pct: bit_width={bit_width} expects "
            f"{n_cent} centroids but got {len(centroids)}."
        )
    if gauss_centroids is None or gauss_boundaries is None:
        gauss_centroids, gauss_boundaries = compute_codebook(bit_width, head_dim)

    gauss_mse = quantize_mse(values, gauss_centroids, gauss_boundaries)
    calib_mse = quantize_mse(values, centroids, boundaries)
    if gauss_mse <= 0:
        # The analytic baseline being zero means values is degenerate
        # (all identical). Refuse to fabricate an improvement number —
        # callers must skip the layer.
        raise ValueError(
            f"compute_improvement_pct: gauss_mse={gauss_mse} <= 0 — "
            "calibration stream is degenerate; refusing to record an "
            "unmeaningful improvement_pct."
        )
    improvement_pct = (1.0 - calib_mse / gauss_mse) * 100.0
    return gauss_mse, calib_mse, improvement_pct


def centroid_block(
    values: torch.Tensor,
    centroids: list[float],
    boundaries: list[float],
    *,
    bit_width: int,
    head_dim: int,
    served_source: str,
    source_forced: bool = False,
) -> dict:
    "Build a centroid metadata block with calibration improvement metrics."
    from tkv.runtime.calibration import SERVED_SOURCES

    if served_source not in SERVED_SOURCES:
        raise ValueError(f"served_source must be one of {SERVED_SOURCES}, got {served_source!r}")
    gauss_mse, calib_mse, imp = compute_improvement_pct(
        values,
        centroids,
        boundaries,
        bit_width=bit_width,
        head_dim=head_dim,
    )
    return {
        "centroids": centroids,
        "boundaries": boundaries,
        "served_source": served_source,
        "source_forced": bool(source_forced),
        "served_mse": calib_mse if served_source == "fit" else gauss_mse,
        "gauss_mse": gauss_mse,
        "calib_mse": calib_mse,
        "improvement_pct": round(imp, 2),
    }


__all__ = ["compute_improvement_pct", "centroid_block"]
