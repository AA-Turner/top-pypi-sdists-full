import codecs
import locale
import re
from typing import NamedTuple

_ESCAPED_BYTE = re.compile("[\udc80-\udcff]")
_BOM_CODECS = {
    b"\xef\xbb\xbf": ("utf-8-sig", "utf-8"),
    b"\xff\xfe\x00\x00": ("utf-32", "utf-32-le"),
    b"\x00\x00\xfe\xff": ("utf-32", "utf-32-be"),
    b"\xff\xfe": ("utf-16", "utf-16-le"),
    b"\xfe\xff": ("utf-16", "utf-16-be"),
}


class TextEncoding(NamedTuple):
    codec: str
    errors: str = "strict"
    bom: bytes = b""

    @property
    def is_unicode(self) -> bool:
        return codecs.lookup(self.codec).name.startswith("utf-")

    def encode(self, text: str) -> bytes:
        if not self.bom:
            return text.encode(self.codec, self.errors)
        return self.bom + text.encode(_BOM_CODECS[self.bom][1], self.errors)


UTF8 = TextEncoding("utf-8")
_UTF8_KEEPING_INVALID_BYTES = TextEncoding("utf-8", "surrogateescape")


def candidate_encodings(raw: bytes, *, lookahead: bytes = b"") -> list[TextEncoding]:
    for bom, (codec, _) in _BOM_CODECS.items():
        if raw.startswith(bom):
            errors = "surrogateescape" if codec == "utf-8-sig" else "strict"
            return [TextEncoding(codec, errors, bom)]
    if _mostly_utf8(raw, lookahead=lookahead):
        return [_UTF8_KEEPING_INVALID_BYTES]
    candidates: list[TextEncoding] = []
    seen = {"utf-8"}
    for codec in (locale.getpreferredencoding(False), "cp1252", "latin-1"):
        name = codecs.lookup(codec).name
        if name not in seen:
            seen.add(name)
            candidates.append(TextEncoding(codec))
    return candidates


def _mostly_utf8(raw: bytes, *, lookahead: bytes = b"") -> bool:
    if raw.isascii():
        return True
    decoder = codecs.getincrementaldecoder("utf-8")("surrogateescape")
    text = decoder.decode(raw, final=not lookahead)
    pending = decoder.getstate()[0]
    if pending:
        text += _resolve_trailing_utf8_bytes(pending, lookahead)
    escaped = count_escaped(text)
    non_ascii = len(text) - len(text.encode("ascii", errors="ignore"))
    return non_ascii - escaped >= escaped


_UTF8_THREE_BYTE_LEAD = 0xE0
_UTF8_FOUR_BYTE_LEAD = 0xF0


def _resolve_trailing_utf8_bytes(pending: bytes, lookahead: bytes) -> str:
    lead = pending[0]
    expected = 2 if lead < _UTF8_THREE_BYTE_LEAD else 3 if lead < _UTF8_FOUR_BYTE_LEAD else 4
    needed = expected - len(pending)
    if len(lookahead) >= needed:
        try:
            return (pending + lookahead[:needed]).decode("utf-8")
        except UnicodeDecodeError:
            pass
    return pending.decode("utf-8", "surrogateescape")


def count_escaped(text: str) -> int:
    return len(_ESCAPED_BYTE.findall(text))


def shown(text: str) -> str:
    return _ESCAPED_BYTE.sub("\ufffd", text)


def shown_with_count(text: str) -> tuple[str, int]:
    return _ESCAPED_BYTE.subn("\ufffd", text)


def with_escaped_bytes(passage: str, replacement: str) -> str:
    escaped = _ESCAPED_BYTE.findall(passage)
    if not escaped or replacement.count("\ufffd") != len(escaped):
        return replacement
    kept = iter(escaped)
    return re.sub("\ufffd", lambda _match: next(kept), replacement)


def unencodable(error: UnicodeEncodeError) -> str:
    return error.object[error.start : error.end]
