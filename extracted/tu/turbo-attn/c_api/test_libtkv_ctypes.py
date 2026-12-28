# SPDX-License-Identifier: Apache-2.0
"""Thin (~80 LOC) Python ctypes shim over libtkv.so: numerical parity & latency vs turbo-attn Python."""

from __future__ import annotations

import ctypes
import os
import sys
import time

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class TkvConfig(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("num_q_heads", ctypes.c_int32),
        ("num_kv_heads", ctypes.c_int32),
        ("head_dim", ctypes.c_int32),
        ("k_bits", ctypes.c_int32),
        ("v_bits", ctypes.c_int32),
        ("page_size", ctypes.c_int32),
        ("sliding_window", ctypes.c_int32),
        ("device_id", ctypes.c_int32),
        ("compress_store_fatbin", ctypes.c_char_p),
        ("decode_fatbin", ctypes.c_char_p),
        ("k_centroids_host", ctypes.c_void_p),
        ("k_boundaries_host", ctypes.c_void_p),
        ("v_centroids_host", ctypes.c_void_p),
        ("v_boundaries_host", ctypes.c_void_p),
        ("k_scale_inv_host", ctypes.c_void_p),
        ("v_scale_inv_host", ctypes.c_void_p),
    ]


class TkvCsArgs(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("key", ctypes.c_void_p),
        ("value", ctypes.c_void_p),
        ("slot_mapping", ctypes.c_void_p),
        ("num_tokens", ctypes.c_int32),
        ("split_sides", ctypes.c_int32),
        ("stream", ctypes.c_void_p),
    ]


class TkvDecArgs(ctypes.Structure):
    _fields_ = [
        ("struct_size", ctypes.c_uint32),
        ("q", ctypes.c_void_p),
        ("out", ctypes.c_void_p),
        ("page_indices", ctypes.c_void_p),
        ("page_indptr", ctypes.c_void_p),
        ("last_page_len", ctypes.c_void_p),
        ("batch_size", ctypes.c_int32),
        ("max_seq_len", ctypes.c_int32),
        ("num_splits", ctypes.c_int32),
        ("sliding_window", ctypes.c_int32),
        ("vec_dequant", ctypes.c_int32),
        ("lse_out", ctypes.c_void_p),
        ("attn_sink", ctypes.c_void_p),
        ("q_prescale", ctypes.c_void_p),
        ("stream", ctypes.c_void_p),
    ]


class ThinLibTkv:
    """Minimal Python wrapper over libtkv.so: passes tensor.data_ptr() + current CUDA stream."""

    def __init__(
        self,
        so_path: str,
        cs_fatbin: str,
        dec_fatbin: str,
        num_q_heads: int,
        num_kv_heads: int,
        head_dim: int,
        k_bits: int,
        v_bits: int,
        page_size: int,
    ):
        self.lib = ctypes.CDLL(so_path)
        self.lib.tkv_last_error.restype = ctypes.c_char_p
        self.ctx = ctypes.c_void_p()
        cfg = TkvConfig(
            struct_size=ctypes.sizeof(TkvConfig),
            num_q_heads=num_q_heads,
            num_kv_heads=num_kv_heads,
            head_dim=head_dim,
            k_bits=k_bits,
            v_bits=v_bits,
            page_size=page_size,
            sliding_window=0,
            device_id=0,
            compress_store_fatbin=cs_fatbin.encode(),
            decode_fatbin=dec_fatbin.encode(),
        )
        self._check(self.lib.tkv_context_create(ctypes.byref(cfg), ctypes.byref(self.ctx)))

    def _check(self, rc: int) -> None:
        if rc != 0:
            raise RuntimeError(f"libtkv error {rc}: {self.lib.tkv_last_error().decode()}")

    def wrap_cache(self, kv_cache: torch.Tensor) -> ctypes.c_void_p:
        h = ctypes.c_void_p()
        self._check(
            self.lib.tkv_cache_wrap(
                self.ctx,
                ctypes.c_void_p(kv_cache.data_ptr()),
                ctypes.c_int64(kv_cache.shape[0]),
                ctypes.c_int64(kv_cache.stride(0) * kv_cache.element_size()),
                ctypes.c_int64(kv_cache.stride(1) * kv_cache.element_size()),
                ctypes.byref(h),
            )
        )
        return h

    def compress_store(self, cache_h, key, value, slot_mapping) -> None:
        stream = torch.cuda.current_stream().cuda_stream
        args = TkvCsArgs(
            ctypes.sizeof(TkvCsArgs),
            key.data_ptr(),
            value.data_ptr(),
            slot_mapping.data_ptr(),
            key.shape[0],
            0,
            stream,
        )
        self._check(self.lib.tkv_compress_store(self.ctx, cache_h, ctypes.byref(args)))

    def decode(
        self,
        cache_h,
        q,
        out,
        page_indices,
        page_indptr,
        last_page_len,
        max_seq_len: int,
        num_splits: int = 0,
    ) -> None:
        stream = torch.cuda.current_stream().cuda_stream
        args = TkvDecArgs(
            ctypes.sizeof(TkvDecArgs),
            q.data_ptr(),
            out.data_ptr(),
            page_indices.data_ptr(),
            page_indptr.data_ptr(),
            last_page_len.data_ptr(),
            q.shape[0],
            max_seq_len,
            num_splits,
            0,
            0,
            0,
            0,
            0,
            stream,
        )
        self._check(self.lib.tkv_attn_decode(self.ctx, cache_h, ctypes.byref(args)))


