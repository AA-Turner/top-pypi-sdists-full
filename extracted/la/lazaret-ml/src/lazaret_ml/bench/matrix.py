"""Reproducible header and shard-index checks on generated data only."""

from __future__ import annotations

import hashlib
import json
import math
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from lazaret_ml import __version__
from lazaret_ml.bench import holdout
from lazaret_ml.bench.metrics import summarise
from lazaret_ml.formats.headers import validate

Recipe = tuple[str, str, str, dict[str, bytes]]
SPLITS = ("development", "test", "challenge")
# Specify widths independently of the reader under test.
_WIDTHS = {
    8: ("BOOL", "U8", "I8", "F8_E4M3", "F8_E5M2"),
    16: ("F16", "BF16", "I16", "U16"),
    32: ("F32", "I32", "U32"),
    64: ("F64", "I64", "U64", "C64"),
}
_PACKED = {4: ("F4",), 6: ("F6_E2M3", "F6_E3M2"), 8: ("F8_E8M0",)}
_SHAPES = ((8,), (2, 16), (2, 3, 8), (2, 2, 3, 4))


def _file(header: dict[str, Any], size: int) -> dict[str, bytes]:
    raw = json.dumps(header, separators=(",", ":")).encode("utf-8")
    raw += b" " * (-len(raw) % 8)
    return {"model.safetensors": len(raw).to_bytes(8, "little") + raw + bytes(size)}


def _pairs(
    dtype: str, shape: tuple[int, ...], size: int, packed: bool
) -> Iterator[tuple[str, dict[str, bytes], dict[str, bytes]]]:
    w = {"dtype": dtype, "shape": shape, "data_offsets": [0, size]}
    if packed:
        # Boundary cases for sub-byte dtypes and an empty tensor.
        empty = {"dtype": dtype, "shape": [0], "data_offsets": [size, size]}
        yield (
            "empty-span",
            _file({"a": w, "b": empty}, size),
            _file({"a": w, "b": {**empty, "data_offsets": [size, size + 1]}}, size + 1),
        )
        yield (
            "shape-type",
            _file({"a": w}, size),
            _file({"a": {**w, "shape": [True, *shape]}}, size),
        )
        return
    # The valid member of each pair has a different physical layout.
    yield "short-data", _file({"a": w}, size), _file({"a": w}, size - 1)
    meta = {"__metadata__": {"format": "pt"}, "a": w}
    yield "long-data", _file(meta, size), _file(meta, size + 1)
    for family, width, shift in (("gap", 1, 1), ("overlap", 2, -1)):

        def pair(offset: int, width: int = width) -> dict[str, bytes]:
            b = {"dtype": "U8", "shape": [width], "data_offsets": [offset, offset + width]}
            return _file({"a": w, "b": b}, offset + width)

        yield family, pair(size), pair(size + shift)


def recipes(split: str) -> Iterator[Recipe]:
    if split == "test":
        yield from holdout.recipes()
        return
    if split not in SPLITS:
        raise ValueError(f"Unknown split {split}")
    challenge = split == "challenge"
    for bits, dtypes in (_PACKED if challenge else _WIDTHS).items():
        for dtype in dtypes:
            for rank, shape in enumerate(_SHAPES, 1):
                size = bits * math.prod(shape) // 8
                for family, control, defect in _pairs(dtype, shape, size, challenge):
                    prefix = f"{split}-v1-{family}-{dtype.lower().replace('_', '-')}-rank{rank}"
                    yield family, prefix + "-control", "accept", control
                    yield family, prefix + "-defect", "reject", defect


def _observe(root: Path, files: dict[str, bytes]) -> str:
    try:
        for name, data in files.items():
            (root / name).write_bytes(data)
        result = validate(root, files)
    except OSError:
        return "error"
    errors = [message for f in result["files"] for message in f["errors"]]
    if any(message.startswith("cannot read:") for message in errors):
        return "error"
    if any(": cannot read:" in message for message in result["index_errors"]):
        return "error"
    return "accept" if result["ok"] else "reject"


def run(split: str, *, manifest_only: bool = False) -> dict[str, Any]:
    """Give every case its own directory, including the sharded pairs."""
    rows: list[dict[str, Any]] = []
    manifest = []
    for family, case, expected, files in recipes(split):
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
        manifest.append([family, case, expected, hashes])
        row: dict[str, Any] = dict(
            id=case, split=split, family=family, expected=expected, files=hashes
        )
        if not manifest_only:
            start = time.monotonic()
            try:
                with tempfile.TemporaryDirectory(prefix="lazaret-matrix-") as folder:
                    row["observed"] = _observe(Path(folder), files)
            except OSError:
                row["observed"] = "error"
            row["seconds"] = round(time.monotonic() - start, 6)
        rows.append(row)
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
    result: dict[str, Any] = {
        "suite": "headers-v1",
        "split": split,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "rows": rows,
    }
    if not manifest_only:
        result.update(lazaret=__version__, summary=summarise(rows))
    return result
