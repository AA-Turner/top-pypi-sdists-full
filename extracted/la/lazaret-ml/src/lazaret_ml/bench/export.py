"""Build a local dataset from the built-in public recipes only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lazaret_ml.bench import formats, matrix, quantization

CARD = """---
pretty_name: Lazaret structural development and regression checks
configs:
- config_name: headers-v1
  default: true
  data_files:
  - split: development
    path: headers-v1-development.jsonl
  - split: test
    path: headers-v1-test.jsonl
  - split: challenge
    path: headers-v1-challenge.jsonl
- config_name: quant-v1
  data_files:
  - split: development
    path: quant-v1-development.jsonl
- config_name: formats-v1
  data_files:
  - split: development
    path: formats-v1-development.jsonl
---

# Lazaret structural checks

This dataset contains decisions on small generated files. It contains no model
weights or runnable samples. Reproduce it with `lazaret bench export NEW_DIR`.
Use the same source revision for comparison. No model inference takes place.

The development split exercises byte lengths and tensor offsets. The frozen test
split covers shape, metadata and shard indices. The challenge split exercises
packed types and empty tensors. Cases share recipes and are correlated. The
public test cases are regression checks once used for tuning.

The formats suite pairs complete and truncated GGUF and ONNX files. The
GGUF parser requires NumPy. Without it, GGUF is recorded as unsupported.

Each row gives a case ID, family, expected decision and observed decision.
The quantization suite also records the raw header decision. Its explicit
scale profiles only cover the generated layouts. No runtime support is implied.
The summary counts unscored cases separately. Rates condition on scored cases
and give 95% Wilson intervals. Results say nothing about learned behaviour.
"""


def export(target: Path) -> dict[str, int]:
    """Create a fresh directory. Never copy existing results, logs or user files."""
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Choose a new directory for the benchmark export: {target}")
    runs = [matrix.run(split) for split in matrix.SPLITS]
    runs.append(quantization.benchmark())
    runs.append(formats.run())
    tables: dict[str, str] = {}
    summaries = {}
    counts = {}
    for run in runs:
        split = run["rows"][0]["split"]
        name = f"{run['suite']}-{split}"
        stats = run["summary"][split]
        if stats["overall"]["error"]:
            raise ValueError(f"{name} had input errors. Fix the run before exporting.")
        summaries[name] = {
            "lazaret": run["lazaret"],
            "manifest_sha256": run.get("manifest_sha256"),
            "scores": stats,
        }
        lines = []
        for row in run["rows"]:
            public: dict[str, Any] = {
                key: row[key] for key in ("id", "family", "expected", "observed")
            }
            if run["suite"] == "quant-v1":
                public.update(scope=row["scope"], header_accepted=row["header_accepted"])
            lines.append(json.dumps(public, sort_keys=True))
        counts[name] = len(lines)
        tables[name + ".jsonl"] = "\n".join(lines) + "\n"
    tables["summary.json"] = json.dumps(summaries, indent=2, sort_keys=True, allow_nan=False) + "\n"
    tables["README.md"] = CARD
    target.mkdir()
    for filename, text in tables.items():
        with (target / filename).open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    return counts
