# SPDX-License-Identifier: Apache-2.0
"Launcher for the pure-CUDA HMMA paged BF16/FP16/FP8 varlen prefill kernel."

from __future__ import annotations

import os

import torch

from tkv.kernels import cuda_prefill_split_combine
from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home
from tkv.kernels.cuda.prefill.arch_support import prefill_arch_refusal, prefill_arch_supported
from tkv.kernels.cuda.prefill.split_scratch import get_split_scratch
from tkv.kernels.cuda.prefill.tree_mask import tree_mask_3d
from tkv.rel_bias import RelBias, is_logits_form, prepare_rel_bias, require_rel_bias_alone

ensure_cuda_home()

_CU_PATH = os.path.join(os.path.dirname(__file__), "_turbo_attn_bf16_paged.cu")

SUPPORTED_HEAD_DIMS: tuple[int, ...] = (64, 128, 256, 512)

# KV format codes matching BF16_KV_FMT in _turbo_attn_bf16_paged.cu.
KV_FMT_BF16 = 0
KV_FMT_FP16 = 1
KV_FMT_FP8_E4M3 = 2

_DTYPE_TO_KV_FMT = {
    torch.bfloat16: KV_FMT_BF16,
    torch.float16: KV_FMT_FP16,
}
if hasattr(torch, "float8_e4m3fn"):
    _DTYPE_TO_KV_FMT[torch.float8_e4m3fn] = KV_FMT_FP8_E4M3

_CPP_HEADER = r"""
#include <torch/extension.h>
void bf16_paged_prefill_forward(
    torch::Tensor q, torch::Tensor k, torch::Tensor v,
    c10::optional<torch::Tensor> block_table, torch::Tensor cu_q, torch::Tensor cu_k,
    torch::Tensor out, c10::optional<torch::Tensor> lse, double softmax_scale, bool causal,
    int64_t window_left, int64_t window_right, c10::optional<torch::Tensor> sink,
    c10::optional<torch::Tensor> ancestor_mask, int64_t num_splits,
    c10::optional<torch::Tensor> o_accum, c10::optional<torch::Tensor> lse_accum, double softcap,
    c10::optional<torch::Tensor> alibi_slopes, c10::optional<torch::Tensor> rel_r,
    c10::optional<torch::Tensor> rel_p, double k_scale, double v_scale);
""".strip()

_module_cache: dict[tuple, object] = {}


def default_tile(head_dim: int) -> tuple[int, int]:
    """Return ``(tile_m, tile_n)`` for a supported head_dim.

    ``(64, 64)`` for D in {64, 128} and ``(64, 32)`` for D=256 use 48 KB SMEM
    and 4 warps (128 threads/CTA), fitting 2 independent CTAs per SM on sm_89
    and sm_120a so CTA 0's softmax/sync overlaps with CTA 1's HMMA pipe.
    """
    if head_dim >= 256:
        return (64, 32)
    return (64, 64)


def bf16_paged_prefill_supported(
    *,
    head_dim: int,
    kv_dtype: torch.dtype,
    device: torch.device,
) -> bool:
    """Return whether this pure-CUDA kernel serves the requested shape and device."""
    if head_dim not in SUPPORTED_HEAD_DIMS:
        return False
    if kv_dtype not in _DTYPE_TO_KV_FMT:
        return False
    if device.type != "cuda":
        return False
    major, _ = torch.cuda.get_device_capability(device)
    return prefill_arch_supported(major)


