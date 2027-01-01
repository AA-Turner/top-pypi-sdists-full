"""Pure-FASM compiled `urllib.parse` stdlib module."""

from __future__ import annotations

from _pyfasmc_native import bytes_from_list

_UNRESERVED: str = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
_HEX_UPPER: str = "0123456789ABCDEF"
_HEX_LOWER: str = "0123456789abcdef"


class ParseResult:
    """Structured URL components matching `urllib.parse.ParseResult`."""

    scheme: str
    netloc: str
    path: str
    params: str
    query: str
    fragment: str

    def __init__(
        self,
        scheme: str,
        netloc: str,
        path: str,
        params: str,
        query: str,
        fragment: str,
    ) -> None:
        self.scheme = scheme
        self.netloc = netloc
        self.path = path
        self.params = params
        self.query = query
        self.fragment = fragment

    def geturl(self) -> str:
        out: str = ""
        if len(self.scheme) > 0:
            out = self.scheme + ":"
        if len(self.netloc) > 0:
            out = out + "//" + self.netloc
        out = out + self.path
        if len(self.params) > 0:
            out = out + ";" + self.params
        if len(self.query) > 0:
            out = out + "?" + self.query
        if len(self.fragment) > 0:
            out = out + "#" + self.fragment
        return out


def _is_unreserved_byte(b: int) -> bool:
    if 65 <= b <= 90 or 97 <= b <= 122 or 48 <= b <= 57:
        return True
    return b == 45 or b == 46 or b == 95 or b == 126


def quote(s: str, safe: str = "/") -> str:
    raw: bytes = s.encode("utf-8")
    parts: list[str] = []
    i: int = 0
    while i < len(raw):
        b: int = raw[i]
        ch: str = bytes_from_list([b]).decode("utf-8") if b < 128 else ""
        if _is_unreserved_byte(b) or (b < 128 and ch in safe):
            parts.append(ch)
        else:
            parts.append("%" + _HEX_UPPER[(b >> 4) & 15] + _HEX_UPPER[b & 15])
        i += 1
    return "".join(parts)


def quote_plus(s: str, safe: str = "") -> str:
    if " " not in s:
        return quote(s, safe)
    return quote(s, safe + " ").replace(" ", "+")


def unquote(s: str) -> str:
    out: list[int] = []
    raw: bytes = s.encode("utf-8")
    n: int = len(raw)
    i: int = 0
    while i < n:
        b: int = raw[i]
        if b == 37 and i + 2 < n:  # '%'
            b1: int = raw[i + 1]
            b2: int = raw[i + 2]
            c1: str = bytes_from_list([b1]).decode("utf-8").lower() if b1 < 128 else ""
            c2: str = bytes_from_list([b2]).decode("utf-8").lower() if b2 < 128 else ""
            h1: int = _HEX_LOWER.find(c1) if len(c1) == 1 else -1
            h2: int = _HEX_LOWER.find(c2) if len(c2) == 1 else -1
            if h1 >= 0 and h2 >= 0:
                out.append((h1 << 4) | h2)
                i += 3
                continue
        out.append(b)
        i += 1
    return bytes_from_list(out).decode("utf-8")


def unquote_plus(s: str) -> str:
    return unquote(s.replace("+", " "))


def urlparse(url: str) -> ParseResult:
    rest: str = url
    fragment: str = ""
    hash_idx: int = rest.find("#")
    if hash_idx >= 0:
        fragment = rest[hash_idx + 1 :]
        rest = rest[:hash_idx]
    query: str = ""
    q_idx: int = rest.find("?")
    if q_idx >= 0:
        query = rest[q_idx + 1 :]
        rest = rest[:q_idx]
    scheme: str = ""
    colon_idx: int = rest.find(":")
    if colon_idx > 0:
        cand: str = rest[:colon_idx]
        valid: bool = True
        j: int = 0
        while j < len(cand):
            ch: str = cand[j].lower()
            if ch not in "abcdefghijklmnopqrstuvwxyz0123456789+-.":
                valid = False
                break
            j += 1
        if valid:
            scheme = cand.lower()
            rest = rest[colon_idx + 1 :]
    netloc: str = ""
    if rest.startswith("//"):
        rest = rest[2:]
        slash_idx: int = rest.find("/")
        if slash_idx >= 0:
            netloc = rest[:slash_idx]
            rest = rest[slash_idx:]
        else:
            netloc = rest
            rest = ""
    params: str = ""
    semi_idx: int = rest.find(";")
    if semi_idx >= 0:
        params = rest[semi_idx + 1 :]
        rest = rest[:semi_idx]
    return ParseResult(scheme, netloc, rest, params, query, fragment)


def urlunparse(parts: ParseResult) -> str:
    return parts.geturl()


def urlsplit(url: str) -> ParseResult:
    """Split URL into `(scheme, netloc, path, query, fragment)` (`params` empty)."""
    parsed: ParseResult = urlparse(url)
    if len(parsed.params) > 0:
        return ParseResult(
            parsed.scheme,
            parsed.netloc,
            parsed.path + ";" + parsed.params,
            "",
            parsed.query,
            parsed.fragment,
        )
    return parsed


def urlunsplit(parts: ParseResult) -> str:
    return parts.geturl()


def urlencode(query: dict[str, str]) -> str:
    pairs: list[str] = []
    for k, v in query.items():
        pairs.append(quote_plus(k) + "=" + quote_plus(v))
    return "&".join(pairs)


def parse_qs(qs: str, keep_blank_values: bool = False) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if len(qs) == 0:
        return out
    for part in qs.split("&"):
        if len(part) == 0:
            continue
        eq: int = part.find("=")
        if eq >= 0:
            key: str = unquote_plus(part[:eq])
            val: str = unquote_plus(part[eq + 1 :])
        else:
            key = unquote_plus(part)
            val = ""
        if len(val) == 0 and not keep_blank_values:
            continue
        if key in out:
            out[key].append(val)
        else:
            out[key] = [val]
    return out


def urljoin(base: str, url: str) -> str:
    if len(url) == 0:
        return base
    pu: ParseResult = urlparse(url)
    if len(pu.scheme) > 0:
        return url
    pb: ParseResult = urlparse(base)
    if len(pu.netloc) > 0:
        return ParseResult(pb.scheme, pu.netloc, pu.path, pu.params, pu.query, pu.fragment).geturl()
    if pu.path.startswith("/"):
        return ParseResult(pb.scheme, pb.netloc, pu.path, pu.params, pu.query, pu.fragment).geturl()
    if len(pu.path) == 0:
        nq: str = pu.query if len(pu.query) > 0 else pb.query
        return ParseResult(pb.scheme, pb.netloc, pb.path, pb.params, nq, pu.fragment).geturl()
    last_sl: int = -1
    i: int = 0
    while i < len(pb.path):
        if pb.path[i] == "/":
            last_sl = i
        i += 1
    prefix: str = pb.path[: last_sl + 1] if last_sl >= 0 else "/"
    raw_path: str = prefix + pu.path
    segs: list[str] = []
    for seg in raw_path.split("/"):
        if seg == "..":
            if len(segs) > 0:
                segs.pop()
        elif seg != "." and len(seg) > 0:
            segs.append(seg)
    norm_path: str = "/" + "/".join(segs)
    if raw_path.endswith("/") and not norm_path.endswith("/"):
        norm_path = norm_path + "/"
    return ParseResult(pb.scheme, pb.netloc, norm_path, pu.params, pu.query, pu.fragment).geturl()
