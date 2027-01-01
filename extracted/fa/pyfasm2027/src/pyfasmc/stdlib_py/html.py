"""Pure-FASM compiled `html` stdlib module (`escape` and `unescape`)."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list


def _chr_codepoint(cp: int) -> str:
    if cp <= 0 or cp > 1114111 or (55296 <= cp <= 57343):
        return "\ufffd"
    if cp < 128:
        return bytes_from_list([cp]).decode("utf-8")
    if cp < 2048:
        return bytes_from_list([192 | (cp >> 6), 128 | (cp & 63)]).decode("utf-8")
    if cp < 65536:
        return bytes_from_list(
            [224 | (cp >> 12), 128 | ((cp >> 6) & 63), 128 | (cp & 63)]
        ).decode("utf-8")
    return bytes_from_list(
        [
            240 | (cp >> 18),
            128 | ((cp >> 12) & 63),
            128 | ((cp >> 6) & 63),
            128 | (cp & 63),
        ]
    ).decode("utf-8")


def _parse_base(s: str, base: int) -> int:
    if len(s) == 0:
        return -1
    digits: str = "0123456789abcdef" if base == 16 else "0123456789"
    low: str = s.lower()
    val: int = 0
    i: int = 0
    while i < len(low):
        d: int = digits.find(low[i])
        if d < 0:
            return -1
        val = val * base + d
        if val > 1114111:
            return -1
        i += 1
    return val


def _named_entity(name: str) -> str:
    if name == "amp":
        return "&"
    if name == "lt":
        return "<"
    if name == "gt":
        return ">"
    if name == "quot":
        return '"'
    if name == "apos" or name == "#39":
        return "'"
    if name == "nbsp":
        return _chr_codepoint(160)
    if name == "copy":
        return _chr_codepoint(169)
    if name == "reg":
        return _chr_codepoint(174)
    if name == "mdash":
        return _chr_codepoint(8212)
    if name == "ndash":
        return _chr_codepoint(8211)
    if name == "hellip":
        return _chr_codepoint(8230)
    if name == "laquo":
        return _chr_codepoint(171)
    if name == "raquo":
        return _chr_codepoint(187)
    if name == "euro":
        return _chr_codepoint(8364)
    return ""


def escape(s: str, quote: bool = True) -> str:
    out: str = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if quote:
        out = out.replace('"', "&quot;").replace("'", "&#x27;")
    return out


def unescape(s: str) -> str:
    parts: list[str] = []
    n: int = len(s)
    i: int = 0
    while i < n:
        ch: str = s[i]
        if ch == "&":
            rel_semi: int = s[i + 1 :].find(";")
            semi: int = (i + 1 + rel_semi) if rel_semi >= 0 else -1
            if semi > i + 1 and semi - i <= 16:
                ent: str = s[i + 1 : semi]
                repl: str = ""
                if len(ent) >= 2 and ent[0] == "#":
                    if ent[1] == "x" or ent[1] == "X":
                        cp_h: int = _parse_base(ent[2:], 16)
                        if cp_h >= 0:
                            repl = _chr_codepoint(cp_h)
                    else:
                        cp_d: int = _parse_base(ent[1:], 10)
                        if cp_d >= 0:
                            repl = _chr_codepoint(cp_d)
                else:
                    repl = _named_entity(ent)
                if len(repl) > 0:
                    parts.append(repl)
                    i = semi + 1
                    continue
        parts.append(ch)
        i += 1
    return "".join(parts)
