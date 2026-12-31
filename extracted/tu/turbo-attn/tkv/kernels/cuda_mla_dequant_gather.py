# SPDX-License-Identifier: Apache-2.0
"Loads the CUDA kernel for gathering and dequantizing MLA cache entries."

from __future__ import annotations

import os
import threading

import torch

from tkv.codec import TkvCodec
from tkv.core import packed_dim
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
)

ensure_cuda_home()

_GATHER_CU = os.path.join(os.path.dirname(__file__), "_cuda_mla_dequant_gather.cu")
_KERNELS_DIR = os.path.dirname(_GATHER_CU)

_cuda_module_cache: dict[tuple, object] = {}
_cuda_module_lock = threading.RLock()

_CPP_HEADER = r"""
#include <torch/extension.h>
#include <vector>
#include "_tkv_aux_host.h"
void tkv_mla_gather_inproc(TkvMlaGatherMeta* m, const void** k);
std::vector<torch::Tensor> tq_gather_and_dequant_mla(
    torch::Tensor src_cache, torch::Tensor block_table, torch::Tensor cu_seq_lens,
    torch::Tensor token_to_seq, c10::optional<torch::Tensor> seq_starts,
    torch::Tensor k_centroids, int64_t num_tokens, int64_t block_size) {
    static const tkv_aux::MlaGatherVariant* v = [] {
        auto* g = new tkv_aux::MlaGatherVariant;
        tkv_mla_gather_inproc(&g->m, g->k);
        g->stubs = true;
        g->file = "tkv_mla_dequant_gather (in process)";
        return g;
    }();
    return tkv_aux::gather_and_dequant_mla(*v, src_cache, block_table, cu_seq_lens,
                                           token_to_seq, seq_starts, k_centroids, num_tokens,
                                           block_size);
}
""".strip()


# Bump whenever the .cu source changes the compiled artifact shape
# (constants, function signature, smem layout) so stale .so files are
# not reused across versions.
_CACHE_SUFFIX = "v2"


def gather_cache_name(*, nope_head_dim: int, rope_head_dim: int, k_bit_width: int) -> str:
    """On-disk module name for one gather-dequant variant."""
    return (
        f"tkv_mla_dequant_gather_n{nope_head_dim}_r{rope_head_dim}_k{k_bit_width}_{_CACHE_SUFFIX}"
    )


def gather_defines(*, nope_head_dim: int, rope_head_dim: int, k_bit_width: int) -> dict[str, int]:
    """The geometry ``-D`` defines one gather-dequant variant compiles with."""
    return {
        "TQ_NOPE_HEAD_DIM": int(nope_head_dim),
        "TQ_ROPE_HEAD_DIM": int(rope_head_dim),
        "TQ_K_BIT_WIDTH": int(k_bit_width),
        "TQ_SLOT_BYTES": TkvCodec.shared_kv_slot_bytes(nope_head_dim, rope_head_dim, k_bit_width),
        "TQ_K_PACKED_DIM": packed_dim(k_bit_width, nope_head_dim),
    }


def _in_process_module(nope_head_dim: int, rope_head_dim: int, k_bit_width: int):
    "Loads the in-process gather-dequant CUDA extension."
    key = (nope_head_dim, rope_head_dim, k_bit_width, "in_process")
    with _cuda_module_lock:
        if key in _cuda_module_cache:
            return _cuda_module_cache[key]

    geometry = {
        "nope_head_dim": nope_head_dim,
        "rope_head_dim": rope_head_dim,
        "k_bit_width": k_bit_width,
    }
    cache_name = gather_cache_name(**geometry)
    from tkv.kernels._jit_baton import install_bounded_jit_baton

    cuda_source = open(_GATHER_CU).read()
    extra_cflags = _cflags(geometry, TORCH_CUDA_CXX_FLAG)
    _sources = {
        "cuda.cu": cuda_source,
        "main.cpp": _CPP_HEADER,
        "functions": repr(["tq_gather_and_dequant_mla"]),
    }
    _dir, _roots = plan_build(
        cache_name, src_dirs=[_KERNELS_DIR], sources=_sources, cflags=extra_cflags
    )
    require_jit_or_precompiled(
        cache_name,
        "MLA gather-dequant kernel",
        f"nope={nope_head_dim} rope={rope_head_dim} k_bw={k_bit_width}",
        directory=_dir,
    )
    install_bounded_jit_baton()
    with build_lock(_dir):
        mod = load_extension(
            name=cache_name,
            cpp_sources=[_CPP_HEADER],
            cuda_sources=[cuda_source],
            functions=["tq_gather_and_dequant_mla"],
            extra_include_paths=_roots,
            extra_cuda_cflags=extra_cflags,
            build_directory=_dir,
            verbose=False,
        )
        with _cuda_module_lock:
            _cuda_module_cache[key] = mod
        commit_build(
            cache_name, _dir, _roots, src_dirs=[_KERNELS_DIR], sources=_sources, cflags=extra_cflags
        )
    from tkv.kernels._jit_recipe import record_call

    record_call(
        f"{__name__}:_in_process_module",
        nope_head_dim=nope_head_dim,
        rope_head_dim=rope_head_dim,
        k_bit_width=k_bit_width,
    )
    return mod


