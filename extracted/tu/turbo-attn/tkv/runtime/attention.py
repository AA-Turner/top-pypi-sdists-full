# SPDX-License-Identifier: Apache-2.0
"Engine-agnostic attention orchestration for TKV serving engines."

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import torch

from tkv.config import tkv_flags
from tkv.core import is_exact_head, lane_dim, padded_dim
from tkv.errors import TkvConfigError
from tkv.kernels import mma_stats
from tkv.route_spec import LayerRouteSpec, device_facts
from tkv.runtime._attend_config import (
    _env_fuse_q_rot_default,
    _layer_fuse_oscar,
    _layer_fuse_q_rot_default,
    _mtp_decode_block_m_max,
    mtp_verify_max_block_m,
)
from tkv.runtime._attend_protocol import AttendKernel
from tkv.runtime._attend_rotation import _RotationMixin
from tkv.runtime._decode_rows import decode_rows_for
from tkv.runtime._fresh_diagonal import _FreshDiagonalMixin
from tkv.runtime._slot_layout import _SlotLayoutMixin
from tkv.runtime._store_decompress import _StoreDecompressMixin
from tkv.runtime.core_features import PerLayerFeatures
from tkv.runtime.metadata import TkvMetadataView
from tkv.runtime.verify_pad import (
    is_ragged_verify,
    is_uniform_verify,
    pad_verify,
    padded_token_inputs,
)

# Public re-exports: external callers (e.g. arbi-serve admission sizing) read
# the served verify-K ceiling and the decode-vs-prefill routing threshold via
# the stable ``tkv.runtime.attention`` path. ``__all__`` makes the re-export
# explicit (and keeps it out of ruff's unused-import gate).
__all__ = [
    "TKVCore",
    "_env_fuse_q_rot_default",
    "_mtp_decode_block_m_max",
    "mtp_verify_max_block_m",
]


def _verify_launch(num_seqs: int, block_m: int) -> dict:
    """The batch width a verify launch's route is decided for: its declared shape's
    (:mod:`tkv.kernels.verify_shape`), else its own."""
    from tkv.kernels.verify_shape import pick_num_seqs

    return {"num_seqs": pick_num_seqs(int(num_seqs), block_m)}


def _prefill_verify_min_block_m() -> int:
    """Smallest MTP-verify ``block_m`` (= K+1) the Turbo prefill verify path
    serves.

    Default: the split-K kernel's physical hard max — split-K below it,
    the Turbo prefill kernel at or above. :meth:`TKVCore.forward` refuses a chunk reaching the Turbo prefill kernel
    under this bound, which would otherwise fault inside the CuTeDSL
    kernel. The bound guards that flag-0 ``num_splits`` plumbing, not
    accuracy: the Turbo prefill kernel is gated against fp32 down to block_m 2 in its tests.

    Under ``TKV_MTP_PREFILL_SPLIT`` the bound drops to 2: the whole verify
    band is deliberately routed to the Turbo prefill kernel's tensor-core mainloop, which
    fans the KV range over ``num_splits`` CTAs and merges the partials.
    2 is the floor because block_m == 1 is single-token decode, a
    different dispatch regime entirely.
    """
    from tkv.kernels.turbo_attn_decode import _MTP_BLOCK_M_HARD_MAX

    if int(tkv_flags().mtp_prefill_split) != 0:
        return 2
    return _MTP_BLOCK_M_HARD_MAX


