# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Defines the calibration backend interface, scoring specification, and measurement utilities."

from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib.metadata import EntryPoint, entry_points
from typing import Protocol, runtime_checkable

from tkv.bundle.schema import served_layers, widths_available
from tkv.calibration.topk_tv import tv_truncated

SIDES = ("k", "v")

#: What :func:`per_prompt_divergence` computes, recorded in every measurement's
#: provenance and objective and compared by the conformance test, so a store
#: states which metric its allocations were raced under. Total variation,
#: bounded per position (:mod:`tkv.calibration.topk_tv` says why).
METRIC = "mean over scored positions of tv_truncated(ref, arm)['tv_estimate']"

#: The reference every divergence is taken against.
REFERENCE = "the same backend serving unquantized KV (apply(None)), same spec"


# ── allocations ─────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Allocation:
    "Per-layer key and value bit-widths for a calibration allocation."

    layers: tuple[tuple[str, int, int], ...]

    @classmethod
    def of(cls, layers: Mapping[object, Sequence[int]]) -> Allocation:
        rows = [(str(lid), int(kv[0]), int(kv[1])) for lid, kv in layers.items()]
        return cls(tuple(sorted(rows, key=lambda r: int(r[0]))))

    def as_dict(self) -> dict[str, tuple[int, int]]:
        return {lid: (k, v) for lid, k, v in self.layers}

    def width(self, lid: str, side: str) -> int:
        k, v = self.as_dict()[str(lid)]
        return k if side == "k" else v

    def with_slot(self, lid: str, side: str, bits: int) -> Allocation:
        d = dict(self.as_dict())
        k, v = d[str(lid)]
        d[str(lid)] = (int(bits), v) if side == "k" else (k, int(bits))
        return Allocation.of(d)

    def name(self) -> str:
        return "_".join(f"{lid}k{k}v{v}" for lid, k, v in self.layers)


def slots(store: Mapping) -> list[tuple[str, str]]:
    """Every ``(layer, side)`` the store serves, in layer order."""
    return [(lid, side) for lid in served_layers(store) for side in SIDES]


def uniform(store: Mapping, bits: int) -> Allocation:
    """The base allocation: every served layer at ``bits`` on both sides."""
    return Allocation.of({lid: (bits, bits) for lid in served_layers(store)})


def allocation_store(store: Mapping, basis: str, allocation: Allocation) -> tuple[dict, str]:
    "Create a store copy that serves the allocation in the specified basis."
    from tkv.runtime.smartmix import (
        ALLOCATIONS_KEY,
        allocation_bytes,
        bpe_to_byte_budget,
        budget_key,
    )

    out = copy.deepcopy(dict(store))
    served = served_layers(out)
    alloc = allocation.as_dict()
    missing = sorted(set(served) - set(alloc))
    if missing:
        raise ValueError(f"allocation leaves served layers {missing} unassigned")
    for lid in served:
        for side in SIDES:
            w = allocation.width(lid, side)
            if w not in widths_available(out, basis, lid, side):
                raise ValueError(f"basis {basis!r} cannot serve {side}_bits_{w} on layer {lid}")
    used = allocation_bytes(out, {lid: alloc[lid] for lid in served})
    # The narrowest quarter-bit budget whose bytes hold the allocation; never
    # an integer, which would declare a uniform width instead.
    bpe = 2.25
    while bpe_to_byte_budget(out, bpe) < used or float(bpe).is_integer():
        bpe += 0.25
    out[ALLOCATIONS_KEY] = {
        **(out.get(ALLOCATIONS_KEY) or {}),
        basis: {"pin": {"bpe": bpe, "allocation": {lid: list(alloc[lid]) for lid in served}}},
    }
    return out, budget_key(bpe)


def _tkv_version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("turbo-attn")
    except PackageNotFoundError:
        return "source tree"


# ── the scoring spec ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Prompt:
    """One teacher-forced prompt: its token ids, and the continuation forced
    after it (the tokens whose distributions are scored)."""

    idx: int
    prompt_ids: tuple[int, ...]
    forced_ids: tuple[int, ...]


