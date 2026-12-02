# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"TKV KV cache pool for SGLang."

from __future__ import annotations

import logging
from contextlib import nullcontext
from typing import Any

import numpy as np
import torch

# Import sglang at module top — file only loads when sglang is installed
# (e.g. inside the SGLang serving container). The CI lint that bans
# engine imports from ``tkv/runtime/`` does not apply here; this is the
# integration shim.
from sglang.srt.mem_cache.memory_pool import (
    GPU_MEMORY_TYPE_KV_CACHE,
    MHATokenToKVPool,
)

try:
    # sglang's KVWriteLoc era wraps set_kv_buffer's write target in a
    # dataclass carrying (loc, swa_loc). Older sglang passes a bare loc
    # tensor and has no such helper.
    from sglang.srt.mem_cache.memory_pool import unwrap_write_loc as _unwrap_write_loc
except ImportError:  # pragma: no cover - older sglang, bare-tensor loc
    _unwrap_write_loc = None

from tkv import TkvCodec as _TQOps
from tkv.config import tkv_flags
from tkv.core import padded_dim
from tkv.integrations.sglang._adapter import SUPPORTED_TKV_PAGE_SIZES, core_window
from tkv.integrations.sglang._recent_ring import invalidate as _ring_invalidate
from tkv.integrations.sglang._slot_copy import gather_tokens, scatter_tokens
from tkv.runtime.bypass_core import Bf16BypassCore
from tkv.runtime.bypass_core import build_bf16_bypass_core as _build_bypass

logger = logging.getLogger(__name__)
from tkv.runtime.layout import slot_bytes  # noqa: E402

# Page sizes the paged codec cache supports. ``1`` is SGLang's default
# token-level allocation (one physical page per token); ``>1`` packs
# ``page_size`` tokens per physical page (page-major), matching the
# decode / MTP-verify / decompress kernels' ``(num_pages, page_size,
# slot_bytes)`` layout and shrinking the block table / page-metadata CSR
# ``page_size×``. The listed sizes are the ones exercised by tests +
# serving; unlisted sizes raise (the codec/CUDA layer is page-agnostic,
# but the autotune buckets and the mamba-interval alignment are only
# validated for these).
_SUPPORTED_TKV_PAGE_SIZES = SUPPORTED_TKV_PAGE_SIZES


# The bypass layer is engine-agnostic and lives in tkv.runtime; the alias keeps
# this module's historical name importable.
_Bf16BypassCore = Bf16BypassCore


def build_bf16_bypass_core(layer: Any, pool: Any, *, mtp_block_m: int = 1) -> Bf16BypassCore:
    "Build a per-layer bf16 bypass core for a SGLang attention layer."
    head_size = pool.head_dim
    return _build_bypass(
        num_heads=int(getattr(layer, "tp_q_head_num", pool.head_num)),
        num_kv_heads=pool.head_num,
        head_dim=head_size,
        scale=float(getattr(layer, "scaling", 1.0 / (head_size**0.5))),
        page_size=pool.page_size,
        sliding_window=core_window(getattr(layer, "sliding_window_size", None)) or 0,
        mtp_block_m=mtp_block_m,
        softcap=float(getattr(layer, "logit_cap", 0.0) or 0.0),
        alibi_slopes=getattr(layer, "alibi_slopes", None),
    )


