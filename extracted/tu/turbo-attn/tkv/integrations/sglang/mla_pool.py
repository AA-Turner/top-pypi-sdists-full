# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang MLA KV-cache pool using TurboQuant or bypass storage."

from __future__ import annotations

import logging
from contextlib import nullcontext
from typing import Any

import torch
from sglang.srt.mem_cache.memory_pool import (
    GPU_MEMORY_TYPE_KV_CACHE,
    MLATokenToKVPool,
)

try:
    from sglang.srt.mem_cache.memory_pool import unwrap_write_loc as _unwrap_write_loc
except ImportError:  # pragma: no cover - older sglang, bare-tensor loc
    _unwrap_write_loc = None

from tkv import TkvCodec
from tkv.config import resolve_mla_prefill_impl
from tkv.runtime.mla import compress_into_slot, gather_dequant, mla_slot_bytes

logger = logging.getLogger(__name__)

# Slot the allocator keeps reserved and no sequence ever attends to.
# CUDAGraph-padded rows write here instead of being filtered out on the
# host, which is what makes the compress write capture-legal.
_PAD_SLOT = 0


def _refuse_native_latent_slot() -> None:
    "Reject non-bf16 native latent slots in the SGLang MLA pool."
    from tkv.runtime.bypass_slot import BF16, bypass_latent_slot

    slot = bypass_latent_slot()
    if slot.element_format == BF16:
        return
    raise NotImplementedError(
        f"TkvMLAPool(tkv-bypass): the engine declared a {slot.element_format!r} "
        "latent slot. SGLang's MLA bypass pool allocates the model's own bf16 "
        "latent; the packed native slot is wired on the vLLM seam only."
    )


