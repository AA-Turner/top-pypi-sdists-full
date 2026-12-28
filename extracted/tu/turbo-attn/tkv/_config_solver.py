# SPDX-License-Identifier: Apache-2.0
"Registry fragment defining calibration measurement flags."

from __future__ import annotations

from tkv._config_parsers import (
    FlagSpec,
    _parse_bool,
    _parse_int,
    _parse_str_stripped,
    _spec,
)

SOLVER_FLAG_SPECS: dict[str, FlagSpec] = {
    "lib_dir": _spec(
        "TKV_LIB_DIR",
        "",
        "str",
        "Override directory for standalone libtkv.so.",
        _parse_str_stripped,
    ),
    "include_dir": _spec(
        "TKV_INCLUDE_DIR",
        "",
        "str",
        "Override directory for tkv.h.",
        _parse_str_stripped,
    ),
    "fatbin_dir": _spec(
        "TKV_FATBIN_DIR",
        "",
        "str",
        "Override directory for standalone device fatbins.",
        _parse_str_stripped,
    ),
    "native_libtkv": _spec(
        "TKV_NATIVE_LIBTKV",
        True,
        "bool",
        "Enable standalone libtkv/_tkv_capi (0 disables).",
        _parse_bool,
    ),
    "nvcc_split_compile": _spec(
        "TKV_NVCC_SPLIT_COMPILE",
        "",
        "str",
        "Pass --split-compile=<N|0> to nvcc 12.8+ (0/false disables).",
        _parse_str_stripped,
    ),
    "mtp_autotune_widths": _spec(
        "TKV_MTP_AUTOTUNE_WIDTHS",
        "",
        "str",
        "Comma-separated MTP verify widths to autotune.",
        _parse_str_stripped,
    ),
    "kda_prefill_native": _spec(
        "TKV_KDA_PREFILL_NATIVE",
        False,
        "bool",
        "Force native libtkv KDA prefill for all lengths.",
        _parse_bool,
    ),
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
