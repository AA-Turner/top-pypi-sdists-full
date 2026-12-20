# SPDX-License-Identifier: Apache-2.0
"Engine-agnostic runtime state for the fused compress-and-store kernel."

from __future__ import annotations

from typing import Any

import torch

from tkv.config import tkv_flags
from tkv.core import lane_dim, padded_dim
from tkv.runtime.codec_tables import (
    codec_table_stamp,
    require_stageable_codec_tables,
    stage_codec_table,
)
from tkv.runtime.memory_plan import device_cast_into, host_master, persistent_cast
from tkv.runtime.rotation import (
    _invariant_rotation,
    _oscar_matmul,
    _rotation_accum_dtype,
    oscar_matmul_captured,
)

# Lazy import of the kernel so this module loads cleanly on hosts without
# CUDA (e.g., docs builds, CI lint stage 1). Kernel is fetched on first
# CompressStoreState construction.


def _scale_inv_to_pad(scale: torch.Tensor, pd: int, dev: torch.device) -> torch.Tensor:
    "Return the inverse scale padded to the kernel's read dimension."
    inv = (1.0 / scale).float().to(dev).contiguous()
    n = inv.numel()
    if n == pd:
        return inv
    if n > pd:
        raise ValueError(
            f"per-channel scale has {n} elements but the compress kernel reads "
            f"{pd} (padded_dim of this layer's head_size); the codec belongs to "
            f"a different head dim than the one this state was built for."
        )
    out = torch.ones(pd, dtype=torch.float32, device=dev)
    out[:n] = inv
    return out


