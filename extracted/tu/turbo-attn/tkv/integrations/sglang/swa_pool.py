# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"KV pools for a hybrid sliding-window model."

from __future__ import annotations

import logging
from typing import Any

import torch
from sglang.srt.mem_cache.memory_pool import unwrap_write_loc
from sglang.srt.mem_cache.swa_memory_pool import SWAKVPool

from tkv.integrations.sglang._swa import Geometry
from tkv.integrations.sglang.pool import TkvPool

logger = logging.getLogger(__name__)

# A SWAKVPool without its constructor: that builds two stock MHA pools, and the
# delegating methods below are the reason to inherit it. They key a layer by
# ``layers_mapping[layer_id] = (index in the sub-pool, is_swa)``; a TkvPool
# looks a slab up by absolute layer id, so the index is the layer id itself.


class TkvSWAPool(SWAKVPool):
    """Full-attention slabs and window-sized slabs, as SGLang's ``SWAKVPool``."""

    def __init__(self, *, full_pool: TkvPool, swa_pool: TkvPool) -> None:
        if swa_pool.sliding_window is None:
            raise ValueError("the SWA sub-pool of a TkvSWAPool must carry its window")
        if full_pool.sliding_window is not None:
            raise ValueError("the full sub-pool of a TkvSWAPool must be full attention")
        if (full_pool.page_size, full_pool.device) != (swa_pool.page_size, swa_pool.device):
            raise ValueError("the sub-pools of a TkvSWAPool must share a page size and device")
        self.full_kv_pool = full_pool
        self.swa_kv_pool = swa_pool
        self.size = full_pool.size
        self.size_swa = swa_pool.size
        self.dtype = full_pool.dtype
        self.page_size = full_pool.page_size
        self.device = full_pool.device
        self.head_num = full_pool.head_num
        self.head_dim = full_pool.head_dim
        self.q_head_num = full_pool.q_head_num
        self.full_layer_nums = full_pool.layer_num
        self.swa_layer_nums = swa_pool.layer_num
        self.layer_num = self.full_layer_nums + self.swa_layer_nums
        self.start_layer = 0
        self.layer_transfer_counter = None
        self.enable_custom_mem_pool, self.custom_mem_pool = False, None
        self.layers_mapping: dict[int, tuple[int, bool]] = {
            **{lid: (lid, False) for lid in full_pool._kv_layer_ids},
            **{lid: (lid, True) for lid in swa_pool._kv_layer_ids},
        }
        self.full_to_swa_index_mapping: torch.Tensor | None = None
        self.mem_usage = self.get_kv_size_bytes() / (1 << 30)
        self._tkv_bypass = full_pool._tkv_bypass

    # ── what the backend reads ───────────────────────────────────────

    @property
    def sliding_window(self) -> int:
        return int(self.swa_kv_pool.sliding_window)

    def pool_for(self, layer_id: int) -> TkvPool:
        """The sub-pool holding ``layer_id``'s slab."""
        _, is_swa = self.layers_mapping[layer_id]
        return self.swa_kv_pool if is_swa else self.full_kv_pool

    def holds(self, layer_id: int) -> bool:
        return layer_id in self.layers_mapping

    def is_swa_layer(self, layer_id: int) -> bool:
        return self.layers_mapping[layer_id][1]

    @property
    def boot_plan(self) -> Any:
        return getattr(self.full_kv_pool, "boot_plan", None)

    @boot_plan.setter
    def boot_plan(self, plan: Any) -> None:
        self.full_kv_pool.boot_plan = plan
        self.swa_kv_pool.boot_plan = plan

    @property
    def _mtp_block_ms(self) -> list[int]:
        return self.full_kv_pool._mtp_block_ms

    @property
    def recent_rings(self) -> list[Any]:
        "The enabled recent rings from both sub-pools."
        return [
            r
            for r in (self.full_kv_pool.recent_ring, self.swa_kv_pool.recent_ring)
            if r is not None
        ]

    def warmup_autotune(self, folded_layers: set[int] | frozenset[int] = frozenset()) -> None:
        self.full_kv_pool.warmup_autotune(folded_layers)
        self.swa_kv_pool.warmup_autotune(folded_layers)

    # ── SGLang's pool interface ──────────────────────────────────────

    def get_kv_size_bytes(self) -> int:
        return self.full_kv_pool.get_kv_size_bytes() + self.swa_kv_pool.get_kv_size_bytes()

    def set_kv_buffer(
        self,
        layer: Any,
        loc_info: Any,
        cache_k: torch.Tensor,
        cache_v: torch.Tensor,
        k_scale: float | None = None,
        v_scale: float | None = None,
    ) -> None:
        "Write cache tensors into the layer's sub-pool."
        loc, swa_loc, _ = unwrap_write_loc(loc_info)
        if not self.is_swa_layer(layer.layer_id):
            self.full_kv_pool.set_kv_buffer(layer, loc, cache_k, cache_v)
            return
        if swa_loc is None:
            swa_loc = self.translate_loc_from_full_to_swa(loc)
        self.swa_kv_pool.set_kv_buffer(layer, swa_loc, cache_k, cache_v)


def build_swa_pool(
    runner: Any,
    *,
    full_ids: list[int],
    swa_ids: list[int],
    ring_plan: Any,
    full_ring_plan: Any,
    full_geometry: dict[str, int],
    swa_geometry: Geometry,
    window: int,
    pool_args: dict[str, Any],
) -> TkvSWAPool:
    "Build the KV pools for a hybrid sliding-window model."
    pool = TkvSWAPool(
        full_pool=TkvPool(
            size=runner.max_total_num_tokens,
            kv_layer_ids=full_ids,
            recent_ring=full_ring_plan,
            **full_geometry,
            **pool_args,
        ),
        swa_pool=TkvPool(
            size=int(runner.swa_max_total_num_tokens),
            kv_layer_ids=swa_ids,
            sliding_window=window,
            recent_ring=ring_plan,
            head_num=swa_geometry.num_kv_heads,
            num_q_heads=swa_geometry.num_q_heads,
            head_dim=swa_geometry.head_dim,
            **pool_args,
        ),
    )
    logger.info(
        "TKV: hybrid sliding-window layout: %d full-attention layer(s) over %d token slots, "
        "%d windowed layer(s) (window %d) over %d token slots.",
        len(full_ids),
        pool.size,
        len(swa_ids),
        pool.sliding_window,
        pool.size_swa,
    )
    return pool
