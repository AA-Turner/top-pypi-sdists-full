# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Resolve latent-MQA kernel variants for precompilation."

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any

#: Group width of the latent's FP8 E4M3 round trip, and of the indexer
#: query's FP4 E2M1 round trip. Both are fixed by the checkpoint's training
#: and are carried by no ``config.json`` field, so no shape yields them and
#: they are named here.
TRAINED_KV_QUANT_GROUP = 64
TRAINED_FP4_GROUP = 32

#: Compression ratio whose pooling windows OVERLAP: the compressor's
#: projections emit two windows' worth of width, so one entry pools
#: ``2 * ratio`` rows instead of ``ratio``.
OVERLAP_POOL_RATIO = 4

#: Lanes a latent is split across in the decode kernel — the axis
#: ``TQ_VEC_SIZE`` counts channels per lane over.
_LATENT_LANES = 32


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def detect_latent_mqa_geometry(
    num_attention_heads: int | None,
    num_key_value_heads: int | None,
    head_dim: int | None,
    qk_rope_head_dim: int | None,
    compress_ratios: Sequence[int] | None,
    index_head_dim: int | None,
    index_topk: int | None,
) -> bool:
    "Return whether the parameters describe latent-MQA geometry."
    for value in (
        num_attention_heads,
        num_key_value_heads,
        head_dim,
        qk_rope_head_dim,
        index_head_dim,
        index_topk,
    ):
        if not _positive_int(value):
            return False
    if num_key_value_heads != 1 or num_attention_heads <= num_key_value_heads:
        return False
    if qk_rope_head_dim >= head_dim:
        return False
    if isinstance(compress_ratios, str) or not isinstance(compress_ratios, Sequence):
        return False
    ratios = tuple(compress_ratios)
    if not ratios or any(isinstance(r, bool) or not isinstance(r, int) or r < 0 for r in ratios):
        return False
    return any(r > 0 for r in ratios)


def pool_span(ratio: int) -> int:
    "Return the number of rows pooled per compressed-stream entry."
    ratio = int(ratio)
    return (2 if ratio == OVERLAP_POOL_RATIO else 1) * ratio


@dataclass(frozen=True)
class LatentMqaGeometry:
    """The arch shapes that fan out the compile-time variant set."""

    head_dim: int
    rope_head_dim: int
    num_heads: int
    pool_spans: tuple[int, ...]
    index_head_dim: int
    index_topk: int
    kv_group: int = TRAINED_KV_QUANT_GROUP
    fp4_group: int = TRAINED_FP4_GROUP


@dataclass(frozen=True)
class LatentMqaBakeEntry:
    """One kernel variant: how it is named, how it is built, what it defines."""

    label: str
    cache_name: str
    defines: dict[str, int]
    build: Callable[[], Any]

    @property
    def key(self) -> tuple[str, tuple[tuple[str, int], ...]]:
        "Return the translation unit's cache identity."
        return self.cache_name, tuple(sorted(self.defines.items()))


def latent_mqa_geometry(
    cfg: Mapping[str, Any], *, tensor_parallel_size: int
) -> LatentMqaGeometry | None:
    "Return latent-MQA geometry from an HF config, or None for unsupported shapes."
    if not detect_latent_mqa_geometry(
        cfg.get("num_attention_heads"),
        cfg.get("num_key_value_heads"),
        cfg.get("head_dim"),
        cfg.get("qk_rope_head_dim"),
        cfg.get("compress_ratios"),
        cfg.get("index_head_dim"),
        cfg.get("index_topk"),
    ):
        return None

    head_dim = int(cfg["head_dim"])
    rope_head_dim = int(cfg["qk_rope_head_dim"])
    num_heads = int(cfg["num_attention_heads"])
    ratios = tuple(int(r) for r in cfg["compress_ratios"])
    index_head_dim = int(cfg["index_head_dim"])
    index_topk = int(cfg["index_topk"])

    if head_dim % _LATENT_LANES:
        sys.exit(f"ERROR: latent head_dim ({head_dim}) must be a multiple of {_LATENT_LANES}")
    if num_heads % tensor_parallel_size:
        sys.exit(
            f"ERROR: num_attention_heads ({num_heads}) is not divisible "
            f"by tensor_parallel_size ({tensor_parallel_size}); a head's "
            f"softmax is local to one rank."
        )
    nope = head_dim - rope_head_dim
    if nope % TRAINED_KV_QUANT_GROUP:
        sys.exit(
            f"ERROR: latent NoPE width {nope} is not a whole number of FP8 "
            f"round-trip groups of {TRAINED_KV_QUANT_GROUP}."
        )

    from tkv.kernels.cuda_sparse_topk import max_supported_k

    if index_topk > max_supported_k():
        sys.exit(
            f"ERROR: index_topk={index_topk} exceeds the selection "
            f"kernel's ceiling of {max_supported_k()} — its selection buffer "
            f"is shared memory alongside the radix histogram. This geometry "
            f"cannot be served, baked or not."
        )

    return LatentMqaGeometry(
        head_dim=head_dim,
        rope_head_dim=rope_head_dim,
        num_heads=num_heads // int(tensor_parallel_size),
        pool_spans=tuple(sorted({pool_span(r) for r in ratios if r})),
        index_head_dim=index_head_dim,
        index_topk=index_topk,
    )


