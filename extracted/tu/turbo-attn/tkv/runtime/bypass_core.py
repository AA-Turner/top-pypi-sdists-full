# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Provides the bf16 bypass attention core adapter."

from __future__ import annotations

from typing import Any

from tkv.rel_bias import RelBias
from tkv.runtime.core_features import slopes_tensor


class Bf16BypassCore:
    "Adapts bf16 bypass attention to the TKVCore interface."

    def __init__(self, bypass: Any, *, page_size: int, mtp_block_m: int = 1) -> None:
        self._bypass = bypass
        self._page_size = int(page_size)
        self._mtp_block_m = int(mtp_block_m or 1)
        self._o_proj_folded = False

    def emit_rotated_for(self, attn_metadata: Any, num_tokens: int | None = None) -> bool:
        "Whether this core emits rotated keys; always returns False."
        return False

    def compress_store(
        self, cache_k, cache_v, kv_buf, loc, *, emit_rotated: bool = False, ring_dst=None
    ) -> None:
        # ``emit_rotated`` and ``ring_dst`` accepted for TKVCore signature
        # parity; the bf16 scatter has nothing to rotate and no ring is ever
        # attached to it, so neither is ever asked for.
        n = int(cache_k.shape[0])
        self._bypass.scatter_kv(kv_buf, cache_k, cache_v, loc, num_tokens=n)

    def attend_step(
        self,
        *,
        query,
        key,
        value,
        kv_cache,
        attn_metadata,
        output,
        num_actual_tokens,
        ancestor_mask=None,
        attn_sink=None,
        rel_bias: RelBias | None = None,
    ) -> None:
        """Scatter-free attend; ``attn_sink`` (``[H]`` or per-token ``[T, H]``) and ``rel_bias``
        are this call's score inputs (see :meth:`BypassBf16Attend.attend`)."""
        meta = attn_metadata
        n = int(num_actual_tokens)
        seq_lens = meta.seq_lens
        b = int(seq_lens.shape[0])
        page_size = int(kv_cache.shape[1])
        # A host int from the engine; without one the table width bounds it
        # (it sizes splits only, the kernel reads each row's length).
        max_seq_len = (
            int(getattr(meta, "max_seq_len", 0)) or int(meta.block_table.shape[1]) * page_size
        )
        # Fill the paged-KV CSR (_tq_indptr/_tq_indices/_tq_lpl) the split-K
        # decode kernel reads — the codec path does this in its
        # decode_attend wrapper; the bypass path dispatches directly so it must fill
        # it too (else decode attends over an empty cache → garbage). Prefill
        # (n != b) uses the block_table and ignores the CSR. Stamped once/step.
        if n == b:
            from tkv.kernels.page_metadata import compute_page_metadata_cuda
            from tkv.runtime.page_metadata import run_page_metadata_once

            run_page_metadata_once(compute_page_metadata_cuda, meta, b, page_size)
        # Mirror the vLLM bypass caller: one-query-per-row (n == b) is
        # decode; otherwise the Turbo prefill varlen path (prefill /
        # chunked / MTP verify). A tree verify is the one multi-token batch
        # that is not a prefill: its ancestor mask names block-local nodes, so
        # the attend must see it as a verify block of ``mtp_block_m`` rows and
        # refuses it anywhere else.
        self._bypass.attend(
            query,
            kv_cache,
            key,
            value,
            output,
            slot_mapping=meta.slot_mapping,
            is_prefill=(n != b) and ancestor_mask is None,
            num_tokens=n,
            batch_size=b,
            page_size=page_size,
            max_seq_len=max_seq_len,
            seq_lens=seq_lens,
            block_table=meta.block_table,
            cu_seqlens_q=meta.query_start_loc,
            indptr=meta._tq_indptr,
            indices=meta._tq_indices,
            last_page_len=meta._tq_lpl,
            causal=True,
            mtp_block_m=self._mtp_block_m,
            skip_kv_write=True,
            ancestor_mask=ancestor_mask,
            attn_sink=attn_sink,
            rel_bias=rel_bias,
        )


def build_bf16_bypass_core(
    *,
    num_heads: int,
    num_kv_heads: int,
    head_dim: int,
    scale: float,
    page_size: int,
    sliding_window: int = 0,
    mtp_block_m: int = 1,
    softcap: float = 0.0,
    alibi_slopes: Any = None,
    attn_sink: Any = None,
) -> Bf16BypassCore:
    """One layer's :class:`Bf16BypassCore` over the engine-declared bf16 slot."""
    from tkv.runtime.bypass_bf16 import BypassBf16Attend

    bypass = BypassBf16Attend(
        num_heads=num_heads,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        scale=scale,
        sliding_window=max(int(sliding_window or 0), 0),
        softcap=softcap,
        alibi_slopes=slopes_tensor(alibi_slopes),
        attn_sink=attn_sink,
    )
    return Bf16BypassCore(bypass, page_size=page_size, mtp_block_m=mtp_block_m)
