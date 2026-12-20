# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"vLLM integration for TKV attention."

from __future__ import annotations

import torch

from tkv import TkvCodec as TkvOps
from tkv.config import resolve_engine, tkv_flags
from tkv.core import padded_dim
from tkv.engine import build_core, refuse, refuse_layer
from tkv.integrations.vllm._adapter import boot_plan, engine_requests, impl_facts, init_facts
from tkv.integrations.vllm._impl_calibration import TkvCalibrationMixin
from tkv.integrations.vllm._impl_debug import TkvDebugMixin
from tkv.integrations.vllm._impl_layer_init import TkvLayerInitMixin
from tkv.integrations.vllm._impl_refusals import get_current_vllm_config_or_none
from tkv.integrations.vllm._layout_bytes import (
    TKV_NORM_BYTES,
    _tq_k_meta_bytes,
    _tq_v_meta_bytes,
)
from tkv.integrations.vllm._offsets import (
    _SENTINEL,
    _resolve_composite_offset_from_runner,
    get_layer_offset,
    layer_region,
)
from tkv.integrations.vllm._recent_ring import stage_for_forward
from tkv.integrations.vllm._spec_verify import spec_verify_width
from tkv.integrations.vllm._vllm_compat import (
    AttentionImpl,
    FlashAttentionMetadata,
    engine_places_kv_views,
    get_logger,
)
from tkv.integrations.vllm.bit_allocation import (
    _get_layer_bits,
    _get_tq_bit_width,
    per_layer_allocation_active,
)
from tkv.runtime.core_features import slopes_tensor

logger = get_logger(__name__)

__all__ = ["TkvAttentionImpl", "TKV_SEED"]

TKV_SEED = 42

# vLLM's memory-profiling dummy forward hands the backend a minimal KV
# cache (a couple of blocks) to measure peak activation memory. A real
# serving cache is always larger, so a block count at or below this
# threshold marks the profiling run, on which we skip the heavy
# decompress+attend path. Keep this comfortably below any real cache.
_PROFILING_MAX_BLOCKS = 2


