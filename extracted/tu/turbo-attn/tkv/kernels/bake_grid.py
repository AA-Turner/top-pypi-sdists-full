# SPDX-License-Identifier: Apache-2.0
"Build-time tool for pre-baking kernel variants."

from __future__ import annotations

import argparse
import dataclasses
import itertools
import os
import sys

from tkv.core import EXACT_HEAD_DIMS, VQ2_SERVABLE_BIT_WIDTHS, is_exact_head, lane_dim, padded_dim
from tkv.kernels._jit_common import ensure_cuda_home
from tkv.route_spec import LayerRouteSpec

# CUDA_HOME for nvcc.
ensure_cuda_home()


def _parse_shapes(s: str) -> list[tuple[int, int, int]]:
    out: list[tuple[int, int, int]] = []
    for tok in s.split(","):
        tok = tok.strip()
        if not tok:
            continue
        parts = tok.split(":")
        if len(parts) != 3:
            sys.exit(f"ERROR: shape {tok!r} must be head_dim:num_kv_heads:num_q_heads")
        hd, nkv, nq = (int(x) for x in parts)
        if hd % 32 != 0 and not is_exact_head(hd):
            sys.exit(
                f"ERROR: head_dim {hd} must be a multiple of 32 or one the codec stores "
                f"exactly ({EXACT_HEAD_DIMS})"
            )
        if nq % nkv != 0:
            sys.exit(f"ERROR: num_q_heads {nq} not divisible by num_kv_heads {nkv}")
        out.append((hd, nkv, nq))
    return out


def _parse_bits(s: str) -> list[int]:
    return [int(b) for b in s.split(",") if b.strip()]


def _bake_capability() -> tuple[int, int] | None:
    """The GPU architecture the bake builds for: the device's, or the one
    ``TORCH_CUDA_ARCH_LIST`` names when it names one (a GPU-less bake)."""
    import torch

    if torch.cuda.is_available():
        return tuple(torch.cuda.get_device_capability())
    archs = os.environ.get("TORCH_CUDA_ARCH_LIST", "").replace(";", " ").split()
    if len(archs) != 1:
        return None
    major, _, minor = archs[0].removesuffix("+PTX").partition(".")
    return (int(major), int(minor or 0)) if major.isdigit() and minor.isdigit() else None


def plan_route_spec(
    head_dim: int,
    num_kv_heads: int,
    num_q_heads: int,
    k_bw: int,
    v_bw: int,
    *,
    vq_mode_k: bool,
    vq_mode_v: bool,
    fused_oscar: bool = False,
    relbias: bool = False,
) -> LayerRouteSpec:
    """The route spec a bake plans a layer's kernels by. Card, window and ring width are the boot's:
    left open, the plan builds what any of them loads."""
    return LayerRouteSpec(
        head_dim=head_dim,
        d_pad=padded_dim(head_dim),
        num_heads=num_q_heads,
        num_kv_heads=num_kv_heads,
        k_bits=k_bw,
        v_bits=v_bw,
        vq_k=vq_mode_k,
        vq_v=vq_mode_v,
        fused_oscar=fused_oscar,
        rel_bias_form=2 if relbias else 0,
        sliding_window=None,
        ring_w=None,
        capability=_bake_capability(),
    )


def verify_q_rot_builds(spec: LayerRouteSpec, block_m: int, fuse_q_rot: bool) -> tuple[bool, ...]:
    """The ``fuse_q_rot`` builds a layer's verify of ``block_m`` rows is launched with. A width
    ``DecodeAttend.keeps_verify_on_mma`` keeps on the tensor-core body takes a Q the core rotated,
    so a fused-rotation layer serves it through the unfused build as well. A plan for no single
    card asks for every architecture the process builds for: a width one card keeps is built."""
    from tkv.kernels.turbo_attn_decode import build_capabilities, verify_mma_keep_decision

    if not fuse_q_rot or spec.fused_oscar:
        return (bool(fuse_q_rot),)
    caps = (spec.capability,) if spec.capability else build_capabilities()
    kept = any(
        verify_mma_keep_decision(dataclasses.replace(spec, capability=cap), block_m)[0]
        for cap in caps
    )
    return (True, False) if kept else (True,)


