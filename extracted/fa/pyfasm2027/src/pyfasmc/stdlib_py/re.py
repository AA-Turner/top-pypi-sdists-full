"""Pure-FASM compiled `re` module (UTF-8 codepoint regex AST + backtracking engine)."""

from __future__ import annotations

_META: str = ".^$*+?()[]{}|\\"
IGNORECASE: int = 2
I: int = 2  # noqa: E741
MULTILINE: int = 8
M: int = 8
DOTALL: int = 16
S: int = 16


def _decode_cps(s: str) -> tuple[list[int], list[int]]:
    b: bytes = s.encode("utf-8")
    n: int = len(b)
    cps: list[int] = []
    offs: list[int] = []
    i: int = 0
    while i < n:
        offs.append(i)
        b0: int = b[i]
        if b0 < 0x80:
            cps.append(b0)
            i += 1
        elif (b0 & 0xE0) == 0xC0 and i + 1 < n:
            b1: int = b[i + 1]
            cps.append(((b0 & 0x1F) << 6) | (b1 & 0x3F))
            i += 2
        elif (b0 & 0xF0) == 0xE0 and i + 2 < n:
            b1 = b[i + 1]
            b2: int = b[i + 2]
            cps.append(((b0 & 0x0F) << 12) | ((b1 & 0x3F) << 6) | (b2 & 0x3F))
            i += 3
        elif (b0 & 0xF8) == 0xF0 and i + 3 < n:
            b1 = b[i + 1]
            b2 = b[i + 2]
            b3: int = b[i + 3]
            cps.append(
                ((b0 & 0x07) << 18) | ((b1 & 0x3F) << 12) | ((b2 & 0x3F) << 6) | (b3 & 0x3F)
            )
            i += 4
        else:
            cps.append(b0)
            i += 1
    offs.append(n)
    return cps, offs


def _lower_cp(cp: int) -> int:
    if 65 <= cp <= 90:
        return cp + 32
    if 0x0410 <= cp <= 0x042F:
        return cp + 32
    if cp == 0x0401:
        return 0x0451
    return cp


def _hex_digit(cp: int) -> int:
    if 48 <= cp <= 57:
        return cp - 48
    if 65 <= cp <= 70:
        return cp - 55
    if 97 <= cp <= 102:
        return cp - 87
    return -1


class Match:
    """Result object returned by `search`, `match`, and `fullmatch`."""

    matched: bool
    text: str
    g_starts: list[int]
    g_ends: list[int]
    _end_cp: int

    def __init__(self, matched: bool, text: str, g_starts: list[int], g_ends: list[int]) -> None:
        self.matched = matched
        self.text = text
        self.g_starts = g_starts
        self.g_ends = g_ends
        self._end_cp = -1

    def __bool__(self) -> bool:
        return self.matched

    def group(self, index: int = 0) -> str:
        if not self.matched or index < 0 or index >= len(self.g_starts):
            raise IndexError("no such group")
        s: int = self.g_starts[index]
        e: int = self.g_ends[index]
        if s < 0 or e < 0:
            return ""
        return self.text[s:e]

    def start(self, index: int = 0) -> int:
        if not self.matched or index < 0 or index >= len(self.g_starts):
            raise IndexError("no such group")
        return self.g_starts[index]

    def end(self, index: int = 0) -> int:
        if not self.matched or index < 0 or index >= len(self.g_ends):
            raise IndexError("no such group")
        return self.g_ends[index]

    def span(self, index: int = 0) -> tuple[int, int]:
        return self.start(index), self.end(index)

    def groups(self, default: str = "") -> list[str]:
        if not self.matched:
            return []
        out: list[str] = []
        i: int = 1
        n: int = len(self.g_starts)
        while i < n:
            s: int = self.g_starts[i]
            e: int = self.g_ends[i]
            if s < 0 or e < 0:
                out.append(default)
            else:
                out.append(self.text[s:e])
            i += 1
        return out


class _Node:
    kind: str
    ch_cp: int
    esc_kind: str
    neg: bool
    c_cps: list[int]
    c_lo_cp: list[int]
    c_hi_cp: list[int]
    c_esc: list[str]
    children: list[_Node]
    sub: list[_Node]
    min_rep: int
    max_rep: int
    greedy: bool
    gid: int
    guard_pos: int

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.ch_cp = 0
        self.esc_kind = ""
        self.neg = False
        self.c_cps = []
        self.c_lo_cp = []
        self.c_hi_cp = []
        self.c_esc = []
        self.children = []
        self.sub = []
        self.min_rep = 1
        self.max_rep = 1
        self.greedy = True
        self.gid = 0
        self.guard_pos = -1


