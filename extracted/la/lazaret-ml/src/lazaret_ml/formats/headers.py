"""Strict safetensors header validation. Runs inside the sandbox: it parses untrusted bytes.

A safetensors file is an 8-byte little-endian header length, a JSON header, and the
tensor data. The header maps tensor names to dtype, shape and byte offsets into the
data. A file passes only if:

- the header length is sane and the header is a JSON object (no duplicate keys, no NaN);
- every dtype is known and every shape is a list of non-negative integers;
- each tensor's byte length matches its shape and dtype;
- the tensors are packed back to back from offset 0 and end exactly at end of file, so
  there are no gaps, overlaps or trailing bytes to hide anything in;
- ``__metadata__``, if present, maps strings to strings.

For sharded models, ``model.safetensors.index.json`` must name exactly the tensors the
shards hold, each in the shard that holds it.
"""

from __future__ import annotations

import json
import math
import struct
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MAX_HEADER_BYTES = 100 * 1024 * 1024
MAX_TENSORS = 1_000_000
MAX_DIMS = 32
MAX_INDEX_BYTES = 50 * 1024 * 1024
MAX_ERRORS = 10
# How much of __metadata__ is reported: a header may be 100 MB, the report may not.
MAX_METADATA_KEYS = 50
MAX_METADATA_TEXT = 200
FLOAT_BYTES = {"F64": 8, "F32": 4, "F16": 2, "BF16": 2}

# Bits per element. Sub-byte types must fill whole bytes.
DTYPE_BITS = {
    "BOOL": 8,
    "U8": 8,
    "I8": 8,
    "F8_E5M2": 8,
    "F8_E4M3": 8,
    "F8_E8M0": 8,
    "I16": 16,
    "U16": 16,
    "F16": 16,
    "BF16": 16,
    "I32": 32,
    "U32": 32,
    "F32": 32,
    "F64": 64,
    "I64": 64,
    "U64": 64,
    "C64": 64,
    "F4": 4,
    "F6_E2M3": 6,
    "F6_E3M2": 6,
}


class HeaderError(Exception):
    pass


@dataclass
class FileReport:
    path: str
    ok: bool
    tensors: int = 0
    nonempty_floats: int = 0
    errors: list[str] = field(default_factory=list)
    names: list[str] = field(default_factory=list, repr=False)
    metadata: dict[str, Any] = field(default_factory=dict, repr=False)


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise HeaderError(f"duplicate key {key[:100]!r}")
        result[key] = value
    return result


def _no_constants(name: str) -> None:
    raise HeaderError(f"{name} is not valid JSON")


def load_json(text: bytes) -> Any:  # noqa: ANN401
    try:
        return json.loads(
            text.decode("utf-8"), object_pairs_hook=_no_duplicates, parse_constant=_no_constants
        )
    except UnicodeDecodeError:
        raise HeaderError("header is not UTF-8") from None
    except json.JSONDecodeError as exc:
        raise HeaderError(f"header is not JSON: {exc.msg}") from None
    except RecursionError:
        raise HeaderError("header is nested too deeply") from None


def read_header(path: Path) -> tuple[dict[str, Any], int]:
    """The parsed header and the size of the data section."""
    size = path.stat().st_size
    with path.open("rb") as handle:
        prefix = handle.read(8)
        if len(prefix) < 8:
            raise HeaderError("file is shorter than the 8-byte header length")
        (length,) = struct.unpack("<Q", prefix)
        if length == 0 or length > MAX_HEADER_BYTES:
            raise HeaderError(f"header length {length} is not sane")
        if length > size - 8:
            raise HeaderError(f"header length {length} runs past the end of the file")
        raw = handle.read(length)
    if not raw.startswith(b"{"):
        raise HeaderError("header does not start with '{'")
    header = load_json(raw.rstrip(b" "))
    if not isinstance(header, dict):
        raise HeaderError("header is not a JSON object")
    return header, size - 8 - length


def metadata_report(header: dict[str, Any]) -> dict[str, Any]:
    """The number of ``__metadata__`` keys, and [key, start of value, bytes] for each."""
    metadata = header.get("__metadata__")
    if not isinstance(metadata, dict):
        return {"count": 0, "entries": []}
    return {
        "count": len(metadata),
        "entries": [
            [
                key[:MAX_METADATA_TEXT],
                str(value)[:MAX_METADATA_TEXT],
                len(str(value).encode("utf-8", errors="surrogatepass")),
            ]
            for key, value in list(metadata.items())[:MAX_METADATA_KEYS]
        ],
    }


def validate_file(path: Path, rel: str) -> FileReport:
    report = FileReport(rel, ok=False)
    try:
        header, data_size = read_header(path)
        report.metadata = metadata_report(header)
        report.names = check_header(header, data_size, report.errors)
        report.tensors = len(report.names)
        if not report.errors:
            report.nonempty_floats = sum(
                entry["dtype"] in FLOAT_BYTES and 0 not in entry["shape"]
                for entry in header.values()
            )
    except HeaderError as exc:
        report.errors.append(str(exc))
    except OSError as exc:
        report.errors.append(f"cannot read: {exc.strerror}")
    report.errors = report.errors[:MAX_ERRORS]
    report.ok = not report.errors
    return report


