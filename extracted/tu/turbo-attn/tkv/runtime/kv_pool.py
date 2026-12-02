# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City
"""Page-major storage for packed KV. Shapes include the physical page count."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

import torch

PAGE_MAJOR_ALIGN = 16
DEFAULT_GRANULARITY = 2 << 20


def owns_kv_storage(spec: Any) -> bool:
    """Whether an attention layer owns a paged cache block."""
    if hasattr(spec, "kv_shared_from"):
        return spec.kv_shared_from is None
    return spec.state_kind() == "paged_kv" and getattr(spec, "kv_source_layer", None) is None


def kv_pages_in(kv_bytes: int, page_bytes: int, granularity: int = DEFAULT_GRANULARITY) -> int:
    """Count complete pages backed by whole allocation granules (zero for exact sizing)."""
    budget = max(0, int(kv_bytes))
    if granularity > 0:
        budget -= budget % granularity
    return budget // max(1, int(page_bytes))


def block_bytes(shape: tuple[int, ...], dtype: torch.dtype) -> int:
    """Byte width of a layer's block of one physical page."""
    return math.prod(shape[1:]) * dtype.itemsize


def page_major_supported(shapes: list[tuple[int, ...]], dtype: torch.dtype) -> bool:
    """Whether these packed layers can share page rows without padding."""
    from tkv.kernels.cuda_compress_store import PAGE_STRIDED_CACHE

    return (
        PAGE_STRIDED_CACHE
        and dtype == torch.uint8
        and bool(shapes)
        and all(
            len(s) >= 2
            and s[0] >= 0
            and s[0] == shapes[0][0]
            and min(s[1:]) > 0
            and block_bytes(s, dtype) % PAGE_MAJOR_ALIGN == 0
            for s in shapes
        )
    )


def page_major_page_bytes(shapes: list[tuple[int, ...]], dtype: torch.dtype) -> int:
    """Total page width, with one block per storage-owning layer."""
    if not page_major_supported(shapes, dtype):
        raise ValueError("page-major packed layers require equal page counts and aligned blocks")
    return sum(block_bytes(s, dtype) for s in shapes)


def page_block_view(rows: torch.Tensor, shape: tuple[int, ...], offset: int) -> torch.Tensor:
    """Bind one layer's block at a byte offset within every row."""
    return rows.narrow(1, offset, math.prod(shape[1:])).view(shape)


def page_major_views(
    rows: torch.Tensor, shapes: list[tuple[int, ...]], dtype: torch.dtype
) -> list[torch.Tensor]:
    """Bind all owners to an engine-provided page-major allocation."""
    width = page_major_page_bytes(shapes, dtype)
    if rows.dtype != dtype or rows.shape != (shapes[0][0], width) or not rows.is_contiguous():
        raise ValueError("backing storage must be a contiguous byte matrix of complete pages")
    offset = 0
    views = []
    for shape in shapes:
        views.append(page_block_view(rows, shape, offset))
        offset += block_bytes(shape, dtype)
    return views


def allocate_page_major(shapes: list[tuple[int, ...]], *, device: Any) -> list[torch.Tensor]:
    """Allocate zeroed physical pages and return the kernel-facing layer views."""
    width = page_major_page_bytes(shapes, torch.uint8)
    rows = torch.zeros((shapes[0][0], width), device=device, dtype=torch.uint8)
    return page_major_views(rows, shapes, torch.uint8)


@dataclass(frozen=True)
class PageMajorPoolPlan:
    """Priced owner blocks of a group whose layers share physical page indices."""

    layers: tuple[tuple[int, int], ...]
    page_size: int
    num_pages: int

    def __post_init__(self) -> None:
        if self.num_pages < 0 or self.page_size <= 0:
            raise ValueError("invalid page dimensions")
        if len({layer for layer, _ in self.layers}) != len(self.layers):
            raise ValueError("duplicate KV owner in page group")

    @property
    def shapes(self) -> list[tuple[int, ...]]:
        """Kernel-facing shape of each owner."""
        return [(self.num_pages, self.page_size, width) for _, width in self.layers]

    def byte_rows(self, *, mapped_bytes: int | None = None) -> dict[str, int]:
        """Disjoint device byte counts for the backed pages and allocation padding."""
        rows = {
            f"kv.layer.{layer}": self.num_pages * self.page_size * width
            for layer, width in self.layers
        }
        logical = sum(rows.values())
        padding = 0 if mapped_bytes is None else mapped_bytes - logical
        if padding < 0:
            raise ValueError("mapped storage is smaller than the planned pages")
        return {**rows, "kv.padding": padding, "kv.metadata": 0}

    def allocate(self, *, device: Any) -> dict[int, torch.Tensor]:
        """Allocate one fixed-size backing and return views keyed by owner ID."""
        if not self.layers:
            return {}
        views = allocate_page_major(self.shapes, device=device)
        return {layer: view for (layer, _), view in zip(self.layers, views, strict=True)}


def plan_page_major(
    specs: Iterable[Any],
    layer_bits: Mapping[int, tuple[int, int]],
    *,
    page_size: int,
    budget_bytes: int,
    granularity: int = DEFAULT_GRANULARITY,
) -> PageMajorPoolPlan:
    """Size one codec group from engine LayerFacts and per-layer (K, V) bit widths."""
    from tkv.runtime.layout import slot_bytes

    layers = []
    for spec in specs:
        if owns_kv_storage(spec):
            width = slot_bytes(
                spec.num_kv_heads, spec.head_dim, *layer_bits[spec.layer_id], page_size=page_size
            )
            layers.append((spec.layer_id, width))
    if not layers:
        return PageMajorPoolPlan((), page_size, 0)
    shapes = [(0, page_size, width) for _, width in layers]
    width = page_major_page_bytes(shapes, torch.uint8)
    return PageMajorPoolPlan(
        tuple(layers), page_size, kv_pages_in(budget_bytes, width, granularity)
    )


def allocate_growable_page_major(
    shapes: list[tuple[int, ...]],
    *,
    prefix_pages: int,
    device: int,
    region_factory: Callable[..., Any],
) -> tuple[Any, list[torch.Tensor]]:
    """Reserve stable addresses and back only a prefix using the engine's cuMem allocator."""
    page_bytes = page_major_page_bytes(shapes, torch.uint8)
    pages = shapes[0][0]
    if not 0 <= prefix_pages <= pages:
        raise ValueError("mapped prefix exceeds reserved pages")
    size = pages * page_bytes
    region = region_factory(max_bytes=size, device=device, lendable=True)
    try:
        region.map_to(prefix_pages * page_bytes)
        rows = region.full_byte_view(size).view(pages, page_bytes)
        rows[:prefix_pages].zero_()
        views = page_major_views(rows, shapes, torch.uint8)
    except BaseException:
        region.close()
        raise
    return region, views
