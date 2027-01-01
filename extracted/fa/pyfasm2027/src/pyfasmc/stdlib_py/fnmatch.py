"""Pure-FASM compiled `fnmatch` module (shell-style glob pattern matching)."""

from __future__ import annotations


def _match_class(pat: str, start: int, ch: str) -> tuple[bool, int]:
    # Returns (matched, next_pattern_index); (-1) means unclosed '[' -> treat '[' literally.
    n: int = len(pat)
    i: int = start
    negate: bool = False
    if i < n and (pat[i] == "!" or pat[i] == "^"):
        negate = True
        i += 1
    hit: bool = False
    first: bool = True
    while i < n:
        c: str = pat[i]
        if c == "]" and not first:
            return ((not hit) if negate else hit), i + 1
        first = False
        if i + 2 < n and pat[i + 1] == "-" and pat[i + 2] != "]":
            end_c: str = pat[i + 2]
            if c <= ch <= end_c:
                hit = True
            i += 3
        else:
            if c == ch:
                hit = True
            i += 1
    return False, -1


def _match_at(name: str, ni: int, pat: str, pi: int) -> bool:
    nlen: int = len(name)
    plen: int = len(pat)
    while pi < plen:
        pc: str = pat[pi]
        if pc == "*":
            while pi < plen and pat[pi] == "*":
                pi += 1
            if pi == plen:
                return True
            k: int = ni
            while k <= nlen:
                if _match_at(name, k, pat, pi):
                    return True
                k += 1
            return False
        if ni >= nlen:
            return False
        if pc == "?":
            ni += 1
            pi += 1
        elif pc == "[":
            matched, next_pi = _match_class(pat, pi + 1, name[ni])
            if next_pi < 0:
                if name[ni] != "[":
                    return False
                ni += 1
                pi += 1
            else:
                if not matched:
                    return False
                ni += 1
                pi = next_pi
        else:
            if name[ni] != pc:
                return False
            ni += 1
            pi += 1
    return ni == nlen


def fnmatchcase(name: str, pat: str) -> bool:
    return _match_at(name, 0, pat, 0)


def fnmatch(name: str, pat: str) -> bool:
    return _match_at(name.lower(), 0, pat.lower(), 0)


def filter(names: list[str], pat: str) -> list[str]:
    low_pat: str = pat.lower()
    out: list[str] = []
    for name in names:
        if _match_at(name.lower(), 0, low_pat, 0):
            out.append(name)
    return out
