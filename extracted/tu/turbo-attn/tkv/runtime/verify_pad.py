# SPDX-License-Identifier: Apache-2.0
"Utilities for detecting and padding ragged speculative-verification batches."

from __future__ import annotations

import contextlib
import copy
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any

import torch

from tkv.rel_bias import RelBias
from tkv.runtime.host_mirror import host_ints

#: The metadata attribute an engine builder sets: this step is a ragged verify
#: batch (see :func:`compute_ragged_verify`).
RAGGED_VERIFY_ATTR = "_tq_ragged_verify"

#: :func:`pad_verify` takes zero-length rows and tokens past the last row (an
#: engine replays a captured layout with empty slots only when this is set).
EMPTY_ROWS = True

#: Where :func:`pad_verify` keeps this step's padded view, so the layers of a
#: step share one set of index tensors and one stamped page-metadata.
_PADDED_ATTR = "_tq_verify_pad"

#: Per-step state of the original metadata that a padded copy must not inherit:
#: both are stamped by the first layer that computes them, from the layout of
#: the metadata it was handed.
_STEP_STAMPS = ("_tq_pgmeta_done", "_tq_plan_cache_key")


def compute_ragged_verify(
    query_start_loc_cpu: torch.Tensor,
    seq_lens_cpu: torch.Tensor,
    num_reqs: int,
    block_m: int,
) -> bool:
    "Whether the batch qualifies for ragged verification."
    if num_reqs <= 0 or block_m < 2:
        return False
    cu = host_ints(query_start_loc_cpu[: num_reqs + 1], "query_start_loc_cpu")
    seqs = host_ints(seq_lens_cpu[:num_reqs], "seq_lens_cpu")
    lens = [cu[i + 1] - cu[i] for i in range(num_reqs)]
    if max(lens) < 2 or max(lens) > block_m or min(lens) < 1:
        return False
    if all(n == block_m for n in lens):
        return False
    return all(seqs[i] >= block_m and seqs[i] > lens[i] for i in range(num_reqs))


def is_uniform_verify(attn_metadata: Any, num_tokens: int, num_seqs: int, block_m: int) -> bool:
    "Whether the batch contains uniform-width verification queries."
    if block_m < 2 or num_seqs <= 0 or num_tokens != num_seqs * block_m:
        return False
    shortest = getattr(attn_metadata, "_tq_min_query_len", None)
    return shortest is None or int(shortest) == block_m


def is_ragged_verify(attn_metadata: Any) -> bool:
    """Whether the engine's builder marked this step a ragged verify batch."""
    return bool(getattr(attn_metadata, RAGGED_VERIFY_ATTR, False))


@dataclass(frozen=True)
class PaddedVerify:
    """A ragged verify batch laid out as the uniform block the kernels read."""

    block_m: int
    #: Rows of the padded batch, ``num_seqs * block_m``.
    rows: int
    #: ``(rows,)`` int64: the real token each padded row reads its query from;
    #: a padded-in row reads its sequence's first token (its output is dropped).
    gather: torch.Tensor
    #: ``(num_tokens,)`` int64: the padded row each real token's output is in
    #: (row 0 for a token past the last row, whose output nothing reads).
    scatter: torch.Tensor
    #: The step's metadata with the query layout of the padded batch.
    metadata: Any


def pad_verify(attn_metadata: Any, num_tokens: int, num_seqs: int, block_m: int) -> PaddedVerify:
    "Returns the padded view of a ragged verification batch."
    cached = getattr(attn_metadata, _PADDED_ATTR, None)
    if cached is not None and cached.block_m == block_m and cached.scatter.shape[0] == num_tokens:
        return cached
    qsl = attn_metadata.query_start_loc[: num_seqs + 1].to(torch.int64)
    device = qsl.device
    starts = qsl[:-1]
    lens = qsl[1:] - starts
    lead = block_m - lens
    rows = torch.arange(block_m, device=device)
    # A zero-length row (an empty slot of a captured layout) reads a real token
    # and its whole block is dropped; tokens past the last row belong to no row.
    gather = torch.maximum(starts[:, None] + rows[None, :] - lead[:, None], starts[:, None])
    gather = gather.clamp_(max=max(num_tokens - 1, 0))
    token = torch.arange(num_tokens, device=device)
    seq_of_token = torch.searchsorted(qsl[1:], token, right=True).clamp_(max=num_seqs - 1)
    scatter = seq_of_token * block_m + lead[seq_of_token] + (token - starts[seq_of_token])
    scatter = torch.where(token < qsl[-1], scatter, torch.zeros_like(scatter))

    padded = copy.copy(attn_metadata)
    padded.query_start_loc = torch.arange(num_seqs + 1, device=device, dtype=torch.int32) * block_m
    padded.max_query_len = block_m
    padded.num_actual_tokens = num_seqs * block_m
    padded._tq_min_query_len = block_m
    padded._tq_query_lens = (block_m,) * num_seqs
    padded._tq_bypass_safe = False
    setattr(padded, RAGGED_VERIFY_ATTR, False)
    for stamp in _STEP_STAMPS:
        if hasattr(padded, stamp):
            delattr(padded, stamp)
    plan = PaddedVerify(
        block_m=block_m,
        rows=num_seqs * block_m,
        gather=gather.reshape(-1),
        scatter=scatter,
        metadata=padded,
    )
    try:
        setattr(attn_metadata, _PADDED_ATTR, plan)
    except AttributeError:  # a slotted or frozen metadata struct: rebuilt per layer
        pass
    return plan


@contextlib.contextmanager
def padded_token_inputs(impls: Iterable[Any], pad: PaddedVerify, num_tokens: int) -> Iterator[None]:
    """Lay the call's per-query-token inputs out as ``pad`` lays out the query, for the block's launch.

    The kernels index a ``[T, Hq]`` sink and a relative bias's ``factors`` (its logits, in the
    per-distance form) by the row of the query they are given, so they move with the query. The
    ``[Hq]`` sink and the bias's table are shared by every token and stay as they are. The gather
    reads the staged tensors on the launch's own stream: a captured graph re-reads them at every
    replay. The staged tensors themselves are put back on exit.
    """
    staged = []
    for impl in {id(i): i for i in impls if i is not None}.values():
        sink = getattr(impl, "_attn_sink", None)
        if isinstance(sink, torch.Tensor) and sink.dim() == 2:
            staged.append((impl, "_attn_sink", sink, sink[:num_tokens].index_select(0, pad.gather)))
        bias = getattr(impl, "_rel_bias", None)
        if isinstance(bias, RelBias):
            factors = bias.factors[:num_tokens].index_select(0, pad.gather)
            staged.append((impl, "_rel_bias", bias, bias._replace(factors=factors)))
    try:
        for impl, name, _, padded in staged:
            setattr(impl, name, padded)
        yield
    finally:
        for impl, name, original, _ in staged:
            setattr(impl, name, original)
