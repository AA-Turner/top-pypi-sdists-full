# @scry.bind impl.bmk4-versions~00000000 spec.benchmark-version-stamps~4d5aa281#FR4
# @scry.bind impl.bmk4-versions~00000001 spec.benchmark-version-stamps~4d5aa281#FR5
# @scry.bind impl.bmk4-versions~00000002 spec.benchmark-version-stamps~4d5aa281#FR6
"""S-BMK4 version-stamp utilities.

Implements spec.benchmark-version-stamps~4d5aa281:
  FR4 — compute_mixed_versions: detect multi-version task runs
  FR5 — assert_estimate_version_immutable: guard estimate-version fields
  FR6 — WAKES_TSV_VERSION_COLUMNS: tuple of the four version column names

Public surface:
  WAKES_TSV_VERSION_COLUMNS  tuple of four column names (model, reflect_commit,
                              reflect_version_tag, wake_md_git_sha)
  compute_mixed_versions(wake_ids, wakes_tsv_path)  -> bool
  assert_estimate_version_immutable(original_extras, revised_extras) -> None
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from agent.runtime.benchmark.bmk1_schema import ConformanceError


# ---------------------------------------------------------------------------
# Public constant (FR6)
# ---------------------------------------------------------------------------

WAKES_TSV_VERSION_COLUMNS: tuple[str, ...] = (
    "model",
    "reflect_commit",
    "reflect_version_tag",
    "wake_md_git_sha",
)

# Minimum number of columns in a post-S-BMK4 wakes.tsv row.
# Rows with fewer columns are pre-S-BMK4 and are excluded from version sets.
_MIN_VERSION_COLUMNS = 13


# ---------------------------------------------------------------------------
# FR4 — compute_mixed_versions
# ---------------------------------------------------------------------------


def compute_mixed_versions(
    wake_ids: list[str],
    wakes_tsv_path: Path,
) -> bool:
    """FR4: Return True if wake_ids span more than one (model, reflect_version_tag) pair.

    Reads *wakes_tsv_path*, filters to rows where wake_id is in *wake_ids*,
    and collects the set of (model, reflect_version_tag) pairs.
    Returns True if the set has 2+ distinct pairs, False otherwise.

    Rules:
    - Returns False (not mixed) if wake_ids is empty or all matching rows
      share the same (model, reflect_version_tag) pair.
    - Rows with model='unknown' or reflect_version_tag='unknown' are
      included as-is; 'unknown' is treated as a distinct value.
    - Rows from before S-BMK4 (fewer than 13 columns) are excluded from
      the contributing version set (INV-BMK4-FOUR-COLUMNS grandfathering).
    - If wakes_tsv_path does not exist or wake_ids is empty, returns False.
    """
    if not wake_ids:
        return False
    if not wakes_tsv_path.exists():
        return False

    wake_id_set = set(wake_ids)
    version_pairs: set[tuple[str, str]] = set()

    with wakes_tsv_path.open(encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader, None)
        if header is None:
            return False

        # Build column index map from actual header
        col_index = {name: i for i, name in enumerate(header)}
        wake_id_col = col_index.get("wake_id", 0)
        model_col = col_index.get("model", 9)
        version_tag_col = col_index.get("reflect_version_tag", 11)

        for row in reader:
            if len(row) < _MIN_VERSION_COLUMNS:
                # Pre-S-BMK4 row — skip (grandfathered)
                continue
            if row[wake_id_col] not in wake_id_set:
                continue
            model = row[model_col] if model_col < len(row) else "unknown"
            version_tag = (
                row[version_tag_col] if version_tag_col < len(row) else "unknown"
            )
            version_pairs.add((model, version_tag))

    return len(version_pairs) > 1


# ---------------------------------------------------------------------------
# FR5 — assert_estimate_version_immutable
# ---------------------------------------------------------------------------


def assert_estimate_version_immutable(
    original_extras: dict[str, Any],
    revised_extras: dict[str, Any],
) -> None:
    """FR5: Raise ConformanceError if estimate_model or estimate_reflect_version
    changed between original_extras and revised_extras.

    INV-BMK4-ESTIMATE-VERSION-IMMUTABLE: these fields are set at declaration
    and never revised.

    Args:
        original_extras: The extras dict at declaration time.
        revised_extras:  The extras dict being checked for immutability.

    Raises:
        ConformanceError: if either estimate-version field changed.
    """
    for field in ("estimate_model", "estimate_reflect_version"):
        orig_val = original_extras.get(field)
        new_val = revised_extras.get(field)
        if orig_val != new_val:
            raise ConformanceError(
                f"INV-BMK4-ESTIMATE-VERSION-IMMUTABLE: {field!r} changed "
                f"from {orig_val!r} to {new_val!r}. Estimate-version fields "
                f"are set at declaration and must not be revised."
            )
