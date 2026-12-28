# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"TKV attention backend for SGLang."

from __future__ import annotations

import copy
import dataclasses
import logging
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

import torch
from sglang.srt.layers.attention.base_attn_backend import AttentionBackend

from tkv.config import resolve_engine
from tkv.core import padded_dim
from tkv.engine import (
    Phase,
    Requested,
    build_core,
    fold_o_proj,
    refuse,
    refuse_layer,
)
from tkv.errors import TkvConfigError, UnsupportedFeatureError
from tkv.integrations.sglang._adapter import (
    UNSERVED_SPECULATION_REMEDY,
    layer_facts,
    refuse_tree_on_windowed_layers,
    shared_attn_owners,
    tree_verify_requested,
    unserved_speculation_reason,
)
from tkv.integrations.sglang._args import runner_args
from tkv.integrations.sglang._cg import TkvSglangCGState
from tkv.integrations.sglang._layer_impl import _LayerImplAdapter
from tkv.integrations.sglang._metadata import build_attn_metadata
from tkv.integrations.sglang._recent_ring import attach as _ring_attach
from tkv.integrations.sglang._recent_ring import reconcile_token_budget
from tkv.integrations.sglang._recent_ring import rows_for_step as _ring_rows
from tkv.integrations.sglang._tree_speculation import TreeSpeculationMixin
from tkv.integrations.sglang.pool import TkvPool

logger = logging.getLogger(__name__)


