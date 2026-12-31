# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Launches the row matmul: the codec's basis changes of Q, fresh K/V and the attention output."

from __future__ import annotations

import os

import torch

from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home

ensure_cuda_home()

_ROWS_MM_CU = os.path.join(os.path.dirname(__file__), "_cuda_rows_matmul.cu")

_module_cache: dict[tuple, object] = {}

DTYPES = (torch.bfloat16, torch.float16)


def takes(k: int, n: int, dtype: torch.dtype) -> bool:
    "Whether the kernel multiplies by a ``(k, n)`` matrix: it moves whole 16-byte words of both."
    return dtype in DTYPES and k % 16 == 0 and n % 8 == 0 and 0 < k <= 512 and 0 < n <= 512


_CPP_HEADER = r"""
#include <torch/extension.h>
#include "_tkv_aux_host.h"
void tkv_rows_matmul_inproc(TkvRowsMmMeta* m, const void** k);
namespace {
const tkv_aux::RowsMmVariant& _rm_inproc() {
    static const tkv_aux::RowsMmVariant* v = [] {
        auto* c = new tkv_aux::RowsMmVariant;
        tkv_rows_matmul_inproc(&c->m, c->k);
        c->stubs = true;
        c->file = "tkv_rows_matmul (in process)";
        return c;
    }();
    return *v;
}
}  // namespace
void tkv_rows_matmul(torch::Tensor x, torch::Tensor w, torch::Tensor out,
                     c10::optional<torch::Tensor> gate, bool one_order) {
    tkv_aux::rows_matmul(_rm_inproc(), x, w, out, gate, one_order);
}
void tkv_rel_logits(torch::Tensor factors, torch::Tensor table, torch::Tensor out) {
    tkv_aux::rel_logits(_rm_inproc(), factors, table, out);
}
""".strip()


def _bind(path: str):
    from tkv.kernels import _devmod

    return _devmod.aux_variant("rows_matmul", path)


def _get_module(*, device_only: bool = False, in_process: bool = False):
    "Builds and returns the row matmul's module; it has no variant axis."
    builder, device = compile_kernel, {}
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind}
    return builder(
        **device,
        cu_path=_ROWS_MM_CU,
        cpp_header=_CPP_HEADER,
        exported_functions=["tkv_rows_matmul", "tkv_rel_logits"],
        cache_name="tkv_rows_matmul_v1",
        defines={},
        cache_dict=_module_cache,
        key=(),
        kernel_label="row matmul kernel",
        params_repr="(no variant axes)",
    )


def rows_matmul_cuda(
    x: torch.Tensor,
    w: torch.Tensor,
    out: torch.Tensor,
    gate: torch.Tensor | None = None,
    one_order: bool = False,
) -> torch.Tensor:
    """``out[t, h] = x[t, h] @ w`` (``w[h]`` when ``w`` is per head) in bf16 or fp16; ``out`` may be ``x``.

    With a ``gate`` of ``out``'s shape the product is multiplied by its sigmoid before the one rounding.
    ``one_order``: a row has the same bits whatever rows stand beside it.
    """
    _get_module().tkv_rows_matmul(x, w, out, gate, one_order)
    return out


def rel_logits_cuda(factors: torch.Tensor, table: torch.Tensor, out: torch.Tensor) -> torch.Tensor:
    "``out[t, h, d] = sum_k factors[t, h, k] * table[k, d]`` in fp32, fused, in rank order."
    _get_module().tkv_rel_logits(factors, table, out)
    return out
