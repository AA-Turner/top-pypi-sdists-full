# SPDX-License-Identifier: Apache-2.0
"Byte-layout helpers for TKV's paged compressed KV cache."

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import torch

from tkv.core import packed_dim

#: Bytes used per per-head L2 norm (bf16 in production).
NORM_BYTES: int = 2

#: Torch dtype for reading the per-head L2-norm bytes from the packed
#: cache. Must match :data:`NORM_BYTES` (bf16 → 2 bytes) or the norm
#: view is mis-typed.
NORM_TORCH_DTYPE: torch.dtype = torch.bfloat16

#: The page size a byte budget prices a token at. Every engine that serves
#: tkv pages its cache in multiples of 16 tokens (vLLM: the backend's
#: ``MultipleOf(16)`` kernel blocks; SGLang: the tkv pool's paged sizes), and
#: :func:`page_layout`'s stride is the same at every multiple of 16, so this
#: is the stride every engine reserves.
SERVED_PAGE_SIZE: int = 16


@dataclass(frozen=True)
class LayerSlot:
    "Layout and byte offsets for one layer in a KV page."

    k_bits: int
    v_bits: int
    k_pd: int
    v_pd: int
    k_packed_off: int
    v_packed_off: int
    k_norm_off: int
    v_norm_off: int
    #: Bytes per token of this layer's region.
    stride: int
    #: Bytes per token of its norm tail; 0 for a row slot.
    norm_stride: int
    #: Per-token bytes of the layers before it: a layer-major tensor of
    #: ``tokens`` slots holds this layer's cache ``tokens * token_off`` in.
    token_off: int

    @property
    def code_stride(self) -> int:
        """Bytes between consecutive tokens' code rows."""
        return self.stride - self.norm_stride

    @property
    def offsets(self) -> tuple[int, int, int, int, int, int]:
        "Cache offsets and packed dimensions for this layer."
        return (
            self.k_packed_off,
            self.k_norm_off,
            self.v_packed_off,
            self.v_norm_off,
            self.k_pd,
            self.v_pd,
        )


@dataclass(frozen=True)
class PageLayout:
    "Byte layout of a KV page containing attention layers."

    page_size: int
    layout_version: int
    layers: tuple[LayerSlot, ...]

    @property
    def stride(self) -> int:
        """Bytes per token across every layer of the page."""
        return sum(layer.stride for layer in self.layers)

    @property
    def norm_stride(self) -> int:
        """Norm-tail bytes per token across every layer (0 for row slots)."""
        return sum(layer.norm_stride for layer in self.layers)

    @property
    def code_stride(self) -> int:
        """Code-row bytes per token across every layer (alignment included)."""
        return self.stride - self.norm_stride

    @property
    def page_bytes(self) -> int:
        return self.page_size * self.stride


def _check_page_size(page_size: int) -> int:
    page_size = int(page_size)
    if page_size != 1 and (page_size <= 0 or page_size % 16):
        raise ValueError(
            f"page_size must be 1 (token-level row slots) or a multiple of 16 "
            f"(page-tail slots), got {page_size}"
        )
    return page_size


def page_layout(
    num_kv_heads: int,
    head_dim: int | Sequence[int],
    layer_bits: Sequence[tuple[int, int]],
    page_size: int,
) -> PageLayout:
    "Compute the byte layout for a page of KV cache layers."
    from tkv.kernels.cuda_compress_store import SLOT_LAYOUT_VERSION, fused_cs_layout

    page_size = _check_page_size(page_size)
    if not layer_bits:
        raise ValueError("page_layout needs at least one layer")
    dims = (
        [int(head_dim)] * len(layer_bits)
        if isinstance(head_dim, int)
        else [int(d) for d in head_dim]
    )
    if len(dims) != len(layer_bits):
        raise ValueError(f"{len(dims)} head dims for {len(layer_bits)} layers")
    slots = []
    token_off = 0
    for (k_bits, v_bits), d in zip(layer_bits, dims, strict=True):
        k_bits, v_bits = int(k_bits), int(v_bits)
        if not (2 <= k_bits <= 8 and 2 <= v_bits <= 8):
            raise ValueError(f"k_bits/v_bits must be in [2, 8], got K={k_bits} V={v_bits}")
        k_pd, v_pd = packed_dim(k_bits, d), packed_dim(v_bits, d)
        lay = fused_cs_layout(int(num_kv_heads), k_pd, v_pd, page_size=page_size)
        slots.append(
            LayerSlot(
                k_bits=k_bits,
                v_bits=v_bits,
                k_pd=k_pd,
                v_pd=v_pd,
                k_packed_off=lay["k_packed_off"],
                v_packed_off=lay["v_packed_off"],
                k_norm_off=lay["k_norm_off"],
                v_norm_off=lay["v_norm_off"],
                stride=lay["total_bytes"],
                norm_stride=lay["norm_stride"],
                token_off=token_off,
            )
        )
        token_off += lay["total_bytes"]
    return PageLayout(page_size=page_size, layout_version=SLOT_LAYOUT_VERSION, layers=tuple(slots))


def slot_bytes(
    num_kv_heads: int,
    head_dim: int,
    k_bits: int,
    v_bits: int,
    *,
    page_size: int,
) -> int:
    """Bytes per token of one layer's compressed KV at ``page_size``:
    :func:`page_layout`'s stride for that one layer."""
    return page_layout(num_kv_heads, head_dim, [(k_bits, v_bits)], page_size).stride


def per_token_bytes(
    num_attention_layers: int,
    num_kv_heads: int,
    head_dim: int,
    k_bits: int,
    v_bits: int,
    *,
    page_size: int,
) -> int:
    "Sum per-token KV bytes across attention layers."
    if num_attention_layers <= 0:
        raise ValueError(f"num_attention_layers must be >= 1, got {num_attention_layers}")
    return num_attention_layers * slot_bytes(
        num_kv_heads, head_dim, k_bits, v_bits, page_size=page_size
    )
