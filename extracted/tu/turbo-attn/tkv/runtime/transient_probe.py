# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Probe attention kernel allocations for peak-memory measurement."

from __future__ import annotations

import gc
import logging
from dataclasses import dataclass

import torch

from tkv.kernels.cuda_compress_store import fused_cs_layout
from tkv.kernels.loaders import TkvDecodeLoader
from tkv.kernels.turbo_attn_decode import tq_splitk_batch_decode
from tkv.runtime.attend.prewarm import _probe_codebook
from tkv.runtime.attend.turbo_prefill_paged_loader import turbo_prefill_from_paged_cache_varlen
from tkv.runtime.memory_plan_transients import decode_partials_worst_cell

logger = logging.getLogger(__name__)

#: Distinct pages of the throwaway cache. Block tables cycle through them, so a
#: launch reads the same few pages for every position.
_SCRATCH_PAGES = 4


@dataclass(frozen=True)
class AttentionProbe:
    "Allocation and peak-memory measurements from an attention probe."

    decode_cell: tuple[int, int]
    decode_launch_bytes: int
    prefill_launch_bytes: int
    peak_bytes: int

    def describe(self) -> str:
        batch, splits = self.decode_cell
        return (
            f"decode batch {batch} x {splits} splits {self.decode_launch_bytes / 2**20:.1f} MiB, "
            f"prefill chunk {self.prefill_launch_bytes / 2**20:.1f} MiB, "
            f"peak with the layer's live tensors {self.peak_bytes / 2**20:.1f} MiB"
        )


def _launch_peak(device: torch.device, fn) -> tuple[int, int]:
    "Measure allocation beyond the initial live memory and the absolute peak."
    torch.cuda.synchronize(device)
    base = torch.cuda.memory_allocated(device)
    torch.cuda.reset_peak_memory_stats(device)
    fn()
    torch.cuda.synchronize(device)
    peak = int(torch.cuda.max_memory_allocated(device))
    return peak - int(base), peak


def _probe_cache(device, num_kv_heads, k_pd, v_pd, page_size):
    lay = fused_cs_layout(num_kv_heads, k_pd, v_pd, page_size=1)
    cache = torch.zeros(
        _SCRATCH_PAGES, page_size, int(lay["total_bytes"]), dtype=torch.uint8, device=device
    )
    return cache, lay


def _decode_launch(
    *,
    device,
    dtype,
    num_q_heads,
    num_kv_heads,
    head_dim,
    page_size,
    k_bits,
    v_bits,
    batch,
    splits,
    oscar,
    vq_k=False,
    vq_v=False,
):
    "Build a callable for a decode launch with the specified batch and split count."
    k_pd, v_pd = (head_dim * k_bits + 7) // 8, (head_dim * v_bits + 7) // 8
    cache, lay = _probe_cache(device, num_kv_heads, k_pd, v_pd, page_size)
    pages_per_seq = max(1, int(splits))
    indices = (torch.arange(batch * pages_per_seq, device=device) % _SCRATCH_PAGES).to(torch.int32)
    indptr = (torch.arange(batch + 1, device=device) * pages_per_seq).to(torch.int32)
    lpl = torch.full((batch,), page_size, dtype=torch.int32, device=device)
    k_cb = _probe_codebook(k_bits, vq_k).to(device).contiguous().float()
    v_cb = _probe_codebook(v_bits, vq_v).to(device).contiguous().float()
    loader = TkvDecodeLoader.from_compressed(
        kv_cache=cache,
        k_centroids=k_cb,
        v_centroids=v_cb,
        paged_kv_indptr=indptr,
        paged_kv_indices=indices,
        paged_kv_last_page_len=lpl,
        page_size=page_size,
        num_kv_heads=num_kv_heads,
        k_packed_off=lay["k_packed_off"],
        k_norm_off=lay["k_norm_off"],
        v_packed_off=lay["v_packed_off"],
        v_norm_off=lay["v_norm_off"],
        k_packed_dim=k_pd,
        v_packed_dim=v_pd,
        k_bw=k_bits,
        v_bw=v_bits,
        vq_mode_k=bool(vq_k),
        vq_mode_v=bool(vq_v),
    )
    q = torch.zeros(batch, num_q_heads, head_dim, dtype=dtype, device=device)
    out = torch.empty_like(q)
    eye = torch.eye(head_dim, dtype=dtype, device=device)
    # OSCAR's store holds one query matrix per KV head and one output matrix per query head.
    oscar_q = eye.expand(num_kv_heads, -1, -1).contiguous() if oscar else None
    oscar_out = eye.expand(num_q_heads, -1, -1).contiguous() if oscar else None

    # The build the dispatch would launch with no tuned table at this batch
    # (tile, launch-bounds hint, heads per warp), at the probe's worst split
    # count. Splits are a launch argument; the build is the compile key, and
    # this cell is one the image bake enumerates
    # (tkv.kernels.decode_variant_grid._untuned_fallback_cells). Launching
    # the kernel's own defaults instead built a SIMT variant no serving path
    # picks, which a TKV_NO_JIT=1 boot refuses as not baked.
    from tkv.runtime.autotune import _static_splits_heuristic

    _kind, _ns, tile_tokens, min_blocks, hpw = _static_splits_heuristic(
        batch * num_kv_heads,
        torch.cuda.get_device_properties(device).multi_processor_count,
        k_bw=k_bits,
        v_bw=v_bits,
        h_kv=num_kv_heads,
    )

    def launch():
        tq_splitk_batch_decode(
            q,
            loader=loader,
            num_splits=int(splits),
            out=out,
            oscar_q=oscar_q,
            oscar_out=oscar_out,
            tile_tokens=int(tile_tokens),
            min_blocks_per_sm=min_blocks,
            hpw=hpw,
        )

    return launch, (cache, indices, indptr, lpl, q, out, oscar_q, oscar_out)


