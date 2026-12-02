# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Tests that realistic prefill workloads compile no kernels after prewarming; requires CUDA and nvidia-cutlass-dsl."

from __future__ import annotations

import pytest
import torch

pytestmark = pytest.mark.skipif(not torch.cuda.is_available(), reason="requires CUDA")


# Qwen3.5-0.8B full-attention geometry — the canonical Matrix A cell.
HEAD_DIM = 256
NUM_Q_HEADS = 8
NUM_KV_HEADS = 2
PAGE_SIZE = 64
K_BW = V_BW = 4


def _dispatch():
    return pytest.importorskip(
        "tkv.kernels.cuda.prefill.turbo_prefill_dispatch",
        reason="requires nvidia-cutlass-dsl",
    )


def _paged_inputs(*, s_q: int, s_kv: int, batch: int, device, dtype=torch.bfloat16):
    "Creates a paged-codec prefill batch with random contents."
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    k_pd = (HEAD_DIM * K_BW + 7) // 8
    v_pd = (HEAD_DIM * V_BW + 7) // 8
    layout = fused_cs_layout(
        num_kv_heads=NUM_KV_HEADS, k_packed_dim=k_pd, v_packed_dim=v_pd, page_size=1
    )
    pages_per_seq = (s_kv + PAGE_SIZE - 1) // PAGE_SIZE
    num_pages = pages_per_seq * batch
    kv_cache = torch.randint(
        0, 255, (num_pages, PAGE_SIZE, int(layout["total_bytes"])), dtype=torch.uint8, device=device
    )
    block_table = (
        torch.arange(num_pages, dtype=torch.int32, device=device)
        .reshape(batch, pages_per_seq)
        .contiguous()
    )
    return dict(
        q=torch.randn(s_q * batch, NUM_Q_HEADS, HEAD_DIM, dtype=dtype, device=device) * 0.1,
        kv_cache=kv_cache,
        seq_lens=torch.full((batch,), s_kv, dtype=torch.int32, device=device),
        block_table=block_table,
        cu_seqlens_q=torch.arange(0, (batch + 1) * s_q, s_q, dtype=torch.int32, device=device),
        k_packed_dim=k_pd,
        v_packed_dim=v_pd,
    )


def _fresh(*, s_q: int, s_kv: int, batch: int, device, dtype=torch.bfloat16):
    cached = max(0, s_kv - s_q)
    return dict(
        fresh_key=torch.randn(s_q * batch, NUM_KV_HEADS, HEAD_DIM, dtype=dtype, device=device)
        * 0.1,
        fresh_value=torch.randn(s_q * batch, NUM_KV_HEADS, HEAD_DIM, dtype=dtype, device=device)
        * 0.1,
        fresh_cached_len=torch.full((batch,), cached, dtype=torch.int32, device=device),
        fresh_off=(
            torch.arange(0, batch * s_q, s_q, dtype=torch.int32, device=device) - int(cached)
        ).to(torch.int32),
    )


def _serving_like_workload(device) -> None:
    "Exercises serving-like prefill shapes and verifies they require no new kernels."
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        turbo_prefill_from_paged_cache_varlen,
    )

    scale = float(HEAD_DIM) ** -0.5
    # (s_q, s_kv, batch, hybrid) — chunked prefill of a 16k prompt at
    # chunk 2048, then the same at batch 4 and 16, plus a single long
    # sequence many chunks deep (S_kv >> total_q → varlen at B==1).
    cases = [
        (2048, 2048, 1, False),
        (2048, 4096, 1, True),
        (2048, 8192, 1, True),
        (2048, 16384, 1, True),
        (1024, 20480, 1, True),
        (512, 2048, 4, False),
        (512, 8192, 4, True),
        (256, 16384, 4, True),
        (128, 16384, 16, True),
        (64, 4096, 16, True),
        (2048, 34816, 1, True),
    ]
    for s_q, s_kv, batch, hybrid in cases:
        inputs = _paged_inputs(s_q=s_q, s_kv=s_kv, batch=batch, device=device)
        extra = _fresh(s_q=s_q, s_kv=s_kv, batch=batch, device=device) if hybrid else {}
        turbo_prefill_from_paged_cache_varlen(
            num_kv_heads=NUM_KV_HEADS,
            head_dim=HEAD_DIM,
            k_centroids=_centroids(K_BW, device),
            v_centroids=_centroids(V_BW, device),
            k_bit_width=K_BW,
            v_bit_width=V_BW,
            causal=True,
            softmax_scale=scale,
            s_kv_py=s_kv,
            **inputs,
            **extra,
        )
        torch.cuda.synchronize(device)
        del inputs, extra
        torch.cuda.empty_cache()


