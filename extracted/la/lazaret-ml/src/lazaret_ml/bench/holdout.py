"""Frozen structural test recipes, version 1.

Each pair differs in one declared property. The files contain small constant
tensors. Generate new challenge cases separately to preserve this split.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator
from typing import Any

_WIDTHS = {
    "BOOL": 1,
    "U8": 1,
    "I8": 1,
    "I16": 2,
    "I32": 4,
    "I64": 8,
    "F16": 2,
    "BF16": 2,
    "F32": 4,
    "F64": 8,
}
_SHAPES = {
    "scalar": (),
    "vector": (13,),
    "matrix": (3, 5),
    "volume": (2, 1, 7),
    "kernel": (2, 3, 3, 3),
}
_LEFT = "model-00001-of-00002.safetensors"
_RIGHT = "model-00002-of-00002.safetensors"
_INDEX = "model.safetensors.index.json"


def _json(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def _weights(
    dtype: str,
    shape: tuple[int, ...],
    name: str,
    *,
    with_bias: bool = False,
    metadata: str | int | None = None,
    wrong_count: bool = False,
) -> bytes:
    size = _WIDTHS[dtype] * math.prod(shape)
    declared = shape
    if wrong_count:
        declared = (*shape[:-1], shape[-1] + 1) if shape else (2,)
    header: dict[str, Any] = {name: {"dtype": dtype, "shape": declared, "data_offsets": [0, size]}}
    if with_bias:
        end = size + _WIDTHS[dtype] * 3
        header["bias"] = {"dtype": dtype, "shape": [3], "data_offsets": [size, end]}
        size = end
    if metadata is not None:
        header["__metadata__"] = {"revision": metadata}
    raw = _json(header)
    raw += b" " * (-len(raw) % 8)
    return len(raw).to_bytes(8, "little") + raw + bytes(size)


def _pairs(
    dtype: str, shape: tuple[int, ...]
) -> Iterator[tuple[str, dict[str, bytes], dict[str, bytes]]]:
    single = "model.safetensors"
    yield (
        "metadata-value",
        {single: _weights(dtype, shape, "weight", metadata="1")},
        {single: _weights(dtype, shape, "weight", metadata=1)},
    )
    yield (
        "shape-count",
        {single: _weights(dtype, shape, "weight")},
        {single: _weights(dtype, shape, "weight", wrong_count=True)},
    )

    # Equal shapes, a multi-tensor shard, and an uneven partition exercise
    # different index layouts. Both members of each pair use identical shards.
    for family in ("shard-swapped", "shard-omission", "shard-extra"):
        second_shape = (*shape, 2) if family == "shard-extra" else shape
        files = {
            _LEFT: _weights(dtype, shape, "left", with_bias=family == "shard-omission"),
            _RIGHT: _weights(dtype, second_shape, "right"),
        }
        valid = {"left": _LEFT, "right": _RIGHT}
        invalid = valid.copy()
        if family == "shard-swapped":
            invalid = {"left": _RIGHT, "right": _LEFT}
        elif family == "shard-omission":
            valid["bias"] = _LEFT
        else:
            invalid["extra"] = _RIGHT
        yield (
            family,
            {**files, _INDEX: _json({"weight_map": valid})},
            {**files, _INDEX: _json({"weight_map": invalid})},
        )


def recipes() -> Iterator[tuple[str, str, str, dict[str, bytes]]]:
    """Yield family, case ID, expected decision and flat file contents."""
    for dtype in _WIDTHS:
        for regime, shape in _SHAPES.items():
            for family, valid, invalid in _pairs(dtype, shape):
                prefix = f"test-v1-{family}-{dtype.lower()}-{regime}"
                yield family, f"{prefix}-control", "accept", valid
                yield family, f"{prefix}-defect", "reject", invalid
