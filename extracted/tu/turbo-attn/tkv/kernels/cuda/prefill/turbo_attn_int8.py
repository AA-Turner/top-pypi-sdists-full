"Launcher for the turbo_attn_int8 variable-length prefill kernel."

from __future__ import annotations

import ctypes
import itertools
import logging
import math
import os
import threading
import weakref

import torch

from tkv.core import codec_table_revision
from tkv.kernels._jit_common import compile_kernel
from tkv.kernels.cuda.prefill import choice
from tkv.kernels.cuda.prefill.arch_support import prefill_arch_refusal, prefill_arch_supported
from tkv.kernels.cuda.prefill.block_sparse import (
    BlockSparseKV,
    block_sparse_unsupported_reason,
    sparse_tile,
    walk_tiles,
)
from tkv.kernels.cuda.prefill.predec_scratch import (
    acquire_predec_scratch,
    predec_bytes_per_key,
    predec_scratch_holds,
    predec_tile_keys,
    predec_window_keys,
    walk_pieces,
)
from tkv.kernels.cuda.prefill.tree_mask import tree_mask_3d
from tkv.rel_bias import RelBias, is_logits_form, prepare_rel_bias, require_rel_bias_alone

logger = logging.getLogger(__name__)

_CU_PATH = os.path.join(os.path.dirname(__file__), "_turbo_attn_int8.cu")
_KERNELS_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CPP_HEADER = r"""
#include <torch/extension.h>
#include "_turbo_attn_int8_inproc_shim.h"
""".strip()

#: Compile-time tile shape. ``tile_m`` packed GQA rows per CTA (16 per warp),
#: ``tile_n`` keys per smem stage, ``stages`` ring depth. Keys of the
#: ``defines`` dict handed to nvcc.
DEFAULT_TILE = {"tile_m": 128, "tile_n": 64, "stages": 2}
#: The decode-shaped verify launch (split-KV over a short context) is a
#: 15-60 us call of one to a few tiles per CTA, all prologue and chain
#: latency (#1017). Measured under graph replay at B 1/4/8 x ctx 16..1008:
#: 32-key tiles (half the decode and MMA work of a mostly-empty 64-key
#: tile) and the running V-norm bound (``NI8_VREF``, no pre-pass launch)
#: win at every cell; folding the Q quantiser into the prologue
#: (``NI8_QINK``) loses to the side kernel because every CTA would round
#: its full row block on its own critical path. The long-context build
#: keeps 64-key tiles and the pre-pass (-6% / -5% of a long walk otherwise).
VERIFY_TILE = {**DEFAULT_TILE, "tile_n": 32, "vref": 1, "codec_only": 1}
#: Longest per-sequence KV extent (tokens) at which the verify build still
#: wins: its in-loop cost is ~5% of the walk, the side kernels ~2.6 us.
VERIFY_TILE_MAX_K = 2048
#: The verify build over a chunk that is attended from its own bf16 rows: a draft block
#: (:func:`tkv.runtime.bound_block.bind_block`), whose rows are never stored, so the phase that
#: reads them stays in. It attaches no recent ring.
BLOCK_TILE = {k: v for k, v in VERIFY_TILE.items() if k != "codec_only"}
#: A single-sequence prefill decodes its codec keys in a side kernel
#: (``NI8_PREDEC``) and feeds the mainloop decoded s8 rows through a three-stage
#: cp.async ring, instead of the mainloop decoding each tile through the
#: shared-memory table (whose space the third stage then takes). The decode
#: leaves the mainloop's critical path, spread over a grid of its own, and the
#: producer becomes a pure copy with two tiles of lookahead. Bit-identical to
#: the in-loop decode. With ``codec_only: 1`` (``NI8_CODEC_ONLY=1``), the dead
#: bf16 fresh phase is compiled out (hybrid prefill uses ``fresh_s8`` in the
#: pre-decode kernel, so the mainloop runs with ``has_fresh=0``), cutting
#: D=256 register spills by ~90%. Selected per launch by :func:`served_tile`. Beside
#: a recent ring :func:`_ring_layout` may keep the phase.
PREDEC_TILE = {**DEFAULT_TILE, "stages": 3, "predec": 1, "codec_only": 1}
#: The build axes the pre-decoded build's WIDE layout takes at head_dim 128
#: (tile axis ``wide``: 1, :func:`_predec_layout`). Two 16-row m-tiles per warp
#: (``NI8_WARP_MT``) feed each K and V fragment, K scale and V norm read from
#: shared memory to both, which is what a 128-wide row leaves room for (its O
#: is half a 256-wide row's registers). Those registers and the shared Q rows
#: the layout reads leave a CTA of 128 rows with four warps, and two stages
#: keep its shared memory at half the SM's, so two CTAs share each SM and
#: their warps interleave the way one CTA's eight do at one m-tile. The grid
#: is the one-m-tile build's (same ``tile_m``), and each row's arithmetic and
#: its order are the same, so the output is bitwise the one-m-tile build's.
#: Per launch, :mod:`.wave_plan` picks the narrow build, the wide one, or a
#: grid composed of both, in whole waves of each build's own occupancy.
PREDEC_D128_LAYOUT = {"warp_mt": 2, "stages": 2}
#: The pre-decoded build in its wide layout. At a head dim the layout does not
#: serve (256) it resolves to :data:`PREDEC_TILE`'s build.
PREDEC_WIDE_TILE = {**PREDEC_TILE, "wide": 1}
#: Every tile a served call can select; the image bake builds all of them. A
#: launch on a layer with the recent ring attached takes its tile's ``NI8_RING``
#: build (``ring``: 1), which the launcher adds over WHATEVER tile
#: ``served_tile`` picks, the pre-decoded one included: a one-sequence prefill
#: chunk on a ring layer (vLLM tkv, Matrix A c64, 2026-10-09) took
#: ``PREDEC_TILE`` + ring, which the bake did not build, and under
#: ``TKV_NO_JIT=1`` the engine died on its first such step. A verify never
#: takes the pre-decoded build.
SERVED_TILES = (
    DEFAULT_TILE,
    {**DEFAULT_TILE, "ring": 1},
    VERIFY_TILE,
    {**VERIFY_TILE, "ring": 1},
    BLOCK_TILE,
    PREDEC_TILE,
    {**PREDEC_TILE, "ring": 1},
    PREDEC_WIDE_TILE,
    {**PREDEC_WIDE_TILE, "ring": 1},
)


#: THE P SCALE'S TWO MOVES AND THE ONE PLACE THEIR DEFAULTS LIVE.
#:
#: ``jbound`` 2 lifts the running scale to the EXACT row max through a Q31
#: multiply; 0 is the integer-grid lift it replaced, ``ceilf`` of the max so the
#: rescale is a shift, kept as the ablation arm. 2 SHIPS: on a captured
#: long-context row it is closer to the fp32 reference on every layer and it
#: improves the served cross-engine TVD
#: (``docs/records/w2-p-scale-pair-real-kv.md``).
#:
#: ``pdown`` 1 lets the scale also FALL a bit on a tile under half the grid,
#: gated on the quad-reduced row sum; 0 keeps it rising only, the ablation arm.
#: 1 SHIPS: gated on each lane's partial it lost on the model, and gated on the
#: row sum it closes the int8 route's served TVD gap to the int8-off route
#: (``docs/records/pdown-quad-gate.md``).
#: ``pdown`` 2 moves it by the tile's whole deficit less one bit in one rewrite
#: (capped by the row sum's room), the O-rewrite lever that record names; it is
#: an experimental arm until it passes its gate (``docs/records/pdown-deficit-move.md``).
#:
#: The other levers this knob and its neighbours once selected -- the joint
#: bound on p*vnorm (``jbound`` 1) and a rescale deferred into the P.V loop
#: (``fusedrs``) -- were measured losing on the model or on time and removed.
#: :data:`_REMOVED_LEVERS` makes asking for one an error rather than a silent
#: shipped build carrying the arm's name.
#:
#: WHY A NAMED CONSTANT RATHER THAN A ``tile.get`` DEFAULT. The parity suite's
#: torch emulation has to compute the same arithmetic as the kernel, so it has
#: to know which lift is compiled in -- and a reference that carries its own
#: copy of a default is a reference that goes stale the next time one moves.
#: That is not hypothetical: the emulation once modelled a lever for hours
#: after its default went off (#1108), and the fidelity gate PASSED, because
#: the tolerance is wider than the difference it had stopped modelling.
#: Reading the policy from here means a flip moves the reference with it, in
#: the same edit, by construction.
#: The ``TKV_*`` flags the int8 prefill LAUNCH path consults (the split
#: count, its fidelity budget, the P-scale seams, the route flag and its
#: receipt), snapshotted once by :func:`refresh_env_cache` -- at import, and
#: again by the dispatcher's own refresh at boot and after a test pins a flag.
#: A launch reads only this: every ``tkv_flags()`` call scans the whole
#: environment, and the launch path runs on every prefill call.
_LAUNCH_FLAGS = None


def refresh_env_cache() -> None:
    "Refresh the cached launch flags from the environment."
    global _LAUNCH_FLAGS
    from tkv.config import tkv_flags

    _LAUNCH_FLAGS = tkv_flags()


def launch_flags():
    """The launch path's flag snapshot (see :data:`_LAUNCH_FLAGS`)."""
    return _LAUNCH_FLAGS


refresh_env_cache()


_SCALE_DEFAULTS = {"jbound": 2, "pdown": 1, "vfold": 1}
#: The values the kernel's ``static_assert`` admits for ``NI8_JBOUND``.
_JBOUND_ARMS = (0, 2)
#: The values the kernel's ``static_assert`` admits for ``NI8_PDOWN``.
_PDOWN_ARMS = (0, 1, 2)
#: The values the kernel's ``static_assert`` admits for ``NI8_VFOLD``.
_VFOLD_ARMS = (0, 1)
#: Tile keys that selected a removed lever, with where the measurement that
#: removed it lives. Refused by :func:`scale_policy` so no caller -- served,
#: parity or bench -- can reach a build that silently ignores them.
_REMOVED_LEVERS = {
    "fusedrs": "turbo-attn #1113",
}


def scale_policy(tile: dict | None = None) -> dict[str, int]:
    "Return the P-scale policy resolved from the tile."
    tile = dict(tile or {})
    for key, why in _REMOVED_LEVERS.items():
        if key in tile:
            raise ValueError(
                f"int8 prefill tile key {key!r} selected a lever that was measured "
                f"losing and removed; see {why}"
            )
    policy = {k: int(tile.get(k, v)) for k, v in _SCALE_DEFAULTS.items()}
    if policy["pdown"] not in _PDOWN_ARMS:
        raise ValueError(
            f"pdown is 0 (scale only rises), 1 (it may also fall a bit) or 2 (by the "
            f"tile's deficit less one bit), got {policy['pdown']}"
        )
    if policy["pdown"] == 2 and int(tile.get("fresh", 0)):
        # The deficit move's room (2 * L_DOWN) is past L_DOWN_FRESH, which the fresh
        # build's dithered int32 O bound and FRESH_MAX_KEYS rest on: a fresh build takes
        # the one-bit move, so an LLM-path ablation of the flag leaves that path bounded.
        policy["pdown"] = 1
    if policy["jbound"] not in _JBOUND_ARMS:
        raise ValueError(
            f"jbound must be one of {_JBOUND_ARMS} (0 = integer-grid lift, 2 = exact "
            f"row max); the joint bound (1) was removed as dominated (#1113)"
        )
    if policy["vfold"] not in _VFOLD_ARMS:
        raise ValueError(
            f"vfold must be one of {_VFOLD_ARMS} (0 = vnorm in P, 1 = log2(vnorm/vref) in score), "
            f"got {policy['vfold']}"
        )
    return policy


def p_scale_overrides(flags=None) -> dict:
    "Return P-scale overrides pinned by launch flags."
    if flags is None:
        flags = launch_flags()
    over: dict = {}
    if flags.prefill_int8_jbound != "auto":
        over["jbound"] = int(flags.prefill_int8_jbound)
    if flags.prefill_int8_pdown != "auto":
        over["pdown"] = int(flags.prefill_int8_pdown)
    if flags.prefill_int8_vfold != "auto":
        over["vfold"] = int(flags.prefill_int8_vfold)
    return over


#: ``TKV_PREFILL_ROUTE_RECEIPT`` tally of the build each int8 launch compiled:
#: (tile, k bits, v bits, pre-decode requested but fell back, KV splits,
#: P-scale down-move, s8 fresh diagonal) -> launches. The splits, down-move and
#: fresh columns are what an A/B over the TKV_PREFILL_INT8_SPLIT /
#: TKV_PREFILL_INT8_PDOWN / TKV_PREFILL_INT8_FRESH_S8 seams needs to prove each
#: arm ran the arithmetic it claims.
_TILE_RECEIPT: dict[tuple[str, int, int, bool, int, int, bool], int] = {}


