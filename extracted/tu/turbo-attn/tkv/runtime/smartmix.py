# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Allocate per-layer KV widths using verified smart-mix verdicts."

from __future__ import annotations

import hashlib
import json
import logging
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from tkv.bundle.schema import (
    codec_for_width,
    layer_head_dim,
    served_layers,
    widths_available,
)
from tkv.runtime._knapsack import additive_knapsack
from tkv.version import get as get_version

logger = logging.getLogger(__name__)

#: The top-level store key the per-basis tables live under.
ALLOCATIONS_KEY = "allocations"

#: Codec kinds a width may be served in.
CODECS = ("lloyd", "vq2")

#: Every width a slot is priced at and may be allocated: the codec's whole
#: range (vq2 at 2-4 where the basis has a vq2 entry, scalar Lloyd above). A
#: width left out would be an allocation never considered.
ALPHABET = tuple(range(2, 9))

#: Legacy v1 candidate floors (used for ``proxy.version == 1`` stores to preserve
#: shipped verdict fingerprints).
CANDIDATE_FLOORS = (2, 3)

#: At ``bpe >= 4.0``, the v2 narrow-spread candidate generator forbids demoting a
#: slot below ``floor(bpe)`` unless its 1-bit demotion penalty is strictly below
#: this fraction of the median slot penalty.
DEMOTE_SENSITIVITY_RATIO = 0.2

#: The one race decision that licenses a mix
#: (:func:`tkv.calibration.bit_allocation._vs_uniform.decide`).
WIN = "win"

#: Fields a verdict must carry.
VERDICT_FIELDS = (
    "candidates",
    "uniform_pairs",
    "uniform",
    "chosen",
    "allocation",
    "is_uniform",
    "proxy",
    "objective",
    "race_spec_sha256",
    "replicate_spec_sha256",
)

_SIDES = ("k", "v")

Alloc = dict[str, tuple[int, int]]


class UnracedBudget(RuntimeError):
    "A fractional budget whose candidate set has no verdict."

    def __init__(self, msg: str, *, bpe: float, key=None, cands=None, pairs=None):
        super().__init__(msg)
        self.bpe, self.key, self.candidates, self.uniform_pairs = bpe, key, cands, pairs

    @property
    def needs_proxy(self) -> bool:
        return self.candidates is None


# ── byte math: the budget a bpe buys on this model ─────────────────────────
#
# Every byte count here is the engine's own: :func:`tkv.runtime.layout.page_layout`
# of the served layers at :data:`tkv.runtime.layout.SERVED_PAGE_SIZE`, the
# composite stride vLLM's mixed-precision spec and SGLang's pool reserve. The
# knapsack prices each (layer, side) at its code bytes; the per-layer norm words
# are the same for every allocation and sit outside it (``base_bytes_excluded``).


def _layout(store: Mapping, layers: Mapping):
    from tkv.runtime.layout import SERVED_PAGE_SIZE, page_layout

    lids = sorted(layers, key=int)
    return page_layout(
        int(store["model"]["num_kv_heads"]),
        [layer_head_dim(store, str(lid)) for lid in lids],
        [tuple(layers[lid]) for lid in lids],
        SERVED_PAGE_SIZE,
    )


def code_bytes(store: Mapping, lid: str, bits: int) -> int:
    """Code bytes per token of one (layer, side) at ``bits``: every KV head's
    packed vector (:func:`tkv.core.packed_dim`)."""
    from tkv.core import packed_dim

    h = int(store["model"]["num_kv_heads"])
    return packed_dim(int(bits), layer_head_dim(store, str(lid))) * h


