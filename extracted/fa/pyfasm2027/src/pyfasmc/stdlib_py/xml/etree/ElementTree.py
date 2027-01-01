"""Pure-FASM compiled `xml.etree.ElementTree` (UTF-8 DOM parser with namespaces & entities)."""

from __future__ import annotations


def _is_ws(ch: str) -> bool:
    return ch == " " or ch == "\t" or ch == "\r" or ch == "\n"


def _is_name_stop(ch: str) -> bool:
    return _is_ws(ch) or ch == ">" or ch == "/" or ch == "="


def _hex_val(ch: str) -> int:
    c: int = ord(ch)
    if 48 <= c <= 57:
        return c - 48
    if 65 <= c <= 70:
        return c - 55
    if 97 <= c <= 102:
        return c - 87
    return -1


def _decode_entities(text: str) -> str:
    if "&" not in text:
        return text
    parts: list[str] = []
    n: int = len(text)
    i: int = 0
    while i < n:
        ch: str = text[i]
        if ch != "&":
            parts.append(ch)
            i += 1
            continue
        semi: int = text.find(";", i + 1)
        if semi < 0 or semi - i > 12:
            parts.append(ch)
            i += 1
            continue
        ent: str = text[i + 1 : semi]
        if ent == "amp":
            parts.append("&")
        elif ent == "lt":
            parts.append("<")
        elif ent == "gt":
            parts.append(">")
        elif ent == "quot":
            parts.append('"')
        elif ent == "apos":
            parts.append("'")
        elif ent.startswith("#x") or ent.startswith("#X"):
            code: int = 0
            ok: bool = len(ent) > 2
            hi: int = 2
            while hi < len(ent):
                dv: int = _hex_val(ent[hi])
                if dv < 0:
                    ok = False
                    break
                code = code * 16 + dv
                hi += 1
            if ok and 0 <= code <= 0x10FFFF:
                parts.append(chr(code))
            else:
                parts.append(text[i : semi + 1])
        elif ent.startswith("#") and len(ent) > 1:
            code_d: int = 0
            ok_d: bool = True
            di: int = 1
            while di < len(ent):
                dc: int = ord(ent[di])
                if 48 <= dc <= 57:
                    code_d = code_d * 10 + (dc - 48)
                else:
                    ok_d = False
                    break
                di += 1
            if ok_d and 0 <= code_d <= 0x10FFFF:
                parts.append(chr(code_d))
            else:
                parts.append(text[i : semi + 1])
        else:
            parts.append(text[i : semi + 1])
        i = semi + 1
    return "".join(parts)


def _expand_qname(raw: str, ns_map: dict[str, str], is_attr: bool) -> str:
    colon: int = raw.find(":")
    if colon >= 0:
        pfx: str = raw[:colon]
        local: str = raw[colon + 1 :]
        if pfx in ns_map and ns_map[pfx] != "":
            return "{" + ns_map[pfx] + "}" + local
        return raw
    if not is_attr and "" in ns_map and ns_map[""] != "":
        return "{" + ns_map[""] + "}" + raw
    return raw


class Element:
    tag: str
    attrib: dict[str, str]
    text: str
    tail: str
    children: list[Element]

    def __init__(self, tag: str) -> None:
        self.tag = tag
        self.attrib = {}
        self.text = ""
        self.tail = ""
        self.children = []

    def get(self, key: str, default: str = "") -> str:
        if key in self.attrib:
            return self.attrib[key]
        return default

    def set(self, key: str, value: str) -> None:
        self.attrib[key] = value

    def append(self, child: Element) -> None:
        self.children.append(child)

    def __len__(self) -> int:
        return len(self.children)

    def __getitem__(self, idx: int) -> Element:
        return self.children[idx]

    def find(self, tag: str) -> Element | None:
        if tag.startswith(".//"):
            target_f: str = tag[3:]
            for ch_d in self.children:
                for el in ch_d.iter(target_f):
                    return el
            return None
        for ch in self.children:
            if ch.tag == tag:
                return ch
        return None

    def findall(self, tag: str) -> list[Element]:
        out: list[Element] = []
        if tag.startswith(".//"):
            target_fa: str = tag[3:]
            for ch_d in self.children:
                for el in ch_d.iter(target_fa):
                    out.append(el)
            return out
        for ch in self.children:
            if ch.tag == tag:
                out.append(ch)
        return out

    def iter(self, tag: str = "") -> list[Element]:
        out: list[Element] = []
        stack: list[Element] = [self]
        while len(stack) > 0:
            cur: Element = stack.pop()
            if tag == "" or cur.tag == tag:
                out.append(cur)
            ci: int = len(cur.children) - 1
            while ci >= 0:
                stack.append(cur.children[ci])
                ci -= 1
        return out

    def itertext(self) -> list[str]:
        out: list[str] = []
        stack: list[tuple[Element, int]] = [(self, 0)]
        while len(stack) > 0:
            top: tuple[Element, int] = stack.pop()
            el: Element = top[0]
            stage: int = top[1]
            if stage == 0:
                if el.text != "":
                    out.append(el.text)
                if el.tail != "":
                    stack.append((el, 1))
                ci: int = len(el.children) - 1
                while ci >= 0:
                    stack.append((el.children[ci], 0))
                    ci -= 1
            else:
                out.append(el.tail)
        return out


