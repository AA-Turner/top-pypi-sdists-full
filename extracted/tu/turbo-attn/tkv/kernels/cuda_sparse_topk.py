# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Sparse-indexer selection kernels."

from __future__ import annotations

import functools
import os
import re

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
#include "_tkv_aux_host.h"
void tkv_sparse_topk_inproc(TkvTopkMeta* m, const void** k);
namespace {
const tkv_aux::TopkVariant& _st_inproc() {
    static const tkv_aux::TopkVariant* v = [] {
        auto* t = new tkv_aux::TopkVariant;
        tkv_sparse_topk_inproc(&t->m, t->k);
        t->stubs = true;
        t->file = "tkv_sparse_topk (in process)";
        return t;
    }();
    return *v;
}
}  // namespace
torch::Tensor tq_sparse_topk_ids(torch::Tensor scores, c10::optional<torch::Tensor> valid,
                                 int64_t k, int64_t base, c10::optional<torch::Tensor> live,
                                 bool index_order, c10::optional<torch::Tensor> out) {
    return tkv_aux::sparse_topk_ids(_st_inproc(), scores, valid, k, base, live, index_order, out);
}
void tq_sparse_index_plan(torch::Tensor cu_seqlens_q, torch::Tensor seq_lens,
                          c10::optional<torch::Tensor> held, std::vector<torch::Tensor> outs,
                          int64_t num_tokens, int64_t page_size, int64_t k, int64_t group) {
    tkv_aux::sparse_index_plan(_st_inproc(), cu_seqlens_q, seq_lens, held, outs, num_tokens,
                               page_size, k, group);
}
void tq_sparse_index_score(std::vector<c10::optional<torch::Tensor>> tensors,
                           std::vector<double> floats, std::vector<int64_t> ints) {
    tkv_aux::sparse_index_score(_st_inproc(), tensors, floats, ints);
}
void tq_sparse_index_key_store(std::vector<c10::optional<torch::Tensor>> tensors,
                               std::vector<int64_t> ints) {
    tkv_aux::sparse_index_key_store(_st_inproc(), tensors, ints);
}
void tq_build_union_pages(torch::Tensor selected_ids, torch::Tensor block_table,
                          torch::Tensor seq_len, torch::Tensor union_pages,
                          torch::Tensor page_token_mask, torch::Tensor indptr,
                          torch::Tensor last_page_len, torch::Tensor num_union,
                          int64_t page_size) {
    tkv_aux::build_union_pages(_st_inproc(), selected_ids, block_table, seq_len, union_pages,
                               page_token_mask, indptr, last_page_len, num_union, page_size);
}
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


_GLOBAL_KERNEL = re.compile(r"__global__\s+(?:__launch_bounds__\([^)]*\)\s+)?void\s+(\w+)")


def kernel_names(source: str) -> tuple[str, ...]:
    """The ``__global__`` kernels a source defines, sorted."""
    return tuple(sorted(set(_GLOBAL_KERNEL.findall(source))))


def source_digest(cu_path: str = _SPARSE_TOPK_CU) -> str:
    """Hash the module source, included headers and kernel list for cache lookup."""
    with open(cu_path, encoding="utf-8") as fh:
        source = fh.read()
    from tkv.kernels import _jit_publish as publish

    return publish.content_key(
        generation="",
        sources={"module.cu": source, "kernels": "\n".join(kernel_names(source))},
        cflags=[],
        src_dirs=[os.path.dirname(cu_path)],
    )[:12]


_source_digest = functools.cache(source_digest)


def sparse_topk_cache_name(*, threads: int) -> str:
    """On-disk module name for one build of the selection kernel: its content digest is in the name."""
    return f"tkv_sparse_topk_t{int(threads)}_c{_source_digest()}"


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
            "tq_sparse_index_key_store",
            "tq_build_union_pages",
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
    key_group: int = 32,
    unit: int = 1,
    map_block: int = 1,
    round_bf16: bool = False,
    key_pos_stride: int = 1,
    threads: int = DEFAULT_THREADS,
) -> None:
    """Launch the fused score-select (:func:`tkv.runtime.sparse_index.score_select`)."""
    mod = _get_sparse_topk_module(threads=threads)
    mod.tq_sparse_index_score(
        list(tensors),
        [float(scale)],
        [
            int(rot),
            int(k),
            int(group),
            int(key_group),
            int(unit),
            int(map_block),
            int(round_bf16),
            int(key_pos_stride),
        ],
    )


def tq_sparse_index_key_store(
    tensors: list[torch.Tensor | None],
    *,
    rot: int,
    rope_bf16: bool,
    eps_bits: int | None = None,
    threads: int = DEFAULT_THREADS,
) -> None:
    """Launch the int8 index-key store (:func:`tkv.runtime.sparse_index.store_index_keys`)."""
    mod = _get_sparse_topk_module(threads=threads)
    ints = [int(rot), int(rope_bf16)]
    if eps_bits is not None:
        ints.append(int(eps_bits))
    mod.tq_sparse_index_key_store(list(tensors), ints)


def tq_build_union_pages(
    selected_ids: torch.Tensor,
    block_table: torch.Tensor,
    seq_len: torch.Tensor,
    union_pages: torch.Tensor,
    page_token_mask: torch.Tensor,
    indptr: torch.Tensor,
    last_page_len: torch.Tensor,
    num_union: torch.Tensor,
    *,
    page_size: int,
    threads: int = DEFAULT_THREADS,
) -> None:
    """Launch the union-page builder (:func:`tkv.runtime.sparse_index.build_union_pages`)."""
    mod = _get_sparse_topk_module(threads=threads)
    mod.tq_build_union_pages(
        selected_ids,
        block_table,
        seq_len,
        union_pages,
        page_token_mask,
        indptr,
        last_page_len,
        num_union,
        int(page_size),
    )
