"Regression driver for variable-length prefill on synthetic mixed batches."

import math
import sys

import pytest
import torch
import torch.nn.functional as F

from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT, tq4_compress
from tkv.runtime.attend.turbo_prefill_paged_loader import (
    cute_prefill_from_vllm_cache,
    cute_prefill_from_vllm_cache_varlen,
)

#: A driver script plus the ``_build_vllm_cache`` helper other GPU tests
#: import: it holds no test function and needs a CUDA device, so the CPU
#: lane cannot run it.
pytestmark = pytest.mark.gpu

# TQ8 centroids: 256 linearly-spaced levels in [-1.85, 1.85]. For parity
# tests this just needs to be consistent — the kernel doesn't care whether
# the centroids are optimal under MSE, only whether both code paths use
# the same set.
KCENT_8 = torch.linspace(-1.85, 1.85, 256, dtype=torch.float32)


def tq8_compress(x: torch.Tensor, centroids: torch.Tensor):
    """Byte-per-value codec (2^8 centroids). Returns packed uint8 + norms."""
    assert x.ndim == 4
    B, S, H, D = x.shape
    assert centroids.numel() == 256
    cents = centroids.to(x.device).to(torch.float32)
    xf = x.float()
    norms = xf.abs().amax(dim=-1)
    norms_safe = norms.clamp(min=1e-6)
    xn = xf / norms_safe.unsqueeze(-1)
    diff = (xn.unsqueeze(-1) - cents.view(1, 1, 1, 1, 256)).abs()
    idx = diff.argmin(dim=-1).to(torch.uint8)  # (B, S, H, D)
    packed = idx.contiguous()  # 1 byte per value
    return packed, norms.contiguous()


