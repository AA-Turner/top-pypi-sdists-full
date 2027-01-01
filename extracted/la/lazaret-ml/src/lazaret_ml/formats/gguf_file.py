"""Parse a GGUF file strictly and write it again in canonical form. Runs in the worker.

The canonical form:

- metadata copied key by key as parsed; ``general.alignment`` set to 32 if present;
- tensor data aligned to 32 bytes, in the order of the tensor list, with zeroed padding
  and nothing after the last tensor;
- only standard metadata kept: the ``general.``, ``tokenizer.``, ``quantize.``, ``split.``
  and ``adapter.`` namespaces and the model's own architecture prefix, with values outside
  ``tokenizer.`` at most 64 KiB. Any other key is dropped, so it cannot carry data;
- in quantised blocks, a negative-zero scale is set to +0, and the bits a zero scale
  makes meaningless are cleared, so nothing can hide in them: the quants of a block whose
  scale is zero, the quants of a sub-block whose own scale is zero (K quants, IQ4_XS),
  and the sub-scales or sub-mins of a K-quant block whose d or dmin is zero;
- a NaN or infinite block scale is an error;
- NaN values in float tensors are set to one plain NaN, so their payload bits carry
  nothing.

Tensor types without a known block layout are not supported yet: an error, never a pass.
"""

from __future__ import annotations

import struct
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import BinaryIO

import numpy as np

from lazaret_ml.formats.gguf_meta import (
    ARRAY,
    MAGIC,
    MAX_ARRAY,
    MAX_KV,
    MAX_STRING,
    SCALARS,
    STRING,
)
from lazaret_ml.formats.tensors import TensorHash, tensor_hash

ALIGNMENT = 32
ALIGNMENT_KEY = "general.alignment"
MAX_TENSORS = 1_000_000
MAX_DIMS = 4
MAX_NAME = 1024
UINT32 = 4
CHUNK = 1024 * 1024
KEPT_NAMESPACES = ("general.", "tokenizer.", "quantize.", "split.", "adapter.")
ARCHITECTURE_KEY = "general.architecture"
MAX_META_ENTRY = 64 * 1024  # bytes of one encoded entry, outside tokenizer.*


@dataclass(frozen=True)
class BlockLayout:
    """A quantised block: fp16 scale fields, and the byte ranges each one governs."""

    # (offset of the fp16 scale, byte ranges that mean nothing when it is zero)
    scales: tuple[tuple[int, tuple[tuple[int, int], ...]], ...] = ()
    # fp16 fields that only need negative zero normalised (mins).
    other: tuple[int, ...] = ()
    # Byte ranges cleared only when every scale field in ``scales`` and ``other`` is zero.
    all_zero: tuple[tuple[int, int], ...] = ()
    # Nibble rule for Q2_K: scale byte low nibbles follow d, high nibbles follow dmin.
    nibbles: tuple[int, int] | None = None
    # IQ1_M has no fp16 field: its scale is the top nibbles of four uint16 at this
    # offset, whose low 12 bits are sub-scales. Everything before them is quants.
    packed_scale: int | None = None


@dataclass(frozen=True)
class GgmlType:
    name: str
    block: int  # elements per block
    size: int  # bytes per block
    layout: BlockLayout | None = None