class TkvMLAPool(MLATokenToKVPool):
    """MLA shared-KV pool backed by the TurboQuant codec (or a bf16 bypass)."""

    def __init__(
        self,
        size: int,
        page_size: int,
        dtype: torch.dtype,
        kv_lora_rank: int,
        qk_rope_head_dim: int,
        layer_num: int,
        device: str,
        enable_memory_saver: bool,
        start_layer: int | None = None,
        end_layer: int | None = None,
        kv_layer_ids: list[int] | None = None,
        tkv_bypass: bool = False,
        k_bits: int | None = None,
        **_unused: Any,
    ) -> None:
        self.tkv_bypass = bool(tkv_bypass)
        _start = 0 if start_layer is None else int(start_layer)
        _end = (_start + int(layer_num)) if end_layer is None else int(end_layer)
        if kv_layer_ids is None:
            self._kv_layer_ids = list(range(_start, _end))
        else:
            self._kv_layer_ids = sorted(i for i in kv_layer_ids if _start <= i < _end)
        self._local_of: dict[int, int] = {lid: i for i, lid in enumerate(self._kv_layer_ids)}
        if self.tkv_bypass:
            self._k_bits = 0
        elif k_bits is not None:
            self._k_bits = int(k_bits)
        else:
            from tkv.runtime.calibration import resolve_declared_tkv_bits

            self._k_bits = int(resolve_declared_tkv_bits()[0])
        # Per-layer codecs, built in _create_buffers once the parent has
        # published kv_lora_rank / qk_rope_head_dim / device.
        self._codecs: list[TkvCodec] = []
        self._slot_bytes: int = 0
        super().__init__(
            size=size,
            page_size=page_size,
            dtype=dtype,
            kv_lora_rank=kv_lora_rank,
            qk_rope_head_dim=qk_rope_head_dim,
            layer_num=len(self._kv_layer_ids),
            device=device,
            enable_memory_saver=enable_memory_saver,
            start_layer=start_layer,
            end_layer=end_layer,
        )

    # ── Buffer allocation ─────────────────────────────────────────────

    def _create_buffers(self) -> None:
        if self.page_size != 1:
            raise NotImplementedError(
                f"TkvMLAPool requires page_size=1 (got {self.page_size}). The "
                f"packed uint8 slab is read as a (num_blocks, block_size, "
                f"slot_bytes) paged cache and the bf16 slab as a (max_slots, "
                f"head_num, head_dim) buffer; both identities need exactly one "
                f"token per page. Drop --page-size / TKV_PAGE_SIZE for MLA models."
            )
        num_slots = self.size + self.page_size
        if self.tkv_bypass:
            _refuse_native_latent_slot()
            width, store = self.kv_cache_dim, self.store_dtype
        else:
            self._codecs = [
                TkvCodec.for_shared_kv(
                    self.kv_lora_rank,
                    self.qk_rope_head_dim,
                    self._k_bits,
                    self.device,
                )
                for _ in range(self.layer_num)
            ]
            self._slot_bytes = mla_slot_bytes(
                kv_lora_rank=self.kv_lora_rank,
                qk_rope_head_dim=self.qk_rope_head_dim,
                k_bit_width=self._k_bits,
            )
            width, store = self._slot_bytes, torch.uint8
        with self.memory_saver_adapter.region(GPU_MEMORY_TYPE_KV_CACHE):
            with (
                torch.cuda.use_mem_pool(self.custom_mem_pool)
                if self.enable_custom_mem_pool
                else nullcontext()
            ):
                self.kv_buffer = [
                    torch.zeros(
                        (num_slots, 1, width),
                        dtype=store,
                        device=self.device,
                    )
                    for _ in range(self.layer_num)
                ]
        logger.info(
            "TKV/SGLang MLA pool: %s, %d KV layer(s) x (%d slots, %d %s/slot) "
            "= %.2f GiB (kv_lora_rank=%d qk_rope_head_dim=%d)",
            "tkv-bypass" if self.tkv_bypass else f"codec K{self._k_bits}",
            self.layer_num,
            num_slots,
            width,
            "elems" if self.tkv_bypass else "bytes",
            self.get_kv_size_bytes() / (1024**3),
            self.kv_lora_rank,
            self.qk_rope_head_dim,
        )

    def get_kv_size_bytes(self) -> int:
        return sum(int(b.nbytes) for b in self.kv_buffer)

    # ── Codec access ──────────────────────────────────────────────────

    def codec_of(self, layer_id: int) -> TkvCodec:
        """Shared-KV codec for absolute ``layer_id``."""
        return self._codecs[self._local_of[layer_id]]

    def slab_of(self, layer_id: int) -> torch.Tensor:
        "Return the raw slab for an absolute layer ID."
        return self.kv_buffer[self._local_of[layer_id]]

    # ── Write hooks ───────────────────────────────────────────────────

    def set_kv_buffer(
        self,
        layer: Any,
        loc_info: Any,
        cache_k: torch.Tensor,
        cache_v: torch.Tensor | None = None,
        k_scale: float | None = None,
        v_scale: float | None = None,
    ) -> None:
        "Store shared-KV vectors in the cache."
        loc = _resolve_loc(loc_info)
        flat = cache_k.reshape(-1, self.kv_cache_dim)
        self._write(
            layer.layer_id,
            loc,
            flat[:, : self.kv_lora_rank],
            flat[:, self.kv_lora_rank :],
        )

    def set_mla_kv_buffer(
        self,
        layer: Any,
        loc: torch.Tensor,
        cache_k_nope: torch.Tensor,
        cache_k_rope: torch.Tensor,
    ) -> None:
        """Store the NoPE / RoPE halves separately (the MHA prefill write)."""
        self._write(
            layer.layer_id,
            _resolve_loc(loc),
            cache_k_nope.reshape(-1, self.kv_lora_rank),
            cache_k_rope.reshape(-1, self.qk_rope_head_dim),
        )

    def _write(
        self,
        layer_id: int,
        loc: torch.Tensor,
        kv_c: torch.Tensor,
        k_pe: torch.Tensor,
    ) -> None:
        local = self._local_of[layer_id]
        buf = self.kv_buffer[local]
        if self.tkv_bypass:
            row = torch.cat([kv_c, k_pe], dim=-1).to(self.store_dtype)
            buf.view(-1, self.kv_cache_dim)[loc] = row
            return
        compress_into_slot(
            codec=self._codecs[local],
            kv_c_normed=kv_c,
            k_pe=k_pe,
            kv_cache=buf,
            slot_mapping=loc,
            pad_slot=_PAD_SLOT,
        )

    def move_kv_cache(self, tgt_loc: torch.Tensor, src_loc: torch.Tensor) -> None:
        "Duplicate slots across all layers."
        for buf in self.kv_buffer:
            flat = buf.view(buf.shape[0], -1)
            flat[tgt_loc] = flat[src_loc]

    # ── Read hooks ────────────────────────────────────────────────────

    def get_key_buffer(self, layer_id: int) -> torch.Tensor:
        "Return the raw key-cache slab for a layer."
        return self.kv_buffer[self._local_of[layer_id]]

    def get_value_buffer(self, layer_id: int) -> torch.Tensor:
        buf = self.kv_buffer[self._local_of[layer_id]]
        if self.tkv_bypass:
            return buf[..., : self.kv_lora_rank]
        return buf

    def get_kv_buffer(self, layer_id: int):
        return self.get_key_buffer(layer_id), self.get_value_buffer(layer_id)

    def get_mla_kv_buffer(
        self,
        layer: Any,
        kv_indices: torch.Tensor,
        dst_dtype: torch.dtype | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        "Return dense shared-KV components for the requested slots."
        rows = self.dequantize_slots(layer.layer_id, kv_indices)
        if dst_dtype is not None:
            rows = rows.to(dst_dtype)
        rows = rows.unsqueeze(1)
        return rows[..., : self.kv_lora_rank], rows[..., self.kv_lora_rank :]

    def dequantize_slots(
        self,
        layer_id: int,
        slots: torch.Tensor,
        out: torch.Tensor | None = None,
    ) -> torch.Tensor:
        "Dequantize selected slots for a layer."
        local = self._local_of[layer_id]
        buf = self.kv_buffer[local]
        n = int(slots.shape[0])
        if self.tkv_bypass:
            rows = buf.view(-1, self.kv_cache_dim)[slots.to(torch.int64)]
            if out is None:
                return rows
            out[:n].copy_(rows)
            return out[:n]
        if out is None:
            out = torch.empty((n, self.kv_cache_dim), dtype=torch.bfloat16, device=buf.device)
        gather_dequant(
            codec=self._codecs[local],
            kv_cache=buf,
            dst=out,
            # page_size is 1, so a token slot IS its own block id and every
            # gathered row sits at within-block offset 0.
            block_table=slots.reshape(n, 1),
            cu_seq_lens=torch.arange(n + 1, dtype=torch.int32, device=buf.device),
            token_to_seq=torch.arange(n, dtype=torch.int32, device=buf.device),
            num_tokens=n,
            use_kernel=resolve_mla_prefill_impl() != "reference",
        )
        return out[:n]


def _resolve_loc(loc_info: Any) -> torch.Tensor:
    """Unwrap SGLang's ``KVWriteLoc`` into the full-pool write target."""
    if isinstance(loc_info, torch.Tensor):
        return loc_info
    if _unwrap_write_loc is not None:
        return _unwrap_write_loc(loc_info)[0]
    return getattr(loc_info, "loc", loc_info)
