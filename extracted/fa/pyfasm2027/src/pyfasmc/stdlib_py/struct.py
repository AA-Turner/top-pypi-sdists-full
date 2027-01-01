"""Pure-FASM compiled `struct` module for binary packing and unpacking."""

from __future__ import annotations

from _pyfasmc_native import bits_to_float, bytes_from_list, float_to_bits


class error(Exception):
    """Exception marker for `struct.error`."""

    msg: str

    def __init__(self, msg: str = "struct error") -> None:
        self.msg = msg


def _check_bounds(data: bytes, offset: int, size: int) -> None:
    if offset < 0 or offset + size > len(data):
        raise error("unpack requires a buffer of sufficient size")


def _pack_u_le(val: int, nbytes: int) -> bytes:
    out: list[int] = []
    i: int = 0
    while i < nbytes:
        out.append((val >> (i * 8)) & 255)
        i += 1
    return bytes_from_list(out)


def _pack_u_be(val: int, nbytes: int) -> bytes:
    out: list[int] = []
    i: int = nbytes - 1
    while i >= 0:
        out.append((val >> (i * 8)) & 255)
        i -= 1
    return bytes_from_list(out)


def _unpack_u_le(data: bytes, offset: int, nbytes: int) -> int:
    _check_bounds(data, offset, nbytes)
    acc: int = 0
    i: int = 0
    while i < nbytes:
        acc = acc | (data[offset + i] << (i * 8))
        i += 1
    return acc


def _unpack_u_be(data: bytes, offset: int, nbytes: int) -> int:
    _check_bounds(data, offset, nbytes)
    acc: int = 0
    i: int = 0
    while i < nbytes:
        acc = (acc << 8) | data[offset + i]
        i += 1
    return acc


def _sign_extend(val: int, bits: int) -> int:
    half: int = 1 << (bits - 1)
    if val >= half:
        return val - (1 << bits)
    return val


def calcsize(fmt: str) -> int:
    total: int = 0
    count: int = 0
    has_count: bool = False
    i: int = 0
    n: int = len(fmt)
    while i < n:
        ch: str = fmt[i]
        i += 1
        if ch == " " or ch == "\t" or ch == "<" or ch == ">" or ch == "!" or ch == "=":
            continue
        if "0" <= ch <= "9":
            count = count * 10 + int(ch)
            has_count = True
            continue
        mult: int = count if has_count else 1
        count = 0
        has_count = False
        if ch == "b" or ch == "B" or ch == "c" or ch == "x" or ch == "s" or ch == "?":
            total += mult
        elif ch == "h" or ch == "H":
            total += mult * 2
        elif ch == "i" or ch == "I" or ch == "l" or ch == "L" or ch == "f":
            total += mult * 4
        elif ch == "q" or ch == "Q" or ch == "d":
            total += mult * 8
        else:
            raise error("Unsupported struct format character")
    return total


def pack_u8(val: int) -> bytes:
    if val < 0 or val > 255:
        raise error("u8 out of range")
    return bytes_from_list([val])


def pack_i8(val: int) -> bytes:
    if val < -128 or val > 127:
        raise error("i8 out of range")
    return bytes_from_list([val & 255])


def pack_i16_le(val: int) -> bytes:
    return _pack_u_le(val & 0xFFFF, 2)


def pack_u16_le(val: int) -> bytes:
    return _pack_u_le(val & 0xFFFF, 2)


def pack_i16_be(val: int) -> bytes:
    return _pack_u_be(val & 0xFFFF, 2)


def pack_u16_be(val: int) -> bytes:
    return _pack_u_be(val & 0xFFFF, 2)


def pack_i32_le(val: int) -> bytes:
    return _pack_u_le(val & 0xFFFFFFFF, 4)


def pack_u32_le(val: int) -> bytes:
    return _pack_u_le(val & 0xFFFFFFFF, 4)