@dataclass(frozen=True)
class ScoringSpec:
    "Scoring settings shared by all calibration backends."

    prompts: tuple[Prompt, ...]
    prefill_chunk: int
    topk: int = 64
    first_position: int = 1
    max_positions: int | None = None
    metric: str = METRIC
    reference: str = REFERENCE

    @property
    def prompt_set_sha256(self) -> str:
        doc = [[p.idx, list(p.prompt_ids), list(p.forced_ids)] for p in self.prompts]
        return hashlib.sha256(json.dumps(doc, separators=(",", ":")).encode()).hexdigest()

    def positions(self, prompt: Prompt) -> range:
        """The forced positions of ``prompt`` that are scored."""
        n = len(prompt.forced_ids)
        hi = n if self.max_positions is None else min(n, self.first_position + self.max_positions)
        return range(self.first_position, hi)

    def fingerprint(self) -> dict:
        """Every field two backends must agree on for their numbers to compare."""
        return {
            "prompt_set_sha256": self.prompt_set_sha256,
            "n_prompts": len(self.prompts),
            "prefill_chunk": self.prefill_chunk,
            "topk": self.topk,
            "positions": {
                p.idx: [r.start, r.stop] for p in self.prompts for r in [self.positions(p)]
            },
            "metric": self.metric,
            "reference": self.reference,
        }

    def restrict(self, prompt_ids: Iterable[int]) -> ScoringSpec:
        "Return this spec restricted to the selected prompt indices."
        want = {int(i) for i in prompt_ids}
        missing = want - {p.idx for p in self.prompts}
        if missing:
            raise KeyError(f"prompt idx {sorted(missing)} not in the spec")
        return dataclasses.replace(self, prompts=tuple(p for p in self.prompts if p.idx in want))

    @classmethod
    def from_target(cls, path: str, *, prefill_chunk: int, limit: int | None = None, **kw):
        """A spec from a served-ladder target file (``prompts`` with
        ``prompt_idx``, ``prompt_token_ids`` and forced ``tokens``)."""
        with open(path) as fh:
            doc = json.load(fh)
        prompts = [
            Prompt(int(r["prompt_idx"]), tuple(r["prompt_token_ids"]), tuple(r["tokens"]))
            for r in doc["prompts"]
            if r.get("prompt_token_ids") and r.get("tokens")
        ]
        return cls(tuple(prompts[:limit] if limit else prompts), prefill_chunk, **kw)


@dataclass(frozen=True)
class PositionScore:
    "Scores a forced position using its logprob, top-K distribution, and rounding bound."

    forced_logprob: float
    topk_ids: tuple[int, ...]
    topk_probs: tuple[float, ...]
    lse_error: float


def position_score(logits, token: int, topk: int) -> PositionScore:
    "Compute a forced token's logprob, top-K probabilities, and rounding bound."
    import torch

    from tkv.calibration._rounding import readout_lse_error

    row = logits.double()
    lse = torch.logsumexp(row, dim=-1)
    lp = float(row[int(token)] - lse)
    if not math.isfinite(lp):
        raise ValueError(f"non-finite logprob {lp} for token {int(token)}")
    vals, ids = torch.topk(row, int(topk))
    return PositionScore(
        lp,
        tuple(int(i) for i in ids.tolist()),
        tuple(float(p) for p in torch.exp(vals - lse).tolist()),
        float(readout_lse_error(row, lse)),
    )


@dataclass(frozen=True)
class PromptScore:
    idx: int
    # Forced positions 0-based, up to the spec's last scored one: a backend
    # need not decode past it (``ScoringSpec.positions(prompt).stop``).
    positions: tuple[PositionScore, ...]


@dataclass(frozen=True)
class ScoreResult:
    """A backend's answer to one ``score(spec)``: the spec it scored (by
    fingerprint) and every prompt's positions."""

    spec_fingerprint: dict
    prompts: tuple[PromptScore, ...]
    extra: dict = field(default_factory=dict, compare=False)


# ── the protocol ────────────────────────────────────────────────────────────


@runtime_checkable
class CalibrationBackend(Protocol):
    "The engine-specific calibration interface: apply allocations and score a specification."

    name: str

    def apply(self, allocation: Allocation | None) -> None: ...

    def score(self, spec: ScoringSpec) -> ScoreResult: ...


# ── the metric, and the scorer every measurement goes through ───────────────


def per_prompt_divergence(
    spec: ScoringSpec, reference: ScoreResult, arm: ScoreResult
) -> dict[int, float]:
    "Return each prompt's divergence between the arm and reference scores."
    return {i: v for i, (v, _e) in per_prompt_scores(spec, reference, arm).items()}


