# SPDX-License-Identifier: Apache-2.0
"""The declared shape of a verify launch's speculating rows.

An engine that serves one-token rows inside a verify step runs them in the same
launch as the speculating rows: a ragged verify batch, padded to uniform blocks
(:mod:`tkv.runtime.verify_pad`). Every shape-keyed pick of either verify route
is a function of the batch (its sequence count, its longest context, its
shortest cached prefix), so the extra rows would move the speculating rows'
arithmetic. Inside :func:`verify_shape_scope` those picks read the DECLARED
shape, the speculating rows' own, so each speculating row computes exactly as in
the uniform launch of those rows alone:

* the split-K MTP route (:class:`~tkv.runtime.attend.mtp.MTPFusedAttend`): the
  split count, tile width and reduction warps;
* the Turbo prefill verify route (``int8_served``): the build (``served_tile``)
  and the split plan (``prefill_split_launch``).

The kernel's own bounds (the longest context it walks, the split arena it
writes) stay the live batch's: a declared shape chooses a configuration and
never limits what the launch covers.

The scope is a host value read when a launch is built. Under CUDA-graph capture
it is read at record time and frozen into the graph, so a replay reads nothing.
Unset, every pick is today's.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class VerifyShape:
    """The speculating rows' own verify launch."""

    num_seqs: int
    block_m: int
    #: Their longest context (KV length), 0 when undeclared.
    max_seqlen_k: int = 0
    #: Their shortest cached prefix (KV length less query rows), -1 when undeclared.
    min_prefix: int = -1


_DECLARED: VerifyShape | None = None


@contextlib.contextmanager
def verify_shape_scope(
    num_seqs: int, block_m: int, *, max_seqlen_k: int = 0, min_prefix: int = -1
) -> Iterator[None]:
    """Declare the speculating rows' own shape for the verify launches inside."""
    global _DECLARED
    if int(num_seqs) < 1 or int(block_m) < 2:
        raise ValueError(f"verify_shape_scope: bad shape ({num_seqs}, {block_m})")
    prev = _DECLARED
    _DECLARED = VerifyShape(int(num_seqs), int(block_m), int(max_seqlen_k), int(min_prefix))
    try:
        yield
    finally:
        _DECLARED = prev


def declared_verify_shape(block_m: int | None = None) -> VerifyShape | None:
    """The declared shape (for ``block_m`` when given), or ``None`` outside a scope."""
    d = _DECLARED
    if d is None or (block_m is not None and d.block_m != int(block_m)):
        return None
    return d


def pick_num_seqs(live: int, block_m: int) -> int:
    """The batch a verify launch's shape-keyed picks are made for."""
    d = declared_verify_shape(block_m)
    return d.num_seqs if d is not None else int(live)


def pick_max_seqlen_k(live: int, block_m: int) -> int:
    """The longest context a verify launch's shape-keyed picks are made for."""
    d = declared_verify_shape(block_m)
    return d.max_seqlen_k if d is not None and d.max_seqlen_k > 0 else int(live)


#: The widest chain verify a mixed step runs beside its prompt rows.
MIXED_VERIFY_MAX_WIDTH = 8


def mixed_verify_oscar_outs(
    fuse_oscar_out: bool, block_m: int, *, relbias: bool
) -> tuple[bool, ...]:
    """The OSCAR output fusions a split-K MTP verify of ``block_m`` rows is launched with: the
    layer's own, and none where a mixed step can run it beside prompt rows (unfused). What a bake
    builds for the width."""
    if fuse_oscar_out and 2 <= int(block_m) <= MIXED_VERIFY_MAX_WIDTH and not relbias:
        return (True, False)
    return (bool(fuse_oscar_out),)


__all__ = [
    "MIXED_VERIFY_MAX_WIDTH",
    "VerifyShape",
    "declared_verify_shape",
    "mixed_verify_oscar_outs",
    "pick_max_seqlen_k",
    "pick_num_seqs",
    "verify_shape_scope",
]
