# SPDX-License-Identifier: Apache-2.0
"Resolve the kernel combos required for precompilation."

from __future__ import annotations

import os
import sys
from typing import NamedTuple

from tkv.config import tkv_flags


class BwCombo(NamedTuple):
    """One kernel combo: a width pair plus each side's codec family."""

    k_bits: int
    v_bits: int
    vq_k: bool = False
    vq_v: bool = False

    @property
    def tag(self) -> str:
        """Short label for logs and the marker slug."""
        return f"k{self.k_bits}v{self.v_bits}" + (
            "" if not (self.vq_k or self.vq_v) else f"vq{int(self.vq_k)}{int(self.vq_v)}"
        )


def _load_served(raw_bits: str):
    "Load calibration data used to determine served widths and codecs."
    from tkv.runtime.calibration import load_calibration_file

    path = tkv_flags().calibration_file
    smart = bool(raw_bits) and "." in raw_bits
    if not path:
        if smart:
            sys.exit(
                f"ERROR: TKV_BITS={raw_bits!r} requests smart-mix but "
                f"TKV_CALIBRATION_FILE is unset. Either set the calibration "
                f"store path, or use an int TKV_BITS for uniform precompile."
            )
        return None
    if not os.path.isfile(path):
        sys.exit(f"ERROR: TKV_CALIBRATION_FILE={path!r} does not exist.")
    return load_calibration_file(path)


def resolve_bw_combos(
    k_bits: int,
    v_bits: int,
    vq_override: tuple[bool, bool] | None = None,
    *,
    scalar_peers: bool = True,
) -> list[BwCombo]:
    "Return the sorted, deduplicated kernel combos this deployment can request."
    raw = tkv_flags().bits or ""
    served = _load_served(raw)
    peers = _with_scalar_peers if scalar_peers else sorted
    if served is None:
        if vq_override is None:
            return [BwCombo(k_bits, v_bits)]
        return peers([BwCombo(k_bits, v_bits, *vq_override)])
    widths = served.allocation or {int(lid): (k_bits, v_bits) for lid in served.layers()}
    combos = set()
    for k, v in widths.values():
        if vq_override is not None:
            combos.add(BwCombo(k, v, *vq_override))
        else:
            combos.add(BwCombo(k, v, served.codec(k) == "vq2", served.codec(v) == "vq2"))
    return peers(sorted(combos))


def _with_scalar_peers(combos: list[BwCombo]) -> list[BwCombo]:
    "Add scalar combos for widths with vq2 combos."
    out = set(combos)
    out.update(BwCombo(c.k_bits, c.v_bits) for c in combos if c.vq_k or c.vq_v)
    return sorted(out)


def _vq2_where_servable(c: BwCombo) -> BwCombo:
    "Return the combo using vq2 where each width supports it."
    from tkv.core import VQ2_SERVABLE_BIT_WIDTHS

    return BwCombo(
        c.k_bits, c.v_bits, c.k_bits in VQ2_SERVABLE_BIT_WIDTHS, c.v_bits in VQ2_SERVABLE_BIT_WIDTHS
    )


def _raced_combos(
    raw: str, vq_override: tuple[bool, bool] | None, *, scalar_peers: bool
) -> list[BwCombo]:
    "Return the uniform pairs the race at budget ``raw`` serves, in the store's codecs."
    from tkv.runtime.smartmix import uniform_pairs

    if not raw.isdigit():
        sys.exit(f"ERROR: --race needs the budget as an int TKV_BITS, not {raw!r}.")
    served = _load_served(raw)
    if served is None:
        sys.exit("ERROR: --race needs TKV_CALIBRATION_FILE naming a store of the shape.")
    combos = [
        BwCombo(k, v, *(vq_override or (served.codec(k) == "vq2", served.codec(v) == "vq2")))
        for k, v in uniform_pairs(served.store, int(raw))
    ]
    return _with_scalar_peers(combos) if scalar_peers else combos


def store_servable_combos(
    *,
    scalar_peers: bool = True,
    uniform_only: bool = False,
    vq_override: tuple[bool, bool] | None = None,
    served: bool = False,
    race: bool = False,
    every_codec: bool = False,
) -> list[BwCombo]:
    "Return kernel combos supported by the configured calibration store."
    if every_codec:
        scalar = store_servable_combos(
            scalar_peers=False,
            uniform_only=uniform_only,
            vq_override=(False, False),
            served=served,
            race=race,
        )
        return sorted(set(scalar) | {_vq2_where_servable(c) for c in scalar})
    if served:
        raw = tkv_flags().bits or "4"
        if uniform_only and "." in raw:
            sys.exit(
                f"ERROR: --served --uniform-only needs a uniform TKV_BITS, not {raw!r}: "
                "a smart-mix budget names one model's per-layer allocation."
            )
        # The store is loaded, so the widths are its per-layer view of TKV_BITS
        # (``ServedCalibration.allocation``); 4/4 only stands in for an unset one.
        combos = resolve_bw_combos(4, 4, vq_override, scalar_peers=scalar_peers)
        if not race:
            return combos
        return sorted({*combos, *_raced_combos(raw, vq_override, scalar_peers=scalar_peers)})

    from tkv.runtime.calibration import load_calibration_file
    from tkv.runtime.smartmix import table

    served = load_calibration_file()
    if served is None:
        sys.exit("ERROR: --from-store needs TKV_CALIBRATION_FILE naming the store to bake for.")

    def combo(k: int, v: int) -> BwCombo:
        if vq_override is not None:
            return BwCombo(k, v, *vq_override)
        return BwCombo(k, v, served.codec(k) == "vq2", served.codec(v) == "vq2")

    combos: set[BwCombo] = set()
    for w in range(2, 9):
        try:
            combos.add(combo(w, w))
        except (KeyError, ValueError, RuntimeError):
            continue  # a width the store has no entry for cannot be served
    t = {} if uniform_only else (table(served.store, served.basis) or {})
    recorded = list((t.get("verdicts") or {}).values())
    if t.get("pin"):
        recorded.append({"allocation": t["pin"]["allocation"]})
    for verdict in recorded:
        for k, v in (verdict.get("allocation") or {}).values():
            combos.add(combo(int(k), int(v)))
        if verdict.get("uniform"):
            combos.add(combo(*(int(b) for b in verdict["uniform"])))
    return _with_scalar_peers(sorted(combos)) if scalar_peers else sorted(combos)
