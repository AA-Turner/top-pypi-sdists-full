# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Utilities for selecting, publishing, and caching verify split tables."

from __future__ import annotations

import contextlib
import json
import logging
import statistics
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from tkv.runtime import _autotune_cache
from tkv.runtime._autotune_cache import _stream_capturing, _tkv_version
from tkv.runtime._autotune_io import _atomic_write_text, _fingerprint_sha8

logger = logging.getLogger(__name__)

#: Prefix a boot log is grepped for to answer "which source chose the
#: verify split" — the sibling of ``[TKV mtp-splits]`` for the decode kernel.
VERIFY_PICK_MARKER = "[TKV verify-splits]"


#: Spacing of the context rungs: the top rung is the served maximum and
#: every rung below is this factor shorter, down to the one-page floor.
#: Measured, not chosen: against an 11-rung 2x reference on both codec
#: families (experiment/verify-prefill-cost-20260905, ``dense/``), 4x
#: spacing reproduces every pick with zero excess regret, 8x or coarser
#: costs up to 24 us per layer on the near-tie batches, and 2x buys
#: nothing. A cell's cost is linear in its context, so the sum of a 4x
#: ladder is about 1.33x the top rung alone.
_LADDER_FACTOR = 4

#: Loader kinds the verify launch can run on. Part of the key: the raw bf16
#: slab and the packed codec read different bytes per token for the same
#: head geometry, so their optima differ.
LOADER_TKV = "tkv"
LOADER_BYPASS = "bypass"

#: Kernels a verify launch of one loader kind can run on. Part of the key
#: too: the codec loader dispatches the CuTeDSL mainloop or, behind
#: ``TKV_PREFILL_INT8``, the turbo_attn_int8 kernel (turbo-attn #1011),
#: and the two tile the packed rows and walk the KV differently, so one
#: split count measured for the other is a wrong pick served silently.
ROUTE_CUTEDSL = "cutedsl"
ROUTE_TURBO_ATTN_INT8 = "turbo_attn_int8"
ROUTE_BF16 = "bf16"

_VERIFY_TABLE_VERSION = 2

#: Name of the rule :func:`select_robust` applies. Part of the record's
#: fingerprint: a rule change is a different table for the same timings,
#: and a cached record must miss rather than serve the old picks.
SELECTION_RULE = "worst-absolute-regret-us+incumbent-margin"

#: Fraction of the larger cell in a comparison that a challenger's worst-regret
#: gain must clear, in every round, to displace the incumbent. A worst regret is
#: a difference of two cells timed apart, so its error scales with the cell, not
#: with the regret; a gain inside that error is a verdict the draw decides. The
#: same 2% as arbi-serve's route race (``gemv_route_decide.ROUTE_MARGIN``).
SELECTION_MARGIN = 0.02


