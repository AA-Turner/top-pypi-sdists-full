# SPDX-License-Identifier: Apache-2.0
"Codec mixin for compressing and decompressing MLA shared key-value slots."

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from tkv.core import (
    dequantize,
    dequantize_raw,
    packed_dim,
    unpack_indices,
)
from tkv.errors import TkvConfigError

from ._layout import SharedKVSlotLayout

# Rows per rotation GEMM in ``decompress_shared_kv``. cuBLAS picks its kernel,
# and with it the fp32 reduction order, from the GEMM's row count, so one row
# decompressed inside a 431-row call and inside a 704-row call can differ in
# the last fp32 bit and then in the bf16 rounding. Every GEMM is this many
# rows (the tail is zero-padded), so a token's bytes are a function of its own
# slot and not of how many other slots the caller decompressed with it.
_DEQUANT_ROWS = 256

if TYPE_CHECKING:  # the concrete class these mixins compose into
    from tkv.codec import TkvCodec


class _MLACodecMixin:
    "MLA shared-KV compression, decompression, and byte-accounting methods."

    def _require_mla(self) -> None:
        """Raise if the codec was built without rope_head_dim (non-MLA)."""
        if self.rope_head_dim == 0:
            raise RuntimeError(
                "Shared-KV API requires rope_head_dim > 0 (MLA layer); "
                "got rope_head_dim=0. Use compress_k / compress_v for "
                "non-MLA layers."
            )

    def compress_shared_kv(
        self,
        kv_c_normed: torch.Tensor,
        k_pe: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        "Compress the MLA shared-KV slot."
        self._require_mla()
        if kv_c_normed.shape[-1] != self._nope_dim:
            raise TkvConfigError(
                f"compress_shared_kv: kv_c_normed last dim {kv_c_normed.shape[-1]} != nope_dim "
                f"{self._nope_dim} (head_dim - rope_head_dim); pass the latent without its RoPE tail."
            )
        if k_pe.shape[-1] != self.rope_head_dim:
            raise TkvConfigError(
                f"compress_shared_kv: k_pe last dim {k_pe.shape[-1]} != rope_head_dim "
                f"{self.rope_head_dim}; build the codec with the model's qk_rope_head_dim."
            )
        if kv_c_normed.shape[:-1] != k_pe.shape[:-1]:
            raise TkvConfigError(
                f"compress_shared_kv: kv_c_normed {tuple(kv_c_normed.shape[:-1])} and k_pe "
                f"{tuple(k_pe.shape[:-1])} must share leading dims."
            )

        nope_packed, nope_norms = self._compress_shared_latent(kv_c_normed)
        # RoPE tail: bf16 passthrough.
        rope_tail_bf16 = k_pe.to(torch.bfloat16).contiguous()
        return nope_packed, nope_norms, rope_tail_bf16

    def _compress_shared_latent(
        self, kv_c_normed: torch.Tensor, *, out_norms: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Quantize the shared MLA latent using the K-side codec."""
        return self._compress(
            kv_c_normed,
            self.k_R_fwd,
            self.k_centroids,
            self.k_boundaries,
            self._k_bw,
            None,
            out_norms,
            per_channel_scale=self.k_per_channel_scale,
            norm_correct=self.k_norm_correction,
        )

    def decompress_shared_kv(
        self,
        nope_packed: torch.Tensor,
        nope_norms: torch.Tensor,
        rope_tail: torch.Tensor,
    ) -> torch.Tensor:
        "Decompress an MLA shared-KV slot to bf16."
        self._require_mla()
        indices = unpack_indices(nope_packed, self._k_bw, self._nope_dim)
        norms = self._resolve_norms(nope_norms)
        lead = indices.shape[:-1]
        indices = indices.reshape(-1, indices.shape[-1])
        norms = norms.reshape(-1)
        rows = indices.shape[0]
        if rows == 0:
            nope = indices.new_empty((*lead, self._nope_dim), dtype=torch.float32)
            return torch.cat([nope.to(torch.bfloat16), rope_tail.to(torch.bfloat16)], dim=-1)
        pad = -rows % _DEQUANT_ROWS
        if pad:
            indices = torch.nn.functional.pad(indices, (0, 0, 0, pad))
            norms = torch.nn.functional.pad(norms, (0, pad))
        nope = torch.cat(
            [
                dequantize(
                    indices[i : i + _DEQUANT_ROWS],
                    norms[i : i + _DEQUANT_ROWS],
                    self.k_R_inv,
                    self.k_centroids,
                    head_dim=self._nope_dim,
                    per_channel_scale=self.k_per_channel_scale,
                )
                for i in range(0, rows + pad, _DEQUANT_ROWS)
            ]
        )[:rows].reshape(*lead, self._nope_dim)
        # Concatenate NoPE + RoPE tail. Upcast everything to a common
        # dtype (bf16) so the output is contiguous in memory.
        nope_bf16 = nope.to(torch.bfloat16)
        rope_bf16 = rope_tail.to(torch.bfloat16)
        return torch.cat([nope_bf16, rope_bf16], dim=-1)

    def decompress_shared_kv_raw(
        self,
        nope_packed: torch.Tensor,
        nope_norms: torch.Tensor,
        rope_tail: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        "Return the raw rotated NoPE block and bf16 RoPE tail for an MLA slot."
        self._require_mla()
        indices = unpack_indices(nope_packed, self._k_bw, self._nope_dim)
        nope_rot = dequantize_raw(
            indices,
            self._resolve_norms(nope_norms),
            self.k_centroids,
        )
        return nope_rot, rope_tail.to(torch.bfloat16).contiguous()

    @classmethod
    def shared_kv_slot_bytes(
        cls,
        kv_lora_rank: int,
        qk_rope_head_dim: int,
        k_bit_width: int,
        *,
        norm_dtype: str = "bfloat16",
    ) -> int:
        "Return the stored byte count for an MLA shared-KV slot."
        norm_bytes = 1 if norm_dtype == "uint8" else 2
        return packed_dim(k_bit_width, kv_lora_rank) + norm_bytes + qk_rope_head_dim * 2

    def shared_kv_slot_layout(self) -> SharedKVSlotLayout:
        """Per-slot byte offsets for runtime slicing of the packed cache."""
        self._require_mla()
        k_pd = self.k_packed_dim
        norm_end = k_pd + self.norm_bytes
        rope_end = norm_end + self._rope_bytes
        return SharedKVSlotLayout(
            k_packed_dim=k_pd,
            norm_end=norm_end,
            rope_end=rope_end,
            slot_bytes=rope_end,
        )

    def bytes_per_shared_kv_vector(self) -> int:
        """Total stored bytes for one MLA shared-KV token. See
        :meth:`shared_kv_slot_layout` for the byte-offset breakdown."""
        return self.shared_kv_slot_layout().slot_bytes

    @classmethod
    def for_shared_kv(
        cls,
        kv_lora_rank: int,
        qk_rope_head_dim: int,
        k_bit_width: int,
        device: torch.device | str,
    ) -> TkvCodec:
        "Build or retrieve a shared-KV codec for the specified device."
        # Runtime import — the factory lives in the package __init__ and is
        # only defined after TkvCodec is assembled (circular-import safe).
        from tkv.codec import _shared_kv_codec_factory

        # Canonicalize the device key so "cuda" and "cuda:0" hit the same
        # cache entry on a single-device process.
        d = torch.device(device)
        if d.type == "cuda" and d.index is None:
            d = torch.device("cuda", torch.cuda.current_device())
        return _shared_kv_codec_factory(
            int(kv_lora_rank),
            int(qk_rope_head_dim),
            int(k_bit_width),
            str(d),
        )