class _Parser:
    cps: list[int]
    pos: int
    length: int
    group_count: int

    def __init__(self, pat: str) -> None:
        decoded, _offs = _decode_cps(pat)
        self.cps = decoded
        self.pos = 0
        self.length = len(decoded)
        self.group_count = 0

    def _read_hex(self, count: int) -> int:
        val: int = 0
        k: int = 0
        while k < count:
            if self.pos >= self.length:
                raise ValueError("incomplete unicode escape in regex")
            d: int = _hex_digit(self.cps[self.pos])
            if d < 0:
                raise ValueError("invalid hex digit in regex escape")
            val = (val << 4) | d
            self.pos += 1
            k += 1
        return val

    def _read_escaped_cp(self, ec: int) -> int:
        if ec == 110:  # 'n'
            return 10
        if ec == 114:  # 'r'
            return 13
        if ec == 116:  # 't'
            return 9
        if ec == 117:  # 'u'
            return self._read_hex(4)
        if ec == 120:  # 'x'
            return self._read_hex(2)
        return ec

    def parse_alt(self) -> _Node:
        branches: list[_Node] = [self.parse_seq()]
        while self.pos < self.length and self.cps[self.pos] == 124:  # '|'
            self.pos += 1
            branches.append(self.parse_seq())
        if len(branches) == 1:
            return branches[0]
        node: _Node = _Node("alt")
        node.children = branches
        return node

    def parse_seq(self) -> _Node:
        items: list[_Node] = []
        while self.pos < self.length:
            c: int = self.cps[self.pos]
            if c == 124 or c == 41:  # '|' or ')'
                break
            items.append(self.parse_quant())
        seq: _Node = _Node("seq")
        seq.children = items
        return seq

    def parse_quant(self) -> _Node:
        atom: _Node = self.parse_atom()
        if self.pos >= self.length:
            return atom
        qc: int = self.cps[self.pos]
        lo: int = -1
        hi: int = -1
        if qc == 42:  # '*'
            lo = 0
            hi = -1
            self.pos += 1
        elif qc == 43:  # '+'
            lo = 1
            hi = -1
            self.pos += 1
        elif qc == 63:  # '?'
            lo = 0
            hi = 1
            self.pos += 1
        else:
            return atom
        if atom.kind == "bol" or atom.kind == "eol":
            raise ValueError("cannot repeat anchor")
        greedy: bool = True
        if self.pos < self.length and self.cps[self.pos] == 63:
            greedy = False
            self.pos += 1
        rep: _Node = _Node("rep")
        rep.sub = [atom]
        rep.min_rep = lo
        rep.max_rep = hi
        rep.greedy = greedy
        return rep

    def parse_atom(self) -> _Node:
        if self.pos >= self.length:
            raise ValueError("unexpected end of regex")
        c: int = self.cps[self.pos]
        self.pos += 1
        if c == 46:  # '.'
            return _Node("any")
        if c == 94:  # '^'
            return _Node("bol")
        if c == 36:  # '$'
            return _Node("eol")
        if c == 40:  # '('
            if self.pos + 1 < self.length and self.cps[self.pos] == 63:  # '?'
                kind_ch: int = self.cps[self.pos + 1]
                if kind_ch == 58 or kind_ch == 61 or kind_ch == 33:  # ':', '=', '!'
                    self.pos += 2
                    inner_nc: _Node = self.parse_alt()
                    if self.pos >= self.length or self.cps[self.pos] != 41:
                        raise ValueError("unclosed group in regex")
                    self.pos += 1
                    if kind_ch == 58:
                        return inner_nc
                    la: _Node = _Node("pos_la" if kind_ch == 61 else "neg_la")
                    la.sub = [inner_nc]
                    return la
            self.group_count += 1
            gid: int = self.group_count
            inner: _Node = self.parse_alt()
            if self.pos >= self.length or self.cps[self.pos] != 41:
                raise ValueError("unclosed group in regex")
            self.pos += 1
            grp: _Node = _Node("grp")
            grp.gid = gid
            grp.sub = [inner]
            return grp
        if c == 91:  # '['
            return self.parse_class()
        if c == 92:  # '\\'
            if self.pos >= self.length:
                raise ValueError("trailing backslash in regex")
            ec: int = self.cps[self.pos]
            self.pos += 1
            if ec == 100 or ec == 68:  # d, D
                cls_d: _Node = _Node("esc_cls")
                cls_d.esc_kind = "d" if ec == 100 else "D"
                return cls_d
            if ec == 119 or ec == 87:  # w, W
                cls_w: _Node = _Node("esc_cls")
                cls_w.esc_kind = "w" if ec == 119 else "W"
                return cls_w
            if ec == 115 or ec == 83:  # s, S
                cls_s: _Node = _Node("esc_cls")
                cls_s.esc_kind = "s" if ec == 115 else "S"
                return cls_s
            if ec == 98 or ec == 66:  # b, B
                return _Node("wb" if ec == 98 else "nwb")
            lit: _Node = _Node("lit")
            lit.ch_cp = self._read_escaped_cp(ec)
            return lit
        if c == 42 or c == 43 or c == 63:
            raise ValueError("nothing to repeat in regex")
        node: _Node = _Node("lit")
        node.ch_cp = c
        return node

    def parse_class(self) -> _Node:
        node: _Node = _Node("cls")
        if self.pos < self.length and self.cps[self.pos] == 94:  # '^'
            node.neg = True
            self.pos += 1
        first: bool = True
        while self.pos < self.length:
            c: int = self.cps[self.pos]
            if c == 93 and not first:  # ']'
                self.pos += 1
                return node
            first = False
            self.pos += 1
            is_esc_cls: bool = False
            if c == 92:  # '\\'
                if self.pos >= self.length:
                    raise ValueError("trailing backslash in character class")
                ec: int = self.cps[self.pos]
                self.pos += 1
                if ec == 100 or ec == 68:
                    node.c_esc.append("d" if ec == 100 else "D")
                    is_esc_cls = True
                elif ec == 119 or ec == 87:
                    node.c_esc.append("w" if ec == 119 else "W")
                    is_esc_cls = True
                elif ec == 115 or ec == 83:
                    node.c_esc.append("s" if ec == 115 else "S")
                    is_esc_cls = True
                else:
                    c = self._read_escaped_cp(ec)
            if is_esc_cls:
                continue
            if self.pos + 1 < self.length and self.cps[self.pos] == 45:  # '-'
                nxt: int = self.cps[self.pos + 1]
                if nxt != 93:  # ']'
                    self.pos += 2
                    if nxt == 92 and self.pos < self.length:
                        ec2: int = self.cps[self.pos]
                        self.pos += 1
                        nxt = self._read_escaped_cp(ec2)
                    node.c_lo_cp.append(c)
                    node.c_hi_cp.append(nxt)
                    continue
            node.c_cps.append(c)
        raise ValueError("unclosed character class in regex")


