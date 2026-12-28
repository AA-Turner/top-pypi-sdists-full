# SPDX-License-Identifier: Apache-2.0
"""Phase 1 Verification & Benchmark Suite for standalone libtkv.so + _tkv_capi CPython C-API shim.

Verifies on RTX 4090:
  1. Manifest fatbin resolver, autotune JSON loader (sm89-mtp5.json), calibration JSON loader (gpt-oss-20b_v59.json)
  2. Native CUDA ring staging (ring_stage_sm_89.fatbin) bit-exact parity vs Triton S8Ring (ring.py)
  3. BoundStep recording & replay (tkv_bound_run) bit-exact parity vs eager decode & turbo-attn Python
  4. Launch latency: _tkv_capi CPython C-API shim (eager & bound) vs existing turbo-attn Python pybind
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.environ.get(
    "BUILD_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
)
sys.path.insert(0, ROOT)
sys.path.insert(0, BUILD_DIR)

import _tkv_capi  # noqa: E402


def test_assets():
    # 1. Manifest resolver
    with tempfile.TemporaryDirectory() as td:
        mpath = os.path.join(td, "manifest.json")
        with open(mpath, "w") as f:
            json.dump({"kernels": {"cs:d128_k4_v4_h8": "cs_k4v4_d128_h8_sm_89.fatbin"}}, f)
        m = _tkv_capi.manifest_open(mpath, BUILD_DIR)
        resolved = _tkv_capi.manifest_resolve(m, "cs:d128_k4_v4_h8")
        assert resolved == os.path.join(BUILD_DIR, "cs_k4v4_d128_h8_sm_89.fatbin"), resolved
    print("[phase1] manifest_open / manifest_resolve: PASS")

    # 2. Autotune JSON table loader against real shipped sm89-mtp5.json
    tune_json = os.path.join(ROOT, "tkv", "data", "decode_tune", "sm89-mtp5.json")
    tbl = _tkv_capi.autotune_table_load(tune_json, 2, 12, 256, 4, 4, 6)
    n_cells = _tkv_capi.autotune_table_len(tbl)
    assert n_cells > 0, f"expected cells > 0, got {n_cells}"
    print(f"[phase1] autotune_table_load (sm89-mtp5.json): {n_cells} cells loaded — PASS")

    # 3. Calibration JSON loader against real shipped gpt-oss-20b_v59.json
    cal_json = os.path.join(ROOT, "calibrations", "gpt-oss-20b_v59.json")
    cal = _tkv_capi.calibration_load(cal_json)
    n_k = _tkv_capi.calibration_scale_inv_len(cal, 0, 0)
    assert n_k == 64, f"expected 64 scale_inv elems for gpt-oss-20b head_dim=64, got {n_k}"
    print(
        f"[phase1] calibration_load (gpt-oss-20b_v59.json): layer 0 k scale_inv={n_k} elems — PASS"
    )


def test_ring_staging_parity(ring_fatbin: str):
    from tkv.kernels.loaders.ring import CHUNK, MAP, _stage_claim, _stage_tag, chunks_per_lane

    lanes, w, drafts = 4, 64, 0
    k_chunks = chunks_per_lane(w, drafts)
    rows = lanes * k_chunks * CHUNK
    n = 128

    torch.manual_seed(7)
    slot = torch.arange(16, 16 + n, dtype=torch.int64, device="cuda")
    pos = torch.arange(0, n, dtype=torch.int64, device="cuda")
    end = torch.full((n,), n, dtype=torch.int64, device="cuda")
    lane = (torch.arange(n, dtype=torch.int64, device="cuda") // 32) % lanes

    # Triton reference
    tag_tri = torch.zeros(rows + MAP, dtype=torch.int32, device="cuda")
    tag_tri[rows:] = -1
    claim_tri = torch.full((rows,), -1, dtype=torch.int64, device="cuda")
    row_tri = torch.full((n,), -1, dtype=torch.int64, device="cuda")

    BLOCK = 128
    grid = ((n + BLOCK - 1) // BLOCK,)
    _stage_claim[grid](
        slot,
        pos,
        end,
        lane,
        tag_tri,
        claim_tri,
        row_tri,
        n,
        rows,
        w,
        k_chunks,
        lanes,
        HAS_LANE=True,
        BLOCK=BLOCK,
        C=CHUNK,
        M=MAP,
    )
    _stage_tag[grid](slot, tag_tri, claim_tri, row_tri, n, BLOCK=BLOCK)

    # Native CUDA fatbin via libtkv.so
    tag_cu = torch.zeros(rows + MAP, dtype=torch.int32, device="cuda")
    tag_cu[rows:] = -1
    claim_cu = torch.full((rows,), -1, dtype=torch.int64, device="cuda")
    row_cu = torch.full((n,), -1, dtype=torch.int64, device="cuda")

    rmod = _tkv_capi.ring_mod_load(ring_fatbin)
    stream = torch.cuda.current_stream().cuda_stream
    _tkv_capi.ring_stage_claim(
        rmod,
        slot,
        pos,
        end,
        lane,
        tag_cu,
        claim_cu,
        row_cu,
        n,
        rows,
        w,
        k_chunks,
        lanes,
        stream,
    )
    _tkv_capi.ring_stage_tag(rmod, slot, tag_cu, claim_cu, row_cu, n, stream)
    torch.cuda.synchronize()

    assert torch.equal(row_tri, row_cu), f"row mismatch: {(row_tri != row_cu).sum().item()}"
    assert torch.equal(tag_tri, tag_cu), f"tag mismatch: {(tag_tri != tag_cu).sum().item()}"
    assert torch.equal(claim_tri, claim_cu), (
        f"claim mismatch: {(claim_tri != claim_cu).sum().item()}"
    )
    print("[phase1] native CUDA ring staging vs Triton S8Ring: BIT-EXACT PARITY (0 diffs) — PASS")


def test_capi_decode_bound_and_bench(cs_fatbin: str, dec_fatbin: str):
    from tkv._codebooks import CODEBOOKS
    from tkv.core import packed_dim
    from tkv.kernels import _devmod
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    B, H_Q, H_KV, D = 4, 32, 8, 128
    K_BITS, V_BITS, PAGE_SIZE, SEQ_LEN = 4, 4, 16, 256
    PAGES_PER_SEQ = SEQ_LEN // PAGE_SIZE
    TOTAL_PAGES = B * PAGES_PER_SEQ
    TOTAL_TOKENS = B * SEQ_LEN
    NUM_SPLITS = 16

    torch.manual_seed(42)
    q = torch.randn(B, H_Q, D, dtype=torch.bfloat16, device="cuda") * 0.5
    k = torch.randn(TOTAL_TOKENS, H_KV, D, dtype=torch.bfloat16, device="cuda") * 0.5
    v = torch.randn(TOTAL_TOKENS, H_KV, D, dtype=torch.bfloat16, device="cuda") * 0.5
    slot_mapping = torch.arange(TOTAL_TOKENS, dtype=torch.int64, device="cuda")
    page_indices = torch.arange(TOTAL_PAGES, dtype=torch.int32, device="cuda")
    page_indptr = torch.arange(0, TOTAL_PAGES + 1, PAGES_PER_SEQ, dtype=torch.int32, device="cuda")
    last_page_len = torch.full((B,), PAGE_SIZE, dtype=torch.int32, device="cuda")

    lay = fused_cs_layout(H_KV, packed_dim(K_BITS, D), packed_dim(V_BITS, D), page_size=None)
    kv_py = torch.zeros(
        TOTAL_PAGES, PAGE_SIZE, lay["total_bytes"], dtype=torch.uint8, device="cuda"
    )
    kv_c = torch.zeros_like(kv_py)

    # 1. Existing turbo-attn Python pybind reference
    cents, bounds = CODEBOOKS[(K_BITS, D)]
    k_cent = torch.tensor(cents, dtype=torch.float32, device="cuda")
    k_bnd = torch.tensor(bounds, dtype=torch.float32, device="cuda")
    v_cent, v_bnd = k_cent.clone(), k_bnd.clone()
    scale_inv = torch.ones(H_KV, D, dtype=torch.float32, device="cuda")

    cs_mod = _devmod.compress_store_variant(cs_fatbin)
    dec_mod = _devmod.decode_variant(
        dec_fatbin, alibi=False, relbias=0, entries=["tq_decode_unified_splitk"]
    )

    cs_mod.fused_compress_store(
        k,
        v,
        kv_py,
        slot_mapping,
        k_bnd,
        v_bnd,
        k_cent,
        v_cent,
        scale_inv,
        scale_inv,
        lay["total_bytes"],
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        0,
        1e-6,
        None,
        None,
        None,
        0,
        None,
        False,
    )
    out_py = torch.empty_like(q)
    dec_mod.tq_decode_unified_splitk(
        q,
        kv_py,
        k_cent,
        v_cent,
        page_indices,
        page_indptr,
        last_page_len,
        H_KV,
        PAGE_SIZE,
        lay["k_packed_off"],
        lay["k_norm_off"],
        lay["v_packed_off"],
        lay["v_norm_off"],
        lay["k_packed_bytes"] // H_KV,
        lay["v_packed_bytes"] // H_KV,
        NUM_SPLITS,
        out_py,
        0,
        None,
        0,
        0,
        None,
        None,
        None,
        None,
        None,
        0,
        1,
        None,
        None,
        None,
        0,
        1,
        False,
        lay["norm_stride"],
        None,
    )

    # 2. _tkv_capi CPython C-API shim (eager)
    ctx = _tkv_capi.context_create(
        H_Q, H_KV, D, K_BITS, V_BITS, PAGE_SIZE, 0, cs_fatbin, dec_fatbin, 0
    )
    cache = _tkv_capi.cache_wrap(
        ctx,
        kv_c,
        TOTAL_PAGES,
        kv_c.stride(0) * kv_c.element_size(),
        kv_c.stride(1) * kv_c.element_size(),
    )
    stream = torch.cuda.current_stream().cuda_stream
    _tkv_capi.compress_store(ctx, cache, k, v, slot_mapping, TOTAL_TOKENS, 0, stream)
    out_c = torch.empty_like(q)
    _tkv_capi.attn_decode(
        ctx,
        cache,
        q,
        out_c,
        page_indices,
        page_indptr,
        last_page_len,
        B,
        SEQ_LEN,
        NUM_SPLITS,
        stream,
    )

    # 3. _tkv_capi BoundStep recording & replay
    out_bound = torch.zeros_like(q)
    _tkv_capi.bound_begin_record()
    _tkv_capi.attn_decode(
        ctx,
        cache,
        q,
        out_bound,
        page_indices,
        page_indptr,
        last_page_len,
        B,
        SEQ_LEN,
        NUM_SPLITS,
        stream,
    )
    bound_h = _tkv_capi.bound_end_record()
    assert _tkv_capi.bound_num_launches(bound_h) == 2
    _tkv_capi.bound_run(bound_h, stream)
    torch.cuda.synchronize()

    assert torch.equal(kv_py, kv_c), "KV cache bytes differed"
    assert torch.equal(out_py, out_c), (
        f"eager diff: {(out_py.float() - out_c.float()).abs().max().item()}"
    )
    assert torch.equal(out_py, out_bound), (
        f"bound diff: {(out_py.float() - out_bound.float()).abs().max().item()}"
    )
    print(
        "[phase1] _tkv_capi eager & bound_run vs turbo-attn Python: BIT-EXACT PARITY (0.0 diff) — PASS"
    )

    # 4. 4-way launch latency benchmark
    WARMUP, ITERS = 50, 500
    ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)

    def bench(name, fn):
        for _ in range(WARMUP):
            fn()
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        ev0.record()
        for _ in range(ITERS):
            fn()
        t1 = time.perf_counter()
        ev1.record()
        torch.cuda.synchronize()
        print(
            f"[phase1 bench] {name:42s}: host_enqueue={(t1 - t0) * 1e6 / ITERS:5.2f} us/call, "
            f"gpu={ev0.elapsed_time(ev1) * 1e3 / ITERS:5.2f} us/call"
        )

    # Pre-extracted ints (what vLLM/SGLang/BoundLayer pass inside steady-state loop)
    qp, op = q.data_ptr(), out_c.data_ptr()
    pip, pindp, lplp = page_indices.data_ptr(), page_indptr.data_ptr(), last_page_len.data_ptr()

    bench(
        "turbo-attn Python pybind (existing)",
        lambda: dec_mod.tq_decode_unified_splitk(
            q,
            kv_py,
            k_cent,
            v_cent,
            page_indices,
            page_indptr,
            last_page_len,
            H_KV,
            PAGE_SIZE,
            lay["k_packed_off"],
            lay["k_norm_off"],
            lay["v_packed_off"],
            lay["v_norm_off"],
            lay["k_packed_bytes"] // H_KV,
            lay["v_packed_bytes"] // H_KV,
            NUM_SPLITS,
            out_py,
            0,
            None,
            0,
            0,
            None,
            None,
            None,
            None,
            None,
            0,
            1,
            None,
            None,
            None,
            0,
            1,
            False,
            lay["norm_stride"],
            None,
        ),
    )
    bench(
        "_tkv_capi CPython C-API (torch.Tensor)",
        lambda: _tkv_capi.attn_decode(
            ctx,
            cache,
            q,
            out_c,
            page_indices,
            page_indptr,
            last_page_len,
            B,
            SEQ_LEN,
            NUM_SPLITS,
            stream,
        ),
    )
    bench(
        "_tkv_capi CPython C-API (raw data_ptr)",
        lambda: _tkv_capi.attn_decode(
            ctx, cache, qp, op, pip, pindp, lplp, B, SEQ_LEN, NUM_SPLITS, stream
        ),
    )
    bench("_tkv_capi CPython C-API (bound_run)", lambda: _tkv_capi.bound_run(bound_h, stream))


if __name__ == "__main__":
    cs_fb = sys.argv[1]
    dec_fb = sys.argv[2]
    ring_fb = sys.argv[3]
    test_assets()
    test_ring_staging_parity(ring_fb)
    test_capi_decode_bound_and_bench(cs_fb, dec_fb)
    print("[phase1] ALL PASS")