def latent_mqa_geometry_from_model(
    model_path: str, *, tensor_parallel_size: int
) -> LatentMqaGeometry | None:
    "Return latent-MQA geometry from the model's config.json, or None if unavailable or unsupported."
    cfg_path = os.path.join(model_path, "config.json")
    if not os.path.isfile(cfg_path):
        return None
    with open(cfg_path) as fh:
        cfg = json.load(fh)
    return latent_mqa_geometry(cfg, tensor_parallel_size=tensor_parallel_size)


def latent_mqa_bake_entries(geom: LatentMqaGeometry) -> list[LatentMqaBakeEntry]:
    "Return the kernel variants required for the given geometry."
    from tkv.kernels.cuda_sparse_topk import (
        DEFAULT_THREADS,
        _get_sparse_topk_module,
        sparse_topk_cache_name,
        sparse_topk_defines,
    )
    from tkv.kernels.cuda_trained_quant_fused import (
        _pooled_compress_store_module,
        _rope_hadamard_fp4_module,
        pooled_compress_store_cache_name,
        pooled_compress_store_defines,
        rope_hadamard_fp4_cache_name,
        rope_hadamard_fp4_defines,
    )
    from tkv.kernels.turbo_attn_decode_latent_mqa import (
        _RANGE_FULL,
        _get_latent_mqa_module,
        _latent_mqa_defines,
        latent_mqa_cache_name,
    )
    from tkv.kernels.turbo_attn_decode_mla import default_mla_gqa_ratio

    gqa_ratio = default_mla_gqa_ratio(geom.num_heads)
    decode_kw = {
        "gqa_ratio": gqa_ratio,
        "vec_size": geom.head_dim // _LATENT_LANES,
        # The entry defaults the cooperative tile to the CTA's Q-head count.
        "tile_tokens": gqa_ratio,
        "range_policy": _RANGE_FULL,
        "emit_lse": False,
    }
    entries = [
        LatentMqaBakeEntry(
            label=(
                f"  latent decode g{gqa_ratio} v{decode_kw['vec_size']} "
                f"tt{decode_kw['tile_tokens']} (full)"
            ),
            cache_name=latent_mqa_cache_name(**decode_kw),
            defines=_latent_mqa_defines(**decode_kw),
            build=partial(_get_latent_mqa_module, **decode_kw),
        )
    ]

    for span in geom.pool_spans:
        cs_kw = {
            "width": geom.head_dim,
            "rope": geom.rope_head_dim,
            "group": geom.kv_group,
            "span": span,
        }
        entries.append(
            LatentMqaBakeEntry(
                label=(
                    f"  pooled compress-store w{geom.head_dim} r{geom.rope_head_dim} "
                    f"g{geom.kv_group} s{span}"
                ),
                cache_name=pooled_compress_store_cache_name(**cs_kw),
                defines=pooled_compress_store_defines(**cs_kw),
                build=partial(_pooled_compress_store_module, **cs_kw),
            )
        )

    # The launcher picks RHFP4_BF16 off the query tensor's dtype, and the
    # indexer's own projection runs at either width, so both builds ship.
    for bf16 in (True, False):
        iq_kw = {
            "head_dim": geom.index_head_dim,
            "rope": geom.rope_head_dim,
            "fp4_group": geom.fp4_group,
            "bf16": bf16,
        }
        entries.append(
            LatentMqaBakeEntry(
                label=(
                    f"  indexer-q d{geom.index_head_dim} r{geom.rope_head_dim} "
                    f"g{geom.fp4_group} {'bf16' if bf16 else 'fp32'}"
                ),
                cache_name=rope_hadamard_fp4_cache_name(**iq_kw),
                defines=rope_hadamard_fp4_defines(**iq_kw),
                build=partial(_rope_hadamard_fp4_module, **iq_kw),
            )
        )

    entries.append(
        LatentMqaBakeEntry(
            label=f"  sparse top-k t{DEFAULT_THREADS} (k<={geom.index_topk})",
            cache_name=sparse_topk_cache_name(threads=DEFAULT_THREADS),
            defines=sparse_topk_defines(threads=DEFAULT_THREADS),
            build=partial(_get_sparse_topk_module, threads=DEFAULT_THREADS),
        )
    )
    return entries
