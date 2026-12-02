# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"MLA attention cache specifications for TurboQuant."

from __future__ import annotations

from dataclasses import dataclass, field

from vllm.v1.kv_cache_interface import MLAAttentionSpec

from tkv.config import tkv_flags
from tkv.integrations.vllm.bit_allocation import _get_tq_k_bit_width, _get_tq_v_bit_width
from tkv.integrations.vllm.specs import PackedPageSpecMixin
from tkv.runtime.mla import mla_slot_bytes, split_head_size


@dataclass(frozen=True, kw_only=True)
class TkvMLAAttentionSpec(PackedPageSpecMixin, MLAAttentionSpec):
    "MLA attention spec with TurboQuant-aware page sizing."

    kv_lora_rank: int = 0
    qk_rope_head_dim: int = 0
    tq_k_bit_width: int = field(default_factory=_get_tq_k_bit_width)
    # unused in shared-KV; kept for parity
    tq_v_bit_width: int = field(default_factory=_get_tq_v_bit_width)

    # Allow subclassing without re-declaring cache_dtype_str.

    @classmethod
    def get_manager_class(cls):
        # Protocol method consulted by vllm.v1.core.single_type_kv_cache_manager
        # in lieu of plugin-time spec_manager_map mutation. MLA specs route
        # through FullAttentionManager (same as stock MLAAttentionSpec).
        from vllm.v1.core.single_type_kv_cache_manager import FullAttentionManager

        return FullAttentionManager

    def resolved_geometry(self) -> tuple[int, int]:
        "Return the MLA latent and RoPE dimensions for this spec."
        if self.kv_lora_rank > 0 and self.qk_rope_head_dim > 0:
            return self.kv_lora_rank, self.qk_rope_head_dim
        return split_head_size(self.head_size, tkv_flags().mla_rope_head_dim)

    @property
    def slot_size_bytes(self) -> int:
        "Return the compressed byte size of one shared-KV slot."
        kv_lora_rank, qk_rope_head_dim = self.resolved_geometry()
        return mla_slot_bytes(
            kv_lora_rank=kv_lora_rank,
            qk_rope_head_dim=qk_rope_head_dim,
            k_bit_width=self.tq_k_bit_width,
        )

    @classmethod
    def merge(cls, specs):
        """Merge TQ-MLA specs. All layers in a group must share
        ``cache_dtype_str`` (inherited contract) AND the same TQ bit width
        and MLA geometry.
        """
        assert all(isinstance(s, TkvMLAAttentionSpec) for s in specs), (
            "All attention layers in the same KV cache group must be "
            "TkvMLAAttentionSpec (got mixed types)."
        )
        # Parent contract: cache_dtype_str is uniform.
        cache_dtype_str_set = {s.cache_dtype_str for s in specs}
        assert len(cache_dtype_str_set) == 1, (
            "All MLA attention layers in the same KV cache group must use the same cache_dtype_str."
        )
        # TQ contract: bit widths and geometry must match across group.
        # If per-layer bit allocation ever targets MLA, this is where to
        # raise AssertionError to let vLLM fall through to
        # UniformTypeKVCacheSpecs (the same escape hatch the GQA path
        # uses for heterogeneous bit configs).
        k_bits = {s.tq_k_bit_width for s in specs}
        v_bits = {s.tq_v_bit_width for s in specs}
        if len(k_bits) > 1 or len(v_bits) > 1:
            raise AssertionError(
                f"TkvMLAAttentionSpec: per-layer MLA bit allocation not yet "
                f"supported; got k_bits={sorted(k_bits)} "
                f"v_bits={sorted(v_bits)}. Unify via UniformTypeKVCacheSpecs."
            )
        lora_ranks = {s.kv_lora_rank for s in specs}
        rope_dims = {s.qk_rope_head_dim for s in specs}
        assert len(lora_ranks) == 1 and len(rope_dims) == 1, (
            f"TkvMLAAttentionSpec: heterogeneous MLA geometry across layers "
            f"not supported (lora={sorted(lora_ranks)}, "
            f"rope={sorted(rope_dims)})."
        )
        return cls(
            block_size=specs[0].block_size,
            num_kv_heads=specs[0].num_kv_heads,
            head_size=specs[0].head_size,
            dtype=specs[0].dtype,
            page_size_padded=specs[0].page_size_padded,
            cache_dtype_str=cache_dtype_str_set.pop(),
            kv_lora_rank=specs[0].kv_lora_rank,
            qk_rope_head_dim=specs[0].qk_rope_head_dim,
            tq_k_bit_width=specs[0].tq_k_bit_width,
            tq_v_bit_width=specs[0].tq_v_bit_width,
        )


@dataclass(frozen=True, kw_only=True)
class BypassMLAAttentionSpec(PackedPageSpecMixin, MLAAttentionSpec):
    "MLA attention spec using the engine-declared native slot size."

    @classmethod
    def get_manager_class(cls):
        # Protocol method consulted by vllm.v1.core.single_type_kv_cache_manager
        # in lieu of plugin-time spec_manager_map mutation. MLA specs route
        # through FullAttentionManager (same as stock MLAAttentionSpec).
        from vllm.v1.core.single_type_kv_cache_manager import FullAttentionManager

        return FullAttentionManager

    @property
    def slot_size_bytes(self) -> int:
        from tkv.runtime.bypass_slot import bypass_latent_slot

        return bypass_latent_slot().slot_bytes(1, self.head_size)

    @classmethod
    def merge(cls, specs):
        "Merge bypass MLA specs with uniform cache dtype and latent width."
        assert all(isinstance(s, BypassMLAAttentionSpec) for s in specs), (
            "All attention layers in the same KV cache group must be "
            "BypassMLAAttentionSpec (got mixed types)."
        )
        cache_dtype_str_set = {s.cache_dtype_str for s in specs}
        assert len(cache_dtype_str_set) == 1, (
            "All MLA attention layers in the same KV cache group must use the same cache_dtype_str."
        )
        head_sizes = {s.head_size for s in specs}
        assert len(head_sizes) == 1, (
            f"BypassMLAAttentionSpec: heterogeneous latent width across layers "
            f"not supported (head_size={sorted(head_sizes)})."
        )
        return cls(
            block_size=specs[0].block_size,
            num_kv_heads=specs[0].num_kv_heads,
            head_size=specs[0].head_size,
            dtype=specs[0].dtype,
            page_size_padded=specs[0].page_size_padded,
            cache_dtype_str=cache_dtype_str_set.pop(),
        )
