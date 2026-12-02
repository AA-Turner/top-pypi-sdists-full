# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Block-quantization formats and scale calculations for latent caches and QAT."

from __future__ import annotations

import enum
from dataclasses import dataclass

import torch

FP8_E4M3_MAX = 448.0
FP4_E2M1_MAX = 6.0

#: Smallest amax an FP8 group is scaled against (keeps all-zero groups finite).
FP8_AMAX_FLOOR = 1e-4
#: Smallest amax a UE8M0-scaled FP4 group is scaled against.
FP4_AMAX_FLOOR = FP4_E2M1_MAX * 2.0**-126
#: Smallest amax an E4M3-scaled FP4 group is scaled against (smallest normal E4M3 scale).
FP4_E4M3_SCALE_AMAX_FLOOR = FP4_E2M1_MAX * 2.0**-9

E2M1_MAGNITUDES: tuple[float, ...] = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
E2M1_MIDPOINTS: tuple[float, ...] = tuple(
    (a + b) / 2 for a, b in zip(E2M1_MAGNITUDES[:-1], E2M1_MAGNITUDES[1:], strict=True)
)


class Element(enum.Enum):
    FP8_E4M3 = "fp8_e4m3"
    FP4_E2M1 = "fp4_e2m1"

    @property
    def grid_max(self) -> float:
        return FP8_E4M3_MAX if self is Element.FP8_E4M3 else FP4_E2M1_MAX

    @property
    def bits(self) -> int:
        return 8 if self is Element.FP8_E4M3 else 4


class ScaleRule(enum.Enum):
    POW2_DIV = "pow2_div"
    POW2_MUL_RECIP = "pow2_mul_recip"
    E4M3 = "e4m3"

    @property
    def dtype(self) -> torch.dtype:
        return torch.float8_e4m3fn if self is ScaleRule.E4M3 else torch.float8_e8m0fnu


def pow2_ceil_scale(amax: torch.Tensor, grid_max: float) -> torch.Tensor:
    """:attr:`ScaleRule.POW2_DIV`: ``2 ** ceil(log2(amax / grid_max))``."""
    return torch.exp2(torch.ceil(torch.log2(amax / grid_max)))


def pow2_mul_recip_scale(amax: torch.Tensor, grid_max: float) -> torch.Tensor:
    """:attr:`ScaleRule.POW2_MUL_RECIP`: exponent of FP32 ``amax*(1/grid_max)``, rounded up."""
    bits = (amax.float() * (1.0 / grid_max)).contiguous().view(torch.int32)
    exponent = ((bits >> 23) & 255) + ((bits & 0x7FFFFF) != 0).to(torch.int32)
    return (exponent << 23).view(torch.float32)


def e2m1_roundtrip_unit(a: torch.Tensor) -> torch.Tensor:
    "Round values onto the E2M1 grid using nearest-even ties."
    return torch.sign(a) * _e2m1_magnitudes(a)[_e2m1_codes(a)]


_CONSTS: dict[tuple[str, torch.device], torch.Tensor] = {}


def _e2m1_grid(device: torch.device) -> torch.Tensor:
    "Return the E2M1 magnitude grid for the specified device."
    key = ("e2m1_grid", device)
    t = _CONSTS.get(key)
    if t is None:
        code = torch.arange(8, device=device)
        exp = (code >> 1) - 1
        t = _CONSTS[key] = torch.where(
            code <= 1,
            0.5 * code.float(),
            (1.0 + 0.5 * (code & 1).float()) * torch.exp2(exp.float()),
        )
    return t


def _e2m1_magnitudes(a: torch.Tensor) -> torch.Tensor:
    return _e2m1_grid(a.device)


def _e2m1_codes(a: torch.Tensor) -> torch.Tensor:
    """Magnitude code 0..7 of ``|a|``; an exact midpoint takes the even code."""
    mags = _e2m1_grid(a.device)
    # Boundaries are the pairwise means of the (exact) grid — the same values
    # as :data:`E2M1_MIDPOINTS`, derived here so the bucket edges never name a
    # host literal either. All seven means are exact in fp32.
    mids = (mags[:-1] + mags[1:]) / 2
    absa = a.abs()
    # right=False: a value ON a boundary counts as below it (lower code);
    # ties whose lower code is odd are lifted, which is nearest-even.
    code = torch.bucketize(absa, mids, right=False)
    idx = code.clamp_max(mids.numel() - 1)
    on_boundary = (code < mids.numel()) & (absa == mids[idx])
    return code + (on_boundary & (code % 2 == 1)).to(code.dtype)


