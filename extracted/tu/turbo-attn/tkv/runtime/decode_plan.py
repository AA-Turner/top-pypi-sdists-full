# SPDX-License-Identifier: Apache-2.0
"Build and cache length-balanced decode work lists for each step."

from __future__ import annotations

import torch

from tkv.config import tkv_flags

# (csr generation, metadata id, capture stamp, batch, page size) -> {num_splits: plan}
_STEP: dict = {"key": None, "plans": {}}


def plan_items(batch: int, num_splits: int) -> int:
    """Return the chunk count bound per KV head for the launch."""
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


def plan_rows(batch: int, num_splits: int) -> int:
    "Rows of four int32 in one decode work list."
    return plan_items(batch, num_splits) + 17 * int(batch)


def new_plan(batch: int, num_splits: int, device) -> torch.Tensor:
    "Allocate an unfilled decode work list."
    return torch.empty((plan_rows(batch, num_splits), 4), dtype=torch.int32, device=device)


def _step_key(attn_metadata, batch: int, page_size: int) -> tuple:
    from tkv.kernels.page_metadata import csr_generation
    from tkv.runtime.page_metadata import _capture_stamp

    sparse = getattr(attn_metadata, "_tq_sparse_step", None)
    step = sparse[0] if sparse is not None else id(attn_metadata)
    return (csr_generation(), step, _capture_stamp(), int(batch), int(page_size))


def _is_binding() -> bool:
    from tkv.runtime import bound

    return bound.binding()


def register_step_plan(
    attn_metadata, batch: int, page_size: int, num_splits: int, plan: torch.Tensor
) -> None:
    "Record a decode work list built by the step's CSR launch."
    key = _step_key(attn_metadata, batch, page_size)
    if _STEP["key"] != key:
        _STEP["key"] = key
        _STEP["plans"] = {}
    ns = int(num_splits)
    if _is_binding():
        # While binding, ``plan`` is backed by the caller's scratch tensor;
        # retaining it in the module global would pin scratch past bind().
        # Record the split count without keeping the tensor so PageLists can
        # still discover which split counts the step asked for.
        _STEP["plans"].setdefault(ns, None)
    else:
        _STEP["plans"][ns] = plan


def adopt_step_plans(attn_metadata, batch: int, page_size: int, plans: dict) -> None:
    "Make ``plans`` (split count to work list) the work lists of the step being captured or bound."
    from tkv.kernels.page_metadata import csr_generation

    sparse = getattr(attn_metadata, "_tq_sparse_step", None)
    step = sparse[0] if sparse is not None else id(attn_metadata)
    _STEP["key"] = (csr_generation(), step, "capture", int(batch), int(page_size))
    _STEP["plans"] = dict(plans)


def take_step_plans() -> dict:
    "Forget the current step's work lists and return them."
    plans = _STEP["plans"]
    _STEP["key"], _STEP["plans"] = None, {}
    return plans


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
        if _is_binding():
            # While binding, ``plan`` is backed by the caller's scratch tensor;
            # never retain a scratch view in ``_STEP["plans"]`` past bind().
            plans.setdefault(ns, None)
        else:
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
        if _is_binding():
            plans.setdefault(ns, None)
        else:
            plans[ns] = plan
    return plan
