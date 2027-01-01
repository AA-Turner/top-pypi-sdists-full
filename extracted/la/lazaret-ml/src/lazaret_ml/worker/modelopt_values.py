"""Stream quantized linear weights and 8-bit floats in logical element order."""

from __future__ import annotations

import struct
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import BinaryIO

import numpy as np
from numpy.typing import NDArray

from lazaret_ml.formats.modelopt import Linear
from lazaret_ml.worker.weightdiff import Entry

# One packed block holds sixteen E2M1 values and has one E4M3FN scale.
BLOCKS = 16384
_POSITIVE = np.array([0, 0.5, 1, 1.5, 2, 3, 4, 6], dtype=np.float32)
_E2M1 = np.concatenate((_POSITIVE, -_POSITIVE))


def _e4m3fn(code: int) -> float:
    exponent, fraction = divmod(code & 127, 8)
    if exponent == 15 and fraction == 7:
        return float("nan")
    value = fraction / 512 if not exponent else (1 + fraction / 8) * 2 ** (exponent - 7)
    return -value if code & 128 else value


def _e5m2(code: int) -> float:
    exponent, fraction = divmod(code & 127, 4)
    if exponent == 31:
        value = float("nan") if fraction else float("inf")
    else:
        value = fraction / 65536 if not exponent else (1 + fraction / 4) * 2.0 ** (exponent - 15)
    return -value if code & 128 else value


_E4M3 = np.array([_e4m3fn(i) for i in range(256)], dtype=np.float32)
_E5M2 = np.array([_e5m2(i) for i in range(256)], dtype=np.float32)
F8 = {"F8_E4M3": _E4M3, "F8_E5M2": _E5M2}
E4M3_MAX = 448.0


def _read(stream: BinaryIO, size: int) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise OSError("incomplete ModelOpt tensor read")
    return data


def chunks(
    layer: Linear, update: Callable[[bytes], None] | None = None
) -> Iterator[NDArray[np.float64]]:
    """Hash decoded values with canonical zero signs, then widen for RMS."""
    for values in _decode(layer):
        if update is not None:
            values[values == 0] = 0.0
            update(values.tobytes())
        yield values.astype(np.float64)


def raw_chunks(
    entry: Entry, update: Callable[[bytes], None] | None = None
) -> Iterator[NDArray[np.float64]]:
    """The values of an 8-bit float tensor with no scale applied."""
    table = F8[entry.dtype]
    with entry.path.open("rb") as stream:
        stream.seek(entry.offset)
        for start in range(0, entry.nbytes, BLOCKS * 16):
            raw = _read(stream, min(BLOCKS * 16, entry.nbytes - start))
            if update is not None:
                update(raw)
            yield table[np.frombuffer(raw, np.uint8)].astype(np.float64)


def factor(layer: Linear) -> np.float32:
    """What every value, or every block scale, is multiplied by."""
    scalar = layer.global_scale or layer.scale
    with scalar.path.open("rb") as f:
        f.seek(scalar.start)
        value: np.float32 = np.float32(struct.unpack("<f", _read(f, 4))[0])
    if layer.inverse:
        with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
            value = np.divide(np.float32(1), value)
    return value


@dataclass(frozen=True)
class ScaleFacts:
    count: int  # block scales
    distinct: int  # different block scale encodings
    hidden: int  # blocks that decode to zero whatever their nibbles, and have nonzero nibbles
    top: float  # the largest block scale times the global scale; NaN if either is


def scale_facts(layer: Linear) -> ScaleFacts:
    """What the scales alone say, before any weight is decoded."""
    by = factor(layer)
    if layer.global_scale is None:
        with np.errstate(over="ignore", invalid="ignore"):
            return ScaleFacts(0, 0, 0, abs(float(np.multiply(np.float32(E4M3_MAX), by))))
    seen = np.zeros(256, dtype=bool)
    hidden = 0
    with layer.scale.path.open("rb") as scales, layer.weight.path.open("rb") as data:
        scales.seek(layer.scale.start)
        for start in range(0, layer.scale.length, BLOCKS):
            codes = np.frombuffer(_read(scales, min(BLOCKS, layer.scale.length - start)), np.uint8)
            seen[codes] = True
            with np.errstate(over="ignore", invalid="ignore"):
                dead = _E4M3[codes] * by == 0
            if dead.any():
                data.seek(layer.weight.start + start * 8)
                packed = np.frombuffer(_read(data, codes.size * 8), np.uint8).reshape(-1, 8)
                hidden += int(np.count_nonzero(packed[dead].any(axis=1)))
    with np.errstate(over="ignore", invalid="ignore"):
        top = float(np.max(np.abs(_E4M3[seen] * by)))
    return ScaleFacts(layer.scale.length, int(seen.sum()), hidden, top)


def _decode(layer: Linear) -> Iterator[NDArray[np.float32]]:
    """Decode in float32 so overflow is visible."""
    by = factor(layer)
    weight = layer.weight
    with weight.path.open("rb") as data:
        data.seek(weight.start)
        if layer.global_scale is None:
            for start in range(0, weight.length, BLOCKS * 16):
                size = min(BLOCKS * 16, weight.length - start)
                values = _E4M3[np.frombuffer(_read(data, size), np.uint8)]
                with np.errstate(over="ignore", invalid="ignore"):
                    values *= by
                yield values
            return

        with layer.scale.path.open("rb") as scales:
            scales.seek(layer.scale.start)
            for start in range(0, layer.scale.length, BLOCKS):
                count = min(BLOCKS, layer.scale.length - start)
                packed = np.frombuffer(_read(data, count * 8), np.uint8)
                block = _E4M3[np.frombuffer(_read(scales, count), np.uint8)]
                values = np.empty(count * 16, dtype=np.float32)
                values[0::2] = _E2M1[packed & 15]
                values[1::2] = _E2M1[packed >> 4]
                with np.errstate(over="ignore", invalid="ignore"):
                    values.reshape(count, 16)[:] *= (block * by)[:, None]
                yield values
