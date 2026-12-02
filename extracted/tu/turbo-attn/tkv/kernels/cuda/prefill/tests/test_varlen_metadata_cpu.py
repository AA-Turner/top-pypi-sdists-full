"CPU-side parity test for varlen metadata construction."

from __future__ import annotations

import pytest
import torch
import torch.nn.functional as F


def build_kv_slot_mapping_vectorized(
    seq_lens: torch.Tensor,  # (B,) int32 on CPU
    block_table: torch.Tensor,  # (B, max_pages) int32 on CPU
    BS: int,
):
    """Vectorized replica of the block_table → flat slot-index arithmetic
    (page_id * BS + within_block) used to address KV tokens in the paged
    cache.
    """
    device = seq_lens.device
    B = seq_lens.shape[0]
    seq_lens_i64 = seq_lens.to(torch.int64)
    cu_seqlens_k_i64 = F.pad(seq_lens_i64.cumsum(0), (1, 0))
    total_kv = int(cu_seqlens_k_i64[-1].item())
    if total_kv == 0:
        return torch.empty(0, dtype=torch.int64, device=device), cu_seqlens_k_i64
    seq_idx_per_tok = torch.repeat_interleave(
        torch.arange(B, device=device, dtype=torch.int64), seq_lens_i64
    )
    local_tok = (
        torch.arange(total_kv, device=device, dtype=torch.int64) - cu_seqlens_k_i64[seq_idx_per_tok]
    )
    block_col = local_tok // BS
    within_block = local_tok % BS
    page_ids = block_table[seq_idx_per_tok, block_col].to(torch.int64)
    kv_slot_mapping = page_ids * BS + within_block
    return kv_slot_mapping, cu_seqlens_k_i64


