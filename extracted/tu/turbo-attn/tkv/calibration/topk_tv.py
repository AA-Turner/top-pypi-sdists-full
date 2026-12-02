# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Truncated top-K total variation for calibration."

from __future__ import annotations

import math

from tkv.calibration.topk_kl import (
    SUPPORT_FLOOR,
    alternative_imputation,
    arm_imputation,
    imputed_rel_error,
)


def tv_truncated(
    ref_ids: list[int],
    ref_probs: list[float],
    arm_ids: list[int],
    arm_probs: list[float],
    support_floor: float = SUPPORT_FLOOR,
    *,
    lse_errors: tuple[float, float] | None = None,
) -> dict:
    "Estimate truncated total variation at one position."
    if not ref_ids or not ref_probs:
        return {
            "tv": float("nan"),
            "tv_estimate": float("nan"),
            "support_mass": 0.0,
            "missing_mass": 0.0,
            "support_ok": False,
        }
    arm_lookup = dict(zip(arm_ids, arm_probs, strict=False))
    positive, min_reported, residual, imputed = arm_imputation(arm_probs)
    ref_in: list[float] = []
    arm_in: list[float] = []
    reported: list[float | None] = []
    terms: list[float] = []
    missing = 0.0
    for tid, p_ref in zip(ref_ids, ref_probs, strict=False):
        if p_ref <= 0.0:
            continue
        q = arm_lookup.get(tid)
        if q is None or q <= 0.0:
            q = imputed
            missing += p_ref
            reported.append(None)
        else:
            reported.append(q)
        ref_in.append(p_ref)
        arm_in.append(q)
        terms.append(abs(p_ref - q))
    in_sum = math.fsum(terms)
    support = math.fsum(ref_in)
    arm_mass = math.fsum(arm_in)
    ref_out = max(0.0, 1.0 - support)
    arm_out = max(0.0, 1.0 - arm_mass)
    tail = abs(ref_out - arm_out)
    est = min(1.0, max(0.0, 0.5 * (in_sum + tail)))
    support_ok = support >= support_floor
    out = {
        "tv": est if support_ok else float("nan"),
        "tv_estimate": est,
        "support_mass": support,
        "missing_mass": missing,
        "support_ok": support_ok,
    }
    if lse_errors is not None:
        out["tv_estimate_error"] = _estimate_error(
            ref_in, arm_in, reported, terms, positive, residual, min_reported,
            support, arm_mass, in_sum, tail, est, lse_errors,
        )  # fmt: skip
    return out


def _estimate_error(
    ref_in, arm_in, reported, terms, positive, residual, min_reported,
    support, arm_mass, in_sum, tail, est, lse_errors,
) -> float:  # fmt: skip
    "Bound rounding error in the truncated TV estimate."
    from tkv.calibration._rounding import U, readout_rel_error

    er, ea = lse_errors
    rho_imp, ambiguous = imputed_rel_error(positive, residual, min_reported, ea)
    alt = abs(min_reported - alternative_imputation(min_reported)) if ambiguous else 0.0
    q_err = []
    p_err = []
    for p_ref, q_rep, q in zip(ref_in, reported, arm_in, strict=True):
        p_err.append(p_ref * readout_rel_error(p_ref, er))
        q_err.append(q * rho_imp + alt if q_rep is None else q * readout_rel_error(q, ea))
    term_err = math.fsum(p_err) + math.fsum(q_err) + U * math.fsum(terms)
    ref_out_err = math.fsum(p_err) + U * support + U * abs(1.0 - support)
    arm_out_err = math.fsum(q_err) + U * arm_mass + U * abs(1.0 - arm_mass)
    tail_err = ref_out_err + arm_out_err + U * tail
    return 0.5 * (term_err + U * in_sum + tail_err + U * (in_sum + tail)) + U * est
