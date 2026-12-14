# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The value rotation and output gate folded into a decode's split reduce.

A cache that stores V rotated needs ``y = (o @ rot) * sigmoid(gate)`` on every attended output. Run after the
decode, that is a launch of its own: a dependent kernel boundary and a cold read of ``rot``. A
:class:`ReduceEpilogue` handed to a decode call lets the split reduce's finish do it
(``tq_splitk_reduce_rot_kernel``): the matrix and gate are requested before the split walk, so their latency hides
behind the partials' reads, and ``o`` is written once, already rotated and gated.

Only a relative-bias build's single-token decode can fold it, and only on the launches that run a reduce kernel
(a one-split launch is finished by the attend CTAs, a two-level reduce by its second level's plain kernel). The call
sets :attr:`ReduceEpilogue.fused` to say whether it did; when it did not, ``o`` is exactly what it was without an
epilogue and the caller still owes the rotation and gate.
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
