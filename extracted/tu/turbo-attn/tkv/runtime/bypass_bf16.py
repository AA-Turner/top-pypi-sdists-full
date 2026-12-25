# SPDX-License-Identifier: Apache-2.0
"Engine-agnostic attention over an uncompressed paged KV cache."

from __future__ import annotations

import logging

import torch

from tkv.rel_bias import RelBias
from tkv.runtime._bypass_tuning import (  # noqa: F401 -- re-exported
    _BypassTuningCore,
    _BypassTuningWrapper,
    _table_covers_batches,
    _tuning_wrapper_for,
    bypass_sweep,
)
from tkv.runtime.bypass_slot import UNIFORM_16BIT, BypassKVSlot, bypass_kv_slot

logger = logging.getLogger(__name__)

# -- Process-global tkv-bypass mode flag ----------------------------------
# tkv-bypass (--kv-cache-dtype=tkv-bypass) is a WHOLE-RUN mode: every
# attention layer serves an uncompressed bf16 KV slab (no codec, no
# calibration). vLLM's KV-cache reshape path
# (``gpu/attn_utils.py::_reshape_kv_cache``) calls ``get_kv_cache_shape``
# on DENSE (non-hybrid) models WITHOUT threading the kv_cache_spec through
# AND with ``cache_dtype_str`` coerced to "auto" (our spec's kv_quant_mode
# is NONE) -- so neither the ``cache_dtype_str`` nor the ``spec.dtype``
# bypass discriminators fire, and the slot-shape math wrongly falls into
# the codec bit-width path (which demands TKV_BITS). Hybrid models (e.g.
# Qwen3.5) happen to hit a different reshape site that DOES pass the spec,
# masking the bug. A per-run global set at impl-construction time is the
# only signal available at every call site regardless of arch.
# ``TkvAttentionImpl`` sets it when it builds the bypass path;
# ``get_kv_cache_shape`` checks it first.
_BYPASS_MODE_ACTIVE = False
_BYPASS_CACHE_DTYPES = ("tkv-bypass", "tkv-bf16")


def mark_bypass_active() -> None:
    "Mark tkv-bypass / tkv-bf16 mode active for this process."
    global _BYPASS_MODE_ACTIVE
    _BYPASS_MODE_ACTIVE = True


def bypass_mode_active() -> bool:
    "Return whether tkv-bypass / tkv-bf16 mode is active."
    if _BYPASS_MODE_ACTIVE:
        return True
    try:
        from vllm.config import get_current_vllm_config

        cc = getattr(get_current_vllm_config(), "cache_config", None)
        if getattr(cc, "cache_dtype", None) in _BYPASS_CACHE_DTYPES:
            return True
    except Exception:
        pass
    return False


