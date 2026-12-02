#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Re-exports drift-measurement utilities and bit-width constants."

from __future__ import annotations

from tkv.calibration.bit_allocation._activation_cache import (
    _ActivationCache,
    _CodecManager,
)
from tkv.calibration.bit_allocation._const import (
    MAX_BITS,
    MIN_BITS,
    TOPK,
    V33_DEFAULT_DOMAINS,
)
from tkv.calibration.bit_allocation._drift_measure import (
    _measure_drift_full,
    _measure_drift_resume,
)
from tkv.calibration.bit_allocation._drift_objectives import (
    _aggregate_drift,
    _drift_from_logits,
    _per_position_kl_topk,
    _per_position_kl_topk_stored,
    _ref_chunk_kwargs,
)

__all__ = [
    "MAX_BITS",
    "MIN_BITS",
    "TOPK",
    "V33_DEFAULT_DOMAINS",
    "_ActivationCache",
    "_CodecManager",
    "_aggregate_drift",
    "_drift_from_logits",
    "_measure_drift_full",
    "_measure_drift_resume",
    "_per_position_kl_topk",
    "_per_position_kl_topk_stored",
    "_ref_chunk_kwargs",
]
