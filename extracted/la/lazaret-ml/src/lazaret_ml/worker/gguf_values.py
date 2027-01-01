"""Bounded reads of GGUF values in the read-only scan worker."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import numpy as np

from lazaret_ml.formats import gguf_file
from lazaret_ml.formats.tensors import TensorError
from lazaret_ml.worker import weightdiff

QUANTS = {t.name: (kind, t) for kind, t in gguf_file.GGML_TYPES.items() if t.layout}
CHUNK_ITEMS = 256 * 1024


def _parse(root: Path, rel: str) -> gguf_file.GgufFile:
    path = root / rel
    if root.resolve() not in path.resolve().parents:
        raise TensorError(f"{rel}: path leaves the folder")
    return gguf_file.parse(path)


def validate(root: Path, files: list[str]) -> dict[str, Any]:
    """Count the tensors expected by the separate value scan."""
    coverage: dict[str, list[int]] = {}
    for rel in files:
        try:
            tensors = _parse(root, rel).tensors
        except (gguf_file.GgufError, TensorError, OSError, ValueError) as exc:
            return {"ok": False, "error": f"{rel[:120]}: {str(exc)[:200]}"}
        count = sum(
            t.nbytes > 0 and (t.type_name in weightdiff.FLOATS or t.type_name in QUANTS)
            for t in tensors
        )
        coverage[rel] = [count, len(tensors) - count]
    return {"ok": True, "coverage": coverage}


def entries(root: Path, rel: str) -> Iterator[tuple[str, str, weightdiff.Entry]]:
    parsed = _parse(root, rel)
    for t in parsed.tensors:
        yield (
            t.name,
            t.name,
            weightdiff.Entry(
                root / rel, t.type_name, t.dims, parsed.data_start + t.offset, t.nbytes
            ),
        )


def chunks(
    entry: weightdiff.Entry, update: Callable[[bytes], None] | None
) -> Iterator[np.ndarray[Any, np.dtype[np.float64]]]:
    """Decode whole blocks only. Hash their stored bytes before dequantization."""
    from gguf import GGMLQuantizationType, dequantize

    kind, layout = QUANTS[entry.dtype]
    if entry.nbytes % layout.size:
        raise TensorError(f"{entry.dtype}: incomplete quantized block")
    remaining = entry.nbytes // layout.size
    with entry.path.open("rb") as handle:
        handle.seek(entry.offset)
        while remaining:
            n = min(remaining, max(1, CHUNK_ITEMS // layout.block))
            raw = handle.read(n * layout.size)
            if len(raw) != n * layout.size:
                raise TensorError("file ends inside a GGUF block")
            if update is not None:
                update(raw)
            blocks = np.frombuffer(raw, dtype=np.uint8).reshape(n, layout.size)
            # Nonfinite results go through the same finding path as ordinary floats.
            with np.errstate(invalid="ignore", over="ignore"):
                values = dequantize(blocks, GGMLQuantizationType(kind))
            if values.shape != (n, layout.block):
                raise TensorError(f"{entry.dtype}: unexpected decoded block dimensions")
            yield values.astype(np.float64).reshape(-1)
            remaining -= n
