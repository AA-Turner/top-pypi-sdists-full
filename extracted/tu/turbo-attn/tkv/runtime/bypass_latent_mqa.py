# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Attention over packed model-native latent slots."

from __future__ import annotations

import torch

from tkv.runtime.bypass_slot import FP8_E4M3_E8M0, BypassKVSlot, bypass_latent_slot


class BypassLatentMqaAttend:
    "Stores packed latent slots and decodes attention over them."

    def __init__(
        self,
        *,
        num_heads: int,
        head_dim: int,
        scale: float,
        sliding_window: int = 0,
        slot: BypassKVSlot | None = None,
    ) -> None:
        self.slot = slot if slot is not None else bypass_latent_slot()
        if self.slot.element_format != FP8_E4M3_E8M0:
            raise NotImplementedError(
                "tkv-bypass latent-MQA attend serves the FP8 E4M3 / E8M0 shared "
                f"latent; the engine declared element_format="
                f"{self.slot.element_format!r} v_aliases_k={self.slot.v_aliases_k}."
            )
        self.num_heads = int(num_heads)
        self.head_dim = int(head_dim)
        self.scale = float(scale)
        self.sliding_window = int(sliding_window or 0)
        self.slot_bytes = self.slot.slot_bytes(1, self.head_dim)

    def check_rope_dim(self, qk_rope_head_dim: int) -> None:
        "Validate that the declared rope tail matches the layer."
        if int(qk_rope_head_dim) != self.slot.rope_dim:
            raise RuntimeError(
                f"tkv-bypass: the declared latent slot keeps {self.slot.rope_dim} "
                f"bf16 tail channels but the layer's qk_rope_head_dim is "
                f"{int(qk_rope_head_dim)}."
            )

    def scatter_slots(
        self,
        kv_cache: torch.Tensor,
        packed: torch.Tensor,
        slot_mapping: torch.Tensor,
        *,
        num_tokens: int,
    ) -> None:
        """Place ``packed`` ``(N, slot_bytes)`` native slots into the slab."""
        self.refuse_unpacked(packed)
        n = int(num_tokens)
        if n <= 0:
            return
        page_size = int(kv_cache.shape[1])
        sm = slot_mapping.flatten()[:n]
        kv_cache.index_put_(((sm // page_size).long(), (sm % page_size).long()), packed[:n])

    def refuse_unpacked(self, kv: torch.Tensor) -> None:
        "Reject tensors that are not packed bytes for this slot."
        if kv.dtype is torch.uint8 and int(kv.shape[-1]) == self.slot_bytes:
            return
        raise RuntimeError(
            f"tkv-bypass: a {FP8_E4M3_E8M0} latent slot stores the "
            f"{self.slot_bytes}-byte slot the model's own quantizer produced, and "
            f"the layer handed over a {kv.dtype} tensor of width "
            f"{int(kv.shape[-1])}.\n"
            "Bypass stores what the model produced; turbo-attn will not quantize "
            "on the model's behalf, because a quantizer it chose would be a codec "
            "and would not land on the grid the model was trained to read.\n"
            "Either:\n"
            "    - have the layer write its packed latent "
            "(tkv.kernels.cuda_trained_quant_fused.fused_pooled_compress_store), or\n"
            "    - set --kv-cache-dtype tkv   (the tkv MLA codec)."
        )

    def decode(
        self,
        q: torch.Tensor,
        kv_cache: torch.Tensor,
        *,
        block_table: torch.Tensor,
        seq_lens: torch.Tensor,
        max_seq_len: int | None = None,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Split-K paged latent-MQA decode over the packed native slab."""
        from tkv.config import should_use_triton_engine

        if should_use_triton_engine(q.device):
            from tkv.kernels.triton_mla_attn import triton_latent_mqa_decode

            return triton_latent_mqa_decode(
                q,
                kv_cache,
                block_table,
                seq_lens,
                scale=self.scale,
                page_size=int(kv_cache.shape[1]),
                rope_head_dim=self.slot.rope_dim,
                group=self.slot.group,
                out=out,
                sliding_window=self.sliding_window,
            )

        from tkv.kernels.turbo_attn_decode_latent_mqa import tq_latent_mqa_batch_decode

        return tq_latent_mqa_batch_decode(
            q,
            kv_cache,
            block_table,
            seq_lens,
            scale=self.scale,
            page_size=int(kv_cache.shape[1]),
            rope_head_dim=self.slot.rope_dim,
            group=self.slot.group,
            out=out,
            sliding_window=self.sliding_window,
            max_seq_len=max_seq_len,
        )

    def refuse_split_tail(self, k_pe: torch.Tensor | None) -> None:
        "Reject a rope tail supplied separately from the slot."
        if k_pe is None or k_pe.numel() == 0:
            return
        raise RuntimeError(
            f"tkv-bypass: the {FP8_E4M3_E8M0} latent slot carries its own "
            f"{self.slot.rope_dim}-channel bf16 tail, and the layer handed over a "
            f"separate k_pe of {int(k_pe.numel())} elements. Pack the tail into "
            "the slot the model's own quantizer writes, or set --kv-cache-dtype "
            "tkv (the tkv MLA codec)."
        )

    def refuse_prefill(self) -> None:
        "Reject prefill over the packed latent slot."
        raise NotImplementedError(
            f"tkv-bypass: prefill on a {FP8_E4M3_E8M0} latent slot.\n"
            "\n"
            "The prefill mainloop reads bf16 K and V planes and the shared latent "
            "is neither, so the only kernel that reads this slot is the latent-MQA "
            "decode. Materialising a bf16 copy to feed the mainloop is the "
            "decompress path this arm exists to avoid, and the fresh-token half of "
            "an MLA prefill never touches the cache at all — it is the layer's own "
            "pre-quantization values, which the layer owns.\n"
            "\n"
            "Set --kv-cache-dtype tkv (the tkv MLA codec) to prefill through a "
            "codec that has one."
        )


__all__ = ["BypassLatentMqaAttend"]