def _cflags(geometry: dict, standard: str) -> list[str]:
    # The live device's arch on a boot, TORCH_CUDA_ARCH_LIST in a device-less
    # build (tkv/kernels/_jit_common.py, resolve_archs): asking torch.cuda
    # for a capability raised "Found no NVIDIA driver" in the share build, so
    # this module was compiled in-test on the leased card instead.
    return [
        "-O3",
        "--use_fast_math",
        *NVCC_DIAGNOSTIC_FLAGS,
        *gencode_flags(),
        standard,
        *(f"-D{name}={value}" for name, value in gather_defines(**geometry).items()),
        *BINDING_CFLAGS,
    ]


def _compile_device(cache_name: str, cflags: list[str], params_repr: str) -> str:
    """The device-only module ``<cache_name>_dev``'s fatbin path."""
    from tkv.kernels import _devmod

    return _devmod.compile_device_unit(
        f"{cache_name}_dev",
        cu_path=_GATHER_CU,
        cflags=cflags,
        kernel_label="MLA gather-dequant kernel",
        params_repr=params_repr,
        src_dirs=[_KERNELS_DIR],
    )


def _device_fatbin(nope_head_dim: int, rope_head_dim: int, k_bit_width: int) -> str:
    geometry = {
        "nope_head_dim": nope_head_dim,
        "rope_head_dim": rope_head_dim,
        "k_bit_width": k_bit_width,
    }
    return _compile_device(
        gather_cache_name(**geometry),
        _cflags(geometry, "-std=c++17"),
        f"nope={nope_head_dim} rope={rope_head_dim} k_bw={k_bit_width}",
    )


def _get_module(nope_head_dim: int, rope_head_dim: int, k_bit_width: int):
    "Loads the MLA gather-dequant kernel for the auxiliary launch pipeline."
    key = (nope_head_dim, rope_head_dim, k_bit_width)
    with _cuda_module_lock:
        if key in _cuda_module_cache:
            return _cuda_module_cache[key]
    path = _device_fatbin(nope_head_dim, rope_head_dim, k_bit_width)
    from tkv.kernels import _devmod
    from tkv.kernels._jit_recipe import record_call

    record_call(
        f"{__name__}:_get_module",
        nope_head_dim=nope_head_dim,
        rope_head_dim=rope_head_dim,
        k_bit_width=k_bit_width,
    )
    if not os.path.isfile(path):
        # A planned build compiled nothing here (a bake plan, another shard's
        # module): nothing to bind, but its launch pipeline is planned too.
        import types

        _devmod.aux_host()
        return types.SimpleNamespace()
    mod = _devmod.aux_variant("mla_gather", path)
    with _cuda_module_lock:
        _cuda_module_cache[key] = mod
    return mod


