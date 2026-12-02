# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Descriptor for the bypass arm's KV-slot format and geometry."

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import torch

#: Element formats a bypass slot may be stored in.
BF16 = "bf16"
FP16 = "fp16"
FP8_E4M3_E8M0 = "fp8_e4m3_e8m0"

ELEMENT_FORMATS = frozenset({BF16, FP16, FP8_E4M3_E8M0})

#: The uniform 16-bit formats: one plane, no rope tail, no group exponents.
#: Everything about the slot but the element type is shared, which is why
#: they are one branch everywhere below.
UNIFORM_16BIT = frozenset({BF16, FP16})

_BF16_BYTES = 2
_FP8_BYTES = 1
_E8M0_BYTES = 1

#: Paged-cache element type per format, with its itemsize.
_CACHE_ELEM = {
    BF16: (torch.bfloat16, 2),
    FP16: (torch.float16, 2),
    FP8_E4M3_E8M0: (torch.uint8, 1),
}

#: Bits one stored payload element occupies, per format.
_PAYLOAD_BITS = {
    BF16: 16,
    FP16: 16,
    FP8_E4M3_E8M0: 8,
}


@dataclass(frozen=True)
class SlotRegion:
    """One contiguous region of a single token's slot."""

    name: str
    byte_offset: int
    num_elems: int
    elem_bytes: int

    @property
    def num_bytes(self) -> int:
        return self.num_elems * self.elem_bytes

    @property
    def end_byte(self) -> int:
        return self.byte_offset + self.num_bytes


@dataclass(frozen=True)
class BypassKVSlot:
    "Description of one token's bypass KV slot."

    element_format: str = BF16
    rope_dim: int = 0
    group_shift: int = 0
    v_aliases_k: bool = False

    def __post_init__(self) -> None:
        if self.element_format not in ELEMENT_FORMATS:
            raise ValueError(
                f"BypassKVSlot: unknown element_format {self.element_format!r}; "
                f"expected one of {sorted(ELEMENT_FORMATS)}"
            )
        if self.element_format == FP16 and self.v_aliases_k:
            raise ValueError(
                "BypassKVSlot(fp16): the shared-latent geometry is served by "
                "BypassLatentMqaDecodeLoader, which is still pinned to bf16 — "
                "declaring fp16 here would have it read the latent's bytes as "
                "bf16 rather than convert them. Only the per-head [K|V] slot "
                "has an fp16 arm."
            )
        if self.element_format in UNIFORM_16BIT:
            if self.rope_dim or self.group_shift:
                raise ValueError(
                    f"BypassKVSlot: the {self.element_format} slot is uniform — rope_dim and "
                    f"group_shift must be 0, got rope_dim={self.rope_dim} "
                    f"group_shift={self.group_shift}"
                )
        else:
            if self.rope_dim <= 0:
                raise ValueError(
                    f"BypassKVSlot({self.element_format}): rope_dim must be > 0, "
                    f"got {self.rope_dim}"
                )
            if self.group_shift <= 0:
                raise ValueError(
                    f"BypassKVSlot({self.element_format}): group_shift must be > 0, "
                    f"got {self.group_shift}"
                )
            if not self.v_aliases_k:
                raise ValueError(
                    f"BypassKVSlot({self.element_format}): the shared latent is "
                    "both key and value — v_aliases_k must be True"
                )

    @property
    def group(self) -> int:
        """Channels one stored group exponent covers."""
        return 1 << self.group_shift

    @property
    def cache_dtype(self) -> torch.dtype:
        """Element type of the paged cache tensor holding these slots."""
        return _CACHE_ELEM[self.element_format][0]

    @property
    def payload_bits(self) -> int:
        """Bits one stored payload element occupies."""
        return _PAYLOAD_BITS[self.element_format]

    def regions(self, num_kv_heads: int, head_size: int) -> tuple[SlotRegion, ...]:
        """Byte offsets and widths of every region of one slot."""
        h, d = int(num_kv_heads), int(head_size)
        if self.element_format in UNIFORM_16BIT:
            plane = h * d
            if self.v_aliases_k:
                return (SlotRegion("kv", 0, plane, _BF16_BYTES),)
            return (
                SlotRegion("k", 0, plane, _BF16_BYTES),
                SlotRegion("v", plane * _BF16_BYTES, plane, _BF16_BYTES),
            )
        from tkv.kernels.turbo_attn_decode_latent_mqa import latent_slot_layout

        self._check_latent(h, d)
        nope_off, scale_off, rope_off, nope_dim = latent_slot_layout(d, self.rope_dim, self.group)
        return (
            SlotRegion("nope", nope_off, nope_dim, _FP8_BYTES),
            SlotRegion("scale", scale_off, nope_dim >> self.group_shift, _E8M0_BYTES),
            SlotRegion("rope", rope_off, self.rope_dim, _BF16_BYTES),
        )

    def slot_bytes(self, num_kv_heads: int, head_size: int) -> int:
        """Bytes one token occupies, including any end padding."""
        h, d = int(num_kv_heads), int(head_size)
        if self.element_format in UNIFORM_16BIT:
            planes = 1 if self.v_aliases_k else 2
            return planes * h * d * _BF16_BYTES
        from tkv.kernels.turbo_attn_decode_latent_mqa import latent_slot_bytes

        self._check_latent(h, d)
        return latent_slot_bytes(d, self.rope_dim, self.group)

    def cache_last_dim(self, num_kv_heads: int, head_size: int) -> int:
        "Trailing extent of the cache tensor, in cache elements."
        return self.slot_bytes(num_kv_heads, head_size) // _CACHE_ELEM[self.element_format][1]

    def page_bytes(self, block_size: int, num_kv_heads: int, head_size: int) -> int:
        """Bytes one page of ``block_size`` tokens occupies."""
        return int(block_size) * self.slot_bytes(num_kv_heads, head_size)

    def _check_latent(self, num_kv_heads: int, head_size: int) -> None:
        if num_kv_heads != 1:
            raise ValueError(
                f"BypassKVSlot({self.element_format}): the shared latent is one "
                f"slot per token (num_kv_heads == 1), got {num_kv_heads}"
            )
        nope_dim = head_size - self.rope_dim
        if nope_dim <= 0:
            raise ValueError(
                f"BypassKVSlot({self.element_format}): rope_dim {self.rope_dim} "
                f"leaves no payload channels at head_size {head_size}"
            )
        if nope_dim % self.group:
            raise ValueError(
                f"BypassKVSlot({self.element_format}): {nope_dim} payload channels "
                f"is not a whole number of {self.group}-channel exponent groups"
            )