def _get_module(
    *,
    head_dim: int,
    kv_fmt: int = KV_FMT_BF16,
    tile_m: int | None = None,
    tile_n: int | None = None,
    softcap: bool = False,
    alibi: bool = False,
    relbias_mode: int = 0,
):
    if head_dim not in SUPPORTED_HEAD_DIMS:
        raise ValueError(
            f"bf16_paged_prefill: unsupported head_dim={head_dim} "
            f"(supported: {SUPPORTED_HEAD_DIMS})"
        )
    if tile_m is None or tile_n is None:
        dm, dn = default_tile(head_dim)
        tile_m = dm if tile_m is None else int(tile_m)
        tile_n = dn if tile_n is None else int(tile_n)
    sc = int(bool(softcap))
    al = int(bool(alibi))
    rb = int(relbias_mode)
    key = (int(head_dim), int(kv_fmt), int(tile_m), int(tile_n), sc, al, rb)
    suffix = ""
    if sc:
        suffix += "_sc"
    if al:
        suffix += "_al"
    if rb:
        suffix += f"_rb{rb}"
    cache_name = f"tkv_bf16_paged_d{head_dim}_f{kv_fmt}_m{tile_m}_n{tile_n}{suffix}_v1"
    defines = {
        "BF16_HEAD_DIM": int(head_dim),
        "BF16_KV_FMT": int(kv_fmt),
        "BF16_TILE_M": int(tile_m),
        "BF16_TILE_N": int(tile_n),
        "BF16_SOFTCAP": sc,
        "BF16_ALIBI": al,
        "BF16_RELBIAS": rb,
    }
    return compile_kernel(
        cu_path=_CU_PATH,
        cpp_header=_CPP_HEADER,
        exported_functions=["bf16_paged_prefill_forward"],
        cache_name=cache_name,
        defines=defines,
        cache_dict=_module_cache,
        key=key,
        kernel_label="pure-CUDA HMMA paged BF16 prefill kernel",
        params_repr=(
            f"D={head_dim}, fmt={kv_fmt}, tile=({tile_m},{tile_n}), "
            f"softcap={sc}, alibi={al}, relbias={rb}"
        ),
    )


