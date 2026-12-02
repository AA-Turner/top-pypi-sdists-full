# SPDX-License-Identifier: Apache-2.0
"Engine-agnostic metadata interfaces for TKV attention."

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import torch


@runtime_checkable
class MetadataView(Protocol):
    "Per-step metadata required by the TKV attention dispatcher."

    seq_lens: torch.Tensor
    block_table: torch.Tensor
    slot_mapping: torch.Tensor
    query_start_loc: torch.Tensor
    max_seq_len: int
    max_query_len: int
    causal: bool
    sliding_window: int | None
    num_actual_tokens: int


@runtime_checkable
class TkvAttnExtras(Protocol):
    "TKV-specific extras attached to per-step metadata."

    _tq_bypass_safe: bool


@runtime_checkable
class TkvCGExtras(TkvAttnExtras, Protocol):
    "Paged-cache metadata extras for the standalone CUDA decode engine."

    _tq_indptr: torch.Tensor
    _tq_indices: torch.Tensor
    _tq_lpl: torch.Tensor


@runtime_checkable
class TkvMetadataView(MetadataView, TkvAttnExtras, Protocol):
    "Combined metadata protocol accepted by TKVCore."


@dataclass(frozen=True)
class ConcreteMetadataView:
    "Concrete metadata view for engine shim adapters."

    seq_lens: torch.Tensor
    block_table: torch.Tensor
    slot_mapping: torch.Tensor
    query_start_loc: torch.Tensor
    max_seq_len: int
    max_query_len: int
    causal: bool = True
    sliding_window: int | None = None
    num_actual_tokens: int = 0

    def __post_init__(self) -> None:
        # Light shape sanity. We don't enforce dtypes here because some
        # engines pass int64 block tables; the kernels coerce internally.
        if self.seq_lens.ndim != 1:
            raise ValueError(f"seq_lens must be 1-D, got shape {tuple(self.seq_lens.shape)}")
        if self.block_table.ndim != 2:
            raise ValueError(
                f"block_table must be 2-D (num_seqs, max_pages), got shape "
                f"{tuple(self.block_table.shape)}"
            )
        if self.slot_mapping.ndim != 1:
            raise ValueError(
                f"slot_mapping must be 1-D, got shape {tuple(self.slot_mapping.shape)}"
            )
        if self.query_start_loc.ndim != 1:
            raise ValueError(
                f"query_start_loc must be 1-D, got shape {tuple(self.query_start_loc.shape)}"
            )
        # query_start_loc[0] should be 0 and len == num_seqs + 1
        n_seqs = self.seq_lens.shape[0]
        if self.query_start_loc.shape[0] != n_seqs + 1:
            raise ValueError(
                f"query_start_loc length {self.query_start_loc.shape[0]} "
                f"!= num_seqs + 1 = {n_seqs + 1}"
            )
        if self.block_table.shape[0] != n_seqs:
            raise ValueError(
                f"block_table.shape[0] = {self.block_table.shape[0]} != num_seqs = {n_seqs}"
            )
        if self.max_seq_len < 0 or self.max_query_len < 0:
            raise ValueError(
                f"max_seq_len/max_query_len must be >= 0, got "
                f"{self.max_seq_len}/{self.max_query_len}"
            )
        if self.sliding_window is not None and self.sliding_window < 1:
            raise ValueError(f"sliding_window must be None or >= 1, got {self.sliding_window}")