class BypassBf16Attend:
    "Scatter KV into a fused paged slab and attend using bypass loaders."

    def __init__(
        self,
        *,
        num_heads: int,
        num_kv_heads: int,
        head_dim: int,
        scale: float,
        sliding_window: int = 0,
        softcap: float = 0.0,
        alibi_slopes: torch.Tensor | None = None,
        attn_sink: torch.Tensor | None = None,
        slot: BypassKVSlot | None = None,
    ) -> None:
        self.slot = slot if slot is not None else bypass_kv_slot()
        if self.slot.element_format not in UNIFORM_16BIT or self.slot.v_aliases_k:
            raise NotImplementedError(
                "tkv-bypass attend serves a fused per-head [K|V] uniform 16-bit slot; "
                f"the engine declared element_format={self.slot.element_format!r} "
                f"v_aliases_k={self.slot.v_aliases_k}. A shared latent is served by "
                "tkv.runtime.bypass_latent_mqa.BypassLatentMqaAttend, which this "
                "per-head seam does not construct; reading the slot here would read "
                "it under this seam's element type."
            )
        self.num_heads = int(num_heads)
        self.num_kv_heads = int(num_kv_heads)
        self.head_dim = int(head_dim)
        self.scale = float(scale)
        self.sliding_window = int(sliding_window or 0)
        self.softcap = float(softcap or 0.0)
        self.alibi_slopes = alibi_slopes
        #: The layer's static per-head sink, fp32 ``(num_heads,)``; a call's own ``attn_sink``
        #: (``[num_heads]`` or per-token ``[T, num_heads]``) replaces it for that call.
        self.attn_sink = attn_sink
        #: The slab's element type, and therefore Q's and O's. A paged slab
        #: holds no byte saying which 16-bit type it is, so this declaration
        #: chooses the compiled arm and is what every tensor is checked against.
        self.elem_dtype = self.slot.cache_dtype
        k_region, v_region = self.slot.regions(self.num_kv_heads, self.head_dim)
        self._k_off = k_region.byte_offset
        self._v_off = v_region.byte_offset
        self._tuning_wrapper = None
        self._autotune_attempted = False
        self._picks_cache: dict[tuple[int, int], tuple] = {}
        #: Most split-K partial rows (``batch * (num_splits + 1)``) a decode
        #: launch may allocate, or ``None`` for no cap. An engine that sizes
        #: its decode scratch reserve from :meth:`decode_split_units_bound`
        #: sets this to the same number, and the launch refuses a pick above
        #: it rather than allocating past what the engine held free.
        self.split_units_cap: int | None = None

    def _decode_picks(self, kv_cache, batch: int, max_seq_len: int):
        "Resolve autotuned decode parameters, or return the fallback sentinel."
        if self.sliding_window > 0:
            return None, None, None, None
        # Keyed on the PICK batch, not the served one. Two batches that
        # resolve to the same pick must also share the moment they resolved
        # it: this cache is filled on first use and never invalidated, so a
        # batch whose first decode landed before the sweep would keep the
        # pre-sweep answer for the life of the process while a batch that
        # first decoded after it kept the table pick -- a batch-dependent
        # split count that the resolver-side pin cannot see, because the
        # divergence is in the cache key rather than in _select_picks.
        from tkv.runtime.autotune import decode_pick_batch

        ckey = (int(decode_pick_batch(batch)), int(max_seq_len))
        hit = self._picks_cache.get(ckey)
        if hit is not None:
            return hit
        picks = self._resolve_picks_uncached(kv_cache, batch, max_seq_len)
        self._picks_cache[ckey] = picks
        return picks

    def _resolve_picks_uncached(self, kv_cache, batch: int, max_seq_len: int):
        from tkv.config import tkv_flags
        from tkv.runtime._autotune_cache import (
            _AUTOTUNE_TABLES,
            _autotune_fingerprint,
            _load_cached_table,
            _save_cached_table,
            _stream_capturing,
            emit_provenance,
        )
        from tkv.runtime.autotune import _select_picks

        if not tkv_flags().autotune_splits:
            return None, None, None, None
        wrapper = _tuning_wrapper_for(self, kv_cache)
        fp = _autotune_fingerprint(wrapper, kv_cache)
        table = _AUTOTUNE_TABLES.get(fp)
        regime = "cache-hit" if table is not None else None
        resolution: dict | None = None
        if table is None:
            table = _load_cached_table(fp)
            if table is not None:
                _AUTOTUNE_TABLES[fp] = table
                regime = "cache-hit"
        if table is None and not self._autotune_attempted and not _stream_capturing():
            self._autotune_attempted = True
            from tkv.runtime._autotune_warm import _stamp_held_since

            sweep_state: dict = {"resolution": {}, "generation": 0, "regime": "swept"}
            table = self._sweep(wrapper, kv_cache, sweep_state)
            if table and not _table_covers_batches(table):
                # A table that tuned only ONE batch is worse than none:
                # _select_picks' nearest-batch lookup would serve that row
                # to every batch, including ones whose optimum is nowhere
                # near it. Discard and stay on the closed form.
                logger.warning(
                    "tkv-bypass decode autotune produced a degenerate table "
                    "(%d distinct batch rows); discarding and keeping the "
                    "closed-form fallback.",
                    len({b for b, _ in table}),
                )
                table = None
            if table:
                # Re-key: the sweep built the variants it timed, so the
                # compiled-kernel identity is knowable now even if it was
                # not at lookup.
                fp = _autotune_fingerprint(wrapper, kv_cache)
                _AUTOTUNE_TABLES[fp] = table
                _stamp_held_since(sweep_state["resolution"], sweep_state["generation"])
                _save_cached_table(
                    fp,
                    table,
                    resolution=sweep_state["resolution"],
                    generation=sweep_state["generation"],
                )
                regime, resolution = sweep_state["regime"], sweep_state["resolution"]
        if not table:
            return None, None, None, None
        # Every layer resolves its own table, so `once` collapses the emission
        # to one line per fingerprint the way the codec arm's per-fingerprint
        # loop already does.
        emit_provenance(fp, regime, table, resolution=resolution, once=True)
        _kind, splits, tile_tokens, lbmb, hpw = _select_picks(
            table,
            batch,
            batch * self.num_kv_heads,
            wrapper._num_sms,
            int(max_seq_len),
            H_kv=self.num_kv_heads,
        )
        # The row's heads per warp was timed with its splits and tile; dropping
        # it serves them on another body (the SIMT walk where the row is mma).
        return int(splits), int(tile_tokens), lbmb, hpw

    def decode_split_units_bound(
        self, kv_cache: torch.Tensor, *, max_batch: int, max_seq_len: int
    ) -> int | None:
        "Return the upper bound on decode split units."
        from tkv.runtime._bypass_split_bound import decode_split_units_bound as bound

        return bound(self, kv_cache, max_batch=max_batch, max_seq_len=max_seq_len)

    _sweep = staticmethod(bypass_sweep)

    @staticmethod
    def slot_width_elems(num_kv_heads: int, head_dim: int) -> int:
        "Return the number of slot elements per token."
        return bypass_kv_slot().cache_last_dim(num_kv_heads, head_dim)

    def fused_views(self, kv_cache: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Return ``(k_view, v_view)`` head-slices of the fused bf16 slab."""
        nb, page_size = int(kv_cache.shape[0]), int(kv_cache.shape[1])
        fused = kv_cache.view(nb, page_size, 2 * self.num_kv_heads, self.head_dim)
        return fused[:, :, : self.num_kv_heads, :], fused[:, :, self.num_kv_heads :, :]

    def scatter_kv(
        self,
        kv_cache: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        slot_mapping: torch.Tensor,
        *,
        num_tokens: int,
        skip_kv_write: bool = False,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        "Scatter new K/V into the fused slot and return its views."
        k_view, v_view = self.fused_views(kv_cache)
        n = int(num_tokens)
        if not skip_kv_write and n > 0 and k.dtype == v.dtype:
            from tkv.runtime.bypass_scatter import bypass_scatter, bypass_scatter_serves

            if bypass_scatter_serves(kv_cache, k, v):
                bypass_scatter(kv_cache, k, v, slot_mapping, n, self.num_kv_heads, self.head_dim)
                return k_view, v_view
        if not skip_kv_write and n > 0:
            page_size = int(kv_cache.shape[1])
            sm = slot_mapping[:n]
            page_ids = (sm // page_size).long()
            offsets = (sm % page_size).long()
            k_view.index_put_((page_ids, offsets), k[:n].to(kv_cache.dtype))
            v_view.index_put_((page_ids, offsets), v[:n].to(kv_cache.dtype))
        return k_view, v_view

    def _prescale_q(
        self,
        q: torch.Tensor,
        n: int,
        *,
        q_scratch_f32: torch.Tensor | None,
        q_scratch_io: torch.Tensor | None,
        q_prescaled: bool = False,
    ) -> torch.Tensor:
        "Scale the first n query rows and return them in the slot element type."
        if q_prescaled and q.dtype is self.elem_dtype:
            return q[:n]
        if q_scratch_f32 is not None and q_scratch_io is not None:
            if q_scratch_io.dtype is not self.elem_dtype:
                raise ValueError(
                    f"q prescale scratch is {q_scratch_io.dtype} but this slot is "
                    f"{self.elem_dtype}; the decode kernel takes Q in the slab's "
                    "element type."
                )
            numel = n * self.num_heads * self.head_dim
            qb = q_scratch_io[:numel].view(n, self.num_heads, self.head_dim)
            if q.dtype in (qb.dtype, torch.float32):
                # One launch: the elementwise multiply computes in f32 (the
                # opmath of a 16-bit input, the computation dtype of an f32
                # one) and rounds once into ``qb`` -- the bits of casting to
                # f32, multiplying and casting back, in a third of the
                # launches. (Another 16-bit input would round twice.)
                torch.mul(q[:n], self.scale, out=qb)
                return qb
            qf = q_scratch_f32[:numel].view(n, self.num_heads, self.head_dim)
            qf.copy_(q[:n])
            qf.mul_(self.scale)
            qb.copy_(qf)
            return qb
        return (q[:n].float() * self.scale).to(self.elem_dtype)

    def _score_mods(self, device: torch.device) -> dict:
        "Return launcher arguments for soft-cap and ALiBi settings."
        out: dict = {}
        if self.softcap:
            out["softcap"] = self.softcap
        if self.alibi_slopes is not None:
            if self.alibi_slopes.device != device or self.alibi_slopes.dtype != torch.float32:
                self.alibi_slopes = self.alibi_slopes.to(device=device, dtype=torch.float32)
            out["alibi_slopes"] = self.alibi_slopes.contiguous()
        return out

    def _call_inputs(
        self,
        device: torch.device,
        attn_sink: torch.Tensor | None,
        rel_bias: RelBias | None,
        *,
        sink_key: str = "attn_sink",
    ) -> dict:
        """Launcher arguments of this call's sink and relative bias, empty when it has neither.

        A call's ``attn_sink`` replaces the layer's static one. ``rel_bias`` and a per-token
        sink are per-call tensors the kernel reads in place, so a captured graph reads
        whatever the caller wrote into them before the replay.
        """
        sink = attn_sink if attn_sink is not None else self.attn_sink
        out: dict = {}
        if sink is not None:
            out[sink_key] = sink if sink.device == device else sink.to(device)
        if rel_bias is not None:
            if self.softcap or self.alibi_slopes is not None:
                raise NotImplementedError(
                    "BypassBf16Attend: rel_bias with softcap or alibi_slopes is not supported "
                    "(one score modifier per kernel build)"
                )
            out["rel_bias"] = rel_bias
        return out

    def decode(
        self,
        q: torch.Tensor,
        kv_cache: torch.Tensor,
        *,
        indptr: torch.Tensor,
        indices: torch.Tensor,
        last_page_len: torch.Tensor,
        num_tokens: int,
        page_size: int,
        max_seq_len: int,
        out: torch.Tensor,
        q_scratch_f32: torch.Tensor | None = None,
        q_scratch_io: torch.Tensor | None = None,
        attn_sink: torch.Tensor | None = None,
        rel_bias: RelBias | None = None,
        q_prescaled: bool = False,
        out_gate: torch.Tensor | None = None,
    ) -> None:
        "Run split-K paged flash decode over the fused KV slab."
        from tkv.config import should_use_triton_engine

        if (
            should_use_triton_engine(q.device)
            and rel_bias is None
            and out_gate is None
            and self.softcap == 0.0
            and self.alibi_slopes is None
        ):
            from tkv.kernels.triton_bypass_attn import triton_bypass_decode_csr

            n = int(num_tokens)
            max_pages = max(1, (int(max_seq_len) + int(page_size) - 1) // int(page_size))
            splits = 1 if max_pages <= 2 else min(16, max_pages)
            mid_out = None
            mid_lse = None
            if splits > 1:
                mid_out = getattr(self, "_triton_mid_out", None)
                mid_lse = getattr(self, "_triton_mid_lse", None)
                if (
                    mid_out is None
                    or int(mid_out.shape[0]) < n
                    or int(mid_out.shape[2]) < splits
                    or mid_out.device != q.device
                ):
                    mid_out = torch.empty(
                        (n, self.num_heads, max(16, splits), self.head_dim),
                        dtype=torch.float32,
                        device=q.device,
                    )
                    mid_lse = torch.empty(
                        (n, self.num_heads, max(16, splits)),
                        dtype=torch.float32,
                        device=q.device,
                    )
                    self._triton_mid_out = mid_out
                    self._triton_mid_lse = mid_lse
            eff_sink = attn_sink if attn_sink is not None else self.attn_sink
            triton_bypass_decode_csr(
                q,
                kv_cache,
                indptr=indptr,
                indices=indices,
                last_page_len=last_page_len,
                num_tokens=n,
                num_kv_heads=self.num_kv_heads,
                head_dim=self.head_dim,
                page_size=int(page_size),
                scale=1.0 if q_prescaled else self.scale,
                out=out,
                mid_out=mid_out,
                mid_lse=mid_lse,
                sliding_window=self.sliding_window,
                attn_sink=eff_sink,
                num_splits=splits,
            )
            return

        from tkv.kernels.loaders import BypassDecodeLoader
        from tkv.kernels.reduce_epilogue import ReduceEpilogue
        from tkv.kernels.turbo_attn_decode import (
            DECODE_HPW_MMA,
            decode_mma_allowed,
            tq_splitk_batch_decode,
        )
        from tkv.runtime.decode_plan import balance_enabled, csr_step_plan

        n = int(num_tokens)
        fold_q_scale = (not q_prescaled) and q.dtype is self.elem_dtype
        loader = BypassDecodeLoader.from_raw_kv(
            elem_dtype=self.elem_dtype,
            kv_cache=kv_cache.view(torch.uint8),
            paged_kv_indptr=indptr,
            paged_kv_indices=indices,
            paged_kv_last_page_len=last_page_len,
            page_size=int(page_size),
            num_kv_heads=self.num_kv_heads,
            k_off=self._k_off,
            v_off=self._v_off,
            q_scale=self.scale if fold_q_scale else 1.0,
        )
        if fold_q_scale:
            q_scaled = q[:n]
        else:
            q_scaled = self._prescale_q(
                q,
                n,
                q_scratch_f32=q_scratch_f32,
                q_scratch_io=q_scratch_io,
                q_prescaled=q_prescaled,
            )
        splits, tile_tokens, lbmb, hpw = self._decode_picks(kv_cache, n, int(max_seq_len))
        # No measured pick (an untuned shape, every sliding-window layer):
        # the tensor-core body, which the kernel resolves to the SIMT walk
        # only where the build cannot run it. A full-attention layer then
        # takes the bypass closed form (two waves of CTAs at tile 8).
        tuned = (
            ({"hpw": DECODE_HPW_MMA} if decode_mma_allowed() else {})
            if splits is None
            else {"tile_tokens": tile_tokens, "min_blocks_per_sm": lbmb, "hpw": hpw}
        )
        # Length-balanced work list (tkv.runtime.decode_plan), as the codec
        # decode takes: one list per step and split count, shared by every
        # layer; a build without the tensor-core body ignores it. An untuned
        # call resolves its split count inside the launcher, so it builds its
        # own list there.
        if self.sliding_window <= 0 and indptr.is_cuda and balance_enabled(n):
            if splits is None:
                tuned["balance"] = True
            elif n * max(1, int(splits)) < 32768:
                tuned["plan"] = csr_step_plan(indptr, last_page_len, n, int(page_size), int(splits))
        if self.split_units_cap is not None:
            tuned["max_split_units"] = self.split_units_cap
        out_slice = out[:n]
        epilogue: ReduceEpilogue | None = None
        if out_gate is not None:
            g_rows = out_gate[:n]
            if g_rows.ndim == 3:
                g_rows = g_rows.reshape(n, -1)
            epilogue = ReduceEpilogue(rot=None, gate=g_rows)
        if out_slice.is_contiguous():
            tq_splitk_batch_decode(
                q_scaled,
                loader=loader,
                num_splits=splits,
                max_seq_len=int(max_seq_len),
                sliding_window=self.sliding_window,
                out=out_slice,
                reduce_epilogue=epilogue,
                **self._score_mods(q.device),
                **self._call_inputs(q.device, attn_sink, rel_bias),
                **tuned,
            )
        else:
            res = tq_splitk_batch_decode(
                q_scaled,
                loader=loader,
                num_splits=splits,
                max_seq_len=int(max_seq_len),
                sliding_window=self.sliding_window,
                reduce_epilogue=epilogue,
                **self._score_mods(q.device),
                **self._call_inputs(q.device, attn_sink, rel_bias),
                **tuned,
            )
            out_slice.copy_(res)
        if epilogue is not None and not epilogue.fused:
            out_slice.mul_(
                torch.sigmoid(out_gate[:n].to(torch.float32)).to(out_slice.dtype).view_as(out_slice)
            )

    def mtp_verify(
        self,
        q: torch.Tensor,
        kv_cache: torch.Tensor,
        *,
        indptr: torch.Tensor,
        indices: torch.Tensor,
        last_page_len: torch.Tensor,
        num_tokens: int,
        batch_size: int,
        page_size: int,
        mtp_block_m: int,
        out: torch.Tensor,
        q_scratch_f32: torch.Tensor | None = None,
        q_scratch_io: torch.Tensor | None = None,
        attn_sink: torch.Tensor | None = None,
        rel_bias: RelBias | None = None,
        q_prescaled: bool = False,
        out_gate: torch.Tensor | None = None,
    ) -> None:
        "Run split-K paged MTP verification over the KV slab."
        from tkv.kernels.loaders import BypassDecodeLoader
        from tkv.kernels.reduce_epilogue import ReduceEpilogue
        from tkv.kernels.turbo_attn_decode import (
            mtp_reduce_nwarps_for_shape,
            tq_splitk_batch_mtp_decode,
        )
        from tkv.runtime._autotune_dispatch import window_split_cap
        from tkv.runtime.autotune import mtp_verify_closed_form_splits

        n, b = int(num_tokens), int(batch_size)
        fold_q_scale = (not q_prescaled) and q.dtype is self.elem_dtype
        loader = BypassDecodeLoader.from_raw_kv(
            elem_dtype=self.elem_dtype,
            kv_cache=kv_cache.view(torch.uint8),
            paged_kv_indptr=indptr,
            paged_kv_indices=indices,
            paged_kv_last_page_len=last_page_len,
            page_size=int(page_size),
            num_kv_heads=self.num_kv_heads,
            k_off=self._k_off,
            v_off=self._v_off,
            q_scale=self.scale if fold_q_scale else 1.0,
        )
        # The MTP kernel needs an explicit num_splits (no autotune under
        # capture). This launches the SAME kernel as the codec verify path,
        # so it resolves through the same closed form, window cap, and
        # multi-warp reduce selection.
        from tkv.kernels.cuda.prefill.verify_splits import sm_count

        num_sms = sm_count(q.device)
        num_splits = window_split_cap(
            mtp_verify_closed_form_splits(b, self.num_kv_heads, num_sms),
            self.sliding_window,
        )
        reduce_nwarps = mtp_reduce_nwarps_for_shape(b, int(mtp_block_m), self.num_heads, num_sms)
        if fold_q_scale:
            q_scaled = q[:n].view(b, int(mtp_block_m), self.num_heads, self.head_dim)
        else:
            q_scaled = self._prescale_q(
                q,
                n,
                q_scratch_f32=q_scratch_f32,
                q_scratch_io=q_scratch_io,
                q_prescaled=q_prescaled,
            ).view(b, int(mtp_block_m), self.num_heads, self.head_dim)
        out_slice = out[:n]
        epilogue: ReduceEpilogue | None = None
        if out_gate is not None:
            g_rows = out_gate[:n]
            if g_rows.ndim == 3:
                g_rows = g_rows.reshape(n, -1)
            epilogue = ReduceEpilogue(rot=None, gate=g_rows)
        if out_slice.is_contiguous():
            tq_splitk_batch_mtp_decode(
                q_scaled,
                loader=loader,
                num_splits=num_splits,
                sliding_window=self.sliding_window,
                out=out_slice.view(b, int(mtp_block_m), self.num_heads, self.head_dim),
                reduce_nwarps=reduce_nwarps,
                reduce_epilogue=epilogue,
                **self._score_mods(q.device),
                **self._call_inputs(q.device, attn_sink, rel_bias),
            )
        else:
            res = tq_splitk_batch_mtp_decode(
                q_scaled,
                loader=loader,
                num_splits=num_splits,
                sliding_window=self.sliding_window,
                reduce_nwarps=reduce_nwarps,
                reduce_epilogue=epilogue,
                **self._score_mods(q.device),
                **self._call_inputs(q.device, attn_sink, rel_bias),
            )
            out_slice.copy_(res.reshape(n, self.num_heads, self.head_dim))
        if epilogue is not None and not epilogue.fused:
            out_slice.mul_(
                torch.sigmoid(out_gate[:n].to(torch.float32)).to(out_slice.dtype).view_as(out_slice)
            )

    def prefill(
        self,
        q: torch.Tensor,
        k_view: torch.Tensor,
        v_view: torch.Tensor,
        *,
        block_table: torch.Tensor,
        seq_lens: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        num_tokens: int,
        page_size: int,
        causal: bool,
        out: torch.Tensor,
        attn_sink: torch.Tensor | None = None,
        rel_bias: RelBias | None = None,
    ) -> None:
        """Turbo prefill (CuTeDSL / Triton) over the fused bf16 slab."""
        self._prefill_paged_attend(
            q,
            k_view,
            v_view,
            block_table=block_table,
            seq_lens=seq_lens,
            cu_seqlens_q=cu_seqlens_q,
            num_tokens=num_tokens,
            page_size=page_size,
            causal=causal,
            out=out,
            num_splits=1,
            attn_sink=attn_sink,
            rel_bias=rel_bias,
        )

    def _prefill_paged_attend(
        self,
        q: torch.Tensor,
        k_view: torch.Tensor,
        v_view: torch.Tensor,
        *,
        block_table: torch.Tensor,
        seq_lens: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        num_tokens: int,
        page_size: int,
        causal: bool,
        out: torch.Tensor,
        num_splits: int,
        ancestor_mask: torch.Tensor | None = None,
        attn_sink: torch.Tensor | None = None,
        rel_bias: RelBias | None = None,
        q_prescaled: bool = False,
    ) -> None:
        "Launch varlen Turbo prefill attention over the fused KV slab."
        from tkv.config import should_use_triton_engine

        if (
            should_use_triton_engine(q.device)
            and rel_bias is None
            and self.softcap == 0.0
            and self.alibi_slopes is None
        ):
            from tkv.kernels.triton_bypass_attn import triton_bypass_prefill

            eff_sink = attn_sink if attn_sink is not None else self.attn_sink
            triton_bypass_prefill(
                q,
                k_view,
                v_view,
                block_table=block_table,
                seq_lens=seq_lens,
                cu_seqlens_q=cu_seqlens_q,
                num_tokens=num_tokens,
                num_kv_heads=self.num_kv_heads,
                head_dim=self.head_dim,
                page_size=int(page_size),
                scale=1.0 if q_prescaled else self.scale,
                causal=causal,
                out=out,
                sliding_window=self.sliding_window,
                attn_sink=eff_sink,
                ancestor_mask=ancestor_mask,
            )
            return

        n, ps = int(num_tokens), int(page_size)
        bt = block_table if block_table.dtype == torch.int32 else block_table.to(torch.int32)
        seq_lens_bounded = torch.clamp(seq_lens, max=int(bt.shape[1]) * ps)
        cu_k = torch.nn.functional.pad(seq_lens_bounded.to(torch.int64).cumsum(0), (1, 0)).to(
            device=q.device, dtype=torch.int32
        )
        cu_q = (
            cu_seqlens_q
            if (cu_seqlens_q.dtype == torch.int32 and cu_seqlens_q.device == q.device)
            else cu_seqlens_q.to(device=q.device, dtype=torch.int32)
        )
        wsl = (self.sliding_window - 1) if self.sliding_window > 0 else None
        wsr = 0 if self.sliding_window > 0 else None
        dst = out[:n]
        direct = (
            tuple(dst.shape) == (n, *q.shape[1:])
            and dst.dtype == q.dtype
            and dst.is_contiguous()
            and dst.data_ptr() != q.data_ptr()
        )
        eff_scale = 1.0 if q_prescaled else self.scale
        common = dict(
            causal=bool(causal),
            softmax_scale=eff_scale,
            window_size_left=wsl,
            window_size_right=wsr,
            cu_seqlens_q=cu_q,
            cu_seqlens_k=cu_k,
            num_splits=int(num_splits),
            ancestor_mask=ancestor_mask,
            out=dst if direct else None,
            **self._score_mods(q.device),
        )

        from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import (
            bf16_paged_prefill,
            bf16_paged_prefill_supported,
        )

        if bf16_paged_prefill_supported(
            head_dim=self.head_dim, kv_dtype=k_view.dtype, device=q.device
        ):
            res = bf16_paged_prefill(
                q[:n],
                k_view,
                v_view,
                block_table=bt,
                **common,
                **self._call_inputs(q.device, attn_sink, rel_bias),
            )
            if not direct:
                dst.copy_(res[:n])
            return

        from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
        from tkv.kernels.loaders import BypassLoader

        loader = BypassLoader.from_bf16(
            k_view, v_view, is_paged=True, paged_block_size=ps, page_table=bt
        )
        res = turbo_prefill(
            q[:n].unsqueeze(0),
            loader=loader,
            **common,
            **self._call_inputs(q.device, attn_sink, rel_bias, sink_key="learnable_sink"),
        )
        if not direct:
            dst.copy_(res.squeeze(0)[:n])

    def mtp_verify_prefill(
        self,
        q: torch.Tensor,
        kv_cache: torch.Tensor,
        *,
        block_table: torch.Tensor,
        seq_lens: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        num_tokens: int,
        page_size: int,
        num_splits: int,
        out: torch.Tensor,
        ancestor_mask: torch.Tensor | None = None,
        attn_sink: torch.Tensor | None = None,
        rel_bias: RelBias | None = None,
        q_prescaled: bool = False,
        out_gate: torch.Tensor | None = None,
    ) -> None:
        "Run MTP verification with Turbo prefill attention over paged KV."
        k_view, v_view = self.fused_views(kv_cache)
        self._prefill_paged_attend(
            q,
            k_view,
            v_view,
            block_table=block_table,
            seq_lens=seq_lens,
            cu_seqlens_q=cu_seqlens_q,
            num_tokens=num_tokens,
            page_size=page_size,
            causal=True,
            out=out,
            num_splits=num_splits,
            ancestor_mask=ancestor_mask,
            attn_sink=attn_sink,
            rel_bias=rel_bias,
            q_prescaled=q_prescaled,
        )
        if out_gate is not None:
            n = int(num_tokens)
            out_slice = out[:n]
            out_slice.mul_(
                torch.sigmoid(out_gate[:n].to(torch.float32)).to(out_slice.dtype).view_as(out_slice)
            )

    def _refuse_verify_above_splitk_ceiling(self, mtp_block_m: int) -> None:
        "Raise when split-K verification exceeds its supported width."
        from tkv.kernels.turbo_attn_decode import mtp_block_m_ceiling

        ceiling = int(mtp_block_m_ceiling())
        if mtp_block_m <= ceiling:
            return
        raise RuntimeError(
            f"tkv-bypass MTP verify chunk (block_m={mtp_block_m}) exceeds the "
            f"split-K verify kernel's block_m ceiling ({ceiling}) and the Turbo prefill kernel "
            f"verify route declined it. the Turbo prefill kernel has no such ceiling; it declines "
            f"only when TKV_MTP_PREFILL_SPLIT=0 or when a subclass owns "
            f"{type(self).__name__}.mtp_verify. Serve this width by leaving "
            f"TKV_MTP_PREFILL_SPLIT on, or lower the speculative width to "
            f"{ceiling - 1} tokens."
        )

    def _refuse_tree_mask_off_the_prefill_verify_route(self, *, is_mtp_verify: bool) -> None:
        "Raise when an ancestor mask cannot be honored on this route."
        if not is_mtp_verify:
            raise ValueError(
                "ancestor_mask (tree verify) was passed to a chunk that is not an "
                "MTP verify block. The mask indexes block-local node ids, so it is "
                "only defined where a verify block exists: pass is_prefill=False "
                "with mtp_block_m > 1 and batch_size*mtp_block_m == num_tokens."
            )
        if not self.prefill_verify_enabled():
            raise RuntimeError(
                "ancestor_mask (tree verify) needs the Turbo prefill kernel verify route, but this "
                "layer takes the split-K one, whose kernel has no mask argument — "
                "serving the tree there would attend across siblings. the Turbo prefill kernel declines "
                "only when TKV_MTP_PREFILL_SPLIT=0 or when a subclass owns "
                f"{type(self).__name__}.mtp_verify. Clear that decline, or verify a "
                "chain instead of a tree."
            )

    def prefill_verify_enabled(self) -> bool:
        "Return whether MTP verification uses Turbo prefill attention."
        from tkv.config import tkv_flags

        if type(self).mtp_verify is not BypassBf16Attend.mtp_verify:
            return False
        return int(tkv_flags().mtp_prefill_split) != 0

    def verify_num_splits(self, batch_size: int, mtp_block_m: int, device) -> int:
        "Return the KV-split grid width for a Turbo prefill verify launch."
        from tkv.kernels.cuda.prefill.verify_splits import PREFILL_VERIFY_TILE_M
        from tkv.runtime.attend.turbo_prefill_paged_loader import mtp_verify_num_splits
        from tkv.runtime.attend.verify_split_table import VerifyShape

        return mtp_verify_num_splits(
            num_seqs=int(batch_size),
            block_m=int(mtp_block_m),
            gqa_ratio=max(1, self.num_heads // max(1, self.num_kv_heads)),
            num_kv_heads=self.num_kv_heads,
            tile_m=PREFILL_VERIFY_TILE_M,
            device=device,
            head_dim=int(self.head_dim),
            sliding_window=int(self.sliding_window),
            shape=VerifyShape.for_bypass(
                num_kv_heads=self.num_kv_heads,
                num_q_heads=self.num_heads,
                head_dim=int(self.head_dim),
                block_m=int(mtp_block_m),
                sliding_window=int(self.sliding_window),
                tile_m=PREFILL_VERIFY_TILE_M,
                device=device,
            ),
        )

    def attend(
        self,
        q: torch.Tensor,
        kv_cache: torch.Tensor,
        k: torch.Tensor,
        v: torch.Tensor,
        out: torch.Tensor,
        *,
        slot_mapping: torch.Tensor,
        is_prefill: bool,
        num_tokens: int,
        batch_size: int,
        page_size: int,
        max_seq_len: int,
        seq_lens: torch.Tensor,
        block_table: torch.Tensor,
        cu_seqlens_q: torch.Tensor,
        indptr: torch.Tensor,
        indices: torch.Tensor,
        last_page_len: torch.Tensor,
        causal: bool = True,
        mtp_block_m: int = 1,
        skip_kv_write: bool = False,
        q_scratch_f32: torch.Tensor | None = None,
        q_scratch_io: torch.Tensor | None = None,
        ancestor_mask: torch.Tensor | None = None,
        attn_sink: torch.Tensor | None = None,
        rel_bias: RelBias | None = None,
        q_prescaled: bool = False,
        out_gate: torch.Tensor | None = None,
    ) -> None:
        """Scatter KV and route attention to decode, verification, or prefill.

        ``attn_sink`` (``[num_heads]`` or per-token ``[num_tokens, num_heads]``, packed order
        of ``q``) and ``rel_bias`` are this call's score inputs: every route forwards them to
        its kernel or refuses by name. A verify chunk carrying either takes the split-K
        route, not the Turbo prefill verify, whose split reduce cannot fold a sink.
        """
        n, b = int(num_tokens), int(batch_size)
        is_decode = (not is_prefill) and n == b
        is_mtp_verify = (not is_prefill) and int(mtp_block_m) > 1 and b * int(mtp_block_m) == n
        # Before the scatter: a refused call must leave the KV cache as it
        # found it, so the caller can fix the route and retry.
        if ancestor_mask is not None:
            self._refuse_tree_mask_off_the_prefill_verify_route(is_mtp_verify=is_mtp_verify)
        has_score_inputs = (
            rel_bias is not None or attn_sink is not None or self.attn_sink is not None
        )
        if has_score_inputs and ancestor_mask is not None:
            raise NotImplementedError(
                "BypassBf16Attend.attend: a tree mask with rel_bias or an attn_sink "
                "is not supported: the tree verify is served by the Turbo prefill route"
            )
        k_view, v_view = self.scatter_kv(
            kv_cache, k, v, slot_mapping, num_tokens=num_tokens, skip_kv_write=skip_kv_write
        )
        if is_decode:
            self.decode(
                q,
                kv_cache,
                indptr=indptr,
                indices=indices,
                last_page_len=last_page_len,
                num_tokens=n,
                page_size=page_size,
                max_seq_len=max_seq_len,
                out=out,
                q_scratch_f32=q_scratch_f32,
                q_scratch_io=q_scratch_io,
                attn_sink=attn_sink,
                rel_bias=rel_bias,
                q_prescaled=q_prescaled,
                out_gate=out_gate,
            )
        elif is_mtp_verify:
            if self.prefill_verify_enabled() and not has_score_inputs:
                self.mtp_verify_prefill(
                    q,
                    kv_cache,
                    block_table=block_table,
                    seq_lens=seq_lens,
                    cu_seqlens_q=cu_seqlens_q,
                    num_tokens=n,
                    page_size=page_size,
                    num_splits=self.verify_num_splits(b, int(mtp_block_m), q.device),
                    out=out,
                    ancestor_mask=ancestor_mask,
                    attn_sink=attn_sink,
                    rel_bias=rel_bias,
                    q_prescaled=q_prescaled,
                    out_gate=out_gate,
                )
            else:
                self._refuse_verify_above_splitk_ceiling(int(mtp_block_m))
                self.mtp_verify(
                    q,
                    kv_cache,
                    indptr=indptr,
                    indices=indices,
                    last_page_len=last_page_len,
                    num_tokens=n,
                    batch_size=b,
                    page_size=page_size,
                    mtp_block_m=int(mtp_block_m),
                    out=out,
                    q_scratch_f32=q_scratch_f32,
                    q_scratch_io=q_scratch_io,
                    attn_sink=attn_sink,
                    rel_bias=rel_bias,
                    q_prescaled=q_prescaled,
                    out_gate=out_gate,
                )
        else:
            self.prefill(
                q,
                k_view,
                v_view,
                block_table=block_table,
                seq_lens=seq_lens,
                cu_seqlens_q=cu_seqlens_q,
                num_tokens=n,
                page_size=page_size,
                causal=causal,
                out=out,
                attn_sink=attn_sink,
                rel_bias=rel_bias,
            )