GGML_TYPES: dict[int, GgmlType] = {
    0: GgmlType("F32", 1, 4),
    1: GgmlType("F16", 1, 2),
    2: GgmlType("Q4_0", 32, 18, BlockLayout(scales=((0, ((2, 18),)),))),
    3: GgmlType("Q4_1", 32, 20, BlockLayout(scales=((0, ((4, 20),)),), other=(2,))),
    6: GgmlType("Q5_0", 32, 22, BlockLayout(scales=((0, ((2, 22),)),))),
    7: GgmlType("Q5_1", 32, 24, BlockLayout(scales=((0, ((4, 24),)),), other=(2,))),
    8: GgmlType("Q8_0", 32, 34, BlockLayout(scales=((0, ((2, 34),)),))),
    10: GgmlType(
        "Q2_K",
        256,
        84,
        BlockLayout(scales=((80, ((16, 80),)),), other=(82,), nibbles=(0, 16)),
    ),
    11: GgmlType("Q3_K", 256, 110, BlockLayout(scales=((108, ((0, 108),)),))),
    12: GgmlType(
        "Q4_K", 256, 144, BlockLayout(scales=((0, ((16, 144),)),), other=(2,), all_zero=((4, 16),))
    ),
    13: GgmlType(
        "Q5_K", 256, 176, BlockLayout(scales=((0, ((16, 176),)),), other=(2,), all_zero=((4, 16),))
    ),
    14: GgmlType("Q6_K", 256, 210, BlockLayout(scales=((208, ((0, 208),)),))),
    # The IQ and TQ types, from llama.cpp's ggml-common.h. All but IQ1_M keep one fp16
    # scale for the whole block, and every other byte means nothing when it is zero.
    16: GgmlType("IQ2_XXS", 256, 66, BlockLayout(scales=((0, ((2, 66),)),))),
    17: GgmlType("IQ2_XS", 256, 74, BlockLayout(scales=((0, ((2, 74),)),))),
    18: GgmlType("IQ3_XXS", 256, 98, BlockLayout(scales=((0, ((2, 98),)),))),
    19: GgmlType("IQ1_S", 256, 50, BlockLayout(scales=((0, ((2, 50),)),))),
    20: GgmlType("IQ4_NL", 32, 18, BlockLayout(scales=((0, ((2, 18),)),))),
    21: GgmlType("IQ3_S", 256, 110, BlockLayout(scales=((0, ((2, 110),)),))),
    22: GgmlType("IQ2_S", 256, 82, BlockLayout(scales=((0, ((2, 82),)),))),
    23: GgmlType("IQ4_XS", 256, 136, BlockLayout(scales=((0, ((2, 136),)),))),
    24: GgmlType("I8", 1, 1),
    25: GgmlType("I16", 1, 2),
    26: GgmlType("I32", 1, 4),
    27: GgmlType("I64", 1, 8),
    28: GgmlType("F64", 1, 8),
    29: GgmlType("IQ1_M", 256, 56, BlockLayout(packed_scale=48)),
    30: GgmlType("BF16", 1, 2),
    34: GgmlType("TQ1_0", 256, 54, BlockLayout(scales=((52, ((0, 52),)),))),
    35: GgmlType("TQ2_0", 256, 66, BlockLayout(scales=((64, ((0, 64),)),))),
}


class GgufError(Exception):
    pass


@dataclass
class TensorInfo:
    name: str
    dims: tuple[int, ...]
    kind: int
    offset: int
    nbytes: int

    @property
    def type_name(self) -> str:
        return GGML_TYPES[self.kind].name


@dataclass
class GgufFile:
    version: int
    kv: list[tuple[str, bytes]]  # key and its raw encoded entry (key, type and value)
    alignment: int
    tensors: list[TensorInfo]
    data_start: int
    size: int


@dataclass
class Cleanup:
    """What canonicalising one tensor changed."""

    negative_zero: int = 0  # scale fields set from -0 to +0
    hidden_blocks: int = 0  # blocks with a zero scale whose other bytes were not zero
    dropped_metadata: list[str] = field(default_factory=list)  # metadata keys left out
    nan_payloads: int = 0  # NaN values in float tensors set to the plain NaN
    # Blocks with leftover quants under a zero sub-scale. llama.cpp's quantisers leave
    # these (they skip a sub-block whose scale rounds to zero), so it is not a warning.
    stale_subblocks: int = 0


@dataclass
class Report:
    hidden_padding: int = 0  # non-zero bytes between the tensors
    trailing: int = 0  # bytes after the last tensor
    trailing_nonzero: int = 0


