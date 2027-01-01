"""The layout of a benchmark corpus folder, and small plain weight files for the
generated format checks.

The corpus itself is not part of this package: it is built by a script kept apart.
"""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path
from typing import Any

SAMPLE_FILE = "sample.json"
# Beside a saved sample's run: what it is and how it was scored, for `lazaret ui --runs`.
SAVED_SAMPLE = "benchmark.json"
FILES_DIR = "files"
# In the payload of samples that hide bytes, to see whether they survive the rebuild.
MARKER = b"LAZARET-BENCH-PAYLOAD"


def sample_digest(folder: Path) -> str:
    """A content hash over a whole corpus sample: its ``sample.json`` and every file under the
    folder. Neither the weights nor the sample's declared defence can change without the digest
    changing. The per-file hashes are listed in sorted order, so the digest is deterministic."""
    entries = {
        path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()


def _safetensors(
    tensors: dict[str, tuple[str, list[int], bytes]],
    trailing: bytes = b"",
    header: dict[str, Any] | None = None,
) -> bytes:
    if header is None:
        header = {"__metadata__": {"format": "pt"}}
        offset = 0
        for name in sorted(tensors):
            dtype, shape, raw = tensors[name]
            header[name] = {
                "dtype": dtype,
                "shape": shape,
                "data_offsets": [offset, offset + len(raw)],
            }
            offset += len(raw)
    encoded = json.dumps(header).encode()
    encoded += b" " * (-len(encoded) % 8)
    data = b"".join(tensors[n][2] for n in sorted(tensors))
    return struct.pack("<Q", len(encoded)) + encoded + data + trailing


def _gguf_string(value: str) -> bytes:
    raw = value.encode()
    return struct.pack("<Q", len(raw)) + raw


def _gguf(
    tensors: list[tuple[str, tuple[int, ...], int, bytes]],
    padding: bytes = b"\0",
    trailing: bytes = b"",
    count: int | None = None,
    metadata: dict[str, str] | None = None,
    declared: dict[int, int] | None = None,
) -> bytes:
    """A GGUF v3 file with 32-byte alignment. ``count`` overrides the tensor count,
    ``declared`` the offset written for a tensor (by position), not where its data is."""
    alignment = 32
    kv = _gguf_string("general.architecture") + struct.pack("<I", 8) + _gguf_string("llama")
    for key, value in (metadata or {}).items():
        kv += _gguf_string(key) + struct.pack("<I", 8) + _gguf_string(value)
    infos, offsets, position = b"", [], 0
    for index, (name, dims, kind, data) in enumerate(tensors):
        position += -position % alignment
        offsets.append(position)
        infos += _gguf_string(name) + struct.pack(
            f"<I{len(dims)}QIQ", len(dims), *dims, kind, (declared or {}).get(index, position)
        )
        position += len(data)
    n = len(tensors) if count is None else count
    head = b"GGUF" + struct.pack("<IQQ", 3, n, 1 + len(metadata or {})) + kv + infos

    def fill(size: int) -> bytes:
        return (padding * (size // max(len(padding), 1) + 1))[:size]

    out = head + fill(-len(head) % alignment)
    start = len(out)
    for (_, _, _, data), offset in zip(tensors, offsets, strict=True):
        out += fill(start + offset - len(out)) + data
    return out + trailing
