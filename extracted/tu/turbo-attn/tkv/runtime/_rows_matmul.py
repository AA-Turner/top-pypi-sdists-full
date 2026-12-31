# SPDX-License-Identifier: Apache-2.0
"Row-wise matrix multiplication with batch-independent output rows."

from __future__ import annotations

import math

import torch
import triton
import triton.language as tl

_BM = 16
_BK = 32
_BN = 64


@triton.jit
def _rows_mm_kernel(
    x_ptr,
    w_ptr,
    o_ptr,
    M,
    K,
    N,
    sx_m,
    sx_h,
    sw_h,
    so_m,
    so_h,
    IEEE: tl.constexpr,
    BM: tl.constexpr,
    BK: tl.constexpr,
    BN: tl.constexpr,
):
    pid_m = tl.program_id(0)
    h = tl.program_id(1)
    pid_n = tl.program_id(2)
    rm = pid_m * BM + tl.arange(0, BM)
    rn = pid_n * BN + tl.arange(0, BN)
    acc = tl.zeros((BM, BN), dtype=tl.float32)
    for k0 in range(0, K, BK):
        rk = k0 + tl.arange(0, BK)
        a = tl.load(
            x_ptr + h * sx_h + rm[:, None] * sx_m + rk[None, :],
            mask=(rm[:, None] < M) & (rk[None, :] < K),
            other=0.0,
        )
        b = tl.load(
            w_ptr + h * sw_h + rk[:, None] * N + rn[None, :],
            mask=(rk[:, None] < K) & (rn[None, :] < N),
            other=0.0,
        )
        if IEEE:
            acc += tl.dot(a, b, input_precision="ieee")
        else:
            acc += tl.dot(a, b)
    tl.store(
        o_ptr + h * so_h + rm[:, None] * so_m + rn[None, :],
        acc.to(o_ptr.dtype.element_ty),
        mask=(rm[:, None] < M) & (rn[None, :] < N),
    )


def _destination(out: torch.Tensor | None, shape: tuple[int, ...], x: torch.Tensor) -> torch.Tensor:
    "The buffer the product lands in: the caller's `out` viewed at the kernel's flat shape, else a new one."
    if out is None:
        return torch.empty(*shape, dtype=x.dtype, device=x.device)
    if out.dtype != x.dtype or out.numel() != math.prod(shape) or not out.is_contiguous():
        raise ValueError(
            f"rows_matmul: out {tuple(out.shape)} {out.dtype} cannot hold {shape} {x.dtype}"
        )
    return out.view(*shape)


def rows_matmul(
    x: torch.Tensor,
    w: torch.Tensor,
    out: torch.Tensor | None = None,
    gate: torch.Tensor | None = None,
    *,
    one_order: bool = False,
) -> torch.Tensor:
    """Multiply rows of `x` by a shared or per-head matrix `w`, into `out` when given (contiguous, the result's shape).

    With a `gate` of the result's shape, the product times its sigmoid, rounded once (bf16 and fp16 on the card).
    With `one_order` a row has the same bits whatever rows stand beside it."""
    if x.dtype != w.dtype:
        raise TypeError(f"rows_matmul: x is {x.dtype} but w is {w.dtype}")
    from tkv.kernels.cuda_rows_matmul import rows_matmul_cuda, takes

    if x.is_cuda and takes(x.shape[-1], w.shape[-1], x.dtype):
        shape = (*x.shape[:-1], w.shape[-1])
        if out is None:
            out = torch.empty(shape, dtype=x.dtype, device=x.device)
        flat = (lambda t: t) if x.dim() == 3 else (lambda t: t.reshape(-1, 1, t.shape[-1]))
        rows_matmul_cuda(
            flat(x if x.stride(-1) == 1 else x.contiguous()),
            w.contiguous(),
            flat(out),
            None if gate is None else flat(gate.view(shape)),
            one_order,
        )
        return out
    if gate is not None:
        raise NotImplementedError(f"rows_matmul: a gate on {x.dtype} {tuple(w.shape)}")
    w = w.contiguous()
    x = x.contiguous()
    k = x.shape[-1]
    if w.dim() == 2:
        if w.shape[0] != k:
            raise ValueError(f"rows_matmul: x has {k} lanes, w is {tuple(w.shape)}")
        n = w.shape[1]
        flat = x.reshape(-1, k)
        rows, heads = flat.shape[0], 1
        out = _destination(out, (rows, n), x)
        sx_m, sx_h, sw_h, so_m, so_h = k, 0, 0, n, 0
        result_shape = (*x.shape[:-1], n)
    elif w.dim() == 3:
        if x.dim() != 3 or x.shape[1] != w.shape[0] or w.shape[1] != k:
            raise ValueError(
                f"rows_matmul: per-head w {tuple(w.shape)} needs x (T, H, K), got {tuple(x.shape)}"
            )
        n = w.shape[2]
        rows, heads = x.shape[0], x.shape[1]
        out = _destination(out, (rows, heads, n), x)
        sx_m, sx_h, sw_h, so_m, so_h = heads * k, k, k * n, heads * n, n
        flat = x
        result_shape = (rows, heads, n)
    else:
        raise ValueError(f"rows_matmul: w must be 2-D or 3-D, got {tuple(w.shape)}")
    if rows == 0:
        return out.reshape(result_shape)
    grid = (triton.cdiv(rows, _BM), heads, triton.cdiv(n, _BN))
    _rows_mm_kernel[grid](
        flat,
        w,
        out,
        rows,
        k,
        n,
        sx_m,
        sx_h,
        sw_h,
        so_m,
        so_h,
        IEEE=x.dtype == torch.float32,
        BM=_BM,
        BK=_BK,
        BN=_BN,
    )
    return out.reshape(result_shape)
