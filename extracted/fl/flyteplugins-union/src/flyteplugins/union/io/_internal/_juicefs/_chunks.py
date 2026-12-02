"""A volume's chunk objects, read from (and re-identified in) a binary dump.

:meth:`Volume.clone` needs two things from a volume's metadata: the object key
of every block any slice references, and a copy of the metadata that names a
*different* filesystem. Both come from one ``juicefs dump --binary`` stream,
which :func:`rewrite_dump` reads once while writing the re-identified copy.

Object keys (``pkg/chunk/cached_store.go``, ``rSlice.key``) are relative to the
bucket ROOT -- every JuiceFS object driver drops the path of ``--bucket`` -- and
prefixed by the format name::

    {Name}/chunks/{id/1e6}/{id/1e3}/{id}_{indx}_{bsize}         default
    {Name}/chunks/{id%256:02X}/{id/1e6}/{id}_{indx}_{bsize}     HashPrefix

where a slice of ``size`` bytes is cut into ``BlockSize`` KiB blocks and only
the last one is short.

The dump format (``pkg/meta/backup.go``) is a run of segments -- a big-endian
``u32`` type, a ``u64`` length and that many bytes of protobuf
(``pkg/meta/pb/backup.proto``) -- then the ``u32`` end marker, a ``Footer``
protobuf and its ``u64`` length. ``juicefs load`` reads the segments in order.
Only the format segment is rewritten; every other segment is copied byte for
byte, and the footer's segment offsets are shifted by the size change.
"""

from __future__ import annotations

import json
import os
import struct
from dataclasses import dataclass
from typing import BinaryIO, Callable, Iterable, Iterator, List, Optional, Set, Tuple, Union

_BAK_MAGIC = 0x747083  # also the end-of-segments marker
_SEG_FORMAT = 1
_SEG_COUNTER = 2
_SEG_CHUNK = 5
_SLICE_BYTES = 24  # pos u32, id u64, size u32, off u32, len u32 (pkg/meta/slice.go)


class UnsupportedLayout(Exception):
    """The volume's object layout or dump is one this module can't handle."""


@dataclass(frozen=True)
class ChunkLayout:
    """The parts of a volume's ``Format`` that decide its object keys."""

    name: str
    block_size: int  # bytes
    hash_prefix: bool = False
    # Read-only chunk layers beneath ``name`` (``Format.ChunkLayers``), oldest
    # first: ``(prefix, below)`` -- a slice below ``below`` (and not below an
    # earlier layer's) lives under ``prefix``.
    layers: Tuple[Tuple[str, int], ...] = ()

    @classmethod
    def from_setting(cls, setting: dict) -> "ChunkLayout":
        if setting.get("Shards"):
            raise UnsupportedLayout(f"volume {setting.get('Name')!r} is sharded across {setting['Shards']} buckets")
        return cls(
            name=setting["Name"],
            block_size=int(setting["BlockSize"]) * 1024,
            hash_prefix=bool(setting.get("HashPrefix")),
            layers=tuple((layer["Prefix"], int(layer["Below"])) for layer in setting.get("ChunkLayers") or ()),
        )

    def prefix_of(self, slice_id: int) -> str:
        """The object prefix holding ``slice_id``'s blocks."""
        for prefix, below in self.layers:
            if slice_id < below:
                return prefix
        return f"{self.name}/"


