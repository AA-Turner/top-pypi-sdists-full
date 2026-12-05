# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Bounded varlen MLA prefill over paged latent cache slots."""

from __future__ import annotations

from dataclasses import dataclass

import torch

from tkv.runtime.mla.ops import gather_dequant


@dataclass(frozen=True)
class KeyPiece:
    """Keys ``[start, start + length)`` of sequence ``seq``."""

    seq: int
    start: int
    length: int


def plan_prefix_chunks(prefix_lens: list[int], key_chunk: int) -> list[list[KeyPiece]]:
    """Pack every sequence's cached prefix into chunks of at most ``key_chunk`` keys."""
    if key_chunk <= 0:
        raise ValueError(f"key_chunk must be positive, got {key_chunk}")
    chunks: list[list[KeyPiece]] = []
    current: list[KeyPiece] = []
    room = key_chunk
    for seq, total in enumerate(prefix_lens):
        start = 0
        while start < total:
            take = min(room, total - start)
            current.append(KeyPiece(seq, start, take))
            start += take
            room -= take
            if room == 0:
                chunks.append(current)
                current, room = [], key_chunk
    if current:
        chunks.append(current)
    return chunks


def merge_partial(
    acc_o: torch.Tensor,
    acc_lse: torch.Tensor,
    rows: torch.Tensor | None,
    o: torch.Tensor,
    lse: torch.Tensor,
) -> None:
    """Fold a normalised partial ``(o, lse)`` for ``rows`` into the running ``(acc_o, acc_lse)``."""
    if acc_o.is_cuda:
        from tkv.kernels.cuda.prefill.online_softmax_merge import merge_partial_

        merge_partial_(acc_o, acc_lse, rows, o, lse)
        return
    old_lse = acc_lse if rows is None else acc_lse.index_select(0, rows)
    new_lse = torch.logaddexp(old_lse, lse)
    w_old = torch.exp(old_lse - new_lse).unsqueeze(-1)
    w_new = torch.exp(lse - new_lse).unsqueeze(-1)
    old_o = acc_o if rows is None else acc_o.index_select(0, rows)
    merged = old_o * w_old + o.float() * w_new
    if rows is None:
        acc_o.copy_(merged)
        acc_lse.copy_(new_lse)
    else:
        acc_o.index_copy_(0, rows, merged)
        acc_lse.index_copy_(0, rows, new_lse)


def _prefill_kv_buffers(q, kv_b, k_rope, nope_dim, value_dim):
    if q.is_cuda:
        from tkv.kernels.mla_prefill_kv import prepare_mla_prefill_kv

        return prepare_mla_prefill_kv(kv_b, k_rope, nope_dim, dtype=q.dtype)
    k_flat = torch.cat(
        [
            kv_b[..., :nope_dim],
            k_rope.unsqueeze(1).expand(kv_b.shape[0], q.shape[1], k_rope.shape[-1]),
        ],
        dim=-1,
    )
    # The Turbo prefill loader wants one head dim for K and V; pad V and strip
    # the pad off the result.
    v_flat = kv_b[..., nope_dim:]
    v_pad = q.shape[-1] - value_dim
    if v_pad > 0:
        v_flat = torch.nn.functional.pad(v_flat, (0, v_pad))

    return (
        k_flat.to(q.dtype).unsqueeze(0).contiguous(),
        v_flat.to(q.dtype).unsqueeze(0).contiguous(),
    )


def unfold_attend(
    *,
    kv_b_weight: torch.Tensor,
    kv_lora_rank: int,
    nope_dim: int,
    value_dim: int,
    scale: float,
    q: torch.Tensor,
    latent: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    cu_seqlens_k: torch.Tensor,
    max_seqlen_q: int,
    max_seqlen_k: int,
    causal: bool,
    lse_out: torch.Tensor | None,
) -> tuple[torch.Tensor, torch.Tensor | None]:
    """Unfold ``latent`` through ``kv_b_proj`` and run Turbo prefill varlen; ``(out, lse_out)``."""
    total_kv = int(latent.shape[0])
    kv_c = latent[:, :kv_lora_rank]
    k_rope = latent[:, kv_lora_rank:]
    kv_b = torch.nn.functional.linear(kv_c, kv_b_weight.to(kv_c.dtype)).view(
        total_kv, q.shape[1], nope_dim + value_dim
    )
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.loaders import BypassLoader

    keys, values = _prefill_kv_buffers(q, kv_b, k_rope, nope_dim, value_dim)
    loader = BypassLoader.from_bf16(keys, values, is_paged=False)
    out = turbo_prefill(
        q.unsqueeze(0).contiguous(),
        loader=loader,
        causal=causal,
        softmax_scale=scale,
        cu_seqlens_q=cu_seqlens_q,
        cu_seqlens_k=cu_seqlens_k,
        max_seqlen_q=max_seqlen_q,
        max_seqlen_k=max_seqlen_k,
        lse_out=lse_out,
    )
    return out[0, ..., :value_dim], lse_out


