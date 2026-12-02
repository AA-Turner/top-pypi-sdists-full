# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Byte-layout helpers for the TKV MLA shared-KV cache."

from __future__ import annotations

from dataclasses import dataclass

from tkv.codec import TkvCodec


@dataclass(frozen=True, kw_only=True)
class MLALayout:
    "Byte-offset breakdown of an MLA shared-KV slot."

    kv_lora_rank: int
    qk_rope_head_dim: int
    k_bit_width: int
    k_packed_dim: int
    norm_end: int
    rope_end: int
    slot_bytes: int


def mla_slot_bytes(
    *,
    kv_lora_rank: int,
    qk_rope_head_dim: int,
    k_bit_width: int,
    norm_dtype: str = "bfloat16",
) -> int:
    "Return the total bytes per MLA shared-KV slot."
    return TkvCodec.shared_kv_slot_bytes(
        kv_lora_rank,
        qk_rope_head_dim,
        k_bit_width,
        norm_dtype=norm_dtype,
    )


def mla_layout(
    *,
    kv_lora_rank: int,
    qk_rope_head_dim: int,
    k_bit_width: int,
    norm_dtype: str = "bfloat16",
) -> MLALayout:
    "Return the byte offsets for an MLA shared-KV slot."
    from tkv.latent.layout import turboquant_mla

    layout = turboquant_mla(
        kv_lora_rank=kv_lora_rank,
        qk_rope_head_dim=qk_rope_head_dim,
        k_bit_width=k_bit_width,
        norm_dtype=norm_dtype,
    )
    norm = layout.field(0, "norm")
    return MLALayout(
        kv_lora_rank=kv_lora_rank,
        qk_rope_head_dim=qk_rope_head_dim,
        k_bit_width=k_bit_width,
        k_packed_dim=norm.start,
        norm_end=norm.end,
        rope_end=layout.slot_bytes,
        slot_bytes=layout.slot_bytes,
    )


MLA_LORA_ALIGNMENT = 64


def split_head_size(head_size: int, qk_rope_head_dim: int) -> tuple[int, int]:
    "Split an MLA head size into latent and RoPE dimensions. Raises ValueError if the latent dimension is not positive and aligned."
    kv_lora_rank = head_size - qk_rope_head_dim
    if kv_lora_rank <= 0 or kv_lora_rank % MLA_LORA_ALIGNMENT != 0:
        raise ValueError(
            f"cannot derive a {MLA_LORA_ALIGNMENT}-aligned kv_lora_rank from "
            f"head_size={head_size} with qk_rope_head_dim={qk_rope_head_dim}: "
            f"got kv_lora_rank={kv_lora_rank}. The NoPE block must pack on a "
            f"{MLA_LORA_ALIGNMENT}-element boundary. Set TKV_MLA_ROPE_HEAD_DIM "
            f"if this model uses a non-default rope dim."
        )
    return kv_lora_rank, qk_rope_head_dim
