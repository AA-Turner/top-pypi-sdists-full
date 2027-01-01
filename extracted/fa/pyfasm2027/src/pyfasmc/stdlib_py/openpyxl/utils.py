"""Pure-FASM compiled `openpyxl.utils` helpers."""

from __future__ import annotations


def get_column_letter(col_idx: int) -> str:
    if col_idx < 1:
        raise ValueError("Column index must be >= 1")
    n: int = col_idx
    out: str = ""
    while n > 0:
        n = n - 1
        rem: int = n % 26
        out = chr(65 + rem) + out
        n = n // 26
    return out


def column_index_from_string(col_str: str) -> int:
    s: str = col_str.strip().upper()
    if len(s) == 0:
        raise ValueError("Empty column letter")
    val: int = 0
    i: int = 0
    while i < len(s):
        code: int = ord(s[i])
        if code < 65 or code > 90:
            raise ValueError("Invalid column letter: " + col_str)
        val = val * 26 + (code - 64)
        i += 1
    return val


def coordinate_to_tuple(coord: str) -> tuple[int, int]:
    s: str = coord.strip().replace("$", "")
    i: int = 0
    n: int = len(s)
    while i < n:
        c: int = ord(s[i])
        if (65 <= c <= 90) or (97 <= c <= 122):
            i += 1
        else:
            break
    if i == 0 or i >= n:
        raise ValueError("Invalid cell coordinate: " + coord)
    col: int = column_index_from_string(s[:i])
    row: int = int(s[i:])
    if row < 1:
        raise ValueError("Invalid row in coordinate: " + coord)
    return (row, col)
