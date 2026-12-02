"""Introspection — turn a RawDataset into a compact schema preview.

Feeds the visual mapper: table list, per-column name+type+samples, row counts,
and a handful of sample rows per table. Never ships the full row payload (a
46 MB Access DB would blow the response) — just enough to drive the UI.
"""

from __future__ import annotations

from typing import Any

from agntspace.imports.adapters.base import RawDataset

__all__ = ["introspect"]


def introspect(dataset: RawDataset, *, sample_rows: int = 5) -> dict[str, Any]:
    tables = []
    for t in dataset.tables:
        tables.append({
            "name": t.name,
            "row_count": len(t.rows),
            "columns": [
                {"name": c.name, "type": c.type, "samples": c.samples[:sample_rows]}
                for c in t.columns
            ],
            "sample_rows": t.rows[:sample_rows],
        })
    return {
        "source_type": dataset.source_type,
        "source_path": dataset.source_path,
        "extracted_at": dataset.extracted_at,
        "tables": tables,
        "total_tables": len(tables),
    }
