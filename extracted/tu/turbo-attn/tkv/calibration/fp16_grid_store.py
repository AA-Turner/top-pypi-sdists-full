# SPDX-License-Identifier: Apache-2.0
"""Move a store's scalar Lloyd and vq2 tables onto the fp16 grid, without captures.

A store fitted before the fp16 grid (``calibrate_online.CENTROID_GRID``) holds
fp32 tables, which the tensor-core decode bodies stage as three fp16 terms.
This rounds every Lloyd cell's entries to fp16, recomputes its boundaries as
the fp32 midpoints of the rounded entries and records ``centroid_grid`` in
each entry's calibration meta. It is the capture-free path; a refit from
captures (``refit_from_capture``) runs Lloyd on the grid instead. The cells'
recorded MSEs are the fp32 fit's. A rounded store is a new artifact and
serves only after its model re-qualifies.

    python -m tkv.calibration.fp16_grid_store IN.json OUT.json
"""

from __future__ import annotations

import argparse

from tkv.calibrate_online import CENTROID_GRID, grid_boundaries, on_fp16_grid


def round_store(store: dict) -> int:
    """Round ``store``'s Lloyd and vq2 cells in place; returns the number of cells."""
    from tkv.bundle.schema import iter_cells

    lloyd = {
        k for k, e in (store.get("calibrations") or {}).items() if e.get("quantizer") == "lloyd"
    }
    import torch

    from tkv.calibrate_online import fp16_grid

    vq2 = {k for k, e in (store.get("calibrations") or {}).items() if e.get("quantizer") == "vq2"}
    n = 0
    for key, _lid, _ck, cell in iter_cells(store):
        if key in vq2 and cell.get("vq2_centroids"):
            # The decode stages these as fp16 pairs already; on the grid the
            # compress side encodes against the same values.
            t = torch.tensor(cell["vq2_centroids"], dtype=torch.float32)
            cell["vq2_centroids"] = fp16_grid(t).tolist()
            n += 1
        if key not in lloyd:
            continue
        cell["centroids"] = on_fp16_grid(cell["centroids"])
        cell["boundaries"] = grid_boundaries(cell["centroids"])
        n += 1
    for key in lloyd | vq2:
        entry = store["calibrations"][key]
        entry["calibration"] = {**(entry.get("calibration") or {}), "centroid_grid": CENTROID_GRID}
    return n


def main(argv: list[str] | None = None) -> None:
    from tkv.runtime.calibration_store import load_store, save_store

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("dst")
    a = ap.parse_args(argv)
    store = load_store(a.src)
    n = round_store(store)
    save_store(a.dst, store)
    print(f"{a.dst}: {n} Lloyd cells on the {CENTROID_GRID} grid")


if __name__ == "__main__":
    main()
