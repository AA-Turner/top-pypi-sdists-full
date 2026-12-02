# SPDX-License-Identifier: Apache-2.0
"Score how well centroids reconstruct the fitted data."

from __future__ import annotations

import torch


def quantize_mse(values: torch.Tensor, centroids: list[float], boundaries: list[float]) -> float:
    "Compute mean squared reconstruction error by bucketizing values and replacing them with centroids."
    from tkv.calibrate_online import _LLOYD_ACCUM_CHUNK

    n = values.numel()
    if n == 0:
        return 0.0
    device = values.device
    bounds = torch.tensor(boundaries, dtype=torch.float32, device=device)
    cents = torch.tensor(centroids, dtype=torch.float32, device=device)
    total = torch.zeros((), dtype=torch.float64, device=device)
    for start in range(0, n, _LLOYD_ACCUM_CHUNK):
        vals = values[start : start + _LLOYD_ACCUM_CHUNK].to(torch.float32)
        buckets = torch.searchsorted(bounds, vals).clamp(0, len(centroids) - 1)
        total += (vals - cents[buckets]).pow(2).sum(dtype=torch.float64)
    return float(total.item() / n)
