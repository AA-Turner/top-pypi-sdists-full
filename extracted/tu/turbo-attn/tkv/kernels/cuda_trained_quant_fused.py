# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Fused CUDA kernels for quantized latent preparation and indexer queries."

from __future__ import annotations

import os
import threading

import torch

from tkv.kernels._jit_baton import install_bounded_jit_baton
from tkv.kernels._jit_common import (
    BINDING_CFLAGS,
    NVCC_DIAGNOSTIC_FLAGS,
    TORCH_CUDA_CXX_FLAG,
    build_lock,
    commit_build,
    ensure_cuda_home,
    gencode_flags,
    load_extension,
    plan_build,
    require_jit_or_precompiled,
    require_nvcc_header_deps,
)
from tkv.kernels._jit_recipe import record_call
from tkv.kernels.turbo_attn_decode_latent_mqa import latent_slot_bytes, latent_slot_layout

ensure_cuda_home()

_KERNEL_DIR = os.path.dirname(__file__)
POOLED_COMPRESS_STORE_CU = os.path.join(_KERNEL_DIR, "_cuda_pooled_compress_store.cu")
ROPE_HADAMARD_FP4_CU = os.path.join(_KERNEL_DIR, "_cuda_rope_hadamard_fp4.cu")

#: nvcc flags both fused builds share. ``--use_fast_math`` is absent by
#: design; the three that replace it are stated rather than left to the
#: toolchain default so a future default flip cannot silently re-approximate
#: the round trips.
NVCC_NUMERIC_FLAGS = ["-O3", TORCH_CUDA_CXX_FLAG, "-ftz=false", "-prec-div=true", "-prec-sqrt=true"]

_module_cache: dict[tuple, object] = {}
_module_lock = threading.RLock()

_POOLED_COMPRESS_STORE_CPP = """
#include <torch/extension.h>
#include "_tkv_aux_host.h"
void tkv_pooled_cs_inproc(TkvPooledMeta* m, const void** k);
void fused_pooled_compress_store(
    torch::Tensor pool_kv, torch::Tensor pool_score, torch::Tensor norm_weight,
    torch::Tensor cos_table, torch::Tensor sin_table, torch::Tensor entry_pos,
    torch::Tensor dst_row, torch::Tensor dst_slot, torch::Tensor valid,
    torch::Tensor store, double eps) {
    static const tkv_aux::PooledVariant* v = [] {
        auto* p = new tkv_aux::PooledVariant;
        tkv_pooled_cs_inproc(&p->m, p->k);
        p->stubs = true;
        p->file = "tkv_pooled_compress_store (in process)";
        return p;
    }();
    tkv_aux::pooled_compress_store(*v, pool_kv, pool_score, norm_weight, cos_table, sin_table,
                                   entry_pos, dst_row, dst_slot, valid, store, eps);
}
""".strip()

_ROPE_HADAMARD_FP4_CPP = """
#include <torch/extension.h>
#include "_tkv_aux_host.h"
void tkv_rhfp4_inproc(TkvRhfp4Meta* m, const void** k);
void fused_rope_hadamard_fp4(
    torch::Tensor q, torch::Tensor cos_table, torch::Tensor sin_table,
    torch::Tensor positions, torch::Tensor out) {
    static const tkv_aux::Rhfp4Variant* v = [] {
        auto* r = new tkv_aux::Rhfp4Variant;
        tkv_rhfp4_inproc(&r->m, r->k);
        r->stubs = true;
        r->file = "tkv_rope_hadamard_fp4 (in process)";
        return r;
    }();
    tkv_aux::rope_hadamard_fp4(*v, q, cos_table, sin_table, positions, out);
}
""".strip()


def pooled_compress_store_defines(
    *, width: int, rope: int, group: int, span: int
) -> dict[str, int]:
    "Compiler definitions for a compressed-stream geometry."
    _, scale_off, rope_off, _ = latent_slot_layout(width, rope, group)
    return {
        "POOLED_WIDTH": int(width),
        "POOLED_ROPE": int(rope),
        "POOLED_GROUP": int(group),
        "POOLED_SPAN": int(span),
        "POOLED_SCALE_OFF": int(scale_off),
        "POOLED_ROPE_OFF": int(rope_off),
        "POOLED_SLOT_BYTES": latent_slot_bytes(width, rope, group),
    }


def pooled_compress_store_cache_name(*, width: int, rope: int, group: int, span: int) -> str:
    """On-disk module name for one compressed-stream build."""
    return f"tkv_pooled_compress_store_w{width}_r{rope}_g{group}_s{span}"


