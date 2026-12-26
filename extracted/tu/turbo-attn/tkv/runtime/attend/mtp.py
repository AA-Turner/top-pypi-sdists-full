# SPDX-License-Identifier: Apache-2.0
"""Run split-K verification for two through mtp_block_m_ceiling() tokens per sequence.

Split-K is the sole production path for these widths. There is no fallback.
An unsupported width or a missing split-K implementation raises RuntimeError.
"""

from __future__ import annotations

import logging

import torch

from tkv.kernels.turbo_attn_decode import mtp_reduce_nwarps_for_shape
from tkv.kernels.verify_shape import pick_max_seqlen_k, pick_num_seqs
from tkv.runtime.autotune import mtp_tuned_params, representative_capture_seq_len
from tkv.runtime.codec_tables import restage_codec_tables
from tkv.runtime.core_features import score_mod_kwargs
from tkv.runtime.page_metadata import run_page_metadata_once

logger = logging.getLogger(__name__)

_MTP_BLOCK_M_MAX: int | None = None


def _mtp_block_m_max() -> int:
    """Dispatch ceiling for ``tokens_per_seq`` — the kernel's validated
    block_m bound (``mtp_block_m_ceiling``),
    snapshotted once per process."""
    global _MTP_BLOCK_M_MAX
    if _MTP_BLOCK_M_MAX is None:
        from tkv.kernels.turbo_attn_decode import mtp_block_m_ceiling

        _MTP_BLOCK_M_MAX = int(mtp_block_m_ceiling())
    return _MTP_BLOCK_M_MAX