def _is_digit_cp(cp: int) -> bool:
    return 48 <= cp <= 57


def _is_word_cp(cp: int) -> bool:
    return (97 <= cp <= 122) or (65 <= cp <= 90) or (48 <= cp <= 57) or cp == 95


def _is_space_cp(cp: int) -> bool:
    return cp == 32 or cp == 9 or cp == 10 or cp == 13 or cp == 12 or cp == 11


def _match_esc_cls_cp(kind: str, cp: int) -> bool:
    if kind == "d":
        return _is_digit_cp(cp)
    if kind == "D":
        return not _is_digit_cp(cp)
    if kind == "w":
        return _is_word_cp(cp)
    if kind == "W":
        return not _is_word_cp(cp)
    if kind == "s":
        return _is_space_cp(cp)
    return not _is_space_cp(cp)


def _match_cls_cp(node: _Node, cp: int, icase: bool) -> bool:
    ch: int = _lower_cp(cp) if icase else cp
    hit: bool = False
    i: int = 0
    while i < len(node.c_cps):
        cand: int = _lower_cp(node.c_cps[i]) if icase else node.c_cps[i]
        if cand == ch:
            hit = True
            break
        i += 1
    if not hit:
        j: int = 0
        while j < len(node.c_lo_cp):
            lo_raw: int = node.c_lo_cp[j]
            hi_raw: int = node.c_hi_cp[j]
            lo_c: int = _lower_cp(lo_raw) if icase else lo_raw
            hi_c: int = _lower_cp(hi_raw) if icase else hi_raw
            if lo_c <= ch <= hi_c:
                hit = True
                break
            if icase and lo_raw <= cp <= hi_raw:
                hit = True
                break
            j += 1
    if not hit:
        k: int = 0
        while k < len(node.c_esc):
            if _match_esc_cls_cp(node.c_esc[k], cp):
                hit = True
                break
            k += 1
    return (not hit) if node.neg else hit


