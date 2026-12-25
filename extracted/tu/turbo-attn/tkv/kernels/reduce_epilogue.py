# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Fold value rotation and output gating into the decode reduction when supported.

The output is (o @ rot) * sigmoid(gate). Fusion requires single-token relative-bias
decode with a supported reduction. One-split and two-level reductions cannot fuse.
If ReduceEpilogue.fused is false, the epilogue leaves the output unchanged.
The caller must then apply the rotation and gate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

import torch


@dataclass
class ReduceEpilogue:
    """Fold a shared or per-KV-head value rotation and an optional output gate into a split reduce.

    A shared rotation has shape ``[D, D]``. For a rotation of shape ``[kv_heads, D, D]``, the leading dimension
    must match the cache and query head ``h`` reads matrix ``h // (heads // kv_heads)``. Both forms take the
    I/O dtype or fp32. The optional gate has shape ``[rows, heads * D]`` in the I/O dtype. The decode sets
    ``fused`` after the call.
    """

    supports_per_head_rotation: ClassVar[bool] = True
    supports_gate_only: ClassVar[bool] = True
    rot: torch.Tensor | None = None
    gate: torch.Tensor | None = None
    fused: bool = False

    def operands(self) -> tuple[torch.Tensor | None, torch.Tensor | None]:
        return self.rot, self.gate


def epilogue_operands(epilogue: ReduceEpilogue | None) -> dict:
    """Launch-argument fields for an epilogue (empty: nothing to fold)."""
    if epilogue is None:
        return {}
    return {"rot": epilogue.rot, "gate": epilogue.gate}


def finish_epilogue(
    mod: object, epilogue: ReduceEpilogue | None, out: torch.Tensor
) -> torch.Tensor:
    """Record on ``epilogue`` whether the call that just ran on ``mod`` folded it; pass ``out`` through."""
    if epilogue is not None:
        fused = getattr(mod, "tq_epilogue_fused", None)
        epilogue.fused = bool(fused()) if fused is not None else False
    return out
