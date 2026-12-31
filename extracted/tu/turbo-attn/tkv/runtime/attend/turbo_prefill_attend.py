# SPDX-License-Identifier: Apache-2.0
"CuTeDSL prefill attention over paged, packed K/V caches."

from __future__ import annotations

import logging

import torch

from tkv.config import tkv_flags
from tkv.runtime.codec_tables import restage_codec_tables
from tkv.runtime.core_features import score_mod_kwargs
from tkv.runtime.verify_pad import is_ragged_verify, is_uniform_verify

logger = logging.getLogger(__name__)

# One log line per process, not per attention instance. ``_ensure_init`` runs
# once for each of the model's ~N attention layers (+ MTP), so without this the
# identical "import OK" line printed ~18× at boot. The flag is only ever
# touched inside ``_ensure_init`` (already guarded by ``self._init_done``), so
# it never runs on the per-token serving path.
_IMPORT_OK_LOGGED = False


def padded_head_overhead(head_size: int, d_pad: int) -> float:
    """Extra KV bytes the codec spends per position on ``head_size``: it
    stores ``d_pad`` (``tkv.core.padded_dim``) elements per head."""
    return d_pad / head_size - 1.0


def _predec_min_query_len(metadata) -> int | None:
    """A planning hint alone says nothing about whether the recent ring can be omitted."""
    minimum = getattr(metadata, "_tq_predec_min_query_len", None)
    return minimum if minimum is not None else getattr(metadata, "_tq_min_query_len", None)