def _centroids(bw: int, device):
    from tkv._codebooks import get_codebook

    return get_codebook(bw).to(device).contiguous().float()


#: Speculative width the verify workload below runs at (``1 + n_draft``
#: for n_draft=5, the served MTP configuration).
MTP_BLOCK_M = 6
#: Batch sizes a scheduler can present to the verify band. Each maps to
#: a split count, and each distinct split count is a separate kernel.
MTP_NUM_SEQS = (1, 2, 3, 4)


def _mtp_verify_workload(device) -> None:
    "Exercises speculative-decode verify workloads across batches and context lengths."
    from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M
    from tkv.runtime.attend.turbo_prefill_paged_loader import (
        mtp_verify_num_splits,
        turbo_prefill_from_paged_cache_varlen,
    )

    scale = float(HEAD_DIM) ** -0.5
    for batch in MTP_NUM_SEQS:
        for s_kv in (4096, 16384):
            inputs = _paged_inputs(s_q=MTP_BLOCK_M, s_kv=s_kv, batch=batch, device=device)
            turbo_prefill_from_paged_cache_varlen(
                num_kv_heads=NUM_KV_HEADS,
                head_dim=HEAD_DIM,
                k_centroids=_centroids(K_BW, device),
                v_centroids=_centroids(V_BW, device),
                k_bit_width=K_BW,
                v_bit_width=V_BW,
                causal=True,
                softmax_scale=scale,
                s_kv_py=s_kv,
                num_splits=mtp_verify_num_splits(
                    num_seqs=batch,
                    block_m=MTP_BLOCK_M,
                    gqa_ratio=NUM_Q_HEADS // NUM_KV_HEADS,
                    num_kv_heads=NUM_KV_HEADS,
                    tile_m=PREFILL_VERIFY_TILE_M,
                    device=device,
                ),
                **inputs,
            )
            torch.cuda.synchronize(device)
            del inputs
            torch.cuda.empty_cache()


def _bypass_mtp_verify_workload(device) -> None:

    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M
    from tkv.kernels.loaders import BypassLoader
    from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits

    for batch in MTP_NUM_SEQS:
        for s_kv in (4096, 16384):
            pages_per_seq = (s_kv + PAGE_SIZE - 1) // PAGE_SIZE
            pages = pages_per_seq * batch
            k_paged = (
                torch.randn(
                    pages,
                    PAGE_SIZE,
                    NUM_KV_HEADS,
                    HEAD_DIM,
                    dtype=torch.bfloat16,
                    device=device,
                )
                * 0.1
            )
            v_paged = torch.randn_like(k_paged)
            turbo_prefill(
                (
                    torch.randn(
                        batch * MTP_BLOCK_M,
                        NUM_Q_HEADS,
                        HEAD_DIM,
                        dtype=torch.bfloat16,
                        device=device,
                    )
                    * 0.1
                ).unsqueeze(0),
                loader=BypassLoader.from_bf16(
                    k_paged,
                    v_paged,
                    is_paged=True,
                    paged_block_size=PAGE_SIZE,
                    page_table=torch.arange(pages, dtype=torch.int32, device=device).reshape(
                        batch, pages_per_seq
                    ),
                ),
                causal=True,
                softmax_scale=float(HEAD_DIM) ** -0.5,
                cu_seqlens_q=torch.arange(
                    0,
                    (batch + 1) * MTP_BLOCK_M,
                    MTP_BLOCK_M,
                    dtype=torch.int32,
                    device=device,
                ),
                cu_seqlens_k=torch.arange(
                    0, (batch + 1) * s_kv, s_kv, dtype=torch.int32, device=device
                ),
                num_splits=mtp_verify_num_splits(
                    num_seqs=batch,
                    block_m=MTP_BLOCK_M,
                    gqa_ratio=NUM_Q_HEADS // NUM_KV_HEADS,
                    num_kv_heads=NUM_KV_HEADS,
                    tile_m=PREFILL_VERIFY_TILE_M,
                    device=device,
                ),
            )
            torch.cuda.synchronize(device)
            del k_paged, v_paged
            torch.cuda.empty_cache()


