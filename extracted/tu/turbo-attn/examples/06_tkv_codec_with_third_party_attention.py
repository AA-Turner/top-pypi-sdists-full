# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Demonstrate TkvCodec-compressed KV with vanilla FlashAttention on a GPU."""

from __future__ import annotations

import sys

import torch


def _running(xs: list[int]):
    """cumulative sum, used to build cu_seqlens."""
    s = 0
    for x in xs:
        s += x
        yield s


def section_1_single_layer(device: str, dtype: torch.dtype, flash_attn_varlen_func) -> None:
    """Demonstrate attention using single-layer decompressed KV."""
    from tkv import TkvCodec

    print("\n=== Section 1: single-layer codec → FlashAttention ===")
    torch.manual_seed(0)

    head_dim = 128
    n_kv_heads = 4
    n_q_heads = 16  # GQA-4
    seq_lens = [256, 384, 192]
    total_tokens = sum(seq_lens)

    cu_seqlens = torch.tensor([0, *list(_running(seq_lens))], device=device, dtype=torch.int32)
    max_seqlen = max(seq_lens)

    # ── Step 1: caller's BF16 KV cache (any source — model forward, etc.) ──
    k = torch.randn(total_tokens, n_kv_heads, head_dim, device=device, dtype=dtype)
    v = torch.randn(total_tokens, n_kv_heads, head_dim, device=device, dtype=dtype)
    q = torch.randn(total_tokens, n_q_heads, head_dim, device=device, dtype=dtype)

    # ── Step 2: compress with TKV ────────────────────────────────────────
    codec = TkvCodec(head_dim=head_dim, bit_width=4).to(device)

    # The codec compresses one (..., head_dim) tensor at a time. The leading
    # dims can be anything; here we collapse (tokens, n_kv_heads) so we
    # get a (T*H_kv, head_dim) view, then reshape back after decompress.
    k_flat = k.reshape(-1, head_dim)
    v_flat = v.reshape(-1, head_dim)

    k_packed, k_norms = codec.compress_k(k_flat)
    v_packed, v_norms = codec.compress_v(v_flat)

    n_bytes_in = k.element_size() * k.numel() + v.element_size() * v.numel()
    n_bytes_compressed = (
        k_packed.element_size() * k_packed.numel()
        + k_norms.element_size() * k_norms.numel()
        + v_packed.element_size() * v_packed.numel()
        + v_norms.element_size() * v_norms.numel()
    )
    print(
        f"compressed KV: {n_bytes_in / 1024:.1f} KiB → "
        f"{n_bytes_compressed / 1024:.1f} KiB "
        f"({n_bytes_in / n_bytes_compressed:.2f}x smaller)"
    )

    # ── Step 3: decompress to standard BF16 (T, H_kv, D) ───────────────────
    k_dq = codec.decompress_k(k_packed, k_norms).to(dtype).reshape_as(k)
    v_dq = codec.decompress_v(v_packed, v_norms).to(dtype).reshape_as(v)

    # ── Step 4: feed dequant'd KV to vanilla flash-attn varlen ────────────
    out = flash_attn_varlen_func(
        q,
        k_dq,
        v_dq,
        cu_seqlens_q=cu_seqlens,
        cu_seqlens_k=cu_seqlens,
        max_seqlen_q=max_seqlen,
        max_seqlen_k=max_seqlen,
        causal=True,
    )

    # Sanity baseline: same call with the un-compressed BF16 KV.
    out_ref = flash_attn_varlen_func(
        q,
        k,
        v,
        cu_seqlens_q=cu_seqlens,
        cu_seqlens_k=cu_seqlens,
        max_seqlen_q=max_seqlen,
        max_seqlen_k=max_seqlen,
        causal=True,
    )

    err = (out - out_ref).float().pow(2).mean().sqrt().item()
    rel = err / out_ref.float().abs().mean().item()
    print(f"output shape: {tuple(out.shape)}")
    print(f"RMSE vs uncompressed-KV reference: {err:.4f} (relative: {rel:.4f})")
    print(
        "Note: residual error is the lossy-codec quantization error — "
        "the kernel itself is bit-equivalent to the uncompressed-KV call."
    )

    # FlashInfer pointer (comment-only sketch — analogous shape contract):
    #
    #     import flashinfer
    #     wrapper = flashinfer.BatchPrefillWithRaggedKVCacheWrapper(...)
    #     wrapper.plan(qo_indptr=cu_seqlens, kv_indptr=cu_seqlens, ...)
    #     out_fi = wrapper.run(q, k_dq, v_dq, causal=True)
    #
    # The k_dq / v_dq tensors are standard BF16 paged-or-ragged KV; any
    # backend that consumes that layout works. The codec's only contract
    # is "produces standard BF16 KV".


