# SPDX-License-Identifier: Apache-2.0
"Build and cache length-balanced decode work lists for each step."

from __future__ import annotations

import torch

from tkv.config import tkv_flags

# (csr generation, metadata id, capture stamp, batch, page size) -> {num_splits: plan}
_STEP: dict = {"key": None, "plans": {}}


def plan_items(batch: int, num_splits: int) -> int:
    """Work items per KV head of a planned launch: the chunk counts' bound."""
    return int(batch) * (int(num_splits) + 1)


def balance_enabled(batch: int) -> bool:
    "Whether decode work-list balancing is enabled for the batch."
    f = tkv_flags()
    return (
        bool(f.decode_balance)
        and 1 < int(batch) <= 1024
        and not f.accept_invariant
        and not f.decode_batch_invariant
    )


def balance_fingerprint_fields() -> tuple:
    "Return the autotune fingerprint fields for decode balancing."
    return () if tkv_flags().decode_balance else ("unbalanced",)


def new_plan(batch: int, num_splits: int, device) -> torch.Tensor:
    "Allocate an unfilled decode work list."
    rows = plan_items(batch, num_splits) + 17 * int(batch)
    return torch.empty((rows, 4), dtype=torch.int32, device=device)


def _step_key(attn_metadata, batch: int, page_size: int) -> tuple:
    from tkv.kernels.page_metadata import csr_generation
    from tkv.runtime.page_metadata import _capture_stamp

    sparse = getattr(attn_metadata, "_tq_sparse_step", None)
    step = sparse[0] if sparse is not None else id(attn_metadata)
    return (csr_generation(), step, _capture_stamp(), int(batch), int(page_size))


def register_step_plan(
    attn_metadata, batch: int, page_size: int, num_splits: int, plan: torch.Tensor
) -> None:
    "Record a decode work list built by the step's CSR launch."
    key = _step_key(attn_metadata, batch, page_size)
    if _STEP["key"] != key:
        _STEP["key"] = key
        _STEP["plans"] = {}
    _STEP["plans"][int(num_splits)] = plan


def build_plan(
    indptr: torch.Tensor, lpl: torch.Tensor, batch: int, page_size: int, num_splits: int
) -> torch.Tensor:
    """A fresh work list (:func:`new_plan`'s layout) for this CSR, by its own launch."""
    from tkv.kernels.page_metadata import build_decode_plan_cuda

    return build_decode_plan_cuda(indptr, lpl, batch, page_size, num_splits)


def step_plan(attn_metadata, batch: int, page_size: int, num_splits: int) -> torch.Tensor:
    "Return the step's decode work list, building it if needed."
    key = _step_key(attn_metadata, batch, page_size)
    if _STEP["key"] != key:
        _STEP["key"] = key
        _STEP["plans"] = {}
    plans = _STEP["plans"]
    ns = int(num_splits)
    plan = plans.get(ns)
    if plan is None:
        plan = build_plan(attn_metadata._tq_indptr, attn_metadata._tq_lpl, batch, page_size, ns)
        plans[ns] = plan
    return plan


def csr_step_plan(
    indptr: torch.Tensor, lpl: torch.Tensor, batch: int, page_size: int, num_splits: int
) -> torch.Tensor:
    "Return the step's decode work list using its CSR tensors."
    from tkv.kernels.page_metadata import csr_generation
    from tkv.runtime.page_metadata import _capture_stamp

    key = (
        csr_generation(),
        ("csr", indptr.data_ptr()),
        _capture_stamp(),
        int(batch),
        int(page_size),
    )
    if _STEP["key"] != key:
        _STEP["key"] = key
        _STEP["plans"] = {}
    plans = _STEP["plans"]
    ns = int(num_splits)
    plan = plans.get(ns)
    if plan is None:
        plan = build_plan(indptr, lpl, batch, page_size, ns)
        plans[ns] = plan
    return plan