def attend_in_key_chunks(
    *,
    kv_b_weight: torch.Tensor,
    kv_lora_rank: int,
    nope_dim: int,
    value_dim: int,
    scale: float,
    codec,
    q: torch.Tensor,
    cache: torch.Tensor,
    block_table: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    query_offsets: list[int],
    seq_lens: list[int],
    output: torch.Tensor,
    key_chunk: int,
) -> None:
    """Attend new causal keys, then fold bounded cached-prefix tiles into the result.

    Host query offsets and total sequence lengths come from the caller's schedule.
    The device cumulative query offsets describe the same packed query rows.
    """
    cu_q = query_offsets
    num_tokens = q.shape[0]
    device = q.device
    if (
        key_chunk <= 0
        or len(cu_q) != len(seq_lens) + 1
        or not cu_q
        or cu_q[0] != 0
        or cu_q[-1] != num_tokens
        or block_table.shape[0] != len(seq_lens)
        or cu_seqlens_q.numel() != len(cu_q)
    ):
        raise ValueError("invalid MLA chunk size, block table, or packed query offsets")
    q_lens = [hi - lo for lo, hi in zip(cu_q[:-1], cu_q[1:], strict=True)]
    prefix = [s - n for s, n in zip(seq_lens, q_lens, strict=True)]
    if min(q_lens, default=0) < 0 or min(prefix, default=0) < 0:
        raise ValueError("query offsets must be ordered and query lengths fit each sequence")
    if not num_tokens:
        return
    single_seq = len(seq_lens) == 1
    heads, dv = q.shape[1], value_dim
    acc_o = torch.zeros((num_tokens, heads, dv), dtype=torch.float32, device=device)
    acc_lse = torch.full((num_tokens, heads), float("-inf"), dtype=torch.float32, device=device)

    def run(pieces: list[KeyPiece], causal: bool) -> None:
        seqs = [p.seq for p in pieces]
        rows = (
            None
            if single_seq
            else torch.cat([torch.arange(cu_q[s], cu_q[s + 1], device=device) for s in seqs])
        )
        lens = [p.length for p in pieces]
        cu_k_host, cu_q_host = [0], [0]
        for p in pieces:
            cu_k_host.append(cu_k_host[-1] + p.length)
            cu_q_host.append(cu_q_host[-1] + q_lens[p.seq])
        cu_k = torch.tensor(cu_k_host, dtype=torch.int32, device=device)
        seq_lens_device = torch.tensor(lens, dtype=torch.int32, device=device)
        page_rows = (
            block_table
            if single_seq
            else block_table.index_select(0, torch.tensor(seqs, dtype=torch.int64, device=device))
        )
        count = cu_k_host[-1]
        token_to_seq = torch.repeat_interleave(
            torch.arange(len(pieces), dtype=torch.int32, device=device),
            seq_lens_device,
            output_size=count,
        )
        latent = torch.empty(
            (count, kv_lora_rank + q.shape[-1] - nope_dim), dtype=torch.bfloat16, device=device
        )
        gather_dequant(
            codec=codec,
            kv_cache=cache,
            dst=latent,
            block_table=page_rows.to(torch.int32),
            cu_seq_lens=cu_k,
            token_to_seq=token_to_seq,
            num_tokens=count,
            seq_starts=torch.tensor([p.start for p in pieces], dtype=torch.int32, device=device),
            use_kernel=q.is_cuda,
        )
        piece_q = q if rows is None else q.index_select(0, rows)
        lse = torch.empty((piece_q.shape[0], heads), dtype=torch.float32, device=device)
        o, _ = unfold_attend(
            kv_b_weight=kv_b_weight,
            kv_lora_rank=kv_lora_rank,
            nope_dim=nope_dim,
            value_dim=value_dim,
            scale=scale,
            q=piece_q,
            latent=latent,
            cu_seqlens_q=cu_seqlens_q.to(torch.int32)
            if single_seq
            else torch.tensor(cu_q_host, dtype=torch.int32, device=device),
            cu_seqlens_k=cu_k,
            max_seqlen_q=max(q_lens[s] for s in seqs),
            max_seqlen_k=max(lens),
            causal=causal,
            lse_out=lse,
        )
        merge_partial(acc_o, acc_lse, rows, o, lse)

    # Each sequence's own new keys, causally (bottom-right aligned on its queries).
    run([KeyPiece(i, prefix[i], q_lens[i]) for i in range(len(seq_lens)) if q_lens[i] > 0], True)
    for chunk in plan_prefix_chunks(
        [n if q_lens[i] else 0 for i, n in enumerate(prefix)], key_chunk
    ):
        run(chunk, False)
    output[:num_tokens].copy_(acc_o.to(output.dtype))
