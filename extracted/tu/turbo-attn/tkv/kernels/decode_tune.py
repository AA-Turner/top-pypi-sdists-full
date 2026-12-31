# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Offline decode-tuning artifact schema and lookup utilities."

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from functools import lru_cache
from pathlib import Path

SCHEMA_VERSION = 1

#: Dispatch flags that change the tuning surface without changing codegen.
#: ``mtp_target_blocks`` sizes the shared-memory carveout.
FINGERPRINT_FLAGS = (
    # Row tiling multiplies the MTP grid by the row-group count, so a
    # ``num_splits`` picked for one setting names a different CTA count under
    # the other. The pick must not be shared across the two.
    "mtp_row_tile",
    "mtp_min_blocks_per_sm",
    "mtp_target_blocks",
    "mtp_smem_half",
    "mtp_reduce_nwarps",
    "mtp_reduce_wave_threshold",
)

#: Candidate split counts a shipped pick or a fitted fallback may name.
SPLIT_LADDER = (1, 2, 4, 8, 16, 32, 64, 128, 256)

#: Directory of artifacts shipped inside the wheel.
PACKAGED_DIR = Path(__file__).resolve().parent.parent / "data" / "decode_tune"


class Coverage(str, Enum):
    HIT = "hit"
    INTERPOLATED = "interpolated"
    FALLBACK = "fallback"


_COVERAGE_COUNTS: Counter[str] = Counter()


def coverage_counts() -> dict[str, int]:
    """Lookup outcomes so far, by :class:`Coverage` value."""
    return dict(_COVERAGE_COUNTS)


def reset_coverage_counts() -> None:
    _COVERAGE_COUNTS.clear()


# ── keys ─────────────────────────────────────────────────────────────────────


def flag_axes(flags=None) -> dict[str, int]:
    "Return named dispatch flags used to key artifacts."
    if flags is None:
        from tkv.config import tkv_flags

        flags = tkv_flags()
    out: dict[str, int] = {}
    for name in FINGERPRINT_FLAGS:
        v = getattr(flags, name, None)
        out[name] = -1 if v is None else int(v)
    return out


def flag_key_drift(stored: dict) -> tuple[tuple[str, ...], tuple[str, ...]]:
    "Return flag names missing from or extra in the stored key."
    want = set(FINGERPRINT_FLAGS)
    got = set(stored)
    return tuple(sorted(want - got)), tuple(sorted(got - want))


def shape_axes(
    *,
    gpu: str,
    num_sms: int,
    h_kv: int,
    h_q: int,
    head_dim: int,
    d_pad: int,
    k_bw: int,
    v_bw: int,
    page_size: int,
    sliding_window: int,
    block_m: int,
    loader: str = "tkv",
) -> dict[str, object]:
    return {
        "gpu": str(gpu),
        "num_sms": int(num_sms),
        "h_kv": int(h_kv),
        "h_q": int(h_q),
        "head_dim": int(head_dim),
        "d_pad": int(d_pad),
        "k_bw": int(k_bw),
        "v_bw": int(v_bw),
        "page_size": int(page_size),
        "sliding_window": int(sliding_window),
        "block_m": int(block_m),
        "loader": str(loader),
    }


def shape_axes_from_wrapper(wrapper, kv_cache, block_m: int) -> dict[str, object]:
    """Structural axes of the shape ``wrapper`` will serve."""
    import torch

    core = wrapper._core
    return shape_axes(
        gpu=torch.cuda.get_device_name(kv_cache.device),
        num_sms=int(getattr(wrapper, "_num_sms", 0) or 0),
        h_kv=int(core._num_kv_heads),
        h_q=int(core._num_heads),
        head_dim=int(core._head_size),
        d_pad=int(core._d_pad),
        k_bw=int(core._k_bw),
        v_bw=int(core._v_bw),
        page_size=int(kv_cache.shape[1]),
        sliding_window=int(getattr(core, "_sliding_window", 0) or 0),
        block_m=int(block_m),
        loader=str(getattr(core, "_decode_loader", "tkv")),
    )


@lru_cache(maxsize=256)
def _fingerprint_of(axes_items: tuple, flags_items: tuple) -> str:
    payload = json.dumps(
        {"axes": dict(axes_items), "flags": dict(flags_items)},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:12]


