"""Build small synthetic weight files for the rebuild tests: PyTorch zip checkpoints
(pickle opcodes written by hand, so no torch is needed), safetensors and GGUF files."""

from __future__ import annotations

import io
import json
import pickle
import struct
import zipfile
from pathlib import Path

# -- pickle opcodes (protocol 2) --------------------------------------------------------

FALSE = b"\x89"


def glob(module: str, name: str) -> bytes:
    return b"c" + module.encode() + b"\n" + name.encode() + b"\n"


def text(value: str) -> bytes:
    raw = value.encode()
    return b"X" + struct.pack("<I", len(raw)) + raw


def num(value: int) -> bytes:
    return b"J" + struct.pack("<i", value)


def tup(*items: bytes) -> bytes:
    return b"(" + b"".join(items) + b"t"


def call(fn: bytes, *args: bytes) -> bytes:
    return fn + tup(*args) + b"R"


def storage(kind: str, key: str, numel: int) -> bytes:
    return tup(text("storage"), glob("torch", kind), text(key), text("cpu"), num(numel)) + b"Q"


def tensor(store: bytes, offset: int, shape: tuple[int, ...], stride: tuple[int, ...]) -> bytes:
    return call(
        glob("torch._utils", "_rebuild_tensor_v2"),
        store,
        num(offset),
        tup(*map(num, shape)),
        tup(*map(num, stride)),
        FALSE,
        call(glob("collections", "OrderedDict")),
    )


def state_dict(entries: list[tuple[str, bytes]]) -> bytes:
    body = b"".join(text(name) + value for name, value in entries)
    return b"\x80\x02" + call(glob("collections", "OrderedDict")) + b"(" + body + b"u."


def torch_zip(path: Path, pickled: bytes, storages: dict[str, bytes]) -> Path:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as zf:
        zf.writestr("archive/data.pkl", pickled)
        zf.writestr("archive/byteorder", "little")
        for key, data in storages.items():
            zf.writestr(f"archive/data/{key}", data)
        zf.writestr("archive/version", "3\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buffer.getvalue())
    return path


def f32(*values: float) -> bytes:
    return struct.pack(f"<{len(values)}f", *values)


def simple_checkpoint(path: Path) -> Path:
    """Two tensors: a 2x3 matrix and its transpose sharing one storage, plus a bias."""
    pickled = state_dict(
        [
            ("w", tensor(storage("FloatStorage", "0", 6), 0, (2, 3), (3, 1))),
            ("w_t", tensor(storage("FloatStorage", "0", 6), 0, (3, 2), (1, 3))),
            ("b", tensor(storage("HalfStorage", "1", 4), 1, (2,), (1,))),
        ]
    )
    half = struct.pack("<4e", 1.0, 2.0, 3.0, 4.0)
    return torch_zip(path, pickled, {"0": f32(1, 2, 3, 4, 5, 6), "1": half})


LEGACY_MAGIC = 0x1950A86A20F9469CFC6C
LITTLE = {"protocol_version": 1001, "little_endian": True, "type_sizes": {"int": 4, "long": 8}}


def legacy_storage(kind: str, key: str, numel: int, view: bytes = b"N") -> bytes:
    """A storage reference as torch's legacy save writes it, with view metadata."""
    fields = (text("storage"), glob("torch", kind), text(key), text("cpu"), num(numel), view)
    return tup(*fields) + b"Q"


def legacy_checkpoint(
    path: Path,
    pickled: bytes,
    storages: list[tuple[str, int, bytes]],
    info: object = None,
    keys: list[str] | None = None,
    trailing: bytes = b"",
) -> Path:
    """The pre-1.6 torch.save layout: header pickles, state dict, keys, raw storages."""
    out = pickle.dumps(LEGACY_MAGIC, protocol=2) + pickle.dumps(1001, protocol=2)
    out += pickle.dumps(LITTLE if info is None else info, protocol=2)
    out += pickled
    out += pickle.dumps([k for k, _, _ in storages] if keys is None else keys, protocol=2)
    for _, numel, data in storages:
        out += struct.pack("<q", numel) + data
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out + trailing)
    return path


def simple_legacy_checkpoint(path: Path) -> Path:
    """The same tensors as :func:`simple_checkpoint`, in the legacy format."""
    pickled = state_dict(
        [
            ("w", tensor(legacy_storage("FloatStorage", "140001", 6), 0, (2, 3), (3, 1))),
            ("w_t", tensor(legacy_storage("FloatStorage", "140001", 6), 0, (3, 2), (1, 3))),
            ("b", tensor(legacy_storage("HalfStorage", "140002", 4), 1, (2,), (1,))),
        ]
    )
    half = struct.pack("<4e", 1.0, 2.0, 3.0, 4.0)
    return legacy_checkpoint(
        path, pickled, [("140001", 6, f32(1, 2, 3, 4, 5, 6)), ("140002", 4, half)]
    )


# -- safetensors --------------------------------------------------------------------------


def safetensors(
    path: Path,
    tensors: dict[str, tuple[str, list[int], bytes]],
    pad: int = 0,
    metadata: dict[str, str] | None = None,
) -> Path:
    """Tensors are stored in reverse name order, so a rewrite has to sort them."""
    header: dict[str, object] = {"__metadata__": metadata or {"format": "pt"}}
    data, offset = b"", 0
    for name in sorted(tensors, reverse=True):
        dtype, shape, raw = tensors[name]
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + len(raw)]}
        data += raw
        offset += len(raw)
    encoded = json.dumps(header).encode() + b" " * pad
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<Q", len(encoded)) + encoded + data)
    return path


# -- GGUF ------------------------------------------------------------------------------------


def gguf_string(value: str) -> bytes:
    raw = value.encode()
    return struct.pack("<Q", len(raw)) + raw


def gguf(
    path: Path,
    tensors: list[tuple[str, tuple[int, ...], int, bytes]],
    alignment: int = 32,
    padding: bytes = b"\0",
    trailing: bytes = b"",
    kind_alignment: int | None = None,
    strings: dict[str, str] | None = None,
) -> Path:
    """A GGUF v3 file. ``padding`` is repeated to fill alignment gaps. ``strings`` are
    extra string metadata entries."""
    kv = gguf_string("general.architecture") + struct.pack("<I", 8) + gguf_string("llama")
    count = 1
    for key, value in (strings or {}).items():
        kv += gguf_string(key) + struct.pack("<I", 8) + gguf_string(value)
        count += 1
    if kind_alignment is not None:
        kv += gguf_string("general.alignment") + struct.pack("<II", 4, kind_alignment)
        count += 1
    infos, offsets, position = b"", [], 0
    for name, dims, kind, data in tensors:
        position += -position % alignment
        offsets.append(position)
        infos += gguf_string(name) + struct.pack(
            f"<I{len(dims)}QIQ", len(dims), *dims, kind, position
        )
        position += len(data)
    head = b"GGUF" + struct.pack("<IQQ", 3, len(tensors), count) + kv + infos

    def fill(size: int) -> bytes:
        return (padding * (size // max(len(padding), 1) + 1))[:size]

    out = head + fill(-len(head) % alignment)
    start = len(out)
    for (_, _, _, data), offset in zip(tensors, offsets, strict=True):
        out += fill(start + offset - len(out)) + data
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out + trailing)
    return path


def q8_block(scale: int, quants: bytes) -> bytes:
    """A Q8_0 block: fp16 scale bits, then 32 int8 quants."""
    return struct.pack("<H", scale) + quants.ljust(32, b"\0")[:32]


ONE = 0x3C00  # 1.0 in fp16
NEG_ZERO = 0x8000
