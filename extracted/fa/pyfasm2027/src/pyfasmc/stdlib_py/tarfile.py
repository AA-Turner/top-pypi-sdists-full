"""Pure-FASM compiled `tarfile` module (POSIX ustar, `.tar`/`.tar.gz`/`.tar.bz2`/`.tar.xz`)."""

from __future__ import annotations

import bz2
import gzip
import lzma
import os
from io import BytesIO
from pathlib import Path

from _pyfasmc_native import bytes_from_list

REGTYPE: bytes = b"0"
AREGTYPE: bytes = b"\x00"
SYMTYPE: bytes = b"2"
DIRTYPE: bytes = b"5"

_BLOCKSIZE: int = 512
_USTAR_MAGIC: str = "ustar\x00"
_USTAR_VERSION: str = "00"


class TarError(Exception):
    """Exception marker for `tarfile.TarError`."""

    msg: str

    def __init__(self, msg: str = "tarfile error") -> None:
        self.msg = msg


class TarInfo:
    """Metadata header for a single tar archive member."""

    name: str
    size: int
    mtime: int
    mode: int
    uid: int
    gid: int
    uname: str
    gname: str
    type: bytes
    linkname: str

    def __init__(self, name: str = "") -> None:
        self.name = name
        self.size = 0
        self.mtime = 0
        self.mode = 0o644
        self.uid = 0
        self.gid = 0
        self.uname = ""
        self.gname = ""
        self.type = REGTYPE
        self.linkname = ""

    def isdir(self) -> bool:
        return self.type == DIRTYPE

    def isreg(self) -> bool:
        return self.type == REGTYPE or self.type == AREGTYPE

    def isfile(self) -> bool:
        return self.isreg()

    def issym(self) -> bool:
        return self.type == SYMTYPE


def _put_ascii(buf: list[int], off: int, text: str, width: int) -> None:
    raw: bytes = text.encode("utf-8")
    n: int = len(raw)
    if n > width:
        n = width
    i: int = 0
    while i < n:
        buf[off + i] = raw[i]
        i += 1


def _put_octal(buf: list[int], off: int, val: int, width: int) -> None:
    v: int = val if val >= 0 else 0
    digits_len: int = width - 1
    digits: list[int] = [48] * digits_len
    pos: int = digits_len - 1
    while pos >= 0 and v > 0:
        digits[pos] = 48 + (v & 7)
        v = v >> 3
        pos -= 1
    i: int = 0
    while i < digits_len:
        buf[off + i] = digits[i]
        i += 1
    buf[off + digits_len] = 0


def _read_cstr(data: bytes, off: int, width: int) -> str:
    end: int = off
    limit: int = off + width
    while end < limit and data[end] != 0:
        end += 1
    if end == off:
        return ""
    part: list[int] = []
    i: int = off
    while i < end:
        part.append(data[i])
        i += 1
    return bytes_from_list(part).decode("utf-8")


def _read_octal(data: bytes, off: int, width: int) -> int:
    limit: int = off + width
    i: int = off
    while i < limit and (data[i] == 32 or data[i] == 0):
        i += 1
    val: int = 0
    while i < limit:
        b: int = data[i]
        if b == 0 or b == 32:
            break
        if b < 48 or b > 55:
            raise TarError("Invalid octal field in tar header")
        val = (val << 3) | (b - 48)
        i += 1
    return val


def _is_zero_block(data: bytes, off: int) -> bool:
    i: int = 0
    while i < _BLOCKSIZE:
        if data[off + i] != 0:
            return False
        i += 1
    return True


def _verify_checksum(data: bytes, off: int) -> bool:
    if off + _BLOCKSIZE > len(data):
        return False
    stored: int = _read_octal(data, off + 148, 8)
    unsigned_sum: int = 0
    signed_sum: int = 0
    i: int = 0
    while i < _BLOCKSIZE:
        b: int = 32 if 148 <= i < 156 else data[off + i]
        unsigned_sum += b
        signed_sum += b - 256 if b >= 128 else b
        i += 1
    return stored in (unsigned_sum, signed_sum)