def per_prompt_scores(
    spec: ScoringSpec, reference: ScoreResult, arm: ScoreResult
) -> dict[int, tuple[float, float]]:
    "Return each prompt's divergence and its rounding bound."
    from tkv.calibration._rounding import U

    want = spec.fingerprint()
    for label, res in (("reference", reference), ("arm", arm)):
        if res.spec_fingerprint != want:
            raise ValueError(f"the {label} result was scored under a different spec")
    ref_by = {p.idx: p for p in reference.prompts}
    out: dict[int, tuple[float, float]] = {}
    for prompt, ps in zip(spec.prompts, arm.prompts, strict=True):
        if ps.idx != prompt.idx:
            raise ValueError(f"arm prompts out of spec order at {ps.idx} != {prompt.idx}")
        rp = ref_by[prompt.idx]
        vals, errs = [], []
        for pos in spec.positions(prompt):
            r, a = rp.positions[pos], ps.positions[pos]
            tv = tv_truncated(
                list(r.topk_ids),
                list(r.topk_probs),
                list(a.topk_ids),
                list(a.topk_probs),
                lse_errors=(r.lse_error, a.lse_error),
            )
            if math.isfinite(tv["tv_estimate"]):
                vals.append(tv["tv_estimate"])
                errs.append(tv["tv_estimate_error"])
        if not vals:
            raise ValueError(f"prompt {prompt.idx}: no finite scored position")
        v = math.fsum(vals) / len(vals)
        out[prompt.idx] = (v, math.fsum(errs) / len(errs) + 2.0 * U * abs(v))
    return out


class SpecScorer:
    "Combines a backend and scoring spec into calibration measurement methods."

    def __init__(
        self, backend: CalibrationBackend, spec: ScoringSpec, *, cache_dir: str | None = None
    ):
        if not isinstance(backend, CalibrationBackend):
            raise TypeError(f"{type(backend).__name__} does not implement CalibrationBackend")
        self.backend, self.spec = backend, spec
        self.n_chunks = 1
        self._ref: dict[int, PromptScore] = {}
        #: The fingerprint a reference score came back under when it was not
        #: the spec's, so every result built on it carries it and is refused.
        self._ref_drift: dict | None = None
        self._cache: dict[Allocation, dict[int, float]] = {}
        self._rounding: dict[Allocation, dict[int, float]] = {}
        self.calls: list[tuple[int, float]] = []
        self._dir = None
        if cache_dir is not None:
            from pathlib import Path

            self._dir = Path(cache_dir) / spec.prompt_set_sha256[:24]
            self._dir.mkdir(parents=True, exist_ok=True)
            self._load_reference()

    @property
    def name(self) -> str:
        return self.backend.name

    # ── the persistent cache ───────────────────────────────────────────────

    def _alloc_file(self, a: Allocation):
        return self._dir / f"{hashlib.sha256(a.name().encode()).hexdigest()[:24]}.json"

    def _load_reference(self) -> None:
        import pickle

        f = self._dir / "reference.pkl"
        if f.exists():
            self._ref.update(pickle.loads(f.read_bytes()))

    def _save(self, path, blob: bytes) -> None:
        tmp = path.with_name(f".{path.name}.tmp")
        tmp.write_bytes(blob)
        tmp.replace(path)

    def _load_alloc(self, a: Allocation) -> None:
        if self._dir is None or a in self._cache:
            return
        f = self._alloc_file(a)
        if f.exists():
            doc = json.loads(f.read_text())
            self._hold(a, {int(i): (v, e) for i, (v, e) in doc["scores"].items()})

    def _save_alloc(self, a: Allocation) -> None:
        if self._dir is None:
            return
        doc = {
            "allocation": a.name(),
            "scores": {str(i): [v, self._rounding[a][i]] for i, v in self._cache[a].items()},
        }
        self._save(self._alloc_file(a), json.dumps(doc).encode())

    # ── scoring ────────────────────────────────────────────────────────────

    def reference(self, prompt_ids: Iterable[int] | None = None) -> ScoreResult:
        """The unquantized reference over ``prompt_ids`` (default: the whole
        spec), scoring only the prompts not already held."""
        want = (
            [p.idx for p in self.spec.prompts]
            if prompt_ids is None
            else [int(i) for i in prompt_ids]
        )
        todo = [i for i in want if i not in self._ref]
        if todo:
            sub = self.spec if len(todo) == len(self.spec.prompts) else self.spec.restrict(todo)
            self.backend.apply(None)
            got = self.backend.score(sub)
            if got.spec_fingerprint != sub.fingerprint():
                self._ref_drift = got.spec_fingerprint
            self._ref.update({p.idx: p for p in got.prompts})
            if self._dir is not None:
                import pickle

                self._save(self._dir / "reference.pkl", pickle.dumps(self._ref))
        sub = self.spec if prompt_ids is None else self.spec.restrict(want)
        fp = self._ref_drift if self._ref_drift is not None else sub.fingerprint()
        return ScoreResult(fp, tuple(self._ref[p.idx] for p in sub.prompts))

    def per_prompt(
        self, alloc: Mapping | Allocation, prompt_ids: Iterable[int] | None = None
    ) -> dict[int, float]:
        import time

        a = alloc if isinstance(alloc, Allocation) else Allocation.of(alloc)
        want = (
            [p.idx for p in self.spec.prompts]
            if prompt_ids is None
            else [int(i) for i in prompt_ids]
        )
        self._load_alloc(a)
        held = self._cache.setdefault(a, {})
        todo = [i for i in want if i not in held]
        if todo:
            sub = self.spec if len(todo) == len(self.spec.prompts) else self.spec.restrict(todo)
            ref_sub = self.reference([p.idx for p in sub.prompts])
            # The switch is timed with the score: it is per-call overhead a
            # race pays on every block, and the block size is fit to it.
            t0 = time.perf_counter()
            self.backend.apply(a)
            arm = self.backend.score(sub)
            self.calls.append((len(sub.prompts), time.perf_counter() - t0))
            self._hold(a, per_prompt_scores(sub, ref_sub, arm))
            self._save_alloc(a)
        return {i: held[i] for i in want}

    def held(self, alloc: Mapping | Allocation) -> set[int]:
        """The prompts ``alloc`` is already scored on (here or on disk)."""
        a = alloc if isinstance(alloc, Allocation) else Allocation.of(alloc)
        self._load_alloc(a)
        return set(self._cache.get(a, {}))

    def _hold(self, a: Allocation, got: Mapping[int, tuple[float, float]]) -> None:
        """Keep each prompt's first score and its rounding bound together."""
        held = self._cache.setdefault(a, {})
        err = self._rounding.setdefault(a, {})
        for i, (v, e) in got.items():
            if i not in held:
                held[i], err[i] = v, e

    def per_prompt_rounding(
        self, alloc: Mapping | Allocation, prompt_ids: Iterable[int] | None = None
    ) -> dict[int, float]:
        """``{idx: rounding bound}`` of the scores :meth:`per_prompt` returns
        for the same arguments (scoring any not yet held)."""
        a = alloc if isinstance(alloc, Allocation) else Allocation.of(alloc)
        want = list(self.per_prompt(a, prompt_ids))
        return {i: self._rounding[a][i] for i in want}

    def measure_full(self, alloc, *, capture: bool = False) -> float:
        d = self.per_prompt(alloc)
        return math.fsum(d.values()) / len(d)

    def measure_components(self, alloc, prompt_ids: Iterable[int] | None = None):
        d = self.per_prompt(alloc, prompt_ids)
        return [
            (d[p.idx], 0.0, len(self.spec.positions(p))) for p in self.spec.prompts if p.idx in d
        ]


