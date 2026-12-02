# SPDX-License-Identifier: Apache-2.0
"""Per-channel pre-scale helpers for the Turbo Attention codec."""

from __future__ import annotations

import torch


def _pow_toward_one(scale: torch.Tensor, t: torch.Tensor, p: float) -> torch.Tensor:
    "Return the input unchanged or raise its values to a power."
    if p >= 1.0:
        return scale
    return t.clamp_min(1e-9).pow(p).to(scale.dtype)


def shrink_per_channel_scales(scale: torch.Tensor, exponent: float) -> torch.Tensor:
    "Shrink per-channel pre-scales toward 1 for calibration."
    if exponent is None or not (0.0 < float(exponent) < 1.0):
        return scale
    return _pow_toward_one(scale, scale.float(), float(exponent))


#: Domain of the shrink exponent. ``p >= 1`` is the transform's own no-op and
#: ``p <= 0`` would invert the calibrated ordering, so the derivation below is
#: clamped into the open interval rather than allowed to leave the contract
#: :func:`shrink_per_channel_scales` documents. A layer that lands on a bound
#: is one whose two operands' channel profiles say the scale should be flat (or
#: should not be shrunk at all); the bound is where the model stops speaking,
#: not a tuned limit.
_MIN_SHRINK_EXPONENT = 1e-3


def derive_shrink_exponent(
    own_sqsum: torch.Tensor,
    other_sqsum: torch.Tensor | None,
    dim: int,
) -> float:
    "Derive a scale-shrink exponent from operand channel profiles."
    lo = torch.log(own_sqsum[:dim].float().clamp_min(1e-30)) * 0.5
    lo = lo - lo.mean()
    denom = float(lo.dot(lo).item())
    if denom <= 1e-12:
        # A flat own-profile carries no scale to shrink; any exponent is a no-op.
        return 1.0
    if other_sqsum is None:
        alpha = 0.0
    else:
        lt = torch.log(other_sqsum[:dim].float().clamp_min(1e-30)) * 0.5
        lt = lt - lt.mean()
        alpha = float(lo.dot(lt).item()) / denom
    p = (1.0 - alpha) / 2.0
    return min(1.0, max(_MIN_SHRINK_EXPONENT, p))