def _split_ustar_name(name: str) -> tuple[str, str]:
    raw: bytes = name.encode("utf-8")
    if len(raw) <= 100:
        return name, ""
    slash: int = name.rfind("/")
    while slash > 0:
        pfx: str = name[:slash]
        tail: str = name[slash + 1 :]
        if len(pfx.encode("utf-8")) <= 155 and len(tail.encode("utf-8")) <= 100:
            return tail, pfx
        slash = name.rfind("/", 0, slash)
    raise TarError("Tar member name exceeds POSIX ustar limit: " + name)


def _build_header(info: TarInfo) -> bytes:
    buf: list[int] = [0] * _BLOCKSIZE
    norm_name: str = info.name.replace("\\", "/")
    if info.isdir() and len(norm_name) > 0 and not norm_name.endswith("/"):
        norm_name = norm_name + "/"
    short_name, prefix = _split_ustar_name(norm_name)
    _put_ascii(buf, 0, short_name, 100)
    _put_octal(buf, 100, info.mode & 0o7777, 8)
    _put_octal(buf, 108, info.uid, 8)
    _put_octal(buf, 116, info.gid, 8)
    _put_octal(buf, 124, 0 if info.isdir() else info.size, 12)
    _put_octal(buf, 136, info.mtime, 12)
    i: int = 148
    while i < 156:
        buf[i] = 32
        i += 1
    tbyte: int = info.type[0] if len(info.type) > 0 else 48
    buf[156] = tbyte
    _put_ascii(buf, 157, info.linkname, 100)
    _put_ascii(buf, 257, _USTAR_MAGIC, 6)
    _put_ascii(buf, 263, _USTAR_VERSION, 2)
    _put_ascii(buf, 265, info.uname, 32)
    _put_ascii(buf, 297, info.gname, 32)
    _put_octal(buf, 329, 0, 8)
    _put_octal(buf, 337, 0, 8)
    if len(prefix) > 0:
        _put_ascii(buf, 345, prefix, 155)
    chk: int = 0
    j: int = 0
    while j < _BLOCKSIZE:
        chk += buf[j]
        j += 1
    _put_octal(buf, 148, chk, 7)
    buf[155] = 32
    return bytes_from_list(buf)


def _is_safe_relpath(member_name: str) -> bool:
    norm: str = member_name.replace("\\", "/")
    if len(norm) == 0 or norm.startswith("/"):
        return False
    if len(norm) >= 2 and norm[1] == ":":
        return False
    segs: list[str] = norm.split("/")
    return all(seg != ".." for seg in segs)


def _slice_bytes(data: bytes, start: int, length: int) -> bytes:
    if length <= 0:
        return b""
    out: list[int] = []
    i: int = 0
    total: int = len(data)
    while i < length and start + i < total:
        out.append(data[start + i])
        i += 1
    return bytes_from_list(out)


def is_tarfile(path: str) -> bool:
    """Return True if `path` starts with a valid plain or gzip-compressed tar header."""
    if not os.path.isfile(path):
        return False
    try:
        raw: bytes = Path(path).read_bytes()
        if len(raw) >= 2 and raw[0] == 0x1F and raw[1] == 0x8B:
            raw = gzip.decompress(raw)
        if len(raw) < _BLOCKSIZE or _is_zero_block(raw, 0):
            return False
        return _verify_checksum(raw, 0)
    except Exception:
        return False


