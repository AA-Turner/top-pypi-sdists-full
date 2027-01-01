"""Pure-FASM compiled `array` module (typed integer buffers for PCM audio and binary data)."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list, float_to_bits


def _f64_to_f32_bits(val: float) -> int:
    bits: int = float_to_bits(val)
    sign: int = (bits >> 63) & 1
    exp: int = (bits >> 52) & 0x7FF
    mant: int = bits & 0xFFFFFFFFFFFFF
    if exp == 0x7FF:
        if mant != 0:
            return (sign << 31) | 0x7FC00000
        return (sign << 31) | 0x7F800000
    exp32: int = exp - 1023 + 127
    if exp32 >= 0xFF:
        return (sign << 31) | 0x7F800000
    if exp32 <= 0:
        if exp32 < -23:
            return sign << 31
        sig: int = mant | 0x10000000000000
        shift: int = 30 - exp32
        sub: int = sig >> shift
        mask: int = (1 << shift) - 1
        rem: int = sig & mask
        half: int = 1 << (shift - 1)
        if rem > half or (rem == half and (sub & 1) != 0):
            sub += 1
        return (sign << 31) | sub
    mant32: int = mant >> 29
    rem_n: int = mant & 0x1FFFFFFF
    if rem_n > 0x10000000 or (rem_n == 0x10000000 and (mant32 & 1) != 0):
        mant32 += 1
        if mant32 >= 0x800000:
            mant32 = 0
            exp32 += 1
            if exp32 >= 0xFF:
                return (sign << 31) | 0x7F800000
    return (sign << 31) | (exp32 << 23) | mant32


class Array:
    """Compact typed array supporting 'b', 'B', 'h', 'H', 'i', and 'f' (IEEE-754 LE)."""

    typecode: str
    data: list[int]
    fdata: list[float]

    def __init__(self, typecode: str) -> None:
        if (
            typecode != "h"
            and typecode != "H"
            and typecode != "b"
            and typecode != "B"
            and typecode != "i"
            and typecode != "f"
        ):
            raise ValueError("Unsupported array typecode")
        self.typecode = typecode
        self.data = []
        self.fdata = []

    def append(self, value: int) -> None:
        self.data.append(value)

    def append_float(self, value: float) -> None:
        self.fdata.append(value)

    def extend(self, values: list[int]) -> None:
        for v in values:
            self.data.append(v)

    def extend_array(self, other: Array) -> None:
        if self.typecode == "f":
            for fv in other.fdata:
                self.fdata.append(fv)
            return
        for v in other.data:
            self.data.append(v)

    def extend_floats(self, values: list[float]) -> None:
        for v in values:
            self.fdata.append(v)

    def __len__(self) -> int:
        if self.typecode == "f":
            return len(self.fdata)
        return len(self.data)

    def __getitem__(self, idx: int) -> int:
        return self.data[idx]

    def __setitem__(self, idx: int, value: int) -> None:
        self.data[idx] = value

    def tobytes(self) -> bytes:
        out: list[int] = []
        if self.typecode == "B" or self.typecode == "b":
            for v in self.data:
                out.append(v & 255)
            return bytes_from_list(out)
        if self.typecode == "h" or self.typecode == "H":
            for v in self.data:
                out.append(v & 255)
                out.append((v >> 8) & 255)
            return bytes_from_list(out)
        if self.typecode == "f":
            for fv in self.fdata:
                b: int = _f64_to_f32_bits(fv)
                out.append(b & 255)
                out.append((b >> 8) & 255)
                out.append((b >> 16) & 255)
                out.append((b >> 24) & 255)
            return bytes_from_list(out)
        for v in self.data:
            out.append(v & 255)
            out.append((v >> 8) & 255)
            out.append((v >> 16) & 255)
            out.append((v >> 24) & 255)
        return bytes_from_list(out)


def array(typecode: str) -> Array:
    return Array(typecode)


def array_from_list(typecode: str, values: list[int]) -> Array:
    a: Array = Array(typecode)
    a.extend(values)
    return a


def array_from_floats(typecode: str, values: list[float]) -> Array:
    a: Array = Array(typecode)
    a.extend_floats(values)
    return a
