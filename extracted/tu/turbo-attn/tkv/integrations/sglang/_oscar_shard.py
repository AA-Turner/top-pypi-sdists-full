# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang integration for declaring an OSCAR KV-head shard."

from __future__ import annotations

from tkv.oscar import declare_tp_head_shard, installed_table


def declare_oscar_head_shard(rank_kv_heads: int) -> tuple[int, int] | None:
    "Declare this rank's KV-head shard; return None for the whole model."
    table = installed_table()
    if table is None or not table.pre:
        return None
    from sglang.srt.runtime_context import get_parallel

    par = get_parallel()
    shard = declare_tp_head_shard(int(par.attn_tp_rank), int(par.attn_tp_size))
    served = shard[1] if shard is not None else None
    if served is not None and served != int(rank_kv_heads):
        raise RuntimeError(
            f"TKV OSCAR rotation: attention-TP rank {par.attn_tp_rank} of "
            f"{par.attn_tp_size} would serve {served} KV head(s) of the rotation, "
            f"but this rank's pool holds {rank_kv_heads}. The rank's heads cannot "
            f"be located in the store's rotation, so it is refused rather than "
            f"served under another rank's basis."
        )
    return shard
