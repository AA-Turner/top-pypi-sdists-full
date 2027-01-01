"""Pure-FASM RFC 5322 / MIME `EmailMessage` parser and serializer (zero TLS)."""

from __future__ import annotations

import base64

from _pyfasmc_native import bytes_from_list

_DEFAULT_BOUNDARY: str = "===============pyfasm2027_mime_boundary=="


def _hex_val(ch: str) -> int:
    if len(ch) != 1:
        return -1
    c: int = ord(ch)
    if 48 <= c <= 57:
        return c - 48
    if 65 <= c <= 70:
        return c - 55
    if 97 <= c <= 102:
        return c - 87
    return -1


def _decode_qp_bytes(text: str, is_header: bool) -> bytes:
    out: list[int] = []
    n: int = len(text)
    i: int = 0
    while i < n:
        ch: str = text[i]
        if is_header and ch == "_":
            out.append(32)
            i += 1
        elif ch == "=" and i + 2 < n:
            if text[i + 1] == "\r" and text[i + 2] == "\n":
                i += 3
                continue
            hi: int = _hex_val(text[i + 1])
            lo: int = _hex_val(text[i + 2])
            if hi >= 0 and lo >= 0:
                out.append((hi << 4) | lo)
                i += 3
                continue
            out.append(61)
            i += 1
        elif ch == "=" and i + 1 < n and text[i + 1] == "\n":
            i += 2
        else:
            raw_c: bytes = ch.encode("utf-8")
            j: int = 0
            while j < len(raw_c):
                out.append(raw_c[j])
                j += 1
            i += 1
    return bytes_from_list(out)


def _decode_rfc2047(value: str) -> str:
    if "=?" not in value:
        return value
    out_parts: list[str] = []
    pos: int = 0
    n: int = len(value)
    while pos < n:
        start: int = value.find("=?", pos)
        if start < 0:
            out_parts.append(value[pos:])
            break
        if start > pos:
            out_parts.append(value[pos:start])
        q1: int = value.find("?", start + 2)
        if q1 < 0:
            out_parts.append(value[start:])
            break
        q2: int = value.find("?", q1 + 1)
        if q2 < 0:
            out_parts.append(value[start:])
            break
        end: int = value.find("?=", q2 + 1)
        if end < 0:
            out_parts.append(value[start:])
            break
        enc: str = value[q1 + 1 : q2].upper()
        body: str = value[q2 + 1 : end]
        if enc == "B":
            decoded: bytes = base64.b64decode(body.encode("utf-8"))
            out_parts.append(decoded.decode("utf-8"))
        elif enc == "Q":
            out_parts.append(_decode_qp_bytes(body, True).decode("utf-8"))
        else:
            out_parts.append(value[start : end + 2])
        pos = end + 2
    return "".join(out_parts)


def _is_ascii(text: str) -> bool:
    raw: bytes = text.encode("utf-8")
    i: int = 0
    while i < len(raw):
        if raw[i] >= 128:
            return False
        i += 1
    return True


def _encode_rfc2047_if_needed(value: str) -> str:
    if _is_ascii(value):
        return value
    b64: str = base64.b64encode(value.encode("utf-8")).decode("ascii")
    return "=?utf-8?b?" + b64 + "?="


def _wrap_b64_76(b64_text: str) -> str:
    n: int = len(b64_text)
    if n <= 76:
        return b64_text
    lines: list[str] = []
    pos: int = 0
    while pos < n:
        end: int = pos + 76
        if end > n:
            end = n
        lines.append(b64_text[pos:end])
        pos = end
    return "\r\n".join(lines)


def _parse_header_param(header_val: str, param_name: str) -> str:
    target: str = param_name.lower()
    parts: list[str] = header_val.split(";")
    i: int = 1
    while i < len(parts):
        seg: str = parts[i].strip()
        eq: int = seg.find("=")
        if eq > 0:
            k: str = seg[:eq].strip().lower()
            if k == target:
                v: str = seg[eq + 1 :].strip()
                if len(v) >= 2 and v[0] == '"' and v[len(v) - 1] == '"':
                    v = v[1 : len(v) - 1]
                return v
        i += 1
    return ""