def _is_ws_b(c: int) -> bool:
    return c == 32 or c == 9 or c == 13 or c == 10


def _is_name_stop_b(c: int) -> bool:
    return _is_ws_b(c) or c == 62 or c == 47 or c == 61


def _find_byte(b: bytes, needle: int, start: int, n: int) -> int:
    i: int = start
    while i < n:
        if b[i] == needle:
            return i
        i += 1
    return -1


def _find_seq2(b: bytes, c0: int, c1: int, start: int, n: int) -> int:
    lim: int = n - 1
    i: int = start
    while i < lim:
        if b[i] == c0 and b[i + 1] == c1:
            return i
        i += 1
    return -1


def _find_seq3(b: bytes, c0: int, c1: int, c2: int, start: int, n: int) -> int:
    lim: int = n - 2
    i: int = start
    while i < lim:
        if b[i] == c0 and b[i + 1] == c1 and b[i + 2] == c2:
            return i
        i += 1
    return -1


class _XmlParser:
    src: str
    b: bytes
    n: int
    pos: int

    def __init__(self, src: str) -> None:
        self.src = src
        self.b = src.encode("utf-8")
        self.n = len(self.b)
        self.pos = 0
        # Strip UTF-8 BOM (EF BB BF) if present
        if self.n >= 3 and self.b[0] == 239 and self.b[1] == 187 and self.b[2] == 191:
            self.pos = 3

    def _skip_ws(self) -> None:
        b: bytes = self.b
        n: int = self.n
        p: int = self.pos
        while p < n and _is_ws_b(b[p]):
            p += 1
        self.pos = p

    def _read_name(self) -> str:
        b: bytes = self.b
        n: int = self.n
        start: int = self.pos
        p: int = start
        while p < n and not _is_name_stop_b(b[p]):
            p += 1
        self.pos = p
        return self.b[start:p].decode("utf-8")

    def _read_attr_val(self) -> str:
        b: bytes = self.b
        n: int = self.n
        if self.pos >= n:
            raise ValueError("xml: missing attribute value")
        q: int = b[self.pos]
        if q != 34 and q != 39:
            raise ValueError("xml: attribute value must be quoted")
        self.pos += 1
        start: int = self.pos
        p: int = start
        while p < n and b[p] != q:
            p += 1
        if p >= n:
            raise ValueError("xml: unterminated attribute value")
        raw: str = self.b[start:p].decode("utf-8")
        self.pos = p + 1
        return _decode_entities(raw)

    def parse(self) -> Element:
        b: bytes = self.b
        n: int = self.n
        stack_el: list[Element] = []
        stack_ns: list[dict[str, str]] = [{}]
        root: Element | None = None
        last_closed: Element | None = None

        while self.pos < n:
            lt: int = _find_byte(b, 60, self.pos, n)
            if lt < 0:
                break
            if lt > self.pos and len(stack_el) > 0:
                txt: str = _decode_entities(self.b[self.pos : lt].decode("utf-8"))
                if last_closed is not None:
                    last_closed.tail = last_closed.tail + txt
                else:
                    top_el: Element = stack_el[len(stack_el) - 1]
                    top_el.text = top_el.text + txt
            self.pos = lt
            if self.pos + 1 >= n:
                raise ValueError("xml: unexpected end of input")
            nxt: int = b[self.pos + 1]
            # Processing instruction <?...?>
            if nxt == 63:
                end_pi: int = _find_seq2(b, 63, 62, self.pos + 2, n)
                if end_pi < 0:
                    raise ValueError("xml: unterminated processing instruction")
                self.pos = end_pi + 2
                continue
            # Comments, CDATA, DOCTYPE
            if nxt == 33:
                if (
                    self.pos + 3 < n
                    and b[self.pos + 2] == 45
                    and b[self.pos + 3] == 45
                ):
                    end_c: int = _find_seq3(b, 45, 45, 62, self.pos + 4, n)
                    if end_c < 0:
                        raise ValueError("xml: unterminated comment")
                    self.pos = end_c + 3
                    continue
                if self.pos + 8 < n and self.b[self.pos : self.pos + 9] == b"<![CDATA[":
                    end_cd: int = _find_seq3(b, 93, 93, 62, self.pos + 9, n)
                    if end_cd < 0:
                        raise ValueError("xml: unterminated CDATA")
                    ctext: str = self.b[self.pos + 9 : end_cd].decode("utf-8")
                    if len(stack_el) > 0:
                        if last_closed is not None:
                            last_closed.tail = last_closed.tail + ctext
                        else:
                            top_cd: Element = stack_el[len(stack_el) - 1]
                            top_cd.text = top_cd.text + ctext
                    self.pos = end_cd + 3
                    continue
                end_bang: int = _find_byte(b, 62, self.pos + 2, n)
                if end_bang < 0:
                    raise ValueError("xml: unterminated declaration")
                self.pos = end_bang + 1
                continue
            # Closing tag </...>
            if nxt == 47:
                self.pos += 2
                self._skip_ws()
                _close_nm: str = self._read_name()
                self._skip_ws()
                if self.pos >= n or b[self.pos] != 62:
                    raise ValueError("xml: expected '>' in closing tag")
                self.pos += 1
                if len(stack_el) == 0:
                    raise ValueError("xml: unmatched closing tag")
                last_closed = stack_el.pop()
                stack_ns.pop()
                continue
            # Opening or self-closing tag <name ...>
            self.pos += 1
            raw_tag: str = self._read_name()
            if raw_tag == "":
                raise ValueError("xml: empty tag name")
            cur_ns: dict[str, str] = stack_ns[len(stack_ns) - 1]
            copied_ns: bool = False
            raw_attrs: list[tuple[str, str]] = []
            self_close: bool = False
            while True:
                self._skip_ws()
                if self.pos >= n:
                    raise ValueError("xml: unterminated start tag")
                c: int = b[self.pos]
                if c == 62:
                    self.pos += 1
                    break
                if c == 47 and self.pos + 1 < n and b[self.pos + 1] == 62:
                    self.pos += 2
                    self_close = True
                    break
                aname: str = self._read_name()
                if aname == "":
                    raise ValueError("xml: invalid attribute name")
                self._skip_ws()
                if self.pos >= n or b[self.pos] != 61:
                    raise ValueError("xml: expected '=' after attribute name")
                self.pos += 1
                self._skip_ws()
                aval: str = self._read_attr_val()
                if aname == "xmlns":
                    if not copied_ns:
                        cur_ns = dict(cur_ns)
                        copied_ns = True
                    cur_ns[""] = aval
                elif aname.startswith("xmlns:"):
                    if not copied_ns:
                        cur_ns = dict(cur_ns)
                        copied_ns = True
                    cur_ns[aname[6:]] = aval
                else:
                    raw_attrs.append((aname, aval))
            full_tag: str = _expand_qname(raw_tag, cur_ns, False)
            el: Element = Element(full_tag)
            for ak, av in raw_attrs:
                el.attrib[_expand_qname(ak, cur_ns, True)] = av
            if len(stack_el) > 0:
                parent_el: Element = stack_el[len(stack_el) - 1]
                parent_el.append(el)
            elif root is None:
                root = el
            if self_close:
                last_closed = el
            else:
                stack_el.append(el)
                stack_ns.append(cur_ns)
                last_closed = None
        if root is None:
            raise ValueError("xml: empty document")
        return root


