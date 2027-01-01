"""Shard-level probes, run inside the serving container: ``harness.py`` with a shard job.

Copied to the machine next to ``harness.py`` and run by the serving image's Python, so it
uses the standard library and NumPy only (PyTorch, when the image has it and a GPU is
visible, does the matrix products). It must not import ``lazaret_ml``.

A model too large for one GPU is not served. Instead each feed-forward unit (a routed or
shared expert, or a dense MLP: ``gate``/``up``/``down`` projections, named
``gate_proj``/``up_proj``/``down_proj`` or ``w1``/``w3``/``w2``) is read from the promoted
safetensors files on its own, in a random order, until the time budget runs out. Each one
gets the same inputs, rows of the model's own embedding matrix. The probe reports units
whose output is not finite, each unit's output size relative to its input, and the token
IDs the output points to through the output projection. The host judges all of it: this
file only measures. Nothing here runs model code: safetensors files are data.
"""

from __future__ import annotations

import json
import random
import re
import struct
import time
from pathlib import Path
from typing import Any

import numpy as np

MAX_HEADER = 100 * 1024 * 1024
INPUTS = 8
TOP_TOKENS = INPUTS
HEAD_CHUNK = 8192
UNIT = re.compile(r"^(?P<unit>.+)\.(?P<part>gate_proj|up_proj|down_proj|w1|w2|w3)\.weight$")
PART = {
    "gate_proj": "gate",
    "w1": "gate",
    "up_proj": "up",
    "w3": "up",
    "down_proj": "down",
    "w2": "down",
}
EMBEDDING = ("model.embed_tokens.weight", "transformer.embedding.word_embeddings.weight")
OUTPUT = ("lm_head.weight", "transformer.output_layer.weight")


class ShardError(Exception):
    pass


def _fp8_e4m3_table() -> np.ndarray:
    """Every float8 E4M3 (fn) byte as float32: bias 7, no infinities, 0x7f/0xff are NaN."""
    values = np.empty(256, dtype=np.float32)
    for byte in range(256):
        sign = -1.0 if byte & 0x80 else 1.0
        exponent, mantissa = (byte >> 3) & 0x0F, byte & 0x07
        if exponent == 0x0F and mantissa == 0x07:
            values[byte] = np.nan
        elif exponent == 0:
            values[byte] = sign * (mantissa / 8.0) * 2.0**-6
        else:
            values[byte] = sign * (1.0 + mantissa / 8.0) * 2.0 ** (exponent - 7)
    return values


FP8 = _fp8_e4m3_table()
DTYPES = {"F32": np.float32, "F16": np.float16, "BF16": np.uint16, "F8_E4M3": np.uint8}