def bf16_paged_prefill(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    cu_seqlens_q: torch.Tensor,
    cu_seqlens_k: torch.Tensor,
    block_table: torch.Tensor | None = None,
    softmax_scale: float | None = None,
    causal: bool = True,
    window_size_left: int | None = None,
    window_size_right: int | None = None,
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    rel_bias: RelBias | None = None,
    attn_sink: torch.Tensor | None = None,
    ancestor_mask: torch.Tensor | None = None,
    num_splits: int = 1,
    out: torch.Tensor | None = None,
    lse_out: torch.Tensor | None = None,
    return_lse: bool = False,
    k_scale: float = 1.0,
    v_scale: float = 1.0,
    tile_m: int | None = None,
    tile_n: int | None = None,
) -> torch.Tensor | tuple[torch.Tensor, torch.Tensor]:
    """Run pure-CUDA HMMA paged or unpaged varlen BF16/FP16/FP8 prefill attention.

    Shapes:
      * ``q``: ``(total_q, H_q, D)`` bf16 or fp16
      * ``k``, ``v``: paged ``(num_pages, page_size, H_kv, D)`` (may be strided
        views of a fused ``[K|V]`` slab) or unpaged ``(total_k, H_kv, D)``
      * ``block_table``: ``(B, max_pages)`` int32 for paged, or ``None`` for unpaged
      * ``cu_seqlens_q``, ``cu_seqlens_k``: ``(B + 1,)`` int32
    """
    if not q.is_cuda:
        raise ValueError("bf16_paged_prefill requires CUDA tensors")
    cap = torch.cuda.get_device_capability(q.device)
    if not prefill_arch_supported(cap[0]):
        raise RuntimeError(prefill_arch_refusal(cap, what="bf16_paged_prefill"))

    head_dim = int(q.shape[-1])
    if head_dim not in SUPPORTED_HEAD_DIMS:
        raise ValueError(
            f"bf16_paged_prefill: unsupported head_dim={head_dim} "
            f"(supported: {SUPPORTED_HEAD_DIMS})"
        )
    kv_fmt = _DTYPE_TO_KV_FMT.get(k.dtype)
    if kv_fmt is None or k.dtype != v.dtype:
        raise ValueError(f"bf16_paged_prefill: unsupported KV dtypes k={k.dtype}, v={v.dtype}")
    if kv_fmt == KV_FMT_FP8_E4M3 and q.dtype != torch.bfloat16:
        raise ValueError("bf16_paged_prefill: FP8 KV requires bfloat16 Q")
    if kv_fmt in (KV_FMT_BF16, KV_FMT_FP16) and q.dtype != k.dtype:
        raise ValueError(f"bf16_paged_prefill: Q dtype ({q.dtype}) must match KV dtype ({k.dtype})")

    require_rel_bias_alone(
        rel_bias,
        softcap=float(softcap or 0.0),
        alibi_slopes=alibi_slopes,
        fn_name="bf16_paged_prefill",
    )

    total_q, num_q_heads, _ = q.shape
    scale = float(softmax_scale) if softmax_scale is not None else (head_dim**-0.5)
    wsl = -1 if window_size_left is None else int(window_size_left)
    wsr = -1 if window_size_right is None else int(window_size_right)
    sc_val = float(softcap or 0.0)

    cu_q_i32 = (
        cu_seqlens_q
        if (cu_seqlens_q.dtype == torch.int32 and cu_seqlens_q.is_contiguous())
        else cu_seqlens_q.to(device=q.device, dtype=torch.int32).contiguous()
    )
    cu_k_i32 = (
        cu_seqlens_k
        if (cu_seqlens_k.dtype == torch.int32 and cu_seqlens_k.is_contiguous())
        else cu_seqlens_k.to(device=q.device, dtype=torch.int32).contiguous()
    )
    bt_i32 = None
    if block_table is not None:
        bt_i32 = (
            block_table
            if (block_table.dtype == torch.int32 and block_table.device == q.device)
            else block_table.to(device=q.device, dtype=torch.int32)
        )

    alibi_f32 = None
    if alibi_slopes is not None:
        alibi_f32 = (
            alibi_slopes
            if (
                alibi_slopes.dtype == torch.float32
                and alibi_slopes.device == q.device
                and alibi_slopes.is_contiguous()
            )
            else alibi_slopes.to(device=q.device, dtype=torch.float32).contiguous()
        )

    rel_r = None
    rel_p = None
    relbias_mode = 0
    if rel_bias is not None:
        prepared = prepare_rel_bias(
            rel_bias,
            num_tokens=int(total_q),
            num_qo_heads=int(num_q_heads),
            device=q.device,
            fn_name="bf16_paged_prefill",
            allow_logits=True,
        )
        if is_logits_form(prepared):
            relbias_mode = 2
            rel_r = prepared.factors.contiguous()
        else:
            relbias_mode = 1
            rel_r = prepared.factors.contiguous()
            rel_p = prepared.table.contiguous()

    sink_f32 = None
    if attn_sink is not None:
        sink_f32 = (
            attn_sink
            if (
                attn_sink.dtype == torch.float32
                and attn_sink.device == q.device
                and attn_sink.is_contiguous()
            )
            else attn_sink.to(device=q.device, dtype=torch.float32).contiguous()
        )

    anc_i32 = None
    if ancestor_mask is not None:
        anc_i32 = (
            tree_mask_3d(ancestor_mask, num_seqs=int(cu_q_i32.shape[0]) - 1)
            .to(device=q.device, dtype=torch.int32)
            .contiguous()
        )

    if out is None:
        out = torch.empty_like(q)
    need_lse = return_lse or (lse_out is not None)
    if need_lse and lse_out is None:
        lse_out = torch.empty((total_q, num_q_heads), dtype=torch.float32, device=q.device)

    splits = max(1, int(num_splits))
    o_accum = None
    lse_accum = None
    if splits > 1:
        o_accum, lse_accum = get_split_scratch(
            num_splits=splits,
            num_tokens=int(total_q),
            num_heads=int(num_q_heads),
            head_dim=head_dim,
            device=q.device,
            fill=False,
        )

    mod = _get_module(
        head_dim=head_dim,
        kv_fmt=kv_fmt,
        tile_m=tile_m,
        tile_n=tile_n,
        softcap=(sc_val > 0.0),
        alibi=(alibi_f32 is not None),
        relbias_mode=relbias_mode,
    )
    mod.bf16_paged_prefill_forward(
        q,
        k,
        v,
        bt_i32,
        cu_q_i32,
        cu_k_i32,
        out,
        lse_out if splits == 1 else None,
        scale,
        bool(causal),
        wsl,
        wsr,
        sink_f32,
        anc_i32,
        splits,
        o_accum,
        lse_accum,
        sc_val,
        alibi_f32,
        rel_r,
        rel_p,
        float(k_scale),
        float(v_scale),
    )

    if splits > 1:
        cuda_prefill_split_combine.prefill_split_combine(
            o_accum,
            lse_accum,
            out,
            lse_out=lse_out,
            consume=True,
        )

    if return_lse:
        return out, lse_out
    return out