def _copy_ints(xs: list[int]) -> list[int]:
    return [v for v in xs]


def _restore_ints(dst: list[int], src: list[int]) -> None:
    i: int = 0
    n: int = len(src)
    while i < n:
        dst[i] = src[i]
        i += 1


def _prepend_tail(head: list[_Node], tail: list[_Node], tail_start: int) -> list[_Node]:
    out: list[_Node] = [h for h in head]
    i: int = tail_start
    n: int = len(tail)
    while i < n:
        out.append(tail[i])
        i += 1
    return out


def _match_seq(
    nodes: list[_Node],
    idx: int,
    cps: list[int],
    pos: int,
    gs: list[int],
    ge: list[int],
    full: bool,
    flags: int,
) -> int:
    nlen: int = len(cps)
    if idx >= len(nodes):
        if full and pos != nlen:
            return -1
        return pos
    node: _Node = nodes[idx]
    kind: str = node.kind
    icase: bool = (flags & IGNORECASE) != 0
    mline: bool = (flags & MULTILINE) != 0
    dotall: bool = (flags & DOTALL) != 0
    if kind == "lit":
        if pos < nlen:
            tc: int = _lower_cp(cps[pos]) if icase else cps[pos]
            nc: int = _lower_cp(node.ch_cp) if icase else node.ch_cp
            if tc == nc:
                return _match_seq(nodes, idx + 1, cps, pos + 1, gs, ge, full, flags)
        return -1
    if kind == "any":
        if pos < nlen and (dotall or cps[pos] != 10):
            return _match_seq(nodes, idx + 1, cps, pos + 1, gs, ge, full, flags)
        return -1
    if kind == "bol":
        if pos == 0 or (mline and cps[pos - 1] == 10):
            return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
        return -1
    if kind == "eol":
        if pos == nlen or (mline and cps[pos] == 10):
            return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
        return -1
    if kind == "wb" or kind == "nwb":
        prev_w: bool = pos > 0 and _is_word_cp(cps[pos - 1])
        next_w: bool = pos < nlen and _is_word_cp(cps[pos])
        is_b: bool = prev_w != next_w
        if (kind == "wb" and is_b) or (kind == "nwb" and not is_b):
            return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
        return -1
    if kind == "pos_la" or kind == "neg_la":
        saved_ls: list[int] = _copy_ints(gs)
        saved_le: list[int] = _copy_ints(ge)
        la_res: int = _match_seq([node.sub[0]], 0, cps, pos, gs, ge, False, flags)
        if kind == "pos_la":
            if la_res < 0:
                _restore_ints(gs, saved_ls)
                _restore_ints(ge, saved_le)
                return -1
            return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
        _restore_ints(gs, saved_ls)
        _restore_ints(ge, saved_le)
        if la_res >= 0:
            return -1
        return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
    if kind == "esc_cls":
        if pos < nlen and _match_esc_cls_cp(node.esc_kind, cps[pos]):
            return _match_seq(nodes, idx + 1, cps, pos + 1, gs, ge, full, flags)
        return -1
    if kind == "cls":
        if pos < nlen and _match_cls_cp(node, cps[pos], icase):
            return _match_seq(nodes, idx + 1, cps, pos + 1, gs, ge, full, flags)
        return -1
    if kind == "seq":
        merged: list[_Node] = _prepend_tail(node.children, nodes, idx + 1)
        return _match_seq(merged, 0, cps, pos, gs, ge, full, flags)
    if kind == "alt":
        saved_s: list[int] = _copy_ints(gs)
        saved_e: list[int] = _copy_ints(ge)
        b: int = 0
        while b < len(node.children):
            branch_nodes: list[_Node] = _prepend_tail([node.children[b]], nodes, idx + 1)
            res: int = _match_seq(branch_nodes, 0, cps, pos, gs, ge, full, flags)
            if res >= 0:
                return res
            _restore_ints(gs, saved_s)
            _restore_ints(ge, saved_e)
            b += 1
        return -1
    if kind == "grp":
        gid: int = node.gid
        prev_s: int = gs[gid]
        prev_e: int = ge[gid]
        gs[gid] = pos
        end_node: _Node = _Node("grp_end")
        end_node.gid = gid
        inner: list[_Node] = _prepend_tail([node.sub[0], end_node], nodes, idx + 1)
        res_g: int = _match_seq(inner, 0, cps, pos, gs, ge, full, flags)
        if res_g >= 0:
            return res_g
        gs[gid] = prev_s
        ge[gid] = prev_e
        return -1
    if kind == "grp_end":
        prev_end: int = ge[node.gid]
        ge[node.gid] = pos
        res_e: int = _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
        if res_e >= 0:
            return res_e
        ge[node.gid] = prev_end
        return -1
    if kind == "guard":
        if pos == node.guard_pos:
            return -1
        return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
    if kind == "rep":
        lo: int = node.min_rep
        hi: int = node.max_rep
        saved_rs: list[int] = _copy_ints(gs)
        saved_re: list[int] = _copy_ints(ge)
        if not node.greedy and lo == 0:
            res_skip: int = _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
            if res_skip >= 0:
                return res_skip
            _restore_ints(gs, saved_rs)
            _restore_ints(ge, saved_re)
        if hi != 0:
            next_rep: _Node = _Node("rep")
            next_rep.sub = node.sub
            next_rep.min_rep = lo - 1 if lo > 0 else 0
            next_rep.max_rep = hi - 1 if hi > 0 else -1
            next_rep.greedy = node.greedy
            step_head: list[_Node] = [node.sub[0]]
            if lo == 0:
                guard: _Node = _Node("guard")
                guard.guard_pos = pos
                step_head.append(guard)
            if next_rep.max_rep != 0:
                step_head.append(next_rep)
            step_nodes: list[_Node] = _prepend_tail(step_head, nodes, idx + 1)
            res_one: int = _match_seq(step_nodes, 0, cps, pos, gs, ge, full, flags)
            if res_one >= 0:
                return res_one
            _restore_ints(gs, saved_rs)
            _restore_ints(ge, saved_re)
        if node.greedy and lo == 0:
            return _match_seq(nodes, idx + 1, cps, pos, gs, ge, full, flags)
        return -1
    return -1


