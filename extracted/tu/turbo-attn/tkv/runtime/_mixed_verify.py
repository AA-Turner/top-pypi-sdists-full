# SPDX-License-Identifier: Apache-2.0
"""Run chain verification and prompt attention separately inside one model forward."""

from __future__ import annotations

import copy

import torch

from tkv.kernels.verify_shape import (
    MIXED_VERIFY_MAX_WIDTH,
    mixed_verify_oscar_outs,
    pick_num_seqs,
)
from tkv.runtime._decode_rows import _new_view

__all__ = ["MIXED_VERIFY_MAX_WIDTH", "attend_mixed_verify", "mixed_verify_oscar_outs"]


def attend_mixed_verify(core, raw_q, rotated_q, key, value, cache, meta, out, declaration):
    """Return True after writing both halves. All declines precede either launch."""
    rows, tokens, q_lens, kv_lens = declaration
    # The uniform-verify width resets between forwards. Mixed batches carry
    # their own row layout, including the width actually dispatched this step.
    width = q_lens[0] if q_lens else 0
    if not (
        core._mtp_enabled
        and core._mtp_attend is not None
        and 2 <= width <= MIXED_VERIFY_MAX_WIDTH
        and 0 < rows < len(q_lens)
        and len(q_lens) == len(kv_lens) == meta.seq_lens.shape[0]
        and tokens == rows * width
        and all(n == width for n in q_lens[:rows])
        and sum(q_lens) == rotated_q.shape[0]
        and min(q_lens[rows:]) > 0
        and core._head_size == core._d_pad
        and not torch.cuda.is_current_stream_capturing()
    ):
        return False
    impl = getattr(core._decode_attend, "_impl", None)
    sink = getattr(impl, "_attn_sink", None)
    if getattr(impl, "_rel_bias", None) is not None or (sink is not None and sink.dim() == 2):
        return False

    # The engine owns the declaration for one step. Each layer can reuse both
    # sets of metadata without a device-to-host read.
    views = getattr(meta, "_tq_mixed_verify_views", None)
    if views is None or views[0] is not declaration:
        verify = _new_view(meta, 0, rows, kv_lens, width)
        prompt = copy.copy(meta)
        prompt.seq_lens = meta.seq_lens[rows:]
        prompt.block_table = meta.block_table[rows:]
        prompt.query_start_loc = meta.query_start_loc[rows:] - tokens
        prompt._tq_block_table_i32 = meta._tq_block_table_i32[rows:]
        cu_k = meta._tq_cu_seqlens_k_i32
        prompt._tq_cu_seqlens_k_i32 = cu_k[rows:] - cu_k[rows]
        prompt._tq_query_lens = q_lens[rows:]
        prompt._tq_seq_lens = kv_lens[rows:]
        prompt.max_query_len = max(prompt._tq_query_lens)
        prompt._tq_min_query_len = min(prompt._tq_query_lens)
        prompt.max_seq_len = max(prompt._tq_seq_lens)
        prompt.num_actual_tokens = sum(prompt._tq_query_lens)
        prompt._tq_fd_seam = None
        # Preserve fresh-diagonal treatment of a first chunk in a mixed step.
        prompt._tq_bypass_safe = False
        meta._tq_mixed_verify_views = declaration, verify, prompt
    else:
        _, verify, prompt = views

    # The same keep decision MTPFusedAttend makes for this launch (its batch width included), so the Q
    # basis handed over is the one the verify build expects.
    raw = core._fuse_oscar or (
        core._fuse_q_rot
        and not core._decode_attend.keeps_verify_on_mma(width, pick_num_seqs(rows, width))
    )
    if not core._mtp_attend(
        (raw_q if raw else rotated_q)[:tokens],
        out[:tokens],
        cache,
        verify,
        rows,
        tokens,
        width,
        fuse_oscar_output=False,
    ):
        return False

    n = prompt.num_actual_tokens
    if core._fresh_diagonal_eligible():
        stash = getattr(core, "_fd_rot_stash", None)
        if stash is not None and stash[2] == n + tokens:
            core._fd_rot_stash = stash[0][tokens : tokens + n], stash[1][tokens : tokens + n], n
        if core._attend_fresh_diagonal(
            rotated_q[tokens:],
            raw_q[tokens:],
            key[tokens:],
            value[tokens:],
            cache,
            prompt,
            out[tokens:],
            n,
        ):
            return True
    if not core._prefill_attend(rotated_q[tokens:], cache, prompt, out[tokens:], n):
        raise RuntimeError("Turbo prefill declined the prompt half of a mixed verification step")
    return True
