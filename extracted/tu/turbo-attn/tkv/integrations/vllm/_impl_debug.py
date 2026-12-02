# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Diagnostic helpers for attention reference computation and packed KV gathering."

from __future__ import annotations

import torch

from tkv.integrations.vllm._layout_bytes import (
    TKV_NORM_BYTES,
    TKV_NORM_TORCH_DTYPE,
)
from tkv.integrations.vllm._vllm_compat import get_logger

logger = get_logger(__name__)

__all__ = ["TkvDebugMixin"]


class TkvDebugMixin:
    "Diagnostic helpers mixed into :class:`TkvAttentionImpl`."

    def _compute_sdpa_reference_for_prefill(
        self, q_rot, kv_cache, attn_metadata, num_actual_tokens
    ):
        "Compute a reference attention output for a batch using SDPA."

        import torch.nn.functional as F

        device = q_rot.device
        seq_lens = attn_metadata.seq_lens
        block_table = attn_metadata.block_table
        q_start_loc = attn_metadata.query_start_loc
        num_seqs = seq_lens.shape[0]
        NB, BS, total_bytes = kv_cache.shape
        H_q = self.num_heads
        H_kv = self.num_kv_heads
        gqa = H_q // H_kv
        D = self.head_size

        ref = torch.empty(num_actual_tokens, H_q, D, dtype=q_rot.dtype, device=device)

        k_bw = self._k_bw
        v_bw = self._v_bw

        for seq_idx in range(num_seqs):
            q_start = int(q_start_loc[seq_idx])
            q_end = int(q_start_loc[seq_idx + 1])
            num_q = q_end - q_start
            if num_q == 0:
                continue
            S_kv = int(seq_lens[seq_idx].item())
            token_ids = torch.arange(S_kv, device=device, dtype=torch.int64)
            page_indices = block_table[seq_idx, (token_ids // BS).long()]
            slot_idx = page_indices * BS + (token_ids % BS)

            lay = _cache_layout(self, kv_cache, H_kv)

            def flat(off, nbytes, norm=False, slot_idx=slot_idx, lay=lay):
                return _rows(lay, kv_cache, slot_idx, off, nbytes, norm)

            kp = flat(0, H_kv * self._k_pd).reshape(S_kv * H_kv, self._k_pd).contiguous()
            # Norms slice is exactly H_kv*TKV_NORM_BYTES (bf16) —
            # skips trailing padding inside the 16-aligned norm section.
            # Upcast to fp32 for triton_decompress_raw which takes fp32.
            kn = (
                flat(lay["k_norm_off"], H_kv * TKV_NORM_BYTES, True)
                .contiguous()
                .view(TKV_NORM_TORCH_DTYPE)
                .reshape(S_kv * H_kv)
                .contiguous()
                .float()
            )
            vp = (
                flat(lay["v_packed_off"], H_kv * self._v_pd)
                .reshape(S_kv * H_kv, self._v_pd)
                .contiguous()
            )
            vn = (
                flat(lay["v_norm_off"], H_kv * TKV_NORM_BYTES, True)
                .contiguous()
                .view(TKV_NORM_TORCH_DTYPE)
                .reshape(S_kv * H_kv)
                .contiguous()
                .float()
            )

            # Raw (rotated) dequant — matches the space the kernels attend
            # in (the output rotation is applied after attention).
            try:
                from tkv.codec.triton_kernels import triton_decompress_raw

                k_out = torch.empty(S_kv * H_kv, self._d_pad, dtype=q_rot.dtype, device=device)
                v_out = torch.empty_like(k_out)
                triton_decompress_raw(kp, kn, self._ops.k_centroids, k_bw, D, out=k_out)
                triton_decompress_raw(vp, vn, self._ops.v_centroids, v_bw, D, out=v_out)
            except Exception as e:
                logger.error("SDPA ref L%d: dequant fail: %s", self._layer_idx, e)
                return None

            k_seq = k_out.reshape(S_kv, H_kv, self._d_pad)[:, :, :D]
            v_seq = v_out.reshape(S_kv, H_kv, self._d_pad)[:, :, :D]

            if gqa > 1:
                k_seq = k_seq.unsqueeze(2).expand(-1, -1, gqa, -1).reshape(S_kv, H_q, D)
                v_seq = v_seq.unsqueeze(2).expand(-1, -1, gqa, -1).reshape(S_kv, H_q, D)

            q_seq = q_rot[q_start:q_end]  # already scale-baked

            # Bottom-right causal mask + optional sliding window.
            i = torch.arange(num_q, device=device).unsqueeze(1)
            j = torch.arange(S_kv, device=device).unsqueeze(0)
            abs_q_pos = (S_kv - num_q) + i
            mask = j <= abs_q_pos
            if self._sliding_window_scalar:
                sw = int(self._sliding_window_scalar)
                mask = mask & (j > (abs_q_pos - sw))
            attn_mask = torch.zeros(num_q, S_kv, device=device, dtype=q_seq.dtype)
            attn_mask.masked_fill_(~mask, float("-inf"))

            out = F.scaled_dot_product_attention(
                q_seq.transpose(0, 1).unsqueeze(0),
                k_seq.transpose(0, 1).unsqueeze(0),
                v_seq.transpose(0, 1).unsqueeze(0),
                attn_mask=attn_mask,
                is_causal=False,
                scale=1.0,  # scale baked into q_rot
            )
            ref[q_start:q_end] = out.squeeze(0).transpose(0, 1)
        return ref

    def _gather_packed_kv(
        self,
        *,
        kv_cache: torch.Tensor,
        block_table: torch.Tensor,
        seq_idx: int,
        range_start: int,
        range_size: int,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        "Gather packed K/V bytes and per-vector norms for a sequence token range."
        if range_size <= 0:
            H = int(self.num_kv_heads)
            dev = kv_cache.device
            empty_n = torch.empty(0, H, dtype=TKV_NORM_TORCH_DTYPE, device=dev)
            empty_kp = torch.empty(0, H, self._k_pd, dtype=torch.uint8, device=dev)
            empty_vp = torch.empty(0, H, self._v_pd, dtype=torch.uint8, device=dev)
            return (empty_kp, empty_n, empty_vp, empty_n)
        if range_start < 0:
            raise ValueError(f"range_start must be >= 0, got {range_start}")

        NB, BS, total_bytes = kv_cache.shape
        H = int(self.num_kv_heads)
        lay = _cache_layout(self, kv_cache, H)
        if total_bytes != lay["total_bytes"]:
            raise ValueError(f"kv_cache total_bytes={total_bytes} != expected {lay['total_bytes']}")
        dev = kv_cache.device
        token_ids = torch.arange(
            range_start,
            range_start + range_size,
            device=dev,
            dtype=torch.int64,
        )
        page_ids = (token_ids // BS).long()
        page_offs = (token_ids % BS).long()
        block_ids = block_table[seq_idx, page_ids]
        slot_idx = block_ids.to(torch.int64) * BS + page_offs

        def flat(off, nbytes, norm=False):
            return _rows(lay, kv_cache, slot_idx, off, nbytes, norm)

        # Slice packed K.
        kp_bytes = flat(0, H * self._k_pd)  # (R, H*k_pd)
        packed_k = kp_bytes.reshape(range_size, H, self._k_pd).contiguous()

        # Slice K norms.
        kn_bytes = flat(lay["k_norm_off"], H * TKV_NORM_BYTES, True)
        norms_k = (
            kn_bytes.contiguous().view(TKV_NORM_TORCH_DTYPE).reshape(range_size, H).contiguous()
        )

        # Slice packed V.
        vp_bytes = flat(lay["v_packed_off"], H * self._v_pd)
        packed_v = vp_bytes.reshape(range_size, H, self._v_pd).contiguous()

        # Slice V norms.
        vn_bytes = flat(lay["v_norm_off"], H * TKV_NORM_BYTES, True)
        norms_v = (
            vn_bytes.contiguous().view(TKV_NORM_TORCH_DTYPE).reshape(range_size, H).contiguous()
        )

        return packed_k, norms_k, packed_v, norms_v


def _cache_layout(impl, kv_cache, num_kv_heads):
    """The slot layout the cache holds (row, or page-tail for its page size)."""
    from tkv.kernels.cuda_compress_store import layout_of_cache

    return layout_of_cache(kv_cache, num_kv_heads, impl._k_pd, impl._v_pd)


def _rows(lay, kv_cache, slot_idx, off, nbytes, norm):
    """One section's bytes of the slots ``slot_idx``, row or page-tail slots."""
    from tkv.kernels.cuda_compress_store import slot_section

    bs = kv_cache.shape[1]
    return slot_section(kv_cache, off, nbytes, lay["norm_stride"], norm)[
        slot_idx // bs, slot_idx % bs
    ]