def _keep_cells(variants: list[dict], cells: dict) -> list[dict]:
    "The variants whose (tile_tokens, min_blocks, hpw) a served table names, per range (full, swa)."
    from tkv.kernels.turbo_attn_decode import _RANGE_SWA

    def named(v: dict, want: set) -> bool:
        return any(
            v["tile_tokens"] == tt
            and (mb is None or v["min_blocks_per_sm"] == mb)
            and (hpw is None or v["hpw"] == hpw)
            for tt, mb, hpw in want
        )

    def rng(v: dict) -> str:
        return "swa" if v["range_policy"] == _RANGE_SWA else "full"

    keep: list[dict] = []
    for r in {rng(v) for v in variants}:
        mine = [v for v in variants if rng(v) == r]
        keep += [v for v in mine if named(v, cells.get(r) or set())] or mine
    return [v for v in variants if v in keep]


def compile_decode_and_cs(
    head_dim: int,
    num_kv_heads: int,
    num_q_heads: int,
    k_bw: int,
    v_bw: int,
    *,
    fuse_q_rot: bool,
    fuse_oscar_q: bool = False,
    fuse_oscar_out: bool = False,
    k_nc: bool,
    include_swa: bool = False,
    mtp_block_ms=None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    ring: bool = False,
    softcap: float = 0.0,
    alibi: bool = False,
    relbias: bool = False,
    decode_cells: dict | None = None,
) -> int:
    """Compile or retrieve decode and compress-store kernels for a shape and bit-width combination.

    ``decode_cells`` (``{"full"|"swa": {(tile_tokens, min_blocks, hpw)}}``, ``None`` on an axis
    matching any value) keeps only the single-token decode cells a served table names; a range it
    leaves without a cell builds its whole ladder. ``None`` builds every cell the sweep can time."""
    from functools import partial

    from tkv.kernels._parallel_bake import run_bake_tasks
    from tkv.kernels._turbo_attn_decode_common import codec_decode_shape
    from tkv.kernels.cuda_compress_store import _get_module as _get_cs
    from tkv.kernels.decode_variant_grid import ring_builds, single_token_decode_variants
    from tkv.kernels.turbo_attn_decode import (
        _RANGE_FULL,
        _RANGE_SWA,
        _get_unified_splitk_module,
        _get_unified_splitk_mtp_module,
        build_capabilities,
        mtp_block_m_ceiling,
        mtp_reduce_nwarps_candidates,
        mtp_row_tile_for_shape,
        mtp_tile_tokens_candidates,
        mtp_verify_row_tile,
        verify_bake_builds,
    )

    # The codec build of a head that is not a power of two: its lane width,
    # an exact head's logical width, Q rotated unfused and no ring (TKVCore).
    vec_size, logical = codec_decode_shape(head_dim)
    if lane_dim(head_dim) != head_dim:
        fuse_q_rot, ring = False, False
    shape_kw = {"logical_head_dim": logical} if logical is not None else {}
    gqa = num_q_heads // num_kv_heads

    # Collect every variant as a nullary callable FIRST, then run the whole
    # set through one pool. Each variant is an independent translation unit
    # with its own build dir + lock, so nothing but this loop serialises
    # them.
    variants = single_token_decode_variants(
        gqa,
        vec_size,
        k_bw,
        v_bw,
        fuse_q_rot=fuse_q_rot,
        fuse_oscar_q=fuse_oscar_q,
        fuse_oscar_out=fuse_oscar_out,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        include_swa=include_swa,
        ring=ring,
        softcap=softcap,
        alibi=alibi,
        relbias=relbias,
    )
    if decode_cells is not None:
        variants = _keep_cells(variants, decode_cells)
    tasks: list = [
        partial(_get_unified_splitk_module, gqa, vec_size, k_bw, v_bw, **kw, **shape_kw)
        for kw in variants
    ]
    score_mod = {
        **({"softcap": float(softcap)} if softcap else {}),
        **({"alibi": True} if alibi else {}),
        **({"relbias": True} if relbias else {}),
    }
    # MTP (speculative-verify) split-K kernel per block_m = 1 + num_spec_tokens.
    # tile_tokens (mtp_tile_tokens_for_shape) and reduce_nwarps
    # (mtp_reduce_nwarps_candidates) MUST equal what the runtime MTP
    # dispatch resolves, or the baked .so drifts and verify re-JITs.
    # Skip block_m values outside the kernel's ceiling (mtp_block_m_ceiling)
    # rather than fail the whole bake.
    plan_spec = plan_route_spec(
        head_dim,
        num_kv_heads,
        num_q_heads,
        k_bw,
        v_bw,
        vq_mode_k=vq_mode_k,
        vq_mode_v=vq_mode_v,
        fused_oscar=fuse_oscar_q or fuse_oscar_out,
        relbias=relbias,
    )
    _bm_ceil = mtp_block_m_ceiling()
    _rw_candidates = mtp_reduce_nwarps_candidates()
    for block_m in mtp_block_ms or ():
        block_m = int(block_m)
        if not (2 <= block_m <= _bm_ceil):
            continue
        _tt_candidates = mtp_tile_tokens_candidates(block_m, gqa, vec_size)
        _mtp_fq = verify_q_rot_builds(plan_spec, block_m, fuse_q_rot)
        from tkv.kernels.verify_shape import mixed_verify_oscar_outs

        _mtp_oo = mixed_verify_oscar_outs(fuse_oscar_out, block_m, relbias=bool(relbias))
        for mtp_tt, rw, rg, mtp_fq, mtp_oo in itertools.product(
            _tt_candidates, _rw_candidates, ring_builds(ring), _mtp_fq, _mtp_oo
        ):
            # row_tile is a COMPILE key and is resolved from tile_tokens, so it
            # has to be resolved here too. Omitting it defaults the module to
            # row_tile=block_m while the dispatch asks for the shape-derived
            # pick (block_m=6, gqa=6, vec=8 resolves to 3), and the first
            # verify call re-JITs the .so this bake exists to have built.
            row_tile = mtp_verify_row_tile(
                mtp_row_tile_for_shape(block_m, gqa, vec_size, mtp_tt, k_bw, v_bw),
                block_m,
                gqa,
                vec_size,
                mtp_tt,
                loader_kind="codec",
                emit_aging_scores=False,
                ring=int(rg),
            )
            # A card's stream-K verify is a build of its own (verify_streamk_on).
            builds = verify_bake_builds(
                row_tile,
                block_m,
                gqa,
                vec_size,
                k_bw,
                v_bw,
                ring=int(rg),
                capabilities=(_bake_capability(),) if _bake_capability() else build_capabilities(),
                logical_head_dim=logical if logical is not None else head_dim,
                score_mod=bool(score_mod),
                oscar_out=bool(mtp_oo),
            )
            for rng, (sk, sk_i8, rt) in itertools.product(
                (_RANGE_FULL, _RANGE_SWA) if include_swa else (_RANGE_FULL,), builds
            ):
                tasks.append(
                    partial(
                        _get_unified_splitk_mtp_module,
                        gqa,
                        vec_size,
                        k_bw,
                        v_bw,
                        block_m=block_m,
                        tile_tokens=mtp_tt,
                        range_policy=rng,
                        emit_aging_scores=False,
                        fuse_q_rot=mtp_fq,
                        fuse_oscar_q=fuse_oscar_q,
                        fuse_oscar_out=mtp_oo,
                        reduce_nwarps=rw,
                        row_tile=rt,
                        vq_mode_k=vq_mode_k,
                        vq_mode_v=vq_mode_v,
                        ring=rg,
                        streamk=sk,
                        streamk_int8=sk_i8,
                        **score_mod,
                        **shape_kw,
                    )
                )
    # The compress-store kernel is another independent module; it joins the
    # same pool rather than trailing the decode grid serially.
    tasks.append(
        partial(
            _get_cs,
            head_dim,
            k_bw,
            v_bw,
            num_kv_heads,
            k_norm_correction=k_nc,
            vq_mode_k=vq_mode_k,
            vq_mode_v=vq_mode_v,
        )
    )

    vq_tag = ("_vqk1" if vq_mode_k else "") + ("_vqv1" if vq_mode_v else "")
    run_bake_tasks(tasks, label=f"bake d{head_dim} gqa{gqa} k{k_bw}v{v_bw}{vq_tag}")
    return len(tasks)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "--shapes", default="256:2:8", help="head_dim:num_kv_heads:num_q_heads, comma-separated"
    )
    ap.add_argument(
        "--bits",
        default="4",
        help=(
            "uniform K=V bit widths, comma-separated (each → one (b,b) combo); "
            "also the fallback list for whichever of --k-bits/--v-bits is "
            "omitted when either is given"
        ),
    )
    ap.add_argument(
        "--k-bits",
        default=None,
        help=(
            "K-side bit widths, comma-separated. Omit both --k-bits and "
            "--v-bits to keep --bits' diagonal-only default (byte-identical "
            "to today, e.g. '2,3,4' -> k2v2,k3v3,k4v4). Giving either one "
            "switches to the full cross product of --k-bits x --v-bits "
            "(each falling back to --bits when omitted) — e.g. --k-bits "
            "4,3 --v-bits 3,2 bakes k4v3, k4v2, k3v3, k3v2. This is how a "
            "real (asymmetric) floor-and-grow bit-allocation search's "
            "per-layer widths (e.g. k4v3) get pre-baked instead of "
            "cold-JITing at runtime."
        ),
    )
    ap.add_argument(
        "--v-bits",
        default=None,
        help="V-side bit widths, comma-separated. See --k-bits.",
    )
    ap.add_argument(
        "--num-spec-tokens",
        type=int,
        default=0,
        help=(
            "MTP speculative tokens (n_draft). >0 also bakes the MTP "
            "split-K verify kernel at block_m = 1 + num_spec_tokens "
            "(mirrors precompile.py --num-spec-tokens). 0 = no spec decode."
        ),
    )
    ap.add_argument(
        "--include-swa",
        action="store_true",
        help="Also bake the sliding-window (SWA) range kernels (Gemma-style local attn).",
    )
    ap.add_argument(
        "--ring",
        action="store_true",
        help=(
            "Also bake the recent-ring decode builds (_rg1) of every pick the "
            "autotune table can make. A deployment that attaches the s8 recent "
            "ring launches these; without them each tuned pick compiles on its "
            "first request."
        ),
    )
    ap.add_argument(
        "--softcap",
        type=float,
        default=0.0,
        help=(
            "Attention logit soft-cap of the model (Gemma-2 style "
            "attn_logit_softcapping). A capped build is a different .so name, so "
            "a capped model baked without it cache-misses every decode kernel "
            "under TKV_NO_JIT=1. Default 0 (none) keeps existing bakes byte-identical."
        ),
    )
    ap.add_argument(
        "--alibi",
        action="store_true",
        help=(
            "The model carries ALiBi slopes: bake the ALiBi decode/verify builds "
            "(a different .so name)."
        ),
    )
    ap.add_argument(
        "--relbias",
        action="store_true",
        help=(
            "The model adds a low-rank relative-position bias to its logits "
            "(tkv.rel_bias.RelBias): bake the relative-bias decode/verify builds "
            "(a different .so name, _rb1). Exclusive with --softcap and --alibi."
        ),
    )
    ap.add_argument(
        "--vq",
        default="none",
        choices=("none", "k", "v", "both"),
        help=(
            "Which sides serve the group-2 VQ (vq2) codec rather than scalar "
            "Lloyd. vq2 compiles a DIFFERENT .so per side (_vqk1/_vqv1 in the "
            "name), so a vq2 deployment baked as 'none' cache-MISSES every "
            "decode kernel under TKV_NO_JIT=1. Servable vq2 widths are "
            f"{list(VQ2_SERVABLE_BIT_WIDTHS)}. Default 'none' (scalar) keeps "
            "existing bakes byte-identical."
        ),
    )
    args = ap.parse_args()

    shapes = _parse_shapes(args.shapes)
    bits = _parse_bits(args.bits)
    k_bits = _parse_bits(args.k_bits) if args.k_bits else None
    v_bits = _parse_bits(args.v_bits) if args.v_bits else None
    # Neither --k-bits nor --v-bits given: the diagonal-only combo set.
    # Either one given: opt in to the full (possibly asymmetric) cross
    # product, falling back to --bits for whichever side wasn't named.
    if k_bits is None and v_bits is None:
        combos = [(b, b) for b in bits]
    else:
        combos = list(itertools.product(k_bits or bits, v_bits or bits))
    vq_k = args.vq in ("k", "both")
    vq_v = args.vq in ("v", "both")
    # Fail on the CLI rather than deep inside a compile entry point, so an
    # image build names the unservable width instead of a kernel-internal
    # ValueError.
    for k_bw, v_bw in combos:
        if vq_k and k_bw not in VQ2_SERVABLE_BIT_WIDTHS:
            sys.exit(
                f"ERROR: --vq {args.vq} with k-bits {k_bw}: a vq2 side must be one of "
                f"{list(VQ2_SERVABLE_BIT_WIDTHS)} (its pair index is a 2*bit_width-bit field)"
            )
        if vq_v and v_bw not in VQ2_SERVABLE_BIT_WIDTHS:
            sys.exit(
                f"ERROR: --vq {args.vq} with v-bits {v_bw}: a vq2 side must be one of "
                f"{list(VQ2_SERVABLE_BIT_WIDTHS)} (its pair index is a 2*bit_width-bit field)"
            )
    # block_m = 1 + n_draft (the per-spec-token verify shape). Empty when
    # num_spec_tokens <= 0 (no MTP). compile_decode_and_cs clamps to the
    # kernel ceiling.
    mtp_block_ms = (1 + args.num_spec_tokens,) if args.num_spec_tokens > 0 else ()

    # Reuse the shared compile primitive + fan-out so the baked set matches
    # exactly what the runtime decode dispatcher requests (no drift / silent
    # JIT fallback).
    from tkv.config import fuse_qrot_explicit, tkv_flags
    from tkv.runtime.attention import _env_fuse_q_rot_default

    fq = _env_fuse_q_rot_default()
    from tkv.runtime.calibration import serving_oscar

    _f = tkv_flags()
    if not fuse_qrot_explicit() and (
        serving_oscar() or _f.accept_invariant or _f.tile_width_invariant
    ):
        # Same auto-derive the runtime applies per layer (see
        # tkv.runtime._attend_config._layer_fuse_q_rot_default): OSCAR and
        # the decode/verify invariance modes serve fuse_q_rot=False, and
        # unlike precompile.py this tool only bakes ONE fq value, so bake
        # the one those layers will actually serve rather than the raw env
        # default.
        fq = False
    k_nc = _f.k_nc
    arch = os.environ.get("TORCH_CUDA_ARCH_LIST", "(device default)")
    print(
        f"=== TKV bake_grid === arch={arch} shapes={shapes} bits={bits} combos={combos} "
        f"fuse_q_rot={fq} ring={args.ring} "
        f"mtp_block_ms={list(mtp_block_ms)} "
        f"include_swa={args.include_swa} vq={args.vq} softcap={args.softcap} alibi={args.alibi} relbias={args.relbias}",
        flush=True,
    )

    n = 0
    for hd, nkv, nq in shapes:
        for k_bw, v_bw in combos:
            n += compile_decode_and_cs(
                hd,
                nkv,
                nq,
                k_bw,
                v_bw,
                fuse_q_rot=fq,
                k_nc=k_nc,
                include_swa=args.include_swa,
                mtp_block_ms=mtp_block_ms,
                vq_mode_k=vq_k,
                vq_mode_v=vq_v,
                ring=args.ring,
                softcap=args.softcap,
                alibi=args.alibi,
                relbias=args.relbias,
            )
            print(
                f"  baked d{hd} gqa{nq // nkv} k{k_bw}v{v_bw} vq={args.vq}: cumulative {n} kernels",
                flush=True,
            )

    print(
        f"[tkv bake_grid] DONE — {n} kernels for {len(shapes)} shape(s) × "
        f"{len(combos)} bit-combo(s)",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
