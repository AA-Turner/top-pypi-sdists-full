# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Enumerates launchable single-token decode kernel variants."

from __future__ import annotations

from typing import Any

#: Batches the untuned fallback is resolved at: the context-free ``None``
#: and one each side of the D>=256 batch floor, which is the only batch
#: dependence :func:`default_decode_min_blocks_per_sm` has.
_FALLBACK_BATCHES: tuple[int | None, ...] = (None, 1, 1 << 16)


def ring_builds(ring: bool) -> tuple[int, ...]:
    "Return ring build values a layer can launch."
    return (0, 1) if ring else (0,)


def cell_ring_builds(
    ring: int,
    gqa_ratio: int,
    vec_size: int,
    k_bw: int,
    v_bw: int,
    *,
    tile_tokens: int,
    hpw: int | None,
    smem_half: int,
    fuse_q_rot: bool = False,
    emit_aging_scores: bool = False,
) -> tuple[int, ...]:
    """The builds one single-token codec cell launches at a :func:`ring_builds` value: with a
    ring, the one the comb reads and, where the cell has one, the window ring's own."""
    from tkv.kernels.turbo_attn_decode import RING_WINDOW, resolve_decode_hpw, window_ring_build

    if not ring:
        return (0,)
    body = resolve_decode_hpw(
        hpw,
        gqa_ratio,
        tile_tokens=tile_tokens,
        use_nsmem=False,
        emit_aging_scores=emit_aging_scores,
        loader_kind="codec",
        vec_size=vec_size,
        k_bit_width=k_bw,
        v_bit_width=v_bw,
        smem_half=smem_half,
        fuse_q_rot=fuse_q_rot,
        ring=1,
    )
    window = window_ring_build(
        RING_WINDOW, body, vec_size=vec_size, smem_half=smem_half, loader_kind="codec"
    )
    return (1, window) if window == RING_WINDOW else (1,)


def decode_pick_axes(
    vec_size: int,
    sliding_window: int = 0,
    *,
    gqa_ratio: int | None = None,
    emit_aging_scores: bool = False,
    fuse_q_rot: bool = False,
) -> tuple[tuple[int, int, int], ...]:
    "Return the decode pick axes the dispatch can launch."
    from tkv.kernels.decode_cells import (
        decode_compile_axes,
        swa_compile_axes,
        untuned_ladder_cells,
    )
    from tkv.kernels.turbo_attn_decode import (
        DEFAULT_TILE_TOKENS,
        LEGACY_MIN_BLOCKS_PER_SM,
        accept_invariant_decode_hpw,
        accept_invariant_pins,
    )

    core = core_cells(vec_size, "swa" if int(sliding_window) > 0 else "full")
    if int(sliding_window) > 0:
        if core is not None:
            axes = core
        elif gqa_ratio is None:
            axes = swa_compile_axes()
        else:
            axes = swa_compile_axes(int(gqa_ratio), int(vec_size))
        picks = {(int(tt), int(mb), int(h)) for tt, mb, h in axes}
        picks.add((int(DEFAULT_TILE_TOKENS), LEGACY_MIN_BLOCKS_PER_SM, 1))
        pins = accept_invariant_pins()
        if pins is not None:
            # The SWA launcher applies the pin as the full-attention one does:
            # its tile and the verify's body override the table's, the hint
            # stays the table's.
            picks |= {
                (int(pins.tile_tokens), mb, accept_invariant_decode_hpw())
                for _tt, mb, _h in list(picks)
            }
        return tuple(sorted(picks))
    if core is not None:
        picks = {(int(tt), int(mb), int(h)) for tt, mb, h in core}
    elif gqa_ratio is None:
        picks = {(int(tt), int(mb), int(h)) for tt, mb, h in untuned_ladder_cells()}
    else:
        picks = {
            (int(tt), int(mb), int(h))
            for tt, mb, h in decode_compile_axes(
                int(gqa_ratio),
                int(vec_size),
                emit_aging_scores=bool(emit_aging_scores),
                fuse_q_rot=bool(fuse_q_rot),
            )
        }
    picks |= _untuned_fallback_cells(vec_size)
    pins = accept_invariant_pins()
    if pins is not None:
        # The pin overrides the table's tile and keeps its hint and heads per
        # warp.
        picks |= {(int(pins.tile_tokens), mb, h) for _tt, mb, h in list(picks)}
    return tuple(sorted(picks))


def core_cells(vec_size: int, rng: str) -> list[list[int]] | None:
    """A core bake's tuned cells for this head width and range (``TKV_BAKE_DECODE_CELLS``), or
    ``None`` outside one: the bake then builds every arm the sweep can time. Inside one, the
    caller adds each family's static default, so a width no table names still gets its default."""
    import json

    from tkv.config import tkv_flags

    raw = tkv_flags().bake_decode_cells
    if not raw:
        return None
    return list(json.loads(raw).get(str(int(vec_size)), {}).get(rng, []))


def _untuned_fallback_cells(vec_size: int) -> set[tuple[int, int, int]]:
    "Return decode picks that the static fallback can select."
    from tkv.config import tkv_flags
    from tkv.kernels.decode_cells import STATIC_MMA_TILE_TOKENS
    from tkv.kernels.turbo_attn_decode import (
        DECODE_HPW_MMA,
        DECODE_MMA_MIN_BLOCKS_PER_SM,
        DEFAULT_TILE_TOKENS,
        decode_hpw_override,
        decode_mma_allowed,
        default_decode_min_blocks_per_sm,
    )

    f = tkv_flags()
    if (
        decode_mma_allowed()
        and decode_hpw_override() in (0, DECODE_HPW_MMA)
        and not (f.accept_invariant or f.tile_width_invariant)
    ):
        return {(int(STATIC_MMA_TILE_TOKENS), int(DECODE_MMA_MIN_BLOCKS_PER_SM), DECODE_HPW_MMA)}
    mbs = {default_decode_min_blocks_per_sm(vec_size, batch=b) for b in _FALLBACK_BATCHES}
    return {(int(DEFAULT_TILE_TOKENS), int(mb), 1) for mb in mbs}