def rope_hadamard_fp4_defines(
    *, head_dim: int, rope: int, fp4_group: int, bf16: bool
) -> dict[str, int]:
    """``-D`` set for one indexer-query geometry."""
    return {
        "RHFP4_DIM": int(head_dim),
        "RHFP4_ROPE": int(rope),
        "RHFP4_GROUP": int(fp4_group),
        "RHFP4_BF16": int(bool(bf16)),
    }


def rope_hadamard_fp4_cache_name(*, head_dim: int, rope: int, fp4_group: int, bf16: bool) -> str:
    """On-disk module name for one indexer-query build."""
    return f"tkv_rope_hadamard_fp4_d{head_dim}_r{rope}_g{fp4_group}_b{int(bf16)}"


def _flags(defines: dict, standard: str) -> list[str]:
    numeric = [standard if f == TORCH_CUDA_CXX_FLAG else f for f in NVCC_NUMERIC_FLAGS]
    flags = [*numeric, *NVCC_DIAGNOSTIC_FLAGS, *gencode_flags(), *BINDING_CFLAGS]
    return flags + [f"-D{k}={v}" for k, v in sorted(defines.items())]


def _in_process(*, cu_path: str, cpp_header: str, function: str, cache_name: str, defines: dict):
    "Build or retrieve the in-process CUDA extension for a unit."
    key = (cache_name, tuple(sorted(defines.items())), "in_process")
    with _module_lock:
        if key in _module_cache:
            return _module_cache[key]
    require_nvcc_header_deps()
    with open(cu_path) as f:
        cuda_source = f.read()
    flags = _flags(defines, TORCH_CUDA_CXX_FLAG)
    _sources = {"cuda.cu": cuda_source, "main.cpp": cpp_header, "functions": repr([function])}
    _dir, _roots = plan_build(cache_name, src_dirs=[_KERNEL_DIR], sources=_sources, cflags=flags)
    require_jit_or_precompiled(
        cache_name, "trained-quant fused kernel", repr(sorted(defines.items())), directory=_dir
    )
    install_bounded_jit_baton()
    with build_lock(_dir):
        module = load_extension(
            name=cache_name,
            cpp_sources=[cpp_header],
            cuda_sources=[cuda_source],
            functions=[function],
            extra_include_paths=_roots,
            extra_cuda_cflags=flags,
            build_directory=_dir,
            verbose=False,
        )
        commit_build(
            cache_name, _dir, _roots, src_dirs=[_KERNEL_DIR], sources=_sources, cflags=flags
        )
    with _module_lock:
        _module_cache[key] = module
    return module


def _device_fatbin(*, cu_path: str, cache_name: str, defines: dict) -> str:
    """The device-only module ``<cache_name>_dev``'s fatbin path."""
    from tkv.kernels import _devmod

    return _devmod.compile_device_unit(
        f"{cache_name}_dev",
        cu_path=cu_path,
        cflags=_flags(defines, "-std=c++17"),
        kernel_label="trained-quant fused kernel",
        params_repr=repr(sorted(defines.items())),
        src_dirs=[_KERNEL_DIR],
    )


def _build(
    *,
    cu_path: str,
    kind: str,
    cache_name: str,
    defines: dict,
    recipe: tuple[str, dict],
) -> object:
    "Build or retrieve a unit's auxiliary launch module."
    key = (cache_name, tuple(sorted(defines.items())))
    with _module_lock:
        if key in _module_cache:
            return _module_cache[key]
    from tkv.kernels import _devmod

    path = _device_fatbin(cu_path=cu_path, cache_name=cache_name, defines=defines)
    record_call(recipe[0], **recipe[1])
    if not os.path.isfile(path):
        # A planned build compiled nothing here (a bake plan, another shard's
        # module): nothing to bind, but its launch pipeline is planned too.
        import types

        _devmod.aux_host()
        return types.SimpleNamespace()
    module = _devmod.aux_variant(kind, path)
    with _module_lock:
        _module_cache[key] = module
    return module


def _pooled_compress_store_unit(*, width: int, rope: int, group: int, span: int) -> dict:
    return {
        "cu_path": POOLED_COMPRESS_STORE_CU,
        "cache_name": pooled_compress_store_cache_name(
            width=width, rope=rope, group=group, span=span
        ),
        "defines": pooled_compress_store_defines(width=width, rope=rope, group=group, span=span),
    }


