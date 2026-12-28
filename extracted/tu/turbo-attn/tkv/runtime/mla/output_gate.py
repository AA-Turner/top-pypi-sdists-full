# SPDX-License-Identifier: Apache-2.0
"""Apply a head-wise or element-wise sigmoid gate to an MLA output."""

from __future__ import annotations

import torch
import triton
import triton.language as tl
from triton.language.extra.cuda import libdevice


@triton.jit
def _mla_output_gate(
    value,
    logits,
    output,
    elements,
    heads: tl.constexpr,
    width: tl.constexpr,
    v_token,
    v_head,
    v_lane: tl.constexpr,
    g_token,
    g_head,
    g_lane: tl.constexpr,
    head_wise: tl.constexpr,
    block: tl.constexpr,
):
    i = tl.program_id(0).to(tl.int64) * block + tl.arange(0, block)
    valid = i < elements
    token = i // (heads * width)
    head = i // width % heads
    lane = i % width
    g = logits + token * g_token + head * g_head
    if not head_wise:
        g += lane * g_lane
    x = tl.load(value + token * v_token + head * v_head + lane * v_lane, valid, 0)
    logit = tl.load(g, valid, 0).to(tl.float32)
    # PyTorch computes sigmoid in FP32, then rounds it to the value dtype
    # *before* multiplication. This boundary changes half-precision outputs.
    p = tl.div_rn(1.0, 1.0 + libdevice.exp(-logit)).to(value.dtype.element_ty)
    tl.store(output + i, x.to(tl.float32) * p.to(tl.float32), valid)


def apply_output_gate(value: torch.Tensor, logits: torch.Tensor) -> torch.Tensor:
    """Gate [tokens, heads, width] by logits of shape [tokens, heads, 1 or width]."""
    if value.ndim != 3 or logits.ndim != 3 or value.shape[:2] != logits.shape[:2]:
        raise ValueError("expected MLA values and gates with matching token and head dimensions")
    if logits.shape[-1] not in (1, value.shape[-1]):
        raise ValueError("each head needs one gate or one gate per value lane")
    supported = (torch.float16, torch.bfloat16, torch.float32)
    if not value.is_cuda or logits.device != value.device:
        raise ValueError("MLA gate inputs must be on the same CUDA device")
    if value.dtype not in supported or logits.dtype not in supported:
        raise TypeError("MLA gating supports fp16, bf16 and fp32")

    if torch.is_grad_enabled() and (value.requires_grad or logits.requires_grad):
        return value * torch.sigmoid(logits.float()).to(value.dtype)

    output = torch.empty(value.shape, device=value.device, dtype=value.dtype)
    if value.numel():
        if value.dtype == torch.bfloat16 and logits.dtype == torch.bfloat16:
            from tkv.libtkv import get_mla_glue, load_capi

            capi, glue = load_capi(), get_mla_glue()
            if capi is not None and glue is not None:
                capi.mla_output_gate_bf16(
                    glue,
                    value,
                    logits,
                    output,
                    value.shape[0],
                    value.shape[1],
                    value.shape[2],
                    *value.stride(),
                    *logits.stride(),
                    1 if logits.shape[-1] == 1 else 0,
                    torch.cuda.current_stream(value.device).cuda_stream,
                )
                return output
        with torch.cuda.device(value.device):
            _mla_output_gate[(triton.cdiv(value.numel(), 256),)](
                value,
                logits,
                output,
                value.numel(),
                value.shape[1],
                value.shape[2],
                *value.stride(),
                *logits.stride(),
                logits.shape[-1] == 1,
                256,
                enable_fp_fusion=False,
            )
    return output