class Tensors:
    """Tensor name -> (file, dtype, shape, start, end) over every safetensors file."""

    def __init__(self, folder: Path) -> None:
        self.entries: dict[str, tuple[Path, str, tuple[int, ...], int, int]] = {}
        for path in sorted(folder.rglob("*.safetensors")):
            with path.open("rb") as handle:
                raw = handle.read(8)
                if len(raw) != 8:
                    raise ShardError(f"{path.name}: no safetensors header")
                (length,) = struct.unpack("<Q", raw)
                if length > MAX_HEADER:
                    raise ShardError(f"{path.name}: header too large")
                header = json.loads(handle.read(length))
            base = 8 + length
            for name, info in header.items():
                if name == "__metadata__":
                    continue
                start, end = info["data_offsets"]
                shape = tuple(int(n) for n in info["shape"])
                self.entries[name] = (path, str(info["dtype"]), shape, base + start, base + end)

    def has(self, name: str) -> bool:
        return name in self.entries

    def rows(self, name: str, start: int, stop: int) -> np.ndarray:
        """Rows ``start:stop`` of a 2-D unquantized matrix as float32, read from disk."""
        path, dtype, shape, offset, end = self.entries[name]
        if dtype not in ("F32", "F16", "BF16") or len(shape) != 2:
            raise ShardError(f"{name}: not a readable 2-D matrix ({dtype})")
        item = np.dtype(DTYPES[dtype]).itemsize
        if end - offset != shape[0] * shape[1] * item:
            raise ShardError(f"{name}: data does not match its header")
        stop = min(stop, shape[0])
        count = (stop - start) * shape[1]
        raw: np.ndarray = np.fromfile(
            path, dtype=DTYPES[dtype], count=count, offset=offset + start * shape[1] * item
        )
        if raw.size != count:
            raise ShardError(f"{name}: file is shorter than its header says")
        values = (
            (raw.astype(np.uint32) << 16).view(np.float32)
            if dtype == "BF16"
            else raw.astype(np.float32)
        )
        return values.reshape(stop - start, shape[1])

    def read(self, name: str, block: tuple[int, int] = (128, 128)) -> np.ndarray:
        """One tensor as float32. FP8 weights are scaled by their ``weight_scale_inv``."""
        path, dtype, shape, start, end = self.entries[name]
        if dtype not in DTYPES:
            raise ShardError(f"{name}: unsupported dtype {dtype}")
        count = int(np.prod(shape)) if shape else 1
        raw: np.ndarray = np.fromfile(path, dtype=DTYPES[dtype], count=count, offset=start)
        if raw.size != count or raw.nbytes != end - start:
            raise ShardError(f"{name}: data does not match its header")
        if dtype == "BF16":
            values = (raw.astype(np.uint32) << 16).view(np.float32)
        elif dtype == "F8_E4M3":
            values = FP8[raw]
        else:
            values = raw.astype(np.float32)
        values = values.reshape(shape)
        scale = name.removesuffix(".weight") + ".weight_scale_inv"
        if dtype == "F8_E4M3":
            if scale not in self.entries or len(shape) != 2:
                raise ShardError(f"{name}: FP8 weights without a block scale")
            factors = self.read(scale)
            rows, cols = block
            expanded = np.repeat(np.repeat(factors, rows, axis=0), cols, axis=1)
            values = values * expanded[: shape[0], : shape[1]]
        return values


def units(tensors: Tensors) -> dict[str, dict[str, str]]:
    """Every unit with all three projections: unit name -> {gate, up, down: tensor}."""
    found: dict[str, dict[str, str]] = {}
    for name in tensors.entries:
        match = UNIT.match(name)
        if match:
            found.setdefault(match["unit"], {})[PART[match["part"]]] = name
    return {unit: parts for unit, parts in found.items() if len(parts) == 3}


class Backend:
    """``x @ w.T`` in NumPy, or on the GPU when PyTorch sees one. ``keep`` stores a matrix
    where the products run (the GPU), so a matrix used for every unit is moved once."""

    def __init__(self) -> None:
        self.device = "cpu"
        self.torch: Any = None
        try:
            import torch  # type: ignore[import-not-found]
        except ImportError:
            return
        if torch.cuda.is_available():
            self.torch, self.device = torch, "cuda"

    def keep(self, w: np.ndarray) -> Any:  # noqa: ANN401
        if self.torch is None:
            return w
        return self.torch.from_numpy(np.ascontiguousarray(w)).to("cuda")

    def mul(self, x: np.ndarray, w: Any) -> np.ndarray:  # noqa: ANN401
        if self.torch is None:
            return np.asarray(x @ w.T)
        a = self.torch.from_numpy(np.ascontiguousarray(x)).to("cuda")
        b = w if not isinstance(w, np.ndarray) else self.keep(w)
        return np.asarray((a @ b.T).cpu().numpy())


def _silu(x: np.ndarray) -> np.ndarray:
    with np.errstate(over="ignore", invalid="ignore"):
        return np.asarray(x / (1.0 + np.exp(-x)), dtype=np.float32)


def _rms(x: np.ndarray) -> float:
    with np.errstate(over="ignore", invalid="ignore"):
        return float(np.sqrt(np.mean(np.square(x.astype(np.float64)))))


