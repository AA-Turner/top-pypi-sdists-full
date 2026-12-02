# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Sparse-indexer selection kernels."

from __future__ import annotations

import os

import torch

from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home

ensure_cuda_home()

_SPARSE_TOPK_CU = os.path.join(os.path.dirname(__file__), "_cuda_sparse_topk.cu")

_sparse_topk_module_cache: dict[tuple, object] = {}

#: CTA width the kernel is built at. It fixes the warp count the block-wide
#: rank scan unrolls over, so it is a compile-time define rather than a
#: launch parameter.
DEFAULT_THREADS = 256

#: Shared memory the kernel reserves for the radix histogram, in bytes. The
#: selection buffer takes 8 bytes per slot on top of it, and the pair has to
#: fit the 48 KiB a block gets without an opt-in — which is what bounds ``k``.
_HIST_BYTES = 2048 * 4
_SMEM_LIMIT = 48 * 1024

_SPARSE_TOPK_CPP_HEADER = r"""
#include <torch/extension.h>
torch::Tensor tq_sparse_topk_ids(torch::Tensor scores, c10::optional<torch::Tensor> valid,
                                 int64_t k, int64_t base, c10::optional<torch::Tensor> live,
                                 bool index_order, c10::optional<torch::Tensor> out);
void tq_sparse_index_plan(torch::Tensor cu_seqlens_q, torch::Tensor seq_lens,
                          c10::optional<torch::Tensor> held, std::vector<torch::Tensor> outs,
                          int64_t num_tokens, int64_t page_size, int64_t k, int64_t group);
void tq_sparse_index_score(std::vector<c10::optional<torch::Tensor>> tensors,
                           std::vector<double> floats, std::vector<int64_t> ints);
""".strip()

#: The fused score-select's tile, mirrored from ``_cuda_sparse_topk.cu``
#: (``TQ_INDEX_*``) and read back off a device module's ``meta()``: key
#: columns per CTA, the widest index head and the most (token, head) rows one
#: CTA stages.
INDEX_SCORE_COLS = 64
INDEX_MAX_DIM = 128
INDEX_MAX_ROWS = 64


def max_supported_k() -> int:
    "Return the largest supported value of k."
    slots = (_SMEM_LIMIT - _HIST_BYTES) // 8
    cap = 1
    while cap * 2 <= slots:
        cap *= 2
    return cap


def sparse_topk_cache_name(*, threads: int) -> str:
    """On-disk module name for one build of the selection kernel."""
    return f"tkv_sparse_topk_t{int(threads)}_v2"


def sparse_topk_defines(*, threads: int) -> dict:
    "Return nvcc defines for a kernel build."
    return {"TQ_TOPK_THREADS": int(threads)}


def _bind(path: str):
    from tkv.kernels import _devmod

    return _devmod.aux_variant("sparse_topk", path)


def _get_sparse_topk_module(
    *, threads: int = DEFAULT_THREADS, device_only: bool = False, in_process: bool = False
):
    "Get a compiled sparse top-k module."
    builder, device = compile_kernel, {}
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind}
    return builder(
        **device,
        cu_path=_SPARSE_TOPK_CU,
        cpp_header=_SPARSE_TOPK_CPP_HEADER,
        exported_functions=[
            "tq_sparse_topk_ids",
            "tq_sparse_index_plan",
            "tq_sparse_index_score",
        ],
        cache_name=sparse_topk_cache_name(threads=threads),
        defines=sparse_topk_defines(threads=threads),
        cache_dict=_sparse_topk_module_cache,
        key=(threads,),
        kernel_label="sparse indexer selection kernels",
        params_repr=f"threads={threads}",
    )


def tq_sparse_topk_ids(
    scores: torch.Tensor,  # [N, S] float32
    valid: torch.Tensor | None,  # [N, S] bool
    *,
    k: int,
    base: int,
    live: torch.Tensor | None = None,
    index_order: bool = False,
    out: torch.Tensor | None = None,
    threads: int = DEFAULT_THREADS,
) -> torch.Tensor:
    "Return the top-k selected entry ids for each row, padded with -1."
    if not index_order and k > max_supported_k():
        raise ValueError(
            f"Sparse top-k selection is built for k <= {max_supported_k()}; got k={k}. "
            f"The selection buffer is shared memory, 8 bytes per slot, alongside a "
            f"{_HIST_BYTES}-byte radix histogram."
        )
    mod = _get_sparse_topk_module(threads=threads)
    return mod.tq_sparse_topk_ids(scores, valid, int(k), int(base), live, bool(index_order), out)


def tq_sparse_index_plan(
    cu_seqlens_q: torch.Tensor,
    seq_lens: torch.Tensor,
    outs: list[torch.Tensor],
    *,
    num_tokens: int,
    page_size: int,
    k: int,
    group: int,
    held: torch.Tensor | None = None,
    threads: int = DEFAULT_THREADS,
) -> None:
    """Launch the step plan (:func:`tkv.runtime.sparse_index.plan_sparse_index`)."""
    mod = _get_sparse_topk_module(threads=threads)
    mod.tq_sparse_index_plan(
        cu_seqlens_q,
        seq_lens,
        held,
        list(outs),
        int(num_tokens),
        int(page_size),
        int(k),
        int(group),
    )


def tq_sparse_index_score(
    tensors: list[torch.Tensor | None],
    *,
    scale: float,
    rot: int,
    k: int,
    group: int,
    threads: int = DEFAULT_THREADS,
) -> None:
    """Launch the fused score-select (:func:`tkv.runtime.sparse_index.score_select`)."""
    mod = _get_sparse_topk_module(threads=threads)
    mod.tq_sparse_index_score(list(tensors), [float(scale)], [int(rot), int(k), int(group)])
