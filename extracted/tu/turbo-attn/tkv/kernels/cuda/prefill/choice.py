# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""The prefills' launch choices, called from Python (``_prefill_choice.h``, ``_stored_choice.h``).

The choice exists once, in C++, for the native runner and for the Python launcher. Where a card is
present it is part of the launch pipelines' module, which an image bakes; elsewhere the host
compiler builds the same header as a library of its own.
"""

from __future__ import annotations

import ctypes
import functools
import hashlib
import os
import shutil
import subprocess
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_HEADERS = ("_prefill_choice.h", "_stored_choice.h", "_prefill_choice_c.h")

IN_LOOP, VERIFY, PREDEC, PREDEC_WIDE = 0, 1, 2, 3
IN_LOOP_COSTS, PREDEC_COSTS, CROSSOVER = 1, 2, 3
NARROW, WIDE, COMPOSED = 0, 1, 2
RUNGS = 5

_i64, _f64 = ctypes.c_int64, ctypes.c_double


def _struct(name: str, ints: str = "", floats: str = "", fields=None):
    fields = fields or [(f, _f64) for f in floats.split()] + [(f, _i64) for f in ints.split()]
    return type(name, (ctypes.Structure,), {"_fields_": fields})


Costs = _struct("Costs", "known", "per_tile per_cta per_partial_row per_launch per_launch_tile")
Grid = _struct("Grid", "base_ctas key_tiles rows sms")
Crossover = _struct(
    "Crossover",
    fields=[("keys", _i64 * RUNGS), ("m_blocks", _i64 * RUNGS), ("rungs", _i64), ("known", _i64)],
)
Prices = _struct(
    "Prices",
    fields=[("in_loop", Costs), ("predec", Costs), ("crossover", Crossover)],
)
Batch = _struct("Batch", "num_seqs min_rows min_prefix requant head_dim k_bits v_bits")
SplitAsk = _struct(
    "SplitAsk",
    fields=[("batch", Batch)]
    + [
        (f, _i64)
        for f in (
            "total_q num_q_heads num_kv_heads max_keys window_left sms in_loop max_splits "
            "predec_fits window_keys"
        ).split()
    ]
    + [("budget", _f64)],
)
SplitChoice = _struct(
    "SplitChoice",
    fields=[(f, _i64) for f in "splits build missing keys split_floor".split()] + [("grid", Grid)],
)
Run = _struct("Run", "s0 s1 flag")
WalkAsk = _struct(
    "WalkAsk",
    "keys batch key_bytes window pieceable groupable extra_bytes capacity widened_window",
)
WalkPlan = _struct("WalkPlan", "window group bytes wanted")
WaveCosts = _struct("WaveCosts", "ctas_per_sm", "per_tile per_cta")
WavePlan = _struct("WavePlan", fields=[("kind", _i64), ("wide_m_blocks", _i64), ("us", _f64 * 3)])
Walk = _struct("Walk", "total_q gqa keys causal window_left kv_lo kv_hi splits tile_m tile_n")
SparseAsk = _struct(
    "SparseAsk",
    "total_q num_q_heads num_kv_heads walk_keys sms tile_m tile_n ctas_per_sm max_splits max_keys",
)
PrefixCell = _struct("PrefixCell", "head_dim k_bits v_bits rows prefix")
#: The measured thresholds; ``_prefill_choice.h`` says what each one is for.
Rules = _struct(
    "Rules",
    fields=[
        (f, _i64)
        for f in (
            "batch_rows_256 batch_rows cut_rows cut_keys cut_rows_fresh_256 cut_rows_fresh "
            "route_work route_work_beside_chunks route_chunk_work"
        ).split()
    ]
    + [("cells", PrefixCell * 12)],
)
ScratchAsk = _struct(
    "ScratchAsk",
    "rows seqs keys splits num_q_heads num_kv_heads head_dim partials key_bytes pinned_splits "
    "ring_w sms align",
)
StoredPrice = _struct("StoredPrice", "slots known", "launch alone shared start empty")
StoredPrices = _struct(
    "StoredPrices",
    fields=[("plain", StoredPrice), ("in_loop", StoredPrice)]
    + [(f, _f64) for f in "merge_launch merge_row".split()]
    + [("merge_live", _f64 * 4)]
    + [(f, _f64) for f in "merge_step decode_launch decode_key".split()],
)
StoredAsk = _struct(
    "StoredAsk",
    "seqs num_q_heads num_kv_heads key_tile window_left causal sms all_own whole room_keys room_rows "
    "pinned",
)
StoredChoice = _struct(
    "StoredChoice", fields=[(f, _i64) for f in "form splits pieces parts".split()] + [("us", _f64)]
)
Piece = _struct("Piece", "first count")
StoredExtent = _struct(
    "StoredExtent",
    "rows seqs keys num_q_heads num_kv_heads head_dim key_tile room_keys room_rows pinned align",
)
_STRUCTS = (
    Costs, Grid, Crossover, Prices, Batch, SplitAsk, SplitChoice, Run, WalkAsk, WalkPlan,
    WaveCosts, WavePlan, Walk, SparseAsk, Rules, ScratchAsk, StoredPrices, StoredAsk, StoredChoice, Piece,
    StoredExtent,
)  # fmt: skip

_p = ctypes.POINTER
_SIGNATURES = {
    "sizes": (_i64, _p(_i64), _i64),
    "constants": (_i64, _p(_i64), _i64),
    "rules": (None, _p(Rules)),
    "floor": (_f64, _p(Costs), _p(Grid)),
    "crossover": (_i64, _p(Crossover), _i64, _i64),
    "walk_keys": (_i64, _i64, _i64, _i64),
    "min_prefix": (_i64, _p(_i64), _p(_i64), _i64, _i64),
    "tile_keys": (_i64, _i64),
    "key_bytes": (_i64, _i64, _i64),
    "pieces": (_i64, _i64, _i64),
    "piece": (None, _i64, _i64, _i64, _p(_i64)),
    "makespan": (_f64, _p(_i64), _i64, _i64, _i64, _p(WaveCosts)),
    "time": (_f64, _p(Costs), _i64, _p(Grid)),
    "fastest_splits": (_i64, _p(Costs), _p(Grid), _p(Costs), _i64, _p(_f64)),
    "fidelity_splits": (_i64, _p(Costs), _p(Grid), _f64, _p(Costs), _i64),
    "batch_predecodes": (_i64, _p(Batch), _p(Rules)),
    "build": (_i64, _i64, _i64, _p(Batch), _p(Rules)),
    "grid_m_blocks": (_i64, _i64, _i64, _i64),
    "priced_m_blocks": (_i64, _i64, _i64, _i64),
    "split_floor": (_i64, _i64, _i64, _i64),
    "plan_splits": (_i64, _p(Grid), _i64, _i64, _i64, _p(Prices), _f64, _i64, _p(_i64)),
    "splits": (None, _p(SplitAsk), _p(Prices), _p(Rules), _p(SplitChoice)),
    "scratch_bytes": (_i64, _p(ScratchAsk)),
    "pooled_partials": (_i64, _i64, _i64, _i64, _i64),
    "mixed_runs": (_i64, _p(_i64), _p(_i64), _i64, _i64, _i64, _p(Rules), _p(Run)),
    "decode_runs": (_i64, _p(_i64), _p(_i64), _i64, _i64, _p(Rules), _p(Run)),
    "walk": (None, _p(WalkAsk), _p(WalkPlan)),
    "m_block_tiles": (_i64, _p(Walk), _p(_i64), _i64),
    "composed_wide_m_blocks": (_i64, _i64, _i64, _i64),
    "waves": (
        None,
        _p(_i64),
        _i64,
        _i64,
        _i64,
        _p(WaveCosts),
        _p(WaveCosts),
        _p(WavePlan),
    ),  # fmt: skip
    "sparse_splits": (_i64, _p(SparseAsk)),
    "stored": (
        None,
        _p(StoredAsk),
        _p(StoredPrices),
        _p(_i64),
        _p(_i64),
        _p(StoredChoice),
    ),  # fmt: skip
    "stored_time": (
        _f64,
        _p(StoredAsk),
        _p(StoredPrices),
        _p(_i64),
        _p(_i64),
        _i64,
        _i64,
        _p(StoredChoice),
    ),  # fmt: skip
    "first_round": (None, _i64, _i64, _p(_i64)),
    "stored_scratch": (_i64, _p(StoredExtent)),
    "stored_pieces": (_i64, _p(_i64), _i64, _i64, _p(Piece), _i64),
}


class _Library:
    "The entry points, by name."

    def __init__(self, path: str) -> None:
        self.path = path
        dll = ctypes.CDLL(path)
        for name, (result, *args) in _SIGNATURES.items():
            fn = getattr(dll, f"tkv_choice_{name}")
            fn.restype, fn.argtypes = result, args
            setattr(self, name, fn)
        sizes = (_i64 * len(_STRUCTS))()
        count = self.sizes(sizes, len(_STRUCTS))
        want = [ctypes.sizeof(s) for s in _STRUCTS]
        if count != len(_STRUCTS) or list(sizes) != want:
            raise RuntimeError(f"{path}: struct sizes {list(sizes)}, choice.py declares {want}")
        # Tiles and arenas are Python's to describe, so it states these too.
        from tkv.kernels.cuda.prefill import predec_scratch, turbo_attn_int8, verify_splits

        ours = [
            turbo_attn_int8.DEFAULT_TILE["tile_m"],
            turbo_attn_int8.DEFAULT_TILE["tile_n"],
            turbo_attn_int8.VERIFY_TILE_MAX_K,
            verify_splits.MTP_PREFILL_SPLITS_MAX,
            predec_scratch.PREDEC_WINDOW_BASE,
        ]
        values = (_i64 * len(ours))()
        if self.constants(values, len(ours)) != len(ours) or list(values) != ours:
            raise RuntimeError(f"{path}: constants {list(values)}, Python states {ours}")


def _host_library() -> str:
    "The header built by the host compiler, in the user's cache under its content's name."
    sources = [open(os.path.join(_HERE, h), "rb").read() for h in _HEADERS]
    compiler = os.environ.get("CXX") or shutil.which("g++") or shutil.which("c++")
    if not compiler:
        raise RuntimeError(
            "the int8 prefill's launch choice needs a C++ compiler where there is no card"
        )
    flags = ["-std=c++17", "-O2", "-ffp-contract=off", "-fPIC", "-shared"]
    key = hashlib.sha256(b"\0".join([*sources, compiler.encode(), *map(str.encode, flags)]))
    root = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    directory = os.path.join(root, "tkv", "host")
    path = os.path.join(directory, f"prefill_choice-{key.hexdigest()[:16]}.so")
    if not os.path.exists(path):
        os.makedirs(directory, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            built = os.path.join(tmp, "choice.so")
            unit = ["-x", "c++", os.path.join(_HERE, _HEADERS[-1])]
            subprocess.run([compiler, *flags, *unit, "-o", built], check=True)
            os.replace(built, path)
    return path


@functools.cache
def library() -> _Library:
    import torch

    if torch.cuda.is_available():
        from tkv.kernels import _devmod

        return _Library(_devmod.launch_host().__file__)
    return _Library(_host_library())


@functools.cache
def rules() -> Rules:
    "The thresholds this process launches by. A race that measures one sets its field."
    out = Rules()
    library().rules(out)
    return out


def int64s(values) -> ctypes.Array:
    values = [int(v) for v in values]
    return (_i64 * len(values))(*values)


@functools.lru_cache(maxsize=1024)
def costs(c) -> Costs:
    "``c``'s prices (a ``SplitCosts``), or the mark that they are not measured."
    if c is None:
        return Costs()
    return Costs(c.per_tile, c.per_cta, c.per_partial_row, c.per_launch, c.per_launch_tile, 1)


def crossover(rungs) -> Crossover:
    out = Crossover(known=int(rungs is not None), rungs=len(rungs or ()))
    if out.rungs > RUNGS:
        raise ValueError(f"a crossover has at most {RUNGS} rungs, got {out.rungs}")
    for i, (keys, m_blocks) in enumerate(rungs or ()):
        out.keys[i], out.m_blocks[i] = int(keys), int(m_blocks)
    return out


def priced(ask, measure) -> None:
    """Call ``ask(prices)`` until it names no missing price, measuring each it names.

    ``measure`` gives the value by the ``*_COSTS`` / ``CROSSOVER`` code: a price costs launches, so
    only one that decides something is taken."""
    prices, asked = Prices(), set()
    while missing := ask(prices):
        if missing in asked:
            raise RuntimeError(f"price {missing} was given and is asked for again")
        asked.add(missing)
        value = measure(missing)
        if missing == CROSSOVER:
            prices.crossover = crossover(value)
        elif missing == IN_LOOP_COSTS:
            prices.in_loop = costs(value)
        else:
            prices.predec = costs(value)


def runs(fn: str, q_lens, kv_lens, *args) -> list[tuple[int, int, bool]] | None:
    "The runs ``fn`` cuts a step into, or None when one launch serves it."
    n = len(q_lens)
    out = (Run * n)()
    count = getattr(library(), fn)(int64s(q_lens), int64s(kv_lens[:n]), n, *args, rules(), out)
    return [(r.s0, r.s1, bool(r.flag)) for r in out[:count]] or None


def first_round(blocks: int, sms: int) -> list[list[int]]:
    "The blocks of a launch each SM starts with, where two of them fit on one."
    out = (_i64 * (2 * sms))()
    library().first_round(int(blocks), int(sms), out)
    return [[b for b in out[i : i + 2] if b >= 0] for i in range(0, 2 * sms, 2) if out[i] >= 0]