class _Reader:
    def __init__(self, handle: BinaryIO) -> None:
        self.handle = handle

    def take(self, size: int) -> bytes:
        data = self.handle.read(size)
        if len(data) != size:
            raise GgufError("file ends inside the header")
        return data

    def u32(self) -> int:
        value: int = struct.unpack("<I", self.take(4))[0]
        return value

    def u64(self) -> int:
        value: int = struct.unpack("<Q", self.take(8))[0]
        return value

    def string(self, limit: int = MAX_STRING) -> bytes:
        length = self.u64()
        if length > limit:
            raise GgufError(f"string of {length} bytes is too long")
        return self.take(length)

    def skip_value(self, kind: int) -> None:
        if kind == STRING:
            self.string()
        elif kind in SCALARS:
            self.take(struct.calcsize(SCALARS[kind]))
        elif kind == ARRAY:
            item = self.u32()
            count = self.u64()
            if count > MAX_ARRAY:
                raise GgufError(f"array of {count} items is too long")
            if item == ARRAY:
                raise GgufError("nested arrays are not supported")
            if item in SCALARS:
                self.take(count * struct.calcsize(SCALARS[item]))
            elif item == STRING:
                for _ in range(count):
                    self.string()
            else:
                raise GgufError(f"unknown array item type {item}")
        else:
            raise GgufError(f"unknown value type {kind}")


def _decode(raw: bytes, what: str) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise GgufError(f"{what} is not UTF-8") from None


def tensor_bytes(dims: tuple[int, ...], kind: int) -> int:
    ggml = GGML_TYPES.get(kind)
    if ggml is None:
        raise GgufError(f"tensor type {kind} is not supported for rebuild yet")
    count = 1
    for dim in dims:
        count *= dim
    if dims and dims[0] % ggml.block:
        raise GgufError(f"first dimension {dims[0]} is not a multiple of {ggml.name} blocks")
    return count // ggml.block * ggml.size


def parse(path: Path) -> GgufFile:
    size = path.stat().st_size
    with path.open("rb") as handle:
        reader = _Reader(handle)
        if reader.take(4) != MAGIC:
            raise GgufError("not a GGUF file")
        version = reader.u32()
        if version not in {2, 3}:
            raise GgufError(f"GGUF version {version} is not supported")
        tensor_count, kv_count = reader.u64(), reader.u64()
        if kv_count > MAX_KV or tensor_count > MAX_TENSORS:
            raise GgufError("too many metadata keys or tensors")
        kv: list[tuple[str, bytes]] = []
        alignment = ALIGNMENT
        keys: set[str] = set()
        for _ in range(kv_count):
            start = handle.tell()
            key = _decode(reader.string(MAX_NAME), "metadata key")
            if key in keys:
                raise GgufError(f"duplicate metadata key {key[:100]!r}")
            keys.add(key)
            kind = reader.u32()
            value_start = handle.tell()
            reader.skip_value(kind)
            end = handle.tell()
            if key == ALIGNMENT_KEY:
                if kind != UINT32:
                    raise GgufError(f"{ALIGNMENT_KEY} is not a uint32")
                handle.seek(value_start)
                alignment = reader.u32()
                if alignment == 0 or alignment & (alignment - 1):
                    raise GgufError(f"{ALIGNMENT_KEY} {alignment} is not a power of two")
            handle.seek(start)
            kv.append((key, reader.take(end - start)))

        tensors: list[TensorInfo] = []
        names: set[str] = set()
        for _ in range(tensor_count):
            name = _decode(reader.string(MAX_NAME), "tensor name")
            if name in names:
                raise GgufError(f"duplicate tensor name {name[:100]!r}")
            names.add(name)
            n_dims = reader.u32()
            if not 1 <= n_dims <= MAX_DIMS:
                raise GgufError(f"{name[:100]}: {n_dims} dimensions")
            dims = tuple(reader.u64() for _ in range(n_dims))
            kind = reader.u32()
            offset = reader.u64()
            if kind not in GGML_TYPES:
                raise GgufError(
                    f"{name[:100]}: tensor type {kind} is not supported for rebuild yet"
                )
            tensors.append(TensorInfo(name, dims, kind, offset, tensor_bytes(dims, kind)))
        data_start = _align(handle.tell(), alignment)

    position = 0
    for tensor in sorted(tensors, key=lambda t: t.offset):
        if tensor.offset % alignment:
            raise GgufError(f"{tensor.name[:100]}: offset {tensor.offset} is not aligned")
        if tensor.offset < position:
            raise GgufError(f"{tensor.name[:100]}: overlaps the previous tensor")
        position = tensor.offset + tensor.nbytes
    if data_start + position > size:
        raise GgufError("tensor data runs past the end of the file")
    return GgufFile(version, kv, alignment, tensors, data_start, size)


