# SPDX-License-Identifier: Apache-2.0
"Helpers for describing served vLLM layers to warm tuning."

from __future__ import annotations


def warm_layer_spec(core, kv_cache):
    "Build a warm-layer specification after binding the cache layout."
    from tkv.runtime.autotune import WarmLayerSpec

    core._bind_cache_layout(kv_cache)
    return WarmLayerSpec(
        k_bw=int(core._k_bw),
        v_bw=int(core._v_bw),
        ops=core._ops,
        layout_offsets=core.layout_offsets,
        kv_cache=kv_cache,
        head_size=int(core._head_size),
        num_kv_heads=int(core._num_kv_heads),
        num_heads=int(core._num_heads),
        o_proj_folded=bool(core._o_proj_folded),
        ring=getattr(core, "_ring", None),
    )