def fingerprint(axes: dict[str, object], flags: dict[str, int]) -> str:
    "Return a stable key for structural axes and named flags."
    return _fingerprint_of(tuple(sorted(axes.items())), tuple(sorted(flags.items())))


# ── records ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Cell:
    num_seqs: int
    seq_len: int
    num_splits: int
    tile_tokens: int | None = None
    reduce_nwarps: int | None = None
    tier1_us: float | None = None
    decided_by: str = "tier1"
    tier2: dict | None = None

    @staticmethod
    def from_json(d: dict) -> Cell:
        return Cell(
            num_seqs=int(d["num_seqs"]),
            seq_len=int(d["seq_len"]),
            num_splits=int(d["num_splits"]),
            tile_tokens=None if d.get("tile_tokens") is None else int(d["tile_tokens"]),
            reduce_nwarps=None if d.get("reduce_nwarps") is None else int(d["reduce_nwarps"]),
            tier1_us=None if d.get("tier1_us") is None else float(d["tier1_us"]),
            decided_by=str(d.get("decided_by", "tier1")),
            tier2=d.get("tier2"),
        )


@dataclass(frozen=True)
class Pick:
    num_splits: int
    coverage: Coverage
    detail: str
    tile_tokens: int | None = None
    reduce_nwarps: int | None = None
    fingerprint: str = ""


@dataclass
class Shape:
    fingerprint: str
    axes: dict
    flags: dict
    cells: dict[tuple[int, int], Cell] = field(default_factory=dict)

    @property
    def buckets(self) -> list[int]:
        return sorted({sl for (_ns, sl) in self.cells})

    def resolve(self, num_seqs: int, seq_len: int) -> tuple[Cell, Coverage, str]:
        """Exact cell, else nearest-bucket-at-or-above then nearest batch."""
        exact = self.cells.get((int(num_seqs), int(seq_len)))
        if exact is not None:
            return exact, Coverage.HIT, f"cell={num_seqs}x{seq_len}"
        buckets = self.buckets
        bucket = next((b for b in buckets if b >= seq_len), buckets[-1])
        keys = sorted(ns for (ns, b) in self.cells if b == bucket)
        batch = min(keys, key=lambda k: (abs(k - num_seqs), k))
        clamp = "none" if bucket >= seq_len else f"{seq_len}->{bucket}"
        return (
            self.cells[(batch, bucket)],
            Coverage.INTERPOLATED,
            f"cell={batch}x{bucket} asked={num_seqs}x{seq_len} clamped={clamp}",
        )


