# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Byte-layout helpers for the TKV vLLM backend."

from __future__ import annotations

from tkv.runtime.layout import (
    NORM_BYTES as TKV_NORM_BYTES,
)
from tkv.runtime.layout import (
    NORM_TORCH_DTYPE as TKV_NORM_TORCH_DTYPE,
)
from tkv.runtime.layout import SERVED_PAGE_SIZE, page_layout, slot_bytes

__all__ = [
    "TKV_NORM_BYTES",
    "TKV_NORM_TORCH_DTYPE",
    "engine_page_size",
    "normalised_head_waste",
    "page_layout",
    "slot_bytes",
    "_tq_k_meta_bytes",
    "_tq_v_meta_bytes",
]


def engine_page_size(block_size: int) -> int:
    "Return the page size used for the given block size."
    block_size = int(block_size)
    return block_size if block_size % 16 == 0 else SERVED_PAGE_SIZE


def _tq_k_meta_bytes() -> int:
    """Per-K-head metadata bytes (single bf16 norm)."""
    return TKV_NORM_BYTES


def _tq_v_meta_bytes() -> int:
    """Per-V-head metadata bytes (single bf16 norm)."""
    return TKV_NORM_BYTES


def normalised_head_waste(
    geometries: list[tuple[int, int, int, int]], page_size: int
) -> tuple[int, list[int]]:
    "Return slot-size overhead from head normalization and each layer's own slot size."
    max_h = max(h for h, _, _, _ in geometries)
    max_d = max(d for _, d, _, _ in geometries)
    own = [slot_bytes(h, d, kb, vb, page_size=page_size) for h, d, kb, vb in geometries]
    padded = [slot_bytes(max_h, max_d, kb, vb, page_size=page_size) for _, _, kb, vb in geometries]
    return sum(p - o for p, o in zip(padded, own, strict=True)), own
