"""Pure-FASM compiled `olefile` module (OLE2 Compound Binary File / CFBF reader)."""

from __future__ import annotations

import datetime

_OLE_MAGIC: bytes = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_END_OF_CHAIN: int = 0xFFFFFFFE
_FREE_SECT: int = 0xFFFFFFFF


def _u16(data: bytes, off: int) -> int:
    return data[off] | (data[off + 1] << 8)


def _u32(data: bytes, off: int) -> int:
    return (
        data[off]
        | (data[off + 1] << 8)
        | (data[off + 2] << 16)
        | (data[off + 3] << 24)
    )


def _decode_utf16le(data: bytes, start: int, byte_len: int) -> str:
    out: list[str] = []
    i: int = 0
    while i + 1 < byte_len and start + i + 1 < len(data):
        cp: int = data[start + i] | (data[start + i + 1] << 8)
        if cp == 0:
            break
        if 0xD800 <= cp <= 0xDBFF and i + 3 < byte_len and start + i + 3 < len(data):
            low: int = data[start + i + 2] | (data[start + i + 3] << 8)
            if 0xDC00 <= low <= 0xDFFF:
                full: int = 0x10000 + ((cp - 0xD800) << 10) + (low - 0xDC00)
                out.append(chr(full))
                i += 4
                continue
        out.append(chr(cp))
        i += 2
    return "".join(out)


def isOleFile(filename: str) -> bool:
    try:
        with open(filename, "rb") as f:
            head: bytes = f.read()
    except OSError:
        return False
    if len(head) < 8:
        return False
    return head[:8] == _OLE_MAGIC


class OleStream:
    """In-memory byte stream returned by `OleFileIO.openstream()`."""

    _data: bytes

    def __init__(self, data: bytes) -> None:
        self._data = data

    def read(self) -> bytes:
        return self._data

    def __len__(self) -> int:
        return len(self._data)


class OleMetadata:
    """Minimal OLE2 SummaryInformation metadata holder."""

    title: str
    author: str
    create_time: datetime.datetime | None
    last_saved_time: datetime.datetime | None

    def __init__(self) -> None:
        self.title = ""
        self.author = ""
        self.create_time = None
        self.last_saved_time = None


class _DirEntry:
    name: str
    entry_type: int
    start_sect: int
    size: int

    def __init__(self, name: str, entry_type: int, start_sect: int, size: int) -> None:
        self.name = name
        self.entry_type = entry_type
        self.start_sect = start_sect
        self.size = size


