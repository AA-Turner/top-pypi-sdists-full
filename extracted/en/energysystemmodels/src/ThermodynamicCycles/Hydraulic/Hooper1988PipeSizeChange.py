"""Hooper (1988) correlations for losses caused by pipe-size changes.

Primary reference
-----------------
W. B. Hooper, "Calculate Head Loss Caused by Change in Pipe Size",
Chemical Engineering, vol. 95, no. 16, pp. 89-92, 7 November 1988.

The functions return irreversible resistance coefficients referenced to the
velocity in the *small* pipe.  This convention matches the existing hydraulic
models and avoids mixing the irreversible loss with the reversible static
pressure change caused by acceleration/deceleration.

Only the circular-pipe cases required by EnergySystemModels are encoded:
sharp/gradual/rounded contraction and sharp/gradual expansion.  ``beta`` is
D_small / D_large and ``angle_deg`` is the included cone angle.
"""

from __future__ import annotations

import math


SOURCE = {
    "author": "William B. Hooper",
    "title": "Calculate Head Loss Caused by Change in Pipe Size",
    "journal": "Chemical Engineering",
    "volume": 95,
    "issue": 16,
    "pages": "89-92",
    "date": "1988-11-07",
}


def _validate_beta(beta: float) -> float:
    beta = float(beta)
    if not 0.0 < beta <= 1.0:
        raise ValueError("beta = D_small/D_large must be in ]0, 1]")
    return beta


def darcy_friction_factor(
    reynolds: float, relative_roughness: float = 0.0
) -> float:
    """Darcy factor: laminar 64/Re, turbulent Swamee-Jain approximation."""
    reynolds = float(reynolds)
    relative_roughness = max(0.0, float(relative_roughness))
    if reynolds <= 0.0:
        return 0.0
    if reynolds < 2300.0:
        return 64.0 / reynolds
    return 0.25 / math.log10(
        relative_roughness / 3.7 + 5.74 / reynolds**0.9
    ) ** 2


def sharp_contraction_k(
    beta: float, reynolds_large: float, darcy_factor: float
) -> float:
    """Case A, sharp contraction, K referenced to downstream small-pipe velocity.

    Hooper's turbulent correlation is used above Re=2500.  The published
    laminar asymptote is blended continuously over 2300-2500 to avoid a solver
    discontinuity while retaining the turbulent engineering range verbatim.
    """
    beta = _validate_beta(beta)
    re = max(1e-12, float(reynolds_large))
    f = max(0.0, float(darcy_factor))
    turbulent = (0.6 + 0.48 * f) * (1.0 - beta**4)
    # Published Case-A laminar expression converted from inlet to small-pipe
    # velocity basis.
    laminar = max(0.0, 1.2 + 160.0 / re - beta**4)
    if re <= 2300.0:
        return laminar
    if re >= 2500.0:
        return turbulent
    weight = (re - 2300.0) / 200.0
    return laminar * (1.0 - weight) + turbulent * weight


def gradual_contraction_k(
    beta: float,
    reynolds_large: float,
    darcy_factor: float,
    angle_deg: float,
) -> float:
    """Case B, concentric conical reducer."""
    base = sharp_contraction_k(beta, reynolds_large, darcy_factor)
    half_angle = math.radians(max(0.0, min(180.0, angle_deg)) / 2.0)
    if angle_deg <= 45.0:
        correction = 1.6 * math.sin(half_angle)
    else:
        correction = math.sqrt(math.sin(half_angle))
    return base * correction


def rounded_contraction_k(beta: float, reynolds_large: float) -> float:
    """Case C, well-rounded contraction, small-pipe velocity basis."""
    beta = _validate_beta(beta)
    re = max(1e-12, float(reynolds_large))
    return (0.10 + 50.0 / re) * (1.0 - beta**4)


def sharp_expansion_k(beta: float, darcy_factor: float) -> float:
    """Case F, abrupt expansion, upstream small-pipe velocity basis."""
    beta = _validate_beta(beta)
    f = max(0.0, float(darcy_factor))
    return (1.0 + 0.8 * f) * (1.0 - beta**2) ** 2


def gradual_expansion_k(
    beta: float, darcy_factor: float, angle_deg: float
) -> float:
    """Case G, conical expansion."""
    base = sharp_expansion_k(beta, darcy_factor)
    if angle_deg <= 45.0:
        factor = 2.6 * math.sin(math.radians(max(0.0, angle_deg) / 2.0))
        return base * factor
    return base