class VerifyShape(NamedTuple):
    "Key describing the geometry and route of a verify launch."

    loader: str
    route: str
    num_kv_heads: int
    gqa_ratio: int
    head_dim: int
    block_m: int
    k_bw: int
    v_bw: int
    vq_k: bool
    vq_v: bool
    sliding_window: int
    tile_m: int
    device_index: int
    #: The recent-ring build the launch reads (:func:`ring_key`), ``""`` for
    #: none. The ring adds a lookup to a sequence's last tiles, so a split
    #: timed without it is not the ring build's split. Left out of the
    #: fingerprint when empty, so a ring-less table keeps the key it had.
    ring: str = ""

    def codec_layout(self, page_size: int) -> dict:
        """Return the slot layout used to size and populate a timed codec cache."""
        from tkv.kernels.cuda_compress_store import fused_cs_layout

        return fused_cs_layout(
            self.num_kv_heads,
            (self.head_dim * self.k_bw + 7) // 8,
            (self.head_dim * self.v_bw + 7) // 8,
            page_size=page_size,
        )

    @classmethod
    def for_codec(
        cls,
        *,
        num_kv_heads: int,
        num_q_heads: int,
        head_dim: int,
        block_m: int,
        k_bw: int,
        v_bw: int,
        vq_k: bool,
        vq_v: bool,
        sliding_window: int,
        tile_m: int,
        device,
        ring=None,
    ) -> VerifyShape:
        return cls(
            LOADER_TKV,
            codec_verify_route(
                head_dim=int(head_dim),
                k_bw=int(k_bw),
                v_bw=int(v_bw),
                vq_k=bool(vq_k),
                vq_v=bool(vq_v),
                device=device,
            ),
            int(num_kv_heads),
            max(1, int(num_q_heads) // max(1, int(num_kv_heads))),
            int(head_dim),
            int(block_m),
            int(k_bw),
            int(v_bw),
            bool(vq_k),
            bool(vq_v),
            int(sliding_window or 0),
            int(tile_m),
            _device_index(device),
            ring_key(ring),
        )

    @classmethod
    def for_bypass(
        cls,
        *,
        num_kv_heads: int,
        num_q_heads: int,
        head_dim: int,
        block_m: int,
        sliding_window: int,
        tile_m: int,
        device,
    ) -> VerifyShape:
        return cls(
            LOADER_BYPASS,
            ROUTE_BF16,
            int(num_kv_heads),
            max(1, int(num_q_heads) // max(1, int(num_kv_heads))),
            int(head_dim),
            int(block_m),
            16,
            16,
            False,
            False,
            int(sliding_window or 0),
            int(tile_m),
            _device_index(device),
        )


def ring_key(ring) -> str:
    "Return the key for a recent-ring build, or an empty string when absent."
    if ring is None or ring == "":
        return ""
    if isinstance(ring, str):
        return ring
    return f"w{int(getattr(ring, 'ring', ring).w)}"


def parse_ring_key(key: str) -> int | None:
    """The window of a :func:`ring_key`, or None for ``""``."""
    return int(key[1:]) if key else None


def _shape_fields(shape: VerifyShape) -> tuple:
    "Return the shape fields included in its fingerprint."
    return tuple(shape) if shape.ring else tuple(shape)[:-1]


def _device_index(device) -> int:
    idx = getattr(device, "index", None)
    return int(idx) if idx is not None else 0


def codec_verify_route(
    *, head_dim: int, k_bw: int, v_bw: int, vq_k: bool, vq_v: bool, device
) -> str:
    "Return the kernel route used for codec verification."
    from tkv.config import tkv_flags

    if not tkv_flags().prefill_int8:
        return ROUTE_CUTEDSL
    import torch

    from tkv.kernels.cuda.prefill.turbo_attn_int8 import turbo_attn_int8_unsupported_reason

    dev = torch.device(device) if device is not None else None
    if dev is not None and dev.type != "cuda":
        dev = None
    why = turbo_attn_int8_unsupported_reason(
        head_dim=int(head_dim),
        k_packed_dim=int(head_dim) * int(k_bw) // 8,
        v_packed_dim=int(head_dim) * int(v_bw) // 8,
        k_bit_width=int(k_bw),
        v_bit_width=int(v_bw),
        causal=True,
        window_size_left=None,
        window_size_right=None,
        learnable_sink=None,
        ancestor_mask=None,
        num_splits=2,
        hybrid=False,
        q_dtype=torch.bfloat16,
        lse_out=None,
        device=dev,
        vq_mode_k=bool(vq_k),
        vq_mode_v=bool(vq_v),
    )
    return ROUTE_CUTEDSL if why else ROUTE_TURBO_ATTN_INT8


# ── Scenario ladder ────────────────────────────────────────────────────


def context_ladder(max_context_len: int, page_size: int, block_m: int) -> tuple[int, ...]:
    "Return page-aligned context rungs up to the served maximum."
    page = max(1, int(page_size))
    top = max(page, int(max_context_len) - int(block_m))
    rungs = {page}
    ctx = top
    while ctx >= page:
        rungs.add((ctx // page) * page)
        ctx //= _LADDER_FACTOR
    return tuple(sorted(rungs))


def scenarios(batch: int, rungs: tuple[int, ...]) -> dict[str, list[int]]:
    "Return context vectors for uniform and mixed batch scenarios."
    out = {f"uniform_{c}": [c] * batch for c in rungs}
    if batch < 2 or len(rungs) < 2:
        return out
    lo, hi = rungs[0], rungs[-1]
    second = rungs[1]
    out["geometric"] = [_snap(lo * (hi / lo) ** (i / (batch - 1)), rungs) for i in range(batch)]
    out["one_long"] = [hi] + [second] * (batch - 1)
    out["half_half"] = [second if i % 2 else hi for i in range(batch)]
    return out


def _snap(value: float, rungs: tuple[int, ...]) -> int:
    return min(rungs, key=lambda r: abs(r - value))


# ── Selection ──────────────────────────────────────────────────────────


#: One scenario's timings: ``{splits: time}`` or ``{splits: [time per round]}``.
ScenarioTimings = Mapping[int, "float | Sequence[float]"]


def _rounds(v) -> list[float]:
    return [float(x) for x in v] if isinstance(v, (list, tuple)) else [float(v)]


def _worst(cells: Mapping[str, Mapping[int, float]], cands) -> dict[int, tuple[float, float]]:
    """``{c: (worst regret, c's time in the scenario that sets it)}``."""
    out: dict[int, tuple[float, float]] = {}
    for c in cands:
        out[c] = max((t[c] - min(t[k] for k in cands), t[c]) for t in cells.values())
    return out


def select_robust(
    timings: Mapping[str, ScenarioTimings], *, incumbent: int | None = None
) -> tuple[int, dict[int, float]]:
    "Select the split count minimizing worst-case regret across scenarios."
    pick, worst, _ = selection_detail(timings, incumbent=incumbent)
    return pick, worst


def selection_detail(
    timings: Mapping[str, ScenarioTimings], *, incumbent: int | None = None
) -> tuple[int, dict[int, float], dict]:
    "Return the robust split selection, scores, and decision evidence."
    if not timings:
        raise ValueError("select_robust: no scenarios timed")
    cands = sorted(set.intersection(*(set(t) for t in timings.values())))
    if not cands:
        raise ValueError("select_robust: no candidate timed in every scenario")
    rounds = {s: {c: _rounds(t[c]) for c in cands} for s, t in timings.items()}
    n = min(len(r) for cells in rounds.values() for r in cells.values())
    med = {s: {c: statistics.median(r) for c, r in cells.items()} for s, cells in rounds.items()}
    score = _worst(med, cands)
    per_round = [
        _worst({s: {c: r[i] for c, r in cells.items()} for s, cells in rounds.items()}, cands)
        for i in range(n)
    ]
    worst = {c: score[c][0] for c in cands}
    best = min(cands, key=lambda c: (worst[c], c))

    def spread(c: int) -> float:
        w = [pr[c][0] for pr in per_round]
        return max(w) - min(w)

    def beaten(c: int) -> bool:
        if c == best:
            return False
        every_round = all(
            pr[c][0] - pr[best][0] > SELECTION_MARGIN * max(pr[c][1], pr[best][1])
            for pr in per_round
        )
        return every_round and worst[c] - worst[best] > max(spread(c), spread(best))

    tied = [c for c in cands if not beaten(c)]
    held = incumbent is not None and int(incumbent) in tied
    pick = int(incumbent) if held else min(tied)
    evidence = {
        "best": best,
        "tied": tied,
        "incumbent": incumbent,
        "held": held,
        "rounds": n,
        "score_spread_us": {str(c): round(spread(c), 2) for c in cands},
    }
    return pick, worst, evidence


# ── Process-global publish + pick ──────────────────────────────────────

#: ``VerifyShape`` → ``{num_seqs: splits}`` for this process. Written once
#: per shape by the boot sweep (or its cache hit), read by the picker.
_VERIFY_TABLES: dict[VerifyShape, dict[int, int]] = {}

#: ``(shape, num_seqs, capturing)`` cells already stamped.
_VERIFY_PICK_EMITTED: set[tuple] = set()


def publish_verify_split_table(shape: VerifyShape, table: dict[int, int]) -> None:
    """Make ``table`` the served answer for ``shape`` in this process."""
    _VERIFY_TABLES[shape] = {int(k): int(v) for k, v in table.items()}


def published_verify_split_table(shape: VerifyShape) -> dict[int, int] | None:
    return _VERIFY_TABLES.get(shape)


def published_verify_shapes() -> tuple[VerifyShape, ...]:
    "Return shapes for which this process has published tables."
    return tuple(_VERIFY_TABLES)


def lookup_verify_splits(shape: VerifyShape, num_seqs: int) -> tuple[int, str] | None:
    "Return the published split and details, or None if unavailable."
    table = _VERIFY_TABLES.get(shape)
    if not table:
        return None
    keys = sorted(table)
    key = num_seqs if num_seqs in table else min(keys, key=lambda k: (abs(k - num_seqs), k))
    clamp = "none" if key == num_seqs else f"{num_seqs}->{key}"
    return table[key], f"batch_key={key} clamped={clamp} cells={len(table)}"


# ── Route crossover (evidence only) ────────────────────────────────────


def route_crossover_context(
    native_us: dict[int, float], cutedsl_us: dict[int, float]
) -> int | None:
    "Return the earliest context rung from which the native route is never slower, or None."
    rungs = sorted(set(native_us) & set(cutedsl_us))
    if not rungs:
        return None
    pick = None
    for r in reversed(rungs):
        if native_us[r] <= cutedsl_us[r]:
            pick = r
        else:
            break
    return pick


_ROUTE_CROSSOVER_EMITTED: set[tuple] = set()


def emit_route_crossover(shape: VerifyShape, num_seqs: int, from_ctx: int | None, detail: str):
    "Log a batch's route crossover once."
    key = (shape, int(num_seqs), from_ctx)
    if key in _ROUTE_CROSSOVER_EMITTED:
        return
    _ROUTE_CROSSOVER_EMITTED.add(key)
    logger.debug(
        f"{VERIFY_PICK_MARKER} route-crossover B={num_seqs} "
        f"codec=k{shape.k_bw}v{shape.v_bw}/vq{int(shape.vq_k)}{int(shape.vq_v)} "
        f"native_from_ctx={'never' if from_ctx is None else from_ctx} "
        f"H_kv={shape.num_kv_heads} gqa={shape.gqa_ratio} D={shape.head_dim} {detail}",
    )


def emit_verify_pick(shape: VerifyShape, num_seqs: int, source: str, splits: int, detail: str):
    "Log the served verify split and its source once per key."
    capturing = _stream_capturing()
    key = (shape, int(num_seqs), capturing, source, int(splits))
    if key in _VERIFY_PICK_EMITTED:
        return
    _VERIFY_PICK_EMITTED.add(key)
    logger.debug(
        f"{VERIFY_PICK_MARKER} loader={shape.loader} block_m={shape.block_m} "
        f"num_seqs={num_seqs} source={source} splits={splits} capturing={capturing} "
        f"H_kv={shape.num_kv_heads} gqa={shape.gqa_ratio} D={shape.head_dim} "
        f"k{shape.k_bw}v{shape.v_bw} sw={shape.sliding_window} route={shape.route}"
        + (f" ring={shape.ring}" if shape.ring else "")
        + f" {detail}"
    )


# ── Disk record ────────────────────────────────────────────────────────


def verify_split_fingerprint(
    shape: VerifyShape,
    *,
    device_name: str,
    sm_count: int,
    page_size: int,
    dtype: str,
    candidates: tuple[int, ...],
    kernel_source_id: str,
) -> tuple:
    "Return the fingerprint identifying a measured verify split table."
    # Earlier sweeps always timed row slots, even on page-tail builds.
    if shape.loader == LOADER_TKV and shape.codec_layout(page_size)["norm_stride"]:
        kernel_source_id += "-page-tail"
    return (
        "verify-splits",
        SELECTION_RULE,
        str(device_name),
        int(sm_count),
        int(page_size),
        str(dtype),
        *_shape_fields(shape),
        ",".join(str(c) for c in candidates),
        str(kernel_source_id),
    )


def verify_cache_path(fp: tuple) -> Path:
    "Return the cache file path for a fingerprint."
    return _autotune_cache._AUTOTUNE_DISK_DIR / f"verify-splits-{_fingerprint_sha8(fp)}.json"


def _variant_dir(path: Path) -> Path:
    return path.with_suffix(".variants")


def _archive_record(fp: tuple, raw: dict, payload: str) -> None:
    "Archive a measured record without combining its coverage or timings."
    if not isinstance(raw, dict):
        return
    if raw.get("version") != _VERIFY_TABLE_VERSION or raw.get("fingerprint") != list(map(str, fp)):
        return
    table, rungs = raw.get("table"), raw.get("rungs")
    if not isinstance(table, dict) or not table or not isinstance(rungs, list) or not rungs:
        return
    coverage = (tuple(map(int, rungs)), tuple(sorted(map(int, table))))
    path = _variant_dir(verify_cache_path(fp)) / f"coverage-{_fingerprint_sha8(coverage)}.json"
    _atomic_write_text(path, payload)


def record_covers(
    swept_rungs: tuple[int, ...] | None,
    swept_batches: set[int],
    *,
    rungs: tuple[int, ...],
    max_num_seqs: int,
) -> bool:
    "Return whether a stored sweep covers the requested contexts and batch sizes."
    if not swept_rungs or not rungs:
        return False
    if not set(range(1, int(max_num_seqs) + 1)) <= swept_batches:
        return False
    top, mine = int(swept_rungs[-1]), int(rungs[-1])
    return mine <= top < mine * _LADDER_FACTOR


def load_cached_verify_table(fp: tuple, **cover) -> dict[int, int] | None:
    """``{num_seqs: splits}`` for ``fp``, or ``None`` on miss or mismatch."""
    hit = load_cached_verify_record(fp, **cover)
    return None if hit is None else hit[0]


def load_cached_verify_record(
    fp: tuple,
    *,
    rungs: tuple[int, ...] | None = None,
    max_num_seqs: int | None = None,
) -> tuple[dict[int, int], dict[int, int | None] | None] | None:
    "Load a cached verify table and optional route crossover, or return None on a miss."
    canonical = verify_cache_path(fp)
    path = _autotune_cache._readable_table_path(canonical)
    if path is not None:
        record = _load_record_at(path, fp, rungs=rungs, max_num_seqs=max_num_seqs)
        if record is not None:
            return record
    if rungs is not None and max_num_seqs is not None:
        # Preserve the existing latest-record priority. Only a coverage miss
        # searches the other independently measured records. They are local
        # to the writable tune dir: the engine images do not bake them
        # (docker/tune_sweep.sh strips them before the tune layer is built).
        try:
            paths = sorted(_variant_dir(canonical).glob("coverage-*.json"))
        except OSError as error:
            logger.warning("TKV verify-splits variants unreadable (%s): %s", canonical, error)
            paths = []
        for candidate in paths:
            record = _load_record_at(candidate, fp, rungs=rungs, max_num_seqs=max_num_seqs)
            if record is not None:
                return record
    return None


def _load_record_at(
    path: Path,
    fp: tuple,
    *,
    rungs: tuple[int, ...] | None,
    max_num_seqs: int | None,
) -> tuple[dict[int, int], dict[int, int | None] | None] | None:
    try:
        raw = json.loads(path.read_text())
        if int(raw.get("version", 0)) != _VERIFY_TABLE_VERSION:
            return None
        if raw.get("fingerprint") != list(map(str, fp)):
            return None
        table = raw["table"]
        if not isinstance(table, dict) or not table:
            return None
        if rungs is not None and max_num_seqs is not None:
            stored = raw.get("rungs")
            swept = tuple(int(r) for r in stored) if isinstance(stored, list) else None
            if not record_covers(
                swept, {int(k) for k in table}, rungs=rungs, max_num_seqs=max_num_seqs
            ):
                return None
        xover = raw.get("route_crossover")
        if isinstance(xover, dict):
            xover = {int(k): (None if v is None else int(v)) for k, v in xover.items()}
        else:
            xover = None
        return {int(k): int(v) for k, v in table.items()}, xover
    except json.JSONDecodeError as e:
        logger.warning("TKV verify-splits cache corrupt (%s): %s — removing", path, e)
        if _autotune_cache._is_writable_table(path) or path.parent == _variant_dir(
            verify_cache_path(fp)
        ):
            with contextlib.suppress(FileNotFoundError):
                path.unlink()
        return None
    except Exception as e:
        logger.warning("TKV verify-splits cache read failed (%s): %s", path, e)
        return None


def save_cached_verify_table(
    fp: tuple,
    table: dict[int, int],
    evidence: dict,
    route_crossover: dict[int, int | None] | None = None,
    rungs: tuple[int, ...] | None = None,
) -> None:
    "Persist a verify table and its measurement metadata atomically when possible."
    path = verify_cache_path(fp)
    try:
        payload = json.dumps(
            {
                "version": _VERIFY_TABLE_VERSION,
                "fingerprint": list(map(str, fp)),
                "tkv_version": _tkv_version(),
                "rungs": None if rungs is None else [int(r) for r in rungs],
                "table": {str(int(k)): int(v) for k, v in sorted(table.items())},
                "route_crossover": (
                    None
                    if route_crossover is None
                    else {str(int(k)): v for k, v in sorted(route_crossover.items())}
                ),
                "evidence": evidence,
            },
            indent=2,
        )
        # Migrate a pre-variant record before replacing it. A diagnostic boot
        # must not destroy the only record of a production-sized measurement.
        previous = _autotune_cache._readable_table_path(path)
        if previous is not None:
            try:
                old_payload = previous.read_text()
                _archive_record(fp, json.loads(old_payload), old_payload)
            except (OSError, ValueError, TypeError):
                logger.warning("TKV verify-splits could not archive prior record %s", previous)
        # Archive the NEW record too: concurrent boots can replace the latest
        # file in either order without losing either coverage measurement.
        _archive_record(fp, json.loads(payload), payload)
        _atomic_write_text(path, payload)
    except Exception as e:
        logger.warning("TKV verify-splits cache write failed (%s): %s", path, e)


# ── Incumbent: the last served table of a geometry ─────────────────────
#
# The record above is keyed on the kernel source, so an edit anywhere in the
# prefill package or the combine re-sweeps. That is right — the combine's cost
# grows with the split count, so an edit there can move the optimum — but a
# re-sweep must not move a pick the timing cannot resolve. The incumbent file
# is keyed on everything BUT the source, and the sweep holds its counts through
# every near-tie (:func:`select_robust`).


def verify_geometry_key(fp: tuple) -> tuple:
    "Return the geometry key by excluding the kernel source digest."
    return tuple(fp[:-1])


def verify_incumbent_path(fp: tuple) -> Path:
    key = verify_geometry_key(fp)
    return _autotune_cache._AUTOTUNE_DISK_DIR / f"verify-incumbent-{_fingerprint_sha8(key)}.json"


def load_verify_incumbents(fp: tuple) -> dict[int, int]:
    """``{num_seqs: splits}`` the last sweep of ``fp``'s geometry served, or ``{}``."""
    path = _autotune_cache._readable_table_path(verify_incumbent_path(fp))
    if path is None:
        return {}
    try:
        raw = json.loads(path.read_text())
        if raw.get("geometry") != list(map(str, verify_geometry_key(fp))):
            return {}
        return {int(k): int(v) for k, v in raw["table"].items()}
    except Exception as e:
        logger.warning("TKV verify-splits incumbent unreadable (%s): %s", path, e)
        return {}


def save_verify_incumbents(fp: tuple, table: Mapping[int, int]) -> None:
    """Make ``table`` the incumbent for ``fp``'s geometry (best effort, atomic)."""
    path = verify_incumbent_path(fp)
    try:
        payload = json.dumps(
            {
                "geometry": list(map(str, verify_geometry_key(fp))),
                "kernel_source_id": str(fp[-1]),
                "table": {str(int(k)): int(v) for k, v in sorted(table.items())},
            },
            indent=2,
        )
        _atomic_write_text(path, payload)
    except Exception as e:
        logger.warning("TKV verify-splits incumbent write failed (%s): %s", path, e)