def _align(value: int, alignment: int) -> int:
    return value + (-value % alignment)


def _f16_fields(blocks: np.ndarray, offset: int) -> np.ndarray:
    return blocks[:, offset : offset + 2].view("<u2")[:, 0]


# Float types: (numpy dtype, exponent bits, mantissa bits, the plain NaN).
FLOATS = {
    "F16": ("<u2", 0x7C00, 0x03FF, 0x7E00),
    "BF16": ("<u2", 0x7F80, 0x007F, 0x7FC0),
    "F32": ("<u4", 0x7F800000, 0x007FFFFF, 0x7FC00000),
    "F64": ("<u8", 0x7FF0000000000000, 0x000FFFFFFFFFFFFF, 0x7FF8000000000000),
}
F16_EXPONENT = 0x7C00

# A byte range of a block and the bits in it that hold quants: (start, length, mask).
Region = tuple[int, int, int]


def _plain_nans(data: bytes, name: str, cleanup: Cleanup) -> bytes:
    dtype, exponent, mantissa, plain = FLOATS[name]
    values = np.frombuffer(data, dtype=dtype).copy()
    nan = ((values & exponent) == exponent) & ((values & mantissa) != 0)
    odd = nan & (values != plain)
    cleanup.nan_payloads += int(odd.sum())
    values[nan] = plain
    return values.tobytes()


def _clear(blocks: np.ndarray, zero: np.ndarray, regions: list[Region]) -> np.ndarray:
    """Clear the quant bits under a zero (sub-)scale; say which blocks held any."""
    hidden = np.zeros(len(blocks), dtype=bool)
    for start, length, mask in regions:
        region = blocks[:, start : start + length]
        hidden |= zero & (region & mask).any(axis=1)
        region[zero] &= ~mask & 0xFF
    return hidden


def _k_scales(blocks: np.ndarray, at: int, j: int) -> tuple[np.ndarray, np.ndarray]:
    """Q4_K / Q5_K: sub-block j's 6-bit scale and min, as get_scale_min_k4 reads them."""
    q = blocks[:, at : at + 12].astype(np.uint16)
    if j < 4:
        return q[:, j] & 63, q[:, j + 4] & 63
    return (q[:, j + 4] & 0xF) | ((q[:, j - 4] >> 6) << 4), (q[:, j + 4] >> 4) | (
        (q[:, j] >> 6) << 4
    )


