"""Pinned public compatibility candidates. Listing them never contacts the Hub."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from lazaret_ml.hub.source import parse_model_ref

CATALOG = Path(__file__).resolve().parents[1] / "data" / "benchmark-models.json"


def catalog() -> dict[str, dict[str, Any]]:
    models = {}
    for row in json.loads(CATALOG.read_text(encoding="utf-8")):
        repo = row["repo"]
        if repo in models or not re.fullmatch("[0-9a-f]{40}", row["revision"]):
            raise ValueError(f"Invalid or duplicate revision for {repo}")
        ref = parse_model_ref(repo, row["revision"])
        models[repo] = {**row, "url": f"{ref.url}/tree/{ref.revision}"}
    return models


def select(names: list[str], budget_mib: int) -> list[dict[str, Any]]:
    models = catalog()
    if not names or len(names) != len(set(names)):
        raise ValueError("Choose distinct catalog entries")
    selected = []
    for name in names:
        if name not in models:
            raise ValueError(f"{name} is missing from the benchmark catalog")
        selected.append(models[name])
    size = sum(row["bytes"] for row in selected)
    if size > budget_mib * 1024**2:
        raise ValueError(f"Catalog files total {size} bytes, over the {budget_mib} MiB budget")
    return selected