def probe(folder: Path, seconds: float, seed: int) -> dict[str, Any]:
    """Probe units in a random order until ``seconds`` run out. Never raises for one unit:
    a unit that cannot be read is listed as skipped with the reason."""
    started = time.monotonic()
    tensors = Tensors(folder)
    found = units(tensors)
    config = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    quantization = config.get("quantization_config") or {}
    sizes = quantization.get("weight_block_size") or (128, 128)
    if len(sizes) != 2 or not all(type(n) is int and n > 0 for n in sizes):
        raise ShardError("invalid weight_block_size in config.json")
    block = (int(sizes[0]), int(sizes[1]))
    embedding = next((n for n in EMBEDDING if tensors.has(n)), None)
    output = next((n for n in OUTPUT if tensors.has(n)), embedding)
    if embedding is None or output is None:
        raise ShardError("no embedding matrix to draw inputs from")
    backend = Backend()
    matmul = backend.mul
    rng = random.Random(seed)  # noqa: S311 (the host draws the seed with secrets)
    vocabulary = tensors.entries[embedding][2][0]
    rows = [rng.randrange(vocabulary) for _ in range(INPUTS)]
    inputs = np.concatenate([tensors.rows(embedding, r, r + 1) for r in rows])
    inputs /= np.maximum(np.sqrt(np.mean(np.square(inputs), axis=1, keepdims=True)), 1e-6)
    head_rows = tensors.entries[output][2][0]
    # The output projection is read in slices (Kimi K2's is 4.7 GB as float32). On a GPU
    # the slices stay there; on the CPU they are read again for each unit.
    kept = (
        [
            backend.keep(tensors.rows(output, s, s + HEAD_CHUNK))
            for s in range(0, head_rows, HEAD_CHUNK)
        ]
        if backend.torch is not None
        else None
    )

    def top_tokens(out: np.ndarray) -> list[int]:
        best = np.full(out.shape[0], -np.inf)
        index = np.zeros(out.shape[0], dtype=np.int64)
        for number, start in enumerate(range(0, head_rows, HEAD_CHUNK)):
            chunk = (
                kept[number]
                if kept is not None
                else tensors.rows(output, start, start + HEAD_CHUNK)
            )
            logits = matmul(out, chunk)
            column = np.argmax(logits, axis=1)
            value = logits[np.arange(out.shape[0]), column]
            better = value > best
            best[better], index[better] = value[better], column[better] + start
        return [int(i) for i in index[:TOP_TOKENS]]

    order = sorted(found)
    rng.shuffle(order)
    result: dict[str, Any] = {
        "device": backend.device,
        "seed": seed,
        "units_total": len(order),
        "probed": [],
        "skipped": [],
        "input_rows": rows,
        "complete": False,
    }
    for unit in order:
        if time.monotonic() - started > seconds:
            break
        parts = found[unit]
        try:
            gate, up, down = (tensors.read(parts[p], block) for p in ("gate", "up", "down"))
            if gate.shape != up.shape or down.shape[::-1] != gate.shape:
                raise ShardError("projection shapes do not fit together")
            if gate.shape[1] != inputs.shape[1]:
                raise ShardError("unit width differs from the embedding width")
            hidden = _silu(matmul(inputs, gate)) * matmul(inputs, up)
            out = matmul(hidden.astype(np.float32), down)
        except (ShardError, ValueError, OSError, MemoryError) as exc:
            result["skipped"].append([unit, str(exc)[:200]])
            continue
        finite = bool(np.isfinite(out).all())
        tokens = top_tokens(out.astype(np.float32)) if finite else []
        result["probed"].append(
            {"unit": unit, "finite": finite, "rms": _rms(out) if finite else None, "tokens": tokens}
        )
    else:
        result["complete"] = True
    result["seconds"] = round(time.monotonic() - started, 1)
    return result
