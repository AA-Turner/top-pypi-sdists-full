"""Pure-FASM compiled `zipfile` stdlib module (ZIP reader + stored writer)."""

from __future__ import annotations

import bz2
import lzma
import zlib
from io import BytesIO

from _pyfasmc_native import bytes_from_list

ZIP_STORED: int = 0
ZIP_DEFLATED: int = 8
ZIP_BZIP2: int = 12
ZIP_LZMA: int = 14


class BadZipFile(Exception):
    """Compatibility exception marker for `zipfile.BadZipFile`."""

    msg: str

    def __init__(self, msg: str = "Bad zip file") -> None:
        self.msg = msg


def _u16(data: bytes, off: int) -> int:
    return data[off] | (data[off + 1] << 8)


def _u32(data: bytes, off: int) -> int:
    return (
        data[off]
        | (data[off + 1] << 8)
        | (data[off + 2] << 16)
        | (data[off + 3] << 24)
    )


def _put_u16(out: list[int], v: int) -> None:
    out.append(v & 0xFF)
    out.append((v >> 8) & 0xFF)


def _put_u32(out: list[int], v: int) -> None:
    out.append(v & 0xFF)
    out.append((v >> 8) & 0xFF)
    out.append((v >> 16) & 0xFF)
    out.append((v >> 24) & 0xFF)


def _put_bytes(out: list[int], b: bytes) -> None:
    i: int = 0
    n: int = len(b)
    while i < n:
        out.append(b[i])
        i += 1


def _make_zc_crc_table() -> list[int]:
    tbl: list[int] = []
    i: int = 0
    while i < 256:
        c: int = i
        k: int = 0
        while k < 8:
            c = (((c >> 1) & 0x7FFFFFFF) ^ 0xEDB88320) if (c & 1) != 0 else ((c >> 1) & 0x7FFFFFFF)
            k += 1
        tbl.append(c & 0xFFFFFFFF)
        i += 1
    return tbl


_ZC_CRC_TABLE: list[int] = _make_zc_crc_table()


def _zipcrypto_decrypt(
    payload: bytes, pwd: bytes, flag_bits: int, crc_val: int, mod_time: int
) -> bytes:
    if len(payload) < 12:
        raise RuntimeError("Bad password for zip entry")
    k0: int = 0x12345678
    k1: int = 0x23456789
    k2: int = 0x34567890
    i: int = 0
    np: int = len(pwd)
    while i < np:
        b: int = pwd[i]
        k0 = ((k0 >> 8) & 0x00FFFFFF) ^ _ZC_CRC_TABLE[(k0 ^ b) & 0xFF]
        k1 = ((k1 + (k0 & 0xFF)) * 134775813 + 1) & 0xFFFFFFFF
        k2 = ((k2 >> 8) & 0x00FFFFFF) ^ _ZC_CRC_TABLE[(k2 ^ ((k1 >> 24) & 0xFF)) & 0xFF]
        i += 1
    out: list[int] = []
    n: int = len(payload)
    check_b: int = 0
    j: int = 0
    while j < n:
        tmp: int = (k2 | 2) & 0xFFFF
        kb: int = ((tmp * (tmp ^ 1)) >> 8) & 0xFF
        pb: int = payload[j] ^ kb
        k0 = ((k0 >> 8) & 0x00FFFFFF) ^ _ZC_CRC_TABLE[(k0 ^ pb) & 0xFF]
        k1 = ((k1 + (k0 & 0xFF)) * 134775813 + 1) & 0xFFFFFFFF
        k2 = ((k2 >> 8) & 0x00FFFFFF) ^ _ZC_CRC_TABLE[(k2 ^ ((k1 >> 24) & 0xFF)) & 0xFF]
        if j == 11:
            check_b = pb
        elif j >= 12:
            out.append(pb)
        j += 1
    expected_chk: int = (
        ((mod_time >> 8) & 0xFF) if (flag_bits & 0x08) != 0 else ((crc_val >> 24) & 0xFF)
    )
    if check_b != expected_chk:
        raise RuntimeError("Bad password for zip entry")
    return bytes_from_list(out)