class TurboPrefillAttend:
    "Wrapper for the Turbo CuTeDSL prefill attention kernel."

    name = "turbo_prefill"
    #: Takes a mixed step's ``decode_rows`` (``TKVCore.attend_step``).
    routes_decode_rows = True

    def __init__(self, impl) -> None:
        """Bind to the engine-specific impl; ``_core`` is filled by ``TKVCore``."""
        self._impl = impl
        self._core = None  # set by TKVCore.__init__
        self._fn = None
        self._k_cent = None
        self._v_cent = None
        self._vq_mode = False
        self._vq_mode_k = False
        self._vq_mode_v = False
        self._init_done = False
        # What _k_cent / _v_cent are staged against — see _ensure_codec_tables.
        self._codec_stamp = None

    def _ensure_init(self, device) -> None:
        """Lazy-import the Turbo prefill kernel and migrate centroids onto ``device``."""
        if self._init_done:
            return
        self._init_done = True
        try:
            from tkv.runtime.attend.turbo_prefill_paged_loader import (
                turbo_prefill_from_paged_cache_varlen,
            )

            self._fn = turbo_prefill_from_paged_cache_varlen
            global _IMPORT_OK_LOGGED
            if not _IMPORT_OK_LOGGED:
                _IMPORT_OK_LOGGED = True
                logger.debug("tkv CuTeDSL prefill (prefill): import OK (varlen)")
        except ImportError as e:
            self._fn = None
            logger.error("tkv CuTeDSL prefill (prefill): import failed: %s", e)
        try:
            ops = self._core._ops
            # Per-side VQ: each side independently reads the flat (256*2,) fp32
            # group-2 VQ codebook (same buffer the compress side wrote via
            # cuda_compress_store) or the (2**bw,) scalar Lloyd table. The
            # VQ-aware tkv_fill / hybrid_fill paths get a per-side ``vq_mode``
            # constexpr (see the load_K/load_V hooks). See
            # tkv.runtime.attend.decode_attend for the decode-side analog.
            self._vq_mode_k = bool(getattr(ops, "vq_mode_k", False))
            self._vq_mode_v = bool(getattr(ops, "vq_mode_v", False))
            self._vq_mode = self._vq_mode_k or self._vq_mode_v
            self._ensure_codec_tables(device)
        except Exception as e:
            self._fn = None
            logger.error("tkv CuTeDSL prefill (prefill): centroid init failed: %s", e)

    def _ensure_codec_tables(self, device) -> None:
        "Stage codec tables on the target device."
        got = restage_codec_tables(
            self._core._ops,
            device,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            stamp=self._codec_stamp,
        )
        if got is not None:
            self._codec_stamp, self._k_cent, self._v_cent = got

    def __call__(
        self,
        q_rot,
        kv_cache,
        attn_metadata,
        out_3d,
        num_actual_tokens,
        *,
        bypass_first_chunk: bool = False,
        raw_query=None,
        raw_key=None,
        raw_value=None,
        fresh_key: torch.Tensor | None = None,
        fresh_value: torch.Tensor | None = None,
        fresh_cached_len: torch.Tensor | None = None,
        fresh_off: torch.Tensor | None = None,
        ancestor_mask: torch.Tensor | None = None,
        decode_rows=None,
        block_sparse=None,
    ) -> bool:
        "Run paged-cache prefill attention or first-chunk bypass attention."
        core = self._core
        impl = self._impl

        if ancestor_mask is not None and bypass_first_chunk:
            raise ValueError(
                "ancestor_mask (tree verify) reached the first-chunk bypass fold, "
                "which attends a fresh prefill chunk and has no verify block for "
                "block-local node ids to name. Only the paged verify launch below "
                "carries the mask."
            )
        if bypass_first_chunk:
            return self._bypass_inline(
                raw_query=raw_query,
                raw_key=raw_key,
                raw_value=raw_value,
                attn_metadata=attn_metadata,
                out_3d=out_3d,
                num_actual_tokens=num_actual_tokens,
            )

        # Gate: TKV codec range [2, 8]. Byte-aligned widths (2/4/8)
        # take dedicated fast paths in tkv_fill; bitstream widths
        # (3/5/6/7) take the group-wise pre-shift + per-element
        # constexpr-extract path. Both compile-specialise per (k_bw,
        # v_bw) cache key.
        if not (2 <= core._k_bw <= 8) or not (2 <= core._v_bw <= 8):
            logger.debug(
                "the Turbo prefill kernel skip: bw=%d/%d (TKV codec range is [2, 8])",
                core._k_bw,
                core._v_bw,
            )
            return False
        # Attention sinks (gpt-oss, StreamingLLM): the Turbo prefill kernel supports the
        # sink-term injection via the vendored Softmax.finalize
        # ``sink_val=`` parameter, threaded through ``learnable_sink``
        # below. One-shot info log so ops can confirm the sink path
        # is hit on a sinked model.
        _attn_sink = getattr(impl, "_attn_sink", None)
        if _attn_sink is not None:
            cls = TurboPrefillAttend
            if not getattr(cls, "_sink_accepted_logged", False):
                cls._sink_accepted_logged = True
                logger.info(
                    "the Turbo prefill kernel: attention-sinks enabled "
                    "(num_heads=%d dtype=%s); routing sinks through "
                    "Softmax.finalize(sink_val=...).",
                    int(_attn_sink.shape[0]),
                    _attn_sink.dtype,
                )

        self._ensure_init(q_rot.device)
        if self._fn is None:
            raise RuntimeError(
                "the Turbo prefill kernel function is None (init failed earlier). "
                "Check the earlier 'the Turbo prefill kernel: import failed' / "
                "'centroid init failed' log for the root cause."
            )
        self._ensure_codec_tables(q_rot.device)

        # NO try/except here — varlen failures (OOB, shape mismatch, JIT
        # error) MUST propagate to the strict dispatcher. A silent
        # latch-off masks CUDA illegal-memory-accesses as a fallback
        # regression. Fail loud.
        seq_lens = attn_metadata.seq_lens
        block_table = attn_metadata.block_table

        # query_start_loc MUST be provided by the engine. A host→device
        # alloc here would break CUDAGraph capture; engines always set
        # the field on real attn_metadata.
        q_start_loc = attn_metadata.query_start_loc
        assert q_start_loc is not None, (
            "attn_metadata.query_start_loc is None; required for the Turbo prefill kernel"
        )

        # Sliding-window layers (e.g. Gemma4) need local attention.
        wsl = wsr = None
        if core._sliding_window is not None:
            wsl = int(core._sliding_window) - 1
            wsr = 0

        # Precompute the per-(kv_cache) reinterpret views once and reuse.
        views = self._core.cache_views(kv_cache)

        # CUDAGraph-safe persistent cu_seqlens_k_i32 + block_table_i32
        # buffers. The per-step metadata builder (vLLM
        # ``TkvMetadataBuilder.build`` / SGLang
        # ``init_forward_metadata``) hoists the cumsum + int32 cast and
        # attaches the result here as ``_tq_cu_seqlens_k_i32`` /
        # ``_tq_block_table_i32`` — collapsing 2N redundant launches
        # per forward step (N layers, identical inputs) into 2 total.
        #
        # Hard contract: these attributes MUST be present on
        # ``attn_metadata``. The typed mirror lives on
        # :class:`tkv.runtime.attention.TQRunState` (the Turbo prefill kernel path's fields).
        try:
            cu_seqlens_k_i32 = attn_metadata._tq_cu_seqlens_k_i32
            block_table_i32 = attn_metadata._tq_block_table_i32
        except AttributeError as e:
            raise RuntimeError(
                "TurboPrefillAttend: attn_metadata is missing "
                "_tq_cu_seqlens_k_i32 / _tq_block_table_i32. The "
                "per-step metadata builder (TkvMetadataBuilder.build for "
                "vLLM, init_forward_metadata for SGLang) is responsible "
                "for attaching these. See runtime/attention.py "
                "TQRunState contract."
            ) from e
        # Observability counter across forward steps. CG-safe
        # (pure Python). Print is env-gated via TKV_LOG_HOIST=1; the
        # counter is queryable as TurboPrefillAttend.dispatch_hits.
        cls = TurboPrefillAttend
        cls.dispatch_hits += 1
        if tkv_flags().log_hoist and (
            cls.dispatch_hits in (1, 32, 100, 1000) or cls.dispatch_hits % 10000 == 0
        ):
            print(
                f"[tkv prefill-hoist] dispatch_hits={cls.dispatch_hits} "
                f"layer={getattr(self._impl, '_layer_name', '?')}",
                flush=True,
            )

        # ONE kernel launch for the whole batch. The varlen wrapper
        # builds the flat kv_slot_mapping vectorized from
        # (seq_lens, block_table) and dispatches a single Turbo prefill kernel call.
        # Pre-built reinterpret views + pre-cast per-step tensors
        # short-circuit the wrapper's own view construction.
        q_all = q_rot[:num_actual_tokens]
        # Both codec routes write straight into the engine's rows when they are
        # one contiguous run of q's dtype; a result elsewhere is copied below.
        out_rows = out_3d[:num_actual_tokens]
        if core._head_size != core._d_pad:
            # The kernel writes the rotated-basis output at d_pad lanes; the
            # caller's un-rotation reads it from this buffer and writes the
            # head_size result into ``out_3d``.
            out_rows = core.out_pad(
                num_actual_tokens, core._num_heads, core._d_pad, q_rot.dtype, q_rot.device
            )
        splits = self._verify_num_splits(
            attn_metadata,
            num_actual_tokens,
            int(seq_lens.shape[0]),
            q_all.device,
            learnable_sink=_attn_sink,
            fresh_key=fresh_key,
        )
        replay_keys = None
        if torch.cuda.is_current_stream_capturing() and (
            splits > 1
            or self._is_verify_launch(
                attn_metadata, num_actual_tokens, int(seq_lens.shape[0]), fresh_key
            )
        ):
            # An engine that states no limit gets the block table's width: right for every
            # replay, but a walk that long may not fit the pre-decode scratch.
            replay_keys = getattr(attn_metadata, "_tq_replay_max_keys", None) or 1 << 30
        out_buf = self._fn(
            q_all,
            kv_cache,
            seq_lens=seq_lens,
            block_table=block_table,
            cu_seqlens_q=q_start_loc,
            num_kv_heads=core._num_kv_heads,
            head_dim=core._d_pad,
            k_packed_dim=core.layout_offsets[4],
            v_packed_dim=core.layout_offsets[5],
            k_centroids=self._k_cent,
            v_centroids=self._v_cent,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            causal=True,
            # q_rot carries the model's softmax scale (1/sqrt(logical head_dim),
            # folded into the rotation), so the padded lanes need no rescale.
            softmax_scale=1.0,
            window_size_left=wsl,
            window_size_right=wsr,
            prefill_offsets=self._core.prefill_offsets,
            k_packed_paged=views.prefill_k_packed_i32,
            v_packed_paged=views.prefill_v_packed_i32,
            k_norms_paged=views.prefill_k_norms_bf16,
            v_norms_paged=views.prefill_v_norms_bf16,
            cu_seqlens_k_i32=cu_seqlens_k_i32,
            block_table_i32=block_table_i32,
            s_kv_py=getattr(attn_metadata, "max_seq_len", None),
            min_q_py=_predec_min_query_len(attn_metadata),
            q_lens_py=getattr(attn_metadata, "_tq_query_lens", None),
            kv_lens_py=getattr(attn_metadata, "_tq_seq_lens", None),
            decode_rows=decode_rows,
            # tkv sinks: backend stored fp32 [num_heads_local] or None
            learnable_sink=_attn_sink,
            **score_mod_kwargs(core, impl, q_all.device),
            # Split-KV: >1 here only for an MTP-verify chunk under
            # TKV_MTP_PREFILL_SPLIT. A prefill launch passed 1 may still be
            # split by the int8 route when its grid under-fills the device
            # (turbo_attn_int8.prefill_num_splits, TKV_PREFILL_INT8_SPLIT).
            num_splits=splits,
            replay_keys=replay_keys,
            # Fresh-diagonal hybrid: all-None on the unified path.
            fresh_key=fresh_key,
            fresh_value=fresh_value,
            fresh_cached_len=fresh_cached_len,
            fresh_off=fresh_off,
            # Ancestors-only tree mask over the trailing verify block.
            # None on every chain shape, which keeps those launches on
            # the kernel's ``has_ancestor_mask=False`` constexpr variant.
            ancestor_mask=ancestor_mask,
            ring=None
            if block_sparse is not None
            else self._launch_ring(attn_metadata, num_actual_tokens, seq_lens, fresh_key),
            block_sparse=block_sparse,
            out=out_rows if out_rows.is_contiguous() and out_rows.dtype == q_all.dtype else None,
        )
        if out_buf.data_ptr() != out_rows.data_ptr() or out_buf.shape != out_rows.shape:
            out_rows.copy_(out_buf)
        return True

    def _launch_ring(self, attn_metadata, num_actual_tokens, seq_lens, fresh_key):
        "Return the recent ring used by this launch, if any."
        core = self._core
        ring = core._ring
        if ring is None:
            return None
        if self._is_verify_launch(
            attn_metadata, num_actual_tokens, int(seq_lens.shape[0]), fresh_key
        ):
            return ring
        shortest = getattr(attn_metadata, "_tq_min_query_len", None)
        return ring if shortest is None or shortest < int(ring.ring.w) else None

    def _is_verify_launch(self, attn_metadata, num_actual_tokens, num_seqs, fresh_key) -> bool:
        "Whether this launch has speculative verification shape."
        core = self._core
        if core is None or not getattr(core, "_mtp_enabled", False) or fresh_key is not None:
            return False
        block_m = int(getattr(core, "_mtp_block_m", 1) or 1)
        return is_uniform_verify(attn_metadata, num_actual_tokens, num_seqs, block_m)

    def _verify_num_splits(
        self,
        attn_metadata,
        num_actual_tokens,
        num_seqs,
        device,
        *,
        learnable_sink=None,
        fresh_key=None,
    ) -> int:
        "Choose KV split count for this launch."
        core = self._core
        if core is None or not getattr(core, "_mtp_enabled", False):
            return 1
        if fresh_key is not None:
            return 1
        block_m = int(getattr(core, "_mtp_block_m", 1) or 1)
        ragged = not is_uniform_verify(attn_metadata, num_actual_tokens, num_seqs, block_m)
        if ragged:
            if not is_ragged_verify(attn_metadata):
                return 1
            from tkv.kernels.verify_shape import declared_verify_shape

            declared = declared_verify_shape(block_m)
            if declared is None:
                return 1
            num_seqs = declared.num_seqs
        from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M
        from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits
        from tkv.runtime.attend.verify_split_table import VerifyShape

        # Deliberately shape-only (no seq_len): the split count is a
        # kernel constexpr and a grid dimension, so under CUDAGraph it
        # must be identical at capture and at every replay.
        sliding_window = int(getattr(core, "_sliding_window", 0) or 0)
        splits = mtp_verify_num_splits(
            num_seqs=num_seqs,
            block_m=block_m,
            gqa_ratio=max(1, core._num_heads // max(1, core._num_kv_heads)),
            num_kv_heads=core._num_kv_heads,
            tile_m=PREFILL_VERIFY_TILE_M,
            device=device,
            head_dim=int(core._d_pad),
            sliding_window=sliding_window,
            shape=VerifyShape.for_codec(
                num_kv_heads=core._num_kv_heads,
                num_q_heads=core._num_heads,
                head_dim=int(core._d_pad),
                block_m=block_m,
                k_bw=int(core._k_bw),
                v_bw=int(core._v_bw),
                vq_k=self._vq_mode_k,
                vq_v=self._vq_mode_v,
                sliding_window=sliding_window,
                tile_m=PREFILL_VERIFY_TILE_M,
                device=device,
                ring=core._ring,
            ),
        )
        if ragged and splits > 1:
            from tkv.kernels.cuda.prefill.split_scratch import prefill_split_bound

            # The choice uses the verifying sequences. Its partials include
            # every live token, including the ordinary decode rows.
            bound = prefill_split_bound(
                num_tokens=num_actual_tokens,
                num_heads=core._num_heads,
                head_dim=core._d_pad,
                device=device,
            )
            if bound and splits > bound:
                return bound
        return splits

    # ── Inline bypass path ────────────────────────────────────────────
    #
    # Class-level counters for observability of the inline bypass
    # routing. Scripts grep ``[tkv prefill-bypass]`` logs.
    hits: int = 0
    misses: int = 0

    # ── cu_seqlens dispatch counter ─────────────────────────────────
    #
    # Counts the Turbo prefill kernel dispatches that consumed the builder-hoisted
    # ``_tq_cu_seqlens_k_i32`` / ``_tq_block_table_i32`` attributes.
    # CUDAGraph-safe: pure Python int + tuple membership test, no
    # device sync, no tensor ops.
    dispatch_hits: int = 0

    def _bypass_inline(
        self, raw_query, raw_key, raw_value, attn_metadata, out_3d, num_actual_tokens
    ) -> bool:
        "Run first-chunk attention on fresh bf16 K/V."
        from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import (
            SUPPORTED_HEAD_DIMS,
            bf16_paged_prefill,
        )

        impl = self._impl
        core = self._core
        cls = TurboPrefillAttend
        cls.hits += 1
        if cls.hits in (1, 10, 100, 1000) or cls.hits % 10000 == 0:
            logger.debug(
                "[tkv prefill-bypass] hits=%d misses=%d layer=%s tokens=%d seqs=%d max_q=%d max_s=%d",
                cls.hits,
                cls.misses,
                getattr(impl, "_layer_name", "?"),
                num_actual_tokens,
                int(attn_metadata.seq_lens.shape[0]),
                int(attn_metadata.max_query_len),
                int(attn_metadata.max_seq_len),
            )

        n = int(num_actual_tokens)
        H_q = core._num_heads
        H_kv = core._num_kv_heads
        D = core._head_size
        # Upstream views are not guaranteed contiguous.
        q, k, v = (
            x[:n].contiguous().view(n, h, D)
            for x, h in ((raw_query, H_q), (raw_key, H_kv), (raw_value, H_kv))
        )
        # Fresh rows keep their logical head width, even for a padded codec.
        # Zero extension preserves QK and the logical scale. The extra output
        # lanes belong to the kernel, never to the caller's buffer.
        width = next((d for d in SUPPORTED_HEAD_DIMS if d >= D), D)
        if width != D:
            q, k, v = (torch.nn.functional.pad(x, (0, width - D)) for x in (q, k, v))
        wsl = wsr = None
        if core._sliding_window:
            wsl = int(core._sliding_window) - 1
            wsr = 0
        qsl = attn_metadata.query_start_loc
        # The kernel writes the engine's buffer in place when that buffer is
        # one it can write (the launch's shape, dtype and a contiguous slice);
        # anything else gets a fresh output and the one copy into ``out_3d``.
        dst = out_3d[:n]
        direct = (
            dst
            if width == D
            and dst.is_contiguous()
            and tuple(dst.shape) == (n, H_q, D)
            and dst.dtype == q.dtype
            else None
        )
        out_bypass = bf16_paged_prefill(
            q,
            k,
            v,
            cu_seqlens_q=qsl,
            cu_seqlens_k=qsl,
            softmax_scale=core._scale,
            causal=True,
            window_size_left=wsl,
            window_size_right=wsr,
            attn_sink=getattr(impl, "_attn_sink", None),
            **score_mod_kwargs(core, impl, q.device),
            out=direct,
        )
        if direct is None:
            out_3d[:n].copy_(out_bypass.view(n, H_q, width)[..., :D])
        return True

    # ── Fresh-diagonal hybrid capability probe ────────────────────────
    @property
    def supports_fresh_diagonal(self) -> bool:
        "Whether this attend supports fresh-diagonal continuation prefill."
        return True