def tq_gather_and_dequant_mla(
    src_cache: torch.Tensor,  # [n_blocks, block_size, slot_bytes] uint8
    dst: torch.Tensor,  # [>= num_tokens, kv_lora_rank + qk_rope] bf16
    block_table: torch.Tensor,  # [batch, max_blocks] int32
    cu_seq_lens: torch.Tensor,  # [batch+1] int32
    token_to_seq: torch.Tensor,  # [num_tokens] int32
    num_tokens: int,
    codec,  # TkvCodec
    seq_starts: torch.Tensor | None = None,  # [batch] int32 or None
) -> None:
    "Gathers and dequantizes cached MLA entries into the workspace."
    # ── Contract checks mirror the Python reference ────────────────────
    assert src_cache.dim() == 3 and src_cache.dtype == torch.uint8, (
        f"src_cache must be [n_blocks, block_size, slot_bytes] uint8, "
        f"got shape={tuple(src_cache.shape)} dtype={src_cache.dtype}"
    )
    # The workspace is in the model's dtype: bf16, or fp16 on an fp16 / AWQ
    # deployment. The NoPE block is cast once from fp32 to it.
    assert dst.dtype in (torch.bfloat16, torch.float16), (
        f"dst must be bfloat16 or float16, got {dst.dtype}"
    )
    assert dst.dim() == 2, f"dst must be 2D, got {tuple(dst.shape)}"

    kv_lora_rank = int(codec._nope_dim)
    qk_rope_head_dim = int(codec.rope_head_dim)
    head_dim = kv_lora_rank + qk_rope_head_dim
    assert dst.shape[-1] == head_dim, (
        f"dst last dim {dst.shape[-1]} != kv_lora_rank+rope {head_dim}"
    )
    assert dst.shape[0] >= num_tokens, f"dst rows {dst.shape[0]} < num_tokens {num_tokens}"
    if num_tokens == 0:
        return

    _, block_size, slot_bytes = src_cache.shape
    k_bw = int(codec._k_bw)
    layout = codec.shared_kv_slot_layout()
    k_pd, expected_slot_bytes = layout.k_packed_dim, layout.slot_bytes
    assert slot_bytes == expected_slot_bytes, (
        f"slot_bytes {slot_bytes} != expected {expected_slot_bytes}; "
        f"cache layout drift (k_pd={k_pd} rope={qk_rope_head_dim})"
    )

    # ── Normalise indexing tensors to int32 on src device ──────────────
    device = src_cache.device
    bt = block_table.to(device=device, dtype=torch.int32)
    cu = cu_seq_lens.to(device=device, dtype=torch.int32)
    t2s = token_to_seq.to(device=device, dtype=torch.int32)[:num_tokens]
    ss = None
    if seq_starts is not None:
        ss = seq_starts.to(device=device, dtype=torch.int32)

    # ── Launch the CUDA gather-dequant ─────────────────────────────────
    mod = _get_module(kv_lora_rank, qk_rope_head_dim, k_bw)
    # Kernel expects centroids in fp32 on-device.
    k_centroids = codec.k_centroids.to(device=device, dtype=torch.float32)
    nope_rot, rope_out = mod.tq_gather_and_dequant_mla(
        src_cache,
        bt,
        cu,
        t2s,
        ss,
        k_centroids,
        int(num_tokens),
        int(block_size),
    )
    # nope_rot: [N, nope_dim] fp32, rotated space, pre-scaled by norm
    # rope_out: [N, rope_dim] bf16

    # ── Python tail: apply R_inv + per-channel scale, cast bf16, write ─
    # Mirror of ``dequantize(..., per_channel_scale=...)`` in core.py:284.
    k_R_inv = codec.k_R_inv.to(device=device, dtype=torch.float32)
    # NOTE: the codec's dequantize() does `(centroids @ R_inv) * norm`,
    # and we fold norm into nope_rot in the kernel, so here we just apply
    # R_inv + per_channel_scale.
    nope_orig = torch.matmul(nope_rot, k_R_inv)
    pcs = codec.k_per_channel_scale.to(device=device, dtype=torch.float32)
    # per_channel_scale has length padded_dim == nope_dim for power-of-two
    # NoPE (V2-Lite 512 → padded 512). Slice just in case padded_dim>nope.
    nope_orig = nope_orig * pcs[:kv_lora_rank]
    dst_view = dst[:num_tokens]
    dst_view[:, :kv_lora_rank].copy_(nope_orig.to(dst.dtype))
    dst_view[:, kv_lora_rank:].copy_(rope_out)
