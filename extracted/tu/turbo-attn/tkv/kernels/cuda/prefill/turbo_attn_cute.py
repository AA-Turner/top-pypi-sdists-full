# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Native CuTeDSL prefill kernel for TQ-compressed K/V."
# INVARIANT: do NOT add `from __future__ import annotations` — string-
# typing breaks CuTeDSL's @cute.struct metaclass field validation.

import math
from collections.abc import Callable
from functools import partial
from types import SimpleNamespace

import cuda.bindings.driver as cuda
import cutlass
import cutlass.cute as cute
from cutlass import Float32, Int32, Uint32, const_expr
from cutlass.base_dsl.arch import Arch
from cutlass.cute.nvgpu import warp

from tkv.kernels import _smem_budget
from tkv.kernels.cuda.prefill import turbo_attn_cute_base as _tp_base
from tkv.kernels.cuda.prefill.turbo_attn_cute_base import _TurboAttnCuteBase
from tkv.kernels.cute import (
    AttentionMask,
    BlockInfo,
    BlockSparseTensors,
    NamedBarrierFwd,
    SeqlenInfoQK,
    Softmax,
    layout_utils,
)
from tkv.kernels.cute import ampere_helpers as sm80_utils
from tkv.kernels.cute import utils as fa_utils

# Warp-spec named-barrier ids (HW barriers 0-15; 0 = __syncthreads,
# 1-6 = NamedBarrierFwd). FULL[s]: producer→consumer stage publish;
# FREE[s]: consumer→producer stage release.
_WS_FULL0, _WS_FULL1, _WS_FREE0, _WS_FREE1 = 8, 9, 10, 11
# Producer warp-group size (threads). Fixed at one warpgroup: 4 warps
# mirror the 4-warp cooperative fill the uniform kernel already uses.
_WS_PRODUCER_THREADS = 128