class CompressStoreState:
    "Per-layer state for running the fused compress-and-store kernel."

    def __init__(
        self,
        ops: Any,
        head_size: int,
        num_kv_heads: int,
        k_bits: int,
        v_bits: int,
        device: torch.device | str,
        *,
        disable_prescale: bool = False,
    ) -> None:
        # Per-side VQ: K and V each choose VQ vs scalar independently. One
        # compress kernel serves both codecs, specialised per side on
        # VQ_MODE_K / VQ_MODE_V, so there is no module to switch between.
        self._vq_mode_k = bool(getattr(ops, "vq_mode_k", False))
        self._vq_mode_v = bool(getattr(ops, "vq_mode_v", False))
        self._vq_mode = self._vq_mode_k or self._vq_mode_v

        from tkv.config import should_use_triton_engine

        self._use_triton = should_use_triton_engine(device)
        if self._use_triton:
            from tkv.kernels.triton_compress_store import triton_compress_store

            self._fn = triton_compress_store
        else:
            from tkv.kernels.cuda_compress_store import fused_compress_store

            self._fn = fused_compress_store
        # Arrival counters of the one-launch rotate+compress (_rotate_compress_ok).
        self._rc_counters: torch.Tensor | None = None
        dev = torch.device(device)
        self._head_size = int(head_size)
        self._num_kv_heads = int(num_kv_heads)
        self._k_bits = int(k_bits)
        self._v_bits = int(v_bits)

        # Cache the codec's boundary + centroid tensors on the target
        # device. Kernel expects fp32 contiguous. Under vq_mode these
        # scalar tensors are still cached (harmless -- the VQ kernel path
        # never reads them) so nothing else touching this state breaks.
        self._k_bounds = ops.k_boundaries.float().to(dev).contiguous()
        self._v_bounds = ops.v_boundaries.float().to(dev).contiguous()
        self._k_cents = ops.k_centroids.float().to(dev).contiguous()
        self._v_cents = ops.v_centroids.float().to(dev).contiguous()
        # Kernel wants flat (n_centroids*2,) fp32 [cx0,cy0,cx1,cy1,...] per VQ side;
        # a scalar side passes None (kernel reads nullptr, never touches it).
        self._ops = ops
        self._dev = dev
        self._vq_k_cents = None
        self._vq_v_cents = None
        self._vq_stamp: dict[str, tuple | None] = {"k": None, "v": None}
        self._ensure_vq_tables()

        self._k_nc = bool(getattr(ops, "k_norm_correction", False))

        # Per-channel 1/s_c inv-scales (identity vector when calibration
        # has none). The ablation toggle replaces both sides with 1.0 to
        # neutralize the per-channel pre-scale without re-calibrating.
        #
        # LENGTH IS THE KERNEL'S READ BOUND, NOT THE MODEL'S HEAD DIM. The
        # compress kernel stages ``scale_inv[d]`` for every ``d < D_STORE``
        # (see the shared-memory fill in ``cuda_compress_store``), and
        # D_STORE is ``padded_dim(head_size)``: the next power of two for a
        # padded head, which reads past the end of a head_size-long buffer. The codec's own per-channel scales are
        # already padded_dim-long (enforced by ``set_per_channel_scales``);
        # a vector from anywhere else is extended with the neutral 1.0,
        # since those channels carry the WHT's zero padding.
        pd = padded_dim(self._head_size)
        if disable_prescale:
            self._k_scale_inv = torch.ones(pd, dtype=torch.float32, device=dev)
            self._v_scale_inv = torch.ones(pd, dtype=torch.float32, device=dev)
        else:
            self._k_scale_inv = _scale_inv_to_pad(ops.k_per_channel_scale, pd, dev)
            self._v_scale_inv = _scale_inv_to_pad(ops.v_per_channel_scale, pd, dev)

        # OSCAR rotation (the store's basis when it is OSCAR, see tkv.oscar). The fused
        # kernel hardcodes the Hadamard butterfly, so the data-driven half
        # (``U . P_br``) is applied here as a per-head pre-transform and the
        # per-channel scale is FOLDED INTO IT — the kernel's own scale_inv is
        # then forced to ones so the composition is exactly
        # ``quantize(normalize((x / s_c) @ U . H . P_br))``.
        self._oscar_pre_k: torch.Tensor | None = None
        self._oscar_pre_v: torch.Tensor | None = None
        # Persistent buffers + dtype casts so the pre-transform is
        # CUDAGraph-capturable (see _oscar_apply).
        self._oscar_bufs: dict[str, torch.Tensor] = {}
        self._oscar_mats_by_dtype: dict[tuple[str, torch.dtype], torch.Tensor] = {}
        for side, sc in (("k", self._k_scale_inv), ("v", self._v_scale_inv)):
            pre = getattr(ops, f"oscar_pre_{side}", None)
            if pre is None:
                continue
            pre = pre.float().to(dev)
            folded = (sc.view(1, -1, 1) * pre).contiguous()  # diag(1/s_c) @ U.P
            # Kernels read the per-dtype cast ``_oscar_mats`` builds, never this
            # fp32 master: it lives in pinned host memory, not on the device.
            setattr(self, f"_oscar_pre_{side}", host_master(folded))
            ones = torch.ones_like(sc)
            if side == "k":
                self._k_scale_inv = ones
            else:
                self._v_scale_inv = ones

    def _oscar_apply(self, side: str, x: torch.Tensor, pre: torch.Tensor) -> torch.Tensor:
        "Apply the OSCAR pre-transform to a batch of per-head vectors."
        accum = _rotation_accum_dtype(x.dtype)
        mats = self._oscar_mats(side, accum, pre)
        if accum != x.dtype:
            return _oscar_matmul(x.float(), mats).to(x.dtype)
        if not torch.cuda.is_current_stream_capturing():
            return _oscar_matmul(x, mats)
        return oscar_matmul_captured(self._oscar_bufs, side, x, mats)

    def _oscar_pretransform(
        self, key: torch.Tensor, value: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """:meth:`_oscar_pretransform_q` without a query."""
        return self._oscar_pretransform_q(key, value, None)[:2]

    def _oscar_pretransform_q(
        self, key: torch.Tensor, value: torch.Tensor, q_oscar
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor | None]:
        "Apply this layer's OSCAR pre-transforms to keys, values, and optionally queries."
        from tkv.kernels.cuda_compress_store import OSCAR_ROTATE_MAX_ROWS, oscar_pretransform_kv

        dtype = key.dtype
        if (
            not self._use_triton
            and dtype == torch.bfloat16
            and _rotation_accum_dtype(dtype) == dtype
            and key.shape[0] <= OSCAR_ROTATE_MAX_ROWS
        ):
            pre_k, pre_v = self._oscar_pre_k, self._oscar_pre_v
            # The step's query rides the same launch where the rotation
            # kernel is instantiated at its width (an unpadded head_dim).
            if q_oscar is not None and (
                q_oscar[0].dtype != dtype or self._head_size != lane_dim(self._head_size)
            ):
                q_oscar = None
            res = oscar_pretransform_kv(
                key,
                value,
                None if pre_k is None else self._oscar_mats("k", dtype, pre_k),
                None if pre_v is None else self._oscar_mats("v", dtype, pre_v),
                self._head_size,
                self._k_bits,
                self._v_bits,
                self._num_kv_heads,
                k_norm_correction=self._k_nc,
                vq_mode_k=self._vq_mode_k,
                vq_mode_v=self._vq_mode_v,
                q_oscar=q_oscar,
                page_tail=getattr(self, "_page_tail", None),
            )
            return (res[0], res[1], res[2] if q_oscar is not None else None)
        if self._oscar_pre_k is not None:
            key = self._oscar_apply("k", key, self._oscar_pre_k)
        if self._oscar_pre_v is not None:
            value = self._oscar_apply("v", value, self._oscar_pre_v)
        return key, value, None

    def _rotate_compress_ok(self, key: torch.Tensor) -> bool:
        "Return whether OSCAR rotation and compression can run in one launch."
        from tkv.kernels.cuda_compress_store import ROTATE_COMPRESS_MAX_ROWS, fused_compress_store

        dtype = key.dtype
        if not (
            self._oscar_pre_k is not None
            and self._oscar_pre_v is not None
            and self._fn is fused_compress_store
            and dtype == torch.bfloat16
            and _rotation_accum_dtype(dtype) == dtype
            and key.shape[0] <= ROTATE_COMPRESS_MAX_ROWS
            and self._head_size <= 256
            and (not self._vq_mode_k or self._k_bits <= 4)
            and (not self._vq_mode_v or self._v_bits <= 4)
        ):
            return False
        if getattr(self, "_rc_counters", None) is None:
            if torch.cuda.is_current_stream_capturing():
                return False
            from tkv.kernels.cuda_compress_store import oscar_rotate_counters

            self._rc_counters = oscar_rotate_counters(self._num_kv_heads, key.device)
        return True

    def _prefill_ok(self, n: int, dtype: torch.dtype) -> bool:
        """Whether a chunk of ``n`` rows takes the unified prefill rotate+compress.

        Rows a decode or verify step writes (at most OSCAR_ROTATE_MAX_ROWS) keep
        the decode kernels (in-order OSCAR rotation or split-sides Hadamard).
        Above that, both OSCAR (tensor-core pre-transform + WHT) and Hadamard
        (in-register WHT with amortized codebook staging and overlapped query
        prologue) share ``tkv_prefill_rotate_compress_kernel``. An invariant
        OSCAR rotation keeps its rows kernel for every chunk."""
        from tkv.kernels.cuda_compress_store import OSCAR_ROTATE_MAX_ROWS, fused_compress_store

        oscar = self._oscar_pre_k is not None or self._oscar_pre_v is not None
        return (
            n > OSCAR_ROTATE_MAX_ROWS
            and self._fn is fused_compress_store
            and dtype == torch.bfloat16
            and (not oscar or (_rotation_accum_dtype(dtype) == dtype and not _invariant_rotation()))
            and 64 <= self._head_size <= 256
            and self._head_size == padded_dim(self._head_size)
            and (not self._vq_mode_k or self._k_bits <= 4)
            and (not self._vq_mode_v or self._v_bits <= 4)
        )

    def _oscar_packed(self, side: str) -> torch.Tensor:
        """The side's bf16 pre-transform in the prefill kernel's fragment order."""
        from tkv.kernels.cuda_compress_store import oscar_prefill_pack

        key = (f"{side}_prefill", torch.bfloat16)
        cached = self._oscar_mats_by_dtype.get(key)
        if cached is not None:
            return cached
        pre = self._oscar_pre_k if side == "k" else self._oscar_pre_v
        mats = self._oscar_mats(side, torch.bfloat16, pre)
        return persistent_cast(self._oscar_mats_by_dtype, key, lambda: oscar_prefill_pack(mats))

    def _prefill_rotate_compress(
        self, key, value, kv_cache, slot_mapping, k_rot_out, v_rot_out, ring, ring_dst, pre
    ) -> None:
        "Rotate and compress a prefill chunk (and run its prologue) in one launch."
        from tkv.kernels.cuda_compress_store import oscar_prefill_compress

        oscar_prefill_compress(
            key,
            value,
            None if self._oscar_pre_k is None else self._oscar_packed("k"),
            None if self._oscar_pre_v is None else self._oscar_packed("v"),
            kv_cache,
            slot_mapping,
            self._k_bounds,
            self._v_bounds,
            self._head_size,
            self._k_bits,
            self._v_bits,
            self._num_kv_heads,
            k_centroids=self._k_cents,
            v_centroids=self._v_cents,
            k_norm_correction=self._k_nc,
            k_scale_inv=self._k_scale_inv,
            v_scale_inv=self._v_scale_inv,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            vq_k_centroids=self._vq_k_cents,
            vq_v_centroids=self._vq_v_cents,
            k_rot_out=k_rot_out,
            v_rot_out=v_rot_out,
            ring_q=None if ring is None else ring.q,
            ring_s=None if ring is None else ring.s,
            ring_dst=None if ring is None else ring_dst,
            pre=pre,
        )

    def _q_rides(self, q_oscar, dtype: torch.dtype):
        "The query rows that ride a rotate+compress launch, or None."
        if q_oscar is None or q_oscar[0].dtype != dtype:
            return None
        return q_oscar if self._head_size == lane_dim(self._head_size) else None

    def _prologue_rides(self, key, slot_mapping, k_rot_out, v_rot_out, pre, q_oscar) -> bool:
        """Whether a decode step's prologue runs in its rotate+compress launch:
        every row it writes is compressed and its query, if any, rides."""
        return (
            k_rot_out is None
            and v_rot_out is None
            and pre.q_rot_scale is None
            and key.shape[0] == slot_mapping.shape[0]
            and (pre.q_raw is None) == (self._q_rides(q_oscar, key.dtype) is None)
            and self._rotate_compress_ok(key)
        )

    def _rotate_compress(
        self, key, value, kv_cache, slot_mapping, ring, ring_dst, q_oscar, pre=None
    ):
        """The OSCAR K/V pre-transform and the compress-store in one launch;
        the step's query rides it as in :meth:`_oscar_pretransform_q`, and a
        prologue ``pre`` runs in it too."""
        from tkv.kernels.cuda_compress_store import oscar_rotate_compress

        dtype = key.dtype
        q_oscar = self._q_rides(q_oscar, dtype)
        return oscar_rotate_compress(
            key,
            value,
            self._oscar_mats("k", dtype, self._oscar_pre_k),
            self._oscar_mats("v", dtype, self._oscar_pre_v),
            kv_cache,
            slot_mapping,
            self._k_bounds,
            self._v_bounds,
            self._head_size,
            self._k_bits,
            self._v_bits,
            self._num_kv_heads,
            self._rc_counters,
            q_oscar=q_oscar,
            k_centroids=self._k_cents,
            v_centroids=self._v_cents,
            k_norm_correction=self._k_nc,
            k_scale_inv=self._k_scale_inv,
            v_scale_inv=self._v_scale_inv,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            vq_k_centroids=self._vq_k_cents,
            vq_v_centroids=self._vq_v_cents,
            ring_q=None if ring is None else ring.q,
            ring_s=None if ring is None else ring.s,
            ring_dst=None if ring is None else ring_dst,
            pre=pre,
        )

    def _oscar_mats(self, side: str, dtype: torch.dtype, pre: torch.Tensor) -> torch.Tensor:
        """Pre-transform matrices cast to ``dtype``, cached per (side, dtype)."""
        key = (side, dtype)
        cached = self._oscar_mats_by_dtype.get(key)
        if cached is not None:
            return cached
        return persistent_cast(
            self._oscar_mats_by_dtype,
            key,
            shape=tuple(pre.shape),
            dtype=dtype,
            device=self._dev,
            fill=lambda out: device_cast_into(pre, out),
        )

    @classmethod
    def from_env(
        cls,
        ops: Any,
        head_size: int,
        num_kv_heads: int,
        k_bits: int,
        v_bits: int,
        device: torch.device | str,
    ) -> CompressStoreState:
        "Construct state using the configured prescale toggle."
        return cls(
            ops,
            head_size,
            num_kv_heads,
            k_bits,
            v_bits,
            device,
            disable_prescale=tkv_flags().disable_prescale,
        )

    def _ensure_vq_tables(self) -> None:
        "Stage VQ codebooks for the kernel, refreshing changed tables."
        for side in ("k", "v"):
            if not getattr(self, f"_vq_mode_{side}"):
                continue
            name = f"vq_{side}_centroids"
            src = getattr(self._ops, name)
            if src is None:
                raise ValueError(
                    f"CompressStoreState: ops.vq_mode_{side}=True but {name} "
                    f"is None -- calibration did not populate the {side.upper()} "
                    "group-2 codebook for this layer."
                )
            stamp = codec_table_stamp(src, name)
            if stamp == self._vq_stamp[side]:
                continue
            require_stageable_codec_tables(((name, src),), self._dev, True)
            setattr(self, f"_vq_{side}_cents", stage_codec_table(src, self._dev, flatten=True))
            self._vq_stamp[side] = stamp

    @property
    def k_norm_correction(self) -> bool:
        """Whether this layer applies the K-norm correction term."""
        return self._k_nc

    def __call__(
        self,
        key: torch.Tensor,
        value: torch.Tensor,
        kv_cache: torch.Tensor,
        slot_mapping: torch.Tensor,
        *,
        k_rot_out: torch.Tensor | None = None,
        v_rot_out: torch.Tensor | None = None,
        ring: Any = None,
        ring_dst: torch.Tensor | None = None,
        pre: Any = None,
        q_oscar: tuple[torch.Tensor, torch.Tensor] | None = None,
    ) -> torch.Tensor | None:
        "Compress a batch of key and value vectors into the paged cache."
        if self._vq_mode:
            self._ensure_vq_tables()
        oscar = self._oscar_pre_k is not None or self._oscar_pre_v is not None
        n_rows = slot_mapping.shape[0] if pre is not None else key.shape[0]
        if self._prefill_ok(n_rows, key.dtype):
            self._prefill_rotate_compress(
                key,
                value,
                kv_cache,
                slot_mapping[:n_rows],
                k_rot_out,
                v_rot_out,
                ring,
                ring_dst,
                pre,
            )
            return None
        if (
            pre is not None
            and oscar
            and self._prologue_rides(key, slot_mapping, k_rot_out, v_rot_out, pre, q_oscar)
        ):
            return self._rotate_compress(
                key, value, kv_cache, slot_mapping, ring, ring_dst, q_oscar, pre=pre
            )
        if pre is not None and oscar:
            # OSCAR's pre-rotation sits between the rows the bypass attends
            # over and the codec, and it is a per-head D x D product: inside
            # the one-warp-per-row compress it would walk each head's whole
            # matrix per row (see _oscar_rotate.cuh). So the prologue runs as
            # its own launch over zero compressed rows -- every warp writes
            # its Q/K/V rows and returns before the codec -- and the written
            # K/V then take the path an engine's own rows take: the OSCAR
            # pre-transform, then the plain compress. The codes are those of
            # the rows attended over, as in the unfused chain.
            self._fn(
                key,
                value,
                kv_cache,
                slot_mapping[:0],
                self._k_bounds,
                self._v_bounds,
                self._head_size,
                self._k_bits,
                self._v_bits,
                self._num_kv_heads,
                k_centroids=self._k_cents,
                v_centroids=self._v_cents,
                k_norm_correction=self._k_nc,
                k_scale_inv=self._k_scale_inv,
                v_scale_inv=self._v_scale_inv,
                vq_mode_k=self._vq_mode_k,
                vq_mode_v=self._vq_mode_v,
                vq_k_centroids=self._vq_k_cents,
                vq_v_centroids=self._vq_v_cents,
                pre=pre,
            )
            n_slots = slot_mapping.shape[0]
            key, value = key[:n_slots], value[:n_slots]
            pre = None
        if pre is not None:
            self._fn(
                key,
                value,
                kv_cache,
                slot_mapping,
                self._k_bounds,
                self._v_bounds,
                self._head_size,
                self._k_bits,
                self._v_bits,
                self._num_kv_heads,
                k_centroids=self._k_cents,
                v_centroids=self._v_cents,
                k_norm_correction=self._k_nc,
                k_scale_inv=self._k_scale_inv,
                v_scale_inv=self._v_scale_inv,
                k_rot_out=k_rot_out,
                v_rot_out=v_rot_out,
                vq_mode_k=self._vq_mode_k,
                vq_mode_v=self._vq_mode_v,
                vq_k_centroids=self._vq_k_cents,
                vq_v_centroids=self._vq_v_cents,
                ring_q=None if ring is None else ring.q,
                ring_s=None if ring is None else ring.s,
                ring_dst=None if ring is None else ring_dst,
                pre=pre,
            )
            return
        N = key.shape[0]
        key, value = key[:N], value[:N]
        if k_rot_out is None and v_rot_out is None and self._rotate_compress_ok(key):
            return self._rotate_compress(
                key, value, kv_cache, slot_mapping[:N], ring, ring_dst, q_oscar
            )
        q_rot = None
        if self._oscar_pre_k is not None or self._oscar_pre_v is not None:
            from tkv.kernels.cuda_compress_store import cache_page_tail

            # The pre-transform runs the module the compress below runs.
            self._page_tail = cache_page_tail(
                kv_cache, self._num_kv_heads, self._head_size, self._k_bits, self._v_bits
            )
            if q_oscar is None:
                key, value = self._oscar_pretransform(key, value)
            else:
                key, value, q_rot = self._oscar_pretransform_q(key, value, q_oscar)
        self._fn(
            key[:N],
            value[:N],
            kv_cache,
            slot_mapping[:N],
            self._k_bounds,
            self._v_bounds,
            self._head_size,
            self._k_bits,
            self._v_bits,
            self._num_kv_heads,
            k_centroids=self._k_cents,
            v_centroids=self._v_cents,
            k_norm_correction=self._k_nc,
            k_scale_inv=self._k_scale_inv,
            v_scale_inv=self._v_scale_inv,
            k_rot_out=k_rot_out,
            v_rot_out=v_rot_out,
            vq_mode_k=self._vq_mode_k,
            vq_mode_v=self._vq_mode_v,
            vq_k_centroids=self._vq_k_cents,
            vq_v_centroids=self._vq_v_cents,
            ring_q=None if ring is None else ring.q,
            ring_s=None if ring is None else ring.s,
            ring_dst=None if ring is None else ring_dst,
        )
        return q_rot