def test_prewarm_closes_the_prefill_compile_closure() -> None:
    """Zero ``cute.compile`` calls after the boot prewarm. The whole point."""
    dispatch = _dispatch()
    from tkv.runtime.attend.prewarm import prewarm_prefill_kernels

    device = torch.device("cuda")
    report = prewarm_prefill_kernels(
        device=device,
        head_dim=HEAD_DIM,
        num_q_heads=NUM_Q_HEADS,
        num_kv_heads=NUM_KV_HEADS,
        page_size=PAGE_SIZE,
        k_bit_width=K_BW,
        v_bit_width=V_BW,
        sliding_windows=(None,),
    )
    assert not report.skipped, (
        "prewarm variants failed to run, so they warmed nothing: "
        f"{report.skipped}. A skipped variant is a cold kernel, not a warm one."
    )

    after_warm = set(dispatch.kernel_cache_keys())
    _serving_like_workload(device)
    leaked = [k for k in dispatch.kernel_cache_keys() if k not in after_warm]

    assert not leaked, (
        f"{len(leaked)} prefill kernel(s) compiled AFTER the prewarm — in production "
        "each of these is a multi-second cute.compile paid by a live request, "
        "serialising the scheduler step for every in-flight sequence.\n"
        "Uncovered cache key(s):\n  " + "\n  ".join(repr(k) for k in leaked) + "\n\n"
        "Extend tkv.runtime.attend.prewarm.prewarm_prefill_kernels to drive whatever "
        "axis these differ on. Do NOT relax this assertion."
    )


def test_prewarm_closes_the_mtp_verify_closure() -> None:
    "Tests that prewarming the verify band prevents new kernels during MTP verification."
    dispatch = _dispatch()
    from tkv.runtime.attend.prewarm import prewarm_prefill_kernels

    device = torch.device("cuda")
    report = prewarm_prefill_kernels(
        device=device,
        head_dim=HEAD_DIM,
        num_q_heads=NUM_Q_HEADS,
        num_kv_heads=NUM_KV_HEADS,
        page_size=PAGE_SIZE,
        k_bit_width=K_BW,
        v_bit_width=V_BW,
        sliding_windows=(None,),
        mtp_block_m=MTP_BLOCK_M,
        mtp_num_seqs=MTP_NUM_SEQS,
    )
    assert not report.skipped, (
        "prewarm variants failed to run, so they warmed nothing: "
        f"{report.skipped}. A skipped variant is a cold kernel, not a warm one."
    )

    after_warm = set(dispatch.kernel_cache_keys())
    _mtp_verify_workload(device)
    leaked = [k for k in dispatch.kernel_cache_keys() if k not in after_warm]

    assert not leaked, (
        f"{len(leaked)} MTP-verify prefill kernel(s) compiled AFTER the prewarm. "
        "The trailing element of each key is num_splits — a constexpr the verify "
        "band alone varies.\n"
        "Uncovered cache key(s):\n  " + "\n  ".join(repr(k) for k in leaked) + "\n\n"
        "Extend the verify sweep in tkv.runtime.attend.prewarm."
    )


