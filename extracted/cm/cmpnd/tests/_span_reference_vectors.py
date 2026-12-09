"""The golden span-reference vectors the SDK's emitter and resolver are held to
(``docs/schemas/span-references/vectors.json``)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

VECTORS_PATH = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "span-references" / "vectors.json"


def load_vectors() -> list[dict[str, Any]]:
    return json.loads(VECTORS_PATH.read_text())["cases"]