_BF16_SLOT = BypassKVSlot()
_BF16_LATENT_SLOT = BypassKVSlot(v_aliases_k=True)

_DECLARED: BypassKVSlot | None = None

_ADOPTERS: list[Callable[[BypassKVSlot], None]] = []


def declare_bypass_slot(slot: BypassKVSlot | None) -> None:
    "Declare the model's bypass KV-slot format; None selects the bf16 default."
    global _DECLARED
    if slot is not None and not isinstance(slot, BypassKVSlot):
        raise TypeError(f"declare_bypass_slot expects a BypassKVSlot, got {type(slot).__name__}")
    _DECLARED = slot
    resolved = bypass_kv_slot()
    for adopt in _ADOPTERS:
        adopt(resolved)


def adopt_bypass_slot(adopt: Callable[[BypassKVSlot], None]) -> None:
    "Register a hook called with the current slot on registration and declaration."
    if adopt not in _ADOPTERS:
        _ADOPTERS.append(adopt)
    adopt(bypass_kv_slot())


def bypass_kv_slot() -> BypassKVSlot:
    """The declared bypass slot, or the bf16 default when none was declared."""
    return _DECLARED if _DECLARED is not None else _BF16_SLOT


def bypass_latent_slot() -> BypassKVSlot:
    "Return the declared slot for shared-latent layers."
    slot = bypass_kv_slot()
    return slot if slot.v_aliases_k else _BF16_LATENT_SLOT


__all__ = [
    "BF16",
    "FP8_E4M3_E8M0",
    "ELEMENT_FORMATS",
    "BypassKVSlot",
    "SlotRegion",
    "declare_bypass_slot",
    "adopt_bypass_slot",
    "bypass_kv_slot",
    "bypass_latent_slot",
]
