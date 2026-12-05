# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Paged decode for shared-latent multi-query attention."

from __future__ import annotations

import os

import torch

from tkv.kernels._jit_common import compile_kernel, ensure_cuda_home
from tkv.kernels.turbo_attn_decode_mla import (
    _RANGE_FULL,
    _RANGE_SWA,
    _auto_num_splits,
    _max_seq_len_bound,
    _num_sms_cached,
    _page_metadata,
    default_mla_gqa_ratio,
    latent_mma_defines,
    latent_mma_tag,
)

ensure_cuda_home()

_UNIFIED_SPLITK_CU = os.path.join(os.path.dirname(__file__), "_turbo_attn_decode.cu")

_latent_mqa_module_cache: dict[tuple, object] = {}


#: Codec-width axis of the kernel template. The latent-MQA loader carries its own
#: per-group exponent and has no codebook, but the axis is part of the
#: template's constexpr set; pin it to the payload width so the on-disk name
#: is stable.
_LATENT_MQA_BIT_WIDTH = 8


_LATENT_MQA_CPP_HEADER = r"""
#include <torch/extension.h>
torch::Tensor tq_decode_unified_splitk_latent_mqa(
    torch::Tensor q, torch::Tensor kv_cache,
    torch::Tensor page_indices, torch::Tensor page_indptr,
    torch::Tensor last_page_len, int num_kv_heads, int page_size,
    int nope_off, int scale_off, int rope_off, int nope_dim, int group,
    double scale,
    int num_splits, c10::optional<torch::Tensor> out_opt,
    int sliding_window,
    c10::optional<torch::Tensor> lse_out_opt,
    c10::optional<torch::Tensor> attn_sink_opt,
    int reduce_groups);
""".strip()


def _trained_layout(head_dim: int, rope_head_dim: int, group: int):
    from tkv.latent.layout import trained_latent
    from tkv.latent.quant import BlockFormat, Element, ScaleRule

    fmt = BlockFormat(Element.FP8_E4M3, int(group), ScaleRule.POW2_DIV)
    return trained_latent(head_dim=int(head_dim), rope_head_dim=int(rope_head_dim), fmt=fmt)


def latent_slot_layout(head_dim: int, rope_head_dim: int, group: int) -> tuple[int, int, int, int]:
    """``(nope_off, scale_off, rope_off, nope_dim)`` — offsets of :func:`tkv.latent.layout.trained_latent`."""
    layout = _trained_layout(head_dim, rope_head_dim, group)
    return 0, layout.scale_offset, layout.rope_offset, layout.nope_head_dim


def latent_slot_bytes(head_dim: int, rope_head_dim: int, group: int) -> int:
    """Bytes per cached latent — :attr:`tkv.latent.layout.LatentSlotLayout.slot_bytes`."""
    return _trained_layout(head_dim, rope_head_dim, group).slot_bytes


def _latent_mqa_defines(
    *,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    range_policy: int,
    emit_lse: bool,
) -> dict:
    return {
        "TQ_GQA_RATIO": int(gqa_ratio),
        "TQ_VEC_SIZE": int(vec_size),
        # Both the score dot and the V accumulation span every channel:
        # Latent MQA has no score-only tail.
        "TQ_VEC_SIZE_R": 0,
        "TQ_K_BIT_WIDTH": _LATENT_MQA_BIT_WIDTH,
        "TQ_V_BIT_WIDTH": _LATENT_MQA_BIT_WIDTH,
        "TQ_BLOCK_M": 1,
        # The latent-MQA entry shares TQ_VEC_SIZE_R == 0 with the GQA-family
        # wrappers, so those have to be switched OFF explicitly or this
        # translation unit carries three single-token kernel entries.
        "TQ_COMPILE_CODEC": 0,
        "TQ_COMPILE_BYPASS": 0,
        "TQ_COMPILE_LATENT_MQA": 1,
        "TQ_EMIT_AGING_SCORES": 0,
        "TQ_EMIT_LSE": int(bool(emit_lse)),
        "TQ_FUSE_Q_ROT": 0,
        "TQ_DECODE_MIN_BLOCKS_PER_SM": 0,
        "TQ_RANGE_POLICY": int(range_policy),
        "TQ_TILE_TOKENS": int(tile_tokens),
        "TQ_SMEM_HALF": 0,
        "TQ_REDUCE_NCHUNK": 1,
        "TQ_PREFETCH": 0,
        **latent_mma_defines(),
    }


def latent_mqa_cache_name(
    *,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    range_policy: int,
    emit_lse: bool,
) -> str:
    """On-disk module name for one latent-MQA unified split-K variant."""
    rng_tag = "swa" if range_policy == _RANGE_SWA else "full"
    lse_tag = "_lse1" if emit_lse else ""
    return (
        f"tkv_unified_splitk_latent_mqa_g{gqa_ratio}_v{vec_size}"
        f"_m1_rng{rng_tag}{lse_tag}_tt{int(tile_tokens)}{latent_mma_tag()}_v1"
    )


