# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolve cached split-D tuning flags."

from __future__ import annotations

from tkv.config import tkv_flags
from tkv.kernels.dispatch_overrides import OVERRIDES


def _resolve_splitd_pipeline_v() -> bool:
    "Resolve the split-D V-pipelining flag."
    if "splitd_pipeline_v" in OVERRIDES:
        return bool(OVERRIDES["splitd_pipeline_v"])
    return _SPLITD_PIPEV


def _resolve_splitd_packed_k() -> bool | None:
    "Resolve the split-D packed-K flag."
    if "splitd_packed_k" in OVERRIDES:
        return bool(OVERRIDES["splitd_packed_k"])
    return _SPLITD_PACKED_K


def _resolve_splitd_warpspec() -> bool:
    "Resolve the split-D warp-specialization flag."
    if "splitd_warpspec" in OVERRIDES:
        return bool(OVERRIDES["splitd_warpspec"])
    return _SPLITD_WARPSPEC


# Process-cached env-var resolutions. The TKV_* envs are read once at
# import; if the user changes them mid-process they must call
# tkv.kernels.cuda.prefill.turbo_prefill_dispatch.refresh_env_cache() to
# pick up new values. The parity tests (which toggle the env per cell)
# call this helper.
# Import-time placeholders; refresh_env_cache() below overwrites all of
# them from the flag registry (tkv.config), which owns every default.
_SPLITD_PIPEV: bool = True
_SPLITD_PACKED_K: bool | None = None  # None = shape default (MQA qpk>=8)
_SPLITD_WARPSPEC: bool = True


def refresh_env_cache() -> None:
    "Refresh cached split-D tuning flags."
    global _SPLITD_PIPEV, _SPLITD_PACKED_K, _SPLITD_WARPSPEC
    _f = tkv_flags()
    _SPLITD_PIPEV = _f.prefill_splitd_pipev.lower() in ("1", "true", "on")
    if not _f.prefill_splitd_packed_k:
        _SPLITD_PACKED_K = None  # shape default (MQA-on) applies
    else:
        _SPLITD_PACKED_K = _f.prefill_splitd_packed_k.lower() in ("1", "true", "on")
    _SPLITD_WARPSPEC = _f.prefill_splitd_warpspec.lower() in ("1", "true", "on")


# Initial population at module-import time.
refresh_env_cache()
