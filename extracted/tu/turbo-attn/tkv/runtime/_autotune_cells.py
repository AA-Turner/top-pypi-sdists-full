# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Utilities for identifying and reporting sweep cells that exceed scratch capacity."

from __future__ import annotations

from collections.abc import Callable


def scratch_unmeasured_cells(
    page_size: int,
    total_pages: int,
    seq_len_buckets: tuple[int, ...],
    batch_grid: tuple[int, ...],
    *,
    wanted: Callable[[int, int], bool],
) -> dict[int, list[int]]:
    "Returns desired sweep cells that exceed scratch capacity, grouped by bucket."
    out: dict[int, list[int]] = {}
    for bucket in seq_len_buckets:
        pps = (bucket + page_size - 1) // page_size
        lost = [b for b in batch_grid if wanted(b, bucket) and b * pps > total_pages]
        if lost:
            out[bucket] = lost
    return out


_DECODE_REMEDY = (
    "Lower TKV_AUTOTUNE_MAX_BATCH / TKV_AUTOTUNE_MAX_CONTEXT to the deployment's real range."
)


def describe_unmeasured_cells(
    unmeasured: dict[int, list[int]], total_cells: int, *, remedy: str = _DECODE_REMEDY
) -> str:
    "Formats a report of sweep cells that do not fit scratch."
    n = sum(len(v) for v in unmeasured.values())
    which = "; ".join(f"bucket {k}: batches {v}" for k, v in unmeasured.items())
    return (
        f"{n} of {total_cells} (batch, bucket) cells do not fit the sweep scratch and are NOT "
        f"measured ({which}); dispatch serves each the nearest measured cell, which can pick "
        f"a slower split. {remedy}"
    )
