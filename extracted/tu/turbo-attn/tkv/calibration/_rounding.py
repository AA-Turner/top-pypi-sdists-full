# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Rounding-error bounds for calibration scores."

from __future__ import annotations

import math

#: Unit roundoff of IEEE binary64, the precision every score is computed in.
U = 2.0**-53


def gamma(n: int) -> float:
    "Compute the relative error bound for a sum."
    return n * U / (1.0 - n * U)


def readout_lse_error(row, lse):
    "Bound the error in a computed log-sum-exp."
    import torch

    x = row.double()
    m = x.amax(dim=-1, keepdim=True)
    e = torch.exp(x - m)
    per = torch.where(e > 0, e * ((m - x) + 2.0), torch.zeros_like(e))
    s = e.sum(dim=-1)
    rel_s = gamma(x.shape[-1] - 1) + U * per.sum(dim=-1) / s
    return rel_s + 2.0 * U * torch.log(s) + U * lse.double().abs()


def readout_rel_error(prob: float, lse_error: float) -> float:
    "Bound the relative error in a reported probability."
    return lse_error + U * abs(math.log(prob)) + 2.0 * U
