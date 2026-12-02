# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Check whether calibration backends conform on a scoring spec."

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from tkv.calibration.backend import (
    Allocation,
    CalibrationBackend,
    ScoringSpec,
    SpecScorer,
)


@dataclass
class ConformanceReport:
    backends: tuple[str, str]
    spec: dict
    tol_abs: float
    tol_rel: float
    spec_problems: list[str] = field(default_factory=list)
    deltas: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.spec_problems and all(d["agree"] for d in self.deltas)

    def summary(self) -> str:
        worst = max((abs(d["a"] - d["b"]) for d in self.deltas), default=0.0)
        bad = [d["allocation"] for d in self.deltas if not d["agree"]]
        return (
            f"{self.backends[0]} vs {self.backends[1]}: "
            f"{'CONFORM' if self.ok else 'DRIFT'}; spec problems {len(self.spec_problems)}; "
            f"{len(self.deltas)} paired deltas, worst |a-b| {worst:.3e} "
            f"(tol {self.tol_abs:g} abs + {self.tol_rel:g} rel); disagreeing {bad}"
        )


def _spec_problems(label: str, spec: ScoringSpec, result) -> list[str]:
    out = []
    want = spec.fingerprint()
    got = result.spec_fingerprint
    for k in sorted(set(want) | set(got)):
        if want.get(k) != got.get(k):
            out.append(f"{label}: spec field {k!r} is {got.get(k)!r}, spec says {want.get(k)!r}")
    by = {p.idx: p for p in result.prompts}
    for prompt in spec.prompts:
        ps = by.get(prompt.idx)
        if ps is None:
            out.append(f"{label}: no score for prompt {prompt.idx}")
        elif len(ps.positions) != len(prompt.forced_ids):
            out.append(
                f"{label}: prompt {prompt.idx} scored {len(ps.positions)} positions, "
                f"{len(prompt.forced_ids)} were forced"
            )
        else:
            for pos in spec.positions(prompt):
                if len(ps.positions[pos].topk_ids) != spec.topk:
                    out.append(f"{label}: prompt {prompt.idx} position {pos}: top-K size")
                    break
    return out


def check_conformance(
    a: CalibrationBackend,
    b: CalibrationBackend,
    spec: ScoringSpec,
    *,
    base: Allocation,
    allocations: Sequence[Allocation],
    tol_abs: float,
    tol_rel: float = 0.0,
) -> ConformanceReport:
    "Check backend scoring specs and compare allocation deltas within tolerance."
    rep = ConformanceReport((a.name, b.name), spec.fingerprint(), tol_abs, tol_rel)
    scorers = {}
    for label, be in (("a", a), ("b", b)):
        sc = SpecScorer(be, spec)
        rep.spec_problems += _spec_problems(f"{be.name} reference", spec, sc.reference())
        be.apply(base)
        rep.spec_problems += _spec_problems(f"{be.name} base", spec, be.score(spec))
        scorers[label] = sc
    if rep.spec_problems:
        return rep
    base_a, base_b = scorers["a"].measure_full(base), scorers["b"].measure_full(base)
    for alloc in allocations:
        da = scorers["a"].measure_full(alloc) - base_a
        db = scorers["b"].measure_full(alloc) - base_b
        allowed = tol_abs + tol_rel * max(abs(da), abs(db))
        agree = math.isfinite(da) and math.isfinite(db) and abs(da - db) <= allowed
        rep.deltas.append({"allocation": alloc.name(), "a": da, "b": db, "agree": agree})
    return rep