class TkvAttentionImpl(
    TkvCalibrationMixin,
    TkvLayerInitMixin,
    TkvDebugMixin,
    AttentionImpl[FlashAttentionMetadata],
):
    "vLLM attention implementation backed by TKVCore."

    def __init__(
        self,
        num_heads,
        head_size,
        scale,
        num_kv_heads=None,
        alibi_slopes=None,
        sliding_window=None,
        kv_cache_dtype="tq4",
        logits_soft_cap=None,
        attn_type="decoder",
        kv_sharing_target_layer_name=None,
        **kwargs,
    ):
        # MLA guard: this GQA-shaped impl can be invoked on an MLA layer
        # if the plugin's selector hook was bypassed (the MLA backend
        # has different cache geometry — single shared-KV vector per
        # token vs. separate K/V). Refuse loudly rather than silently
        # producing wrong outputs. Detection rule lives in
        # ``tkv.runtime.mla.detect_mla_geometry`` (single source of truth).
        from tkv.runtime.mla import detect_mla_geometry

        if detect_mla_geometry(kwargs.get("kv_lora_rank"), kwargs.get("qk_rope_head_dim", 0)):
            raise NotImplementedError(
                "TKV GQA backend invoked on an MLA layer. The plugin's "
                "get_attn_backend hook should have routed this layer to "
                "TkvMLA (when TKV_MLA_ENABLE=1) or to the stock "
                "MLA backend; reached TkvAttentionImpl.__init__ with "
                f"kv_lora_rank={kwargs.get('kv_lora_rank')}, "
                f"qk_rope_head_dim={kwargs.get('qk_rope_head_dim')}. "
                "Please file a bug."
            )
        # Features no kernel implements are refused here, before any state is
        # built, so a layer is never served as plain decoder attention.
        plan = boot_plan()
        refuse_layer(
            plan,
            init_facts(
                num_heads=num_heads,
                head_size=head_size,
                num_kv_heads=num_kv_heads,
                alibi_slopes=alibi_slopes,
                logits_soft_cap=logits_soft_cap,
                attn_type=attn_type,
                layer_idx=kwargs.get("_tq_layer_idx"),
            ),
            where="a vLLM attention layer",
        )
        vllm_config = get_current_vllm_config_or_none()
        refuse(plan, engine_requests(vllm_config))
        self.num_heads = num_heads
        self.head_size = head_size
        self.scale = float(scale)
        self.num_kv_heads = num_kv_heads or num_heads
        self.kv_cache_dtype = kv_cache_dtype

        # ── Attention sinks plumbing (gpt-oss / StreamingLLM) ─────────
        # vLLM's Attention forwards a ``sinks`` kwarg to the impl when
        # the wrapped model ships a learned per-head sink tensor (e.g.
        # gpt-oss's ``self_attn.sinks`` of shape [num_heads]). vLLM's
        # FLASH_ATTN / FLASHINFER / TRITON backends all honour this; if
        # tkv silently drops it, the softmax denominator is missing
        # the ``+ exp(sink - m)`` term and output quality degrades in a
        # way that looks like a codec bug.
        #
        # The kwarg arrives already TP-sharded (length ==
        # ``num_heads`` local-rank, matches self.num_heads here). We
        # cast to fp32 and store for later kernel calls. ``None`` is the
        # no-sink path.
        _sinks = kwargs.pop("sinks", None)
        if _sinks is not None:
            assert isinstance(_sinks, torch.Tensor), (
                f"TKV: `sinks` kwarg must be a torch.Tensor, got {type(_sinks).__name__}"
            )
            assert _sinks.shape[0] == self.num_heads, (
                f"TKV: `sinks` length {_sinks.shape[0]} != "
                f"num_heads (local) {self.num_heads}. Upstream TP "
                f"sharding may have changed; audit gpt_oss.py / the "
                f"wrapped model's sink plumbing."
            )
            # vLLM's gpt_oss.py constructs the ``sinks`` Parameter via
            # ``torch.empty(H_local)`` and only copies real weights LATER
            # via ``param.data.copy_(narrow_weight)``. An eager snapshot
            # here would capture uninitialised garbage. Hold the live
            # Parameter; materialise the fp32 cached copy on first
            # forward, by which time the weight-load has landed. See
            # :meth:`_materialize_attn_sink`.
            self._attn_sink_src = _sinks  # live Parameter reference
            self._attn_sink = None  # populated on first forward
            logger.info(
                "TKV: attention-sinks plumbing enabled "
                "(num_heads=%d, dtype=%s, live-ref held; "
                "fp32 cast deferred to first forward after weight-load)",
                self.num_heads,
                _sinks.dtype,
            )
            # ``vllm.logger.init_logger`` messages can be swallowed in
            # ``vllm serve`` depending on handler topology. Emit a
            # one-shot warning via stderr so the "sinks reached impl"
            # signal survives vLLM's logging config.
            cls = TkvAttentionImpl
            if not getattr(cls, "_sinks_first_arrival_logged", False):
                cls._sinks_first_arrival_logged = True
                import sys as _sys

                _layer_id = kwargs.get("_tq_layer_idx", None)
                print(
                    f"[TKV] sinks received at layer_id={_layer_id}, "
                    f"num_heads={self.num_heads}, "
                    f"dtype={_sinks.dtype}",
                    file=_sys.stderr,
                    flush=True,
                )
                logger.warning(
                    "[TKV] sinks received at layer_id=%s, num_heads=%d, dtype=%s",
                    _layer_id,
                    self.num_heads,
                    _sinks.dtype,
                )
        else:
            self._attn_sink_src = None
            self._attn_sink = None
        # Store (W, W); convert to (W-1, 0) at the FA call site to match
        # the vLLM FA-varlen convention. Some vLLM metadata code inspects
        # self.sliding_window and expects the symmetric form, so keep it.
        self.sliding_window = (sliding_window, sliding_window) if sliding_window else None
        self._sliding_window_scalar = sliding_window  # raw int or None
        self.logits_soft_cap = logits_soft_cap or 0.0
        self.kv_sharing_target_layer_name = kv_sharing_target_layer_name
        self.alibi_slopes = alibi_slopes

        # ── tkv-bypass bypass mode ───────────────────────────────────────
        # --kv-cache-dtype=tkv-bypass runs the SAME turbo split-K decode /
        # Turbo CuTeDSL prefill kernels over an uncompressed bf16 KV slab via
        # the shared BypassBf16Attend — no codec, no calibration, no
        # per-layer bit layout. Skip all the codec init below.
        from tkv.integrations.vllm.constants import is_bypass_cache_dtype

        if is_bypass_cache_dtype(kv_cache_dtype):
            from tkv.runtime.bypass_bf16 import BypassBf16Attend, mark_bypass_active

            # Record bypass mode process-globally so get_kv_cache_shape can
            # detect it at KV-cache reshape sites that thread neither the
            # kv_cache_spec nor the 'tkv-bypass' cache_dtype_str through
            # (dense-model path, see tkv.runtime.bypass_bf16).
            mark_bypass_active()
            self._bypass = BypassBf16Attend(
                num_heads=self.num_heads,
                num_kv_heads=self.num_kv_heads,
                head_dim=self.head_size,
                scale=self.scale,
                sliding_window=self._sliding_window_scalar or 0,
                softcap=self.logits_soft_cap,
                alibi_slopes=slopes_tensor(alibi_slopes),
            )
            return
        self._bypass = None

        bw = _get_tq_bit_width()
        # _tq_layer_idx is injected by the patched Attention.__init__ so
        # we can look up per-layer bits from the calibration bundle at
        # init time, before the codec and slot-layout math is frozen.
        _tq_layer_idx: int | None = kwargs.pop("_tq_layer_idx", None)
        # A per-layer allocation cannot be resolved without the index, and
        # _get_layer_bits(None) would quietly hand back the UNIFORM bits — the
        # codec + slot layout frozen below would then disagree with the
        # per-layer page the spec already sized. Refuse; do not adapt.
        if _tq_layer_idx is None and per_layer_allocation_active():
            raise RuntimeError(
                "TKV: a per-layer (mixed) bit allocation is loaded but the "
                "engine did not inject `_tq_layer_idx` into the attention "
                "impl. The engine image is stale: its patched Attention."
                "__init__ still gates the injection on the dead `tqkv` "
                "cache-dtype spelling instead of `tkv`. Rebuild / "
                "re-pin the engine image (docker/images.lock) — running on "
                "uniform bits here would silently mis-size the KV pages."
            )
        k_bw, v_bw = _get_layer_bits(_tq_layer_idx)
        # K and V can have asymmetric bit widths (e.g. K2/V4). The unified
        # decode/MTP/split-K kernels are templated on both independently.
        self._k_bw = k_bw
        self._v_bw = v_bw
        if _tq_layer_idx is not None:
            self._layer_idx = _tq_layer_idx  # set early; forward() won't overwrite

        # Allow K/V bit widths in [2, 8]. The codec is bit-width-agnostic
        # over this range (byte-aligned for 2/4/8, bitstream for 3/5/6/7);
        # see `tkv/core.py::packed_dim` and `tq_unpack.cuh`. Decode,
        # paged-cache, and the Turbo CuTeDSL prefill loader
        # (`tkv/kernels/loaders/tkv.py`) all handle the full [2, 8]
        # range. Byte-aligned widths (2/4/8) take dedicated fast paths;
        # bitstream widths (3/5/6/7) take the group-wise pre-shift
        # extract.
        if not (2 <= self._k_bw <= 8) or not (2 <= self._v_bw <= 8):
            raise ValueError(
                f"TKV supports K/V widths in [2, 8], got "
                f"k_bw={self._k_bw}, v_bw={self._v_bw} for layer "
                f"{_tq_layer_idx}. Allocation is the one "
                f"$TKV_CALIBRATION_FILE records for TKV_BITS."
            )

        # The verify route is config-gated, not shape-inferred: a small
        # prefill is structurally indistinguishable from a speculative verify
        # step, and would compile a per-prompt-length BLOCK_M variant. Any
        # configured speculative method (MTP, EAGLE, a draft model, n-gram,
        # suffix) verifies at one width, 1 + num_speculative_tokens, and a
        # request proposing fewer tokens is padded to it
        # (``tkv.runtime.verify_pad``), so one variant is compiled per engine.
        self._mtp_enabled = False
        self._mtp_block_m = 1
        _vc = get_current_vllm_config_or_none()
        _width = spec_verify_width(_vc)
        if _width > 1:
            self._mtp_enabled = True
            self._mtp_block_m = _width
        # K-side norm-correction (default on; opt-out with TKV_K_NC=0
        # for A/B comparison). When enabled, fused compress-store bakes
        # the ``1/||centroids[idx]||`` factor into the stored norm; every
        # dequant kernel then produces the renormalised reconstruction
        # with a single multiply (no L2 reduce on the hot path).
        k_nc = tkv_flags().k_nc
        # Load the calibration bundle metadata BEFORE the codec is built.
        TkvAttentionImpl._load_calibration_file()
        self._k_nc = k_nc
        if not k_nc:
            logger.info("TKV K-norm-correction disabled via TKV_K_NC=0")
        H = self.num_kv_heads
        self._d_pad = padded_dim(head_size)
        # Per-vector metadata byte counts (bit-independent constants).
        # NOTE: the norm-SECTION byte counts (padded widths) are NOT
        # computed here any more — see _rebuild_ops_and_bit_layout()'s
        # docstring for why they can only be computed once k_pd/v_pd
        # (and therefore the cumulative offsets fused_cs_layout pads
        # relative to) are known.
        self._v_meta_bytes = _tq_v_meta_bytes()  # 2 per V vector
        self._k_meta_bytes = _tq_k_meta_bytes()  # 2 per K vector
        # Build _ops + bit-dependent layout (packed dims, slot offsets,
        # _prefill_offsets, alignment asserts). Helper keeps everything
        # together so MTP / Eagle alias resolution in forward() can
        # rebuild atomically when the per-layer bits land — see
        # _rebuild_ops_and_bit_layout() and the call site at the alias
        # resolution block in forward().
        self._rebuild_ops_and_bit_layout(k_bw, v_bw)
        self._device_ready = False
        resolve_engine()  # validates TKV_ENGINE; every valid value means native
        self._engine = "cuda_standalone"
        self._tq_plan_cache_key = None

        # NOTE: do NOT default-reset self._layer_idx here. It is set
        # from kwargs["_tq_layer_idx"] (injected by the engine). A
        # blanket reset would force forward() to re-derive layer_idx via
        # extract_layer_index, which collides on
        # `mtp.layers.0.self_attn.attn` -> 0 and would run the MTP layer
        # with layer-0's bits/centroids. If _tq_layer_idx wasn't
        # injected, leave _layer_idx unset; the first forward() call
        # sets it from the `layer` param.

        # Composite-spec per-layer view state. Initialised here so the
        # uniform-bit code path (where the composite-view resolution
        # short-circuits to ``None``) cannot trip an AttributeError in
        # the data-ptr fast-path check at forward() time. The sentinel
        # pattern covers ``_composite_view``; this also covers
        # ``_composite_kv_data_ptr`` / ``_composite_slice`` defensively.
        self._composite_kv_data_ptr: int | None = None
        self._composite_slice: tuple[int, int] | None = None

        logger.info(
            "TKV %d-bit: hd=%d, %d kv_heads, %d bytes/tok, %.1fx, engine=%s",
            bw,
            head_size,
            H,
            self._total_bytes,
            (head_size * 2 * 2) / (self._k_pd + TKV_NORM_BYTES + self._v_pd + TKV_NORM_BYTES),
            self._engine,
        )

    def _rebuild_ops_and_bit_layout(self, k_bw: int, v_bw: int) -> None:
        "Rebuild codec operations and bit-dependent slot layout."
        self._k_bw = int(k_bw)
        self._v_bw = int(v_bw)
        bw = max(self._k_bw, self._v_bw)
        self._ops = TkvOps(
            head_dim=self.head_size,
            bit_width=bw,
            k_bit_width=self._k_bw if self._k_bw != bw else None,
            v_bit_width=self._v_bw if self._v_bw != bw else None,
            seed=TKV_SEED,
            device="cpu",
            k_norm_correction=self._k_nc,
        )
        H = self.num_kv_heads
        self._k_pd = self._ops.k_packed_dim
        self._v_pd = self._ops.v_packed_dim
        from tkv.kernels.cuda_compress_store import fused_cs_layout

        # Single source of truth for every section boundary — the exact
        # function the compress-store write kernel bakes its compile-time
        # section sizes from. Do NOT recompute any of these fields
        # independently (see this method's docstring).
        layout = fused_cs_layout(H, self._k_pd, self._v_pd, page_size=1)
        self._k_norm_off = layout["k_norm_off"]
        self._v_packed_off = layout["v_packed_off"]
        self._v_norm_off = layout["v_norm_off"]
        self._total_bytes = layout["total_bytes"]
        self._prefill_offsets = {
            "v_meta_bytes": self._v_meta_bytes,
            "k_norm_off": self._k_norm_off,
            "v_packed_off": self._v_packed_off,
            "v_norm_off": self._v_norm_off,
        }
        # V codes and the slot's end sit on 16-byte boundaries for every
        # shape (fused_cs_layout), which covers CuTeDSL's assumed_align=16 on
        # the K/V packed tensors (K codes start at 0). Norm sections are only
        # 4-byte aligned: they are read as bf16 (assumed_align=2) or as
        # head-pair words.
        assert self._v_packed_off % 16 == 0, (
            f"v_packed_off={self._v_packed_off} not 16-aligned (H={H}, k_pd={self._k_pd})"
        )
        assert self._total_bytes % 16 == 0, (
            f"total_bytes={self._total_bytes} not 16-aligned "
            f"(H={H}, k_pd={self._k_pd}, v_pd={self._v_pd})"
        )
        # Codec was just rebuilt on CPU; force the next _ensure_device
        # call to copy its tensors (k_signs, R_fwd/R_inv, etc.) to the
        # active device. _device_ready may not exist on first call from
        # __init__ — that's fine, __init__ sets it after this returns.
        if hasattr(self, "_device_ready"):
            self._device_ready = False
        # Invalidate TKVCore so the next _get_core() rebuilds it with
        # the new bit-derived layout_offsets (k_norm_off, v_packed_off,
        # v_norm_off, k_pd, v_pd) and the new k_bits / v_bits. Without
        # this, a Core built with the init-time max-bits-fallback K/V
        # would keep stale byte offsets into the per-layer composite
        # slot — the impl would then read/write packed bytes from the
        # wrong location, silently producing wrong-but-not-crashing
        # outputs at hetero-K (smart-mix) bundles where the alias /
        # bundle-resolved bits differ from the init-time fallback.
        # Mirrors the KV-sharing adoption invalidation in forward().
        # ``_core`` may not exist yet on the first call from __init__
        # (it's lazy-built in _get_core); setattr is a no-op rebind in
        # that case.
        self._core = None

    def _ensure_device(self, device):
        if self._device_ready:
            return
        for attr in (
            "k_signs1",
            "k_signs2",
            "v_signs1",
            "v_signs2",
            "k_centroids",
            "k_boundaries",
            "v_centroids",
            "v_boundaries",
            "k_R_inv",
            "k_R_fwd",
            "v_R_inv",
            "v_R_fwd",
            # Group-2 VQ codebooks (vq2 quantizer only; None and skipped
            # otherwise). Without this pair, ops.vq_k_centroids /
            # ops.vq_v_centroids stay CPU-resident past this eager
            # migration point, and DecodeAttend._ensure_init's own
            # ops.vq_k_centroids.to(device=...) becomes the FIRST real
            # CPU->GPU copy of that tensor -- which raises "Cannot copy
            # between CPU and CUDA tensors during CUDA graph capture
            # unless the CPU tensor is pinned" if _ensure_init's lazy
            # first call lands inside CUDAGraph FULL-mode capture (e.g.
            # --max-num-seqs 1, where decode is captured before any
            # other eager decode call has run). The scalar k_centroids /
            # v_centroids above never hit this because they're migrated
            # right here, unconditionally, before _ensure_init ever
            # runs -- vq_k_centroids/vq_v_centroids need the same
            # treatment, not a separate fix.
            "vq_k_centroids",
            "vq_v_centroids",
        ):
            t = getattr(self._ops, attr, None)
            if t is not None:
                setattr(self._ops, attr, t.to(device, non_blocking=True))

        # CPU copies of R_fwd are populated lazily in _apply_calibration_to_instance
        # when the layer is enrolled in online auto-calibration (file missing).

        self._device_ready = True

    def _materialize_attn_sink(self, device):
        "Materialize the fp32 attention-sink cache from its source parameter."
        if self._attn_sink_src is None:
            return  # no-sink fast path — zero cost
        if self._attn_sink is not None:
            # Already materialized; ensure it's on the right device
            # (rare — device can differ after a KV-sharing adoption).
            if self._attn_sink.device != device:
                self._attn_sink = self._attn_sink.to(device, non_blocking=True)
            return

        # First forward: snapshot the live Parameter to fp32,
        # contiguous, on the execution device. .detach() so autograd
        # cannot reach into vLLM's Parameter graph.
        src = self._attn_sink_src
        cached = src.detach().to(device=device, dtype=torch.float32, non_blocking=True).contiguous()

        # Defensive: weight-load ordering regression detection. A sink
        # tensor of literal zeros (``torch.empty`` on a reused page) or
        # NaN (freshly allocated page) means the model's weight_loader
        # ran AFTER TkvAttentionImpl's first forward — which would
        # silently degrade the model's output quality. Raise.
        if torch.isnan(cached).any():
            raise RuntimeError(
                f"TKV attention-sinks lifecycle bug: layer "
                f"{getattr(self, '_layer_name', '?')} "
                f"(layer_idx={getattr(self, '_layer_idx', '?')}) "
                f"sink Parameter contains NaN at first forward. The "
                f"vLLM weight_loader has not yet copied real weights "
                f"into the Parameter; tkv's first forward ran too "
                f"early."
            )
        if bool((cached.abs().sum() == 0).item()):
            raise RuntimeError(
                f"TKV attention-sinks lifecycle bug: layer "
                f"{getattr(self, '_layer_name', '?')} "
                f"(layer_idx={getattr(self, '_layer_idx', '?')}) "
                f"sink Parameter is all-zero at first forward. Real "
                f"gpt-oss sinks have per-layer mean in [1.0, 4.1] and "
                f"std in [0.4, 1.9]; all-zero typically means the "
                f"weight_loader has not yet copied real weights into "
                f"the Parameter (uninitialised torch.empty on a "
                f"reused zeroed page)."
            )

        self._attn_sink = cached
        logger.info(
            "TKV: attention-sinks materialized on first forward "
            "(layer=%s, num_heads=%d, src_dtype=%s, "
            "min=%.4f max=%.4f mean=%.4f std=%.4f)",
            getattr(self, "_layer_name", "?"),
            self.num_heads,
            src.dtype,
            float(cached.min()),
            float(cached.max()),
            float(cached.mean()),
            float(cached.std()) if cached.numel() > 1 else 0.0,
        )

    # ── TKVCore (engine-agnostic orchestrator) ──────────────────────────────

    def release_engine_kv(self) -> None:
        "Clear cached state derived from the engine's KV cache."
        core = getattr(self, "_core", None)
        if core is not None:
            core.release_kv_views()
        for attr in ("_composite_view", "_padded_slot_bytes", "_hybrid_review_active"):
            self.__dict__.pop(attr, None)
        self._composite_kv_data_ptr = None

    def _get_core(self, device):
        "Return the lazily constructed per-layer TKVCore."
        if getattr(self, "_core", None) is None:
            k_bw = getattr(self, "_k_bw", None) or _get_tq_bit_width()
            v_bw = getattr(self, "_v_bw", None) or _get_tq_bit_width()

            # The impl is the source of truth for the o_proj fold: the plugin's
            # fold hook may run BEFORE this Core is built (calibration apply
            # precedes _get_core on first forward), so the core mirrors it.
            self._core = build_core(
                boot_plan(),
                impl_facts(self),
                o_proj_folded=bool(getattr(self, "_o_proj_folded", False)),
                impl_or_adapter=self,
                ops=self._ops,
                head_size=self.head_size,
                num_kv_heads=self.num_kv_heads,
                num_heads=self.num_heads,
                k_bits=k_bw,
                v_bits=v_bw,
                # (k_packed_off, k_norm_off, v_packed_off, v_norm_off,
                #  k_packed_dim, v_packed_dim) — slot byte layout.
                layout_offsets=(
                    0,
                    self._k_norm_off,
                    self._v_packed_off,
                    self._v_norm_off,
                    self._k_pd,
                    self._v_pd,
                ),
                scale=self.scale,
                d_pad=self._d_pad,
                device=device,
                sliding_window=self._sliding_window_scalar,
                kv_sharing_owner=(
                    None
                    if self.kv_sharing_target_layer_name is None
                    else object()  # presence-only marker
                ),
                mtp_enabled=self._mtp_enabled,
                mtp_block_m=self._mtp_block_m,
            )
            # Surface the resolved engine name on backend (read by
            # callers that reference self._prefill_engine; also
            # informational).
            self._prefill_engine = self._core._engine_name
            # Eagerly build the rotation_state NOW, before any captured
            # forward can call rotate_q / rotate_output. The RotationState
            # constructor does CPU→GPU copies of the (small) rotation
            # matrices; doing that inside a CUDAGraph capture raises
            # ``Cannot copy between CPU and CUDA tensors during CUDA
            # graph capture unless the CPU tensor is pinned.`` Calling
            # it here — inside the eager _get_core() path — guarantees
            # the state is ready before vLLM starts its CG capture passes.
            self._core._build_rotation_state(device)
            from tkv.integrations.vllm._recent_ring import reattach

            reattach(self, self._core)
        return self._core

    # ``_ensure_one_time_init`` lives in :class:`TkvLayerInitMixin`
    # (``_impl_layer_init.py``) — split out to keep this module under
    # the repo's file-size ceiling. See that class's docstring.

    # ── Attention delegation ─────────────────────────────────────────────────
    # Per-engine attend wrappers live under ``tkv.runtime.attend.*`` and
    # are constructed in :meth:`_get_core` then dispatched through
    # :meth:`tkv.runtime.attention.TKVCore.attend_step`. Cache views
    # are produced by :meth:`TKVCore.cache_views` (memoised via
    # :class:`tkv.runtime.cache_views.CacheViewsCache`).

    # ── Forward ──────────────────────────────────────────────────────────────

    def _forward_bypass_bf16(self, query, key, value, kv_cache, attn_metadata, output):
        "Attend over an uncompressed bf16 KV cache using the bypass backend."
        if kv_cache.numel() == 0:
            return output.fill_(0)
        n = int(attn_metadata.num_actual_tokens)
        q = query.view(-1, self.num_heads, self.head_size)
        k = key.view(-1, self.num_kv_heads, self.head_size)
        v = value.view(-1, self.num_kv_heads, self.head_size)
        out = output.view(-1, self.num_heads, self.head_size)
        seq_lens = attn_metadata.seq_lens
        b = int(seq_lens.shape[0])
        # Host int from the builder (``CommonAttentionMetadata.max_seq_len``).
        max_seq_len = int(attn_metadata.max_seq_len)
        page_size = int(kv_cache.shape[1])
        # Fill the paged-KV CSR (_tq_indptr/_tq_indices/_tq_lpl) the split-K
        # decode / MTP-verify kernels read. The codec path does this inside its
        # decode attend wrapper (tkv.runtime.attend.decode_attend); the bypass path
        # dispatches the kernels directly, so it must fill the CSR itself — else
        # the buffers stay zero-initialised and decode attends over nothing.
        # Prefill (n != b) reads the block_table directly and ignores the CSR.
        # run_page_metadata_once stamps once per step (later layers reuse it).
        if n == b:
            from tkv.kernels.page_metadata import compute_page_metadata_cuda
            from tkv.runtime.page_metadata import run_page_metadata_once

            run_page_metadata_once(compute_page_metadata_cuda, attn_metadata, b, page_size)
        self._bypass.attend(
            q,
            kv_cache,
            k,
            v,
            out,
            slot_mapping=attn_metadata.slot_mapping,
            is_prefill=(n != b),
            num_tokens=n,
            batch_size=b,
            page_size=page_size,
            max_seq_len=max_seq_len,
            seq_lens=seq_lens,
            block_table=attn_metadata.block_table,
            cu_seqlens_q=attn_metadata.query_start_loc,
            indptr=attn_metadata._tq_indptr,
            indices=attn_metadata._tq_indices,
            last_page_len=attn_metadata._tq_lpl,
            causal=True,
        )
        return output

    def forward(
        self,
        layer,
        query,
        key,
        value,
        kv_cache,
        attn_metadata,
        output=None,
        output_scale=None,
        output_block_scale=None,
    ):
        "Run vLLM attention through TKVCore."
        assert output is not None
        if attn_metadata is None:
            return output.fill_(0)

        # vLLM >= 0.31 binds a [B, H, N, C] view; a TKV page is one head slot
        # wide (H == 1). See _offsets.squeeze_packed_head_dim.
        if kv_cache.dim() == 4 and kv_cache.shape[1] == 1:
            kv_cache = kv_cache.squeeze(1)

        if self._bypass is not None:
            return self._forward_bypass_bf16(query, key, value, kv_cache, attn_metadata, output)

        # ── Per-layer init (one-time) ────────────────────────────────
        # Layer-identity resolution + calibration apply + KV-sharing
        # owner-ops adoption — see _ensure_one_time_init's docstring.
        # Usually a no-op here: TkvAttentionBackend.on_kv_cache_initialized
        # already ran it for every warmable layer at boot, before this
        # forward() call ever happens.
        self._ensure_one_time_init(layer)

        self._ensure_device(query.device)

        # Attention-sinks lifecycle: materialize the fp32 cached copy
        # from the live Parameter reference on first forward. By now
        # vLLM's weight_loader has run and copied real weights into
        # the Parameter (torch.empty → actual values from safetensors).
        # No-op for layers without sinks. See ``_materialize_attn_sink``.
        self._materialize_attn_sink(query.device)
        num_actual_tokens = attn_metadata.num_actual_tokens

        if kv_cache.numel() == 0:
            return output.fill_(0)

        # ── vLLM dummy-run profiling guard ───────────────────────────
        # During memory profiling, vLLM runs a dummy forward to measure
        # peak activation memory. The TKV backend's first-time JIT
        # compilation + decompress buffer alloc create a transient spike
        # that's NOT representative of steady-state usage. The inflated
        # peak gets permanently subtracted from the KV cache budget,
        # negating the memory savings. Detect (minimal kv_cache) and
        # skip the heavy path — just store compressed KV and return.
        is_profiling = kv_cache.shape[0] <= _PROFILING_MAX_BLOCKS

        # ── Hybrid-KV padded-slot review ─────────────────────────────
        # When sliding-window layers (smaller slot_bytes) share a
        # physical tensor with full-attention layers (larger slot_bytes),
        # vLLM's _reshape_kv_cache_tensors gives each layer a .view()
        # that reshapes the narrowed prefix of raw storage. Two layers
        # sharing the same raw memory see it with different strides, so
        # a sliding layer's block N lands in the MIDDLE of a full layer's
        # block. Writes collide and cached blocks get clobbered. Fix:
        # re-view the full underlying storage using the PADDED slot
        # stride so all layers in the group agree on a uniform physical
        # block layout.
        if not hasattr(self, "_padded_slot_bytes"):
            nb, bs = kv_cache.shape[0], kv_cache.shape[1]
            raw_nbytes = kv_cache.untyped_storage().nbytes()
            padded = raw_nbytes // (nb * bs) if (nb * bs) > 0 else kv_cache.shape[2]
            self._padded_slot_bytes = max(padded, int(kv_cache.shape[2]))
            _disable_review = tkv_flags().disable_hybrid_review
            # A composite layer's cache is its own region of a shared
            # page-major tensor (_offsets.layer_region): the storage is the
            # whole composite, so its bytes-per-slot reads as "padded" without
            # being so. Never re-view it.
            _composite = get_layer_offset(getattr(self, "_layer_name", "") or "") is not None
            # An engine that places each layer's view itself (vLLM >= 0.31)
            # already strides it over the padded page; its storage is the
            # whole pool, so the storage-size reading below would re-view
            # every layer onto the pool's first bytes.
            self._hybrid_review_active = (
                not _disable_review
                and not _composite
                and not engine_places_kv_views()
                and self._padded_slot_bytes != int(kv_cache.shape[2])
            )
            if self._hybrid_review_active:
                logger.info(
                    "TKV layer %s: hybrid-KV padded slot stride detected "
                    "(view_slot=%d, raw_slot=%d). Re-viewing kv_cache.",
                    getattr(self, "_layer_name", "?"),
                    int(kv_cache.shape[2]),
                    self._padded_slot_bytes,
                )
            elif _disable_review and self._padded_slot_bytes != int(kv_cache.shape[2]):
                logger.warning(
                    "TKV layer %s: hybrid-KV review DISABLED via env, "
                    "view_slot=%d raw_slot=%d — cross-layer corruption "
                    "possible. Benchmark use only.",
                    getattr(self, "_layer_name", "?"),
                    int(kv_cache.shape[2]),
                    self._padded_slot_bytes,
                )
        if self._hybrid_review_active and get_layer_offset(self._layer_name) is not None:
            # Decided on the first forward (vLLM's profiling run), which can
            # precede the worker's offset publish; a composite layer is never
            # re-viewed (see above).
            self._hybrid_review_active = False
        if self._hybrid_review_active:
            nb, bs = kv_cache.shape[0], kv_cache.shape[1]
            psb = self._padded_slot_bytes
            base = torch.empty(0, dtype=kv_cache.dtype, device=kv_cache.device)
            base.set_(kv_cache.untyped_storage(), 0, (nb, bs, psb), (bs * psb, psb, 1))
            kv_cache = base

        # ── Composite-spec per-layer slice ───────────────────────────
        # When TkvFullAttentionSpec.merge() built a composite group
        # (heterogeneous K/V bit widths), all layers share ONE physical
        # ``kv_cache`` tensor whose last dim is the SUM of per-layer
        # slot bytes. Each layer reads its own ``(start, end)`` byte
        # range from the offset lookup and slices the cache.
        #
        # Fast path (second forward onward): the sliced TENSOR (not just the byte
        # range) is cached on the impl after the first forward and
        # reused thereafter. The KV cache buffer is allocated once at
        # ``initialize_kv_cache_tensors`` and bound to the layer for
        # the lifetime of the worker; its ``data_ptr()`` is stable.
        # Caching the strided view tensor keeps one Python-side
        # ``torch.Tensor.__getitem__`` allocation per layer out of every
        # decode step.
        #
        # Safety: we sanity-check on first forward that the cached
        # view's ``data_ptr()`` + size match what re-slicing the live
        # ``kv_cache`` would produce; on mismatch we fall back to
        # per-step slicing and log a warning. In practice the live
        # tensor never changes after bind so the cached view is
        # always valid; the check is paranoia for future-proofing.
        #
        # Runs AFTER the hybrid-review block: hybrid review reads the
        # untyped storage to detect padded slot strides; for composite
        # layouts the storage stride matches kv_cache.shape[2] so review
        # is a no-op, and the slice below produces the correct per-layer
        # view of the composite tensor.
        composite_view = getattr(self, "_composite_view", _SENTINEL)
        if composite_view is _SENTINEL:
            # First forward — resolve the byte range and build the
            # cached view. Try the module-global first (populated by
            # merge() in EngineCore + the worker hook); fall back to
            # walking forward-context state.
            offset = get_layer_offset(self._layer_name)
            if offset is None:
                offset = _resolve_composite_offset_from_runner(self._layer_name)
            if offset is None:
                self._composite_view = None
                self._composite_slice = None
                # Update the local variable so the fast-path block at the
                # bottom of this section is correctly skipped. Without
                # this assignment, ``composite_view`` remains ``_SENTINEL``
                # which is not ``None`` — the ``if composite_view is not None``
                # check below would then run the data-ptr fast path and
                # reference ``self._composite_kv_data_ptr``, which is only
                # initialised on the heterogeneous (composite-spec) path.
                composite_view = None
            else:
                start, end, _k_bw, _v_bw = offset
                self._composite_slice = (int(start), int(end))
                # Build and cache the strided view ONCE. Subsequent
                # forwards reuse this tensor object — no new
                # Tensor allocation, no Python-side __getitem__ cost.
                view = layer_region(kv_cache, start, end)
                self._composite_view = view
                self._composite_kv_data_ptr = int(kv_cache.data_ptr())
                # WARNING level so this lands in vllm-serve logs as
                # boot-time evidence that the per-layer slice wired up.
                logger.warning(
                    "TKV layer %s: composite-spec region [%d:%d] "
                    "(%d bytes/slot) of shared kv_cache (cached view).",
                    self._layer_name,
                    start,
                    end,
                    end - start,
                )
                composite_view = view
        if composite_view is not None:
            # Hot-path safety check: if the underlying KV buffer ever
            # migrates (would be a bug — vllm allocates once and binds
            # for the worker lifetime — but we don't want silent
            # corruption if it does), re-slice and update the cache.
            # ``data_ptr()`` is a single C++ call — cheaper than
            # __getitem__'s tensor allocation.
            if int(kv_cache.data_ptr()) != self._composite_kv_data_ptr:
                s, e = self._composite_slice
                composite_view = layer_region(kv_cache, s, e)
                self._composite_view = composite_view
                self._composite_kv_data_ptr = int(kv_cache.data_ptr())
                logger.warning(
                    "TKV layer %s: composite-spec underlying buffer "
                    "moved (data_ptr changed). Rebuilt cached view.",
                    self._layer_name,
                )
            kv_cache = composite_view

        # ── vLLM dummy-run early return ──────────────────────────────
        # We still need to compress (so the vLLM profiler measures the
        # right peak), but skip the full attend pipeline.
        if is_profiling:
            if self.kv_sharing_target_layer_name is None:
                self._get_core(key.device).compress_store(
                    key[:num_actual_tokens],
                    value[:num_actual_tokens],
                    kv_cache,
                    attn_metadata.slot_mapping,
                )
            return output.fill_(0)

        # ── Delegate the orchestration to TKVCore ───────────────────
        # A shared-KV layer receives only a query and its owner's cache.
        core = self._get_core(query.device)
        stage_for_forward(core, attn_metadata)
        result = core.forward(
            query,
            key,
            value,
            kv_cache,
            attn_metadata,
            output,
            num_actual_tokens,
        )

        return result