def check_header(header: dict[str, Any], data_size: int, errors: list[str]) -> list[str]:
    """Check every tensor entry; return the tensor names."""
    metadata = header.pop("__metadata__", None)
    if metadata is not None and not (
        isinstance(metadata, dict)
        and all(isinstance(k, str) and isinstance(v, str) for k, v in metadata.items())
    ):
        errors.append("__metadata__ must map strings to strings")
    if len(header) > MAX_TENSORS:
        raise HeaderError(f"{len(header)} tensors is more than {MAX_TENSORS}")

    spans: list[tuple[int, int, str]] = []
    for name, entry in header.items():
        label = name[:100]
        if not isinstance(entry, dict) or set(entry) != {"dtype", "shape", "data_offsets"}:
            errors.append(f"{label}: entry must have exactly dtype, shape and data_offsets")
            continue
        dtype, shape, offsets = entry["dtype"], entry["shape"], entry["data_offsets"]
        if not isinstance(dtype, str) or dtype not in DTYPE_BITS:
            errors.append(f"{label}: unknown dtype {str(dtype)[:20]!r}")
            continue
        if isinstance(shape, list) and len(shape) > MAX_DIMS:
            errors.append(f"{label}: more than {MAX_DIMS} dimensions")
            continue
        if not isinstance(shape, list) or not all(type(d) is int and d >= 0 for d in shape):
            errors.append(f"{label}: shape must be a list of non-negative integers")
            continue
        if not (
            isinstance(offsets, list)
            and len(offsets) == 2
            and all(type(o) is int and o >= 0 for o in offsets)
            and offsets[0] <= offsets[1]
        ):
            errors.append(f"{label}: data_offsets must be [begin, end] with begin <= end")
            continue
        bits = math.prod(shape) * DTYPE_BITS[dtype]
        if bits % 8:
            errors.append(f"{label}: {dtype} data does not fill whole bytes")
            continue
        begin, end = offsets
        if end - begin != bits // 8:
            errors.append(
                f"{label}: {end - begin} bytes, but shape {shape[:8]} of {dtype} needs {bits // 8}"
            )
            continue
        spans.append((begin, end, label))

    position = 0
    for begin, end, label in sorted(spans):
        if begin != position:
            kind = "overlaps the previous tensor" if begin < position else "leaves a gap"
            errors.append(f"{label}: starts at {begin}, {kind} (expected {position})")
        position = max(position, end)
    if not errors and position != data_size:
        if position > data_size:
            errors.append(f"tensors end at {position}, past the {data_size} bytes of data")
        else:
            errors.append(f"{data_size - position} bytes after the last tensor")
    return list(header)


def check_index(index_path: Path, shards: dict[str, FileReport], index_rel: str) -> list[str]:
    """The sharded-model index must match the tensors the shards hold, exactly."""
    errors: list[str] = []
    try:
        if index_path.stat().st_size > MAX_INDEX_BYTES:
            return [f"{index_rel}: too large"]
        data = load_json(index_path.read_bytes())
    except OSError as exc:
        return [f"{index_rel}: cannot read: {exc.strerror}"]
    except HeaderError as exc:
        return [f"{index_rel}: {exc}"]
    weight_map = data.get("weight_map") if isinstance(data, dict) else None
    if not isinstance(weight_map, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in weight_map.items()
    ):
        return [f"{index_rel}: weight_map must map tensor names to shard files"]

    base = Path(index_rel).parent.as_posix()
    held: dict[str, str] = {}
    for rel, report in shards.items():
        for name in report.names:
            held[name] = rel
    for name, shard in weight_map.items():
        rel = shard if base in {"", "."} else f"{base}/{shard}"
        if rel not in shards:
            errors.append(
                f"{index_rel}: {name[:100]} is in {shard[:100]}, which is not in the model"
            )
        elif held.get(name) != rel:
            errors.append(f"{index_rel}: {name[:100]} is not in {shard[:100]}")
    extra = sorted(set(held) - set(weight_map))
    if extra:
        errors.append(f"{index_rel}: shards hold tensors the index does not list: {extra[:3]}")
    return errors[:MAX_ERRORS]


def validate(root: Path, paths: Iterable[str]) -> dict[str, Any]:
    """Validate every safetensors file and index among ``paths``, relative to ``root``."""
    paths = list(paths)
    reports = {rel: validate_file(root / rel, rel) for rel in paths if rel.endswith(".safetensors")}
    index_errors: list[str] = []
    for rel in paths:
        if rel.endswith(".safetensors.index.json"):
            folder = Path(rel).parent.as_posix()
            shards = {r: rep for r, rep in reports.items() if Path(r).parent.as_posix() == folder}
            index_errors.extend(check_index(root / rel, shards, rel))
    return {
        "files": [
            {
                "path": r.path,
                "ok": r.ok,
                "tensors": r.tensors,
                "nonempty_floats": r.nonempty_floats,
                "errors": r.errors,
                "metadata": r.metadata,
            }
            for r in reports.values()
        ],
        "index_errors": index_errors,
        "ok": all(r.ok for r in reports.values()) and not index_errors,
    }