class TarFile:
    """Pure-FASM POSIX ustar tar archive reader and writer."""

    _path: str
    _mode: str
    _use_gz: bool
    _use_bz2: bool
    _use_xz: bool
    _closed: bool
    _members: list[TarInfo]
    _payloads: list[bytes]

    def __init__(self, name: str, mode: str = "r") -> None:
        self._path = name
        self._mode = mode
        self._use_gz = "gz" in mode
        self._use_bz2 = "bz2" in mode
        self._use_xz = "xz" in mode
        self._closed = False
        self._members = []
        self._payloads = []
        if mode.startswith("r"):
            self._load()
        elif not mode.startswith("w"):
            raise ValueError("Unsupported tar mode: " + mode)

    def _load(self) -> None:
        raw: bytes = Path(self._path).read_bytes()
        if self._use_gz or (
            ("*" in self._mode or self._mode == "r")
            and len(raw) >= 2
            and raw[0] == 0x1F
            and raw[1] == 0x8B
        ):
            raw = gzip.decompress(raw)
        elif self._use_bz2 or (
            ("*" in self._mode or self._mode == "r")
            and len(raw) >= 3
            and raw[0] == 0x42
            and raw[1] == 0x5A
            and raw[2] == 0x68
        ):
            raw = bz2.decompress(raw)
        elif self._use_xz or (
            ("*" in self._mode or self._mode == "r")
            and len(raw) >= 6
            and raw[0] == 0xFD
            and raw[1] == 0x37
            and raw[2] == 0x7A
            and raw[3] == 0x58
            and raw[4] == 0x5A
            and raw[5] == 0x00
        ):
            raw = lzma.decompress(raw)
        n: int = len(raw)
        pos: int = 0
        pending_long_name: str = ""
        while pos + _BLOCKSIZE <= n:
            if _is_zero_block(raw, pos):
                break
            if not _verify_checksum(raw, pos):
                raise TarError("Invalid tar header checksum")
            nm: str = _read_cstr(raw, pos, 100)
            mode_v: int = _read_octal(raw, pos + 100, 8)
            uid_v: int = _read_octal(raw, pos + 108, 8)
            gid_v: int = _read_octal(raw, pos + 116, 8)
            size_v: int = _read_octal(raw, pos + 124, 12)
            mtime_v: int = _read_octal(raw, pos + 136, 12)
            tflag: int = raw[pos + 156]
            link_nm: str = _read_cstr(raw, pos + 157, 100)
            magic: str = _read_cstr(raw, pos + 257, 6)
            uname_v: str = _read_cstr(raw, pos + 265, 32)
            gname_v: str = _read_cstr(raw, pos + 297, 32)
            if magic == "ustar":
                prefix: str = _read_cstr(raw, pos + 345, 155)
                if len(prefix) > 0:
                    nm = prefix + "/" + nm
            pos += _BLOCKSIZE
            if pos + size_v > n:
                raise TarError("Truncated tar archive member: " + nm)
            payload: bytes = _slice_bytes(raw, pos, size_v)
            padded: int = ((size_v + _BLOCKSIZE - 1) // _BLOCKSIZE) * _BLOCKSIZE
            pos += padded
            if tflag == 76:  # GNU @LongLink ('L')
                txt: str = payload.decode("utf-8")
                if len(txt) > 0 and txt[len(txt) - 1] == "\x00":
                    txt = txt[: len(txt) - 1]
                pending_long_name = txt
                continue
            if len(pending_long_name) > 0:
                nm = pending_long_name
                pending_long_name = ""
            if tflag == 120 or tflag == 103:  # pax extended headers ('x', 'g')
                continue
            info: TarInfo = TarInfo(nm)
            info.mode = mode_v
            info.uid = uid_v
            info.gid = gid_v
            info.size = size_v
            info.mtime = mtime_v
            info.uname = uname_v
            info.gname = gname_v
            info.linkname = link_nm
            if tflag == 53 or (tflag == 0 and nm.endswith("/")):
                info.type = DIRTYPE
                info.size = 0
                if len(info.name) > 1 and info.name.endswith("/"):
                    info.name = info.name.rstrip("/")
            elif tflag == 50:
                info.type = SYMTYPE
            elif tflag == 0:
                info.type = AREGTYPE
            else:
                info.type = REGTYPE
            self._members.append(info)
            self._payloads.append(b"" if info.isdir() else payload)

    def getmembers(self) -> list[TarInfo]:
        return list(self._members)

    def getnames(self) -> list[str]:
        out: list[str] = []
        for m in self._members:
            out.append(m.name)
        return out

    def getmember(self, name: str) -> TarInfo:
        norm: str = name.replace("\\", "/")
        for m in self._members:
            if m.name == norm or m.name.rstrip("/") == norm.rstrip("/"):
                return m
        raise KeyError("filename " + name + " not found")

    def extractfile_bytes(self, name: str) -> bytes:
        norm: str = name.replace("\\", "/")
        i: int = 0
        while i < len(self._members):
            m: TarInfo = self._members[i]
            if m.name == norm:
                return self._payloads[i]
            i += 1
        raise KeyError("filename " + name + " not found")

    def extractfile(self, member: TarInfo) -> BytesIO:
        return BytesIO(self.extractfile_bytes(member.name))

    def extractall(self, path: str = ".") -> None:
        os.makedirs(path, exist_ok=True)
        i: int = 0
        while i < len(self._members):
            m: TarInfo = self._members[i]
            if not _is_safe_relpath(m.name):
                raise TarError("Unsafe path in tar archive: " + m.name)
            rel: str = m.name.replace("\\", "/").lstrip("/")
            if rel.startswith("./"):
                rel = rel[2:]
            if len(rel) == 0 or rel == ".":
                i += 1
                continue
            dest: str = os.path.join(path, rel)
            if m.isdir():
                os.makedirs(dest, exist_ok=True)
            elif m.isreg():
                parent: str = os.path.dirname(dest)
                if len(parent) > 0:
                    os.makedirs(parent, exist_ok=True)
                Path(dest).write_bytes(self._payloads[i])
            i += 1

    def addfile_bytes(self, info: TarInfo, data: bytes) -> None:
        copy_info: TarInfo = TarInfo(info.name.replace("\\", "/"))
        copy_info.mode = info.mode
        copy_info.uid = info.uid
        copy_info.gid = info.gid
        copy_info.mtime = info.mtime
        copy_info.uname = info.uname
        copy_info.gname = info.gname
        copy_info.type = info.type
        copy_info.linkname = info.linkname
        if copy_info.isdir():
            copy_info.size = 0
            self._members.append(copy_info)
            self._payloads.append(b"")
        else:
            copy_info.size = len(data)
            self._members.append(copy_info)
            self._payloads.append(data)

    def addfile(self, info: TarInfo, fileobj: BytesIO) -> None:
        self.addfile_bytes(info, fileobj.read())

    def add(self, name: str, arcname: str = "") -> None:
        stored: str = (arcname if len(arcname) > 0 else name).replace("\\", "/")
        if os.path.isdir(name):
            dinfo: TarInfo = TarInfo(stored)
            dinfo.type = DIRTYPE
            dinfo.mode = 0o755
            dinfo.mtime = int(os.path.getmtime(name))
            self.addfile_bytes(dinfo, b"")
            entries: list[str] = sorted(os.listdir(name))
            for ent in entries:
                child_fs: str = os.path.join(name, ent)
                child_arc: str = stored.rstrip("/") + "/" + ent
                self.add(child_fs, child_arc)
            return
        data: bytes = Path(name).read_bytes()
        finfo: TarInfo = TarInfo(stored)
        finfo.type = REGTYPE
        finfo.mode = 0o644
        finfo.size = len(data)
        finfo.mtime = int(os.path.getmtime(name))
        self.addfile_bytes(finfo, data)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if not self._mode.startswith("w"):
            return
        out: list[int] = []
        i: int = 0
        while i < len(self._members):
            hdr: bytes = _build_header(self._members[i])
            j: int = 0
            while j < len(hdr):
                out.append(hdr[j])
                j += 1
            payload: bytes = self._payloads[i]
            k: int = 0
            plen: int = len(payload)
            while k < plen:
                out.append(payload[k])
                k += 1
            rem: int = plen % _BLOCKSIZE
            if rem != 0:
                pad: int = _BLOCKSIZE - rem
                p: int = 0
                while p < pad:
                    out.append(0)
                    p += 1
            i += 1
        # End-of-archive marker: two 512-byte zero blocks.
        z: int = 0
        while z < _BLOCKSIZE * 2:
            out.append(0)
            z += 1
        blob: bytes = bytes_from_list(out)
        if self._use_gz:
            blob = gzip.compress(blob)
        elif self._use_bz2:
            blob = bz2.compress(blob)
        elif self._use_xz:
            blob = lzma.compress(blob)
        Path(self._path).write_bytes(blob)

    def __enter__(self) -> TarFile:
        return self

    def __exit__(self) -> None:
        self.close()


def open(name: str, mode: str = "r") -> TarFile:
    """Open a `.tar`, `.tar.gz`, `.tar.bz2`, or `.tar.xz` archive for reading or writing."""
    return TarFile(name, mode)