def slice_keys(slice_id: int, size: int, layout: ChunkLayout) -> Iterator[str]:
    """The keys of every block of one slice, relative to the bucket root."""
    if slice_id == 0 or size <= 0:  # id 0 is a hole: nothing stored
        return
    bs = layout.block_size
    prefix = layout.prefix_of(slice_id)
    if layout.hash_prefix:
        base = f"{prefix}chunks/{slice_id % 256:02X}/{slice_id // 1_000_000}/{slice_id}"
    else:
        base = f"{prefix}chunks/{slice_id // 1_000_000}/{slice_id // 1000}/{slice_id}"
    for indx in range((size - 1) // bs + 1):
        yield f"{base}_{indx}_{min(bs, size - indx * bs)}"


def block_copies(slices: Iterable[Tuple[int, int]], src: ChunkLayout, dst: ChunkLayout) -> Iterator[Tuple[str, str]]:
    """``(source_key, destination_key)`` for every block of every slice."""
    for slice_id, size in sorted(slices):
        yield from zip(slice_keys(slice_id, size, src), slice_keys(slice_id, size, dst))


# --- protobuf, just enough of it --------------------------------------------


def _varint(buf: bytes, pos: int) -> Tuple[int, int]:
    result = shift = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if b < 0x80:
            return result, pos
        shift += 7


def _put_varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def _fields(buf: bytes) -> Iterator[Tuple[int, int, Union[int, bytes]]]:
    """``(field, wire_type, value)``: an int for varints, bytes for
    length-delimited fields. Fixed-width fields don't occur in these messages."""
    pos = 0
    while pos < len(buf):
        key, pos = _varint(buf, pos)
        field, wt = key >> 3, key & 7
        if wt == 0:
            value, pos = _varint(buf, pos)
            yield field, wt, value
        elif wt == 2:
            n, pos = _varint(buf, pos)
            yield field, wt, buf[pos : pos + n]
            pos += n
        else:
            raise UnsupportedLayout(f"unexpected protobuf wire type {wt} in a juicefs dump")


def _ld(field: int, data: bytes) -> bytes:
    return _put_varint(field << 3 | 2) + _put_varint(len(data)) + data


def _chunk_slices(batch: bytes, into: Set[Tuple[int, int]]) -> None:
    """Add the ``(id, size)`` of every slice in a chunk batch (``Batch.chunks``
    = field 3; ``Chunk.slices`` = field 3, packed 24-byte records)."""
    for field, _, chunk in _fields(batch):
        if field != 3 or not isinstance(chunk, bytes):
            continue
        for cf, _, raw in _fields(chunk):
            if cf != 3 or not isinstance(raw, bytes):
                continue
            if len(raw) % _SLICE_BYTES:
                raise UnsupportedLayout(f"corrupt slice list of {len(raw)} bytes in a juicefs dump")
            for off in range(0, len(raw), _SLICE_BYTES):
                slice_id, size = struct.unpack_from(">QI", raw, off + 4)
                if slice_id:
                    into.add((slice_id, size))


def _shift_footer(footer: bytes, resized: List[Tuple[int, int]]) -> bytes:
    """The footer with every segment offset moved past the ``(offset, delta)``
    size changes of the segments before it."""
    out = bytearray()
    for field, wt, value in _fields(footer):
        if isinstance(value, int):  # magic, version
            out += _put_varint(field << 3 | wt) + _put_varint(value)
            continue
        entry = bytearray()
        for ef, _, ev in _fields(value):  # map entry: 1 = name, 2 = SegInfo
            assert isinstance(ev, bytes)
            if ef != 2:
                entry += _ld(ef, ev)
                continue
            offsets: List[int] = []
            info = bytearray()
            for sf, swt, sv in _fields(ev):
                if sf == 1 and swt == 2:  # packed offsets
                    assert isinstance(sv, bytes)
                    pos = 0
                    while pos < len(sv):
                        o, pos = _varint(sv, pos)
                        offsets.append(o)
                elif sf == 1:
                    assert isinstance(sv, int)
                    offsets.append(sv)
                else:
                    assert isinstance(sv, int)
                    info += _put_varint(sf << 3 | swt) + _put_varint(sv)
            packed = b"".join(_put_varint(o + sum(d for at, d in resized if o > at)) for o in offsets)
            entry += _ld(2, _ld(1, packed) + bytes(info))
        out += _ld(3, bytes(entry))
    return bytes(out)


def _read_exact(f: BinaryIO, n: int) -> bytes:
    data = f.read(n)
    if len(data) != n:
        raise UnsupportedLayout("truncated juicefs dump")
    return data


def _encode(fields: Iterable[Tuple[int, int, Union[int, bytes]]]) -> bytes:
    out = bytearray()
    for field, wt, value in fields:
        if isinstance(value, int):
            out += _put_varint(field << 3 | wt) + _put_varint(value)
        else:
            out += _ld(field, value)
    return bytes(out)


def _rewrite_counters(batch: bytes, update: Callable[[dict], dict]) -> bytes:
    """``Batch.counters`` (field 13, ``Counter{key=1, value=2}``) through ``update``."""
    counters = {}
    for field, _, entry in _fields(batch):
        if field == 13 and isinstance(entry, bytes):
            kv = {f: v for f, _, v in _fields(entry)}
            key = kv.get(1)
            if isinstance(key, bytes):
                counters[key.decode()] = kv.get(2, 0)
    new = update(dict(counters))
    out = [(f, wt, v) for f, wt, v in _fields(batch) if f != 13]
    for key, value in new.items():
        out.append((13, 2, _encode([(1, 2, key.encode()), (2, 0, int(value))])))
    return _encode(out)


def read_setting(path: str) -> dict:
    """The ``Format`` of a binary dump, without reading past it."""
    with open(path, "rb") as f:
        while True:
            (typ,) = struct.unpack(">I", _read_exact(f, 4))
            if typ == _BAK_MAGIC:
                raise UnsupportedLayout(f"{path} is not a juicefs binary dump (no format segment)")
            (length,) = struct.unpack(">Q", _read_exact(f, 8))
            data = _read_exact(f, length)
            if typ == _SEG_FORMAT:
                raw = next((v for fld, _, v in _fields(data) if fld == 1), None)
                if not isinstance(raw, bytes):
                    raise UnsupportedLayout("juicefs dump has an empty format segment")
                return json.loads(raw)


def rewrite_dump(
    src_path: str,
    dst_path: str,
    update_setting: Callable[[dict], dict],
    update_counters: Optional[Callable[[dict], dict]] = None,
) -> Tuple[dict, Set[Tuple[int, int]]]:
    """Copy a binary dump with its format replaced by ``update_setting(old)``
    and, when given, its counters (``{"nextChunk": n, ...}``) by
    ``update_counters(old)``.

    Returns ``(old_setting, {(slice_id, slice_size)})`` -- every slice any
    chunk record points at, the trash included.
    """
    setting = None
    slices: Set[Tuple[int, int]] = set()
    resized: List[Tuple[int, int]] = []
    pos = 0
    with open(src_path, "rb") as f, open(dst_path, "wb") as out:
        while True:
            (typ,) = struct.unpack(">I", _read_exact(f, 4))
            if typ == _BAK_MAGIC:
                rest = f.read()
                (footer_len,) = struct.unpack(">Q", rest[-8:])
                footer = _shift_footer(rest[-8 - footer_len : -8], resized)
                out.write(struct.pack(">I", _BAK_MAGIC) + footer + struct.pack(">Q", len(footer)))
                break
            (length,) = struct.unpack(">Q", _read_exact(f, 8))
            data = _read_exact(f, length)
            new = data
            if typ == _SEG_FORMAT:
                if setting is not None:
                    raise UnsupportedLayout("juicefs dump has two format segments")
                raw = next((v for fld, _, v in _fields(data) if fld == 1), None)
                if not isinstance(raw, bytes):
                    raise UnsupportedLayout("juicefs dump has an empty format segment")
                setting = json.loads(raw)
                new = _ld(1, json.dumps(update_setting(dict(setting))).encode())
            elif typ == _SEG_COUNTER and update_counters is not None:
                new = _rewrite_counters(data, update_counters)
            elif typ == _SEG_CHUNK:
                _chunk_slices(data, slices)
            if len(new) != len(data):
                resized.append((pos, len(new) - len(data)))
            out.write(struct.pack(">IQ", typ, len(new)) + new)
            pos += 12 + length
    if setting is None:
        raise UnsupportedLayout(f"{src_path} is not a juicefs binary dump (no format segment)")
    return setting, slices


def read_dump(path: str) -> Tuple[dict, Set[Tuple[int, int]]]:
    """``(setting, {(slice_id, slice_size)})`` of a binary dump."""
    return rewrite_dump(path, os.devnull, lambda setting: setting)