class TKVCore(_FreshDiagonalMixin, _RotationMixin, _StoreDecompressMixin, _SlotLayoutMixin):
    "Orchestrates compression, attention, and rotation for one attention layer."

    def __init__(
        self,
        ops: Any,
        head_size: int,
        num_kv_heads: int,
        num_heads: int,
        k_bits: int,
        v_bits: int,
        layout_offsets: tuple,
        decode_attend: AttendKernel | None = None,
        prefill_attend: AttendKernel | None = None,
        mtp_attend: AttendKernel | None = None,
        device: torch.device | str = "cuda",
        *,
        scale: float | None = None,
        d_pad: int | None = None,
        sliding_window: int | None = None,
        bypass_enabled: bool = True,
        kv_sharing_owner: TKVCore | None = None,
        mtp_enabled: bool = False,
        mtp_block_m: int = 1,
        engine_name: str = "prefill",
        engine: str = "",
        rel_bias_form: int = 0,
        verify_width: Any = None,
    ) -> None:
        "Construct a per-layer attention core."
        self._ops = ops
        self._head_size = int(head_size)
        self._num_kv_heads = int(num_kv_heads)
        self._num_heads = int(num_heads)
        self._k_bw = int(k_bits)
        self._v_bw = int(v_bits)
        self._layout_offsets = layout_offsets
        self._decode_attend = decode_attend
        self._prefill_attend = prefill_attend
        self._mtp_attend = mtp_attend
        self._device = torch.device(device)
        self._scale = scale
        # d_pad is the codec's stored width (tkv.core.padded_dim): the next
        # power of two >= head_size, or head_size itself for an exact head.
        # The rotation workspace is always sized to it.
        self._d_pad = int(d_pad) if d_pad is not None else padded_dim(self._head_size)
        if is_exact_head(self._head_size) and self._d_pad != padded_dim(self._head_size):
            # A caller that pads an exact head to the next power of two would
            # size the rotation, Q and output at a width the codec does not
            # store.
            raise TkvConfigError(
                f"TKVCore: d_pad={self._d_pad} for head_size={self._head_size}, which the "
                f"codec stores at its own width; pass tkv.core.padded_dim(head_size)"
            )
        self._sliding_window = sliding_window
        self._bypass_enabled = bool(bypass_enabled)
        self._kv_sharing_owner = kv_sharing_owner
        self._mixed_verify_split = tkv_flags().mixed_verify_split
        self._mtp_enabled = bool(mtp_enabled)
        # The step's verify width is read from its owner (an engine's per-layer op publishes it once
        # per step); a core built without one holds its own.
        self._verify_width = (
            verify_width
            if verify_width is not None
            else SimpleNamespace(mtp_block_m=int(mtp_block_m))
        )
        # Tag for error messages (e.g., "prefill", "triton", "cuda").
        self._engine_name = str(engine_name)
        # Top-level engine selection (TKV_ENGINE env). ``""`` /
        # ``native_tq`` / ``cuda_standalone`` all select the same native
        # fused-CUDA path; there is no other value left to select.
        self._engine = str(engine)

        # Fused Q-rotation opt-in. When True, the decode kernel itself
        # applies (scale * s_k) prescale + WHT butterfly in its
        # prologue, eliminating the per-layer cuBLAS GEMM launch and
        # the q_rot DRAM round-trip. Wired for single-token decode
        # (unified BLOCK_M=1, split-K BLOCK_M=1) and MTP verify
        # (unified BLOCK_M=2/4/8, split-K BLOCK_M=2/4/8). Prefill keeps
        # the legacy rotate_q path. Resolved once at construction, PER
        # LAYER, from TKV_FUSE_QROT if explicitly set, else auto-derived
        # OFF when this layer's ``ops`` carries an OSCAR rotation (see
        # :func:`_layer_fuse_q_rot_default`) -- so a mid-serve env flip
        # still can't leak halfway through CG-captured shapes, and a
        # caller no longer has to remember to disable this globally just
        # because ONE layer uses OSCAR.
        self._fuse_q_rot = _layer_fuse_q_rot_default(ops)
        self._fuse_oscar = _layer_fuse_oscar(ops)
        if self._head_size != lane_dim(self._head_size):
            # The fused prologue reads raw Q rows at the kernel's lane width
            # and runs one power-of-two butterfly over them; a padded or exact
            # head's Q is rotated (and widened to d_pad) by ``rotate_q``
            # instead, even when TKV_FUSE_QROT forces the fusion on.
            self._fuse_q_rot = False
        capability, device_name = device_facts(self._device)
        self.route_spec = LayerRouteSpec(
            head_dim=self._head_size,
            d_pad=self._d_pad,
            num_heads=self._num_heads,
            num_kv_heads=self._num_kv_heads,
            k_bits=self._k_bw,
            v_bits=self._v_bw,
            vq_k=bool(getattr(ops, "vq_mode_k", False)),
            vq_v=bool(getattr(ops, "vq_mode_v", False)),
            fused_oscar=bool(self._fuse_oscar),
            rel_bias_form=int(rel_bias_form),
            sliding_window=int(sliding_window or 0),
            capability=capability,
            device_name=device_name,
        )
        # The fused Q-rotation prescale is a per-launch kernel argument:
        # each layer passes its own ``q_prescale`` tensor to the decode
        # / MTP kernel wrappers, so there is no shared per-module state
        # that could leak across layers. ``q_prescale`` is read every
        # dispatch from ``self._rotation_state.q_prescale()``, and the
        # rotation state's fp32 buffer is materialized eagerly in
        # ``RotationState.__init__`` so CUDAGraph capture sees a stable
        # device address. See
        # ``tests/test_rotate_q_fusion_parity.py::test_fused_qrot_multi_layer_no_cross_layer_leak``
        # for the regression that pins this surface.

        # o_proj fold. When True, the V-side post-rotation
        # (``out_3d @ folded_v_R_inv``) has already been absorbed into
        # the model's ``self_attn.o_proj.weight`` at load time, so the
        # per-step matmul in :meth:`rotate_output` is redundant and
        # gets skipped. Set to True by the vLLM plugin's
        # ``_fold_o_proj_into_weight`` hook (TKV_O_PROJ_FOLD=on).
        # :meth:`rotate_output` remains callable so ablation A/B runs
        # (TKV_O_PROJ_FOLD=off) can compare, and so the bypass path
        # can invoke it explicitly on natural-basis output.
        self._o_proj_folded: bool = False

        # Per-layer feature state (attention sinks, MLA geometry,
        # FA varlen pass-through). Defaults to a no-op instance;
        # engine adapters populate via
        # :func:`tkv.runtime.core_features.populate_from_vllm_impl` or
        # :func:`populate_from_sglang_layer` at layer construction.
        self.features: PerLayerFeatures = PerLayerFeatures()

        # Sub-helpers — built lazily on first call. Each owns a slice
        # of per-layer state (codec params copied to device, fold
        # matrices, persistent buffers).
        self._cs_state = None  # type: Optional[Any]  # CompressStoreState
        self._decompress_state = None  # type: Optional[Any]  # DecompressState
        self._rotation_state = None  # type: Optional[Any]  # RotationState
        # Lazy cache for per-step typed reshape views into kv_cache.
        # Built on first ``cache_views`` call (needs layout offsets).
        self._cache_views_cache = None  # type: Optional[Any]  # CacheViewsCache

        # Fresh-diagonal rotated-chunk stash: grow-only (2, cap, H_kv, D)
        # bf16 buffer + a one-step-deep (k_rot, v_rot, n) tuple written
        # by compress_store(emit_rotated=True) and consumed by
        # _attend_fresh_diagonal in the SAME forward step.
        self._fd_rot_stash = None  # type: Optional[tuple]
        self._q_oscar_pre = None  # type: Optional[tuple]  # (q, rotated q): _store_step
        # s8 ring for sink and recent positions (:meth:`attach_ring`).
        self._ring = None  # type: Optional[Any]

        # Hand each attend wrapper a back-reference so it can fetch
        # ``cache_views`` (and codec dims / offsets) without reaching
        # into the engine-specific impl. Wrappers may set ``_core``
        # themselves; we only fill it when unset.
        for k in (decode_attend, prefill_attend, mtp_attend):
            if k is not None and getattr(k, "_core", None) is None:
                k._core = self

    @property
    def _mtp_block_m(self) -> int:
        return int(self._verify_width.mtp_block_m)

    @_mtp_block_m.setter
    def _mtp_block_m(self, value: int) -> None:
        self._verify_width.mtp_block_m = int(value)

    @property
    def is_kv_sharing(self) -> bool:
        "Whether this layer shares its KV cache."
        return self._kv_sharing_owner is not None

    # ── Public layout / offset accessors: see _SlotLayoutMixin
    # (tkv.runtime._slot_layout) ─────────────────────────────────────

    def out_pad(
        self,
        num_tokens: int,
        num_heads: int,
        d_pad: int,
        dtype: torch.dtype,
        device: torch.device | str,
    ) -> torch.Tensor:
        "Return a lazy output-padding buffer."
        cap_needed = max(num_tokens, 64)
        if (
            not hasattr(self, "_out_pad_buf")
            or self._out_pad_buf.shape[0] < cap_needed
            or self._out_pad_buf.dtype != dtype
            or self._out_pad_buf.device != torch.device(device)
        ):
            self._out_pad_buf = torch.empty(
                cap_needed, num_heads, d_pad, dtype=dtype, device=device
            )
        return self._out_pad_buf[:num_tokens]

    def _finish_output(self, out_3d: torch.Tensor) -> None:
        "Un-rotate the attended output."
        if self._head_size == self._d_pad:
            self.rotate_output(out_3d)
            return
        n = int(out_3d.shape[0])
        self.rotate_output_from(
            self.out_pad(n, self._num_heads, self._d_pad, out_3d.dtype, out_3d.device), out_3d
        )

    # ── Per-step compress-store / decompress: see _StoreDecompressMixin
    #    (tkv.runtime._store_decompress) ──────────────────────────────

    # ── Q/output rotation: see _RotationMixin (tkv.runtime._attend_rotation) ──

    # ── Cache views ──────────────────────────────────────────────────

    def cache_views(self, kv_cache: torch.Tensor):
        "Return typed reshape views of the paged KV cache."
        if self._cache_views_cache is None:
            from tkv.runtime.cache_views import CacheViewsCache

            (k_po, k_no, v_po, v_no, k_pd, v_pd) = self._layout_offsets
            self._cache_views_cache = CacheViewsCache(
                num_kv_heads=self._num_kv_heads,
                k_norm_off=k_no,
                v_packed_off=v_po,
                v_norm_off=v_no,
                k_pd=k_pd,
                v_pd=v_pd,
            )
        return self._cache_views_cache.get(kv_cache)

    def release_kv_views(self) -> None:
        "Release memoized views of the paged KV cache."
        self._cache_views_cache = None

    # ── Bypass gate ──────────────────────────────────────────────────

    def should_bypass(
        self,
        num_seqs: int,
        max_query_len: int,
        max_seq_len: int,
        bypass_safe: bool,
    ) -> bool:
        "Return whether the prefill bypass should run."
        if not self._bypass_enabled:
            return False
        if self.is_kv_sharing:
            return False
        if self._head_size > 256:
            return False
        if num_seqs <= 0:
            return False
        if max_query_len != max_seq_len:
            return False
        if not bypass_safe:
            return False
        flags = tkv_flags()
        fc_min = int(flags.prefill_int8_first_chunk_min_len)
        if (
            fc_min > 0
            and max_query_len >= fc_min
            and flags.prefill_int8
            and self._head_size in (128, 256)
            and self._head_size == self._d_pad
            and 2 <= self._k_bw <= 8
            and 2 <= self._v_bw <= 8
        ):
            return False
        return True

    # ── Forward ──────────────────────────────────────────────────────

    def _is_uniform_verify(
        self, attn_metadata: TkvMetadataView, num_actual_tokens: int, num_seqs: int
    ) -> bool:
        """Whether this step is ``num_seqs`` verify blocks of the engine's
        speculative width, each row at its own position of the block."""
        block_m = int(self._mtp_block_m or 1)
        return (
            self._mtp_enabled
            and 1 < block_m <= _mtp_decode_block_m_max()
            and is_uniform_verify(attn_metadata, num_actual_tokens, num_seqs, block_m)
        )

    def _is_verify(self, attn_metadata: TkvMetadataView, num_actual_tokens: int) -> bool:
        "Whether the step is a verify batch, uniform or ragged."
        num_seqs = int(attn_metadata.seq_lens.shape[0])
        return self._is_ragged_verify(attn_metadata) or self._is_uniform_verify(
            attn_metadata, num_actual_tokens, num_seqs
        )

    def _is_ragged_verify(self, attn_metadata: TkvMetadataView) -> bool:
        """Whether the engine marked this step a verify batch whose sequences
        carry fewer rows than the speculative width (see
        :mod:`tkv.runtime.verify_pad`)."""
        block_m = int(self._mtp_block_m or 1)
        return (
            self._mtp_enabled
            and 1 < block_m <= _mtp_decode_block_m_max()
            and is_ragged_verify(attn_metadata)
        )

    def _attend_ragged_verify(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        kv_cache: torch.Tensor,
        attn_metadata: TkvMetadataView,
        output: torch.Tensor,
        num_actual_tokens: int,
        num_seqs: int,
    ) -> torch.Tensor:
        "Attend a ragged verify batch after padding it to uniform blocks."
        if self._ragged_verify_on_prefill_route(num_seqs):
            return self._attend_ragged_verify_varlen(
                query, kv_cache, attn_metadata, output, num_actual_tokens
            )
        pad = pad_verify(attn_metadata, num_actual_tokens, num_seqs, int(self._mtp_block_m))
        out_padded = output.new_empty((pad.rows, *output.shape[1:]))
        impls = [
            getattr(attend, "_impl", None)
            for attend in (self._decode_attend, self._mtp_attend, self._prefill_attend)
        ]
        with padded_token_inputs(impls, pad, num_actual_tokens):
            self.attend_step(
                query[:num_actual_tokens].index_select(0, pad.gather),
                key,
                value,
                kv_cache,
                pad.metadata,
                out_padded,
                pad.rows,
            )
        output[:num_actual_tokens].copy_(out_padded.index_select(0, pad.scatter))
        return output

    def _ragged_verify_on_prefill_route(self, num_seqs: int) -> bool:
        """Whether a declared ragged verify (``tkv.kernels.verify_shape``) runs on the
        Turbo prefill verify route, whose varlen launch takes its real rows: no pad."""
        from tkv.kernels.verify_shape import declared_verify_shape

        block_m = int(self._mtp_block_m or 1)
        if declared_verify_shape(block_m) is None or self._prefill_attend is None:
            return False
        routes = getattr(self._decode_attend, "verify_routes_to_prefill", None)
        return (
            routes is not None
            and routes(block_m, **_verify_launch(num_seqs, block_m))
            and block_m >= _prefill_verify_min_block_m()
        )

    def _attend_ragged_verify_varlen(
        self, query, kv_cache, attn_metadata, output, num_actual_tokens
    ):
        """A ragged verify batch through the Turbo prefill verify route at its real rows.

        The route a uniform verify batch takes when the split-K kernel declines it,
        over the ragged layout as it stands: the speculating rows' build and split
        are the declared launch's, and no masked row is computed.
        """
        out_3d = output[:num_actual_tokens].view(
            num_actual_tokens, self._num_heads, self._head_size
        )
        q_rot = self.rotate_q(query[:num_actual_tokens])
        if not self._prefill_attend(q_rot, kv_cache, attn_metadata, out_3d, num_actual_tokens):
            raise RuntimeError(
                "TKV ragged verify on the Turbo prefill verify route returned used_native=False; "
                "there is no fallback kernel."
            )
        mma_stats.record("verify_prefill")
        if not self._o_proj_folded:
            self._finish_output(out_3d)
        return output

    def _refuse_tree_mask_off_the_prefill_verify_route(
        self, attn_metadata: TkvMetadataView, num_actual_tokens: int, num_seqs: int
    ) -> None:
        "Raise when an ancestor mask cannot be honored on this route."
        block_m = int(self._mtp_block_m or 1)
        if not self._is_uniform_verify(attn_metadata, num_actual_tokens, num_seqs):
            raise ValueError(
                f"ancestor_mask (tree verify) was passed to a chunk that is not an "
                f"MTP verify block (mtp_enabled={self._mtp_enabled}, block_m="
                f"{block_m}, num_tokens={num_actual_tokens}, num_seqs={num_seqs}, "
                f"routing cap={_mtp_decode_block_m_max()}). The mask indexes "
                f"block-local node ids, so it is defined only where a verify block "
                f"exists."
            )
        if self._prefill_attend is None:
            raise RuntimeError(
                "ancestor_mask (tree verify) needs the Turbo prefill kernel verify route and this "
                "core has no prefill engine bound, so there is no kernel that "
                "takes a mask."
            )
        decode = self._decode_attend
        routes = getattr(decode, "verify_routes_to_prefill", None) if decode is not None else None
        if decode is None or routes is None or not routes(block_m, tree=True):
            raise RuntimeError(
                f"ancestor_mask (tree verify) needs the Turbo prefill kernel verify route, but a "
                f"block_m={block_m} verify chunk on this core is served by "
                f"{type(decode).__name__ if decode is not None else 'no decode engine'}, "
                f"whose kernel has no mask argument — the tree would be served as "
                f"the chain its rows are laid out as. the Turbo prefill kernel owns the verify band "
                f"when TKV_MTP_PREFILL_SPLIT is on, and unconditionally above the "
                f"split-K register ceiling."
            )

    def _attend_block_sparse(
        self, query, kv_cache, attn_metadata, output, num_actual_tokens, block_sparse
    ) -> torch.Tensor:
        """Attend each query token over only its selected KV blocks, from the cache.

        ``attn_metadata._tq_block_sparse`` is a
        :class:`~tkv.kernels.cuda.prefill.block_sparse.BlockSparseKV` over the
        step's q rows; the step's own keys are read back from the cache the
        store just wrote, so no bf16 bypass or fresh-diagonal seam applies.
        """
        if self._prefill_attend is None:
            raise RuntimeError("block-sparse attention needs the int8 prefill engine")
        q_rot = self.rotate_q(query[:num_actual_tokens])
        out_3d = output[:num_actual_tokens].view(
            num_actual_tokens, self._num_heads, self._head_size
        )
        if not self._prefill_attend(
            q_rot, kv_cache, attn_metadata, out_3d, num_actual_tokens, block_sparse=block_sparse
        ):
            raise RuntimeError(f"TKV {self._engine_name!r} engine declined block-sparse attention")
        if not self._o_proj_folded:
            self._finish_output(out_3d)
        return output

    def attend_step(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        kv_cache: torch.Tensor,
        attn_metadata: TkvMetadataView,
        output: torch.Tensor,
        num_actual_tokens: int,
        *,
        ancestor_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Run bypass, rotation, and attention. Call compress_store first; ancestor_mask is supported only on the prefill verify route."
        self._bind_cache_layout(kv_cache)
        # 1. Phase-1 prefill bypass: when the per-step gate passes, run
        #    the native turbo_attn_cute_bypass kernel on fresh bf16 K/V instead of
        #    the codec round-trip, via the prefill engine's fold-in
        #    ``bypass_first_chunk=True`` code path. Compress (caller's
        #    responsibility) already populated the archive for future
        #    decode/continuation reads.
        num_seqs = int(attn_metadata.seq_lens.shape[0])
        max_q = int(attn_metadata.max_query_len)
        max_s = int(attn_metadata.max_seq_len)
        # ``_tq_bypass_safe`` is part of the TkvAttnExtras Protocol —
        # every engine integration of TKV is contractually required to
        # populate it. Any engine seam where this attribute is missing
        # is an integration bug, not a runtime fallback case.
        bypass_safe = bool(attn_metadata._tq_bypass_safe)
        if ancestor_mask is not None:
            self._refuse_tree_mask_off_the_prefill_verify_route(
                attn_metadata, num_actual_tokens, num_seqs
            )

        block_sparse = getattr(attn_metadata, "_tq_block_sparse", None)
        if block_sparse is not None:
            return self._attend_block_sparse(
                query, kv_cache, attn_metadata, output, num_actual_tokens, block_sparse
            )

        if ancestor_mask is None and self._is_ragged_verify(attn_metadata):
            return self._attend_ragged_verify(
                query, key, value, kv_cache, attn_metadata, output, num_actual_tokens, num_seqs
            )

        # A mixed batch (decode rows beside prompt rows) has ``bypass_safe``
        # False and runs the batch-global path below: ONE fresh-diagonal
        # prefill launch over every row, where a first-chunk row is a row
        # with no cached prefix and a decode row a one-token varlen row.

        should_bypass = self.should_bypass(num_seqs, max_q, max_s, bypass_safe)

        if should_bypass and self._prefill_attend is not None:
            if ancestor_mask is not None:
                raise RuntimeError(
                    "ancestor_mask (tree verify) reached the first-chunk bf16 bypass, "
                    "which attends a fresh prefill chunk. A verify block reads an "
                    "accumulated prefix, so this dispatch means the shape is not the "
                    "verify block the mask's block-local node ids name."
                )
            # Route through the prefill engine with
            # bypass_first_chunk=True (the native turbo_attn_cute_bypass kernel).
            # The bypass attends on fresh bf16 tensors, so pre-rotation
            # (rotate_q) is correctly skipped. The output is in natural
            # V basis; when the o_proj fold is active the folded
            # ``W_o`` expects rotated-basis input, so apply the inverse
            # of ``rotate_output`` (natural→rotated) below before the
            # projection composes.
            out_3d = output[:num_actual_tokens].view(
                num_actual_tokens, self._num_heads, self._head_size
            )
            ok = self._prefill_attend(
                query,
                kv_cache,
                attn_metadata,
                out_3d,
                num_actual_tokens,
                bypass_first_chunk=True,
                raw_query=query,
                raw_key=key,
                raw_value=value,
            )
            if not ok:
                raise RuntimeError(
                    f"Prefill engine {self._engine_name!r} declined bypass "
                    "(returned False). Engines that opt into the inline "
                    "bypass fold must handle bypass_first_chunk."
                )
            if self._o_proj_folded:
                self.inverse_rotate_output(out_3d)
            return output
        # Bypass-miss tally: the prefill engine's own counter tracks it.
        if (
            self._bypass_enabled
            and not self.is_kv_sharing
            and self._prefill_attend is not None
            and hasattr(type(self._prefill_attend), "misses")
        ):
            type(self._prefill_attend).misses += 1

        # 2. Pre-rotate Q.
        #
        # When TKV_FUSE_QROT=on AND the batch is a single-token decode
        # OR MTP-verify shape, the decode/MTP kernel owns the rotation
        # — we skip self.rotate_q here and feed raw Q to the attend
        # wrapper. The wrapper inspects ``self._fuse_q_rot`` and routes
        # to the fused kernel variant (uploading the prescale once per
        # layer per kernel module).
        #
        # Any shape that ISN'T decode-or-MTP (prefill, fallback) still
        # goes through the legacy rotate_q path — the fused prologue
        # is wired only in the unified decode kernel (BLOCK_M=1 and
        # BLOCK_M>1) and the split-K kernels.
        q_actual = query[:num_actual_tokens]
        is_single_token_decode = num_actual_tokens == num_seqs
        is_mtp_verify = self._is_uniform_verify(attn_metadata, num_actual_tokens, num_seqs)
        is_decode_or_mtp = is_single_token_decode or is_mtp_verify

        # A chain verify kept on the tensor-core verify (or union-page packed
        # stream-K with _tq_page_token_mask) takes no Hadamard prologue, so
        # the core rotates its Q; OSCAR rotation stays in the verify launch.
        has_page_mask = getattr(attn_metadata, "_tq_page_token_mask", None) is not None
        keep = getattr(self._decode_attend, "keeps_verify_on_mma", None)
        fuse_hadamard = (
            self._fuse_q_rot
            and not (is_mtp_verify and has_page_mask)
            and not (
                is_mtp_verify
                and keep is not None
                and keep(
                    self._mtp_block_m,
                    **_verify_launch(num_seqs, int(self._mtp_block_m)),
                )
            )
        )
        fuse_this_step = (
            (fuse_hadamard or getattr(self, "_fuse_oscar", False))
            and is_decode_or_mtp
            and self._decode_attend is not None
        )
        if fuse_this_step:
            q_rot = q_actual  # raw Q — kernel does the rotation
        else:
            q_rot = self.rotate_q(q_actual)

        out_3d = output[:num_actual_tokens].view(
            num_actual_tokens, self._num_heads, self._head_size
        )

        # 3. Attend dispatch: decode/MTP shapes go to the decode
        #    engine; everything else goes to the prefill engine.
        used_native = False
        used_decode = False
        if is_decode_or_mtp and self._decode_attend is not None:
            # A tree verify was checked onto the prefill route above.
            if ancestor_mask is None:
                used_native = self._decode_attend(q_rot, kv_cache, attn_metadata, out_3d)
            used_decode = used_native
            if used_native and is_mtp_verify:
                mma_stats.record("verify_split_k")
            # High-K MTP verify: the register-resident decode kernel holds
            # all K query rows per thread, so it spills past its spill-free
            # block_m ceiling (see decode_attend._mtp_gate_block_m_max) and
            # declines (used_native=False) for K above it. Such verify
            # chunks are batched-query attention — route them to the Turbo prefill kernel
            # (native Arbi split-D) prefill path (tensor-core MMA,
            # registers O(tile) not O(K), so K scales to the routing cap).
            # The Turbo prefill kernel path expects ROTATED Q; when the fused-rotation
            # prologue was selected, q_rot is the RAW query (the decode
            # kernel does the WHT internally), so rotate on demand here —
            # mirroring the fallback's fb_q handling below.
            if not used_native and is_mtp_verify and self._prefill_attend is not None:
                if has_page_mask:
                    raise RuntimeError(
                        "Union-page verify with _tq_page_token_mask was declined by DecodeAttend "
                        "and cannot fall back to the prefill kernel (which ignores page_token_mask)."
                    )
                # Host guard against the low-block_m the Turbo prefill kernel verify footgun.
                #
                # the Turbo prefill kernel verify serves only the high-K band — block_m at or above
                # ``_prefill_verify_min_block_m()``. A low-band chunk reaching
                # it faults inside the CuTeDSL kernel as a device-side
                # assert. Refuse here, before the launch, so
                # the cause is a legible Python error rather than a poisoned
                # CUDA context.
                _fa4_min = _prefill_verify_min_block_m()
                if self._mtp_block_m < _fa4_min:
                    raise RuntimeError(
                        f"TKV MTP verify chunk (block_m={self._mtp_block_m}) "
                        f"was declined by the split-K decode kernel and routed "
                        f"to the Turbo prefill kernel, but the Turbo prefill kernel verify is validated only for block_m "
                        f">= {_fa4_min}. block_m in [2, {_fa4_min - 1}] must be "
                        f"served by split-K."
                    )
                hk_q = q_rot if not fuse_this_step else self.rotate_q(q_actual)
                used_native = self._prefill_attend(
                    hk_q,
                    kv_cache,
                    attn_metadata,
                    out_3d,
                    num_actual_tokens,
                    ancestor_mask=ancestor_mask,
                )
                if used_native:
                    mma_stats.record("verify_prefill")
        elif self._prefill_attend is not None:
            declaration = getattr(attn_metadata, "_tq_mixed_verify", None)
            mode = (
                getattr(attn_metadata, "_tq_mixed_verify_mode", self._mixed_verify_split)
                if declaration is not None
                else "off"
            )
            enabled = declaration is not None and mode == "on"
            if enabled and ancestor_mask is None:
                from tkv.runtime._mixed_verify import attend_mixed_verify

                used_native = attend_mixed_verify(
                    self, q_actual, q_rot, key, value, kv_cache, attn_metadata, out_3d, declaration
                )
            split = used_native
            if not split:
                # A mixed step's decode rows go to the decode kernel, as in a
                # pure decode step (tkv.runtime._decode_rows).
                decode_rows = decode_rows_for(
                    self, q_actual, q_rot, kv_cache, attn_metadata, out_3d,
                    ancestor_mask=ancestor_mask,
                )  # fmt: skip
                # Fresh-diagonal continuation prefill: attend the current chunk in
                # fresh bf16 and only the cached past compressed-from-cache, then
                # LSE-merge. Deletes the compress→dequant round-trip the unified
                # path pays on the current chunk. Declines (False) fall through to
                # the unified Turbo prefill kernel paged call below (which reads the whole
                # sequence, incl. the just-compressed current chunk, from cache).
                if self._fresh_diagonal_eligible():
                    used_native = self._attend_fresh_diagonal(
                        q_rot,
                        q_actual,
                        key,
                        value,
                        kv_cache,
                        attn_metadata,
                        out_3d,
                        num_actual_tokens,
                        decode_rows=decode_rows,
                    )
                if not used_native:
                    kw = {"decode_rows": decode_rows} if decode_rows is not None else {}
                    used_native = self._prefill_attend(
                        q_rot, kv_cache, attn_metadata, out_3d, num_actual_tokens, **kw
                    )
            # mma_stats keeps a captured step's share apart itself.
            if declaration is not None and used_native:
                if split:
                    mma_stats.record("mixed_verify_split")
                elif enabled:
                    mma_stats.record("mixed_verify_declined")
                else:
                    mma_stats.record("mixed_verify_combined")

        if not used_native:
            # Strict dispatch: a native decline always raises. There is
            # no fallback kernel — masking a binding-arg / kernel-shape
            # bug behind a silent fallback is worse than a loud crash.
            raise RuntimeError(
                f"TKV {self._engine_name!r} engine returned "
                f"used_native=False (num_tokens={num_actual_tokens}, "
                f"num_seqs={num_seqs}, "
                f"is_decode_or_mtp={is_decode_or_mtp}). "
                f"There is no fallback kernel — fix the native path."
            )

        # 4. Post-rotate output — unless the o_proj fold has already
        #    absorbed ``folded_v_R_inv`` into the model's
        #    ``self_attn.o_proj.weight``, in which case the matmul is
        #    a no-op (identity on the attended output). ``rotate_output``
        #    stays callable for the TKV_O_PROJ_FOLD=off ablation arm.
        oscar_output_fused = (
            used_decode and getattr(self, "_fuse_oscar", False) and not self._o_proj_folded
        )
        if not self._o_proj_folded and not oscar_output_fused:
            self._finish_output(out_3d)
        return output

    def forward(
        self,
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        kv_cache: torch.Tensor,
        attn_metadata: TkvMetadataView,
        output: torch.Tensor,
        num_actual_tokens: int,
        *,
        ancestor_mask: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Run compression, bypass, rotation, and attention for one step."
        self._bind_cache_layout(kv_cache)
        if not self.is_kv_sharing:
            # Fresh-diagonal prefill steps get the codec-basis rotated chunk
            # emitted for free from the compress WHT. Gate shared with SGLang's
            # call site — see :meth:`emit_rotated_for`.
            emit_rotated = self.emit_rotated_for(attn_metadata, num_actual_tokens)
            self._store_step(
                query, key, value, kv_cache, attn_metadata, num_actual_tokens, emit_rotated
            )
        try:
            return self.attend_step(
                query,
                key,
                value,
                kv_cache,
                attn_metadata,
                output,
                num_actual_tokens,
                ancestor_mask=ancestor_mask,
            )
        finally:
            self._q_oscar_pre = None
