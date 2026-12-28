# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Launches the prefill split-KV combine kernel."

from __future__ import annotations

import os

import torch

from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home

ensure_cuda_home()

_COMBINE_CU = os.path.join(os.path.dirname(__file__), "_cuda_prefill_split_combine.cu")

_module_cache: dict[tuple, object] = {}

#: CTA width. Threads stride the head dim, so the only constraint is
#: that it divide the warp size; 128 covers head_dim 64..512 with a
#: whole number of passes at 256 and 512.
DEFAULT_THREADS = 128
#: The width of a combine whose grid has no more rows than the device has
#: SMs (an MTP verify's few (token, head) rows): one CTA per row cannot fill
#: the device, so a row's time is the latency of its column chains, and
#: twice the threads halves the chains each one walks. Every build computes
#: the same arithmetic, so the width moves only the time.
WIDE_THREADS = 256
THREAD_WIDTHS = (DEFAULT_THREADS, WIDE_THREADS)

_SMS: dict[int, int] = {}


def _sm_count(device: torch.device) -> int:
    idx = device.index if device.index is not None else torch.cuda.current_device()
    n = _SMS.get(idx)
    if n is None:
        n = _SMS[idx] = int(torch.cuda.get_device_properties(idx).multi_processor_count)
    return n


def combine_threads(num_rows: int, sm_count: int) -> int:
    "Selects a CTA width based on row and SM counts."
    return WIDE_THREADS if 0 < int(num_rows) <= int(sm_count) else DEFAULT_THREADS


_CPP_HEADER = r"""
#include <torch/extension.h>
#include "_tkv_aux_host.h"
void tkv_split_combine_inproc(TkvCombineMeta* m, const void** k);
void tq_prefill_split_combine(
    torch::Tensor o_accum, torch::Tensor lse_accum, torch::Tensor out,
    c10::optional<torch::Tensor> lse_out, bool consume, c10::optional<torch::Tensor> sink) {
    static const tkv_aux::CombineVariant* v = [] {
        auto* c = new tkv_aux::CombineVariant;
        tkv_split_combine_inproc(&c->m, c->k);
        c->stubs = true;
        c->file = "tkv_prefill_split_combine (in process)";
        return c;
    }();
    tkv_aux::prefill_split_combine(*v, o_accum, lse_accum, out, lse_out, consume, sink);
}
""".strip()


def combine_cache_name(*, threads: int) -> str:
    """On-disk module name for one build of the combine kernel."""
    return f"tkv_prefill_split_combine_t{int(threads)}_v2"


def combine_defines(*, threads: int) -> dict:
    "Returns nvcc defines for the combine kernel."
    return {"TQ_COMBINE_THREADS": int(threads)}


def _bind(path: str):
    from tkv.kernels import _devmod

    return _devmod.aux_variant("split_combine", path)


def _get_module(
    *, threads: int = DEFAULT_THREADS, device_only: bool = False, in_process: bool = False
):
    "Builds and returns a combine kernel module."
    builder, device = compile_kernel, {}
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind}
    return builder(
        **device,
        cu_path=_COMBINE_CU,
        cpp_header=_CPP_HEADER,
        exported_functions=["tq_prefill_split_combine"],
        cache_name=combine_cache_name(threads=threads),
        defines=combine_defines(threads=threads),
        cache_dict=_module_cache,
        key=(threads,),
        kernel_label="prefill split-KV combine kernel",
        params_repr=f"threads={threads}",
    )


def prefill_split_combine(
    o_accum: torch.Tensor,  # (S, T, H, D) fp32
    lse_accum: torch.Tensor,  # (S, T, H)    fp32
    out: torch.Tensor,  # (T, H, D)    bf16, or fp32 for a partial again
    *,
    lse_out: torch.Tensor | None = None,  # (T, H) fp32
    threads: int | None = None,
    consume: bool = False,
    sink: torch.Tensor | None = None,  # (H,) or (T, H) fp32
) -> torch.Tensor:
    "Merges per-split attention partials into `out`, with a learnable `sink` as one more split that has no value. If `consume` is true, `o_accum` must be disposable scratch; its contents become undefined after the merge."
    if threads is None:
        threads = combine_threads(int(out.shape[0]) * int(out.shape[1]), _sm_count(out.device))
    _get_module(threads=threads).tq_prefill_split_combine(
        o_accum, lse_accum, out, lse_out, bool(consume), sink
    )
    return out


get_module = _get_module
