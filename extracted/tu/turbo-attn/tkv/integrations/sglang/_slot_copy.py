# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Gather and scatter token data across slab sections."

from __future__ import annotations

import torch

from tkv.kernels.cuda_compress_store import slot_section


def _sections(buf: torch.Tensor, norm_stride: int) -> list[torch.Tensor]:
    "Return views of the slab's code and norm sections."
    if not norm_stride:
        return [slot_section(buf, 0, buf.shape[-1], 0, False)]
    ps = buf.shape[1]
    code = buf.shape[-1] - norm_stride
    return [
        slot_section(buf, 0, code, norm_stride, False),
        slot_section(buf, ps * code, norm_stride, norm_stride, True),
    ]


def gather_tokens(buf: torch.Tensor, norm_stride: int, loc: torch.Tensor) -> list[torch.Tensor]:
    """Copy the tokens at flat slots ``loc`` out of ``buf``: one ``(n, nbytes)``
    tensor per section."""
    ps = buf.shape[1]
    page, off = loc // ps, loc % ps
    return [sec[page, off] for sec in _sections(buf, norm_stride)]


def scatter_tokens(
    buf: torch.Tensor, norm_stride: int, loc: torch.Tensor, parts: list[torch.Tensor]
) -> None:
    """Write :func:`gather_tokens` output back to the flat slots ``loc``."""
    ps = buf.shape[1]
    page, off = loc // ps, loc % ps
    sections = _sections(buf, norm_stride)
    if len(parts) != len(sections):
        raise ValueError(
            f"slab layout has {len(sections)} section(s) per token but the copy carries "
            f"{len(parts)}: it came from a different page size or bit layout"
        )
    for sec, part in zip(sections, parts, strict=True):
        sec[page, off] = part.to(sec.device)
