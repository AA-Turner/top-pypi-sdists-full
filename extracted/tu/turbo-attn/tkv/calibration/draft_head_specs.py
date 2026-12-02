#!/usr/bin/env python3
"Add a ``draft_head_layers`` table to each calibration store entry."

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from tkv.bundle.draft_heads import (
    alias_target,
    default_draft_head_layers,
    stamp_meta,
)
from tkv.bundle.draft_heads import (
    file_default_draft_heads as file_default_draft_heads,
)


def migrate(store: dict[str, Any]) -> dict[str, Any]:
    "Add default draft-head specifications to each calibration entry in place."
    from tkv.bundle.schema import SCHEMA_VERSION

    sv = store.get("schema_version")
    if sv != SCHEMA_VERSION:
        raise SystemExit(
            f"Expected schema_version={SCHEMA_VERSION}, got {sv!r}. "
            "Regenerate the store with the current calibration pipeline first."
        )
    target = alias_target(store)
    if target is None:
        raise SystemExit("The store serves no full-attention layers — nothing to alias to.")
    for key, entry in (store.get("calibrations") or {}).items():
        if entry.get("draft_head_layers"):
            print(f"{key} already has draft_head_layers; unchanged")
            continue
        specs = default_draft_head_layers(store, entry)
        if specs is None:
            raise SystemExit(
                f"{key} has no layer {target} cells/scales to copy inline; a draft "
                f"head must carry its own calibration."
            )
        entry["draft_head_layers"] = specs
        print(f"  {key}: {len(specs)} draft-head spec(s) aliasing layer {target}")
    store.setdefault("model", {}).pop("draft_head_meta", None)
    stamp_meta(
        store,
        target,
        "draft_head_layers added by draft_head_specs.py, with inline cells and "
        "scales copied from alias_to_layer in each entry; replace with a "
        "dedicated draft-head fit to override.",
    )
    return store


def main():
    """CLI entry point: add draft_head_layers to every entry of a store."""
    from tkv.runtime.calibration_store import update_store

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", required=True, help="calibration store (.json), updated in place")
    args = ap.parse_args()
    if not Path(args.store).exists():
        sys.exit(f"store not found: {args.store}")
    update_store(args.store, {}, migrate)
    print(f"updated {args.store}")


if __name__ == "__main__":
    main()