def _parse_headers_and_body(raw: str) -> tuple[list[tuple[str, str]], str]:
    norm: str = raw.replace("\r\n", "\n")
    sep_idx: int = norm.find("\n\n")
    if sep_idx < 0:
        hdr_block: str = norm
        body_block: str = ""
    else:
        hdr_block = norm[:sep_idx]
        body_block = norm[sep_idx + 2 :]
    headers: list[tuple[str, str]] = []
    lines: list[str] = hdr_block.split("\n")
    i: int = 0
    while i < len(lines):
        ln: str = lines[i]
        if len(ln) == 0:
            i += 1
            continue
        if (ln[0] == " " or ln[0] == "\t") and len(headers) > 0:
            prev_k, prev_v = headers[len(headers) - 1]
            headers[len(headers) - 1] = (prev_k, prev_v + " " + ln.strip())
            i += 1
            continue
        colon: int = ln.find(":")
        if colon > 0:
            hk: str = ln[:colon].strip()
            hv: str = ln[colon + 1 :].strip()
            headers.append((hk, hv))
        i += 1
    return headers, body_block


class EmailMessage:
    """Minimal RFC 5322 / MIME email message with multipart & base64 attachments."""

    _headers: list[tuple[str, str]]
    _body_text: str
    _body_bytes: bytes
    _is_bytes: bool
    _parts: list[EmailMessage]
    _is_multi: bool
    _boundary: str

    def __init__(self) -> None:
        self._headers = []
        self._body_text = ""
        self._body_bytes = b""
        self._is_bytes = False
        self._parts = []
        self._is_multi = False
        self._boundary = ""

    def __setitem__(self, name: str, value: str) -> None:
        self._headers.append((name, value))

    def __getitem__(self, name: str) -> str:
        return self.get(name, "")

    def __contains__(self, name: str) -> bool:
        target: str = name.lower()
        return any(k.lower() == target for k, _v in self._headers)

    def __delitem__(self, name: str) -> None:
        target: str = name.lower()
        self._headers = [(k, v) for k, v in self._headers if k.lower() != target]

    def get(self, name: str, failobj: str = "") -> str:
        target: str = name.lower()
        for k, v in self._headers:
            if k.lower() == target:
                return _decode_rfc2047(v)
        return failobj

    def _get_raw(self, name: str, failobj: str = "") -> str:
        target: str = name.lower()
        for k, v in self._headers:
            if k.lower() == target:
                return v
        return failobj

    def get_all(self, name: str) -> list[str]:
        target: str = name.lower()
        out: list[str] = []
        for k, v in self._headers:
            if k.lower() == target:
                out.append(_decode_rfc2047(v))
        return out

    def items(self) -> list[tuple[str, str]]:
        return list(self._headers)

    def is_multipart(self) -> bool:
        return self._is_multi

    def get_content_type(self) -> str:
        ct: str = self._get_raw("Content-Type", "text/plain")
        semi: int = ct.find(";")
        if semi >= 0:
            ct = ct[:semi]
        return ct.strip().lower()

    def get_filename(self) -> str:
        cd: str = self._get_raw("Content-Disposition", "")
        fn: str = _parse_header_param(cd, "filename")
        if len(fn) > 0:
            return _decode_rfc2047(fn)
        ct: str = self._get_raw("Content-Type", "")
        return _decode_rfc2047(_parse_header_param(ct, "name"))

    def set_content(
        self,
        text: str,
        subtype: str = "plain",
        charset: str = "utf-8",
    ) -> None:
        del self["Content-Type"]
        del self["Content-Transfer-Encoding"]
        self["Content-Type"] = f'text/{subtype}; charset="{charset}"'
        self["Content-Transfer-Encoding"] = "base64" if not _is_ascii(text) else "7bit"
        self._body_text = text
        self._body_bytes = text.encode("utf-8")
        self._is_bytes = False
        self._is_multi = False
        self._parts = []

    def add_attachment(
        self,
        data: bytes,
        maintype: str = "application",
        subtype: str = "octet-stream",
        filename: str = "",
    ) -> None:
        if not self._is_multi:
            prev_part: EmailMessage = EmailMessage()
            prev_ct: str = self._get_raw("Content-Type", 'text/plain; charset="utf-8"')
            prev_cte: str = self._get_raw("Content-Transfer-Encoding", "")
            prev_part["Content-Type"] = prev_ct
            if len(prev_cte) > 0:
                prev_part["Content-Transfer-Encoding"] = prev_cte
            prev_part._body_text = self._body_text
            prev_part._body_bytes = self._body_bytes
            prev_part._is_bytes = self._is_bytes
            self._parts = [prev_part]
            self._body_text = ""
            self._body_bytes = b""
            self._is_bytes = False
            self._is_multi = True
            self._boundary = _DEFAULT_BOUNDARY
            del self["Content-Type"]
            del self["Content-Transfer-Encoding"]
            self["Content-Type"] = f'multipart/mixed; boundary="{self._boundary}"'
        att: EmailMessage = EmailMessage()
        att["Content-Type"] = f"{maintype}/{subtype}"
        att["Content-Transfer-Encoding"] = "base64"
        if len(filename) > 0:
            att["Content-Disposition"] = f'attachment; filename="{filename}"'
        else:
            att["Content-Disposition"] = "attachment"
        att._body_bytes = data
        att._is_bytes = True
        self._parts.append(att)

    def get_payload(self) -> list[EmailMessage]:
        return list(self._parts)

    def get_payload_bytes(self) -> bytes:
        if self._is_bytes:
            return self._body_bytes
        cte: str = self._get_raw("Content-Transfer-Encoding", "").lower()
        if cte == "base64":
            return base64.b64decode(self._body_text.encode("utf-8"))
        if cte == "quoted-printable":
            return _decode_qp_bytes(self._body_text, False)
        return self._body_text.encode("utf-8")

    def get_content(self) -> str:
        cte: str = self._get_raw("Content-Transfer-Encoding", "").lower()
        if cte == "base64" or cte == "quoted-printable":
            return self.get_payload_bytes().decode("utf-8")
        return self._body_text

    def walk(self) -> list[EmailMessage]:
        out: list[EmailMessage] = [self]
        for child in self._parts:
            sub: list[EmailMessage] = child.walk()
            for item in sub:
                out.append(item)
        return out

    def _serialize_part(self, include_mime_ver: bool) -> str:
        lines: list[str] = []
        has_mime: bool = "mime-version" in [k.lower() for k, _v in self._headers]
        for k, v in self._headers:
            lines.append(k + ": " + _encode_rfc2047_if_needed(v))
        if include_mime_ver and not has_mime:
            lines.append("MIME-Version: 1.0")
        lines.append("")
        if self._is_multi:
            bnd: str = self._boundary if len(self._boundary) > 0 else _DEFAULT_BOUNDARY
            for part in self._parts:
                lines.append("--" + bnd)
                lines.append(part._serialize_part(False))
            lines.append("--" + bnd + "--")
            lines.append("")
        elif self._is_bytes:
            b64_raw: str = base64.b64encode(self._body_bytes).decode("ascii")
            lines.append(_wrap_b64_76(b64_raw))
        else:
            cte: str = self._get_raw("Content-Transfer-Encoding", "").lower()
            if cte == "base64":
                b64_t: str = base64.b64encode(self._body_text.encode("utf-8")).decode("ascii")
                lines.append(_wrap_b64_76(b64_t))
            else:
                lines.append(self._body_text)
        return "\r\n".join(lines)

    def as_string(self) -> str:
        return self._serialize_part(True)

    def as_bytes(self) -> bytes:
        return self.as_string().encode("utf-8")


