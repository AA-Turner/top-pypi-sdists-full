# SPDX-License-Identifier: Apache-2.0
"""Per-cell codebook scale audit for a calibration store's entries.

The public names are re-exported by :mod:`tkv.runtime.calibration`.
"""

from __future__ import annotations

from typing import Any

#: Peer-scale tolerance: a cell's centroid abs-max may deviate from the
#: median of its same-(side, bit-width) peers by at most this factor, unless
#: the cell's own measurement clears it (:func:`_measured_sound`).
#: The line has to sit above the ordinary per-layer spread of a healthy
#: bundle and below the smallest defect this guard exists to catch — a
#: codebook fitted at the wrong octave (0.5x/2x/4x/...). Each reported
#: line prints the cell's own ratio-to-median, and
#: ``tests/test_bundle_peer_scale_guard.py`` pins both sides of the window.
PEER_SCALE_TOL = 1.5

#: Smallest peer group the guard will judge. Below this a median is not
#: robust to a single outlier, so the group is left UNAUDITED rather than
#: judged weakly — see :func:`peer_scale_coverage`.
PEER_SCALE_MIN_GROUP = 3


def _entry_layers(store: dict):
    for key, entry in (store.get("calibrations") or {}).items():
        layers = entry.get("layers")
        if isinstance(layers, dict):
            yield key, layers


def peer_scale_violations(store: dict, *, tol: float = PEER_SCALE_TOL) -> list[str]:
    "Audit calibration entries for per-cell codebook scale outliers."
    out: list[str] = []
    for key, layers in _entry_layers(store):
        out += [f"{key}: {m}" for m in _peer_scale_violations(layers, tol=tol)]
    return out


def _measured_sound(cell: dict) -> bool:
    """The fit measured this cell's served codebook no worse than the analytic one on its data.

    The abs-max is the outermost centroid, which follows the extreme tail of a
    layer's data: a heavy-tailed layer's sits well off its peers' while its
    codebook is the right one for that data. A codebook fitted at the wrong
    octave spans s times the data range at the same level count and loses
    log2(s) bits, so on its own capture it reconstructs worse than the analytic
    codebook. A cell with no such measurement is judged by its scale alone.
    """
    served, gauss = cell.get("served_mse"), cell.get("gauss_mse")
    return served is not None and gauss is not None and float(served) <= float(gauss)


def _peer_scale_violations(cents: dict, *, tol: float) -> list[str]:
    "Detect per-entry centroid scale outliers among peer layers."
    per_key: dict[tuple[str, Any], dict[str, float]] = {}
    per_key_mse: dict[tuple[str, Any], dict[str, float]] = {}
    sound: set[tuple[str, str]] = set()
    for lid, block in cents.items():
        if not str(lid).isdigit() or not isinstance(block, dict):
            continue
        for key, cell in block.items():
            if "_bits_" not in key or not isinstance(cell, dict):
                continue
            c = cell.get("centroids")
            if not c:
                continue
            group = (key, block.get("head_dim"))
            per_key.setdefault(group, {})[str(lid)] = max(abs(float(x)) for x in c)
            if _measured_sound(cell):
                sound.add((key, str(lid)))
            cm = cell.get("calib_mse")
            if cm is not None:
                per_key_mse.setdefault(group, {})[str(lid)] = float(cm)

    def _median(vals: list[float]) -> float:
        vals = sorted(vals)
        mid = len(vals) // 2
        return vals[mid] if len(vals) % 2 else 0.5 * (vals[mid - 1] + vals[mid])

    violations: list[str] = []
    for (key, _dim), per_layer in sorted(per_key.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        if len(per_layer) < PEER_SCALE_MIN_GROUP:
            continue
        med = _median(list(per_layer.values()))
        if med <= 0:
            continue
        mse_peers = per_key_mse.get((key, _dim), {})
        mse_med = (
            _median(list(mse_peers.values())) if len(mse_peers) >= PEER_SCALE_MIN_GROUP else None
        )
        # calib_mse alone can't corroborate a rescue (it's stale for a cell
        # edited after fitting) -- also require the flagged layer be a real
        # boundary position (min/max layer index in this peer group).
        boundary_lids = {min(per_layer, key=int), max(per_layer, key=int)}
        for lid, am in sorted(per_layer.items(), key=lambda kv: int(kv[0])):
            ratio = am / med
            if (ratio <= tol and ratio >= 1.0 / tol) or (key, lid) in sound:
                continue
            lid_mse = mse_peers.get(lid)
            if (
                lid in boundary_lids
                and mse_med is not None
                and mse_med > 0
                and lid_mse is not None
                and lid_mse <= mse_med * tol
            ):
                continue  # boundary layer, well-fit -- not a bug
            violations.append(
                f"layer {lid} {key}: centroid abs-max {am:.6g} is "
                f"{ratio:.3f}x the peer median {med:.6g} "
                f"(tol {tol}x, judged against n={len(per_layer)} peers)"
            )
    return violations


def peer_scale_coverage(store: dict, *, min_group: int = PEER_SCALE_MIN_GROUP) -> list[str]:
    "Report which peer groups were audited or unaudited."
    out: list[str] = []
    for ekey, cents in _entry_layers(store):
        per_key: dict[tuple[str, Any], int] = {}
        for lid, block in cents.items():
            if not str(lid).isdigit() or not isinstance(block, dict):
                continue
            for key, cell in block.items():
                if "_bits_" not in key or not isinstance(cell, dict) or not cell.get("centroids"):
                    continue
                group = (key, block.get("head_dim"))
                per_key[group] = per_key.get(group, 0) + 1
        for (key, dim), n in sorted(per_key.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
            mark = "UNAUDITED" if n < min_group else "audited"
            out.append(
                f"{mark}: {ekey} {key} head_dim={dim} n={n} layer(s) (min_group={min_group})"
            )
    return out