def _subscales(name: str, blocks: np.ndarray) -> np.ndarray:
    """Clear the quants of sub-blocks whose own scale is zero, per llama.cpp's layouts."""
    hidden = np.zeros(len(blocks), dtype=bool)
    if name == "Q2_K":  # scales[16] (low nibble), qs[64] at 16
        for s in range(16):
            h, j, part = s // 8, (s % 8) // 2, s % 2
            zero = (blocks[:, s] & 0xF) == 0
            hidden |= _clear(blocks, zero, [(16 + 32 * h + 16 * part, 16, 3 << (2 * j))])
    elif name == "Q3_K":  # hmask[32], qs[64] at 32, scales[12] at 96 (6-bit, minus 32)
        for s in range(16):
            h, j, part = s // 8, (s % 8) // 2, s % 2
            low = (blocks[:, 96 + s % 8] >> (4 * (s // 8))) & 0xF
            high = (blocks[:, 104 + s % 4] >> (2 * (s // 4))) & 3
            zero = (low | (high << 4)) == 32
            regions = [
                (32 + 32 * h + 16 * part, 16, 3 << (2 * j)),
                (16 * part, 16, 1 << (4 * h + j)),
            ]
            hidden |= _clear(blocks, zero, regions)
    elif name in {"Q4_K", "Q5_K"}:  # d, dmin, scales[12] at 4, (Q5_K: qh[32] at 16), qs
        qs = 16 if name == "Q4_K" else 48
        d_zero = _f16_fields(blocks, 0) == 0
        min_zero = _f16_fields(blocks, 2) == 0
        # Scale bits: bytes 4..8 and low nibbles of 12..16. Min bits: 8..12, high nibbles.
        hidden |= _clear(blocks, d_zero, [(4, 4, 0xFF), (12, 4, 0x0F)])
        hidden |= _clear(blocks, min_zero, [(8, 4, 0xFF), (12, 4, 0xF0)])
        for s in range(8):
            scale, _ = _k_scales(blocks, 4, s)
            regions = [(qs + 32 * (s // 2), 32, 0x0F if s % 2 == 0 else 0xF0)]
            if name == "Q5_K":
                regions.append((16, 32, 1 << s))
            hidden |= _clear(blocks, scale == 0, regions)
    elif name == "Q6_K":  # ql[128], qh[64] at 128, int8 scales[16] at 192, d at 208
        for s in range(16):
            h, k = s // 8, s % 8
            g, half = k // 2, k % 2
            zero = blocks[:, 192 + s] == 0
            regions = [
                (64 * h + 32 * (g % 2) + 16 * half, 16, 0x0F if g < 2 else 0xF0),
                (128 + 32 * h + 16 * half, 16, 3 << (2 * g)),
            ]
            hidden |= _clear(blocks, zero, regions)
    elif name == "IQ4_XS":  # d, scales_h (u16) at 2, scales_l[4] at 4, qs[128] at 8
        scales_h = blocks[:, 2:4].view("<u2")[:, 0]
        for ib in range(8):
            low = (blocks[:, 4 + ib // 2] >> (4 * (ib % 2))) & 0xF
            ls = low.astype(np.uint16) | (((scales_h >> (2 * ib)) & 3) << 4)
            hidden |= _clear(blocks, ls == 32, [(8 + 16 * ib, 16, 0xFF)])
    return hidden


def canonical_data(data: bytes, ggml: GgmlType) -> tuple[bytes, Cleanup]:
    """The tensor's bytes with -0 scales set to +0 and zero-scale blocks cleared."""
    cleanup = Cleanup()
    if ggml.name in FLOATS and data:
        return _plain_nans(data, ggml.name, cleanup), cleanup
    layout = ggml.layout
    if layout is None or not data:
        return data, cleanup
    blocks = np.frombuffer(data, dtype=np.uint8).reshape(-1, ggml.size).copy()
    for offset in (*(s for s, _ in layout.scales), *layout.other):
        if ((_f16_fields(blocks, offset) & F16_EXPONENT) == F16_EXPONENT).any():
            raise GgufError(f"{ggml.name} block has a NaN or infinite scale")
    hidden = np.zeros(len(blocks), dtype=bool)
    zero_all = np.ones(len(blocks), dtype=bool)
    for offset in (*(s for s, _ in layout.scales), *layout.other):
        field_ = _f16_fields(blocks, offset)
        negative = field_ == 0x8000
        cleanup.negative_zero += int(negative.sum())
        field_[negative] = 0
        zero_all &= field_ == 0
    for offset, ranges in layout.scales:
        zero = _f16_fields(blocks, offset) == 0
        for begin, end in ranges:
            hidden |= zero & blocks[:, begin:end].any(axis=1)
            blocks[zero, begin:end] = 0
    for begin, end in layout.all_zero:
        hidden |= zero_all & blocks[:, begin:end].any(axis=1)
        blocks[zero_all, begin:end] = 0
    if layout.nibbles is not None:
        begin, end = layout.nibbles
        d_zero = _f16_fields(blocks, layout.scales[0][0]) == 0
        min_zero = _f16_fields(blocks, layout.other[0]) == 0
        region = blocks[:, begin:end]
        hidden |= d_zero & (region & 0x0F).any(axis=1)
        hidden |= min_zero & (region & 0xF0).any(axis=1)
        region[d_zero] &= 0xF0
        region[min_zero] &= 0x0F
        blocks[:, begin:end] = region
    if layout.packed_scale is not None:
        hidden |= _packed_scale(blocks, layout.packed_scale, cleanup)
    stale = _subscales(ggml.name, blocks)
    cleanup.hidden_blocks = int(hidden.sum())
    cleanup.stale_subblocks = int((stale & ~hidden).sum())
    return blocks.tobytes(), cleanup


def _packed_scale(blocks: np.ndarray, at: int, cleanup: Cleanup) -> np.ndarray:
    """IQ1_M: rebuild the fp16 scale as llama.cpp does, then apply the same rules."""
    sc = blocks[:, at : at + 8].view("<u2")
    d = (sc[:, 0] >> 12) | ((sc[:, 1] >> 8) & 0x00F0) | ((sc[:, 2] >> 4) & 0x0F00)
    d |= sc[:, 3] & 0xF000
    if ((d & F16_EXPONENT) == F16_EXPONENT).any():
        raise GgufError("IQ1_M block has a NaN or infinite scale")
    negative = d == 0x8000
    cleanup.negative_zero += int(negative.sum())
    sc[negative, 3] &= 0x0FFF
    zero = (d & 0x7FFF) == 0
    hidden: np.ndarray = zero & (blocks[:, :at].any(axis=1) | (sc & 0x0FFF).any(axis=1))
    blocks[zero, :at] = 0
    sc[zero] &= 0xF000
    return hidden


def read_tensors(gguf: GgufFile, path: Path) -> Iterator[tuple[TensorInfo, bytes]]:
    with path.open("rb") as handle:
        for tensor in gguf.tensors:
            handle.seek(gguf.data_start + tensor.offset)
            data = handle.read(tensor.nbytes)
            if len(data) != tensor.nbytes:
                raise GgufError(f"{tensor.name[:100]}: file ends inside the tensor")
            yield tensor, data


def gaps(gguf: GgufFile, path: Path) -> Report:
    """Count non-zero bytes between the tensors, and bytes after the last one."""
    report = Report()
    position = header_size(gguf, path)
    spans = sorted((gguf.data_start + t.offset, t.nbytes) for t in gguf.tensors)
    with path.open("rb") as handle:
        for start, length in spans:
            report.hidden_padding += _nonzero(handle, position, start)
            position = start + length
        report.trailing = gguf.size - position
        report.trailing_nonzero = _nonzero(handle, position, gguf.size)
    return report


def _nonzero(handle: BinaryIO, start: int, end: int) -> int:
    count = 0
    handle.seek(start)
    while start < end:
        chunk = handle.read(min(CHUNK, end - start))
        if not chunk:
            break
        count += int(np.count_nonzero(np.frombuffer(chunk, dtype=np.uint8)))
        start += len(chunk)
    return count


def header_size(gguf: GgufFile, path: Path) -> int:
    """Where the tensor list ends, before the padding up to the data section."""
    with path.open("rb") as handle:
        reader = _Reader(handle)
        reader.take(4 + 4 + 8 + 8)
        handle.seek(sum(len(raw) for _, raw in gguf.kv), 1)
        for _ in gguf.tensors:
            reader.string(MAX_NAME)
            n_dims = reader.u32()
            reader.take(8 * n_dims + 4 + 8)
        return handle.tell()


def canonical_offsets(tensors: list[TensorInfo]) -> list[int]:
    offsets, position = [], 0
    for tensor in tensors:
        position = _align(position, ALIGNMENT)
        offsets.append(position)
        position += tensor.nbytes
    return offsets


def _string_value(raw: bytes) -> str | None:
    """The value of an encoded metadata entry, if it is a string."""
    (key_length,) = struct.unpack_from("<Q", raw, 0)
    at = 8 + key_length
    (kind,) = struct.unpack_from("<I", raw, at)
    if kind != STRING:
        return None
    (length,) = struct.unpack_from("<Q", raw, at + 4)
    return raw[at + 12 : at + 12 + length].decode("utf-8", errors="replace")


def keep_metadata(kv: list[tuple[str, bytes]]) -> tuple[list[tuple[str, bytes]], list[str]]:
    """Split the metadata into the entries kept in a rebuild and the keys dropped."""
    arch = next((_string_value(raw) for key, raw in kv if key == ARCHITECTURE_KEY), None)
    prefixes = KEPT_NAMESPACES + ((f"{arch}.",) if arch else ())
    kept, dropped = [], []
    for key, raw in kv:
        known = key.startswith(prefixes)
        too_big = len(raw) > MAX_META_ENTRY and not key.startswith("tokenizer.")
        if known and not too_big:
            kept.append((key, raw))
        else:
            dropped.append(key)
    return kept, dropped


def write_canonical(
    gguf: GgufFile, source: Path, target: Path
) -> tuple[dict[str, TensorHash], Cleanup]:
    """Write ``source`` again in canonical form; return the hash of each tensor as
    written, and what canonicalising changed."""
    kept, dropped = keep_metadata(gguf.kv)
    gguf = replace(gguf, kv=kept)
    offsets = canonical_offsets(gguf.tensors)
    header = encode_header(gguf, offsets)
    hashes: dict[str, TensorHash] = {}
    total = Cleanup(dropped_metadata=dropped)
    with target.open("xb") as out:
        out.write(header)
        out.write(b"\0" * (-len(header) % ALIGNMENT))
        written = 0
        for (tensor, data), offset in zip(read_tensors(gguf, source), offsets, strict=True):
            try:
                canon, cleanup = canonical_data(data, GGML_TYPES[tensor.kind])
            except GgufError as exc:
                raise GgufError(f"{tensor.name[:100]}: {exc}") from None
            total.negative_zero += cleanup.negative_zero
            total.hidden_blocks += cleanup.hidden_blocks
            total.nan_payloads += cleanup.nan_payloads
            total.stale_subblocks += cleanup.stale_subblocks
            out.write(b"\0" * (offset - written))
            out.write(canon)
            written = offset + len(canon)
            hashes[tensor.name] = tensor_hash(tensor.type_name, tensor.dims, canon)
    return hashes, total


def verify_canonical(path: Path) -> tuple[dict[str, TensorHash], list[str]]:
    """Re-read a rebuilt file: its tensor hashes, and how it falls short of canonical."""
    gguf = parse(path)
    problems = []
    if gguf.version != 3:
        problems.append(f"version {gguf.version}, not 3")
    if gguf.alignment != ALIGNMENT:
        problems.append(f"alignment {gguf.alignment}, not {ALIGNMENT}")
    _, extra = keep_metadata(gguf.kv)
    if extra:
        problems.append(f"{len(extra)} metadata key(s) a rebuild leaves out")
    if gguf.data_start != _align(header_size(gguf, path), ALIGNMENT):
        problems.append("data does not start at the first aligned offset")
    if [t.offset for t in gguf.tensors] != canonical_offsets(gguf.tensors):
        problems.append("tensors are not packed in order")
    report = gaps(gguf, path)
    if report.hidden_padding or report.trailing:
        problems.append(f"{report.hidden_padding} padding and {report.trailing} trailing byte(s)")
    hashes: dict[str, TensorHash] = {}
    for tensor, data in read_tensors(gguf, path):
        canon, _ = canonical_data(data, GGML_TYPES[tensor.kind])
        if canon != data:
            problems.append(f"{tensor.name[:100]}: blocks are not canonical")
        hashes[tensor.name] = tensor_hash(tensor.type_name, tensor.dims, data)
    return hashes, problems


def encode_header(gguf: GgufFile, offsets: list[int]) -> bytes:
    parts = [MAGIC, struct.pack("<IQQ", 3, len(gguf.tensors), len(gguf.kv))]
    for key, raw in gguf.kv:
        if key == ALIGNMENT_KEY:
            encoded = key.encode("utf-8")
            raw = struct.pack("<Q", len(encoded)) + encoded + struct.pack("<II", UINT32, ALIGNMENT)
        parts.append(raw)
    for tensor, offset in zip(gguf.tensors, offsets, strict=True):
        name = tensor.name.encode("utf-8")
        parts.append(struct.pack("<Q", len(name)) + name + struct.pack("<I", len(tensor.dims)))
        parts.append(struct.pack(f"<{len(tensor.dims)}Q", *tensor.dims))
        parts.append(struct.pack("<IQ", tensor.kind, offset))
    return b"".join(parts)
