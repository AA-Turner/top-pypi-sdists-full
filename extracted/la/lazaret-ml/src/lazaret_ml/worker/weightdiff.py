"""Compare a fine-tune's tensors with its base model's. Runs in the worker.

Both sides are safetensors, read with the strict header checks of :mod:`lazaret_ml.formats.headers`
and streamed in chunks, so memory stays small whatever the tensor size. For every tensor
name the two share with the same shape and a float dtype, the result gives:

- the relative change, ``|a - b| / |b|`` (L2 norms),
- the cosine similarity of ``a`` and ``b``, and
- for matrices up to :data:`MAX_SPECTRAL` values, the share of the change ``a - b`` that
  lies in its single largest direction (``s1^2 / |a - b|^2``, by power iteration). A
  fine-tune spreads its change over many directions; a rank-one edit, the way ROME-style
  model edits plant a fact or a trigger, puts it in one.

It also says what was not compared, so coverage is known by count and by bytes: tensors
whose dtypes differ between the two sides (compared as values, never called identical),
tensors with NaN or infinite values, tensors whose base or candidate is all zeros (where
a relative change is undefined), and shared tensors of other dtypes (integer, 8-bit
float, ...), which are compared byte for byte only.

Nothing here decides anything: the host reads these numbers (see
:mod:`lazaret_ml.steps.weight_diff`).
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from lazaret_ml.formats import headers, onnx_file
from lazaret_ml.formats.tensors import TensorError

FLOATS = headers.FLOAT_BYTES
CHUNK_ITEMS = 4 * 1024 * 1024
# The top-direction share needs the whole change in memory: up to 1 GB as float32.
MAX_SPECTRAL = 256 * 1024 * 1024
POWER_STEPS = 30


@dataclass(frozen=True)
class Entry:
    path: Path
    dtype: str
    shape: tuple[int, ...]
    offset: int
    nbytes: int
    inline: bytes | None = None
    # Read the rows (first dimension) in this order instead of as stored.
    row_order: tuple[int, ...] | None = None


def index(folder: Path, files: list[str]) -> dict[str, Entry]:
    """Every tensor in the given safetensors files, by name. Duplicates are an error."""
    found: dict[str, Entry] = {}
    for rel in files:
        path = folder / rel
        if folder.resolve() not in path.resolve().parents:
            raise TensorError(f"{rel}: path leaves the folder")
        header, data_size = headers.read_header(path)
        entries = dict(header)
        errors: list[str] = []
        names = headers.check_header(entries, data_size, errors)
        if errors:
            raise TensorError(f"{rel}: " + "; ".join(errors[: headers.MAX_ERRORS]))
        start = path.stat().st_size - data_size
        for name in names:
            if name in found:
                raise TensorError(f"{name[:100]}: in more than one file")
            entry = entries[name]
            begin, end = entry["data_offsets"]
            found[name] = Entry(
                path, entry["dtype"], tuple(entry["shape"]), start + begin, end - begin
            )
    return found


def float_chunks(
    entry: Entry, *, update: Callable[[bytes], None] | None = None
) -> Iterator[np.ndarray[Any, np.dtype[np.float64]]]:
    """The tensor's values as float64, CHUNK_ITEMS at a time. Quantised GGUF blocks are
    dequantised (see :mod:`lazaret_ml.worker.gguf_values`)."""
    if entry.dtype not in FLOATS:
        from lazaret_ml.worker import gguf_values

        yield from gguf_values.chunks(entry, update)
        return
    size = FLOATS[entry.dtype]
    if entry.row_order is not None:
        yield from _reordered(entry, size)
        return
    if entry.inline is not None:
        if update is not None:
            update(entry.inline)
        yield _decode(entry.inline, entry.dtype)
        return
    total = entry.nbytes // size
    with entry.path.open("rb") as handle:
        handle.seek(entry.offset)
        done = 0
        while done < total:
            count = min(CHUNK_ITEMS, total - done)
            raw = handle.read(count * size)
            if len(raw) != count * size:
                raise TensorError("file ends inside a tensor")
            if update is not None:
                update(raw)
            yield _decode(raw, entry.dtype)
            done += count


def _reordered(entry: Entry, size: int) -> Iterator[np.ndarray[Any, np.dtype[np.float64]]]:
    order = np.asarray(entry.row_order, dtype=np.int64)
    rows = entry.shape[0]
    if sorted(order.tolist()) != list(range(rows)) or entry.nbytes % rows:
        raise TensorError("invalid row order")
    width = entry.nbytes // rows
    table = np.memmap(
        entry.path, dtype=np.uint8, mode="r", offset=entry.offset, shape=(rows, width)
    )
    step = max(1, CHUNK_ITEMS * size // max(width, 1))
    for start in range(0, rows, step):
        yield _decode(table[order[start : start + step]].tobytes(), entry.dtype)


def _decode(raw: bytes, dtype: str) -> np.ndarray[Any, np.dtype[np.float64]]:
    if dtype == "BF16":
        bits = np.frombuffer(raw, dtype="<u2").astype(np.uint32) << 16
        return bits.view("<f4").astype(np.float64)
    native = {"F64": "<f8", "F32": "<f4", "F16": "<f2"}[dtype]
    return np.frombuffer(raw, dtype=native).astype(np.float64)


def _pairs(
    a: Entry, b: Entry
) -> Iterator[tuple[np.ndarray[Any, np.dtype[np.float64]], np.ndarray[Any, np.dtype[np.float64]]]]:
    left, right = float_chunks(a), float_chunks(b)
    buffer = np.empty(0)
    for chunk in left:
        while buffer.size < chunk.size:
            buffer = np.concatenate([buffer, next(right)])
        yield chunk, buffer[: chunk.size]
        buffer = buffer[chunk.size :]


@dataclass(frozen=True)
class Compared:
    rel: float | None  # |a - b| / |b|; None when |b| is 0 and they differ, or not finite
    cos: float | None  # None when either side is all zeros, or not finite
    finite: bool
    zero: bool  # either side is all zeros


def compare_tensor(a: Entry, b: Entry) -> Compared:
    """``a`` against ``b``, value by value."""
    ab = aa = bb = dd = 0.0
    for x, y in _pairs(a, b):
        if not (np.isfinite(x).all() and np.isfinite(y).all()):
            return Compared(None, None, finite=False, zero=False)
        ab += float(np.dot(x, y))
        aa += float(np.dot(x, x))
        bb += float(np.dot(y, y))
        d = x - y
        dd += float(np.dot(d, d))
    rel = math.sqrt(dd / bb) if bb > 0 else (0.0 if dd == 0 else None)
    cos = ab / math.sqrt(aa * bb) if aa > 0 and bb > 0 else None
    return Compared(rel, cos, finite=True, zero=aa == 0 or bb == 0)


def same_bytes(a: Entry, b: Entry) -> bool:
    """Whether two tensors hold the same bytes (for dtypes not compared as values)."""
    if a.nbytes != b.nbytes:
        return False
    digests = []
    for entry in (a, b):
        digest = hashlib.sha256()
        with entry.path.open("rb") as handle:
            handle.seek(entry.offset)
            left = entry.nbytes
            while left:
                chunk = handle.read(min(left, 1024 * 1024))
                if not chunk:
                    raise TensorError("file ends inside a tensor")
                digest.update(chunk)
                left -= len(chunk)
        digests.append(digest.digest())
    return digests[0] == digests[1]


def top_share(a: Entry, b: Entry) -> float | None:
    """The share of the change ``a - b`` in its largest singular direction."""
    rows = a.shape[0]
    cols = math.prod(a.shape[1:])
    if rows * cols > MAX_SPECTRAL or rows == 0 or cols == 0:
        return None
    delta = np.empty(rows * cols, dtype=np.float32)
    done = 0
    for x, y in _pairs(a, b):
        delta[done : done + x.size] = x - y
        done += x.size
    matrix = delta.reshape(rows, cols)
    total = float(np.dot(delta.astype(np.float64), delta.astype(np.float64)))
    if total == 0 or not math.isfinite(total):
        return None
    vector = np.random.default_rng(0).normal(size=cols).astype(np.float32)
    top = 0.0
    for _ in range(POWER_STEPS):
        left = matrix @ vector
        vector = matrix.T @ left
        norm = float(np.linalg.norm(vector))
        if norm == 0:
            return 0.0
        vector /= norm
        top = float(np.linalg.norm(matrix @ vector)) ** 2
    return min(top / total, 1.0)


def onnx_tensors(root: Path, rel: str, external: list[str]) -> list[onnx_file.Tensor]:
    """Validate references before reading any external data."""
    sizes = onnx_file._sizes(root, [rel, *external])
    model = onnx_file.parse(root / rel)
    try:
        report = onnx_file.inspect(model, rel, sizes)
        if report.errors:
            raise TensorError(f"{rel}: {report.errors[0]}")
        seen: set[str] = set()
        for tensor in report.tensors:
            if tensor.where.startswith("graph/initializer["):
                if tensor.name in seen:
                    raise TensorError(f"{rel}: duplicate initializer")
                seen.add(tensor.name)
        return report.tensors
    finally:
        model.close()


def onnx_entry(root: Path, rel: str, tensor: onnx_file.Tensor) -> Entry | None:
    """Resolve one validated tensor. Only bounded typed fields need a copy."""
    dtype = onnx_file.FLOAT_DTYPES.get(tensor.data_type)
    if not dtype:
        return None
    count = math.prod(tensor.dims)
    if tensor.typed:
        values = tensor.proto[tensor.typed]
        if len(values) != count:
            raise TensorError(f"{rel}: typed tensor length mismatch")
        raw_type = {"F32": "<f4", "F64": "<f8"}.get(dtype, "<u2")
        if raw_type == "<u2" and any(not 0 <= v <= 65535 for v in values):
            raise TensorError(f"{rel}: invalid 16-bit float encoding")
        inline = np.asarray(values, dtype=raw_type).tobytes()
        return Entry(root / rel, dtype, tensor.dims, 0, len(inline), inline)
    if not count:
        return None
    if tensor.external:
        data_path, offset, length = tensor.external
        return Entry(root / data_path, dtype, tensor.dims, offset, length)
    if tensor.raw:
        return Entry(root / rel, dtype, tensor.dims, tensor.raw.offset, tensor.raw.length)
    raise TensorError(f"{rel}: missing tensor data")


def _onnx_index(root: Path, rel: str, external: list[str]) -> tuple[dict[str, Entry], int]:
    """Compare only top-level initializers by name against a base."""
    tensors = onnx_tensors(root, rel, external)
    found: dict[str, Entry] = {}
    for tensor in tensors:
        if not tensor.where.startswith("graph/initializer["):
            continue
        entry = onnx_entry(root, rel, tensor)
        if entry is not None:
            found[tensor.name] = entry
    return found, len(tensors) - len(found)


_CHATGLM_LAYER = re.compile(r"^transformer\.encoder\.layers\.(\d+)\.(.+)$")
_CHATGLM_GLOBAL = {
    "transformer.embedding.word_embeddings.weight": "model.embed_tokens.weight",
    "transformer.encoder.final_layernorm.weight": "model.norm.weight",
    "transformer.output_layer.weight": "lm_head.weight",
}
_CHATGLM_PARTS = {
    "input_layernorm.weight": "input_layernorm.weight",
    "post_attention_layernorm.weight": "post_attention_layernorm.weight",
    "self_attention.dense.weight": "self_attn.o_proj.weight",
    "mlp.dense_h_to_4h.weight": "mlp.gate_up_proj.weight",
    "mlp.dense_4h_to_h.weight": "mlp.down_proj.weight",
}


def _rows(entry: Entry, start: int, count: int) -> Entry:
    """Rows ``start`` to ``start + count`` of a stored tensor, read in place."""
    rows = entry.shape[0]
    if entry.inline is not None or entry.row_order is not None or entry.nbytes % rows:
        raise TensorError("cannot take rows of this tensor")
    width = entry.nbytes // rows
    return replace(
        entry,
        shape=(count, *entry.shape[1:]),
        offset=entry.offset + start * width,
        nbytes=count * width,
    )


def chatglm_as_hf(tensors: dict[str, Entry]) -> dict[str, Entry] | None:
    """A ChatGLM-layout checkpoint (``transformer.encoder.layers.N...``, as in
    THUDM/zai-org glm-4-9b-chat) under the Hugging Face GLM names its ``-hf`` conversion
    uses, or None if it is not one. The fused ``query_key_value`` is read as its q, k and v
    row ranges: q has as many rows as ``self_attention.dense`` has columns, and k and v
    share the rest equally. Anything not mapped keeps its name."""
    if not any(_CHATGLM_LAYER.match(name) for name in tensors):
        return None
    out: dict[str, Entry] = {}
    for name, entry in tensors.items():
        layer = _CHATGLM_LAYER.match(name)
        if name in _CHATGLM_GLOBAL:
            out[_CHATGLM_GLOBAL[name]] = entry
        elif layer and layer[2] in _CHATGLM_PARTS:
            out[f"model.layers.{layer[1]}.{_CHATGLM_PARTS[layer[2]]}"] = entry
        elif layer and layer[2] in (
            "self_attention.query_key_value.weight",
            "self_attention.query_key_value.bias",
        ):
            dense = tensors.get(
                f"transformer.encoder.layers.{layer[1]}.self_attention.dense.weight"
            )
            if dense is None or len(dense.shape) != 2:
                out[name] = entry
                continue
            q = dense.shape[1]
            kv, odd = divmod(entry.shape[0] - q, 2)
            if odd or kv <= 0:
                out[name] = entry
                continue
            kind = name.rsplit(".", 1)[1]
            prefix = f"model.layers.{layer[1]}.self_attn"
            out[f"{prefix}.q_proj.{kind}"] = _rows(entry, 0, q)
            out[f"{prefix}.k_proj.{kind}"] = _rows(entry, q, kv)
            out[f"{prefix}.v_proj.{kind}"] = _rows(entry, q + kv, kv)
        else:
            out[name] = entry
    return out


_BERT_LAYERNORM = re.compile(r"^((?:bert|cls)\..*LayerNorm\.)(weight|bias|gamma|beta)$")
_BERT_RENAMED = {"weight": "gamma", "bias": "beta", "gamma": "weight", "beta": "bias"}


def bert_as_candidate(ours: dict[str, Entry], theirs: dict[str, Entry]) -> dict[str, Entry]:
    """The base with its BERT LayerNorm tensors under the candidate's names. Old checkpoints
    call the weight and bias ``gamma`` and ``beta``; transformers renames them on load, so a
    fine-tune has the new names. A tensor either side stores under both names is left alone."""
    out: dict[str, Entry] = {}
    for name, entry in theirs.items():
        match = _BERT_LAYERNORM.match(name)
        if match:
            other = match[1] + _BERT_RENAMED[match[2]]
            if other in ours and name not in ours and other not in theirs:
                name = other
        out[name] = entry
    return out


def compare(
    candidate: Path,
    candidate_files: list[str],
    base: Path,
    base_files: list[str],
    onnx: list[str] | None = None,
    external: list[str] | None = None,
    gguf: dict[str, list[str]] | None = None,
    peaks: list[str] | None = None,
) -> dict[str, Any]:
    theirs = index(base, base_files)
    ours = index(candidate, candidate_files) if candidate_files else {}
    # A base in the original ChatGLM layout, against a candidate that uses the Hugging Face
    # names (a ``-hf`` conversion or its fine-tune): compare under the same names.
    if ours and chatglm_as_hf(ours) is None and (renamed := chatglm_as_hf(theirs)) is not None:
        theirs = renamed
    base_names, theirs = theirs, bert_as_candidate(ours, theirs)
    found = {"peaks": peak_pairs(ours, theirs, peaks)} if peaks else {}
    if not onnx and not gguf:
        return {**_compare(ours, theirs), **found}
    variants = {}
    for label, files in (gguf or {}).items():
        variants[label] = _gguf_variant(candidate, files, base_names)
    for rel in onnx or []:
        exported, omitted = _onnx_index(candidate, rel, external or [])
        variants[rel] = {
            **_compare(exported, bert_as_candidate(exported, base_names)),
            "omitted": omitted,
        }
    primary = {**_compare(ours, theirs), **found} if candidate_files else {}
    return {"ok": True, "primary": primary, "variants": variants}


MAX_PEAKS = 64


def peak(entry: Entry) -> tuple[float, int] | None:
    """The tensor's largest magnitude over its RMS, and the flat index of that value.
    None for an empty, all-zero or non-finite tensor."""
    total = 0.0
    count = 0
    best = -1.0
    where = -1
    for chunk in float_chunks(entry):
        if not np.isfinite(chunk).all():
            return None
        if chunk.size:
            i = int(np.argmax(np.abs(chunk)))
            if abs(chunk[i]) > best:
                best, where = float(abs(chunk[i])), count + i
        total += float(np.dot(chunk, chunk))
        count += chunk.size
    if not count or total <= 0:
        return None
    return best / math.sqrt(total / count), where


def peak_pairs(
    ours: dict[str, Entry], theirs: dict[str, Entry], names: list[str]
) -> dict[str, list[Any]]:
    """For each named tensor in both models with the same shape and a float dtype:
    ``[candidate ratio, candidate index, base ratio, base index]`` (see :func:`peak`)."""
    found: dict[str, list[Any]] = {}
    for name in names[:MAX_PEAKS]:
        a, b = ours.get(name), theirs.get(name)
        if a is None or b is None or a.shape != b.shape:
            continue
        if a.dtype not in FLOATS or b.dtype not in FLOATS:
            continue
        mine, base = peak(a), peak(b)
        if mine is not None and base is not None:
            found[name] = [mine[0], mine[1], base[0], base[1]]
    return found


def _compare(
    ours: dict[str, Entry], theirs: dict[str, Entry], quantised: dict[str, str] | None = None
) -> dict[str, Any]:
    """``quantised``: candidate tensors stored in GGUF blocks, read as their dequantised
    values. Their dtype differs from the base's by design, so it is not reported."""
    quantised = quantised or {}
    tensors: dict[str, list[float | int | None]] = {}
    shape_differs: dict[str, list[list[int]]] = {}
    dtype_differs: dict[str, list[str]] = {}
    nonfinite: list[str] = []
    zero_norm: list[str] = []
    other_same: list[str] = []
    other_changed: list[str] = []
    not_float = sorted(n for n, e in ours.items() if e.dtype not in FLOATS and n not in quantised)
    # Bytes meaningfully compared, on each side in its own dtype: float tensors whose
    # values were read and are finite, and other tensors whose bytes are equal.
    compared_bytes = compared_base_bytes = 0
    for name in sorted(set(ours) & set(theirs)):
        a, b = ours[name], theirs[name]
        if a.shape != b.shape:
            shape_differs[name] = [list(a.shape), list(b.shape)]
            continue
        if (a.dtype not in FLOATS and name not in quantised) or b.dtype not in FLOATS:
            # Not values this worker can read: equal only if the bytes and dtype are.
            same = a.dtype == b.dtype and same_bytes(a, b)
            (other_same if same else other_changed).append(name)
            if same:
                compared_bytes += a.nbytes
                compared_base_bytes += b.nbytes
            if a.dtype != b.dtype:
                dtype_differs[name] = [a.dtype, b.dtype]
            continue
        if a.dtype != b.dtype and name not in quantised:
            dtype_differs[name] = [a.dtype, b.dtype]
        found = compare_tensor(a, b)
        if not found.finite:
            nonfinite.append(name)
        elif found.zero:
            zero_norm.append(name)
        share = top_share(a, b) if len(a.shape) >= 2 and found.rel else None
        tensors[name] = [found.rel, found.cos, len(a.shape), share]
        if found.finite:
            compared_bytes += a.nbytes
            compared_base_bytes += b.nbytes
    return {
        "ok": True,
        "tensors": tensors,
        "shape_differs": shape_differs,
        "only_candidate": sorted(set(ours) - set(theirs)),
        "only_base": sorted(set(theirs) - set(ours)),
        "not_float": not_float,
        "candidate_count": len(ours),
        "base_count": len(theirs),
        "candidate_bytes": sum(e.nbytes for e in ours.values()),
        "base_bytes": sum(e.nbytes for e in theirs.values()),
        "compared_bytes": compared_bytes,
        "compared_base_bytes": compared_base_bytes,
        "dtype_differs": dtype_differs,
        "nonfinite": nonfinite,
        "zero_norm": zero_norm,
        "other_same": other_same,
        "other_changed": other_changed,
    }


def _gguf_variant(root: Path, files: list[str], theirs: dict[str, Entry]) -> dict[str, Any]:
    from lazaret_ml.worker import gguf_diff

    found = gguf_diff.index(root, files)
    result = _compare(found.tensors, gguf_diff.reorder(theirs, found.permuted), found.quantised)
    types: dict[str, int] = {}
    for kind in found.quantised.values():
        types[kind] = types.get(kind, 0) + 1
    return {
        **result,
        # Coverage of the whole file: tensors left out still count in its bytes.
        "candidate_bytes": found.bytes,
        "omitted": len(found.unmapped) + len(found.undecoded),
        "architecture": found.architecture,
        "unmapped": found.unmapped,
        "undecoded": found.undecoded,
        "quantised": types,
        "types": found.quantised,
        "permuted": len(found.permuted),
    }
