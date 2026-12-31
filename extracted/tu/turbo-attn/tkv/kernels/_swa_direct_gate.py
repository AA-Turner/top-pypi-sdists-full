# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""Which sliding-window decodes run the tensor-core body's direct walk of a scalar or sliced
codec (``TQ_MMA_SWA_DIRECT``). Every other one runs the build without it.

The walk is a build of its own, served only where a race of the two builds covers the launch: a
row of :data:`SERVED`. A launch outside every row, or one that does not say its context, gets the
build without it. Adding a row is adding a race."""

from __future__ import annotations

from dataclasses import dataclass

#: The longest context whose batched autotune row stands for no longer one: the sweep times
#: batches up to its 16384 bucket and serves that row at every length above it
#: (``tkv.runtime._autotune_sweep._AUTOTUNE_BATCHED_BUCKET_MAX``), so a pick timed there must have
#: run the build those launches run.
BATCHED_MAX_CONTEXT = 8192

#: The compute capability the races ran on. Another card's build is other machine code.
RACED_CAPABILITY = (8, 9)

#: The races ran batches 1 and 8. The autotune times batch 8 and then 16, and a launch takes the
#: nearest row (the smaller on a tie), so these are the batches whose pick was timed at 8 or below.
MAX_BATCH = 12


@dataclass(frozen=True)
class SwaDirectRow:
    """One raced shape: head geometry, codec (bits and whether a side is vq2), window, s8-ring
    window (0 = none), the contexts, ``min_context < context <= max_context``, and the batches,
    both ends in.

    An autotune row's pick serves its whole context bucket and the batches nearest its own, so a
    launch left out alone would run a pick timed on the other build: a bound goes where the table's
    rows meet (contexts at a bucket, batches at 1 | 2 and 6 | 7), never at the slower launch."""

    num_kv_heads: int
    gqa_ratio: int
    head_dim: int
    k_bits: int
    v_bits: int
    vq_k: bool
    vq_v: bool
    window: int
    ring_window: int
    min_context: int
    max_context: int
    min_batch: int = 1
    max_batch: int = MAX_BATCH


_K2, _K4, _K8 = (2, 2, True, True), (4, 4, True, True), (8, 8, False, False)
_K8V4 = (8, 4, False, True)
_A, _B = (2, 8, 128), (4, 2, 256)

# Contexts are the autotune's buckets: a race at a context covers the bucket it fills.
SERVED: tuple[SwaDirectRow, ...] = (
    # Window 128, no ring, contexts from shorter than the window to 16384.
    *(SwaDirectRow(*g, *_K8, 128, 0, 0, 16384) for g in (_A, _B)),
    # 4-bit: the batch-8 pick loses its lead at batch 12. On _B it is slower there; on _A it is
    # barely ahead in the 1024 bucket and was not raced at 12 above it.
    SwaDirectRow(*_A, *_K4, 128, 0, 0, 1024),
    SwaDirectRow(*_A, *_K4, 128, 0, 1024, 16384, max_batch=6),
    SwaDirectRow(*_B, *_K4, 128, 0, 0, 16384, max_batch=6),
    # Window 128, no ring, the 1024 bucket. A lone sequence there is also offered the SIMT body;
    # where the two are level at 1024 the pick could go either way and the bucket's shorter
    # contexts were not raced, so batch 1 stays out.
    *(SwaDirectRow(*_A, *c, 128, 0, 0, 1024, min_batch=2) for c in (_K2, _K8V4)),
    *(SwaDirectRow(*_B, *c, 128, 0, 0, 1024) for c in (_K2, _K8V4)),
    SwaDirectRow(2, 8, 64, *_K2, 128, 0, 0, 1024, min_batch=2),
    SwaDirectRow(8, 4, 128, *_K2, 128, 0, 0, 1024, min_batch=2),
    SwaDirectRow(2, 4, 256, *_K2, 128, 0, 0, 1024, min_batch=2),
    *(SwaDirectRow(2, 4, 256, *c, 128, 0, 0, 1024) for c in (_K4, _K8)),
    # Window 128 behind a 128-token s8 ring, the 1024 bucket.
    *(SwaDirectRow(*_A, *c, 128, 128, 0, 1024) for c in (_K2, _K4, _K8, _K8V4)),
    *(SwaDirectRow(*_B, *c, 128, 128, 0, 1024) for c in (_K2, _K8, _K8V4)),
    # Batch 1 picks it over SIMT at 1024 and is slower than SIMT at 128.
    SwaDirectRow(*_B, *_K4, 128, 128, 0, 1024, min_batch=2),
    # Other windows, no ring, each at the bucket it was raced in.
    *(SwaDirectRow(*g, *c, 32, 0, 0, 1024) for g in (_A, _B) for c in (_K4, _K8)),
    *(SwaDirectRow(*g, *c, 1024, 0, 1024, 4096) for g in (_A, _B) for c in (_K4, _K8)),
)


def swa_direct_builds(
    *,
    gqa_ratio: int,
    vec_size: int,
    k_bit_width: int,
    v_bit_width: int,
    vq_mode_k: bool,
    vq_mode_v: bool,
    ring: int,
    fuse_q_rot: bool,
    tile_tokens: int,
    hpw: int | None,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: int = 0,
    logical_head_dim: int | None = None,
) -> tuple[SwaDirectRow, ...]:
    """The rows whose launches take the direct build at these build axes (none: it is not built)."""
    from tkv.config import tkv_flags
    from tkv.kernels.turbo_attn_decode import (
        DECODE_HPW_MMA,
        accept_invariant_pins,
        mma_fast,
        swa_decode_variant_flags,
    )

    head_dim = 32 * int(vec_size)
    if (
        hpw is None
        or int(hpw) != DECODE_HPW_MMA
        or not fuse_q_rot
        or fuse_oscar_q
        or fuse_oscar_out
        or softcap
        or alibi
        or relbias
        or swa_decode_variant_flags()[0]
        or (logical_head_dim is not None and int(logical_head_dim) != head_dim)
        # The invariance flags hold a decode to its verify's bits; the race ran neither, nor the
        # exact precision.
        or accept_invariant_pins() is not None
        or tkv_flags().tile_width_invariant
        # One pick for every batch, whichever build it was timed on.
        or tkv_flags().decode_batch_invariant
        or not mma_fast(wide=False, bypass=False)
    ):
        return ()
    if (int(k_bit_width), int(v_bit_width)) == (4, 4) and int(tile_tokens) != 2:
        # vq2 4-bit codes take the direct walk in either build; only the sliced one differs.
        return ()
    codec = (int(k_bit_width), int(v_bit_width), bool(vq_mode_k), bool(vq_mode_v))
    return tuple(
        r
        for r in SERVED
        if (r.gqa_ratio, r.head_dim) == (int(gqa_ratio), head_dim)
        and (r.k_bits, r.v_bits, r.vq_k, r.vq_v) == codec
        and bool(r.ring_window) == bool(ring)
    )


def swa_direct_served(
    *,
    num_kv_heads: int,
    batch: int,
    sliding_window: int,
    ring_window: int,
    max_seq_len: int | None,
    capability: tuple[int, int] | None,
    **build,
) -> bool:
    """Whether this launch runs the direct build. ``max_seq_len`` is the step's longest context,
    ``capability`` the card's; ``build`` is :func:`swa_direct_builds`'s axes."""
    if max_seq_len is None or capability != RACED_CAPABILITY:
        return False
    ctx = int(max_seq_len)
    if int(batch) > MAX_BATCH or (int(batch) > 1 and ctx > BATCHED_MAX_CONTEXT):
        return False
    return any(
        r.num_kv_heads == int(num_kv_heads)
        and r.window == int(sliding_window)
        and r.ring_window == int(ring_window)
        and r.min_context < ctx <= r.max_context
        and r.min_batch <= int(batch) <= r.max_batch
        for r in swa_direct_builds(**build)
    )


def swa_direct_baked(**build) -> bool:
    """Whether a bake builds the direct build at these axes: some row takes it, on a card this
    process builds for."""
    from tkv.kernels.turbo_attn_decode import build_capabilities

    return RACED_CAPABILITY in build_capabilities() and bool(swa_direct_builds(**build))


def swa_direct_fingerprint_fields(wrapper, capability, *, ring_window: int) -> tuple:
    """The autotune table key's part for a shape some launches of which take the direct build:
    which ones they are, because the table's picks were timed on the build each cell routes to.
    ``()`` for every other shape, whose tables stay valid. ``ring_window`` is the layer's s8-ring
    window, 0 for none."""
    from tkv.kernels.turbo_attn_decode import DECODE_HPW_MMA, codec_decode_shape

    core = wrapper._core
    window = int(getattr(core, "_sliding_window", 0) or 0)
    if not window or capability != RACED_CAPABILITY:
        return ()
    vec_size, logical = codec_decode_shape(int(core._head_size))
    rows = [
        r
        for r in swa_direct_builds(
            gqa_ratio=int(core._num_heads) // int(core._num_kv_heads),
            vec_size=vec_size,
            k_bit_width=core._k_bw,
            v_bit_width=core._v_bw,
            vq_mode_k=bool(getattr(wrapper, "_vq_mode_k", False)),
            vq_mode_v=bool(getattr(wrapper, "_vq_mode_v", False)),
            ring=int(bool(ring_window)),
            fuse_q_rot=bool(getattr(core, "_fuse_q_rot", False)),
            fuse_oscar_q=bool(getattr(core, "_fuse_oscar", False)),
            tile_tokens=2,
            hpw=DECODE_HPW_MMA,
            logical_head_dim=logical,
        )
        if (r.num_kv_heads, r.window, r.ring_window)
        == (int(core._num_kv_heads), window, int(ring_window))
    ]
    if not rows:
        return ()
    spans = ",".join(f"{r.min_context}-{r.max_context}b{r.min_batch}-{r.max_batch}" for r in rows)
    return ("swd", f"c{spans}", f"bc{BATCHED_MAX_CONTEXT}")


__all__ = [
    "BATCHED_MAX_CONTEXT",
    "MAX_BATCH",
    "SERVED",
    "RACED_CAPABILITY",
    "SwaDirectRow",
    "swa_direct_baked",
    "swa_direct_builds",
    "swa_direct_fingerprint_fields",
    "swa_direct_served",
]
