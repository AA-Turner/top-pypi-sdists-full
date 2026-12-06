# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolve MLA kernel variants for precompilation."

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from functools import partial
from typing import Any

#: Lanes a latent is split across in the decode kernel — the axis
#: ``TQ_VEC_SIZE`` counts channels per lane over.
_LATENT_LANES = 32


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


@dataclass(frozen=True)
class MlaGeometry:
    """The arch shapes that fan out the compile-time variant set."""

    kv_lora_rank: int
    qk_rope_head_dim: int
    num_heads: int


@dataclass(frozen=True)
class MlaBakeEntry:
    """One kernel variant: how it is named, how it is built, what it defines."""

    label: str
    cache_name: str
    defines: dict[str, int]
    build: Callable[[], Any]

    @property
    def key(self) -> tuple[str, tuple[tuple[str, int], ...]]:
        """Identity of the translation unit — the name and the full define set."""
        return self.cache_name, tuple(sorted(self.defines.items()))


def mla_geometry(cfg: Mapping[str, Any], *, tensor_parallel_size: int) -> MlaGeometry | None:
    "Return MLA geometry from an HF config, or None if unsupported."
    lora = cfg.get("kv_lora_rank")
    rope = cfg.get("qk_rope_head_dim")
    num_heads = cfg.get("num_attention_heads")
    if not all(_positive_int(v) for v in (lora, rope, num_heads)):
        return None
    if lora % _LATENT_LANES:
        sys.exit(f"ERROR: kv_lora_rank ({lora}) must be a multiple of {_LATENT_LANES}")
    if num_heads % tensor_parallel_size:
        sys.exit(
            f"ERROR: num_attention_heads ({num_heads}) is not divisible by "
            f"tensor_parallel_size ({tensor_parallel_size}); a head's softmax is "
            f"local to one rank."
        )
    return MlaGeometry(
        kv_lora_rank=int(lora),
        qk_rope_head_dim=int(rope),
        num_heads=num_heads // int(tensor_parallel_size),
    )


def mla_geometry_from_model(model_path: str, *, tensor_parallel_size: int) -> MlaGeometry | None:
    """:func:`mla_geometry` over the ``config.json`` at ``model_path``."""
    cfg_path = os.path.join(model_path, "config.json")
    if not os.path.isfile(cfg_path):
        return None
    with open(cfg_path) as fh:
        cfg = json.load(fh)
    return mla_geometry(cfg, tensor_parallel_size=tensor_parallel_size)


def mla_bake_entries(
    geom: MlaGeometry,
    *,
    k_bits: Iterable[int],
    block_ms: Iterable[int] = (),
    target_archs: Iterable[str] = (),
) -> list[MlaBakeEntry]:
    "Return kernel variants a deployment can request for this geometry."
    from tkv.config import tkv_flags
    from tkv.kernels.cuda_mla_dequant_gather import (
        _get_module as _gather_module,
    )
    from tkv.kernels.cuda_mla_dequant_gather import (
        gather_cache_name,
        gather_defines,
    )
    from tkv.kernels.turbo_attn_decode_mla import (
        _DECODE_MMA,
        _RANGE_FULL,
        MLA_WIDE_TILE_TOKENS,
        _get_mla_module,
        _mla_defines,
        _single_stage_geometry,
        default_mla_gqa_ratio,
        default_mla_mtp_gqa_ratio,
        mla_cache_name,
        mla_streamk_geometry,
        mla_streamk_verify_gqa_ratio,
        mla_wide_geometry,
    )

    bake_single_stage = "89" in target_archs and _DECODE_MMA and not tkv_flags().latent_mma_dev
    vec_size = geom.kv_lora_rank // _LATENT_LANES
    rows = sorted({1, *(int(m) for m in block_ms if int(m) > 1)})
    entries: list[MlaBakeEntry] = []
    for k in sorted({int(b) for b in k_bits}):
        for block_m in rows:
            g = (
                default_mla_gqa_ratio(geom.num_heads)
                if block_m == 1
                else default_mla_mtp_gqa_ratio(geom.num_heads, vec_size, block_m)
            )
            kw = {
                "gqa_ratio": g,
                "vec_size": vec_size,
                "rope_head_dim": geom.qk_rope_head_dim,
                "k_bit_width": k,
                # The entry defaults the cooperative tile to the CTA's Q-head count.
                "tile_tokens": g,
                "block_m": block_m,
                "range_policy": _RANGE_FULL,
                "emit_lse": False,
            }
            sk_g = g if block_m == 1 else mla_streamk_verify_gqa_ratio(geom.num_heads, block_m)
            if mla_streamk_geometry(
                gqa_ratio=sk_g,
                nope_head_dim=geom.kv_lora_rank,
                rope_head_dim=geom.qk_rope_head_dim,
                k_bit_width=k,
                page_size=16,  # All supported page sizes select the same module.
                block_m=block_m,
            ):
                sk = {**kw, "gqa_ratio": sk_g, "tile_tokens": 16, "streamk": True}
                entries.append(
                    MlaBakeEntry(
                        label=f"  MLA stream-K g{sk_g} v{vec_size} r{geom.qk_rope_head_dim} k{k} m{block_m}",
                        cache_name=mla_cache_name(**sk),
                        defines=_mla_defines(**sk),
                        build=partial(_get_mla_module, **sk),
                    )
                )
            stages = [False]
            if (
                bake_single_stage
                and block_m == 1
                and _single_stage_geometry(
                    geom.num_heads, geom.kv_lora_rank, geom.qk_rope_head_dim, k
                )
            ):
                stages.append(True)
            for single_stage in stages:
                kw["single_stage"] = single_stage
                entries.append(
                    MlaBakeEntry(
                        label=(
                            f"  MLA decode g{g} v{vec_size} r{geom.qk_rope_head_dim} k{k} m{block_m}"
                            + (" single-stage" if single_stage else "")
                        ),
                        cache_name=mla_cache_name(**kw),
                        defines=_mla_defines(**kw),
                        build=partial(_get_mla_module, **kw),
                    )
                )
            # The wide body's tile cells, for a layer whose table is exact in
            # fp16 (the launch decides; a bake cannot see the table).
            if mla_wide_geometry(
                gqa_ratio=g,
                nope_head_dim=geom.kv_lora_rank,
                rope_head_dim=geom.qk_rope_head_dim,
                block_m=block_m,
            ):
                for tt in MLA_WIDE_TILE_TOKENS:
                    wkw = {**kw, "tile_tokens": tt, "single_stage": False, "wide": True}
                    entries.append(
                        MlaBakeEntry(
                            label=(
                                f"  MLA decode g{g} v{vec_size} r{geom.qk_rope_head_dim} k{k}"
                                f" m1 wide tt{tt}"
                            ),
                            cache_name=mla_cache_name(**wkw),
                            defines=_mla_defines(**wkw),
                            build=partial(_get_mla_module, **wkw),
                        )
                    )
        gkw = {
            "nope_head_dim": geom.kv_lora_rank,
            "rope_head_dim": geom.qk_rope_head_dim,
            "k_bit_width": k,
        }
        entries.append(
            MlaBakeEntry(
                label=f"  MLA prefill gather n{geom.kv_lora_rank} r{geom.qk_rope_head_dim} k{k}",
                cache_name=gather_cache_name(**gkw),
                defines=gather_defines(**gkw),
                build=partial(_gather_module, **gkw),
            )
        )
    return entries