def build_kv_slot_mapping_perseq(
    seq_lens: torch.Tensor,
    block_table: torch.Tensor,
    BS: int,
):
    """Per-seq loop baseline: computes each sequence's flat slot mapping
    independently and concatenates them, as the parity oracle for
    ``build_kv_slot_mapping_vectorized``.
    """
    device = seq_lens.device
    B = seq_lens.shape[0]
    chunks = []
    for i in range(B):
        S = int(seq_lens[i].item())
        if S == 0:
            continue
        tok = torch.arange(S, device=device, dtype=torch.int64)
        pages = block_table[i, (tok // BS).long()]
        slot = pages.to(torch.int64) * BS + (tok % BS)
        chunks.append(slot)
    if not chunks:
        return torch.empty(0, dtype=torch.int64, device=device)
    return torch.cat(chunks)


def _make_synthetic_block_table(seq_lens_list, BS, total_available_pages=None, seed=17):
    "Create a synthetic block table with non-contiguous pages."
    B = len(seq_lens_list)
    pages_per_seq = [(s + BS - 1) // BS for s in seq_lens_list]
    max_pages = max(pages_per_seq) if pages_per_seq else 1
    total_needed = sum(pages_per_seq)
    if total_available_pages is None:
        total_available_pages = max(total_needed + 4, 8)
    g = torch.Generator().manual_seed(seed)
    perm = torch.randperm(total_available_pages, generator=g).tolist()

    DEAD = 0xDEAD  # 57005 — valid int32 sentinel
    bt = torch.full((B, max_pages), DEAD, dtype=torch.int32)
    cursor = 0
    for i, np_i in enumerate(pages_per_seq):
        bt[i, :np_i] = torch.tensor(perm[cursor : cursor + np_i], dtype=torch.int32)
        cursor += np_i
    return bt, pages_per_seq, total_available_pages


def run_case(label, seq_lens_list, BS):
    seq_lens = torch.tensor(seq_lens_list, dtype=torch.int32)
    block_table, pages_per_seq, num_pages = _make_synthetic_block_table(seq_lens_list, BS)

    slot_vec, cu_k = build_kv_slot_mapping_vectorized(seq_lens, block_table, BS)
    slot_ref = build_kv_slot_mapping_perseq(seq_lens, block_table, BS)

    ok = True
    messages = []

    total_kv = sum(seq_lens_list)
    if slot_vec.shape != slot_ref.shape:
        ok = False
        messages.append(f"shape mismatch: vec={tuple(slot_vec.shape)} ref={tuple(slot_ref.shape)}")

    if slot_vec.shape == slot_ref.shape:
        eq = torch.equal(slot_vec, slot_ref)
        if not eq:
            diff = (slot_vec != slot_ref).nonzero(as_tuple=True)[0]
            first = int(diff[0].item()) if diff.numel() > 0 else -1
            messages.append(
                f"value mismatch at {diff.numel()} positions; "
                f"first at idx {first}: vec={slot_vec[first].item()} ref={slot_ref[first].item()}"
            )
            ok = False

    # Bounds check: every slot must be in [0, num_pages * BS) AND must
    # not reference a cell marked 0xDEAD in the block_table (which would
    # mean we read past valid pages).
    max_slot = num_pages * BS - 1
    if slot_vec.numel() > 0:
        over = (slot_vec > max_slot).sum().item()
        if over:
            ok = False
            messages.append(f"{over} slots exceed max_slot={max_slot}")
        # Reconstruct the page_ids the vectorized path used and check none equals DEAD.
        page_ids = slot_vec // BS
        DEAD = 0xDEAD
        dead_hits = (page_ids == DEAD).sum().item()
        if dead_hits:
            ok = False
            messages.append(
                f"{dead_hits} slots point to DEAD page — gather fell off valid block_table range"
            )

    # cu_seqlens sanity
    if int(cu_k[-1].item()) != total_kv:
        ok = False
        messages.append(f"cu_seqlens_k[-1]={int(cu_k[-1].item())} != sum(seq_lens)={total_kv}")

    mark = "PASS" if ok else "FAIL"
    print(f"  {label:52s}  total_kv={total_kv:5d}  {mark}")
    for m in messages:
        print(f"      └─ {m}")
    return ok


#: Page sizes the varlen path is built for, plus BS=4 to stress the
#: block_col/within_block arithmetic at a size where an off-by-one cannot
#: hide inside a page.
BLOCK_SIZES = (16, 32, 4)


def cases_for(BS: int):
    """The shape matrix, shared by ``main()`` and the pytest cells."""
    return [
        ("single long seq", [8192]),
        ("B=8 heterogeneous lm-eval", [200, 250, 300, 500, 1000, 2000, 3000, 4000]),
        ("B=80 hellaswag short", [39] * 80),
        ("B=80 jagged 20..60", list(range(20, 100))),
        ("B=10 with zero-length", [128, 0, 256, 0, 512, 64, 0, 32, 96, 200]),
        ("B=4 partial last page", [BS * 3 + 7, BS + 1, BS * 2 - 1, 1]),
        ("B=1 len=1 (degenerate)", [1]),
        ("B=1 len=BS (exactly one page)", [BS]),
    ]


#: The module was a `python <file>` script for its whole life: no test
#: function, so pytest collected zero items from it and the parity it
#: asserts ran only when someone remembered to run it by hand. The cells
#: below are the same matrix under an assertion, so the CPU lane owns it.
@pytest.mark.cpu
@pytest.mark.parametrize(
    "BS,label,seq_lens",
    [(BS, label, lens) for BS in BLOCK_SIZES for label, lens in cases_for(BS)],
    ids=[f"BS{BS}-{label}" for BS in BLOCK_SIZES for label, _ in cases_for(BS)],
)
def test_vectorized_slot_mapping_matches_the_per_seq_loop(BS, label, seq_lens):
    assert run_case(label, seq_lens, BS)


def main():
    print("CPU-side Turbo prefill varlen metadata parity test")
    print("=" * 60)

    all_ok = True

    for BS in BLOCK_SIZES:
        print(f"\n--- BS={BS} ---")
        for label, seq_lens_list in cases_for(BS):
            ok = run_case(label, seq_lens_list, BS)
            all_ok = all_ok and ok

    print()
    print("=" * 60)
    print("RESULT:", "ALL PASS" if all_ok else "FAILURES")
    return 0 if all_ok else 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
