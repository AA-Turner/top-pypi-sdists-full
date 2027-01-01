"""Explicit scale contracts for single-matrix safetensors fixtures.

The caller selects the profile. A dtype alone cannot identify a quantizer.
These contracts use flat, row-major scales with no padding or sharding.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from lazaret_ml.formats.headers import HeaderError, check_header, read_header

# Weight dtype, logical values per byte, values per block (None for
# per-tensor scaling), scale dtype.
_PROFILES = {
    "nvfp4-packed": ("U8", 2, 16, "F8_E4M3"),
    "fp8-e4m3": ("F8_E4M3", 1, None, "F32"),
    "fp8-e5m2": ("F8_E5M2", 1, None, "F32"),
    "mxfp8": ("F8_E4M3", 1, 32, "F8_E8M0"),
}


def valid_values(dtype: str, data: bytes) -> bool:
    """The one rule for scale values, for the benchmark profiles and for intake."""
    if dtype == "F32":
        value = struct.unpack("<f", data)[0]
        return math.isfinite(value) and value > 0
    if dtype == "F8_E8M0":
        return 255 not in data
    # Positive finite E4M3FN, excluding zero and the NaN encoding.
    return all(0 < byte < 127 for byte in data)


def nvfp4_grid(shape: Sequence[int]) -> tuple[int, int] | None:
    """Rows and blocks per row of a packed NVFP4 matrix, or None when its rows do not
    split into complete blocks of 16 values (two in each byte)."""
    if len(shape) != 2 or not all(shape) or shape[1] * 2 % 16:
        return None
    return shape[0], shape[1] * 2 // 16


def _check_scales(path: Path, header: dict[str, Any], data_size: int, profile: str) -> list[str]:
    dtype, packing, block, scale_dtype = _PROFILES[profile]
    weight = header.get("weight")
    if not weight or weight["dtype"] != dtype or len(weight["shape"]) != 2:
        return [f"expected a {dtype} weight matrix"]
    rows, width = weight["shape"]
    width *= packing
    if not rows or not width or (block and width % block):
        return ["expected nonempty rows with complete scale blocks"]
    expected = {"weight_scale": (scale_dtype, rows * (width // block) if block else 1)}
    if profile == "nvfp4-packed":
        expected["global_scale"] = ("F32", 1)
    if set(header) - {"weight"} - expected.keys():
        return ["unexpected tensor outside the selected profile"]
    errors = []
    with path.open("rb") as handle:
        for name, (kind, count) in expected.items():
            entry = header.get(name)
            if not entry or entry["dtype"] != kind or entry["shape"] != [count]:
                errors.append(f"expected {name} with dtype {kind} and shape [{count}]")
                continue
            start, end = entry["data_offsets"]
            handle.seek(start - data_size, 2)
            remaining = end - start
            while remaining:
                size = min(remaining, 65536)
                chunk = handle.read(size)
                if len(chunk) != size:
                    raise OSError("incomplete scale read")
                if not valid_values(kind, chunk):
                    errors.append(f"{name} must contain positive finite scales")
                    break
                remaining -= size
    return errors


def validate_profile(path: Path, profile: str) -> tuple[bool, list[str]]:
    """Return raw header acceptance and all errors. Propagate I/O failures."""
    if profile not in _PROFILES:
        raise ValueError("unknown quantization profile")
    errors: list[str] = []
    try:
        header, size = read_header(path)
        check_header(header, size, errors)
    except HeaderError as exc:
        return False, [str(exc)]
    if errors:
        return False, errors
    return True, _check_scales(path, header, size, profile)
