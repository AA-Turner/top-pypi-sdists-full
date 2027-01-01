"""Strict checks of the non-weight files a model ships: JSON, text and SentencePiece.

These files are promoted as they are, so different readers must see the same thing in
them. A file that one parser reads one way and another reads differently (a JSON key
given twice, a string with half a UTF-16 pair, a protobuf with bytes after the end) can
show the gate one tokenizer and the serving stack another. Nothing here runs code; it
reads bytes.

- ``.json``: UTF-8 without a byte order mark, valid JSON, no key twice in an object, no
  ``NaN`` or ``Infinity``, no unpaired surrogates, nested at most :data:`MAX_DEPTH`.
- ``.txt``, ``.jinja``, ``.tiktoken``: UTF-8 with no NUL. Other control characters and a
  byte order mark are warnings.
- ``tokenizer.model`` and the other SentencePiece names: a well-formed SentencePiece
  ``ModelProto``: valid protobuf wire format to the last byte, only the fields that
  message has, every piece a UTF-8 string of a known type, no piece twice,
  and exactly one unknown piece. The nested settings messages are checked for wire format.

Anything else handed in fails: there is no check for it. Errors fail the file; warnings
are for a person to look at.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

MAX_FILE = 256 * 1024 * 1024
MAX_DEPTH = 128
MAX_ERRORS = 10
JSON_SUFFIXES = frozenset({".json"})
TEXT_SUFFIXES = frozenset({".txt", ".jinja", ".tiktoken"})
SENTENCEPIECE_NAMES = frozenset({"tokenizer.model", "spiece.model", "sentencepiece.bpe.model"})
ALLOWED_CONTROLS = frozenset("\t\n\r")
# SentencePiece's ModelProto and SentencePiece messages.
MODEL_FIELDS = {
    1: "pieces",
    2: "trainer_spec",
    3: "normalizer_spec",
    4: "self_test_data",
    5: "denormalizer_spec",
}
PIECE_TYPES = {1: "normal", 2: "unknown", 3: "control", 4: "user-defined", 5: "unused", 6: "byte"}
VARINT, FIXED64, BYTES, FIXED32 = 0, 1, 2, 5


class DataFileError(Exception):
    """The file is not what its name says, or not strictly so."""


@dataclass
class DataReport:
    path: str
    ok: bool = False
    format: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def format_of(path: str) -> str | None:
    pure = PurePosixPath(path)
    if pure.name.lower() in SENTENCEPIECE_NAMES:
        return "sentencepiece"
    suffix = pure.suffix.lower()
    if suffix in JSON_SUFFIXES:
        return "json"
    if suffix in TEXT_SUFFIXES:
        return "text"
    return None


# JSON


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DataFileError(f"key {key[:80]!r} appears twice in one object")
        result[key] = value
    return result


def _no_constants(name: str) -> None:
    raise DataFileError(f"{name} is not valid JSON")


def _unpaired(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return True
    return False


def check_json(data: bytes) -> list[str]:
    """Errors in a JSON file; raises DataFileError on the first that stops parsing."""
    if data.startswith(b"\xef\xbb\xbf"):
        raise DataFileError("starts with a byte order mark")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DataFileError(f"not UTF-8 at byte {exc.start}") from None
    try:
        value = json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_no_constants)
    except json.JSONDecodeError as exc:
        raise DataFileError(f"not JSON: {exc.msg} at line {exc.lineno}") from None
    except RecursionError:
        raise DataFileError("nested too deeply") from None
    stack: list[tuple[Any, int]] = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if depth > MAX_DEPTH:
            raise DataFileError(f"nested more than {MAX_DEPTH} levels")
        if isinstance(item, str):
            if _unpaired(item):
                raise DataFileError(f"string {item[:40]!r} has an unpaired surrogate")
        elif isinstance(item, dict):
            for key, child in item.items():
                if _unpaired(key):
                    raise DataFileError(f"key {key[:40]!r} has an unpaired surrogate")
                stack.append((child, depth + 1))
        elif isinstance(item, list):
            stack.extend((child, depth + 1) for child in item)
    return []


# Text


def check_text(data: bytes) -> list[str]:
    """Warnings in a text file; raises DataFileError if it is not UTF-8 or holds a NUL."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DataFileError(f"not UTF-8 at byte {exc.start}") from None
    if "\x00" in text:
        raise DataFileError(f"NUL character at offset {text.index(chr(0))}")
    warnings = []
    if text.startswith("﻿"):
        warnings.append("starts with a byte order mark")
    controls = sorted(
        {ch for ch in text if (ord(ch) < 32 or ord(ch) == 127) and ch not in ALLOWED_CONTROLS}
    )
    if controls:
        shown = ", ".join(f"U+{ord(ch):04X}" for ch in controls[:5])
        warnings.append(f"control characters {shown}")
    return warnings


# SentencePiece (protobuf wire format)


