# SPDX-License-Identifier: Apache-2.0
"Engine-agnostic runtime layer for TKV attention."

# autotune module exposes private module-level helpers by design — its
# callers (backend shims) import them directly rather than through this
# public surface. Imported here so the package is eagerly validated and
# its constants participate in module-level state sharing.
from tkv.runtime import autotune  # noqa: F401
from tkv.runtime._attend_protocol import AttendKernel, TQRunState
from tkv.runtime.attention import TKVCore
from tkv.runtime.bypass_slot import (
    BF16,
    ELEMENT_FORMATS,
    FP8_E4M3_E8M0,
    FP16,
    BypassKVSlot,
    SlotRegion,
    adopt_bypass_slot,
    bypass_kv_slot,
    bypass_latent_slot,
    declare_bypass_slot,
)
from tkv.runtime.cg_state import TkvCGState, publish_tq_buffers_on_metadata
from tkv.runtime.compress_store import CompressStoreState
from tkv.runtime.decompress import DecompressState, SharedDecompressBuffers
from tkv.runtime.layout import (
    NORM_BYTES,
    NORM_TORCH_DTYPE,
    per_token_bytes,
    slot_bytes,
)
from tkv.runtime.metadata import (
    ConcreteMetadataView,
    MetadataView,
    TkvAttnExtras,
    TkvCGExtras,
    TkvMetadataView,
)
from tkv.runtime.page_metadata import TQBufferPool, compute_bypass_safe
from tkv.runtime.pool_layout import (
    TileSpec,
    tq_buffer_pool_bytes,
    tq_buffer_pool_tiles,
    tq_prefill_scratch_bytes,
    tq_prefill_tiles,
)
from tkv.runtime.rotation import RotationState
from tkv.runtime.sparse_index import (
    SparseIndexBuffers,
    SparseIndexCsr,
    SparseIndexPlan,
    index_group_size,
    plan_sparse_index,
    score_select,
    score_workspace_numel,
)
from tkv.runtime.sparse_selection import UnionValve, sparse_topk_ids, tile_union_ratio

__all__ = [
    "NORM_BYTES",
    "NORM_TORCH_DTYPE",
    "slot_bytes",
    "per_token_bytes",
    "MetadataView",
    "TkvAttnExtras",
    "TkvCGExtras",
    "TkvMetadataView",
    "ConcreteMetadataView",
    "AttendKernel",
    "CompressStoreState",
    "DecompressState",
    "SharedDecompressBuffers",
    "RotationState",
    "TQBufferPool",
    "TileSpec",
    "tq_buffer_pool_bytes",
    "tq_buffer_pool_tiles",
    "tq_prefill_scratch_bytes",
    "tq_prefill_tiles",
    "TkvCGState",
    "TKVCore",
    "TQRunState",
    "compute_bypass_safe",
    "BF16",
    "FP8_E4M3_E8M0",
    "FP16",
    "ELEMENT_FORMATS",
    "BypassKVSlot",
    "SlotRegion",
    "declare_bypass_slot",
    "adopt_bypass_slot",
    "bypass_kv_slot",
    "bypass_latent_slot",
    "publish_tq_buffers_on_metadata",
    "sparse_topk_ids",
    "tile_union_ratio",
    "UnionValve",
    "SparseIndexBuffers",
    "SparseIndexCsr",
    "SparseIndexPlan",
    "index_group_size",
    "plan_sparse_index",
    "score_select",
    "score_workspace_numel",
    "autotune",
]