@dataclass(frozen=True)
class BlockFormat:
    """A block-scaled element format: ``group`` channels share one scale."""

    element: Element
    group: int
    scale: ScaleRule
    #: FP4 only: whether ``-0.0`` keeps its sign bit. V4.1's packer keeps it;
    #: V4 (and turbo-attn's fused V4 kernels) round through ``sign(a)``,
    #: which yields ``+0.0``. Values compare equal; bytes and bits do not.
    signed_zero: bool = True

    def __post_init__(self) -> None:
        if self.group <= 0 or (self.element is Element.FP4_E2M1 and self.group % 2):
            raise ValueError(f"BlockFormat: invalid group {self.group} for {self.element.value}")
        if self.element is Element.FP8_E4M3 and self.scale is ScaleRule.E4M3:
            raise ValueError("BlockFormat: FP8 payloads take power-of-two (E8M0) scales")

    # -- byte accounting -------------------------------------------------
    def payload_bytes(self, width: int) -> int:
        self._check_width(width)
        return width * self.element.bits // 8

    def scale_bytes(self, width: int) -> int:
        self._check_width(width)
        return width // self.group

    def _check_width(self, width: int) -> None:
        if width % self.group:
            raise ValueError(f"BlockFormat: width {width} is not a multiple of group {self.group}")

    # -- numerics --------------------------------------------------------
    def scales(self, x: torch.Tensor) -> torch.Tensor:
        """FP32 per-group scales of ``x`` (``(..., width/group)``)."""
        amax = x.float().unflatten(-1, (-1, self.group)).abs().amax(-1)
        grid = self.element.grid_max
        if self.scale is ScaleRule.E4M3:
            floor = FP4_E4M3_SCALE_AMAX_FLOOR
            return (amax.clamp_min(floor) / grid).to(torch.float8_e4m3fn).float()
        floor = FP8_AMAX_FLOOR if self.element is Element.FP8_E4M3 else FP4_AMAX_FLOOR
        rule = pow2_ceil_scale if self.scale is ScaleRule.POW2_DIV else pow2_mul_recip_scale
        return rule(amax.clamp_min(floor), grid)

    def quantize(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        "Quantize values into payload bytes and per-group scales."
        self._check_width(x.shape[-1])
        scale = self.scales(x)
        grid = self.element.grid_max
        v = (x.float().unflatten(-1, (-1, self.group)) / scale.unsqueeze(-1)).clamp(-grid, grid)
        if self.element is Element.FP8_E4M3:
            payload = v.to(torch.float8_e4m3fn).flatten(-2).view(torch.uint8)
        else:
            neg = torch.signbit(v) if self.signed_zero else v < 0
            code = _e2m1_codes(v).to(torch.uint8) | (neg.to(torch.uint8) << 3)
            code = code.flatten(-2)
            payload = code[..., 0::2] | (code[..., 1::2] << 4)
        return payload, scale.to(self.scale.dtype)

    def dequantize(self, payload: torch.Tensor, scales: torch.Tensor) -> torch.Tensor:
        """FP32 values from :meth:`quantize` output."""
        if self.element is Element.FP8_E4M3:
            v = payload.contiguous().view(torch.float8_e4m3fn).float()
        else:
            raw = payload.contiguous().view(torch.uint8)
            codes = torch.stack((raw & 15, raw >> 4), dim=-1).flatten(-2).long()
            mags = _e2m1_magnitudes(raw)[codes & 7]
            v = torch.where(codes & 8 != 0, -mags, mags)
        return (v.unflatten(-1, (-1, self.group)) * scales.float().unsqueeze(-1)).flatten(-2)

    def roundtrip(self, x: torch.Tensor) -> torch.Tensor:
        """Quantize and dequantize, returning ``x``'s dtype (the QAT fake-quant)."""
        return self.dequantize(*self.quantize(x)).to(x.dtype)


# Named formats used by released checkpoints. A model declares which it uses;
# nothing infers them.
DSV4_FP8_KV = BlockFormat(Element.FP8_E4M3, 64, ScaleRule.POW2_DIV)
DSV4_FP4_INDEX = BlockFormat(Element.FP4_E2M1, 32, ScaleRule.POW2_DIV, signed_zero=False)
DSV41_FP8_ACT = BlockFormat(Element.FP8_E4M3, 32, ScaleRule.POW2_MUL_RECIP)
DSV41_FP4_INDEX = BlockFormat(Element.FP4_E2M1, 32, ScaleRule.POW2_MUL_RECIP)
DSV41_FP4_COMPRESSED = BlockFormat(Element.FP4_E2M1, 16, ScaleRule.E4M3)

__all__ = [
    "DSV41_FP4_COMPRESSED",
    "DSV41_FP4_INDEX",
    "DSV41_FP8_ACT",
    "DSV4_FP4_INDEX",
    "DSV4_FP8_KV",
    "E2M1_MAGNITUDES",
    "E2M1_MIDPOINTS",
    "FP4_AMAX_FLOOR",
    "FP4_E2M1_MAX",
    "FP8_AMAX_FLOOR",
    "FP8_E4M3_MAX",
    "BlockFormat",
    "Element",
    "ScaleRule",
    "e2m1_roundtrip_unit",
    "pow2_ceil_scale",
    "pow2_mul_recip_scale",
]
