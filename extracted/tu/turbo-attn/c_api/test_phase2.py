# SPDX-License-Identifier: Apache-2.0
"""Phase 2 Verification Suite: QSA (sparse_topk) + MLA planner & native CUDA glue on RTX 4090."""

from __future__ import annotations

import os
import sys

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.environ.get(
    "BUILD_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
)
sys.path.insert(0, ROOT)
sys.path.insert(0, BUILD_DIR)

import _tkv_capi  # noqa: E402


def test_mla_planner_parity():
    from tkv.kernels.turbo_attn_decode_mla import mla_auto_num_splits

    cases = 0
    for num_sms in (128, 170):
        for num_heads, gqa in ((16, 16), (32, 16), (128, 16)):
            groups = num_heads // gqa
            for batch in (1, 2, 4, 8, 16, 32):
                for seq_len in (128, 512, 1024, 4096, 16384, 65536):
                    # Latent body
                    body, splits, tt = _tkv_capi.plan_mla_decode(
                        batch, seq_len, num_heads, gqa, num_sms, 0, 0, 1
                    )
                    py_splits = mla_auto_num_splits(
                        seq_len, batch, num_heads, num_sms, groups=groups
                    )
                    assert body == 0 and splits == py_splits and tt == gqa, (
                        f"MLA latent mismatch at B={batch} L={seq_len}: C={splits} Py={py_splits}"
                    )
                    # Stream-K body
                    body_sk, splits_sk, tt_sk = _tkv_capi.plan_mla_decode(
                        batch, seq_len, num_heads, gqa, num_sms, 1, 1, 1
                    )
                    assert (body_sk, splits_sk, tt_sk) == (2, 0, 16)
                    cases += 2
    print(f"[phase2] MLA decode planner parity: {cases}/{cases} exact matches — PASS")


def test_qsa_sparse_topk_parity(topk_fatbin: str):
    from tkv.runtime.sparse_selection import _reference

    torch.manual_seed(123)
    rows, entries, k, base = 16, 4096, 64, 100
    scores = torch.randn(rows, entries, dtype=torch.float32, device="cuda")
    valid = torch.rand(rows, entries, device="cuda") > 0.15
    live = torch.randint(500, entries, (rows,), dtype=torch.int32, device="cuda")

    mod = _tkv_capi.qsa_mod_load(topk_fatbin)
    stream = torch.cuda.current_stream().cuda_stream

    for index_order in (0, 1):
        out_c = torch.empty(rows, k, dtype=torch.int64, device="cuda")
        _tkv_capi.qsa_sparse_topk_ids(
            mod,
            scores,
            valid,
            live,
            out_c,
            rows,
            entries,
            scores.stride(0),
            valid.stride(0),
            out_c.stride(0),
            k,
            base,
            index_order,
            0,
            stream,
        )
        torch.cuda.synchronize()
        ref = _reference(
            scores,
            valid,
            k=k,
            base=base,
            live=live,
            order="index" if index_order else "score",
        )
        assert torch.equal(out_c, ref), f"QSA topk mismatch (index_order={index_order})"
    print("[phase2] QSA native CUDA sparse_topk_ids (score & index order): BIT-EXACT PARITY — PASS")


def test_mla_glue_parity(mla_fatbin: str):
    from tkv.runtime.mla.output_gate import apply_output_gate
    from tkv.runtime.mla.query_rotation import prepare_query
    from tkv.runtime.mla.rope import try_mla_rope

    mod = _tkv_capi.mla_glue_load(mla_fatbin)
    stream = torch.cuda.current_stream().cuda_stream
    torch.manual_seed(77)

    # 1. output_gate (both element-wise and head-wise)
    for head_wise in (0, 1):
        T, H, W = 16, 16, 128
        val = torch.randn(T, H, W, dtype=torch.bfloat16, device="cuda")
        logits = torch.randn(T, H, 1 if head_wise else W, dtype=torch.bfloat16, device="cuda")
        ref = apply_output_gate(val, logits)
        out = torch.empty_like(val)
        _tkv_capi.mla_output_gate_bf16(
            mod,
            val,
            logits,
            out,
            T,
            H,
            W,
            val.stride(0),
            val.stride(1),
            val.stride(2),
            logits.stride(0),
            logits.stride(1),
            logits.stride(2),
            head_wise,
            stream,
        )
        torch.cuda.synchronize()
        diff = (out.float() - ref.float()).abs().max().item()
        assert diff <= 1e-3, f"mla_output_gate diff={diff}"
    print("[phase2] MLA native CUDA output_gate (head_wise=0,1) vs Triton: PASS")

    # 2. prepare_query
    B, H, W, RW = 8, 16, 512, 64
    x = torch.randn(B, H, W, dtype=torch.bfloat16, device="cuda")
    pe = torch.randn(B, H, RW, dtype=torch.bfloat16, device="cuda")
    scale = torch.randn(W, dtype=torch.float32, device="cuda")
    ref_s, ref_r = prepare_query(x, pe, scale)
    out_s = torch.empty_like(ref_s)
    out_r = torch.empty_like(ref_r)
    _tkv_capi.mla_prepare_query_bf16(
        mod,
        x,
        pe,
        scale,
        out_s,
        out_r,
        B,
        H,
        W,
        RW,
        x.stride(0),
        x.stride(1),
        x.stride(2),
        pe.stride(0),
        pe.stride(1),
        pe.stride(2),
        scale.stride(0),
        stream,
    )
    torch.cuda.synchronize()
    assert torch.equal(out_s, ref_s) and torch.equal(out_r, ref_r)
    print("[phase2] MLA native CUDA prepare_query vs Triton: BIT-EXACT PARITY — PASS")

    # 3. mla_rope (interleaved=0, 1)
    for interleaved in (0, 1):
        N, H, D, R, TROWS = 12, 16, 192, 64, 1024
        q = torch.randn(N, H, D, dtype=torch.bfloat16, device="cuda")
        k = torch.randn(N, R, dtype=torch.bfloat16, device="cuda")
        pos = torch.randint(0, TROWS, (N,), dtype=torch.int32, device="cuda")
        cos = torch.randn(TROWS, R, dtype=torch.float32, device="cuda")
        sin = torch.randn(TROWS, R, dtype=torch.float32, device="cuda")
        ref_q, ref_k = try_mla_rope(q, k, pos, cos, sin, interleaved=bool(interleaved))
        out_q = torch.empty_like(q)
        out_k = torch.empty_like(k)
        _tkv_capi.mla_rope_bf16(
            mod,
            q,
            k,
            pos,
            cos,
            sin,
            out_q,
            out_k,
            N,
            H,
            D,
            R,
            TROWS,
            q.stride(0),
            q.stride(1),
            k.stride(0),
            pos.stride(0),
            cos.stride(0),
            sin.stride(0),
            interleaved,
            0,
            stream,
        )
        torch.cuda.synchronize()
        dq = (out_q.float() - ref_q.float()).abs().max().item()
        dk = (out_k.float() - ref_k.float()).abs().max().item()
        assert dq <= 1e-2 and dk <= 1e-2, f"mla_rope diff dq={dq} dk={dk}"
    print("[phase2] MLA native CUDA rope (interleaved=0,1) vs Triton: PASS")


if __name__ == "__main__":
    topk_fb = sys.argv[1]
    mla_fb = sys.argv[2]
    test_mla_planner_parity()
    test_qsa_sparse_topk_parity(topk_fb)
    test_mla_glue_parity(mla_fb)
    print("[phase2] ALL PASS")
