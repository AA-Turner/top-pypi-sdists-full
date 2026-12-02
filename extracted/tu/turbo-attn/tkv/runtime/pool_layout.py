# SPDX-License-Identifier: Apache-2.0
# Copyright (c) Arbi.
"Describes persistent pool tiles and computes their byte footprints."

from __future__ import annotations

from dataclasses import dataclass
from math import prod

#: Bytes per element, keyed by canonical torch dtype name.
_ITEMSIZE: dict[str, int] = {
    "int32": 4,
    "int64": 8,
    "float16": 2,
    "bfloat16": 2,
    "float32": 4,
}

#: Spellings accepted for ``q_rot_dtype`` beyond the canonical names.
_DTYPE_ALIASES: dict[str, str] = {
    "fp16": "float16",
    "half": "float16",
    "bf16": "bfloat16",
    "fp32": "float32",
    "float": "float32",
}


def canonical_dtype(dtype: object) -> str:
    "Return the canonical name of a supported dtype."
    name = str(dtype).rsplit(".", maxsplit=1)[-1].strip().lower()
    name = _DTYPE_ALIASES.get(name, name)
    if name not in _ITEMSIZE:
        raise ValueError(
            f"pool_layout: unsupported dtype {dtype!r} (resolved to {name!r}); "
            f"expected one of {sorted(_ITEMSIZE)}."
        )
    return name


@dataclass(frozen=True, slots=True)
class TileSpec:
    "Describes a persistent pool tensor without importing torch."

    name: str
    shape: tuple[int, ...]
    dtype: str
    fill: str

    @property
    def nbytes(self) -> int:
        """Element count times element width."""
        return prod(self.shape) * _ITEMSIZE[self.dtype]


def tq_buffer_pool_tiles(
    *,
    num_tokens: int,
    num_seqs: int,
    max_blk: int,
) -> tuple[TileSpec, ...]:
    "Return decode-pool tiles in allocation order."
    n = max(int(num_tokens), 1)
    b = max(int(num_seqs), 1)
    m = max(int(max_blk), 1)

    return (
        TileSpec("indptr", (b + 1,), "int32", "zeros"),
        TileSpec("indices", (b * m,), "int32", "zeros"),
        TileSpec("lpl", (b,), "int32", "zeros"),
        TileSpec("safe_slots", (n,), "int64", "zeros"),
        TileSpec("bs_scalar", (), "int32", "block_size"),
        TileSpec("nb", (b,), "int32", "zeros"),
        TileSpec("col_range", (m,), "int32", "iota"),
        TileSpec("lpl_rem", (b,), "int32", "zeros"),
    )


def tq_buffer_pool_bytes(
    *,
    num_tokens: int,
    num_seqs: int,
    max_blk: int,
) -> int:
    "Return the decode-pool tiles' logical byte footprint."
    return sum(
        tile.nbytes
        for tile in tq_buffer_pool_tiles(
            num_tokens=num_tokens,
            num_seqs=num_seqs,
            max_blk=max_blk,
        )
    )


#: First-touch floors for the prefill scratch, so the buffers cover
#: small initial batches without a re-size the CG contract forbids.
_PREFILL_MIN_NUM_SEQS = 64
_PREFILL_MIN_MAX_PAGES = 1


def tq_prefill_tiles(*, num_seqs: int, max_pages: int) -> tuple[TileSpec, ...]:
    "Return prefill scratch tiles in allocation order."
    seqs = max(int(num_seqs), _PREFILL_MIN_NUM_SEQS)
    pages = max(int(max_pages), _PREFILL_MIN_MAX_PAGES)
    return (
        TileSpec("prefill_cu_seqlens_k_i32", (seqs + 1,), "int32", "zeros"),
        TileSpec("prefill_block_table_i32", (seqs, pages), "int32", "zeros"),
    )


def tq_prefill_scratch_bytes(*, num_seqs: int, max_pages: int) -> int:
    "Return the prefill scratch tiles' logical byte footprint."
    return sum(tile.nbytes for tile in tq_prefill_tiles(num_seqs=num_seqs, max_pages=max_pages))