# ── the registry ────────────────────────────────────────────────────────────

#: The entry-point group a calibration backend registers in. Each entry point
#: names a factory that takes keyword arguments (``model``, ``store``,
#: ``basis``, ``workdir``, ``prefill_chunk``, ``device``; others are
#: backend-specific) and returns a :class:`CalibrationBackend`. The package
#: that ships a backend registers it, tkv's own ``hf`` included, so this module
#: names no backend and depends on no engine.
BACKEND_GROUP = "tkv.calibration_backends"


def installed_backends() -> dict[str, EntryPoint]:
    "Return the installed calibration backends by entry-point name."
    found: dict[str, EntryPoint] = {}
    for ep in entry_points(group=BACKEND_GROUP):
        prior = found.setdefault(ep.name, ep)
        if prior.value != ep.value:
            raise RuntimeError(
                f"calibration backend {ep.name!r} is registered twice in {BACKEND_GROUP!r}: "
                f"{prior.value!r} and {ep.value!r}; uninstall one"
            )
    return found


def load_backend(name: str, **kw) -> CalibrationBackend:
    """Build the named backend, refusing loudly if it is not installed."""
    eps = installed_backends()
    if name not in eps:
        raise ValueError(
            f"calibration backend {name!r} is not installed; installed: "
            f"{sorted(eps) or 'none'} (entry points in group {BACKEND_GROUP!r}, "
            f"registered by the package that ships each backend)"
        )
    ep = eps[name]
    try:
        build = ep.load()
    except (ImportError, AttributeError) as e:
        raise RuntimeError(
            f"calibration backend {name!r} is registered as {ep.value!r}, which does not "
            f"load ({type(e).__name__}: {e})"
        ) from e
    backend = build(**kw)
    if not isinstance(backend, CalibrationBackend):
        raise TypeError(f"{ep.value}() returned a {type(backend).__name__}")
    return backend
