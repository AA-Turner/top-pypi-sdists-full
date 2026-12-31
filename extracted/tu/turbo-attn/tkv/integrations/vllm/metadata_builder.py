# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Builds vLLM attention metadata with TKV page buffers."

from __future__ import annotations

from tkv.core import padded_dim
from tkv.integrations.vllm._spec_verify import spec_verify_width
from tkv.integrations.vllm._vllm_compat import (
    AttentionCGSupport,
    FlashAttentionMetadataBuilder,
    get_logger,
)
from tkv.runtime.cg_state import publish_tq_buffers_on_metadata
from tkv.runtime.verify_pad import RAGGED_VERIFY_ATTR, compute_ragged_verify

logger = get_logger(__name__)

__all__ = ["TkvMetadataBuilder"]


def host_seq_lens(common_attn_metadata):
    "Return host-side sequence lengths when available."
    bound = getattr(common_attn_metadata, "seq_lens_cpu_upper_bound", None)
    if bound is not None:
        return bound
    cached = getattr(common_attn_metadata, "_seq_lens_cpu", None)
    if cached is not None:
        return cached
    if isinstance(getattr(type(common_attn_metadata), "seq_lens_cpu", None), property):
        return None
    return getattr(common_attn_metadata, "seq_lens_cpu", None)


def stamp_host_lengths(metadata, common_attn_metadata, verify_block_m: int) -> None:
    "Stamp host-side query and sequence lengths and gates onto metadata."
    from tkv.runtime.host_mirror import check_mirror
    from tkv.runtime.page_metadata import (
        compute_bypass_safe,
        compute_min_query_len,
        compute_query_lens,
        compute_seq_lens,
    )

    n = common_attn_metadata.num_reqs
    check_mirror(
        common_attn_metadata.query_start_loc_cpu[: n + 1],
        common_attn_metadata.query_start_loc,
        "query_start_loc",
    )
    metadata._tq_min_query_len = compute_min_query_len(common_attn_metadata.query_start_loc_cpu, n)
    metadata._tq_query_lens = compute_query_lens(common_attn_metadata.query_start_loc_cpu, n)
    seq_lens_host = host_seq_lens(common_attn_metadata)
    if seq_lens_host is None:
        # No host lengths: the bypass (every row first-chunk) cannot be
        # decided without a device read, so it declines; so does the
        # ragged verify, which needs each row's context, and the mixed-step
        # cut, which needs each chunk's prefix.
        metadata._tq_bypass_safe = False
        metadata._tq_seq_lens = None
        setattr(metadata, RAGGED_VERIFY_ATTR, False)
        return
    metadata._tq_seq_lens = compute_seq_lens(seq_lens_host, n)
    check_mirror(seq_lens_host[:n], common_attn_metadata.seq_lens, "seq_lens", upper_bound=True)
    metadata._tq_bypass_safe = compute_bypass_safe(
        query_start_loc_cpu=common_attn_metadata.query_start_loc_cpu,
        seq_lens_cpu=seq_lens_host,
        num_reqs=n,
    )
    setattr(
        metadata,
        RAGGED_VERIFY_ATTR,
        compute_ragged_verify(
            common_attn_metadata.query_start_loc_cpu, seq_lens_host, n, verify_block_m
        ),
    )