def main():
    build_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
    so_path = os.environ.get("LIBTKV_SO", os.path.join(build_dir, "libtkv.so"))
    cs_fatbin = (
        sys.argv[1]
        if len(sys.argv) > 1
        else os.path.join(build_dir, "cs_k4v4_d128_h8_sm_89.fatbin")
    )
    dec_fatbin = (
        sys.argv[2]
        if len(sys.argv) > 2
        else os.path.join(build_dir, "decode_k4v4_d128_gqa4_sm_89.fatbin")
    )

    B, H_Q, H_KV, D = 4, 32, 8, 128
    K_BITS, V_BITS, PAGE_SIZE, SEQ_LEN = 4, 4, 16, 256
    PAGES_PER_SEQ = SEQ_LEN // PAGE_SIZE
    TOTAL_PAGES = B * PAGES_PER_SEQ
    TOTAL_TOKENS = B * SEQ_LEN

    torch.manual_seed(42)
    q = torch.randn(B, H_Q, D, dtype=torch.bfloat16, device="cuda") * 0.5
    k = torch.randn(TOTAL_TOKENS, H_KV, D, dtype=torch.bfloat16, device="cuda") * 0.5
    v = torch.randn(TOTAL_TOKENS, H_KV, D, dtype=torch.bfloat16, device="cuda") * 0.5
    slot_mapping = torch.arange(TOTAL_TOKENS, dtype=torch.int64, device="cuda")
    page_indices = torch.arange(TOTAL_PAGES, dtype=torch.int32, device="cuda")
    page_indptr = torch.arange(0, TOTAL_PAGES + 1, PAGES_PER_SEQ, dtype=torch.int32, device="cuda")
    last_page_len = torch.full((B,), PAGE_SIZE, dtype=torch.int32, device="cuda")

    # 1. Existing turbo-attn Python path (using the SAME fatbins via _devmod!)
    from tkv._codebooks import CODEBOOKS
    from tkv.core import packed_dim
    from tkv.kernels import _devmod
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    lay = fused_cs_layout(H_KV, packed_dim(K_BITS, D), packed_dim(V_BITS, D), page_size=None)
    kv_py = torch.zeros(
        TOTAL_PAGES, PAGE_SIZE, lay["total_bytes"], dtype=torch.uint8, device="cuda"
    )
    kv_c = torch.zeros_like(kv_py)

    cents, bounds = CODEBOOKS[(K_BITS, D)]
    k_cent = torch.tensor(cents, dtype=torch.float32, device="cuda")
    k_bnd = torch.tensor(bounds, dtype=torch.float32, device="cuda")
    v_cent = k_cent.clone()
    v_bnd = k_bnd.clone()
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
    NUM_SPLITS = 16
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

    # 2. Thin ctypes shim calling libtkv.so directly
    shim = ThinLibTkv(so_path, cs_fatbin, dec_fatbin, H_Q, H_KV, D, K_BITS, V_BITS, PAGE_SIZE)
    cache_h = shim.wrap_cache(kv_c)
    shim.compress_store(cache_h, k, v, slot_mapping)
    out_c = torch.empty_like(q)
    shim.decode(cache_h, q, out_c, page_indices, page_indptr, last_page_len, SEQ_LEN, NUM_SPLITS)
    torch.cuda.synchronize()

    kv_byte_diff = (kv_py != kv_c).sum().item()
    out_max_diff = (out_py.float() - out_c.float()).abs().max().item()
    print(f"[test_libtkv_ctypes] KV cache byte diffs: {kv_byte_diff}")
    print(
        f"[test_libtkv_ctypes] Decode output max_abs_diff vs turbo-attn Python: {out_max_diff:.8f}"
    )
    assert kv_byte_diff == 0, f"KV cache bytes differed: {kv_byte_diff}"
    assert out_max_diff == 0.0, f"Decode output differed: {out_max_diff}"
    print("[test_libtkv_ctypes] BIT-EXACT PARITY (0.0 diff) ACHIEVED!")

    # 3. Latency comparison: Python ctypes shim vs existing turbo-attn Python path
    WARMUP, ITERS = 50, 500
    for _ in range(WARMUP):
        shim.decode(
            cache_h, q, out_c, page_indices, page_indptr, last_page_len, SEQ_LEN, NUM_SPLITS
        )
    torch.cuda.synchronize()
    ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    t0 = time.perf_counter()
    ev0.record()
    for _ in range(ITERS):
        shim.decode(
            cache_h, q, out_c, page_indices, page_indptr, last_page_len, SEQ_LEN, NUM_SPLITS
        )
    t1 = time.perf_counter()
    ev1.record()
    torch.cuda.synchronize()
    shim_host_us = (t1 - t0) * 1e6 / ITERS
    shim_gpu_us = ev0.elapsed_time(ev1) * 1e3 / ITERS

    for _ in range(WARMUP):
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
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    ev0.record()
    for _ in range(ITERS):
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
    t1 = time.perf_counter()
    ev1.record()
    torch.cuda.synchronize()
    py_host_us = (t1 - t0) * 1e6 / ITERS
    py_gpu_us = ev0.elapsed_time(ev1) * 1e3 / ITERS

    print(
        f"[test_libtkv_ctypes] Python ctypes shim:    host_enqueue={shim_host_us:.2f} us/call, gpu={shim_gpu_us:.2f} us/call"
    )
    print(
        f"[test_libtkv_ctypes] turbo-attn Python ref: host_enqueue={py_host_us:.2f} us/call, gpu={py_gpu_us:.2f} us/call"
    )

    shim.lib.tkv_cache_destroy(cache_h)
    shim.lib.tkv_context_destroy(shim.ctx)
    print("[test_libtkv_ctypes] PASS")


if __name__ == "__main__":
    main()