def meta_bytes(store: Mapping) -> int:
    "Per-token norm metadata bytes across served layers."
    from tkv.runtime.layout import NORM_BYTES

    h = int(store["model"]["num_kv_heads"])
    side = ((h * NORM_BYTES + 3) // 4) * 4
    return 2 * side * len(served_layers(store))


def bpe_to_byte_budget(store: Mapping, bpe: float) -> int:
    "Convert a bits-per-element budget to bytes per token."
    from tkv.core import padded_dim

    h = int(store["model"]["num_kv_heads"])
    total = meta_bytes(store)
    for lid in served_layers(store):
        total += 2 * math.ceil(padded_dim(layer_head_dim(store, lid)) * float(bpe) / 8) * h
    return total


def allocation_bytes(store: Mapping, layers: Mapping) -> int:
    """Bytes per token the engine reserves for ``{lid: (k, v)}``: the
    composite stride of :func:`tkv.runtime.layout.page_layout`, metadata and
    alignment included."""
    return _layout(store, layers).stride


def budget_key(bpe: float) -> str:
    "Format a budget as a decimal string."
    return f"{float(bpe):g}"


# ── the tables ──────────────────────────────────────────────────────────────


def table(store: Mapping, basis: str) -> dict | None:
    """``basis``'s allocation table, or ``None``."""
    return (store.get(ALLOCATIONS_KEY) or {}).get(basis)


def proxy_of(store: Mapping, basis: str, path: str | None = None) -> dict | None:
    "Return the basis proxy from the store or local cache."
    proxy = (table(store, basis) or {}).get("proxy")
    if proxy is None and path is not None:
        proxy = _local(store, path, basis).get("proxy")
    return proxy


def proxy_costs(
    store: Mapping, basis: str, path: str | None = None
) -> dict[tuple[str, str], dict[int, float]] | None:
    """``{(layer, side): {width: cost}}`` from :func:`proxy_of`, or ``None``."""
    proxy = proxy_of(store, basis, path)
    if not proxy:
        return None
    return {
        (str(lid), side): {int(w): float(c) for w, c in row.items()}
        for lid, sides in proxy["costs"].items()
        for side, row in sides.items()
    }


def _pruned(row: Mapping[int, float]) -> dict[int, float]:
    "Remove widths dominated by a narrower, lower-cost option."
    out, best = {}, math.inf
    for w in sorted(row):
        if row[w] < best:
            out[w], best = row[w], row[w]
    return out


def _solve_delta(
    store: Mapping,
    slots: list[tuple[str, str]],
    delta: Mapping[tuple[str, str], Mapping[int, float]],
    bpe: float,
) -> tuple[tuple, float] | None:
    alphabet = sorted({w for row in delta.values() for w in row})
    if not alphabet:
        return None
    try:
        widths, obj = additive_knapsack(
            slots=slots,
            alphabet=alphabet,
            delta=delta,
            cost=lambda s, w: code_bytes(store, s[0], w),
            budget_bytes=bpe_to_byte_budget(store, bpe),
            base_bytes_excluded=meta_bytes(store),
        )
    except ValueError:
        return None
    return tuple(sorted(widths.items())), obj


def _narrow_spread_candidates(
    store: Mapping,
    costs: Mapping[tuple[str, str], Mapping[int, float]],
    layers: list[str],
    bpe: float,
) -> list[tuple[Alloc, float]]:
    """Promotion-only and narrow-spread (+/-1 bit) candidates for v2 proxies.

    At ``bpe >= 4.0``:
    - Candidate 1 (narrow-spread around ``base = floor(bpe)``): allows ``{base, base+1}``
      and permits demoting a slot to ``base - 1`` only when its demotion penalty is
      strictly below ``DEMOTE_SENSITIVITY_RATIO * median_penalty``.
    - Candidate 2: for ``bpe < base + 0.5``, promotes from the uniform asymmetric
      ``K(base)V(base-1)`` ladder (``K in {base, base+1}``, ``V in {base-1, base, base+1}``);
      for ``bpe >= base + 0.5``, strict zero-demotion promotion-only (``{base, base+1}``).
    At ``bpe < 4.0``:
    - Narrow-spread ``[floor, floor + 2]`` over :data:`CANDIDATE_FLOORS`.
    """
    slots = [(lid, side) for lid in layers for side in _SIDES]
    max_w = max(ALPHABET)
    found: dict[tuple, float] = {}

    if float(bpe) >= 4.0:
        base = min(max_w, int(math.floor(float(bpe))))
        hi = min(max_w, base + 1)

        # Candidate 1: narrow-spread (+/-1 bit) with 0.2x median demotion gate
        pens = [
            costs[s][base - 1] - costs[s][base]
            for s in slots
            if (base - 1) in costs[s] and base in costs[s]
        ]
        med_pen = sorted(pens)[len(pens) // 2] if pens else 0.0
        delta_narrow: dict[tuple[str, str], dict[int, float]] = {}
        for s in slots:
            allowed = {base, hi}
            if base > 2 and (base - 1) in costs[s] and base in costs[s]:
                if (costs[s][base - 1] - costs[s][base]) < DEMOTE_SENSITIVITY_RATIO * med_pen:
                    allowed.add(base - 1)
            delta_narrow[s] = _pruned({w: c for w, c in costs[s].items() if w in allowed})
        res = _solve_delta(store, slots, delta_narrow, bpe)
        if res is not None:
            found.setdefault(*res)

        # Candidate 2: promotion-only on asymmetric K(base)V(base-1) or uniform K(base)V(base)
        if base >= 4 and float(bpe) < base + 0.5:
            delta_asym = {
                s: _pruned(
                    {
                        w: c
                        for w, c in costs[s].items()
                        if w in ({base, hi} if s[1] == "k" else {base - 1, base, hi})
                    }
                )
                for s in slots
            }
            res2 = _solve_delta(store, slots, delta_asym, bpe)
        else:
            delta_promo = {
                s: _pruned({w: c for w, c in costs[s].items() if w in {base, hi}}) for s in slots
            }
            res2 = _solve_delta(store, slots, delta_promo, bpe)
        if res2 is not None:
            found.setdefault(*res2)
    else:
        for floor in CANDIDATE_FLOORS:
            hi = min(max_w, floor + 2)
            delta = {
                s: _pruned({w: c for w, c in costs[s].items() if floor <= w <= hi}) for s in slots
            }
            res = _solve_delta(store, slots, delta, bpe)
            if res is not None:
                found.setdefault(*res)

    ranked = sorted(found.items(), key=lambda kv: (kv[1], kv[0]))
    return [
        ({lid: (dict(key)[(lid, "k")], dict(key)[(lid, "v")]) for lid in layers}, obj)
        for key, obj in ranked
    ]


def candidates(
    store: Mapping,
    basis: str,
    bpe: float,
    *,
    path: str | None = None,
    strategy: str = "auto",
) -> list[tuple[Alloc, float]]:
    "Return proxy-optimized allocations to race at the given budget, ranked by objective."
    if strategy not in ("auto", "narrow", "legacy"):
        raise ValueError(f"unknown candidate strategy {strategy!r}; expected auto|narrow|legacy")
    proxy = proxy_of(store, basis, path)
    costs = proxy_costs(store, basis, path)
    layers = served_layers(store)
    use_narrow = strategy == "narrow" or (
        strategy == "auto" and int((proxy or {}).get("version", 1)) >= 2
    )
    if use_narrow:
        return _narrow_spread_candidates(store, costs, layers, bpe)
    slots = [(lid, side) for lid in layers for side in _SIDES]
    found: dict[tuple, float] = {}
    for floor in CANDIDATE_FLOORS:
        delta = {s: _pruned({w: c for w, c in costs[s].items() if w >= floor}) for s in slots}
        res = _solve_delta(store, slots, delta, bpe)
        if res is not None:
            found.setdefault(*res)
    ranked = sorted(found.items(), key=lambda kv: (kv[1], kv[0]))
    return [
        ({lid: (dict(key)[(lid, "k")], dict(key)[(lid, "v")]) for lid in layers}, obj)
        for key, obj in ranked
    ]


def uniform_pairs(store: Mapping, bpe: float) -> list[tuple[int, int]]:
    "Return fitting uniform width pairs that cannot be widened within the budget."
    layers = served_layers(store)
    budget = bpe_to_byte_budget(store, bpe)

    def fits(k: int, v: int) -> bool:
        return allocation_bytes(store, {lid: (k, v) for lid in layers}) <= budget

    return [
        (k, v)
        for k in ALPHABET
        for v in ALPHABET
        if fits(k, v)
        and not any(w > k and fits(w, v) for w in ALPHABET)
        and not any(w > v and fits(k, w) for w in ALPHABET)
    ]


def fingerprint(cands: list[Mapping], pairs: list) -> str:
    "Fingerprint candidate allocations and their uniform comparison pairs."
    doc = {
        "candidates": [sorted((str(lid), list(kv)) for lid, kv in c.items()) for c in cands],
        "uniform_pairs": [list(p) for p in pairs],
    }
    blob = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()[:24]


# ── validation ──────────────────────────────────────────────────────────────


def _pairs(alloc: object) -> Alloc | None:
    if not isinstance(alloc, dict):
        return None
    try:
        return {str(lid): (int(kv[0]), int(kv[1])) for lid, kv in alloc.items()}
    except (TypeError, ValueError, IndexError):
        return None


def _servable(store: Mapping, basis: str, where: str, pairs: Alloc) -> list[str]:
    served = served_layers(store)
    if sorted(pairs, key=int) != served:
        return [f"{where} covers layers {sorted(pairs, key=int)}, the store serves {served}"]
    out = []
    for lid, kv in pairs.items():
        for side, w in zip(_SIDES, kv, strict=True):
            if w not in widths_available(store, basis, lid, side):
                out.append(
                    f"{where}: layer {lid} {side}={w}, which basis {basis!r} has no "
                    f"{codec_for_width(store, basis, w)} cell for"
                )
    return out


def verdict_violations(store: Mapping, basis: str, key: str, v: object) -> list[str]:
    """Every way one verdict is malformed, disagrees with its own key, or
    records an allocation the race did not license."""
    where = f"verdict {key!r}"
    if not isinstance(v, dict):
        return [f"{where} must be an object"]
    out = [f"{where}.{f} is missing" for f in VERDICT_FIELDS if f not in v]
    if out:
        return out
    cands = [_pairs((c or {}).get("allocation")) for c in v["candidates"]]
    if not cands or any(c is None for c in cands):
        return [f"{where}.candidates must each carry an allocation"]
    pairs = [tuple(p) for p in v["uniform_pairs"]]
    if fingerprint(cands, pairs) != key:
        return [f"{where}: its candidates and uniform pairs fingerprint to another key"]
    alloc = _pairs(v["allocation"])
    if alloc is None:
        return [f"{where}.allocation must map each layer to [k, v]"]
    out += _servable(store, basis, f"{where}.allocation", alloc)
    if v["is_uniform"] is not (len(set(alloc.values())) == 1):
        out.append(f"{where}.is_uniform={v['is_uniform']!r} disagrees with its allocation")
    uni = tuple(v["uniform"]) if isinstance(v["uniform"], list) else None
    if uni not in pairs:
        out.append(f"{where}.uniform={v['uniform']!r} is not one of its uniform pairs")
    chosen = v["chosen"]
    if chosen is None:
        if any(kv != uni for kv in alloc.values()):
            out.append(f"{where}: no candidate was chosen, so it must serve the uniform {uni}")
        return out
    if not isinstance(chosen, int) or not 0 <= chosen < len(cands):
        return out + [f"{where}.chosen={chosen!r} names no candidate"]
    if cands[chosen] != alloc:
        out.append(f"{where}: its allocation is not candidate {chosen}'s")
    c = v["candidates"][chosen]
    race, rep = c.get("race") or {}, c.get("replicate") or {}
    if race.get("decision") != WIN:
        out.append(
            f"{where}: candidate {chosen} carries race decision {race.get('decision')!r}; "
            f"only a mix that won its race is served"
        )
    elif not decisive(race) and rep.get("decision") != WIN:
        out.append(
            f"{where}: candidate {chosen}'s win is marginal and its replicate decision is "
            f"{rep.get('decision')!r}; a marginal win is served only once it replicates"
        )
    return out


def decisive(race: Mapping) -> bool:
    "Return whether a race win exceeds the minimum worthwhile effect."
    bound, effect = race.get("vs_uniform_bound"), race.get("effect")
    if race.get("decision") != WIN or not bound or not isinstance(effect, (int, float)):
        return False
    return float(bound[1]) < -float(effect)


def proxy_violations(store: Mapping, where: str, proxy: object) -> list[str]:
    """Every way a proxy table is malformed or fails to price every served
    slot at every :data:`ALPHABET` width."""
    if not isinstance(proxy, dict):
        return [f"{where} must be an object"]
    out = [
        f"{where}.{f} is missing" for f in ("name", "version", "costs", "capture") if f not in proxy
    ]
    costs = proxy.get("costs") or {}
    for lid in served_layers(store):
        for side in _SIDES:
            row = (costs.get(lid) or {}).get(side) or {}
            have = sorted(int(w) for w in row)
            if have != list(ALPHABET):
                out.append(f"{where}.costs[{lid}][{side}] has widths {have}, not {list(ALPHABET)}")
            elif not all(isinstance(c, (int, float)) and math.isfinite(c) for c in row.values()):
                out.append(f"{where}.costs[{lid}][{side}] has a non-finite cost")
    return out


def allocation_violations(store: Mapping, basis: str) -> list[str]:
    "Return problems in a basis allocation table."
    t = table(store, basis)
    if t is None:
        return []
    where0 = f"{ALLOCATIONS_KEY}[{basis!r}]"
    if not isinstance(t, dict):
        return [f"{where0} must be an object"]
    out: list[str] = []
    pin = t.get("pin")
    if pin is not None:
        alloc = _pairs((pin or {}).get("allocation"))
        if alloc is None or not isinstance(pin.get("bpe"), (int, float)):
            return [f"{where0}.pin must carry a bpe and an allocation"]
        out += _servable(store, basis, f"{where0}.pin.allocation", alloc)
        if allocation_bytes(store, alloc) > bpe_to_byte_budget(store, pin["bpe"]):
            out.append(f"{where0}.pin does not fit the {pin['bpe']:g} bpe it is declared at")
    proxy = t.get("proxy")
    if proxy is not None:
        out += proxy_violations(store, f"{where0}.proxy", proxy)
    verdicts = t.get("verdicts") or {}
    if verdicts and proxy is None:
        out.append(f"{where0} carries verdicts but no proxy to compute candidates from")
    for key, v in verdicts.items():
        out += verdict_violations(store, basis, key, v)
    return out


def check_allocations(store: Mapping, basis: str, path: str) -> None:
    """Refuse a store whose ``basis`` table has any :func:`allocation_violations`."""
    problems = allocation_violations(store, basis)
    if not problems:
        return
    head = "\n  ".join(problems[:20])
    more = f"\n  ... and {len(problems) - 20} more" if len(problems) > 20 else ""
    raise RuntimeError(
        f"TKV calibration file {path} has an unservable {ALLOCATIONS_KEY}[{basis!r}] "
        f"({len(problems)} problem(s)). Recalibrate it with "
        f"`python -m tkv.auto_calibrate --smartmix --skip-centroids`.\n  {head}{more}"
    )


# ── the server-local verdict cache ──────────────────────────────────────────


def store_sha256(path: str) -> str:
    "Return the SHA-256 hash of the store file."
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def local_verdict_path(store: Mapping, path: str, basis: str) -> Path | None:
    "Return the local verdict-cache path, or None when disabled."
    from tkv.config import tkv_flags

    root = tkv_flags().smartmix_verdicts
    if not root:
        return None
    ident = {
        "model": str((store.get("model") or {}).get("path")),
        "store_sha256": store_sha256(path),
        "basis": basis,
        "tkv": get_version(),
    }
    tag = hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()[:20]
    return Path(root) / f"verdicts_{tag}.json"


def _local(store: Mapping, path: str, basis: str) -> dict:
    """The local cache document for this store and basis (``{}`` when none)."""
    if path == "<store>":
        return {}
    p = local_verdict_path(store, path, basis)
    if p is None or not p.exists():
        return {}
    return json.loads(p.read_text())


def local_verdicts(store: Mapping, path: str, basis: str) -> dict:
    """The verdicts recorded locally for this store and basis (``{}`` when none)."""
    return _local(store, path, basis).get("verdicts") or {}


def _write_local(store: Mapping, path: str, basis: str, update) -> Path:
    p = local_verdict_path(store, path, basis)
    if p is None:
        raise RuntimeError("TKV_SMARTMIX_VERDICTS is unset: there is no local smart-mix cache")
    p.parent.mkdir(parents=True, exist_ok=True)
    doc = json.loads(p.read_text()) if p.exists() else {}
    doc.setdefault("verdicts", {})
    update(doc)
    tmp = p.with_name(f".{p.name}.tmp")
    tmp.write_text(json.dumps(doc, sort_keys=True))
    tmp.replace(p)
    return p


def record_local_proxy(store: Mapping, path: str, basis: str, proxy: dict) -> Path:
    "Validate and record a proxy in the local cache."
    problems = proxy_violations(store, "proxy", proxy)
    if problems:
        raise RuntimeError("refusing to record an invalid proxy:\n  " + "\n  ".join(problems))
    return _write_local(store, path, basis, lambda doc: doc.__setitem__("proxy", proxy))


def record_local_verdict(store: Mapping, path: str, basis: str, key: str, verdict: dict) -> Path:
    "Validate and record a verdict in the local cache."
    problems = verdict_violations(store, basis, key, verdict)
    if problems:
        raise RuntimeError("refusing to record an invalid verdict:\n  " + "\n  ".join(problems))
    return _write_local(store, path, basis, lambda doc: doc["verdicts"].__setitem__(key, verdict))


# ── serving ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Allocation:
    """One allocation to serve: per-layer widths and the codec each is served in."""

    bpe: float
    layers: dict[int, tuple[int, int]]
    kinds: dict[int, tuple[str, str]]
    is_uniform: bool
    bytes_per_token: int
    budget_bytes: int
    #: The verdict it was served on, or ``"pin"``.
    verdict: str


def _allocation(store: Mapping, basis: str, bpe: float, pairs: Alloc, verdict: str) -> Allocation:
    layers = {int(lid): kv for lid, kv in sorted(pairs.items(), key=lambda x: int(x[0]))}
    used, budget = allocation_bytes(store, pairs), bpe_to_byte_budget(store, bpe)
    if used > budget:
        raise RuntimeError(
            f"TKV smart-mix @ {bpe:g} bpe: the allocation stores {used} bytes/token, over "
            f"the {budget} the budget buys"
        )
    return Allocation(
        bpe=float(bpe),
        layers=layers,
        kinds={
            lid: (codec_for_width(store, basis, k), codec_for_width(store, basis, v))
            for lid, (k, v) in layers.items()
        },
        is_uniform=len(set(layers.values())) == 1,
        bytes_per_token=used,
        budget_bytes=budget,
        verdict=verdict,
    )


def win_effect(v: Mapping) -> float | None:
    "Return the verified mix improvement, or None for uniform verdicts."
    if v.get("chosen") is None:
        return None
    c = v["candidates"][v["chosen"]]
    rep = c.get("replicate") or {}
    got = rep if rep.get("decision") == WIN else (c.get("race") or {})
    m = got.get("vs_uniform_measured")
    return float(m) if isinstance(m, (int, float)) else None


def known_win(
    store: Mapping, basis: str, bpe: float, path: str = "<store>"
) -> tuple[str, dict, str] | None:
    "Return the best verified win at a budget, or None."
    want = budget_key(bpe)
    best: tuple[float, str, dict, str] | None = None
    sources = (
        ("store", (table(store, basis) or {}).get("verdicts") or {}),
        ("local cache", local_verdicts(store, path, basis)),
    )
    for source, verdicts in sources:
        for key, v in verdicts.items():
            if want not in {budget_key(b) for b in v.get("bpe") or []}:
                continue
            if verdict_violations(store, basis, key, v):
                continue
            eff = win_effect(v)
            if eff is None:
                continue
            if allocation_bytes(store, _pairs(v["allocation"])) > bpe_to_byte_budget(store, bpe):
                continue
            if best is None or (eff, key) < best[:2]:
                best = (eff, key, v, source)
    return None if best is None else best[1:]


def solve_allocation(
    store: Mapping, bpe: float, *, basis: str, path: str = "<store>"
) -> Allocation:
    "Resolve the allocation to serve at a given budget."
    check_allocations(store, basis, path)
    t = table(store, basis) or {}
    pin = t.get("pin")
    if pin is not None:
        if abs(float(pin["bpe"]) - float(bpe)) > 1e-9:
            raise RuntimeError(f"{path} pins one allocation at {pin['bpe']:g} bpe, not {bpe:g}")
        return _allocation(store, basis, bpe, _pairs(pin["allocation"]), "pin")
    won = known_win(store, basis, bpe, path)
    if won is not None:
        return _served(store, basis, bpe, path, *won)
    proxy = proxy_of(store, basis, path)
    if proxy is None:
        raise UnracedBudget(
            f"TKV_BITS={bpe:g} (smart-mix) refused for {path} [{basis}]: there is no "
            f"smart-mix proxy table for basis {basis!r}, in the store or the local cache, so "
            f"no allocation can be proposed. Serve a uniform width (an int or k<K>v<V> "
            f"TKV_BITS), calibrate it with `python -m tkv.auto_calibrate --smartmix "
            f"--skip-centroids --budgets {bpe:g}`, or serve it on an engine that calibrates "
            f"live (arbi-serve).",
            bpe=float(bpe),
        )
    if t.get("proxy") is None:
        problems = proxy_violations(store, "the local proxy", proxy)
        if problems:
            raise RuntimeError(
                f"the local proxy for {path} is invalid:\n  " + "\n  ".join(problems)
            )
    cands = candidates(store, basis, bpe, path=path)
    pairs = uniform_pairs(store, bpe)
    if not cands or not pairs:
        raise RuntimeError(f"TKV_BITS={bpe:g}: no allocation over widths 2-8 fits its bytes")
    key = fingerprint([c for c, _ in cands], pairs)
    found = (t.get("verdicts") or {}).get(key)
    source = "store"
    if found is None:
        found, source = local_verdicts(store, path, basis).get(key), "local cache"
        if found is not None:
            problems = verdict_violations(store, basis, key, found)
            if problems:
                raise RuntimeError(
                    f"the local verdict {key} for {path} is invalid:\n  " + "\n  ".join(problems)
                )
    if found is None:
        raced = sorted({b for v in (t.get("verdicts") or {}).values() for b in v.get("bpe") or []})
        raise UnracedBudget(
            f"TKV_BITS={bpe:g} (smart-mix) for {path} [{basis}]: its candidate allocations "
            f"(fingerprint {key}) have not been raced against uniform, and an unraced mix is "
            f"never served. Race it offline with `python -m tkv.auto_calibrate --smartmix "
            f"--skip-centroids --budgets {bpe:g}`, or serve it on an engine that races live "
            f"(arbi-serve). Budgets raced in this store: "
            f"{', '.join(f'{b:g}' for b in raced) or 'none'}.",
            bpe=float(bpe),
            key=key,
            cands=[c for c, _ in cands],
            pairs=pairs,
        )
    return _served(store, basis, bpe, path, key, found, source)


def served_label(alloc: Allocation) -> str:
    "Return the report label for an allocation."
    if not alloc.is_uniform:
        return f"smart-mix @ {alloc.bpe:g} bpe"
    k, v = next(iter(alloc.layers.values()))
    if float(alloc.bpe).is_integer() or alloc.verdict == "pin":
        return f"K{k}V{v} (uniform)"
    return f"K{k}V{v} (uniform; no mix beat it at {alloc.bpe:g} bpe)"


def _served(
    store: Mapping, basis: str, bpe: float, path: str, key: str, found: Mapping, source: str
) -> Allocation:
    alloc = _allocation(store, basis, bpe, _pairs(found["allocation"]), key)
    layers = " ".join(
        f"L{lid}:K{k}{alloc.kinds[lid][0][0]}V{v}{alloc.kinds[lid][1][0]}"
        for lid, (k, v) in alloc.layers.items()
    )
    if alloc.is_uniform:
        # Not a smart-mix: no raced mix beat the best uniform, so the uniform
        # width is what is served and what it is called.
        logger.info(
            "TKV KV allocation %s [%s] @ %g bpe (verdict %s, %s): %s | %s | %d/%d bytes/token",
            path,
            basis,
            float(bpe),
            key,
            source,
            served_label(alloc),
            layers,
            alloc.bytes_per_token,
            alloc.budget_bytes,
        )
        return alloc
    logger.info(
        "TKV smart-mix %s [%s] @ %g bpe (verdict %s, %s): %s | mix beat uniform by %+.6f, "
        "verified | %d/%d bytes/token",
        path,
        basis,
        float(bpe),
        key,
        source,
        layers,
        win_effect(found),
        alloc.bytes_per_token,
        alloc.budget_bytes,
    )
    return alloc
