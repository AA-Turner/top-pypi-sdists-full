# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Pure-PyTorch / Triton-tier RecentRing (s8) attention + exact LSE merge helpers.

Used by :class:`~tkv.runtime.attend.triton_attend.TritonDecodeAttend` and
:class:`~tkv.runtime.attend.triton_attend.TritonPrefillAttend` when a
:class:`~tkv.kernels.loaders.ring.RingLayer` is attached to :class:`TKVCore`.
Zero host syncs (CUDA/HIP-graph capturable) and portable across CUDA, ROCm,
XPU, and CPU.
"""

from __future__ import annotations

from typing import Any

import torch


def plan_ring_past_split(
    ring_layer: Any,
    block_table: torch.Tensor,
    seq_lens: torch.Tensor,
    page_size: int,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    """Split each sequence into compressed past ``[0, past_len)`` and s8 ring suffix.

    Returns ``(past_lens, held_rows, ring_valid, cand_pos)`` without host syncs:
    any sequence with partial or zero ring hits seamlessly falls back to the
    compressed KV slab for its non-ring prefix.
    """
    ring = ring_layer.ring
    w = int(ring.w)
    b = int(seq_lens.shape[0])
    ps = int(page_size)
    dev = seq_lens.device

    offsets = torch.arange(w, device=dev, dtype=torch.int64)
    sl = seq_lens.to(torch.int64)
    cand_pos = sl[:, None] - w + offsets[None, :]  # (B, W)
    in_range = cand_pos >= 0

    max_p = max(0, int(block_table.shape[1]) - 1)
    p_idx = (cand_pos.clamp(min=0) // ps).clamp(max=max_p)
    phys_page = torch.gather(block_table.to(torch.int64), 1, p_idx)
    cand_slots = torch.where(
        in_range,
        phys_page * ps + (cand_pos.clamp(min=0) % ps),
        torch.full_like(cand_pos, -1),
    )
    held = ring.held_rows(cand_slots.reshape(-1)).view(b, w)

    # Contiguous suffix of ring hits starts right after the last in-range miss.
    is_miss = in_range & (held < 0)
    last_miss = torch.where(is_miss, offsets[None, :], -1).amax(dim=1)
    suffix_start = torch.maximum(last_miss + 1, (w - sl).clamp(min=0))
    ring_count = (w - suffix_start).clamp(min=0)
    past_lens = (sl - ring_count).to(seq_lens.dtype)
    ring_valid = offsets[None, :] >= suffix_start[:, None]
    return past_lens, held, ring_valid, cand_pos


def lse_merge_into(
    out_past: torch.Tensor,
    lse_past: torch.Tensor,
    out_ring: torch.Tensor,
    lse_ring: torch.Tensor,
    dst: torch.Tensor,
) -> None:
    """Exact fp32 LSE merge of ``(out_past, lse_past)`` and ``(out_ring, lse_ring)``."""
    m = torch.maximum(lse_past, lse_ring)
    w_past = torch.where(torch.isfinite(lse_past), torch.exp(lse_past - m), 0.0)
    w_ring = torch.where(torch.isfinite(lse_ring), torch.exp(lse_ring - m), 0.0)
    denom = w_past + w_ring
    safe_denom = torch.where(denom > 0.0, denom, 1.0)
    merged = torch.where(
        denom.unsqueeze(-1) > 0.0,
        (w_past.unsqueeze(-1) * out_past.float() + w_ring.unsqueeze(-1) * out_ring.float())
        / safe_denom.unsqueeze(-1),
        0.0,
    )
    dst.copy_(merged.to(dst.dtype))


def _gather_ring_kv(
    ring_layer: Any,
    held_rows: torch.Tensor,
    ring_valid: torch.Tensor,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Dequantize gathered s8 ring rows -> ``(B, H_kv, W, D_ring)`` fp32 K and V."""
    safe_rows = torch.where(ring_valid, held_rows, torch.zeros_like(held_rows))
    k_ring = ring_layer.q[0][safe_rows].float() * ring_layer.s[0][safe_rows].unsqueeze(-1)
    v_ring = ring_layer.q[1][safe_rows].float() * ring_layer.s[1][safe_rows].unsqueeze(-1)
    return k_ring.permute(0, 2, 1, 3), v_ring.permute(0, 2, 1, 3)