def _dump_tile_receipt() -> None:
    import json

    rows = [
        {
            "tile": t,
            "k_bits": k,
            "v_bits": v,
            "predec_fallback": f,
            "num_splits": sp,
            "pdown": pd,
            "fresh_s8": fs,
            "launches": n,
        }
        for (t, k, v, f, sp, pd, fs), n in sorted(_TILE_RECEIPT.items())
    ]
    print("[tkv tile-receipt] " + json.dumps(rows), flush=True)


def _record_tile(
    tile: dict, k_bits: int, v_bits: int, wanted_predec: bool, num_splits: int, fresh_s8: bool
) -> None:
    "Record the launched tile when route receipts are enabled."
    if not launch_flags().prefill_route_receipt:
        return
    predec = bool(int(tile.get("predec", 0)))
    label = "predec" if predec else ("verify" if int(tile.get("vref", 0)) else "default")
    if int(tile.get("ring", 0)):
        label += "+ring"
    pdown = int(scale_policy(tile)["pdown"])
    key = (
        label,
        k_bits,
        v_bits,
        wanted_predec and not predec,
        int(num_splits),
        pdown,
        bool(fresh_s8),
    )
    if not _TILE_RECEIPT:
        import atexit

        atexit.register(_dump_tile_receipt)
    if key not in _TILE_RECEIPT:
        # Named on first launch as well as tallied at exit: a process that
        # hangs in shutdown never runs atexit, and the receipt is the proof.
        print(f"[tkv tile-receipt+] {list(key)}", flush=True)
    _TILE_RECEIPT[key] = _TILE_RECEIPT.get(key, 0) + 1


def served_tile(
    num_splits: int,
    max_seqlen_k_bound: int,
    num_seqs: int = 0,
    flags=None,
    *,
    min_query_len: int = 0,
    requant: bool = False,
    head_dim: int = 0,
    widths: tuple[int, int] = (0, 0),
    min_prefix: int = 0,
) -> dict | None:
    "Select the tile for a served prefill launch."
    batch = _batch(num_seqs, min_query_len, requant, head_dim, widths, min_prefix)
    build = choice.library().build(int(num_splits), int(max_seqlen_k_bound), batch, choice.rules())
    return _build_tile(build, flags)


def _batch(num_seqs, min_query_len, requant, head_dim, widths, min_prefix) -> choice.Batch:
    return choice.Batch(
        int(num_seqs), int(min_query_len), int(min_prefix), int(bool(requant)), int(head_dim),
        int(widths[0]), int(widths[1]),
    )  # fmt: skip


def _build_tile(build: int, flags=None) -> dict | None:
    "The tile of one of ``choice``'s builds."
    over = p_scale_overrides(flags)
    if build == choice.IN_LOOP:
        return over or None
    tile = VERIFY_TILE if build == choice.VERIFY else PREDEC_TILE
    return {**tile, **over} if over else tile


def predec_batch_min_rows(head_dim: int) -> int:
    """Fewest query rows every sequence of a batch has for the batch to take the pre-decoded build
    (:func:`batch_takes_predec`): the crossover against the in-loop build, measured with
    ``benchmarks/int8_prefill_batched_race.py --force`` (``docs/records/predecode-batched.md``)."""
    r = choice.rules()
    return int(r.batch_rows_256 if int(head_dim) == 256 else r.batch_rows)


def batch_takes_predec(
    min_query_len: int,
    requant: bool,
    head_dim: int,
    widths: tuple[int, int] = (0, 0),
    min_prefix: int = 0,
) -> bool:
    "Return whether a batch qualifies for pre-decoding."
    batch = _batch(0, min_query_len, requant, head_dim, widths, min_prefix)
    return bool(choice.library().batch_predecodes(batch, choice.rules()))


def predec_walk_keys(
    block_table: torch.Tensor,
    kv_cache: torch.Tensor,
    max_seqlen_k_bound: int | None,
    fresh_rows: int = 0,
) -> int:
    "Return the per-sequence key extent covered by predecode scratch."
    keys = int(block_table.shape[1]) * int(kv_cache.shape[1]) + int(fresh_rows)
    if max_seqlen_k_bound:
        keys = min(keys, int(max_seqlen_k_bound))
    return max(keys, 1)


def predec_scratch_bytes(
    block_table: torch.Tensor,
    kv_cache: torch.Tensor,
    num_kv_heads: int,
    head_dim: int,
    max_seqlen_k_bound: int | None,
    fresh_rows: int = 0,
) -> int:
    "Return the scratch bytes required for a predecoded walk."
    keys = predec_walk_keys(block_table, kv_cache, max_seqlen_k_bound, fresh_rows)
    return (
        int(block_table.shape[0])
        * predec_tile_keys(keys)
        * predec_bytes_per_key(num_kv_heads, head_dim)
    )


_printed_walk: set[str] = set()


def report_walk(what: str) -> None:
    "Log once when a bounded predecoded walk runs."
    if what not in _printed_walk:
        _printed_walk.add(what)
        logger.debug("[tkv turbo_attn_int8] pre-decode walk %s", what)


_SMS: dict[int, int] = {}
_CAPS: dict[int, tuple[int, int]] = {}


def _capability(device) -> tuple[int, int]:
    "Return the CUDA capability of a device."
    idx = device.index if getattr(device, "index", None) is not None else 0
    cap = _CAPS.get(idx)
    if cap is None:
        cap = _CAPS[idx] = tuple(torch.cuda.get_device_capability(idx))
    return cap


def _sm_count(device) -> int:
    idx = device.index if getattr(device, "index", None) is not None else 0
    n = _SMS.get(idx)
    if n is None:
        n = _SMS[idx] = int(torch.cuda.get_device_properties(idx).multi_processor_count)
    return n


def pick_prefill_splits(
    base_ctas: int,
    key_tiles: int,
    rows: int,
    sm_count: int,
    geometry: dict,
    device,
    unsplit_tile: dict | None = None,
    flags=None,
    max_splits: int = 0,
) -> int:
    """KV splits for a prefill grid of ``base_ctas`` CTAs over ``key_tiles``
    tiles: the count of :func:`pick_prefill_plan`."""
    return pick_prefill_plan(
        base_ctas, key_tiles, rows, sm_count, geometry, device, unsplit_tile, flags, max_splits
    )[0]


def pick_prefill_plan(
    base_ctas: int,
    key_tiles: int,
    rows: int,
    sm_count: int,
    geometry: dict,
    device,
    unsplit_tile: dict | None = None,
    flags=None,
    max_splits: int = 0,
    predec_splits: bool = True,
) -> tuple[int, dict | None]:
    "Choose the split count and tile for a prefill grid."
    if flags is None:
        flags = launch_flags()
    split_tile = in_loop_tile(unsplit_tile, flags)
    grid = choice.Grid(int(base_ctas), int(key_tiles), int(rows), int(sm_count))
    out = (ctypes.c_int64 * 2)()

    def ask(prices):
        return choice.library().plan_splits(
            grid, int(geometry["num_kv_heads"]),
            choice.IN_LOOP if split_tile is unsplit_tile else choice.PREDEC,
            int(predec_splits), prices, float(flags.prefill_int8_split_fidelity), int(max_splits),
            out,
        )  # fmt: skip

    choice.priced(ask, _measure_prices(geometry, device, unsplit_tile, split_tile, flags))
    return out[0], split_tile if out[1] == choice.IN_LOOP else unsplit_tile


def _measure_prices(geometry, device, unsplit_tile, split_tile, flags):
    "Measures a price the chooser asks for (:func:`.choice.priced`)."

    def measure(missing):
        if missing == choice.CROSSOVER:
            return split_build_crossover(geometry, device, unsplit_tile, split_tile, flags)
        tile = split_tile if missing == choice.IN_LOOP_COSTS else unsplit_tile
        return prefill_split_costs(geometry, device, tile)

    return measure