def _prefill_launch(
    *,
    device,
    dtype,
    num_q_heads,
    num_kv_heads,
    head_dim,
    page_size,
    k_bits,
    v_bits,
    chunk,
    context,
    vq_k=False,
    vq_v=False,
):
    """One prefill chunk of ``chunk`` queries over ``context`` keys."""
    k_pd, v_pd = (head_dim * k_bits + 7) // 8, (head_dim * v_bits + 7) // 8
    cache, _ = _probe_cache(device, num_kv_heads, k_pd, v_pd, page_size)
    pages = -(-int(context) // page_size)
    table = (torch.arange(pages, device=device) % _SCRATCH_PAGES).to(torch.int32).reshape(1, pages)
    q = torch.zeros(chunk, num_q_heads, head_dim, dtype=dtype, device=device)
    kw = dict(
        q=q,
        kv_cache=cache,
        seq_lens=torch.full((1,), int(context), dtype=torch.int32, device=device),
        block_table=table,
        cu_seqlens_q=torch.tensor([0, chunk], dtype=torch.int32, device=device),
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        k_packed_dim=k_pd,
        v_packed_dim=v_pd,
        k_centroids=_probe_codebook(k_bits, vq_k).to(device).contiguous().float(),
        v_centroids=_probe_codebook(v_bits, vq_v).to(device).contiguous().float(),
        k_bit_width=k_bits,
        v_bit_width=v_bits,
        vq_mode_k=bool(vq_k),
        vq_mode_v=bool(vq_v),
        causal=True,
        softmax_scale=head_dim**-0.5,
        s_kv_py=int(context),
    )
    return (lambda: turbo_prefill_from_paged_cache_varlen(**kw)), (cache, table, q)


def probe_attention_transients(
    *,
    device: torch.device | str,
    dtype: torch.dtype,
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int,
    page_size: int,
    k_bits: int,
    v_bits: int,
    max_num_seqs: int,
    max_num_batched_tokens: int,
    max_model_len: int,
    hidden_size: int,
    mtp_rows: int = 1,
    oscar: bool = False,
    vq_k: bool = False,
    vq_v: bool = False,
) -> AttentionProbe:
    "Measure worst-case decode and prefill allocation peaks on a throwaway cache."
    device = torch.device(device)
    # A buffer held only by a reference cycle goes whenever the collector next runs. Inside a measured
    # launch that would be taken off the launch's own bytes, and the memory plan would come out short.
    gc.collect()
    entry = torch.cuda.memory_allocated(device)
    batch, splits = decode_partials_worst_cell(max_num_seqs)
    chunk = max(1, min(int(max_num_batched_tokens), int(max_model_len)))
    common = dict(
        device=device,
        dtype=dtype,
        num_q_heads=int(num_q_heads),
        num_kv_heads=int(num_kv_heads),
        head_dim=int(head_dim),
        page_size=int(page_size),
        k_bits=int(k_bits),
        v_bits=int(v_bits),
        # The layer's codec family (scalar or vq2 per side) keys the kernel
        # variant; a probe on another family builds a kernel serving never
        # launches, which a TKV_NO_JIT=1 boot refuses as not baked.
        vq_k=bool(vq_k),
        vq_v=bool(vq_v),
    )
    decode, decode_keep = _decode_launch(
        **common, batch=batch * max(1, int(mtp_rows)), splits=splits, oscar=bool(oscar)
    )
    prefill, prefill_keep = _prefill_launch(**common, chunk=chunk, context=int(max_model_len))
    resident = [
        torch.empty(chunk, int(hidden_size), dtype=dtype, device=device) for _ in range(2)
    ] + [
        torch.empty(chunk, int(num_kv_heads), int(head_dim), dtype=dtype, device=device)
        for _ in range(2)
    ]
    # The engine's window reads the allocator's peak counter, and measuring a
    # launch resets it: keep what it had reached and put it back afterwards.
    engine_peak = int(torch.cuda.max_memory_allocated(device))
    decode()
    prefill()
    gc.collect()  # the first launches build and load kernels
    decode_bytes, decode_peak = _launch_peak(device, decode)
    prefill_bytes, prefill_peak = _launch_peak(device, prefill)
    del resident, decode_keep, prefill_keep
    _raise_peak(device, max(engine_peak, decode_peak, prefill_peak))
    return AttentionProbe(
        decode_cell=(batch, splits),
        decode_launch_bytes=decode_bytes,
        prefill_launch_bytes=prefill_bytes,
        peak_bytes=max(decode_peak, prefill_peak) - int(entry),
    )


def _raise_peak(device: torch.device, peak_bytes: int) -> None:
    """Make the allocator's peak counter read at least ``peak_bytes`` without
    holding the memory, by allocating and freeing one block of the difference."""
    headroom = int(peak_bytes) - int(torch.cuda.memory_allocated(device))
    if headroom > 0:
        torch.empty(headroom, dtype=torch.uint8, device=device)


__all__ = ["AttentionProbe", "probe_attention_transients"]
