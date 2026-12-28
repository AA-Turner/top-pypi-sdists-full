# SPDX-License-Identifier: Apache-2.0
"""Prepare scaled FP32 query rows and BF16 rotary rows for MLA decode."""

import torch
import triton
import triton.language as tl


@triton.jit
def _prepare_query(
    x,
    pe,
    scale,
    scaled,
    rotary,
    xs0: tl.constexpr,
    xs1: tl.constexpr,
    xs2: tl.constexpr,
    ps0: tl.constexpr,
    ps1: tl.constexpr,
    ps2: tl.constexpr,
    ss: tl.constexpr,
    heads: tl.constexpr,
    width: tl.constexpr,
    rope_width: tl.constexpr,
):
    head = tl.program_id(0)
    batch = tl.program_id(1)
    row = batch * heads + head
    lanes = tl.arange(0, width)
    values = tl.load(x + batch * xs0 + head * xs1 + lanes * xs2)
    # Preserve the BF16 rounding performed before the codec applies its FP32 scales.
    product = values.to(tl.bfloat16).to(tl.float32) * tl.load(scale + lanes * ss)
    tl.store(scaled + row * width + lanes, product)
    r = tl.arange(0, rope_width)
    position = tl.load(pe + batch * ps0 + head * ps1 + r * ps2)
    tl.store(rotary + row * rope_width + r, position)


def prepare_query(x, pe, scale):
    batch, heads, width = x.shape
    scaled = torch.empty(x.shape, device=x.device, dtype=torch.float32)
    rotary = torch.empty(pe.shape, device=pe.device, dtype=torch.bfloat16)
    if x.dtype == torch.bfloat16 and pe.dtype == torch.bfloat16 and scale.dtype == torch.float32:
        from tkv.libtkv import get_mla_glue, load_capi

        capi, glue = load_capi(), get_mla_glue()
        if capi is not None and glue is not None:
            capi.mla_prepare_query_bf16(
                glue,
                x,
                pe,
                scale,
                scaled,
                rotary,
                batch,
                heads,
                width,
                pe.shape[2],
                *x.stride(),
                *pe.stride(),
                scale.stride(0),
                torch.cuda.current_stream(x.device).cuda_stream,
            )
            return scaled, rotary
    with torch.cuda.device(x.device):
        _prepare_query[(heads, batch)](
            x,
            pe,
            scale,
            scaled,
            rotary,
            *x.stride(),
            *pe.stride(),
            scale.stride(0),
            heads,
            width,
            pe.shape[2],
        )
    return scaled, rotary
