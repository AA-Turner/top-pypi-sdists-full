# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Describes byte layouts for latent-cache slots."

from __future__ import annotations

from dataclasses import dataclass

import torch

from tkv.latent.quant import BlockFormat


@dataclass(frozen=True)
class Bf16:
    pass


@dataclass(frozen=True)
class Block:
    fmt: BlockFormat


@dataclass(frozen=True)
class TurboQuant:
    bits: int
    norm_dtype: str = "bfloat16"

    @property
    def norm_bytes(self) -> int:
        return 1 if self.norm_dtype == "uint8" else 2


Codec = Bf16 | Block | TurboQuant


@dataclass(frozen=True)
class Segment:
    width: int
    codec: Codec
    #: Byte alignment of the segment's first byte within the slot.
    align: int = 1


@dataclass(frozen=True)
class Field:
    """A named byte range ``[start, end)`` of a slot."""

    segment: int
    name: str  # "bf16" | "payload" | "scales" | "codes" | "norm"
    start: int
    end: int


def _up(n: int, a: int) -> int:
    return -(-n // a) * a


def _segment_fields(index: int, seg: Segment, start: int) -> list[Field]:
    c = seg.codec
    if isinstance(c, Bf16):
        return [Field(index, "bf16", start, start + 2 * seg.width)]
    if isinstance(c, Block):
        mid = start + c.fmt.payload_bytes(seg.width)
        return [
            Field(index, "payload", start, mid),
            Field(index, "scales", mid, mid + c.fmt.scale_bytes(seg.width)),
        ]
    from tkv.core import packed_dim

    mid = start + packed_dim(c.bits, seg.width)
    return [Field(index, "codes", start, mid), Field(index, "norm", mid, mid + c.norm_bytes)]


@dataclass(frozen=True)
class LatentSlotLayout:
    segments: tuple[Segment, ...]
    #: The whole slot is padded to this many bytes.
    slot_align: int = 1

    @property
    def width(self) -> int:
        return sum(s.width for s in self.segments)

    def fields(self) -> tuple[Field, ...]:
        out: list[Field] = []
        pos = 0
        for i, seg in enumerate(self.segments):
            fs = _segment_fields(i, seg, _up(pos, seg.align))
            out.extend(fs)
            pos = fs[-1].end
        return tuple(out)

    def field(self, segment: int, name: str) -> Field:
        for f in self.fields():
            if f.segment == segment and f.name == name:
                return f
        raise KeyError((segment, name))

    @property
    def slot_bytes(self) -> int:
        return _up(self.fields()[-1].end, self.slot_align)

    # -- reference codec ---------------------------------------------------
    def encode(self, latent: torch.Tensor) -> torch.Tensor:
        """``(..., width)`` -> ``(..., slot_bytes)`` uint8; pad bytes are zero."""
        if latent.shape[-1] != self.width:
            raise ValueError(f"LatentSlotLayout.encode: width {latent.shape[-1]} != {self.width}")
        lead = latent.shape[:-1]
        out = torch.zeros((*lead, self.slot_bytes), dtype=torch.uint8, device=latent.device)
        ch = 0
        for i, seg in enumerate(self.segments):
            x = latent[..., ch : ch + seg.width]
            ch += seg.width
            c = seg.codec
            if isinstance(c, Bf16):
                f = self.field(i, "bf16")
                out[..., f.start : f.end] = (
                    x.to(torch.bfloat16).contiguous().view(torch.uint8).reshape(*lead, -1)
                )
            elif isinstance(c, Block):
                payload, scales = c.fmt.quantize(x)
                p, s = self.field(i, "payload"), self.field(i, "scales")
                out[..., p.start : p.end] = payload
                out[..., s.start : s.end] = scales.view(torch.uint8)
            else:
                raise NotImplementedError(
                    "TurboQuant segments are encoded by tkv.codec.TkvCodec (calibrated)"
                )
        return out

    def decode(self, slots: torch.Tensor, dtype: torch.dtype = torch.bfloat16) -> torch.Tensor:
        """``(..., slot_bytes)`` uint8 -> ``(..., width)`` in ``dtype``."""
        if slots.shape[-1] != self.slot_bytes:
            raise ValueError(f"LatentSlotLayout.decode: {slots.shape[-1]} != {self.slot_bytes}")
        lead = slots.shape[:-1]
        parts = []
        for i, seg in enumerate(self.segments):
            c = seg.codec
            if isinstance(c, Bf16):
                f = self.field(i, "bf16")
                raw = slots[..., f.start : f.end].contiguous()
                parts.append(raw.view(torch.bfloat16).reshape(*lead, seg.width).to(dtype))
            elif isinstance(c, Block):
                p, s = self.field(i, "payload"), self.field(i, "scales")
                scales = slots[..., s.start : s.end].contiguous().view(c.fmt.scale.dtype)
                parts.append(c.fmt.dequantize(slots[..., p.start : p.end], scales).to(dtype))
            else:
                raise NotImplementedError(
                    "TurboQuant segments are decoded by tkv.codec.TkvCodec (calibrated)"
                )
        return torch.cat(parts, dim=-1)


# -- the layouts in use ---------------------------------------------------------

#: The trained-latent tail starts on a 4-byte boundary (typed bf16 loads) and
#: the slot pads to 16 (vector loads), as the latent-MQA kernels expect.
TRAINED_TAIL_ALIGN = 4
TRAINED_SLOT_ALIGN = 16


@dataclass(frozen=True)
class TrainedLatent:
    "Describes a block-quantized latent with a bf16 RoPE tail."

    head_dim: int
    rope_head_dim: int
    fmt: BlockFormat

    def __post_init__(self) -> None:
        if not 0 <= self.rope_head_dim < self.head_dim or self.rope_head_dim % 2:
            raise ValueError(
                f"TrainedLatent: rope_head_dim={self.rope_head_dim} must be even and in "
                f"[0, head_dim={self.head_dim})"
            )
        self.fmt.payload_bytes(self.nope_head_dim)  # group must divide the quantized width

    @property
    def slot(self) -> LatentSlotLayout:
        segs = [Segment(self.nope_head_dim, Block(self.fmt))]
        if self.rope_head_dim:
            segs.append(Segment(self.rope_head_dim, Bf16(), align=TRAINED_TAIL_ALIGN))
        return LatentSlotLayout(tuple(segs), slot_align=TRAINED_SLOT_ALIGN)

    @property
    def width(self) -> int:
        return self.head_dim

    @property
    def group(self) -> int:
        return self.fmt.group

    @property
    def nope_head_dim(self) -> int:
        return self.head_dim - self.rope_head_dim

    @property
    def scale_offset(self) -> int:
        return self.slot.field(0, "scales").start

    @property
    def scale_end(self) -> int:
        return self.slot.field(0, "scales").end

    @property
    def rope_offset(self) -> int:
        """Start of the bf16 tail (== :attr:`scale_end` when there is none)."""
        return self.slot.field(1, "bf16").start if self.rope_head_dim else self.scale_end

    @property
    def slot_bytes(self) -> int:
        return self.slot.slot_bytes

    @property
    def bf16_slot_bytes(self) -> int:
        return 2 * self.head_dim

    def fields(self) -> tuple[Field, ...]:
        return self.slot.fields()

    def field(self, segment: int, name: str) -> Field:
        return self.slot.field(segment, name)

    def encode(self, latent: torch.Tensor) -> torch.Tensor:
        return self.slot.encode(latent)

    def decode(self, slots: torch.Tensor, dtype: torch.dtype = torch.bfloat16) -> torch.Tensor:
        return self.slot.decode(slots, dtype)


def trained_latent(*, head_dim: int, rope_head_dim: int, fmt: BlockFormat) -> TrainedLatent:
    "Constructs a trained latent layout."
    return TrainedLatent(head_dim, rope_head_dim, fmt)


def block_stream(*, width: int, fmt: BlockFormat) -> LatentSlotLayout:
    """An unpadded block-quantized vector (indexer keys, compressed streams)."""
    return LatentSlotLayout((Segment(width, Block(fmt)),))


def turboquant_mla(
    *, kv_lora_rank: int, qk_rope_head_dim: int, k_bit_width: int, norm_dtype: str = "bfloat16"
) -> LatentSlotLayout:
    """TurboQuant-compressed MLA latent: ``[codes | norm | bf16 RoPE tail]``, unpadded."""
    return LatentSlotLayout(
        (
            Segment(kv_lora_rank, TurboQuant(k_bit_width, norm_dtype)),
            Segment(qk_rope_head_dim, Bf16()),
        )
    )


def bf16_latent(*, width: int) -> LatentSlotLayout:
    """Lossless bf16 bypass."""
    return LatentSlotLayout((Segment(width, Bf16()),))


__all__ = [
    "Bf16",
    "Block",
    "Field",
    "LatentSlotLayout",
    "Segment",
    "TrainedLatent",
    "TurboQuant",
    "bf16_latent",
    "block_stream",
    "trained_latent",
    "turboquant_mla",
]