def ring_attend_decode(
    q_rot: torch.Tensor,
    ring_layer: Any,
    held_rows: torch.Tensor,
    ring_valid: torch.Tensor,
    cand_pos: torch.Tensor,
    seq_lens: torch.Tensor,
    *,
    scale: float,
    sliding_window: int = 0,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Attend the s8 recent ring for single-token decode ``q_rot: (B, H_q, D)``."""
    b, num_heads, d_q = (int(x) for x in q_rot.shape)
    k_ring, v_ring = _gather_ring_kv(ring_layer, held_rows, ring_valid)
    num_kv_heads = int(k_ring.shape[1])
    w = int(k_ring.shape[2])
    d_ring = int(k_ring.shape[3])
    gqa = num_heads // num_kv_heads

    q_f = q_rot[..., :d_ring].float().view(b, num_kv_heads, gqa, d_ring)
    scores = torch.matmul(q_f, k_ring.transpose(-2, -1)).view(b, num_heads, w) * float(scale)

    mask = ring_valid
    if sliding_window > 0:
        mask = mask & (cand_pos > (seq_lens.to(torch.int64)[:, None] - 1 - int(sliding_window)))
    scores = scores.masked_fill(~mask[:, None, :], float("-inf"))

    m_ring = scores.max(dim=-1).values
    m_safe = torch.where(torch.isfinite(m_ring), m_ring, 0.0)
    p = torch.where(mask[:, None, :], torch.exp(scores - m_safe.unsqueeze(-1)), 0.0)
    l_ring = p.sum(dim=-1)
    lse_ring = torch.where(l_ring > 0.0, m_ring + torch.log(l_ring.clamp(min=1e-30)), float("-inf"))
    out_ring = torch.matmul(p.view(b, num_kv_heads, gqa, w), v_ring).view(b, num_heads, d_ring)
    out_ring = torch.where(
        l_ring.unsqueeze(-1) > 0.0,
        out_ring / l_ring.clamp(min=1e-30).unsqueeze(-1),
        0.0,
    )
    if d_q > d_ring:
        out_ring = torch.nn.functional.pad(out_ring, (0, d_q - d_ring))
    return out_ring, lse_ring


def ring_attend_prefill(
    q_rot: torch.Tensor,
    ring_layer: Any,
    held_rows: torch.Tensor,
    ring_valid: torch.Tensor,
    cand_pos: torch.Tensor,
    seq_lens: torch.Tensor,
    cu_seqlens_q: torch.Tensor | None,
    *,
    scale: float,
    causal: bool = True,
    sliding_window: int = 0,
    uniform_q_len: int = 0,
    ancestor_mask: torch.Tensor | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Attend the s8 recent ring for varlen prefill or uniform MTP/tree verify."""
    n_tok, num_heads, d_q = (int(x) for x in q_rot.shape)
    b = int(seq_lens.shape[0])
    dev = q_rot.device
    k_ring, v_ring = _gather_ring_kv(ring_layer, held_rows, ring_valid)
    num_kv_heads = int(k_ring.shape[1])
    w = int(k_ring.shape[2])
    d_ring = int(k_ring.shape[3])
    gqa = num_heads // num_kv_heads

    tok_idx = torch.arange(n_tok, device=dev, dtype=torch.int64)
    sl = seq_lens.to(torch.int64)
    if uniform_q_len > 0:
        u = int(uniform_q_len)
        b_of_t = (tok_idx // u).clamp(max=max(0, b - 1))
        q_local = tok_idx % u
        q_offset_base = sl[b_of_t] - u
    else:
        assert cu_seqlens_q is not None
        cu = cu_seqlens_q.to(torch.int64)
        b_of_t = torch.searchsorted(cu[1:], tok_idx, right=True).clamp(max=max(0, b - 1))
        q_start = cu[b_of_t]
        q_end = cu[b_of_t + 1]
        q_local = tok_idx - q_start
        q_offset_base = sl[b_of_t] - (q_end - q_start)
    q_abs_pos = q_offset_base + q_local

    out_ring = torch.empty((n_tok, num_heads, d_q), dtype=torch.float32, device=dev)
    lse_ring = torch.empty((n_tok, num_heads), dtype=torch.float32, device=dev)

    tile = 64
    for t0 in range(0, n_tok, tile):
        t1 = min(n_tok, t0 + tile)
        nt = t1 - t0
        bt = b_of_t[t0:t1]
        q_tile = q_rot[t0:t1, :, :d_ring].float().view(nt, num_kv_heads, gqa, d_ring)
        kt = k_ring[bt]  # (nt, H_kv, W, D_ring)
        vt = v_ring[bt]
        scores = torch.matmul(q_tile, kt.transpose(-2, -1)).view(nt, num_heads, w) * float(scale)

        k_pos = cand_pos[bt]  # (nt, W)
        mask = ring_valid[bt]
        q_pos = q_abs_pos[t0:t1, None]

        if ancestor_mask is not None:
            q_base = q_offset_base[t0:t1, None]
            in_verify = k_pos >= q_base
            k_loc = (k_pos - q_base).clamp(min=0, max=int(ancestor_mask.shape[-1]) - 1)
            ql = q_local[t0:t1, None].clamp(max=int(ancestor_mask.shape[-2]) - 1)
            if ancestor_mask.dim() == 2:
                tm = ancestor_mask[ql, k_loc] != 0
            else:
                tm = ancestor_mask[bt[:, None], ql, k_loc] != 0
            mask = mask & ((~in_verify) | tm)
            if sliding_window > 0:
                mask = mask & (k_pos > (q_pos - int(sliding_window)))
        elif causal:
            mask = mask & (k_pos <= q_pos)
            if sliding_window > 0:
                mask = mask & (k_pos > (q_pos - int(sliding_window)))
        elif sliding_window > 0:
            mask = mask & ((k_pos - q_pos).abs() < int(sliding_window))

        scores = scores.masked_fill(~mask[:, None, :], float("-inf"))
        m_t = scores.max(dim=-1).values
        m_safe = torch.where(torch.isfinite(m_t), m_t, 0.0)
        p = torch.where(mask[:, None, :], torch.exp(scores - m_safe.unsqueeze(-1)), 0.0)
        l_t = p.sum(dim=-1)
        lse_t = torch.where(l_t > 0.0, m_t + torch.log(l_t.clamp(min=1e-30)), float("-inf"))
        o_t = torch.matmul(p.view(nt, num_kv_heads, gqa, w), vt).view(nt, num_heads, d_ring)
        o_t = torch.where(
            l_t.unsqueeze(-1) > 0.0,
            o_t / l_t.clamp(min=1e-30).unsqueeze(-1),
            0.0,
        )
        if d_q > d_ring:
            o_t = torch.nn.functional.pad(o_t, (0, d_q - d_ring))
        out_ring[t0:t1] = o_t
        lse_ring[t0:t1] = lse_t

    return out_ring, lse_ring
