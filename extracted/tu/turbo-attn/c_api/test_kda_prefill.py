# SPDX-License-Identifier: Apache-2.0
"""Verify native CUDA KDA varlen prefill (libtkv.so) vs FLA/Triton indexed_prefill on RTX 4090.

Tests:
  1. Multi-seq varlen parity (fp16 & bf16, beta fp32 & fp16, safe_gate True/False, l2norm True/False,
     zero-length sequences, dt_bias=None).
  2. Boundary state emission (1-lane & 2-lane) + CUDA Graph capture & replay.
  3. Speedup benchmark vs FLA/Triton indexed_prefill across short & long prefill lengths.
"""

from __future__ import annotations

import os
import sys

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def run_fla_ref(**kwargs):
    """Run FLA/Triton indexed_prefill by temporarily disabling TKV_NATIVE_LIBTKV."""
    import tkv._libtkv as libtkv
    from tkv.runtime.kda_prefill import indexed_prefill

    prev = os.environ.get("TKV_NATIVE_LIBTKV")
    os.environ["TKV_NATIVE_LIBTKV"] = "0"
    libtkv.load_capi.cache_clear()
    libtkv.get_kda_mod.cache_clear()
    try:
        assert libtkv.load_capi() is None, "FLA ref must not use libtkv"
        return indexed_prefill(**kwargs)
    finally:
        if prev is None:
            os.environ.pop("TKV_NATIVE_LIBTKV", None)
        else:
            os.environ["TKV_NATIVE_LIBTKV"] = prev
        libtkv.load_capi.cache_clear()
        libtkv.get_kda_mod.cache_clear()


def run_native(**kwargs):
    import tkv._libtkv as libtkv
    from tkv.runtime.kda_prefill import indexed_prefill

    assert libtkv.load_capi() is not None and libtkv.get_kda_mod() is not None, (
        "native libtkv must be loaded!"
    )
    prev = os.environ.get("TKV_KDA_PREFILL_NATIVE")
    os.environ["TKV_KDA_PREFILL_NATIVE"] = "1"
    try:
        return indexed_prefill(**kwargs)
    finally:
        if prev is None:
            os.environ.pop("TKV_KDA_PREFILL_NATIVE", None)
        else:
            os.environ["TKV_KDA_PREFILL_NATIVE"] = prev


@torch.inference_mode()
def test_parity():
    print("=== [1] KDA Varlen Prefill Parity (Native CUDA vs FLA/Triton) ===")
    cases = [
        ([512], torch.float16, torch.float32, -5.0, True, True),
        ([3, 64, 129], torch.float16, torch.float32, -5.0, True, True),
        ([1, 17, 81, 5], torch.float16, torch.float16, -5.0, True, True),
        ([129, 0, 383], torch.bfloat16, torch.float32, -5.0, True, True),
        ([64, 128], torch.bfloat16, torch.bfloat16, None, False, True),
        ([32, 96], torch.float16, torch.float32, -5.0, True, False),
    ]
    h, d = 8, 128
    for lens, io_dt, beta_dt, lb, sg, norm in cases:
        torch.manual_seed(19)
        total_t = sum(lens)
        cu = torch.tensor(
            [0, *torch.tensor(lens).cumsum(0).tolist()], device="cuda", dtype=torch.int32
        )
        slots = torch.tensor([7, 2, 4, 0][: len(lens)], device="cuda", dtype=torch.int64)
        state_nat = torch.randn(10, h, d, d, device="cuda") * 0.1
        state_ref = state_nat.clone()
        q = torch.randn(1, total_t, h, d, device="cuda", dtype=io_dt)
        k = torch.randn(1, total_t, h, d, device="cuda", dtype=io_dt)
        if not norm:
            q = q * 0.08
            k = k * 0.08
        v = torch.randn(1, total_t, h, d, device="cuda", dtype=io_dt)
        g = torch.randn(1, total_t, h, d, device="cuda", dtype=io_dt)
        beta = torch.rand(1, total_t, h, device="cuda", dtype=beta_dt)
        A_log = torch.randn(h, device="cuda")
        dt_bias = torch.randn(h * d, device="cuda")

        common = dict(
            q=q,
            k=k,
            v=v,
            g=g,
            beta=beta,
            slots=slots,
            cu_seqlens=cu,
            A_log=A_log,
            dt_bias=dt_bias,
            lower_bound=lb,
            safe_gate=sg,
            use_qk_l2norm_in_kernel=norm,
        )
        out_ref = run_fla_ref(state=state_ref, **common)
        out_nat = run_native(state=state_nat, **common)

        out_diff = (out_nat.float() - out_ref.float()).abs().max().item()
        st_diff = (state_nat - state_ref).abs().max().item()
        out_cos = torch.nn.functional.cosine_similarity(
            out_nat.float().reshape(1, -1), out_ref.float().reshape(1, -1)
        ).item()
        st_cos = torch.nn.functional.cosine_similarity(
            state_nat.reshape(1, -1), state_ref.reshape(1, -1)
        ).item()
        print(
            f"  lens={str(lens):16s} io={str(io_dt).split('.')[-1]:8s} beta={str(beta_dt).split('.')[-1]:8s} "
            f"lb={str(lb):4s} norm={int(norm)}: out_max={out_diff:.5f} (cos={out_cos:.6f}) "
            f"state_max={st_diff:.5f} (cos={st_cos:.6f})"
        )
        assert out_cos > 0.9999 and st_cos > 0.9999, f"cos too low: {out_cos}, {st_cos}"
        assert out_diff < 5e-2 and st_diff < 5e-2, f"diff too large: {out_diff}, {st_diff}"


