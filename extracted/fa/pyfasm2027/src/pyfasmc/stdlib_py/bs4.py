"""Pure-FASM compiled `bs4` (BeautifulSoup HTML DOM parser subset)."""

from __future__ import annotations

import html


def _is_void_tag(name: str) -> bool:
    return name in ("br", "hr", "img", "meta", "link", "input", "source", "area", "base")


def _is_ws(ch: str) -> bool:
    return ch == " " or ch == "\t" or ch == "\n" or ch == "\r"


def _parse_attrs(raw: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    n: int = len(raw)
    i: int = 0
    while i < n:
        while i < n and _is_ws(raw[i]):
            i += 1
        if i >= n:
            break
        k_start: int = i
        while i < n and not _is_ws(raw[i]) and raw[i] != "=":
            i += 1
        key: str = raw[k_start:i].lower()
        while i < n and _is_ws(raw[i]):
            i += 1
        if i < n and raw[i] == "=":
            i += 1
            while i < n and _is_ws(raw[i]):
                i += 1
            val: str = ""
            if i < n and (raw[i] == '"' or raw[i] == "'"):
                q: str = raw[i]
                i += 1
                v_start: int = i
                while i < n and raw[i] != q:
                    i += 1
                val = raw[v_start:i]
                if i < n:
                    i += 1
            else:
                v_start2: int = i
                while i < n and not _is_ws(raw[i]):
                    i += 1
                val = raw[v_start2:i]
            if len(key) > 0:
                attrs[key] = html.unescape(val)
        elif len(key) > 0:
            attrs[key] = ""
    return attrs


class PageElement:
    """Base node in a parsed HTML DOM tree."""

    is_tag: bool
    name: str
    data: str
    attrs: dict[str, str]
    children: list[PageElement]
    parent_tag: Tag | None
    removed: bool

    def __init__(self, is_tag: bool) -> None:
        self.is_tag = is_tag
        self.name = ""
        self.data = ""
        self.attrs = {}
        self.children = []
        self.parent_tag = None
        self.removed = False

    def _collect_text(self, out: list[str]) -> None:
        if self.removed:
            return
        if not self.is_tag:
            if len(self.data) > 0:
                out.append(self.data)
            return
        for ch in self.children:
            ch._collect_text(out)

    def get_text(self, separator: str = "") -> str:
        parts: list[str] = []
        self._collect_text(parts)
        return separator.join(parts)

    def _find_all_rec(self, names: list[str], out: list[Tag]) -> None:
        for ch in self.children:
            if ch.removed or not ch.is_tag:
                continue
            ch._find_all_rec(names, out)

    def get(self, key: str, default: str = "") -> str:
        return self.attrs.get(key, default)

    def get_attr_list(self, key: str) -> list[str]:
        if key in self.attrs:
            raw: str = self.attrs[key]
            if len(raw) > 0:
                return raw.split()
        return []

    def find_all(self, name: str, recursive: bool = True) -> list[Tag]:
        _n: str = name
        _r: bool = recursive
        return []

    def find(self, name: str) -> Tag | None:
        _n: str = name
        return None

    def __str__(self) -> str:
        return self.get_text("")


class NavigableString(PageElement):
    """Plain text node inside an HTML tree."""

    def __init__(self, data: str) -> None:
        super().__init__(False)
        self.data = data

    def strip(self) -> str:
        return self.data.strip()

    def __str__(self) -> str:
        return self.data


class Tag(PageElement):
    """HTML element node with attributes, children, lookup, and `decompose()`."""

    child_tags: list[Tag]

    def __init__(self, name: str, attrs: dict[str, str]) -> None:
        super().__init__(True)
        self.name = name
        self.attrs = attrs
        self.child_tags = []

    def get(self, key: str, default: str = "") -> str:
        return self.attrs.get(key, default)

    def decompose(self) -> None:
        self.removed = True
        self.children = []
        self.child_tags = []

    def _find_tag_rec(self, names: list[str], out: list[Tag]) -> None:
        for ch in self.child_tags:
            if ch.removed:
                continue
            if len(names) == 0 or ch.name in names:
                out.append(ch)
            ch._find_tag_rec(names, out)

    def find_all(self, name: str, recursive: bool = True) -> list[Tag]:
        out: list[Tag] = []
        targets: list[str] = [name.lower()] if len(name) > 0 else []
        if not recursive:
            for ch in self.child_tags:
                if ch.removed:
                    continue
                if len(targets) == 0 or ch.name in targets:
                    out.append(ch)
            return out
        self._find_tag_rec(targets, out)
        return out

    def find_all_tags(self, names: list[str]) -> list[Tag]:
        lows: list[str] = []
        for nm in names:
            lows.append(nm.lower())
        out: list[Tag] = []
        self._find_tag_rec(lows, out)
        return out

    def find(self, name: str) -> Tag | None:
        hits: list[Tag] = self.find_all(name)
        if len(hits) > 0:
            return hits[0]
        return None


class BeautifulSoup(Tag):
    """Pure-FASM HTML parser producing a navigable `Tag`/`NavigableString` tree."""

    def __init__(self, markup: str, features: str = "html.parser") -> None:
        _f: str = features
        super().__init__("[document]", {})
        self._parse_markup(markup)

    def _parse_markup(self, markup: str) -> None:
        stack: list[Tag] = [self]
        n: int = len(markup)
        i: int = 0
        while i < n:
            lt_rel: int = markup[i:].find("<")
            if lt_rel < 0:
                tail: str = markup[i:]
                if len(tail) > 0:
                    ns_t: NavigableString = NavigableString(html.unescape(tail))
                    ns_t.parent_tag = stack[len(stack) - 1]
                    stack[len(stack) - 1].children.append(ns_t)
                break
            lt: int = i + lt_rel
            if lt > i:
                txt: str = markup[i:lt]
                ns_p: NavigableString = NavigableString(html.unescape(txt))
                ns_p.parent_tag = stack[len(stack) - 1]
                stack[len(stack) - 1].children.append(ns_p)
            # Comment <!-- ... -->
            if markup[lt:].startswith("<!--"):
                end_rel: int = markup[lt + 4 :].find("-->")
                if end_rel < 0:
                    break
                i = lt + 4 + end_rel + 3
                continue
            gt_rel: int = markup[lt:].find(">")
            if gt_rel < 0:
                break
            gt: int = lt + gt_rel
            inner: str = markup[lt + 1 : gt].strip()
            i = gt + 1
            if len(inner) == 0 or inner[0] == "!" or inner[0] == "?":
                continue
            # Closing tag </name>
            if inner[0] == "/":
                cname: str = inner[1:].strip().lower()
                sp_idx: int = cname.find(" ")
                if sp_idx >= 0:
                    cname = cname[:sp_idx]
                k: int = len(stack) - 1
                while k >= 1:
                    if stack[k].name == cname:
                        while len(stack) > k:
                            stack.pop()
                        break
                    k -= 1
                continue
            self_close: bool = inner.endswith("/")
            if self_close:
                inner = inner[: len(inner) - 1].strip()
            sp: int = 0
            while sp < len(inner) and not _is_ws(inner[sp]):
                sp += 1
            tname: str = inner[:sp].lower()
            attr_raw: str = inner[sp:] if sp < len(inner) else ""
            node: Tag = Tag(tname, _parse_attrs(attr_raw))
            cur: Tag = stack[len(stack) - 1]
            node.parent_tag = cur
            cur.children.append(node)
            cur.child_tags.append(node)
            if not self_close and not _is_void_tag(tname):
                stack.append(node)