def _bind_latent_mqa(path: str):
    from tkv.kernels import _devmod

    return _devmod.decode_variant(
        path, alibi=False, entries=["tq_decode_unified_splitk_latent_mqa"]
    )


def _get_latent_mqa_module(
    *,
    gqa_ratio: int,
    vec_size: int,
    tile_tokens: int,
    range_policy: int = _RANGE_FULL,
    emit_lse: bool = False,
    device_only: bool = False,
    in_process: bool = False,
):
    "Compile or retrieve a latent-MQA unified split-K variant."
    # Not a build axis (meta ABI 5): the launch takes the LSE form its lse_out asks for.
    emit_lse = False
    key = (gqa_ratio, vec_size, tile_tokens, range_policy, bool(emit_lse), latent_mma_tag())
    builder, device = compile_kernel, {}
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind_latent_mqa}
    return builder(
        **device,
        cu_path=_UNIFIED_SPLITK_CU,
        cpp_header=_LATENT_MQA_CPP_HEADER,
        exported_functions=["tq_decode_unified_splitk_latent_mqa"],
        cache_name=latent_mqa_cache_name(
            gqa_ratio=gqa_ratio,
            vec_size=vec_size,
            tile_tokens=tile_tokens,
            range_policy=range_policy,
            emit_lse=emit_lse,
        ),
        defines=_latent_mqa_defines(
            gqa_ratio=gqa_ratio,
            vec_size=vec_size,
            tile_tokens=tile_tokens,
            range_policy=range_policy,
            emit_lse=emit_lse,
        ),
        cache_dict=_latent_mqa_module_cache,
        key=key,
        kernel_label="latent-MQA unified split-K kernel",
        params_repr=(
            f"gqa_ratio={gqa_ratio} vec_size={vec_size} tile_tokens={tile_tokens} "
            f"range={'swa' if range_policy == _RANGE_SWA else 'full'} emit_lse={emit_lse}"
        ),
    )


def tq_latent_mqa_batch_decode(
    q: torch.Tensor,  # [N, H, head_dim] bf16
    kv_cache: torch.Tensor,  # [num_blocks, page_size, slot_bytes] uint8
    block_table: torch.Tensor,  # [N, max_blocks] int32
    seq_lens: torch.Tensor,  # [N] int32
    *,
    scale: float,
    page_size: int,
    rope_head_dim: int,
    group: int,
    out: torch.Tensor | None = None,
    num_splits: int | None = None,
    attn_sink: torch.Tensor | None = None,
    reduce_groups: int = 1,
    sliding_window: int = 0,
    lse_out: torch.Tensor | None = None,
    gqa_ratio: int | None = None,
    tile_tokens: int | None = None,
    max_seq_len: int | None = None,
) -> torch.Tensor:
    "Decode a batch using the packed shared-latent cache."
    assert q.dim() == 3, f"q must be 3D, got {tuple(q.shape)}"
    N, H, head_dim = q.shape
    d_rope = int(rope_head_dim)
    assert head_dim % 32 == 0, f"latent head_dim must be a multiple of 32 (got {head_dim})"
    assert 0 <= d_rope < head_dim, f"rope_head_dim {d_rope} outside [0, {head_dim})"

    g = int(gqa_ratio) if gqa_ratio is not None else default_mla_gqa_ratio(H)
    assert H % g == 0, f"num_heads {H} not divisible by gqa_ratio {g}"
    tt = int(tile_tokens) if tile_tokens is not None else g

    if num_splits is None:
        msl = max_seq_len if max_seq_len is not None else _max_seq_len_bound(block_table, page_size)
        num_splits = _auto_num_splits(int(msl), N, H, _num_sms_cached(q.device), groups=H // g)
    num_splits = max(1, int(num_splits))

    from tkv.kernels._turbo_attn_decode_common import prepare_attn_sink

    sink_t = prepare_attn_sink(attn_sink, H, q)
    nope_off, scale_off, rope_off, nope_dim = latent_slot_layout(head_dim, d_rope, group)
    indices, indptr, lpl = _page_metadata(block_table, seq_lens, page_size)

    mod = _get_latent_mqa_module(
        gqa_ratio=g,
        vec_size=head_dim // 32,
        tile_tokens=tt,
        range_policy=_RANGE_SWA if sliding_window > 0 else _RANGE_FULL,
        emit_lse=lse_out is not None,
    )
    return mod.tq_decode_unified_splitk_latent_mqa(
        q.contiguous(),
        kv_cache.contiguous(),
        indices,
        indptr,
        lpl,
        H // g,
        int(page_size),
        int(nope_off),
        int(scale_off),
        int(rope_off),
        int(nope_dim),
        int(group),
        float(scale),
        int(num_splits),
        out,
        int(sliding_window),
        lse_out,
        sink_t,
        int(reduce_groups),
    )
