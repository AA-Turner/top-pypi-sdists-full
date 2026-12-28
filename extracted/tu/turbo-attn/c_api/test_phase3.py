# SPDX-License-Identifier: Apache-2.0
"""Phase 3 Verification Suite: KDA planner + native CUDA decode_logits, linear_chain, causal_conv4."""

from __future__ import annotations

import os
import sys

import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.environ.get(
    "BUILD_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
)
sys.path.insert(0, ROOT)
sys.path.insert(0, BUILD_DIR)

import _tkv_capi  # noqa: E402


def test_kda_planner():
    # Single-token decode -> mode 0 (DECODE_LOGITS)
    mode, tile, chunks, fast = _tkv_capi.plan_kda_step(4, 1, 128, 128, 0)
    assert (mode, tile, chunks, fast) == (0, 32, 4, 1)
    # Speculative verify chain -> mode 1 (LINEAR_CHAIN)
    mode, tile, chunks, fast = _tkv_capi.plan_kda_step(4, 6, 128, 128, 1)
    assert (mode, tile, chunks, fast) == (1, 32, 4, 1)
    # Long prefill -> mode 2 (CHUNKED_PREFILL)
    mode, tile, chunks, fast = _tkv_capi.plan_kda_step(2, 100, 128, 128, 0)
    assert (mode, tile, chunks, fast) == (2, 32, 8, 1)
    print("[phase3] KDA step planner: PASS")


def test_kda_decode_logits_parity(kda_fatbin: str):
    from tkv.runtime._kda_decode_logits import decode as triton_decode

    mod = _tkv_capi.kda_mod_load(kda_fatbin)
    stream = torch.cuda.current_stream().cuda_stream
    torch.manual_seed(99)

    B, H, HV, DK, DV, SLOTS = 4, 4, 8, 128, 128, 16
    for lower_bound in (None, -5.0):
        for use_norm in (True, False):
            q = torch.randn(B, 1, H, DK, dtype=torch.bfloat16, device="cuda") * 0.5
            k = torch.randn(B, 1, H, DK, dtype=torch.bfloat16, device="cuda") * 0.5
            v = torch.randn(B, 1, HV, DV, dtype=torch.bfloat16, device="cuda") * 0.5
            g = torch.randn(B, 1, HV, DK, dtype=torch.bfloat16, device="cuda") * 0.5
            beta = torch.randn(B, 1, HV, dtype=torch.bfloat16, device="cuda") * 0.5
            a_log = torch.randn(HV, dtype=torch.float32, device="cuda") * 0.3
            dt_bias = torch.randn(HV, DK, dtype=torch.float32, device="cuda") * 0.3
            state_tri = torch.randn(SLOTS, HV, DV, DK, dtype=torch.float32, device="cuda") * 0.1
            state_cu = state_tri.clone()
            slots = torch.tensor([2, 5, 11, 14], dtype=torch.int32, device="cuda")

            out_tri = triton_decode(
                q, k, v, g, beta, state_tri, slots, a_log, dt_bias, lower_bound, use_norm
            )
            out_cu = torch.empty_like(v)
            _tkv_capi.kda_decode_logits_bf16(
                mod,
                q,
                k,
                v,
                g,
                beta,
                a_log,
                dt_bias,
                state_cu,
                slots,
                out_cu,
                B,
                H,
                HV,
                DK,
                DV,
                q.stride(0),
                k.stride(0),
                v.stride(0),
                g.stride(0),
                beta.stride(0),
                beta.stride(2),
                slots.stride(0),
                state_cu.stride(0),
                1 if lower_bound is not None else 0,
                float(lower_bound or 0.0),
                1 if use_norm else 0,
                0,
                stream,
            )
            torch.cuda.synchronize()

            d_out = (out_cu.float() - out_tri.float()).abs().max().item()
            d_st = (state_cu - state_tri).abs().max().item()
            assert d_out <= 2e-2 and d_st <= 1e-4, (
                f"KDA decode mismatch (lower={lower_bound}, norm={use_norm}): d_out={d_out}, d_st={d_st}"
            )
    print(
        "[phase3] KDA native CUDA decode_logits (softplus & lower_bound, norm=0/1) vs Triton: PASS"
    )