class ZipInfo:
    filename: str
    compress_type: int
    crc: int
    CRC: int
    compress_size: int
    file_size: int
    header_offset: int
    flag_bits: int
    extra: bytes
    _mod_time: int

    def __init__(
        self,
        filename: str,
        compress_type: int = 0,
        crc: int = 0,
        compress_size: int = 0,
        file_size: int = 0,
        header_offset: int = 0,
        flag_bits: int = 0,
        extra: bytes = b"",
        mod_time: int = 0,
    ) -> None:
        self.filename = filename
        self.compress_type = compress_type
        self.crc = crc
        self.CRC = crc
        self.compress_size = compress_size
        self.file_size = file_size
        self.header_offset = header_offset
        self.flag_bits = flag_bits
        self.extra = extra
        self._mod_time = mod_time

    def is_dir(self) -> bool:
        return self.filename.endswith("/")


class ZipFile:
    _path: str
    _mode: str
    _raw: bytes
    _infos: list[ZipInfo]
    _info_map: dict[str, ZipInfo]
    _write_names: list[str]
    _write_data: list[bytes]
    _compression: int
    _compresslevel: int
    _closed: bool

    def __init__(
        self,
        file: str,
        mode: str = "r",
        compression: int = 0,
        allowZip64: bool = True,
        compresslevel: int = -1,
    ) -> None:
        self._path = file
        self._mode = mode
        self._raw = b""
        self._infos = []
        self._info_map = {}
        self._write_names = []
        self._write_data = []
        self._compression = compression
        self._compresslevel = compresslevel
        _az64: bool = allowZip64
        self._closed = False
        if mode == "r" or mode == "rb":
            with open(file, "rb") as f:
                self._raw = f.read()
            self._parse_central_dir()
        elif mode == "w" or mode == "wb":
            self._raw = b""
        else:
            raise ValueError("ZipFile mode must be 'r' or 'w'")

    def _parse_central_dir(self) -> None:
        raw: bytes = self._raw
        n: int = len(raw)
        if n < 22:
            raise BadZipFile("file too short")
        min_off: int = n - 65557 if n > 65557 else 0
        eocd: int = -1
        pos: int = n - 22
        while pos >= min_off:
            if _u32(raw, pos) == 0x06054B50:
                eocd = pos
                break
            pos -= 1
        if eocd < 0:
            raise BadZipFile("end of central directory not found")
        total_entries: int = _u16(raw, eocd + 10)
        cd_off: int = _u32(raw, eocd + 16)
        if cd_off >= n:
            raise BadZipFile("invalid central directory offset")
        cur: int = cd_off
        idx: int = 0
        while idx < total_entries:
            if cur + 46 > n or _u32(raw, cur) != 0x02014B50:
                raise BadZipFile("corrupt central directory header")
            flags_v: int = _u16(raw, cur + 8)
            method: int = _u16(raw, cur + 10)
            mod_t: int = _u16(raw, cur + 12)
            crc_v: int = _u32(raw, cur + 16)
            csz: int = _u32(raw, cur + 20)
            usz: int = _u32(raw, cur + 24)
            nlen: int = _u16(raw, cur + 28)
            elen: int = _u16(raw, cur + 30)
            clen: int = _u16(raw, cur + 32)
            lhoff: int = _u32(raw, cur + 42)
            if cur + 46 + nlen + elen + clen > n:
                raise BadZipFile("truncated central directory entry")
            name: str = raw[cur + 46 : cur + 46 + nlen].decode()
            extra_b: bytes = raw[cur + 46 + nlen : cur + 46 + nlen + elen]
            info: ZipInfo = ZipInfo(name, method, crc_v, csz, usz, lhoff, flags_v, extra_b, mod_t)
            self._infos.append(info)
            self._info_map[name] = info
            cur += 46 + nlen + elen + clen
            idx += 1

    def namelist(self) -> list[str]:
        return [info.filename for info in self._infos]

    def infolist(self) -> list[ZipInfo]:
        return list(self._infos)

    def getinfo(self, name: str) -> ZipInfo:
        if name not in self._info_map:
            raise KeyError("ZipFile: entry not found")
        return self._info_map[name]

    def _read_info_bytes(self, info: ZipInfo, pwd: bytes = b"") -> bytes:
        raw: bytes = self._raw
        lh: int = info.header_offset
        if lh + 30 > len(raw) or _u32(raw, lh) != 0x04034B50:
            raise BadZipFile("corrupt local file header")
        lnlen: int = _u16(raw, lh + 26)
        lelen: int = _u16(raw, lh + 28)
        start: int = lh + 30 + lnlen + lelen
        end: int = start + info.compress_size
        if end > len(raw):
            raise BadZipFile("truncated entry payload")
        payload: bytes = raw[start:end]
        if (info.flag_bits & 0x0001) != 0:
            if len(pwd) == 0:
                raise RuntimeError("File is encrypted, password required")
            payload = _zipcrypto_decrypt(payload, pwd, info.flag_bits, info.crc, info._mod_time)
        if info.compress_type == ZIP_STORED:
            out_s: bytes = payload
        elif info.compress_type == ZIP_DEFLATED:
            out_s = zlib.decompress(payload, -15)
        elif info.compress_type == ZIP_BZIP2:
            out_s = bz2.decompress(payload)
        elif info.compress_type == ZIP_LZMA:
            if len(payload) < 9:
                raise BadZipFile("truncated LZMA header")
            props_sz: int = _u16(payload, 2)
            if props_sz != 5 or 4 + props_sz > len(payload):
                raise BadZipFile("invalid LZMA properties size")
            alone_buf: list[int] = []
            _put_bytes(alone_buf, payload[4:9])
            _put_u32(alone_buf, info.file_size)
            _put_u32(alone_buf, 0)
            _put_bytes(alone_buf, payload[9:])
            out_s = lzma.decompress(bytes_from_list(alone_buf), lzma.FORMAT_ALONE)
        else:
            raise BadZipFile("unsupported compression method")
        if (info.compress_type != ZIP_STORED or (info.flag_bits & 0x0001) != 0) and (
            zlib.crc32(out_s) & 0xFFFFFFFF
        ) != info.crc:
            raise BadZipFile("CRC-32 mismatch")
        return out_s

    def read(self, name: str, pwd: bytes = b"") -> bytes:
        return self._read_info_bytes(self.getinfo(name), pwd)

    def open(self, name: str, mode: str = "r", pwd: bytes = b"") -> BytesIO:
        _m: str = mode
        return BytesIO(self._read_info_bytes(self.getinfo(name), pwd))

    def open_info(self, info: ZipInfo, mode: str = "r", pwd: bytes = b"") -> BytesIO:
        _m: str = mode
        return BytesIO(self._read_info_bytes(info, pwd))

    def write(self, filename: str, arcname: str = "") -> None:
        if self._mode != "w" and self._mode != "wb":
            raise ValueError("ZipFile not open for writing")
        with open(filename, "rb") as f:
            data: bytes = f.read()
        self.writestr_bytes(arcname if len(arcname) > 0 else filename, data)

    def writestr(self, name: str, data: str) -> None:
        self.writestr_bytes(name, data.encode())

    def writestr_bytes(self, name: str, data: bytes) -> None:
        if self._mode != "w" and self._mode != "wb":
            raise ValueError("ZipFile not open for writing")
        self._write_names.append(name)
        self._write_data.append(data)

    def _flush_write(self) -> None:
        out: list[int] = []
        cd: list[int] = []
        count: int = len(self._write_names)
        i: int = 0
        while i < count:
            name_b: bytes = self._write_names[i].encode()
            payload: bytes = self._write_data[i]
            crc_v: int = zlib.crc32(payload)
            comp_payload: bytes = payload
            ver_needed: int = 20
            if self._compression == ZIP_STORED:
                comp_payload = payload
                ver_needed = 20
            elif self._compression == ZIP_DEFLATED:
                dlvl: int = 6 if self._compresslevel < 0 else self._compresslevel
                comp_payload = zlib.compress_raw(payload, dlvl)  # type: ignore[attr-defined]
                ver_needed = 20
            elif self._compression == ZIP_BZIP2:
                lvl: int = (
                    9
                    if self._compresslevel < 1 or self._compresslevel > 9
                    else self._compresslevel
                )
                comp_payload = bz2.compress(payload, lvl)
                ver_needed = 46
            elif self._compression == ZIP_LZMA:
                alone: bytes = lzma.compress(payload, lzma.FORMAT_ALONE)
                lz_buf: list[int] = [9, 20, 5, 0]
                _put_bytes(lz_buf, alone[0:5])
                _put_bytes(lz_buf, alone[13:])
                comp_payload = bytes_from_list(lz_buf)
                ver_needed = 63
            else:
                raise BadZipFile("unsupported compression method")
            lh_off: int = len(out)
            # Local file header
            _put_u32(out, 0x04034B50)
            _put_u16(out, ver_needed)
            _put_u16(out, 0x0800)  # UTF-8 flag
            _put_u16(out, self._compression)
            _put_u16(out, 0)
            _put_u16(out, 0)
            _put_u32(out, crc_v)
            _put_u32(out, len(comp_payload))
            _put_u32(out, len(payload))
            _put_u16(out, len(name_b))
            _put_u16(out, 0)
            _put_bytes(out, name_b)
            _put_bytes(out, comp_payload)
            # Central directory header
            _put_u32(cd, 0x02014B50)
            _put_u16(cd, ver_needed)
            _put_u16(cd, ver_needed)
            _put_u16(cd, 0x0800)
            _put_u16(cd, self._compression)
            _put_u16(cd, 0)
            _put_u16(cd, 0)
            _put_u32(cd, crc_v)
            _put_u32(cd, len(comp_payload))
            _put_u32(cd, len(payload))
            _put_u16(cd, len(name_b))
            _put_u16(cd, 0)
            _put_u16(cd, 0)
            _put_u16(cd, 0)
            _put_u16(cd, 0)
            _put_u32(cd, 0)
            _put_u32(cd, lh_off)
            _put_bytes(cd, name_b)
            i += 1
        cd_off: int = len(out)
        cd_sz: int = len(cd)
        ci: int = 0
        while ci < cd_sz:
            out.append(cd[ci])
            ci += 1
        # End of central directory
        _put_u32(out, 0x06054B50)
        _put_u16(out, 0)
        _put_u16(out, 0)
        _put_u16(out, count)
        _put_u16(out, count)
        _put_u32(out, cd_sz)
        _put_u32(out, cd_off)
        _put_u16(out, 0)
        with open(self._path, "wb") as f:
            f.write(bytes_from_list(out))

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._mode == "w" or self._mode == "wb":
            self._flush_write()

    def __enter__(self) -> ZipFile:
        return self

    def __exit__(self) -> None:
        self.close()


def is_zipfile(filename: str) -> bool:
    """Return True if `filename` contains a valid End-of-Central-Directory record."""
    try:
        data: bytes = b""
        with open(filename, "rb") as f:
            data = f.read()
    except OSError:
        return False
    n: int = len(data)
    if n < 22:
        return False
    # Check PK\x03\x04 / PK\x05\x06 / PK\x01\x02 header or trailing EOCD record.
    search_start: int = n - 65557 if n > 65557 else 0
    pos: int = n - 22
    while pos >= search_start:
        if _u32(data, pos) == 0x06054B50:
            comment_len: int = _u16(data, pos + 20)
            if pos + 22 + comment_len == n:
                cd_sz: int = _u32(data, pos + 12)
                cd_off: int = _u32(data, pos + 16)
                if cd_off + cd_sz <= pos:
                    return True
        pos -= 1
    return False
