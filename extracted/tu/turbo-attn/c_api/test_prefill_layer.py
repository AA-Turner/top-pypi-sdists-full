# SPDX-License-Identifier: Apache-2.0
"""Verify standalone libtkv.so BF16 prefill, INT8 prefill, and BoundLayer on RTX 4090.

Tests:
  1. BF16 flat + paged prefill via _devmod.bf16_variant (backed by libtkv.so, ZERO launch_host JIT)
     vs PyTorch SDPA reference.
  2. INT8 paged prefill via _devmod.prefill_variant (backed by libtkv.so, ZERO launch_host JIT)
     using compressed KV cache populated by libtkv.so compress_store, vs PyTorch SDPA reference.
  3. Pure-C++ BoundLayer (layer_create / layer_add_whole / layer_identity / layer_run)
     bit-exact parity vs eager libtkv.so decode + launch latency benchmark.
"""

from __future__ import annotations

import math
import os
import sys
import time

import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def sdpa_varlen_ref(q, k, v, cu_q, cu_k, causal=True):
    """Reference varlen GQA attention in FP32."""
    B = cu_q.numel() - 1
    Hq = q.shape[1]
    Hkv = k.shape[1]
    gqa = Hq // Hkv
    outs = []
    for b in range(B):
        q0, q1 = int(cu_q[b]), int(cu_q[b + 1])
        k0, k1 = int(cu_k[b]), int(cu_k[b + 1])
        qb = q[q0:q1].float().transpose(0, 1).unsqueeze(0)  # [1, Hq, Lq, D]
        kb = k[k0:k1].float().transpose(0, 1).unsqueeze(0).repeat_interleave(gqa, dim=1)
        vb = v[k0:k1].float().transpose(0, 1).unsqueeze(0).repeat_interleave(gqa, dim=1)
        ob = F.scaled_dot_product_attention(qb, kb, vb, is_causal=causal)
        outs.append(ob.squeeze(0).transpose(0, 1).to(q.dtype))
    return torch.cat(outs, dim=0)