class MTPFusedAttend:
    "Wrapper for MTP split-K decode; optionally writes per-token log-sum-exp to ``lse_out``."

    name = "mtp_fused"

    def __init__(self, impl) -> None:
        """Bind to the engine-specific impl; ``_core`` is filled by ``TKVCore``."""
        self._impl = impl
        self._core = None  # set by TKVCore.__init__
        self._mtp_splitk_fn = None
        self._pgmeta_fn = None
        self._kv_offsets_mtp = None
        # Needed by autotune._mtp_splitk_num_splits' static fallback path
        # (hit during CUDAGraph capture when autotune is skipped). Set in
        # _ensure_init once the kv_cache device is known.
        self._num_sms = 0
        self._init_done = False
        # Device-migrated codec centroid tables; filled and cached by
        # _centroid_tables, which documents why this is cached, not per-call.
        self._k_centroids_dev = None
        self._v_centroids_dev = None
        # What those two are staged against — see _centroid_tables.
        self._codec_stamp = None
        # Per-side group-2 VQ, resolved off the codec in _ensure_init.
        self._vq_mode_k = False
        self._vq_mode_v = False

    def _ensure_init(self) -> None:
        "Initialize the MTP kernel and cache layer-specific state."
        if self._init_done:
            return
        self._init_done = True
        # Production path. Hard import: a failed import is a build
        # mismatch and must surface at attend init.
        from tkv.kernels.turbo_attn_decode import tq_splitk_batch_mtp_decode as _mtp_splitk_fn

        self._mtp_splitk_fn = _mtp_splitk_fn
        from tkv.kernels.page_metadata import compute_page_metadata_cuda

        self._pgmeta_fn = compute_page_metadata_cuda
        # Same byte layout as the decode path; sourced from Core.
        self._kv_offsets_mtp = self._core.layout_offsets
        self._resolve_codec_family()
        # Populate _num_sms — static fallback in autotune._mtp_splitk_num_splits
        # reads it when autotune is skipped (e.g. inside CUDAGraph capture).
        self._num_sms = torch.cuda.get_device_properties(
            torch.cuda.current_device()
        ).multi_processor_count

    def _resolve_codec_family(self) -> None:
        "Resolve this layer's per-side codec family."
        _ops = self._core._ops
        self._vq_mode_k = bool(getattr(_ops, "vq_mode_k", False))
        self._vq_mode_v = bool(getattr(_ops, "vq_mode_v", False))

    def _centroid_tables(self, device):
        "Return device-resident centroid tables for this layer's codec."
        self._resolve_codec_family()
        got = restage_codec_tables(
            self._core._ops,
            device,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            stamp=self._codec_stamp,
        )
        if got is not None:
            self._codec_stamp, self._k_centroids_dev, self._v_centroids_dev = got
        return self._k_centroids_dev, self._v_centroids_dev

    def __call__(
        self,
        q_rot,
        out_3d,
        kv_cache,
        attn_metadata,
        num_seqs,
        num_tokens,
        tokens_per_seq,
        *,
        lse_out: torch.Tensor | None = None,
        fuse_oscar_output: bool = True,
    ) -> bool:
        """Run the MTP fused decode kernel and write into ``out_3d``.

        Returns True on success; raises on kernel failure. Optional
        ``lse_out`` (``(num_tokens, num_heads_q)`` fp32) receives the
        per-token softmax LSE.
        """
        impl = self._impl
        core = self._core
        BS = kv_cache.shape[1]
        H = core._num_kv_heads
        device = q_rot.device

        # Caller LSE contract (matches decode_attend / the prefill kernel):
        #   lse_out shape (num_tokens, num_heads_q) fp32.
        # Kernel-internal MTP contract:
        #   (num_seqs, block_m, num_qo_heads) fp32.
        # Both refer to the same num_tokens = num_seqs * block_m.
        # Shape validation runs BEFORE _ensure_init so bad-shape
        # callers get ValueError immediately.
        _kernel_lse = None
        if lse_out is not None:
            if lse_out.dtype != torch.float32:
                raise ValueError(
                    f"MTPFusedAttend lse_out must be fp32 (log-domain "
                    f"accumulator); got {lse_out.dtype}"
                )
            expected = (num_tokens, core._num_heads)
            if tuple(lse_out.shape) != expected:
                raise ValueError(
                    f"MTPFusedAttend lse_out shape "
                    f"{tuple(lse_out.shape)} != {expected} "
                    f"(num_tokens, num_heads_q)"
                )
            # View into (num_seqs, block_m, H_q). Contiguous in memory
            # because num_tokens = num_seqs * block_m and H_q is stride
            # 1 in the caller's contiguous layout.
            if not lse_out.is_contiguous():
                raise ValueError(
                    "MTPFusedAttend lse_out must be contiguous "
                    "(reshape to (num_seqs, block_m, H_q) assumes "
                    "row-major)."
                )
            _kernel_lse = lse_out.view(num_seqs, tokens_per_seq, core._num_heads)

        self._ensure_init()

        # MTP fused kernel reads kv_cache bytes directly via byte
        # offsets (k_packed_off / k_norm_off / v_packed_off / v_norm_off
        # passed below) — no typed reshape views needed.

        # Page metadata uses the FULL seq_len (last token's view).
        # The kernel handles per-row causal boundaries internally via BLOCK_M.
        # Identical across layers within a verify step — computed by the
        # FIRST layer and reused by the rest (see ``run_page_metadata_once``
        # for the per-step stamp + CUDAGraph capture-state contract).
        run_page_metadata_once(self._pgmeta_fn, attn_metadata, num_seqs, BS)

        # (num_tokens, heads, dim) → (num_seqs, tokens_per_seq, heads, dim)
        q_4d = q_rot.view(num_seqs, tokens_per_seq, core._num_heads, core._d_pad)

        # Output buffer
        if core._head_size == core._d_pad:
            out_buf = out_3d.view(num_seqs, tokens_per_seq, core._num_heads, core._head_size)
        else:
            out_buf = core.out_pad(
                num_tokens,
                core._num_heads,
                core._d_pad,
                q_rot.dtype,
                device,
            ).view(num_seqs, tokens_per_seq, core._num_heads, core._d_pad)

        k_po, k_no, v_po, v_no, k_pd, v_pd = self._core.layout_offsets
        sw = int(core._sliding_window) if core._sliding_window else 0

        # Attention sinks (gpt-oss MTP): every verification token's
        # softmax denominator gets the same + exp(sink[h] - m[h]) term.
        # ``None`` adds no term.
        sink = getattr(impl, "_attn_sink", None)
        if sink is not None and sink.device != kv_cache.device:
            sink = sink.to(kv_cache.device, non_blocking=True)
            impl._attn_sink = sink

        # Pass fuse_q_rot through to the kernel wrapper so it picks
        # the fused-prologue .so. The per-layer prescale tensor is
        # passed via ``q_prescale`` on every dispatch — each layer
        # owns its own rotation state and the kernel reads from the
        # same fp32 device pointer.
        # A verify DecodeAttend keeps on the tensor-core body (or union-page
        # packed stream-K via _tq_page_token_mask) arrives rotated.
        has_page_mask = getattr(attn_metadata, "_tq_page_token_mask", None) is not None
        keep = getattr(getattr(core, "_decode_attend", None), "keeps_verify_on_mma", None)
        fuse_qr = (
            bool(getattr(core, "_fuse_q_rot", False))
            and not has_page_mask
            and not (
                keep is not None
                and keep(int(tokens_per_seq), pick_num_seqs(num_seqs, tokens_per_seq))
            )
        )
        prescale_t = None
        if fuse_qr:
            if core._rotation_state is None:
                core._build_rotation_state(q_4d.device)
            prescale_t = core._rotation_state.q_prescale()
        fuse_oscar = bool(getattr(core, "_fuse_oscar", False))
        oscar_q = None
        oscar_out = None
        if fuse_oscar:
            if core._rotation_state is None:
                core._build_rotation_state(q_4d.device)
            oscar_q = core._rotation_state.oscar_q_matrix(q_4d.dtype)
            if fuse_oscar_output and not core._o_proj_folded:
                oscar_out = core._rotation_state.oscar_output_matrix(q_4d.dtype)

        # Strict dispatch: split-K MTP for tokens_per_seq in
        # [2, mtp_block_m_ceiling()] is the only path. The ceiling must be
        # read from the kernel (its validated block_m bound): a literal here
        # desyncs from the routing
        # gate and rejects widths the gate admits. Anything else raises.
        _bm_max = _mtp_block_m_max()
        if not (2 <= tokens_per_seq <= _bm_max):
            raise RuntimeError(
                f"MTPFusedAttend: unsupported tokens_per_seq="
                f"{tokens_per_seq}. Split-K MTP requires "
                f"tokens_per_seq ∈ {{2..{_bm_max}}}."
            )
        # Bucket the split pick on the runtime context, and bias the CAPTURE
        # pick to the nearest bucket exactly as the single-token dispatch does
        # (see ``representative_capture_seq_len``): at capture every engine
        # feeds the full deployment context, so the smallest-bucket->= rule
        # would freeze a long-context pick into every replay.
        cur_max_seq_len = pick_max_seqlen_k(
            int(getattr(attn_metadata, "max_seq_len", 0)) or 2048, tokens_per_seq
        )
        if torch.cuda.is_current_stream_capturing():
            _rep = representative_capture_seq_len(cur_max_seq_len)
            if _rep > 0:
                cur_max_seq_len = _rep
        # Under ``TKV_TILE_WIDTH_INVARIANT`` ``tile_tokens`` is always
        # returned, and it is the width the single-token decode resolved for
        # this same shape and bucket (``_tile_width.resolve_tile_tokens``):
        # it sets the width of the tile phase-1 folds into (m, d, o) with one
        # rescale, so verify and the c=1 decode of the same token group a
        # non-associative fp32 reduction differently unless the width is
        # equal — which is what speculative decoding's losslessness guarantee
        # claims they do not. Otherwise it, like ``reduce_nwarps``, is
        # returned only when a table or the offline artifact measured it, and
        # ``None`` sends the kernel wrapper to its own shape resolver.
        # A ragged verify launch (``verify_shape_scope``) picks for the
        # speculating rows' own batch and context, so they compute as in their
        # uniform launch.
        pick_seqs = pick_num_seqs(num_seqs, tokens_per_seq)
        ns, tuned_tt, tuned_rw = mtp_tuned_params(
            self,
            kv_cache,
            pick_seqs,
            tokens_per_seq,
            max_seq_len=cur_max_seq_len,
        )
        # Keyed off the (captured) batch, so it freezes consistently into
        # each decode CUDAGraph; the autotune harness resolves it the same
        # way so the sweep ranks against the reduce serving actually runs.
        reduce_nwarps = tuned_rw or mtp_reduce_nwarps_for_shape(
            pick_seqs, tokens_per_seq, core._num_heads, self._num_sms
        )
        from tkv.kernels.loaders import TkvDecodeLoader

        k_cent_dev, v_cent_dev = self._centroid_tables(q_4d.device)

        decode_loader = TkvDecodeLoader.from_compressed(
            kv_cache=kv_cache,
            k_centroids=k_cent_dev,
            v_centroids=v_cent_dev,
            paged_kv_indptr=attn_metadata._tq_indptr,
            paged_kv_indices=attn_metadata._tq_indices,
            paged_kv_last_page_len=attn_metadata._tq_lpl,
            page_size=BS,
            num_kv_heads=H,
            k_packed_off=k_po,
            k_norm_off=k_no,
            v_packed_off=v_po,
            v_norm_off=v_no,
            k_packed_dim=k_pd,
            v_packed_dim=v_pd,
            k_bw=core._k_bw,
            v_bw=core._v_bw,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            ring=core._ring if core._head_size == core._d_pad else None,
        )
        page_token_mask = getattr(attn_metadata, "_tq_page_token_mask", None)
        self._mtp_splitk_fn(
            q_4d,
            loader=decode_loader,
            num_splits=ns,
            tile_tokens=tuned_tt,
            reduce_nwarps=reduce_nwarps,
            out=out_buf,
            sliding_window=sw,
            # phase-2 reduce writes m+log(d) into this buffer;
            # None selects the EMIT_LSE=0 compile.
            lse_out=_kernel_lse,
            attn_sink=sink,
            **score_mod_kwargs(core, impl, q_4d.device),
            fuse_q_rot=fuse_qr,
            q_prescale=prescale_t,
            oscar_q=oscar_q,
            oscar_out=oscar_out,
            page_token_mask=page_token_mask,
        )

        return True
