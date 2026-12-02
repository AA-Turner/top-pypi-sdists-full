# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Computes truncated top-K KL divergence and its lower bound."

from __future__ import annotations

import math

#: Reference mass that must sit inside the reference's top-K before
#: :func:`kl_truncated` will report its estimate as ``kl`` rather than NaN.
#: A reporting policy, not a theorem — see that function's docstring.
SUPPORT_FLOOR = 0.999


def kl_truncated(
    ref_ids: list[int],
    ref_probs: list[float],
    arm_ids: list[int],
    arm_probs: list[float],
    support_floor: float = SUPPORT_FLOOR,
    *,
    lse_errors: tuple[float, float] | None = None,
) -> dict:
    "Computes truncated KL over the reference top-K support, returning an estimate and a lower bound on full-vocabulary KL. Inputs are unnormalized top-K probabilities; optional normalizer error bounds add an estimate-rounding bound."
    if not ref_ids or not ref_probs:
        return {
            "kl": float("nan"),
            "kl_estimate": float("nan"),
            "kl_lower": float("nan"),
            "support_mass": 0.0,
            "missing_mass": 0.0,
            "support_ok": False,
        }
    arm_lookup = dict(zip(arm_ids, arm_probs, strict=False))
    positive, min_reported, residual, imputed = arm_imputation(arm_probs)
    # fsum throughout: every quantity below is a mass near 1.0 whose
    # complement drives a log, so a correctly rounded sum is the difference
    # between a bound and a near-bound.
    terms: list[float] = []
    ref_in_support: list[float] = []
    arm_in_support: list[float] = []
    reported: list[float | None] = []
    missing = 0.0
    for tid, p_ref in zip(ref_ids, ref_probs, strict=False):
        if p_ref <= 0.0:
            continue
        ref_in_support.append(p_ref)
        p_arm = arm_lookup.get(tid)
        if p_arm is None or p_arm <= 0.0:
            p_arm = imputed
            missing += p_ref
            reported.append(None)
        else:
            arm_in_support.append(p_arm)
            reported.append(p_arm)
        terms.append(p_ref * math.log(p_ref / p_arm))
    est = math.fsum(terms)
    support = math.fsum(ref_in_support)
    # Log-sum bound on the dropped tail (see docstring). The arm's mass
    # outside the reference support is at most whatever it did not report
    # inside it, plus the ulp its own sum is uncertain by; a larger bound
    # there only makes the tail term smaller. The ulp also keeps the log
    # finite when the arm has no headroom at all — the case where reference
    # mass provably sits where the arm has none and the true KL is infinite,
    # for which any large finite value is still a lower bound.
    ref_outside = max(0.0, 1.0 - support)
    arm_outside_max = max(0.0, 1.0 - math.fsum(arm_in_support)) + 2.0**-52
    tail_lower = ref_outside * math.log(ref_outside / arm_outside_max) if ref_outside > 0.0 else 0.0
    support_ok = support >= support_floor
    out = {
        "kl": est if support_ok else float("nan"),
        "kl_estimate": est,
        "kl_lower": est + tail_lower,
        "support_mass": support,
        "missing_mass": missing,
        "support_ok": support_ok,
    }
    if lse_errors is not None:
        out["kl_estimate_error"] = _estimate_error(
            ref_in_support, reported, terms, positive, residual, min_reported, est, lse_errors
        )
    return out


def arm_imputation(arm_probs: list[float]) -> tuple[list[float], float, float, float]:
    "Returns positive arm probabilities, their minimum, residual mass, and the value used for unreported probabilities."
    positive = [p for p in arm_probs if p > 0.0]
    min_reported = min(positive, default=1e-12)
    residual = 1.0 - math.fsum(positive)
    imputed = min(min_reported, residual + 2.0**-52) if residual > 0.0 else min_reported
    return positive, min_reported, residual, max(imputed, 1e-12)


def imputed_rel_error(
    positive: list[float], residual: float, min_reported: float, arm_lse_error: float
) -> tuple[float, bool]:
    "Returns the relative rounding bound for the imputed value and whether the imputation choice is ambiguous."
    from tkv.calibration._rounding import U, readout_rel_error

    rho_min = readout_rel_error(min_reported, arm_lse_error) if positive else 0.0
    # The residual's absolute error: the reported masses' own errors, their
    # fsum, and the subtraction from 1.
    res_err = (
        math.fsum(q * readout_rel_error(q, arm_lse_error) for q in positive)
        + U * math.fsum(positive)
        + U * abs(residual)
    )
    rho_imp = rho_min
    if residual > 0.0:
        cand = residual + 2.0**-52
        rho_imp = max(rho_min, (res_err + U * cand) / cand)
    return rho_imp, res_err >= abs(residual)


def alternative_imputation(min_reported: float) -> float:
    "Returns the alternative imputation used when residual rounding changes the selected case."
    return max(1e-12, min(min_reported, 2.0**-52))


def _estimate_error(
    ref_in_support, reported, terms, positive, residual, min_reported, est, lse_errors
) -> float:
    "Computes a rounding-error bound for the truncated KL estimate."
    from tkv.calibration._rounding import U, readout_rel_error

    er, ea = lse_errors
    rho_imp, ambiguous = imputed_rel_error(positive, residual, min_reported, ea)
    if ambiguous:
        # Either imputation could have been taken: the distance to the other
        # one's value, in log units, is part of the error.
        rho_imp += abs(math.log(min_reported / alternative_imputation(min_reported)))
    bounds = []
    for p_ref, q, t in zip(ref_in_support, reported, terms, strict=True):
        rp = readout_rel_error(p_ref, er)
        rq = rho_imp if q is None else readout_rel_error(q, ea)
        bounds.append(p_ref * (rp + rq + U) + abs(t) * (rp + 3.0 * U))
    return math.fsum(bounds) + U * abs(est)