def test_prewarm_is_idempotent() -> None:
    "Tests that repeated prewarming compiles no additional kernels."
    dispatch = _dispatch()
    from tkv.runtime.attend.prewarm import prewarm_prefill_kernels

    kwargs = dict(
        device=torch.device("cuda"),
        head_dim=HEAD_DIM,
        num_q_heads=NUM_Q_HEADS,
        num_kv_heads=NUM_KV_HEADS,
        page_size=PAGE_SIZE,
        k_bit_width=K_BW,
        v_bit_width=V_BW,
        sliding_windows=(None,),
    )
    prewarm_prefill_kernels(**kwargs)
    before = len(dispatch.kernel_cache_keys())
    second = prewarm_prefill_kernels(**kwargs)
    assert second.num_compiled == 0, (
        "a repeated prewarm compiled "
        f"{second.num_compiled} more kernel(s): {second.compiled}. The prewarm's probe "
        "inputs are producing unstable cache keys, so what it warms is not what serving hits."
    )
    assert len(dispatch.kernel_cache_keys()) == before


def test_bypass_route_prewarm_closes_its_closure() -> None:
    "Tests that prewarming prevents new kernels on the raw bf16 paged route."
    dispatch = _dispatch()
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader
    from tkv.runtime.attend.prewarm import prewarm_prefill_kernels

    device = torch.device("cuda")
    report = prewarm_prefill_kernels(
        device=device,
        head_dim=HEAD_DIM,
        num_q_heads=NUM_Q_HEADS,
        num_kv_heads=NUM_KV_HEADS,
        page_size=PAGE_SIZE,
        sliding_windows=(None,),
        include_codec=False,
        include_bypass=True,
        # The bf16 route has its own verify band
        # (``BypassBf16Attend.mtp_verify_prefill``) on the same split grid,
        # and the loader kind is a kernel-key axis, so the codec's warm
        # verify variants do not cover it.
        mtp_block_m=MTP_BLOCK_M,
        mtp_num_seqs=MTP_NUM_SEQS,
    )
    assert not report.skipped, f"bypass prewarm variants failed: {report.skipped}"

    after_warm = set(dispatch.kernel_cache_keys())
    _bypass_mtp_verify_workload(device)
    for s_q, s_kv in ((2048, 2048), (512, 16384), (256, 20480)):
        pages = (s_kv + PAGE_SIZE - 1) // PAGE_SIZE
        k_paged = (
            torch.randn(
                pages, PAGE_SIZE, NUM_KV_HEADS, HEAD_DIM, dtype=torch.bfloat16, device=device
            )
            * 0.1
        )
        v_paged = torch.randn_like(k_paged) * 0.1
        loader = BypassLoader.from_bf16(
            k_paged,
            v_paged,
            is_paged=True,
            paged_block_size=PAGE_SIZE,
            page_table=torch.arange(pages, dtype=torch.int32, device=device).reshape(1, pages),
        )
        turbo_prefill(
            (
                torch.randn(s_q, NUM_Q_HEADS, HEAD_DIM, dtype=torch.bfloat16, device=device) * 0.1
            ).unsqueeze(0),
            loader=loader,
            causal=True,
            softmax_scale=float(HEAD_DIM) ** -0.5,
            cu_seqlens_q=torch.tensor([0, s_q], dtype=torch.int32, device=device),
            cu_seqlens_k=torch.tensor([0, s_kv], dtype=torch.int32, device=device),
        )
        torch.cuda.synchronize(device)
        del k_paged, v_paged, loader
        torch.cuda.empty_cache()

    leaked = [k for k in dispatch.kernel_cache_keys() if k not in after_warm]
    assert not leaked, (
        f"{len(leaked)} bypass prefill kernel(s) compiled after the prewarm:\n  "
        + "\n  ".join(repr(k) for k in leaked)
    )
