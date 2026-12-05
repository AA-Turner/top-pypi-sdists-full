# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""In-place online-softmax reduction of normalized attention partitions."""

import torch
import triton
import triton.language as tl
from triton.language.extra.cuda import libdevice


@triton.jit
def _merge_partial_kernel(
    A,
    AL,
    ROWS,
    P,
    PL,
    OUT,
    out_row,
    out_head,
    out_dim,
    a_row,
    a_head,
    a_dim,
    al_row,
    al_head,
    p_row,
    p_head,
    p_dim,
    pl_row,
    pl_head,
    rows_stride,
    H: tl.constexpr,
    D: tl.constexpr,
    INDEXED: tl.constexpr,
    INIT: tl.constexpr,
    FINAL: tl.constexpr,
    BLOCK_H: tl.constexpr,
    BLOCK_D: tl.constexpr,
):
    row = tl.program_id(0).to(tl.int64)
    h = tl.program_id(1) * BLOCK_H + tl.arange(0, BLOCK_H)
    d = tl.arange(0, BLOCK_D)
    if INDEXED:
        dst = tl.load(ROWS + row * rows_stride).to(tl.int64)
    else:
        dst = row
    mask = (h[:, None] < H) & (d[None, :] < D)
    part = P + row * p_row + h[:, None] * p_head + d[None, :] * p_dim
    part_o = tl.load(part, mask=mask, other=0.0).to(tl.float32)
    if not INIT or not FINAL:
        part_lse = tl.load(PL + row * pl_row + h * pl_head, mask=h < H, other=0.0)
    if INIT:
        merged = part_o
        if not FINAL:
            new_lse = part_lse
    else:
        old_lse = tl.load(AL + dst * al_row + h * al_head, mask=h < H, other=0.0)
        new_lse = tl.maximum(old_lse, part_lse) + libdevice.log1p(
            libdevice.exp(-tl.abs(old_lse - part_lse))
        )
        # logaddexp returns the same infinity for equal infinite inputs.
        equal_inf = (old_lse == part_lse) & (tl.abs(old_lse) == float("inf"))
        new_lse = tl.where(equal_inf, old_lse, new_lse)
        old_w = libdevice.exp(old_lse - new_lse)
        part_w = libdevice.exp(part_lse - new_lse)
        acc = A + dst * a_row + h[:, None] * a_head + d[None, :] * a_dim
        old_o = tl.load(acc, mask=mask, other=0.0)
        merged = old_o * old_w[:, None] + part_o * part_w[:, None]
    out = OUT + dst * out_row + h[:, None] * out_head + d[None, :] * out_dim
    tl.store(out, merged, mask=mask)
    if not FINAL:
        tl.store(AL + dst * al_row + h * al_head, new_lse, mask=h < H)


def merge_partial_(
    acc_o: torch.Tensor,
    acc_lse: torch.Tensor,
    rows: torch.Tensor | None,
    o: torch.Tensor,
    lse: torch.Tensor,
    *,
    initialize: bool = False,
    output: torch.Tensor | None = None,
) -> None:
    """Merge one partial into FP32 output and natural-log LSE accumulators.

    Outputs have layout [rows, heads, value_dim] and LSEs [rows, heads].
    A row map must contain distinct, in-range destination rows. With no
    map, update every row. Tensors may be strided. Writable elements must
    be disjoint and partials must not alias the accumulators.

    On the first tile, `initialize` copies its normalized output and LSE
    without reading previous state. For the final tile, `output` receives
    the merged values in its dtype and the accumulators remain untouched.
    """
    if acc_o.ndim != 3 or o.ndim != 3 or acc_o.shape[1:] != o.shape[1:]:
        raise ValueError("attention outputs must have matching head and value dimensions")
    if acc_lse.shape != acc_o.shape[:2] or lse.shape != o.shape[:2]:
        raise ValueError("LSE shapes must match their output rows and heads")
    if any(t.dtype != torch.float32 for t in (acc_o, acc_lse, lse)):
        raise TypeError("accumulators and partial LSE must be float32")
    if o.dtype not in (torch.float16, torch.bfloat16, torch.float32):
        raise TypeError("partial attention output must be float16, bfloat16, or float32")
    if not acc_o.is_cuda or any(t.device != acc_o.device for t in (acc_lse, o, lse)):
        raise ValueError("all tensors must be on the same CUDA device")
    if rows is None:
        if o.shape[0] != acc_o.shape[0]:
            raise ValueError("a partial covering a subset of rows requires a row map")
    elif (
        rows.shape != (o.shape[0],)
        or rows.device != o.device
        or rows.dtype not in (torch.int32, torch.int64)
    ):
        raise ValueError("row map must be a CUDA int32/int64 vector with one index per partial row")
    if output is not None:
        if output.shape != acc_o.shape or output.device != acc_o.device:
            raise ValueError("final output must match the accumulator shape and device")
        if output.dtype not in (torch.float16, torch.bfloat16, torch.float32):
            raise TypeError("final output must be float16, bfloat16, or float32")
    dst = acc_o if output is None else output
    n, h, d = o.shape
    if n == 0 or h == 0:
        return
    block_h = 4
    _merge_partial_kernel[(n, triton.cdiv(h, block_h))](
        acc_o,
        acc_lse,
        acc_lse if rows is None else rows,
        o,
        lse,
        dst,
        *dst.stride(),
        *acc_o.stride(),
        *acc_lse.stride(),
        *o.stride(),
        *lse.stride(),
        0 if rows is None else rows.stride(0),
        H=h,
        D=d,
        INDEXED=rows is not None,
        INIT=initialize,
        FINAL=output is not None,
        BLOCK_H=block_h,
        BLOCK_D=triton.next_power_of_2(max(1, d)),
        enable_fp_fusion=False,
    )