def section_2_multi_layer_streaming(
    device: str, dtype: torch.dtype, flash_attn_varlen_func
) -> None:
    """Demonstrate reusing decompression workspaces across attention layers."""
    from tkv import TkvCodec

    print("\n=== Section 2: multi-layer codec → FlashAttention (streaming) ===")
    torch.manual_seed(0)

    head_dim = 128
    n_kv_heads = 8
    n_q_heads = 32
    seq_lens = [4096, 2048, 8192]  # large enough that bf16 K+V dominates
    total_tokens = sum(seq_lens)
    n_layers = 16

    cu_seqlens = torch.tensor([0, *list(_running(seq_lens))], device=device, dtype=torch.int32)
    max_seqlen = max(seq_lens)

    # Shared Q across "layers" (just for the demo — real models would have
    # one Q per layer too). We focus on the K/V memory profile.
    q = torch.randn(total_tokens, n_q_heads, head_dim, device=device, dtype=dtype)

    codec = TkvCodec(head_dim=head_dim, bit_width=4).to(device)

    # Per-layer compressed KV (in bytes, this is what would be stored in
    # the on-device KV cache; one entry per layer).
    layers: list[tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]] = []
    for _ in range(n_layers):
        k_layer = torch.randn(total_tokens, n_kv_heads, head_dim, device=device, dtype=dtype)
        v_layer = torch.randn(total_tokens, n_kv_heads, head_dim, device=device, dtype=dtype)
        k_packed, k_norms = codec.compress_k(k_layer.reshape(-1, head_dim))
        v_packed, v_norms = codec.compress_v(v_layer.reshape(-1, head_dim))
        layers.append((k_packed, k_norms, v_packed, v_norms))
        del k_layer, v_layer  # release the source bf16 KV

    torch.cuda.synchronize()

    bf16_per_layer_bytes = total_tokens * n_kv_heads * head_dim * 2 * 2  # K+V
    print(
        f"layers={n_layers}, total_tokens={total_tokens}, "
        f"bf16 per-layer K+V = {bf16_per_layer_bytes / 1024:.1f} KiB"
    )

    # ── Path A: naive — held references, allocate-on-decompress ──────────
    # The attention `out` is dropped each iter so the measurement isolates
    # the K/V dequant footprint (which is what the codec is responsible
    # for). The bf16 K/V dequant tensors ARE held across iters — that's
    # the unlucky-case pattern this example warns about.
    torch.cuda.empty_cache()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    base_naive = torch.cuda.memory_allocated()

    held_kvs: list[tuple[torch.Tensor, torch.Tensor]] = []  # debug stash
    out_naive_last = None
    for k_packed, k_norms, v_packed, v_norms in layers:
        k_dq = (
            codec.decompress_k(k_packed, k_norms)
            .to(dtype)
            .reshape(total_tokens, n_kv_heads, head_dim)
        )
        v_dq = (
            codec.decompress_v(v_packed, v_norms)
            .to(dtype)
            .reshape(total_tokens, n_kv_heads, head_dim)
        )
        out_naive_last = flash_attn_varlen_func(
            q,
            k_dq,
            v_dq,
            cu_seqlens_q=cu_seqlens,
            cu_seqlens_k=cu_seqlens,
            max_seqlen_q=max_seqlen,
            max_seqlen_k=max_seqlen,
            causal=True,
        )
        # CALLER STASHES the dequantized K/V (debug, grad-accum, etc.).
        # PyTorch's caching allocator can NOT reclaim them.
        held_kvs.append((k_dq, v_dq))
    torch.cuda.synchronize()
    peak_naive = torch.cuda.max_memory_allocated() - base_naive

    out_naive_last = out_naive_last.clone() if out_naive_last is not None else None
    del held_kvs
    torch.cuda.empty_cache()

    # ── Path B: streaming — single workspace per side, reused N times ────
    # The bf16 workspace is what the kernel reads; the codec writes its
    # fp32 result into a small fp32 staging buffer (one per side too).
    # Both buffers are reused across layers — peak stays at one layer's
    # worth regardless of N.
    torch.cuda.empty_cache()
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    base_stream = torch.cuda.memory_allocated()

    fp32_shape = (total_tokens * n_kv_heads, codec.d_pad)
    k_fp32_ws = torch.empty(fp32_shape, dtype=torch.float32, device=device)
    v_fp32_ws = torch.empty(fp32_shape, dtype=torch.float32, device=device)
    k_bf16_ws = torch.empty(total_tokens, n_kv_heads, head_dim, dtype=dtype, device=device)
    v_bf16_ws = torch.empty(total_tokens, n_kv_heads, head_dim, dtype=dtype, device=device)

    out_stream_last = None
    for k_packed, k_norms, v_packed, v_norms in layers:
        # Stream codec output into the fp32 workspace (no realloc).
        codec.decompress_k(k_packed, k_norms, out=k_fp32_ws)
        codec.decompress_v(v_packed, v_norms, out=v_fp32_ws)
        # Cast/slice into the bf16 workspace (also pre-allocated).
        k_bf16_ws.copy_(
            k_fp32_ws[..., :head_dim].view(total_tokens, n_kv_heads, head_dim).to(dtype)
        )
        v_bf16_ws.copy_(
            v_fp32_ws[..., :head_dim].view(total_tokens, n_kv_heads, head_dim).to(dtype)
        )
        out_stream_last = flash_attn_varlen_func(
            q,
            k_bf16_ws,
            v_bf16_ws,
            cu_seqlens_q=cu_seqlens,
            cu_seqlens_k=cu_seqlens,
            max_seqlen_q=max_seqlen,
            max_seqlen_k=max_seqlen,
            causal=True,
        )
    torch.cuda.synchronize()
    peak_stream = torch.cuda.max_memory_allocated() - base_stream

    # Sanity: streaming must produce the same attention output as naive on
    # the final layer (they both run the same compressed KV through the
    # same kernel — modulo the fp32→bf16 cast point which is identical).
    err = (out_stream_last - out_naive_last).float().pow(2).mean().sqrt().item()
    print(f"streaming vs naive last-layer RMSE: {err:.6f} (expect ~0)")

    naive_ratio = peak_naive / bf16_per_layer_bytes
    stream_ratio = peak_stream / bf16_per_layer_bytes
    print(
        f"naive    peak (held N={n_layers} bf16 K+V across loop): "
        f"{peak_naive / 1024:.1f} KiB (~ {naive_ratio:.1f}x per-layer)"
    )
    print(
        f"streaming peak (one bf16 K+V workspace, reused): "
        f"{peak_stream / 1024:.1f} KiB (~ {stream_ratio:.1f}x per-layer)"
    )
    print(
        "Streaming bounds peak at ~1x per-layer regardless of N; naive "
        "scales linearly with N when references are held across layers."
    )


def main() -> int:
    if not torch.cuda.is_available():
        print("[skip] no CUDA device — this example needs a GPU for flash-attn.")
        return 0

    try:
        from flash_attn import flash_attn_varlen_func
    except ImportError:
        print(
            "[skip] flash-attn is not installed — install it with "
            "`pip install flash-attn --no-build-isolation` to run this example."
        )
        return 0

    device = "cuda"
    dtype = torch.bfloat16

    section_1_single_layer(device, dtype, flash_attn_varlen_func)
    section_2_multi_layer_streaming(device, dtype, flash_attn_varlen_func)

    return 0


if __name__ == "__main__":
    sys.exit(main())