class TkvMetadataBuilder(FlashAttentionMetadataBuilder):
    """vLLM ``AttentionMetadataBuilder`` for the TKV backend."""

    def __init__(self, kv_cache_spec, layer_names, vllm_config, device):
        super().__init__(kv_cache_spec, layer_names, vllm_config, device)
        # The speculative verify width the attention impls route on
        # (``TkvAttentionImpl``), so a step's ragged-verify mark is decided
        # against the width the kernels were configured for.
        self._verify_block_m = spec_verify_width(vllm_config)

    @classmethod
    def get_cudagraph_support(cls, vllm_config, kv_cache_spec):
        "Report the backend's supported CUDAGraph capture level."
        # The verify ``(B, K+1)`` shape routes to the split-K decode
        # kernel (or the Turbo prefill high-K overflow), both of which read
        # only persistent TQBufferPool tensors with no per-call allocation
        # — safe for FULL/UNIFORM_BATCH capture.
        return AttentionCGSupport.UNIFORM_BATCH

    def _compute_pool_caps(self):
        "Compute scheduler-based capacity limits for the buffer pool."
        sc = getattr(self, "scheduler_config", None)
        mc = getattr(self, "model_config", None)
        cc = getattr(self, "cache_config", None)
        if sc is None or mc is None or cc is None:
            return None
        max_num_seqs = int(getattr(sc, "max_num_seqs", 0) or 0)
        max_num_tokens = int(getattr(sc, "max_num_batched_tokens", 0) or 0)
        max_model_len = int(getattr(mc, "max_model_len", 0) or 0)
        block_size = int(getattr(cc, "block_size", 0) or 0)
        if max_num_seqs <= 0 or max_num_tokens <= 0 or max_model_len <= 0 or block_size <= 0:
            return None
        max_blk = (max_model_len + block_size - 1) // block_size
        return max_num_seqs, max_blk, max_num_tokens

    def _ensure_tq_buffers(self, num_seqs, max_blk, num_tokens, dev):
        "Ensure persistent TKV buffers and expose them on the builder."
        if not hasattr(self, "_tq_pool"):
            from tkv.runtime.page_metadata import TQBufferPool

            head_size = self.headdim
            d_pad = padded_dim(head_size)
            caps = self._compute_pool_caps()
            pool_kwargs = dict(
                block_size=self.block_size,
                num_q_heads=self.num_heads_q,
                head_size=head_size,
                d_pad=d_pad,
                device=dev,
            )
            if caps is not None:
                cap_seqs, cap_blk, cap_tokens = caps
                # Defensive max(cap, request) so a builder that somehow
                # gets called with a larger batch than the scheduler
                # config advertised still gets a buffer that fits — the
                # alternative is an immediate ``ensure`` raise on the
                # very first forward, which would be worse than logging.
                cap_seqs = max(cap_seqs, int(num_seqs))
                cap_blk = max(cap_blk, int(max_blk))
                cap_tokens = max(cap_tokens, int(num_tokens))
                pool_kwargs.update(
                    max_num_seqs=cap_seqs,
                    max_blk=cap_blk,
                    max_num_tokens=cap_tokens,
                    # Pre-size the Turbo prefill scratch identically — same
                    # CG pointer-stability requirement, same caps.
                    max_prefill_num_seqs=cap_seqs,
                    max_prefill_max_pages=cap_blk,
                )
                logger.info(
                    "TKV: pre-sizing TQBufferPool to "
                    "max_num_seqs=%d max_blk=%d max_num_tokens=%d "
                    "(scheduler worst-case; eliminates CG IMA from "
                    "post-capture realloc)",
                    cap_seqs,
                    cap_blk,
                    cap_tokens,
                )
            else:
                logger.warning(
                    "TKV: scheduler_config / model_config / cache_config "
                    "incomplete — falling back to lazy-boot TQBufferPool. "
                    "First-batch ensure will allocate; later over-cap "
                    "requests will raise rather than realloc. If you see "
                    "this on a real serve run, file a bug."
                )
            self._tq_pool = TQBufferPool(**pool_kwargs)
        self._tq_pool.ensure(num_seqs, max_blk, num_tokens)
        p = self._tq_pool
        # Re-export pool tensors under the ``_tq_p_*`` names. Re-
        # binding after each ensure() keeps callers that captured the
        # reference earlier pointing at the current (possibly grown)
        # tensor. These references are what CUDAGraph FULL captures —
        # the pool guarantees pointer identity across non-growing calls.
        self._tq_p_indptr = p.indptr
        self._tq_p_indices = p.indices
        self._tq_p_lpl = p.lpl
        self._tq_p_safe_slots = p.safe_slots
        self._tq_p_bs_scalar = p.bs_scalar
        self._tq_p_nb = p.nb
        self._tq_p_col_range = p.col_range
        self._tq_p_lpl_rem = p.lpl_rem
        # Capacity attributes read by other call sites for grow-detection.
        self._tq_buf_seqs, self._tq_buf_maxblk, self._tq_buf_tokens = p.capacity
        self._tq_bufs_ready = True

    def build(self, common_prefix_len, common_attn_metadata, **kwargs):
        "Build attention metadata and populate TKV page metadata."
        metadata = super().build(common_prefix_len, common_attn_metadata, **kwargs)

        # Prefill-bypass safety flag. Computed host-side from
        # CPU-resident metadata (no GPU sync, no CUDAGraph incompatibility).
        # The flag is True iff every seq in the batch is first-chunk prefill
        # (q_len_i == seq_len_i). Necessary+sufficient for the bypass path
        # (which uses cu_seqlens_k = query_start_loc) to correctly attend
        # over the full sequence range for every seq.
        #
        # Why the forward-side check is insufficient:
        # - max_query_len == max_seq_len misses chunked-prefill continuation
        #   and mixed prefill+decode batches.
        # - sum(seq_lens) == num_actual_tokens is correct but forces a
        #   GPU→CPU sync via .item() — breaks CG capture.
        # Injecting here works for ANY model whose metadata builder derives
        # from FlashAttentionMetadataBuilder (i.e., everything in V1).
        from tkv.runtime.page_metadata import decorate_metadata_for_tkv

        stamp_host_lengths(metadata, common_attn_metadata, self._verify_block_m)
        # vLLM schedules no position past it, while its block table has a page or more to spare.
        metadata._tq_replay_max_keys = int(self.model_config.max_model_len)
        seq_lens = metadata.seq_lens
        block_table = metadata.block_table
        assert seq_lens is not None and block_table is not None, (
            "TkvMetadataBuilder.build: super().build returned metadata "
            "without seq_lens / block_table; cannot satisfy the Arbi "
            "prefill _tq_cu_seqlens_k_i32 contract."
        )
        engine_is_cuda_standalone = True
        num_seqs = int(seq_lens.shape[0])
        max_blk = int(block_table.shape[1])
        num_tokens = common_attn_metadata.num_actual_tokens
        dev = seq_lens.device
        # Ensure the underlying TQBufferPool exists (also re-binds the
        # ``_tq_p_*`` aliases used by the forward / autotune paths).
        self._ensure_tq_buffers(num_seqs, max_blk, num_tokens, dev)
        decorate_metadata_for_tkv(
            metadata,
            pool=self._tq_pool,
            seq_lens=seq_lens,
            block_table=block_table,
            num_seqs=num_seqs,
            num_actual_tokens=num_tokens,
            max_blk=max_blk,
            engine_is_cuda_standalone=engine_is_cuda_standalone,
        )
        return metadata

    def _ensure_tq_prefill_buffers(self, num_seqs, max_pages, dev):
        "Ensure Turbo prefill buffers are allocated with sufficient capacity."
        if not hasattr(self, "_tq_pool"):
            # build() invokes _ensure_tq_buffers (CG path) before this.
            # On the non-CG/eager path it doesn't, so build the pool now.
            from tkv.runtime.page_metadata import TQBufferPool

            head_size = self.headdim
            d_pad = padded_dim(head_size)
            caps = self._compute_pool_caps()
            pool_kwargs = dict(
                block_size=self.block_size,
                num_q_heads=self.num_heads_q,
                head_size=head_size,
                d_pad=d_pad,
                device=dev,
            )
            if caps is not None:
                cap_seqs, cap_blk, cap_tokens = caps
                cap_seqs = max(cap_seqs, int(num_seqs))
                cap_blk = max(cap_blk, int(max_pages))
                pool_kwargs.update(
                    max_num_seqs=cap_seqs,
                    max_blk=cap_blk,
                    max_num_tokens=cap_tokens,
                    max_prefill_num_seqs=cap_seqs,
                    max_prefill_max_pages=cap_blk,
                )
            self._tq_pool = TQBufferPool(**pool_kwargs)
        self._tq_pool.ensure_prefill(num_seqs, max_pages)
        self._tq_p_prefill_cu_seqlens_k_i32 = self._tq_pool.prefill_cu_seqlens_k_i32
        self._tq_p_prefill_block_table_i32 = self._tq_pool.prefill_block_table_i32

    def _update_tq_metadata(self, metadata):
        """Recompute TKV page metadata into persistent buffers.

        Called from both build() and update_block_table().
        """
        seq_lens = metadata.seq_lens
        block_table = metadata.block_table
        num_seqs = seq_lens.shape[0]
        num_tokens = metadata.num_actual_tokens
        dev = seq_lens.device
        max_blk = block_table.shape[1]

        self._ensure_tq_buffers(num_seqs, max_blk, num_tokens, dev)

        # Only update safe_slots (needed for _compress_and_store).
        # indptr/indices/lpl are computed by the CUDA kernel in
        # decode_attend on each decode step, so computing them here
        # would just add per-step boolean indexing + cumsum + arange to
        # every chunked prefill step for no benefit.
        self._tq_p_safe_slots[:num_tokens].copy_(metadata.slot_mapping[:num_tokens].clamp(min=0))

        # Attach FULL persistent buffers — forward() writes into these.
        # Same data_ptrs as the previous build/replay (TQBufferPool's
        # pre-sized invariant), so any captured graph stays valid.
        publish_tq_buffers_on_metadata(metadata, self._tq_pool)

    def update_block_table(self, metadata, blk_table, slot_mapping):
        """Update block_table + recompute TKV metadata for FULL graph replay."""
        import copy

        new_metadata = copy.copy(metadata)
        new_metadata.block_table = blk_table
        new_metadata.slot_mapping = slot_mapping
        self._update_tq_metadata(new_metadata)
        return new_metadata
