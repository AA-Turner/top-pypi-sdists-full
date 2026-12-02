# SPDX-License-Identifier: Apache-2.0
"Decompress packed cache pages into dense K/V tensors."

from __future__ import annotations

from typing import Any

import torch

from tkv.runtime.layout import NORM_BYTES

# Norm tensor dtype for the in-cache 2-byte L2 norms.
NORM_TORCH_DTYPE = torch.bfloat16

try:  # pragma: no cover — Triton is the fast path; CPU fallback uses codec
    import triton as _triton  # noqa: F401

    _TRITON_AVAILABLE = True
except ImportError:
    _TRITON_AVAILABLE = False


class SharedDecompressBuffers:
    "Shared workspace for decompressed cache pages."

    buf: torch.Tensor | None = None
    buf_capacity: int = 0
    _fixed: bool = False

    @classmethod
    def init_fixed(
        cls, capacity: int, BS: int, H: int, D: int, dtype: torch.dtype, device: torch.device
    ) -> None:
        "Pre-allocate workspace at a fixed capacity."
        cls.buf_capacity = capacity
        cls.buf = torch.zeros(2, capacity, BS, H, D, dtype=dtype, device=device)
        cls._fixed = True

    @classmethod
    def ensure(
        cls, P: int, BS: int, H: int, D: int, dtype: torch.dtype, device: torch.device
    ) -> None:
        """Make sure the workspace can hold ``P+1`` pages of shape ``(BS, H, D)``."""
        if cls._fixed:
            return
        need = P + 1
        shape_match = (
            cls.buf is not None
            and cls.buf.shape[2] == BS
            and cls.buf.shape[3] == H
            and cls.buf.shape[4] == D
        )
        if need > cls.buf_capacity or cls.buf is None or not shape_match:
            cls.buf = None
            if shape_match:
                cls.buf_capacity = max(need, cls.buf_capacity * 2, 64)
            else:
                # Different head_dim layer — reset to exact need; don't
                # carry over inflated capacity from a different D. The
                # buffer is capacity*BS*H*D elements, so a page count
                # sized at a narrow head dim allocates proportionally
                # more at a wide one.
                cls.buf_capacity = max(need, 64)
            cls.buf = torch.zeros(2, cls.buf_capacity, BS, H, D, dtype=dtype, device=device)

    @classmethod
    def get_kv(cls, P: int):
        """Return ``(K_view, V_view, KV_view)`` for the first ``P+1`` pages.

        K and V are contiguous; KV is strided (interleaved-layer view
        for a combined-KV paged consumer).
        """
        k = cls.buf[0, : P + 1]  # (P+1, BS, H, D) contiguous
        v = cls.buf[1, : P + 1]  # (P+1, BS, H, D) contiguous
        kv = cls.buf[:, : P + 1].permute(1, 0, 2, 3, 4)  # (P+1, 2, BS, H, D)
        return k, v, kv


