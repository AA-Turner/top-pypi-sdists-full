# SPDX-License-Identifier: Apache-2.0
"Stability levels for ``TKV_*`` configuration flags."

from __future__ import annotations

STABILITY: dict[str, str] = {
    # The values that keep decode or verify on the SIMT body warn at use and
    # are refused from the next minor release (#1904).
    "TKV_DECODE_MMA": "removal-pending",
    "TKV_DECODE_HPW": "removal-pending",
    "TKV_DECODE_HEADPACK": "removal-pending",
    "TKV_VERIFY_MMA": "removal-pending",
    # '0' runs a call the tensor-core body refuses on the SIMT body instead.
    "TKV_MMA_LAYOUT_STRICT": "deprecated",
    "TKV_VERIFY_TILE_STRICT": "deprecated",
    # Ablation seams, A/B arms and rollback valves.
    "TKV_DISABLE_PRESCALE": "experimental",
    "TKV_DISABLE_HYBRID_REVIEW": "experimental",
    "TKV_FORCED_ALLOCATION": "experimental",
    "TKV_K_NC": "experimental",
    "TKV_ROTATION_ACCUM": "experimental",
    "TKV_ROTATE_Q_ROWS_KERNEL": "experimental",
    "TKV_VEC_DEQUANT": "experimental",
    "TKV_DECODE_SMEM_HALF": "experimental",
    "TKV_DECODE_PREFETCH": "experimental",
    "TKV_DECODE_MMA_DIRECT": "experimental",
    "TKV_DECODE_REDUCE_NCHUNK": "experimental",
    "TKV_PGMETA_HOIST": "experimental",
    "TKV_DECODE_LENGTH_HEURISTIC": "experimental",
    "TKV_PREFILL_INT8_PDOWN": "experimental",
    "TKV_PREFILL_INT8_JBOUND": "experimental",
    "TKV_PREFILL_INT8_FRESH_S8": "experimental",
    "TKV_PREFILL_INT8_RELBIAS_MMA": "experimental",
    "TKV_PREFILL_INT8_WINDOW_BUILD": "experimental",
    "TKV_PREFILL_INT8_SPLIT_FIDELITY": "experimental",
    "TKV_PREFILL_SPLITD_PIPEV": "experimental",
    "TKV_PREFILL_SPLITD_PACKED_K": "experimental",
    "TKV_PREFILL_SPLITD_WARPSPEC": "experimental",
    "TKV_CUTE_AOT": "experimental",
    "TKV_PREFILL_ELEMENT_SIZE": "experimental",
    "TKV_MTP_MIN_BLOCKS_PER_SM": "experimental",
    "TKV_MTP_TARGET_BLOCKS": "experimental",
    "TKV_MTP_ROW_TILE": "experimental",
    "TKV_VERIFY_ROW_PACK": "experimental",
    "TKV_VERIFY_STAGE_WARPS": "experimental",
    "TKV_MTP_WINDOW_SPLIT_KEYS": "experimental",
    "TKV_MTP_SMEM_HALF": "experimental",
    "TKV_MTP_REDUCE_NWARPS": "experimental",
    "TKV_MTP_REDUCE_WAVE_THRESHOLD": "experimental",
    "TKV_MLA_DECODE_SPLITS": "experimental",
    "TKV_LATENT_MMA_DEV": "experimental",
    # Opt-in features not yet validated end to end.
    "TKV_MLA_ENABLE": "experimental",
    "TKV_MLA_PREFILL_IMPL": "experimental",
    "TKV_COLD_ENABLE": "experimental",
    # Diagnostics and logging only.
    "TKV_JIT_LINEINFO": "experimental",
    "TKV_LOG_RESOLVED_SPLITS": "experimental",
    "TKV_LOG_HOIST": "experimental",
    "TKV_DISPATCH_TIMING": "experimental",
    "TKV_PREFILL_ROUTE_RECEIPT": "experimental",
}
