# SPDX-License-Identifier: Apache-2.0
"Core compression, decompression, and byte-accounting mixin."

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from tkv.core import (
    dequantize,
    dequantize_raw,
    pack_indices,
    quantize,
    unpack_indices,
)
from tkv.errors import TkvConfigError, TkvUnsupportedError

if TYPE_CHECKING:  # the concrete class these mixins compose into
    from tkv.codec import TkvCodec


class _BaseCodecMethods:
    """Non-MLA compress/decompress, pre-rotation, and byte-accounting."""

    def to(self, device: torch.device | str) -> TkvCodec:
        """Move all persistent tensors to device. Returns self."""
        dev = torch.device(device)
        for attr in (
            "k_centroids",
            "k_boundaries",
            "v_centroids",
            "v_boundaries",
            "k_R_fwd",
            "k_R_inv",
            "v_R_fwd",
            "v_R_inv",
            "k_per_channel_scale",
            "v_per_channel_scale",
        ):
            setattr(self, attr, getattr(self, attr).to(dev, non_blocking=True))
        self.device = str(dev)
        return self

    def set_per_channel_scales(
        self,
        k_scale: torch.Tensor | None,
        v_scale: torch.Tensor | None,
    ) -> None:
        "Set per-channel pre-scales for keys and values."
        dev = self.k_per_channel_scale.device

        def _validated(name: str, scale: torch.Tensor) -> torch.Tensor:
            # ValueError (not assert) — asserts are stripped under -O, and a
            # wrong-length or non-finite scale silently corrupts every
            # compress/decompress for this layer.
            t = scale.to(torch.float32).to(dev).contiguous()
            if t.numel() != self._pd:
                raise TkvConfigError(f"{name} length {t.numel()} != padded_dim {self._pd}")
            if not torch.isfinite(t).all():
                raise TkvConfigError(
                    f"{name} contains non-finite values (NaN/Inf); "
                    "per-channel pre-scales must be finite."
                )
            return t.contiguous()

        if k_scale is not None:
            self.k_per_channel_scale = _validated("k_scale", k_scale)
        if v_scale is not None:
            self.v_per_channel_scale = _validated("v_scale", v_scale)

    # ── Compress ─────────────────────────────────────────────────────────────

    def _require_non_mla(self, method_name: str) -> None:
        """Raise if the codec was built with rope_head_dim (MLA layer)."""
        if self.rope_head_dim != 0:
            raise RuntimeError(
                f"{method_name} is the non-MLA entry point; got "
                f"rope_head_dim={self.rope_head_dim}. MLA layers must "
                f"call compress_shared_kv(kv_c, k_pe) instead."
            )

    def _require_scalar_quantizer(self, method_name: str, side: str) -> None:
        "Raise if the specified side uses the unsupported vq2 quantizer."
        if getattr(self, f"vq_mode_{side}", False):
            raise TkvUnsupportedError(
                f"{method_name}: this codec's {side.upper()} side is set to the vq2 "
                "quantizer, which the Python codec path does not implement (it would "
                "run scalar Lloyd silently). Use the CUDA kernels, or a scalar-Lloyd "
                "calibration."
            )

    def compress_k(
        self,
        k: torch.Tensor,
        out_packed: torch.Tensor | None = None,
        out_norms: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        "Compress key vectors. Returns packed bytes and norms."
        self._require_non_mla("compress_k")
        self._require_scalar_quantizer("compress_k", "k")
        return self._compress(
            k,
            self.k_R_fwd,
            self.k_centroids,
            self.k_boundaries,
            self._k_bw,
            out_packed,
            out_norms,
            per_channel_scale=self.k_per_channel_scale,
            norm_correct=self.k_norm_correction,
        )

    def compress_v(
        self,
        v: torch.Tensor,
        out_packed: torch.Tensor | None = None,
        out_norms: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        "Compress value vectors. Returns packed bytes and norms."
        self._require_non_mla("compress_v")
        self._require_scalar_quantizer("compress_v", "v")
        return self._compress(
            v,
            self.v_R_fwd,
            self.v_centroids,
            self.v_boundaries,
            self._v_bw,
            out_packed,
            out_norms,
            per_channel_scale=self.v_per_channel_scale,
            norm_correct=False,
        )

    def _compress(
        self,
        x: torch.Tensor,
        R_fwd: torch.Tensor,
        centroids: torch.Tensor,
        boundaries: torch.Tensor,
        bw: int,
        out_packed: torch.Tensor | None,
        out_norms: torch.Tensor | None,
        *,
        per_channel_scale: torch.Tensor,
        norm_correct: bool,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        "Compress vectors, optionally writing to pre-allocated outputs."
        # Per-channel pre-scale: data-dependent norm means we can't fold
        # 1/s_c into R_fwd. Multiply x by 1/s_c element-wise BEFORE the
        # norm reduce. Identity (ones) is a no-op by construction.
        scale_inv = 1.0 / per_channel_scale
        # `_nope_dim` is the dim the codec actually operates on (==
        # head_dim when rope_head_dim=0, else the leading NoPE block).
        op_dim = self._nope_dim
        if x.is_cuda:
            try:
                from tkv.codec.triton_kernels import triton_compress

                # When NC is requested, the Triton compress kernel folds
                # the 1/||centroids[idx]|| factor in-kernel — no extra pass.
                packed, norms = triton_compress(
                    x,
                    R_fwd,
                    boundaries,
                    bw,
                    op_dim,
                    out_packed=out_packed,
                    out_norms=out_norms,
                    centroids=centroids if norm_correct else None,
                    norm_correct=norm_correct,
                    per_channel_scale_inv=scale_inv,
                )
                return packed, self._cast_norms(norms)
            except ImportError:
                pass
        # PyTorch fallback (CPU or no Triton)
        indices, norms = quantize(
            x, R_fwd, centroids, boundaries, op_dim, per_channel_scale_inv=scale_inv
        )
        if norm_correct:
            v_dq = centroids[indices]
            inv_dq_norm = v_dq.norm(dim=-1).clamp_min(1e-10).reciprocal()
            norms = norms * inv_dq_norm
        packed = pack_indices(indices, bw, op_dim)
        norms_cast = self._cast_norms(norms)
        if out_packed is not None:
            out_packed.copy_(packed)
            packed = out_packed
        if out_norms is not None:
            out_norms.copy_(norms_cast)
            norms_cast = out_norms
        return packed, norms_cast

    # ── Decompress (full — includes R_inv rotation) ──────────────────────────

    def decompress_k(
        self,
        packed: torch.Tensor,
        norms: torch.Tensor,
        *,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Decompress key vectors, optionally writing into an output tensor."
        self._require_scalar_quantizer("decompress_k", "k")
        op_dim = self._nope_dim
        indices = unpack_indices(packed, self._k_bw, op_dim)
        return dequantize(
            indices,
            self._resolve_norms(norms),
            self.k_R_inv,
            self.k_centroids,
            op_dim,
            per_channel_scale=self.k_per_channel_scale,
            out=out,
        )

    def decompress_v(
        self,
        packed: torch.Tensor,
        norms: torch.Tensor,
        *,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Decompress value vectors, optionally writing into an output tensor."
        self._require_scalar_quantizer("decompress_v", "v")
        op_dim = self._nope_dim
        indices = unpack_indices(packed, self._v_bw, op_dim)
        return dequantize(
            indices,
            self._resolve_norms(norms),
            self.v_R_inv,
            self.v_centroids,
            op_dim,
            per_channel_scale=self.v_per_channel_scale,
            out=out,
        )

    # ── Raw decompress (no rotation — for pre-rotated Q attention) ───────────

    def decompress_k_raw(
        self,
        packed: torch.Tensor,
        norms: torch.Tensor,
        *,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Decompress key vectors without applying the inverse rotation."
        self._require_scalar_quantizer("decompress_k_raw", "k")
        indices = unpack_indices(packed, self._k_bw, self._nope_dim)
        return dequantize_raw(indices, self._resolve_norms(norms), self.k_centroids, out=out)

    def decompress_v_raw(
        self,
        packed: torch.Tensor,
        norms: torch.Tensor,
        *,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Decompress value vectors without applying the inverse rotation."
        self._require_scalar_quantizer("decompress_v_raw", "v")
        indices = unpack_indices(packed, self._v_bw, self._nope_dim)
        return dequantize_raw(indices, self._resolve_norms(norms), self.v_centroids, out=out)

    # ── Pre-rotation for attention ───────────────────────────────────────────

    def rotate_query(
        self,
        query: torch.Tensor,
        scale: float = 1.0,
    ) -> torch.Tensor:
        "Pre-rotate queries for attention with raw-decompressed keys."
        q_f32 = query.to(torch.float32)
        # x * 1.0 == x exactly, so the unit scale (MLA folds its scale into
        # the kernel) skips a launch per layer per step.
        if scale != 1.0:
            q_f32 = q_f32 * scale
        # Pad to padded nope_dim. MLA callers must have already sliced Q
        # to the NoPE block before calling rotate_query.
        if self._pd != self._nope_dim:
            q_f32 = torch.nn.functional.pad(q_f32, (0, self._pd - self._nope_dim))
        # Q * s_k per channel before WHT rotate so dot(Q_rot, K_raw_decomp)
        # == dot(Q, K) — matches the 1/s_k divide on the K-compress side.
        q_f32 = q_f32 * self.k_per_channel_scale
        return torch.matmul(q_f32, self.k_R_fwd).to(query.dtype)

    def unrotate_output(self, output: torch.Tensor) -> torch.Tensor:
        "Transform attention output from rotated to original space."
        # Post-WHT multiply by v_R_inv recovers V_scaled = V/s_v in original
        # space; multiply by s_v per channel to recover V. Done inline so
        # the caller doesn't need a separately folded R_inv_scaled.
        out_f32 = torch.matmul(output.to(torch.float32), self.v_R_inv)
        out_f32 = out_f32 * self.v_per_channel_scale
        result = out_f32[..., : self._nope_dim].to(output.dtype)
        return result

    # ── Info ─────────────────────────────────────────────────────────────────

    @property
    def d_pad(self) -> int:
        """Padded dimension (power of 2)."""
        return self._pd

    @property
    def norm_bytes(self) -> int:
        """Bytes per norm value."""
        if self.norm_dtype == "uint8":
            return 1
        return 2  # bfloat16

    @property
    def bytes_per_k_vector(self) -> int:
        """Packed bytes + norm per single K vector."""
        return self.k_packed_dim + self.norm_bytes

    @property
    def bytes_per_v_vector(self) -> int:
        """Packed bytes + norm per single V vector."""
        return self.v_packed_dim + self.norm_bytes

    @property
    def bytes_per_vector(self) -> int:
        """Average packed bytes + norm per vector."""
        return (self.bytes_per_k_vector + self.bytes_per_v_vector) // 2

    @property
    def compression_ratio(self) -> float:
        """Compression ratio vs fp16."""
        original = self.head_dim * 2  # fp16
        compressed = self.bytes_per_vector
        return original / compressed
