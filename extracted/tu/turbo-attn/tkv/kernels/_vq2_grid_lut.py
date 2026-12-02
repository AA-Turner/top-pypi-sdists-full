# SPDX-License-Identifier: Apache-2.0
"""Content-keyed host tables; no device allocation or pool lifetime is cached."""

from functools import lru_cache

import numpy as np
import torch


# Each result is G*G uint32 cells. Bound retained host memory independently
# of the number of model reloads; eviction only repeats the pure calculation.
@lru_cache(maxsize=128)
def grid_lut_bytes(
    codewords: bytes,
    padded_dim: int,
    G: int,
    sigmas: float,
    fallback_budget: float,
    exact_scan: int,
) -> bytes:
    "Builds a cached byte-encoded grid lookup table for 2D codewords."
    vq = np.frombuffer(codewords, dtype=np.float64).reshape(-1, 2)
    sigma = 1.0 / np.sqrt(padded_dim)
    T = sigmas * sigma
    edges = np.linspace(-T, T, G + 1)
    lo, hi = edges[:-1][:, None], edges[1:][:, None]

    def _mm(c):
        dmin = np.where(c < lo, lo - c, np.where(c > hi, c - hi, 0.0))
        dmax = np.maximum(np.abs(c - lo), np.abs(c - hi))
        return dmin**2, dmax**2

    xmn, xmx = _mm(vq[:, 0][None, :])
    ymn, ymx = _mm(vq[:, 1][None, :])

    # Row-blocked: the full (G, G, 256) bound is 134 MB in float64 at G=256 and
    # argpartition doubles it in int64. float64 is not negotiable here — the
    # comparison decides EXACTNESS, not a ranking — so bound the working set
    # by the block instead of by the dtype.
    scan = np.empty((G, G), dtype=bool)
    packed = np.empty((G, G), dtype=np.uint32)
    for i0 in range(0, G, 32):
        i1 = min(i0 + 32, G)
        lb = xmn[i0:i1, None, :] + ymn[None, :, :]
        thr = (xmx[i0:i1, None, :] + ymx[None, :, :]).min(2)
        scan[i0:i1] = (lb <= thr[:, :, None] + 1e-15).sum(2) > 4
        top = np.sort(np.argpartition(lb, 4, axis=2)[:, :, :4], axis=2).astype(np.uint32)
        packed[i0:i1] = top[..., 0] | (top[..., 1] << 8) | (top[..., 2] << 16) | (top[..., 3] << 24)

    # Score the fallback by the mass that LANDS in those cells, not by their
    # count: the overflow is concentrated in the tail, where a cell is large
    # in area and near-empty in probability. The pair model is the same one
    # the grid extent is derived from — iid N(0, sigma) per component.
    cdf = torch.erf(torch.from_numpy(edges / (sigma * np.sqrt(2.0)))).numpy()
    px = np.diff(0.5 * (1.0 + cdf))
    p_scan = float((px[:, None] * px[None, :])[scan].sum())
    if p_scan > fallback_budget:
        raise ValueError(
            f"vq2 grid LUT: {p_scan:.3%} of the pair distribution falls in cells "
            f"the {G}x{G} grid cannot bound to 4 candidates, over the "
            f"{fallback_budget:.1%} budget — this codebook would spend "
            "most of the encode in the full-scan fallback, so the table buys "
            "nothing; refusing to build it"
        )

    packed[scan] = exact_scan
    return packed.reshape(-1).tobytes()