def pack_i32_be(val: int) -> bytes:
    return _pack_u_be(val & 0xFFFFFFFF, 4)


def pack_u32_be(val: int) -> bytes:
    return _pack_u_be(val & 0xFFFFFFFF, 4)


def pack_i64_le(val: int) -> bytes:
    return _pack_u_le(val, 8)


def pack_i64_be(val: int) -> bytes:
    return _pack_u_be(val, 8)


def pack_f64_le(val: float) -> bytes:
    return _pack_u_le(float_to_bits(val), 8)


def pack_f64_be(val: float) -> bytes:
    return _pack_u_be(float_to_bits(val), 8)


def unpack_u8(data: bytes, offset: int = 0) -> int:
    _check_bounds(data, offset, 1)
    return data[offset]


def unpack_i8(data: bytes, offset: int = 0) -> int:
    return _sign_extend(unpack_u8(data, offset), 8)


def unpack_u16_le(data: bytes, offset: int = 0) -> int:
    return _unpack_u_le(data, offset, 2)


def unpack_i16_le(data: bytes, offset: int = 0) -> int:
    return _sign_extend(_unpack_u_le(data, offset, 2), 16)


def unpack_u16_be(data: bytes, offset: int = 0) -> int:
    return _unpack_u_be(data, offset, 2)


def unpack_i16_be(data: bytes, offset: int = 0) -> int:
    return _sign_extend(_unpack_u_be(data, offset, 2), 16)


def unpack_u32_le(data: bytes, offset: int = 0) -> int:
    return _unpack_u_le(data, offset, 4)


def unpack_i32_le(data: bytes, offset: int = 0) -> int:
    return _sign_extend(_unpack_u_le(data, offset, 4), 32)


def unpack_u32_be(data: bytes, offset: int = 0) -> int:
    return _unpack_u_be(data, offset, 4)


def unpack_i32_be(data: bytes, offset: int = 0) -> int:
    return _sign_extend(_unpack_u_be(data, offset, 4), 32)


def unpack_i64_le(data: bytes, offset: int = 0) -> int:
    return _unpack_u_le(data, offset, 8)


def unpack_i64_be(data: bytes, offset: int = 0) -> int:
    return _unpack_u_be(data, offset, 8)


def unpack_f64_le(data: bytes, offset: int = 0) -> float:
    return bits_to_float(_unpack_u_le(data, offset, 8))


def unpack_f64_be(data: bytes, offset: int = 0) -> float:
    return bits_to_float(_unpack_u_be(data, offset, 8))


def pack_i32_list_le(values: list[int]) -> bytes:
    out: list[int] = []
    for v in values:
        out.append(v & 255)
        out.append((v >> 8) & 255)
        out.append((v >> 16) & 255)
        out.append((v >> 24) & 255)
    return bytes_from_list(out)


def unpack_i32_list_le(data: bytes) -> list[int]:
    n: int = len(data)
    if n % 4 != 0:
        raise error("buffer length must be a multiple of 4")
    out: list[int] = []
    off: int = 0
    while off < n:
        out.append(unpack_i32_le(data, off))
        off += 4
    return out


def _append_u_le(out: list[int], val: int, nbytes: int) -> None:
    i: int = 0
    while i < nbytes:
        out.append((val >> (i * 8)) & 255)
        i += 1


def _append_u_be(out: list[int], val: int, nbytes: int) -> None:
    i: int = nbytes - 1
    while i >= 0:
        out.append((val >> (i * 8)) & 255)
        i -= 1


