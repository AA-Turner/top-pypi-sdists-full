# SPDX-License-Identifier: Apache-2.0
"Provides a minimal FlashAttention metadata builder for TKV."

from __future__ import annotations

import copy
from dataclasses import fields

import torch
from vllm.config import VllmConfig
from vllm.v1.attention.backend import (
    AttentionMetadataBuilder,
    CommonAttentionMetadata,
)
from vllm.v1.attention.backends.flash_attn import FlashAttentionMetadata
from vllm.v1.kv_cache_interface import AttentionSpec

# v0.32 removed cascade fields; older supported images require them. Resolve
# this once at import, keeping metadata construction off the inspection path.
_LEGACY_CASCADE_METADATA = {
    name: default
    for name, default in {
        "use_cascade": False,
        "common_prefix_len": 0,
        "cu_prefix_query_lens": None,
        "prefix_kv_lens": None,
        "suffix_kv_lens": None,
        "prefix_scheduler_metadata": None,
    }.items()
    if name in {field.name for field in fields(FlashAttentionMetadata)}
}


class FlashAttentionMetadataBuilder(AttentionMetadataBuilder[FlashAttentionMetadata]):
    "Builds FlashAttention metadata for TKV."

    supports_update_block_table: bool = True

    def __init__(
        self,
        kv_cache_spec: AttentionSpec,
        layer_names: list[str],
        vllm_config: VllmConfig,
        device: torch.device,
    ) -> None:
        super().__init__(kv_cache_spec, layer_names, vllm_config, device)
        self.model_config = vllm_config.model_config
        self.parallel_config = vllm_config.parallel_config
        self.cache_config = vllm_config.cache_config
        # Expose scheduler_config so subclasses can pre-size persistent
        # buffers (e.g., TQBufferPool) to the worst-case batch the
        # scheduler can produce. Worst-case is required for CUDAGraph
        # pointer-stability — see TQBufferPool docstring for the IMA
        # mode this avoids.
        self.scheduler_config = vllm_config.scheduler_config

        self.num_heads_q = self.model_config.get_num_attention_heads(self.parallel_config)
        self.num_heads_kv = self.model_config.get_num_kv_heads(self.parallel_config)
        self.kv_cache_dtype = kv_cache_spec.dtype
        self.headdim = self.model_config.get_head_size()
        self.block_size = kv_cache_spec.block_size

    def build(
        self,
        common_prefix_len: int,
        common_attn_metadata: CommonAttentionMetadata,
        fast_build: bool = False,
    ) -> FlashAttentionMetadata:
        # TQ does not use cascade, DCP, or AOT scheduling. We only
        # populate the fields TQ's Impl.forward actually reads.
        return FlashAttentionMetadata(
            num_actual_tokens=common_attn_metadata.num_actual_tokens,
            max_query_len=common_attn_metadata.max_query_len,
            query_start_loc=common_attn_metadata.query_start_loc,
            max_seq_len=common_attn_metadata.max_seq_len,
            seq_lens=common_attn_metadata.seq_lens,
            block_table=common_attn_metadata.block_table_tensor,
            slot_mapping=common_attn_metadata.slot_mapping,
            causal=common_attn_metadata.causal,
            **_LEGACY_CASCADE_METADATA,
        )

    def update_block_table(
        self,
        metadata: FlashAttentionMetadata,
        blk_table: torch.Tensor,
        slot_mapping: torch.Tensor,
    ) -> FlashAttentionMetadata:
        new_metadata = copy.copy(metadata)
        new_metadata.block_table = blk_table
        new_metadata.slot_mapping = slot_mapping
        return new_metadata