def _varint(data: bytes, pos: int) -> tuple[int, int]:
    value = 0
    for shift in range(0, 70, 7):
        if pos >= len(data):
            raise DataFileError("truncated varint")
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            if value >= 1 << 64:
                raise DataFileError("varint longer than 64 bits")
            return value, pos
    raise DataFileError("varint longer than 10 bytes")


def fields(data: bytes) -> Iterator[tuple[int, int, int | bytes]]:
    """(field number, wire type, value) for every field of a protobuf message."""
    pos = 0
    while pos < len(data):
        tag, pos = _varint(data, pos)
        number, wire = tag >> 3, tag & 7
        if number == 0 or number > 536_870_911:
            raise DataFileError(f"field number {number} is not valid")
        value: int | bytes
        if wire == VARINT:
            value, pos = _varint(data, pos)
        elif wire == BYTES:
            length, pos = _varint(data, pos)
            if length > len(data) - pos:
                raise DataFileError(f"field {number} runs past the end of its message")
            value, pos = data[pos : pos + length], pos + length
        elif wire in (FIXED32, FIXED64):
            size = 4 if wire == FIXED32 else 8
            if size > len(data) - pos:
                raise DataFileError(f"field {number} runs past the end of its message")
            value, pos = data[pos : pos + size], pos + size
        else:
            raise DataFileError(f"field {number} has wire type {wire}, which is not allowed")
        yield number, wire, value


def _expect(number: int, wire: int, wanted: int, where: str) -> None:
    if wire != wanted:
        raise DataFileError(f"{where} field {number} has the wrong wire type {wire}")


def _bytes(value: int | bytes) -> bytes:
    if not isinstance(value, bytes):
        raise DataFileError("expected a length-delimited field")
    return value


def check_sentencepiece(data: bytes) -> list[str]:
    """Warnings in a SentencePiece model; raises DataFileError if it is malformed."""
    pieces: dict[str, int] = {}
    unknown = 0
    seen: set[int] = set()
    for number, wire, value in fields(data):
        if number not in MODEL_FIELDS:
            raise DataFileError(f"ModelProto has no field {number}")
        _expect(number, wire, BYTES, "ModelProto")
        value = _bytes(value)
        if number != 1:
            if number in seen:
                raise DataFileError(f"{MODEL_FIELDS[number]} appears twice")
            seen.add(number)
            for _ in fields(value):  # well-formed, to the last byte
                pass
            continue
        index = len(pieces)
        piece: str | None = None
        kind = 1
        for sub, sub_wire, sub_value in fields(value):
            where = f"piece {index}"
            if sub == 1:
                _expect(sub, sub_wire, BYTES, where)
                if piece is not None:
                    raise DataFileError(f"{where} has two strings")
                try:
                    piece = _bytes(sub_value).decode("utf-8")
                except UnicodeDecodeError:
                    raise DataFileError(f"{where} is not UTF-8") from None
            elif sub == 2:
                _expect(sub, sub_wire, FIXED32, where)
            elif sub == 3:
                _expect(sub, sub_wire, VARINT, where)
                kind = sub_value if isinstance(sub_value, int) else 0
                if kind not in PIECE_TYPES:
                    raise DataFileError(f"{where} has unknown type {sub_value!r}")
            else:
                raise DataFileError(f"{where} has unknown field {sub}")
        if not piece:
            raise DataFileError(f"piece {index} is empty")
        if piece in pieces:
            raise DataFileError(
                f"piece {piece[:40]!r} appears twice (ids {pieces[piece]}, {index})"
            )
        pieces[piece] = index
        unknown += kind == 2
    if not pieces:
        raise DataFileError("has no pieces")
    if unknown != 1:
        raise DataFileError(f"has {unknown} unknown pieces; SentencePiece needs exactly one")
    return []


CHECKERS = {"json": check_json, "text": check_text, "sentencepiece": check_sentencepiece}


def validate_file(path: Path, rel: str) -> DataReport:
    report = DataReport(rel)
    found = format_of(rel)
    if found is None:
        report.errors.append("no check for this kind of file")
        return report
    report.format = found
    try:
        if path.is_symlink() or not path.is_file():
            raise DataFileError("not a regular file")
        if path.stat().st_size > MAX_FILE:
            raise DataFileError(f"larger than {MAX_FILE // (1024 * 1024)} MiB")
        report.warnings = CHECKERS[found](path.read_bytes())
    except DataFileError as exc:
        report.errors.append(str(exc))
    except OSError as exc:
        report.errors.append(f"cannot read: {exc.strerror}")
    report.errors = report.errors[:MAX_ERRORS]
    report.ok = not report.errors
    return report


def validate(root: Path, paths: Iterable[str]) -> dict[str, Any]:
    """Check every file among ``paths``, relative to ``root``."""
    reports = [validate_file(root / rel, rel) for rel in paths]
    return {
        "files": [
            {
                "path": r.path,
                "ok": r.ok,
                "format": r.format,
                "errors": r.errors,
                "warnings": r.warnings,
            }
            for r in reports
        ],
        "ok": all(r.ok for r in reports),
    }