def _pack_fmt_ints(fmt: str, vals: list[int]) -> bytes:
    out: list[int] = []
    le: bool = True
    count: int = 0
    has_count: bool = False
    vi: int = 0
    i: int = 0
    n: int = len(fmt)
    while i < n:
        ch: str = fmt[i]
        i += 1
        if ch == " " or ch == "\t" or ch == "\n":
            continue
        if ch == "<" or ch == "=":
            le = True
            continue
        if ch == ">" or ch == "!":
            le = False
            continue
        if "0" <= ch <= "9":
            count = count * 10 + int(ch)
            has_count = True
            continue
        mult: int = count if has_count else 1
        count = 0
        has_count = False
        if ch == "x":
            p: int = 0
            while p < mult:
                out.append(0)
                p += 1
            continue
        r: int = 0
        while r < mult:
            if vi >= len(vals):
                raise error("pack expected more items for format")
            v: int = vals[vi]
            vi += 1
            if ch == "b" or ch == "B" or ch == "?" or ch == "s":
                out.append((1 if v != 0 else 0) if ch == "?" else (v & 255))
            elif ch == "h" or ch == "H":
                if le:
                    _append_u_le(out, v & 0xFFFF, 2)
                else:
                    _append_u_be(out, v & 0xFFFF, 2)
            elif ch == "i" or ch == "I" or ch == "l" or ch == "L":
                if le:
                    _append_u_le(out, v & 0xFFFFFFFF, 4)
                else:
                    _append_u_be(out, v & 0xFFFFFFFF, 4)
            elif ch == "q" or ch == "Q" or ch == "d":
                if le:
                    _append_u_le(out, v, 8)
                else:
                    _append_u_be(out, v, 8)
            else:
                raise error("Unsupported struct.pack format character: " + ch)
            r += 1
    if vi != len(vals):
        raise error("pack received too many items for format")
    return bytes_from_list(out)


def _f64_bits(val: float) -> int:
    return float_to_bits(val)


def pack(fmt: str) -> bytes:
    """Compiler-lowered struct.pack(fmt, *values) entry point."""
    return _pack_fmt_ints(fmt, [])


def unpack(fmt: str, data: bytes) -> list[int]:
    """Unpack integer/bool fields from `data` according to format string `fmt`."""
    out: list[int] = []
    le: bool = True
    count: int = 0
    has_count: bool = False
    off: int = 0
    i: int = 0
    n: int = len(fmt)
    while i < n:
        ch: str = fmt[i]
        i += 1
        if ch == " " or ch == "\t" or ch == "\n":
            continue
        if ch == "<" or ch == "=":
            le = True
            continue
        if ch == ">" or ch == "!":
            le = False
            continue
        if "0" <= ch <= "9":
            count = count * 10 + int(ch)
            has_count = True
            continue
        mult: int = count if has_count else 1
        count = 0
        has_count = False
        if ch == "x":
            _check_bounds(data, off, mult)
            off += mult
            continue
        r: int = 0
        while r < mult:
            if ch == "b":
                out.append(unpack_i8(data, off))
                off += 1
            elif ch == "B" or ch == "?":
                out.append(unpack_u8(data, off))
                off += 1
            elif ch == "h":
                out.append(unpack_i16_le(data, off) if le else unpack_i16_be(data, off))
                off += 2
            elif ch == "H":
                out.append(unpack_u16_le(data, off) if le else unpack_u16_be(data, off))
                off += 2
            elif ch == "i" or ch == "l":
                out.append(unpack_i32_le(data, off) if le else unpack_i32_be(data, off))
                off += 4
            elif ch == "I" or ch == "L":
                out.append(unpack_u32_le(data, off) if le else unpack_u32_be(data, off))
                off += 4
            elif ch == "q" or ch == "Q":
                out.append(unpack_i64_le(data, off) if le else unpack_i64_be(data, off))
                off += 8
            else:
                raise error("Unsupported struct.unpack format character: " + ch)
            r += 1
    return out


def unpack_from(fmt: str, buffer: bytes, offset: int = 0) -> list[int]:
    """Unpack values from `buffer` starting at `offset` according to `fmt`."""
    sz: int = calcsize(fmt)
    _check_bounds(buffer, offset, sz)
    return unpack(fmt, buffer[offset : offset + sz])
