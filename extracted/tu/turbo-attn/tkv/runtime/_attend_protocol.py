# SPDX-License-Identifier: Apache-2.0
"Types defining the engine-facing attention kernel and run-state contracts."

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import torch

from tkv.runtime.metadata import TkvMetadataView


@runtime_checkable
class AttendKernel(Protocol):
    "Protocol for attention kernels that write output in-place and indicate whether they handled a dispatch."

    def __call__(
        self,
        q_rot: torch.Tensor,
        kv_cache: torch.Tensor,
        view: TkvMetadataView,
        output: torch.Tensor,
    ) -> bool:
        "Run the kernel, writing to output and returning whether the dispatch was handled."
        ...


@dataclass(frozen=True)
class TQRunState:
    "Per-step TKV buffers supplied to the Core; readers must check prefill tensor extents before use."

    bypass_safe: bool
    indptr: torch.Tensor
    indices: torch.Tensor
    last_page_len: torch.Tensor
    safe_slots: torch.Tensor
    bs_scalar: torch.Tensor
    nb: torch.Tensor
    col_range: torch.Tensor
    lpl_rem: torch.Tensor
    # Turbo prefill hoist (per-step, shared across every prefill layer).
    # int32 cumsum of seq_lens with leading 0, shape (B+1,).
    cu_seqlens_k_i32: torch.Tensor
    # int32 cast of block_table, shape (B, max_pages).
    block_table_i32: torch.Tensor