class DecompressState:
    "Per-layer decompressor for packed cache pages."

    def __init__(
        self,
        ops: Any,
        num_kv_heads: int,
        head_size: int,
        d_pad: int,
        k_bits: int,
        v_bits: int,
        k_packed_dim: int,
        v_packed_dim: int,
        k_norm_off: int,
        v_packed_off: int,
        v_norm_off: int,
    ) -> None:
        self._ops = ops
        self._num_kv_heads = int(num_kv_heads)
        self._head_size = int(head_size)
        self._d_pad = int(d_pad)
        self._k_bw = int(k_bits)
        self._v_bw = int(v_bits)
        self._k_pd = int(k_packed_dim)
        self._v_pd = int(v_packed_dim)
        self._k_norm_off = int(k_norm_off)
        self._v_packed_off = int(v_packed_off)
        self._v_norm_off = int(v_norm_off)
        # Lazy: R_inv folded with per-channel scales is built on first
        # call (needs to live on the kv_cache device).
        self._k_R_inv_scaled: torch.Tensor | None = None
        self._v_R_inv_scaled: torch.Tensor | None = None
        # Lazy: codec centroids migrated to the kv_cache device. ops
        # may be CPU-resident (vLLM TkvOps default; SGLang too); the
        # triton/cuda kernels need GPU pointers.
        self._k_centroids_dev: torch.Tensor | None = None
        self._v_centroids_dev: torch.Tensor | None = None
        # Per-shape remap cache (B, actual_max_pages -> remapped index).
        self._remap_cache: torch.Tensor | None = None
        self._remap_key: tuple | None = None

    def _k_centroids(self, device: torch.device) -> torch.Tensor:
        """Return K centroids on ``device``, migrating + caching on first use."""
        if self._k_centroids_dev is None or self._k_centroids_dev.device != device:
            self._k_centroids_dev = self._ops.k_centroids.to(device)
        return self._k_centroids_dev

    def _v_centroids(self, device: torch.device) -> torch.Tensor:
        """Return V centroids on ``device``, migrating + caching on first use."""
        if self._v_centroids_dev is None or self._v_centroids_dev.device != device:
            self._v_centroids_dev = self._ops.v_centroids.to(device)
        return self._v_centroids_dev

    def _ensure_R_inv_scaled(self, device: torch.device) -> None:
        "Fold per-channel scales into inverse rotation matrices."
        if self._k_R_inv_scaled is not None:
            return
        ks = self._ops.k_per_channel_scale.to(device=device, dtype=torch.float32)
        vs = self._ops.v_per_channel_scale.to(device=device, dtype=torch.float32)
        k_R_inv = self._ops.k_R_inv.to(device=device, dtype=torch.float32)
        v_R_inv = self._ops.v_R_inv.to(device=device, dtype=torch.float32)
        self._k_R_inv_scaled = (k_R_inv * ks.unsqueeze(0)).contiguous()
        self._v_R_inv_scaled = (v_R_inv * vs.unsqueeze(0)).contiguous()

    def __call__(
        self,
        kv_cache: torch.Tensor,
        block_table: torch.Tensor,
        seq_lens: torch.Tensor,
        dtype: torch.dtype,
        raw: bool = False,
        max_seq_len: int | None = None,
    ):
        "Decompress referenced pages and return workspace views with a remapped block table."
        H = self._num_kv_heads
        D = self._head_size
        BS = kv_cache.shape[1]

        B = block_table.shape[0]
        max_pages = block_table.shape[1]
        pages_needed = (seq_lens + BS - 1) // BS
        col_idx = torch.arange(max_pages, device=block_table.device)
        valid_mask = col_idx.unsqueeze(0) < pages_needed.unsqueeze(1)

        D_out = self._d_pad if raw else D

        # Trim block_table to actually-used columns so the workspace is
        # not sized for — and the kernel does not walk — pages no
        # sequence in this batch references.
        if max_seq_len is not None:
            actual_max_pages = min(max_pages, (max_seq_len + BS - 1) // BS)
        else:
            # No host bound: the table width covers every row.
            actual_max_pages = max_pages
        P = B * actual_max_pages
        if P == 0:
            empty = torch.zeros(1, BS, H, D_out, dtype=dtype, device=kv_cache.device)
            return empty, empty, empty, block_table

        all_pages = block_table[:, :actual_max_pages].reshape(-1)
        num_vectors = P * BS * H

        SharedDecompressBuffers.ensure(P, BS, H, D_out, dtype, kv_cache.device)

        from tkv.kernels.cuda_compress_store import slot_norm_stride, slot_section

        pages = kv_cache[all_pages]
        ns = slot_norm_stride(kv_cache, H, self._k_norm_off, self._v_norm_off)

        def sec(off, nbytes, norm=False):
            return slot_section(pages, off, nbytes, ns, norm).reshape(P * BS, nbytes)

        kp = sec(0, H * self._k_pd).reshape(num_vectors, self._k_pd)
        kn = (
            sec(self._k_norm_off, H * NORM_BYTES, True)
            .reshape(num_vectors, NORM_BYTES)
            .contiguous()
            .view(NORM_TORCH_DTYPE)
            .squeeze(-1)
            .float()
        )
        vp = sec(self._v_packed_off, H * self._v_pd).reshape(num_vectors, self._v_pd)
        vn = (
            sec(self._v_norm_off, H * NORM_BYTES, True)
            .reshape(num_vectors, NORM_BYTES)
            .contiguous()
            .view(NORM_TORCH_DTYPE)
            .squeeze(-1)
            .float()
        )

        dev = kv_cache.device
        if raw and _TRITON_AVAILABLE:
            from tkv.codec.triton_kernels import triton_decompress_raw

            k_out = SharedDecompressBuffers.buf[0, 1 : P + 1].reshape(num_vectors, D_out)
            v_out = SharedDecompressBuffers.buf[1, 1 : P + 1].reshape(num_vectors, D_out)
            triton_decompress_raw(kp, kn, self._k_centroids(dev), self._k_bw, D, out=k_out)
            triton_decompress_raw(vp, vn, self._v_centroids(dev), self._v_bw, D, out=v_out)
        elif _TRITON_AVAILABLE:
            from tkv.codec.triton_kernels import triton_decompress

            self._ensure_R_inv_scaled(dev)
            k_out = SharedDecompressBuffers.buf[0, 1 : P + 1].reshape(num_vectors, D_out)
            v_out = SharedDecompressBuffers.buf[1, 1 : P + 1].reshape(num_vectors, D_out)
            triton_decompress(
                kp, kn, self._k_R_inv_scaled, self._k_centroids(dev), self._k_bw, D, out=k_out
            )
            triton_decompress(
                vp, vn, self._v_R_inv_scaled, self._v_centroids(dev), self._v_bw, D, out=v_out
            )
        elif raw:
            # raw=True: output in rotated space (D_PAD), no R_inv applied.
            # Caller is responsible for rotating Q via k_R_fwd.
            SharedDecompressBuffers.buf[0, 1 : P + 1] = (
                self._ops.decompress_k_raw(kp, kn).to(dtype).view(P, BS, H, D_out)
            )
            SharedDecompressBuffers.buf[1, 1 : P + 1] = (
                self._ops.decompress_v_raw(vp, vn).to(dtype).view(P, BS, H, D_out)
            )
        else:
            SharedDecompressBuffers.buf[0, 1 : P + 1] = (
                self._ops.decompress_k(kp, kn).to(dtype).view(P, BS, H, D_out)
            )
            SharedDecompressBuffers.buf[1, 1 : P + 1] = (
                self._ops.decompress_v(vp, vn).to(dtype).view(P, BS, H, D_out)
            )

        # Build / reuse the remapped block table.
        remap_key = (P, B, actual_max_pages)
        if self._remap_cache is None or self._remap_key != remap_key:
            remapped = torch.arange(
                1,
                P + 1,
                dtype=block_table.dtype,
                device=block_table.device,
            ).reshape(B, actual_max_pages)
            valid_mask_trimmed = valid_mask[:, :actual_max_pages]
            remapped = remapped * valid_mask_trimmed.to(remapped.dtype)
            self._remap_cache = remapped
            self._remap_key = remap_key
        else:
            remapped = self._remap_cache

        compact_k, compact_v, compact_kv = SharedDecompressBuffers.get_kv(P)
        return compact_k, compact_v, compact_kv, remapped