def fromstring(text: str) -> Element:
    return _XmlParser(text).parse()


def _escape_text(text: str) -> str:
    out: str = ""
    i: int = 0
    n: int = len(text)
    while i < n:
        c: str = text[i]
        if c == "&":
            out = out + "&amp;"
        elif c == "<":
            out = out + "&lt;"
        elif c == ">":
            out = out + "&gt;"
        elif c == "\r":
            out = out + "&#xD;"
        else:
            out = out + c
        i += 1
    return out


def _escape_attr(text: str) -> str:
    out: str = ""
    i: int = 0
    n: int = len(text)
    while i < n:
        c: str = text[i]
        if c == "&":
            out = out + "&amp;"
        elif c == "<":
            out = out + "&lt;"
        elif c == ">":
            out = out + "&gt;"
        elif c == '"':
            out = out + "&quot;"
        elif c == "\t":
            out = out + "&#x9;"
        elif c == "\n":
            out = out + "&#xA;"
        elif c == "\r":
            out = out + "&#xD;"
        else:
            out = out + c
        i += 1
    return out


def _strip_ns(name: str) -> str:
    if name.startswith("{"):
        end_b: int = name.find("}")
        if end_b > 0:
            return name[end_b + 1 :]
    return name


def _serialize_c14n(el: Element) -> str:
    tag_s: str = _strip_ns(el.tag)
    out: str = "<" + tag_s
    keys: list[str] = sorted(list(el.attrib.keys()))
    for k in keys:
        out = out + " " + _strip_ns(k) + '="' + _escape_attr(el.attrib[k]) + '"'
    out = out + ">" + _escape_text(el.text)
    for ch in el.children:
        out = out + _serialize_c14n(ch) + _escape_text(ch.tail)
    out = out + "</" + tag_s + ">"
    return out


def tostring(element: Element) -> str:
    return _serialize_c14n(element)


def canonicalize(xml_data: str) -> str:
    el: Element = fromstring(xml_data)
    return _serialize_c14n(el)