def single_token_decode_variants(
    gqa_ratio: int,
    vec_size: int,
    k_bw: int,
    v_bw: int,
    *,
    fuse_q_rot: bool,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    include_swa: bool = False,
    aging_variants: tuple[bool, ...] = (False,),
    ring: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: bool = False,
) -> list[dict[str, Any]]:
    "Return module keyword arguments for one served decode configuration."
    from tkv.kernels._swa_direct_gate import swa_direct_baked
    from tkv.kernels.turbo_attn_decode import (
        _RANGE_FULL,
        _RANGE_SWA,
        resolve_decode_variant_flags,
        swa_decode_variant_flags,
    )

    common = {
        "fuse_q_rot": bool(fuse_q_rot),
        "fuse_oscar_q": bool(fuse_oscar_q),
        "fuse_oscar_out": bool(fuse_oscar_out),
        "vq_mode_k": bool(vq_mode_k),
        "vq_mode_v": bool(vq_mode_v),
        **({"softcap": float(softcap)} if softcap else {}),
        **({"alibi": True} if alibi else {}),
        **({"relbias": 1} if relbias else {}),
    }
    sh, rc, pf = resolve_decode_variant_flags(vec_size)
    out: list[dict[str, Any]] = []

    def builds(rg: int, cell: dict[str, Any]) -> tuple[int, ...]:
        axes = ("tile_tokens", "hpw", "smem_half", "fuse_q_rot", "emit_aging_scores")
        return cell_ring_builds(rg, gqa_ratio, vec_size, k_bw, v_bw, **{a: cell[a] for a in axes})

    for rg in ring_builds(ring):
        for ag in aging_variants:
            for tt, mb, hpw in decode_pick_axes(
                vec_size,
                gqa_ratio=gqa_ratio,
                emit_aging_scores=bool(ag),
                fuse_q_rot=bool(fuse_q_rot),
            ):
                cell = {
                    **common,
                    "range_policy": _RANGE_FULL,
                    "emit_aging_scores": bool(ag),
                    "tile_tokens": int(tt),
                    "min_blocks_per_sm": int(mb),
                    "hpw": int(hpw),
                    "smem_half": int(sh),
                    "reduce_nchunk": int(rc),
                    "prefetch": int(pf),
                }
                out += [{**cell, "ring": b} for b in builds(rg, cell)]
        if not include_swa:
            continue
        swa_sh, swa_rc, swa_pf = swa_decode_variant_flags()
        for tt, mb, hpw in decode_pick_axes(vec_size, sliding_window=1, gqa_ratio=gqa_ratio):
            cell = {
                **common,
                "range_policy": _RANGE_SWA,
                "emit_aging_scores": False,
                "tile_tokens": int(tt),
                "min_blocks_per_sm": int(mb),
                "hpw": int(hpw),
                "smem_half": int(swa_sh),
                "reduce_nchunk": int(swa_rc),
                "prefetch": int(swa_pf),
            }
            out += [{**cell, "ring": b} for b in builds(rg, cell)]
            # A launch takes one or the other by its window and context, so both are built.
            if swa_direct_baked(
                gqa_ratio=gqa_ratio,
                vec_size=vec_size,
                k_bit_width=k_bw,
                v_bit_width=v_bw,
                ring=int(rg),
                tile_tokens=int(tt),
                hpw=int(hpw),
                **common,
            ):
                out += [{**cell, "ring": b, "swa_direct": True} for b in builds(rg, cell)]
    if relbias:
        # The per-distance form is a build of its own (relbias=2): a deployment warms both forms.
        out += [{**v, "relbias": 2} for v in out]
    return out


def single_token_decode_names(
    gqa_ratio: int, vec_size: int, k_bw: int, v_bw: int, **kw: Any
) -> list[str]:
    """On-disk module names of :func:`single_token_decode_variants`."""
    from tkv.kernels.turbo_attn_decode import unified_splitk_cache_name

    names = []
    for v in single_token_decode_variants(gqa_ratio, vec_size, k_bw, v_bw, **kw):
        names.append(
            unified_splitk_cache_name(
                gqa_ratio,
                vec_size,
                k_bw,
                v_bw,
                range_policy=v["range_policy"],
                emit_aging_scores=v["emit_aging_scores"],
                fuse_q_rot=v["fuse_q_rot"],
                fuse_oscar_q=v["fuse_oscar_q"],
                fuse_oscar_out=v["fuse_oscar_out"],
                tile_tokens=v["tile_tokens"],
                decode_min_blocks_per_sm=v["min_blocks_per_sm"],
                smem_half=v["smem_half"],
                reduce_nchunk=v["reduce_nchunk"],
                prefetch=v["prefetch"],
                vq_mode_k=v["vq_mode_k"],
                vq_mode_v=v["vq_mode_v"],
                ring=v["ring"],
                hpw=v.get("hpw"),
                softcap=v.get("softcap", 0.0),
                alibi=v.get("alibi", False),
                relbias=v.get("relbias", 0),
                swa_direct=v.get("swa_direct", False),
            )
        )
    return names


__all__ = [
    "cell_ring_builds",
    "decode_pick_axes",
    "ring_builds",
    "single_token_decode_names",
    "single_token_decode_variants",
]
