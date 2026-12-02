# SPDX-License-Identifier: Apache-2.0
"Kernels a model's sparse-attention indexer launches, for the bake to plan."

from __future__ import annotations

import json
import os

#: The ``config.json`` fields that declare a block-sparse (QSA) indexer on the main attention
#: path: a model that sets one selects pooled key blocks per step through the sparse top-k
#: kernels (:mod:`tkv.runtime.sparse_index`). The latent/MLA families declare theirs through
#: ``index_topk`` and are planned by :mod:`tkv.kernels._precompile_latent_mqa`.
INDEXER_FIELDS = ("indexer_budget", "indexer_n_heads")


def declares_sparse_indexer(model_path: str) -> bool:
    "Whether the model's config declares a sparse-attention indexer (text config or top level)."
    cfg_path = os.path.join(model_path, "config.json")
    if not os.path.isfile(cfg_path):
        return False
    with open(cfg_path) as fh:
        cfg = json.load(fh)
    text = cfg.get("text_config", cfg)
    return any(text.get(f) or cfg.get(f) for f in INDEXER_FIELDS)


def sparse_indexer_entry():
    "The one sparse top-k build the indexer's launches resolve: ``(label, cache_name, build)``."
    from functools import partial

    from tkv.kernels.cuda_sparse_topk import (
        DEFAULT_THREADS,
        _get_sparse_topk_module,
        sparse_topk_cache_name,
    )

    return (
        f"  sparse top-k t{DEFAULT_THREADS}",
        sparse_topk_cache_name(threads=DEFAULT_THREADS),
        partial(_get_sparse_topk_module, threads=DEFAULT_THREADS),
    )