class TkvPool(MHATokenToKVPool):
    "SGLang KV cache pool backed by per-layer TKV-compressed slabs."

    #: The window, current token included, of every layer the pool holds; None
    #: for full attention. The sub-pool of a hybrid sliding-window model is one
    #: window wide (:class:`~tkv.integrations.sglang.swa_pool.TkvSWAPool`).
    sliding_window: int | None = None

    @classmethod
    def _bits_from_env(cls) -> tuple[int, int]:
        # Single source of truth, shared with the vLLM backend and
        # arbi-serve: TKV_BITS (int = uniform K=V, float = smart-mix bpe,
        # collapsed here to (max_k, max_v) since SGLang's MHATokenToKVPool
        # sizes one slot per layer). See tkv.runtime.calibration.
        from tkv.runtime.calibration import resolve_declared_tkv_bits

        return resolve_declared_tkv_bits()

    def __init__(
        self,
        size: int,
        page_size: int,
        dtype: torch.dtype,
        head_num: int,
        head_dim: int,
        layer_num: int,
        device: str,
        enable_memory_saver: bool,
        num_q_heads: int | None = None,
        v_head_dim: int | None = None,
        start_layer: int | None = None,
        end_layer: int | None = None,
        enable_alt_stream: bool = True,
        enable_kv_cache_copy: bool = False,
        k_bits: int | None = None,
        v_bits: int | None = None,
        kv_layer_ids: list[int] | None = None,
        mtp_block_ms: list[int] | None = None,
        tkv_bypass: bool = False,
        recent_ring: Any = None,
        sliding_window: int | None = None,
        draft_head: bool = False,
        page_major: bool = True,
        **_unused: Any,
    ) -> None:
        self.sliding_window = int(sliding_window) if sliding_window else None
        # A draft worker's one-block tower (MTP / EAGLE head): its layer id is
        # SGLang's ``0``, not a target layer, so its calibration is the store's
        # draft-head table, resolved in ``_create_buffers``.
        self._draft_head = bool(draft_head)
        self._page_major = page_major
        # tkv-bypass bypass: uncompressed bf16 KV plane, no codec / no
        # calibration / no bit-width packing. Set before super().__init__
        # (parent runs _create_buffers, which branches on this) and before
        # _bits_from_env (skipped — bf16 has no TKV_BITS).
        self._tkv_bypass = bool(tkv_bypass)
        # The recent ring's plan (booked by the pool factory), allocated in
        # ``_create_buffers`` ahead of the warm-tune that reads it.
        self._ring_plan = recent_ring
        self.recent_ring = None
        # Speculative verify tile widths to pre-compile at warm-tune
        # (warmup_autotune, from the backend); else the first verify JITs on
        # the hot path, maybe under CUDA-graph capture.
        self._mtp_block_ms = [int(m) for m in (mtp_block_ms or []) if int(m) > 1]
        # KV is allocated ONLY for layers that actually use the paged cache.
        # On a dense model that's every layer in [start, end). On a hybrid
        # GDN/Mamba model (e.g. Qwen3.5) only the full-attention layers do —
        # the linear/GDN layers keep recurrent state in a separate mamba
        # pool. ``kv_layer_ids`` is the list of ABSOLUTE layer ids with KV
        # (full-attention layers); when None we fall back to the contiguous
        # range (dense). We allocate len(kv_layer_ids) slabs and map every
        # absolute layer_id → its compact slab index, so no KV memory is
        # spent on phantom GDN-layer slabs.
        _start = 0 if start_layer is None else int(start_layer)
        _end = (_start + int(layer_num)) if end_layer is None else int(end_layer)
        if kv_layer_ids is None:
            self._kv_layer_ids = list(range(_start, _end))
        else:
            self._kv_layer_ids = sorted(i for i in kv_layer_ids if _start <= i < _end)
        self._local_of: dict[int, int] = {lid: i for i, lid in enumerate(self._kv_layer_ids)}
        # Effective number of KV slabs (compacted). Overrides the caller's
        # layer_num, which counts ALL layers.
        kv_layer_num = len(self._kv_layer_ids)
        if self._tkv_bypass:
            # No packed widths in bypass mode; nominal 16 for the
            # layout-query upper bound (unused by the bf16 allocation path).
            env_k = env_v = 16
        else:
            env_k, env_v = self._bits_from_env()
        self._k_bits = int(k_bits) if k_bits is not None else env_k
        self._v_bits = int(v_bits) if v_bits is not None else env_v
        # ``_k_bits`` / ``_v_bits`` are the MAX (declared) widths — the
        # layout-query upper bound and the value smart-mix collapses to
        # for sizing-uniform consumers. Genuine per-layer ``(k, v)`` is
        # resolved in ``_create_buffers`` (needs ``layer_num`` /
        # ``start_layer`` from the parent ``__init__``). ``_explicit_bits``
        # is set when the caller passed bits directly (forces uniform);
        # otherwise per-layer comes from ``TKV_BITS`` (int=uniform,
        # float=smart-mix bundle), mirroring the vLLM backend.
        self._explicit_bits: tuple[int, int] | None = (
            (self._k_bits, self._v_bits) if (k_bits is not None or v_bits is not None) else None
        )
        # ``_layer_bits[local_id]`` = (k, v) for absolute layer
        # ``start_layer + local_id``; ``_slot_bytes_per_layer[local_id]``
        # the matching packed slab size. Both filled in ``_create_buffers``.
        self._layer_bits: list[tuple[int, int]] = []
        self._slot_bytes_per_layer: list[int] = []
        # Lazy per-layer Cores; built on first ``set_kv_buffer`` call so
        # we can read num_heads / scale off the layer struct.
        self._cores: dict[int, Any] = {}
        # Computed in ``_create_buffers`` (called by parent ``__init__``):
        # the MAX slot size across layers, for callers that need a single
        # scalar. Real allocation is per-layer via ``_slot_bytes_per_layer``.
        self._slot_bytes: int | None = None
        # ``_ops_per_layer[local_id]`` is the codec for absolute layer
        # ``start_layer + local_id``. Each layer gets its own
        # :class:`TkvCodec` so per-layer calibration (centroids +
        # per-channel scales) AND per-layer bit widths can be applied
        # independently — the vLLM backend has the same shape, with one
        # ``TkvCodec`` per ``TkvAttentionImpl``. ``_ops`` aliases
        # ``_ops_per_layer[0]`` for callers that don't pass a layer id;
        # with mixed per-layer bits the packed dims differ per layer, so
        # per-layer offsets MUST go through ``_layout_offsets(local_id)``.
        self._ops_per_layer: list[_TQOps] = []
        self._ops: _TQOps | None = None
        # Speculative decoding: the parent sets enable_kv_cache_copy=True
        # whenever a --speculative-algorithm is configured, and the spec
        # worker calls ``move_kv_cache`` to duplicate verified KV slots.
        # The parent's tiled copy assumes separate K/V buffers and a
        # uniform per-layer stride; ours is a single uint8 slab per layer
        # with per-layer (mixed-bits) sizes. We override ``move_kv_cache``
        # with a per-layer whole-slot copy (correct for any slot size) so
        # we accept enable_kv_cache_copy=True without the tiled config.
        self._enable_kv_cache_copy = bool(enable_kv_cache_copy)
        # Real query-head count (per rank): warmup_autotune compiles decode
        # kernels at this GQA ratio. Falls back to the KV-head count when
        # omitted.
        self.q_head_num = int(num_q_heads) if num_q_heads else head_num
        super().__init__(
            size=size,
            page_size=page_size,
            dtype=dtype,
            head_num=head_num,
            head_dim=head_dim,
            layer_num=kv_layer_num,
            device=device,
            enable_memory_saver=enable_memory_saver,
            v_head_dim=v_head_dim,
            start_layer=start_layer,
            end_layer=end_layer,
            enable_alt_stream=enable_alt_stream,
            enable_kv_cache_copy=enable_kv_cache_copy,
        )

    # ── Buffer allocation ────────────────────────────────────────────

    def _create_buffers(self) -> None:
        "Allocate per-layer KV slabs and build their codec operations."
        if self._tkv_bypass:
            self._create_bypass_slot_buffers()
            return
        k_nc = tkv_flags().k_nc
        from tkv.integrations.sglang import get_calibration

        calib = get_calibration()
        # A draft tower is served as the store's draft head: the head's inline
        # calibration (matched by its pattern) at its alias layer's widths.
        head = calib.draft_head_spec() if (calib is not None and self._draft_head) else None
        bit_ids = (
            [int(head["alias_to_layer"])] * len(self._kv_layer_ids)
            if head is not None
            else self._kv_layer_ids
        )

        # Resolve genuine per-layer (k, v) widths. Uniform when bits were
        # passed explicitly or TKV_BITS is an int; per-layer from the
        # calibration bundle for smart-mix (float TKV_BITS) — the same
        # single-source resolution the vLLM backend uses. Each layer gets
        # its own slot size: MHATokenToKVPool already stores one buffer
        # per layer, so heterogeneous widths cost nothing structurally.
        if self._explicit_bits is not None:
            self._layer_bits = [self._explicit_bits] * self.layer_num
        else:
            from tkv.runtime.calibration import resolve_per_layer_tkv_bits

            # Resolve bits for the ACTUAL (possibly non-contiguous) KV
            # layer ids — the bundle keys per-layer bits by absolute id.
            self._layer_bits = resolve_per_layer_tkv_bits(len(bit_ids), layer_ids=bit_ids)

        # Pull the cached calibration bundle (None when no env var or no
        # file). Per-layer apply happens in the loop below; doing it
        # here in the pool — instead of in the backend's ``_get_core`` —
        # ensures ``set_kv_buffer`` writes from SGLang's internal hooks
        # (radix cache, KV migration) also see calibrated centroids.
        #
        # Calibration is applied to each layer's codec ops before any
        # Core is built. A Core snapshots its scaled rotation matrices at
        # build time, so applying calibration afterward freezes the Core
        # with identity prescales → degenerate decode. Safe here: applied
        # at pool construction, before warmup and before any Core exists.
        from tkv.runtime.calibration import apply_calibration_to_ops

        if calib is not None:
            from tkv.integrations.sglang._oscar_shard import declare_oscar_head_shard

            declare_oscar_head_shard(self.head_num)

        self._ops_per_layer = []
        self._slot_bytes_per_layer = []
        for local_id in range(self.layer_num):
            k_bw, v_bw = self._layer_bits[local_id]
            bw = k_bw  # codec's "bit_width" default; per-side overrides below
            layer_ops = _TQOps(
                head_dim=self.head_dim,
                bit_width=bw,
                k_bit_width=k_bw if k_bw != bw else None,
                v_bit_width=v_bw if v_bw != bw else None,
                device="cpu",
                k_norm_correction=k_nc,
            )
            if calib is not None:
                layer_idx = self._kv_layer_ids[local_id]
                # apply_calibration_to_ops returns one of three states:
                #   "applied"        — codec updated from bundle.
                #   "skip_hetero_dim" — Gemma-4-style: bundle entry's
                #                       head_dim doesn't match this codec.
                #                       Default codebook stays.
                #   "missing"        — no entry. Default codebook stays.
                # The vLLM backend boot-fails on "missing"; this pool
                # tolerates it (KV-sharing layers may legitimately have
                # no entry — and smart-mix layers absent from the bundle
                # fall back to max-bits sizing).
                apply_calibration_to_ops(
                    calib,
                    layer_idx,
                    layer_ops,
                    k_bw=k_bw,
                    v_bw=v_bw,
                    head_size=self.head_dim,
                    layer_name=head["pattern"] if head is not None else None,
                )
            self._ops_per_layer.append(layer_ops)
            self._slot_bytes_per_layer.append(
                slot_bytes(
                    num_kv_heads=self.head_num,
                    head_dim=self.head_dim,
                    k_bits=k_bw,
                    v_bits=v_bw,
                    # tkv.runtime.layout.page_layout at this pool's page size:
                    # page-tail slots for paged pools, row slots at 1.
                    page_size=self.page_size,
                )
            )
        # Layout-query alias for callers that don't pass a layer id. With
        # mixed per-layer bits the packed dims differ per layer, so the
        # real offsets MUST go through ``_layout_offsets(local_id)``.
        self._ops = self._ops_per_layer[0]
        # Single-scalar view = the MAX slot size across layers; real
        # allocation is per-layer via ``_slot_bytes_per_layer``.
        self._slot_bytes = max(self._slot_bytes_per_layer)
        # The attend kernels expect a PAGE-MAJOR paged-cache shape
        # ``(num_pages, page_size, slot_bytes)``; the block table maps a
        # logical (seq, page) to a physical page id on axis 0 and the
        # within-page token offset on axis 1. Every kernel reads
        # ``stride(0)`` (page) / ``stride(1)`` (slot) directly off this
        # tensor, so allocating page-major is the whole lift — the codec
        # and CUDA layer are already page-agnostic (this mirrors the vLLM
        # backend's ``(num_blocks, block_size, total_bytes)`` cache).
        #
        # page_size == 1 is SGLang's token-level default and collapses to
        # ``(num_slots, 1, slot_bytes)`` — one physical page per token.
        # page_size > 1 packs ``page_size`` tokens per page:
        # the compress WRITE is unchanged (``out_cache_loc`` is a flat
        # physical token slot ``page*page_size + offset`` and lands on
        # element ``[page, offset]`` of the contiguous slab), while the
        # decode / MTP-verify / decompress READS follow the page-id block
        # table (see ``_metadata.req_to_page_block_table``).
        if self.page_size not in _SUPPORTED_TKV_PAGE_SIZES:
            raise NotImplementedError(
                f"TkvPool supports page_size in "
                f"{sorted(_SUPPORTED_TKV_PAGE_SIZES)} (got {self.page_size}). "
                f"page_size>1 uses the page-major codec cache + a page-id "
                f"block table; unlisted sizes are untested against the "
                f"autotune buckets and the mamba-interval alignment."
            )
        # Physical page count: enough pages to cover the parent's
        # ``size + page_size`` token slots (slot 0 reserved for padded
        # writes). ``num_pages * page_size >= size + page_size``, so every
        # flat physical token slot the allocator can hand out is backed.
        num_slots = self.size + self.page_size
        num_pages = (num_slots + self.page_size - 1) // self.page_size
        with self.memory_saver_adapter.region(GPU_MEMORY_TYPE_KV_CACHE):
            with (
                torch.cuda.use_mem_pool(self.custom_mem_pool)
                if self.enable_custom_mem_pool
                else nullcontext()
            ):
                from tkv.runtime.kv_pool import PageMajorPoolPlan, page_major_supported

                layers = tuple(zip(self._kv_layer_ids, self._slot_bytes_per_layer, strict=True))
                self._pool_plan = PageMajorPoolPlan(layers, self.page_size, num_pages)
                shapes = self._pool_plan.shapes
                if self._page_major and page_major_supported(shapes, torch.uint8):
                    self.kv_buffer = list(self._pool_plan.allocate(device=self.device).values())
                else:
                    self.kv_buffer = [
                        torch.zeros(shape, device=self.device, dtype=torch.uint8)
                        for shape in shapes
                    ]
        # Parent code reaches for ``self.k_buffer`` / ``self.v_buffer`` in
        # ``get_kv_size_bytes``-ish helpers; alias to our unified buffer
        # so casual reads don't crash. Anything that *writes* through
        # these will corrupt — which is why we override every set/get
        # method below.
        self.k_buffer = self.kv_buffer
        self.v_buffer = self.kv_buffer
        # data_ptrs / data_strides are read by ``_finalize_allocation_log``
        # for sanity checks. Our :meth:`move_kv_cache` override copies via
        # the per-layer tensors directly (not these pointers), so they
        # don't need to match the parent's tiled-kernel layout.
        self.data_ptrs = torch.tensor(
            [b.data_ptr() for b in self.kv_buffer],
            dtype=torch.uint64,
            device=self.device,
        )
        self.data_strides = torch.tensor(
            [int(np.prod(b.shape[1:]) * b.dtype.itemsize) for b in self.kv_buffer],
            device=self.device,
        )

        if self._ring_plan is not None:
            self.recent_ring = self._ring_plan.allocate(
                device=self.device, page_size=self.page_size
            )
        # Front-load the decode-splits autotune for every distinct per-layer
        # (k_bw, v_bw) NOW — eager, before SGLang's warmup forward / CUDA-graph
        # capture / the serving watchdog. A hetero smart-mix bundle otherwise
        # storms the lazy per-first-decode sweep during warmup and trips
        # --watchdog-timeout. Best-effort; never fatal.
        # The decode warm runs from the backend (TkvAttnBackend.__init__), once
        # it has folded o_proj: the fold is part of the kernel a folded layer
        # serves, so a warm from here tuned a fingerprint serving never looks
        # up, and the first decode swept the served one during capture.

    def _create_bypass_slot_buffers(self) -> None:
        "Allocate per-layer KV buffers in the engine's native slot format."
        from tkv.runtime.bypass_slot import bypass_kv_slot

        slot = bypass_kv_slot()
        slot_elems = slot.cache_last_dim(self.head_num, self.head_dim)
        slot_nbytes = slot.slot_bytes(self.head_num, self.head_dim)
        # No per-layer codec state; ``_ops`` stays None (guards any codec
        # caller). Keep the parallel bookkeeping lists filled so indexers
        # (logging, cell-size mirror) don't trip. Slot "bytes" stays in
        # BYTES (bf16 → 2 bytes/elem) for data_strides / footprint logging.
        self._layer_bits = [(self._k_bits, self._v_bits)] * self.layer_num
        self._ops_per_layer = []
        self._ops = None
        self._slot_bytes_per_layer = [slot_nbytes] * self.layer_num
        self._slot_bytes = slot_nbytes

        if self.page_size not in _SUPPORTED_TKV_PAGE_SIZES:
            raise NotImplementedError(
                f"TkvPool(tkv-bypass) supports page_size in "
                f"{sorted(_SUPPORTED_TKV_PAGE_SIZES)} (got {self.page_size})."
            )
        num_slots = self.size + self.page_size
        num_pages = (num_slots + self.page_size - 1) // self.page_size
        with self.memory_saver_adapter.region(GPU_MEMORY_TYPE_KV_CACHE):
            with (
                torch.cuda.use_mem_pool(self.custom_mem_pool)
                if self.enable_custom_mem_pool
                else nullcontext()
            ):
                # One native slot per token per layer. A flat physical token
                # slot ``n`` maps to element ``[n // page_size, n % page_size]``
                # (page-major, page_size==1 collapses to one page per token).
                self.kv_buffer = [
                    torch.zeros(
                        (num_pages, self.page_size, slot_elems),
                        dtype=slot.cache_dtype,
                        device=self.device,
                    )
                    for _ in range(self.layer_num)
                ]
        self.k_buffer = self.kv_buffer
        self.v_buffer = self.kv_buffer
        self.data_ptrs = torch.tensor(
            [b.data_ptr() for b in self.kv_buffer],
            dtype=torch.uint64,
            device=self.device,
        )
        self.data_strides = torch.tensor(
            [int(np.prod(b.shape[1:]) * b.dtype.itemsize) for b in self.kv_buffer],
            device=self.device,
        )
        logger.info(
            "TKV/SGLang tkv-bypass pool: %d layer(s) × (%d pages, page_size=%d, "
            "%d B/slot, native slot %s) = %.2f GiB KV",
            self.layer_num,
            num_pages,
            self.page_size,
            slot_nbytes,
            slot.element_format,
            self.get_kv_size_bytes() / (1024**3),
        )
        # No codec kernels to front-load: the bypass split-K decode
        # autotunes lazily (num_splits=None) on the first decode. tkv-bypass
        # runs are validated eager; enable a warm pass before CUDA-graph
        # capture if a captured tkv-bypass config is later productionized.

    def warmup_autotune(self, folded_layers: set[int] | frozenset[int] = frozenset()) -> None:
        "Eagerly warm decode autotuning for served full-attention layers."
        if not tkv_flags().autotune_splits or getattr(self, "_warmed", False):
            return
        if self.sliding_window is not None:
            # The tuning cores below serve full attention, and the window is
            # part of a decode's table fingerprint: sweeping them would time
            # a kernel no windowed layer runs.
            return
        self._warmed = True
        try:
            from tkv.runtime.autotune import WarmLayerSpec, warm_autotune_layers
        except Exception as e:  # pragma: no cover - import guard
            logger.warning("TKV warm-autotune unavailable: %s", e)
            return
        # num_heads must be the real query-head count: the decode .so name
        # encodes the gqa ratio, so warming with the KV count compiles
        # kernels serving never loads and the real ones JIT under
        # CUDA-graph capture → hang.
        q_heads = getattr(self, "q_head_num", self.head_num)
        ring = getattr(self, "recent_ring", None)
        specs = [
            WarmLayerSpec(
                k_bw=self._layer_bits[i][0],
                v_bw=self._layer_bits[i][1],
                ops=self._ops_per_layer[i],
                layout_offsets=self._layout_offsets(i),
                kv_cache=self.kv_buffer[i],
                head_size=self.head_dim,
                num_kv_heads=self.head_num,
                num_heads=q_heads,
                ring=None if ring is None else ring.layers.get(self._kv_layer_ids[i]),
                o_proj_folded=self._kv_layer_ids[i] in folded_layers,
            )
            for i in range(self.layer_num)
        ]
        try:
            warm_autotune_layers(
                specs,
                device=self.device,
                label="sglang-pool",
                mtp_block_ms=self._mtp_block_ms or None,
            )
        except Exception as e:
            logger.warning("TKV warm-autotune sweep failed: %s", e)

    def _init_kv_copy_and_warmup(self) -> None:
        "Skip the parent's KV-copy initialization and warmup."
        self._kv_copy_config = None

    def move_kv_cache(self, tgt_loc: torch.Tensor, src_loc: torch.Tensor) -> None:
        "Copy KV slots from source locations to target locations across layers."
        from tkv.kernels.cuda_compress_store import slot_section

        _ring_invalidate(self, tgt_loc)
        for local_id, buf in enumerate(self.kv_buffer):
            norm_stride = self._norm_stride(local_id)
            ps = buf.shape[1]
            tp, te = tgt_loc // ps, tgt_loc % ps
            sp, se = src_loc // ps, src_loc % ps
            if not norm_stride:
                buf[tp, te] = buf[sp, se]
                continue
            code = buf.shape[-1] - norm_stride
            for off, nbytes, norm in ((0, code, False), (ps * code, norm_stride, True)):
                # A strided view of the slab (no copy): index it in place.
                sec = slot_section(buf, off, nbytes, norm_stride, norm)
                sec[tp, te] = sec[sp, se]

    def get_cpu_copy(self, indices: torch.Tensor, mamba_indices: Any = None) -> list:
        "Copy selected KV tokens to host memory, one entry per layer."
        torch.cuda.synchronize()
        out = []
        for local_id, buf in enumerate(self.kv_buffer):
            parts = gather_tokens(buf, self._norm_stride(local_id), indices)
            out.append([[p.to("cpu", non_blocking=True) for p in parts]])
        torch.cuda.synchronize()
        return out

    def load_cpu_copy(
        self, kv_cache_cpu: list, indices: torch.Tensor, mamba_indices: Any = None
    ) -> None:
        """Restore a :meth:`get_cpu_copy` result into the slots ``indices``."""
        torch.cuda.synchronize()
        _ring_invalidate(self, indices)
        for local_id, buf in enumerate(self.kv_buffer):
            scatter_tokens(buf, self._norm_stride(local_id), indices, kv_cache_cpu[local_id][0])
        torch.cuda.synchronize()

    def _norm_stride(self, local_id: int) -> int:
        "Return norm-tail bytes per token for the layer's slab."
        from tkv.runtime.layout import page_layout

        if self._tkv_bypass:
            return 0

        k, v = self._layer_bits[local_id]
        return page_layout(self.head_num, self.head_dim, [(k, v)], self.page_size).norm_stride

    def get_kv_size_bytes(self) -> int:
        """Return total bytes across all per-layer buffers."""
        return sum(int(b.nbytes) for b in self.kv_buffer)

    def holds(self, layer_id: int) -> bool:
        """Whether ``layer_id`` has a slab here."""
        return layer_id in self._local_of

    def pool_for(self, layer_id: int) -> TkvPool:
        "Return the pool holding the specified layer."
        return self

    # ── Read / write hooks ───────────────────────────────────────────
    #
    # SGLang's stock attention backends call ``set_kv_buffer`` /
    # ``get_*_buffer`` inside their forward path. Our backend bypasses
    # these — it calls ``TKVCore.compress_store`` and
    # ``TKVCore.attend_step`` directly with the raw uint8 buffer. We
    # still implement the hooks because internal SGLang machinery
    # (radix cache, prefix sharing, KV migration) may call them; the
    # implementations route through the same Core so the layout stays
    # consistent regardless of caller.

    def set_kv_buffer(
        self,
        layer: Any,
        loc: Any,  # torch.Tensor, or sglang KVWriteLoc wrapping (loc, swa_loc)
        cache_k: torch.Tensor,
        cache_v: torch.Tensor,
        k_scale: float | None = None,  # unused: codec absorbs scale
        v_scale: float | None = None,  # unused
        layer_id_override: int | None = None,
    ) -> None:
        # Recent sglang wraps the write target in a KVWriteLoc dataclass
        # (loc, swa_loc). Our main backend bypasses set_kv_buffer, but the
        # stock flashinfer backend the DFlash draft worker uses passes the
        # wrapper here; unwrap to the full-pool loc tensor compress_store
        # expects, else `slot_mapping[:N]` raises
        # "TypeError: 'KVWriteLoc' object is not subscriptable".
        if not isinstance(loc, torch.Tensor):
            if _unwrap_write_loc is not None:
                loc, _ = _unwrap_write_loc(loc)
            else:
                # sglang's unwrap_write_loc helper is absent (renamed/moved in
                # this build). Duck-type the KVWriteLoc dataclass directly — it
                # carries the full-pool write target in ``.loc`` — so we never
                # silently forward the wrapper into compress_store's
                # ``slot_mapping[:N]`` and raise "'KVWriteLoc' object is not
                # subscriptable". Falls back to ``loc`` unchanged for any other
                # non-tensor type (unhandleable).
                loc = getattr(loc, "loc", loc)
        layer_id = layer_id_override if layer_id_override is not None else layer.layer_id
        local_id = self._local_of[layer_id]
        core = self._get_core(layer)
        buf = self.kv_buffer[local_id]
        # This compress stages no ring rows; the slots it writes must not keep
        # rows naming their previous content.
        _ring_invalidate(self, loc)
        core.compress_store(cache_k, cache_v, buf, loc)

    def get_key_buffer(self, layer_id: int) -> torch.Tensor:
        return self.kv_buffer[self._local_of[layer_id]]

    def get_value_buffer(self, layer_id: int) -> torch.Tensor:
        return self.kv_buffer[self._local_of[layer_id]]

    def get_kv_buffer(self, layer_id: int):
        buf = self.kv_buffer[self._local_of[layer_id]]
        return buf, buf

    # ── Internals ────────────────────────────────────────────────────

    def _get_core(self, layer: Any):
        "Return the layer's core, building it on first use."
        lid = layer.layer_id
        core = self._cores.get(lid)
        if core is None:
            if self._tkv_bypass:
                # Compress-only hook (radix cache / KV migration) → raw
                # bf16 scatter. attend_step is never called on the pool's
                # core; the backend builds its own for attention.
                core = build_bf16_bypass_core(layer, self)
                self._cores[lid] = core
                return core
            from tkv.runtime.attention import TKVCore

            head_size = self.head_dim
            d_pad = padded_dim(head_size)
            num_heads = getattr(layer, "tp_q_head_num", self.head_num)
            scale = float(getattr(layer, "scaling", 1.0 / (head_size**0.5)))
            local_id = self._local_of[lid]
            k_bw, v_bw = self._layer_bits[local_id]
            core = TKVCore(
                ops=self._ops_per_layer[local_id],
                head_size=head_size,
                num_kv_heads=self.head_num,
                num_heads=num_heads,
                k_bits=k_bw,
                v_bits=v_bw,
                layout_offsets=self._layout_offsets(local_id),
                device=self.device,
                scale=scale,
                d_pad=d_pad,
            )
            self._cores[lid] = core
        return core

    def _layout_offsets(self, local_id: int = 0) -> tuple:
        "Return packed-code and norm offsets for the layer."
        from tkv.kernels.cuda_compress_store import fused_cs_layout

        H = self.head_num
        ops = self._ops_per_layer[local_id]
        k_pd = ops.k_packed_dim
        v_pd = ops.v_packed_dim
        layout = fused_cs_layout(H, k_pd, v_pd, page_size=self.page_size)
        return (
            layout["k_packed_off"],
            layout["k_norm_off"],
            layout["v_packed_off"],
            layout["v_norm_off"],
            k_pd,
            v_pd,
        )
