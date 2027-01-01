"""Pure-FASM compiled `shlex` subset implementing POSIX-style command splitting."""

from __future__ import annotations


def split(s: str) -> list[str]:
    tokens: list[str] = []
    cur: list[str] = []
    in_token: bool = False
    quote: str = ""
    n: int = len(s)
    i: int = 0
    while i < n:
        ch: str = s[i]
        if quote == "'":
            if ch == "'":
                quote = ""
            else:
                cur.append(ch)
        elif quote == '"':
            if ch == '"':
                quote = ""
            elif ch == "\\" and i + 1 < n:
                nxt: str = s[i + 1]
                if nxt == '"' or nxt == "\\" or nxt == "$" or nxt == "`":
                    cur.append(nxt)
                    i += 1
                else:
                    cur.append(ch)
            else:
                cur.append(ch)
        else:
            if ch == " " or ch == "\t" or ch == "\r" or ch == "\n":
                if in_token:
                    tokens.append("".join(cur))
                    cur = []
                    in_token = False
            elif ch == "'" or ch == '"':
                quote = ch
                in_token = True
            elif ch == "\\" and i + 1 < n:
                i += 1
                cur.append(s[i])
                in_token = True
            else:
                cur.append(ch)
                in_token = True
        i += 1
    if len(quote) > 0:
        raise ValueError("No closing quotation")
    if in_token:
        tokens.append("".join(cur))
    return tokens
