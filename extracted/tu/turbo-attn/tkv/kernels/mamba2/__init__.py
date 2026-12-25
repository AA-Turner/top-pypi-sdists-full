# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""First-party Mamba-2 SSD inference kernel suite (decode, verify scan, prefill)."""

from __future__ import annotations

from tkv.kernels.mamba2.decode import (
    has_cuda_decode,
    mamba2_ssd_decode,
    mamba2_ssd_verify_scan,
    selective_state_update,
)
from tkv.kernels.mamba2.prefill import (
    _bmm_chunk_fwd,  # noqa: F401
    _chunk_cumsum_fwd,  # noqa: F401
    _chunk_scan_fwd,  # noqa: F401
    _chunk_state_fwd,  # noqa: F401
    _state_passing_fwd,  # noqa: F401
    chunk_state_varlen,
    mamba2_ssd_prefill,
    mamba_chunk_scan_combined,
    mamba_chunk_scan_combined_inference_fwd,
)

HAS_MAMBA2_KERNELS = True

__all__ = [
    "HAS_MAMBA2_KERNELS",
    "chunk_state_varlen",
    "has_cuda_decode",
    "mamba2_ssd_decode",
    "mamba2_ssd_prefill",
    "mamba2_ssd_verify_scan",
    "mamba_chunk_scan_combined",
    "mamba_chunk_scan_combined_inference_fwd",
    "selective_state_update",
]
