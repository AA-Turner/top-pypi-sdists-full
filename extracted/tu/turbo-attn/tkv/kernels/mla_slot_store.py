# SPDX-License-Identifier: Apache-2.0
"""Store a compressed MLA latent, norm, and RoPE vector into one paged slot."""

import torch
import triton
import triton.language as tl


@triton.jit
def _store_mla_slots(
    Packed,
    Norm,
    Rope,
    Slots,
    Cache,
    packed_row,
    packed_lane,
    norm_row,
    rope_row,
    rope_lane,
    slot_stride,
    nslots,
    pad_slot,
    PACKED: tl.constexpr,
    ROPE: tl.constexpr,
    SLOT_BYTES: tl.constexpr,
    DEBUG: tl.constexpr = False,
):
    token = tl.program_id(0).to(tl.int64)
    slot = tl.load(Slots + token * slot_stride).to(tl.int64)
    slot = tl.where(slot < 0, pad_slot, slot)
    if DEBUG:
        tl.device_assert((slot >= 0) & (slot < nslots), "MLA slot outside cache")
    valid = (slot >= 0) & (slot < nslots)
    dst = Cache + slot * SLOT_BYTES
    byte = tl.arange(0, PACKED)
    tl.store(dst + byte, tl.load(Packed + token * packed_row + byte * packed_lane), valid)
    tail = (dst + PACKED).to(tl.pointer_type(tl.bfloat16))
    tl.store(tail, tl.load(Norm + token * norm_row).to(tl.bfloat16), valid)
    lane = tl.arange(0, ROPE)
    tl.store(
        tail + 1 + lane, tl.load(Rope + token * rope_row + lane * rope_lane).to(tl.bfloat16), valid
    )


def store_packed_mla_slots(
    packed: torch.Tensor,
    norms: torch.Tensor,
    rope: torch.Tensor,
    slots: torch.Tensor,
    cache: torch.Tensor,
    pad_slot: int,
) -> None:
    """Store the packed latent followed by its BF16 norm and BF16 RoPE tail."""
    _store_mla_slots[(slots.numel(),)](
        packed,
        norms,
        rope,
        slots,
        cache,
        *packed.stride(),
        norms.stride(0),
        *rope.stride(),
        slots.stride(0),
        cache.size(0) * cache.size(1),
        pad_slot,
        PACKED=packed.shape[1],
        ROPE=rope.shape[1],
        SLOT_BYTES=cache.shape[-1],
        num_warps=1 if packed.shape[1] <= 256 else 4,
    )