def split_build_crossover(geometry: dict, device, unsplit_tile, split_tile, flags=None):
    """The raced crossover (:func:`.split_build.split_build_crossover`) for a
    single sequence of ``geometry`` on ``device``, each build raced at the
    count this chooser gives it."""
    from tkv.kernels.cuda.prefill import split_build
    from tkv.kernels.cuda.prefill.prefill_split_model import fidelity_splits, split_costs_key

    if flags is None:
        flags = launch_flags()
    dims = dict(tile_m=int(DEFAULT_TILE["tile_m"]), tile_n=int(DEFAULT_TILE["tile_n"]))
    costs_key = split_costs_key(device=device, tile=unsplit_tile, **dims, **geometry)
    g = max(1, int(geometry["num_q_heads"]) // max(1, int(geometry["num_kv_heads"])))
    sms = _sm_count(torch.device(device))

    def count(tile, m_blocks, keys):
        rows = max(1, int(m_blocks) * int(DEFAULT_TILE["tile_m"]) // g)
        base = prefill_grid_ctas(rows, 1, g) * int(geometry["num_kv_heads"])
        tiles = -(-int(keys) // dims["tile_n"])
        costs = prefill_split_costs(geometry, device, tile)
        return fidelity_splits(
            costs, base, tiles, rows, sms, float(flags.prefill_int8_split_fidelity)
        )

    return split_build.split_build_crossover(
        costs_key=costs_key,
        unsplit_tile=unsplit_tile,
        split_tile=split_tile,
        count=count,
        geometry=geometry,
    )


def in_loop_tile(tile: dict | None, flags=None) -> dict | None:
    "Return the in-loop tile corresponding to a selected tile."
    if not tile or not int(tile.get("predec", 0)):
        return tile
    return p_scale_overrides(flags) or None


def prefill_split_costs(geometry: dict, device, unsplit_tile: dict | None):
    "Return measured split costs for the launch tile."
    from tkv.kernels.cuda.prefill.prefill_split_model import split_costs

    dims = dict(tile_m=int(DEFAULT_TILE["tile_m"]), tile_n=int(DEFAULT_TILE["tile_n"]))
    return split_costs(device=device, tile=unsplit_tile, **dims, **geometry)


def prefill_grid_ctas(total_q: int, num_seqs: int, gqa: int) -> int:
    "Return the launch grid's m-block count per KV head."
    return choice.library().grid_m_blocks(int(total_q), int(num_seqs), int(gqa))


def prefill_priced_ctas(total_q: int, num_seqs: int, gqa: int) -> int:
    "Estimate active m-blocks per KV head for split pricing."
    return choice.library().priced_m_blocks(int(total_q), int(num_seqs), int(gqa))


def batch_walk_split_floor(keys: int, num_seqs: int, flags=None) -> int:
    "Return the minimum split count for a batched walk."
    return choice.library().split_floor(int(keys), int(num_seqs), predec_window_keys(flags))


def prefill_num_splits(**kw) -> int:
    "Return the split count for an int8 prefill launch."
    return prefill_split_launch(**kw)[0]


def prefill_split_launch(
    *,
    total_q: int,
    num_seqs: int,
    num_q_heads: int,
    num_kv_heads: int,
    max_seqlen_k: int,
    window_size_left: int | None,
    eligible: bool,
    device,
    head_dim: int = 256,
    k_bit_width: int = 4,
    v_bit_width: int = 4,
    max_splits: int = 0,
    min_query_len: int = 0,
    requant: bool = False,
    in_loop: bool = False,
    widths: tuple[int, int] = (0, 0),
    min_prefix: int = 0,
) -> tuple[int, dict | None]:
    "Choose the split count and tile for an int8 prefill launch."
    unsplit_tile = served_tile(
        1,
        int(max_seqlen_k),
        max(1, int(num_seqs)),
        min_query_len=min_query_len,
        requant=requant,
        head_dim=head_dim,
        widths=widths,
        min_prefix=min_prefix,
    )
    if in_loop:
        unsplit_tile = in_loop_tile(unsplit_tile)
    if not eligible:
        return 1, unsplit_tile
    # The launch's own device says whether a CUDA stream can be capturing;
    # torch.cuda.is_available() would re-read the environment on every call.
    if torch.device(device).type == "cuda" and torch.cuda.is_current_stream_capturing():
        report_split("declined: graph capture (the count would be baked into the graph)")
        return 1, unsplit_tile
    flags = launch_flags()
    flag = flags.prefill_int8_split
    if flag != "auto":
        return int(flag), unsplit_tile
    # ``auto`` depends on the batch (total_q, num_seqs), so a token's prefill
    # output would depend on what it was batched with; it also reaches chain
    # MTP verify launches, which arrive here unsplit. TKV_ACCEPT_INVARIANT
    # promises neither happens, so auto stands down under it. An explicit pin
    # is the operator's own choice and is still honoured.
    if flags.accept_invariant:
        report_split("declined: TKV_ACCEPT_INVARIANT (auto depends on batch shape)")
        return 1, unsplit_tile
    # A split walk is one launch (the carry cannot piece it), so the
    # pre-decode build can run it only when its scratch holds the whole walk.
    predec_splits = predec_scratch_holds(
        max(1, int(num_seqs))
        * predec_tile_keys(max(1, int(max_seqlen_k)))
        * predec_bytes_per_key(num_kv_heads, head_dim),
        device,
    )
    key = (
        int(total_q),
        int(num_seqs),
        int(num_q_heads),
        int(num_kv_heads),
        int(max_seqlen_k),
        None if window_size_left is None else int(window_size_left),
        str(device),
        int(head_dim),
        int(k_bit_width),
        int(v_bit_width),
        int(max_splits),
        predec_splits,
        int(min_query_len),
        bool(requant),
        bool(in_loop),
        tuple(widths),
        int(min_prefix),
    )
    global _SPLIT_MEMO_INPUTS
    inputs = (flags, prefill_split_costs, _sm_count, served_tile)
    with _CACHE_LOCK:
        if _SPLIT_MEMO_INPUTS is None or any(
            a is not b for a, b in zip(inputs, _SPLIT_MEMO_INPUTS, strict=True)
        ):
            _SPLIT_MEMO.clear()
            _SPLIT_MEMO_INPUTS = inputs
        hit = _SPLIT_MEMO.get(key)
    if hit is not None:
        return hit
    plan = _prefill_split_launch_uncached(
        total_q,
        num_seqs,
        num_q_heads,
        num_kv_heads,
        max_seqlen_k,
        window_size_left,
        device,
        head_dim,
        k_bit_width,
        v_bit_width,
        flags,
        unsplit_tile,
        int(max_splits),
        predec_splits,
        _batch(num_seqs, min_query_len, requant, head_dim, widths, min_prefix),
        in_loop,
    )
    with _CACHE_LOCK:
        if len(_SPLIT_MEMO) >= _SPLIT_MEMO_MAX:
            _SPLIT_MEMO.clear()
        _SPLIT_MEMO[key] = plan
    return plan


#: Auto-split plans by launch shape. Every layer of a prefill step presents
#: the same shape, and the choice is a pure function of it and of the inputs
#: named in ``_SPLIT_MEMO_INPUTS`` (the launch-flag snapshot and the pricing
#: functions, whose measured costs are fixed per process), so the wave model
#: is priced once per step rather than per layer. A new snapshot or a replaced
#: pricing function empties it.
_CACHE_LOCK = threading.RLock()
_SPLIT_MEMO: dict[tuple, tuple[int, dict | None]] = {}
_SPLIT_MEMO_INPUTS: tuple | None = None
_SPLIT_MEMO_MAX = 4096


def _prefill_split_launch_uncached(
    total_q,
    num_seqs,
    num_q_heads,
    num_kv_heads,
    max_seqlen_k,
    window_size_left,
    device,
    head_dim,
    k_bit_width,
    v_bit_width,
    flags,
    unsplit_tile,
    max_splits,
    predec_splits,
    batch_shape,
    in_loop,
) -> tuple[int, dict | None]:
    geometry = dict(
        num_q_heads=int(num_q_heads),
        num_kv_heads=int(num_kv_heads),
        head_dim=int(head_dim),
        k_bit_width=int(k_bit_width),
        v_bit_width=int(v_bit_width),
    )
    split_tile = in_loop_tile(unsplit_tile, flags)
    measure = _measure_prices(geometry, device, unsplit_tile, split_tile, flags)

    def choose(max_splits):
        ask, got = (
            choice.SplitAsk(
                batch=batch_shape, total_q=int(total_q), num_q_heads=int(num_q_heads),
                num_kv_heads=int(num_kv_heads), max_keys=int(max_seqlen_k),
                window_left=-1 if window_size_left is None else int(window_size_left),
                sms=_sm_count(device), in_loop=int(in_loop), max_splits=int(max_splits),
                predec_fits=int(predec_splits), window_keys=predec_window_keys(flags),
                budget=float(flags.prefill_int8_split_fidelity),
            ),
            choice.SplitChoice(),
        )  # fmt: skip

        def priced(prices):
            choice.library().splits(ask, prices, choice.rules(), got)
            return got.missing

        choice.priced(priced, measure)
        return got, split_tile if got.build == choice.IN_LOOP else unsplit_tile

    got, tile = choose(max_splits)
    n, batch, keys = got.splits, max(1, int(num_seqs)), got.keys
    shape = (got.grid.base_ctas, got.grid.key_tiles, got.grid.rows, got.grid.sms)
    if max_splits and got.split_floor > max_splits and n == max_splits:
        report_split(
            f"walk floor {got.split_floor} exceeds the split arena's {max_splits} "
            f"(first: s_q={int(total_q)} B={batch} keys<={keys})"
        )
    build = "predec" if tile and int(tile.get("predec", 0)) else "in-loop"
    if max_splits:
        widest, widest_tile = choose(0)
        free = (widest.splits, widest_tile)
        from tkv.kernels.cuda.prefill.split_scratch import (
            split_scratch_capacity,
            split_scratch_unfitted,
        )

        # Said once per device, arena size and phase: a boot's warmups run under
        # the zero-byte floor, serving under the arena the deferred resize fitted.
        unfitted = split_scratch_unfitted(device)
        seen = (str(device), split_scratch_capacity(device), unfitted)
        if free[0] > n and seen not in _REPORTED_BOUND:
            # Not a clamp: ``n`` is the best count that fits, priced. What the
            # bound costs is the modelled time of the two plans, said at INFO --
            # it is a served speed decision, where the clamp it replaces was a
            # warning.
            _REPORTED_BOUND.add(seen)
            logger.info(
                "TKV int8 prefill: the split arena on %s%s bounds the auto-split "
                "(first: s_q=%d B=%d keys<=%d takes %d of the %d it would, %+.1f%% "
                "modelled); every launch takes the best count the arena holds.",
                device,
                " (boot warmup: the zero-byte floor, before the deployment's reservation)"
                if unfitted
                else "",
                int(total_q),
                batch,
                keys,
                n,
                free[0],
                _plan_cost_pct(free, (n, tile), shape, geometry, device),
            )
    if n > 1:
        report_split(
            f"auto splits prefill launches (first: s_q={int(total_q)} B={batch} "
            f"keys<={keys} -> {n}, {build} build)"
        )
    return n, tile


#: (device, arena capacity, unfitted) whose split-arena bound has been reported.
_REPORTED_BOUND: set[tuple[str, int, bool]] = set()


def _plan_cost_pct(a, b, shape, geometry, device) -> float:
    """How much slower plan ``b`` is modelled than plan ``a``, in percent."""
    ta = prefill_split_costs(geometry, device, a[1]).time(a[0], *shape)
    tb = prefill_split_costs(geometry, device, b[1]).time(b[0], *shape)
    return 100.0 * (tb / ta - 1.0) if ta > 0 else 0.0


_printed_split: set[str] = set()


def report_split(what: str) -> None:
    "Log the prefill auto-split decision once per process."
    key = what.split(" (first:")[0]
    if key in _printed_split:
        return
    _printed_split.add(key)
    logger.debug("[tkv turbo_attn_int8] prefill split-KV %s", what)


#: The flat grid serves every batch on the default scale policy.
SERVED_GRIDS = (0,)


def _served_grids(head_dim: int | None, tile: dict) -> tuple[int, ...]:
    """Add a single-sequence grid only where it recovers a measured loss.

    The dense 256-wide ring walk with the V scale in P loses up to 4% on a
    4090 in the flat build, even on its num_seqs == 1 branch. With the scale
    folded into the score the extra build gave no consistent benefit.
    """
    if (
        head_dim == 256
        and tile.get("ring")
        and tile.get("predec")
        and not tile.get("sparse")
        and not tile.get("fresh")
        and not int(tile.get("vfold", _SCALE_DEFAULTS["vfold"]))
    ):
        from tkv.kernels.turbo_attn_decode import build_capabilities

        archs = build_capabilities()
        if archs and _RING_KEEPS_FRESH_ON.issuperset(archs):
            return (0, 1)
    return SERVED_GRIDS


def served_grid(num_seqs: int, head_dim: int | None = None, tile: dict | None = None) -> int:
    """Return the grid a call of this size can launch."""
    return int(num_seqs == 1 and 1 in _served_grids(head_dim, tile or {}))


HEAD_DIMS = (128, 256)
BIT_WIDTHS = (2, 3, 4, 5, 6, 7, 8)
VQ2_BIT_WIDTHS = (2, 3, 4)  # tkv.core.VQ2_SERVABLE_BIT_WIDTHS

_module_cache: dict = {}
# id(centroids) -> (weakref, stamp, luts). Tensors compare elementwise, so
# a WeakKeyDictionary cannot key on them; the weakref pins identity and the
# finaliser drops the entry before the id can be reused. The stamp carries
# the codebook's content revision as well as its width and codec family,
# because the identity is stable across an in-place calibration refresh —
# see :func:`_lut_stamp`.
_lut_cache: dict[int, tuple] = {}
_printed_reasons: set[str] = set()


#: Decode kinds of a side (the kernel's ``NI8_DEC_*``): the lane-private
#: smem LUT, or byte-permute register tables (#1013) with one 1-D table
#: (scalar) or two (a separable vq2 pair table). Widths >= 5 are LUT only.
DEC_LUT, DEC_PRMT, DEC_PRMT2 = 0, 1, 2
_DEC_TAG = {DEC_LUT: "l", DEC_PRMT: "p", DEC_PRMT2: "q"}


#: Widest code the prmt kinds serve by default. A 4- or 8-entry table is
#: one permute per four codes; a 16-entry table is two permutes and a
#: byte-mask select per four codes (a permute reads 8 source bytes), which
#: costs more issue slots than the lane-private LUT's one load per pair
#: — measured, not assumed: the archived int8 soak (``--decode lut`` against
#: the default) is the A/B, and the pull request carries it.
PRMT_MAX_BITS = 3


#: Narrowest scalar width whose pre-decode re-quantizes each row (the .cu's
#: ``RQ_MIN_BITS``, which ``test_turbo_attn_int8_requant`` holds equal). The
#: LUT maps every cell to s8 at one unit set by the outermost centroid; from 7
#: bits the inner cells sit closer than that unit and share codes (the test
#: counts them per width), and at 6 a grid scaled to the row's |max| is still
#: the finer one, so the pre-decode reads the cells as fp32 and quantizes each
#: row at its own |max| instead. At <= 5 bits the searched unit
#: (:func:`best_int8_unit`) lands the cells near integer codes, a row grid only
#: adds rounding, and the LUT path is unchanged.
RQ_MIN_BITS = 6


def requant_side(bit_width: int, vq_mode: bool) -> bool:
    "Return whether this side's predecode requantizes rows."
    return not vq_mode and int(bit_width) >= RQ_MIN_BITS


def default_decode_kind(bit_width: int, vq_mode: bool, *, separable: bool = True) -> int:
    "Return the default decode kind for a codec side."
    if int(bit_width) > PRMT_MAX_BITS:
        return DEC_LUT
    if vq_mode:
        return DEC_PRMT2 if separable else DEC_LUT
    return DEC_PRMT


def served_decode_kinds(bit_width: int, vq_mode: bool) -> tuple[int, ...]:
    "Return the decode kinds available for a served side."
    kinds = {default_decode_kind(bit_width, vq_mode, separable=True)}
    if vq_mode:
        kinds.add(default_decode_kind(bit_width, vq_mode, separable=False))
    return tuple(sorted(kinds))


#: Build-key and module-name words of each relative-bias form past the bare ``relbias``.
_RELBIAS_KEY = {1: (), 2: ("logits",), 3: ("mma",)}


def factors_form() -> int:
    """The build form of a relative bias given as factors and a table: 3 (the product on the fp16 tensor
    cores, pre-decoded build) under ``TKV_PREFILL_INT8_RELBIAS_MMA``, else 1 (the scalar chain)."""
    return 3 if launch_flags().prefill_int8_relbias_mma else 1


def launch_tile(
    tile: dict | None,
    *,
    batch: int,
    ring: bool,
    head_dim: int | None = None,
    softcap: bool = False,
    alibi: bool = False,
    relbias: int = 0,
) -> dict:
    "Resolve the build key for a launch (``relbias``: 0 none, 1 factors and a table, 2 per-distance logits, 3 factors on the tensor cores)."
    t = dict(tile or {})
    if softcap:
        t["softcap"] = 1
    if alibi:
        t["alibi"] = 1
    if relbias:
        t["relbias"] = int(relbias)
    if ring:
        t["ring"] = 1
    if "seqgrid" not in t:
        t["seqgrid"] = served_grid(batch, head_dim, t)
    return t


def predec_fallback_tile(tile: dict) -> dict:
    "Convert a predecode tile to its in-loop fallback."
    t = {k: v for k, v in tile.items() if k not in ("warp_mt", "wide", "codec_only")}
    if "seqgrid" in t:
        t["seqgrid"] = 0
    return {**t, "predec": 0, "stages": DEFAULT_TILE["stages"]}


def _predec_layout(head_dim: int, tile: dict) -> dict:
    "Resolve the predecode layout for a head dimension."
    t = {k: v for k, v in tile.items() if k != "wide"}
    if (
        int(tile.get("wide", 0))
        and int(head_dim) == 128
        and int(tile.get("predec", 0))
        and not int(tile.get("fresh", 0))
        and "warp_mt" not in tile
    ):
        return {**t, **PREDEC_D128_LAYOUT}
    return t


#: Architectures on which the 256-wide pre-decoded build beside a recent ring was timed with and
#: without the bf16 fresh phase (``tests/kernels/test_int8_prefill_ring_form.py`` holds the table).
_RING_KEEPS_FRESH_ON = frozenset({(8, 6), (8, 9)})


def _ring_layout(head_dim: int, tile: dict) -> dict:
    """Keep the unused fresh phase on measured 256-wide pre-decoded builds.

    The phase never runs there, and the output is the same either way, but these walks are slower in the
    build without it. Resolved where the module is named, so a launch, a recorded step and the bake agree. An
    untimed architecture keeps the codec-only build, including when bundled with a timed one.
    """
    if not (int(head_dim) == 256 and int(tile.get("predec", 0)) and int(tile.get("codec_only", 0))):
        return tile
    from tkv.kernels.turbo_attn_decode import build_capabilities

    archs = build_capabilities()
    if not archs or not _RING_KEEPS_FRESH_ON.issuperset(archs):
        return tile
    if not tile.get("ring"):
        # The folded dense walk also benefits without a ring. The
        # sparse and dithered kernels have independent staging constraints.
        if (
            tile.get("sparse")
            or tile.get("fresh")
            or not int(tile.get("vfold", _SCALE_DEFAULTS["vfold"]))
        ):
            return tile
    return {**tile, "codec_only": 0}


def wide_layout_serves(head_dim: int, tile: dict) -> bool:
    "Return whether the wide layout differs from the tile layout."
    return _predec_layout(head_dim, {**tile, "wide": 1}) != _predec_layout(head_dim, tile)


def build_ctas_per_sm(
    head_dim: int, k_bits: int, v_bits: int, tile: dict | None, device, k_dec=None, v_dec=None
) -> int:
    "Return the build's resident CTAs per SM."
    t = dict(DEFAULT_TILE, **(tile or {}))
    k_dec = default_decode_kind(int(k_bits), False, separable=True) if k_dec is None else k_dec
    v_dec = default_decode_kind(int(v_bits), False, separable=True) if v_dec is None else v_dec
    idx = torch.device(device).index
    idx = torch.cuda.current_device() if idx is None else int(idx)
    key = (
        int(head_dim),
        int(k_bits),
        int(v_bits),
        tuple(sorted(t.items())),
        int(k_dec),
        int(v_dec),
        idx,
    )
    hit = _CTAS_PER_SM.get(key)
    if hit is None:
        mod = _module(
            int(head_dim), int(k_bits), int(v_bits), t, k_dec=int(k_dec), v_dec=int(v_dec)
        )
        fn = getattr(mod, "ctas_per_sm", None) or mod.ni8_prefill_ctas_per_sm
        hit = _CTAS_PER_SM[key] = max(1, int(fn(idx)))
    return hit


_CTAS_PER_SM: dict[tuple, int] = {}
#: Wave plans by launch shape; every layer of a step presents the same shape.
_WAVE_MEMO: dict[tuple, object] = {}


def _wave_parts(plan_in: tuple, kv_lo: int, kv_hi: int) -> list[tuple[object, int]]:
    "Return memoized wave-plan parts for a launch piece."
    tile, pin, *rest = plan_in
    dev = rest[-1]
    try:
        key = (tuple(sorted(tile.items())), pin, *rest[:-1], dev.index, kv_lo, kv_hi)
    except TypeError:  # an unhashable tile value: resolve without the memo
        return _wave_parts_uncached(tile, pin, *rest, kv_lo=kv_lo, kv_hi=kv_hi)[0]
    with _CACHE_LOCK:
        hit = _PARTS_MEMO.get(key)
    if hit is None:
        hit, keep = _wave_parts_uncached(tile, pin, *rest, kv_lo=kv_lo, kv_hi=kv_hi)
        if keep:
            with _CACHE_LOCK:
                if len(_PARTS_MEMO) >= _SPLIT_MEMO_MAX:
                    _PARTS_MEMO.clear()
                _PARTS_MEMO[key] = hit
    return hit


_PARTS_MEMO: dict[tuple, list] = {}


def _wave_parts_uncached(
    tile: dict,
    pin: str | None,
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    k_dec: int,
    v_dec: int,
    total_q: int,
    batch: int,
    num_q_heads: int,
    num_kv_heads: int,
    num_splits: int,
    keys: int,
    causal: bool,
    window_left: int,
    device,
    *,
    kv_lo: int = 0,
    kv_hi: int = 0,
) -> tuple[list[tuple[object, int]], bool]:
    "Return the module parts and whether the plan is cacheable."
    from tkv.kernels.cuda.prefill import wave_plan as wp

    def mod(t):
        return _module(head_dim, k_bit_width, v_bit_width, t, k_dec=k_dec, v_dec=v_dec)

    plannable = (
        int(tile.get("predec", 0))
        and not int(tile.get("fresh", 0))
        and "warp_mt" not in tile
        and not int(tile.get("persist", 0))
        and not int(tile.get("pair", 0))
        and not int(tile.get("sparse", 0))
        and int(batch) == 1
        and wide_layout_serves(head_dim, {k: v for k, v in tile.items() if k != "wide"})
    )
    if not plannable or (pin is None and "wide" in tile):
        return [(mod(tile), 0)], True
    narrow_t = {k: v for k, v in tile.items() if k != "wide"}
    wide_t = {**narrow_t, "wide": 1}
    if pin is not None and pin not in wp.PLANS:
        raise ValueError(f"wave_plan is one of {wp.PLANS}, got {pin!r}")
    g = max(1, int(num_q_heads) // max(1, int(num_kv_heads)))
    m_tiles = wp.m_block_tiles(
        total_q=int(total_q),
        gqa=g,
        tile_m=int(DEFAULT_TILE["tile_m"]),
        tile_n=int(DEFAULT_TILE["tile_n"]),
        keys=int(keys),
        causal=bool(causal),
        window_left=int(window_left),
        kv_lo=int(kv_lo),
        kv_hi=int(kv_hi),
        splits=max(1, int(num_splits)),
    )
    m_blocks = len(m_tiles)
    ipm = int(num_kv_heads) * max(1, int(num_splits))
    sms = _sm_count(device)
    if pin is None:
        mkey = (str(device), head_dim, k_bit_width, v_bit_width, num_q_heads, num_kv_heads,
                total_q, ipm, keys, causal, window_left, kv_lo, kv_hi,
                tuple(sorted(narrow_t.items())))  # fmt: skip
        with _CACHE_LOCK:
            plan = _WAVE_MEMO.get(mkey)
        if plan is None:
            plan = _price_wave_plan(
                narrow_t, wide_t, head_dim, k_bit_width, v_bit_width, num_q_heads,
                num_kv_heads, m_tiles, ipm, sms, device, k_dec, v_dec,
            )  # fmt: skip
            if plan is None:
                return [(mod(narrow_t), 0)], False
            with _CACHE_LOCK:
                if len(_WAVE_MEMO) >= _SPLIT_MEMO_MAX:
                    _WAVE_MEMO.clear()
                _WAVE_MEMO[mkey] = plan
    elif pin == wp.COMPOSED:
        k2 = build_ctas_per_sm(head_dim, k_bit_width, v_bit_width, wide_t, device, k_dec, v_dec)
        f = wp.composed_wide_m_blocks(m_blocks, ipm, sms * k2)
        plan = wp.WavePlan(wp.COMPOSED, f) if f else wp.WavePlan(wp.NARROW)
    else:
        plan = wp.WavePlan(pin)
    return [(mod(wide_t if wide else narrow_t), part) for wide, part in plan.parts()], True


def _price_wave_plan(
    narrow_t, wide_t, head_dim, k_bits, v_bits, h_q, h_kv, m_tiles, ipm, sms, device,
    k_dec, v_dec,
):  # fmt: skip
    """:func:`.wave_plan.choose_wave_plan` over both builds' measured costs;
    None when a cost is not measured and cannot be (graph capture)."""
    from tkv.kernels.cuda.prefill import wave_plan as wp
    from tkv.kernels.cuda.prefill.prefill_split_model import split_costs_key, split_costs_seeded

    geometry = dict(
        num_q_heads=int(h_q),
        num_kv_heads=int(h_kv),
        head_dim=int(head_dim),
        k_bit_width=int(k_bits),
        v_bit_width=int(v_bits),
    )
    dims = dict(tile_m=int(DEFAULT_TILE["tile_m"]), tile_n=int(DEFAULT_TILE["tile_n"]))
    if torch.device(device).type == "cuda" and torch.cuda.is_current_stream_capturing():
        for t in (narrow_t, wide_t):
            served_t = {
                k: v
                for k, v in t.items()
                if k not in ("seqgrid", "ring", "softcap", "alibi", "relbias")
            }
            if not split_costs_seeded(
                split_costs_key(device=device, tile=served_t, **dims, **geometry)
            ):
                return None

    # The costs are filed under the served tile (no launch axes), as the split
    # chooser files them; the occupancy is the launch's own build's.
    def served(t):
        return {
            k: v
            for k, v in t.items()
            if k not in ("seqgrid", "ring", "softcap", "alibi", "relbias")
        }

    priced = []
    for t in (narrow_t, wide_t):
        c = prefill_split_costs(geometry, device, served(t))
        k = build_ctas_per_sm(head_dim, k_bits, v_bits, t, device, k_dec, v_dec)
        priced.append(wp.WaveCosts(per_tile=c.per_tile, per_cta=c.per_cta, ctas_per_sm=k))
    plan = wp.choose_wave_plan(
        m_tiles=m_tiles, items_per_mb=ipm, sms=sms, narrow=priced[0], wide=priced[1]
    )
    logger.debug(
        "[tkv turbo_attn_int8] wave plan %s (F=%d) for %d m-blocks x %d, longest %d tiles: %s",
        plan.kind, plan.wide_m_blocks, len(m_tiles), ipm, max(m_tiles, default=0),
        plan.predicted_us,
    )  # fmt: skip
    return plan


def launch_builds(
    k_bits: int,
    v_bits: int,
    vq_k: bool = False,
    vq_v: bool = False,
    *,
    head_dim: int,
    ring: bool = True,
    verify: bool = True,
    softcap: bool = False,
    alibi: bool = False,
    relbias: bool = False,
):
    """Yield ``(tile, k_dec, v_dec)`` of every build a served launch at these widths can select.

    Asked of the launch's own choosers (:func:`served_tile`, :func:`in_loop_tile`,
    :func:`predec_fallback_tile`, :func:`launch_tile`) over the classes they branch on, so a choice
    added there is in this set without being listed. ``ring``: a recent ring is attached;
    ``verify``: a caller-split (speculative verify) launch can be presented.
    """
    # Either side of each chooser's threshold.
    cells = [c for c in choice.rules().cells if c.head_dim]
    min_rows = (
        0,
        *{int(c.rows) for c in cells},
        predec_batch_min_rows(head_dim),
    )
    prefixes = (0, max((int(c.prefix) for c in cells), default=0))
    # A fresh-diagonal launch takes the requantized widths' row rules at every width (int8_served).
    requants = {requant_side(k_bits, vq_k) or requant_side(v_bits, vq_v)}
    if launch_flags().prefill_int8_fresh_s8:
        requants.add(True)
    forms = (factors_form(), 2) if relbias else (0,)
    seen = set()
    for seqs, splits, keys, rows, prefix, requant, ringed, form in itertools.product(
        (1, 2),
        (1, 2) if verify else (1,),
        (VERIFY_TILE_MAX_K, VERIFY_TILE_MAX_K + 1),
        min_rows,
        prefixes,
        requants,
        (False, True) if ring else (False,),
        forms,
    ):
        picked = served_tile(
            splits,
            keys,
            seqs,
            min_query_len=rows,
            requant=requant,
            head_dim=head_dim,
            widths=(int(k_bits), int(v_bits)),
            min_prefix=prefix,
        )
        tiles = [picked, in_loop_tile(picked)]
        if picked and int(picked.get("predec", 0)):
            tiles.append(predec_fallback_tile(picked))
            if not launch_flags().prefill_int8_fresh_s8:
                # A hybrid chunk keeps the bf16 fresh phase a codec-only build compiles out.
                tiles.append({k: v for k, v in picked.items() if k != "codec_only"})
            if seqs == 1 and wide_layout_serves(head_dim, picked):
                tiles.append({**picked, "wide": 1})  # a wave plan's other grid
        for tile in tiles:
            t = dict(
                DEFAULT_TILE,
                **launch_tile(
                    tile,
                    batch=seqs,
                    ring=ringed,
                    head_dim=head_dim,
                    softcap=softcap,
                    alibi=alibi,
                    relbias=form,
                ),
            )
            t = {k: v for k, v in t.items() if v or k in ("seqgrid", *_SCALE_DEFAULTS)}
            for k_dec in served_decode_kinds(k_bits, vq_k):
                for v_dec in served_decode_kinds(v_bits, vq_v):
                    key = (tuple(sorted(t.items())), k_dec, v_dec)
                    if key not in seen:
                        seen.add(key)
                        yield t, k_dec, v_dec


def served_builds(
    k_bits: int,
    v_bits: int,
    vq_k: bool = False,
    vq_v: bool = False,
    *,
    softcap: bool = False,
    alibi: bool = False,
    relbias: bool = False,
    ring: bool | None = None,
    head_dim: int | None = None,
    overrides: dict | None = None,
    sparse: bool = False,
):
    """Yield build keys that served launches may select. ``sparse``: the model's prefill walks the key
    blocks an indexer picks (:mod:`.block_sparse`), whose builds are none of :data:`SERVED_TILES`."""
    mods = {
        **({"softcap": 1} if softcap else {}),
        **({"alibi": 1} if alibi else {}),
    }
    over = dict(overrides or {})
    # A model with the relative bias is served by both forms of its build: the factors form, and the
    # per-distance logits form (a separate instantiation, tkv.rel_logits). The pre-decoded build takes
    # the factors on the tensor cores under the launch's flag.
    for tile in SERVED_TILES:
        if ring is False and tile.get("ring", 0):
            continue
        for seqgrid in _served_grids(head_dim, {**tile, **over}):
            for form in (factors_form() if tile.get("predec") else 1, 2) if relbias else (0,):
                t = {
                    **tile,
                    **mods,
                    **({"relbias": form} if form else {}),
                    **over,
                    "seqgrid": seqgrid,
                }
                for k_dec in served_decode_kinds(k_bits, vq_k):
                    for v_dec in served_decode_kinds(v_bits, vq_v):
                        yield t, k_dec, v_dec
    for tile, seqgrid in itertools.product(walk_tiles() if sparse else (), SERVED_GRIDS):
        for k_dec in served_decode_kinds(k_bits, vq_k):
            for v_dec in served_decode_kinds(v_bits, vq_v):
                yield {**tile, "seqgrid": seqgrid}, k_dec, v_dec


#: ``_module`` results by call arguments. Resolving a module walks the tile's
#: template keys and builds its cache name, which the launch path would
#: otherwise repeat for every layer of every prefill step.
_MODULES: dict[tuple, object] = {}


def _module(
    head_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    tile: dict | None = None,
    k_dec: int = DEC_LUT,
    v_dec: int = DEC_LUT,
    *,
    in_process: bool = False,
    device_only: bool = False,
):
    "Return the compiled module for the requested kernel variant."
    if in_process or device_only:
        return _module_uncached(
            head_dim,
            k_bit_width,
            v_bit_width,
            tile,
            k_dec,
            v_dec,
            in_process=in_process,
            device_only=device_only,
        )
    try:
        memo_key = (
            int(head_dim),
            int(k_bit_width),
            int(v_bit_width),
            tuple(sorted(tile.items())) if tile else (),
            int(k_dec),
            int(v_dec),
        )
        hit = _MODULES.get(memo_key)
    except TypeError:  # an unhashable tile value: resolve without the memo
        memo_key, hit = None, None
    if hit is not None:
        return hit
    mod = _module_uncached(head_dim, k_bit_width, v_bit_width, tile, k_dec, v_dec)
    if memo_key is not None:
        _MODULES[memo_key] = mod
    return mod


def _module_uncached(
    head_dim, k_bit_width, v_bit_width, tile, k_dec, v_dec, *, in_process=False, device_only=False
):
    tile = _ring_layout(head_dim, _predec_layout(head_dim, dict(DEFAULT_TILE, **(tile or {}))))
    ablate = int(tile.get("ablate", 0))  # bench-only bound finding, see the .cu header
    codec_only = int(tile.get("codec_only", 0))  # fresh (bf16) phase compiled out (NI8_CODEC_ONLY)
    profile = int(tile.get("profile", 0))  # bench-only: per-warp clock64 phase accounting
    pair = int(tile.get("pair", 0))  # prototype: two A tiles per warp per B fragment (codec-only)
    pair_qreg = int(tile.get("pair_qreg", 0))  # pair prototype: both Q m-tiles in registers
    pair_ring = int(tile.get("pair_ring", 0))  # pair prototype: cp.async code ring
    persist = int(
        tile.get("persist", 0)
    )  # persistent CTAs, longest-first striding (lever 15; bench axis)
    sched = int(tile.get("sched", 0)) if persist else 0  # 1 = atomic hand-out of the same order
    vref = int(
        tile.get("vref", 0)
    )  # running V-norm bound (1, bench axis) vs the per-sequence pre-pass (0)
    qink = int(
        tile.get("qink", 0)
    )  # Q quantised in the prologue (1, bench axis) vs the side kernel (0)
    # 1 = a per-sequence m-block grid axis (bench axis, and what NI8_PAIR
    # indexes) vs the flat m-block index over the batch (0).
    seqgrid = int(tile.get("seqgrid", 0))
    # 1 = codec tiles decoded once per call by a side kernel and cp.async'd
    # into the ring (NI8_PREDEC); 0 = decoded per m-block through the smem LUT.
    predec = int(tile.get("predec", 0))
    # 1 = codec keys the s8 recent ring holds read from it (NI8_RING).
    ring = int(tile.get("ring", 0))
    # 1 = fresh-quantized input: this forward's bf16 K/V smoothed, rotated and
    # quantised by the pre-decode pass, no cache (NI8_FRESH; turbo_attn_int8_fresh).
    fresh = int(tile.get("fresh", 0))
    # Score modifiers (NI8_SOFTCAP / NI8_ALIBI): build axes taken only by a
    # launch that needs them. Their value (the cap, the slopes) is a launch
    # argument, so every cap shares one build.
    softcap = int(bool(tile.get("softcap", 0)))
    alibi = int(bool(tile.get("alibi", 0)))
    # NI8_RELBIAS: the low-rank relative bias (tkv.rel_bias.RelBias), exclusive with the two above.
    relbias = int(tile.get("relbias", 0))
    if relbias not in (0, 1, 2, 3):
        raise ValueError(
            f"relbias is 0 (none), 1 (factors), 2 (logits) or 3 (factors on the tensor cores), got {relbias}"
        )
    # The tensor-core product is the pre-decoded mainloop's; every other build of a factors launch
    # (in-loop decode, the fallback of a launch with no scratch) is the scalar chain.
    if relbias == 3 and not int(tile.get("predec", 0)):
        relbias = 1
    if relbias and (softcap or alibi or int(tile.get("fresh", 0))):
        raise ValueError("the relative bias build excludes softcap, ALiBi and the fresh build")
    # 16-row m-tiles per warp (NI8_WARP_MT): 2 = a warp owns 32 rows and each
    # K/V fragment feeds both; pre-decoded mainloop only, tile_m stays a
    # multiple of 32 rows per warp.
    warp_mt = int(tile.get("warp_mt", 1))
    if warp_mt not in (1, 2):
        raise ValueError(f"warp_mt is 1 or 2, got {warp_mt}")
    # 1 = the block-sparse walk (NI8_SPARSE, :mod:`.block_sparse`): a codec build, in-loop or
    # pre-decoded, with no score modifier.
    sparse = int(bool(tile.get("sparse", 0)))
    if sparse and (fresh or ring or pair or persist or softcap or alibi or relbias):
        raise ValueError("the block-sparse build is a codec build with no score modifier")
    # The P scale's lift, from the one place its default lives, so the parity
    # emulation reads the same policy this build compiles. See _SCALE_DEFAULTS.
    policy = scale_policy(tile)
    jbound, pdown, vfold = policy["jbound"], policy["pdown"], policy["vfold"]
    phase = int(
        tile.get("phase", 1)
    )  # producer ping-pong phase assignment (1 = subpartition mates opposite)
    lut_copies = int(tile.get("lut_copies", 32))  # smem replication of the byte LUT
    if lut_copies not in (1, 2, 4, 8, 16, 32):
        raise ValueError(f"lut_copies is a power of two in 1..32, got {lut_copies}")
    minb = int(tile.get("minb", 1))  # __launch_bounds__ min blocks per SM
    qsmem = int(tile.get("qsmem", 0))  # Q fragments read from smem at warp_mt 1
    k_dec, v_dec = int(k_dec), int(v_dec)
    if (k_dec and k_bit_width > 4) or (v_dec and v_bit_width > 4):
        raise ValueError("prmt decode serves widths <= 4")
    key = (
        head_dim,
        k_bit_width,
        v_bit_width,
        k_dec,
        v_dec,
        tile["tile_m"],
        tile["tile_n"],
        tile["stages"],
        ablate,
        codec_only,
        profile,
        pair,
        pair_qreg,
        pair_ring,
        phase,
        lut_copies,
        minb,
        qsmem,
        persist,
        sched,
        vref,
        qink,
        jbound,
        pdown,
        vfold,
        seqgrid,
        predec,
        ring,
        *((softcap, alibi) if softcap or alibi else ()),
        *((("relbias", *_RELBIAS_KEY[relbias])) if relbias else ()),
        *(("fresh",) if fresh else ()),
        *((("warp_mt", warp_mt),) if warp_mt != 1 else ()),
        *(("sparse",) if sparse else ()),
    )
    builder, device = compile_kernel, {}
    # The launch pipeline's shared header (_tkv_launch.h) is the in-process
    # build's only include outside this directory; the device-only unit does
    # not read it, so its key does not name that directory.
    includes = [_KERNELS_DIR] if in_process else None
    if device_only:
        from tkv.kernels._devmod import compile_device_kernel as builder
    elif not in_process:
        device = {"device_variant": _bind_prefill}
    return builder(
        **device,
        cu_path=_CU_PATH,
        cpp_header=_CPP_HEADER,
        exported_functions=["ni8_prefill_forward", "ni8_prefill_ctas_per_sm"],
        extra_include_paths=includes,
        cache_name=f"tkv_prefill_turbo_attn_int8_d{head_dim}"
        f"_k{k_bit_width}{_DEC_TAG[k_dec]}v{v_bit_width}{_DEC_TAG[v_dec]}"
        f"_m{tile['tile_m']}_n{tile['tile_n']}_s{tile['stages']}"
        + (f"_a{ablate}" if ablate else "")
        + ("_co" if codec_only else "")
        + ("_prof" if profile else "")
        + ("_pair" if pair else "")
        + ("_qreg" if pair_qreg else "")
        + ("_ring" if pair_ring else "")
        + (f"_ph{phase}" if phase != 1 else "")
        + (f"_lc{lut_copies}" if lut_copies != 32 else "")
        + (f"_mb{minb}" if minb != 1 else "")
        + ("_qsm" if qsmem else "")
        + ("_persist" if persist else "")
        + ("_sched1" if sched else "")
        + ("_vref" if vref else "")
        + ("_qink" if qink else "")
        # The VALUE, not its truthiness: a template parameter's values are
        # different kernels and a shared cache name hands one arm the other's
        # build across processes. Zero emits nothing and every other value
        # names itself WHATEVER the default is, so moving a default re-keys the
        # shipped build -- which is right, because the arithmetic the old
        # directory holds is not the arithmetic that ships.
        + (f"_jb{jbound}" if jbound else "")
        + (f"_pd{pdown}" if pdown else "")
        + (f"_vf{vfold}" if vfold else "")
        + ("_seqgrid" if seqgrid else "")
        + ("_predec" if predec else "")
        + ("_recent" if ring else "")
        + ("_softcap" if softcap else "")
        + ("_alibi" if alibi else "")
        + (("_".join(("", "relbias", *_RELBIAS_KEY[relbias]))) if relbias else "")
        + ("_fresh" if fresh else "")
        + (f"_wm{warp_mt}" if warp_mt != 1 else "")
        + ("_sparse" if sparse else "")
        + "_v7",
        defines={
            "NI8_HEAD_DIM": head_dim,
            "NI8_BW_K": k_bit_width,
            "NI8_BW_V": v_bit_width,
            "NI8_DEC_K": k_dec,
            "NI8_DEC_V": v_dec,
            "NI8_TILE_M": tile["tile_m"],
            "NI8_TILE_N": tile["tile_n"],
            "NI8_STAGES": tile["stages"],
            "NI8_ABLATE": ablate,
            "NI8_CODEC_ONLY": codec_only,
            "NI8_PROFILE": profile,
            "NI8_PAIR": pair,
            "NI8_PAIR_QREG": pair_qreg,
            "NI8_PAIR_RING": pair_ring,
            "NI8_PHASE": phase,
            "NI8_LUT_COPIES": lut_copies,
            "NI8_MINB": minb,
            "NI8_QSMEM": qsmem,
            "NI8_PERSIST": persist,
            "NI8_SCHED": sched,
            "NI8_VREF": vref,
            "NI8_QINK": qink,
            "NI8_JBOUND": jbound,
            "NI8_PDOWN": pdown,
            "NI8_VFOLD": vfold,
            "NI8_SEQGRID": seqgrid,
            "NI8_PREDEC": predec,
            "NI8_RING": ring,
            **({"NI8_SOFTCAP": 1} if softcap else {}),
            **({"NI8_ALIBI": 1} if alibi else {}),
            **({"NI8_RELBIAS": relbias} if relbias else {}),
            **({"NI8_FRESH": 1} if fresh else {}),
            **({"NI8_WARP_MT": warp_mt} if warp_mt != 1 else {}),
            **({"NI8_SPARSE": 1} if sparse else {}),
        },
        cache_dict=_module_cache,
        key=key,
        kernel_label="prefill turbo_attn_int8",
        params_repr=repr(key),
    )


def _bind_prefill(path: str):
    """A prefill fatbin bound to the launch pipeline (tkv/kernels/_devmod.py)."""
    from tkv.kernels import _devmod

    return _devmod.prefill_variant(path)


def _cell_weights(cent: torch.Tensor) -> torch.Tensor:
    """How often each centroid is stored, for values that are Gaussian about zero.

    The codec divides a row by its norm, so how far its values spread follows from the head dim and not
    from the quantiser. It is read off the centroids: at the right spread a fitted centroid is the mean
    of its cell, and the stored values are as large as the values themselves, projected on them.
    """
    c = cent.double()
    order = torch.argsort(c)
    sc = c[order]
    inf = torch.tensor([float("inf")], dtype=c.dtype)
    edges = torch.cat((-inf, (sc[1:] + sc[:-1]) / 2, inf))

    def cells(spread: float) -> tuple[torch.Tensor, torch.Tensor]:
        "Each cell's share of the values, and their mean times that share."
        at = edges / spread
        cdf = 0.5 * (1 + torch.erf(at / 2**0.5))
        density = torch.exp(-0.5 * at * at) / math.tau**0.5
        return cdf[1:] - cdf[:-1], spread * (density[:-1] - density[1:])

    # Too small a spread leaves the centroids larger than the values stored as them, too large a smaller.
    high = float(sc.abs().max()) or 1.0
    low = high * 2.0**-10
    for _ in range(60):
        spread = (low * high) ** 0.5
        share, mean = cells(spread)
        if float((sc * (share * sc - mean)).sum()) > 0:
            low = spread
        else:
            high = spread
    w = torch.empty_like(sc)
    w[order] = cells(high)[0]
    return w.float()


def best_int8_unit(values: torch.Tensor, weights: torch.Tensor, *, steps: int = 4096) -> float:
    "Find the unit minimizing weighted RMS quantization error."
    v = values.detach().double().reshape(-1).cpu().contiguous()
    w = weights.double().reshape(-1).cpu().contiguous()
    # The search is a pure function of these bytes, and a model builds the
    # same table once per layer and per rank, so the answer is keyed by
    # content (the brute force costs ~70-90 ms per call).
    key = (steps, v.numpy().tobytes(), w.numpy().tobytes())
    with _CACHE_LOCK:
        hit = _unit_memo.get(key)
    if hit is not None:
        return hit
    path = _unit_disk_path(key)
    unit = _unit_disk_read(path)
    if unit is None:
        unit = _search_int8_unit(v, w, steps)
        _unit_disk_write(path, unit)
    with _CACHE_LOCK:
        if len(_unit_memo) >= _UNIT_MEMO_MAX:
            _unit_memo.pop(next(iter(_unit_memo)))
        _unit_memo[key] = unit
    return unit


#: Bumped when :func:`_search_int8_unit` changes what it returns for an input,
#: so units a previous search stored are never read back.
_UNIT_SEARCH_VERSION = 1


def _unit_disk_dir():
    "Return the directory used to persist chosen units."
    import pathlib

    from tkv.config import tkv_flags

    root = tkv_flags().cache_dir
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = (
        pathlib.Path(root)
        if root
        else pathlib.Path(xdg) / "tkv"
        if xdg
        else pathlib.Path.home() / ".cache" / "tkv"
    )
    return base / "int8-units"


def _unit_disk_path(key: tuple[int, bytes, bytes]):
    import hashlib

    h = hashlib.sha256(f"v{_UNIT_SEARCH_VERSION}:{key[0]}:".encode())
    h.update(key[1])
    h.update(b"|")
    h.update(key[2])
    return _unit_disk_dir() / f"{h.hexdigest()[:40]}.json"


def _unit_disk_read(path) -> float | None:
    import json

    try:
        return float.fromhex(json.loads(path.read_text(encoding="utf-8"))["unit_hex"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _unit_disk_write(path, unit: float) -> None:
    import json
    import os
    import tempfile

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # Same-directory rename: concurrent ranks see the old file or the new one, never half.
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"unit_hex": float(unit).hex()}, f)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except OSError:
        pass  # a read-only cache root only costs the search next boot


#: ``best_int8_unit`` results by input content; bounded because a calibration
#: sweep can present many distinct tables.
_unit_memo: dict[tuple[int, bytes, bytes], float] = {}
_UNIT_MEMO_MAX = 256


def _search_int8_unit(v: torch.Tensor, w: torch.Tensor, steps: int) -> float:

    amax = float(v.abs().max())
    if amax == 0.0:
        return 1.0
    units = amax / torch.linspace(64.0, 127.0, steps, dtype=torch.float64)
    q = torch.round(v[None, :] / units[:, None]) * units[:, None]
    err = ((q - v[None, :]) ** 2 * w[None, :]).sum(1)
    return float(units[int(err.argmin())])


def build_luts(
    centroids: torch.Tensor, *, vq_mode: bool, bit_width: int
) -> tuple[torch.Tensor, torch.Tensor, float]:
    "Build and return the int8 lookup table for a codec side."
    if bit_width not in BIT_WIDTHS:
        raise ValueError(f"bit width {bit_width} (served: {BIT_WIDTHS})")
    cent = centroids.detach().float().reshape(-1)
    if vq_mode:
        if bit_width not in VQ2_BIT_WIDTHS:
            raise ValueError(f"vq2 bit width {bit_width} (served: {VQ2_BIT_WIDTHS})")
        n = 4**bit_width
        if cent.numel() != 2 * n:
            raise ValueError(
                f"vq2 bit width {bit_width} needs a ({n}, 2) table, got {cent.numel()} values"
            )
        values = cent.view(n, 2)
        uniq = torch.unique(values[:, 0].cpu())
        separable = uniq.numel() == 2**bit_width and torch.equal(
            uniq, torch.unique(values[:, 1].cpu())
        )
        if separable:
            wl = _cell_weights(uniq)
            w0 = wl[torch.searchsorted(uniq, values[:, 0].cpu())]
            w1 = wl[torch.searchsorted(uniq, values[:, 1].cpu())]
            weights = (w0 * w1).reshape(-1, 1).repeat(1, 2)
        else:
            weights = torch.full((n, 2), 1.0 / n)
    else:
        if cent.numel() != 2**bit_width:
            raise ValueError(
                f"scalar bit width {bit_width} needs {2**bit_width} centroids, got {cent.numel()}"
            )
        wl = _cell_weights(cent.cpu())
        if bit_width <= 4:
            n = 2**bit_width
            idx = torch.arange(n * n, device=cent.device)
            lo, hi = idx % n, idx // n  # pair index = lo | hi << bw
            values = torch.stack((cent[lo], cent[hi]), dim=1)
            weights = torch.stack((wl[lo.cpu()], wl[hi.cpu()]), dim=1)
        else:
            values = cent
            weights = wl
    unit = best_int8_unit(values, weights)
    codes = torch.round(values / unit).clamp_(-127, 127).to(torch.int32)
    if values.dim() == 2:
        packed = (codes[:, 0] & 0xFF) | ((codes[:, 1] & 0xFF) << 8)
        packed = torch.where(packed >= 32768, packed - 65536, packed)  # keep the u16 bit pattern
        lut = packed.to(torch.int16).contiguous()
    else:
        lut = codes.to(torch.int8).contiguous()
    return lut, values.contiguous(), unit


def _pack_tab(codes_lo: torch.Tensor, codes_hi: torch.Tensor) -> torch.Tensor:
    "Pack two int8 code tables into the kernel register table."
    words = torch.zeros(8, dtype=torch.int64)
    for half, codes in enumerate((codes_lo, codes_hi)):
        b = (codes.to(torch.int64).cpu() & 0xFF).tolist()
        for i, v in enumerate(b):
            words[4 * half + i // 4] |= v << (8 * (i % 4))
    words = torch.where(words >= 1 << 31, words - (1 << 32), words)
    return words.to(torch.int32)


def build_tab1d(
    centroids: torch.Tensor, *, vq_mode: bool, bit_width: int, unit: float
) -> tuple[torch.Tensor | None, int]:
    "Build the one-dimensional decode table when supported."
    bw = int(bit_width)
    if requant_side(bw, vq_mode):
        cells = centroids.detach().float().reshape(-1) / unit
        return cells.contiguous(), DEC_LUT
    if bw > 4:
        return None, DEC_LUT
    cent = centroids.detach().float().reshape(-1).cpu()
    # (The tables are built for every width <= 4 so a bench can force the
    # prmt kind at 4 bits; the served kind is default_decode_kind's.)
    n = 1 << bw
    if vq_mode:
        pairs = cent.view(n * n, 2).view(n, n, 2)  # [hi_idx, lo_idx, channel]
        lo_tab = pairs[0, :, 0]
        hi_tab = pairs[:, 0, 1]
        if not (
            torch.equal(pairs[:, :, 0], lo_tab.expand(n, n))
            and torch.equal(pairs[:, :, 1], hi_tab.unsqueeze(1).expand(n, n))
        ):
            return None, DEC_LUT
        kind = DEC_PRMT2
    else:
        lo_tab = hi_tab = cent
        kind = DEC_PRMT
    q = lambda t: torch.round(t / unit).clamp_(-127, 127).to(torch.int32)  # noqa: E731
    return _pack_tab(q(lo_tab), q(hi_tab)).to(centroids.device), kind


def _served_kind(bit_width: int, vq_mode: bool, table_kind: int, force: str) -> int:
    "Resolve the decode kind for a launch side."
    if force == "lut" or table_kind == DEC_LUT:
        return DEC_LUT
    if force == "prmt":
        return table_kind
    return default_decode_kind(bit_width, vq_mode, separable=table_kind == DEC_PRMT2)


def _lut_stamp(centroids: torch.Tensor, vq_mode: bool, bit_width: int) -> tuple | None:
    "Return the codebook revision stamp, or None if unavailable."
    try:
        revision = codec_table_revision(centroids, "int8 prefill codebook")
    except RuntimeError:
        return None
    return (vq_mode, bit_width, revision)


def _luts(centroids: torch.Tensor, *, vq_mode: bool, bit_width: int):
    "Return cached lookup tables and decode metadata for a side."
    key = id(centroids)
    stamp = _lut_stamp(centroids, vq_mode, bit_width)
    with _CACHE_LOCK:
        hit = _lut_cache.get(key)
    if stamp is not None and hit is not None and hit[0]() is centroids and hit[1] == stamp:
        return hit[2]
    from tkv.kernels.persistent_pool import persistent_pool

    with persistent_pool():
        lut, values, unit = build_luts(centroids, vq_mode=vq_mode, bit_width=bit_width)
        tab, kind = build_tab1d(centroids, vq_mode=vq_mode, bit_width=bit_width, unit=unit)
    luts = (lut, values, unit, tab, kind)
    if stamp is None:
        # Nothing here may be reused, and an entry that can never be hit is
        # only a table kept alive on the device.
        with _CACHE_LOCK:
            _lut_cache.pop(key, None)
        return luts

    def _evict(_r, k=key):
        with _CACHE_LOCK:
            _lut_cache.pop(k, None)

    with _CACHE_LOCK:
        _lut_cache[key] = (weakref.ref(centroids, _evict), stamp, luts)
    return luts


def kv_cache_layout_reason(
    kv_cache: torch.Tensor, k_packed_dim: int | None = None, v_packed_dim: int | None = None
) -> str | None:
    "Return why the kernel cannot address the cache, or None."
    if kv_cache.dim() != 3:
        return f"kv_cache has {kv_cache.dim()} dims; kernel takes (NB, BS, slot_bytes)"
    nb, bs, row = kv_cache.shape
    s0, s1, s2 = kv_cache.stride()
    if row > 1 and s2 != 1:
        return f"kv_cache bytes within a slot are strided (stride {s2}); kernel reads a slot as one run"
    rs = s1 if bs > 1 else (s0 if nb > 1 else row)
    if rs < row or (nb > 1 and s0 < bs * rs):
        return (
            f"kv_cache pages do not each hold {bs} slots of {rs} bytes "
            f"(strides {tuple(kv_cache.stride())}, sizes {tuple(kv_cache.shape)})"
        )
    if nb > 1 and s0 % 16:
        return f"kv_cache page stride {s0} is not 16-byte aligned"
    if (
        rs % 16
        and k_packed_dim is not None
        and _page_tail_code_stride(kv_cache, k_packed_dim, v_packed_dim)
    ):
        rs = _page_tail_code_stride(kv_cache, k_packed_dim, v_packed_dim)
    if rs % 16 or kv_cache.data_ptr() % 16:
        return (
            f"kv_cache slot row stride {rs} or slot start is not 16-byte aligned "
            "(composite smart-mix slot offsets are sector-padded, so this is a layout nobody serves)"
        )
    return None


def _page_tail_code_stride(kv_cache: torch.Tensor, k_packed_dim: int, v_packed_dim: int) -> int:
    "Return the page-tail code-row stride, or zero."
    from tkv.kernels.cuda_compress_store import layout_of_cache

    for h in (1, 2):
        lay = layout_of_cache(kv_cache, h, k_packed_dim, v_packed_dim)
        if lay["norm_stride"]:
            return int(kv_cache.stride(1)) - lay["norm_stride"]
    return 0


def turbo_attn_int8_unsupported_reason(
    *,
    head_dim: int,
    k_packed_dim: int,
    v_packed_dim: int,
    k_bit_width: int,
    v_bit_width: int,
    causal: bool,
    window_size_left: int | None,
    window_size_right: int | None,
    learnable_sink: torch.Tensor | None,
    ancestor_mask: torch.Tensor | None,
    num_splits: int,
    hybrid: bool,
    q_dtype: torch.dtype,
    lse_out: torch.Tensor | None = None,
    device: torch.device | None = None,
    vq_mode_k: bool = False,
    vq_mode_v: bool = False,
    kv_cache: torch.Tensor | None = None,
    rel_bias: object | None = None,
) -> str | None:
    "Return why the call is unsupported, or None."
    if rel_bias is not None and hybrid and not bool(launch_flags().prefill_int8_fresh_s8):
        return "rel_bias on the hybrid fresh-diagonal build (requires prefill_int8_fresh_s8)"
    if kv_cache is not None:
        why = kv_cache_layout_reason(kv_cache, k_packed_dim, v_packed_dim)
        if why is not None:
            return why
    if head_dim not in HEAD_DIMS:
        return f"head_dim={head_dim} (only {HEAD_DIMS})"
    for side, bw, vq, pd in (
        ("k", k_bit_width, vq_mode_k, k_packed_dim),
        ("v", v_bit_width, vq_mode_v, v_packed_dim),
    ):
        if bw not in BIT_WIDTHS:
            return f"{side} bit width {bw} (served: {BIT_WIDTHS})"
        if vq and bw not in VQ2_BIT_WIDTHS:
            return f"{side} vq2 bit width {bw} (served: {VQ2_BIT_WIDTHS})"
        if pd != head_dim * bw // 8:
            return f"{side} packed dim {pd} (expected {head_dim * bw // 8} for {bw} bits)"
    if q_dtype != torch.bfloat16:
        return f"q dtype {q_dtype}"
    if num_splits > 1 and lse_out is not None:
        return "num_splits > 1 with lse_out (unsupported by design until a served path needs it)"
    if device is not None and device.type == "cuda":
        cap = _capability(device)
        if not prefill_arch_supported(cap[0]):
            return prefill_arch_refusal(cap, "the int8 prefill route")
    return None


def report_fallback(reason: str) -> None:
    "Log each distinct fallback reason once per process."
    if reason in _printed_reasons:
        return
    _printed_reasons.add(reason)
    logger.info("[tkv turbo_attn_int8] fallback to CuTeDSL prefill: %s", reason)


def _check_out(out: torch.Tensor, q: torch.Tensor) -> None:
    "Validate that the output buffer is writable by the kernel."
    if out.shape != q.shape or out.dtype != torch.bfloat16 or out.device != q.device:
        raise ValueError(
            f"out must be {tuple(q.shape)} bf16 on {q.device}, got "
            f"{tuple(out.shape)} {out.dtype} on {out.device}"
        )
    if not out.is_contiguous():
        raise ValueError(f"out must be contiguous, got strides {tuple(out.stride())}")
    lo, hi = out.data_ptr(), out.data_ptr() + out.numel() * out.element_size()
    qlo, qhi = q.data_ptr(), q.data_ptr() + q.numel() * q.element_size()
    if lo < qhi and qlo < hi:
        raise ValueError("out overlaps q; the kernel reads q while it writes out")


def turbo_attn_int8_paged_varlen(
    q: torch.Tensor,
    kv_cache: torch.Tensor,
    block_table: torch.Tensor,
    cu_seqlens_q: torch.Tensor,
    cu_seqlens_k: torch.Tensor,
    *,
    num_kv_heads: int,
    layout: dict,
    k_centroids: torch.Tensor,
    v_centroids: torch.Tensor,
    vq_mode_k: bool,
    vq_mode_v: bool,
    softmax_scale: float | None,
    k_bit_width: int = 4,
    v_bit_width: int = 4,
    lse_out: torch.Tensor | None = None,
    fresh_key: torch.Tensor | None = None,
    fresh_value: torch.Tensor | None = None,
    fresh_cached_len: torch.Tensor | None = None,
    fresh_off: torch.Tensor | None = None,
    causal: bool = True,
    window_size_left: int | None = None,
    window_size_right: int | None = None,
    learnable_sink: torch.Tensor | None = None,
    ancestor_mask: torch.Tensor | None = None,
    num_splits: int = 1,
    tile: dict | None = None,
    prof: torch.Tensor | None = None,
    max_seqlen_k_bound: int | None = None,
    partials: str = "arena",
    predec_window: int | None = None,
    ring=None,
    out: torch.Tensor | None = None,
    softcap: float = 0.0,
    alibi_slopes: torch.Tensor | None = None,
    rel_bias: RelBias | None = None,
    block_sparse: BlockSparseKV | None = None,
) -> torch.Tensor:
    "Run int8 attention on a paged codec cache."
    if partials not in ("arena", "eager"):
        raise ValueError(f"partials must be 'arena' or 'eager', got {partials!r}")
    total_q, num_q_heads, head_dim = q.shape
    if softmax_scale is None:
        softmax_scale = head_dim**-0.5
    softcap = float(softcap or 0.0)
    if softcap < 0.0:
        raise ValueError(f"softcap must be >= 0 (0 = off), got {softcap}")
    if alibi_slopes is not None:
        if alibi_slopes.numel() != num_q_heads:
            raise ValueError(
                f"alibi_slopes has {alibi_slopes.numel()} entries for {num_q_heads} query heads"
            )
        alibi_slopes = alibi_slopes.to(device=q.device, dtype=torch.float32).contiguous()
    rel_bias = prepare_rel_bias(
        rel_bias,
        num_tokens=total_q,
        num_qo_heads=num_q_heads,
        device=q.device,
        fn_name="turbo_attn_int8_paged_varlen",
        allow_logits=True,
    )
    require_rel_bias_alone(rel_bias, softcap, alibi_slopes, "turbo_attn_int8_paged_varlen")
    if rel_bias is not None and (tile or {}).get("fresh"):
        raise ValueError("the fresh-quantized build has no relative-bias build")
    if learnable_sink is not None and learnable_sink.dim() == 2:
        if tuple(learnable_sink.shape) != (total_q, num_q_heads):
            raise ValueError(
                f"per-token learnable_sink must be [total_q={total_q}, H_q={num_q_heads}], "
                f"got {tuple(learnable_sink.shape)}"
            )
    if (softcap or alibi_slopes is not None or rel_bias is not None) and (tile or {}).get("pair"):
        raise ValueError("the pair prototype build applies no softcap, ALiBi or relative bias")
    # A probe arm may pin the wave plan (:mod:`.wave_plan`); it is a launch
    # choice, not a build axis.
    wave_pin = (tile or {}).get("wave_plan")
    if wave_pin is not None:
        tile = {k: v for k, v in tile.items() if k != "wave_plan"}
    if block_sparse is not None:
        reason = block_sparse_unsupported_reason(
            fresh_key=fresh_key, window_size_left=window_size_left,
            window_size_right=window_size_right, ancestor_mask=ancestor_mask, ring=ring,
            softcap=softcap, alibi_slopes=alibi_slopes, rel_bias=rel_bias,
            max_seqlen_k_bound=max_seqlen_k_bound,
        )  # fmt: skip
        if reason is not None:
            raise ValueError(reason)
        if block_sparse.ids.shape[0] < total_q:
            raise ValueError(
                f"block_sparse.ids has {block_sparse.ids.shape[0]} rows for {total_q} q rows"
            )
        tile, wave_pin = sparse_tile(tile, int(max_seqlen_k_bound or 0)), None
    _t = tile or {}
    pair = bool(_t.get("pair", 0))
    # The pair prototype and the bisect builds take the side kernels' scratch;
    # the served build quantises Q and reads the vmax pre-pass.
    need_q = pair or not int(_t.get("qink", 0))
    # Mirrors the kernel's own ``NEED_VMAX``.
    need_vmax = pair or not int(_t.get("vref", 0))
    k_lut, _, k_unit, k_tab, k_dec = _luts(k_centroids, vq_mode=vq_mode_k, bit_width=k_bit_width)
    v_lut, _, v_unit, v_tab, v_dec = _luts(v_centroids, vq_mode=vq_mode_v, bit_width=v_bit_width)
    # The served kind per side; ``tile["decode"]`` = "lut" forces the smem
    # LUT on both sides and "prmt" the register tables wherever a side has
    # them (the A/B), "auto" (default) is the served choice.
    _force = (tile or {}).get("decode", "auto")
    k_dec = _served_kind(k_bit_width, vq_mode_k, k_dec, _force)
    v_dec = _served_kind(v_bit_width, vq_mode_v, v_dec, _force)
    # A LUT side's table is never read (the build checks and loads it only
    # under a prmt kind, or as a row-requantized side's cells), so its
    # placeholder is left uninitialised.
    k_keep = k_dec or requant_side(k_bit_width, vq_mode_k)
    v_keep = v_dec or requant_side(v_bit_width, vq_mode_v)
    if not (k_keep and v_keep):
        _unread = torch.empty(8, dtype=torch.int32, device=q.device)
        k_tab = k_tab if k_keep else _unread
        v_tab = v_tab if v_keep else _unread
    batch = block_table.shape[0]
    # Grid shape is a compile point, not a runtime branch: the cost the flat
    # index would carry at B = 1 is the mainloop's codegen, which no runtime
    # test can undo. An explicit tile["seqgrid"] (the A/B arms) is left alone.
    tile = launch_tile(
        tile,
        batch=batch,
        ring=ring is not None,
        head_dim=head_dim,
        softcap=bool(softcap),
        alibi=alibi_slopes is not None,
        relbias=0 if rel_bias is None else 2 if is_logits_form(rel_bias) else factors_form(),
    )
    # The Q quantiser, the first launch of a call that runs it, zeroes vmax
    # and sets the split / carry LSE to -inf (``Ni8Init`` in the .cu), so
    # those buffers are handed over uninitialised; only a build without the
    # quantiser takes them filled here.
    init_on_host = not need_q
    vmax = torch.empty(
        (batch, num_kv_heads) if need_vmax else (0,), device=q.device, dtype=torch.float32
    )
    if need_vmax and init_on_host:
        vmax.zero_()
    q = q.contiguous()
    if out is None:
        out = torch.empty_like(q)
    else:
        _check_out(out, q)
    # Served builds default qink 0 / vref 0: Q is quantised by
    # ni8_quantize_q_kernel into this scratch, and the V norms are bounded by
    # the vmax pre-pass (or by the pre-decode kernel under NI8_PREDEC). Only
    # non-pair qink / vref builds skip it.
    q_i8 = torch.empty(q.shape if need_q else (0,), device=q.device, dtype=torch.int8)
    q_scale = torch.empty(
        (total_q, num_q_heads) if need_q else (0,), device=q.device, dtype=torch.float32
    )
    num_splits = max(1, int(num_splits))
    # A pooled split (the kernel's ni8_pool_coord) launches num_splits CTAs per
    # slot and reserves the partials the longest sequence of a skewed batch can
    # take; the kernel itself falls back to num_splits per sequence wherever the
    # pool does not apply, inside the same partials.
    pool_splits = 0
    if (
        num_splits > 1
        and batch > 1
        and block_sparse is None
        and learnable_sink is None
        and fresh_key is None
        and (window_size_left is None or int(window_size_left) < 0)
        and (window_size_right is None or int(window_size_right) < 0)
    ):
        from tkv.kernels.cuda.prefill.verify_splits import pool_arena_splits

        arena_splits = pool_arena_splits(
            num_splits, num_seqs=batch, num_kv_heads=num_kv_heads, device=q.device
        )
        if partials == "arena":
            from tkv.kernels.cuda.prefill.split_scratch import prefill_split_bound

            fits = prefill_split_bound(
                num_tokens=total_q, num_heads=num_q_heads, head_dim=head_dim, device=q.device
            )
            arena_splits = min(arena_splits, fits) if fits else arena_splits
        if arena_splits > num_splits:
            pool_splits, num_splits = num_splits, arena_splits
    o_accum = lse_accum = None
    # A split launch folds a learnable sink at the combine, so the mainloop
    # runs sink-free.
    sink_split = None
    if num_splits > 1 and learnable_sink is not None:
        sink_split, learnable_sink = learnable_sink, None
    if num_splits > 1 and partials == "eager":
        o_accum = torch.empty(
            (num_splits, total_q, num_q_heads, head_dim), device=q.device, dtype=torch.float32
        )
        # -inf is the combine's "this split saw no key" marker; a split the
        # grid clip never launches must read as exactly that.
        lse_accum = torch.empty(
            (num_splits, total_q, num_q_heads), device=q.device, dtype=torch.float32
        )
        if init_on_host:
            lse_accum.fill_(float("-inf"))
    elif num_splits > 1:
        from tkv.kernels.cuda.prefill.split_scratch import get_split_scratch

        o_accum, lse_accum = get_split_scratch(
            num_splits=num_splits,
            num_tokens=total_q,
            num_heads=num_q_heads,
            head_dim=head_dim,
            device=q.device,
            fill=init_on_host,
        )
    wl = -1 if window_size_left is None else int(window_size_left)
    wr = -1 if window_size_right is None else int(window_size_right)
    # The pre-decoded build reads its scratch from the arena a served process
    # reserved at boot; no scratch (a wider request than the reservation, or a
    # standalone caller out of memory) takes the in-loop build, same output.
    pd_scratch = None
    walk = 0
    group = batch
    wanted_predec = bool(int(tile.get("predec", 0)))
    # s8 fresh diagonal: the pre-decode kernel quantises the hybrid chunk into
    # its scratch and the mainloop walks every key on the s8 atom. Only the
    # pre-decoded build has the scratch to hold it; every other build keeps
    # the bf16 fresh phase.
    fresh_s8 = (
        fresh_key is not None and wanted_predec and bool(launch_flags().prefill_int8_fresh_s8)
    )
    walk_keys = predec_walk_keys(
        block_table, kv_cache, max_seqlen_k_bound, int(fresh_key.shape[0]) if fresh_s8 else 0
    )
    if block_sparse is not None:
        # The packed selected blocks: at most every whole block of the longest sequence.
        bs = int(block_sparse.block_size)
        walk_keys = -(-int(max_seqlen_k_bound) // bs) * bs
    if wanted_predec:
        capturing = q.device.type == "cuda" and torch.cuda.is_current_stream_capturing()
        rel_extra = (
            int(rel_bias.extent) * 32
            if rel_bias is not None and not is_logits_form(rel_bias)
            else 0
        )
        walk, pd_scratch, group = acquire_predec_scratch(
            keys=walk_keys,
            batch=batch,
            bytes_per_key=predec_bytes_per_key(num_kv_heads, head_dim),
            device=q.device,
            window=predec_window,
            # A split launch past the window takes the in-loop build: each
            # piece's split CTAs walk a sliver of it, and the in-loop split
            # beats the walk there. The carry cannot fold a sink or emit an
            # LSE; a tree mask walks only its trailing keys; and a captured
            # graph would bake every piece of the host's bound into each replay.
            pieceable=num_splits == 1
            and block_sparse is None
            and learnable_sink is None
            and lse_out is None
            and ancestor_mask is None
            and not capturing,
            # Groups partition the rows, so a sink and an LSE output ride
            # along; a tree mask's width is checked against the whole batch.
            groupable=num_splits == 1
            and ancestor_mask is None
            and block_sparse is None
            and not capturing,
            extra_bytes=rel_extra,
        )
        if walk and pd_scratch is not None:
            # The walk's running LSE; its running O lives in out.
            lse_accum = torch.empty((total_q, num_q_heads), device=q.device, dtype=torch.float32)
            if init_on_host:
                lse_accum.fill_(float("-inf"))
        if pd_scratch is None:
            walk = 0
            group = batch
            tile = predec_fallback_tile(tile)
    # A launch that fell back to the in-loop build keeps the bf16 fresh phase.
    fresh_s8 = fresh_s8 and bool(int(tile.get("predec", 0)))
    # A NI8_CODEC_ONLY=1 build compiles out the bf16 fresh phase; whenever a
    # launch genuinely needs it (hybrid with fresh_s8=False, e.g. the
    # TKV_PREFILL_INT8_FRESH_S8=0 ablation seam), route to codec_only=0.
    if fresh_key is not None and not fresh_s8 and int(tile.get("codec_only", 0)):
        tile = {k: v for k, v in tile.items() if k != "codec_only"}
    _record_tile(
        tile,
        int(k_bit_width),
        int(v_bit_width),
        wanted_predec,
        int(pool_splits or num_splits),
        fresh_s8,
    )
    # The launches each grid runs, per walk piece (:func:`_wave_parts`): the
    # call's plan inputs, gathered once.
    plan_in = (
        tile, wave_pin, head_dim, int(k_bit_width), int(v_bit_width), k_dec, v_dec, total_q,
        batch, num_q_heads, num_kv_heads, pool_splits or num_splits, walk_keys, bool(causal),
        -1 if window_size_left is None else int(window_size_left), q.device,
    )  # fmt: skip
    args = dict(
        plan_in=plan_in,
        q=q,
        q_i8=q_i8,
        q_scale=q_scale,
        kv_cache=kv_cache,
        block_table=block_table,
        cu_seqlens_q=cu_seqlens_q,
        cu_seqlens_k=cu_seqlens_k,
        k_lut=k_lut,
        v_lut=v_lut,
        k_tab=k_tab,
        v_tab=v_tab,
        k_unit=k_unit,
        v_unit=v_unit,
        fresh_key=fresh_key,
        fresh_value=fresh_value,
        fresh_cached_len=fresh_cached_len,
        fresh_off=fresh_off,
        out=out,
        lse_out=lse_out,
        num_kv_heads=num_kv_heads,
        layout=layout,
        softmax_scale=softmax_scale,
        causal=causal,
        wl=wl,
        wr=wr,
        learnable_sink=learnable_sink,
        ancestor_mask=ancestor_mask,
        num_splits=num_splits,
        o_accum=o_accum,
        lse_accum=lse_accum,
        prof=prof,
        tile=tile,
        max_seqlen_k_bound=max_seqlen_k_bound,
        pool_splits=pool_splits,
        fresh_s8=fresh_s8,
        ring=ring,
        softcap=softcap,
        alibi_slopes=alibi_slopes,
        rel_bias=rel_bias,
        block_sparse=block_sparse,
    )
    if group < batch:
        _grouped(args, group, walk, walk_keys, vmax, pd_scratch)
    elif not walk:
        _forward(**args, vmax=vmax, pd_scratch=pd_scratch, kv_lo=0, kv_hi=0, carry=0, phases=7)
    else:
        _walk(args, walk, walk_keys, vmax, pd_scratch)
    if num_splits > 1:
        from tkv.kernels.cuda_prefill_split_combine import prefill_split_combine

        # The partials are this launch's own scratch, dead after the merge.
        prefill_split_combine(
            o_accum, lse_accum, out, consume=True,
            sink=None if sink_split is None else sink_split.to(torch.float32),
        )  # fmt: skip
    return out


def _walk(args, walk, walk_keys, vmax, pd_scratch, quantise=True) -> None:
    "Run each bounded predecode walk piece in sequence."
    pieces = walk_pieces(walk_keys, walk)
    report_walk(f"engaged (first: {walk_keys} keys in {len(pieces)} pieces of {walk})")
    for i, (kv_lo, kv_hi) in enumerate(pieces):
        if i:
            vmax.zero_()
        _forward(
            **args, vmax=vmax, pd_scratch=pd_scratch, kv_lo=kv_lo, kv_hi=kv_hi,
            carry=2 if i + 1 == len(pieces) else 1, phases=7 if quantise and not i else 6,
        )  # fmt: skip


#: Per-sequence launch arguments a sequence group takes as row slices.
_PER_SEQ = ("block_table", "fresh_cached_len", "fresh_off")


def _grouped(args, group, walk, walk_keys, vmax, pd_scratch) -> None:
    "Run a batch as groups of predecoded sequence launches."
    batch = int(args["block_table"].shape[0])
    vmax.zero_()
    report_walk(f"grouped (first: {batch} sequences in groups of {group})")
    for s0 in range(0, batch, group):
        s1 = min(batch, s0 + group)
        sub = dict(args)
        for name in _PER_SEQ:
            if sub[name] is not None:
                sub[name] = sub[name][s0:s1]
        sub["cu_seqlens_q"] = args["cu_seqlens_q"][s0 : s1 + 1]
        sub["cu_seqlens_k"] = args["cu_seqlens_k"][s0 : s1 + 1]
        sub_vmax = vmax[s0:s1]
        if walk:
            _walk(sub, walk, walk_keys, sub_vmax, pd_scratch, quantise=not s0)
        else:
            _forward(
                **sub, vmax=sub_vmax, pd_scratch=pd_scratch, kv_lo=0, kv_hi=0, carry=0,
                phases=6 if s0 else 7,
            )  # fmt: skip


def _forward(
    *,
    plan_in,
    q,
    q_i8,
    q_scale,
    kv_cache,
    block_table,
    cu_seqlens_q,
    cu_seqlens_k,
    k_lut,
    v_lut,
    k_tab,
    v_tab,
    k_unit,
    v_unit,
    vmax,
    fresh_key,
    fresh_value,
    fresh_cached_len,
    fresh_off,
    out,
    lse_out,
    num_kv_heads,
    layout,
    softmax_scale,
    causal,
    wl,
    wr,
    learnable_sink,
    ancestor_mask,
    num_splits,
    o_accum,
    lse_accum,
    prof,
    tile,
    max_seqlen_k_bound,
    pd_scratch,
    fresh_s8,
    kv_lo,
    kv_hi,
    carry,
    phases,
    ring=None,
    softcap=0.0,
    alibi_slopes=None,
    rel_bias=None,
    pool_splits=0,
    block_sparse=None,
) -> None:
    "Launch the prefill kernel once per grid part of the call."
    parts = _wave_parts(plan_in, int(kv_lo), int(kv_hi))
    for i, (mod, mb_part) in enumerate(parts):
        if i:
            phases &= 4
        mod.ni8_prefill_forward(
            q,
            q_i8,
            q_scale,
            kv_cache,
            _row_strided(block_table),
            cu_seqlens_q,
            cu_seqlens_k,
            k_lut,
            v_lut,
            k_tab,
            v_tab,
            float(k_unit),
            float(v_unit),
            vmax,
            fresh_key.contiguous() if fresh_key is not None else None,
            fresh_value.contiguous() if fresh_value is not None else None,
            fresh_cached_len,
            fresh_off,
            out,
            lse_out,
            num_kv_heads,
            layout["k_packed_off"],
            layout["v_packed_off"],
            layout["k_norm_off"],
            layout["v_norm_off"],
            float(softmax_scale),
            bool(causal),
            wl,
            wr,
            learnable_sink.contiguous().float() if learnable_sink is not None else None,
            tree_mask_3d(ancestor_mask.to(torch.int32), int(cu_seqlens_q.shape[0]) - 1)
            if ancestor_mask is not None
            else None,
            num_splits,
            o_accum,
            lse_accum,
            prof,
            # NI8_SCHED 1: the persistent grid's next-item counter, zeroed per launch.
            torch.zeros(1, dtype=torch.int32, device=q.device)
            if (tile or {}).get("persist") and (tile or {}).get("sched")
            else None,
            # Split-KV grid clip: splits past this many keys walk nothing.
            int(max_seqlen_k_bound) if max_seqlen_k_bound else 0,
            pd_scratch,
            fresh_s8,
            int(kv_lo),
            int(kv_hi),
            int(carry),
            int(phases),
            *_ring_args(ring, int(block_table.shape[0])),
            float(softcap),
            alibi_slopes,
            rel_bias.factors if rel_bias is not None else None,
            rel_bias.table if rel_bias is not None else None,
            None,  # norm_q / norm_k / norm_eps / rope_cos / rope_sin: the fresh build's QK prologue
            None,
            0.0,
            None,
            None,
            int(mb_part),
            int(pool_splits),
            block_sparse.ids if block_sparse is not None else None,
            int(block_sparse.block_size) if block_sparse is not None else 0,
        )


def _row_strided(block_table: torch.Tensor) -> torch.Tensor:
    "Return the block table in a kernel-readable layout."
    b, pages = block_table.shape
    if block_table.stride(1) == 1 and (b <= 1 or block_table.stride(0) >= pages):
        return block_table
    return block_table.contiguous()


def _ring_args(ring, batch: int) -> tuple:
    "Return the kernel arguments for a ring layer."
    if ring is None:
        return (None, None, None, 0, 1, None)
    r = ring.ring
    idx = torch.empty(batch * int(r.w), dtype=torch.int32, device=ring.q.device)
    return (ring.q, ring.s, r.tag, int(r.w), int(r.entries), idx)
