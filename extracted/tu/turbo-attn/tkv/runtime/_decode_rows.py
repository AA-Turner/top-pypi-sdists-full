# SPDX-License-Identifier: Apache-2.0
"Provides callbacks for attending decode rows during prefill."

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any

import torch

from tkv.runtime.verify_pad import _STEP_STAMPS

#: Per-step views, by (s0, s1), cached on the step's metadata.
_VIEWS_ATTR = "_tq_decode_row_views"


def _decode_view(attn_metadata: Any, s0: int, s1: int, kv_lens) -> Any:
    views = getattr(attn_metadata, _VIEWS_ATTR, None)
    if views is None:
        views = {}
        try:
            setattr(attn_metadata, _VIEWS_ATTR, views)
        except (AttributeError, TypeError):
            pass
    hit = views.get((s0, s1))
    if hit is not None:
        return hit
    view = _new_view(attn_metadata, s0, s1, kv_lens, 1)
    views[(s0, s1)] = view
    return view


def _new_view(attn_metadata, s0, s1, kv_lens, width):
    """Build an independent CSR view for a uniform-width contiguous run."""
    n = s1 - s0
    table = attn_metadata.block_table[s0:s1]
    dev = table.device
    view = copy.copy(attn_metadata)
    for stamp in (*_STEP_STAMPS, _VIEWS_ATTR):
        if stamp in getattr(view, "__dict__", {}):
            delattr(view, stamp)
    view.seq_lens = attn_metadata.seq_lens[s0:s1]
    view.block_table = table
    view.query_start_loc = torch.arange(0, (n + 1) * width, width, device=dev, dtype=torch.int32)
    view.max_query_len = width
    view.max_seq_len = max(int(k) for k in kv_lens[s0:s1])
    view.num_actual_tokens = n * width
    view._tq_min_query_len = width
    view._tq_query_lens = (width,) * n
    view._tq_seq_lens = tuple(int(k) for k in kv_lens[s0:s1])
    view._tq_bypass_safe = False
    i32 = dict(device=dev, dtype=torch.int32)
    view._tq_indptr = torch.empty(n + 1, **i32)
    view._tq_indices = torch.empty(int(table.numel()), **i32)
    view._tq_lpl = torch.empty(n, **i32)
    return view


def rows_stand_apart(core: Any) -> bool:
    """Whether another kernel may attend some of a mixed step's rows.

    A relative bias and a per-token sink are indexed by the step's packed tokens; a decode or verify
    kernel sees one run's rows only, so such a step's runs all go through the prefill launches (which
    take each run's own slice of both).
    """
    impl = getattr(core._decode_attend, "_impl", None)
    sink = getattr(impl, "_attn_sink", None)
    if getattr(impl, "_rel_bias", None) is not None or (sink is not None and sink.dim() == 2):
        return False
    return core._head_size == core._d_pad


def decode_rows_of(core: Any) -> bool | None:
    """Whether the layer's decode kernel attends the decode rows of a mixed step: None if it does not,
    else whether it takes them unrotated, as in a pure decode step."""
    decode = getattr(core, "_decode_attend", None)
    prefill = getattr(core, "_prefill_attend", None)
    if decode is None or not getattr(prefill, "routes_decode_rows", False):
        return None
    if getattr(core, "_fuse_oscar", False) or not rows_stand_apart(core):
        return None
    return bool(getattr(core, "_fuse_q_rot", False))


def decode_rows_for(
    core: Any,
    q_actual: torch.Tensor,
    q_rot: torch.Tensor,
    kv_cache: torch.Tensor,
    attn_metadata: Any,
    out_3d: torch.Tensor,
    *,
    ancestor_mask: torch.Tensor | None = None,
) -> Callable[[int, int, int, int], bool] | None:
    "Return a callback for attending decode rows, or None when unavailable."
    raw = decode_rows_of(core)
    if raw is None or ancestor_mask is not None:
        return None
    if q_rot.is_cuda and torch.cuda.is_current_stream_capturing():
        return None
    kv_lens = getattr(attn_metadata, "_tq_seq_lens", None)
    if getattr(attn_metadata, "_tq_query_lens", None) is None or kv_lens is None:
        return None
    # The decode kernel rotates Q itself when the fused prologue is on, as it
    # does in a pure decode step; otherwise it reads the rotated Q.
    q_in, decode = (q_actual if raw else q_rot), core._decode_attend

    def decode_rows(s0: int, s1: int, r0: int, r1: int) -> bool:
        view = _decode_view(attn_metadata, s0, s1, kv_lens)
        return bool(decode(q_in[r0:r1], kv_cache, view, out_3d[r0:r1]))

    return decode_rows
