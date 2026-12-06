# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Engine-agnostic MLA runtime utilities."

from __future__ import annotations

# Installs the MLA decode cells into the kernel entry (the kernels sit below the runtime).
from tkv.runtime.mla import decode_tune as _decode_tune  # noqa: F401
from tkv.runtime.mla.ops import (
    compress_into_slot,
    decompress_into_bf16,
    detect_mla_geometry,
    fused_decode,
    gather_dequant,
)
from tkv.runtime.mla.prefill_ref import mla_prefill_reference
from tkv.runtime.mla.prefill_segment import select_segmented_prefill
from tkv.runtime.mla.spec import (
    MLA_LORA_ALIGNMENT,
    MLALayout,
    mla_layout,
    mla_slot_bytes,
    split_head_size,
)
from tkv.runtime.page_metadata import prepare_mla_decode_pages

__all__ = [
    "MLALayout",
    "MLA_LORA_ALIGNMENT",
    "compress_into_slot",
    "decompress_into_bf16",
    "detect_mla_geometry",
    "fused_decode",
    "gather_dequant",
    "mla_layout",
    "prepare_mla_decode_pages",
    "mla_prefill_reference",
    "mla_slot_bytes",
    "select_segmented_prefill",
    "split_head_size",
]