class OleFileIO:
    """Pure-FASM Compound Binary File Format (CFBF / OLE2) reader."""

    _raw: bytes
    _sect_size: int
    _mini_sect_size: int
    _mini_cutoff: int
    _fat: list[int]
    _minifat: list[int]
    _mini_stream: bytes
    _entries: dict[str, _DirEntry]
    _entry_order: list[str]

    def __init__(self, filename: str) -> None:
        self._raw = b""
        self._sect_size = 512
        self._mini_sect_size = 64
        self._mini_cutoff = 4096
        self._fat = []
        self._minifat = []
        self._mini_stream = b""
        self._entries = {}
        self._entry_order = []
        with open(filename, "rb") as f:
            self._raw = f.read()
        self._parse()

    def _sect_off(self, sid: int) -> int:
        return 512 + sid * self._sect_size

    def _read_chain(self, start_sid: int, fat: list[int], max_bytes: int) -> bytes:
        if start_sid >= _END_OF_CHAIN or len(fat) == 0:
            return b""
        chunks: list[bytes] = []
        total: int = 0
        sid: int = start_sid
        steps: int = 0
        limit_steps: int = len(fat) + 2
        while sid < _END_OF_CHAIN and sid < len(fat) and steps < limit_steps:
            off: int = self._sect_off(sid)
            if off < 0 or off >= len(self._raw):
                break
            end_off: int = off + self._sect_size
            if end_off > len(self._raw):
                end_off = len(self._raw)
            chunks.append(self._raw[off:end_off])
            total += end_off - off
            if max_bytes > 0 and total >= max_bytes:
                break
            nxt: int = fat[sid]
            if nxt == sid or nxt >= _END_OF_CHAIN:
                break
            sid = nxt
            steps += 1
        joined: bytes = b""
        i: int = 0
        while i < len(chunks):
            joined = joined + chunks[i]
            i += 1
        if max_bytes > 0 and len(joined) > max_bytes:
            return joined[:max_bytes]
        return joined

    def _read_mini_chain(self, start_sid: int, size: int) -> bytes:
        if start_sid >= _END_OF_CHAIN or len(self._minifat) == 0:
            return b""
        chunks: list[bytes] = []
        total: int = 0
        sid: int = start_sid
        steps: int = 0
        limit_steps: int = len(self._minifat) + 2
        while sid < _END_OF_CHAIN and sid < len(self._minifat) and steps < limit_steps:
            off: int = sid * self._mini_sect_size
            if off < 0 or off >= len(self._mini_stream):
                break
            end_off: int = off + self._mini_sect_size
            if end_off > len(self._mini_stream):
                end_off = len(self._mini_stream)
            chunks.append(self._mini_stream[off:end_off])
            total += end_off - off
            if total >= size:
                break
            nxt: int = self._minifat[sid]
            if nxt == sid or nxt >= _END_OF_CHAIN:
                break
            sid = nxt
            steps += 1
        joined: bytes = b""
        i: int = 0
        while i < len(chunks):
            joined = joined + chunks[i]
            i += 1
        if len(joined) > size:
            return joined[:size]
        return joined

    def _parse(self) -> None:
        raw: bytes = self._raw
        if len(raw) < 512 or raw[:8] != _OLE_MAGIC:
            raise ValueError("olefile: invalid OLE2 signature")
        sect_shift: int = _u16(raw, 30)
        mini_shift: int = _u16(raw, 32)
        if sect_shift < 9 or sect_shift > 12:
            raise ValueError("olefile: unsupported sector shift")
        self._sect_size = 1 << sect_shift
        self._mini_sect_size = 1 << mini_shift
        num_fat: int = _u32(raw, 44)
        first_dir: int = _u32(raw, 48)
        self._mini_cutoff = _u32(raw, 56)
        first_minifat: int = _u32(raw, 60)
        num_minifat: int = _u32(raw, 64)
        first_difat: int = _u32(raw, 68)
        num_difat: int = _u32(raw, 72)

        difat: list[int] = []
        i: int = 0
        while i < 109 and len(difat) < num_fat:
            sid: int = _u32(raw, 76 + i * 4)
            if sid < _END_OF_CHAIN:
                difat.append(sid)
            i += 1
        cur_d: int = first_difat
        d_steps: int = 0
        per_d: int = (self._sect_size // 4) - 1
        while (
            cur_d < _END_OF_CHAIN
            and d_steps < num_difat
            and len(difat) < num_fat
        ):
            doff: int = self._sect_off(cur_d)
            if doff + self._sect_size > len(raw):
                break
            j: int = 0
            while j < per_d and len(difat) < num_fat:
                fsid: int = _u32(raw, doff + j * 4)
                if fsid < _END_OF_CHAIN:
                    difat.append(fsid)
                j += 1
            cur_d = _u32(raw, doff + per_d * 4)
            d_steps += 1

        ents_per_sect: int = self._sect_size // 4
        k: int = 0
        while k < len(difat):
            foff: int = self._sect_off(difat[k])
            if foff + self._sect_size > len(raw):
                break
            m: int = 0
            while m < ents_per_sect:
                self._fat.append(_u32(raw, foff + m * 4))
                m += 1
            k += 1

        if first_minifat < _END_OF_CHAIN and num_minifat > 0:
            mf_bytes: bytes = self._read_chain(
                first_minifat, self._fat, num_minifat * self._sect_size
            )
            mf_cnt: int = len(mf_bytes) // 4
            p: int = 0
            while p < mf_cnt:
                self._minifat.append(_u32(mf_bytes, p * 4))
                p += 1

        dir_bytes: bytes = self._read_chain(first_dir, self._fat, 0)
        num_dir: int = len(dir_bytes) // 128
        root_start: int = _FREE_SECT
        root_size: int = 0
        d_idx: int = 0
        while d_idx < num_dir:
            base: int = d_idx * 128
            name_len: int = _u16(dir_bytes, base + 64)
            entry_type: int = dir_bytes[base + 66]
            start_s: int = _u32(dir_bytes, base + 116)
            sz: int = _u32(dir_bytes, base + 120)
            if entry_type == 5:
                root_start = start_s
                root_size = sz
            elif entry_type == 2 and name_len >= 2 and name_len <= 64:
                nm: str = _decode_utf16le(dir_bytes, base, name_len)
                if nm != "":
                    self._entries[nm] = _DirEntry(nm, entry_type, start_s, sz)
                    self._entry_order.append(nm)
            d_idx += 1

        if root_start < _END_OF_CHAIN and root_size > 0:
            self._mini_stream = self._read_chain(root_start, self._fat, root_size)

    def exists(self, name: str) -> bool:
        return name in self._entries

    def listdir(self) -> list[str]:
        return list(self._entry_order)

    def openstream(self, name: str) -> OleStream:
        if name not in self._entries:
            raise OSError("olefile: stream not found: " + name)
        ent: _DirEntry = self._entries[name]
        if ent.size == 0:
            return OleStream(b"")
        if ent.size < self._mini_cutoff and len(self._mini_stream) > 0:
            return OleStream(self._read_mini_chain(ent.start_sect, ent.size))
        return OleStream(self._read_chain(ent.start_sect, self._fat, ent.size))

    def get_metadata(self) -> OleMetadata:
        return OleMetadata()

    def close(self) -> None:
        self._raw = b""

    def __enter__(self) -> OleFileIO:
        return self

    def __exit__(self, exc_type: str, exc_val: str, exc_tb: str) -> bool:  # type: ignore[exit-return]
        self.close()
        return False


__all__ = ["OleFileIO", "OleMetadata", "OleStream", "isOleFile"]