def test_kda_linear_chain_and_conv4(kda_fatbin: str):
    mod = _tkv_capi.kda_mod_load(kda_fatbin)
    stream = torch.cuda.current_stream().cuda_stream
    torch.manual_seed(101)

    # 1. linear_chain (T=4) vs 4 sequential single-token calls
    B, T, H, HV, DK, DV, SLOTS = 2, 4, 4, 8, 128, 128, 8
    q = torch.randn(B, T, H, DK, dtype=torch.bfloat16, device="cuda") * 0.5
    k = torch.randn(B, T, H, DK, dtype=torch.bfloat16, device="cuda") * 0.5
    v = torch.randn(B, T, HV, DV, dtype=torch.bfloat16, device="cuda") * 0.5
    g = torch.randn(B, T, HV, DK, dtype=torch.bfloat16, device="cuda") * 0.5
    beta = torch.randn(B, T, HV, dtype=torch.bfloat16, device="cuda") * 0.5
    a_log = torch.randn(HV, dtype=torch.float32, device="cuda") * 0.2
    dt_bias = torch.randn(HV, DK, dtype=torch.float32, device="cuda") * 0.2
    state_chain = torch.randn(SLOTS, HV, DV, DK, dtype=torch.float32, device="cuda") * 0.1
    state_seq = state_chain.clone()
    slots = torch.tensor([1, 6], dtype=torch.int32, device="cuda")

    out_chain = torch.empty_like(v)
    _tkv_capi.kda_linear_chain_bf16(
        mod,
        q,
        k,
        v,
        g,
        beta,
        a_log,
        dt_bias,
        state_chain,
        slots,
        out_chain,
        B,
        T,
        H,
        HV,
        DK,
        DV,
        q.stride(0),
        q.stride(1),
        k.stride(0),
        k.stride(1),
        v.stride(0),
        v.stride(1),
        g.stride(0),
        g.stride(1),
        beta.stride(0),
        beta.stride(1),
        slots.stride(0),
        state_chain.stride(0),
        0,
        0.0,
        1,
        1,
        0,
        stream,
    )
    out_seq = torch.empty_like(v)
    for t in range(T):
        qt, kt, vt, gt, bt = (
            q[:, t : t + 1].contiguous(),
            k[:, t : t + 1].contiguous(),
            v[:, t : t + 1].contiguous(),
            g[:, t : t + 1].contiguous(),
            beta[:, t : t + 1].contiguous(),
        )
        ot = torch.empty_like(vt)
        _tkv_capi.kda_decode_logits_bf16(
            mod,
            qt,
            kt,
            vt,
            gt,
            bt,
            a_log,
            dt_bias,
            state_seq,
            slots,
            ot,
            B,
            H,
            HV,
            DK,
            DV,
            qt.stride(0),
            kt.stride(0),
            vt.stride(0),
            gt.stride(0),
            bt.stride(0),
            bt.stride(2),
            slots.stride(0),
            state_seq.stride(0),
            0,
            0.0,
            1,
            0,
            stream,
        )
        out_seq[:, t : t + 1].copy_(ot)
    torch.cuda.synchronize()
    assert torch.equal(out_chain, out_seq) and torch.equal(state_chain, state_seq)
    print(
        "[phase3] KDA native CUDA linear_chain (T=4) vs sequential decode: BIT-EXACT PARITY — PASS"
    )

    # 2. causal_conv4 vs PyTorch reference
    B2, C, SLOTS2 = 3, 256, 8
    lens = [5, 1, 12]
    cu = torch.tensor([0, 5, 6, 18], dtype=torch.int32, device="cuda")
    T_tot = sum(lens)
    x = torch.randn(T_tot, C, dtype=torch.bfloat16, device="cuda")
    w = torch.randn(C, 4, dtype=torch.bfloat16, device="cuda")
    prior = torch.randn(SLOTS2, C, 4, dtype=torch.bfloat16, device="cuda")
    s2 = torch.tensor([0, 3, 7], dtype=torch.int32, device="cuda")
    has_init = torch.tensor([1, 0, 1], dtype=torch.uint8, device="cuda")
    out_conv = torch.empty_like(x)
    _tkv_capi.kda_causal_conv4_bf16(
        mod,
        x,
        w,
        prior,
        cu,
        s2,
        has_init,
        out_conv,
        B2,
        T_tot,
        C,
        x.stride(0),
        w.stride(0),
        prior.stride(0),
        prior.stride(1),
        stream,
    )
    torch.cuda.synchronize()

    ref_parts = []
    off = 0
    for i, L in enumerate(lens):
        xi = x[off : off + L].float()
        if has_init[i].item():
            pi = prior[s2[i].item(), :, 1:4].float().T  # 3 preceding tokens
        else:
            pi = torch.zeros(3, C, dtype=torch.float32, device="cuda")
        cat = torch.cat([pi, xi], dim=0)  # [L+3, C]
        acc = sum(cat[tap : tap + L] * w[:, tap].float().unsqueeze(0) for tap in range(4))
        ref_parts.append(F.silu(acc).to(torch.bfloat16))
        off += L
    ref_conv = torch.cat(ref_parts, dim=0)
    d_conv = (out_conv.float() - ref_conv.float()).abs().max().item()
    assert d_conv <= 2e-2, f"KDA causal_conv4 diff={d_conv}"
    print(f"[phase3] KDA native CUDA causal_conv4 vs PyTorch ref (max_diff={d_conv:.5f}): PASS")


if __name__ == "__main__":
    kda_fb = sys.argv[1]
    test_kda_planner()
    test_kda_decode_logits_parity(kda_fb)
    test_kda_linear_chain_and_conv4(kda_fb)
    print("[phase3] ALL PASS")