def _build_vllm_cache(B, seq_lens_list, H_kv, D, BS, device, k_bw=4, v_bw=4, seed=17):
    "Builds a paged cache with compressed random key and value data."
    from tkv.kernels.cuda_compress_store import fused_cs_layout

    k_pd = D * k_bw // 8  # TQ4: D/2, TQ8: D
    v_pd = D * v_bw // 8
    # Norms are bf16 (2 bytes); matches backend.py::TKV_NORM_BYTES.
    NB_PER_NORM = 2
    layout = fused_cs_layout(H_kv, k_pd, v_pd, page_size=1)
    k_norm_off = layout["k_norm_off"]
    v_packed_off = layout["v_packed_off"]
    v_norm_off = layout["v_norm_off"]
    total_bytes = layout["total_bytes"]
    total_pages = sum((s + BS - 1) // BS for s in seq_lens_list) + 4
    kv_cache = torch.zeros(total_pages, BS, total_bytes, device=device, dtype=torch.uint8)
    max_pages = max((s + BS - 1) // BS for s in seq_lens_list)
    block_table = torch.zeros(B, max_pages, device=device, dtype=torch.int32)

    g = torch.Generator().manual_seed(seed)
    perm = torch.randperm(total_pages, generator=g).tolist()

    cursor = 0
    for i, S in enumerate(seq_lens_list):
        np_i = (S + BS - 1) // BS
        pages = perm[cursor : cursor + np_i]
        cursor += np_i
        block_table[i, :np_i] = torch.tensor(pages, device=device, dtype=torch.int32)

        torch.manual_seed(seed + i)
        k = torch.randn(1, S, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
        v = torch.randn(1, S, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
        if k_bw == 4:
            k_packed, k_norms = tq4_compress(k, KCENT)
        else:
            k_packed, k_norms = tq8_compress(k, KCENT_8)
        if v_bw == 4:
            v_packed, v_norms = tq4_compress(v, KCENT)
        else:
            v_packed, v_norms = tq8_compress(v, KCENT_8)
        k_packed = k_packed.to(device).squeeze(0)
        v_packed = v_packed.to(device).squeeze(0)
        k_norms = k_norms.to(device).squeeze(0)
        v_norms = v_norms.to(device).squeeze(0)

        for t in range(S):
            page_idx = pages[t // BS]
            slot = t % BS
            row = kv_cache[page_idx, slot]
            row[: H_kv * k_pd] = k_packed[t].reshape(-1).view(torch.uint8)
            row[k_norm_off : k_norm_off + H_kv * NB_PER_NORM] = (
                k_norms[t].to(torch.bfloat16).contiguous().view(torch.uint8)
            )
            row[v_packed_off : v_packed_off + H_kv * v_pd] = (
                v_packed[t].reshape(-1).view(torch.uint8)
            )
            row[v_norm_off : v_norm_off + H_kv * NB_PER_NORM] = (
                v_norms[t].to(torch.bfloat16).contiguous().view(torch.uint8)
            )

    seq_lens_t = torch.tensor(seq_lens_list, device=device, dtype=torch.int32)
    return kv_cache, block_table, seq_lens_t, k_pd, v_pd


def run_varlen(
    q_all,
    q_starts,
    kv_cache,
    seq_lens,
    block_table,
    H_kv,
    D,
    k_pd,
    v_pd,
    k_centroids,
    v_centroids,
    k_bw,
    v_bw,
    wsl=None,
    wsr=None,
):
    return cute_prefill_from_vllm_cache_varlen(
        q_all,
        kv_cache,
        seq_lens=seq_lens,
        block_table=block_table,
        cu_seqlens_q=q_starts,
        num_kv_heads=H_kv,
        head_dim=D,
        k_packed_dim=k_pd,
        v_packed_dim=v_pd,
        k_centroids=k_centroids,
        v_centroids=v_centroids,
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
        window_size_left=wsl,
        window_size_right=wsr,
    )


def run_perseq(
    q_all,
    q_starts,
    kv_cache,
    seq_lens,
    block_table,
    H_kv,
    D,
    k_pd,
    v_pd,
    k_centroids,
    v_centroids,
    k_bw,
    v_bw,
    BS,
    wsl=None,
    wsr=None,
):
    device = q_all.device
    out_buf = torch.empty_like(q_all)
    for i in range(seq_lens.shape[0]):
        q_s = int(q_starts[i])
        q_e = int(q_starts[i + 1])
        nq = q_e - q_s
        if nq == 0:
            continue
        S = int(seq_lens[i].item())
        tok = torch.arange(S, device=device, dtype=torch.int64)
        pages = block_table[i, (tok // BS).long()]
        slot = pages.to(torch.int64) * BS + (tok % BS)
        out = cute_prefill_from_vllm_cache(
            q_all[q_s:q_e],
            kv_cache,
            slot,
            num_q_tokens=nq,
            S_kv=S,
            num_kv_heads=H_kv,
            head_dim=D,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_centroids=k_centroids,
            v_centroids=v_centroids,
            k_bit_width=k_bw,
            v_bit_width=v_bw,
            causal=True,
            softmax_scale=1.0 / math.sqrt(D),
            window_size_left=wsl,
            window_size_right=wsr,
        )
        out_buf[q_s:q_e] = out
    return out_buf


def run_case(label, B, seq_kv_list, H_q, H_kv, D, BS, k_bw=4, v_bw=4, seq_q_list=None):
    device = torch.device("cuda")
    k_centroids = (KCENT if k_bw == 4 else KCENT_8).to(device)
    v_centroids = (KCENT if v_bw == 4 else KCENT_8).to(device)
    torch.manual_seed(42)

    # If seq_q_list is None, default to S_q=1 per seq (hellaswag logprob eval).
    # If specified, per-seq Q lengths (for chunked-prefill / Q≠K cases).
    if seq_q_list is None:
        seq_q_list = [1] * B
    assert len(seq_q_list) == B
    # Each seq's Q tokens correspond to the LAST seq_q_list[i] positions of its
    # K cache (chunked-prefill semantics: the new chunk being appended).
    for q, k in zip(seq_q_list, seq_kv_list, strict=False):
        assert q <= k, f"Q={q} must be <= K={k} for chunked prefill"
    total_q = sum(seq_q_list)
    q_all = torch.randn(total_q, H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    q_starts = torch.tensor(
        [0] + list(torch.tensor(seq_q_list).cumsum(0).tolist()),
        device=device,
        dtype=torch.int32,
    )
    kv_cache, block_table, seq_lens, k_pd, v_pd = _build_vllm_cache(
        B, seq_kv_list, H_kv, D, BS, device, k_bw=k_bw, v_bw=v_bw
    )

    try:
        out_varlen = run_varlen(
            q_all,
            q_starts,
            kv_cache,
            seq_lens,
            block_table,
            H_kv,
            D,
            k_pd,
            v_pd,
            k_centroids,
            v_centroids,
            k_bw,
            v_bw,
        )
        torch.cuda.synchronize()
    except Exception as e:
        print(f"  {label:45s}  VARLEN CRASHED: {type(e).__name__}: {str(e)[:80]}")
        return False

    try:
        out_ref = run_perseq(
            q_all,
            q_starts,
            kv_cache,
            seq_lens,
            block_table,
            H_kv,
            D,
            k_pd,
            v_pd,
            k_centroids,
            v_centroids,
            k_bw,
            v_bw,
            BS,
        )
        torch.cuda.synchronize()
    except Exception as e:
        print(f"  {label:45s}  PER-SEQ CRASHED: {type(e).__name__}: {str(e)[:80]}")
        return False

    close = torch.allclose(out_varlen, out_ref, atol=1e-2, rtol=1e-2)
    max_err = (out_varlen - out_ref).float().abs().max().item()
    # cos per-seq (slice by q_starts, which respects seq_q_list)
    cos_list = []
    for i in range(B):
        s, e = int(q_starts[i]), int(q_starts[i + 1])
        if s == e:
            continue
        a = out_varlen[s:e].float().flatten()
        b = out_ref[s:e].float().flatten()
        c = F.cosine_similarity(a, b, dim=0).item()
        cos_list.append(c)
    min_cos = min(cos_list) if cos_list else 1.0
    ok = close and min_cos >= 0.999
    mark = "PASS" if ok else "FAIL"
    print(f"  {label:45s}  max_err={max_err:.4f}  min_cos={min_cos:.6f}  {mark}")
    return ok


def main():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"CC : {torch.cuda.get_device_capability(0)}")
    print("=" * 60)

    all_ok = True
    BS = 32  # Qwen3.5 production uses block_size=32

    # Step 1: hellaswag shape, MHA (no pack_gqa), TQ4
    print("\n--- Step 1: MHA, qhead_per_kvhead=1, TQ4 ---")
    for label, B, seq_kv in [
        ("B=80 uniform 39 tokens", 80, [39] * 80),
        ("B=80 jagged 20..99", 80, list(range(20, 100))),
        ("B=20 mid 150 tokens", 20, [150] * 20),
        ("B=8 long 2048", 8, [2048] * 8),
        # num_seqs ceiling probe: the batch widths a full hellaswag run
        # presents to the varlen launch.
        ("B=150 short 39", 150, [39] * 150),
        ("B=256 short 39", 256, [39] * 256),
        ("B=400 hellaswag full", 400, [39] * 400),
    ]:
        ok = run_case(label, B, seq_kv, H_q=4, H_kv=4, D=128, BS=BS)
        all_ok = all_ok and ok

    # Step 2: GQA (pack_gqa=True, qhead_per_kvhead=4) — matches Qwen3.5-27B TP=2 shape
    print("\n--- Step 2: GQA qhead_per_kvhead=4, TQ4 (varlen path) ---")
    for label, B, seq_kv in [
        ("B=80 uniform 39 tokens GQA", 80, [39] * 80),
        ("B=20 mid 150 tokens GQA", 20, [150] * 20),
        ("B=8 long 2048 GQA", 8, [2048] * 8),
        # num_seqs ceiling probe at GQA
        ("B=150 short 39 GQA", 150, [39] * 150),
        ("B=256 short 39 GQA", 256, [39] * 256),
        ("B=400 hellaswag full GQA", 400, [39] * 400),
    ]:
        ok = run_case(label, B, seq_kv, H_q=16, H_kv=4, D=128, BS=BS)
        all_ok = all_ok and ok

    # Step 2.5: chunked prefill — Q != K within the same batch. The
    # lm-eval hellaswag shape: B=108, seq_lens [46, 46, ...] with
    # cu_seqlens_q [0, 22, 68, 114, ...], so seq 0 carries Q=22 K=46 (a
    # chunk continuation) while every other seq carries Q=K=46.
    print("\n--- Step 2.5: chunked prefill (Q != K) — the hellaswag bug ---")
    chunked_cases = [
        # (label, B, seq_q_list, seq_kv_list, H_q, H_kv, D)
        ("B=2 seq0 chunk Q=22 K=46", 2, [22, 46], [46, 46], 4, 4, 128),
        ("B=4 mixed chunks", 4, [10, 50, 50, 30], [50, 50, 50, 50], 4, 4, 128),
        ("B=108 hellaswag exact (MHA D=128)", 108, [22] + [46] * 107, [46] * 108, 4, 4, 128),
        ("B=108 hellaswag exact GQA H_q=8", 108, [22] + [46] * 107, [46] * 108, 8, 2, 256),
        (
            "B=149 fresh prefill (control)",
            149,
            [88, 79, 75, 75, 72, 71, 68, 67] + [60] * 141,
            [88, 79, 75, 75, 72, 71, 68, 67] + [60] * 141,
            8,
            2,
            256,
        ),
        # A non-uniform mixed batch the strict dispatch path must
        # accept: num_tokens=53, num_seqs=7, some seqs doing MTP verify
        # (Q=4) and one doing a fresh prefill chunk (Q>4), so the total
        # Q is non-uniform.
        (
            "B=7 mixed prefill+decode (53 tokens)",
            7,
            [4, 4, 4, 4, 4, 4, 29],
            [200, 200, 200, 200, 200, 200, 250],
            8,
            2,
            256,
        ),
        # A mixed verify+prefill shape whose last sequence ends mid-tile:
        #   num_tok=80 num_seqs=7 H_q=12 H_kv=2 D=256
        #   seq_lens=[102,83,105,105,106,108,88]
        #   q_starts=[0,4,8,12,16,20,24,80]   (q_diffs=[4×6, 56])
        # 6 verify seqs (Q=4) plus one prefill chunk (Q=56 K=88), each
        # with its own K cache length. H_q=12 H_kv=2 gives
        # qhead_per_kvhead=6 — a per-layer override, not the model-level
        # ratio. At tile_n=64 the last seq takes ceil(88/64)=2 K blocks
        # and its second block spans rows [64, 128), past seqlen=88: the
        # per-seq predicate, not the tile bound, is what keeps that read
        # in range.
        (
            "HELLASWAG EXACT (B=7 H_q=12 H_kv=2)",
            7,
            [4, 4, 4, 4, 4, 4, 56],
            [102, 83, 105, 105, 106, 108, 88],
            12,
            2,
            256,
        ),
    ]
    for label, B, seq_q, seq_k, H_q, H_kv, D in chunked_cases:
        ok = run_case(label, B, seq_k, H_q=H_q, H_kv=H_kv, D=D, BS=BS, seq_q_list=seq_q)
        all_ok = all_ok and ok

    # Step 3: K8V8 (TQ8 inner branch) at the hellaswag shape
    print("\n--- Step 3: GQA qhead_per_kvhead=4, K8V8 (TQ8 branch) ---")
    for label, B, seq_kv in [
        ("B=80 K8V8 GQA short 39", 80, [39] * 80),
        ("B=150 K8V8 GQA short 39", 150, [39] * 150),
        ("B=256 K8V8 GQA short 39", 256, [39] * 256),
        ("B=400 K8V8 GQA hellaswag", 400, [39] * 400),
        ("B=80 K8V8 GQA long 2048", 80, [2048] * 80),
    ]:
        ok = run_case(label, B, seq_kv, H_q=16, H_kv=4, D=128, BS=BS, k_bw=8, v_bw=8)
        all_ok = all_ok and ok

    print()
    print("=" * 60)
    print("RESULT:", "ALL PASS" if all_ok else "FAILURES")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