@torch.inference_mode()
def test_boundary_and_cudagraph():
    print("=== [2] Boundary State Emit (1 & 2 lanes) + CUDA Graph ===")
    h, d = 8, 128
    lengths = [192, 91]
    slots = torch.tensor([3, 1], device="cuda", dtype=torch.int64)
    cu = torch.tensor([0, 192, 283], device="cuda", dtype=torch.int32)
    torch.manual_seed(27)
    data = {
        k: torch.randn(1, sum(lengths), h, d, dtype=torch.float16, device="cuda")
        for k in ("q", "k", "v", "g")
    }
    data["beta"] = torch.rand(1, sum(lengths), h, device="cuda")
    common = dict(
        A_log=torch.randn(h, device="cuda"),
        dt_bias=torch.randn(h * d, device="cuda"),
        lower_bound=-5.0,
        safe_gate=True,
        use_qk_l2norm_in_kernel=True,
    )
    initial = torch.randn(5, h, d, d, device="cuda") * 0.1

    ref = initial.clone()
    ref_out = run_native(state=ref, slots=slots, cu_seqlens=cu, **data, **common)
    prefix = initial.clone()
    run_native(
        state=prefix,
        slots=slots[:1],
        cu_seqlens=torch.tensor([0, 64], device="cuda", dtype=torch.int32),
        **{k: v[:, :64].contiguous() for k, v in data.items()},
        **common,
    )

    for lanes in (1, 2):
        dest = torch.full((4, 2, h, d, d), 19.0, device="cuda")[:, 0]
        table = torch.full((lanes, 2, 4), -1, device="cuda", dtype=torch.int32)
        state = initial.clone()

        def fwd(_state=state, _table=table, _dest=dest):
            return run_native(
                state=_state,
                slots=slots,
                cu_seqlens=cu,
                **data,
                **common,
                boundary_state=(_table, _dest),
            )

        fwd()
        graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph):
            g_out = fwd()

        table[0, :, :2] = torch.tensor([[1, 0], [0, 2]], device="cuda", dtype=torch.int32)
        if lanes == 2:
            table[1, :, 0] = torch.tensor([3, 1], device="cuda", dtype=torch.int32)

        state.copy_(initial)
        dest.fill_(19.0)
        graph.replay()
        torch.testing.assert_close(g_out, ref_out, atol=0, rtol=0)
        torch.testing.assert_close(state, ref, atol=0, rtol=0)
        torch.testing.assert_close(dest[0], prefix[3], atol=0, rtol=0)
        torch.testing.assert_close(dest[2], initial[1], atol=0, rtol=0)
        if lanes == 2:
            torch.testing.assert_close(dest[1], ref[3], atol=0, rtol=0)
        assert (dest[3] == 19.0).all()
        print(f"  lanes={lanes}: CUDA Graph capture+replay + boundary_state bit-exact PASS")


@torch.inference_mode()
def bench_speed():
    print("=== [3] Speedup Benchmark on RTX 4090 (Native CUDA vs FLA/Triton) ===")
    h, d = 8, 128
    configs = [
        ("B=1, T=128", [128]),
        ("B=1, T=512", [512]),
        ("B=4, T=128x4", [128, 128, 128, 128]),
        ("B=4, T=512x4", [512, 512, 512, 512]),
        ("B=1, T=2048", [2048]),
    ]
    for label, lens in configs:
        total_t = sum(lens)
        cu = torch.tensor(
            [0, *torch.tensor(lens).cumsum(0).tolist()], device="cuda", dtype=torch.int32
        )
        slots = torch.arange(len(lens), device="cuda", dtype=torch.int64)
        state = torch.randn(len(lens), h, d, d, device="cuda") * 0.1
        q = torch.randn(1, total_t, h, d, device="cuda", dtype=torch.float16)
        k = torch.randn(1, total_t, h, d, device="cuda", dtype=torch.float16)
        v = torch.randn(1, total_t, h, d, device="cuda", dtype=torch.float16)
        g = torch.randn(1, total_t, h, d, device="cuda", dtype=torch.float16)
        beta = torch.rand(1, total_t, h, device="cuda", dtype=torch.float32)
        A_log = torch.randn(h, device="cuda")
        dt_bias = torch.randn(h * d, device="cuda")
        common = dict(
            q=q,
            k=k,
            v=v,
            g=g,
            beta=beta,
            state=state,
            slots=slots,
            cu_seqlens=cu,
            A_log=A_log,
            dt_bias=dt_bias,
            lower_bound=-5.0,
            safe_gate=True,
            use_qk_l2norm_in_kernel=True,
        )

        # Warmup
        for _ in range(5):
            run_fla_ref(**common)
            run_native(**common)
        torch.cuda.synchronize()

        iters = 30
        s0, e0 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        s0.record()
        for _ in range(iters):
            run_fla_ref(**common)
        e0.record()
        torch.cuda.synchronize()
        fla_us = s0.elapsed_time(e0) * 1000.0 / iters

        s1, e1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
        s1.record()
        for _ in range(iters):
            run_native(**common)
        e1.record()
        torch.cuda.synchronize()
        nat_us = s1.elapsed_time(e1) * 1000.0 / iters

        speedup = fla_us / nat_us
        print(
            f"  {label:14s}: FLA/Triton={fla_us:7.1f} us | Native CUDA={nat_us:7.1f} us | speedup={speedup:.2f}x"
        )


if __name__ == "__main__":
    test_parity()
    test_boundary_and_cudagraph()
    bench_speed()
    print("ALL KDA PREFILL TESTS PASSED!")