@torch.inference_mode()
def test_bf16_prefill(build_dir: str):
    print("=== [1] BF16 Prefill via _devmod.bf16_variant -> libtkv.so (Zero JIT) ===")
    from tkv.kernels import _devmod

    fb = os.path.join(build_dir, "prefill_bf16_d128_sm_89.fatbin")
    assert os.path.isfile(fb), f"missing {fb}"
    # Guard: ensure launch_host is NEVER called!
    orig_lh = _devmod.launch_host
    _devmod.launch_host = lambda *a, **kw: (_ for _ in ()).throw(
        AssertionError("launch_host JIT must NOT be called when libtkv.so is present!")
    )
    try:
        mod = _devmod.bf16_variant(fb)
        assert getattr(mod, "_native_libtkv", False), "bf16_variant did not bind via libtkv.so!"
        meta = mod.meta()
        print(
            f"  loaded meta: head_dim={meta['head_dim']} tile_m={meta['tile_m']} tile_n={meta['tile_n']} smem={meta['smem']}"
        )
    finally:
        _devmod.launch_host = orig_lh

    torch.manual_seed(42)
    lens = [128, 192]
    total = sum(lens)
    Hq, Hkv, D = 32, 8, 128
    q = torch.randn(total, Hq, D, device="cuda", dtype=torch.bfloat16)
    k = torch.randn(total, Hkv, D, device="cuda", dtype=torch.bfloat16)
    v = torch.randn(total, Hkv, D, device="cuda", dtype=torch.bfloat16)
    cu = torch.tensor([0, 128, total], device="cuda", dtype=torch.int32)
    out = torch.empty_like(q)

    # Flat (unpaged) prefill
    mod.bf16_paged_prefill_forward(
        q,
        k,
        v,
        None,
        cu,
        cu,
        out,
        None,
        1.0 / math.sqrt(D),
        True,
        -1,
        -1,
        None,
        None,
        1,
        None,
        None,
        0.0,
        None,
        None,
        None,
        1.0,
        1.0,
    )
    ref = sdpa_varlen_ref(q, k, v, cu, cu, causal=True)
    diff = (out.float() - ref.float()).abs().max().item()
    cos = F.cosine_similarity(out.float().reshape(1, -1), ref.float().reshape(1, -1)).item()
    print(f"  BF16 flat  prefill: max_diff={diff:.5f} cos={cos:.6f}")
    assert cos > 0.9999 and diff < 3e-2, f"BF16 flat diff too high: {diff}, {cos}"

    # Paged prefill (page_size=16)
    ps = 16
    max_pages = max((l + ps - 1) // ps for l in lens)
    total_pages = sum((l + ps - 1) // ps for l in lens)
    k_paged = torch.zeros(total_pages, ps, Hkv, D, device="cuda", dtype=torch.bfloat16)
    v_paged = torch.zeros(total_pages, ps, Hkv, D, device="cuda", dtype=torch.bfloat16)
    bt = torch.zeros(len(lens), max_pages, device="cuda", dtype=torch.int32)
    p_idx = 0
    off = 0
    for b, l in enumerate(lens):
        npages = (l + ps - 1) // ps
        for p in range(npages):
            bt[b, p] = p_idx
            n = min(ps, l - p * ps)
            k_paged[p_idx, :n] = k[off : off + n]
            v_paged[p_idx, :n] = v[off : off + n]
            off += n
            p_idx += 1
    out_paged = torch.empty_like(q)
    mod.bf16_paged_prefill_forward(
        q,
        k_paged,
        v_paged,
        bt,
        cu,
        cu,
        out_paged,
        None,
        1.0 / math.sqrt(D),
        True,
        -1,
        -1,
        None,
        None,
        1,
        None,
        None,
        0.0,
        None,
        None,
        None,
        1.0,
        1.0,
    )
    diff_p = (out_paged.float() - ref.float()).abs().max().item()
    cos_p = F.cosine_similarity(out_paged.float().reshape(1, -1), ref.float().reshape(1, -1)).item()
    print(f"  BF16 paged prefill: max_diff={diff_p:.5f} cos={cos_p:.6f}")
    assert cos_p > 0.9999 and diff_p < 3e-2, f"BF16 paged diff too high: {diff_p}, {cos_p}"


def rht128(x: torch.Tensor) -> torch.Tensor:
    """Normalized 128-point Walsh-Hadamard transform along the last dim (matches compress_store)."""
    orig_dtype = x.dtype
    y = x.float().reshape(-1, 128)
    for step in (1, 2, 4, 8, 16, 32, 64):
        y = y.view(-1, 128 // (2 * step), 2, step)
        a, b = y[:, :, 0, :], y[:, :, 1, :]
        y = torch.stack((a + b, a - b), dim=2).reshape(-1, 128)
    return (y * (128.0**-0.5)).reshape_as(x).to(orig_dtype)


@torch.inference_mode()
def test_int8_prefill(build_dir: str):
    print("=== [2] INT8 Prefill via _devmod.prefill_variant -> libtkv.so (Zero JIT) ===")
    from tkv._codebooks import get_codebook
    from tkv._libtkv import load_capi
    from tkv.kernels import _devmod

    capi = load_capi()
    assert capi is not None
    fb_ni8 = os.path.join(build_dir, "prefill_int8_d128_k4v4_sm_89.fatbin")
    fb_cs = os.path.join(build_dir, "cs_k4v4_d128_h8_sm_89.fatbin")
    fb_dec = os.path.join(build_dir, "decode_k4v4_d128_gqa4_sm_89.fatbin")
    assert os.path.isfile(fb_ni8) and os.path.isfile(fb_cs) and os.path.isfile(fb_dec)

    orig_lh = _devmod.launch_host
    _devmod.launch_host = lambda *a, **kw: (_ for _ in ()).throw(
        AssertionError("launch_host JIT must NOT be called when libtkv.so is present!")
    )
    try:
        mod = _devmod.prefill_variant(fb_ni8)
        assert getattr(mod, "_native_libtkv", False), "prefill_variant did not bind via libtkv.so!"
        meta = mod.meta()
        ctas = mod.ctas_per_sm(0)
        print(
            f"  loaded meta: d={meta['d']} tm={meta['tm']} tn={meta['tn']} bwk={meta['bwk']} bwv={meta['bwv']} ctas_per_sm={ctas}"
        )
        assert ctas >= 1
    finally:
        _devmod.launch_host = orig_lh

    # Populate compressed K4V4 KV cache using libtkv.so compress_store
    torch.manual_seed(77)
    Hq, Hkv, D = 32, 8, 128
    L = 128
    ps = 16
    num_pages = L // ps
    ctx = capi.context_create(Hq, Hkv, D, 4, 4, ps, 0, fb_cs, fb_dec)
    lay = capi.compute_layout(Hkv, D, 4, 4, ps)
    k_packed_off, v_packed_off, k_norm_off, v_norm_off, total_bytes = (
        lay[3],
        lay[4],
        lay[5],
        lay[6],
        lay[9],
    )
    kv_cache = torch.zeros(num_pages, ps, total_bytes, device="cuda", dtype=torch.uint8)
    cache = capi.cache_wrap(ctx, kv_cache, num_pages, ps * total_bytes, total_bytes)

    q = torch.randn(L, Hq, D, device="cuda", dtype=torch.bfloat16)
    k = torch.randn(L, Hkv, D, device="cuda", dtype=torch.bfloat16)
    v = torch.randn(L, Hkv, D, device="cuda", dtype=torch.bfloat16)
    slot_mapping = torch.arange(L, device="cuda", dtype=torch.int64)
    stream = torch.cuda.current_stream().cuda_stream
    capi.compress_store(ctx, cache, k, v, slot_mapping, L, 1, stream)

    # Build INT8 prefill tables (k_lut, k_tab, k_unit) using turbo_attn_int8._luts
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import _luts

    cb_k = get_codebook(4, D).to(device="cuda", dtype=torch.float32)
    cb_v = get_codebook(4, D).to(device="cuda", dtype=torch.float32)
    k_lut, _, k_unit, k_tab, _ = _luts(cb_k, vq_mode=False, bit_width=4)
    v_lut, _, v_unit, v_tab, _ = _luts(cb_v, vq_mode=False, bit_width=4)

    q_i8 = torch.empty(L, Hq, D, device="cuda", dtype=torch.int8)
    q_scale = torch.empty(L, Hq, device="cuda", dtype=torch.float32)
    vmax = torch.empty(1, Hkv, device="cuda", dtype=torch.float32)
    bt = torch.arange(num_pages, device="cuda", dtype=torch.int32).unsqueeze(0)
    cu = torch.tensor([0, L], device="cuda", dtype=torch.int32)
    out = torch.empty_like(q)

    # compress_store applies RHT to K and V, so prefill attends on RHT(Q) and outputs RHT(O)
    q_rot = rht128(q).contiguous()
    out_rot = torch.empty_like(q_rot)

    mod.ni8_prefill_forward(
        q_rot,
        q_i8,
        q_scale,
        kv_cache,
        bt,
        cu,
        cu,
        k_lut,
        v_lut,
        k_tab,
        v_tab,
        float(k_unit),
        float(v_unit),
        vmax,
        None,
        None,
        None,
        None,
        out_rot,
        None,
        Hkv,
        k_packed_off,
        v_packed_off,
        k_norm_off,
        v_norm_off,
        1.0 / math.sqrt(D),
        True,
        -1,
        -1,
        None,
        None,
        1,
        None,
        None,
        None,
        None,
        L,
        None,
        False,
        0,
        0,
        0,
        7,
        None,
        None,
        None,
        0,
        0,
        None,
        0.0,
        None,
        None,
        None,
        None,
        None,
        1e-6,
        None,
        None,
        0,
        0,
        None,
        0,
    )
    out = rht128(out_rot)
    ref = sdpa_varlen_ref(q, k, v, cu, cu, causal=True)
    cos = F.cosine_similarity(out.float().reshape(1, -1), ref.float().reshape(1, -1)).item()
    print(f"  INT8 K4V4 paged prefill (L={L}): cos={cos:.6f}")
    assert cos > 0.99, f"INT8 prefill cos too low: {cos}"


@torch.inference_mode()
def test_bound_layer(build_dir: str):
    print("=== [3] Pure-C++ BoundLayer (tkv_layer_*) Parity & Launch Latency ===")
    from tkv._libtkv import load_capi

    capi = load_capi()
    assert capi is not None
    fb_cs = os.path.join(build_dir, "cs_k4v4_d128_h8_sm_89.fatbin")
    fb_dec = os.path.join(build_dir, "decode_k4v4_d128_gqa4_sm_89.fatbin")
    Hq, Hkv, D, ps, B, L = 32, 8, 128, 16, 4, 256
    num_pages = B * (L // ps)
    ctx = capi.context_create(Hq, Hkv, D, 4, 4, ps, 0, fb_cs, fb_dec)
    lay = capi.compute_layout(Hkv, D, 4, 4, ps)
    total_bytes = lay[9]
    kv_cache = torch.zeros(num_pages, ps, total_bytes, device="cuda", dtype=torch.uint8)
    cache = capi.cache_wrap(ctx, kv_cache, num_pages, ps * total_bytes, total_bytes)

    torch.manual_seed(99)
    k = torch.randn(B * L, Hkv, D, device="cuda", dtype=torch.bfloat16)
    v = torch.randn(B * L, Hkv, D, device="cuda", dtype=torch.bfloat16)
    slots = torch.arange(B * L, device="cuda", dtype=torch.int64)
    stream = torch.cuda.current_stream().cuda_stream
    capi.compress_store(ctx, cache, k, v, slots, B * L, 1, stream)

    q = torch.randn(B, Hq, D, device="cuda", dtype=torch.bfloat16) * (1.0 / math.sqrt(D))
    pages_per_seq = L // ps
    page_indices = torch.arange(num_pages, device="cuda", dtype=torch.int32)
    page_indptr = torch.arange(0, num_pages + 1, pages_per_seq, device="cuda", dtype=torch.int32)
    last_page_len = torch.full((B,), ps, device="cuda", dtype=torch.int32)
    out_eager = torch.empty_like(q)
    out_layer = torch.empty_like(q)

    # Eager decode reference
    capi.attn_decode(
        ctx, cache, q, out_eager, page_indices, page_indptr, last_page_len, B, L, 0, stream
    )

    # Record a bound step and attach to tkv_layer_t
    capi.bound_begin_record()
    capi.attn_decode(
        ctx, cache, q, out_layer, page_indices, page_indptr, last_page_len, B, L, 0, stream
    )
    bound = capi.bound_end_record()
    assert capi.bound_num_launches(bound) >= 1

    layer = capi.layer_create()
    capi.layer_add_whole(layer, B, 1, 512, bound)
    q_lens = [1] * B
    kv_lens = [L] * B
    lid = capi.layer_identity(layer, q_lens, kv_lens, 0, 0)
    assert lid != 0
    out_layer.zero_()
    capi.layer_run(layer, q_lens, kv_lens, 0, 0, stream)
    torch.cuda.synchronize()
    max_diff = (out_layer.float() - out_eager.float()).abs().max().item()
    print(f"  tkv_layer_run vs eager decode: max_diff={max_diff:.6f} (identity={lid:#x})")
    assert max_diff == 0.0, f"expected bit-exact 0.0 diff, got {max_diff}"

    # Benchmark host enqueue latency of tkv_layer_run
    for _ in range(50):
        capi.layer_run(layer, q_lens, kv_lens, 0, 0, stream)
    torch.cuda.synchronize()
    iters = 500
    t0 = time.perf_counter()
    for _ in range(iters):
        capi.layer_run(layer, q_lens, kv_lens, 0, 0, stream)
    t1 = time.perf_counter()
    torch.cuda.synchronize()
    us = (t1 - t0) * 1e6 / iters
    print(f"  tkv_layer_run host enqueue latency: {us:.2f} us/call")


if __name__ == "__main__":
    bdir = os.environ.get("BUILD_DIR", os.path.join(ROOT, "c_api", "build"))
    test_bf16_prefill(bdir)
    test_int8_prefill(bdir)
    test_bound_layer(bdir)
    print("ALL PREFILL & BOUNDLAYER TESTS PASSED!")