def _compile(pattern: str) -> tuple[_Node, int]:
    p: _Parser = _Parser(pattern)
    root: _Node = p.parse_alt()
    if p.pos != p.length:
        raise ValueError("unexpected closing parenthesis in regex")
    return root, p.group_count


def _no_match() -> Match:
    return Match(False, "", [], [])


def _try_at_cps(
    root: _Node,
    n_groups: int,
    text: str,
    cps: list[int],
    offs: list[int],
    start_cp: int,
    full: bool,
    flags: int,
) -> Match:
    _offs: list[int] = offs
    gs: list[int] = [-1 for _ in range(n_groups + 1)]
    ge: list[int] = [-1 for _ in range(n_groups + 1)]
    gs[0] = start_cp
    end_cp: int = _match_seq([root], 0, cps, start_cp, gs, ge, full, flags)
    if end_cp < 0:
        return _no_match()
    ge[0] = end_cp
    m: Match = Match(True, text, gs, ge)
    m._end_cp = end_cp
    return m


class Pattern:
    """Compiled regular expression returned by `re.compile(pattern, flags)`."""

    pattern: str
    flags: int
    _root: _Node
    _n_groups: int

    def __init__(self, pattern: str, flags: int = 0) -> None:
        self.pattern = pattern
        self.flags = flags
        root, ng = _compile(pattern)
        self._root = root
        self._n_groups = ng

    def match(self, text: str) -> Match:
        cps, offs = _decode_cps(text)
        return _try_at_cps(self._root, self._n_groups, text, cps, offs, 0, False, self.flags)

    def fullmatch(self, text: str) -> Match:
        cps, offs = _decode_cps(text)
        return _try_at_cps(self._root, self._n_groups, text, cps, offs, 0, True, self.flags)

    def search(self, text: str) -> Match:
        cps, offs = _decode_cps(text)
        n: int = len(cps)
        i: int = 0
        while i <= n:
            m: Match = _try_at_cps(
                self._root, self._n_groups, text, cps, offs, i, False, self.flags
            )
            if m.matched:
                return m
            i += 1
        return _no_match()

    def finditer(self, text: str) -> list[Match]:
        cps, offs = _decode_cps(text)
        out: list[Match] = []
        n: int = len(cps)
        i: int = 0
        while i <= n:
            m: Match = _try_at_cps(
                self._root, self._n_groups, text, cps, offs, i, False, self.flags
            )
            if m.matched:
                out.append(m)
                ec: int = m._end_cp
                i = ec if ec > i else i + 1
            else:
                i += 1
        return out

    def findall(self, text: str) -> list[str]:
        cps, offs = _decode_cps(text)
        out: list[str] = []
        n: int = len(cps)
        i: int = 0
        while i <= n:
            m: Match = _try_at_cps(
                self._root, self._n_groups, text, cps, offs, i, False, self.flags
            )
            if m.matched:
                if self._n_groups == 1:
                    out.append(m.group(1))
                else:
                    out.append(m.group(0))
                ec: int = m._end_cp
                i = ec if ec > i else i + 1
            else:
                i += 1
        return out

    def _expand_repl(self, repl: str, m: Match) -> str:
        if "\\" not in repl:
            return repl
        out: list[str] = []
        j: int = 0
        rlen: int = len(repl)
        while j < rlen:
            ch: str = repl[j]
            if ch == "\\" and j + 1 < rlen:
                nxt: str = repl[j + 1]
                if "1" <= nxt <= "9":
                    gid: int = ord(nxt) - 48
                    if gid < len(m.g_starts):
                        out.append(m.group(gid))
                    j += 2
                    continue
                if nxt == "\\":
                    out.append("\\")
                    j += 2
                    continue
            out.append(ch)
            j += 1
        return "".join(out)

    def sub(self, repl: str, text: str, count: int = 0) -> str:
        cps, offs = _decode_cps(text)
        parts: list[str] = []
        n: int = len(cps)
        i: int = 0
        replaced: int = 0
        while i <= n:
            if count > 0 and replaced >= count:
                parts.append(text[i:])
                break
            m: Match = _try_at_cps(
                self._root, self._n_groups, text, cps, offs, i, False, self.flags
            )
            if m.matched:
                parts.append(self._expand_repl(repl, m))
                replaced += 1
                ec: int = m._end_cp
                if ec == i:
                    if i < n:
                        parts.append(text[i : i + 1])
                    i += 1
                else:
                    i = ec
            else:
                if i < n:
                    parts.append(text[i : i + 1])
                i += 1
        return "".join(parts)

    def split(self, text: str, maxsplit: int = 0) -> list[str]:
        cps, offs = _decode_cps(text)
        out: list[str] = []
        n: int = len(cps)
        seg_start: int = 0
        i: int = 0
        splits: int = 0
        while i <= n:
            if maxsplit > 0 and splits >= maxsplit:
                break
            m: Match = _try_at_cps(
                self._root, self._n_groups, text, cps, offs, i, False, self.flags
            )
            if m.matched and m._end_cp > i:
                out.append(text[seg_start:i])
                splits += 1
                i = m._end_cp
                seg_start = i
            else:
                i += 1
        out.append(text[seg_start:])
        return out


def compile(pattern: str, flags: int = 0) -> Pattern:
    return Pattern(pattern, flags)


def escape(text: str) -> str:
    out: list[str] = []
    for ch in text:
        if ch in _META:
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def match(pattern: str, text: str, flags: int = 0) -> Match:
    return Pattern(pattern, flags).match(text)


def fullmatch(pattern: str, text: str, flags: int = 0) -> Match:
    return Pattern(pattern, flags).fullmatch(text)


def search(pattern: str, text: str, flags: int = 0) -> Match:
    return Pattern(pattern, flags).search(text)


def finditer(pattern: str, text: str, flags: int = 0) -> list[Match]:
    return Pattern(pattern, flags).finditer(text)


def findall(pattern: str, text: str, flags: int = 0) -> list[str]:
    return Pattern(pattern, flags).findall(text)


def sub(pattern: str, repl: str, text: str, count: int = 0, flags: int = 0) -> str:
    return Pattern(pattern, flags).sub(repl, text, count)


def split(pattern: str, text: str, maxsplit: int = 0, flags: int = 0) -> list[str]:
    return Pattern(pattern, flags).split(text, maxsplit)
