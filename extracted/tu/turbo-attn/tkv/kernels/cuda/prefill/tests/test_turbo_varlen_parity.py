"Tests varlen prefill parity and correctness."

import math
import sys

import torch
import torch.nn.functional as F

from tkv.kernels.cuda.prefill._tq4_test_codec import KCENT, tq4_compress
from tkv.kernels.cuda_compress_store import fused_cs_layout
from tkv.runtime.attend.turbo_prefill_paged_loader import (
    cute_prefill_from_vllm_cache,
    cute_prefill_from_vllm_cache_varlen,
)


def _layout(H_kv, k_pd, v_pd):
    "Return cache section offsets and total row size."
    layout = fused_cs_layout(H_kv, k_pd, v_pd, page_size=1)
    return layout["k_norm_off"], layout["v_packed_off"], layout["v_norm_off"], layout["total_bytes"]


def _build_vllm_cache(B, seq_lens_list, H_kv, D, k_pd, v_pd, BS, device):
    "Build a paged cache with randomized K/V and sequence metadata."
    k_norm_off, v_packed_off, v_norm_off, total_bytes = _layout(H_kv, k_pd, v_pd)
    max_pages = max((s + BS - 1) // BS for s in seq_lens_list)
    # Allocate one contiguous pool of pages, hand them out round-robin
    # so each seq gets NON-contiguous pages — this stresses the gather.
    total_pages = sum((s + BS - 1) // BS for s in seq_lens_list) + 4  # slack
    kv_cache = torch.zeros(total_pages, BS, total_bytes, device=device, dtype=torch.uint8)
    block_table = torch.zeros(B, max_pages, device=device, dtype=torch.int32)

    k_refs, v_refs = [], []
    # Interleave page allocation so seq i's pages are NOT contiguous.
    page_cursor = 0
    free_pages = list(range(total_pages))
    # Shuffle for robustness (same seed per run via torch.manual_seed outside).
    perm = torch.randperm(total_pages, generator=torch.Generator().manual_seed(17)).tolist()
    free_pages = [free_pages[i] for i in perm]

    for i, S in enumerate(seq_lens_list):
        np = (S + BS - 1) // BS
        pages = free_pages[page_cursor : page_cursor + np]
        page_cursor += np
        block_table[i, :np] = torch.tensor(pages, device=device, dtype=torch.int32)

        k = torch.randn(1, S, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
        v = torch.randn(1, S, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
        k_packed, k_norms = tq4_compress(k, KCENT)
        v_packed, v_norms = tq4_compress(v, KCENT)
        k_packed = k_packed.to(device).squeeze(0)  # (S, H_kv, k_pd)
        v_packed = v_packed.to(device).squeeze(0)
        k_norms = k_norms.to(device).squeeze(0)  # (S, H_kv)
        v_norms = v_norms.to(device).squeeze(0)

        # Write into the paged cache at the assigned slots.
        # Only the first H_kv*4 bytes of each norm section hold fp32 values;
        # the trailing pad bytes stay zero (they are never read back).
        for t in range(S):
            page_idx = pages[t // BS]
            slot = t % BS
            row = kv_cache[page_idx, slot]
            row[: H_kv * k_pd] = k_packed[t].reshape(-1).view(torch.uint8)
            row[k_norm_off : k_norm_off + H_kv * 2] = (
                k_norms[t].to(torch.bfloat16).contiguous().view(torch.uint8)
            )
            row[v_packed_off : v_packed_off + H_kv * v_pd] = (
                v_packed[t].reshape(-1).view(torch.uint8)
            )
            row[v_norm_off : v_norm_off + H_kv * 2] = (
                v_norms[t].to(torch.bfloat16).contiguous().view(torch.uint8)
            )

        # Dequant reference for this seq (for sanity — not used by parity).
        from tkv.kernels.cuda.prefill.turbo_attn_cute_reference import _dequant_tq4

        k_dq = (
            _dequant_tq4(k_packed.unsqueeze(0), k_norms.unsqueeze(0), KCENT.to(device))
            .to(torch.bfloat16)
            .squeeze(0)
        )
        v_dq = (
            _dequant_tq4(v_packed.unsqueeze(0), v_norms.unsqueeze(0), KCENT.to(device))
            .to(torch.bfloat16)
            .squeeze(0)
        )
        k_refs.append(k_dq)
        v_refs.append(v_dq)

    seq_lens_t = torch.tensor(seq_lens_list, device=device, dtype=torch.int32)
    return kv_cache, block_table, seq_lens_t, k_refs, v_refs


def _run_perseq_loop(
    q_all,
    q_starts,
    kv_cache,
    seq_lens,
    block_table,
    H_kv,
    D,
    k_pd,
    v_pd,
    centroids,
    BS,
    wsl=None,
    wsr=None,
):
    """Per-seq Python reference loop — the parity oracle for the varlen path."""
    device = q_all.device
    out_buf = torch.empty_like(q_all)
    for i in range(len(seq_lens)):
        q_start = int(q_starts[i])
        q_end = int(q_starts[i + 1])
        num_q = q_end - q_start
        if num_q == 0:
            continue
        S_kv = int(seq_lens[i].item())
        token_ids = torch.arange(S_kv, device=device, dtype=torch.int64)
        page_indices = block_table[i, (token_ids // BS).long()]
        kv_slot_mapping = page_indices * BS + (token_ids % BS)
        out_seq = cute_prefill_from_vllm_cache(
            q_all[q_start:q_end],
            kv_cache,
            kv_slot_mapping,
            num_q_tokens=num_q,
            S_kv=S_kv,
            num_kv_heads=H_kv,
            head_dim=D,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_centroids=centroids,
            v_centroids=centroids,
            causal=True,
            softmax_scale=1.0 / math.sqrt(D),
            window_size_left=wsl,
            window_size_right=wsr,
        )
        out_buf[q_start:q_end] = out_seq
    return out_buf


def _run_varlen(
    q_all,
    q_starts,
    kv_cache,
    seq_lens,
    block_table,
    H_kv,
    D,
    k_pd,
    v_pd,
    centroids,
    BS,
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
        k_centroids=centroids,
        v_centroids=centroids,
        causal=True,
        softmax_scale=1.0 / math.sqrt(D),
        window_size_left=wsl,
        window_size_right=wsr,
    )


def _cos_per_seq(out_old, out_new, q_starts):
    sims = []
    for i in range(len(q_starts) - 1):
        a = out_old[int(q_starts[i]) : int(q_starts[i + 1])].float().flatten()
        b = out_new[int(q_starts[i]) : int(q_starts[i + 1])].float().flatten()
        if a.numel() == 0:
            continue
        c = F.cosine_similarity(a, b, dim=0).item()
        sims.append(c)
    return sims


def _make_case(seed, seq_q_list, seq_kv_list, H_q, H_kv, D, BS, device):
    torch.manual_seed(seed)
    B = len(seq_q_list)
    total_q = sum(seq_q_list)
    q_all = torch.randn(total_q, H_q, D, device=device, dtype=torch.bfloat16) * 0.5
    q_starts = torch.tensor(
        [0] + list(torch.tensor(seq_q_list).cumsum(0).tolist()), device=device, dtype=torch.int32
    )
    k_pd, v_pd = D // 2, D // 2
    kv_cache, block_table, seq_lens, _, _ = _build_vllm_cache(
        B, seq_kv_list, H_kv, D, k_pd, v_pd, BS, device
    )
    return q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd


def test_1_parity():
    print("\n===== TEST 1: numerical parity (heterogeneous batch) =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16

    cases = [
        ("B=1 S_q=1 S_kv=128", [1], [128]),
        ("B=1 S_q=512 S_kv=512", [512], [512]),
        ("B=4 lm-eval", [1, 1, 1, 1], [200, 500, 1500, 3800]),
        ("B=8 full", [1] * 8, [200, 250, 300, 500, 1000, 2000, 3000, 4000]),
        ("B=3 chunked", [512, 1024, 2048], [512, 1024, 2048]),
    ]

    all_ok = True
    for H_q, H_kv, D in [(4, 4, 128), (4, 4, 256)]:
        print(f"\n-- head_dim={D} H_q={H_q} H_kv={H_kv} --")
        for label, sq, sk in cases:
            q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd = _make_case(
                42, sq, sk, H_q, H_kv, D, BS, device
            )
            out_old = _run_perseq_loop(
                q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
            )
            out_new = _run_varlen(
                q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
            )
            # Tolerances: the two code paths use different tile schedulers
            # (SingleTile vs SingleTileVarlen) and different mQ/mK layouts
            # (4D vs 3D) so bf16 accumulation order differs slightly.
            close = torch.allclose(out_old, out_new, atol=1e-2, rtol=1e-2)
            max_err = (out_old - out_new).float().abs().max().item()
            sims = _cos_per_seq(out_old, out_new, q_starts)
            min_cos = min(sims) if sims else 1.0
            ok = close and min_cos >= 0.9999
            mark = "PASS" if ok else "FAIL"
            print(f"  {label:28s}  max_err={max_err:.4f}  min_cos={min_cos:.6f}  {mark}")
            if not ok:
                all_ok = False
    return all_ok


def test_2_causal_isolation():
    print("\n===== TEST 2: causal isolation (no cross-seq leak) =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16
    H_q, H_kv, D = 4, 4, 128
    k_pd, v_pd = D // 2, D // 2
    seq_lens_list = [4, 4]

    # Build two fully distinct seqs: seq 0's K is all-zero (attention output
    # should be ~0), seq 1's K is large unit-like values.
    torch.manual_seed(0)
    k_norm_off, v_packed_off, v_norm_off, total_bytes = _layout(H_kv, k_pd, v_pd)
    NB = 2
    kv_cache = torch.zeros(NB, BS, total_bytes, device=device, dtype=torch.uint8)
    block_table = torch.tensor([[0], [1]], device=device, dtype=torch.int32)
    seq_lens = torch.tensor(seq_lens_list, device=device, dtype=torch.int32)

    # Seq 0: K=V=0  (norms=0 → dequant output = 0 regardless of centroid)
    # — already zero from the allocation. Leave as-is.

    # Seq 1: K=V=1 (bf16-representable), norm=1.
    S1 = 4
    k1 = torch.ones(S1, H_kv, D, device=device, dtype=torch.bfloat16)
    v1 = torch.ones(S1, H_kv, D, device=device, dtype=torch.bfloat16)
    k1_packed, k1_norms = tq4_compress(k1.unsqueeze(0), KCENT)
    v1_packed, v1_norms = tq4_compress(v1.unsqueeze(0), KCENT)
    k1_packed = k1_packed.to(device).squeeze(0)
    v1_packed = v1_packed.to(device).squeeze(0)
    k1_norms = k1_norms.to(device).squeeze(0)
    v1_norms = v1_norms.to(device).squeeze(0)
    for t in range(S1):
        row = kv_cache[1, t]
        row[: H_kv * k_pd] = k1_packed[t].reshape(-1).view(torch.uint8)
        row[k_norm_off : k_norm_off + H_kv * 2] = (
            k1_norms[t].to(torch.bfloat16).contiguous().view(torch.uint8)
        )
        row[v_packed_off : v_packed_off + H_kv * v_pd] = v1_packed[t].reshape(-1).view(torch.uint8)
        row[v_norm_off : v_norm_off + H_kv * 2] = (
            v1_norms[t].to(torch.bfloat16).contiguous().view(torch.uint8)
        )

    q_all = torch.randn(8, H_q, D, device=device, dtype=torch.bfloat16)
    q_starts = torch.tensor([0, 4, 8], device=device, dtype=torch.int32)

    out = _run_varlen(
        q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
    )
    out0 = out[0:4]
    out1 = out[4:8]
    # Seq 0 attends to K=0 → norm=0 → dequant=0 → attention output = 0.
    mag0 = out0.float().abs().max().item()
    mag1 = out1.float().abs().max().item()
    print(f"  seq0 (zero K) max(|out|) = {mag0:.6f}  (want ~0)")
    print(f"  seq1 (unit K) max(|out|) = {mag1:.6f}  (want > 0)")
    ok = mag0 < 1e-3 and mag1 > 0.1
    print(f"  {'PASS' if ok else 'FAIL'}")
    return ok


def test_3_sliding_window():
    print("\n===== TEST 3: sliding window parity =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16
    H_q, H_kv, D = 4, 4, 128
    q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd = _make_case(
        42, [1, 1, 1, 1], [200, 500, 1500, 3800], H_q, H_kv, D, BS, device
    )
    wsl, wsr = 1024, 0
    out_old = _run_perseq_loop(
        q_all,
        q_starts,
        kv_cache,
        seq_lens,
        block_table,
        H_kv,
        D,
        k_pd,
        v_pd,
        centroids,
        BS,
        wsl=wsl,
        wsr=wsr,
    )
    out_new = _run_varlen(
        q_all,
        q_starts,
        kv_cache,
        seq_lens,
        block_table,
        H_kv,
        D,
        k_pd,
        v_pd,
        centroids,
        BS,
        wsl=wsl,
        wsr=wsr,
    )
    max_err = (out_old - out_new).float().abs().max().item()
    sims = _cos_per_seq(out_old, out_new, q_starts)
    min_cos = min(sims) if sims else 1.0
    ok = max_err < 5e-2 and min_cos >= 0.9999
    print(
        f"  sliding(wsl={wsl}) max_err={max_err:.4f} min_cos={min_cos:.6f}  {'PASS' if ok else 'FAIL'}"
    )
    return ok


def test_4_single_seq_regression():
    print("\n===== TEST 4: single-seq regression (B=1 long) =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16
    H_q, H_kv, D = 4, 4, 128
    all_ok = True
    for S in [512, 2048, 8192, 32768]:
        q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd = _make_case(
            7, [S], [S], H_q, H_kv, D, BS, device
        )
        out_old = _run_perseq_loop(
            q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
        )
        out_new = _run_varlen(
            q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
        )
        max_err = (out_old - out_new).float().abs().max().item()
        cos = F.cosine_similarity(
            out_old.float().flatten(), out_new.float().flatten(), dim=0
        ).item()
        ok = max_err < 5e-2 and cos >= 0.9999
        mark = "PASS" if ok else "FAIL"
        print(f"  S={S:6d}  max_err={max_err:.4f}  cos={cos:.6f}  {mark}")
        if not ok:
            all_ok = False
    return all_ok


def test_5_hkv_alignment_coverage():
    "Test paged varlen prefill across KV head counts."
    print("\n===== TEST 5: H_kv alignment coverage (paged varlen) =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16
    D = 128

    # Cover both the H_kv values that stress section alignment (1, 2, 3,
    # 6) and those already byte-aligned by construction (4, 8, 16). All
    # should report "(aligned)" under the padded layout.
    cases = [(h, h, f"MHA H_kv={h}") for h in (1, 2, 3, 4, 6, 8, 16)]
    cases += [(h, h * 4, f"GQA H_kv={h} qpk=4") for h in (2, 4, 8)]

    all_ok = True
    for H_kv, H_q, label in cases:
        seq_q = [1, 1]
        seq_kv = [256, 384]
        q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd = _make_case(
            42, seq_q, seq_kv, H_q, H_kv, D, BS, device
        )
        try:
            out_old = _run_perseq_loop(
                q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
            )
            out_new = _run_varlen(
                q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
            )
        except RuntimeError as e:
            print(f"  {label:24s}  RAISED: {str(e)[:80]}  FAIL")
            all_ok = False
            continue
        # Finiteness + parity
        finite = torch.isfinite(out_new).all().item()
        max_err = (out_old - out_new).float().abs().max().item()
        sims = _cos_per_seq(out_old, out_new, q_starts)
        min_cos = min(sims) if sims else 1.0
        # Every shape MUST take the aligned zero-copy path.
        # _layout's v_packed_off IS k_norm_end: the end of K_packed+K_norm
        # is exactly where V_packed starts.
        _k_norm_off, k_norm_end, _v_norm_off, _total = _layout(H_kv, k_pd, v_pd)
        aligned = k_norm_end % 16 == 0
        tag = "aligned" if aligned else "REALIGNED-SHOULD-NEVER-FIRE"
        ok = finite and aligned and max_err < 5e-2 and min_cos >= 0.9999
        mark = "PASS" if ok else "FAIL"
        print(
            f"  {label:24s}  offset={k_norm_end:4d} ({tag})  "
            f"max_err={max_err:.4f}  cos={min_cos:.6f}  {mark}"
        )
        if not ok:
            all_ok = False
    return all_ok


def _write_token_into_cache(
    kv_cache,
    page_idx,
    slot,
    k_packed_t,
    k_norms_t,
    v_packed_t,
    v_norms_t,
    H_kv,
    k_pd,
    v_pd,
):
    "Write one token's compressed K/V data into a cache slot."
    k_norm_off, v_packed_off, v_norm_off, _total = _layout(H_kv, k_pd, v_pd)
    row = kv_cache[page_idx, slot]
    row[: H_kv * k_pd] = k_packed_t.reshape(-1).view(torch.uint8)
    row[k_norm_off : k_norm_off + H_kv * 2] = (
        k_norms_t.to(torch.bfloat16).contiguous().view(torch.uint8)
    )
    row[v_packed_off : v_packed_off + H_kv * v_pd] = v_packed_t.reshape(-1).view(torch.uint8)
    row[v_norm_off : v_norm_off + H_kv * 2] = (
        v_norms_t.to(torch.bfloat16).contiguous().view(torch.uint8)
    )


def test_6_cross_row_page_aliasing():
    "Test varlen prefill parity when batch rows share cache pages."
    print("\n===== TEST 6: cross-row page aliasing (radix-cache regime) =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16  # page size — matches the canonical TKV default
    # Cover MHA (H_kv=4) and the production GQA shape (Qwen3-4B:
    # H_q=32, H_kv=8, GQA=4). The H.2 chat regime that matters in
    # practice has a small per-request tail and a system-prompt-sized
    # shared prefix across all rows; we approximate with prefix=48
    # tokens (3 pages of size 16) + a 5-token per-request tail.
    #
    # (label, H_q, H_kv, D, q_lens, seq_lens)
    scenarios = [
        ("MHA leader+follower 256", 4, 4, 128, [256, 8], [256, 256]),
        ("MHA both followers 256", 4, 4, 128, [4, 8], [256, 256]),
        ("MHA leader+follower 512", 4, 4, 128, [512, 16], [512, 512]),
        ("MHA H.2 chat 4-batch", 4, 4, 128, [49, 5, 5, 5], [49, 54, 54, 54]),  # 3-page prefix
        # Qwen3-4B GQA-4 production shape.
        ("GQA-4 leader+follower 256", 32, 8, 128, [256, 8], [256, 256]),
        ("GQA-4 H.2 chat 4-batch", 32, 8, 128, [49, 5, 5, 5], [49, 54, 54, 54]),
        ("GQA-4 followers 4-batch", 32, 8, 128, [5, 5, 5, 5], [54, 54, 54, 54]),
    ]
    all_ok = True
    for label, H_q, H_kv, D, q_lens, seq_lens in scenarios:
        k_pd, v_pd = D // 2, D // 2
        _, _, _, total_bytes = _layout(H_kv, k_pd, v_pd)
        B = len(q_lens)
        assert len(seq_lens) == B
        torch.manual_seed(2026)

        # Shared prefix length: the largest page-aligned prefix that
        # every follower in the batch holds before its own Q window.
        # Computed as min over followers of ``(seq_len_i - q_len_i)``
        # rounded down to BS. Followers are seqs whose q_len < seq_len.
        followers = [i for i in range(B) if q_lens[i] < seq_lens[i]]
        if followers:
            min_prefix = min(seq_lens[i] - q_lens[i] for i in followers)
        else:
            min_prefix = min(seq_lens[i] for i in range(B))
        prefix_len = (min_prefix // BS) * BS
        assert prefix_len > 0, f"scenario {label} produced no shared prefix"
        prefix_pages = prefix_len // BS

        # Build shared prefix K/V (positions [0, prefix_len)).
        k_shared = torch.randn(prefix_len, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
        v_shared = torch.randn(prefix_len, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5

        def _compress(k, v):
            kp, kn = tq4_compress(k.unsqueeze(0), KCENT)
            vp, vn = tq4_compress(v.unsqueeze(0), KCENT)
            return (
                kp.to(device).squeeze(0),
                kn.to(device).squeeze(0),
                vp.to(device).squeeze(0),
                vn.to(device).squeeze(0),
            )

        k_sp, k_sn, v_sp, v_sn = _compress(k_shared, v_shared)

        # Per-seq tail: positions [prefix_len, seq_len_i). Each seq
        # owns its own physical pages for the tail (no alias).
        tail_lens = [max(0, seq_lens[i] - prefix_len) for i in range(B)]
        tail_pages_per = [(tl + BS - 1) // BS for tl in tail_lens]
        total_pages = prefix_pages + sum(tail_pages_per) + 4  # slack
        max_pages_seq = max((s + BS - 1) // BS for s in seq_lens)

        kv_cache = torch.zeros(total_pages, BS, total_bytes, device=device, dtype=torch.uint8)
        block_table = torch.zeros(B, max_pages_seq, device=device, dtype=torch.int32)

        # Fill shared prefix pages — written ONCE, referenced by every row.
        for t in range(prefix_len):
            page_idx = t // BS
            slot = t % BS
            _write_token_into_cache(
                kv_cache,
                page_idx,
                slot,
                k_sp[t],
                k_sn[t],
                v_sp[t],
                v_sn[t],
                H_kv,
                k_pd,
                v_pd,
            )
        # Aliased shared prefix in every row's block_table.
        for i in range(B):
            for p in range(prefix_pages):
                block_table[i, p] = p

        # Per-seq tail: independent K/V, independent physical pages.
        next_tail_page = prefix_pages
        for i in range(B):
            tail_len = tail_lens[i]
            if tail_len == 0:
                continue
            k_t = torch.randn(tail_len, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
            v_t = torch.randn(tail_len, H_kv, D, device=device, dtype=torch.bfloat16) * 0.5
            k_tp, k_tn, v_tp, v_tn = _compress(k_t, v_t)
            seq_tail_start_page = next_tail_page
            for t in range(tail_len):
                abs_t = prefix_len + t
                page_ord = abs_t // BS
                slot = abs_t % BS
                phys_page = seq_tail_start_page + (t // BS)
                _write_token_into_cache(
                    kv_cache,
                    phys_page,
                    slot,
                    k_tp[t],
                    k_tn[t],
                    v_tp[t],
                    v_tn[t],
                    H_kv,
                    k_pd,
                    v_pd,
                )
                block_table[i, page_ord] = phys_page
            next_tail_page += tail_pages_per[i]

        seq_lens_t = torch.tensor(seq_lens, device=device, dtype=torch.int32)
        # Independent Q per seq (concat into one varlen tensor).
        torch.manual_seed(2026 + 1)
        q_parts = [
            torch.randn(q_lens[i], H_q, D, device=device, dtype=torch.bfloat16) * 0.5
            for i in range(B)
        ]
        q_all = torch.cat(q_parts, dim=0)
        cumsum_q = [0]
        for ql in q_lens:
            cumsum_q.append(cumsum_q[-1] + ql)
        q_starts = torch.tensor(cumsum_q, device=device, dtype=torch.int32)

        # ── REFERENCE: B=1 per-seq dispatch over the SAME aliased cache. ──
        #
        # Each B=1 launch reads exactly its own slot_mapping; cannot
        # trigger cross-row aliasing pathology. This is the ground
        # truth the B=N varlen dispatch must reproduce element-wise.
        out_ref = torch.empty_like(q_all)
        for i in range(B):
            qi = q_all[int(q_starts[i]) : int(q_starts[i + 1])]
            S_i = int(seq_lens_t[i].item())
            tok = torch.arange(S_i, device=device, dtype=torch.int64)
            pages_i = block_table[i, (tok // BS).long()]
            slot_mapping_i = pages_i * BS + (tok % BS)
            out_i = cute_prefill_from_vllm_cache(
                qi,
                kv_cache,
                slot_mapping_i,
                num_q_tokens=qi.shape[0],
                S_kv=S_i,
                num_kv_heads=H_kv,
                head_dim=D,
                k_packed_dim=k_pd,
                v_packed_dim=v_pd,
                k_centroids=centroids,
                v_centroids=centroids,
                causal=True,
                softmax_scale=1.0 / math.sqrt(D),
            )
            out_ref[int(q_starts[i]) : int(q_starts[i + 1])] = out_i

        # ── BATCHED: B=N paged varlen dispatch with aliased pages. ──
        out_batched = cute_prefill_from_vllm_cache_varlen(
            q_all,
            kv_cache,
            seq_lens=seq_lens_t,
            block_table=block_table,
            cu_seqlens_q=q_starts,
            num_kv_heads=H_kv,
            head_dim=D,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_centroids=centroids,
            v_centroids=centroids,
            causal=True,
            softmax_scale=1.0 / math.sqrt(D),
        )

        max_err = (out_ref - out_batched).float().abs().max().item()
        sims = _cos_per_seq(out_ref, out_batched, q_starts)
        min_cos = min(sims) if sims else 1.0
        ok = max_err < 5e-2 and min_cos >= 0.9999
        per_seq = " ".join(f"s{i}={sims[i]:.4f}" for i in range(len(sims)))
        mark = "PASS" if ok else "FAIL"
        print(f"  {label:32s}  max_err={max_err:.4f}  {per_seq}  {mark}")
        if not ok:
            all_ok = False
    return all_ok


def test_7_highk_mtp_verify():
    "Test high-K MTP verification prefill parity."
    print("\n===== TEST 7: high-K MTP verify (prefill high-K dispatch target) =====")
    device = torch.device("cuda")
    centroids = KCENT.to(device)
    BS = 16
    all_ok = True
    # (label, H_q, H_kv, D)
    shapes = [
        ("MHA D=128", 4, 4, 128),
        ("GQA-8 D=128", 8, 1, 128),
        ("GQA-4 D=128 (Qwen3-4B)", 32, 8, 128),
    ]
    for label, H_q, H_kv, D in shapes:
        print(f"\n-- {label} --")
        for K in (12, 16, 32, 64, 128):
            B = 4
            ctx = 2048
            seq_q = [K] * B
            seq_kv = [ctx + K] * B  # K-token verify window at the tail of ctx
            q_all, q_starts, kv_cache, block_table, seq_lens, k_pd, v_pd = _make_case(
                2026, seq_q, seq_kv, H_q, H_kv, D, BS, device
            )
            out_old = _run_perseq_loop(
                q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
            )
            out_new = _run_varlen(
                q_all, q_starts, kv_cache, seq_lens, block_table, H_kv, D, k_pd, v_pd, centroids, BS
            )
            finite = torch.isfinite(out_new).all().item()
            max_err = (out_old - out_new).float().abs().max().item()
            sims = _cos_per_seq(out_old, out_new, q_starts)
            min_cos = min(sims) if sims else 1.0
            ok = finite and max_err < 5e-2 and min_cos >= 0.9999
            mark = "PASS" if ok else "FAIL"
            print(f"  K={K:3d} B={B}  max_err={max_err:.4f}  min_cos={min_cos:.6f}  {mark}")
            if not ok:
                all_ok = False
    return all_ok


if __name__ == "__main__":
    print(f"GPU: {torch.cuda.get_device_name(0)}  CC: {torch.cuda.get_device_capability(0)}")
    r1 = test_1_parity()
    r2 = test_2_causal_isolation()
    r3 = test_3_sliding_window()
    r4 = test_4_single_seq_regression()
    r5 = test_5_hkv_alignment_coverage()
    r6 = test_6_cross_row_page_aliasing()
    r7 = test_7_highk_mtp_verify()
    print("\n===== SUMMARY =====")
    print(f"  test_1_parity            : {'PASS' if r1 else 'FAIL'}")
    print(f"  test_2_causal_isolation  : {'PASS' if r2 else 'FAIL'}")
    print(f"  test_3_sliding_window    : {'PASS' if r3 else 'FAIL'}")
    print(f"  test_4_single_seq        : {'PASS' if r4 else 'FAIL'}")
    print(f"  test_5_hkv_alignment     : {'PASS' if r5 else 'FAIL'}")
    print(f"  test_6_cross_row_alias   : {'PASS' if r6 else 'FAIL'}")
    print(f"  test_7_highk_mtp_verify  : {'PASS' if r7 else 'FAIL'}")
    sys.exit(0 if all((r1, r2, r3, r4, r5, r6, r7)) else 1)