class TurboAttnCute(_TurboAttnCuteBase):
    "Native sep-KV prefill kernel for TQ-compressed K/V."

    def __init__(
        self,
        *args,
        pipeline_v: bool = False,
        packed_smem_k: bool = False,
        packed_smem_v: bool = False,
        packed_stage_k: bool = False,
        warp_spec: bool = False,
        reg_prefetch: bool = False,
        dual_o: bool = False,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        # Register prefetch of the NEXT block's packed words and norms on the
        # uniform (non-warp-spec) codec mainloop. Validated where the full
        # configuration is known (``_reg_prefetch_on``): the bypass subclass
        # sets ``async_fill`` only after this constructor returns.
        self.reg_prefetch = bool(reg_prefetch)
        # ── Arch gate ──
        # This is a pure SM80-class kernel: the m16n8k16 MMA + a universal-
        # copy (non-TMA) epilogue, no Hopper st.matrix. The DSL autodetects
        # the live arch (sm_90a on Hopper, sm_100a / sm_120a on Blackwell, sm_121a on GB10),
        # and every arch-keyed helper the kernel calls reads ``self.arch``:
        # at >= sm_90 ``get_smem_store_atom`` in ``epilogue_split_d`` would
        # select the ``StMatrix8x8x16bOp`` store atom, whose register->smem
        # layout does not match this kernel's SM80 MMA-C fragment and
        # scrambles O (seen on sm_120 at D=128). Forcing sm_80 makes every
        # such decision match the datapath the kernel emits; the cubin is
        # still built for the live arch, where all of it is legal.
        self.arch = Arch.sm_80
        # The Turbo prefill kernel's V pipelining across the disjoint sV slab (V dequant
        # issued before the QK gemm).
        self.pipeline_v = bool(pipeline_v)
        # Producer/consumer warp specialization: a 256-thread CTA whose
        # LAST 4 warps own Q cp.async + the K/V dequant STS fills into
        # double-buffered (num_stages=2) sK/sV slabs, while the FIRST 4
        # warps own the MMA/softmax/epilogue datapath (tiled MMA stays
        # (4,1,1) over 128 threads, so fragment layouts and accumulation
        # order match the uniform kernel). Roles hand off stages via a
        # named-barrier FULL/FREE ring.
        self.warp_spec = bool(warp_spec)
        if self.warp_spec:
            assert self.num_threads == 128 + _WS_PRODUCER_THREADS, (
                f"warp_spec requires num_threads=256 (4 MMA + 4 producer "
                f"warps), got {self.num_threads}"
            )
            assert self.num_stages == 2, (
                f"warp_spec requires num_stages=2 (FULL/FREE stage ring), got {self.num_stages}"
            )
            assert not packed_smem_k, "warp_spec and packed_smem_k are mutually exclusive"
            # The producer ring counts its own block iterations
            # (``_p_iters``) off n_block_max/n_block_min and hands stages
            # to the consumer through a FULL/FREE named-barrier ring. A
            # split-KV consumer that walks a sub-range would desynchronise
            # that ring. Refuse loudly rather than deadlock; the
            # dispatcher already routes split-KV to the uniform path.
            assert not self.split_kv, (
                "warp_spec and split-KV (num_splits > 1) are mutually exclusive"
            )
            assert not self.is_local, "warp_spec does not support local attention"
            # Subsumed by the producer ring; left on, the async-fill pipev
            # prologue/prefetch would run outside the role split.
            self.pipeline_v = False
        # async_fill: the load_K/load_V hooks ISSUE cp.async G2S copies
        # instead of synchronous dequant/gather STS, and the mainloop
        # owns the commit/wait/barrier schedule (the Turbo prefill kernel's num_stages=1
        # parity: V(n) issued before the QK gemm, K(n-1) prefetched
        # after it). False here — the TQ codec's inline dequant is
        # synchronous ALU work; the bypass subclass
        # (``TurboAttnCuteBypass``) flips it to True.
        self.async_fill = False
        # Packed-smem K: keep K PACKED (u32 words) in a double-buffered
        # smem slab (cp.async byte copy) and dequant at MMA-B-fragment
        # fill time inside the QK gemm (Marlin-style).
        # Replaces the dequant-at-load K path: sK bf16 (tile_n * D * 2
        # bytes) becomes sKp u32 (2 stages * tile_n * (D/8 + 4) * 4
        # bytes) and the G2S K path becomes a true async byte copy that
        # is prefetched one n_block ahead. K4 + sep-KV + dense only;
        # the dispatcher gates eligibility (see _resolve_splitd_packed_k).
        self.packed_smem_k = bool(packed_smem_k)
        if self.packed_smem_k:
            assert not self.async_fill, "packed_smem_k and async_fill are mutually exclusive"
            assert self.k_bit_width == 4, (
                f"packed_smem_k supports K4 only, got k_bit_width={self.k_bit_width}"
            )
            assert not self.is_paged, "packed_smem_k does not support paged KV"
            assert self.tile_hdim % 16 == 0
            # u32 words per packed K row at bw=4 (8 nibbles/word).
            self.kp_words = self.tile_hdim // 8
            # Padded row stride (u32 words): +4 keeps 16B alignment for
            # cp.async and makes the 8 rows a warp touches per
            # (n-tile, k-block) LDS phase hit distinct banks.
            self.kp_row_stride = self.kp_words + 4
            self.kp_stages = 2
        # Packed-smem V (phase 2): same inversion for the PV gemm's
        # B-operand (Vt). The bf16 sV slab disappears; packed V rows
        # ride the same double-buffered cp.async prefetch as K, and
        # dequant happens in the PV-gemm fragment fill (4 rows × 1
        # nibble per thread per (d-tile, k-block); the nibble shift is
        # lane-constant). pipeline_v becomes moot (no V STS stream).
        self.packed_smem_v = bool(packed_smem_v)
        if self.packed_smem_v:
            assert self.packed_smem_k, "packed_smem_v requires packed_smem_k"
            assert self.v_bit_width == 4, (
                f"packed_smem_v supports V4 only, got v_bit_width={self.v_bit_width}"
            )
            assert self.tile_hdimv == self.tile_hdim, (
                "packed_smem_v assumes hdim_v == hdim (shares kp_* geometry)"
            )
        # Staged K dequant (phase 2): instead of the 4x-warp-duplicated
        # B-fragment fill, all warps cooperatively dequant one 16-wide
        # k-block SLICE per gemm step into a 2-slot bf16 staging buffer
        # (packed smem -> bf16 slice, exact bf16(cent*norm) numerics)
        # and consume it via the normal ldmatrix path. One CTA barrier
        # per k-block. K G2S stays the packed cp.async double-buffer.
        # Mutually exclusive with packed_smem_v (a V k-slice spans the
        # full head_dim - staging it would blow the 3-CTA smem budget).
        self.packed_stage_k = bool(packed_stage_k) and self.packed_smem_k
        if self.packed_stage_k:
            assert not self.packed_smem_v, "packed_stage_k is mutually exclusive with packed_smem_v"
            assert (self.tile_n * 16) % self.num_threads == 0
            self.kst_elems_per_thread = (self.tile_n * 16) // self.num_threads
            assert self.kst_elems_per_thread in (4, 8, 16), (
                f"packed_stage_k: unsupported tile_n={self.tile_n} / "
                f"num_threads={self.num_threads} split"
            )

        # ── Route 1: O/V head-dim split (spill-free D>=512) ───────────
        # Decouple the PV/O accumulator width (tile_hdimv) from the QK
        # contraction width (tile_hdim). At head_dim >= 512 acc_O is
        # tile_m*tile_hdimv/num_threads = 256 fp32/thread — past the
        # 255-reg cap → forced full spill. Splitting the 512-wide O into
        # ``o_dsplit`` disjoint column passes reduces ``tile_hdimv`` to the
        # per-pass width and drops acc_O to 128/thread (spill-free). Every
        # smem/acc/copy layout below is built from the (reduced)
        # ``tile_hdimv``; the two-pass loop writes the full O in halves.
        self.o_dsplit = self._resolve_o_dsplit()
        if self.o_dsplit > 1:
            assert self.tile_hdimv % self.o_dsplit == 0, (
                f"o_dsplit={self.o_dsplit} must divide tile_hdimv={self.tile_hdimv}"
            )
            # o_dsplit>1 (Route 1 O/V split) needs a TWO-PASS consumer,
            # and the warp-spec ring is single-pass (D<=256), so
            # o_dsplit>1 + warp_spec would drop every column half but the
            # first. The two-pass loop rides the synchronous
            # ``_consumer_mainloop`` instead.
            assert not self.warp_spec, (
                f"o_dsplit={self.o_dsplit} (Route 1 O/V split) is mutually "
                f"exclusive with warp_spec (the warp-spec consumer is single-pass)"
            )
            # Split-KV composes: ``epilogue_split_partial`` takes the same
            # ``d_tile`` as ``epilogue_split_d`` and writes this pass's
            # column half into the full-D partial buffer, with the LSE
            # (per token/head, not per column half) stored on pass 0 only.
            # The pairing is non-warp-spec by construction — the warp-spec
            # constructor already refuses split-KV — so it rides the
            # synchronous two-pass ``_consumer_mainloop``.
            self.tile_hdimv = self.tile_hdimv // self.o_dsplit

        # ── Dual O groups: the Route 1 passes run side by side ─────────
        # Route 1 computes the O halves one after the other, each pass
        # re-filling K, re-running QK and the softmax, on a 4-warp CTA that
        # leaves one warp per scheduler with nothing to switch to while
        # its MMA chains and fills wait. ``dual_o`` runs the halves
        # CONCURRENTLY as two 4-warp groups of one 256-thread CTA: group g
        # is exactly pass g — the same QK, softmax and PV instruction
        # sequence on the same tiles, writing O columns
        # [g*tile_hdimv, (g+1)*tile_hdimv) — so every output element is
        # bit-identical to the two-pass kernel. What the groups share is
        # the per-block work that does not depend on the half: one K fill
        # and one full-width V fill per block (all 256 threads), one Q
        # load, one walk of the packed KV. The cost is a full-width sV
        # slab (tile_n x tile_hdim) in place of the half-width one.
        self.dual_o = bool(dual_o)
        self.o_groups = 2 if self.dual_o else 1
        if self.dual_o:
            assert self.o_dsplit == 2, (
                f"dual_o needs the Route 1 split (o_dsplit=2), got {self.o_dsplit}"
            )
            assert not self.warp_spec and not self.packed_smem_k
            assert self.num_threads == 2 * 128, (
                f"dual_o runs two 4-warp groups (num_threads=256), got {self.num_threads}"
            )
            assert self.num_stages == 1
        # Sequential O/V passes: the Route 1 split not covered by groups.
        self.o_passes = self.o_dsplit // self.o_groups

    def _resolve_o_dsplit(self) -> int:
        "Resolve the output head-dimension split factor."
        if self.tile_hdim >= 512 and not self.packed_smem_k:
            return 2
        return 1

    def _get_tiled_mma(self):
        "Build tiled MMA operators for QK and PV."
        if self.warp_spec:
            mma_threads = self.num_threads - _WS_PRODUCER_THREADS
        else:
            # dual_o: each O group is its own 4-warp MMA tiling.
            mma_threads = self.num_threads // self.o_groups
        mma_op = warp.MmaF16BF16Op(self.dtype, Float32, (16, 8, 16))
        mma_k = 16
        self.mma_k_qk = mma_k
        tiled_mma_qk = cute.make_tiled_mma(
            mma_op,
            (mma_threads // 32, 1, 1),
            permutation_mnk=(mma_threads // 32 * 16, 16, mma_k),
        )
        tiled_mma_pv = cute.make_tiled_mma(
            mma_op,
            (mma_threads // 32, 1, 1),
            permutation_mnk=(mma_threads // 32 * 16, 16, mma_k),
        )
        return tiled_mma_qk, tiled_mma_pv

    def _setup_attributes(self):
        "Build the shared-memory layouts for sep-KV prefill."
        from tkv.kernels.cute import ampere_helpers as _sm80_utils

        sKV_layout_atom = _sm80_utils.get_smem_layout_atom(self.dtype, self.tile_hdim)
        sQ_layout_atom = sKV_layout_atom
        sO_layout_atom = _sm80_utils.get_smem_layout_atom(self.dtype, self.tile_hdimv)

        self.sQ_layout = cute.tile_to_shape(
            sQ_layout_atom,
            (self.tile_m, self.tile_hdim),
            (0, 1),
        )
        # The codec ring stages packed codes, not bf16 tiles: one bf16 slab each.
        _slab_stages = 1 if self.codec_ring else self.num_stages
        self.sK_layout = cute.tile_to_shape(
            sKV_layout_atom,
            (self.tile_n, self.tile_hdim, _slab_stages),
            (0, 1, 2),
        )
        # sV is a DISJOINT slab (see ``_get_shared_storage_cls``). It
        # shares sK's layout object when hdim_v == hdim; under the Route 1
        # O/V split (tile_hdimv < tile_hdim) it gets its own reduced-width
        # layout so the slab is only tile_hdimv wide.
        # dual_o: one full-width V slab both O groups read their half of.
        if self.tile_hdim == self.tile_hdimv or self.dual_o:
            self.sV_layout = self.sK_layout
        else:
            self.sV_layout = cute.tile_to_shape(
                sO_layout_atom,
                (self.tile_n, self.tile_hdimv, _slab_stages),
                (0, 1, 2),
            )
        # dual_o: the same full-width slab with its column halves as a
        # trailing group mode (see ``kernel_split_d``).
        self.sV_groups_layout = None
        if self.dual_o:
            self.sV_groups_layout = cute.tile_to_shape(
                sO_layout_atom,
                (self.tile_n, self.tile_hdimv, self.num_stages, self.o_groups),
                (0, 1, 2, 3),
            )
        # sO reuses sQ's smem iterator in the epilogue. dual_o: one O
        # staging tile per group, side by side in sQ's slab (both groups'
        # tiles together are exactly sQ's size: tile_hdim = 2 x tile_hdimv),
        # sliced by group in ``_sO_view``.
        self.sO_layout = cute.tile_to_shape(
            sO_layout_atom,
            (self.tile_m, self.tile_hdimv, self.o_groups)
            if self.dual_o
            else (
                self.tile_m,
                self.tile_hdimv,
            ),
            (0, 1, 2) if self.dual_o else (0, 1),
        )
        self.sP_layout = None

        from cutlass.cute.nvgpu import cpasync as _cpasync

        universal_copy_bits = 128
        async_copy_elems = universal_copy_bits // self.dtype.width
        atom_async_copy = cute.make_copy_atom(
            _cpasync.CopyG2SOp(cache_mode=_cpasync.LoadCacheMode.GLOBAL),
            self.dtype,
            num_bits_per_copy=universal_copy_bits,
        )
        atom_universal_copy = cute.make_copy_atom(
            cute.nvgpu.CopyUniversalOp(),
            self.dtype,
            num_bits_per_copy=universal_copy_bits,
        )
        # Q copy shaped for full tile_hdim.
        q_copy_bits = universal_copy_bits
        q_copy_elems = q_copy_bits // self.dtype.width
        atom_async_copy_Q = cute.make_copy_atom(
            _cpasync.CopyG2SOp(cache_mode=_cpasync.LoadCacheMode.GLOBAL),
            self.dtype,
            num_bits_per_copy=q_copy_bits,
        )
        tQ_dim1 = sQ_layout_atom.outer.shape[1] // q_copy_elems
        assert self.num_Q_load_threads % tQ_dim1 == 0
        tQ_layout = cute.make_ordered_layout(
            (self.num_Q_load_threads // tQ_dim1, tQ_dim1),
            order=(1, 0),
        )
        assert self.tile_m % tQ_layout.shape[0] == 0
        # K copy shaped for tile_hdim; V/O copies for tile_hdimv (they
        # differ only under the Route 1 O/V split — when tile_hdimv ==
        # tile_hdim the sO/sKV atoms coincide and these are byte-identical
        # to the K copy).
        # The K value chunk is 8 elements: the codec fills decode one
        # packed word per chunk, so the chunk-per-lane geometry is part
        # of the fill contract.
        k_copy_elems = 8
        atom_async_copy_K = cute.make_copy_atom(
            _cpasync.CopyG2SOp(
                cache_mode=_cpasync.LoadCacheMode.GLOBAL
                if k_copy_elems * self.dtype.width == 128
                else _cpasync.LoadCacheMode.ALWAYS
            ),
            self.dtype,
            num_bits_per_copy=k_copy_elems * self.dtype.width,
        )
        tKV_dim1 = sKV_layout_atom.outer.shape[1] // k_copy_elems
        if self.dual_o and self.num_producer_threads // tKV_dim1 > self.tile_n:
            # 256 fill threads over a short tile: spread each row over more
            # threads so the thread layout spans tile_n rows, not more.
            tKV_dim1 = self.num_producer_threads // self.tile_n
            assert (self.tile_hdim // k_copy_elems) % tKV_dim1 == 0
        assert self.num_producer_threads % tKV_dim1 == 0
        tK_layout = cute.make_ordered_layout(
            (self.num_producer_threads // tKV_dim1, tKV_dim1),
            order=(1, 0),
        )
        # O copies keep the base (self.dtype) element width.
        o_copy_elems = universal_copy_bits // self.dtype.width
        tKVv_dim1 = sO_layout_atom.outer.shape[1] // o_copy_elems
        if self.dual_o:
            # The full-width V slab is filled exactly like K.
            tV_layout = tK_layout
        else:
            assert self.num_producer_threads % tKVv_dim1 == 0
            tV_layout = cute.make_ordered_layout(
                (self.num_producer_threads // tKVv_dim1, tKVv_dim1),
                order=(1, 0),
            )
        tO_layout = cute.make_ordered_layout(
            (self.num_epilogue_threads // tKVv_dim1, tKVv_dim1),
            order=(1, 0),
        )
        assert self.tile_m % tO_layout.shape[0] == 0
        vQ_layout = cute.make_layout((1, q_copy_elems))
        vK_layout = cute.make_layout((1, k_copy_elems))
        vQKV_layout = cute.make_layout((1, async_copy_elems))
        vO_layout = cute.make_layout((1, o_copy_elems))
        self.gmem_tiled_copy_Q = cute.make_tiled_copy_tv(atom_async_copy_Q, tQ_layout, vQ_layout)
        self.gmem_tiled_copy_K = cute.make_tiled_copy_tv(atom_async_copy_K, tK_layout, vK_layout)
        self.gmem_tiled_copy_V = cute.make_tiled_copy_tv(atom_async_copy, tV_layout, vQKV_layout)
        self.gmem_tiled_copy_O = cute.make_tiled_copy_tv(atom_universal_copy, tO_layout, vO_layout)

        # ── Packed-smem K: u32 packed-word slab + cp.async ────────────
        if self.packed_smem_k:
            # (tile_n, kp_words, stages) with a padded row stride; no
            # swizzle — the fragment fill does scalar u32 LDS with a
            # bank-conflict-free padded stride instead of ldmatrix.
            self.sKp_layout = cute.make_layout(
                (self.tile_n, self.kp_words, self.kp_stages),
                stride=(self.kp_row_stride, 1, self.kp_row_stride * self.tile_n),
            )
            atom_async_copy_kp = cute.make_copy_atom(
                _cpasync.CopyG2SOp(cache_mode=_cpasync.LoadCacheMode.GLOBAL),
                cutlass.Int32,
                num_bits_per_copy=128,
            )
            kp_thr_per_row = self.kp_words // 4  # 16B (4 u32) per copy
            assert self.num_producer_threads % kp_thr_per_row == 0
            kp_rows_per_pass = self.num_producer_threads // kp_thr_per_row
            assert self.tile_n % kp_rows_per_pass == 0, (
                f"packed_smem_k: tile_n={self.tile_n} must be a multiple of "
                f"{kp_rows_per_pass} copy rows/pass"
            )
            tKp_layout = cute.make_ordered_layout((kp_rows_per_pass, kp_thr_per_row), order=(1, 0))
            vKp_layout = cute.make_layout((1, 4))
            self.gmem_tiled_copy_Kp = cute.make_tiled_copy_tv(
                atom_async_copy_kp, tKp_layout, vKp_layout
            )
            # Staged-dequant slice buffer: 2 slots of one 16-wide
            # k-block, swizzled for ldmatrix consumption.
            if self.packed_stage_k:
                _kst_atom = _sm80_utils.get_smem_layout_atom(self.dtype, 16)
                self.sKst_layout = cute.tile_to_shape(_kst_atom, (self.tile_n, 16, 2), (0, 1, 2))
            else:
                self.sKst_layout = None
        else:
            self.sKp_layout = None
            self.gmem_tiled_copy_Kp = None
            self.sKst_layout = None

    def _get_shared_storage_cls(self):
        "Create the shared-memory storage class for the kernel."
        sQ_struct = cute.struct.Align[
            cute.struct.MemRange[self.dtype, cute.cosize(self.sQ_layout)], 1024
        ]
        sKV_struct = cute.struct.Align[
            cute.struct.MemRange[self.dtype, cute.cosize(self.sK_layout)], 1024
        ]
        # sV is sized from its own layout: equal to sKV_struct without the
        # Route 1 split, half-width (tile_hdimv < tile_hdim) with it.
        sV_elems = cute.cosize(self.sV_layout)
        sV_struct = cute.struct.Align[cute.struct.MemRange[self.dtype, sV_elems], 1024]

        if self.packed_smem_k:
            # Packed-smem K: sK bf16 slab replaced by the packed u32
            # double-buffer (4x smaller + pad). sV keeps the
            # dequant-at-load bf16 slab.
            sKp_struct = cute.struct.Align[
                cute.struct.MemRange[cutlass.Int32, cute.cosize(self.sKp_layout)], 1024
            ]
            # fp32 K-centroid table (16 entries at K4, 64 B): the
            # fragment fill's runtime-indexed lookup goes to smem
            # (conflict-free — ≤32 words, same-index is a broadcast)
            # instead of a per-element global load. fp32 (not bf16
            # + norm-folding): a bf16(cent) table with the norm
            # folded into acc_S columns drifts up to 1.6e-2 vs the
            # baseline's bf16(cent·norm) elements — outside the
            # parity budget (measured, phase 2).
            sCentK_struct = cute.struct.Align[
                cute.struct.MemRange[Float32, self.k_n_centroids], 128
            ]

            if self.packed_smem_v:
                # Packed V too: bf16 sV slab gone; packed u32
                # double-buffer (same geometry as sKp) + fp32
                # V-centroid table.
                sVp_struct = cute.struct.Align[
                    cute.struct.MemRange[cutlass.Int32, cute.cosize(self.sKp_layout)],
                    1024,
                ]
                sCentV_struct = cute.struct.Align[
                    cute.struct.MemRange[Float32, self.v_n_centroids], 128
                ]

                @cute.struct
                class SharedStorageSepKVPackedKV:
                    sVp: sVp_struct
                    sKp: sKp_struct
                    sCentK: sCentK_struct
                    sCentV: sCentV_struct
                    sQ: sQ_struct

                return SharedStorageSepKVPackedKV

            if self.packed_stage_k:
                sKst_struct = cute.struct.Align[
                    cute.struct.MemRange[self.dtype, cute.cosize(self.sKst_layout)],
                    1024,
                ]

                @cute.struct
                class SharedStorageSepKVPackedKStaged:
                    sV: sKV_struct
                    sKp: sKp_struct
                    sKst: sKst_struct
                    sCentK: sCentK_struct
                    sQ: sQ_struct

                return SharedStorageSepKVPackedKStaged

            @cute.struct
            class SharedStorageSepKVPackedK:
                sV: sKV_struct
                sKp: sKp_struct
                sCentK: sCentK_struct
                sQ: sQ_struct

            return SharedStorageSepKVPackedK

        if self.cent_smem or self.codec_ring:
            # The inline-dequant fills gather every element's centroid; a
            # CTA-resident copy turns those gathers into LDS instead of
            # LDG through L1 (see ``_cent_elems``). The codec ring's struct is
            # built either way; a table read through L1 keeps a one-entry stub.
            _staged = self.cent_smem
            sCentK_struct = cute.struct.Align[
                cute.struct.MemRange[
                    self._cent_dtype(self.vq_mode_k),
                    self._cent_elems(self.k_bit_width, self.vq_mode_k) if _staged else 1,
                ],
                128,
            ]
            sCentV_struct = cute.struct.Align[
                cute.struct.MemRange[
                    self._cent_dtype(self.vq_mode_v),
                    self._cent_elems(self.v_bit_width, self.vq_mode_v) if _staged else 1,
                ],
                128,
            ]

            if self.codec_ring:
                _kw, _vw = self._ring_words()
                _ns = self.tile_n * self.num_stages
                sKw_struct = cute.struct.Align[cute.struct.MemRange[Int32, _kw * _ns], 128]
                sVw_struct = cute.struct.Align[cute.struct.MemRange[Int32, _vw * _ns], 128]
                sKn_struct = cute.struct.Align[cute.struct.MemRange[cutlass.BFloat16, 2 * _ns], 128]

                if self.q_in_regs:
                    _qkv = max(
                        cute.cosize(self.sQ_layout),
                        cute.cosize(self.sK_layout) + cute.cosize(self.sV_layout),
                    )
                    sQKV_struct = cute.struct.Align[cute.struct.MemRange[self.dtype, _qkv], 1024]

                    @cute.struct
                    class SharedStorageCodecRingQ:
                        sQKV: sQKV_struct
                        sCentK: sCentK_struct
                        sCentV: sCentV_struct
                        sKw: sKw_struct
                        sVw: sVw_struct
                        sKn: sKn_struct
                        sVn: sKn_struct

                    return SharedStorageCodecRingQ

                @cute.struct
                class SharedStorageCodecRing:
                    sV: sV_struct
                    sK: sKV_struct
                    sCentK: sCentK_struct
                    sCentV: sCentV_struct
                    sQ: sQ_struct
                    sKw: sKw_struct
                    sVw: sVw_struct
                    sKn: sKn_struct
                    sVn: sKn_struct

                return SharedStorageCodecRing

            @cute.struct
            class SharedStorageSepKVCent:
                sV: sV_struct
                sK: sKV_struct
                sCentK: sCentK_struct
                sCentV: sCentV_struct
                sQ: sQ_struct

            return SharedStorageSepKVCent

        @cute.struct
        class SharedStorageSepKV:
            sV: sV_struct
            sK: sKV_struct
            sQ: sQ_struct

        return SharedStorageSepKV

    @property
    def kv_ring(self) -> bool:
        """K/V cp.async ring of ``num_stages`` slabs: each block's K and V are issued
        ``num_stages`` blocks ahead, over the CTA's own [n_block_min, n_block_max)."""
        return (
            self.async_fill
            and self.num_stages > 1
            and not self.warp_spec
            and not self.packed_smem_k
            and self.o_dsplit == 1
            and not self.dual_o
            and not getattr(self, "sync_v_fill", False)
        )

    @property
    def codec_ring(self) -> bool:
        """Packed-code ring of ``num_stages`` stages: each block's packed words and norms
        are cp.async-issued ``num_stages`` blocks ahead over the CTA's own range, then
        dequantized from smem into single-stage sK / sV."""
        return (
            getattr(self, "codec_ring_format", False)
            and not self.async_fill
            and self.num_stages > 1
            and not self.warp_spec
            and not self.packed_smem_k
            and not self.reg_prefetch
            and self.o_dsplit == 1
            and not self.dual_o
            and not self.check_hdim_oob
            and not self.check_hdim_v_oob
            and (self.tile_hdim * self.k_bit_width) % 128 == 0
            and (self.tile_hdimv * self.v_bit_width) % 128 == 0
        )

    @property
    def q_in_regs(self) -> bool:
        """Under the codec ring at a full-k Q fragment (D <= 128): each MMA warp keeps
        its Q fragment in registers for the whole mainloop, so the bf16 K/V tiles
        reuse sQ's smem."""
        return self.codec_ring and self.tile_hdim <= 128

    def _ring_words(self) -> tuple[int, int]:
        """int32 words per packed K row and per packed V row."""
        return self.tile_hdim * self.k_bit_width // 32, self.tile_hdimv * self.v_bit_width // 32

    @property
    def _reg_prefetch_on(self) -> bool:
        "Whether register prefetch is enabled for the uniform codec mainloop."
        if not self.reg_prefetch:
            return False
        ok = (
            not self.warp_spec
            and not self.async_fill
            and not self.packed_smem_k
            and self.pipeline_v
            and self.k_bit_width == 4
            and self.v_bit_width == 4
            and hasattr(self, "prefetch_block_K")
        )
        assert ok, (
            "reg_prefetch needs the uniform synchronous codec mainloop with "
            "pipeline_v and K4/V4 (got warp_spec="
            f"{self.warp_spec}, async_fill={self.async_fill}, packed_smem_k="
            f"{self.packed_smem_k}, pipeline_v={self.pipeline_v}, bw="
            f"{self.k_bit_width}/{self.v_bit_width})"
        )
        return True

    @property
    def cent_smem(self) -> bool:
        """Whether the inline-dequant fills read their centroid tables from
        a CTA-resident smem copy rather than gmem. Only the synchronous
        codec fills gather centroids at all; the packed-K path stages its
        own table, and the bypass's cp.async fill has none. Tables too wide
        to stage without costing a CTA per SM are read through L1
        (:func:`~tkv.kernels.cuda.prefill.codebook_staging.stages_codebook`)."""
        from tkv.kernels.cuda.prefill.codebook_staging import stages_codebook

        return (
            (not self.async_fill)
            and (not self.packed_smem_k)
            and stages_codebook(self.k_bit_width, self.v_bit_width, self.vq_mode_k, self.vq_mode_v)
        )

    @staticmethod
    def _cent_dtype(vq_mode: bool):
        "Return the shared-memory element type for a codebook."
        return cutlass.Float16 if vq_mode else Float32

    @staticmethod
    def _cent_elems(bit_width: int, vq_mode: bool) -> int:
        "Return the number of entries in a codebook."
        return 2 * (4 ** int(bit_width)) if vq_mode else (1 << int(bit_width))

    @cute.jit
    def _sO_view(self, sQ: cute.Tensor, sO_layout, o_group=None):
        """The epilogue's O staging tile over sQ's slab (this O group's,
        under ``dual_o``)."""
        if const_expr(self.dual_o):
            return cute.make_tensor(sQ.iterator, sO_layout)[None, None, o_group]
        return cute.make_tensor(sQ.iterator, sO_layout)

    @cute.jit
    def _epilogue_store_lse(
        self,
        lse: cute.Tensor,
        mLSE: cute.Tensor,
        seqlen: SeqlenInfoQK,
        tiled_mma: cute.TiledMma,
        tidx: Int32,
        m_block: Int32,
        head_idx: Int32,
        batch_idx: Int32,
    ):
        "Write row-wise log-sum-exp values."
        tile_hdimv_c: cutlass.Constexpr = self.tile_hdimv
        cO = cute.make_identity_tensor((self.tile_m, tile_hdimv_c))
        mLSE_cur = seqlen.offset_batch_Q(mLSE, batch_idx, dim=2)[None, head_idx]
        if const_expr(not self.pack_gqa):
            gLSE = cute.local_tile(mLSE_cur, (self.tile_m,), (m_block,))
            gLSE_exp_layout = cute.append(
                gLSE.layout, cute.make_layout((tile_hdimv_c,), stride=(0,))
            )
            gLSE_expanded = cute.make_tensor(gLSE.iterator, gLSE_exp_layout)
            thr_mma = tiled_mma.get_slice(tidx)
            taccOgLSE = layout_utils.reshape_acc_to_mn(thr_mma.partition_C(gLSE_expanded))
            assert cute.size(taccOgLSE, mode=[0]) == cute.size(lse)
            taccOcO = layout_utils.reshape_acc_to_mn(thr_mma.partition_C(cO))
            t0accOcO = layout_utils.reshape_acc_to_mn(tiled_mma.get_slice(0).partition_C(cO))
            if taccOcO[0][1] == 0:
                for m in cutlass.range(cute.size(taccOgLSE.shape[1]), unroll_full=True):
                    if t0accOcO[m, 0][0] < seqlen.seqlen_q - m_block * self.tile_m - taccOcO[0][0]:
                        taccOgLSE[m, 0] = lse[m]
        else:
            from tkv.kernels.cute import PackGQA

            pack_gqa_lse = PackGQA(
                self.tile_m,
                tile_hdimv_c,
                self.check_hdim_v_oob,
                self.qhead_per_kvhead,
            )
            pack_gqa_lse.store_LSE(mLSE_cur, lse, tiled_mma, tidx, m_block, seqlen.seqlen_q)

    @cute.jit
    def epilogue_split_d(
        self,
        acc_O: cute.Tensor,
        lse: cute.Tensor,
        mO: cute.Tensor,
        mLSE: cute.Tensor | None,
        sO: cute.Tensor,
        seqlen: SeqlenInfoQK,
        gmem_tiled_copy_O: cute.TiledCopy,
        tiled_mma: cute.TiledMma,
        tidx: Int32,
        m_block: Int32,
        head_idx: Int32,
        batch_idx: Int32,
        d_tile: cutlass.Constexpr = 0,
        write_lse: cutlass.Constexpr = True,
        d_tile_rt=None,
        lse_pred=None,
    ):
        "Write the output tile and optional row-wise log-sum-exp."
        tile_hdimv_c: cutlass.Constexpr = self.tile_hdimv
        d_col = d_tile if const_expr(d_tile_rt is None) else d_tile_rt
        # dual_o: both groups stage O over sQ, which the other group's QK
        # may still be reading — the staging barriers span the whole CTA.
        epi_bar_threads: cutlass.Constexpr = (
            self.num_threads if self.dual_o else self.num_epilogue_threads
        )

        # acc_O (fp32 registers) → rO (dtype)
        rO = cute.make_fragment_like(acc_O, self.dtype)
        rO.store(acc_O.load().to(self.dtype))

        cute.arch.barrier(
            barrier_id=int(NamedBarrierFwd.Epilogue),
            number_of_threads=epi_bar_threads,
        )

        smem_copy_atom_O = fa_utils.get_smem_store_atom(
            self.arch.major * 10 + self.arch.minor, self.dtype
        )
        smem_thr_copy_O = cute.make_tiled_copy_C(smem_copy_atom_O, tiled_mma).get_slice(tidx)
        taccOrO = smem_thr_copy_O.retile(rO)
        taccOsO = smem_thr_copy_O.partition_D(sO)
        cute.copy(smem_copy_atom_O, taccOrO, taccOsO)

        # Identity tensor for coordinates / predicates.
        cO = cute.make_identity_tensor((self.tile_m, tile_hdimv_c))

        # Write LSE (row-wise) — see ``_epilogue_store_lse``.
        if const_expr(write_lse and mLSE is not None):
            if const_expr(lse_pred is None):
                self._epilogue_store_lse(
                    lse, mLSE, seqlen, tiled_mma, tidx, m_block, head_idx, batch_idx
                )
            else:
                if lse_pred:
                    self._epilogue_store_lse(
                        lse, mLSE, seqlen, tiled_mma, tidx, m_block, head_idx, batch_idx
                    )

        cute.arch.barrier(
            barrier_id=int(NamedBarrierFwd.Epilogue),
            number_of_threads=epi_bar_threads,
        )

        gmem_thr_copy_O = gmem_tiled_copy_O.get_slice(tidx)
        tOsO = gmem_thr_copy_O.partition_S(sO)
        tOrO = cute.make_fragment_like(tOsO, self.dtype)
        cute.autovec_copy(tOsO, tOrO)

        mO_cur = seqlen.offset_batch_Q(mO, batch_idx, dim=3, ragged=False)[None, None, head_idx]

        if const_expr(not self.pack_gqa):
            # gO only exists on the non-packed path: local_tile on the
            # packed ((h, S_q), D) M mode would fail CuTe layout division
            # for non-divisible tile_m; the packed path stores through
            # PackGQA.store_O's per-row pointers instead.
            gO = cute.local_tile(mO_cur, (self.tile_m, tile_hdimv_c), (m_block, d_col))
            tOgO = gmem_thr_copy_O.partition_D(gO)
            tOcO = gmem_thr_copy_O.partition_S(cO)
            t0OcO = gmem_tiled_copy_O.get_slice(0).partition_S(cO)
            tOpO = fa_utils.predicate_k(tOcO, limit=mO.shape[1] - d_col * tile_hdimv_c)
            for rest_m in cutlass.range_constexpr(cute.size(tOrO.shape[1])):
                if t0OcO[0, rest_m, 0][0] < seqlen.seqlen_q - m_block * self.tile_m - tOcO[0][0]:
                    cute.copy(
                        gmem_tiled_copy_O,
                        tOrO[None, rest_m, None],
                        tOgO[None, rest_m, None],
                        pred=tOpO[None, rest_m, None]
                        if const_expr(self.check_hdim_v_oob)
                        else None,
                    )
        else:
            from tkv.kernels.cute import PackGQA

            # store_O writes ``tile_hdimv_c`` columns from each row's
            # d=0 base pointer; shift the D-origin by the pass offset so
            # this pass's half lands in columns [d_tile*tile_hdimv, ...).
            mO_pass = mO_cur
            if const_expr(d_tile_rt is not None):
                mO_pass = cute.domain_offset((0, d_tile_rt * tile_hdimv_c), mO_cur)
            elif const_expr(d_tile != 0):
                mO_pass = cute.domain_offset((0, d_tile * tile_hdimv_c), mO_cur)
            pack_gqa_obj = PackGQA(
                self.tile_m, tile_hdimv_c, self.check_hdim_v_oob, self.qhead_per_kvhead
            )
            pack_gqa_obj.store_O(mO_pass, tOrO, gmem_tiled_copy_O, tidx, m_block, seqlen.seqlen_q)

    @cute.jit
    def epilogue_split_partial(
        self,
        acc_O: cute.Tensor,
        lse: cute.Tensor,
        mOaccum: cute.Tensor,
        mLSEaccum: cute.Tensor,
        seqlen: SeqlenInfoQK,
        tiled_mma: cute.TiledMma,
        tidx: Int32,
        m_block: Int32,
        head_idx: Int32,
        split_idx: Int32,
        d_tile: cutlass.Constexpr = 0,
        write_lse: cutlass.Constexpr = True,
        d_tile_rt=None,
        lse_pred=None,
    ):
        "Store this CTA's output and log-sum-exp partials."
        cO = cute.make_identity_tensor((self.tile_m, self.tile_hdimv))
        thr_mma = tiled_mma.get_slice(tidx)
        taccOcO_raw = thr_mma.partition_C(cO)
        taccOcO = layout_utils.reshape_acc_to_mn(taccOcO_raw)
        acc_O_mn = layout_utils.reshape_acc_to_mn(acc_O)
        n_rows: cutlass.Constexpr = cute.size(acc_O_mn, mode=[0])
        n_cols: cutlass.Constexpr = cute.size(acc_O_mn, mode=[1])
        assert cute.size(lse) == n_rows
        assert cute.size(taccOcO, mode=[0]) == n_rows

        ratio: cutlass.Constexpr = self.qhead_per_kvhead if self.pack_gqa else 1
        # Only lane-column 0 of each row owns the LSE (mirrors
        # PackGQA.store_LSE's guard on the un-reshaped C partition).
        lse_lane = taccOcO_raw[0][1] == 0
        # ``taccOcO`` coordinates are PASS-relative ([0, tile_hdimv), the
        # post-split width); the partial buffer is full-D. Shift by this
        # pass's column origin so the halves land disjointly, and keep
        # the OOB predicate against the FULL head_dim_v (which is what
        # ``check_hdim_v_oob`` was resolved from, before the o_dsplit
        # division of tile_hdimv). o_dsplit == 1 ⇒ d_col_off == 0 ⇒
        # byte-identical to the pre-split store.
        # dual_o passes the group's column tile at runtime (``d_tile_rt``).
        if const_expr(d_tile_rt is None):
            d_col_off = d_tile * self.tile_hdimv
        else:
            d_col_off = d_tile_rt * self.tile_hdimv
        hdim_v_limit = mOaccum.shape[3]

        for r in cutlass.range_constexpr(n_rows):
            row = m_block * self.tile_m + taccOcO[r, 0][0]
            # Packed rows past the sequence belong to no query.
            if row < seqlen.seqlen_q * ratio:
                if const_expr(self.pack_gqa):
                    q_tok = row // ratio
                    q_head = head_idx * ratio + (row - q_tok * ratio)
                else:
                    q_tok = row
                    q_head = head_idx
                tok = q_tok + seqlen.offset_q
                for c in cutlass.range_constexpr(n_cols):
                    col = taccOcO[r, c][1] + d_col_off
                    if const_expr(self.check_hdim_v_oob):
                        if col < hdim_v_limit:
                            mOaccum[split_idx, tok, q_head, col] = acc_O_mn[r, c]
                    else:
                        mOaccum[split_idx, tok, q_head, col] = acc_O_mn[r, c]
                if const_expr(write_lse):
                    _lse_ok = lse_lane
                    if const_expr(lse_pred is not None):
                        _lse_ok = lse_lane and lse_pred
                    if _lse_ok:
                        mLSEaccum[split_idx, tok, q_head] = lse[r]

    @cute.jit
    def _gemm_qk_a2(
        self,
        thr_mma: cute.TiledMma,
        acc: cute.Tensor,
        tSrQ2: cute.Tensor,
        tSrK: cute.Tensor,
        tSsQ: cute.Tensor,
        tSsK: cute.Tensor,
        smem_thr_copy_Q: cute.TiledCopy,
        smem_thr_copy_K: cute.TiledCopy,
    ):
        "Compute QK GEMM using a double-buffered A fragment."
        tSrQ2_cv = smem_thr_copy_Q.retile(tSrQ2)
        tSrK_cv = smem_thr_copy_K.retile(tSrK)
        n_k: cutlass.Constexpr = cute.size(tSsQ.shape[2])
        cute.copy(smem_thr_copy_Q, tSsQ[None, None, 0], tSrQ2_cv[None, None, 0])
        cute.copy(smem_thr_copy_K, tSsK[None, None, 0], tSrK_cv[None, None, 0])
        for k in cutlass.range_constexpr(n_k):
            if k < n_k - 1:
                cute.copy(
                    smem_thr_copy_Q, tSsQ[None, None, k + 1], tSrQ2_cv[None, None, (k + 1) % 2]
                )
                cute.copy(smem_thr_copy_K, tSsK[None, None, k + 1], tSrK_cv[None, None, k + 1])
            cute.gemm(thr_mma, acc, tSrQ2[None, None, k % 2], tSrK[None, None, k], acc)

    @cute.jit
    def _gemm_qk_packed_b(
        self,
        thr_mma: cute.TiledMma,
        acc: cute.Tensor,
        tSrQ: cute.Tensor,
        tSrK: cute.Tensor,
        tSsQ: cute.Tensor,
        smem_thr_copy_Q: cute.TiledCopy,
        fill_B: Callable,
    ):
        "Compute QK GEMM with a packed, manually filled B operand."
        tSrQ_copy_view = smem_thr_copy_Q.retile(tSrQ)
        n_k: cutlass.Constexpr = cute.size(tSsQ.shape[2])
        cute.copy(smem_thr_copy_Q, tSsQ[None, None, 0], tSrQ_copy_view[None, None, 0])
        fill_B(0)
        for k in cutlass.range_constexpr(n_k):
            if k < n_k - 1:
                cute.copy(
                    smem_thr_copy_Q, tSsQ[None, None, k + 1], tSrQ_copy_view[None, None, k + 1]
                )
                fill_B(k + 1)
            cute.gemm(thr_mma, acc, tSrQ[None, None, k], tSrK[None, None, k], acc)

    @cute.jit
    def _gemm_qk_staged_b(
        self,
        thr_mma: cute.TiledMma,
        acc: cute.Tensor,
        tSrQ: cute.Tensor,
        tSrK: cute.Tensor,
        tSsQ: cute.Tensor,
        sKst: cute.Tensor,
        smem_thr_copy_Q: cute.TiledCopy,
        smem_thr_copy_K: cute.TiledCopy,
        stage_fill: Callable,
    ):
        "Compute QK GEMM using staged K slices."
        tSrQ_cv = smem_thr_copy_Q.retile(tSrQ)
        tSrK_cv = smem_thr_copy_K.retile(tSrK)
        n_k: cutlass.Constexpr = cute.size(tSsQ.shape[2])
        cute.copy(smem_thr_copy_Q, tSsQ[None, None, 0], tSrQ_cv[None, None, 0])
        stage_fill(0)
        cute.arch.barrier()
        for k in cutlass.range_constexpr(n_k):
            tSsK_st = smem_thr_copy_K.partition_S(sKst[None, None, k % 2])
            cute.copy(smem_thr_copy_K, tSsK_st[None, None, 0], tSrK_cv[None, None, k])
            if k < n_k - 1:
                cute.copy(smem_thr_copy_Q, tSsQ[None, None, k + 1], tSrQ_cv[None, None, k + 1])
                stage_fill(k + 1)
            cute.gemm(thr_mma, acc, tSrQ[None, None, k], tSrK[None, None, k], acc)
            if k < n_k - 1:
                cute.arch.barrier()

    @cute.jit
    def _gemm_pv_packed_b(
        self,
        thr_mma: cute.TiledMma,
        acc: cute.Tensor,
        tCrA: cute.Tensor,
        tCrB: cute.Tensor,
        fill_B: Callable,
    ):
        "Compute PV GEMM with a manually filled packed Vt operand."
        n_k: cutlass.Constexpr = cute.size(tCrA.shape[2])
        fill_B(0)
        for k in cutlass.range_constexpr(n_k):
            if k < n_k - 1:
                fill_B(k + 1)
            cute.gemm(thr_mma, acc, tCrA[None, None, k], tCrB[None, None, k], acc)

    @cute.jit
    def apply_score_mod(
        self,
        thr_mma,
        head_idx: Int32,
        m_block: Int32,
        acc_S: cute.Tensor,
        n_block: Int32,
        seqlen: SeqlenInfoQK,
        softmax_scale: Float32,
        aux_tensors,
    ):
        "Apply soft-cap and ALiBi bias to a QK tile."
        if n_block < 0:
            n_block = 0
        acc_S_mn = layout_utils.reshape_acc_to_mn(acc_S, transpose=False)
        cS = cute.make_identity_tensor((self.tile_m, self.tile_n))
        tScS_mn = layout_utils.reshape_acc_to_mn(thr_mma.partition_C(cS), transpose=False)
        t0ScS_mn = layout_utils.reshape_acc_to_mn(
            thr_mma.get_slice(0).partition_C(cS), transpose=False
        )
        thr_col_offset = tScS_mn[0][1]
        ratio: cutlass.Constexpr = self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1
        causal_shift = seqlen.seqlen_k - seqlen.seqlen_q
        mSlopes = None
        if const_expr(self.alibi):
            mSlopes = aux_tensors[1 if const_expr(self.tree_mask) else 0]
        mRbR = None
        mRbP = None
        if const_expr(self.rel_bias):
            rb_at: cutlass.Constexpr = (1 if const_expr(self.tree_mask) else 0) + (
                1 if const_expr(self.alibi) else 0
            )
            mRbR = aux_tensors[rb_at]  # [T, Hq, 16] fp32, T the packed token row
            mRbP = aux_tensors[rb_at + 1]  # [16, E] fp32
            # The per-distance logits form (tkv.rel_logits): mRbR is [T, Hq, E] and the table is a
            # one-row placeholder, so the form is a runtime shape and both share one compiled kernel.
            rb_logits = cute.size(mRbP, mode=[0]) == 1
        # exp(2 s / cap) = exp2(s * (2 log2(e) / cap)), folded with the scale.
        s_to_exp2 = softmax_scale
        if const_expr(self.softcap != 0.0):
            s_to_exp2 = softmax_scale * (2.0 * math.log2(math.e) / self.softcap)
        for r in cutlass.range_constexpr(cute.size(tScS_mn.shape[0])):
            global_row_idx = tScS_mn[r, 0][0] + m_block * self.tile_m
            q_idx = global_row_idx
            q_head = head_idx
            if const_expr(ratio != 1):
                q_idx = global_row_idx // ratio
                q_head = head_idx * ratio + (global_row_idx - q_idx * ratio)
            slope = Float32(0.0)
            if const_expr(self.alibi):
                slope = mSlopes[q_head].to(Float32)
            rel_q = q_idx + causal_shift
            q_tok = seqlen.offset_q + q_idx
            for col in cutlass.range_constexpr(cute.size(tScS_mn.shape[1])):
                x = acc_S_mn[r, col]
                if const_expr(self.softcap != 0.0):
                    e = cute.math.exp2(x * s_to_exp2, fastmath=True)
                    x = self.softcap * (1.0 - 2.0 * cute.arch.rcp_approx(e + 1.0))
                else:
                    x = x * softmax_scale
                if const_expr(self.alibi):
                    k_idx = thr_col_offset + t0ScS_mn[0, col][1] + n_block * self.tile_n
                    x = x + slope * Float32(k_idx - rel_q)
                if const_expr(self.rel_bias):
                    # bias = sum_k r[tok, head, k] * P[k, d], d = pos_q - pos_k, 0 outside [0, E):
                    # added after the softmax scale, like the ALiBi term above.
                    d_back = rel_q - (thr_col_offset + t0ScS_mn[0, col][1] + n_block * self.tile_n)
                    if d_back >= 0 and d_back < self.rel_bias_extent:
                        bias = Float32(0.0)
                        if rb_logits:
                            # A padded row of the last m-tile has no logits row: its output is dropped,
                            # and a logits row is E floats per head, so reading past the tensor faults.
                            if q_idx < seqlen.seqlen_q:
                                bias = mRbR[q_tok, q_head, d_back].to(Float32)
                        else:
                            for kk in cutlass.range_constexpr(16):
                                bias = bias + mRbR[q_tok, q_head, kk].to(Float32) * mRbP[
                                    kk, d_back
                                ].to(Float32)
                        x = x + bias
                acc_S_mn[r, col] = x

    @cute.jit
    def finalize_token_sink(
        self,
        softmax,
        learnable_sink: cute.Tensor,
        thr_mma_pv,
        m_block: Int32,
        num_head: Int32,
        seqlen: SeqlenInfoQK,
    ):
        """Finalize the softmax with a per-(token, head) sink: ``learnable_sink`` is ``[T, Hq]``
        fp32, T the packed token row (``seqlen.offset_q`` + the row's index in its sequence)."""
        row_sum_n = cute.size(softmax.row_sum)
        sink_rmem = cute.make_rmem_tensor(row_sum_n, Float32)
        cO_sink = cute.make_identity_tensor((self.tile_m, self.tile_hdimv))
        taccOcO_sink = layout_utils.reshape_acc_to_mn(thr_mma_pv.partition_C(cO_sink))
        assert cute.size(taccOcO_sink, mode=[0]) == row_sum_n
        ratio: cutlass.Constexpr = self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1
        for r in cutlass.range_constexpr(row_sum_n):
            packed_row = m_block * self.tile_m + taccOcO_sink[r, 0][0]
            q_idx = packed_row
            q_head = num_head
            if const_expr(ratio != 1):
                q_idx = packed_row // ratio
                q_head = num_head * ratio + (packed_row - q_idx * ratio)
            # A row past the sequence's end is never stored; 0 keeps its denominator finite.
            sink_rmem[r] = Float32(0.0)
            if q_idx < seqlen.seqlen_q:
                sink_rmem[r] = learnable_sink[seqlen.offset_q + q_idx, q_head]
        return softmax.finalize(sink_val=sink_rmem)

    @cute.jit
    def apply_ancestor_mask(
        self,
        thr_mma,
        acc_S: cute.Tensor,
        m_block: Int32,
        n_block: Int32,
        batch_idx: Int32,
        seqlen: SeqlenInfoQK,
        mAncestor: cute.Tensor,
    ):
        "Mask keys that are not ancestors in a tree-verify block."
        # Mirrors AttentionMask.apply_mask's coordinate derivation; this
        # kernel never swaps A/B, so ROW/COL are fixed.
        if n_block < 0:
            n_block = 0
        acc_S_mn = layout_utils.reshape_acc_to_mn(acc_S, transpose=False)
        cS = cute.make_identity_tensor((self.tile_m, self.tile_n))
        tScS_mn = layout_utils.reshape_acc_to_mn(thr_mma.partition_C(cS), transpose=False)
        # t0ScS indices are compile-time known, so the per-thread column
        # offset is added back explicitly.
        t0ScS_mn = layout_utils.reshape_acc_to_mn(
            thr_mma.get_slice(0).partition_C(cS), transpose=False
        )
        thr_col_offset = tScS_mn[0][1]
        qhead_per_kvhead_packgqa = const_expr(
            self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1
        )
        block_lo = seqlen.seqlen_k - seqlen.seqlen_q
        # Only the trailing seqlen_q keys are ancestor-discriminated; every
        # earlier key is shared prefix that every row may see. At 16k that is
        # one or two n_blocks out of ~256, so guarding the whole pass is the
        # difference between the mask costing nothing and costing per-element
        # work across the entire KV range.
        #
        # A guarded BODY, not an early return: the condition is a runtime
        # value, and an early return out of a staged conditional is not
        # structured control flow the DSL can express.
        if (n_block + 1) * self.tile_n > block_lo:
            tree_idx = batch_idx
            if mAncestor.shape[0] == 1:
                tree_idx = Int32(0)
            for r in cutlass.range_constexpr(cute.size(tScS_mn.shape[0])):
                global_row_idx = tScS_mn[r, 0][0] + m_block * self.tile_m
                node_idx = global_row_idx
                if const_expr(qhead_per_kvhead_packgqa != 1):
                    node_idx = global_row_idx // qhead_per_kvhead_packgqa
                for col in cutlass.range_constexpr(cute.size(tScS_mn.shape[1])):
                    global_col_idx = thr_col_offset + t0ScS_mn[0, col][1] + n_block * self.tile_n
                    key_idx = global_col_idx - block_lo
                    in_block = (key_idx >= 0) and (node_idx < seqlen.seqlen_q)
                    if in_block:
                        if mAncestor[tree_idx, node_idx, key_idx] == Int32(0):
                            acc_S_mn[r, col] = -cutlass.Float32.inf

    @cute.jit
    def compute_one_n_block_split_d(
        self,
        n_block: Int32,
        smem_pipe_read: Int32,
        smem_pipe_write: Int32,
        mma_params: SimpleNamespace,
        smem_copy_params: SimpleNamespace,
        softmax: Softmax,
        load_K: Callable,
        load_V: Callable,
        score_mod,
        batch_idx: Int32,
        head_idx: Int32,
        m_block: Int32,
        seqlen: SeqlenInfoQK,
        # tkv inner loader-hook: per-CTA loader bundle. ``None`` ⇒ the
        # bf16 cp.async fallback (load_K / load_V receive
        # ``loader=None``).
        cta_loader_base=None,
        aux_tensors=None,
        fastdiv_mods=None,
        mask_fn: Callable | None = None,
        issue_packed_k: Callable | None = None,
        reg_pf: SimpleNamespace | None = None,
        n_block_min: Int32 | None = None,
        ring: SimpleNamespace | None = None,
        mma_live=True,
        is_first_n_block: cutlass.Constexpr = False,
        check_inf: cutlass.Constexpr = True,
    ):
        "Compute one key/value block in the native mainloop."
        acc_shape_S = mma_params.thr_mma_qk.partition_shape_C((self.tile_m, self.tile_n))
        acc_S = cute.make_rmem_tensor(acc_shape_S, Float32)
        acc_S.fill(0.0)

        # Q cp.async wait: Q load was issued in `kernel_split_d` with
        # cp_async_commit_group() but NO immediate
        # wait/barrier. The wait happens here, on the very first n_block,
        # right before we touch sQ. Q's cp.async (G2S) has now had the
        # entire n_block-loop preamble (mask/scheduler setup + the K
        # dequant below) to land in smem. The barrier on line 455 (after
        # K load) provides the CTA-wide sync Q needs before the QK gemm
        # reads sQ — wait_group(0) here only ensures THIS thread's Q
        # cp.async writes are committed.
        # F2 hazard does not apply: Q is loaded via REAL cp.async (G2S),
        # not synchronous register-to-smem stores like the V dequant. The
        # cp.async pipeline does not interleave with MMA accumulators the
        # way per-thread STS instructions do.
        # async_fill drains via its own top-of-block wait_group(0);
        # warp_spec drains Q on the producer side before the first
        # FULL publish.
        if const_expr(
            is_first_n_block and not self.async_fill and not self.warp_spec and not self.codec_ring
        ):
            cute.arch.cp_async_wait_group(0)

        # ── Warp-spec consumer schedule ──────────────────────────────
        # K(n) and V(n) were dequant-filled into stage n%2 by the
        # producer warp group; one FULL sync publishes both (and, on
        # the first block, Q). No loads, no other barriers on the
        # consumer path — the PV-side FREE arrive lives after gemm_rs.
        # The "nocompute" oracle (turbo_attn_cute_base._ORACLE, a bench
        # diagnostic) keeps only the ring barriers on this path, which
        # measures the producer fill alone.
        _ws_compute: cutlass.Constexpr = not (self.warp_spec and _tp_base._ORACLE == "nocompute")
        if const_expr(self.warp_spec):
            _ws_stage = n_block % 2
            if _ws_stage == 0:
                cute.arch.barrier(barrier_id=_WS_FULL0, number_of_threads=self.num_threads)
            else:
                cute.arch.barrier(barrier_id=_WS_FULL1, number_of_threads=self.num_threads)
            if const_expr(_ws_compute):
                sm80_utils.gemm(
                    mma_params.thr_mma_qk,
                    acc_S,
                    mma_params.tSrQ,
                    mma_params.tSrK,
                    smem_copy_params.tSsQ,
                    smem_copy_params.tSsK[None, None, None, _ws_stage],
                    smem_copy_params.smem_thr_copy_Q,
                    smem_copy_params.smem_thr_copy_K,
                )

        # ── Packed-smem K path: K stays packed in smem ───────────────
        # The packed words for THIS block were cp.async-issued one
        # block ahead (prologue for the first block, the previous
        # block's prefetch otherwise). Sequence:
        #   1. issue the V dequant STS stream (pipeline_v) — synchronous
        #      ALU work that overlaps the in-flight packed-K cp.async;
        #   2. cp_async_wait_group(0) + barrier — packed K (and, on the
        #      first block, Q) is now CTA-visible in smem;
        #   3. prefetch block n-1's packed rows into the other stage —
        #      the cp.async has the whole QK gemm + softmax + PV gemm
        #      window to land;
        #   4. QK gemm with the manual B-fragment fill (LDS packed u32
        #      → nibble extract → centroid×norm → bf16 into the
        #      m16n8k16 B-fragment slots), interleaved per k-block with
        #      the MMAs exactly like the ldmatrix path it replaces.
        if const_expr(self.packed_smem_k):
            # Wait for this block's packed K (issued one block ahead) —
            # near-instant in steady state. The barrier makes K
            # CTA-visible AND fences the previous block's PV ldmatrix
            # reads of sV before the load_V STS below overwrite it.
            cute.arch.cp_async_wait_group(0)
            cute.arch.barrier()
            if const_expr(self.pipeline_v and not self.packed_smem_v):
                load_V(
                    n_block,
                    smem_pipe_write=Int32(0),
                    need_predicates=is_first_n_block,
                    loader=cta_loader_base,
                )
            # Prefetch next block into the other stage (rows of any
            # block below the top partial one are fully in-bounds, so
            # unpredicated). Skipped at n_block=0: there is no next
            # block, and leaving a dangling in-flight cp.async at
            # kernel exit is not worth reasoning about.
            if n_block > 0:
                issue_packed_k(n_block - 1)
                cute.arch.cp_async_commit_group()

            tScK = smem_copy_params.tScK_qk
            sKp_cur = smem_copy_params.sKp[None, None, n_block % 2]
            cent = smem_copy_params.sCentK
            norms = cta_loader_base.k_norms_3d
            n_frag_n: cutlass.Constexpr = cute.size(mma_params.tSrK, mode=[1])
            tSrK = mma_params.tSrK
            _dt = self.dtype
            # Per-row norms for this thread's B-fragment rows, hoisted
            # out of the per-k-block fill (fp32, constexpr-indexed — no
            # spill; see the b2100f1f LUT-spill hazard note). Only the
            # fragment-fill path uses them (staged path hoists one
            # norm per thread instead).
            rNorm = cute.make_rmem_tensor(n_frag_n, Float32)
            if const_expr(not self.packed_stage_k):
                for _nn in cutlass.range_constexpr(n_frag_n):
                    _n_c = tScK[0, _nn, 0][0]
                    _g_n = n_block * self.tile_n + _n_c
                    _safe_n = cutlass.max(cutlass.min(_g_n, seqlen.seqlen_k - 1), Int32(0))
                    # Bounded to the tensor: an empty trailing segment's
                    # token 0 sits one row past it (see _resolve_kv_row).
                    rNorm[_nn] = norms[
                        cta_loader_base.batch_idx,
                        cutlass.min(
                            _safe_n + cta_loader_base.offset_k, cute.size(norms, mode=[1]) - 1
                        ),
                        cta_loader_base.kv_head_idx,
                    ].to(Float32)

            def _fill_B(kb):
                # One m16n8k16 B k-block: per (n-tile, thread) the four
                # fragment elements are K[n, d0+{0,1}] and K[n, d0+8+{0,1}]
                # (d0 = 16*kb + 2*(lane%4)) — two adjacent nibbles each of
                # packed words d0>>3 and (d0>>3)+1. Dequant lands in an
                # fp32 staging fragment; one bulk convert/store per
                # k-block lets the DSL emit packed cvt.bf16x2. Exact
                # baseline numerics: bf16(cent·norm) per element.
                _stage = cute.make_fragment_like(tSrK[None, None, kb], Float32)
                for _nn in cutlass.range_constexpr(n_frag_n):
                    _c0 = tScK[0, _nn, kb]
                    _n_c = _c0[0]
                    _d0 = _c0[1]
                    _w_idx = _d0 >> 3
                    _sh = Uint32((_d0 & 7) * 4)
                    _w0 = Uint32(sKp_cur[_n_c, _w_idx])
                    _w1 = Uint32(sKp_cur[_n_c, _w_idx + 1])
                    _b0 = (_w0 >> _sh) & 0xFF
                    _b1 = (_w1 >> _sh) & 0xFF
                    _nrm = rNorm[_nn]
                    _stage[0, _nn] = cent[Int32(_b0 & 0xF)] * _nrm
                    _stage[1, _nn] = cent[Int32(_b0 >> Uint32(4))] * _nrm
                    _stage[2, _nn] = cent[Int32(_b1 & 0xF)] * _nrm
                    _stage[3, _nn] = cent[Int32(_b1 >> Uint32(4))] * _nrm
                tSrK[None, None, kb].store(_stage.load().to(_dt))

            # Rebuild the Q smem partition HERE, per block — NOT hoisted
            # to kernel scope. Hoisting it (sharing the mainloop's tSsQ)
            # measured +1.0-1.8% on the packed-K MQA cells (stage-1 A/B,
            # stage1_ab_*_gpu1*.json): the packed QK gemm's Q-side
            # ldmatrix scheduling degrades when the partition object is
            # live across the whole mainloop.
            _sQ_t = cute.local_tile(
                smem_copy_params.sQ, (self.tile_m, self.tile_hdim), (Int32(0), 0)
            )
            _tSsQ_pk = smem_copy_params.smem_thr_copy_Q.partition_S(_sQ_t)
            if const_expr(self.packed_stage_k):
                # Staged dequant: this thread owns one row x epp
                # d-elements of every slice; norm hoisted to a register
                # (one row per thread pass).
                _epp: cutlass.Constexpr = self.kst_elems_per_thread
                _tpr: cutlass.Constexpr = 16 // _epp
                _st_tidx, _, _ = cute.arch.thread_idx()
                _st_row = _st_tidx // _tpr
                _st_d0 = (_st_tidx % _tpr) * _epp
                _g_row = n_block * self.tile_n + _st_row
                _safe_row = cutlass.max(cutlass.min(_g_row, seqlen.seqlen_k - 1), Int32(0))
                _st_norm = norms[
                    cta_loader_base.batch_idx,
                    cutlass.min(
                        _safe_row + cta_loader_base.offset_k, cute.size(norms, mode=[1]) - 1
                    ),
                    cta_loader_base.kv_head_idx,
                ].to(Float32)
                _sKst = smem_copy_params.sKst
                _dt_st = self.dtype

                def _stage_fill(kb):
                    for _j in cutlass.range_constexpr(_epp):
                        _d_l = _st_d0 + _j
                        _wst = Uint32(sKp_cur[_st_row, (kb * 16 + _d_l) >> 3])
                        _ist = (_wst >> Uint32((_d_l & 7) * 4)) & 0xF
                        _sKst[_st_row, _d_l, kb % 2] = (cent[Int32(_ist)] * _st_norm).to(_dt_st)

                self._gemm_qk_staged_b(
                    mma_params.thr_mma_qk,
                    acc_S,
                    mma_params.tSrQ,
                    tSrK,
                    _tSsQ_pk,
                    _sKst,
                    smem_copy_params.smem_thr_copy_Q,
                    smem_copy_params.smem_thr_copy_K,
                    _stage_fill,
                )
            else:
                self._gemm_qk_packed_b(
                    mma_params.thr_mma_qk,
                    acc_S,
                    mma_params.tSrQ,
                    tSrK,
                    _tSsQ_pk,
                    smem_copy_params.smem_thr_copy_Q,
                    _fill_B,
                )

        # ── K load ───────────────────────────────────────────────────
        # V load happens post-softmax unless pipeline_v — see the
        # fp-drift note in the docstring. Earlier V-load attempts
        # (cp.async pipelined with QK gemm, or synchronous load_K +
        # load_V with a single barrier before QK) both produced max-abs
        # OUT drift on small-D / batched cells, because CuTeDSL's PTX
        # scheduler interleaves the V smem stores with the QK gemm's
        # MMA accumulator operations under either arrangement.
        _kv_stage = n_block % self.num_stages if const_expr(self.kv_ring) else 0
        if const_expr(not self.packed_smem_k and not self.warp_spec):
            if const_expr(self.kv_ring):
                # This block's K and V were issued num_stages blocks ago (one
                # commit group per block since); the barrier publishes them.
                cute.arch.cp_async_wait_group(self.num_stages - 1)
                cute.arch.barrier()
            elif const_expr(self.async_fill):
                if const_expr(not self.pipeline_v):
                    # No-prefetch fallback (pipev off): issue K(n) here.
                    # Safe WAR: the previous block's QK reads of sK were
                    # fenced by its PV-entry barrier.
                    load_K(
                        n_block,
                        smem_pipe_write=Int32(0),
                        need_predicates=is_first_n_block,
                        loader=cta_loader_base,
                    )
                    cute.arch.cp_async_commit_group()
                # pipev on: K(n) was cp.async-issued one block ahead
                # (kernel prologue for the first block, the previous
                # block's post-QK prefetch otherwise). Wait + publish.
                # The barrier also fences the previous block's PV
                # ldmatrix reads of sV, so the V issue below cannot
                # overwrite live reads.
                cute.arch.cp_async_wait_group(0)
                cute.arch.barrier()
                if const_expr(self.pipeline_v):
                    # Issue V(n) cp.async — its copy latency hides
                    # under the QK gemm. Deeper prefetch was tried and
                    # REJECTED with measurements (see the schedule note
                    # below the PV gemm).
                    load_V(
                        n_block,
                        smem_pipe_write=Int32(0),
                        need_predicates=is_first_n_block,
                        loader=cta_loader_base,
                    )
                    cute.arch.cp_async_commit_group()
            elif const_expr(self.codec_ring):
                # This block's codes landed num_stages blocks after their issue
                # (Q's group first). The first barrier also fences the previous
                # block's sK/sV reads, the second publishes the dequantized tiles and
                # frees the stage for the block num_stages below.
                _ring_stage = n_block % self.num_stages
                cute.arch.cp_async_wait_group(self.num_stages - 1)
                cute.arch.barrier()
                if const_expr(self.q_in_regs and is_first_n_block):
                    # Q lands first (the oldest group): every warp takes its whole
                    # fragment, then the K/V tiles may overwrite sQ's bytes.
                    cute.copy(
                        smem_copy_params.smem_thr_copy_Q,
                        smem_copy_params.tSsQ,
                        smem_copy_params.smem_thr_copy_Q.retile(mma_params.tSrQ),
                    )
                    cute.arch.barrier()
                self.fill_KV_staged(ring, _ring_stage, cta_loader_base)
                cute.arch.barrier()
                _nxt = n_block - self.num_stages
                if _nxt >= n_block_min:
                    self.stage_KV(ring, _nxt, _ring_stage, seqlen.seqlen_k, cta_loader_base)
                cute.arch.cp_async_commit_group()
            elif const_expr(reg_pf is not None):
                # Register-prefetch schedule (see ``_reg_prefetch_on``).
                # Block n's words and norms were loaded into registers
                # while block n+1 computed (or by the pass prologue for
                # the first block), so both fills below are pure
                # LDS/ALU/STS with no global read. Block n-1's loads are
                # issued in two halves: the page lookups here, before the
                # barrier, and the word/norm reads after the QK gemm,
                # once the pages have landed — so neither half makes the
                # warp wait on the other.
                _pf_next = cutlass.max(n_block - 1, Int32(0))
                load_K(
                    n_block,
                    smem_pipe_write=Int32(0),
                    need_predicates=is_first_n_block,
                    loader=cta_loader_base,
                    words=reg_pf.wk,
                    norms=reg_pf.nk,
                )
                self.prefetch_pages(
                    reg_pf.tKcK, _pf_next, seqlen.seqlen_k, cta_loader_base, reg_pf.pk
                )
                self.prefetch_pages(
                    reg_pf.tVcV, _pf_next, seqlen.seqlen_k, cta_loader_base, reg_pf.pv
                )
                cute.arch.barrier()
                load_V(
                    n_block,
                    smem_pipe_write=Int32(0),
                    need_predicates=is_first_n_block,
                    loader=cta_loader_base,
                    words=reg_pf.wv,
                    norms=reg_pf.nv,
                )
            else:
                load_K(
                    n_block,
                    smem_pipe_write=Int32(0),
                    need_predicates=is_first_n_block,
                    loader=cta_loader_base,
                )

                cute.arch.barrier()

                # The Turbo prefill kernel's V pipelining: issue the V dequant STS
                # stream before the QK gemm so the packed-V global-load
                # latency overlaps the QK MMAs. Safe: sV
                # is a disjoint slab, and the barrier above fenced the
                # previous block's PV ldmatrix reads of sV. The single
                # barrier at the top of the PV section makes these
                # writes CTA-visible before gemm_rs.
                if const_expr(self.pipeline_v):
                    load_V(
                        n_block,
                        smem_pipe_write=Int32(0),
                        need_predicates=is_first_n_block,
                        loader=cta_loader_base,
                    )

            # QK gemm accumulating into acc_S. Q is already resident in
            # sQ (loaded once per m_block before the n_block loop).
            # _gemm_qk_a2 (2-deep A fragment) matches ampere_helpers.gemm's
            # copy/mma interleave and accumulation order BIT-EXACTLY, but only
            # WINS where the full-k A fragment spills: D>=256 (decisive at
            # D=512, 128 regs/thread). At D<=128 the full fragment fits in
            # registers and the 2-deep slicing only costs ILP, so the standard
            # gemm is retained — an unconditional a2 measured a 1-6% REGRESSION
            # on the D=128 TQ hot path (sweep_r3_tq_native_d128_{pre,post}).
            # The gate mirrors the fragment shape chosen in _setup_mma_frags.
            # A warp whose 16 rows all lie past the m-block's packed query rows
            # skips both gemms: its rows are never stored.
            if mma_live:
                if const_expr(self.async_fill or self.tile_hdim >= 256):
                    self._gemm_qk_a2(
                        mma_params.thr_mma_qk,
                        acc_S,
                        mma_params.tSrQ,
                        mma_params.tSrK,
                        smem_copy_params.tSsQ,
                        smem_copy_params.tSsK[None, None, None, _kv_stage],
                        smem_copy_params.smem_thr_copy_Q,
                        smem_copy_params.smem_thr_copy_K,
                    )
                else:
                    sm80_utils.gemm(
                        mma_params.thr_mma_qk,
                        acc_S,
                        mma_params.tSrQ,
                        mma_params.tSrK,
                        smem_copy_params.tSsQ,
                        smem_copy_params.tSsK[None, None, None, 0],
                        smem_copy_params.smem_thr_copy_Q,
                        smem_copy_params.smem_thr_copy_K,
                        A_in_regs=self.q_in_regs,
                    )
            if const_expr(reg_pf is not None):
                # Second half of block n-1's prefetch: its words and norms
                # land under this block's softmax and PV gemm. Both fills
                # of block n have consumed the registers by now.
                _pf_next2 = cutlass.max(n_block - 1, Int32(0))
                self.prefetch_block_K(
                    reg_pf.tKcK,
                    _pf_next2,
                    seqlen.seqlen_k,
                    cta_loader_base,
                    reg_pf.pk,
                    reg_pf.wk,
                    reg_pf.nk,
                )
                self.prefetch_block_V(
                    reg_pf.tVcV,
                    _pf_next2,
                    seqlen.seqlen_k,
                    cta_loader_base,
                    reg_pf.pv,
                    reg_pf.wv,
                    reg_pf.nv,
                )

        # ── async pipev: publish V, prefetch next K (as the Turbo prefill kernel at ns=1) ─
        # V(n) landed; the barrier publishes it AND fences this block's
        # QK ldmatrix reads of sK, making the K(n-1) overwrite below
        # safe. The prefetch then has the whole softmax + PV window to
        # land (waited at the next block's top). Commit is
        # unconditional so wait counts stay aligned on the last block.
        #
        # SCHEDULE NOTE (hammer-loop, measured on GPU0 locked 2520):
        # two deeper-prefetch variants were tried and REJECTED —
        # (a) prefetch K+V both at post-PV, single top wait: zero
        #     overlap before the top wait; D=512 MQA cell 16.3→25.2 ms;
        # (b) split waits (wait K at top / V pre-PV, issue K post-QK /
        #     V post-PV, wait_group(1)): keeps TWO 16 KB tiles of
        #     LDGSTS in flight at D=512 — over the in-flight tracking
        #     capacity, issue-side stalls; D=512 GQA-2 60→107 ms,
        #     D=128 unchanged. This V-at-top + K-post-QK form keeps at
        #     most one tile's copies in flight and measured best.
        if const_expr(
            self.async_fill and not self.packed_smem_k and self.pipeline_v and not self.kv_ring
        ):
            cute.arch.cp_async_wait_group(0)
            cute.arch.barrier()
            if n_block > 0:
                load_K(
                    n_block - 1,
                    smem_pipe_write=Int32(0),
                    need_predicates=False,
                    loader=cta_loader_base,
                )
            cute.arch.cp_async_commit_group()

        # ── Softmax + rescale ────────────────────────────────────────
        if const_expr(_ws_compute):
            if const_expr(score_mod is not None):
                self.apply_score_mod(
                    mma_params.thr_mma_qk,
                    head_idx,
                    m_block,
                    acc_S,
                    n_block,
                    seqlen,
                    softmax.softmax_scale,
                    aux_tensors,
                )
            if const_expr(mask_fn is not None):
                mask_fn(acc_S, n_block=n_block)
            if const_expr(self.tree_mask):
                self.apply_ancestor_mask(
                    mma_params.thr_mma_qk,
                    acc_S,
                    m_block,
                    n_block,
                    batch_idx,
                    seqlen,
                    aux_tensors[0],
                )

            row_scale = softmax.online_softmax(
                acc_S, is_first=is_first_n_block, check_inf=check_inf
            )

            if const_expr(
                (self.async_fill or self.tile_hdim >= 256)
                and self.o_dsplit == 1
                and not is_first_n_block
            ):
                # Row-guarded rescale: row_scale[r] == 1.0 exactly when the
                # running row max did not change on this block (the common
                # case after the first blocks) — multiplying by 1.0 is a
                # bit-exact no-op, so the skip is numerically identical. At
                # D=512 acc_O is 256 fp32/thread and structurally SPILLED
                # to local memory, so the unconditional read-multiply-write
                # was 2 KB/thread of local traffic per n_block — the
                # dominant term of the D=512 L2-boundedness. ptxas
                # if-converts this per-lane guard into predication;
                # predicated-off lanes elide their local-memory accesses,
                # which measured BETTER than a warp-uniform vote_any branch
                # (a warp's 16 acc rows span 8 independent heads at MQA —
                # the vote almost never skips; sweep_r2_* vs sweep_r2v2_*).
                #
                # Superseded by Route 1 (o_dsplit > 1): once acc_O is split to
                # 128 fp32/thread it lives in registers, so there is no
                # spilled local traffic to elide and the plain in-register
                # rescale below is both simpler and bit-identical (x*1.0 == x).
                acc_O_mn_g = layout_utils.reshape_acc_to_mn(mma_params.acc_O)
                for _r in cutlass.range(cute.size(row_scale), unroll_full=True):
                    if row_scale[_r] != 1.0:
                        acc_O_mn_g[_r, None].store(acc_O_mn_g[_r, None].load() * row_scale[_r])
            else:
                # is_first (row_scale == 1.0, acc_O all-zero) or the spill-free
                # Route 1 path — the base in-register rescale.
                softmax.rescale_O(mma_params.acc_O, row_scale)

            # P = dtype(acc_S)
            rP = cute.make_fragment_like(acc_S, self.dtype)
            rP.store(acc_S.load().to(self.dtype))
            tOrP = layout_utils.reshape_acc_to_frgA(rP)
        else:
            # "nocompute" oracle: no P, no PV below (the ring barriers
            # still run).
            tOrP = None

        # ── PV accumulation over d-chunks ────────────────────────────
        # Packed-smem V: Vt's B fragment is filled straight from the
        # packed sVp stage (already CTA-visible via this block's pre-QK
        # wait+barrier). No sV STS exist, so no PV-entry barrier is
        # needed at all — the only smem writers between here and the
        # next block's barrier are the prefetch cp.asyncs into the
        # OTHER stage.
        if const_expr(self.packed_smem_v):
            tScVt = smem_copy_params.tScVt_pv
            sVp_cur = smem_copy_params.sVp[None, None, n_block % 2]
            cent_v = smem_copy_params.sCentV
            norms_v = cta_loader_base.v_norms_3d
            tOrVt_f = mma_params.tOrVt
            n_frag_d: cutlass.Constexpr = cute.size(tOrVt_f, mode=[1])
            n_frag_kb: cutlass.Constexpr = cute.size(tOrVt_f, mode=[2])
            _dtv = self.dtype
            # Per-row norms for this thread's Vt-fragment rows: the 4
            # slot rows per k-block are (d-tile)-invariant, so 4 fp32
            # regs per k-block cover the whole fill.
            rNormV = cute.make_rmem_tensor(4 * n_frag_kb, Float32)
            for _kb in cutlass.range_constexpr(n_frag_kb):
                for _vi in cutlass.range_constexpr(4):
                    _r_c = tScVt[_vi, 0, _kb][1]
                    _g_r = n_block * self.tile_n + _r_c
                    _safe_r = cutlass.max(cutlass.min(_g_r, seqlen.seqlen_k - 1), Int32(0))
                    rNormV[_kb * 4 + _vi] = norms_v[
                        cta_loader_base.batch_idx,
                        cutlass.min(
                            _safe_r + cta_loader_base.offset_k, cute.size(norms_v, mode=[1]) - 1
                        ),
                        cta_loader_base.kv_head_idx,
                    ].to(Float32)

            def _fill_B_v(kb):
                # One m16n8k16 Vt k-block: per (d-tile, thread) the four
                # fragment slots are V[r0+{0,1,8,9}, d] (r0 = 16*kb +
                # 2*(lane%4), d = slot-invariant per d-tile) — the SAME
                # nibble of one packed word from 4 different rows. The
                # nibble shift 4*(d&7) is lane-constant across tiles.
                # Exact baseline numerics: bf16(cent·norm) per element.
                for _dd in cutlass.range_constexpr(n_frag_d):
                    _c0 = tScVt[0, _dd, kb]
                    _d = _c0[0]
                    _w_idx = _d >> 3
                    _shv = Uint32((_d & 7) * 4)
                    _stage4 = cute.make_fragment_like(tOrVt_f[None, _dd, kb], Float32)
                    for _vi in cutlass.range_constexpr(4):
                        _r_c = tScVt[_vi, _dd, kb][1]
                        _wv = Uint32(sVp_cur[_r_c, _w_idx])
                        _iv = (_wv >> _shv) & 0xF
                        _stage4[_vi] = cent_v[Int32(_iv)] * rNormV[kb * 4 + _vi]
                    tOrVt_f[None, _dd, kb].store(_stage4.load().to(_dtv))

            self._gemm_pv_packed_b(
                mma_params.thr_mma_pv,
                mma_params.acc_O,
                tOrP,
                tOrVt_f,
                _fill_B_v,
            )

        # Warp-spec PV: sV[stage] was published by this block's FULL
        # sync (no barrier needed here); release the stage to the
        # producer AFTER gemm_rs — bar.arrive's membar.cta orders the
        # PV smem reads before the producer's next STS to this stage.
        if const_expr(self.warp_spec):
            if const_expr(_ws_compute):
                sm80_utils.gemm_rs(
                    mma_params.thr_mma_pv,
                    mma_params.acc_O,
                    tOrP,
                    mma_params.tOrVt,
                    smem_copy_params.tOsVt[None, None, None, n_block % 2],
                    smem_copy_params.smem_thr_copy_V,
                )
            if (n_block % 2) == 0:
                cute.arch.barrier_arrive(barrier_id=_WS_FREE0, number_of_threads=self.num_threads)
            else:
                cute.arch.barrier_arrive(barrier_id=_WS_FREE1, number_of_threads=self.num_threads)

        if const_expr(not self.packed_smem_v and not self.warp_spec):
            if const_expr(self.async_fill):
                if const_expr(not self.pipeline_v and not self.kv_ring):
                    # Post-softmax V (no-prefetch fallback): fence this
                    # block's QK reads, issue + drain the V copies.
                    cute.arch.barrier()
                    load_V(
                        n_block,
                        smem_pipe_write=Int32(0),
                        need_predicates=is_first_n_block,
                        loader=cta_loader_base,
                    )
                    cute.arch.cp_async_commit_group()
                    cute.arch.cp_async_wait_group(0)
                    cute.arch.barrier()
                # pipev on: V already published by the post-QK wait +
                # barrier — nothing to do.
            elif const_expr(self.codec_ring):
                pass  # sV was published before the QK gemm.
            elif const_expr(self.pipeline_v):
                # V was dequanted into sV before the QK gemm; one
                # barrier makes those STS visible to all warps'
                # ldmatrix before gemm_rs.
                cute.arch.barrier()
            else:
                # Fence this block's QK-gemm smem reads, then dequant V
                # into sV and publish it CTA-wide before gemm_rs.
                cute.arch.barrier()

                load_V(
                    n_block,
                    smem_pipe_write=Int32(0),
                    need_predicates=is_first_n_block,
                    loader=cta_loader_base,
                )
                cute.arch.barrier()

            if mma_live:
                sm80_utils.gemm_rs(
                    mma_params.thr_mma_pv,
                    mma_params.acc_O,
                    tOrP,
                    mma_params.tOrVt,
                    smem_copy_params.tOsVt[None, None, None, _kv_stage],
                    smem_copy_params.smem_thr_copy_V,
                )
            if const_expr(self.kv_ring):
                # Refill this block's stage with the block num_stages below it once
                # every warp is past its reads; one commit group per block keeps
                # the top-of-block wait count exact.
                _nxt = n_block - self.num_stages
                if _nxt >= n_block_min:
                    cute.arch.barrier()
                    load_K(
                        _nxt,
                        smem_pipe_write=_kv_stage,
                        need_predicates=False,
                        loader=cta_loader_base,
                    )
                    load_V(
                        _nxt,
                        smem_pipe_write=_kv_stage,
                        need_predicates=False,
                        loader=cta_loader_base,
                    )
                cute.arch.cp_async_commit_group()

    @cute.kernel
    def kernel_split_d(
        self,
        mQ: cute.Tensor,
        mK: cute.Tensor,
        mV: cute.Tensor,
        mO: cute.Tensor,
        mLSE: cute.Tensor | None,
        mCuSeqlensQ: cute.Tensor | None,
        mCuSeqlensK: cute.Tensor | None,
        mSeqUsedQ: cute.Tensor | None,
        mSeqUsedK: cute.Tensor | None,
        softmax_scale_log2: Float32,
        softmax_scale: Float32 | None,
        window_size_left: Int32 | None,
        window_size_right: Int32 | None,
        sQ_layout: cute.ComposedLayout,
        sK_layout: cute.ComposedLayout,
        sV_layout: cute.ComposedLayout,
        sO_layout: cute.ComposedLayout,
        sP_layout,
        sKp_layout,
        sKst_layout,
        sV_groups_layout,
        gmem_tiled_copy_Q: cute.TiledCopy,
        gmem_tiled_copy_K: cute.TiledCopy,
        gmem_tiled_copy_V: cute.TiledCopy,
        gmem_tiled_copy_O: cute.TiledCopy,
        gmem_tiled_copy_Kp,
        tiled_mma_qk: cute.TiledMma,
        tiled_mma_pv: cute.TiledMma,
        SharedStorage: cutlass.Constexpr,
        tile_sched_params,
        TileScheduler: cutlass.Constexpr,
        aux_tensors=None,
        fastdiv_mods=None,
        # tkv inner loader-hook: host-scope KVLoader bundle (or None
        # for the bf16 cp.async fallback). The body folds in per-CTA
        # scalars via ``loader.bind_cta(...)``.
        loader=None,
        # tkv sinks — per-head fp32 learnable-sink tensor. See
        # __call__ docstring. None → compile-time elision.
        learnable_sink: cute.Tensor | None = None,
        # Split-KV partials. Non-None iff num_splits > 1; then the
        # epilogue writes (O, LSE) partials HERE instead of the final O
        # in mO, and a combine pass merges the splits. Plain contiguous
        # fp32, indexed [split, token, q_head, d] / [split, token,
        # q_head] — deliberately outside the launch transposes.
        mOaccum: cute.Tensor | None = None,
        mLSEaccum: cute.Tensor | None = None,
    ):
        "Run the native sep-KV attention mainloop."
        tidx, _, _ = cute.arch.thread_idx()

        if const_expr(self.split_kv):
            assert mOaccum is not None and mLSEaccum is not None, (
                "num_splits > 1 requires the (mOaccum, mLSEaccum) partial buffers"
            )
            # A learnable sink is a per-head constant added ONCE to the
            # global denominator. Folded per split it would be counted
            # num_splits times, and the combine pass has no way to undo
            # that. Refuse rather than silently skew the softmax.
            assert learnable_sink is None, (
                "split-KV (num_splits > 1) does not support learnable_sink"
            )
            assert mCuSeqlensQ is not None, (
                "split-KV partials are indexed by the varlen-global token index; "
                "the padded (per-batch) launch is not supported"
            )

        # Warp-spec role-local thread indices. Producers (tidx >=
        # num_mma_threads) own the G2S copy partitions; consumers own
        # the MMA/epilogue partitions. Both role-local indices are
        # computed for every thread (the DSL traces one body); each
        # partition object is only *used* inside its role's branch, and
        # both groups are 128 threads so `% 128` is exact for each.
        if const_expr(self.warp_spec):
            copy_tidx = tidx % self.num_producer_threads
            mma_tidx = tidx % self.num_mma_threads
        else:
            copy_tidx = tidx
            mma_tidx = tidx
        # dual_o: which O group (column half) this thread computes; every
        # thread still fills and loads Q (``copy_tidx`` spans the CTA).
        o_group = Int32(0)
        if const_expr(self.dual_o):
            mma_tidx = tidx % self.num_mma_threads
            o_group = tidx // self.num_mma_threads

        tile_scheduler = TileScheduler.create(tile_sched_params)
        work_tile = tile_scheduler.initial_work_tile_info()
        m_block, num_head, batch_size, split_idx = work_tile.tile_idx

        if const_expr(mCuSeqlensQ is not None):
            _num_batch = mCuSeqlensQ.shape[0] - 1
            batch_size = cutlass.min(batch_size, _num_batch - 1)

        block_info = BlockInfo(
            self.tile_m,
            self.tile_n,
            self.is_causal,
            self.is_local,
            self.split_kv,
            window_size_left,
            window_size_right,
            qhead_per_kvhead_packgqa=self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1,
        )
        seqlen = SeqlenInfoQK.create(
            batch_idx=batch_size,
            seqlen_q_static=mQ.shape[0] if const_expr(not self.pack_gqa) else mQ.shape[0][1],
            seqlen_k_static=mK.shape[0],
            mCuSeqlensQ=mCuSeqlensQ,
            mCuSeqlensK=mCuSeqlensK,
            mSeqUsedQ=mSeqUsedQ,
            mSeqUsedK=mSeqUsedK,
        )
        # Split-KV: ``get_n_block_min_max`` narrows [n_block_min,
        # n_block_max) to this CTA's 1/num_splits slice of the range the
        # causal / local bounds already carved out. The slice is
        # computed from the SAME (seqlen, m_block) bounds in every CTA,
        # so the splits partition the KV range exactly once — no block
        # is attended twice and none is dropped. An over-provisioned
        # split (num_splits > blocks in range) gets an EMPTY slice; the
        # mainloop below skips it and the epilogue writes its -inf LSE
        # partial, which the combine pass drops.
        n_block_min, n_block_max = block_info.get_n_block_min_max(
            seqlen, m_block, split_idx, Int32(self.num_splits)
        )
        n_block = cutlass.max(n_block_max - 1, 0)

        # ── Global tiles ────────────────────────────────────────────
        blkK_shape = (self.tile_n, self.tile_hdim)
        blkV_shape = (self.tile_n, self.tile_hdimv)

        if const_expr(self.pack_gqa):
            num_head_kv = num_head
        else:
            num_head_kv = num_head // self.qhead_per_kvhead

        if const_expr(not seqlen.has_cu_seqlens_q):
            mQ_cur = mQ[None, None, num_head, batch_size]
        else:
            mQ_b = seqlen.offset_batch_Q(mQ, batch_size, dim=2, ragged=False)
            mQ_cur = mQ_b[None, None, num_head]

        if const_expr(not seqlen.has_cu_seqlens_k):
            mK_cur = mK[None, None, num_head_kv, batch_size]
            mV_cur = mV[None, None, num_head_kv, batch_size]
        else:
            mK_cur = cute.domain_offset((seqlen.offset_k, 0), mK[None, None, num_head_kv])
            mV_cur = cute.domain_offset((seqlen.offset_k, 0), mV[None, None, num_head_kv])

        # K/V gmem tiles are chunk-sized along D.
        gK = cute.local_tile(mK_cur, blkK_shape, (None, 0))
        gV = cute.local_tile(mV_cur, blkV_shape, (None, 0))

        # ── Shared memory ───────────────────────────────────────────
        # Sep-KV: two distinct slabs sK and sV (no inter-K/V barrier).
        smem = cutlass.utils.SmemAllocator()
        storage = smem.allocate(SharedStorage)
        if const_expr(self.q_in_regs):
            # sQ, then sK and sV over the same bytes: Q is in registers before
            # the first K/V tile is written (compute_one_n_block_split_d).
            sQ = storage.sQKV.get_tensor(sQ_layout)
        else:
            sQ = storage.sQ.get_tensor(sQ_layout)  # full tile_hdim
        if const_expr(self.packed_smem_k):
            # Packed-smem K: the bf16 sK slab does not exist. sK below
            # is a SHAPE/DTYPE DUMMY over sQ's iterator, used only so
            # make_fragment_B / partition_B can infer the B-fragment
            # register layout — it is never read or written through.
            sKp = storage.sKp.get_tensor(sKp_layout)
            sCentK = storage.sCentK.get_tensor(cute.make_layout((self.k_n_centroids,)))
            sK = cute.make_tensor(sQ.iterator, sK_layout)
            if const_expr(self.packed_stage_k):
                sKst = storage.sKst.get_tensor(sKst_layout)
            else:
                sKst = None
            if const_expr(self.packed_smem_v):
                # bf16 sV gone too: sV/sVt below are SHAPE DUMMIES over
                # sQ's iterator (fragment-layout inference only).
                sVp = storage.sVp.get_tensor(sKp_layout)
                sCentV = storage.sCentV.get_tensor(cute.make_layout((self.v_n_centroids,)))
                sV = cute.make_tensor(sQ.iterator, sV_layout)
                sVt = layout_utils.transpose_view(sV)
            else:
                sVp = None
                sCentV = None
                sV = storage.sV.get_tensor(sV_layout)
                sVt = layout_utils.transpose_view(sV)
        else:
            sKst = None
            sVp = None
            sKp = None
            sCentK = None
            sCentV = None
            if const_expr(self.cent_smem):
                sCentK = storage.sCentK.get_tensor(
                    cute.make_layout((self._cent_elems(self.k_bit_width, self.vq_mode_k),))
                )
                sCentV = storage.sCentV.get_tensor(
                    cute.make_layout((self._cent_elems(self.v_bit_width, self.vq_mode_v),))
                )
            if const_expr(self.q_in_regs):
                sK = storage.sQKV.get_tensor(sK_layout)
                sV = cute.make_tensor(sK.iterator + cute.cosize(sK_layout), sV_layout)
            else:
                sK = storage.sK.get_tensor(sK_layout)
                sV = storage.sV.get_tensor(sV_layout)
            sVt = layout_utils.transpose_view(sV)
            if const_expr(self.dual_o):
                # This group's column half of the full-width V slab, for
                # the PV gemm (the fills keep the full ``sV``). The slab
                # tiles its swizzle atom rows-first, so column half g is
                # the half-width layout shifted by a whole number of
                # swizzle periods: viewed as (tile_n, tile_hdimv, stages,
                # groups) it is the same bytes with a group mode to slice.
                sV_groups = cute.make_tensor(sV.iterator, sV_groups_layout)
                sVt = layout_utils.transpose_view(sV_groups[None, None, None, o_group])

        # ── Gmem copy thread partitions ─────────────────────────────
        gmem_thr_copy_K = gmem_tiled_copy_K.get_slice(copy_tidx)
        gmem_thr_copy_V = gmem_tiled_copy_V.get_slice(copy_tidx)
        tKsK = gmem_thr_copy_K.partition_D(sK)
        tKgK = gmem_thr_copy_K.partition_S(gK)
        tVsV = gmem_thr_copy_V.partition_D(sV)
        tVgV = gmem_thr_copy_V.partition_S(gV)

        # ── MMA setup ───────────────────────────────────────────────
        thr_mma_qk = tiled_mma_qk.get_slice(mma_tidx)
        thr_mma_pv = tiled_mma_pv.get_slice(mma_tidx)
        _sQ_tile = cute.local_tile(sQ, (self.tile_m, self.tile_hdim), (Int32(0), Int32(0)))
        if const_expr(
            not self.packed_smem_k
            and not self.warp_spec
            and (self.async_fill or self.tile_hdim >= 256)
        ):
            # 2-deep A fragment (see _gemm_qk_a2) — the full-k fragment
            # spills at large D (128 regs/thread at D=512, past what
            # ptxas can hold next to the 256-reg acc_O). 32 columns =
            # 2 MMA k-blocks. Gated on D>=256 (where the a2 gemm wins)
            # so the D<=128 TQ hot path keeps the full-k fragment — a
            # 2-deep fragment there regressed D=128 by 1-6% (measured).
            # MUST stay in lockstep with the QK-gemm helper gate above.
            _sQ_2k = cute.local_tile(sQ, (self.tile_m, 2 * self.mma_k_qk), (Int32(0), Int32(0)))
            tSrQ = thr_mma_qk.make_fragment_A(thr_mma_qk.partition_A(_sQ_2k))
        else:
            # Full-k A fragment: the packed-K fragment-fill gemms index
            # the whole array (their own per-k copies), and the D<=128
            # standard gemm (sm80_utils.gemm) consumes the full fragment.
            tSrQ = thr_mma_qk.make_fragment_A(thr_mma_qk.partition_A(_sQ_tile))
        tSrK = thr_mma_qk.make_fragment_B(thr_mma_qk.partition_B(sK[None, None, 0]))
        tOrVt = thr_mma_pv.make_fragment_B(thr_mma_pv.partition_B(sVt[None, None, 0]))

        _acc_shape = thr_mma_pv.partition_shape_C((self.tile_m, self.tile_hdimv))
        acc_O = cute.make_rmem_tensor(_acc_shape, Float32)
        acc_O.fill(0.0)

        # ── Smem copy atoms for MMA ─────────────────────────────────
        smem_copy_atom_QK = cute.make_copy_atom(
            warp.LdMatrix8x8x16bOp(transpose=False, num_matrices=4),
            self.dtype,
        )
        smem_copy_atom_V = cute.make_copy_atom(
            warp.LdMatrix8x8x16bOp(transpose=True, num_matrices=4),
            self.dtype,
        )
        smem_thr_copy_Q = fa_utils.make_tiled_copy_A(smem_copy_atom_QK, tiled_mma_qk).get_slice(
            mma_tidx
        )
        smem_thr_copy_K = fa_utils.make_tiled_copy_B(smem_copy_atom_QK, tiled_mma_qk).get_slice(
            mma_tidx
        )
        smem_thr_copy_V = fa_utils.make_tiled_copy_B(smem_copy_atom_V, tiled_mma_pv).get_slice(
            mma_tidx
        )

        tSsQ = smem_thr_copy_Q.partition_S(_sQ_tile)
        tSsK = smem_thr_copy_K.partition_S(sK)
        tOsVt = smem_thr_copy_V.partition_S(sVt)

        # Packed-smem K: per-slot (n, d) coordinate oracle for the
        # manual B-fragment fill. partition_B of an identity tensor
        # enumerates fragment slots in exactly the order the ldmatrix
        # path would fill them (verified empirically on the m16n8k16
        # tiled MMA with the (num_warps*16, 16, 16) permutation).
        if const_expr(self.packed_smem_k):
            _cK_mma = cute.make_identity_tensor((self.tile_n, self.tile_hdim))
            tScK_qk = thr_mma_qk.partition_B(_cK_mma)
        else:
            tScK_qk = None
        # Packed-smem V: same oracle for the PV gemm's Vt operand —
        # slot (vi, nn, kb) ↦ (d, kv_row); verified against the
        # transpose-ldmatrix path (probe, 0 mismatches / 512 slots).
        if const_expr(self.packed_smem_v):
            _cVt_mma = cute.make_identity_tensor((self.tile_hdimv, self.tile_n))
            tScVt_pv = thr_mma_pv.partition_B(_cVt_mma)
        else:
            tScVt_pv = None

        # ── Identity / predicate tensors for K and V ────────────────
        cK = cute.make_identity_tensor((self.tile_n, self.tile_hdim))
        tKcK = gmem_thr_copy_K.partition_S(cK)
        t0KcK = gmem_thr_copy_K.get_slice(0).partition_S(cK)
        tKpK = fa_utils.predicate_k(tKcK, limit=mK.shape[1])

        # Per-pass V coordinate tensors (Route 1 O/V split). The V column
        # d-offset for pass ``d_half`` is folded into the identity
        # tensor's D coordinate, so both the TQ and bypass fills read the
        # correct tile_hdimv-wide source half with NO change to the loader
        # body. The unsplit path (o_dsplit == 1 ⇒ tile_hdim == tile_hdimv,
        # d_half == 0) reproduces the previous single V coord set exactly.
        def _v_coords(d_half: cutlass.Constexpr):
            # V borrows K's coordinate partition only when the two gmem
            # tiles coincide: no Route 1 split, or the dual-group full slab.
            if const_expr(self.tile_hdim == self.tile_hdimv or self.dual_o):
                _tVcV = tKcK
                _t0VcV = t0KcK
            else:
                _cV = cute.make_identity_tensor((self.tile_n, self.tile_hdimv))
                if const_expr(d_half != 0):
                    _cV = cute.domain_offset((0, d_half * self.tile_hdimv), _cV)
                _tVcV = gmem_thr_copy_V.partition_S(_cV)
                _t0VcV = gmem_thr_copy_V.get_slice(0).partition_S(_cV)
            _tVpV = fa_utils.predicate_k(_tVcV, limit=mV.shape[1])
            return _tVcV, _t0VcV, _tVpV

        # ── Softmax state ───────────────────────────────────────────
        softmax = Softmax.create(
            softmax_scale_log2,
            num_rows=acc_O.shape[0][0] * acc_O.shape[1],
            softmax_scale=softmax_scale,
        )
        softmax.reset()

        # ── Parameter namespaces for inner loop ─────────────────────
        mma_params = SimpleNamespace(
            thr_mma_qk=thr_mma_qk,
            thr_mma_pv=thr_mma_pv,
            tSrQ=tSrQ,
            tSrK=tSrK,
            tOrVt=tOrVt,
            acc_O=acc_O,
        )
        smem_copy_params = SimpleNamespace(
            smem_thr_copy_Q=smem_thr_copy_Q,
            smem_thr_copy_K=smem_thr_copy_K,
            smem_thr_copy_V=smem_thr_copy_V,
            sQ=sQ,  # packed-K branch re-partitions per block (see note there)
            tSsQ=tSsQ,
            tSsK=tSsK,
            tOsVt=tOsVt,
            sKp=sKp,
            sCentK=sCentK,
            tScK_qk=tScK_qk,
            sKst=sKst,
            sVp=sVp,
            sCentV=sCentV,
            tScVt_pv=tScVt_pv,
            tiled_mma_qk=tiled_mma_qk,
            tiled_mma_pv=tiled_mma_pv,
        )

        # tkv inner loader-hook: build the per-CTA loader bundle via
        # the subclass virtual.
        if const_expr(seqlen.has_cu_seqlens_k):
            _ld_batch = Int32(0)
            _ld_off_k = seqlen.offset_k
        else:
            _ld_batch = batch_size
            _ld_off_k = Int32(0)
        cta_loader_base = self._build_loader(
            loader,
            kv_head_idx=num_head_kv,
            batch_idx=_ld_batch,
            offset_k=_ld_off_k,
            batch_idx_real=batch_size,
        )
        if const_expr(self.cent_smem):
            # Stage both codebooks once per CTA, every thread a stride
            # apart, then one CTA barrier: the fills that gather from
            # them start after it on both the uniform path and, for the
            # producer warps, after their first FREE sync.
            _nk: cutlass.Constexpr = self._cent_elems(self.k_bit_width, self.vq_mode_k)
            _nv: cutlass.Constexpr = self._cent_elems(self.v_bit_width, self.vq_mode_v)
            for _r in cutlass.range_constexpr(
                (max(_nk, _nv) + self.num_threads - 1) // self.num_threads
            ):
                _i = tidx + _r * self.num_threads
                if _i < _nk:
                    sCentK[_i] = cta_loader_base.k_centroids[_i].to(
                        self._cent_dtype(self.vq_mode_k)
                    )
                if _i < _nv:
                    sCentV[_i] = cta_loader_base.v_centroids[_i].to(
                        self._cent_dtype(self.vq_mode_v)
                    )
            cute.arch.sync_threads()
            cta_loader_base.k_centroids = sCentK
            cta_loader_base.v_centroids = sCentV

        # ── Packed-smem K: gmem/smem cp.async partitions ─────────────
        # The packed K words go gmem→smem as a REAL cp.async byte copy
        # (no dequant on the load side); dequant happens at B-fragment
        # fill time inside the QK gemm. Double-buffered: stage =
        # n_block % 2; block n's PV window prefetches block n-1.
        if const_expr(self.packed_smem_k):
            assert mCuSeqlensK is None, "packed_smem_k does not support varlen"
            from tkv.kernels.cute import assume_tensor_aligned

            kp_words_c: cutlass.Constexpr = self.kp_words
            # Alignment: every stride of (B, S, H_kv, D/8) u32 is a
            # multiple of the 16B cp.async vector at D=128 (rows are 64B),
            # so the runtime batch/head slice keeps 128-bit pointer
            # alignment — assert it for the cp.async atom.
            mKp_aligned = assume_tensor_aligned(cta_loader_base.k_packed_4d)
            mKp_cur = mKp_aligned[_ld_batch, None, num_head_kv, None]
            gKp = cute.local_tile(mKp_cur, (self.tile_n, kp_words_c), (None, 0))
            gmem_thr_copy_Kp = gmem_tiled_copy_Kp.get_slice(tidx)
            tKpgKp = gmem_thr_copy_Kp.partition_S(gKp)
            tKpsKp = gmem_thr_copy_Kp.partition_D(sKp)
            cKp = cute.make_identity_tensor((self.tile_n, kp_words_c))
            tKpcKp = gmem_thr_copy_Kp.partition_S(cKp)
            t0KpcKp = gmem_tiled_copy_Kp.get_slice(0).partition_S(cKp)

            # Stage the fp32 K-centroid table into smem once per CTA.
            # Made CTA-visible by the first pre-QK barrier in
            # compute_one_n_block_split_d.
            if tidx < self.k_n_centroids:
                sCentK[tidx] = cta_loader_base.k_centroids[tidx]

            # Packed V rides the same copy tiler/geometry.
            if const_expr(self.packed_smem_v):
                mVp_aligned = assume_tensor_aligned(cta_loader_base.v_packed_4d)
                mVp_cur = mVp_aligned[_ld_batch, None, num_head_kv, None]
                gVp = cute.local_tile(mVp_cur, (self.tile_n, kp_words_c), (None, 0))
                tVpgVp = gmem_thr_copy_Kp.partition_S(gVp)
                tVpsVp = gmem_thr_copy_Kp.partition_D(sVp)
                if tidx < self.v_n_centroids:
                    sCentV[tidx] = cta_loader_base.v_centroids[tidx]

            def issue_packed_k(block):
                # Unpredicated full-tile issue — only valid for blocks
                # whose rows are entirely < seqlen_k (every block below
                # the top partial one; prefetch targets are clamped to
                # max(n_block - 1, 0)).
                _stage = block % 2
                for _m in cutlass.range_constexpr(cute.size(tKpgKp.shape[1])):
                    cute.copy(
                        gmem_tiled_copy_Kp,
                        tKpgKp[None, _m, None, block],
                        tKpsKp[None, _m, None, _stage],
                    )
                if const_expr(self.packed_smem_v):
                    for _m in cutlass.range_constexpr(cute.size(tVpgVp.shape[1])):
                        cute.copy(
                            gmem_tiled_copy_Kp,
                            tVpgVp[None, _m, None, block],
                            tVpsVp[None, _m, None, _stage],
                        )
        else:
            issue_packed_k = None

        load_K = partial(
            self.load_K,
            gmem_tiled_copy_K,
            tKgK,
            tKsK,
            tKcK,
            t0KcK,
            tKpK,
            seqlen=seqlen.seqlen_k,
        )
        # Q-reload seqlen: scale by qhead_per_kvhead if pack_gqa.
        load_Q_seqlen = (
            seqlen.seqlen_q * self.qhead_per_kvhead
            if const_expr(self.pack_gqa)
            else seqlen.seqlen_q
        )
        # ── Full-Q loader (issued once per O/V pass) ────────────────
        # Q is the same for all n_blocks in this m_block, loaded once into
        # the full-sized sQ. Under the Route 1 O/V split the epilogue
        # stages O through sQ's iterator (sO), so each pass after the
        # first re-issues this load before its QK gemm (see the two-pass
        # loop below); the unsplit path issues it exactly once. warp_spec:
        # the PRODUCER group issues Q itself (see the dispatch below).
        gmem_thr_copy_Q = gmem_tiled_copy_Q.get_slice(copy_tidx)
        # pack_gqa ratio fix: local_tile on the packed ((h, S_q), D) M mode
        # requires tile_m % qhead_per_kvhead == 0 (CuTe layout division).
        # Non-divisible ratios (e.g. GQA-7: 28 Q / 4 KV heads) load Q via
        # the PackGQA per-row pointer gather (divmod m -> (qhead_in_group,
        # seq_pos)) — the Turbo prefill kernel's non-TMA fallback. Divisible ratios
        # keep the vectorized local_tile path bit-identical to before.
        pack_gqa_ptr_load_q = const_expr(self.pack_gqa and self.tile_m % self.qhead_per_kvhead != 0)
        if const_expr(pack_gqa_ptr_load_q):
            from tkv.kernels.cute import PackGQA

            _pack_gqa_q = PackGQA(
                self.tile_m, self.tile_hdim, self.check_hdim_oob, self.qhead_per_kvhead
            )

            def _load_Q():
                _pack_gqa_q.load_Q(
                    mQ_cur, sQ, gmem_tiled_copy_Q, copy_tidx, m_block, seqlen.seqlen_q
                )
        else:
            gQ_full = cute.local_tile(mQ_cur, (self.tile_m, self.tile_hdim), (m_block, 0))
            tQsQ_full = gmem_thr_copy_Q.partition_D(sQ)
            tQgQ_full = gmem_thr_copy_Q.partition_S(gQ_full)
            _cQ_full = cute.make_identity_tensor((self.tile_m, self.tile_hdim))
            _tQcQ_full = gmem_thr_copy_Q.partition_S(_cQ_full)
            _t0QcQ_full = gmem_thr_copy_Q.get_slice(0).partition_S(_cQ_full)
            _tQpQ_full = fa_utils.predicate_k(_tQcQ_full, limit=mQ.shape[1])

            def _load_Q():
                for _m in cutlass.range_constexpr(cute.size(tQsQ_full.shape[1])):
                    if (
                        _t0QcQ_full[0, _m, 0][0]
                        < load_Q_seqlen - m_block * self.tile_m - _tQcQ_full[0][0]
                    ):
                        cute.copy(
                            gmem_thr_copy_Q,
                            tQgQ_full[None, _m, None],
                            tQsQ_full[None, _m, None],
                            pred=_tQpQ_full[None, _m, None]
                            if const_expr(self.check_hdim_oob)
                            else None,
                        )

        # First pass's Q load. Commit the Q cp.async group but DO NOT wait
        # here — the corresponding `cp_async_wait_group(0)` lives at the
        # top of `compute_one_n_block_split_d` under the
        # `is_first_n_block` constexpr guard. This overlaps Q's cp.async
        # latency with the n_block loop preamble (mask/scheduler setup)
        # and the synchronous K dequant of the first n_block. The barrier
        # after K-load (compute_one_n_block_split_d line 455) provides
        # the CTA-wide sync Q needs before the QK gemm reads sQ.
        # warp_spec: Q is issued by the PRODUCER group instead (its
        # cp.async is drained before the first FULL publish).
        if const_expr(not self.warp_spec):
            _load_Q()
            cute.arch.cp_async_commit_group()

        # async_fill + pipev prologue: issue the FIRST (topmost) block's
        # K cp.async so the first compute block's top-of-block wait
        # finds it in flight (steady-state blocks get K from the
        # previous block's post-QK prefetch).
        #
        # Unconditional under split-KV too. ``n_block`` is clamped into the
        # FULL range, so an over-provisioned split (empty [n_block_min,
        # n_block_max)) prefetches a block belonging to a sibling split and
        # then runs zero compute blocks — a wasted in-range read, never an
        # out-of-bounds one, and never a value the epilogue can see. Guarding
        # it would cost a dynamic branch on every real launch to save a load
        # on the idle ones.
        if const_expr(
            self.async_fill and self.pipeline_v and not self.packed_smem_k and not self.kv_ring
        ):
            load_K(
                n_block,
                smem_pipe_write=Int32(0),
                need_predicates=True,
                loader=cta_loader_base,
            )
            cute.arch.cp_async_commit_group()

        # Packed-smem K prologue: issue the FIRST (topmost, possibly
        # partial) block's packed rows, row-predicated against
        # seqlen_k. Waited via cp_async_wait_group(0) at the top of the
        # first compute_one_n_block_split_d.
        if const_expr(self.packed_smem_k):
            for _m in cutlass.range_constexpr(cute.size(tKpgKp.shape[1])):
                if t0KpcKp[0, _m, 0][0] < seqlen.seqlen_k - n_block * self.tile_n - tKpcKp[0][0]:
                    cute.copy(
                        gmem_tiled_copy_Kp,
                        tKpgKp[None, _m, None, n_block],
                        tKpsKp[None, _m, None, n_block % 2],
                    )
                    if const_expr(self.packed_smem_v):
                        cute.copy(
                            gmem_tiled_copy_Kp,
                            tVpgVp[None, _m, None, n_block],
                            tVpsVp[None, _m, None, n_block % 2],
                        )
            cute.arch.cp_async_commit_group()

        # ── Mask / scheduler ────────────────────────────────────────
        mask = AttentionMask(
            self.tile_m,
            self.tile_n,
            seqlen,
            window_size_left,
            window_size_right,
            self.qhead_per_kvhead if const_expr(self.pack_gqa) else 1,
        )
        mask_fn = partial(
            mask.apply_mask,
            batch_idx=batch_size,
            head_idx=num_head,
            m_block=m_block,
            thr_mma=thr_mma_qk,
            mask_causal=self.is_causal,
            mask_local=self.is_local,
            aux_tensors=aux_tensors,
            fastdiv_mods=fastdiv_mods if const_expr(self.mask_mod is not None) else None,
        )

        # ── Pre-dispatch full-V load_V / compute_block ──────────────
        # The warp-spec producer/consumer branches below reference load_V
        # and compute_block directly (CuTeDSL rejects calling a capturing
        # closure under the dynamic `if tidx >= ...` split), so bind them
        # here over the FULL V column set (_v_coords(0)). warp_spec ⇒
        # o_dsplit == 1 ⇒ tile_hdim == tile_hdimv, so _v_coords(0) is the
        # whole V. The non-warp-spec _consumer_mainloop rebinds them per
        # O/V pass locally.
        _tVcV, _t0VcV, _tVpV = _v_coords(0)
        # Register-prefetch state (uniform codec mainloop only): per side,
        # one page index and one norm per row this thread fills, and one
        # packed u32 per 8-element chunk. Every O/V pass has the same V
        # geometry (only the column offset differs), so pass 0's coords
        # size the V arrays for all passes.
        _rpf: cutlass.Constexpr = self._reg_prefetch_on
        _rpf_pk = _rpf_pv = _rpf_wk = _rpf_wv = _rpf_nk = _rpf_nv = None
        if const_expr(_rpf):
            _rpf_nik: cutlass.Constexpr = cute.size(tKcK, mode=[1])
            _rpf_niv: cutlass.Constexpr = cute.size(_tVcV, mode=[1])
            _rpf_pk = cute.make_rmem_tensor(_rpf_nik, Int32)
            _rpf_pv = cute.make_rmem_tensor(_rpf_niv, Int32)
            _rpf_wk = cute.make_rmem_tensor(_rpf_nik * cute.size(tKcK, mode=[2]), Int32)
            _rpf_wv = cute.make_rmem_tensor(_rpf_niv * cute.size(_tVcV, mode=[2]), Int32)
            _rpf_nk = cute.make_rmem_tensor(_rpf_nik, cta_loader_base.k_norms_3d.element_type)
            _rpf_nv = cute.make_rmem_tensor(_rpf_niv, cta_loader_base.v_norms_3d.element_type)
        # The partial is bound UNCONDITIONALLY (the tracer's closure
        # analysis rejects partials first assigned inside a traced
        # branch).
        load_V = partial(
            self.load_V,
            gmem_tiled_copy_V,
            tVgV,
            tVsV,
            _tVcV,
            _t0VcV,
            _tVpV,
            seqlen=seqlen.seqlen_k,
        )
        compute_block = partial(
            self.compute_one_n_block_split_d,
            mma_params=mma_params,
            smem_copy_params=smem_copy_params,
            softmax=softmax,
            load_K=load_K,
            load_V=load_V,
            score_mod=self.score_mod,
            batch_idx=batch_size,
            head_idx=num_head,
            m_block=m_block,
            cta_loader_base=cta_loader_base,
            aux_tensors=aux_tensors,
            fastdiv_mods=fastdiv_mods,
            issue_packed_k=issue_packed_k,
        )
        # Whether this thread's MMA warp holds any of the m-block's packed query rows.
        # Only on the cp.async ring (num_stages > 1) at D <= 128: elsewhere the
        # branch costs more than it saves (it takes the D >= 256 two-deep QK gemm's
        # register allocation, and a long prefill has every warp live), so there it
        # stays the constant True and no branch is emitted.
        mma_live = True
        if const_expr((self.kv_ring or self.codec_ring) and self.tile_hdim <= 128):
            _q_rows = (
                seqlen.seqlen_q * self.qhead_per_kvhead
                if const_expr(self.pack_gqa)
                else seqlen.seqlen_q
            )
            mma_live = (mma_tidx // 32) * 16 < _q_rows - m_block * self.tile_m
        ring = None
        if const_expr(self.codec_ring):
            _kw, _vw = self._ring_words()
            _S = self.num_stages
            _tn = self.tile_n
            ring = SimpleNamespace(
                sKw=storage.sKw.get_tensor(
                    cute.make_layout((_tn, _kw, _S), stride=(_kw, 1, _tn * _kw))
                ),
                sVw=storage.sVw.get_tensor(
                    cute.make_layout((_tn, _vw, _S), stride=(_vw, 1, _tn * _vw))
                ),
                sKn=storage.sKn.get_tensor(cute.make_layout((_tn, 2, _S), stride=(2, 1, 2 * _tn))),
                sVn=storage.sVn.get_tensor(cute.make_layout((_tn, 2, _S), stride=(2, 1, 2 * _tn))),
                tKsK=tKsK,
                tKcK=tKcK,
                tVsV=tVsV,
                tVcV=_tVcV,
            )
            for _s in cutlass.range_constexpr(_S):
                _blk = n_block - _s
                if _blk >= n_block_min:
                    self.stage_KV(ring, _blk, _blk % _S, seqlen.seqlen_k, cta_loader_base)
                cute.arch.cp_async_commit_group()
        # K/V ring prologue: the CTA's top num_stages blocks, one commit group
        # each (empty past n_block_min), behind Q's group.
        if const_expr(self.kv_ring):
            for _s in cutlass.range_constexpr(self.num_stages):
                _blk = n_block - _s
                if _blk >= n_block_min:
                    load_K(
                        _blk,
                        smem_pipe_write=_blk % self.num_stages,
                        need_predicates=True,
                        loader=cta_loader_base,
                    )
                    load_V(
                        _blk,
                        smem_pipe_write=_blk % self.num_stages,
                        need_predicates=True,
                        loader=cta_loader_base,
                    )
                cute.arch.cp_async_commit_group()

        def _consumer_mainloop():
            # === Two-pass O/V loop (Route 1) — verbatim from main ========
            # o_dsplit == 1: a single pass, byte-identical to the pre-split
            # kernel. o_dsplit == 2: the 512-wide O is produced in two
            # disjoint 256-wide column passes so acc_O is 128 fp32/thread
            # (spill-free). Each pass re-streams K/V and recomputes the
            # (deterministic, identical) softmax P; only the PV/O column
            # half and the O write offset differ. Pass 0 uses the Q loaded
            # above; a later pass reloads Q (the epilogue stages O through
            # sQ's iterator, clobbering it) after a barrier fences the
            # prior pass's O read, then re-arms softmax + acc_O + the block
            # cursor. `nonlocal n_block`: this body was top-level on main;
            # pass 0 reads the enclosing n_block before reassigning it.
            nonlocal n_block
            for _d_half in cutlass.range_constexpr(self.o_passes):
                if const_expr(self.o_dsplit > 1 and _d_half > 0):
                    cute.arch.barrier()
                    _load_Q()
                    cute.arch.cp_async_commit_group()
                    softmax.reset()
                    mma_params.acc_O.fill(0.0)
                    n_block = cutlass.max(n_block_max - 1, 0)

                _tVcV, _t0VcV, _tVpV = _v_coords(_d_half)
                # Register prefetch (see ``_reg_prefetch_on``): this
                # pass's prologue loads the top block's words and norms;
                # every block then loads the next one's while it computes.
                # Re-armed per O/V pass because the V words are the pass's
                # own column half.
                _pass_reg_pf = None
                if const_expr(_rpf):
                    _pass_reg_pf = SimpleNamespace(
                        tKcK=tKcK,
                        tVcV=_tVcV,
                        pk=_rpf_pk,
                        pv=_rpf_pv,
                        wk=_rpf_wk,
                        wv=_rpf_wv,
                        nk=_rpf_nk,
                        nv=_rpf_nv,
                    )
                    self.prefetch_pages(tKcK, n_block, seqlen.seqlen_k, cta_loader_base, _rpf_pk)
                    self.prefetch_pages(_tVcV, n_block, seqlen.seqlen_k, cta_loader_base, _rpf_pv)
                    self.prefetch_block_K(
                        tKcK,
                        n_block,
                        seqlen.seqlen_k,
                        cta_loader_base,
                        _rpf_pk,
                        _rpf_wk,
                        _rpf_nk,
                    )
                    self.prefetch_block_V(
                        _tVcV,
                        n_block,
                        seqlen.seqlen_k,
                        cta_loader_base,
                        _rpf_pv,
                        _rpf_wv,
                        _rpf_nv,
                    )
                _pass_load_V = partial(
                    self.load_V,
                    gmem_tiled_copy_V,
                    tVgV,
                    tVsV,
                    _tVcV,
                    _t0VcV,
                    _tVpV,
                    seqlen=seqlen.seqlen_k,
                )
                compute_block = partial(
                    self.compute_one_n_block_split_d,
                    mma_params=mma_params,
                    smem_copy_params=smem_copy_params,
                    softmax=softmax,
                    load_K=load_K,
                    load_V=_pass_load_V,
                    score_mod=self.score_mod,
                    batch_idx=batch_size,
                    head_idx=num_head,
                    m_block=m_block,
                    cta_loader_base=cta_loader_base,
                    aux_tensors=aux_tensors,
                    fastdiv_mods=fastdiv_mods,
                    issue_packed_k=issue_packed_k,
                    reg_pf=_pass_reg_pf,
                    n_block_min=n_block_min,
                    ring=ring,
                    mma_live=mma_live,
                )

                # ── Mainloop (no prologue: loads are self-managed) ───────
                smem_pipe_read = Int32(0)
                smem_pipe_write = Int32(0)

                # Leading MASKED block. Unsplit this is unconditional and
                # must stay so: at n_block_max == 0 (a zero-length varlen
                # sequence) the consumer still runs one block to keep the
                # warp-spec producer ring in step.
                #
                # Split-KV has no producer ring (warp-spec is refused for
                # it) and DOES need the zero-block case: an
                # over-provisioned CTA owns an EMPTY [n_block_min,
                # n_block_max) range, and running the unguarded
                # ``n_block = max(n_block_max - 1, 0)`` would attend a
                # block belonging to ANOTHER split and double-count it.
                # A 0-or-1 trip loop is used rather than a dynamic ``if``
                # because the body reads ``block_info`` and friends from
                # the enclosing kernel scope, which does not survive the
                # DSL's if-region lowering out of this nested closure.
                # Running zero blocks leaves row_sum == 0, which
                # ``finalize`` turns into LSE = -inf and O = 0 — the
                # neutral partial the combine pass drops.
                if const_expr(self.split_kv):
                    for _ in cutlass.range(
                        cutlass.max(cutlass.min(n_block_max - n_block_min, 1), 0), unroll=1
                    ):
                        compute_block(
                            n_block,
                            smem_pipe_read,
                            smem_pipe_write,
                            is_first_n_block=True,
                            seqlen=seqlen,
                            mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=True),
                        )
                        smem_pipe_read = self.advance_pipeline(smem_pipe_read)
                        smem_pipe_write = self.advance_pipeline(smem_pipe_write)
                else:
                    compute_block(
                        n_block,
                        smem_pipe_read,
                        smem_pipe_write,
                        is_first_n_block=True,
                        seqlen=seqlen,
                        mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=True),
                    )
                    smem_pipe_read = self.advance_pipeline(smem_pipe_read)
                    smem_pipe_write = self.advance_pipeline(smem_pipe_write)

                if const_expr(self.is_causal or self.is_local):
                    n_block_min_causal_local_mask = block_info.get_n_block_min_causal_local_mask(
                        seqlen, m_block, n_block_min
                    )
                    # A split that ends BELOW the diagonal has no masked
                    # blocks at all, and one that owns nothing at all
                    # would count negative — clamp. Unsplit the count is
                    # structurally non-negative, so leave that expression
                    # (and its PTX) exactly as it was.
                    if const_expr(self.split_kv):
                        _masked_n = cutlass.max(n_block_max - 1 - n_block_min_causal_local_mask, 0)
                    else:
                        _masked_n = n_block_max - 1 - n_block_min_causal_local_mask
                    for n_tile in cutlass.range(_masked_n, unroll=1):
                        n_block = n_block_max - 2 - n_tile
                        compute_block(
                            n_block,
                            smem_pipe_read,
                            smem_pipe_write,
                            seqlen=seqlen,
                            mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=True),
                        )
                        smem_pipe_read = self.advance_pipeline(smem_pipe_read)
                        smem_pipe_write = self.advance_pipeline(smem_pipe_write)

                # Tail. It stops at ``n_block_min`` wherever that bound
                # exists: for split-KV it is this CTA's slice floor, and
                # for LOCAL attention it is the window's left bound —
                # every column below it lies outside every row's window,
                # so the tail's own local mask (``mask_local`` is on for
                # these iterations too) would send the whole block to
                # -inf. Skipping them is exact, and it is what makes a
                # windowed launch cost the window rather than the
                # context. Full causal has no floor: ``n_block_min`` is 0
                # there, so the fork stays a const_expr one and that
                # variant's PTX carries no clamp.
                if const_expr(self.split_kv or self.is_local):
                    _tail_n = cutlass.max(n_block - n_block_min, 0)
                else:
                    _tail_n = n_block
                for n_tile in cutlass.range(_tail_n, unroll=1):
                    compute_block(
                        n_block - n_tile - 1,
                        smem_pipe_read,
                        smem_pipe_write,
                        seqlen=seqlen,
                        is_first_n_block=False,
                        mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=False),
                    )
                    smem_pipe_read = self.advance_pipeline(smem_pipe_read)
                    smem_pipe_write = self.advance_pipeline(smem_pipe_write)

                if const_expr(self.kv_ring or self.codec_ring):
                    # An empty split's prologue may have issued a block it never ran.
                    cute.arch.cp_async_wait_group(0)

                # ── Finalize softmax ─────────────────────────────────────
                # tkv sinks: fold learned per-head bias into the denominator
                # before we compute 1/row_sum. Split-D and pack_gqa can both
                # be active simultaneously (e.g. large-D GQA models), so we
                # mirror the base-kernel per-row lookup for pack_gqa here.
                if const_expr(learnable_sink is not None and self.token_sink):
                    row_scale = self.finalize_token_sink(
                        softmax, learnable_sink, thr_mma_pv, m_block, num_head, seqlen
                    )
                elif const_expr(learnable_sink is not None):
                    if const_expr(self.pack_gqa):
                        row_sum_n = cute.size(softmax.row_sum)
                        sink_rmem = cute.make_rmem_tensor(row_sum_n, Float32)
                        cO_sink = cute.make_identity_tensor((self.tile_m, self.tile_hdimv))
                        taccOcO_sink = layout_utils.reshape_acc_to_mn(
                            thr_mma_pv.partition_C(cO_sink)
                        )
                        assert cute.size(taccOcO_sink, mode=[0]) == row_sum_n
                        q_head_base = num_head * self.qhead_per_kvhead
                        for r in cutlass.range_constexpr(row_sum_n):
                            tile_row = taccOcO_sink[r, 0][0]
                            # Group-aligned tiles (tile_m % ratio == 0):
                            # tile_row % ratio is exact and constant-folds.
                            # Non-divisible tile_m starts mid-group — the
                            # qhead must come from the GLOBAL packed row.
                            if const_expr(self.tile_m % self.qhead_per_kvhead == 0):
                                local_qhead = tile_row % self.qhead_per_kvhead
                            else:
                                local_qhead = (
                                    m_block * self.tile_m + tile_row
                                ) % self.qhead_per_kvhead
                            global_q_head = q_head_base + local_qhead
                            sink_rmem[r] = learnable_sink[global_q_head]
                        row_scale = softmax.finalize(sink_val=sink_rmem)
                    else:
                        sink_scalar = learnable_sink[num_head]
                        row_scale = softmax.finalize(sink_val=sink_scalar)
                else:
                    row_scale = softmax.finalize()
                softmax.rescale_O(mma_params.acc_O, row_scale)

                # ── Epilogue ─────────────────────────────────────────────
                sO = self._sO_view(sQ, sO_layout, o_group)
                # dual_o: the group is the column tile, and group 0 alone
                # stores the (group-invariant) LSE — as pass 0 does.
                _d_rt = o_group if const_expr(self.dual_o) else None
                _lse_rt = (o_group == 0) if const_expr(self.dual_o) else None
                if const_expr(self.split_kv):
                    self.epilogue_split_partial(
                        mma_params.acc_O,
                        softmax.row_sum,
                        mOaccum,
                        mLSEaccum,
                        seqlen,
                        tiled_mma_pv,
                        mma_tidx,
                        m_block,
                        num_head,
                        split_idx,
                        d_tile=_d_half,
                        write_lse=(_d_half == 0),
                        d_tile_rt=_d_rt,
                        lse_pred=_lse_rt,
                    )
                else:
                    self.epilogue_split_d(
                        mma_params.acc_O,
                        softmax.row_sum,
                        mO,
                        mLSE,
                        sO,
                        seqlen,
                        gmem_tiled_copy_O,
                        tiled_mma_pv,
                        mma_tidx,
                        m_block,
                        num_head,
                        batch_size,
                        d_tile=_d_half,
                        write_lse=(_d_half == 0),
                        d_tile_rt=_d_rt,
                        lse_pred=_lse_rt,
                    )

        if const_expr(self.warp_spec):
            if tidx >= self.num_mma_threads:
                # ── Producer warp group ──────────────────────────────
                # Q cp.async once, then per block: wait FREE[stage],
                # dequant-fill K and V into stage, drain Q's cp.async on
                # the first block, publish via FULL[stage]. bar.arrive /
                # bar.sync carry membar.cta semantics, so the STS fills
                # are visible to consumers after their FULL sync.
                # NB: _load_Q's body is INLINED here — CuTeDSL rejects
                # calling a capturing closure inside dynamic control flow
                # (the `if tidx >= ...` producer/consumer branch). The
                # PackGQA arm calls a @cute.jit method (not a closure),
                # which IS legal here.
                if const_expr(pack_gqa_ptr_load_q):
                    _pack_gqa_q.load_Q(
                        mQ_cur, sQ, gmem_tiled_copy_Q, copy_tidx, m_block, seqlen.seqlen_q
                    )
                else:
                    for _m in cutlass.range_constexpr(cute.size(tQsQ_full.shape[1])):
                        if (
                            _t0QcQ_full[0, _m, 0][0]
                            < load_Q_seqlen - m_block * self.tile_m - _tQcQ_full[0][0]
                        ):
                            cute.copy(
                                gmem_thr_copy_Q,
                                tQgQ_full[None, _m, None],
                                tQsQ_full[None, _m, None],
                                pred=_tQpQ_full[None, _m, None]
                                if const_expr(self.check_hdim_oob)
                                else None,
                            )
                cute.arch.cp_async_commit_group()
                # The consumer runs >= 1 block even at n_block_max == 0
                # (varlen zero-length seqs) — match it or the ring deadlocks.
                _p_iters = cutlass.max(n_block_max - n_block_min, Int32(1))
                _pblk_hi = cutlass.max(n_block_max - 1, Int32(0))
                # Register prefetch of the packed words, one block ahead.
                # The codec fills are producer-bound and the gmem reads of
                # the packed words are the stall: issue block n-1's reads
                # before dequantising block n, so their latency overlaps
                # the fill. Two word arrays per side; the "next" one is
                # copied into "current" at the end of the iteration. The
                # bypass fill (cp.async) has no words and takes ``None``.
                _pf: cutlass.Constexpr = (not self.async_fill) and self.k_bit_width == 4
                if const_expr(_pf):
                    _nwk: cutlass.Constexpr = cute.size(tKcK, mode=[1]) * cute.size(tKcK, mode=[2])
                    _nwv: cutlass.Constexpr = cute.size(_tVcV, mode=[1]) * cute.size(
                        _tVcV, mode=[2]
                    )
                    _wk_cur = cute.make_rmem_tensor(_nwk, Int32)
                    _wk_nxt = cute.make_rmem_tensor(_nwk, Int32)
                    _wv_cur = cute.make_rmem_tensor(_nwv, Int32)
                    _wv_nxt = cute.make_rmem_tensor(_nwv, Int32)
                    self.prefetch_K(tKcK, _pblk_hi, seqlen.seqlen_k, cta_loader_base, _wk_cur)
                    if const_expr(_pf):
                        self.prefetch_V(_tVcV, _pblk_hi, seqlen.seqlen_k, cta_loader_base, _wv_cur)
                for _pi in cutlass.range(_p_iters, unroll=1):
                    _pblk = _pblk_hi - _pi
                    _pstage = _pblk % 2
                    if const_expr(_pf):
                        _pnext = cutlass.max(_pblk - 1, Int32(0))
                        self.prefetch_K(tKcK, _pnext, seqlen.seqlen_k, cta_loader_base, _wk_nxt)
                        if const_expr(_pf):
                            self.prefetch_V(
                                _tVcV, _pnext, seqlen.seqlen_k, cta_loader_base, _wv_nxt
                            )
                    if _pstage == 0:
                        cute.arch.barrier(barrier_id=_WS_FREE0, number_of_threads=self.num_threads)
                    else:
                        cute.arch.barrier(barrier_id=_WS_FREE1, number_of_threads=self.num_threads)
                    if const_expr(_pf):
                        load_K(
                            _pblk,
                            smem_pipe_write=_pstage,
                            need_predicates=False,
                            loader=cta_loader_base,
                            words=_wk_cur,
                        )
                        load_V(
                            _pblk,
                            smem_pipe_write=_pstage,
                            need_predicates=False,
                            loader=cta_loader_base,
                            words=_wv_cur,
                        )
                        for _wi in cutlass.range_constexpr(_nwk):
                            _wk_cur[_wi] = _wk_nxt[_wi]
                        if const_expr(_pf):
                            for _wi in cutlass.range_constexpr(_nwv):
                                _wv_cur[_wi] = _wv_nxt[_wi]
                    else:
                        load_K(
                            _pblk,
                            smem_pipe_write=_pstage,
                            need_predicates=False,
                            loader=cta_loader_base,
                        )
                        load_V(
                            _pblk,
                            smem_pipe_write=_pstage,
                            need_predicates=False,
                            loader=cta_loader_base,
                        )
                    if const_expr(self.async_fill):
                        cute.arch.cp_async_commit_group()
                        cute.arch.cp_async_wait_group(0)
                    else:
                        if _pi == 0:
                            cute.arch.cp_async_wait_group(0)
                    if _pstage == 0:
                        cute.arch.barrier_arrive(
                            barrier_id=_WS_FULL0, number_of_threads=self.num_threads
                        )
                    else:
                        cute.arch.barrier_arrive(
                            barrier_id=_WS_FULL1, number_of_threads=self.num_threads
                        )
            else:
                # ── Consumer warp group ──────────────────────────────
                # ``_consumer_mainloop``'s body is INLINED here (not
                # called): CuTeDSL rejects calling a capturing closure
                # inside this dynamic producer/consumer branch. warp_spec
                # implies o_dsplit == 1, so this is a single O/V pass.
                _cb = compute_block
                # Prime the 2-stage ring: both stages start FREE.
                cute.arch.barrier_arrive(barrier_id=_WS_FREE0, number_of_threads=self.num_threads)
                cute.arch.barrier_arrive(barrier_id=_WS_FREE1, number_of_threads=self.num_threads)
                _ws_smem_pipe_read = Int32(0)
                _ws_smem_pipe_write = Int32(0)
                _ws_n_block_c = n_block
                _cb(
                    _ws_n_block_c,
                    _ws_smem_pipe_read,
                    _ws_smem_pipe_write,
                    is_first_n_block=True,
                    seqlen=seqlen,
                    mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=True),
                )
                _ws_smem_pipe_read = self.advance_pipeline(_ws_smem_pipe_read)
                _ws_smem_pipe_write = self.advance_pipeline(_ws_smem_pipe_write)
                if const_expr(self.is_causal or self.is_local):
                    _ws_nmin_mask = block_info.get_n_block_min_causal_local_mask(
                        seqlen, m_block, n_block_min
                    )
                    for n_tile in cutlass.range(n_block_max - 1 - _ws_nmin_mask, unroll=1):
                        _ws_n_block_c = n_block_max - 2 - n_tile
                        _cb(
                            _ws_n_block_c,
                            _ws_smem_pipe_read,
                            _ws_smem_pipe_write,
                            seqlen=seqlen,
                            mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=True),
                        )
                        _ws_smem_pipe_read = self.advance_pipeline(_ws_smem_pipe_read)
                        _ws_smem_pipe_write = self.advance_pipeline(_ws_smem_pipe_write)
                for n_tile in cutlass.range(_ws_n_block_c, unroll=1):
                    _cb(
                        _ws_n_block_c - n_tile - 1,
                        _ws_smem_pipe_read,
                        _ws_smem_pipe_write,
                        seqlen=seqlen,
                        is_first_n_block=False,
                        mask_fn=partial(mask_fn, mask_mod=self.mask_mod, mask_seqlen=False),
                    )
                    _ws_smem_pipe_read = self.advance_pipeline(_ws_smem_pipe_read)
                    _ws_smem_pipe_write = self.advance_pipeline(_ws_smem_pipe_write)
                if const_expr(learnable_sink is not None and self.token_sink):
                    row_scale = self.finalize_token_sink(
                        softmax, learnable_sink, thr_mma_pv, m_block, num_head, seqlen
                    )
                elif const_expr(learnable_sink is not None):
                    if const_expr(self.pack_gqa):
                        row_sum_n = cute.size(softmax.row_sum)
                        sink_rmem = cute.make_rmem_tensor(row_sum_n, Float32)
                        cO_sink = cute.make_identity_tensor((self.tile_m, self.tile_hdimv))
                        taccOcO_sink = layout_utils.reshape_acc_to_mn(
                            thr_mma_pv.partition_C(cO_sink)
                        )
                        assert cute.size(taccOcO_sink, mode=[0]) == row_sum_n
                        q_head_base = num_head * self.qhead_per_kvhead
                        for r in cutlass.range_constexpr(row_sum_n):
                            tile_row = taccOcO_sink[r, 0][0]
                            # Group-aligned tiles (tile_m % ratio == 0):
                            # tile_row % ratio is exact and constant-folds.
                            # Non-divisible tile_m starts mid-group — the
                            # qhead must come from the GLOBAL packed row.
                            if const_expr(self.tile_m % self.qhead_per_kvhead == 0):
                                local_qhead = tile_row % self.qhead_per_kvhead
                            else:
                                local_qhead = (
                                    m_block * self.tile_m + tile_row
                                ) % self.qhead_per_kvhead
                            global_q_head = q_head_base + local_qhead
                            sink_rmem[r] = learnable_sink[global_q_head]
                        row_scale = softmax.finalize(sink_val=sink_rmem)
                    else:
                        sink_scalar = learnable_sink[num_head]
                        row_scale = softmax.finalize(sink_val=sink_scalar)
                else:
                    row_scale = softmax.finalize()
                softmax.rescale_O(mma_params.acc_O, row_scale)
                sO = self._sO_view(sQ, sO_layout)
                self.epilogue_split_d(
                    mma_params.acc_O,
                    softmax.row_sum,
                    mO,
                    mLSE,
                    sO,
                    seqlen,
                    gmem_tiled_copy_O,
                    tiled_mma_pv,
                    mma_tidx,
                    m_block,
                    num_head,
                    batch_size,
                    d_tile=0,
                    write_lse=True,
                )
        else:
            _consumer_mainloop()

    @cute.jit
    def __call__(
        self,
        mQ: cute.Tensor,
        mK: cute.Tensor,
        mV: cute.Tensor,
        mO: cute.Tensor,
        mLSE: cute.Tensor | None,
        softmax_scale: Float32,
        mCuSeqlensQ: cute.Tensor | None = None,
        mCuSeqlensK: cute.Tensor | None = None,
        mSeqUsedQ: cute.Tensor | None = None,
        mSeqUsedK: cute.Tensor | None = None,
        total_q_unpadded: Int32 | None = None,
        mPageTable: cute.Tensor | None = None,
        window_size_left: Int32 | None = None,
        window_size_right: Int32 | None = None,
        learnable_sink: cute.Tensor | None = None,
        blocksparse_tensors: BlockSparseTensors | None = None,
        aux_tensors=None,
        loader=None,
        o_accum: cute.Tensor | None = None,
        lse_accum: cute.Tensor | None = None,
        stream: cuda.CUstream = None,
    ):
        "Launch the native prefill kernel."
        p = self._prepare_launch(
            mQ,
            mK,
            mV,
            mO,
            mLSE,
            softmax_scale,
            mCuSeqlensQ,
            mCuSeqlensK,
            mSeqUsedQ,
            mSeqUsedK,
            total_q_unpadded,
            aux_tensors,
        )
        _kernel_obj = self.kernel_split_d(
            p.mQ,
            p.mK,
            p.mV,
            p.mO,
            p.mLSE,
            mCuSeqlensQ,
            mCuSeqlensK,
            mSeqUsedQ,
            mSeqUsedK,
            p.softmax_scale_log2,
            p.softmax_scale,
            window_size_left,
            window_size_right,
            self.sQ_layout,
            self.sK_layout,
            self.sV_layout,
            self.sO_layout,
            self.sP_layout,
            self.sKp_layout,
            self.sKst_layout,
            self.sV_groups_layout,
            self.gmem_tiled_copy_Q,
            self.gmem_tiled_copy_K,
            self.gmem_tiled_copy_V,
            self.gmem_tiled_copy_O,
            self.gmem_tiled_copy_Kp,
            p.tiled_mma_qk,
            p.tiled_mma_pv,
            p.SharedStorage,
            p.tile_sched_params,
            p.TileScheduler,
            aux_tensors,
            p.fastdiv_mods,
            loader,
            learnable_sink,
            o_accum,
            lse_accum,
        )
        # Packed smem: when the footprint admits 3 CTAs/SM, emit
        # __launch_bounds__-style minctasm so ptxas caps registers to
        # the 3-CTA budget (170 at 128 threads) — the whole point of the
        # packed inversion is this third CTA. Residency is the SM's
        # capacity, read from the card the kernel compiles for.
        _smem_bytes = p.SharedStorage.size_in_bytes()
        if const_expr(
            self.packed_smem_k
            and self.num_threads == 128
            and _smem_budget.ctas_fit_per_sm(3, _smem_bytes)
        ):
            _kernel_obj.launch(
                grid=p.grid_dim,
                block=[self.num_threads, 1, 1],
                smem=_smem_bytes,
                stream=stream,
                min_blocks_per_mp=3,
            )
        elif const_expr(
            self.q_in_regs
            and self.num_threads == 128
            and _smem_budget.ctas_fit_per_sm(3, _smem_bytes)
        ):
            # The codec ring with Q in registers: when its smem admits three CTAs
            # per SM, bound registers to the three-CTA budget (170 at 128
            # threads), which its live set meets without spilling. The explicit
            # carveout (all of it smem) keeps the compile from reading a device.
            _kernel_obj.launch(
                grid=p.grid_dim,
                block=[self.num_threads, 1, 1],
                smem=_smem_bytes,
                stream=stream,
                min_blocks_per_mp=3,
                preferred_smem_carveout=100,
            )
        else:
            _kernel_obj.launch(
                grid=p.grid_dim,
                block=[self.num_threads, 1, 1],
                smem=_smem_bytes,
                stream=stream,
            )