def message_from_string(raw: str) -> EmailMessage:
    """Parse an RFC 5322 / MIME string into an `EmailMessage` tree."""
    headers, body = _parse_headers_and_body(raw)
    msg: EmailMessage = EmailMessage()
    msg._headers = headers
    ct_raw: str = msg._get_raw("Content-Type", "")
    ct_low: str = msg.get_content_type()
    if ct_low.startswith("multipart/"):
        bnd: str = _parse_header_param(ct_raw, "boundary")
        if len(bnd) > 0:
            msg._is_multi = True
            msg._boundary = bnd
            marker: str = "--" + bnd
            chunks: list[str] = body.split(marker)
            i: int = 1
            while i < len(chunks):
                seg: str = chunks[i]
                if seg.startswith("--"):
                    break
                if seg.startswith("\n"):
                    seg = seg[1:]
                if seg.endswith("\n"):
                    seg = seg[: len(seg) - 1]
                child: EmailMessage = message_from_string(seg)
                msg._parts.append(child)
                i += 1
            return msg
    msg._body_text = body
    cte: str = msg._get_raw("Content-Transfer-Encoding", "").lower()
    if cte == "base64":
        try:
            msg._body_bytes = base64.b64decode(body.encode("utf-8"))
            msg._is_bytes = True
        except Exception:
            msg._body_bytes = b""
            msg._is_bytes = False
    return msg


def message_from_bytes(raw: bytes) -> EmailMessage:
    """Parse raw RFC 5322 / MIME bytes into an `EmailMessage` tree."""
    return message_from_string(raw.decode("utf-8"))
