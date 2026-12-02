# SPDX-License-Identifier: Apache-2.0
"""Shared-KV slot layout and codec constants for the Turbo Attention codec."""

from __future__ import annotations

from typing import NamedTuple

#: Fallback upper bound of the per-vector norm range used to quantize norms
#: to uint8 when ``norm_dtype="uint8"`` and no range was calibrated. Norms
#: above this saturate; the codec warns once when that happens. Call
#: ``calibrate_norm_range`` to set a model-specific range.
DEFAULT_UINT8_NORM_MAX = 20.0

#: Max distinct MLA shared-KV geometries cached by ``_shared_kv_codec_factory``.
#: Real deployments use 1-2 unique (lora, rope, bw, device) tuples.
_SHARED_KV_CODEC_CACHE_SIZE = 16


class SharedKVSlotLayout(NamedTuple):
    "Describes byte offsets within an MLA shared-KV slot."

    k_packed_dim: int
    norm_end: int
    rope_end: int
    slot_bytes: int
