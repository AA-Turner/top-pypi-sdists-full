"""Compare a GGUF copy of a model with the safetensors beside it. Runs in the worker.

A repo that holds both is read by some servers from one and by others from the other, and
everyone assumes they are the same weights. Tensors are matched as the weight diff matches
them (:mod:`lazaret_ml.worker.gguf_diff`), or by an identical name, and must have the same
shape. Quantized blocks are dequantized first.

The two are never equal: quantization adds noise, and some publishers rescale weights before
quantizing. The official Qwen2.5-0.5B-Instruct F16 GGUF differs from its safetensors by up
to half the norm of a tensor. Both keep the direction of a short run of values, so that is
what is compared: the cosine similarity of each window of :data:`WINDOW` values. In seven
tensors of that model the lowest was 0.47 at F16, Q4_0 and the types of its Q2_K file.
Unrelated values are near 0.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np
from numpy.typing import NDArray

from lazaret_ml.formats import gguf_file
from lazaret_ml.tensor_findings import COPY_COSINE, WINDOW
from lazaret_ml.worker import gguf_diff, weightdiff

_SPLIT = re.compile(r"^(?P<stem>.+)-\d{5}-of-(?P<total>\d{5})\.gguf$")
# A window with less than this share of the average energy on both sides is not compared:
# its direction is rounding noise.
QUIET = 1e-3
# Reported per GGUF model, lowest cosine first. A stale copy differs everywhere.
SHOWN = 3

Floats = NDArray[np.float64]


def _low(a: weightdiff.Entry, b: weightdiff.Entry) -> float | None:
    """The lowest cosine similarity of any window, or None if there is nothing to compare."""
    parts: list[tuple[Floats, Floats, Floats]] = []
    left: Floats = np.empty(0)
    right: Floats = np.empty(0)

    def add(x: Floats, y: Floats) -> None:
        starts = np.arange(0, x.size, WINDOW)
        with np.errstate(over="ignore", invalid="ignore"):
            parts.append(
                (
                    np.add.reduceat(x * x, starts),
                    np.add.reduceat(y * y, starts),
                    np.add.reduceat(x * y, starts),
                )
            )

    for x, y in weightdiff._pairs(a, b):
        left, right = np.concatenate([left, x]), np.concatenate([right, y])
        whole = left.size // WINDOW * WINDOW
        if whole:
            add(left[:whole], right[:whole])
            left, right = left[whole:], right[whole:]
    if left.size:
        add(left, right)
    if not parts:
        return None
    aa, bb, ab = (np.concatenate(column) for column in zip(*parts, strict=True))
    if not (np.isfinite(aa).all() and np.isfinite(bb).all()):
        return None  # reported as nonfinite, or far beyond any weight
    loud = (aa > QUIET * aa.mean()) | (bb > QUIET * bb.mean())
    if not loud.any():
        return None
    norm = np.sqrt(aa[loud]) * np.sqrt(bb[loud])
    cosine = np.divide(ab[loud], norm, out=np.zeros_like(norm), where=norm > 0)
    return float(np.clip(cosine.min(), -1, 1))


def _models(files: list[str]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}
    for path in sorted(files):
        split = _SPLIT.match(path)
        groups.setdefault(f"{split['stem']}/{split['total']}" if split else path, []).append(path)
    return list(groups.values())


def _matched(
    root: Path, files: list[str], theirs: dict[str, Any]
) -> list[tuple[str, str, weightdiff.Entry, list[weightdiff.Entry], str]]:
    """(GGUF file, its tensor name, its entry, the safetensors entry in each row order it
    may have, the safetensors name) for the tensors both copies hold."""
    indexed = gguf_diff.index(root, files)
    reordered = gguf_diff.reorder({n: e for n, (_, e) in theirs.items()}, indexed.permuted)
    found = []
    for rel in files:
        parsed = gguf_file.parse(root / rel)
        for tensor in parsed.tensors:
            name = gguf_diff.hf_name(tensor.name, indexed.architecture) or tensor.name
            entry = indexed.tensors.get(name)
            if entry is None or name not in theirs:
                known = tensor.type_name in gguf_diff.FLOAT_TYPES | gguf_diff.DEQUANTISED
                if tensor.name not in theirs or not known:
                    continue
                name = tensor.name
                entry = weightdiff.Entry(
                    root / rel,
                    tensor.type_name,
                    tuple(reversed(tensor.dims)),
                    parsed.data_start + tensor.offset,
                    tensor.nbytes,
                )
            other = theirs[name][1]
            if not entry.nbytes or entry.shape != other.shape:
                continue
            orders = [other]
            if name in indexed.permuted:
                orders.insert(0, reordered[name])
            found.append((rel, tensor.name, entry, orders, name))
    return found


def compare(root: Path, files: list[str]) -> list[tuple[str, str, str, str, float]]:
    """(GGUF file, tensor, safetensors file, tensor, lowest cosine) of copies that differ."""
    folders: dict[str, dict[str, Any]] = {}
    for rel in sorted(f for f in files if f.endswith(".safetensors")):
        tensors = folders.setdefault(str(PurePosixPath(rel).parent), {})
        for name, entry in weightdiff.index(root, [rel]).items():
            if entry.dtype in weightdiff.FLOATS:
                tensors.setdefault(name, (rel, entry))
    found = []
    for model in _models([f for f in files if f.endswith(".gguf")]):
        theirs = folders.get(str(PurePosixPath(model[0]).parent)) or folders.get(".")
        if not theirs:
            continue
        differ = []
        for rel, tensor, entry, orders, name in _matched(root, model, theirs):
            best: float | None = None
            for other in orders:
                low = _low(entry, other)
                if low is None:
                    best = None
                    break
                best = low if best is None else max(best, low)
                if best >= COPY_COSINE:
                    break
            if best is not None and best < COPY_COSINE:
                differ.append((rel, tensor, theirs[name][0], name, best))
        found += sorted(differ, key=lambda row: (row[4], row[0], row[1]))[:SHOWN]
    return found
