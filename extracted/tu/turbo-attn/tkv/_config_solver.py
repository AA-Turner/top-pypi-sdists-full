# SPDX-License-Identifier: Apache-2.0
"Registry fragment defining calibration measurement flags."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_int,
    _parse_str_stripped,
    _spec,
)

SOLVER_FLAG_SPECS: dict[str, FlagSpec] = {
    "solver_topk": _spec(
        "TKV_SOLVER_TOPK",
        0,
        "int",
        "Top-K vocab restriction for the drift KL numerator when measuring drift. 0 = full vocab.",
        _parse_int,
    ),
    "centroid_source": _spec(
        "TKV_CENTROID_SOURCE",
        "auto",
        "str",
        "Per-cell codebook pick: 'auto' = lower pooled MSE of the data 'fit' vs "
        "the 'analytic' Gaussian codebook. Forcing either stamps "
        "source_forced=true on every bundle cell.",
        _parse_str_stripped,
    ),
}