class TkvAttnBackend(TreeSpeculationMixin, AttentionBackend):
    "SGLang attention backend using a TKV pool."

    #: Whether the pool is the two-pool layout of a hybrid sliding-window model.
    _swa: bool = False

    #: ``id(RadixAttention) -> (own layer index, owner layer id)`` for every
    #: KV-sharing consumer: SGLang builds it with its owner's ``layer_id`` and
    #: calls it without a key or value, so the layer object is the only identity.
    _shared_roles: Mapping[int, tuple[int, int]] = MappingProxyType({})

    def __init__(
        self,
        runner: Any,
        speculative_step_id: int = 0,
        topk: int = 1,
        speculative_num_steps: int = 0,
    ) -> None:
        self.runner = runner
        self.device = runner.device
        # A hybrid sliding-window model's pool holds a TkvPool per attention kind
        # (:class:`~tkv.integrations.sglang.swa_pool.TkvSWAPool`); it answers the
        # per-layer lookups the one-pool layout answers with itself.
        self.pool: Any = runner.token_to_kv_pool
        self._swa = isinstance(getattr(self.pool, "swa_kv_pool", None), TkvPool)
        # tkv-bypass bypass: the pool allocated an uncompressed bf16 slab
        # (no codec). Routes forward through the shared BypassBf16Attend
        # via a _Bf16BypassCore adapter and skips the codec-only paths
        # (o_proj fold, per-layer codec Core build).
        self._tkv_bypass: bool = bool(getattr(self.pool, "_tkv_bypass", False))
        # ── EAGLE/NEXTN speculative-decode wiring ─────────────────────
        # Per-step DRAFT DECODE backend (constructed by
        # :class:`tkv.integrations.sglang._multistep.TkvMultiStepDraftBackend`
        # with ``speculative_num_steps > 0``): at draft step ``i`` each
        # sequence's single query token attends over ``base_seq_len + i + 1``
        # cached tokens, so the metadata paths add
        # ``speculative_step_id + 1`` onto the batch's (pre-draft)
        # ``seq_lens`` — mirroring SGLang's own FlashAttention backend's
        # ``cache_seqlens = seq_lens + (speculative_step_id + 1)``.
        # A draft tree (``topk > 1``) runs ``topk`` decode rows per request, each
        # over the prefix plus its own branch's pages (see
        # :func:`~tkv.integrations.sglang._metadata.draft_branch_block_table`).
        self.speculative_step_id = int(speculative_step_id)
        self.topk = int(topk or 1)
        self.speculative_num_steps = int(speculative_num_steps or 0)
        self._is_draft_step_backend = self.speculative_num_steps > 0
        #: Decode rows one request runs in this backend's steps: ``topk`` for a
        #: draft-tree step, else 1.
        self._rows_per_request = self.topk if self._is_draft_step_backend else 1
        #: ``(topk, num_steps)`` of a draft-tree decode step, else None.
        self._draft_tree: tuple[int, int] | None = (
            (self.topk, self.speculative_num_steps)
            if self._is_draft_step_backend and self.topk > 1
            else None
        )
        # Pool handles the hybrid-GDN wrapper reads off the full-attn
        # sub-backend. v0.5.14's ``HybridLinearAttnBackend.__init__``
        # aliases ``token_to_kv_pool`` / ``req_to_token_pool`` from the
        # full-attn backend and ORs ``needs_cpu_seq_lens``; expose them
        # here so a Qwen3.5 hybrid model can pair TKV as its full-attn
        # backend. ``token_to_kv_pool`` IS our packed TkvPool.
        self.token_to_kv_pool = runner.token_to_kv_pool
        self.req_to_token_pool = runner.req_to_token_pool
        self.max_context_len = int(runner.req_to_token_pool.req_to_token.shape[1])
        # We consume seq_lens on-device (page-metadata compute is GPU
        # side); the CPU copy is only read on the CG replay refresh when
        # SGLang supplies it. Keep the base default (True) so the hybrid
        # OR with the mamba backend is a no-op and the scheduler always
        # materializes seq_lens_cpu.
        self.needs_cpu_seq_lens = True
        # Persistent per-step scratch buffers for the TKV native decode
        # path (indptr / indices / last-page-len etc.). Built lazily on
        # first batch — see ``init_forward_metadata``. Engine-agnostic
        # via tkv.runtime.page_metadata.TQBufferPool.
        self._tq_buf_pool: Any | None = None
        self._tq_buf_pool_swa: Any | None = None
        if not (isinstance(self.pool, TkvPool) or self._swa):
            raise RuntimeError(
                f"TkvAttnBackend expects a TkvPool, got "
                f"{type(self.pool).__name__}. Did you forget to pass "
                f"--kv-cache-dtype tkv? The pool is selected when "
                f"tkv.integrations.sglang.register() runs at startup."
            )
        # The allocator SGLang built after the pool may hand out more slots
        # than the pool holds (the recent ring's booking): narrow it before
        # any slot is handed out.
        reconcile_token_budget(runner, self.pool)
        # The pool factory is MODEL_LOADED + KV_BOOKED and left its plan on the
        # pool; this constructor is KV_READY. A pool that carries no plan was
        # not built by the factory, so nothing was refused or booked for it.
        self._plan = getattr(self.pool, "boot_plan", None)
        if self._plan is None:
            raise RuntimeError(
                "TkvAttnBackend needs a TkvPool built by the tkv SGLang pool factory "
                "(its boot plan is missing); register() installs it."
            )
        self._plan.require(Phase.KV_BOOKED)
        self._plan.enter(Phase.KV_READY)
        sa = runner_args(runner)
        unserved = unserved_speculation_reason(sa) if sa is not None else None
        refuse(
            self._plan,
            Requested(
                unserved_speculation=unserved,
                remedy=UNSERVED_SPECULATION_REMEDY if unserved else "",
            ),
        )

        # Cached per-batch metadata (set by ``init_forward_metadata``
        # OR by ``init_forward_metadata_{capture,replay}_cuda_graph``;
        # read by every layer's ``forward_decode/extend``).
        self.forward_metadata: Any | None = None
        # The windowed layers' view of the same batch (two-pool layout only).
        self.swa_forward_metadata: Any | None = None

        # Per-layer Cores wired with attend kernels. Lazy-built on first
        # ``forward_decode/extend`` for that layer because we need
        # ``layer.tp_q_head_num`` / ``layer.scaling``.
        self._cores: dict[Any, Any] = {}
        # The ``impl`` each core's attend kernels read per-layer state from
        # (attention sinks), by layer id.
        self._impls: dict[Any, _LayerImplAdapter] = {}

        # CG persistent state. Allocated lazily by
        # ``init_cuda_graph_state`` so eager-only runs pay nothing.
        self._cg_state: TkvSglangCGState | None = None
        self._cg_state_swa: TkvSglangCGState | None = None

        # Top-level engine selection. Always native — mirroring the
        # vLLM backend: ``cuda_standalone`` — the
        # split-K SIMT decode kernel plus the Turbo CuTeDSL split-D prefill
        # kernel over the compressed KV, incl. Blackwell sm_120. There is
        # no host-FA fallback; the split-K kernel being absent is a build
        # problem.
        # The remaining env knob (TKV_FIRST_CHUNK_RAW) is read once per
        # layer inside
        # :func:`tkv.runtime.core_factory.build_tkv_core`.
        resolve_engine()  # validates TKV_ENGINE; every valid value means native
        self._engine = "cuda_standalone"
        logger.info("TKV/SGLang attention backend: engine=%s", self._engine)

        # Speculative TARGET-VERIFY fused kernel: when this is the TARGET
        # model's backend and spec-decode is configured (a chain or a tree),
        # every verify batch is uniform ``bs × draft_token_num`` — the
        # exact ``(B, K+1)`` shape the MTP split-K decode kernel owns in
        # vLLM (``mtp_block_m = 1 + num_speculative_tokens`` there;
        # SGLang's ``speculative_num_draft_tokens`` IS that count).
        # Enabling it routes verify through the fused compressed-KV decode
        # kernel instead of falling through to the Turbo prefill path.
        # Draft-side backends (draft runner / per-step) never verify —
        # keep the fused path off there.
        sa = runner_args(runner)
        _spec_alg = getattr(sa, "speculative_algorithm", None) if sa is not None else None
        _draft_tokens = (
            int(getattr(sa, "speculative_num_draft_tokens", 0) or 0) if sa is not None else 0
        )
        self._mtp_verify_enabled = bool(
            _spec_alg is not None
            and not bool(getattr(runner, "is_draft_worker", False))
            and not self._is_draft_step_backend
            and _draft_tokens > 1
        )
        self._mtp_verify_block_m = _draft_tokens if self._mtp_verify_enabled else 1
        # A TREE verify (EAGLE ``topk > 1``, NGRAM) hands the target its tree as
        # ``spec_info.custom_mask`` and the attend call takes it as an ancestor
        # mask (:mod:`tkv.integrations.sglang._tree_mask`); a chain verify is plain
        # causal attention and carries none.
        self._tree_verify = bool(
            self._mtp_verify_enabled and sa is not None and tree_verify_requested(sa)
        )
        refuse_tree_on_windowed_layers(
            self._swa, tree_verify=self._tree_verify, draft_tree=self._draft_tree
        )
        self._init_tree_verify(runner, sa, _spec_alg)
        if self._mtp_verify_enabled:
            logger.info(
                "TKV/SGLang: speculative verify fused kernel enabled "
                "(mtp_block_m=%d, algorithm=%s)",
                self._mtp_verify_block_m,
                _spec_alg,
            )

        # o_proj fold (TKV_O_PROJ_FOLD): absorb the V-side rotation into
        # each managed layer's ``o_proj.weight`` so decode skips the
        # per-step ``rotate_output``. Run here — weights and the pool's
        # calibrated ops are final and no forward has run yet.
        # ``_get_core`` carries the decision onto each lazy Core so the
        # weight rewrite and the rotate_output skip flip together; doing
        # one without the other double-/un-rotates V and corrupts every
        # output. Gated attention and quantized o_proj skip the fold and
        # keep the runtime rotation.
        self._o_proj_folded_layers: set[int] = set()
        model = getattr(runner, "model", None)
        if model is not None:
            self._shared_roles = shared_attn_owners(model)
            if self._shared_roles:
                logger.info(
                    "TKV/SGLang: %d KV-sharing layer(s) read the slabs of %d owner layer(s).",
                    len(self._shared_roles),
                    len({owner for _, owner in self._shared_roles.values()}),
                )
        if self._tkv_bypass:
            # No V-rotation in bypass mode (no codec) → nothing to fold;
            # the bf16 attend output is already in the natural V basis.
            logger.info("TKV/SGLang tkv-bypass: o_proj fold N/A (no codec V-rotation)")
        else:
            if getattr(runner, "model", None) is None:
                logger.warning(
                    "TKV/SGLang: runner.model unavailable at backend init — "
                    "o_proj fold skipped, runtime rotate_output remains active"
                )
            else:
                # A multi-step draft backend shares the runner, so the first
                # backend's fold stands.
                report = self._plan.fold or fold_o_proj(self._plan, self._layer_ops)
                self._o_proj_folded_layers = set(report.folded)
            # After the fold, before capture and before the watchdog arms: the
            # fold is part of the kernel a folded layer serves, so this is the
            # fingerprint every decode looks up.
            self.pool.warmup_autotune(folded_layers=frozenset(self._o_proj_folded_layers))

    def _layer_ops(self, layer: Any) -> Any:
        """The calibrated codec ops the pool holds for ``layer`` (None: not its layer)."""
        # A consumer's V is its owner's, rotated by the owner's ops.
        owner = layer.layer_id if layer.kv_shared_from is None else layer.kv_shared_from
        if self._swa and not self.pool.holds(owner):
            return None
        sub = self._sub_pool(owner)
        local = sub._local_of.get(owner)
        return None if local is None else sub._ops_per_layer[local]

    def _core_key(self, layer: Any) -> Any:
        "Return the cache key for a layer's core."
        return ("shared", id(layer)) if id(layer) in self._shared_roles else layer.layer_id

    def _sub_pool(self, layer_id: int) -> TkvPool:
        """The pool holding ``layer_id``'s slab."""
        return self.pool.pool_for(layer_id) if self._swa else self.pool

    # ── SGLang AttentionBackend SPI ───────────────────────────────────

    def init_forward_metadata(self, forward_batch: Any) -> None:
        "Build per-batch attention metadata."
        # Newer sglang dropped ``req_to_token_pool`` off ForwardBatch;
        # pass the table in from the backend (cached off the runner).
        meta = build_attn_metadata(
            forward_batch,
            req_to_token=self.req_to_token_pool.req_to_token,
            page_size=self.pool.page_size,
            draft_kv_offset=self._draft_decode_kv_offset(
                forward_batch.forward_mode,
                getattr(forward_batch, "spec_info", None),
            ),
            translate_to_swa=self.pool.translate_loc_from_full_to_swa if self._swa else None,
            draft_tree=self._draft_tree_of(
                forward_batch.forward_mode, getattr(forward_batch, "spec_info", None)
            ),
            tree_mask=self._verify_tree_mask(
                forward_batch.forward_mode,
                getattr(forward_batch, "spec_info", None),
                forward_batch.seq_lens,
                int(forward_batch.seq_lens.shape[0]),
            ),
        )
        if self._tq_buf_pool is None:
            from tkv.runtime.page_metadata import TQBufferPool

            head_size = self.pool.head_dim
            d_pad = padded_dim(head_size)
            # Pre-size the eager pool to the runner's worst-case batch.
            # SGLang exposes max-batch via ``server_args.max_running_requests``
            # (or computes a fallback) and chunked-prefill via
            # ``server_args.chunked_prefill_size`` (default same as
            # max_total_num_tokens / max_prefill_tokens). Pulling these
            # defensively — fall back to a single ensure() boot when
            # any field is missing (covers tests / older SGLang).
            sa = runner_args(self.runner)
            req_to_token = self.runner.req_to_token_pool.req_to_token
            max_ctx = int(req_to_token.shape[1])
            block_size = int(self.pool.page_size)
            max_blk_cap = (max_ctx + block_size - 1) // block_size
            # cap_seqs: server_args.max_running_requests is often None
            # before scheduler resolves it; the runner's resolved value
            # (post-init_memory_pool) is the authoritative cap. Fall
            # back through both, then to 1 so pre-sizing always kicks
            # in (otherwise the pool boots lazily at the first ensure()
            # cap and a later piecewise-CG capture with a larger token
            # count trips the no-realloc contract).
            cap_seqs = (
                int(getattr(sa, "max_running_requests", 0) or 0)
                or int(getattr(self.runner, "max_running_requests", 0) or 0)
                or 1
            ) * self._rows_per_request
            cap_tokens = int(getattr(sa, "chunked_prefill_size", 0) or 0)
            if cap_tokens <= 0:
                cap_tokens = int(getattr(self.runner, "max_total_num_tokens", 0) or 0)
            if cap_tokens <= 0:
                # Last-resort fallback: the req-to-token table width is
                # the per-request worst-case context; a single seq of
                # that length is a sane upper bound when nothing else
                # is set.
                cap_tokens = max_ctx
            pool_kwargs = dict(
                block_size=block_size,
                # num_q_heads is per-layer; pool only knows num_kv_heads.
                # Use a generous upper bound (any head_num value works
                # since the per-layer Core sizes its own buffers; this
                # pool only serves indptr/indices/lpl which are per-batch,
                # not per-head).
                num_q_heads=1,
                head_size=head_size,
                d_pad=d_pad,
                device=self.device,
            )
            if cap_seqs > 0 and cap_tokens > 0 and max_blk_cap > 0:
                pool_kwargs.update(
                    max_num_seqs=cap_seqs,
                    max_blk=max_blk_cap,
                    max_num_tokens=cap_tokens,
                    max_prefill_num_seqs=cap_seqs,
                    max_prefill_max_pages=max_blk_cap,
                )
                logger.info(
                    "TKV/SGLang: pre-sizing eager TQBufferPool to "
                    "max_num_seqs=%d max_blk=%d max_num_tokens=%d",
                    cap_seqs,
                    max_blk_cap,
                    cap_tokens,
                )
            self._tq_buf_pool = TQBufferPool(**pool_kwargs)
            if self._swa:
                # The windowed layers' page metadata is a different table: its
                # scratch cannot be the full layers', which read theirs in the
                # same step.
                swa_head = self.pool.swa_kv_pool.head_dim
                self._tq_buf_pool_swa = TQBufferPool(
                    **{**pool_kwargs, "head_size": swa_head, "d_pad": padded_dim(swa_head)}
                )
        num_seqs = int(meta.seq_lens.shape[0])
        max_blk = int(meta.block_table.shape[1])
        # Same per-batch wiring the vLLM ``TkvMetadataBuilder.build``
        # path runs: ensure the decode pool covers this step, attach
        # the persistent ``_tq_<name>`` buffers onto ``meta`` for the
        # decode_attend wrapper (gated by engine), then hoist the
        # Turbo prefill cumsum + int32 block_table cast off the per-layer
        # hot path.
        from tkv.runtime.page_metadata import decorate_metadata_for_tkv

        decorate_metadata_for_tkv(
            meta,
            pool=self._tq_buf_pool,
            seq_lens=meta.seq_lens,
            block_table=meta.block_table,
            num_seqs=num_seqs,
            num_actual_tokens=meta.num_actual_tokens,
            max_blk=max_blk,
            # ``cuda_standalone`` is the only engine ``self._engine`` can
            # take.
            engine_is_cuda_standalone=True,
        )
        self.forward_metadata = meta
        if self._swa:
            swa_meta = copy.copy(meta)
            swa_meta.block_table = meta.swa_block_table
            decorate_metadata_for_tkv(
                swa_meta,
                pool=self._tq_buf_pool_swa,
                seq_lens=swa_meta.seq_lens,
                block_table=swa_meta.block_table,
                num_seqs=num_seqs,
                num_actual_tokens=swa_meta.num_actual_tokens,
                max_blk=int(swa_meta.block_table.shape[1]),
                engine_is_cuda_standalone=True,
            )
            self.swa_forward_metadata = swa_meta

    def get_cuda_graph_seq_len_fill_value(self) -> int:
        return 1

    def init_cuda_graph_state(
        self,
        max_bs: int,
        max_num_tokens: int,
        **_unused: Any,
    ) -> None:
        "Allocate persistent buffers for CUDA graph batches."
        sa = runner_args(self.runner)
        chunked_prefill = int(getattr(sa, "chunked_prefill_size", 0) or 0)
        if chunked_prefill <= 0:
            chunked_prefill = int(getattr(self.runner, "max_total_num_tokens", 0) or 0)
        max_num_tokens = max(int(max_num_tokens), chunked_prefill)
        cfg = getattr(self.runner, "model_config", None)
        # max_context_len: req_to_token.shape[1] is the AUTHORITATIVE
        # source — that's exactly the column count the runner uses to
        # store per-request token slots. SGLang pads that table beyond
        # model_config.context_len, and our persistent block_table must
        # match the gather result width or copy_ raises a shape mismatch.
        req_to_token = self.runner.req_to_token_pool.req_to_token
        max_context_len = req_to_token.shape[1]
        # Layer 0 head_num / head_dim are model-config invariants — same
        # numbers _get_core would reach for, but we don't have a layer
        # object yet. Pull from the model config that drove the pool.
        head_size = self.pool.head_dim
        # Number of query heads per TP rank: pool.head_num is KV heads;
        # the model_config carries the q-head count.
        num_q_heads = getattr(cfg, "num_attention_heads", self.pool.head_num)
        # Account for tensor-parallel sharding when present.
        tp_size = getattr(cfg, "tensor_parallel_size", 1) or 1
        num_q_heads = max(1, num_q_heads // tp_size)
        block_size = self.pool.page_size
        state = dict(
            max_bs=max_bs * self._rows_per_request,
            max_num_tokens=max(max_num_tokens, max_bs * self._rows_per_request),
            max_context_len=int(max_context_len),
            head_size=head_size,
            num_q_heads=num_q_heads,
            block_size=block_size,
            device=self.device,
            req_to_token=req_to_token,
            tree_block_m=self._mtp_verify_block_m if self._tree_verify else 0,
        )
        self._cg_state = TkvSglangCGState(**state)
        if self._swa:
            swa = self.pool.swa_kv_pool
            self._cg_state_swa = TkvSglangCGState(
                **{**state, "head_size": swa.head_dim, "num_q_heads": swa.q_head_num},
                translate_to_swa=self.pool.translate_loc_from_full_to_swa,
            )

    def init_forward_metadata_capture_cuda_graph(
        self,
        bs: int,
        num_tokens: int,
        req_pool_indices: torch.Tensor,
        seq_lens: torch.Tensor,
        encoder_lens: torch.Tensor | None,
        forward_mode: Any,
        spec_info: Any | None,
    ) -> None:
        """Populate persistent buffers from the capture batch and bind metadata."""
        if self._cg_state is None:
            raise RuntimeError(
                "init_cuda_graph_state must be called before "
                "init_forward_metadata_capture_cuda_graph"
            )
        # Speculative TARGET_VERIFY graphs verify ``draft_token_num`` tokens
        # per sequence (multi-token → the Turbo prefill path), which needs
        # the verify-shaped metadata + the persistent cu_seqlens_k buffers.
        # ``spec_info.draft_token_num`` is the per-seq token count; absent
        # (plain decode/idle capture) → 1.
        draft_token_num = self._verify_token_num(forward_mode, spec_info)
        draft_kv_offset = self._draft_decode_kv_offset(forward_mode, spec_info)
        # Capture doesn't pass ``seq_lens_cpu`` → ``build_metadata``
        # derives ``max_seq_len`` from ``max_context_len``. The
        # capture-time decode-split pick lives in the shared
        # ``decode_attend`` dispatch, which rounds ``max_seq_len`` to the nearest autotune
        # bucket while ``is_current_stream_capturing()``. This backend
        # passes ``None`` and lets the core handle it.
        for state in self._cg_states():
            state.populate(
                bs=bs,
                req_pool_indices=req_pool_indices,
                seq_lens=seq_lens,
                seq_lens_cpu=None,
                forward_mode=forward_mode,
                seq_len_offset=draft_kv_offset,
                draft_tree=self._draft_tree_of(forward_mode, spec_info),
            )
            if self._tree_verify and forward_mode.is_target_verify():
                # The captured kernel reads this buffer; a replay refreshes it first.
                state.reset_tree_mask()
        self._bind_cg_metadata(
            bs=bs * self._rows_of(forward_mode, spec_info),
            num_tokens=num_tokens,
            seq_lens=seq_lens,
            seq_lens_cpu=None,
            forward_mode=forward_mode,
            draft_token_num=draft_token_num,
            seq_len_offset=draft_kv_offset,
        )

    def init_forward_metadata_replay_cuda_graph(
        self,
        bs: int,
        req_pool_indices: torch.Tensor,
        seq_lens: torch.Tensor,
        seq_lens_sum: int,
        encoder_lens: torch.Tensor | None,
        forward_mode: Any,
        spec_info: Any | None,
        seq_lens_cpu: torch.Tensor | None = None,
    ) -> None:
        """Refresh persistent buffers in place; rebind metadata views."""
        if self._cg_state is None:
            raise RuntimeError(
                "init_cuda_graph_state must be called before "
                "init_forward_metadata_replay_cuda_graph"
            )
        draft_token_num = self._verify_token_num(forward_mode, spec_info)
        draft_kv_offset = self._draft_decode_kv_offset(forward_mode, spec_info)
        for state in self._cg_states():
            state.populate(
                bs=bs,
                req_pool_indices=req_pool_indices,
                seq_lens=seq_lens,
                seq_lens_cpu=seq_lens_cpu,
                forward_mode=forward_mode,
                seq_len_offset=draft_kv_offset,
                # A verify reads its drafts past the base length.
                extra_tokens=draft_token_num if draft_token_num > 1 else 0,
                draft_tree=self._draft_tree_of(forward_mode, spec_info),
            )
            if self._tree_verify and forward_mode.is_target_verify():
                custom_mask = getattr(spec_info, "custom_mask", None)
                if custom_mask is None:
                    raise RuntimeError(
                        "TKV/SGLang: a tree speculative verify replay carries no custom_mask; "
                        "attending it as a chain would accept wrong tokens."
                    )
                state.fill_tree_mask(
                    bs, seq_lens, custom_mask, full_layout=self._tree_mask_layout_is_full()
                )
        # num_tokens per seq is 1 for decode-uniform, draft_token_num for a
        # spec TARGET_VERIFY replay (the verify graph emits bs*draft tokens).
        self._bind_cg_metadata(
            bs=bs * self._rows_of(forward_mode, spec_info),
            num_tokens=bs * self._rows_of(forward_mode, spec_info) * draft_token_num,
            seq_lens=seq_lens,
            seq_lens_cpu=seq_lens_cpu,
            forward_mode=forward_mode,
            draft_token_num=draft_token_num,
            seq_len_offset=draft_kv_offset,
        )

    def _cg_states(self) -> list[TkvSglangCGState]:
        """The persistent graph state of each attention kind the model has."""
        return [s for s in (self._cg_state, self._cg_state_swa) if s is not None]

    def _bind_cg_metadata(self, **kwargs: Any) -> None:
        """Bind each attention kind's metadata views onto its persistent buffers."""
        self.forward_metadata = self._cg_state.build_metadata(**kwargs)
        if self._cg_state_swa is not None:
            self.swa_forward_metadata = self._cg_state_swa.build_metadata(**kwargs)

    # ── v0.5.14 decode-CUDA-graph metadata contract ───────────────────
    # From v0.5.14 the decode CUDA-graph runner
    # (``model_executor/runner/decode_cuda_graph_runner.py``) drives a split
    # ``init_forward_metadata_out_graph(fb, in_capture)`` +
    # ``init_forward_metadata_in_graph(fb)`` pair instead of the
    # ``init_forward_metadata_{capture,replay}_cuda_graph`` hooks above,
    # which earlier runners (and the vLLM-shaped path) still call. The
    # HybridLinearAttnBackend wrapper fans ``_out_graph`` / ``_in_graph``
    # out to each sub-backend, so a hybrid-GDN (Qwen3.5) model only
    # drives TKV's CG metadata through these. Without them TKV's
    # ``forward_metadata`` stays None under CUDA graphs → forward_decode
    # dereferences ``None.num_actual_tokens``. Adapt the ForwardBatch to
    # the existing capture/replay machinery (host-side buffer fill; the
    # graph-recordable page-metadata compute runs inside forward_decode's
    # kernel, so ``_in_graph`` is a no-op).

    def init_forward_metadata_out_graph(
        self,
        forward_batch: Any,
        in_capture: bool = False,
    ) -> None:
        "Initialize or refresh CUDA graph metadata."
        bs = int(forward_batch.batch_size)
        req_pool_indices = forward_batch.req_pool_indices
        seq_lens = forward_batch.seq_lens
        encoder_lens = getattr(forward_batch, "encoder_lens", None)
        forward_mode = forward_batch.forward_mode
        spec_info = getattr(forward_batch, "spec_info", None)
        if in_capture:
            num_tokens = int(forward_batch.positions.numel())
            self.init_forward_metadata_capture_cuda_graph(
                bs,
                num_tokens,
                req_pool_indices,
                seq_lens,
                encoder_lens,
                forward_mode,
                spec_info,
            )
        else:
            seq_lens_sum = getattr(forward_batch, "seq_lens_sum", None)
            self.init_forward_metadata_replay_cuda_graph(
                bs,
                req_pool_indices,
                seq_lens,
                int(seq_lens_sum) if seq_lens_sum is not None else 0,
                encoder_lens,
                forward_mode,
                spec_info,
                getattr(forward_batch, "seq_lens_cpu", None),
            )

    def init_forward_metadata_in_graph(self, forward_batch: Any) -> None:
        "No graph-recordable metadata operation is needed."
        return None

    def _draft_decode_kv_offset(self, forward_mode: Any, spec_info: Any | None) -> int:
        "Return the KV-length offset for draft decode batches."
        if not self._is_draft_step_backend:
            return 0
        if forward_mode is None or not forward_mode.is_decode_or_idle():
            return 0
        if spec_info is None:
            return 0
        return self.speculative_step_id + 1

    @staticmethod
    def _verify_token_num(forward_mode: Any, spec_info: Any | None) -> int:
        """Per-seq token count for a CG batch: ``draft_token_num`` for a
        spec TARGET_VERIFY graph, else 1 (plain decode/idle)."""
        is_verify = bool(
            forward_mode is not None
            and getattr(forward_mode, "is_target_verify", None)
            and forward_mode.is_target_verify()
        )
        if is_verify and spec_info is not None:
            n = getattr(spec_info, "draft_token_num", None)
            if n:
                return int(n)
        return 1

    # ── Forward ───────────────────────────────────────────────────────

    def forward_extend(
        self,
        q: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        layer: Any,
        forward_batch: Any,
        save_kv_cache: bool = True,
        **kwargs: Any,
    ) -> torch.Tensor:
        self._bind_sinks(layer, kwargs.get("sinks"))
        return self._forward_impl(q, k, v, layer, forward_batch, save_kv_cache, mode="extend")

    def forward_decode(
        self,
        q: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        layer: Any,
        forward_batch: Any,
        save_kv_cache: bool = True,
        **kwargs: Any,
    ) -> torch.Tensor:
        self._bind_sinks(layer, kwargs.get("sinks"))
        return self._forward_impl(q, k, v, layer, forward_batch, save_kv_cache, mode="decode")

    def _bind_sinks(self, layer: Any, sinks: torch.Tensor | None) -> None:
        "Bind a layer's attention sinks to its attend kernels."
        if sinks is None:
            return
        if self._tkv_bypass:
            raise UnsupportedFeatureError(
                f"TKV (SGLang) layer {layer.layer_id} carries attention sinks, which the "
                "tkv-bypass attend does not apply; serving it would silently drop them. "
                "Use --kv-cache-dtype tkv for this model."
            )
        self._get_core(layer)
        self._impls[self._core_key(layer)].bind_sink(sinks, int(layer.tp_q_head_num))

    def _forward_impl(
        self,
        q: torch.Tensor,
        k: torch.Tensor | None,
        v: torch.Tensor | None,
        layer: Any,
        forward_batch: Any,
        save_kv_cache: bool,
        mode: str,
    ) -> torch.Tensor:
        core = self._get_core(layer)
        layer_id = layer.layer_id
        swa = self._swa and self.pool.is_swa_layer(layer_id)
        sub = self._sub_pool(layer_id)
        meta = self.swa_forward_metadata if swa else self.forward_metadata
        num_tokens = q.shape[0]
        num_heads = layer.tp_q_head_num
        num_kv_heads = sub.head_num
        head_dim = layer.head_dim

        # SGLang hands q/k/v as flat 2D ``(num_tokens, heads * head_dim)``;
        # vllm's convention (and our wrappers) is 3D
        # ``(num_tokens, heads, head_dim)``. Reshape zero-copy at the
        # boundary so the engine-agnostic Core doesn't have to know.
        q3 = q.view(num_tokens, num_heads, head_dim)
        k3 = k.view(num_tokens, num_kv_heads, head_dim) if k is not None else None
        v3 = v.view(num_tokens, num_kv_heads, head_dim) if v is not None else None

        # Allocate output as 2D ``(N, H*D)`` (SGLang return convention)
        # but hand a 3D zero-copy view to the kernels (which write
        # ``(N, H, D)``). copy_ through the view writes back to the
        # underlying flat buffer.
        output_flat = torch.empty(num_tokens, num_heads * head_dim, dtype=q.dtype, device=q.device)
        output_3d = output_flat.view(num_tokens, num_heads, head_dim)

        # Compress new K/V into the pool's uint8 slab, then attend.
        # We bypass ``pool.set_kv_buffer`` (would build a second Core)
        # and call ``compress_store`` on our Core directly.
        kv_buf = sub.kv_buffer[sub._local_of[layer_id]]
        # A windowed layer's slots are the SWA pool's: the step's write slots
        # translated, in the graph when one is captured.
        out_cache_loc = forward_batch.out_cache_loc
        if swa:
            out_cache_loc = self.pool.translate_loc_from_full_to_swa(out_cache_loc)
        if save_kv_cache and k3 is not None and v3 is not None:
            # ``emit_rotated``: on a fresh-diagonal-eligible prefill step the
            # compress WHT ALSO writes the unquantized codec-basis chunk, and
            # ``_attend_fresh_diagonal`` (called from ``attend_step`` below,
            # same step, same layer) consumes it instead of redoing the two
            # (n, H_kv, D) x (D, D) rotation matmuls. The gate is
            # ``TKVCore.emit_rotated_for`` — the same method vLLM's
            # ``TKVCore.forward`` calls, so the two engines cannot drift.
            core.compress_store(
                k3,
                v3,
                kv_buf,
                out_cache_loc,
                emit_rotated=core.emit_rotated_for(meta, k3.shape[0]),
                ring_dst=_ring_rows(core, meta, out_cache_loc, query=q3, key=k3),
            )
        core.attend_step(
            query=q3,
            key=k3 if k3 is not None else q3.new_empty(0),
            value=v3 if v3 is not None else q3.new_empty(0),
            kv_cache=kv_buf,
            attn_metadata=meta,
            output=output_3d,
            num_actual_tokens=meta.num_actual_tokens,
            # A tree verify's mask rides only the verify batch; the kernels
            # refuse it anywhere else rather than drop it.
            **self._tree_kwargs(meta, forward_batch),
        )
        return output_flat

    # ── Internals ─────────────────────────────────────────────────────

    def _get_core(self, layer: Any):
        "Return or build the per-layer TKVCore."
        lid = layer.layer_id
        key = self._core_key(layer)
        core = self._cores.get(key)
        if core is not None:
            return core

        facts = layer_facts(layer)
        shared = self._shared_roles.get(id(layer))
        if shared is not None:
            # A consumer: a layer of its own (its index), reading its owner's slab.
            facts = dataclasses.replace(facts, layer_id=shared[0], kv_shared_from=lid)
        sub = self._sub_pool(lid)
        if self._swa and facts.sliding_window != sub.sliding_window:
            raise TkvConfigError(
                f"TKV (SGLang): layer {lid} attends over a window of {facts.sliding_window} but "
                f"the pool SGLang's layout put it in holds {sub.sliding_window}: a layer in the "
                "window-sized pool must share that pool's window"
            )

        if self._tkv_bypass:
            refuse_layer(self._plan, facts)
            # tkv-bypass: adapter over BypassBf16Attend (scatter + bypass
            # attend), quacking like a TKVCore so _forward_impl is shared.
            from tkv.integrations.sglang.pool import build_bf16_bypass_core

            core = build_bf16_bypass_core(layer, sub, mtp_block_m=self._mtp_verify_block_m)
            self._cores[key] = core
            return core

        # The attend wrappers under :mod:`tkv.runtime.attend` read a
        # small set of attributes off ``impl`` (``_layer_name``,
        # ``alibi_slopes``, ``logits_soft_cap``). vLLM passes its own
        # ``AttentionImpl`` directly; SGLang builds a duck-typed adapter.
        impl_adapter = _LayerImplAdapter(sub, layer)
        self._impls[key] = impl_adapter

        head_size = layer.head_dim
        num_heads = layer.tp_q_head_num
        scale = float(getattr(layer, "scaling", 1.0 / (head_size**0.5)))
        d_pad = padded_dim(head_size)
        local_id = sub._local_of[lid]
        k_bw, v_bw = sub._layer_bits[local_id]
        core = build_core(
            self._plan,
            facts,
            o_proj_folded=facts.layer_id in self._o_proj_folded_layers,
            impl_or_adapter=impl_adapter,
            ops=sub._ops_per_layer[local_id],
            head_size=head_size,
            num_kv_heads=sub.head_num,
            num_heads=num_heads,
            k_bits=k_bw,
            v_bits=v_bw,
            layout_offsets=sub._layout_offsets(local_id),
            sliding_window=facts.sliding_window,
            # The owner's id marks a consumer: its core skips the compress.
            kv_sharing_owner=lid if shared is not None else None,
            scale=scale,
            d_pad=d_pad,
            device=self.device,
            # Speculative TARGET-VERIFY fused kernel (see __init__): the
            # uniform ``bs × draft_token_num`` verify batch dispatches to
            # the MTP split-K decode kernel instead of the Turbo prefill
            # path — the same routing the vLLM backend uses.
            mtp_enabled=self._mtp_verify_enabled,
            mtp_block_m=self._mtp_verify_block_m,
        )
        _ring_attach(sub, core, lid)
        self._cores[key] = core
        return core
