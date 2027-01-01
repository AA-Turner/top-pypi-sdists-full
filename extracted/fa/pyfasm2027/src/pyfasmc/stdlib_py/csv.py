"""Pure-FASM compiled RFC 4180 `csv` module."""

from __future__ import annotations

from typing import TextIO


def parse_line(line: str, delimiter: str = ",") -> list[str]:
    fields: list[str] = []
    n: int = len(line)
    i: int = 0
    while i <= n:
        if i == n:
            fields.append("")
            break
        if line[i] == '"':
            i += 1
            buf: list[str] = []
            while i < n:
                ch: str = line[i]
                if ch == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(ch)
                i += 1
            fields.append("".join(buf))
            if i < n and line[i] == delimiter:
                i += 1
                continue
            break
        start: int = i
        while i < n and line[i] != delimiter:
            i += 1
        fields.append(line[start:i])
        if i < n and line[i] == delimiter:
            i += 1
            continue
        break
    return fields


def parse(text: str, delimiter: str = ",") -> list[list[str]]:
    rows: list[list[str]] = []
    n: int = len(text)
    i: int = 0
    while i < n:
        start: int = i
        while i < n and text[i] != "\n":
            i += 1
        end: int = i
        if end > start and text[end - 1] == "\r":
            end -= 1
        if end > start:
            rows.append(parse_line(text[start:end], delimiter))
        i += 1
    return rows


def format_row(row: list[str], delimiter: str = ",") -> str:
    out: list[str] = []
    for cell in row:
        needs_q: bool = (delimiter in cell) or ('"' in cell) or ("\n" in cell) or ("\r" in cell)
        if needs_q:
            out.append('"' + cell.replace('"', '""') + '"')
        else:
            out.append(cell)
    return delimiter.join(out)


def dumps(rows: list[list[str]], delimiter: str = ",") -> str:
    lines: list[str] = [format_row(row, delimiter) for row in rows]
    return "\n".join(lines) + ("\n" if len(lines) > 0 else "")


class Writer:
    """Minimal RFC 4180 CSV writer over a TextIO handle."""

    _file: TextIO
    delimiter: str

    def __init__(self, f: TextIO, delimiter: str = ",") -> None:
        self._file = f
        self.delimiter = delimiter

    def writerow(self, row: list[str]) -> None:
        self._file.write(format_row(row, self.delimiter) + "\n")

    def writerows(self, rows: list[list[str]]) -> None:
        for row in rows:
            self.writerow(row)


def reader(f: TextIO, delimiter: str = ",") -> list[list[str]]:
    """Read CSV file into a list of parsed string rows."""
    return parse(f.read(), delimiter)


def writer(f: TextIO, delimiter: str = ",") -> Writer:
    return Writer(f, delimiter)


def DictReader(f: TextIO, delimiter: str = ",") -> list[dict[str, str]]:
    """Read CSV lines into a list of header-keyed dictionaries."""
    lines: list[str] = f.readlines()
    if len(lines) == 0:
        return []
    first: str = lines[0].strip()
    if len(first) == 0:
        return []
    headers: list[str] = parse_line(first, delimiter)
    rows: list[dict[str, str]] = []
    i: int = 1
    while i < len(lines):
        raw: str = lines[i]
        n: int = len(raw)
        while n > 0 and (raw[n - 1] == "\n" or raw[n - 1] == "\r"):
            n -= 1
        trimmed: str = raw[:n]
        if len(trimmed) > 0:
            vals: list[str] = parse_line(trimmed, delimiter)
            rec: dict[str, str] = {}
            c: int = 0
            while c < len(headers):
                rec[headers[c]] = vals[c] if c < len(vals) else ""
                c += 1
            rows.append(rec)
        i += 1
    return rows
