# SPDX-License-Identifier: Apache-2.0
"Helpers for memoizing eager decode values."

from __future__ import annotations

from typing import Any

import torch

from tkv.config import tkv_flags
from tkv.runtime.autotune import _select_picks

_PICKS: dict = {}
_PICKS_MAX = 4096


def cached_picks(
    table: dict, batch: int, grid_blocks: int, num_sms: int, max_seq_len: int, *, H_kv: int,
    k_bw: int, v_bw: int,
) -> tuple:  # fmt: skip
    "Return cached autotune picks for the given arguments."
    if not table:
        return _select_picks(table, batch, grid_blocks, num_sms, max_seq_len,
                             H_kv=H_kv, k_bw=k_bw, v_bw=v_bw)  # fmt: skip
    flags = tkv_flags()
    key = (id(table), batch, grid_blocks, num_sms, max_seq_len, H_kv, k_bw, v_bw)
    hit = _PICKS.get(key)
    if hit is not None and hit[0] is table and hit[1] is flags:
        return hit[2]
    picks = _select_picks(table, batch, grid_blocks, num_sms, max_seq_len,
                          H_kv=H_kv, k_bw=k_bw, v_bw=v_bw)  # fmt: skip
    if len(_PICKS) >= _PICKS_MAX:
        _PICKS.clear()
    _PICKS[key] = (table, flags, picks)
    return picks


def _csr_ready(t: torch.Tensor) -> bool:
    return t.dtype == torch.int32 and t.is_contiguous()


def codec_decode_loader(owner: Any, kv_cache: torch.Tensor, attn_metadata: Any, **static) -> Any:
    "Create a decode loader for the step's paged-KV data."
    from tkv.kernels.loaders import TkvDecodeLoader

    csr = dict(
        paged_kv_indptr=attn_metadata._tq_indptr,
        paged_kv_indices=attn_metadata._tq_indices,
        paged_kv_last_page_len=attn_metadata._tq_lpl,
    )
    if not all(_csr_ready(t) for t in csr.values()):
        return TkvDecodeLoader.from_compressed(kv_cache=kv_cache, **csr, **static)
    ring = static.get("ring")
    k_c, v_c = static["k_centroids"], static["v_centroids"]
    # The scalars in ``static`` are the layer's fixed geometry; the tensors
    # are what can be replaced under it.
    key = (
        kv_cache.data_ptr(), kv_cache.shape[0], kv_cache.stride(0), kv_cache.stride(1),
        k_c.data_ptr(), v_c.data_ptr(), id(ring),
    )  # fmt: skip
    memo = owner.__dict__.setdefault("_decode_loader_memo", {})
    hit = memo.get(key)
    if hit is None or hit[0] is not ring:
        template = TkvDecodeLoader.from_compressed(kv_cache=kv_cache, **csr, **static)
        # The template holds no tensor of the step or of the cache: a cache
        # an engine frees (its profiling run's) must not be kept alive here.
        for name in ("kv_cache", *csr):
            object.__setattr__(template, name, None)
        memo.clear()  # one live cache per layer; a new one replaces it
        memo[key] = hit = (ring, template)
    template = hit[1]
    loader = object.__new__(type(template))
    fields = loader.__dict__
    fields.update(template.__dict__)
    fields["kv_cache"] = kv_cache
    fields.update(csr)
    return loader


def cached_fingerprint(owner: Any, kv_cache: torch.Tensor, compute) -> tuple:
    "Return the cached autotune fingerprint for the layer."
    from tkv.runtime._autotune_cache import _UNIDENTIFIED_PREFIX

    key = (kv_cache.device, int(kv_cache.shape[1]))
    hit = owner.__dict__.get("_decode_fp_memo")
    if hit is not None and hit[0] == key:
        return hit[1]
    fp = compute(owner, kv_cache)
    if not any(isinstance(x, str) and x.startswith(_UNIDENTIFIED_PREFIX) for x in fp):
        owner.__dict__["_decode_fp_memo"] = (key, fp)
    return fp