# ── fitted fallback ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class FallbackModel:
    "Model split counts using sequence length and workload."

    kind: str = "static"
    c0: float = 0.0
    c_len: float = 0.0
    c_load: float = 0.0
    lo: int = 1
    hi: int = 128
    residual: dict = field(default_factory=dict)

    def __call__(self, *, num_seqs: int, seq_len: int, h_kv: int, num_sms: int) -> int:
        lo, hi = int(self.lo), int(self.hi)
        if self.kind != "loglinear":
            grid = max(1, int(num_seqs) * int(h_kv))
            return max(lo, min(hi, max(1, (4 * max(1, int(num_sms)) + grid - 1) // grid)))
        load = max(1e-9, (int(num_seqs) * int(h_kv)) / max(1, int(num_sms)))
        y = (
            self.c0
            + self.c_len * math.log2(max(1, int(seq_len)) / 1024.0)
            + self.c_load * math.log2(load)
        )
        target = 2.0**y
        cands = [s for s in SPLIT_LADDER if lo <= s <= hi] or [lo]
        return min(cands, key=lambda s: abs(math.log2(s) - math.log2(target)))

    @staticmethod
    def from_json(d: dict | None) -> FallbackModel:
        if not d:
            return FallbackModel()
        return FallbackModel(
            kind=str(d.get("kind", "static")),
            c0=float(d.get("c0", 0.0)),
            c_len=float(d.get("c_len", 0.0)),
            c_load=float(d.get("c_load", 0.0)),
            lo=int(d.get("lo", 1)),
            hi=int(d.get("hi", 128)),
            residual=dict(d.get("residual") or {}),
        )

    def to_json(self) -> dict:
        return {
            "kind": self.kind,
            "c0": round(self.c0, 6),
            "c_len": round(self.c_len, 6),
            "c_load": round(self.c_load, 6),
            "lo": self.lo,
            "hi": self.hi,
            "residual": self.residual,
        }


def fit_fallback(
    points: list[tuple[int, int, int, int, int]],
    *,
    lo: int = 1,
    hi: int = 128,
) -> FallbackModel:
    "Fit a fallback model to measured tuning points."
    if not points:
        return FallbackModel(lo=lo, hi=hi)
    import numpy as np

    x_len = np.array([math.log2(max(1, sl) / 1024.0) for (_n, sl, _h, _s, _p) in points])
    x_load = np.array([math.log2((n * h) / max(1, s)) for (n, _sl, h, s, _p) in points])
    y = np.array([math.log2(max(1, p)) for (*_r, p) in points])

    cols = [np.ones_like(y)]
    names = ["c0"]
    if np.ptp(x_len) > 1e-9:
        cols.append(x_len)
        names.append("c_len")
    if np.ptp(x_load) > 1e-9:
        cols.append(x_load)
        names.append("c_load")
    A = np.stack(cols, axis=1)
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    got = dict(zip(names, (float(c) for c in coef), strict=True))

    model = FallbackModel(
        kind="loglinear",
        c0=got.get("c0", 0.0),
        c_len=got.get("c_len", 0.0),
        c_load=got.get("c_load", 0.0),
        lo=lo,
        hi=hi,
    )
    errs, exact = [], 0
    for n, sl, h, s, p in points:
        pred = model(num_seqs=n, seq_len=sl, h_kv=h, num_sms=s)
        errs.append(math.log2(pred) - math.log2(max(1, p)))
        exact += int(pred == p)
    rms = float(np.sqrt(np.mean(np.square(errs)))) if errs else 0.0
    return FallbackModel(
        kind=model.kind,
        c0=model.c0,
        c_len=model.c_len,
        c_load=model.c_load,
        lo=lo,
        hi=hi,
        residual={
            "n_points": len(points),
            "rms_log2_splits": round(rms, 4),
            "exact_frac": round(exact / len(points), 4),
            "pinned": [n for n in ("c_len", "c_load") if n not in names],
        },
    )


def fallback_time_penalty(model: FallbackModel, ladders: list[dict]) -> dict:
    "Measure fallback timing penalties against the measured best."
    pens: list[float] = []
    for lad in ladders:
        t = {int(k): float(v) for k, v in (lad.get("timings") or {}).items()}
        if not t:
            continue
        pred = model(
            num_seqs=int(lad["num_seqs"]),
            seq_len=int(lad["seq_len"]),
            h_kv=int(lad["h_kv"]),
            num_sms=int(lad["num_sms"]),
        )
        best = min(t.values())
        got = t.get(pred)
        if got is None or best <= 0:
            continue
        pens.append(100.0 * (got / best - 1.0))
    if not pens:
        return {"n_cells": 0}
    pens.sort()
    return {
        "n_cells": len(pens),
        "median_pct": round(pens[len(pens) // 2], 3),
        "p90_pct": round(pens[min(len(pens) - 1, int(0.9 * len(pens)))], 3),
        "max_pct": round(pens[-1], 3),
    }


# ── artifact ─────────────────────────────────────────────────────────────────


@dataclass
class Artifact:
    schema_version: int
    name: str
    provenance: dict
    shapes: dict[str, Shape]
    fallback: FallbackModel
    coverage: dict
    path: str = ""
    #: Fallback models fitted to one flag-set each, tried before
    #: :attr:`fallback`. One global fit cannot serve two residency regimes:
    #: the optimum moves with the carveout, so the fit must too.
    fallback_variants: list = field(default_factory=list)
    #: Records dropped at load because their flag key-set is not this
    #: build's :data:`FINGERPRINT_FLAGS`. Reported, never served.
    stale_shapes: tuple = ()
    stale_variants: tuple = ()
    _memo: dict = field(default_factory=dict, repr=False, compare=False)

    @staticmethod
    def from_json(raw: dict, path: str = "") -> Artifact:
        ver = int(raw.get("schema_version", 0))
        if ver != SCHEMA_VERSION:
            raise ValueError(
                f"decode-tune artifact schema {ver} != supported {SCHEMA_VERSION} ({path})"
            )
        shapes: dict[str, Shape] = {}
        stale: list[str] = []
        for s in raw.get("shapes", []):
            axes, flags = dict(s["axes"]), {k: int(v) for k, v in s["flags"].items()}
            missing, extra = flag_key_drift(flags)
            if missing or extra:
                # Self-consistent and permanently unmatchable: the record
                # hashes over the flags IT stored, so its own fingerprint
                # checks out while a live lookup names a different set.
                # Drop it, loudly — a shipped warm start that silently
                # matches nothing is worse than no warm start.
                stale.append(
                    f"{s.get('fingerprint', '?')}(missing={list(missing)} extra={list(extra)})"
                )
                continue
            fp = fingerprint(axes, flags)
            declared = str(s.get("fingerprint", fp))
            if declared != fp:
                raise ValueError(
                    f"decode-tune artifact {path}: shape fingerprint {declared} does not "
                    f"match its own axes/flags ({fp}) — the file was hand-edited"
                )
            cells = {}
            for c in s.get("cells", []):
                cell = Cell.from_json(c)
                cells[(cell.num_seqs, cell.seq_len)] = cell
            shapes[fp] = Shape(fingerprint=fp, axes=axes, flags=flags, cells=cells)
        return Artifact(
            schema_version=ver,
            name=str(raw.get("name", "")),
            provenance=dict(raw.get("provenance") or {}),
            shapes=shapes,
            fallback=FallbackModel.from_json(raw.get("fallback")),
            coverage=dict(raw.get("coverage") or {}),
            path=path,
            stale_shapes=tuple(stale),
            fallback_variants=[
                (
                    {k: int(v) for k, v in (v.get("flags") or {}).items()},
                    FallbackModel.from_json(v.get("model")),
                )
                for v in (raw.get("fallback_variants") or [])
                if not any(flag_key_drift({k: int(x) for k, x in (v.get("flags") or {}).items()}))
            ],
            stale_variants=tuple(
                str(sorted((v.get("flags") or {}).keys()))
                for v in (raw.get("fallback_variants") or [])
                if any(flag_key_drift({k: int(x) for k, x in (v.get("flags") or {}).items()}))
            ),
        )

    def fallback_for(self, flags: dict) -> tuple[FallbackModel, str]:
        "Return the fallback fitted for these flags, or the global fit."
        live = {k: int(flags.get(k, -1)) for k in FINGERPRINT_FLAGS}
        for want, model in self.fallback_variants:
            if len(want) == len(live) and all(
                int(live.get(k, -2)) == int(v) for k, v in want.items()
            ):
                return model, "flags"
        return self.fallback, "default"

    def lookup(self, axes: dict, flags: dict, num_seqs: int, seq_len: int) -> Pick:
        fp = fingerprint(axes, flags)
        memo_key = (fp, int(num_seqs), int(seq_len))
        hit = self._memo.get(memo_key)
        if hit is not None:
            _COVERAGE_COUNTS[hit.coverage.value] += 1
            return hit
        pick = self._lookup(fp, axes, flags, num_seqs, seq_len)
        self._memo[memo_key] = pick
        return pick

    def _lookup(self, fp: str, axes: dict, flags: dict, num_seqs: int, seq_len: int) -> Pick:
        shape = self.shapes.get(fp)
        if shape is None or not shape.cells:
            _COVERAGE_COUNTS[Coverage.FALLBACK.value] += 1
            model, which = self.fallback_for(flags)
            n = model(
                num_seqs=num_seqs,
                seq_len=seq_len,
                h_kv=int(axes["h_kv"]),
                num_sms=int(axes["num_sms"]),
            )
            return Pick(
                num_splits=n,
                coverage=Coverage.FALLBACK,
                detail=f"no_shape fp={fp} model={model.kind}/{which}",
                fingerprint=fp,
            )
        cell, cov, detail = shape.resolve(num_seqs, seq_len)
        _COVERAGE_COUNTS[cov.value] += 1
        return Pick(
            num_splits=cell.num_splits,
            coverage=cov,
            detail=f"{detail} decided_by={cell.decided_by}",
            tile_tokens=cell.tile_tokens,
            reduce_nwarps=cell.reduce_nwarps,
            fingerprint=fp,
        )

    def coverage_vs_manifest(self, manifest: dict) -> dict:
        "Report measured-cell coverage against a manifest."
        cells = manifest.get("cells") or {}
        batches = [int(b) for b in cells.get("num_seqs", [])]
        lengths = [int(x) for x in cells.get("seq_len", [])]
        declared = len(batches) * len(lengths)
        per_shape, total_hit = [], 0
        for fp, shape in sorted(self.shapes.items()):
            missing = [(b, x) for x in lengths for b in batches if (b, x) not in shape.cells]
            hit = declared - len(missing)
            total_hit += hit
            per_shape.append(
                {
                    "fingerprint": fp,
                    "declared": declared,
                    "measured": hit,
                    "frac": round(hit / declared, 4) if declared else 0.0,
                    "n_missing": len(missing),
                    "missing": missing[:20],
                }
            )
        total_declared = declared * max(1, len(self.shapes))
        return {
            "manifest": manifest.get("name", ""),
            "shapes": per_shape,
            "declared_cells": total_declared,
            "measured_cells": total_hit,
            "frac": round(total_hit / total_declared, 4) if total_declared else 0.0,
        }

    def declared_reduce_nwarps(self) -> set[int]:

        return {
            int(c.reduce_nwarps)
            for s in self.shapes.values()
            for c in s.cells.values()
            if c.reduce_nwarps
        }


_EMPTY = Artifact(
    schema_version=SCHEMA_VERSION,
    name="none",
    provenance={},
    shapes={},
    fallback=FallbackModel(),
    coverage={},
)

_LOADED: tuple[tuple[str, ...], Artifact] | None = None


def packaged_artifacts() -> list[Path]:
    """The decode-tune artifacts the wheel ships. The SKU table beside them has a reader and a schema of its own."""
    return sorted(PACKAGED_DIR.glob("*.json"))


def artifact_search_paths() -> list[Path]:
    "Return paths to configured or packaged artifacts."
    from tkv.config import tkv_flags

    env = str(tkv_flags().mtp_tune_artifact or "").strip()
    if env.lower() in {"none", "off", "0"}:
        return []
    if env:
        p = Path(env)
        return sorted(p.glob("*.json")) if p.is_dir() else [p]
    return packaged_artifacts()


def load_artifact(refresh: bool = False) -> Artifact:
    "Load and merge artifacts found on the search path."
    global _LOADED
    paths = artifact_search_paths()
    key = tuple(str(p) for p in paths)
    if _LOADED is not None and not refresh and _LOADED[0] == key:
        return _LOADED[1]
    merged: Artifact | None = None
    for path in artifact_search_paths():
        try:
            raw = json.loads(path.read_text())
        except FileNotFoundError:
            continue
        art = Artifact.from_json(raw, path=str(path))
        if merged is None:
            merged = art
        else:
            merged.shapes.update(art.shapes)
            merged.name = f"{merged.name}+{art.name}"
            if art.fallback.kind == "loglinear":
                merged.fallback = art.fallback
    art = merged or _EMPTY
    _LOADED = (key, art)
    return art


def artifact_summary(art: Artifact | None = None) -> str:
    art = art or load_artifact()
    stale = ""
    if art.stale_shapes or art.stale_variants:
        stale = (
            f" STALE-DROPPED shapes={list(art.stale_shapes)} "
            f"variants={list(art.stale_variants)} "
            f"(flag key-set != FINGERPRINT_FLAGS={list(FINGERPRINT_FLAGS)}; "
            f"regenerate the artifact or it warm-starts nothing)"
        )
    if not art.shapes:
        return f"[TKV decode-tune] no artifact (fallback={art.fallback.kind}){stale}"
    cells = sum(len(s.cells) for s in art.shapes.values())
    return (
        f"[TKV decode-tune] artifact={art.name} shapes={len(art.shapes)} cells={cells} "
        f"fallback={art.fallback.kind} residual={art.fallback.residual} "
        f"provenance={ {k: art.provenance.get(k) for k in ('box', 'gpu', 'date', 'git_sha')} }"
        f"{stale}"
    )