def _rope_hadamard_fp4_unit(*, head_dim: int, rope: int, fp4_group: int, bf16: bool) -> dict:
    return {
        "cu_path": ROPE_HADAMARD_FP4_CU,
        "cache_name": rope_hadamard_fp4_cache_name(
            head_dim=head_dim, rope=rope, fp4_group=fp4_group, bf16=bf16
        ),
        "defines": rope_hadamard_fp4_defines(
            head_dim=head_dim, rope=rope, fp4_group=fp4_group, bf16=bf16
        ),
    }


def _pooled_compress_store_module(*, width: int, rope: int, group: int, span: int) -> object:
    return _build(
        **_pooled_compress_store_unit(width=width, rope=rope, group=group, span=span),
        kind="pooled_compress_store",
        recipe=(
            f"{__name__}:_pooled_compress_store_module",
            {"width": width, "rope": rope, "group": group, "span": span},
        ),
    )


def _rope_hadamard_fp4_module(*, head_dim: int, rope: int, fp4_group: int, bf16: bool) -> object:
    return _build(
        **_rope_hadamard_fp4_unit(head_dim=head_dim, rope=rope, fp4_group=fp4_group, bf16=bf16),
        kind="rope_hadamard_fp4",
        recipe=(
            f"{__name__}:_rope_hadamard_fp4_module",
            {"head_dim": head_dim, "rope": rope, "fp4_group": fp4_group, "bf16": bool(bf16)},
        ),
    )


def _pooled_compress_store_in_process(*, width: int, rope: int, group: int, span: int) -> object:
    module = _in_process(
        **_pooled_compress_store_unit(width=width, rope=rope, group=group, span=span),
        cpp_header=_POOLED_COMPRESS_STORE_CPP,
        function="fused_pooled_compress_store",
    )
    record_call(
        f"{__name__}:_pooled_compress_store_in_process",
        width=width,
        rope=rope,
        group=group,
        span=span,
    )
    return module


def _rope_hadamard_fp4_in_process(
    *, head_dim: int, rope: int, fp4_group: int, bf16: bool
) -> object:
    module = _in_process(
        **_rope_hadamard_fp4_unit(head_dim=head_dim, rope=rope, fp4_group=fp4_group, bf16=bf16),
        cpp_header=_ROPE_HADAMARD_FP4_CPP,
        function="fused_rope_hadamard_fp4",
    )
    record_call(
        f"{__name__}:_rope_hadamard_fp4_in_process",
        head_dim=head_dim,
        rope=rope,
        fp4_group=fp4_group,
        bf16=bool(bf16),
    )
    return module


def fused_pooled_compress_store(
    pool_kv: torch.Tensor,
    pool_score: torch.Tensor,
    norm_weight: torch.Tensor,
    cos_table: torch.Tensor,
    sin_table: torch.Tensor,
    entry_pos: torch.Tensor,
    dst_row: torch.Tensor,
    dst_slot: torch.Tensor,
    valid: torch.Tensor,
    store: torch.Tensor,
    *,
    rope_head_dim: int,
    group: int,
    eps: float,
) -> None:
    "Pool, normalize, rotate, quantize, and pack stream entries."
    module = _pooled_compress_store_module(
        width=pool_kv.shape[-1],
        rope=int(rope_head_dim),
        group=int(group),
        span=pool_kv.shape[1],
    )
    module.fused_pooled_compress_store(
        pool_kv.contiguous(),
        pool_score.contiguous(),
        norm_weight.contiguous(),
        cos_table.contiguous(),
        sin_table.contiguous(),
        entry_pos.contiguous(),
        dst_row.contiguous(),
        dst_slot.contiguous(),
        valid.contiguous(),
        store,
        float(eps),
    )


def fused_rope_hadamard_fp4(
    q: torch.Tensor,
    cos_table: torch.Tensor,
    sin_table: torch.Tensor,
    positions: torch.Tensor,
    *,
    rope_head_dim: int,
    fp4_group: int,
    out: torch.Tensor | None = None,
) -> torch.Tensor:
    "Rotate, Hadamard-transform, and quantize an indexer query."
    module = _rope_hadamard_fp4_module(
        head_dim=q.shape[-1],
        rope=int(rope_head_dim),
        fp4_group=int(fp4_group),
        bf16=q.dtype is torch.bfloat16,
    )
    q = q.contiguous()
    if out is None:
        out = torch.empty_like(q)
    module.fused_rope_hadamard_fp4(
        q, cos_table.contiguous(), sin_table.contiguous(), positions.contiguous(), out
    )
    return out
